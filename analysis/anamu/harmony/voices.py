"""Réalisation à quatre voix et conduite — C03 (D02).

Construit des réalisations SATB (numéros MIDI) de chiffrages et contrôle la
conduite entre deux accords successifs, en particulier la **préparation de V**
(ii/IV/napolitaine -> V) et la résolution V -> I. Les règles sont celles de la
pratique courante ; dures et conventionnelles restent séparées :

- **violations** (dures) : quintes/octaves parallèles, sensible non résolue
  vers la tonique dans V -> I (voix aiguës), croisement de voix, notes
  caractéristiques de la sixte augmentée (b6, #4) non résolues sur 5,
  suspensions 6-5 / 4-3 de l'accord d'attente I6/4 -> V non résolues par pas
  descendant, altérations des dominantes jazz non résolues selon la
  convention déclarée plus bas (b9 sans descente vers 5, sus4 sans 4→3) ;
- **avertissements** (conventions) : doublure de la sensible, napolitaine dont
  la tierce n'est pas doublée, résolution de b2 hors du duo classique
  (3e diminuée vers la sensible, ou demi-ton chromatique vers 2), italienne
  dont 1̂ n'est pas la note doublée, quintes/octaves directes entre soprano
  et basse (arrivée par mouvement similaire sur une consonnance parfaite
  nouvelle ; rigueur déclarée pour les voix extrêmes, paires intérieures
  non signalées, quinte diminuée -> parfaite tolérée non signalée),
  #9 de dominante altérée ne suivant pas son geste déclaré (descente d'un
  demi-ton vers la 9 naturelle ; couleur jazz souple, donc avertissement).

Limites déclarées : pas de registre instrumental (C05), pas de rythme,
énumération bornée (`limit`) et déterministe. Les **notes étrangères libres**
(appoggiature résolue par pas descendant, broderie revenant au même ton
d'accord) sont admises à la voix supérieure verrouillée sous les conventions
décrites plus bas (`classify_foreign_tone`, `check_foreign_resolutions`) ;
les notes de passage non classées restent hors périmètre — faute de rôle
attesté, elles donnent le tuple vide plutôt qu'une harmonisation fabriquée.
La **double suspension 6-5/4-3** de l'accord d'attente I6/4 -> V est contrôlée
dans `check_voice_leading` : elle est **préparée** par construction, les tons
porteurs (sixte et quarte au-dessus de la basse) étant des tons de l'accord
d'attente ; seule leur résolution descendante par pas est exigée.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from enum import Enum
from typing import Sequence

from anamu.harmony.chords import ALTERED_DOMINANTS, Quality, RomanChord, realize
from anamu.harmony.functions import (
    HarmonyFunction,
    describes_dominant,
    function_of,
    is_cadential_64,
    is_neapolitan,
)
from anamu.harmony.pitch import Key, pc

#: registres MIDI des quatre voix (C3 = 48)
BASS_RANGE: tuple[int, int] = (40, 57)
TENOR_RANGE: tuple[int, int] = (48, 62)
ALTO_RANGE: tuple[int, int] = (55, 69)
SOPRANO_RANGE: tuple[int, int] = (60, 79)

#: espacement maximal entre voix adjacentes (demi-tons)
MAX_ADJACENT_SPAN = 12


@dataclass(frozen=True, slots=True)
class Voicing:
    """Réalisation SATB : numéros MIDI (do central = 60)."""

    soprano: int
    alto: int
    tenor: int
    bass: int

    def __post_init__(self) -> None:
        for name in ("soprano", "alto", "tenor", "bass"):
            value = int(getattr(self, name))
            if not 0 <= value <= 127:
                raise ValueError(f"{name} hors registre MIDI: {value}")

    @property
    def parts(self) -> tuple[int, int, int, int]:
        return (self.soprano, self.alto, self.tenor, self.bass)

    @property
    def pcs(self) -> tuple[int, int, int, int]:
        return tuple(pc(p) for p in self.parts)  # type: ignore[return-value]

    def to_dict(self) -> dict[str, int]:
        return {"soprano": self.soprano, "alto": self.alto, "tenor": self.tenor, "bass": self.bass}


@dataclass(frozen=True, slots=True)
class VoiceCheck:
    """Résultat du contrôle de conduite entre deux réalisations."""

    violations: tuple[str, ...]
    warnings: tuple[str, ...]

    @property
    def ok(self) -> bool:
        return not self.violations

    def to_dict(self) -> dict[str, object]:
        return {"ok": self.ok, "violations": list(self.violations), "warnings": list(self.warnings)}


class ForeignToneKind(str, Enum):
    """Rôle d'une hauteur mélodique étrangère à son accord porté.

    - `CHORD_TONE` : la hauteur est un ton d'accord (comportement historique,
      inchangé) ;
    - `APPOGGIATURA` : note étrangère nouvellement attaquée — abordée par saut
      ou par pas — résolue par **pas descendant** vers un ton d'accord ;
    - `NEIGHBOR` (broderie) : pas hors d'un ton d'accord puis retour par pas
      au **même** ton d'accord ;
    - `UNCLASSIFIED` : aucune des deux lectures libres ne s'applique ; la
      note n'est pas admise comme libre (notes de passage non classées,
      hauteurs sans contexte ; les suspensions 6-5/4-3 relèvent de
      `check_voice_leading`, leurs tons porteurs étant des tons de l'accord
      d'attente).
    """

    CHORD_TONE = "chord_tone"
    APPOGGIATURA = "appoggiatura"
    NEIGHBOR = "neighbor"
    UNCLASSIFIED = "unclassified"


@dataclass(frozen=True, slots=True)
class ForeignTone:
    """Classification d'une hauteur mélodique à un pas donné.

    `kind` est le rôle retenu ; `resolved_to` est l'index du pas de résolution
    (appoggiature) ou de retour (broderie), `anchor` la classe de hauteur du
    ton d'accord d'appui. Pour un ton d'accord ou une hauteur non classée,
    `resolved_to`/`anchor` sont vides.
    """

    index: int
    pitch: int
    kind: ForeignToneKind
    chord_pcs: tuple[int, ...]
    resolved_to: int | None = None
    anchor: int | None = None

    @property
    def is_chord_tone(self) -> bool:
        return self.kind is ForeignToneKind.CHORD_TONE

    @property
    def is_free(self) -> bool:
        return self.kind in (ForeignToneKind.APPOGGIATURA, ForeignToneKind.NEIGHBOR)

    def to_dict(self) -> dict[str, object]:
        return {
            "index": self.index,
            "pitch": self.pitch,
            "kind": self.kind.value,
            "chord_pcs": list(self.chord_pcs),
            "resolved_to": self.resolved_to,
            "anchor": self.anchor,
        }


@dataclass(frozen=True, slots=True)
class VoiceLeading:
    """Paire (accord A, accord B) avec son contrôle de conduite."""

    first: Voicing
    second: Voicing
    check: VoiceCheck

    def to_dict(self) -> dict[str, object]:
        return {
            "first": self.first.to_dict(),
            "second": self.second.to_dict(),
            "check": self.check.to_dict(),
        }


def _pitches_in(pitch_class: int, span: tuple[int, int]) -> tuple[int, ...]:
    return tuple(p for p in range(span[0], span[1] + 1) if pc(p) == pc(pitch_class))


def _covers(tones: tuple[int, ...], pcs: tuple[int, ...]) -> bool:
    return set(tones) <= set(pcs)


def voicings_for(
    roman: RomanChord,
    key: Key,
    *,
    limit: int = 64,
    soprano: int | None = None,
) -> tuple[Voicing, ...]:
    """Réalisations SATB d'un chiffrage, ordre déterministe, bornées à `limit`.

    La basse porte le degré du renversement ; les voix aiguës couvrent tous les
    degrés de l'accord, sans croisement, dans un espacement raisonnable. Les
    réalisations les plus compactes (faible étendue) passent en premier. Si
    `soprano` (numéro MIDI) est donné, seules les réalisations portant cette
    hauteur à la voix supérieure sont retournées.
    """
    chord = realize(roman, key)
    tones = chord.pcs
    results: list[Voicing] = []
    hard_cap = 5000

    for bass in _pitches_in(chord.bass_pc, BASS_RANGE):
        for tenor_pc in tones:
            for alto_pc in tones:
                for sop_pc in tones:
                    if soprano is not None and pc(sop_pc) != pc(int(soprano)):
                        continue
                    if not _covers(tones, (sop_pc, alto_pc, tenor_pc, chord.bass_pc)):
                        continue
                    for tenor in _pitches_in(tenor_pc, TENOR_RANGE):
                        if tenor < bass:
                            continue
                        for alto in _pitches_in(alto_pc, ALTO_RANGE):
                            if alto < tenor or alto - tenor > MAX_ADJACENT_SPAN:
                                continue
                            for sop in _pitches_in(sop_pc, SOPRANO_RANGE):
                                if soprano is not None and sop != int(soprano):
                                    continue
                                if sop < alto or sop - alto > MAX_ADJACENT_SPAN:
                                    continue
                                if tenor - bass > MAX_ADJACENT_SPAN + 7:
                                    continue
                                results.append(Voicing(sop, alto, tenor, bass))
                                if len(results) >= hard_cap:
                                    break

    results.sort(key=lambda v: (max(v.parts) - min(v.parts), v.parts))
    return tuple(results[:limit])


# --------------------------------------------------------------------------- #
# Notes étrangères libres : appoggiature et broderie (voix supérieure)
# --------------------------------------------------------------------------- #
#
# Conventions déclarées (mélodie verrouillée, hauteurs MIDI, pas = 1 ou 2
# demi-tons — un pas est un mouvement conjoint, chromatique ou diatonique) :
#
# - **appoggiature** : hauteur hors des tons de son accord, abordée depuis le
#   pas précédent par saut **ou** par pas (l'approche libre ne classe pas à
#   elle seule), puis résolution par **pas descendant** vers un ton d'accord
#   du pas suivant (accord porté au pas de résolution, qui peut différer).
#   Sans pas précédent, l'appoggiature n'est pas attestée : non classée.
# - **broderie** : hauteur hors des tons de son accord, abordée par pas depuis
#   un ton d'accord, puis retour par pas au **même** ton d'accord au pas
#   suivant (même classe de hauteur).
#
# Une hauteur étrangère qui ne satisfait ni l'une ni l'autre — note de passage
# non classée faute de rôle attesté, hauteur isolée sans contexte — est
# `UNCLASSIFIED` et n'est jamais admise. Les tons porteurs de suspension
# 6-5/4-3 sont des tons de l'accord d'attente : ils relèvent de
# `check_voice_leading`, non de cette classification.
# Le rythme (accent, durée) n'est pas lu : il n'appartient pas à cette entrée.

#: mouvement conjoint maximal, en demi-tons (pas chromatique ou diatonique)
MAX_STEP_SEMITONES = 2


def classify_foreign_tones(
    key: Key,
    melody: Sequence[int],
    romans: Sequence[RomanChord],
) -> tuple[ForeignTone, ...]:
    """Classe chaque hauteur de `melody` contre l'accord porté à son pas.

    Un ton d'accord est `CHORD_TONE`. Une hauteur étrangère est
    `APPOGGIATURA` si elle est résolue par pas descendant vers un ton
    d'accord au pas suivant (approche par saut ou par pas exigée) et
    `NEIGHBOR` (broderie) si elle est abordée par pas depuis un ton d'accord
    et revient par pas au même ton d'accord. Sinon : `UNCLASSIFIED`.
    """
    pitches = tuple(int(p) for p in melody)
    chords = tuple(realize(roman, key) for roman in romans)
    if len(pitches) != len(chords):
        raise ValueError(
            f"mélodie ({len(pitches)}) et suite ({len(chords)}) de longueurs différentes"
        )
    tones: list[ForeignTone] = []
    for index, (pitch, chord) in enumerate(zip(pitches, chords)):
        chord_pcs = chord.pcs
        if pc(pitch) in chord_pcs:
            tones.append(ForeignTone(index, pitch, ForeignToneKind.CHORD_TONE, chord_pcs))
            continue
        previous = pitches[index - 1] if index > 0 else None
        following = pitches[index + 1] if index + 1 < len(pitches) else None
        approached_from_chord_tone = (
            previous is not None
            and abs(pitch - previous) <= MAX_STEP_SEMITONES
            and pc(previous) in chords[index - 1].pcs
        )
        if (
            following is not None
            and approached_from_chord_tone
            and abs(following - pitch) <= MAX_STEP_SEMITONES
            and following == previous
        ):
            tones.append(
                ForeignTone(
                    index,
                    pitch,
                    ForeignToneKind.NEIGHBOR,
                    chord_pcs,
                    resolved_to=index + 1,
                    anchor=pc(previous),
                )
            )
            continue
        if (
            previous is not None
            and previous != pitch
            and following is not None
            and 0 < pitch - following <= MAX_STEP_SEMITONES
            and pc(following) in chords[index + 1].pcs
        ):
            tones.append(
                ForeignTone(
                    index,
                    pitch,
                    ForeignToneKind.APPOGGIATURA,
                    chord_pcs,
                    resolved_to=index + 1,
                    anchor=pc(following),
                )
            )
            continue
        tones.append(ForeignTone(index, pitch, ForeignToneKind.UNCLASSIFIED, chord_pcs))
    return tuple(tones)


def classify_foreign_tone(
    key: Key,
    melody: Sequence[int],
    romans: Sequence[RomanChord],
    index: int,
) -> ForeignTone:
    """Classification d'une seule hauteur (voir `classify_foreign_tones`)."""
    classification = classify_foreign_tones(key, melody, romans)
    if not 0 <= index < len(classification):
        raise IndexError(f"index hors mélodie : {index}")
    return classification[index]


def foreign_voicings_for(
    roman: RomanChord,
    key: Key,
    *,
    soprano: int,
    limit: int = 256,
) -> tuple[Voicing, ...]:
    """Réalisations portant une soprano **étrangère** classée libre.

    L'accord porté reste intégralement couvert par alto/ténor/basse (la
    soprano étrangère n'ajoute aucun ton d'accord) ; basse, registres et
    espacements sont ceux de `voicings_for`. Ordre et borne identiques.
    """
    chord = realize(roman, key)
    if pc(int(soprano)) in chord.pcs:
        return ()
    results: list[Voicing] = []
    hard_cap = 5000
    for bass in _pitches_in(chord.bass_pc, BASS_RANGE):
        for tenor_pc in chord.pcs:
            for alto_pc in chord.pcs:
                if not _covers(chord.pcs, (alto_pc, tenor_pc, chord.bass_pc)):
                    continue
                for tenor in _pitches_in(tenor_pc, TENOR_RANGE):
                    if tenor < bass:
                        continue
                    for alto in _pitches_in(alto_pc, ALTO_RANGE):
                        if alto < tenor or alto - tenor > MAX_ADJACENT_SPAN:
                            continue
                        if int(soprano) < alto or int(soprano) - alto > MAX_ADJACENT_SPAN:
                            continue
                        if tenor - bass > MAX_ADJACENT_SPAN + 7:
                            continue
                        results.append(Voicing(int(soprano), alto, tenor, bass))
                        if len(results) >= hard_cap:
                            break
    results.sort(key=lambda v: (max(v.parts) - min(v.parts), v.parts))
    return tuple(results[:limit])


def check_foreign_resolutions(
    first: Voicing,
    second: Voicing,
    key: Key,
    roman_first: RomanChord,
    roman_second: RomanChord,
    first_tone: ForeignTone | None = None,
    previous_pitch: int | None = None,
) -> VoiceCheck:
    """Contrôle la résolution soprano d'une note étrangère libre (pas i -> i+1).

    Conventions déclarées :
    - appoggiature non résolue par pas descendant vers un ton d'accord :
      **violation dure** ;
    - broderie qui ne revient pas par pas au même ton d'accord :
      **avertissement** (convention) — la lecture libre n'est plus acquise,
      mais la conduite des autres voix reste jugeable.

    Le rôle (appoggiature ou broderie) se lit dans le contexte amont :
    `first_tone` est la classification du pas `first` (voir
    `classify_foreign_tones`) et `previous_pitch` la hauteur soprano
    précédente. Sans contexte (`first_tone=None`), la paire seule est lue :
    une descente par pas vers un ton d'accord satisfait la résolution
    qu'attend une appoggiature ; tout autre pas vers un ton d'accord est un
    avertissement de convention, et l'absence de pas descendant vers un ton
    d'accord est la violation dure de l'appoggiature. Un pas entre deux tons
    d'accord est sans objet (retour vide).
    """
    chord_first = realize(roman_first, key)
    if pc(first.soprano) in chord_first.pcs:
        return VoiceCheck((), ())
    chord_second = realize(roman_second, key)
    down_step_to_chord = (
        0 < first.soprano - second.soprano <= MAX_STEP_SEMITONES
        and pc(second.soprano) in chord_second.pcs
    )
    step_to_chord = (
        abs(second.soprano - first.soprano) <= MAX_STEP_SEMITONES
        and second.soprano != first.soprano
        and pc(second.soprano) in chord_second.pcs
    )
    kind = first_tone.kind if first_tone is not None else None
    if kind is ForeignToneKind.APPOGGIATURA:
        if down_step_to_chord:
            return VoiceCheck((), ())
        return VoiceCheck(("appoggiature non résolue par pas descendant",), ())
    if kind is ForeignToneKind.NEIGHBOR:
        returned = (
            first_tone is not None
            and first_tone.anchor is not None
            and pc(second.soprano) == first_tone.anchor
            and abs(second.soprano - first.soprano) <= MAX_STEP_SEMITONES
            and second.soprano != first.soprano
            and pc(second.soprano) in chord_second.pcs
            and (previous_pitch is None or second.soprano == previous_pitch)
        )
        if returned:
            return VoiceCheck((), ())
        return VoiceCheck(
            (),
            (
                "broderie ne revenant pas au même ton d'accord "
                "(convention : lecture libre non acquise)",
            ),
        )
    if kind is ForeignToneKind.CHORD_TONE:
        return VoiceCheck((), ())
    if first_tone is not None:
        return VoiceCheck(("appoggiature non résolue par pas descendant",), ())
    if down_step_to_chord:
        return VoiceCheck((), ())
    if step_to_chord:
        return VoiceCheck(
            (),
            (
                "note étrangère libre : retour non descendant, lecture broderie "
                "à confirmer par le pas précédent",
            ),
        )
    return VoiceCheck(("appoggiature non résolue par pas descendant",), ())


# --------------------------------------------------------------------------- #
# Diagnostic d'un blocage (arbitrage local): cause nommée + alternatives closes
# --------------------------------------------------------------------------- #
#
# `voicings_for` garde son contrat historique (tuple, vide si impossible).
# Quand il est vide, `diagnose_voicings` nomme la contrainte fautive —
# hauteur verrouillée hors des tons d'accord, tessiture, espacement ou
# couverture des degrés — et propose, le cas échéant, des alternatives
# **closes** : autres réalisations dans les registres actuels (même verrou,
# autre renversement) ou verrou relâché **signalé comme tel**. Une alternative
# n'est jamais présentée comme la réalisation stricte demandée, et aucune
# harmonisation partielle n'est présentée comme complète.

#: voix verrouillables (`voicings_for` ne verrouille que `soprano` ; les autres
#: noms existent pour les diagnostics des couches qui les verrouillent)
LOCKABLE_VOICES: tuple[str, ...] = ("soprano", "alto", "tenor", "bass")

#: registres actuels par voix (aucune tessiture personnalisée, chantier C05 hors périmètre)
VOICE_RANGES: dict[str, tuple[int, int]] = {
    "soprano": SOPRANO_RANGE,
    "alto": ALTO_RANGE,
    "tenor": TENOR_RANGE,
    "bass": BASS_RANGE,
}


@dataclass(frozen=True, slots=True)
class VoicingAlternative:
    """Alternative close à une demande bloquée, jamais une réalisation stricte.

    `kind` est `"same_lock"` (même verrou, autre renversement/voicing dans les
    registres actuels) ou `"lock_released"` (verrou relâché, signalé comme tel).
    `roman`/`voicing` satisfont les mêmes contrôles de réalisation
    (registres, couverture, espacement, croisement) que `voicings_for`.
    """

    kind: str
    roman: RomanChord
    voicing: Voicing
    lock_released: bool = False
    detail: str = ""

    def to_dict(self) -> dict[str, object]:
        return {
            "kind": self.kind,
            "roman": self.roman.label(),
            "voicing": self.voicing.to_dict(),
            "lock_released": self.lock_released,
            "detail": self.detail,
        }


@dataclass(frozen=True, slots=True)
class BlockageCause:
    """Cause nommée d'un blocage : contrainte fautive, voix et registre concernés."""

    kind: str
    voice: str
    detail: str
    lock: int | None = None
    chord_label: str = ""
    missing_pcs: tuple[int, ...] = ()

    def __str__(self) -> str:
        return self.detail

    def to_dict(self) -> dict[str, object]:
        return {
            "kind": self.kind,
            "voice": self.voice,
            "detail": self.detail,
            "lock": self.lock,
            "chord": self.chord_label,
            "missing_pcs": list(self.missing_pcs),
        }


@dataclass(frozen=True, slots=True)
class VoicingDiagnosis:
    """Diagnostic local : causes nommées + alternatives closes explicites."""

    roman: RomanChord
    strict: tuple[Voicing, ...]
    causes: tuple[BlockageCause, ...]
    alternatives: tuple[VoicingAlternative, ...]

    @property
    def blocked(self) -> bool:
        return not self.strict

    def to_dict(self) -> dict[str, object]:
        return {
            "roman": self.roman.label(),
            "strict": [v.to_dict() for v in self.strict],
            "causes": [c.to_dict() for c in self.causes],
            "alternatives": [a.to_dict() for a in self.alternatives],
        }


def _pitches_in_named(pitch_class: int, voice: str) -> tuple[int, ...]:
    return _pitches_in(pitch_class, VOICE_RANGES[voice])


def _spacing_candidate_exists(
    roman: RomanChord, key: Key, *, soprano: int | None
) -> bool:
    """True si un candidat respecte registres/couverture/croisement sans espacement."""
    chord = realize(roman, key)
    tones = chord.pcs
    for bass in _pitches_in(chord.bass_pc, BASS_RANGE):
        for tenor_pc in tones:
            for alto_pc in tones:
                for sop_pc in tones:
                    if soprano is not None and pc(sop_pc) != pc(int(soprano)):
                        continue
                    if not _covers(tones, (sop_pc, alto_pc, tenor_pc, chord.bass_pc)):
                        continue
                    for tenor in _pitches_in(tenor_pc, TENOR_RANGE):
                        if tenor < bass:
                            continue
                        for alto in _pitches_in(alto_pc, ALTO_RANGE):
                            if alto < tenor:
                                continue
                            for sop in _pitches_in(sop_pc, SOPRANO_RANGE):
                                if soprano is not None and sop != int(soprano):
                                    continue
                                if sop < alto:
                                    continue
                                return True
    return False


def _missing_tones_cause(
    roman: RomanChord, key: Key, *, soprano: int | None
) -> BlockageCause | None:
    """Couverture : ton(s) d'accord innablable(s) dans les registres actuels."""
    chord = realize(roman, key)
    tones = chord.pcs
    # place par défaut de chaque ton quand le soprano est verrouillé sur l'un d'eux
    reachable: set[int] = set()
    for bass_pc in (chord.bass_pc,):
        reachable.add(bass_pc)
    for tone in tones:
        for voice in ("tenor", "alto"):
            if _pitches_in_named(tone, voice):
                reachable.add(tone)
        if soprano is not None and pc(int(soprano)) == tone:
            reachable.add(tone)
        elif _pitches_in_named(tone, "soprano"):
            reachable.add(tone)
    missing = tuple(t for t in tones if t not in reachable)
    if missing:
        return BlockageCause(
            kind="degree_coverage",
            voice="soprano",
            detail=(
                f"couverture des degrés {roman.label()} : ton(s) de classe "
                f"{list(missing)} inatteignables dans les registres actuels"
            ),
            lock=soprano,
            chord_label=roman.label(),
            missing_pcs=missing,
        )
    return None


def diagnose_voicings(
    roman: RomanChord,
    key: Key,
    *,
    soprano: int | None = None,
    limit: int = 64,
    alternative_limit: int = 4,
) -> VoicingDiagnosis:
    """Diagnostique `voicings_for(roman, key, soprano=...)` sans en changer le contrat.

    Si la demande stricte aboutit, `causes` et `alternatives` sont vides.
    Sinon, nomme la cause fautive (verrou hors tons d'accord, tessiture
    d'une voix, espacement ou couverture des degrés) et expose des
    alternatives closes dans les registres actuels : même verrou avec un
    autre renversement (`kind="same_lock"`), puis verrou relâché signalé
    (`kind="lock_released"`, `lock_released=True`). Aucune alternative
    assouplie n'est présentée comme stricte.
    """
    strict = voicings_for(roman, key, soprano=soprano, limit=limit)
    if strict:
        return VoicingDiagnosis(roman=roman, strict=strict, causes=(), alternatives=())

    chord = realize(roman, key)
    tones = chord.pcs
    label = roman.label()
    causes: list[BlockageCause] = []
    alternatives: list[VoicingAlternative] = []

    def add_alt(kind: str, alt_roman: RomanChord, voicing: Voicing, **kw: object) -> None:
        if len(alternatives) >= alternative_limit:
            return
        alt = VoicingAlternative(kind=kind, roman=alt_roman, voicing=voicing, **kw)  # type: ignore[arg-type]
        if alt not in alternatives:
            alternatives.append(alt)

    if soprano is not None:
        pitch = int(soprano)
        sop_range = VOICE_RANGES["soprano"]
        if pc(pitch) not in tones:
            causes.append(
                BlockageCause(
                    kind="locked_pitch_not_in_chord",
                    voice="soprano",
                    lock=pitch,
                    chord_label=label,
                    detail=(
                        f"verrou soprano={pitch} (classe {pc(pitch)}) hors des tons "
                        f"de l'accord {label} (classes {list(tones)})"
                    ),
                )
            )
        elif not (sop_range[0] <= pitch <= sop_range[1]):
            causes.append(
                BlockageCause(
                    kind="range",
                    voice="soprano",
                    lock=pitch,
                    chord_label=label,
                    detail=(
                        f"verrou soprano={pitch} hors de la tessiture soprano "
                        f"{sop_range[0]}..{sop_range[1]}"
                    ),
                )
            )
        else:
            # ton d'accord dans la tessiture, mais aucune réalisation complète
            if _spacing_candidate_exists(roman, key, soprano=pitch):
                causes.append(
                    BlockageCause(
                        kind="spacing",
                        voice="soprano",
                        lock=pitch,
                        chord_label=label,
                        detail=(
                            f"espacement {label} avec soprano={pitch} : aucun voicing "
                            f"ne respecte l'espacement maximal {MAX_ADJACENT_SPAN} "
                            f"(tenor-bass <= {MAX_ADJACENT_SPAN + 7}) dans les registres actuels"
                        ),
                    )
                )
            cov = _missing_tones_cause(roman, key, soprano=pitch)
            if cov is not None:
                causes.append(cov)
            if not causes:
                causes.append(
                    BlockageCause(
                        kind="degree_coverage",
                        voice="soprano",
                        lock=pitch,
                        chord_label=label,
                        detail=(
                            f"couverture des degrés {label} avec soprano={pitch} : "
                            "aucune répartition des tons ne couvre l'accord "
                            "dans les registres/espacements actuels"
                        ),
                    )
                )
    else:
        if not voicings_for(roman, key, limit=1):
            if _spacing_candidate_exists(roman, key, soprano=None):
                causes.append(
                    BlockageCause(
                        kind="spacing",
                        voice="soprano",
                        chord_label=label,
                        detail=(
                            f"espacement {label} : aucun voicing ne respecte "
                            f"l'espacement maximal {MAX_ADJACENT_SPAN} dans les registres actuels"
                        ),
                    )
                )
            cov = _missing_tones_cause(roman, key, soprano=None)
            if cov is not None:
                causes.append(cov)
            if not causes:
                causes.append(
                    BlockageCause(
                        kind="degree_coverage",
                        voice="soprano",
                        chord_label=label,
                        detail=(
                            f"couverture des degrés {label} : aucune réalisation "
                            "dans les registres/espacements actuels"
                        ),
                    )
                )

    # --- alternatives closes, registres actuels, mêmes contrôles de réalisation ---
    if soprano is not None and pc(int(soprano)) in tones:
        # même verrou : autre renversement (même degré/altération/qualité)
        pitch = int(soprano)
        for inv in range(len(tones)):
            if inv == roman.inversion:
                continue
            alt_roman = replace(roman, inversion=inv)
            for voicing in voicings_for(alt_roman, key, soprano=pitch, limit=2):
                add_alt(
                    "same_lock",
                    alt_roman,
                    voicing,
                    detail=(
                        f"même verrou soprano={pitch}, renversement {alt_roman.label()}"
                    ),
                )
                break
            if len(alternatives) >= alternative_limit:
                break
    if soprano is not None:
        # verrou relâché : signalé comme tel, jamais présenté comme strict
        for voicing in voicings_for(roman, key, limit=2):
            add_alt(
                "lock_released",
                roman,
                voicing,
                lock_released=True,
                detail=(
                    f"verrou soprano={int(soprano)} relâché : soprano="
                    f"{voicing.soprano} (à ne pas confondre avec la réalisation stricte)"
                ),
            )
            break

    return VoicingDiagnosis(
        roman=roman, strict=(), causes=tuple(causes), alternatives=tuple(alternatives)
    )



# --------------------------------------------------------------------------- #
# Contrôle de conduite
# --------------------------------------------------------------------------- #

_INTERVAL_NAMES = {0: "unisson/octave", 7: "quinte"}


def _parallel_violations(a: Voicing, b: Voicing) -> list[str]:
    violations: list[str] = []
    names = ("soprano", "alto", "tenor", "bass")
    parts_a, parts_b = a.parts, b.parts
    for i in range(4):
        for j in range(i + 1, 4):
            moved_i = parts_a[i] != parts_b[i]
            moved_j = parts_a[j] != parts_b[j]
            if not (moved_i and moved_j):
                continue  # mouvement oblique/fé : pas de parallèle
            ic_a = (parts_a[i] - parts_a[j]) % 12
            ic_b = (parts_b[i] - parts_b[j]) % 12
            if ic_a in _INTERVAL_NAMES and ic_a == ic_b:
                violations.append(f"{_INTERVAL_NAMES[ic_a]} parallèles {names[i]}/{names[j]}")
    return violations


def _direct_perfect_warnings(a: Voicing, b: Voicing) -> list[str]:
    """Quinte/octave directe soprano/basse : avertissement de convention.

    Rigueur déclarée pour le couple de voix extrêmes : les deux voix se
    meuvent dans le même sens (mouvement similaire, ni contraire ni
    oblique) depuis une classe d'intervalle différente et arrivent ensemble
    sur une consonnance parfaite nouvelle (classe 0 : unisson/octave,
    classe 7 : quinte). Les paires intérieures ne sont pas signalées.
    Une arrivée déjà parallèle (même classe parfaite au départ) reste la
    violation dure de `_parallel_violations`, sans double signalement en
    directe. La quinte diminuée (classe 6) -> parfaite est tolérée selon
    l'usage déclaré et n'est pas signalée.
    """
    move_soprano = b.soprano - a.soprano
    move_bass = b.bass - a.bass
    if move_soprano == 0 or move_bass == 0:
        return []  # mouvement oblique (une voix tenue) : pas de directe
    if (move_soprano > 0) != (move_bass > 0):
        return []  # mouvement contraire : pas de directe
    ic_a = (a.soprano - a.bass) % 12
    ic_b = (b.soprano - b.bass) % 12
    if ic_b not in _INTERVAL_NAMES:
        return []  # arrivée sur tierce/sixte ou autre classe imparfaite
    if ic_a == ic_b:
        return []  # parallèle : violation dure déjà signalée, pas de doublon
    if ic_a == 6 and ic_b == 7:
        return []  # quinte diminuée -> parfaite : tolérée (usage déclaré)
    return [f"{_INTERVAL_NAMES[ic_b]} directe soprano/bass (mouvement similaire)"]


def _leading_tone_pc(key: Key) -> int:
    """Sensible : degré 7 du mode (relevé en mineur harmonique)."""
    return key.degree_pc(7, 1 if key.mode == "minor" else 0)


def check_voice_leading(
    a: Voicing,
    b: Voicing,
    key: Key,
    roman_a: RomanChord,
    roman_b: RomanChord,
) -> VoiceCheck:
    """Contrôle la conduite a -> b selon la fonction des deux accords."""
    violations = _parallel_violations(a, b)
    warnings: list[str] = _direct_perfect_warnings(a, b)

    # croisement / égalité entre voix adjacentes aiguës
    for upper, lower, label in (
        (a.alto, a.soprano, "alto/soprano"),
        (a.tenor, a.alto, "tenor/alto"),
        (b.alto, b.soprano, "alto/soprano"),
        (b.tenor, b.alto, "tenor/alto"),
    ):
        if upper > lower:
            violations.append(f"croisement de voix {label}")

    # sauts d'octave : admis en basse élargie, ailleurs convention de conduite
    for name, va, vb in (
        ("soprano", a.soprano, b.soprano),
        ("alto", a.alto, b.alto),
        ("tenor", a.tenor, b.tenor),
        ("bass", a.bass, b.bass),
    ):
        if abs(vb - va) > 12:
            warnings.append(f"saut de plus d'une octave en {name} ({va}->{vb})")

    tonic_pc = key.degree_pc(1)

    # V (ou vii) -> tonique : la sensible monte à la tonique
    # - voix supérieure : obligatoire (violation sinon) ;
    # - voix intérieures : la descente à la 5e est une liberté d'usage, avertie ;
    # - basse : descente à la 5e admise (V6 -> I), sinon avertissement.
    if describes_dominant(roman_a) and function_is_tonic(key, roman_b):
        sensitive = _leading_tone_pc(key)
        fifth = key.degree_pc(5)
        for name, va, vb in (
            ("soprano", a.soprano, b.soprano),
            ("alto", a.alto, b.alto),
            ("tenor", a.tenor, b.tenor),
        ):
            if pc(va) != sensitive or pc(vb) == tonic_pc:
                continue
            if name != "soprano" and pc(vb) == fifth:
                warnings.append(f"sensible descendue à la 5e en {name} (liberté d'usage)")
                continue
            violations.append(f"sensible non résolue en {name}")
        if pc(a.bass) == sensitive and pc(b.bass) != tonic_pc and pc(b.bass) != fifth:
            warnings.append("sensible à la basse résolue hors tonique/5e")

    # doublure de la sensible sur l'accord dominant
    if describes_dominant(roman_a):
        sensitive = _leading_tone_pc(key)
        count = sum(1 for p in a.parts if pc(p) == sensitive)
        if count > 1:
            warnings.append("sensible doublée sur l'accord dominant")

    # napolitaine : doublure de la tierce et conduite de b2
    if is_neapolitan(roman_a):
        chord_a = realize(roman_a, key)
        third = chord_a.bass_pc  # 1re inversion : la tierce est à la basse
        doubled = {p for p in a.pcs if a.pcs.count(p) > 1}
        if doubled and third not in doubled:
            warnings.append("napolitaine : la tierce n'est pas la note doublée")
        flat_two = key.degree_pc(2, -1)
        leading = _leading_tone_pc(key)
        second_degree = key.degree_pc(2)
        for name, va, vb in (
            ("soprano", a.soprano, b.soprano),
            ("alto", a.alto, b.alto),
            ("tenor", a.tenor, b.tenor),
            ("bass", a.bass, b.bass),
        ):
            if pc(va) != flat_two:
                continue
            if pc(vb) not in (leading, second_degree):
                warnings.append(f"b2 napolitaine résolue hors sensible/2e en {name}")

    # accord d'attente -> dominante : double suspension 6-5 / 4-3.
    # Sur I6/4, la sixte (tierce de l'accord d'attente) et la quarte (sa
    # fondamentale) sont des notes etrangeres a la dominante, au-dessus de la
    # basse 5 : elles doivent descendre par pas (1 ou 2 demi-tons) vers la
    # quinte (degre 2) ou la tierce (sensible) de V. La basse (5e degre,
    # commune tenue) est exclue. Toute autre conduite de ces voix est une
    # suspension non resolue : violation dure.
    if is_cadential_64(roman_a) and describes_dominant(roman_b):
        chord_a = realize(roman_a, key)
        sixte = chord_a.pcs[1]  # tierce de I6/4 : 6 au-dessus de la basse 5
        quarte = chord_a.pcs[0]  # fondamentale de I6/4 : 4 au-dessus de la basse 5
        cible_sixte = key.degree_pc(2)
        cible_quarte = _leading_tone_pc(key)
        for name, va, vb in (
            ("soprano", a.soprano, b.soprano),
            ("alto", a.alto, b.alto),
            ("tenor", a.tenor, b.tenor),
        ):
            if pc(va) == sixte and not (0 < va - vb <= 2 and pc(vb) == cible_sixte):
                violations.append(
                    f"suspension 6-5 non résolue par pas descendant en {name} ({va}->{vb})"
                )
            if pc(va) == quarte and not (0 < va - vb <= 2 and pc(vb) == cible_quarte):
                violations.append(
                    f"suspension 4-3 non résolue par pas descendant en {name} ({va}->{vb})"
                )

    # sixte augmentee : resolution caracteristique b6 -> 5 et #4 -> 5 (octave)
    if roman_a.is_augmented_sixth and (
        describes_dominant(roman_b) or is_cadential_64(roman_b)
    ):
        chord_a = realize(roman_a, key)
        lower = chord_a.root  # b6 (6 en mineur)
        upper = pc(chord_a.root + 10)  # #4
        fifth = key.degree_pc(5)
        for name, va, vb in (
            ("soprano", a.soprano, b.soprano),
            ("alto", a.alto, b.alto),
            ("tenor", a.tenor, b.tenor),
            ("bass", a.bass, b.bass),
        ):
            if pc(va) == lower and pc(vb) != fifth:
                violations.append(f"b6 de la sixte augmentée non résolue sur 5 en {name}")
            if pc(va) == upper and pc(vb) != fifth:
                violations.append(f"#4 de la sixte augmentée non résolue sur 5 en {name}")
        if roman_a.quality is Quality.ITA6:
            third = pc(chord_a.root + 4)  # 1̂ doublé par convention
            doubled = {p for p in a.pcs if a.pcs.count(p) > 1}
            if doubled and third not in doubled:
                warnings.append("sixte augmentée italienne : 1̂ n'est pas la note doublée")

    # dominantes alterees jazz : resolutions usuelles declarees.
    # Convention stricte de ce controleur SATB, declenchee quand l'accord
    # suivant est la cible attendue (tonique fonctionnelle, cible declaree
    # d'une dominante secondaire) ou la meme dominante revenue a sa tierce
    # majeure :
    # - b9 descend d'un demi-ton vers la fondamentale de la dominante
    #   (degre 5 de la tonalite pour V primaire, 5e de la cible sinon) ;
    # - sus4 descend d'un demi-ton 4->3, vers la tierce majeure de la
    #   dominante (la tenue en note commune vers I est donc signalee) ;
    # - #9 : geste declare = descente d'un demi-ton vers la 9 naturelle ;
    #   couleur jazz souple, signalee en avertissement seulement.
    # Toute autre conduite de la voix portant l'alteration est signalee.
    if roman_a.quality in ALTERED_DOMINANTS:
        chord_a = realize(roman_a, key)
        try:
            chord_b_root = realize(roman_b, key).root
        except (KeyError, ValueError):
            chord_b_root = None
        try:
            secondary_target = roman_a.function_degree if roman_a.secondary else None
        except (KeyError, ValueError):
            secondary_target = None
        vers_cible = (
            function_is_tonic(key, roman_b)
            or (
                secondary_target is not None
                and not roman_b.secondary
                and roman_b.degree == secondary_target
            )
            or (
                chord_b_root is not None
                and pc(chord_b_root) == pc(chord_a.root)
                and describes_dominant(roman_b)
            )
        )
        if vers_cible:
            root = chord_a.root
            if roman_a.quality is Quality.DOM7B9:
                alteration = pc(root + 13)
                cible = pc(root)
                etiquette = "b9 de la dominante altérée non résolue par descente vers 5"
            elif roman_a.quality is Quality.DOM7SUS4:
                alteration = pc(root + 5)
                cible = pc(root + 4)
                etiquette = "sus4 de la dominante altérée non résolue 4→3 par pas descendant"
            else:  # DOM7SHARP9
                alteration = pc(root + 15)
                cible = pc(root + 2)
                etiquette = None
            for name, va, vb in (
                ("soprano", a.soprano, b.soprano),
                ("alto", a.alto, b.alto),
                ("tenor", a.tenor, b.tenor),
                ("bass", a.bass, b.bass),
            ):
                if pc(va) != alteration or (va - vb == 1 and pc(vb) == cible):
                    continue
                if etiquette is not None:
                    violations.append(f"{etiquette} en {name} ({va}->{vb})")
                else:
                    warnings.append(
                        f"#9 de la dominante altérée non résolue par descente "
                        f"vers la 9 naturelle en {name} ({va}->{vb})"
                    )

    return VoiceCheck(violations=tuple(violations), warnings=tuple(warnings))


def function_is_tonic(key: Key, roman: RomanChord) -> bool:
    """Tonique fonctionnelle : degrés 1, 3, 6 (hors dominante secondaire)."""
    return function_of(roman) is HarmonyFunction.TONIC


def realize_pair(
    key: Key,
    roman_a: RomanChord,
    roman_b: RomanChord,
    *,
    limit: int = 32,
    strict: bool = True,
) -> tuple[VoiceLeading, ...]:
    """Réalisations de A vers B sans violation dure (ou tout si `strict=False`).

    Ordre stable : générations de `voicings_for` puis parcours des paires.
    """
    results: list[VoiceLeading] = []
    for first in voicings_for(roman_a, key):
        for second in voicings_for(roman_b, key):
            check = check_voice_leading(first, second, key, roman_a, roman_b)
            if strict and not check.ok:
                continue
            results.append(VoiceLeading(first=first, second=second, check=check))
            if len(results) >= limit:
                return tuple(results)
    return tuple(results)


__all__ = [
    "ALTO_RANGE",
    "BASS_RANGE",
    "LOCKABLE_VOICES",
    "MAX_ADJACENT_SPAN",
    "MAX_STEP_SEMITONES",
    "SOPRANO_RANGE",
    "TENOR_RANGE",
    "ForeignTone",
    "ForeignToneKind",
    "VoiceCheck",
    "VoiceLeading",
    "Voicing",
    "check_foreign_resolutions",
    "check_voice_leading",
    "classify_foreign_tone",
    "classify_foreign_tones",
    "foreign_voicings_for",
    "VOICE_RANGES",
    "BlockageCause",
    "VoicingAlternative",
    "VoicingDiagnosis",
    "diagnose_voicings",
    "function_is_tonic",
    "realize_pair",
    "voicings_for",
]
