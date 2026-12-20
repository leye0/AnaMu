"""Accords incomplets, coquilles et accords sans fondamentale — chantier 01 (H01).

Un accord est **incomplet** quand des membres de son noyau sont absents de la
sonorite. Trois familles sont traitees de facon unifiee :

- **coquille** (shell) : la coquille (fondamentale + tierce [+ septieme]) est
  presente mais la quinte (ou un autre membre du noyau) manque — cas des
  voicings de jazz « fondamentale-tierce avec quinte absente » ;
- **sans fondamentale** (rootless) : la fondamentale candidate n'est pas
  dans la sonorite ; elle est **declaree absente**, jamais fabriquee ;
- **quinte seule / puissance** : fondamentale + quinte sans tierce.

Chaque constat porte les intervalles manquants explicites : aucune note
n'est ajoutee pour completer l'accord.
"""

from __future__ import annotations

from dataclasses import dataclass

from .fundamental import Fundamental
from .models import Sonority, pc
from .qualities import Quality, SPECS


@dataclass(frozen=True, slots=True)
class Completeness:
    """Constat d'incompletude pour une lecture (fondamentale + qualite)."""

    root: int
    quality: Quality
    root_present: bool
    present_core: tuple[int, ...]
    missing_core: tuple[int, ...]
    missing_shell: tuple[int, ...]
    extras: tuple[int, ...]
    kind: str

    @property
    def is_complete(self) -> bool:
        return self.kind == "complet"

    @property
    def is_shell(self) -> bool:
        return self.kind == "coquille"

    @property
    def is_rootless(self) -> bool:
        return not self.root_present

    @property
    def is_power(self) -> bool:
        return self.kind == "quinte seule"

    @property
    def missing_names(self) -> tuple[str, ...]:
        """Noms lisibles des membres du noyau absents."""
        names = {0: "fondamentale", 3: "tierce mineure", 4: "tierce majeure",
                 6: "quinte diminuee", 7: "quinte juste", 8: "quinte augmentee",
                 9: "sixte / septieme diminuee", 10: "septieme mineure",
                 11: "septieme majeure"}
        return tuple(names.get(i, f"intervalle {i}") for i in self.missing_core)

    def to_dict(self) -> dict[str, object]:
        return {
            "root": self.root,
            "quality": self.quality.value,
            "kind": self.kind,
            "root_present": self.root_present,
            "present_core": list(self.present_core),
            "missing_core": list(self.missing_core),
            "missing_shell": list(self.missing_shell),
            "missing_names": list(self.missing_names),
            "extras": list(self.extras),
            "rootless": self.is_rootless,
            "shell": self.is_shell,
            "power": self.is_power,
            "complete": self.is_complete,
        }


def _classify(root_present: bool, missing_core: tuple[int, ...], missing_shell: tuple[int, ...]) -> str:
    if not missing_core:
        return "complet"
    if not root_present:
        return "sans fondamentale"
    thirds = {3, 4}
    fifths = {6, 7, 8}
    missing_thirds = [i for i in missing_core if i in thirds]
    if missing_thirds:
        # la tierce manque : puissance (fondamentale + quinte) ou lecture endommagee
        if all(i in thirds | fifths for i in missing_core):
            return "quinte seule"
        return "incomplet"
    if all(i in fifths for i in missing_core):
        return "coquille"
    return "coquille partielle"


def completeness_from_fundamental(fundamental: Fundamental) -> Completeness:
    """Constat d'incompletude derive d'un candidat fondamentale."""
    gab = SPECS[fundamental.quality]
    core = set(gab.core)
    rel = frozenset((pitch - fundamental.root) % 12 for pitch in fundamental.observed)
    present_core = tuple(sorted(core & rel))
    kind = _classify(
        fundamental.root_present,
        fundamental.missing_core,
        fundamental.missing_shell,
    )
    return Completeness(
        root=fundamental.root,
        quality=fundamental.quality,
        root_present=fundamental.root_present,
        present_core=present_core,
        missing_core=fundamental.missing_core,
        missing_shell=fundamental.missing_shell,
        extras=fundamental.extras,
        kind=kind,
    )


def analyze_completeness(sonority: Sonority, root: int, quality: Quality) -> Completeness:
    """Constat d'incompletude d'une lecture imposee sur une sonorite."""
    root = pc(root)
    gab = SPECS[quality]
    core = set(gab.core)
    shell = set(gab.shell)
    observed = frozenset(sonority.pitch_classes)
    rel = frozenset((pitch - root) % 12 for pitch in observed)
    allowed = set(gab.all_intervals)
    missing_core = tuple(sorted(core - rel))
    missing_shell = tuple(sorted(shell - rel))
    extras = tuple(sorted(rel - allowed))
    present_core = tuple(sorted(core & rel))
    root_present = root in observed
    kind = _classify(root_present, missing_core, missing_shell)
    return Completeness(
        root=root,
        quality=quality,
        root_present=root_present,
        present_core=present_core,
        missing_core=missing_core,
        missing_shell=missing_shell,
        extras=extras,
        kind=kind,
    )


def shell_voicing(sonority: Sonority, root: int, quality: Quality) -> bool:
    """Vrai si la sonorite est une coquille de la qualite (coquille presente, noyau incomplet)."""
    return analyze_completeness(sonority, root, quality).is_shell


def rootless(sonority: Sonority, root: int) -> bool:
    """Vrai si la fondamentale candidate est absente de la sonorite."""
    return root % 12 not in set(sonority.pitch_classes)
