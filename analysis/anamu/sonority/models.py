"""Modeles de sonorite — chantier 01 (H01 : sonorites, fondamentales, renversements).

Une `Sonorite` est une tranche verticale de hauteurs **enregistrees** (touches
MIDI), pas seulement des classes de hauteur : la basse, les doublures et
l'etalement comptent pour les renversements et les voicings.

Le module est pur (bibliotheque standard seule), consommable par l'analyse et
par la composition. Il ne decide pas d'une lecture unique : les candidats
(fondamentales, qualites, renversements) sont exposes avec leurs preuves et
leurs manques explicites.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, Sequence

MIDI_MIN = 0
MIDI_MAX = 127


def pc(key: int) -> int:
    """Classe de hauteur normalisee dans 0..11 (C = 0)."""
    return int(key) % 12


def _check_key(value: int) -> int:
    key = int(value)
    if key < MIDI_MIN or key > MIDI_MAX:
        raise ValueError(f"touche MIDI hors bornes 0..127: {value}")
    return key


@dataclass(frozen=True, slots=True)
class Attack:
    """Une attaque de note : touche MIDI, debut et duree en ticks.

    Utilisee pour reconstruire une sonorite a partir d'evenements non
    simultanes (arpèges, textures eparpillees).
    """

    key: int
    onset: int
    duration: int
    layer: str = ""

    def __post_init__(self) -> None:
        object.__setattr__(self, "key", _check_key(self.key))
        onset = int(self.onset)
        duration = int(self.duration)
        if onset < 0:
            raise ValueError(f"onset doit etre >= 0: {self.onset}")
        if duration < 1:
            raise ValueError(f"duree doit etre >= 1: {self.duration}")
        object.__setattr__(self, "onset", onset)
        object.__setattr__(self, "duration", duration)

    @property
    def offset(self) -> int:
        return self.onset + self.duration


@dataclass(frozen=True, slots=True)
class Sonority:
    """Tranche verticale : touches MIDI enregistrees, ordre libre conserve.

    `keys` peut contenir des doublures (la meme classe a plusieurs octaves).
    La basse est `min(keys)` ; `pitch_classes` donne le contenu distinct.
    """

    keys: tuple[int, ...]
    onset: int = 0
    span: int = 0

    def __post_init__(self) -> None:
        checked = tuple(_check_key(k) for k in self.keys)
        if not checked:
            raise ValueError("sonorite vide")
        object.__setattr__(self, "keys", checked)
        onset = int(self.onset)
        span = int(self.span)
        if onset < 0:
            raise ValueError(f"onset doit etre >= 0: {self.onset}")
        if span < 0:
            raise ValueError(f"span doit etre >= 0: {self.span}")
        object.__setattr__(self, "onset", onset)
        object.__setattr__(self, "span", span)

    @classmethod
    def from_keys(cls, keys: Iterable[int], *, onset: int = 0, span: int = 0) -> Sonority:
        return cls(keys=tuple(sorted(int(k) for k in keys)), onset=onset, span=span)

    @classmethod
    def from_attacks(cls, attacks: Sequence[Attack]) -> Sonority:
        """Agrège des attaques en une sonorite virtuelle (arpège ou gate)."""
        if not attacks:
            raise ValueError("aucune attaque a agreger")
        keys = sorted(a.key for a in attacks)
        onset = min(a.onset for a in attacks)
        end = max(a.offset for a in attacks)
        return cls(keys=tuple(keys), onset=onset, span=end - onset)

    @property
    def bass(self) -> int:
        """Basse enregistree (touche MIDI la plus grave)."""
        return min(self.keys)

    @property
    def bass_pc(self) -> int:
        return pc(self.bass)

    @property
    def pitch_classes(self) -> tuple[int, ...]:
        """Classes de hauteur distinctes, triees."""
        return tuple(sorted({pc(k) for k in self.keys}))

    @property
    def size(self) -> int:
        return len(self.keys)

    @property
    def distinct_count(self) -> int:
        return len(self.pitch_classes)

    @property
    def doublings(self) -> tuple[int, ...]:
        """Classes de hauteur presentes plusieurs fois (doublures)."""
        seen: set[int] = set()
        doubled: set[int] = set()
        for key in self.keys:
            pitch = pc(key)
            if pitch in seen:
                doubled.add(pitch)
            seen.add(pitch)
        return tuple(sorted(doubled))

    @property
    def span_semitones(self) -> int:
        """Ecart grave-aigu en demi-tons (0 si une seule note)."""
        return max(self.keys) - min(self.keys)

    @property
    def registered_keys(self) -> tuple[int, ...]:
        return tuple(sorted(set(self.keys)))

    @property
    def adjacent_gaps(self) -> tuple[int, ...]:
        """Intervalles consecutifs entre touches distinctes enregistrees."""
        unique = self.registered_keys
        return tuple(b - a for a, b in zip(unique, unique[1:]))

    def with_keys(self, keys: Iterable[int]) -> Sonority:
        return Sonority.from_keys(keys, onset=self.onset, span=self.span)

    def to_dict(self) -> dict[str, object]:
        return {
            "keys": list(self.keys),
            "bass": self.bass,
            "pitch_classes": list(self.pitch_classes),
            "doublings": list(self.doublings),
            "span_semitones": self.span_semitones,
        }
