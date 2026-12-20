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


def export_midi_notes(
    document: MusicalDocument | None,
    *,
    ticks_par_noire: int | None = None,
    horloge_attendue: str = DEFAULT_CLOCK,
) -> tuple[list[dict[str, Any]], RapportConversion]:
    """Retour borne document -> evenements note-on/note-off (contrat MIDI).

    Chaque evenement representable (hauteur valide, temps sur la grille,
    duree connue, horloge attendue) devient un couple note-on/note-off en
    ticks entiers ; aucune quantisation silencieuse : tout evenement hors
    grille, a duree inconnue, a horloge differente ou a hauteur invalide est
    refuse et declare dans le rapport, jamais arrondi ni invente. Le canal
    d'origine est conserve quand il est connu ; aucun canal n'est invente et
    aucune voix n'est deduite du canal ou de la graphie.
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
    "import_legacy",
    "to_exact",
]