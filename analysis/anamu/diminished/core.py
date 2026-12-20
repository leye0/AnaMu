"""Collection symétrique de la septième diminuée — chantier 10 (H10).

La septième diminuée empile trois tierces mineures : ses quatre sons
partitionnent l'octave. Elle est donc **invariante par rotation de trois
demi-tons** et admet quatre fondamentales équiprobables — c'est le socle
de la symétrie, de la note commune et de la réinterprétation enharmonique.

Faits mesurés ici (aucun chiffrage imposé) :

- intervalles exacts (0, 3, 6, 9) depuis la fondamentale ;
- quatre lectures d'une même collection (les quatre fondamentales) ;
- trois collections distinctes seulement dans le système à 12 demi-tons ;
- tons communs entre la collection et une autre sonorité ;
- lectures depuis des touches MIDI enregistrées (`readings_from_keys`) :
  touches, basse réelle et fondamentale rattachées aux touches, sans
  renormalisation modulo 12.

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


def _checked_keys(keys: Iterable[int]) -> tuple[int, ...]:
    """Les touches enregistrées, bornées 0..127, ordre d'entrée conservé."""
    checked = tuple(int(k) for k in keys)
    for key in checked:
        if key < 0 or key > 127:
            raise ValueError(f"touche MIDI hors bornes 0..127: {key}")
    return checked


@dataclass(frozen=True, slots=True)
class RegisteredDiminishedCollection:
    """Une collection diminuée portée par des touches MIDI enregistrées.

    `keys` conserve les touches reçues (ordre d'entrée) ; `pcs` en sont les
    classes de hauteur distinctes, ni plus ni moins. `bass_key` est la
    touche réelle la plus grave. Aucune touche n'est ramenée modulo 12.
    """

    keys: tuple[int, ...]

    def __post_init__(self) -> None:
        checked = _checked_keys(self.keys)
        pcs = _pcs(checked)
        if len(pcs) != 4:
            raise ValueError(
                f"collection diminuée attendue (4 classes), reçu {sorted(pcs)} "
                f"depuis les touches {checked}"
            )
        ordered = tuple(sorted(pcs))
        for index, note in enumerate(ordered):
            if (ordered[(index + 1) % 4] - note) % 12 != MINOR_THIRD:
                raise ValueError(f"pas une collection diminuée : touches {checked}, pcs {ordered}")
        object.__setattr__(self, "keys", checked)

    @property
    def pcs(self) -> frozenset[int]:
        return _pcs(self.keys)

    @property
    def roots(self) -> tuple[int, ...]:
        """Les quatre fondamentales candidates (classes), ordre croissant."""
        return tuple(sorted(self.pcs))

    @property
    def bass_key(self) -> int:
        """Touche MIDI réelle la plus grave."""
        return min(self.keys)

    @property
    def bass_pc(self) -> int:
        return _pc(self.bass_key)

    def contains_key(self, key: int) -> bool:
        return int(key) in self.keys

    def to_dict(self) -> dict[str, object]:
        return {
            "keys": list(self.keys),
            "pcs": sorted(self.pcs),
            "roots": list(self.roots),
            "bass_key": self.bass_key,
            "bass_pc": self.bass_pc,
        }


@dataclass(frozen=True, slots=True)
class RegisteredDiminishedReading:
    """Une lecture depuis des touches enregistrées, rattachée à une touche réelle.

    `root_key` est la touche d'entrée portant la fondamentale candidate :
    pour une classe donnée, la plus grave des touches de cette classe.
    Déplacer une touche d'une octave déplace donc `root_key`/`bass_key`
    exposés, sans renormalisation silencieuse.
    """

    root_pc: int
    collection: RegisteredDiminishedCollection

    def __post_init__(self) -> None:
        root = _pc(self.root_pc)
        if root not in self.collection.pcs:
            raise ValueError(f"fondamentale {self.root_pc} hors collection {sorted(self.collection.pcs)}")
        object.__setattr__(self, "root_pc", root)

    @property
    def keys(self) -> tuple[int, ...]:
        return self.collection.keys

    @property
    def pcs(self) -> frozenset[int]:
        return self.collection.pcs

    @property
    def bass_key(self) -> int:
        return self.collection.bass_key

    @property
    def root_key(self) -> int:
        """Touche réelle (la plus grave de la classe) portant la fondamentale."""
        candidates = [k for k in self.collection.keys if _pc(k) == self.root_pc]
        return min(candidates)

    def to_dict(self) -> dict[str, object]:
        return {
            "root_pc": self.root_pc,
            "root_key": self.root_key,
            "bass_key": self.bass_key,
            "keys": list(self.keys),
            "pcs": sorted(self.pcs),
            "collection": self.collection.to_dict(),
        }


def collection_from_keys(keys: Iterable[int]) -> RegisteredDiminishedCollection | None:
    """Collection enregistrée depuis des touches ; `None` si non diminuée.

    Miroir de `readings()` : aucune lecture fabriquée. Une collection
    réduite par doublures à moins de 4 classes, ou non diminuée, vaut `None`.
    """
    checked = _checked_keys(keys)
    pcs = _pcs(checked)
    if len(pcs) != 4 or not is_diminished7(pcs):
        return None
    return RegisteredDiminishedCollection(checked)


def readings_from_keys(keys: Iterable[int]) -> tuple[RegisteredDiminishedReading, ...]:
    """Les quatre lectures depuis des touches enregistrées ; vide si non diminuée.

    Cohérent avec `readings()` : les fondamentales candidates restent les
    quatre classes, mais chacune est rattachée à sa touche réelle
    (`root_key`) et la basse exposée est la touche la plus grave (`bass_key`).
    Transposer toutes les touches de +12 conserve `pcs` et `root_pc`, et
    augmente `root_key`/`bass_key` de 12.
    """
    collection = collection_from_keys(keys)
    if collection is None:
        return ()
    return tuple(RegisteredDiminishedReading(root, collection) for root in collection.roots)
