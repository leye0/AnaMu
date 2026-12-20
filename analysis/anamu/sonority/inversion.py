"""Renversements et figures de basse — chantier 01 (H01).

Unifie trois situations souvent traitees separement :

1. **renversement ordinaire** : la basse est un membre de l'accord -> figure
   exacte (fondamentale, 6, 6/4, 7, 6/5, 4/3, 4/2) ;
2. **basse independante** : la basse n'est membre d'aucun accord candidat ->
   elle est declaree etrangere, aucune figure n'est fabriquee ;
3. **note etrangere a la basse** : la basse est etrangere a la lecture
   retenue mais pourrait appartenir a une autre lecture — les deux restent
   exposees.

La figure est derivee de la position de la basse dans le **noyau** de la
qualite ; les extensions (9, 13...) ne changent pas la figure.
"""

from __future__ import annotations

from dataclasses import dataclass

from .models import Sonority, pc
from .qualities import Quality, SPECS

#: figures par index de basse dans le noyau : triades puis septiemes
TRIAD_FIGURES: tuple[str, ...] = ("", "6", "6/4")
SEVENTH_FIGURES: tuple[str, ...] = ("7", "6/5", "4/3", "4/2")

#: nom du membre de l'accord porte par la basse
BASS_MEMBER_NAMES: tuple[str, ...] = ("fondamentale", "tierce", "quinte", "septieme")


@dataclass(frozen=True, slots=True)
class Inversion:
    """Etat de renversement d'une lecture (fondamentale + qualite + basse)."""

    root: int
    quality: Quality
    bass_pc: int
    bass_interval: int | None
    bass_member: str
    figure: str
    position: int
    independent_bass: bool

    @property
    def is_root_position(self) -> bool:
        return not self.independent_bass and self.position == 0

    @property
    def label(self) -> str:
        """Figure lisible ('fondamentale', '6', '6/4', '7', '6/5'...)."""
        if self.independent_bass:
            return f"basse etrangere ({self.bass_pc})"
        return self.figure if self.figure else "fondamentale"

    def to_dict(self) -> dict[str, object]:
        return {
            "root": self.root,
            "quality": self.quality.value,
            "bass_pc": self.bass_pc,
            "bass_interval": self.bass_interval,
            "bass_member": self.bass_member,
            "figure": self.figure,
            "position": self.position,
            "independent_bass": self.independent_bass,
            "label": self.label,
        }


def _core_intervals(quality: Quality) -> tuple[int, ...]:
    return SPECS[quality].core


def inversion_state(root: int, quality: Quality, bass_pc: int) -> Inversion:
    """Etat de renversement d'un accord et d'une basse.

    Si la basse n'est pas un membre du noyau, `independent_bass=True` et
    `figure` est vide : aucune figure de renversement n'est inventee.
    """
    root = pc(root)
    bass_pc = pc(bass_pc)
    core = _core_intervals(quality)
    bass_interval = (bass_pc - root) % 12

    if bass_interval in core:
        position = core.index(bass_interval)
        figures = TRIAD_FIGURES if len(core) == 3 else SEVENTH_FIGURES
        figure = figures[min(position, len(figures) - 1)]
        member = BASS_MEMBER_NAMES[min(position, len(BASS_MEMBER_NAMES) - 1)]
        return Inversion(
            root=root,
            quality=quality,
            bass_pc=bass_pc,
            bass_interval=bass_interval,
            bass_member=member,
            figure=figure,
            position=position,
            independent_bass=False,
        )

    # basse etrangere au noyau : peut-etre une extension, mais ce n'est pas
    # un renversement. On ne force pas la figure.
    return Inversion(
        root=root,
        quality=quality,
        bass_pc=bass_pc,
        bass_interval=bass_interval,
        bass_member="etrangere",
        figure="",
        position=-1,
        independent_bass=True,
    )


def figure_for(root: int, quality: Quality, bass_pc: int) -> str:
    """Figure seule ('', '6', '6/4', '7', '6/5', '4/3', '4/2') ou '' si basse etrangere."""
    return inversion_state(root, quality, bass_pc).figure


def bass_role(
    sonority: Sonority,
    root: int,
    quality: Quality,
) -> str:
    """Role de la basse enregistree relativement a une lecture : membre ou etrangere."""
    state = inversion_state(root, quality, sonority.bass_pc)
    return "etrangere" if state.independent_bass else state.bass_member


def inversion_candidates(sonority: Sonority, root: int, quality: Quality) -> Inversion:
    """Renversement de la basse enregistree d'une sonorite pour une lecture."""
    return inversion_state(root, quality, sonority.bass_pc)
