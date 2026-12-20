"""Résolutions de la septième diminuée : directes et différées vers V — chantier 10.

Sens analyse : quelles destinations sont soutenues et comment les voix
conduisent-elles ? Sens composition : proposer un chemin de résolution,
y compris **différé vers V** (avec accords intermédiaires) et
**réinterprétation** vers une région éloignée.

Les guides de conduite sont mesurés : chaque son va au ton de la cible le
plus proche ; les égalités sont exposées (`alternatives`), jamais tranchées
en silence.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from enum import Enum

from anamu.diminished.core import (
    DiminishedCollection,
    DiminishedReading,
    is_diminished7,
)
from anamu.diminished.interpretation import TargetReading, leading_tone_targets
from anamu.diminished.spellings import DiminishedSpelling, spell_reading

#: triade de la cible : (fondamentale, tierce majeure, quinte)
MAJOR_TRIAD: tuple[int, ...] = (0, 4, 7)
MINOR_TRIAD: tuple[int, ...] = (0, 3, 7)


class ResolutionKind(str, Enum):
    DIRECT = "direct"
    DEFERRED_V = "deferred_v"
    PASSING = "passing"
    REINTERPRETED = "reinterpreted"
    AVOIDED = "avoided"


@dataclass(frozen=True, slots=True)
class VoiceLeadingGuide:
    """Mouvement d'un degré de la diminuée vers un ton de la cible."""

    from_pc: int
    to_pc: int
    motion_semitones: int
    alternatives: tuple[int, ...] = ()

    def to_dict(self) -> dict[str, object]:
        return {
            "from_pc": self.from_pc,
            "to_pc": self.to_pc,
            "motion_semitones": self.motion_semitones,
            "alternatives": list(self.alternatives),
        }


def _nearest(note_pc: int, target_pcs: tuple[int, ...]) -> tuple[int, int, tuple[int, ...]]:
    """Ton le plus proche, mouvement signé dans -6..5, alternatives à égalité."""
    best_distance = 12
    best: list[int] = []
    for target in target_pcs:
        raw = (target - note_pc) % 12
        signed = raw if raw <= 6 else raw - 12
        distance = abs(signed)
        if distance < best_distance:
            best_distance = distance
            best = [(target, signed)]
        elif distance == best_distance and (target, signed) not in best:
            best.append((target, signed))
    best.sort()
    primary = best[0]
    alternatives = tuple(t for t, _ in best[1:])
    return primary[0], primary[1], alternatives


def resolve_leading_tone(
    root_pc: int, target_tonic_pc: int, *, quality: str = "major"
) -> tuple[VoiceLeadingGuide, ...]:
    """Conduite mesurée de la diminuée vers la triade de sa cible.

    Cas classique : fondamentale ↑ demi-ton, 7e ↓ demi-ton, 5e ↓ demi-ton,
    3e ↓ ton entier (ou ↑ ton entier selon la cible) — les égalités sont
    exposées dans `alternatives`.
    """
    if quality not in ("major", "minor"):
        raise ValueError(f"qualité inconnue : {quality!r}")
    root = int(root_pc) % 12
    tonic = int(target_tonic_pc) % 12
    triad = MAJOR_TRIAD if quality == "major" else MINOR_TRIAD
    target_pcs = tuple((tonic + step) % 12 for step in triad)
    guides: list[VoiceLeadingGuide] = []
    for step in (0, 3, 6, 9):
        note = (root + step) % 12
        to_pc, motion, alternatives = _nearest(note, target_pcs)
        guides.append(
            VoiceLeadingGuide(
                from_pc=note,
                to_pc=to_pc,
                motion_semitones=motion,
                alternatives=alternatives,
            )
        )
    return tuple(guides)


@dataclass(frozen=True, slots=True)
class ResolutionPath:
    """Un chemin de résolution : nature, étapes intermédiaires, cible."""

    kind: ResolutionKind
    steps: tuple[str, ...]
    target: str
    target_tonic_pc: int
    spelling: DiminishedSpelling | None = None
    guides: tuple[VoiceLeadingGuide, ...] = ()

    @property
    def deferred(self) -> bool:
        return self.kind is ResolutionKind.DEFERRED_V and len(self.steps) > 2

    def to_dict(self) -> dict[str, object]:
        return {
            "kind": self.kind.value,
            "steps": list(self.steps),
            "target": self.target,
            "target_tonic_pc": self.target_tonic_pc,
            "spelling": self.spelling.to_dict() if self.spelling else None,
            "guides": [g.to_dict() for g in self.guides],
            "deferred": self.deferred,
        }


def direct_resolution(target: TargetReading) -> ResolutionPath:
    """Résolution directe d'une lecture vers sa cible (vii°7 → I/i)."""
    guides = resolve_leading_tone(
        target.reading.root_pc, target.target_tonic_pc, quality=target.target_quality
    )
    tonic_name = f"I@{target.target_tonic_pc}" if target.target_quality == "major" else f"i@{target.target_tonic_pc}"
    return ResolutionPath(
        kind=ResolutionKind.DIRECT,
        steps=(target.spelling.name(), tonic_name),
        target=tonic_name,
        target_tonic_pc=target.target_tonic_pc,
        spelling=target.spelling,
        guides=guides,
    )


def deferred_toward_v(tonic_pc: int, *, quality: str = "major") -> tuple[ResolutionPath, ...]:
    """Chemins de vii°7/V vers V dans la tonalité `tonic_pc` (direct et différés).

    La suite prioritaire H10 demande les **résolutions différées vers V** :
    outre vii°7/V → V, les chemins à accord intermédiaire (accord d'attente,
    sixte de passage, iv6) sont exposés avec leurs étapes réelles.
    """
    if quality not in ("major", "minor"):
        raise ValueError(f"qualité inconnue : {quality!r}")
    tonic = int(tonic_pc) % 12
    dominant = (tonic + 7) % 12
    dim_root = (dominant - 1) % 12
    dim_collection = DiminishedCollection.from_root(dim_root)
    spelling = spell_reading(DiminishedReading(dim_root, dim_collection))
    guides = resolve_leading_tone(dim_root, dominant, quality=quality)
    dim_name = spelling.name()
    v_name = f"V@{dominant}"
    paths: list[ResolutionPath] = [
        ResolutionPath(
            kind=ResolutionKind.DEFERRED_V,
            steps=(dim_name, v_name),
            target=v_name,
            target_tonic_pc=dominant,
            spelling=spelling,
            guides=guides,
        ),
        ResolutionPath(
            kind=ResolutionKind.DEFERRED_V,
            steps=(dim_name, f"V6/4@{dominant}", v_name),
            target=v_name,
            target_tonic_pc=dominant,
            spelling=spelling,
            guides=guides,
        ),
        ResolutionPath(
            kind=ResolutionKind.DEFERRED_V,
            steps=(dim_name, f"ii6@{(tonic + 2) % 12}", v_name),
            target=v_name,
            target_tonic_pc=dominant,
            spelling=spelling,
            guides=guides,
        ),
        ResolutionPath(
            kind=ResolutionKind.DEFERRED_V,
            steps=(dim_name, f"iv6@{(tonic + 5) % 12}" if quality == "minor" else f"IV6@{(tonic + 5) % 12}", v_name),
            target=v_name,
            target_tonic_pc=dominant,
            spelling=spelling,
            guides=guides,
        ),
    ]
    return tuple(paths)


def passing_paths(
    target: TargetReading, *, before_tonic_pc: int | None = None
) -> ResolutionPath:
    """Fonction de passage : la diminuée est une étape, pas une destination.

    `before_tonic_pc` place la diminuée après ce ton (I – vii°7/x – x) ;
    sans lui, le chemin reste ouvert (`PASSING` sans étape imposée).
    """
    guides = resolve_leading_tone(
        target.reading.root_pc, target.target_tonic_pc, quality=target.target_quality
    )
    steps: tuple[str, ...] = (
        f"I@{before_tonic_pc}" if before_tonic_pc is not None else "?",
        target.spelling.name(),
        f"{'i' if target.target_quality == 'minor' else 'I'}@{target.target_tonic_pc}",
    )
    return ResolutionPath(
        kind=ResolutionKind.PASSING,
        steps=steps,
        target=steps[-1],
        target_tonic_pc=target.target_tonic_pc,
        spelling=target.spelling,
        guides=guides,
    )


def reinterpret_path(
    pcs: Iterable[int], *, toward_tonic_pc: int, quality: str = "major"
) -> ResolutionPath | None:
    """Composition : lecture + graphie qui résolvent vers `toward_tonic_pc`."""
    if not is_diminished7(tuple(int(v) % 12 for v in pcs)):
        return None
    candidates = leading_tone_targets(pcs, quality=quality)
    for candidate in candidates:
        if candidate.target_tonic_pc == int(toward_tonic_pc) % 12:
            return ResolutionPath(
                kind=ResolutionKind.REINTERPRETED,
                steps=(
                    candidate.spelling.name(),
                    f"{'i' if quality == 'minor' else 'I'}@{candidate.target_tonic_pc}",
                ),
                target=f"{'i' if quality == 'minor' else 'I'}@{candidate.target_tonic_pc}",
                target_tonic_pc=candidate.target_tonic_pc,
                spelling=candidate.spelling,
                guides=resolve_leading_tone(
                    candidate.reading.root_pc,
                    candidate.target_tonic_pc,
                    quality=quality,
                ),
            )
    return None
