"""Cibles locales : degrés tonisables, nature cadentielle et éloignement — H05.

Une **cible locale** est le degré momentanément visé par une dominante
appliquée. Toute la précaution du sujet : une arrivée sur la cible est un
**appui**, pas une clôture ; le classement ci-dessous est une convention
déclarée, jamais une loi perceptive.

Seuls les degrés 2 à 6 sont des cibles : le degré 1 n'appelle pas de
dominante appliquée (V/I = V simple, faux positif historique I–IV lu
V–I de IV) et le degré 7 (vii°) n'est pas un local stable. Le degré 3 est
classé **non cadentielle** — cible typique de passage — sans que cela
interdise d'y observer un appui.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from .pitch import Key, fifths_distance

__all__ = [
    "CADENTIAL_TARGETS",
    "NON_CADENTIAL_TARGETS",
    "TargetNature",
    "TargetProfile",
    "available_targets",
    "target_profile",
]


class TargetNature(str, Enum):
    """Nature déclarée d'une cible locale (convention documentée)."""

    CADENTIAL_CAPABLE = "cadential_capable"
    NON_CADENTIAL = "non_cadential"

    def __str__(self) -> str:  # pragma: no cover - confort d'affichage
        return self.value


#: Cibles à potentiel cadentiel : l'arrivée peut porter une clôture locale.
CADENTIAL_TARGETS: frozenset[int] = frozenset({2, 4, 5, 6})

#: Cibles typiquement non cadentielles : arrivée de passage.
NON_CADENTIAL_TARGETS: frozenset[int] = frozenset({3})

#: Degrés jamais éligibles comme cible (I : faux positif ; vii° : non stable).
EXCLUDED_TARGETS: frozenset[int] = frozenset({1, 7})


@dataclass(frozen=True, slots=True)
class TargetProfile:
    """Profil d'une cible locale pour une tonalité donnée."""

    key: Key
    degree: int
    nature: TargetNature
    fifths: int
    distance_class: str  # "near" | "far" | "very_far"

    @property
    def label(self) -> str:
        return self.key.degree_pitch(self.degree).name

    @property
    def cadential(self) -> bool:
        return self.nature is TargetNature.CADENTIAL_CAPABLE

    def as_dict(self) -> dict[str, object]:
        return {
            "key": self.key.name,
            "degree": self.degree,
            "label": self.label,
            "nature": self.nature.value,
            "fifths_distance": self.fifths,
            "distance_class": self.distance_class,
        }


def _distance_class(fifths: int) -> str:
    magnitude = abs(fifths)
    if magnitude <= 1:
        return "near"
    if magnitude <= 3:
        return "far"
    return "very_far"


def target_profile(key: Key, degree: int) -> TargetProfile:
    """Profil de la cible ``degree`` ; lève si le degré n'est pas tonisable."""
    if degree in EXCLUDED_TARGETS:
        raise ValueError(f"degré non tonisable comme cible locale: {degree}")
    if not 1 <= degree <= 7:
        raise ValueError(f"degré hors 1-7: {degree}")
    nature = (
        TargetNature.CADENTIAL_CAPABLE if degree in CADENTIAL_TARGETS else TargetNature.NON_CADENTIAL
    )
    fifths = fifths_distance(key, degree)
    return TargetProfile(
        key=key,
        degree=degree,
        nature=nature,
        fifths=fifths,
        distance_class=_distance_class(fifths),
    )


def available_targets(key: Key) -> tuple[TargetProfile, ...]:
    """Toutes les cibles locales éligibles, par éloignement croissant des quintes."""
    degrees = (5, 4, 2, 6, 3)  # ordre pédagogique : V, IV, ii, vi, iii
    profiles = [target_profile(key, d) for d in degrees]
    return tuple(sorted(profiles, key=lambda p: (abs(p.fifths), p.degree)))