"""Interprétation de la septième diminuée : note commune et fonctions — chantier 10.

Sens analyse : étant donné une diminuée et son contexte, quels rôles sont
**soutenus par les tons observés** ? Sens composition : étant donné une cible,
quelle lecture et quelle fonction proposer ?

Rôles mesurés (jamais imposés) :

- `leading_tone` : la fondamentale de la lecture vise sa tonique (fond.+1) ;
- `passing` : la diminuée relie deux accords **différents** par demi-tons ;
- `neighbor` : elle relie un accord à lui-même (retour), tons communs ≥ 2 ;
- `common_tone` : au moins un ton est tenu avec chaque voisin ;
- `reinterpreted` : une autre lecture de la même collection est active ;
- `undetermined` : le contexte observé ne tranche pas.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from enum import Enum

from anamu.diminished.core import (
    DiminishedReading,
    is_diminished7,
)
from anamu.diminished.core import readings as collection_readings
from anamu.diminished.spellings import DiminishedSpelling, spell_reading


def _pcs(values: Iterable[int]) -> frozenset[int]:
    return frozenset(int(v) % 12 for v in values)


class Role(str, Enum):
    LEADING_TONE = "leading_tone"
    PASSING = "passing"
    NEIGHBOR = "neighbor"
    COMMON_TONE = "common_tone"
    REINTERPRETED = "reinterpreted"
    UNDETERMINED = "undetermined"


@dataclass(frozen=True, slots=True)
class CommonToneReport:
    """Tons communs entre la diminuée et une autre sonorité."""

    shared: frozenset[int]
    only_dim: frozenset[int]
    only_other: frozenset[int]

    @property
    def count(self) -> int:
        return len(self.shared)

    def to_dict(self) -> dict[str, object]:
        return {
            "shared": sorted(self.shared),
            "only_dim": sorted(self.only_dim),
            "only_other": sorted(self.only_other),
            "count": self.count,
        }


def common_tone_report(dim_pcs: Iterable[int], other_pcs: Iterable[int]) -> CommonToneReport:
    dim = _pcs(dim_pcs)
    other = _pcs(other_pcs)
    return CommonToneReport(shared=dim & other, only_dim=dim - other, only_other=other - dim)


@dataclass(frozen=True, slots=True)
class TargetReading:
    """Une lecture de la diminuée et la cible tonale qu'elle vise."""

    reading: DiminishedReading
    spelling: DiminishedSpelling
    target_tonic_pc: int
    target_quality: str  # "major" | "minor"
    roman: str

    def to_dict(self) -> dict[str, object]:
        return {
            "reading": self.reading.to_dict(),
            "spelling": self.spelling.to_dict(),
            "target_tonic_pc": self.target_tonic_pc,
            "target_quality": self.target_quality,
            "roman": self.roman,
        }


def leading_tone_targets(
    pcs: Iterable[int], *, quality: str = "both"
) -> tuple[TargetReading, ...]:
    """Les cibles des quatre lectures : chaque fondamentale vise fond.+1.

    `quality` filtre `major` / `minor` / `both` (la cible mineure emploie la
    sensible du mineur harmonique). Toutes les lectures sont exposées.
    """
    if quality not in ("major", "minor", "both"):
        raise ValueError(f"qualité inconnue : {quality!r}")
    observed = _pcs(pcs)
    if not is_diminished7(observed):
        return ()
    qualities: tuple[str, ...] = ("major", "minor") if quality == "both" else (quality,)
    targets: list[TargetReading] = []
    for reading in collection_readings(observed):
        spelling = spell_reading(reading)
        tonic = (reading.root_pc + 1) % 12
        for target_quality in qualities:
            targets.append(
                TargetReading(
                    reading=reading,
                    spelling=spelling,
                    target_tonic_pc=tonic,
                    target_quality=target_quality,
                    roman=f"vii°7{'/i' if target_quality == 'minor' else ''}@{tonic}",
                )
            )
    return tuple(targets)


@dataclass(frozen=True, slots=True)
class ReinterpretationRoute:
    """Passage d'une lecture à une autre de la même collection."""

    from_root_pc: int
    to_root_pc: int
    from_spelling: DiminishedSpelling
    to_spelling: DiminishedSpelling
    respelled_notes: tuple[tuple[str, str], ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "from": self.from_spelling.name(),
            "to": self.to_spelling.name(),
            "from_root_pc": self.from_root_pc,
            "to_root_pc": self.to_root_pc,
            "respelled": [list(pair) for pair in self.respelled_notes],
        }


def reinterpretation_routes(pcs: Iterable[int]) -> tuple[ReinterpretationRoute, ...]:
    """Toutes les réinterprétations enharmoniques entre lectures d'une collection."""
    spellings = tuple(spell_reading(r) for r in collection_readings(pcs)) if is_diminished7(
        _pcs(pcs)
    ) else ()
    routes: list[ReinterpretationRoute] = []
    for source in spellings:
        for target in spellings:
            if source.root_pc == target.root_pc:
                continue
            respelled = tuple(
                (before.name(), after.name())
                for before, after in zip(source.notes, target.notes, strict=True)
                if before.name() != after.name()
            )
            routes.append(
                ReinterpretationRoute(
                    from_root_pc=source.root_pc,
                    to_root_pc=target.root_pc,
                    from_spelling=source,
                    to_spelling=target,
                    respelled_notes=respelled,
                )
            )
    return tuple(routes)


@dataclass(frozen=True, slots=True)
class PassageAnalysis:
    """Fonction de passage d'une diminuée entre deux accords observés."""

    role: Role
    common_prev: CommonToneReport
    common_next: CommonToneReport
    prev_equals_next: bool
    notes: tuple[str, ...]
    detail: str

    def to_dict(self) -> dict[str, object]:
        return {
            "role": self.role.value,
            "common_prev": self.common_prev.to_dict(),
            "common_next": self.common_next.to_dict(),
            "prev_equals_next": self.prev_equals_next,
            "notes": list(self.notes),
            "detail": self.detail,
        }


def passage_function(
    prev_pcs: Iterable[int], dim_pcs: Iterable[int], next_pcs: Iterable[int]
) -> PassageAnalysis:
    """Fonction de passage soutenue par les tons observés (jamais supposée)."""
    if not is_diminished7(_pcs(dim_pcs)):
        raise ValueError("l'accord central n'est pas une septième diminuée complète")
    prev = _pcs(prev_pcs)
    nxt = _pcs(next_pcs)
    report_prev = common_tone_report(dim_pcs, prev)
    report_next = common_tone_report(dim_pcs, nxt)
    same = prev == nxt
    shared_min = min(report_prev.count, report_next.count)
    if same and shared_min >= 2:
        role = Role.NEIGHBOR
        detail = "retour à l'accord précédent : diminuée de voisinage, tons communs tenus"
    elif same and shared_min >= 1:
        role = Role.COMMON_TONE
        detail = "retour à l'accord précédent avec au moins un ton tenu"
    elif not same and shared_min >= 1 and (
        len(prev & nxt) >= 1 or report_prev.count + report_next.count >= 2
    ):
        role = Role.COMMON_TONE
        detail = "relié aux deux voisins par des tons communs"
    elif not same:
        role = Role.PASSING
        detail = "relie deux accords différents : fonction de passage"
    else:
        role = Role.UNDETERMINED
        detail = "tons observés insuffisants pour trancher"
    return PassageAnalysis(
        role=role,
        common_prev=report_prev,
        common_next=report_next,
        prev_equals_next=same,
        notes=tuple(sorted(n % 12 for n in _pcs(dim_pcs))),
        detail=detail,
    )


def reinterpretation_targets(
    pcs: Iterable[int], *, toward_tonic_pc: int | None = None
) -> tuple[TargetReading, ...]:
    """Lectures dont la cible coïncide avec `toward_tonic_pc` (composition)."""
    targets = leading_tone_targets(pcs, quality="both")
    if toward_tonic_pc is None:
        return targets
    wanted = int(toward_tonic_pc) % 12
    return tuple(t for t in targets if t.target_tonic_pc == wanted)
