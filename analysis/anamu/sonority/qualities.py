"""Vocabulaire de qualites oriente voicing — chantier 01 (H01).

Contrairement au vocabulaire tertial strict (`anamu.harmony`), chaque qualite
declare ici :

- **coquille** (`shell`) : intervalles essentiels depuis la fondamentale
  (typiquement fondamentale + tierce [+ septieme]) ;
- **quinte** (`fifth`) : intervalle ommissible, la note la plus souvent absente
  dans les voicings de jazz ;
- **extensions** : intervalles disponibles au-dela du noyau.

C'est ce vocabulaire qui permet de declarer un **accord incomplet** (quinte
absente, coquille seule) ou **sans fondamentale** sans fabriquer de note.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class Quality(str, Enum):
    """Qualites reconnues par lecture de sonorite."""

    MAJ = "maj"
    MIN = "min"
    DIM = "dim"
    AUG = "aug"
    DOM7 = "dom7"
    MAJ7 = "maj7"
    MIN7 = "min7"
    MINMAJ7 = "minmaj7"
    HALFDIM7 = "halfdim7"
    DIM7 = "dim7"
    MAJ6 = "maj6"
    MIN6 = "min6"


@dataclass(frozen=True, slots=True)
class QualitySpec:
    """Gabarit d'une qualite : coquille, quinte ommissible, extensions."""

    quality: Quality
    shell: tuple[int, ...]
    fifth: int
    extensions: tuple[int, ...] = ()
    triad: bool = False

    @property
    def core(self) -> tuple[int, ...]:
        """Noyau complet (coquille + quinte), sans extension."""
        return tuple(sorted(set(self.shell) | {self.fifth}))

    @property
    def all_intervals(self) -> tuple[int, ...]:
        """Tous les intervalles admis (noyau + extensions)."""
        return tuple(sorted(set(self.core) | set(self.extensions)))

    @property
    def has_seventh(self) -> bool:
        return any(interval in (9, 10, 11) for interval in self.core)


#: Gabarits. Coquille = fondamentale + tierce [+ septieme] ; la quinte est
#: ommissible, c'est la definition operationnelle d'un voicing incomplet.
SPECS: dict[Quality, QualitySpec] = {
    Quality.MAJ: QualitySpec(Quality.MAJ, shell=(0, 4), fifth=7, triad=True),
    Quality.MIN: QualitySpec(Quality.MIN, shell=(0, 3), fifth=7, triad=True),
    Quality.DIM: QualitySpec(Quality.DIM, shell=(0, 3), fifth=6, triad=True),
    Quality.AUG: QualitySpec(Quality.AUG, shell=(0, 4), fifth=8, triad=True),
    Quality.DOM7: QualitySpec(Quality.DOM7, shell=(0, 4, 10), fifth=7, extensions=(1, 2, 3, 5, 6, 8, 9)),
    Quality.MAJ7: QualitySpec(Quality.MAJ7, shell=(0, 4, 11), fifth=7, extensions=(2, 5, 6, 9)),
    Quality.MIN7: QualitySpec(Quality.MIN7, shell=(0, 3, 10), fifth=7, extensions=(2, 5, 8, 9)),
    Quality.MINMAJ7: QualitySpec(Quality.MINMAJ7, shell=(0, 3, 11), fifth=7, extensions=(2, 5, 8, 9)),
    Quality.HALFDIM7: QualitySpec(Quality.HALFDIM7, shell=(0, 3, 10), fifth=6, extensions=(1, 2, 5, 8)),
    Quality.DIM7: QualitySpec(Quality.DIM7, shell=(0, 3, 9), fifth=6, extensions=(1, 2, 4, 5, 7, 8, 10)),
    Quality.MAJ6: QualitySpec(Quality.MAJ6, shell=(0, 4, 9), fifth=7, extensions=(2, 5, 6)),
    Quality.MIN6: QualitySpec(Quality.MIN6, shell=(0, 3, 9), fifth=7, extensions=(2, 5)),
}

TRIADS: tuple[Quality, ...] = (Quality.MAJ, Quality.MIN, Quality.DIM, Quality.AUG)
SEVENTHS: tuple[Quality, ...] = (
    Quality.DOM7,
    Quality.MAJ7,
    Quality.MIN7,
    Quality.MINMAJ7,
    Quality.HALFDIM7,
    Quality.DIM7,
    Quality.MAJ6,
    Quality.MIN6,
)
ALL_QUALITIES: tuple[Quality, ...] = TRIADS + SEVENTHS

#: triade de reference d'une qualite enrichie (dom7 -> maj, halfdim7 -> dim...)
_BASE_OF: dict[Quality, Quality] = {
    Quality.DOM7: Quality.MAJ,
    Quality.MAJ7: Quality.MAJ,
    Quality.MIN7: Quality.MIN,
    Quality.MINMAJ7: Quality.MIN,
    Quality.HALFDIM7: Quality.DIM,
    Quality.DIM7: Quality.DIM,
    Quality.MAJ6: Quality.MAJ,
    Quality.MIN6: Quality.MIN,
}


def spec(quality: Quality) -> QualitySpec:
    return SPECS[quality]


def base_quality(quality: Quality) -> Quality:
    """Triade de reference d'une qualite (DOM7 -> MAJ, HALFDIM7 -> DIM...)."""
    return _BASE_OF.get(quality, quality)


def is_seventh(quality: Quality) -> bool:
    return quality in SEVENTHS


def is_triad(quality: Quality) -> bool:
    return quality in TRIADS


def chord_pcs(root: int, quality: Quality) -> frozenset[int]:
    """Classes de hauteur du noyau complet d'une qualite depuis une fondamentale."""
    root_pc = root % 12
    return frozenset((root_pc + interval) % 12 for interval in SPECS[quality].core)
