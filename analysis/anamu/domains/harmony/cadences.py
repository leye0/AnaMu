"""Classification des cadences, demi-cadences, arrivées évitées et clôture.

Même vocabulaire pour l'analyse et la création (G01) : `classify_cadence`
juge un couple penultième/final, `detect_phrase_cadences` parcourt une
progression, `assess_closure` mesure la force de clôture, et les plans du
module `planning` produisent les mêmes types.

Les gestes cadentiels empruntés aux modes voisins (mixture) sont
différenciés par sous-type : plagale iv en majeur, phrygienne iv6 empruntée
et variante napolitaine bII6, cadence mixolydienne sur sous-tonique bVII
(force de clôture au plus égale à la plagale) et cadence éolienne v→i sans
sensible (toujours imparfaite, jamais parfaite).
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from enum import Enum
from typing import Any

from anamu.domains.harmony.chords import ChordQuality, TonalChord, format_roman, format_target
from anamu.domains.harmony.tonal import Key, Mode


class CadenceKind(str, Enum):
    PERFECT_AUTHENTIC = "perfect_authentic"
    IMPERFECT_AUTHENTIC = "imperfect_authentic"
    HALF = "half"
    PHRYGIAN_HALF = "phrygian_half"
    DECEPTIVE = "deceptive"
    PLAGAL = "plagal"
    AVOIDED = "avoided"
    ELIDED = "elided"
    NONE = "none"


class CadenceSubtype(str, Enum):
    ROOT_SOPRANO_ONE = "root_soprano_one"
    INVERTED_TONIC = "inverted_tonic"
    SOPRANO_THIRD = "soprano_third"
    SOPRANO_FIFTH = "soprano_fifth"
    LEADING_TONE_CHORD = "leading_tone_chord"
    CADENTIAL_SIX_FOUR = "cadential_six_four"
    DECEPTIVE_TO_VI = "deceptive_to_vi"
    DECEPTIVE_TO_OTHER = "deceptive_to_other"
    PHRYGIAN_IV6 = "phrygian_iv6"
    MIXTURE_PLAGAL_IV = "mixture_plagal_iv"
    MIXTURE_PHRYGIAN_IV6 = "mixture_phrygian_iv6"
    NAPOLITAN_BII6 = "napolitan_bii6"
    MIXOLYDIAN_BVII = "mixolydian_bvii"
    AEOLIAN_V = "aeolian_v"
    ELIDED_ARRIVAL = "elided_arrival"
    UNRESOLVED_DOMINANT = "unresolved_dominant"
    ABANDONED_PRE_CADENCE = "abandoned_pre_cadence"
    NOT_APPLICABLE = "not_applicable"


class ClosureStrength(int, Enum):
    """Force de clôture, de 0 (aucune) à 5 (parfaite)."""

    NONE = 0
    EVASIVE = 1
    DECEPTIVE = 2
    PLAGAL = 3
    IMPERFECT = 4
    PERFECT = 5


_KIND_TO_STRENGTH = {
    CadenceKind.PERFECT_AUTHENTIC: ClosureStrength.PERFECT,
    CadenceKind.IMPERFECT_AUTHENTIC: ClosureStrength.IMPERFECT,
    CadenceKind.HALF: ClosureStrength.PLAGAL,
    CadenceKind.PHRYGIAN_HALF: ClosureStrength.PLAGAL,
    CadenceKind.PLAGAL: ClosureStrength.PLAGAL,
    CadenceKind.DECEPTIVE: ClosureStrength.DECEPTIVE,
    CadenceKind.AVOIDED: ClosureStrength.EVASIVE,
    CadenceKind.ELIDED: ClosureStrength.EVASIVE,
    CadenceKind.NONE: ClosureStrength.NONE,
}


def is_tonic(chord: TonalChord, key: Key | None = None) -> bool:
    """Accord de tonique : degré 1, qualité tonique, non appliqué."""
    if chord.applied_to is not None:
        return False
    if chord.degree.number != 1 or not chord.is_tonic_quality:
        return False
    if key is not None:
        expected = ChordQuality.MINOR if key.mode is Mode.MINOR else ChordQuality.MAJOR
        if chord.quality is not expected and chord.quality not in (
            ChordQuality.MAJOR,
            ChordQuality.MINOR,
        ):
            return False
    return True


def is_dominant_function(chord: TonalChord, key: Key | None = None) -> bool:
    """Fonction de dominante : V(x), V7(x), vii°(x) et appliqués résolus ici."""
    if chord.applied_to is not None:
        return chord.is_dominant_quality or chord.is_seventh
    if chord.degree.number == 5 and chord.is_dominant_quality:
        return True
    return chord.degree.number == 7 and (
        chord.is_diminished or chord.quality is ChordQuality.HALF_DIMINISHED_SEVENTH
    )


def is_subdominant_function(chord: TonalChord, key: Key | None = None) -> bool:
    """Fonction de sous-dominante : IV/iv (et ii6 comme substitut documenté)."""
    return (
        chord.applied_to is None
        and chord.degree.number == 4
        and chord.is_subdominant_quality
    )


def is_phrygian_six(chord: TonalChord, key: Key) -> bool:
    """iv6 en mode mineur (basse de degré 6) : mouvement phrygien vers V."""
    return (
        key.mode is Mode.MINOR
        and chord.applied_to is None
        and chord.degree.number == 4
        and int(chord.inversion) == 1
    )


def is_borrowed_subdominant(chord: TonalChord, key: Key) -> bool:
    """iv emprunté en majeur (mixture) : sous-dominante mineure hors du mode."""
    return (
        key.mode is Mode.MAJOR
        and chord.applied_to is None
        and chord.degree.number == 4
        and chord.quality in (ChordQuality.MINOR, ChordQuality.MINOR_SEVENTH)
    )


def is_borrowed_phrygian_six(chord: TonalChord, key: Key) -> bool:
    """iv6 emprunté en majeur (mixture) : mouvement phrygien vers V."""
    return is_borrowed_subdominant(chord, key) and int(chord.inversion) == 1


def is_neapolitan_six(chord: TonalChord) -> bool:
    """bII6 : triade majeure sur bII en première inversion, pré-dominante."""
    return (
        chord.applied_to is None
        and chord.degree.number == 2
        and chord.degree.alteration == -1
        and int(chord.inversion) == 1
        and chord.quality is ChordQuality.MAJOR
    )


def is_mixolydian_subtonic(chord: TonalChord) -> bool:
    """bVII majeur : sous-tonique mixolydienne, non appliquée."""
    return (
        chord.applied_to is None
        and chord.degree.number == 7
        and chord.degree.alteration == -1
        and chord.quality is ChordQuality.MAJOR
    )


def is_aeolian_dominant(chord: TonalChord) -> bool:
    """v sans sensible : dominante mineure du mode éolien."""
    return (
        chord.applied_to is None
        and chord.degree.number == 5
        and chord.quality in (ChordQuality.MINOR, ChordQuality.MINOR_SEVENTH)
    )


def is_cadential_six_four(chord: TonalChord) -> bool:
    """I64 non appliqué : double appoggiature cadentielle sur basse de degré 5."""
    if chord.applied_to is not None:
        return False
    return chord.degree.number == 1 and int(chord.inversion) == 2


def _soprano_is_one(chord: TonalChord) -> bool:
    return chord.soprano is not None and chord.soprano.number == 1 and chord.soprano.alteration == 0


def _soprano_is_three(chord: TonalChord) -> bool:
    return chord.soprano is not None and chord.soprano.number == 3


def _soprano_is_five(chord: TonalChord) -> bool:
    return chord.soprano is not None and chord.soprano.number == 5


@dataclass(frozen=True, slots=True)
class CadenceVerdict:
    """Verdict de classification sur un couple (penultieme, final)."""

    kind: CadenceKind
    subtype: CadenceSubtype = CadenceSubtype.NOT_APPLICABLE
    strength: ClosureStrength = ClosureStrength.NONE
    reason: str = ""
    expected_degree: int | None = None
    resolved_degree: int | None = None
    used_cadential_six_four: bool = False

    def to_dict(self) -> dict[str, Any]:
        return {
            "kind": self.kind.value,
            "subtype": self.subtype.value,
            "strength": int(self.strength),
            "reason": self.reason,
            "expected_degree": self.expected_degree,
            "resolved_degree": self.resolved_degree,
            "used_cadential_six_four": self.used_cadential_six_four,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> CadenceVerdict:
        return cls(
            kind=CadenceKind(str(data["kind"])),
            subtype=CadenceSubtype(str(data.get("subtype", "not_applicable"))),
            strength=ClosureStrength(int(data.get("strength", 0))),
            reason=str(data.get("reason", "")),
            expected_degree=data.get("expected_degree"),
            resolved_degree=data.get("resolved_degree"),
            used_cadential_six_four=bool(data.get("used_cadential_six_four", False)),
        )


@dataclass(frozen=True, slots=True)
class ClosureAssessment:
    """Évaluation de clôture d'une position de phrase."""

    verdict: CadenceVerdict
    strength: ClosureStrength
    is_closure: bool
    notes: tuple[str, ...] = ()

    def to_dict(self) -> dict[str, Any]:
        return {
            "verdict": self.verdict.to_dict(),
            "strength": int(self.strength),
            "is_closure": self.is_closure,
            "notes": list(self.notes),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> ClosureAssessment:
        return cls(
            verdict=CadenceVerdict.from_dict(data["verdict"]),
            strength=ClosureStrength(int(data.get("strength", 0))),
            is_closure=bool(data.get("is_closure", False)),
            notes=tuple(str(n) for n in data.get("notes", ())),
        )


@dataclass(frozen=True, slots=True)
class PhraseCadence:
    """Cadence détectée à un index de progression."""

    index: int
    verdict: CadenceVerdict
    penultimate: TonalChord
    final: TonalChord

    def to_dict(self) -> dict[str, Any]:
        return {
            "index": self.index,
            "verdict": self.verdict.to_dict(),
            "penultimate": self.penultimate.to_dict(),
            "final": self.final.to_dict(),
        }


def _deceptive_targets() -> tuple[int, ...]:
    return (6, 3, 4)


def _classify_authentic(prev: TonalChord, final: TonalChord) -> CadenceVerdict:
    root_position = int(final.inversion) == 0
    soprano_one = _soprano_is_one(final)
    if root_position and soprano_one:
        return CadenceVerdict(
            kind=CadenceKind.PERFECT_AUTHENTIC,
            subtype=CadenceSubtype.ROOT_SOPRANO_ONE,
            strength=_KIND_TO_STRENGTH[CadenceKind.PERFECT_AUTHENTIC],
            reason="V vers tonique fondamentale, soprano sur degre 1",
            expected_degree=1,
            resolved_degree=1,
        )
    if not root_position:
        subtype = CadenceSubtype.INVERTED_TONIC
        detail = "tonique renversee"
    elif _soprano_is_three(final):
        subtype = CadenceSubtype.SOPRANO_THIRD
        detail = "soprano sur degre 3"
    elif _soprano_is_five(final):
        subtype = CadenceSubtype.SOPRANO_FIFTH
        detail = "soprano sur degre 5"
    else:
        subtype = CadenceSubtype.ROOT_SOPRANO_ONE
        detail = "soprano non precise ou non resolu sur 1"
    return CadenceVerdict(
        kind=CadenceKind.IMPERFECT_AUTHENTIC,
        subtype=subtype,
        strength=_KIND_TO_STRENGTH[CadenceKind.IMPERFECT_AUTHENTIC],
        reason=f"V vers tonique sans critere de perfection ({detail})",
        expected_degree=1,
        resolved_degree=1,
    )


def classify_cadence(
    prev: TonalChord,
    final: TonalChord,
    key: Key | None = None,
    *,
    elided: bool = False,
    preceded_by_cadential_six_four: bool = False,
) -> CadenceVerdict:
    """Classifie le couple (penultieme, final) comme cadence ou arrivée évitée.

    Règles strictes documentées :
    - PAC : fonction dominante -> tonique fondamentale, soprano 1 ;
    - IAC : fonction dominante -> tonique sans critère de perfection ;
    - HC : le final porte la fonction dominante ;
    - HC phrygienne : iv6 -> V en mineur ; variante empruntée iv6 -> V en
      majeur (mixture) ; variante napolitaine bII6 -> V ;
    - HC appliquée : dominante appliquée résolue sur son objectif immédiat
      (ex. V/V → V ; V/V/V → V/V, chaîne raccourcie d'un niveau) — les deux
      cas sont symétriques ;
    - saut d'objectif : jamais authentique — V/V → I et V/V/V → I sont des
      arrivées évitées citant l'objectif attendu, jamais PAC ni IAC ;
    - rompue : fonction dominante -> degré non tonique (vi classique) ;
    - plagale : IV/iv -> tonique ; iv emprunté (mixture) en majeur et bVII
      mixolydien en position de clôture, sous-types distincts ;
    - éolienne : v sans sensible -> tonique, toujours imparfaite ;
    - évitée : fonction dominante -> ni tonique ni cible de substitution
      attendue (continuation, appliqué, objectif franchi, ou pré-cadence
      abandonnée) ;
    - élidée : la tonique d'arrivée coïncide avec du matériau neuf.
    """
    used_64 = preceded_by_cadential_six_four

    if is_cadential_six_four(prev) and is_dominant_function(final, key):
        return CadenceVerdict(
            kind=CadenceKind.HALF,
            subtype=CadenceSubtype.CADENTIAL_SIX_FOUR,
            strength=_KIND_TO_STRENGTH[CadenceKind.HALF],
            reason="quarte-et-sixte cadentielle sur dominante",
            expected_degree=1,
            resolved_degree=5,
            used_cadential_six_four=True,
        )

    prev_dom = is_dominant_function(prev, key)
    final_dom = is_dominant_function(final, key)
    final_tonic = is_tonic(final, key)

    if prev_dom:
        applied = prev.applied_to is not None
        target_reached = False
        if applied:
            # L'objectif immédiat d'une chaîne est le niveau appliqué suivant :
            # V/V/V attend V/V (chaîne raccourcie d'un niveau), V/V attend V.
            target_reached = (
                final.degree.number == prev.applied_to.number
                and final.applied_chain == prev.applied_chain[1:]
            )
            if final_tonic and not target_reached:
                return CadenceVerdict(
                    kind=CadenceKind.AVOIDED,
                    subtype=CadenceSubtype.UNRESOLVED_DOMINANT,
                    strength=_KIND_TO_STRENGTH[CadenceKind.AVOIDED],
                    reason=(
                        f"saut d'objectif : dominante appliquée résolue sur "
                        f"{format_roman(final)} au lieu de son objectif "
                        f"{format_target(prev)}"
                    ),
                    expected_degree=1,
                    resolved_degree=final.degree.number,
                )

        if final_tonic:
            verdict = _classify_authentic(prev, final)
            if used_64:
                return CadenceVerdict(
                    kind=verdict.kind,
                    subtype=CadenceSubtype.CADENTIAL_SIX_FOUR,
                    strength=verdict.strength,
                    reason=f"{verdict.reason} (quarte-et-sixte cadentielle)",
                    expected_degree=verdict.expected_degree,
                    resolved_degree=verdict.resolved_degree,
                    used_cadential_six_four=True,
                )
            if elided:
                return CadenceVerdict(
                    kind=CadenceKind.ELIDED,
                    subtype=CadenceSubtype.ELIDED_ARRIVAL,
                    strength=_KIND_TO_STRENGTH[CadenceKind.ELIDED],
                    reason="tonique d'arrivée élidée avec le matériau suivant",
                    expected_degree=1,
                    resolved_degree=1,
                    used_cadential_six_four=used_64,
                )
            return verdict

        if applied and target_reached:
            if final_dom:
                if len(prev.applied_chain) > 1:
                    reason = (
                        "dominante appliquée en chaîne résolue sur son "
                        f"objectif immédiat (degré {final.degree.number})"
                    )
                else:
                    reason = (
                        "dominante appliquée résolue sur son objectif "
                        f"(degré {final.degree.number})"
                    )
                return CadenceVerdict(
                    kind=CadenceKind.HALF,
                    subtype=CadenceSubtype.NOT_APPLICABLE,
                    strength=_KIND_TO_STRENGTH[CadenceKind.HALF],
                    reason=reason,
                    expected_degree=5,
                    resolved_degree=final.degree.number,
                    used_cadential_six_four=used_64,
                )
            return CadenceVerdict(
                kind=CadenceKind.AVOIDED,
                subtype=CadenceSubtype.UNRESOLVED_DOMINANT,
                strength=_KIND_TO_STRENGTH[CadenceKind.AVOIDED],
                reason=(
                    f"appliqué résolu localement sur {format_roman(final)} "
                    "sans clôture tonale"
                ),
                expected_degree=1,
                resolved_degree=final.degree.number,
            )

        if final.applied_to is not None:
            reason = "dominante non résolue : accord appliqué suivant"
            if applied:
                reason += f" au lieu de son objectif {format_target(prev)}"
            return CadenceVerdict(
                kind=CadenceKind.AVOIDED,
                subtype=CadenceSubtype.UNRESOLVED_DOMINANT,
                strength=_KIND_TO_STRENGTH[CadenceKind.AVOIDED],
                reason=reason,
                expected_degree=1,
                resolved_degree=final.degree.number,
            )

        resolved = final.degree.number
        if resolved in _deceptive_targets():
            subtype = (
                CadenceSubtype.DECEPTIVE_TO_VI
                if resolved == 6 and final.degree.alteration == 0
                else CadenceSubtype.DECEPTIVE_TO_OTHER
            )
            return CadenceVerdict(
                kind=CadenceKind.DECEPTIVE,
                subtype=subtype,
                strength=_KIND_TO_STRENGTH[CadenceKind.DECEPTIVE],
                reason=f"dominante résolue sur {format_roman(final)} au lieu de la tonique",
                expected_degree=1,
                resolved_degree=resolved,
            )

        if applied:
            return CadenceVerdict(
                kind=CadenceKind.AVOIDED,
                subtype=CadenceSubtype.UNRESOLVED_DOMINANT,
                strength=_KIND_TO_STRENGTH[CadenceKind.AVOIDED],
                reason=(
                    f"objectif immédiat {format_target(prev)} franchi : "
                    f"arrivée sur {format_roman(final)}"
                ),
                expected_degree=1,
                resolved_degree=resolved,
            )

        return CadenceVerdict(
            kind=CadenceKind.AVOIDED,
            subtype=CadenceSubtype.UNRESOLVED_DOMINANT,
            strength=_KIND_TO_STRENGTH[CadenceKind.AVOIDED],
            reason=f"dominante non résolue vers la tonique ni vers une substitution connue (degre {resolved})",
            expected_degree=1,
            resolved_degree=resolved,
        )

    if final_dom:
        if key is not None and is_phrygian_six(prev, key):
            return CadenceVerdict(
                kind=CadenceKind.PHRYGIAN_HALF,
                subtype=CadenceSubtype.PHRYGIAN_IV6,
                strength=_KIND_TO_STRENGTH[CadenceKind.PHRYGIAN_HALF],
                reason="iv6 vers V : demi-cadence phrygienne",
                expected_degree=5,
                resolved_degree=5,
                used_cadential_six_four=used_64,
            )
        if key is not None and is_borrowed_phrygian_six(prev, key):
            return CadenceVerdict(
                kind=CadenceKind.PHRYGIAN_HALF,
                subtype=CadenceSubtype.MIXTURE_PHRYGIAN_IV6,
                strength=_KIND_TO_STRENGTH[CadenceKind.PHRYGIAN_HALF],
                reason=f"{format_roman(prev)} vers V : demi-cadence phrygienne empruntée (mixture)",
                expected_degree=5,
                resolved_degree=5,
                used_cadential_six_four=used_64,
            )
        if is_neapolitan_six(prev):
            return CadenceVerdict(
                kind=CadenceKind.PHRYGIAN_HALF,
                subtype=CadenceSubtype.NAPOLITAN_BII6,
                strength=_KIND_TO_STRENGTH[CadenceKind.PHRYGIAN_HALF],
                reason=f"{format_roman(prev)} vers V : demi-cadence phrygienne napolitaine",
                expected_degree=5,
                resolved_degree=5,
                used_cadential_six_four=used_64,
            )
        return CadenceVerdict(
            kind=CadenceKind.HALF,
            subtype=CadenceSubtype.NOT_APPLICABLE,
            strength=_KIND_TO_STRENGTH[CadenceKind.HALF],
            reason="arrivee sur dominante : demi-cadence",
            expected_degree=5,
            resolved_degree=5,
            used_cadential_six_four=used_64,
        )

    if is_subdominant_function(prev, key) and final_tonic:
        if key is not None and is_borrowed_subdominant(prev, key):
            return CadenceVerdict(
                kind=CadenceKind.PLAGAL,
                subtype=CadenceSubtype.MIXTURE_PLAGAL_IV,
                strength=_KIND_TO_STRENGTH[CadenceKind.PLAGAL],
                reason=f"{format_roman(prev)} vers tonique : cadence plagale empruntée (mixture)",
                expected_degree=1,
                resolved_degree=1,
                used_cadential_six_four=used_64,
            )
        return CadenceVerdict(
            kind=CadenceKind.PLAGAL,
            subtype=CadenceSubtype.NOT_APPLICABLE,
            strength=_KIND_TO_STRENGTH[CadenceKind.PLAGAL],
            reason="IV vers tonique : cadence plagale",
            expected_degree=1,
            resolved_degree=1,
            used_cadential_six_four=used_64,
        )

    if is_mixolydian_subtonic(prev) and final_tonic:
        return CadenceVerdict(
            kind=CadenceKind.PLAGAL,
            subtype=CadenceSubtype.MIXOLYDIAN_BVII,
            strength=_KIND_TO_STRENGTH[CadenceKind.PLAGAL],
            reason=(
                f"{format_roman(prev)} vers tonique : cadence mixolydienne "
                "(force de clôture au plus égale à la plagale)"
            ),
            expected_degree=1,
            resolved_degree=1,
            used_cadential_six_four=used_64,
        )

    if is_aeolian_dominant(prev) and final_tonic:
        return CadenceVerdict(
            kind=CadenceKind.IMPERFECT_AUTHENTIC,
            subtype=CadenceSubtype.AEOLIAN_V,
            strength=_KIND_TO_STRENGTH[CadenceKind.IMPERFECT_AUTHENTIC],
            reason=(
                f"{format_roman(prev)} vers tonique : cadence éolienne "
                "sans sensible (jamais parfaite)"
            ),
            expected_degree=1,
            resolved_degree=1,
            used_cadential_six_four=used_64,
        )

    if is_cadential_six_four(prev) and not final_dom and not final_tonic:
        return CadenceVerdict(
            kind=CadenceKind.AVOIDED,
            subtype=CadenceSubtype.ABANDONED_PRE_CADENCE,
            strength=_KIND_TO_STRENGTH[CadenceKind.AVOIDED],
            reason="quarte-et-sixte abandonnee sans dominante",
            expected_degree=5,
            resolved_degree=final.degree.number,
        )

    return CadenceVerdict(
        kind=CadenceKind.NONE,
        subtype=CadenceSubtype.NOT_APPLICABLE,
        strength=ClosureStrength.NONE,
        reason="aucune cadence reconnue sur ce couple",
    )


def assess_closure(
    prev: TonalChord,
    final: TonalChord,
    key: Key | None = None,
    *,
    elided: bool = False,
    preceded_by_cadential_six_four: bool = False,
) -> ClosureAssessment:
    """Évalue la force de clôture d'une arrivée de phrase."""
    verdict = classify_cadence(
        prev,
        final,
        key,
        elided=elided,
        preceded_by_cadential_six_four=preceded_by_cadential_six_four,
    )
    notes: list[str] = []
    if verdict.kind is CadenceKind.AVOIDED:
        notes.append("arrivée évitée : poursuite ou substitution non résolutive")
    elif verdict.kind is CadenceKind.ELIDED:
        notes.append("arrivée élidée : la clôture n'est pas isolée")
    elif verdict.kind is CadenceKind.DECEPTIVE:
        notes.append("arrivée rompue : tension relocalisée, clôture différée")
    elif verdict.strength is ClosureStrength.PERFECT:
        notes.append("clôture maximale")
    is_closure = verdict.kind in (
        CadenceKind.PERFECT_AUTHENTIC,
        CadenceKind.IMPERFECT_AUTHENTIC,
        CadenceKind.HALF,
        CadenceKind.PHRYGIAN_HALF,
        CadenceKind.PLAGAL,
        CadenceKind.DECEPTIVE,
    )
    return ClosureAssessment(
        verdict=verdict,
        strength=verdict.strength,
        is_closure=is_closure,
        notes=tuple(notes),
    )


def detect_phrase_cadences(
    chords: Sequence[TonalChord],
    key: Key | None = None,
    *,
    phrase_end_indices: Sequence[int] | None = None,
    elided_indices: Sequence[int] | None = (),
) -> tuple[PhraseCadence, ...]:
    """Détecte les cadences d'une progression.

    Si `phrase_end_indices` est omis, chaque position 1..n-1 est examinée
    comme fin de phrase candidate ; seules les cadences reconnues sont
    retournées (y compris les arrivées évitées).
    """
    if len(chords) < 2:
        return ()
    elided_set = set(elided_indices or ())
    ends = (
        list(phrase_end_indices)
        if phrase_end_indices is not None
        else list(range(1, len(chords)))
    )
    found: list[PhraseCadence] = []
    for end in ends:
        if end <= 0 or end >= len(chords):
            continue
        prev = chords[end - 1]
        final = chords[end]
        preceded_64 = end >= 2 and is_cadential_six_four(chords[end - 2])
        verdict = classify_cadence(
            prev,
            final,
            key,
            elided=end in elided_set,
            preceded_by_cadential_six_four=preceded_64,
        )
        if verdict.kind is CadenceKind.NONE:
            continue
        found.append(
            PhraseCadence(index=end, verdict=verdict, penultimate=prev, final=final)
        )
    return tuple(found)


def closure_profile(
    chords: Sequence[TonalChord],
    key: Key | None = None,
    *,
    phrase_end_indices: Sequence[int] | None = None,
    elided_indices: Sequence[int] | None = (),
) -> tuple[ClosureAssessment, ...]:
    """Profil de clôture : une évaluation par fin de phrase candidate."""
    if len(chords) < 2:
        return ()
    elided_set = set(elided_indices or ())
    ends = (
        list(phrase_end_indices)
        if phrase_end_indices is not None
        else list(range(1, len(chords)))
    )
    out: list[ClosureAssessment] = []
    for end in ends:
        if end <= 0 or end >= len(chords):
            continue
        preceded_64 = end >= 2 and is_cadential_six_four(chords[end - 2])
        out.append(
            assess_closure(
                chords[end - 1],
                chords[end],
                key,
                elided=end in elided_set,
                preceded_by_cadential_six_four=preceded_64,
            )
        )
    return tuple(out)


def dominant_resolutions(
    chords: Sequence[TonalChord],
    key: Key | None = None,
) -> tuple[PhraseCadence, ...]:
    """Chaque dominante de la progression et le jugement de sa résolution.

    Couvre les gestes cadentiels y compris en milieu de phrase : une
    dominante suivie d'un non-résolutif y apparaît comme arrivée évitée,
    indépendamment des fins de phrase déclarées.
    """
    out: list[PhraseCadence] = []
    for idx in range(len(chords) - 1):
        prev = chords[idx]
        if not is_dominant_function(prev, key):
            continue
        final = chords[idx + 1]
        preceded_64 = idx >= 1 and is_cadential_six_four(chords[idx - 1])
        verdict = classify_cadence(
            prev, final, key, preceded_by_cadential_six_four=preceded_64
        )
        if verdict.kind is CadenceKind.NONE:
            continue
        out.append(
            PhraseCadence(index=idx, verdict=verdict, penultimate=prev, final=final)
        )
    return tuple(out)


def find_avoided_resolutions(
    chords: Sequence[TonalChord],
    key: Key | None = None,
) -> tuple[PhraseCadence, ...]:
    """Gestes cadentiels non résolus (arrivée évitée) quel que soit l'index."""
    return tuple(
        r for r in dominant_resolutions(chords, key) if r.verdict.kind is CadenceKind.AVOIDED
    )
