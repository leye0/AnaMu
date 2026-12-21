"""Import/export historique vers le document canonique — pertes declarees (ADR-09).

Le moteur historique (`engine.py`, `detectors.py`) et ses lecteurs ne sont pas
presents dans ce workspace (voir `summary_of_existing_project.md`) : ce module
definit donc le **contrat d'adaptation** de la couche d'evenements legacies la
plus ancienne du projet (dictionnaires `pitch/start/dur/voice`) vers le
`MusicalDocument` canonique, et l'inverse. Chaque champ non representable est
declare comme perte ; rien n'est infere silencieusement.

Regles reprises d'architecture.md :
- temps en fractions exactes, horloge explicite, pas d'alignement arbitraire ;
- jamais de voix ou de graphie inferee du seul canal MIDI ;
- import/export avec pertes declarees, identites stables ou derivees.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from fractions import Fraction
from typing import Any

from anamu.application.errors import ValidationFailed
from anamu.application.ids import new_id
from anamu.application.model import MusicalDocument
from anamu.midi_programs import (
    MAX_MELODIC_PARTS,
    PERCUSSION_CHANNEL,
    GM_PERCUSSION_KEY_NUMBERS,
    gm_percussion_key_number,
    gm_program_for,
    is_gm_percussion_key_number,
    is_percussion_key,
    normalize_instrument_key,
)

DEFAULT_TICKS_PER_QUARTER = 480
DEFAULT_CLOCK = "score-qn"

#: valeurs sentinelles d'inconnu dans le document canonique
UNKNOWN_VOICE = "unattributed"
UNKNOWN_CLOCK = "unknown"
UNKNOWN_SPELLING = "unknown"

#: champs declares inconnus la ou ils sont absents (jamais inventes)
DUREE_INCONNUE = "duration_unknown"
VOIX_INCONNUE = "voice_unknown"
GRAPHIE_INCONNUE = "spelling_unknown"

#: champs historiques lus a l'import et non transfers tels quels
KNOWN_LEGACY_FIELDS = (
    "id", "pitch", "start", "dur", "duration", "voice", "velocity", "channel",
    "clock_id", "spelling", "graphie",
)


@dataclass(frozen=True, slots=True)
class Perte:
    """Champ ou information non conserve par la conversion."""

    champ: str
    raison: str
    cible: str = ""
    evenements: tuple[str, ...] = ()

    def to_dict(self) -> dict[str, Any]:
        data: dict[str, Any] = {"champ": self.champ, "raison": self.raison, "cible": self.cible}
        if self.evenements:
            data["evenements"] = list(self.evenements)
        return data


@dataclass(frozen=True, slots=True)
class Rejet:
    """Entree refusee (invalide) : pas d'evenement produit."""

    index: int
    raison: str
    valeur: Any = None

    def to_dict(self) -> dict[str, Any]:
        return {"index": self.index, "raison": self.raison, "valeur": self.valeur}


@dataclass(frozen=True, slots=True)
class RapportConversion:
    sens: str
    source: str
    entrees: int
    produits: int
    pertes: tuple[Perte, ...] = ()
    rejets: tuple[Rejet, ...] = ()
    horloge: str = DEFAULT_CLOCK
    ticks_par_noire: int = DEFAULT_TICKS_PER_QUARTER
    exact: bool = True

    @property
    def pertes_declarees(self) -> bool:
        return bool(self.pertes)

    def to_dict(self) -> dict[str, Any]:
        return {
            "sens": self.sens,
            "source": self.source,
            "entrees": self.entrees,
            "produits": self.produits,
            "pertes": [p.to_dict() for p in self.pertes],
            "rejets": [r.to_dict() for r in self.rejets],
            "horloge": self.horloge,
            "ticks_par_noire": self.ticks_par_noire,
            "exact": self.exact,
            "pertes_declarees": self.pertes_declarees,
        }


def to_exact(value: Any, ticks_par_noire: int = DEFAULT_TICKS_PER_QUARTER) -> tuple[Fraction, bool]:
    """Convertit un temps legacy (float ou tick) en fraction exacte.

    Retourne (valeur, exact) ; `exact` est faux quand la conversion a du
    arrondir (float -> fraction). L'alignement sur la grille de ticks est
    verifie separement a l'import et declare comme perte s'il n'est pas trivial.
    """
    if isinstance(value, Fraction):
        return value, True
    if isinstance(value, int):
        return Fraction(value, 1), True
    if isinstance(value, (list, tuple)) and len(value) == 2:
        return Fraction(int(value[0]), int(value[1])), True
    if isinstance(value, float):
        fraction = Fraction(value).limit_denominator(ticks_par_noire * 16)
        exact = abs(float(fraction) - value) < 1e-9
        return fraction, exact
    if isinstance(value, str):
        num, _, den = value.partition("/")
        if not den:
            raise ValidationFailed(f"temps illisible: {value!r}")
        return Fraction(int(num), int(den)), True
    raise ValidationFailed(f"temps de type inconnu: {value!r}")


def _raisons(inconnus: dict[str, Perte], notes: dict[str, Perte]) -> tuple[Perte, ...]:
    """Combine les pertes generiques et les pertes par evenement."""
    items = {**inconnus, **notes}
    return tuple(items[k] for k in sorted(items))


def import_legacy(
    events: Sequence[Mapping[str, Any]] | Iterable[Mapping[str, Any]],
    *,
    source: str = "",
    document_id: str = "",
    horloge: str = DEFAULT_CLOCK,
    ticks_par_noire: int = DEFAULT_TICKS_PER_QUARTER,
    meta: Mapping[str, Any] | None = None,
) -> tuple[MusicalDocument, RapportConversion]:
    """Importe des evenements legacies vers un document canonique.

    Pertes declarees : canal MIDI non converti en voix, metadonnees de tempo/
    mesure non representables dans la couche evenements, champs inconnus.
    Inconnus explicites et jamais inventes : une duree, une voix ou une graphie
    absente reste respectivement `duration_unknown`, `unattributed` et
    `unknown`, avec une perte par evenement concerne. Un identifiant source
    duplique est conserve tel quel ; le rapport signale la collision.
    Rejets : entrees structurellement invalides (hauteur ou duree illisible).
    """
    entries = list(events)
    pertes: dict[str, Perte] = {}
    pertes_evt: dict[str, Perte] = {}
    rejets: list[Rejet] = []
    produced: list[dict[str, Any]] = []
    exact = True
    ids_vus: dict[str, int] = {}
    dur_unknown_ids: list[str] = []
    voix_unknown_ids: list[str] = []
    graphie_unknown_ids: list[str] = []

    for index, raw in enumerate(entries):
        if not isinstance(raw, Mapping):
            rejets.append(Rejet(index=index, raison="evenement non structure", valeur=raw))
            continue

        pitch = raw.get("pitch")
        if not isinstance(pitch, int) or isinstance(pitch, bool) or not 0 <= pitch <= 127:
            rejets.append(Rejet(index=index, raison="hauteur invalide", valeur=pitch))
            continue

        duration_raw = raw.get("duration", raw.get("dur"))
        duration_unknown = duration_raw is None
        try:
            start, start_exact = to_exact(raw.get("start", 0), ticks_par_noire)
            if duration_unknown:
                duration, dur_exact = Fraction(0), True
            else:
                duration, dur_exact = to_exact(duration_raw, ticks_par_noire)
        except ValidationFailed as exc:
            rejets.append(Rejet(index=index, raison=str(exc), valeur=raw.get("start")))
            continue
        on_grid = (start * ticks_par_noire).denominator == 1 and (
            duration * ticks_par_noire
        ).denominator == 1
        exact = exact and start_exact and dur_exact and on_grid
        if not start_exact or not dur_exact:
            pertes["arrondi_temps"] = Perte(
                champ="start/duration",
                raison="valeur non representable exactement : arrondi a la fraction la plus proche",
                cible="evenement",
            )
        elif not on_grid:
            pertes["hors_grille"] = Perte(
                champ="start/duration",
                raison=f"hors grille de {ticks_par_noire} ticks/noire : conserve comme fraction exacte, "
                "alignement declare non trivial",
                cible="evenement",
            )

        if start < 0 or duration < 0:
            rejets.append(Rejet(index=index, raison="temps negatif", valeur=[str(start), str(duration)]))
            continue

        event_id = str(raw.get("id") or "")
        if event_id:
            identite_declaree = False
            if event_id in ids_vus:
                pertes[f"id_doublon:{event_id}"] = Perte(
                    champ="id",
                    raison=f"identifiant source duplique conserve tel quel "
                    f"(indexes {ids_vus[event_id]} et {index})",
                    cible="evenement",
                )
            ids_vus[event_id] = index
        else:
            event_id = new_id("command")
            identite_declaree = True
            pertes["identite_source"] = Perte(
                champ="id",
                raison="identite source absente : identifiant genere, derived_from conserve",
                cible="evenement",
            )

        voice = raw.get("voice")
        voice_unknown = voice in (None, "")
        if voice_unknown:
            if "channel" in raw:
                pertes["voix_non_inferee"] = Perte(
                    champ="voice",
                    raison="voix non inferee du canal MIDI (interdit par architecture.md)",
                    cible="evenement",
                )
            voice = UNKNOWN_VOICE

        spelling_raw = raw.get("spelling", raw.get("graphie"))
        spelling_unknown = spelling_raw in (None, "")
        spelling = UNKNOWN_SPELLING if spelling_unknown else str(spelling_raw)

        event: dict[str, Any] = {
            "id": event_id,
            "pitch": pitch,
            "start": [start.numerator, start.denominator],
            "voice": str(voice),
            "spelling": spelling,
            "clock_id": str(raw.get("clock_id") or horloge),
            "source": source or "legacy",
        }
        if duration_unknown:
            event["duration"] = None
            event[DUREE_INCONNUE] = True
            dur_unknown_ids.append(event_id)
        else:
            event["duration"] = [duration.numerator, duration.denominator]
        if voice_unknown:
            event[VOIX_INCONNUE] = True
            voix_unknown_ids.append(event_id)
        if spelling_unknown:
            event[GRAPHIE_INCONNUE] = True
            graphie_unknown_ids.append(event_id)
        if "velocity" in raw and isinstance(raw["velocity"], int):
            event["velocity"] = int(raw["velocity"])
        if "channel" in raw:
            event["source_channel"] = int(raw["channel"]) if isinstance(raw["channel"], int) else raw["channel"]
        if identite_declaree:
            event["derived_from"] = f"legacy[{index}]"
        for key in raw:
            if key not in KNOWN_LEGACY_FIELDS:
                pertes[f"champ_inconnu:{key}"] = Perte(
                    champ=str(key),
                    raison="champ legacy non represente dans le document canonique",
                    cible="evenement",
                )
        produced.append(event)

    if dur_unknown_ids:
        pertes_evt["duree_inconnue"] = Perte(
            champ="duration",
            raison="duree absente a la source : inconnue, aucun zero invente",
            cible="evenement",
            evenements=tuple(dur_unknown_ids),
        )
    if voix_unknown_ids:
        pertes_evt["voix_inconnue"] = Perte(
            champ="voice",
            raison="voix absente a la source : inattribuee, jamais inferee du canal",
            cible="evenement",
            evenements=tuple(voix_unknown_ids),
        )
    if graphie_unknown_ids:
        pertes_evt["graphie_inconnue"] = Perte(
            champ="spelling",
            raison="graphie absente a la source : inconnue, jamais inferee de la hauteur MIDI",
            cible="evenement",
            evenements=tuple(graphie_unknown_ids),
        )

    meta = dict(meta or {})
    if meta:
        pertes["meta"] = Perte(
            champ=",".join(sorted(meta)),
            raison="metadonnees (tempo, mesure, systeme) non representables dans la couche evenements : TimeMap requis",
            cible="document",
        )

    payload: dict[str, Any] = {
        "document_id": document_id or new_id("command"),
        "events": produced,
        "clock_id": horloge,
        "ticks_per_quarter": ticks_par_noire,
        "provenance": {"format": "legacy-events", "source": source},
    }
    if meta:
        payload["meta_unmapped"] = dict(meta)

    report = RapportConversion(
        sens="import",
        source=source or "legacy",
        entrees=len(entries),
        produits=len(produced),
        pertes=_raisons(pertes, pertes_evt),
        rejets=tuple(rejets),
        horloge=horloge,
        ticks_par_noire=ticks_par_noire,
        exact=exact,
    )
    return MusicalDocument(payload=payload), report


def _event_tick(value: Any, ticks_par_noire: int) -> int | None:
    """Tick entier exact d'un temps rationnel ; None si non representable."""
    try:
        fraction, _ = to_exact(value, ticks_par_noire)
    except ValidationFailed:
        return None
    ticks = fraction * ticks_par_noire
    return ticks.numerator if ticks.denominator == 1 else None


def _resolve_declared_parts(
    parties: Sequence[Mapping[str, Any]],
    pertes: dict[str, Perte],
) -> tuple[list[dict[str, Any]], bool]:
    """Resout les parties declarees en {part_id, canal, programme, nom, ...}.

    Chaque probleme (partie illisible, cle inconnue sans programme,
    cle melodique declaree sur le canal 9, doublon de canal, >15 parties
    melodiques) est declare dans `pertes` et la partie fautive est exclue :
    aucun programme par defaut silencieux en mode parties. Le canal declare
    prime ; a defaut, le canal melodique libre le plus bas est alloue dans
    l'ordre de declaration. Le programme declare (``programme`` /
    ``program``) prime sur ``instrument_key`` via la table unique
    ``anamu.midi_programs``. Les cles percussion (``percussion``,
    ``timpani``, ``drums`` — chantier 50) recoivent le canal 9 sans
    programme melodique (``programme: None``) : une seule piste de
    percussion est allouee, une seconde partie percussive partageant le
    canal 9 est refusee nommeement (canal deja alloue) ; une touche
    declaree hors GM1 (``touches`` explicites de la partie) est perdue
    nommeement. Le canal 9 n'est jamais alloue a une partie melodique.
    """
    resolved: list[dict[str, Any]] = []
    exact = True
    seen_part_ids: set[str] = set()
    used_channels: set[int] = set()
    for index, raw in enumerate(parties):
        if not isinstance(raw, Mapping):
            pertes[f"partie_decl:{index}"] = Perte(
                champ="partie", raison=f"partie declaree #{index} non structure : refusee",
                cible="midi")
            exact = False
            continue
        part_id = str(raw.get("part_id") or "").strip()
        if not part_id:
            pertes[f"partie_decl:{index}"] = Perte(
                champ="part_id", raison=f"partie declaree #{index} sans part_id : refusee",
                cible="midi")
            exact = False
            continue
        if part_id in seen_part_ids:
            pertes[f"partie_decl:{part_id}"] = Perte(
                champ="part_id", raison=f"partie {part_id!r} declaree deux fois : doublon refuse",
                cible="midi")
            exact = False
            continue
        seen_part_ids.add(part_id)
        instrument_key = normalize_instrument_key(raw.get("instrument_key", ""))
        programme_raw = raw.get("programme", raw.get("program"))
        programme: int | None = None
        if isinstance(programme_raw, int) and not isinstance(programme_raw, bool) \
                and 0 <= programme_raw <= 127:
            programme = int(programme_raw)
        elif programme_raw is not None:
            pertes[f"programme_decl:{part_id}"] = Perte(
                champ="programme",
                raison=f"partie {part_id!r} : programme GM declare illisible "
                f"{programme_raw!r} (0..127 attendu) : refuse, aucun programme invente",
                cible="midi")
            exact = False
            continue
        elif is_percussion_key(instrument_key):
            programme = None
            if programme_raw is not None:
                pertes[f"programme_percussion:{part_id}"] = Perte(
                    champ="programme",
                    raison=f"partie {part_id!r} ({instrument_key!r}) : programme melodique "
                    f"declare {programme_raw!r} sur une cle percussion allouee canal 9 "
                    "sans program_change melodique : declare ignore, aucun programme "
                    "melodique ecrit sur le canal 9",
                    cible="midi")
                exact = False
        elif instrument_key:
            programme = gm_program_for(instrument_key)
            if programme is None:
                pertes[f"programme_inconnu:{part_id}"] = Perte(
                    champ="programme",
                    raison=f"partie {part_id!r} : instrument {instrument_key!r} sans programme "
                    "GM declare dans la table unique anamu.midi_programs : refusee, "
                    "aucun programme par defaut",
                    cible="midi")
                exact = False
                continue
        else:
            pertes[f"programme_absent:{part_id}"] = Perte(
                champ="programme",
                raison=f"partie {part_id!r} : ni programme declare ni instrument_key "
                "pour la table GM : refusee, aucun programme invente",
                cible="midi")
            exact = False
            continue
        canal_raw = raw.get("canal", raw.get("channel"))
        canal: int | None = None
        if canal_raw is not None:
            if isinstance(canal_raw, int) and not isinstance(canal_raw, bool) \
                    and 0 <= canal_raw <= 15:
                canal = int(canal_raw)
            else:
                pertes[f"canal_decl:{part_id}"] = Perte(
                    champ="canal",
                    raison=f"partie {part_id!r} : canal declare illisible {canal_raw!r} "
                    "(0..15 attendu) : refuse",
                    cible="midi")
                exact = False
                continue
        touches: tuple[int, ...] = ()
        if is_percussion_key(instrument_key):
            touches_raw = raw.get("touches") or raw.get("gm_keys") or ()
            if isinstance(touches_raw, (int, str)):
                touches_raw = (touches_raw,)
            declared_touches: list[int] = []
            for _touch in touches_raw if isinstance(touches_raw, (list, tuple)) else (touches_raw,):
                _num = _touch if isinstance(_touch, int) and not isinstance(_touch, bool) else gm_percussion_key_number(_touch)
                if _num is None or not is_gm_percussion_key_number(_num):
                    pertes[f"touche_hors_gm1:{part_id}:{_touch!r}"] = Perte(
                        champ="touche_gm1",
                        raison=f"partie {part_id!r} : touche declaree {_touch!r} hors des cles "
                        "nominales GM1 declarees (anamu.midi_programs.GM_PERCUSSION_KEYS) : "
                        "perte nommee, jamais inferée ni convertie",
                        cible="midi")
                    exact = False
                elif _num not in declared_touches:
                    declared_touches.append(int(_num))
            touches = tuple(declared_touches)
            if canal_raw is not None and canal_raw != PERCUSSION_CHANNEL:
                pertes[f"canal_percussion_decl:{part_id}"] = Perte(
                    champ="canal",
                    raison=f"partie {part_id!r} : canal declare {canal_raw!r} sur une cle "
                    "percussion allouee au canal 9 : canal 9 alloue, declaration perdue nommeement",
                    cible="midi")
                exact = False
            canal = PERCUSSION_CHANNEL
            if canal in used_channels:
                pertes[f"canal_doublon:{part_id}"] = Perte(
                    champ="canal",
                    raison=f"partie {part_id!r} : canal 9 percussion deja alloue a une autre "
                    "partie declaree : refusee, aucune reallocation silencieuse",
                    cible="midi")
                exact = False
                continue
            used_channels.add(canal)
            voices_raw = raw.get("voices") or ()
            if isinstance(voices_raw, str):
                voices_raw = (voices_raw,)
            voices = tuple(
                str(v).strip().lower() for v in voices_raw
                if isinstance(v, str) and str(v).strip())
            event_ids_raw = raw.get("event_ids") or ()
            if isinstance(event_ids_raw, str):
                event_ids_raw = (event_ids_raw,)
            event_ids = tuple(str(e) for e in event_ids_raw if isinstance(e, str) and e)
            nom = str(raw.get("nom") or raw.get("name") or part_id)
            resolved.append({
                "part_id": part_id, "instrument_key": instrument_key,
                "canal": canal, "programme": None, "nom": nom,
                "voices": voices, "event_ids": event_ids,
                "percussion": True, "touches": touches,
            })
            continue
        if canal == PERCUSSION_CHANNEL:
            pertes[f"canal_percussion:{part_id}"] = Perte(
                champ="canal",
                raison=f"partie {part_id!r} : canal 9 percussion reserve aux clees percussion "
                "declarees : partie melodique refusee sur le canal 9, aucun programme par defaut",
                cible="midi")
            exact = False
            continue
        if canal is None:
            canal = next(
                (c for c in range(16) if c != PERCUSSION_CHANNEL and c not in used_channels),
                None)
            if canal is None:
                pertes[f"canal_libre:{part_id}"] = Perte(
                    champ="canal",
                    raison=f"partie {part_id!r} : aucun canal melodique libre "
                    f"(maximum {MAX_MELODIC_PARTS} parties) : refusee",
                    cible="midi")
                exact = False
                continue
        if canal in used_channels:
            pertes[f"canal_doublon:{part_id}"] = Perte(
                champ="canal",
                raison=f"partie {part_id!r} : canal {canal} deja alloue a une autre "
                "partie declaree : refusee, aucune reallocation silencieuse",
                cible="midi")
            exact = False
            continue
        if len(resolved) >= MAX_MELODIC_PARTS:
            pertes[f"trop_de_parties:{part_id}"] = Perte(
                champ="parties",
                raison=f"partie {part_id!r} : plus de {MAX_MELODIC_PARTS} parties "
                "melodiques declarees (15 canaux GM hors percussion) : refusee",
                cible="midi")
            exact = False
            continue
        used_channels.add(canal)
        voices_raw = raw.get("voices") or ()
        if isinstance(voices_raw, str):
            voices_raw = (voices_raw,)
        voices = tuple(
            str(v).strip().lower() for v in voices_raw
            if isinstance(v, str) and str(v).strip())
        event_ids_raw = raw.get("event_ids") or ()
        if isinstance(event_ids_raw, str):
            event_ids_raw = (event_ids_raw,)
        event_ids = tuple(str(e) for e in event_ids_raw if isinstance(e, str) and e)
        nom = str(raw.get("nom") or raw.get("name") or part_id)
        resolved.append({
            "part_id": part_id, "instrument_key": instrument_key,
            "canal": canal, "programme": programme, "nom": nom,
            "voices": voices, "event_ids": event_ids,
            "percussion": False, "touches": (),
        })
    if len(parties) > MAX_MELODIC_PARTS and len(resolved) > MAX_MELODIC_PARTS + 1:
        pertes["trop_de_parties"] = Perte(
            champ="parties",
            raison=f"{len(parties)} parties declarees : plus de {MAX_MELODIC_PARTS} "
            "parties melodiques + 1 piste percussion canal 9 : au-dela refuse",
            cible="midi")
        exact = False
    return resolved, exact


def _part_for_event(
    resolved: list[dict[str, Any]], raw: Mapping[str, Any], event_id: str,
) -> list[dict[str, Any]]:
    """Parties declarees revendiquant cet evenement.

    Revendication explicite d'abord : ``event_ids`` de la partie, ou
    ``part_id`` porté par l'événement quand il nomme une partie résolue
    (ligne batterie r50 : voix ``drums`` hors SATB, aucun ``voices`` —
    sans ce lien les coups canal 9 seraient perdus comme hors partie).
    À défaut, voix portée dans ``voices`` déclarées (chemin historique).
    """
    voice = raw.get("voice")
    voice_key = voice.strip().lower() if isinstance(voice, str) and voice.strip() else None
    event_part = str(raw.get("part_id") or "").strip() or None
    matched: list[dict[str, Any]] = []
    for part in resolved:
        if (event_id and event_id in part["event_ids"]) or (
                event_part is not None and event_part == part["part_id"]) or (
                voice_key is not None and voice_key in part["voices"]):
            matched.append(part)
    return matched


def export_midi_notes(
    document: MusicalDocument | None,
    *,
    ticks_par_noire: int | None = None,
    horloge_attendue: str = DEFAULT_CLOCK,
    parties: Sequence[Mapping[str, Any]] | None = None,
) -> tuple[list[dict[str, Any]], RapportConversion]:
    """Retour borne document -> evenements note-on/note-off (contrat MIDI).

    Chaque evenement representable (hauteur valide, temps sur la grille,
    duree connue, horloge attendue) devient un couple note-on/note-off en
    ticks entiers ; aucune quantisation silencieuse : tout evenement hors
    grille, a duree inconnue, a horloge differente ou a hauteur invalide est
    refuse et declare dans le rapport, jamais arrondi ni invente. Le canal
    d'origine est conserve quand il est connu ; aucun canal n'est invente et
    aucune voix n'est deduite du canal ou de la graphie.

    Parametre additif ``parties`` (chantier 46) : liste explicite de
    parties declarees ``{part_id, instrument_key, voices, event_ids,
    canal, programme, nom}``. Quand il est fourni, chaque evenement n'est
    exporte que dans sa partie declaree (selection par ``event_ids`` et/ou
    voix portee ``voices``) et porte le canal et le programme GM declares
    (ou derives de ``instrument_key`` via la table unique
    ``anamu.midi_programs``) ; tout evenement sans partie, revendique par
    plusieurs parties, d'une partie sans programme GM declare, sur le
    canal 9 percussion ou au-dela de 15 parties melodiques est refuse et
    declare dans le rapport — aucun programme par defaut silencieux en mode
    parties. Sans ``parties``, comportement historique inchange.
    """
    pertes: dict[str, Perte] = {}
    rejets: list[Rejet] = []
    notes: list[dict[str, Any]] = []
    entries = 0
    exact = True
    ppq = ticks_par_noire or DEFAULT_TICKS_PER_QUARTER
    if document is None:
        pertes["document"] = Perte(champ="document", raison="document absent : export MIDI vide", cible="midi")
        exact = False
        return notes, RapportConversion(
            sens="export_midi", source="", entrees=0, produits=0,
            pertes=tuple(pertes[k] for k in sorted(pertes)), rejets=(),
            ticks_par_noire=ppq, exact=exact,
        )
    ppq_doc = document.payload.get("ticks_per_quarter")
    if isinstance(ppq_doc, int) and ppq_doc > 0:
        ppq = ppq_doc
    # Mode parties declarees (additif) : resolu avant la boucle, chaque
    # evenement n'est exporte que dans sa partie declaree.
    resolved_parts: list[dict[str, Any]] | None = None
    if parties is not None:
        resolved_parts, parts_exact = _resolve_declared_parts(parties, pertes)
        exact = exact and parts_exact
    raw_events = document.payload.get("events") or ()
    entries = len(raw_events)
    for raw in raw_events:
        if not isinstance(raw, Mapping):
            rejets.append(Rejet(index=len(rejets), raison="evenement non structure", valeur=raw))
            exact = False
            continue
        event_id = str(raw.get("id", ""))
        clock = str(raw.get("clock_id") or horloge_attendue)
        if clock != horloge_attendue:
            pertes[f"horloge:{event_id}"] = Perte(
                champ="clock_id",
                raison=f"horloge {clock!r} non convertie sans TimeMap : evenement refuse",
                cible="midi", evenements=(event_id,) if event_id else (),
            )
            exact = False
            continue
        pitch = raw.get("pitch")
        if not isinstance(pitch, int) or isinstance(pitch, bool) or not 0 <= pitch <= 127:
            pertes[f"hauteur:{event_id}"] = Perte(
                champ="pitch", raison="hauteur invalide : evenement refuse",
                cible="midi", evenements=(event_id,) if event_id else (),
            )
            exact = False
            continue
        if raw.get("duration") is None:
            pertes[f"duree_inconnue:{event_id}"] = Perte(
                champ="duration", raison="duree inconnue : note-off non invente, evenement refuse",
                cible="midi", evenements=(event_id,) if event_id else (),
            )
            exact = False
            continue
        onset = _event_tick(raw.get("start", [0, 1]), ppq)
        length = _event_tick(raw.get("duration"), ppq)
        if onset is None or length is None or onset < 0 or length < 0:
            pertes[f"grille:{event_id}"] = Perte(
                champ="start/duration",
                raison=f"temps non representable sur la grille de {ppq} ticks/noire : refuse, aucune quantisation",
                cible="midi", evenements=(event_id,) if event_id else (),
            )
            exact = False
            continue
        channel = raw.get("source_channel")
        velocity = raw.get("velocity")
        if resolved_parts is not None:
            matched = _part_for_event(resolved_parts, raw, event_id)
            if not matched:
                pertes[f"hors_partie:{event_id}"] = Perte(
                    champ="partie",
                    raison="evenement sans partie declaree (event_ids/voices) : "
                    "refuse, aucune partie deduite du canal ou du nom de piste",
                    cible="midi", evenements=(event_id,) if event_id else (),
                )
                exact = False
                continue
            if len(matched) > 1:
                pertes[f"parties_multiples:{event_id}"] = Perte(
                    champ="partie",
                    raison="evenement revendique par plusieurs parties declarees "
                    f"({', '.join(p['part_id'] for p in matched)}) : refuse, "
                    "jamais duplique ni arbitre",
                    cible="midi", evenements=(event_id,) if event_id else (),
                )
                exact = False
                continue
            part = matched[0]
            if part.get("percussion") and not is_gm_percussion_key_number(pitch):
                pertes[f"touche_hors_gm1_event:{event_id}"] = Perte(
                    champ="touche_gm1",
                    raison=f"evenement {event_id!r} : touche {pitch} hors des cles nominales "
                    "GM1 declarees (anamu.midi_programs.GM_PERCUSSION_KEYS) pour la partie "
                    f"percussion {part['part_id']!r} : evenement perdu nommément, jamais "
                    "converti en touche melodique",
                    cible="midi", evenements=(event_id,) if event_id else (),
                )
                exact = False
                continue
            notes.append({
                "id": event_id, "pitch": pitch, "onset_tick": onset,
                "release_tick": onset + length,
                "channel": part["canal"],
                "velocity": int(velocity) if isinstance(velocity, int) and 1 <= velocity <= 127 else 64,
                "part_id": part["part_id"], "programme": part["programme"],
                "nom": part["nom"],
                "percussion": bool(part.get("percussion")),
            })
            continue
        notes.append({
            "id": event_id, "pitch": pitch, "onset_tick": onset, "release_tick": onset + length,
            "channel": int(channel) if isinstance(channel, int) and 0 <= channel <= 15 else None,
            "velocity": int(velocity) if isinstance(velocity, int) and 1 <= velocity <= 127 else 64,
        })
    if document.payload.get("meta_unmapped"):
        pertes["meta"] = Perte(
            champ="meta_unmapped",
            raison="metadonnees non mappees a l'import non restituees par l'export borne",
            cible="midi",
        )
    if not any(p.champ == "spelling" for p in pertes.values()):
        pertes["graphie"] = Perte(
            champ="spelling",
            raison="la graphie n'est pas representable en MIDI : conservee dans le document, perdue ici",
            cible="midi",
        )
    report = RapportConversion(
        sens="export_midi",
        source=document.document_id,
        entrees=entries,
        produits=len(notes),
        pertes=tuple(pertes[k] for k in sorted(pertes)),
        rejets=tuple(rejets),
        horloge=horloge_attendue,
        ticks_par_noire=ppq,
        exact=exact,
    )
    return notes, report


#: suffixe court d'un symbole pour chaque qualite de `QUALIFY_INTERVALS` /
#: `anamu.tonal.chords.QUALITY_INTERVALS` : la graphie de racine vient de
#: `anamu.tonal.pitch.pc_to_name` (jamais du seul registre), donc le symbole
#: court est reconstruit deterministiquement depuis le couple
#: (classe de hauteur de racine, qualite) — voir `document_to_tonal_chords`.
_QUALITY_SUFFIXES: dict[str, str] = {
    "maj": "",
    "min": "m",
    "dim": "dim",
    "aug": "aug",
    "maj7": "maj7",
    "min7": "m7",
    "dom7": "7",
    "dim7": "dim7",
    "min7b5": "m7b5",
    "min6": "m6",
    "maj6": "maj6",
    "aug7": "aug7",
    "sus2": "sus2",
    "sus4": "sus4",
}


def _chord_symbol(root_pc: int, quality: str) -> str:
    """Symbole court deterministe pour un couple (racine pc, qualite)."""
    from anamu.tonal.pitch import pc_to_name

    return pc_to_name(root_pc % 12) + _QUALITY_SUFFIXES[quality]


def _exact_chord_matches(
    pitch_classes: frozenset[int],
) -> tuple[tuple[int, str], ...]:
    """Tous les couples (racine pc, qualite) dont l'ensemble exact egale `pitch_classes`.

    Correspondence **exacte** contre `QUALIFY_INTERVALS` : aucune
    correspondance approchee, aucun sous-ensemble. Seules les formes a
    3 ou 4 classes sont considerees (les tailles des qualites de
    referencia). L'ordre est deterministe : racine croissante puis
    qualite alphabetique.
    """
    from anamu.tonal.chords import QUALITY_INTERVALS

    matches: list[tuple[int, str]] = []
    for root_pc in range(12):
        for quality in sorted(QUALITY_INTERVALS):
            intervals = QUALITY_INTERVALS[quality]
            if len(intervals) not in (3, 4):
                continue
            built = frozenset((root_pc + interval) % 12 for interval in intervals)
            if built == pitch_classes:
                matches.append((root_pc, quality))
    return tuple(matches)


def document_to_tonal_chords(
    document: MusicalDocument | None,
    *,
    horloge_attendue: str = DEFAULT_CLOCK,
) -> tuple[list[Any], RapportConversion]:
    """Pont document canonique -> sequence `tonal.Chord` pour `analyze_borrowings`.

    Regroupe les evenements par instant d'attaque (`start` en fraction
    exacte, tel que produit par `import_legacy`), forme l'ensemble des
    classes de hauteur de chaque attaque simultanee, puis cherche une
    correspondance **exacte** contre `anamu.tonal.chords.QUALITY_INTERVALS` :
    un seul couple (racine, qualite) exact produit un `Chord` construit
    avec `pc_to_name` pour la graphie de racine (faute de contexte
    partition) et le symbole court correspondant; la sequence produite est
    ordonnee par instant d'attaque croissant, donc deterministe.

    Tout onset dont l'ensemble est vide, de taille < 3, sans correspondance
    exacte ou **ambigu** (plusieurs couples exacts, ex. les quatre racines
    d'un dim7 symetrique `{0,3,6,9}` ou les trois racines d'une triade
    augmentee) est declare dans le rapport et saute : jamais force, jamais
    approche. Les notes non attaquees simultanement ne forment pas un
    accord ; la graphie de racine sans partition est une perte declaree,
    pas une inference. Aucun lecteur de fichier n'est ajoute et
    `harmony.recognize` n'est pas utilise (types `Chord` distincts).

    Retourne `(chords, rapport)` ou `chords` est une `list[tonal.Chord]`
    directement alimentable a `analyze_borrowings` ; le rapport suit le
    style `Perte`/`RapportConversion` (`sens="document_to_chords"`), avec
    `entrees` = nombre d'evenements lus, `produits` = nombre d'accords
    retenus. Un document sans evenements produit une sequence vide avec
    une perte declaree ; `analyze_borrowings([])` reste alors en
    `no_data`.
    """
    from anamu.tonal.chords import Chord
    from anamu.tonal.pitch import pc_to_name, parse_pitch

    pertes: dict[str, Perte] = {}
    exact = True
    chords: list[Any] = []
    if document is None:
        pertes["document"] = Perte(
            champ="document",
            raison="document absent : sequence d'accords vide, aucune inférence",
            cible="tonal",
        )
        return chords, RapportConversion(
            sens="document_to_chords", source="", entrees=0, produits=0,
            pertes=tuple(pertes[k] for k in sorted(pertes)), exact=False,
        )

    raw_events = document.payload.get("events") or ()
    entries = len(raw_events)

    # Regroupement par instant d'attaque exact (fraction), deterministe.
    groupes: dict[Fraction, set[int]] = {}
    ids_par_instant: dict[Fraction, list[str]] = {}
    for raw in raw_events:
        if not isinstance(raw, Mapping):
            pertes[f"evenement:{len(pertes)}"] = Perte(
                champ="events",
                raison="evenement non structure : ignore, jamais interprete",
                cible="tonal",
            )
            exact = False
            continue
        event_id = str(raw.get("id", ""))
        pitch = raw.get("pitch")
        if not isinstance(pitch, int) or isinstance(pitch, bool) or not 0 <= pitch <= 127:
            pertes[f"hauteur:{event_id}"] = Perte(
                champ="pitch",
                raison=f"hauteur invalide a l'instant {raw.get('start')!r} : evenement ignore",
                cible="tonal",
                evenements=(event_id,) if event_id else (),
            )
            exact = False
            continue
        try:
            start, _ = to_exact(raw.get("start", [0, 1]))
        except ValidationFailed as exc:
            pertes[f"temps:{event_id}"] = Perte(
                champ="start",
                raison=f"{exc} : evenement ignore",
                cible="tonal",
                evenements=(event_id,) if event_id else (),
            )
            exact = False
            continue
        groupes.setdefault(start, set()).add(pitch % 12)
        ids_par_instant.setdefault(start, []).append(event_id)

    for start in sorted(groupes):
        pcs = frozenset(groupes[start])
        ids = tuple(ids_par_instant[start])
        instant = f"{start.numerator}/{start.denominator}"
        if len(pcs) < 3:
            pertes[f"trop_petit:{instant}"] = Perte(
                champ="onset",
                raison=f"attaque a {instant} : ensemble de {len(pcs)} classe(s) "
                f"{sorted(pcs)} trop petit pour un accord exact (3 ou 4 requises) : sautee",
                cible="tonal",
                evenements=ids,
            )
            exact = False
            continue
        matches = _exact_chord_matches(pcs)
        if not matches:
            pertes[f"sans_correspondance:{instant}"] = Perte(
                champ="onset",
                raison=f"attaque a {instant} : ensemble {sorted(pcs)} sans correspondance exacte "
                "dans QUALITY_INTERVALS : sautee, jamais approchee",
                cible="tonal",
                evenements=ids,
            )
            exact = False
            continue
        if len(matches) > 1:
            detail = ", ".join(
                f"{_chord_symbol(root_pc, quality)} (racine pc {root_pc}, {quality})"
                for root_pc, quality in matches
            )
            pertes[f"ambigu:{instant}"] = Perte(
                champ="onset",
                raison=f"attaque a {instant} : ensemble {sorted(pcs)} ambigu, "
                f"{len(matches)} correspondances exactes [{detail}] : sautee, racine jamais choisie arbitrairement",
                cible="tonal",
                evenements=ids,
            )
            exact = False
            continue
        root_pc, quality = matches[0]
        symbol = _chord_symbol(root_pc, quality)
        chords.append(
            Chord(
                root=parse_pitch(pc_to_name(root_pc)),
                quality=quality,
                symbol=symbol,
            )
        )

    if entries == 0:
        pertes["vide"] = Perte(
            champ="events",
            raison="document sans evenements : sequence vide declaree, analyze_borrowings restera en no_data",
            cible="tonal",
        )
        exact = False
    elif not any(p.champ == "onset" for p in pertes.values()):
        # Aucun onset saute : la seule perte residuelle est la graphie de
        # racine faute de contexte partition, declaree meme en cas de
        # conversion exacte pour ne jamais la presenter comme une lecture.
        pertes["graphie_racine"] = Perte(
            champ="spelling",
            raison="graphie de racine deterministe via pc_to_name, faute de contexte partition : "
            "perte declaree, pas une inference d'orthographe",
            cible="tonal",
        )

    report = RapportConversion(
        sens="document_to_chords",
        source=document.document_id,
        entrees=entries,
        produits=len(chords),
        pertes=tuple(pertes[k] for k in sorted(pertes)),
        rejets=(),
        horloge=horloge_attendue,
        exact=exact,
    )
    return chords, report


def export_legacy(
    document: MusicalDocument | None,
) -> tuple[list[dict[str, Any]], RapportConversion]:
    """Exporte un document canonique vers la forme legacy la plus ancienne.

    Pertes declarees : champs canoniques non representables dans cette forme
    (horloge, provenance, derived_from, champs ajoutes par les domaines).
    Les temps sont limites a leur fraction exacte dans `start`/`dur` ; quand
    la fraction n'est pas un float exact, `exact` vaut faux et la perte est
    declaree. Une duree inconnue reste absente (aucun zero invente).
    """
    pertes: dict[str, Perte] = {}
    events: list[dict[str, Any]] = []
    entries = 0
    exact = True
    if document is None:
        pertes["document"] = Perte(champ="document", raison="document absent : export vide", cible="")
        entries = 0
        exact = False
    else:
        raw_events = document.payload.get("events") or ()
        entries = len(raw_events)
        ticks_par_noire = document.payload.get("ticks_per_quarter")
        if not isinstance(ticks_par_noire, int) or ticks_par_noire <= 0:
            ticks_par_noire = DEFAULT_TICKS_PER_QUARTER
        for raw in raw_events:
            if not isinstance(raw, Mapping):
                pertes["evenement_invalide"] = Perte(
                    champ="events", raison="evenement non structure non exporte", cible="legacy"
                )
                exact = False
                continue
            try:
                start, _ = to_exact(raw.get("start", [0, 1]), ticks_par_noire)
            except ValidationFailed as exc:
                pertes[f"temps:{raw.get('id')}"] = Perte(
                    champ="start/duration", raison=str(exc), cible="legacy"
                )
                exact = False
                continue
            duration_unknown = raw.get("duration") is None
            duration: Fraction | None = None
            if not duration_unknown:
                try:
                    duration, _ = to_exact(raw.get("duration"), ticks_par_noire)
                except ValidationFailed as exc:
                    pertes[f"temps:{raw.get('id')}"] = Perte(
                        champ="start/duration", raison=str(exc), cible="legacy"
                    )
                    exact = False
                    continue
            item: dict[str, Any] = {
                "id": str(raw.get("id", "")),
                "pitch": int(raw.get("pitch", 0)),
                "start": float(start),
                "voice": str(raw.get("voice", "")),
            }
            if duration_unknown:
                pertes[f"duree_inconnue:{raw.get('id')}"] = Perte(
                    champ="duration", raison="duree inconnue : aucun zero invente a l'export",
                    cible="legacy", evenements=(str(raw.get("id", "")),),
                )
                exact = False
            else:
                assert duration is not None
                item["dur"] = float(duration)
            if Fraction(float(start)) != start or (
                duration is not None and Fraction(float(duration)) != duration
            ):
                pertes[f"flottant:{raw.get('id')}"] = Perte(
                    champ="start/dur",
                    raison="fraction non representable exactement en float legacy",
                    cible="legacy", evenements=(str(raw.get("id", "")),),
                )
                exact = False
            if "velocity" in raw:
                item["velocity"] = raw["velocity"]
            for key in raw:
                if key not in ("id", "pitch", "start", "duration", "voice", "velocity", "clock_id", "source",
                               "source_channel", "derived_from", "spelling", DUREE_INCONNUE, VOIX_INCONNUE,
                               GRAPHIE_INCONNUE):
                    pertes[f"champ:{key}"] = Perte(
                        champ=str(key),
                        raison="champ canonique non representable dans la forme legacy",
                        cible="legacy",
                    )
            for key in ("clock_id", "source", "source_channel", "derived_from", "spelling",
                        DUREE_INCONNUE, VOIX_INCONNUE, GRAPHIE_INCONNUE):
                if key in raw:
                    pertes[f"champ:{key}"] = Perte(
                        champ=key,
                        raison="champ canonique non representable dans la forme legacy",
                        cible="legacy",
                    )
            events.append(item)

    report = RapportConversion(
        sens="export",
        source=document.document_id if document else "",
        entrees=entries,
        produits=len(events),
        pertes=tuple(pertes[k] for k in sorted(pertes)),
        rejets=(),
        exact=exact,
    )
    return events, report


def midi_file_bytes(
    document: MusicalDocument | None,
    *,
    horloge_attendue: str = DEFAULT_CLOCK,
    parties: Sequence[Mapping[str, Any]] | None = None,
) -> tuple[bytes, RapportConversion]:
    """Ecrit les notes representables en fichier SMF (pertes declarees).

    Sans ``parties`` : chemin historique inchange, SMF type 0 sur une piste,
    canal source ou 0, aucun ``program_change``. La signature metrique et le
    tempo du document ne sont restitues que s'ils figurent explicitement
    dans le payload (``meter`` / ``tempo_bpm``) ; sinon leur absence est une
    perte declaree.

    Avec ``parties`` declarees (chantier 46, additif) : SMF type 1, une
    piste par partie declaree resolue, un ``program_change`` GM en tete de
    piste (programme declare explicite, ou ``instrument_key`` via la table
    unique ``anamu.midi_programs``), nom de piste declare, notes de la
    partie triees par ticks sans quantisation. Aucun programme n'est deduit
    d'un canal ou d'un nom de piste : la source est uniquement la
    declaration de parties. Tout evenement hors partie, partie sans
    programme GM, percussion non allouee ou au-dela de 15 parties est
    refuse et declare (voir :func:`export_midi_notes`) ; jamais quantifie
    ni invente, jamais de programme par defaut silencieux.
    """
    import io

    import mido

    notes, report = export_midi_notes(
        document, horloge_attendue=horloge_attendue, parties=parties)
    pertes = {f"midi:{p.champ}:{i}": p for i, p in enumerate(report.pertes)}
    ppq = report.ticks_par_noire
    meter = (document.payload.get("meter") if document is not None else None) or {}
    num = meter.get("numerator") if isinstance(meter, Mapping) else None
    den = meter.get("denominator") if isinstance(meter, Mapping) else None
    has_meter = isinstance(num, int) and isinstance(den, int) and num > 0 and den > 0
    tempo_bpm = document.payload.get("tempo_bpm") if document is not None else None
    has_tempo = isinstance(tempo_bpm, (int, float)) and not isinstance(tempo_bpm, bool) and tempo_bpm > 0
    meter_change_ticks: list[tuple[int, int, int]] = []
    _raw_changes = meter.get("meter_changes") if isinstance(meter, Mapping) else None
    if isinstance(_raw_changes, (list, tuple)):
        from fractions import Fraction as _Fraction

        for _chg in _raw_changes:
            if not isinstance(_chg, Mapping):
                continue
            _sq = _chg.get("start_quarters")
            _cn, _cd = _chg.get("numerator"), _chg.get("denominator")
            if not (isinstance(_cn, int) and isinstance(_cd, int) and _cn > 0 and _cd > 0):
                continue
            try:
                _tick_frac = _Fraction(int(_sq[0]), int(_sq[1])) * int(ppq) \
                    if isinstance(_sq, (list, tuple)) and len(_sq) == 2 else None
            except (TypeError, ValueError, ZeroDivisionError):
                _tick_frac = None
            if _tick_frac is None or _tick_frac.denominator != 1:
                pertes[f"midi:meter_change:{_chg.get('section_id')}"] = Perte(
                    champ="meter_change",
                    raison=f"changement de metre {_chg!r} non entier en ticks "
                           f"(ppq={ppq}) : non ecrit au MIDI, absence declaree",
                    cible="midi")
                continue
            _tick = int(_tick_frac)
            if _tick > 0:
                meter_change_ticks.append((_tick, _cn, _cd))

    def _write_track_meta(track: Any) -> None:
        if has_meter:
            track.append(mido.MetaMessage(
                "time_signature", numerator=num, denominator=den, time=0))
        if has_tempo:
            track.append(mido.MetaMessage(
                "set_tempo", tempo=int(round(60_000_000 / float(tempo_bpm))), time=0))

    def _append_notes(track: Any, track_notes: list[dict[str, Any]]) -> None:
        timed: list[tuple[int, int, int, Any]] = []
        sequence = 0
        for note in track_notes:
            channel = note["channel"] if note["channel"] is not None else 0
            timed.append((note["onset_tick"], 1, sequence, mido.Message(
                "note_on", note=note["pitch"], velocity=note["velocity"],
                channel=channel, time=0)))
            sequence += 1
            timed.append((note["release_tick"], 0, sequence, mido.Message(
                "note_off", note=note["pitch"], velocity=64, channel=channel, time=0)))
            sequence += 1
        for _tick, _cn, _cd in meter_change_ticks:
            timed.append((_tick, -1, sequence, mido.MetaMessage(
                "time_signature", numerator=_cn, denominator=_cd, time=0)))
            sequence += 1
        timed.sort(key=lambda item: (item[0], item[1], item[2]))
        cursor = 0
        for tick, _order, _seq, message in timed:
            message.time = tick - cursor
            cursor = tick
            track.append(message)
        track.append(mido.MetaMessage("end_of_track", time=0))

    if parties is None:
        midi = mido.MidiFile(type=0, ticks_per_beat=ppq)
        track = mido.MidiTrack()
        midi.tracks.append(track)
        _write_track_meta(track)
        _append_notes(track, notes)
        if not has_meter:
            pertes["midi:meter"] = Perte(
                champ="meter",
                raison="metre absent du document : aucune signature metrique ecrite au MIDI, "
                "absence declaree (aucun 4/4 invente)",
                cible="midi",
            )
    else:
        if not has_meter:
            pertes["midi:meter"] = Perte(
                champ="meter",
                raison="metre absent du document : aucune signature metrique ecrite au MIDI, "
                "absence declaree (aucun 4/4 invente)",
                cible="midi",
            )
        _ignored: dict[str, Perte] = {}
        resolved, _parts_exact = _resolve_declared_parts(parties, _ignored)
        midi = mido.MidiFile(type=1, ticks_per_beat=ppq)
        by_part: dict[str, list[dict[str, Any]]] = {}
        for note in notes:
            by_part.setdefault(str(note.get("part_id", "")), []).append(note)
        if not resolved:
            track = mido.MidiTrack()
            _write_track_meta(track)
            track.append(mido.MetaMessage("end_of_track", time=0))
            midi.tracks.append(track)
        for part in resolved:
            track = mido.MidiTrack()
            midi.tracks.append(track)
            track.append(mido.MetaMessage("track_name", name=part["nom"], time=0))
            _write_track_meta(track)
            if not part.get("percussion"):
                track.append(mido.Message(
                    "program_change", program=part["programme"],
                    channel=part["canal"], time=0))
            _append_notes(track, by_part.get(part["part_id"], []))
    buffer = io.BytesIO()
    midi.save(file=buffer)
    ordered = tuple(pertes[k] for k in sorted(pertes))
    return buffer.getvalue(), RapportConversion(
        sens="export_midi_fichier", source=report.source, entrees=report.entrees,
        produits=report.produits, pertes=ordered, rejets=report.rejets,
        horloge=report.horloge, ticks_par_noire=ppq, exact=report.exact,
    )

_NATURAL_PC = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}

#: duree en noires -> (type MusicXML, nombre de points) supportes a l'export.
_MUSICXML_TYPES: dict[Fraction, tuple[str, int]] = {
    Fraction(4): ("whole", 0),
    Fraction(3): ("half", 1),
    Fraction(2): ("half", 0),
    Fraction(3, 2): ("quarter", 1),
    Fraction(1): ("quarter", 0),
    Fraction(3, 4): ("eighth", 1),
    Fraction(1, 2): ("eighth", 0),
    Fraction(1, 4): ("16th", 0),
    Fraction(1, 8): ("32nd", 0),
}


def _musicxml_spelling(
    spelling: Any, pitch: int
) -> tuple[str, int, int] | None:
    """(step, alter, octave) exacts depuis graphie + hauteur MIDI ; None sinon."""
    if not isinstance(spelling, str) or not spelling:
        return None
    step = spelling[0].upper()
    if step not in _NATURAL_PC or step != spelling[0]:
        return None
    suffix = spelling[1:]
    alter = 0
    for char in suffix:
        if char == "#":
            alter += 1
        elif char == "b":
            alter -= 1
        elif char.isdigit():
            continue
        else:
            return None
    remainder = pitch - _NATURAL_PC[step] - alter
    if remainder % 12 != 0:
        return None
    return step, alter, remainder // 12 - 1


def export_musicxml(
    document: MusicalDocument | None,
    *,
    horloge_attendue: str = DEFAULT_CLOCK,
) -> tuple[bytes, RapportConversion]:
    """Exporte un document canonique en MusicXML score-partwise borne.

    Une partie par voix declaree (soprano/alto/tenor/basse puis les autres
    par ordre alphabetique) ; aucune voix n'est deduite du canal. Seuls les
    evenements representables exactement sont ecrits : graphie connue et
    coherente avec la hauteur (step/alter/octave derives sans arrondi),
    duree connue sur la grille de divisions et de type simple ou pointe
    supporteuses, horloge attendue, evenement contenu dans une mesure
    (aucune liaison inter-mesures inventee). Tout evenement refuse est
    declare dans le rapport, jamais ecrit approximativement. Les silences
    de remplissage internes a une mesure sont une necessite de notation,
    pas une perte ; les evenements refuses laissent la mesure incomplete,
    ce qui est declare. L'armure et la clef ne sont pas ecrites (aucune
    table de tonalites dupliquee ici) : pertes declarees systematiques.
    Audition/interpretation : aucune.
    """
    import re as _re
    import xml.etree.ElementTree as ET

    pertes: dict[str, Perte] = {}

    def _perte(key: str, champ: str, raison: str, ids: tuple[str, ...] = ()) -> None:
        pertes[key] = Perte(champ=champ, raison=raison, cible="musicxml", evenements=ids)

    _perte("clef", "clef",
           "clef non ecrite : aucune decision de notation inventee")
    _perte("armure", "key_signature",
           "armure non ecrite : aucune table de tonalites dupliquee dans l'adaptateur")
    if document is None:
        _perte("document", "document", "document absent : partition vide declaree")
        root = ET.Element("score-partwise", {"version": "4.0"})
        ET.SubElement(root, "part-list")
        body = ET.tostring(root, encoding="utf-8", xml_declaration=True)
        return body, RapportConversion(
            sens="export_musicxml", source="", entrees=0, produits=0,
            pertes=tuple(pertes[k] for k in sorted(pertes)), horloge=horloge_attendue,
            exact=False,
        )

    ppq_raw = document.payload.get("ticks_per_quarter")
    ppq = ppq_raw if isinstance(ppq_raw, int) and ppq_raw > 0 else DEFAULT_TICKS_PER_QUARTER
    meter = document.payload.get("meter") if isinstance(document.payload.get("meter"), Mapping) else {}
    num = meter.get("numerator") if isinstance(meter, Mapping) else None
    den = meter.get("denominator") if isinstance(meter, Mapping) else None
    if not (isinstance(num, int) and isinstance(den, int) and num > 0 and den > 0):
        _perte("metre", "meter",
               "metre absent du document : 4/4 suppose declare, jamais presente comme lu")
        num, den = 4, 4
    bar_quarters = Fraction(num * 4, den)
    raw_events = document.payload.get("events") or ()
    entries = len(raw_events)
    exact = True
    by_voice: dict[str, list[tuple[Fraction, Fraction, int, str, Any]]] = {}
    for raw in raw_events:
        if not isinstance(raw, Mapping):
            _perte(f"evenement:{len(pertes)}", "events",
                   "evenement non structure : refuse, jamais interprete")
            exact = False
            continue
        event_id = str(raw.get("id", ""))
        clock = str(raw.get("clock_id") or horloge_attendue)
        if clock != horloge_attendue:
            _perte(f"horloge:{event_id}", "clock_id",
                   f"horloge {clock!r} differente de {horloge_attendue!r} sans TimeMap : refuse",
                   (event_id,) if event_id else ())
            exact = False
            continue
        pitch = raw.get("pitch")
        if not isinstance(pitch, int) or isinstance(pitch, bool) or not 0 <= pitch <= 127:
            _perte(f"hauteur:{event_id}", "pitch", "hauteur invalide : refuse",
                   (event_id,) if event_id else ())
            exact = False
            continue
        spelled = _musicxml_spelling(raw.get("spelling"), int(pitch))
        if spelled is None:
            _perte(f"graphie:{event_id}", "spelling",
                   "graphie inconnue ou incoherente avec la hauteur : refuse, "
                   "aucune lettre inventee depuis le seul MIDI",
                   (event_id,) if event_id else ())
            exact = False
            continue
        if raw.get("duration") is None:
            _perte(f"duree:{event_id}", "duration",
                   "duree inconnue : refuse, aucune duree inventee",
                   (event_id,) if event_id else ())
            exact = False
            continue
        try:
            start, _ = to_exact(raw.get("start", [0, 1]), ppq)
            duration, _ = to_exact(raw.get("duration"), ppq)
        except ValidationFailed:
            _perte(f"temps:{event_id}", "start/duration", "temps illisible : refuse",
                   (event_id,) if event_id else ())
            exact = False
            continue
        if start < 0 or duration <= 0 or (duration * ppq).denominator != 1 \
                or duration not in _MUSICXML_TYPES:
            _perte(f"type:{event_id}", "duration",
                   "duree nulle, negative, hors grille ou de type non supporte : refuse, "
                   "jamais arrondie",
                   (event_id,) if event_id else ())
            exact = False
            continue
        measure_end = (int(start / bar_quarters) + 1) * bar_quarters
        if start + duration > measure_end:
            _perte(f"mesure:{event_id}", "measure",
                   "evenement traversant une mesure : refuse, aucune liaison inventee",
                   (event_id,) if event_id else ())
            exact = False
            continue
        voice = str(raw.get("voice") or UNKNOWN_VOICE)
        by_voice.setdefault(voice, []).append((start, duration, int(pitch), event_id, spelled))

    ordered_voices = [v for v in ("soprano", "alto", "tenor", "bass") if v in by_voice]
    ordered_voices += sorted(v for v in by_voice if v not in ("soprano", "alto", "tenor", "bass"))
    if not ordered_voices:
        ordered_voices = [UNKNOWN_VOICE]
        by_voice[UNKNOWN_VOICE] = []

    root = ET.Element("score-partwise", {"version": "4.0"})
    part_list = ET.SubElement(root, "part-list")
    part_ids: dict[str, str] = {}
    for index, voice in enumerate(ordered_voices, start=1):
        pid = f"P{index}"
        part_ids[voice] = pid
        score_part = ET.SubElement(part_list, "score-part", {"id": pid})
        ET.SubElement(score_part, "part-name").text = voice

    def _append_note(measure_el: Any, duration: Fraction, pitch_spelled: Any) -> None:
        note_el = ET.SubElement(measure_el, "note")
        if pitch_spelled is None:
            ET.SubElement(note_el, "rest")
        else:
            step, alter, octave = pitch_spelled
            pitch_el = ET.SubElement(note_el, "pitch")
            ET.SubElement(pitch_el, "step").text = step
            if alter:
                ET.SubElement(pitch_el, "alter").text = str(alter)
            ET.SubElement(pitch_el, "octave").text = str(octave)
        ET.SubElement(note_el, "duration").text = str(int(duration * ppq))
        type_name, dots = _MUSICXML_TYPES[duration]
        ET.SubElement(note_el, "type").text = type_name
        for _ in range(dots):
            ET.SubElement(note_el, "dot")

    def _append_rests(measure_el: Any, gap: Fraction) -> None:
        remaining = gap
        for chunk in (Fraction(4), Fraction(3), Fraction(2), Fraction(3, 2),
                      Fraction(1), Fraction(3, 4), Fraction(1, 2), Fraction(1, 4),
                      Fraction(1, 8)):
            while remaining >= chunk:
                _append_note(measure_el, chunk, None)
                remaining -= chunk
        if remaining:
            _perte(f"reste:{len(pertes)}", "rest",
                   "trou de mesure non representable en types simples : mesure incomplete declaree")

    produits = 0
    for voice in ordered_voices:
        part_el = ET.SubElement(root, "part", {"id": part_ids[voice]})
        events = sorted(by_voice[voice], key=lambda item: (item[0], item[2], item[3]))
        max_measures = 1
        for start, duration, _pitch, _eid, _sp in events:
            max_measures = max(max_measures, int(start / bar_quarters) + 1)
        # Mesures vides finales evitees : on n'ecrit que jusqu'a la derniere note.
        for measure_index in range(max_measures):
            measure_el = ET.SubElement(part_el, "measure", {"number": str(measure_index + 1)})
            if measure_index == 0:
                attributes = ET.SubElement(measure_el, "attributes")
                ET.SubElement(attributes, "divisions").text = str(ppq)
                time_el = ET.SubElement(attributes, "time")
                ET.SubElement(time_el, "beats").text = str(num)
                ET.SubElement(time_el, "beat-type").text = str(den)
            measure_start = measure_index * bar_quarters
            cursor = measure_start
            measure_end = measure_start + bar_quarters
            for start, duration, _pitch, _eid, spelled in events:
                if not (measure_start <= start < measure_end):
                    continue
                if start < cursor:
                    _perte(f"chevauchement:{_eid}", "measure",
                           "attaque avant la fin de la note precedente dans la meme voix : "
                           "refusee a l'ecriture, jamais decalee",
                           (_eid,) if _eid else ())
                    exact = False
                    continue
                if start > cursor:
                    _append_rests(measure_el, start - cursor)
                _append_note(measure_el, duration, spelled)
                cursor = start + duration
                produits += 1
            if cursor < measure_end and measure_index == max_measures - 1:
                _append_rests(measure_el, measure_end - cursor)
    body = ET.tostring(root, encoding="utf-8", xml_declaration=True)
    report = RapportConversion(
        sens="export_musicxml", source=document.document_id, entrees=entries,
        produits=produits, pertes=tuple(pertes[k] for k in sorted(pertes)),
        horloge=horloge_attendue, ticks_par_noire=ppq, exact=exact,
    )
    return body, report


__all__ = [
    "DEFAULT_CLOCK",
    "DEFAULT_TICKS_PER_QUARTER",
    "DUREE_INCONNUE",
    "GRAPHIE_INCONNUE",
    "KNOWN_LEGACY_FIELDS",
    "Perte",
    "RapportConversion",
    "Rejet",
    "UNKNOWN_CLOCK",
    "UNKNOWN_SPELLING",
    "UNKNOWN_VOICE",
    "VOIX_INCONNUE",
    "document_to_tonal_chords",
    "export_legacy",
    "export_midi_notes",
    "export_musicxml",
    "import_legacy",
    "midi_file_bytes",
    "to_exact",
]