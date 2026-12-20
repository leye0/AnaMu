"""Dominantes altérées : contrat pur des tensions ♭9 / ♯9 / ♯11 / ♭13 — chantier 17.

Reprise, sans réimplémentation de la détection, de la sémantique historique
de ``analysis/anamu_analysis/altered_dominant.py`` (lignes 6-19) :

- les correspondances de classes relatives (mod 12 depuis la fondamentale
  de dominante) ``1 = ♭9``, ``3 = ♯9 / tierce mineure enharmonique``,
  ``6 = ♭5 / ♯11``, ``8 = ♯5 / ♭13`` — voir ``ALTERATIONS`` ;
- les flags de présence des degrés naturels concurrents ``rel2`` (neuvième
  naturelle), ``rel4`` (tierce majeure, l'« onzième » de la dominante),
  ``rel7`` (quinte naturelle) et ``rel9`` (treizième naturelle) ;
- les conflits explicites entre degré naturel et altération concurrente :
  une classe seule ne permet jamais de décider qu'une tension altérée
  *remplace* le degré naturel homonyme — les deux sont exposés côte à côte.

Le module est pur et sérialisable : il travaille sur des classes de hauteur
(entiers 0..11), ne lit ni document ni corpus, n'a aucun effet de bord à
l'import. Depuis des classes MIDI seules, **aucune graphie n'est affirmée** :
aux rel3/rel6/rel8, chaque hypothèse de graphie reste une hypothèse
multiple, jamais tranchée.

Sens analyse : ``alteration_description(root, relative_pc, pcs)`` — pour une
classe relative donnée et une collection observée, dit si elle est une
tension altérée, quelles graphies elle admet et quels degrés naturels la
contredisent ou coexistent avec elle. Une classe relative hors
``{1, 3, 6, 8}`` n'est **jamais** classée tension altérée : la description
rend ``status="unknown"`` et ``spelling_hypotheses=()``.

Sens composition : ``describe_collection(root, pcs)`` énumère les tensions
altérées présentes dans une collection et leurs conflits, pour vérifier une
réalisation proposée sans la décider à la place du compositeur.
"""

from __future__ import annotations

import json
from collections.abc import Iterable
from dataclasses import dataclass
from enum import Enum

from anamu.harmony.pitch import pc

#: Correspondances historiques (repris de ``anamu_analysis.altered_dominant``) :
#: classe relative (mod 12) -> hypothèses de graphie enharmoniques.
#: rel1 = bémol 9 ; rel3 = #9 ou tierce mineure (graphie non affirmée depuis
#: les classes seules) ; rel6 = b5/#11 ; rel8 = #5/b13.
ALTERATIONS: dict[int, tuple[str, ...]] = {
    1: ("flat_ninth",),
    3: ("sharp_ninth", "minor_third_enharmonic"),
    6: ("flat_fifth", "sharp_eleventh"),
    8: ("sharp_fifth", "flat_thirteenth"),
}

#: Libellés lisibles des tensions, parallèles aux hypothèses historiques.
ALTERATION_LABELS: dict[int, tuple[str, ...]] = {
    1: ("b9",),
    3: ("#9", "m3_enharmonic"),
    6: ("b5", "#11"),
    8: ("#5", "b13"),
}

#: Classes relatives des degrés naturels concurrents, repris des flags
#: historiques : rel2 = neuvième naturelle, rel4 = tierce majeure,
#: rel7 = quinte naturelle, rel9 = treizième naturelle.
NATURAL_NINTH_REL = 2
NATURAL_THIRD_REL = 4
NATURAL_FIFTH_REL = 7
NATURAL_THIRTEENTH_REL = 9

#: Pour chaque altération, le degré naturel concurrent dont la présence
#: entre en conflit avec l'altération (même famille, autre classe).
#: rel1 (♭9) contre rel2 (9 naturelle) ; rel3 (♯9) contre rel4 (tierce
#: majeure) ; rel6 (♭5/♯11) contre rel7 (quinte naturelle) ; rel8 (♯5/♭13)
#: contre rel9 (treizième naturelle).
_CONCURRENT_NATURAL: dict[int, tuple[int, str]] = {
    1: (NATURAL_NINTH_REL, "natural_ninth"),
    3: (NATURAL_THIRD_REL, "major_third"),
    6: (NATURAL_FIFTH_REL, "natural_fifth"),
    8: (NATURAL_THIRTEENTH_REL, "natural_thirteenth"),
}


class AlterationStatus(str, Enum):
    """Issue d'une description de classe relative."""

    ALTERED = "altered"
    """Classe dans ``ALTERATIONS`` : tension altérée (graphies hypothétiques)."""

    UNKNOWN = "unknown"
    """Hors ``ALTERATIONS`` : jamais classée tension altérée."""


@dataclass(frozen=True, slots=True)
class AlterationConflict:
    """Conflit explicite entre un degré naturel et l'altération concurrente.

    ``natural_relative`` est la classe relative du degré naturel présent
    (rel2/rel4/rel7/rel9) ; ``altered_relative`` celle de l'altération
    décrite. Les deux classes coexistent dans la collection observée : le
    conflit est exposé, jamais résolu en silence — depuis les classes
    seules, on ne sait pas si le degré naturel est remplacé par l'altération
    ou s'ils cohabitent.
    """

    natural_relative: int
    natural_label: str
    altered_relative: int
    altered_hypotheses: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "natural_relative": self.natural_relative,
            "natural_label": self.natural_label,
            "altered_relative": self.altered_relative,
            "altered_hypotheses": list(self.altered_hypotheses),
        }


@dataclass(frozen=True, slots=True)
class AlterationDescription:
    """Description sérialisable d'une classe relative face à une collection."""

    root: int
    relative_pc: int
    pitch_class: int
    status: AlterationStatus
    spelling_hypotheses: tuple[str, ...]
    labels: tuple[str, ...]
    natural_fifth_present: bool
    natural_ninth_present: bool
    major_third_present: bool
    natural_thirteenth_present: bool
    conflicts: tuple[AlterationConflict, ...]

    @property
    def is_altered(self) -> bool:
        return self.status is AlterationStatus.ALTERED

    @property
    def enharmonically_ambiguous(self) -> bool:
        """Plusieurs graphies possibles pour cette classe (rel3/rel6/rel8)."""
        return len(self.spelling_hypotheses) > 1

    @property
    def has_conflict(self) -> bool:
        return bool(self.conflicts)

    def to_dict(self) -> dict[str, object]:
        return {
            "relative_pc": self.relative_pc,
            "pitch_class": self.pitch_class,
            "status": self.status.value,
            "is_altered": self.is_altered,
            "spelling_hypotheses": list(self.spelling_hypotheses),
            "labels": list(self.labels),
            "enharmonically_ambiguous": self.enharmonically_ambiguous,
            "natural_fifth_present": self.natural_fifth_present,
            "natural_ninth_present": self.natural_ninth_present,
            "major_third_present": self.major_third_present,
            "natural_thirteenth_present": self.natural_thirteenth_present,
            "conflicts": [c.to_dict() for c in self.conflicts],
            "has_conflict": self.has_conflict,
        }


def _relative_classes(root: int, pcs: Iterable[int]) -> frozenset[int]:
    r = pc(root)
    return frozenset((pc(p) - r) % 12 for p in pcs)


def alteration_description(
    root: int, relative_pc: int, pcs: Iterable[int] = ()
) -> AlterationDescription:
    """Décrit une classe relative (rel1/rel3/rel6/rel8) face à une collection.

    Reprend ``alteration_description`` historique : les flags de présence
    des degrés naturels rel2 (neuvième), rel4 (tierce majeure), rel7
    (quinte) et rel9 (treizième) sont calculés depuis ``pcs`` ; toute
    coexistence entre le degré naturel concurrent et l'altération est
    signalée dans ``conflicts``.

    Une classe relative hors ``ALTERATIONS`` rend ``status="unknown"``,
    ``spelling_hypotheses=()`` — elle n'est jamais classée tension altérée.
    Depuis des classes MIDI seules, aucune graphie n'est affirmée : les
    hypothèses restent multiples aux rel3/rel6/rel8.
    """
    r = pc(root)
    rel = pc(relative_pc)
    relative = _relative_classes(r, pcs)
    natural_fifth_present = NATURAL_FIFTH_REL in relative
    natural_ninth_present = NATURAL_NINTH_REL in relative
    major_third_present = NATURAL_THIRD_REL in relative
    natural_thirteenth_present = NATURAL_THIRTEENTH_REL in relative

    hypotheses = ALTERATIONS.get(rel)
    if hypotheses is None:
        return AlterationDescription(
            root=r,
            relative_pc=rel,
            pitch_class=pc(r + rel),
            status=AlterationStatus.UNKNOWN,
            spelling_hypotheses=(),
            labels=(),
            natural_fifth_present=natural_fifth_present,
            natural_ninth_present=natural_ninth_present,
            major_third_present=major_third_present,
            natural_thirteenth_present=natural_thirteenth_present,
            conflicts=(),
        )

    conflicts: tuple[AlterationConflict, ...] = ()
    natural_rel, natural_label = _CONCURRENT_NATURAL[rel]
    if natural_rel in relative:
        conflicts = (
            AlterationConflict(
                natural_relative=natural_rel,
                natural_label=natural_label,
                altered_relative=rel,
                altered_hypotheses=hypotheses,
            ),
        )

    return AlterationDescription(
        root=r,
        relative_pc=rel,
        pitch_class=pc(r + rel),
        status=AlterationStatus.ALTERED,
        spelling_hypotheses=hypotheses,
        labels=ALTERATION_LABELS[rel],
        natural_fifth_present=natural_fifth_present,
        natural_ninth_present=natural_ninth_present,
        major_third_present=major_third_present,
        natural_thirteenth_present=natural_thirteenth_present,
        conflicts=conflicts,
    )


@dataclass(frozen=True, slots=True)
class AlteredCollectionReport:
    """Tensions altérées présentes dans une collection, face à ``root``."""

    root: int
    observed_pcs: tuple[int, ...]
    relative_pcs: tuple[int, ...]
    alterations: tuple[AlterationDescription, ...]

    @property
    def altered(self) -> tuple[AlterationDescription, ...]:
        return tuple(a for a in self.alterations if a.is_altered)

    @property
    def has_conflict(self) -> bool:
        return any(a.has_conflict for a in self.alterations)

    def to_dict(self) -> dict[str, object]:
        return {
            "root": self.root,
            "observed_pcs": list(self.observed_pcs),
            "relative_pcs": list(self.relative_pcs),
            "alterations": [a.to_dict() for a in self.alterations],
            "altered_relative_pcs": [a.relative_pc for a in self.altered],
            "has_conflict": self.has_conflict,
        }


def describe_collection(root: int, pcs: Iterable[int]) -> AlteredCollectionReport:
    """Énumère les tensions altérées **présentes** dans ``pcs`` face à ``root``.

    Seules les classes relatives présentes et dans ``ALTERATIONS`` sont
    décrites comme altérées ; chaque description porte ses flags de degrés
    naturels et ses conflits éventuels. Les classes hors ``ALTERATIONS``
    présentes dans la collection ne produisent aucune altération.
    """
    r = pc(root)
    observed = tuple(sorted({pc(p) for p in pcs}))
    relative = tuple(sorted({pc(p - r) for p in observed}))
    alterations = tuple(
        alteration_description(r, rel, observed)
        for rel in ALTERATIONS
        if rel in relative
    )
    return AlteredCollectionReport(
        root=r,
        observed_pcs=observed,
        relative_pcs=relative,
        alterations=alterations,
    )


def example_report() -> dict[str, object]:
    """Rapport de démonstration : les quatre altérations et un conflit.

    Racine C (0) pour chaque cas, lectures depuis des classes seules :

    - rel1 seul : ♭9 (nom unique, aucune ambiguïté) ;
    - rel3 seul : ♯9 / tierce mineure enharmonique (graphies multiples) ;
    - rel6 + rel7 : ♭5/♯11 en conflit avec la quinte naturelle présente ;
    - rel8 seul : ♯5/♭13 (graphies multiples) ;
    - rel2 seul : classe hors ``ALTERATIONS`` — inconnue, jamais une tension
      altérée.
    """
    cases = [
        ("flat_ninth", 0, (0, 1)),
        ("sharp_ninth_ambiguous", 0, (0, 3)),
        ("flat_fifth_conflict", 0, (0, 6, 7)),
        ("sharp_fifth_ambiguous", 0, (0, 8)),
        ("unknown_natural_ninth", 0, (0, 2)),
    ]
    return {
        "cases": [
            {"name": name, "report": describe_collection(root, pcs).to_dict()}
            for name, root, pcs in cases
        ],
        "unknown_description": alteration_description(0, 2, (0, 2)).to_dict(),
    }


def main() -> None:
    print(json.dumps(example_report(), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()


__all__ = [
    "ALTERATIONS",
    "ALTERATION_LABELS",
    "NATURAL_FIFTH_REL",
    "NATURAL_NINTH_REL",
    "NATURAL_THIRD_REL",
    "NATURAL_THIRTEENTH_REL",
    "AlterationConflict",
    "AlterationDescription",
    "AlterationStatus",
    "AlteredCollectionReport",
    "alteration_description",
    "describe_collection",
    "example_report",
]
