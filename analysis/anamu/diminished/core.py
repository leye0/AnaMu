"""Collection symétrique de la septième diminuée — chantier 10 (H10).

La septième diminuée empile trois tierces mineures : ses quatre sons
partitionnent l'octave. Elle est donc **invariante par rotation de trois
demi-tons** et admet quatre fondamentales équiprobables — c'est le socle
de la symétrie, de la note commune et de la réinterprétation enharmonique.

Faits mesurés ici (aucun chiffrage imposé) :

- intervalles exacts (0, 3, 6, 9) depuis la fondamentale ;
- quatre lectures d'une même collection (les quatre fondamentales) ;
- trois collections distinctes seulement dans le système à 12 demi-tons ;
- tons communs entre la collection et une autre sonorité.

Le module est pur (aucun I/O) et sert l'analyse comme la composition :
`readings` expose l'ambiguïté, `collection_of` construit pour réaliser.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass

#: intervalles exacts de la septième diminuée, en demi-tons
DIM7_INTERVALS: tuple[int, ...] = (0, 3, 6, 9)

#: pas de rotation qui conserve la collection (tierce mineure)
MINOR_THIRD: int = 3


def _pc(value: int) -> int:
    return int(value) % 12


def _pcs(values: Iterable[int]) -> frozenset[int]:
    return frozenset(_pc(int(v)) for v in values)


@dataclass(frozen=True, slots=True)
class DiminishedCollection:
    """Les quatre classes de hauteur d'une septième diminuée."""

    pcs: frozenset[int]

    def __post_init__(self) -> None:
        if len(self.pcs) != 4:
            raise ValueError(f"collection diminuée attendue (4 sons), reçu {sorted(self.pcs)}")
        ordered = tuple(sorted(self.pcs))
        for index, note in enumerate(ordered):
            if (ordered[(index + 1) % 4] - note) % 12 != MINOR_THIRD:
                raise ValueError(f"pas une collection diminuée : {ordered}")

    @classmethod
    def from_root(cls, root_pc: int) -> DiminishedCollection:
        """Collection portant `root_pc` comme fondamentale candidate."""
        root = _pc(root_pc)
        return cls(frozenset(_pc(root + interval) for interval in DIM7_INTERVALS))

    @property
    def roots(self) -> tuple[int, ...]:
        """Les quatre fondamentales candidates, ordre stable croissant."""
        return tuple(sorted(self.pcs))

    def contains(self, note_pc: int) -> bool:
        return _pc(note_pc) in self.pcs

    def transposition(self) -> int:
        """Plus petite classe de hauteur de la collection (clé de comparaison)."""
        return min(self.pcs)

    def rotate(self, steps: int = 1) -> DiminishedCollection:
        """Rotation de `steps` tierces mineures : la collection est invariante."""
        shift = (int(steps) * MINOR_THIRD) % 12
        return DiminishedCollection(frozenset(_pc(n + shift) for n in self.pcs))

    def to_dict(self) -> dict[str, object]:
        return {
            "pcs": list(self.roots),
            "roots": list(self.roots),
            "transposition": self.transposition(),
        }


@dataclass(frozen=True, slots=True)
class DiminishedReading:
    """Une lecture : la même collection sous une fondamentale candidate."""

    root_pc: int
    collection: DiminishedCollection

    def __post_init__(self) -> None:
        if _pc(self.root_pc) not in self.collection.pcs:
            raise ValueError(f"fondamentale {self.root_pc} hors collection")

    @property
    def notes(self) -> tuple[int, ...]:
        """Les quatre sons depuis cette fondamentale, ordre empilé."""
        root = _pc(self.root_pc)
        return tuple(_pc(root + interval) for interval in DIM7_INTERVALS)

    def to_dict(self) -> dict[str, object]:
        return {
            "root_pc": _pc(self.root_pc),
            "notes": list(self.notes),
            "collection": self.collection.to_dict(),
        }


def is_diminished7(pcs: Iterable[int]) -> bool:
    """Vrai si l'ensemble est exactement une septième diminuée complète."""
    observed = _pcs(pcs)
    if len(observed) != 4:
        return False
    return any(DiminishedCollection.from_root(root).pcs == observed for root in observed)


def collection_of(root_pc: int) -> DiminishedCollection:
    return DiminishedCollection.from_root(root_pc)


def all_collections() -> tuple[DiminishedCollection, ...]:
    """Les trois collections distinctes du système à 12 demi-tons."""
    return tuple(
        DiminishedCollection(frozenset(base + interval for interval in DIM7_INTERVALS))
        for base in range(MINOR_THIRD)
    )


def readings(pcs: Iterable[int]) -> tuple[DiminishedReading, ...]:
    """Les quatre lectures de la collection observée ; vide si non diminuée.

    L'ambiguïté est exposée telle quelle : aucun ordre de préférence.
    """
    observed = _pcs(pcs)
    if not is_diminished7(observed):
        return ()
    collection = DiminishedCollection(observed)
    return tuple(DiminishedReading(root, collection) for root in collection.roots)


def common_tones(a: Iterable[int], b: Iterable[int]) -> frozenset[int]:
    """Tons communs entre deux ensembles de classes de hauteur."""
    return _pcs(a) & _pcs(b)
