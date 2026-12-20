"""Chaînes de dominantes sur chiffrages romains — chantier 15.

Adapte le contrat ``harmony.extended_dominant_path`` aux chiffrages
existants (`harmony.chords.RomanChord`) : dans une suite romaine, ce
module **évalue** la chaîne de dominantes maximale — chaque nœud décrit
une dominante (`harmony.functions.describes_dominant`, caractère déjà
porté par le type du chiffrage, sans exiger la même qualité à tous les
nœuds) et chaque racine avance de +5 demi-tons modulo 12. Il ne
construit rien : `tonicization.applied_chain`, qui reconstruit la
chaîne appliquée depuis une cible, n'est ni réimplémenté ni appelé.

La racine absolue d'un chiffrage est obtenue par
`harmony.chords.realize` (son champ ``root``) : `RomanChord` de
`harmony.chords` ne porte pas de méthode `root_pc` — la logique
secondaire canonique (``V/V`` => racine du degré visé + 7) est celle de
`realize`, réutilisée telle quelle via `roman_root_pc`.

La cible d'une chaîne est distinguée de sa dernière dominante : si le
chiffrage suivant la dernière dominante a pour racine `target_pc`, il
est rendu comme **cible racinaire observée** (`observed_root_target`),
sans aucun verdict cadentiel — aucune cadence n'est cherchée ni
affirmée ici. Les arêtes internes dominant->dominant sont classées par
`harmony.progression.classify_motion` existant.

Une dominante isolée (suivie d'un chiffrage sans relation +5, ou en fin
de suite) rend un chemin de `dominant_count` 1, `is_chain=False` : ce
n'est pas une chaîne. Une suite sans aucun nœud dominant ne rend aucun
chemin, même si ses racines montent par quartes en classes de hauteur.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Sequence

from anamu.harmony.chords import RomanChord, realize
from anamu.harmony.functions import describes_dominant
from anamu.harmony.pitch import Key, pc
from anamu.harmony.progression import Motion, classify_motion

__all__ = [
    "NOTICE",
    "ExtendedDominantEdge",
    "ExtendedDominantTerminalEdge",
    "ExtendedDominantPath",
    "roman_root_pc",
    "analyze_extended_dominant_paths",
    "find_extended_dominant_paths",
    "maximal_extended_dominant_path",
]

#: Mention portée par chaque chemin évalué.
NOTICE = (
    "chaîne descriptive sur chiffrages romains : racines en classes de "
    "hauteur modulo 12, pas +5 ; la cible racinaire observée ne vaut ni "
    "cadence ni centre tonal établi"
)


def roman_root_pc(roman: RomanChord, key: Key) -> int:
    """Classe de hauteur de la fondamentale d'un chiffrage dans `key`.

    Réutilise `harmony.chords.realize` : pour une dominante secondaire,
    la racine est celle du degré visé (+7 demi-tons, -1 pour une
    sensible diminuée), jamais reconstruite localement.
    """
    return realize(roman, key).root


@dataclass(frozen=True, slots=True)
class ExtendedDominantEdge:
    """Arête interne dominant -> dominant d'une chaîne (+5 modulo 12)."""

    from_index: int
    to_index: int
    source: RomanChord
    target: RomanChord
    from_root_pc: int
    to_root_pc: int
    interval_pc: int = 5
    motion: Motion | None = None

    def to_dict(self) -> dict[str, object]:
        return {
            "from_index": self.from_index,
            "to_index": self.to_index,
            "source": self.source.label(),
            "target": self.target.label(),
            "from_root_pc": self.from_root_pc,
            "to_root_pc": self.to_root_pc,
            "interval_pc": self.interval_pc,
            "motion": self.motion.to_dict() if self.motion is not None else None,
        }


@dataclass(frozen=True, slots=True)
class ExtendedDominantTerminalEdge:
    """Arête de la dernière dominante vers la cible racinaire observée.

    Le chiffrage cible n'est rendu qu'à sa racine (``target_pc``),
    observée dans la suite : statut `observed_root_target`, aucun
    verdict cadentiel n'est porté.
    """

    from_index: int
    to_index: int
    source: RomanChord
    observed_target: RomanChord
    from_root_pc: int
    target_pc: int
    interval_pc: int = 5
    status: str = "observed_root_target"
    cadential_verdict: str | None = None

    def to_dict(self) -> dict[str, object]:
        return {
            "from_index": self.from_index,
            "to_index": self.to_index,
            "source": self.source.label(),
            "observed_target": self.observed_target.label(),
            "from_root_pc": self.from_root_pc,
            "to_root_pc": self.target_pc,
            "target_pc": self.target_pc,
            "interval_pc": self.interval_pc,
            "status": self.status,
            "cadential_verdict": self.cadential_verdict,
        }


@dataclass(frozen=True, slots=True)
class ExtendedDominantPath:
    """Run maximal de dominantes reliées par pas +5 modulo 12.

    ``dominant_count`` compte les seuls nœuds dominants ; la cible
    éventuelle n'est jamais comptée comme dominante. ``target_pc`` est
    la racine qu'un pas +5 depuis la dernière dominante viserait ;
    ``target_observed`` dit si un chiffrage de cette racine suit
    effectivement dans la suite (arête terminale observée). Une chaîne
    exige ``dominant_count >= 2``.
    """

    chords: tuple[RomanChord, ...]
    root_pcs: tuple[int, ...]
    start_index: int
    edges: tuple[ExtendedDominantEdge, ...] = ()
    terminal_edge: ExtendedDominantTerminalEdge | None = None
    notice: str = NOTICE

    @property
    def dominant_count(self) -> int:
        return len(self.chords)

    @property
    def is_chain(self) -> bool:
        return self.dominant_count >= 2

    @property
    def end_index(self) -> int:
        return self.start_index + self.dominant_count - 1

    @property
    def target_pc(self) -> int:
        return pc(self.root_pcs[-1] + 5)

    @property
    def target_observed(self) -> bool:
        return self.terminal_edge is not None

    def to_dict(self) -> dict[str, object]:
        return {
            "dominant_count": self.dominant_count,
            "is_chain": self.is_chain,
            "start_index": self.start_index,
            "end_index": self.end_index,
            "target_pc": self.target_pc,
            "target_observed": self.target_observed,
            "chords": [c.label() for c in self.chords],
            "root_pcs": list(self.root_pcs),
            "edges": [e.to_dict() for e in self.edges],
            "terminal_edge": (
                self.terminal_edge.to_dict()
                if self.terminal_edge is not None
                else None
            ),
            "notice": self.notice,
        }


def analyze_extended_dominant_paths(
    chords: Sequence[RomanChord],
    key: Key,
) -> tuple[ExtendedDominantPath, ...]:
    """Runs maximaux de dominantes à pas +5 dans une suite de chiffrages.

    Chaque run maximal de nœuds décrivant une dominante
    (`describes_dominant`) dont les racines avancent de +5 demi-tons
    modulo 12 est rendu séparément ; une racine qui interrompt le pas
    +5 coupe le run, et le reste de la suite est évalué à part. Un run
    d'un seul nœud est rendu avec ``is_chain=False``. Si le chiffrage
    suivant le run a la racine ``target_pc``, il est attaché comme
    arête terminale à cible racinaire observée, sans verdict
    cadentiel. Aucune qualité commune n'est exigée entre nœuds.
    """
    suite = tuple(chords)
    roots = tuple(roman_root_pc(c, key) for c in suite)
    dominant = tuple(describes_dominant(c) for c in suite)

    paths: list[ExtendedDominantPath] = []
    i = 0
    while i < len(suite):
        if not dominant[i]:
            i += 1
            continue
        j = i
        while (
            j + 1 < len(suite)
            and dominant[j + 1]
            and roots[j + 1] == pc(roots[j] + 5)
        ):
            j += 1
        target_pc = pc(roots[j] + 5)
        edges = tuple(
            ExtendedDominantEdge(
                from_index=k,
                to_index=k + 1,
                source=suite[k],
                target=suite[k + 1],
                from_root_pc=roots[k],
                to_root_pc=roots[k + 1],
                motion=classify_motion(suite[k], suite[k + 1]),
            )
            for k in range(i, j)
        )
        terminal: ExtendedDominantTerminalEdge | None = None
        if j + 1 < len(suite) and roots[j + 1] == target_pc:
            terminal = ExtendedDominantTerminalEdge(
                from_index=j,
                to_index=j + 1,
                source=suite[j],
                observed_target=suite[j + 1],
                from_root_pc=roots[j],
                target_pc=target_pc,
            )
        paths.append(
            ExtendedDominantPath(
                chords=suite[i : j + 1],
                root_pcs=roots[i : j + 1],
                start_index=i,
                edges=edges,
                terminal_edge=terminal,
            )
        )
        i = j + 1
    return tuple(paths)


find_extended_dominant_paths = analyze_extended_dominant_paths


def maximal_extended_dominant_path(
    chords: Sequence[RomanChord],
    key: Key,
) -> ExtendedDominantPath | None:
    """Le chemin au plus grand `dominant_count` (premier maximal en cas d'égalité)."""
    paths = analyze_extended_dominant_paths(chords, key)
    if not paths:
        return None
    return max(paths, key=lambda p: p.dominant_count)
