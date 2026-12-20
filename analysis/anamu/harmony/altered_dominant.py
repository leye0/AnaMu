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
(entiers 0..11) et, en lecture verticale, sur les touches enregistrées d'une
``Sonority`` fournie ; il ne lit ni document ni corpus et n'a aucun effet de
bord à l'import. Depuis des classes MIDI seules, **aucune graphie n'est
affirmée** : aux rel3/rel6/rel8, chaque hypothèse de graphie reste une
hypothèse multiple, jamais tranchée.

Sens analyse : ``alteration_description(root, relative_pc, pcs)`` — pour une
classe relative donnée et une collection observée, dit si elle est une
tension altérée, quelles graphies elle admet et quels degrés naturels la
contredisent ou coexistent avec elle. Une classe relative hors
``{1, 3, 6, 8}`` n'est **jamais** classée tension altérée : la description
rend ``status="unknown"`` et ``spelling_hypotheses=()``.

Sens composition : ``describe_collection(root, pcs)`` énumère les tensions
altérées présentes dans une collection et leurs conflits, pour vérifier une
réalisation proposée sans la décider à la place du compositeur.
``propose_altered_dominant(root, tensions, ...)`` construit dans le sens
inverse un gabarit borné au niveau des classes de hauteur depuis la
coquille DOM7 : fondamentale, tierce majeure rel4 et septième mineure
rel10 requises, quinte naturelle rel7 optionnelle, tensions demandées
parmi rel1/rel3/rel6/rel8. La proposition donne les classes ajoutées ou
retirées par rapport au DOM7 naturel {0, 4, 7, 10}, les hypothèses de
graphie et les conflits avec les degrés naturels ; aucun octave,
registre ni voicing n'est inventé. Une coquille incomplète rend la
proposition refusée (jamais valide) ; une tension hors {1, 3, 6, 8} est
inconnue et exclue du gabarit.

Lecture verticale d'un voicing DOM7 : ``reading_from_lecture``,
``readings_from_sonority`` et ``voicing_report`` classent chaque classe
observée d'une ``Lecture`` ou d'une ``Sonority`` face à un candidat
fondamental DOM7 précis (gabarit ``SPECS[Quality.DOM7]`` de
``anamu.sonority.qualities`` : coquille 0/4/10, quinte omissible 7,
extensions déclarées) — tension altérée constitutive, membre du noyau,
extension naturelle ou note étrangère — en citant les touches MIDI
porteuses. Plusieurs candidats compatibles conservent chacun leur lecture :
aucune lecture unique n'est promue. En recherche automatique depuis une
``Sonority``, un candidat DOM7 est compatible lorsque sa coquille est
complète (fondamentale, tierce majeure et septième mineure présentes) et
que seul le membre omissible du noyau — la quinte naturelle — peut manquer ;
un candidat imposé par une ``Lecture`` ou par ``root=`` est lu tel quel,
même incomplet ou sans fondamentale.
"""

from __future__ import annotations

import json
from collections.abc import Iterable
from dataclasses import dataclass
from enum import Enum

from anamu.harmony.pitch import pc
from anamu.sonority.fundamental import Fundamental, fundamental_candidates
from anamu.sonority.models import Sonority
from anamu.sonority.qualities import SPECS, Quality
from anamu.sonority.reading import Lecture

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


class VoicingToneKind(str, Enum):
    """Classification d'une classe observée dans un voicing DOM7 candidat.

    La partition est dérivée du gabarit DOM7 déclaré dans
    ``anamu.sonority.qualities`` (coquille 0/4/10, quinte omissible 7,
    extensions déclarées) et des altérations du présent contrat :

    - ``core`` : membre du noyau DOM7 (rel0, rel4, rel7, rel10) ;
    - ``altered_tension`` : extension altérée constitutive du voicing
      (rel1, rel3, rel6 ou rel8, dans ``ALTERATIONS``) ;
    - ``natural_extension`` : extension déclarée non altérée
      (rel2, rel5 ou rel9) ;
    - ``foreign`` : classe hors ``all_intervals`` du gabarit DOM7
      (rel11 dans le gabarit actuel). Une telle classe n'est jamais
      absorbée comme tension de dominante : elle est listée comme
      étrangère, avec ses touches porteuses.
    """

    CORE = "core"
    ALTERED_TENSION = "altered_tension"
    NATURAL_EXTENSION = "natural_extension"
    FOREIGN = "foreign"


@dataclass(frozen=True, slots=True)
class VoicingTone:
    """Une classe observée classée face à un candidat DOM7 précis.

    ``carrier_keys`` cite les touches MIDI enregistrées de la sonorité qui
    portent cette classe (distinctes, triées). Pour une tension altérée,
    ``description`` est l'``AlterationDescription`` du contrat c17-vocab
    (hypothèses de graphie, flags rel2/rel4/rel7/rel9 et conflits) ; elle
    est ``None`` pour les autres classes.
    """

    relative_pc: int
    pitch_class: int
    carrier_keys: tuple[int, ...]
    kind: VoicingToneKind
    labels: tuple[str, ...] = ()
    spelling_hypotheses: tuple[str, ...] = ()
    description: AlterationDescription | None = None

    @property
    def is_altered_tension(self) -> bool:
        return self.kind is VoicingToneKind.ALTERED_TENSION

    @property
    def is_foreign(self) -> bool:
        return self.kind is VoicingToneKind.FOREIGN

    @property
    def has_conflict(self) -> bool:
        return self.description.has_conflict if self.description is not None else False

    def to_dict(self) -> dict[str, object]:
        base: dict[str, object] = {
            "relative_pc": self.relative_pc,
            "pitch_class": self.pitch_class,
            "kind": self.kind.value,
            "carrier_keys": list(self.carrier_keys),
            "labels": list(self.labels),
            "hypotheses": list(self.labels),
            "spelling_hypotheses": list(self.spelling_hypotheses),
        }
        if self.description is None:
            return {**base, "has_conflict": False}
        merged = {**base, **self.description.to_dict()}
        merged["kind"] = self.kind.value
        merged["carrier_keys"] = list(self.carrier_keys)
        merged["hypotheses"] = list(self.labels)
        return merged


@dataclass(frozen=True, slots=True)
class DominantVoicingReading:
    """Lecture des tensions d'un voicing pour **un** candidat DOM7 précis.

    ``tones`` classe toutes les classes observées (triées par classe
    relative) ; ``tensions``, ``natural_extensions`` et ``foreign_tones``
    en sont les sous-ensembles altéré, naturel et étranger. Les flags
    rel2/rel4/rel7/rel9 et les conflits sont ceux du contrat c17-vocab,
    calculés par ``alteration_description`` pour chaque tension et exposés
    aussi au niveau de la lecture, y compris sans tension altérée.
    """

    root: int
    quality: Quality
    keys: tuple[int, ...]
    pitch_classes: tuple[int, ...]
    relative_pcs: tuple[int, ...]
    tones: tuple[VoicingTone, ...]
    fundamental: Fundamental | None = None
    source_kind: str = "sonority"

    @property
    def tensions(self) -> tuple[VoicingTone, ...]:
        return tuple(t for t in self.tones if t.is_altered_tension)

    @property
    def core_tones(self) -> tuple[VoicingTone, ...]:
        return tuple(t for t in self.tones if t.kind is VoicingToneKind.CORE)

    @property
    def natural_extensions(self) -> tuple[VoicingTone, ...]:
        return tuple(t for t in self.tones if t.kind is VoicingToneKind.NATURAL_EXTENSION)

    @property
    def foreign_tones(self) -> tuple[VoicingTone, ...]:
        return tuple(t for t in self.tones if t.is_foreign)

    @property
    def foreign_keys(self) -> tuple[int, ...]:
        return tuple(sorted({k for t in self.foreign_tones for k in t.carrier_keys}))

    @property
    def root_present(self) -> bool:
        return 0 in self.relative_pcs

    @property
    def shell_complete(self) -> bool:
        return set(SPECS[Quality.DOM7].shell) <= set(self.relative_pcs)

    @property
    def major_third_present(self) -> bool:
        return NATURAL_THIRD_REL in self.relative_pcs

    @property
    def natural_fifth_present(self) -> bool:
        return NATURAL_FIFTH_REL in self.relative_pcs

    @property
    def natural_ninth_present(self) -> bool:
        return NATURAL_NINTH_REL in self.relative_pcs

    @property
    def natural_thirteenth_present(self) -> bool:
        return NATURAL_THIRTEENTH_REL in self.relative_pcs

    @property
    def has_altered_tension(self) -> bool:
        return bool(self.tensions)

    @property
    def has_conflict(self) -> bool:
        return any(t.has_conflict for t in self.tensions)

    @property
    def fundamental_score(self) -> float | None:
        return self.fundamental.score if self.fundamental is not None else None

    def to_dict(self) -> dict[str, object]:
        return {
            "root": self.root,
            "quality": self.quality.value,
            "source_kind": self.source_kind,
            "keys": list(self.keys),
            "pitch_classes": list(self.pitch_classes),
            "relative_pcs": list(self.relative_pcs),
            "root_present": self.root_present,
            "shell_complete": self.shell_complete,
            "major_third_present": self.major_third_present,
            "natural_fifth_present": self.natural_fifth_present,
            "natural_ninth_present": self.natural_ninth_present,
            "natural_thirteenth_present": self.natural_thirteenth_present,
            "has_altered_tension": self.has_altered_tension,
            "has_conflict": self.has_conflict,
            "fundamental_score": self.fundamental_score,
            "fundamental": (
                self.fundamental.to_dict() if self.fundamental is not None else None
            ),
            "tones": [t.to_dict() for t in self.tones],
            "tensions": [t.to_dict() for t in self.tensions],
            "natural_extensions": [t.to_dict() for t in self.natural_extensions],
            "foreign_tones": [t.to_dict() for t in self.foreign_tones],
            "foreign_keys": list(self.foreign_keys),
        }


@dataclass(frozen=True, slots=True)
class DominantVoicingReport:
    """Toutes les lectures DOM7 compatibles d'une même source verticale.

    ``ambiguous`` est vrai dès que plusieurs candidats coexistent : leurs
    lectures sont conservées côte à côte, jamais fusionnées ni réduites à
    la meilleure.
    """

    keys: tuple[int, ...]
    pitch_classes: tuple[int, ...]
    readings: tuple[DominantVoicingReading, ...] = ()

    @property
    def reading_count(self) -> int:
        return len(self.readings)

    @property
    def ambiguous(self) -> bool:
        return len(self.readings) > 1

    def to_dict(self) -> dict[str, object]:
        return {
            "keys": list(self.keys),
            "pitch_classes": list(self.pitch_classes),
            "reading_count": self.reading_count,
            "ambiguous": self.ambiguous,
            "readings": [r.to_dict() for r in self.readings],
        }


def _reading_for_candidate(
    root: int,
    sonority: Sonority,
    *,
    fundamental: Fundamental | None,
    source_kind: str,
) -> DominantVoicingReading:
    """Classe les tons observés face à ``root`` selon le gabarit DOM7."""
    r = pc(root)
    observed = sonority.pitch_classes
    relative_pcs = tuple(sorted({pc(p - r) for p in observed}))
    spec_dom7 = SPECS[Quality.DOM7]
    allowed = set(spec_dom7.all_intervals)
    core = set(spec_dom7.core)
    tones: list[VoicingTone] = []
    for rel in relative_pcs:
        pitch_class = pc(r + rel)
        carriers = tuple(sorted({k for k in sonority.keys if pc(k) == pitch_class}))
        if rel not in allowed:
            # Hors gabarit DOM7 : étrangère, jamais une tension absorbée.
            tones.append(
                VoicingTone(rel, pitch_class, carriers, VoicingToneKind.FOREIGN)
            )
        elif rel in ALTERATIONS:
            tones.append(
                VoicingTone(
                    relative_pc=rel,
                    pitch_class=pitch_class,
                    carrier_keys=carriers,
                    kind=VoicingToneKind.ALTERED_TENSION,
                    labels=ALTERATION_LABELS[rel],
                    spelling_hypotheses=ALTERATIONS[rel],
                    description=alteration_description(r, rel, observed),
                )
            )
        elif rel in core:
            tones.append(VoicingTone(rel, pitch_class, carriers, VoicingToneKind.CORE))
        else:
            tones.append(
                VoicingTone(rel, pitch_class, carriers, VoicingToneKind.NATURAL_EXTENSION)
            )
    return DominantVoicingReading(
        root=r,
        quality=Quality.DOM7,
        keys=tuple(sonority.keys),
        pitch_classes=observed,
        relative_pcs=relative_pcs,
        tones=tuple(tones),
        fundamental=fundamental,
        source_kind=source_kind,
    )


def reading_from_lecture(lecture: Lecture) -> DominantVoicingReading | None:
    """Lit les tensions d'une ``Lecture`` dont le candidat est DOM7.

    Le candidat fondamental de la lecture est respecté tel quel — y compris
    imposé, incomplet ou sans fondamentale — et la lecture y reste liée.
    Une lecture d'une autre qualité ne produit aucune lecture de dominante :
    ses classes ne sont pas absorbées comme tensions altérées.
    """
    if lecture.quality is not Quality.DOM7:
        return None
    return _reading_for_candidate(
        lecture.root,
        lecture.sonority,
        fundamental=lecture.fundamental,
        source_kind="lecture",
    )


def readings_from_lectures(
    lectures: Iterable[Lecture],
) -> tuple[DominantVoicingReading, ...]:
    """Lit chaque ``Lecture`` DOM7 d'une collection, sans en promouvoir une.

    Les lectures d'autres qualités sont écartées (``None`` chez
    ``reading_from_lecture``) ; les lectures DOM7 compatibles sont toutes
    conservées, chacune liée à son propre candidat fondamental.
    """
    readings: list[DominantVoicingReading] = []
    for lecture in lectures:
        reading = reading_from_lecture(lecture)
        if reading is not None:
            readings.append(reading)
    return tuple(readings)


def readings_from_sonority(
    sonority: Sonority, *, root: int | None = None
) -> DominantVoicingReport:
    """Lit les tensions DOM7 d'une ``Sonority``, candidat par candidat.

    Sans ``root``, les candidats retenus sont les fondamentales DOM7
    compatibles au sens du gabarit déclaré : coquille complète
    (fondamentale, tierce majeure rel4 et septième mineure rel10 présentes)
    et seul membre omissible du noyau absent au plus, la quinte naturelle
    rel7. Les candidats ainsi retenus sont triés par score de fondamentale
    puis par racine, mais **tous** sont conservés — le meilleur n'écrase
    pas les autres. Les candidats DOM7 incomplets ou sans fondamentale
    restent accessibles par ``reading_from_lecture`` ou par ``root=``.

    Avec ``root``, la lecture est liée à ce candidat précis, même si sa
    coquille est incomplète.
    """
    candidates = fundamental_candidates(sonority, limit=144)
    dom7_by_root = {f.root: f for f in candidates if f.quality is Quality.DOM7}
    if root is not None:
        r = pc(root)
        readings = (
            _reading_for_candidate(
                r, sonority, fundamental=dom7_by_root.get(r), source_kind="sonority"
            ),
        )
        return DominantVoicingReport(
            keys=tuple(sonority.keys),
            pitch_classes=sonority.pitch_classes,
            readings=readings,
        )
    compatible = [
        f
        for f in dom7_by_root.values()
        if f.shell_complete and set(f.missing_core) <= {NATURAL_FIFTH_REL}
    ]
    compatible.sort(key=lambda f: (-f.score, f.root))
    readings_tuple = tuple(
        _reading_for_candidate(
            f.root, sonority, fundamental=f, source_kind="sonority"
        )
        for f in compatible
    )
    return DominantVoicingReport(
        keys=tuple(sonority.keys),
        pitch_classes=sonority.pitch_classes,
        readings=readings_tuple,
    )


def voicing_report(
    source: Lecture | Sonority | Iterable[Lecture] | Iterable[int],
    *,
    root: int | None = None,
) -> DominantVoicingReport:
    """Rapport unifié depuis une ``Lecture``, des lectures ou une ``Sonority``.

    ``root`` ne s'applique qu'aux sources ``Sonority`` / touches ; pour une
    ``Lecture``, le candidat est celui de la lecture (un ``root`` différent
    est refusé plutôt qu'ignoré). Pour une collection de lectures issues
    d'une même sonorité, ``keys`` est celle de cette sonorité ; sinon il
    est vide et chaque lecture porte ses propres touches.
    """
    if isinstance(source, Lecture):
        if root is not None and pc(root) != source.root:
            raise ValueError(
                f"root={pc(root)} incompatible avec la lecture DOM7 "
                f"de fondamentale {source.root}"
            )
        reading = reading_from_lecture(source)
        return DominantVoicingReport(
            keys=tuple(source.sonority.keys),
            pitch_classes=source.sonority.pitch_classes,
            readings=() if reading is None else (reading,),
        )
    if isinstance(source, Sonority):
        return readings_from_sonority(source, root=root)
    values = tuple(source)
    if not values:
        raise ValueError("source vide : aucune lecture DOM7 possible")
    if isinstance(values[0], Lecture):
        lectures = tuple(v for v in values if isinstance(v, Lecture))
        if root is not None and any(pc(root) != lect.root for lect in lectures):
            raise ValueError("root incompatible avec l'une des lectures fournies")
        readings = readings_from_lectures(lectures)
        first_sonority = lectures[0].sonority
        same_keys = all(
            lect.sonority.keys == first_sonority.keys for lect in lectures
        )
        return DominantVoicingReport(
            keys=tuple(first_sonority.keys) if same_keys else (),
            pitch_classes=first_sonority.pitch_classes if same_keys else (),
            readings=readings,
        )
    sonority = Sonority.from_keys(int(v) for v in values)  # type: ignore[arg-type]
    return readings_from_sonority(sonority, root=root)


def _voicing_example_cases() -> list[dict[str, object]]:
    """Cas verticaux de démonstration, touches porteuses à l'appui.

    - ``hr213_observed_keys_auto`` : touches observées du témoin HR-213
      (``analysis/examples/altered-dominant-execution.md`` : à 7680,
      [37, 61, 65, 67, 71], fondamentale candidate ré bémol) — les deux
      candidats DOM7 compatibles (ré bémol et son substitut tritonal) sont
      conservés ;
    - les autres cas sont des gabarits construits sur une racine C pour
      isoler chaque classe ; en particulier rel3 et rel8 sont des
      constructions bornées, **sans témoin MIDI réel** revendiqué.
    """
    cases: tuple[tuple[str, tuple[int, ...], int | None], ...] = (
        ("hr213_observed_keys_auto", (37, 61, 65, 67, 71), None),
        ("hr213_template_constructed_root0", (48, 52, 54, 58), 0),
        ("natural_dom7_constructed_root0", (48, 52, 55, 58), 0),
        ("sharp_ninth_rel3_constructed_no_midi_witness", (48, 51, 52, 58), 0),
        ("flat_thirteenth_rel8_constructed_no_midi_witness", (48, 52, 56, 58), 0),
        ("foreign_rel11_constructed_root0", (48, 52, 55, 58, 59), 0),
    )
    return [
        {
            "name": name,
            "report": readings_from_sonority(
                Sonority.from_keys(keys), root=root
            ).to_dict(),
        }
        for name, keys, root in cases
    ]


# --------------------------------------------------------------------------- #
# Sens composition : proposition bornée d'une dominante altérée (gabarit)
# --------------------------------------------------------------------------- #
#
# Même contrat que l'analyse, sens inverse : ``propose_altered_dominant``
# part de la coquille DOM7 déclarée dans ``SPECS[Quality.DOM7]``
# (fondamentale rel0, tierce majeure rel4, septième mineure rel10 — la
# coquille) et de la quinte naturelle rel7 omissible, puis ajoute les
# tensions altérées **demandées** (rel1/rel3/rel6/rel8, ``ALTERATIONS``).
# Seules la coquille requise, la quinte éventuellement conservée et les
# tensions demandées apparaissent dans le gabarit : aucun degré naturel
# concurrent (rel2/rel9…), aucun octave, aucun voicing n'est inventé.
# La coexistence d'un degré naturel concurrent et de son altération —
# par exemple la quinte naturelle conservée avec rel6 demandé — est
# rapportée comme conflit (``AlterationConflict``, calculé par
# ``alteration_description`` sur le gabarit), jamais résolue en silence :
# retirer ou conserver la quinte est un choix explicite du demandeur
# (``keep_fifth`` / ``remove_fifth``), pas une décision du module.

#: DOM7 naturel de référence pour le diff : coquille + quinte (``SPECS``).
_DOM7_NATURAL_RELATIVE: tuple[int, ...] = tuple(sorted(SPECS[Quality.DOM7].core))
_DOM7_SHELL_RELATIVE: tuple[int, ...] = tuple(sorted(SPECS[Quality.DOM7].shell))
_DOM7_FIFTH_RELATIVE: int = SPECS[Quality.DOM7].fifth

#: Limites déclarées de toute proposition du présent sens : gabarit de
#: classes seules, ni octave, ni registre, ni voicing, ni graphie affirmée.
_PROPOSAL_LIMITATIONS: tuple[str, ...] = (
    "gabarit de classes de hauteur seules : aucun octave, registre ni voicing inventé",
    "graphies aux rel3/rel6/rel8 hypothétiques et multiples, jamais affirmées depuis les classes",
    "conflit naturel/altéré exposé, jamais résolu silencieusement (retrait de quinte explicite requis)",
)


class ProposalStatus(str, Enum):
    """Issue d'une proposition de dominante altérée (sens composition)."""

    VALID = "valid"
    """Coquille complète et tensions toutes admises : gabarit proposé."""

    REFUSED = "refused"
    """Coquille incomplète (tierce majeure ou septième mineure absente)."""

    UNKNOWN = "unknown"
    """Au moins une tension demandée hors {1, 3, 6, 8} : jamais altérée."""


@dataclass(frozen=True, slots=True)
class AlteredDominantProposal:
    """Gabarit proposé d'une dominante altérée, au niveau des classes.

    ``relative_pcs`` est le gabarit relatif depuis ``root`` (coquille
    requise + quinte éventuellement conservée + tensions demandées
    admises) ; ``pitch_classes`` en est la projection absolue.
    ``added_relative`` / ``removed_relative`` sont le diff par rapport au
    DOM7 naturel {0, 4, 7, 10} (``core`` de ``SPECS[Quality.DOM7]``) :
    classes ajoutées (les tensions) et classes retirées (la quinte, si
    explicitement retirée). ``descriptions`` est une
    ``AlterationDescription`` par tension admise, calculée sur le
    gabarit proposé lui-même — ses ``conflicts`` signalent donc toute
    coexistence entre un degré naturel du gabarit et l'altération
    concurrente (quinte conservée avec rel6, par exemple).
    ``unknown_tensions`` liste les tensions demandées hors
    ``ALTERATIONS`` : exclues du gabarit, jamais classées altérées.
    ``removed_fifth`` n'est vrai que si le demandeur a explicitement
    retiré la quinte naturelle (``remove_fifth=True``).
    """

    root: int
    status: ProposalStatus
    relative_pcs: tuple[int, ...]
    pitch_classes: tuple[int, ...]
    added_relative: tuple[int, ...]
    removed_relative: tuple[int, ...]
    keep_fifth: bool
    removed_fifth: bool
    requested_tensions: tuple[int, ...]
    unknown_tensions: tuple[int, ...]
    descriptions: tuple[AlterationDescription, ...]
    conflicts: tuple[AlterationConflict, ...]
    limitations: tuple[str, ...] = _PROPOSAL_LIMITATIONS

    @property
    def is_valid(self) -> bool:
        return self.status is ProposalStatus.VALID

    @property
    def has_conflict(self) -> bool:
        return bool(self.conflicts)

    @property
    def shell_complete(self) -> bool:
        return set(_DOM7_SHELL_RELATIVE) <= set(self.relative_pcs)

    @property
    def spelling_hypotheses(self) -> tuple[str, ...]:
        """Hypothèses de graphie des tensions admises, dans l'ordre demandé."""
        seen: list[str] = []
        for description in self.descriptions:
            for hypothesis in description.spelling_hypotheses:
                if hypothesis not in seen:
                    seen.append(hypothesis)
        return tuple(seen)

    def to_dict(self) -> dict[str, object]:
        return {
            "root": self.root,
            "status": self.status.value,
            "is_valid": self.is_valid,
            "relative_pcs": list(self.relative_pcs),
            "pitch_classes": list(self.pitch_classes),
            "shell": list(_DOM7_SHELL_RELATIVE),
            "shell_complete": self.shell_complete,
            "natural_dom7_relative": list(_DOM7_NATURAL_RELATIVE),
            "diff": {
                "added_relative": list(self.added_relative),
                "removed_relative": list(self.removed_relative),
            },
            "added_relative": list(self.added_relative),
            "removed_relative": list(self.removed_relative),
            "keep_fifth": self.keep_fifth,
            "removed_fifth": self.removed_fifth,
            "requested_tensions": list(self.requested_tensions),
            "unknown_tensions": list(self.unknown_tensions),
            "spelling_hypotheses": list(self.spelling_hypotheses),
            "descriptions": [d.to_dict() for d in self.descriptions],
            "conflicts": [c.to_dict() for c in self.conflicts],
            "has_conflict": self.has_conflict,
            "limitations": list(self.limitations),
        }


def _normalized_tensions(tensions: Iterable[int]) -> tuple[int, ...]:
    """Tensions demandées normalisées (mod 12), dédupliquées, ordre conservé."""
    seen: list[int] = []
    for tension in tensions:
        rel = pc(int(tension))
        if rel not in seen:
            seen.append(rel)
    return tuple(seen)


def propose_altered_dominant(
    root: int,
    tensions: Iterable[int] = (),
    *,
    keep_fifth: bool = True,
    remove_fifth: bool = False,
    include_major_third: bool = True,
    include_minor_seventh: bool = True,
) -> AlteredDominantProposal:
    """Propose un gabarit de dominante altérée depuis la coquille DOM7.

    Construction bornée, au niveau des classes de hauteur seules :

    - coquille requise : fondamentale rel0, tierce majeure rel4 et
      septième mineure rel10 (``SPECS[Quality.DOM7].shell``) ;
    - quinte naturelle rel7 **optionnelle** : conservée par défaut
      (``keep_fifth=True``) ; ``remove_fifth=True`` la retire
      explicitement (et prime sur ``keep_fifth``) ;
    - tensions demandées parmi rel1/rel3/rel6/rel8 (``ALTERATIONS``) :
      seules celles-là sont ajoutées au gabarit ; une tension hors de
      cet ensemble est listée dans ``unknown_tensions``, exclue du
      gabarit et rend le statut ``unknown`` — jamais altérée.

    ``include_major_third`` / ``include_minor_seventh`` permettent
    d'exprimer une demande de coquille incomplète : si la tierce majeure
    ou la septième mineure manque, le statut est ``refused`` et le
    gabarit proposé est **vide** — jamais valide. Une proposition
    ``valid`` avec conflit (par exemple quinte conservée et rel6
    demandé) reste ``valid`` mais expose le conflit dans
    ``conflicts`` : il n'est ni résolu ni masqué silencieusement.

    Aucun octave, registre ni voicing SATB n'est inventé : le gabarit
    est un ensemble de classes relatives et absolues, sérialisable par
    ``to_dict()`` avec racine, classes, diff, hypothèses, conflits et
    limites.
    """
    r = pc(root)
    if remove_fifth:
        keep_fifth = False
    requested = _normalized_tensions(tensions)
    unknown = tuple(t for t in requested if t not in ALTERATIONS)
    admitted = tuple(t for t in requested if t in ALTERATIONS)

    shell: set[int] = {0}
    if include_major_third:
        shell.add(NATURAL_THIRD_REL)
    if include_minor_seventh:
        shell.add(10)
    shell_complete = set(_DOM7_SHELL_RELATIVE) <= shell

    if not shell_complete:
        return AlteredDominantProposal(
            root=r,
            status=ProposalStatus.REFUSED,
            relative_pcs=(),
            pitch_classes=(),
            added_relative=(),
            removed_relative=(),
            keep_fifth=keep_fifth,
            removed_fifth=not keep_fifth,
            requested_tensions=requested,
            unknown_tensions=unknown,
            descriptions=(),
            conflicts=(),
        )

    relatives: set[int] = set(shell)
    if keep_fifth:
        relatives.add(_DOM7_FIFTH_RELATIVE)
    relatives.update(admitted)
    relative_pcs = tuple(sorted(relatives))
    pitch_classes = tuple(sorted(pc(r + rel) for rel in relative_pcs))

    natural = set(_DOM7_NATURAL_RELATIVE)
    added = tuple(sorted(set(relative_pcs) - natural))
    removed = tuple(sorted(natural - set(relative_pcs)))
    descriptions = tuple(
        alteration_description(r, rel, pitch_classes) for rel in admitted
    )
    conflicts: tuple[AlterationConflict, ...] = tuple(
        conflict for description in descriptions for conflict in description.conflicts
    )
    status = ProposalStatus.UNKNOWN if unknown else ProposalStatus.VALID
    return AlteredDominantProposal(
        root=r,
        status=status,
        relative_pcs=relative_pcs,
        pitch_classes=pitch_classes,
        added_relative=added,
        removed_relative=removed,
        keep_fifth=keep_fifth,
        removed_fifth=not keep_fifth,
        requested_tensions=requested,
        unknown_tensions=unknown,
        descriptions=descriptions,
        conflicts=conflicts,
    )


def _proposal_example_cases() -> list[dict[str, object]]:
    """Propositions bornées de démonstration (sens composition).

    - ``g7_flat_ninth`` : G7(b9) — gabarit {0, 4, 7, 10, 1}, hypothèse
      ``flat_ninth`` ;
    - ``c_sharp_eleventh_without_fifth`` : C7(#11) avec retrait explicite
      de la quinte — gabarit {0, 4, 6, 10}, hypothèses ``flat_fifth`` et
      ``sharp_eleventh`` conservées ;
    - ``c_flat_fifth_with_natural_fifth_conflict`` : même tension rel6
      mais quinte conservée — conflit explicite, jamais résolu en silence ;
    - ``incomplete_shell_refused`` : sans tierce majeure — proposition
      refusée, jamais valide.
    """
    cases = [
        ("g7_flat_ninth", propose_altered_dominant(7, (1,))),
        (
            "c_sharp_eleventh_without_fifth",
            propose_altered_dominant(0, (6,), remove_fifth=True),
        ),
        (
            "c_flat_fifth_with_natural_fifth_conflict",
            propose_altered_dominant(0, (6,)),
        ),
        (
            "incomplete_shell_refused",
            propose_altered_dominant(0, (1,), include_major_third=False),
        ),
    ]
    return [{"name": name, "proposal": proposal.to_dict()} for name, proposal in cases]


def example_report() -> dict[str, object]:
    """Rapport de démonstration : les quatre altérations et un conflit.

    Racine C (0) pour chaque cas, lectures depuis des classes seules :

    - rel1 seul : ♭9 (nom unique, aucune ambiguïté) ;
    - rel3 seul : ♯9 / tierce mineure enharmonique (graphies multiples) ;
    - rel6 + rel7 : ♭5/♯11 en conflit avec la quinte naturelle présente ;
    - rel8 seul : ♯5/♭13 (graphies multiples) ;
    - rel2 seul : classe hors ``ALTERATIONS`` — inconnue, jamais une tension
      altérée.

    S'y ajoutent les cas verticaux ``voicing_cases`` (voir
    ``_voicing_example_cases``) : lectures DOM7 depuis des ``Sonority``,
    touches MIDI porteuses citées, candidats compatibles conservés.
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
        "voicing_cases": _voicing_example_cases(),
        "proposal_cases": _proposal_example_cases(),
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
    "AlteredDominantProposal",
    "DominantVoicingReading",
    "DominantVoicingReport",
    "ProposalStatus",
    "VoicingTone",
    "VoicingToneKind",
    "alteration_description",
    "describe_collection",
    "example_report",
    "propose_altered_dominant",
    "reading_from_lecture",
    "readings_from_lectures",
    "readings_from_sonority",
    "voicing_report",
]
