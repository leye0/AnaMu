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
aucune lecture unique n'est promue.

Lecture mélodique sur fond stable : ``melodic_reading`` consomme un fond
DOM7 fourni explicitement comme ``Lecture`` et une ligne ordonnée
d'``Attack`` de même couche (``anamu.sonority.models``). Une note de la
ligne est retenue comme tension mélodique si sa classe relative appartient
à ``{1, 3, 6, 8}`` et si elle est une extension modélisée du gabarit DOM7 ;
sa transition ne vise que la note suivante de la même couche dans la même
fenêtre (celle du fond, ou ``window=`` explicite) — absente, hors fenêtre
ou d'une autre couche, elle est ``None`` avec un statut explicite. Une
tension déjà présente dans les classes du fond est marquée
``already_in_background`` et ne devient pas une seconde tension mélodique.

En recherche automatique depuis une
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
from anamu.sonority.models import Attack, Sonority
from anamu.sonority.qualities import SPECS, Quality
from anamu.sonority.reading import Lecture, lire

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


class MelodicTensionStatus(str, Enum):
    """Issue d'une note de ligne retenue face au fond DOM7 stable."""

    MELODIC = "melodic"
    """Tension portée par la ligne, absente des classes du fond."""

    ALREADY_IN_BACKGROUND = "already_in_background"
    """Classe déjà présente dans le fond : pas une seconde tension mélodique."""


class MelodicTransitionStatus(str, Enum):
    """Pourquoi la transition d'une tension mélodique est observée ou ``None``."""

    OBSERVED = "observed"
    ABSENT = "absent"
    OUTSIDE_WINDOW = "outside_window"
    DIFFERENT_LAYER = "different_layer"


@dataclass(frozen=True, slots=True)
class MelodicBackground:
    """Instantané localisé du fond DOM7 stable fourni à ``melodic_reading``."""

    root: int
    quality: Quality
    keys: tuple[int, ...]
    pitch_classes: tuple[int, ...]
    relative_pcs: tuple[int, ...]
    onset: int
    span: int

    def to_dict(self) -> dict[str, object]:
        return {
            "root": self.root,
            "quality": self.quality.value,
            "keys": list(self.keys),
            "pitch_classes": list(self.pitch_classes),
            "relative_pcs": list(self.relative_pcs),
            "onset": self.onset,
            "span": self.span,
        }


def _window_dict(window: tuple[int, int]) -> dict[str, object]:
    return {"start": window[0], "end": window[1]}


def _attack_dict(attack: Attack, index: int) -> dict[str, object]:
    return {
        "index": index,
        "key": attack.key,
        "pitch_class": pc(attack.key),
        "onset": attack.onset,
        "duration": attack.duration,
        "offset": attack.offset,
        "layer": attack.layer,
    }


@dataclass(frozen=True, slots=True)
class MelodicTransition:
    """Mouvement réel vers la note suivante de la même ligne et fenêtre."""

    next_attack: Attack
    next_index: int
    movement_semitones: int
    onset_gap_ticks: int
    gap_after_carrier_ticks: int
    next_relative_pc: int
    next_pitch_class: int

    def to_dict(self) -> dict[str, object]:
        return {
            "next_attack": _attack_dict(self.next_attack, self.next_index),
            "next_key": self.next_attack.key,
            "next_onset": self.next_attack.onset,
            "next_layer": self.next_attack.layer,
            "next_relative_pc": self.next_relative_pc,
            "next_pitch_class": self.next_pitch_class,
            "movement_semitones": self.movement_semitones,
            "onset_gap_ticks": self.onset_gap_ticks,
            "gap_after_carrier_ticks": self.gap_after_carrier_ticks,
        }


@dataclass(frozen=True, slots=True)
class MelodicTension:
    """Une note porteuse retenue, son fond, sa fenêtre et sa transition.

    ``transition`` est ``MelodicTransition`` seulement si la note
    immédiatement suivante de la ligne ordonnée a la même couche que la
    porteuse et attaque dans la même fenêtre ; sinon il est ``None`` et
    ``transition_status`` dit pourquoi (absente, hors fenêtre, autre
    couche) — jamais une note plus lointaine substituée en silence.
    """

    background: MelodicBackground
    window: tuple[int, int]
    carrier: Attack
    carrier_index: int
    relative_pc: int
    pitch_class: int
    status: MelodicTensionStatus
    labels: tuple[str, ...]
    spelling_hypotheses: tuple[str, ...]
    description: AlterationDescription
    transition_status: MelodicTransitionStatus
    transition: MelodicTransition | None = None

    @property
    def already_in_background(self) -> bool:
        return self.status is MelodicTensionStatus.ALREADY_IN_BACKGROUND

    @property
    def is_melodic(self) -> bool:
        return self.status is MelodicTensionStatus.MELODIC

    @property
    def next_attack(self) -> Attack | None:
        return self.transition.next_attack if self.transition is not None else None

    def to_dict(self) -> dict[str, object]:
        return {
            "status": self.status.value,
            "already_in_background": self.already_in_background,
            "is_melodic": self.is_melodic,
            "relative_pc": self.relative_pc,
            "pitch_class": self.pitch_class,
            "labels": list(self.labels),
            "spelling_hypotheses": list(self.spelling_hypotheses),
            "description": self.description.to_dict(),
            "background": self.background.to_dict(),
            "window": _window_dict(self.window),
            "line": {
                "layer": self.carrier.layer,
                "carrier_index": self.carrier_index,
            },
            "carrier": _attack_dict(self.carrier, self.carrier_index),
            "carrier_key": self.carrier.key,
            "carrier_onset": self.carrier.onset,
            "transition_status": self.transition_status.value,
            "transition": (
                self.transition.to_dict() if self.transition is not None else None
            ),
            "next_attack": (
                _attack_dict(self.transition.next_attack, self.transition.next_index)
                if self.transition is not None
                else None
            ),
        }


@dataclass(frozen=True, slots=True)
class MelodicDominantReading:
    """Tensions mélodiques d'une ligne face à un fond DOM7 stable explicite.

    ``candidates`` conserve toutes les notes retenues (y compris celles déjà
    dans le fond, marquées ``already_in_background``) ; ``tensions`` ne
    contient que les tensions mélodiques distinctes du fond.
    """

    background: MelodicBackground
    window: tuple[int, int]
    line: tuple[Attack, ...]
    candidates: tuple[MelodicTension, ...] = ()

    @property
    def tensions(self) -> tuple[MelodicTension, ...]:
        return tuple(c for c in self.candidates if c.is_melodic)

    @property
    def already_in_background_tensions(self) -> tuple[MelodicTension, ...]:
        return tuple(c for c in self.candidates if c.already_in_background)

    @property
    def has_melodic_tension(self) -> bool:
        return bool(self.tensions)

    def to_dict(self) -> dict[str, object]:
        return {
            "background": self.background.to_dict(),
            "window": _window_dict(self.window),
            "line": [
                _attack_dict(attack, index)
                for index, attack in enumerate(self.line)
            ],
            "candidate_count": len(self.candidates),
            "candidates": [c.to_dict() for c in self.candidates],
            "tensions": [t.to_dict() for t in self.tensions],
            "already_in_background": [
                t.to_dict() for t in self.already_in_background_tensions
            ],
            "has_melodic_tension": self.has_melodic_tension,
        }


def melodic_reading(
    background: Lecture,
    line: Iterable[Attack],
    *,
    window: tuple[int, int] | None = None,
) -> MelodicDominantReading:
    """Lit les tensions altérées portées par une ligne sur un fond DOM7 stable.

    Le fond est la ``Lecture`` DOM7 explicite fournie : sa fondamentale fixe
    les classes relatives, ses classes le statut ``already_in_background``,
    et sa sonorité (``onset``/``span``) la fenêtre par défaut
    ``[onset, onset + span)`` — ``window=(start, end)`` permet de l'imposer
    (fenêtre ponctuelle ``start == end`` : seule une attaque à ``start``
    est dedans). Une ``Lecture`` d'une autre qualité est refusée.

    La ligne est ordonnée par ``(onset, key)`` de façon stable ; les index
    cités sont ceux de cet ordre. Une attaque n'est retenue que si son
    onset est dans la fenêtre, sa classe relative appartient à
    ``{1, 3, 6, 8}`` et elle est une extension modélisée du gabarit DOM7
    (``SPECS[Quality.DOM7].all_intervals``) ; toute autre note ne produit
    aucune tension mélodique. La transition vise uniquement l'attaque
    immédiatement suivante de la ligne ordonnée : même couche et onset
    dans la fenêtre donnent le mouvement réel (demi-tons signés, écart
    d'onsets et silence après la porteuse) ; absente, hors fenêtre ou
    d'une autre couche, elle reste ``None`` avec son statut explicite —
    aucune note plus lointaine n'est substituée.
    """
    if background.quality is not Quality.DOM7:
        raise ValueError(
            "fond stable requis : Lecture DOM7 explicite, "
            f"pas {background.quality.value}"
        )
    root = pc(background.root)
    sonority = background.sonority
    if window is None:
        win = (int(sonority.onset), int(sonority.onset) + int(sonority.span))
    else:
        win = (int(window[0]), int(window[1]))
    if win[1] < win[0]:
        raise ValueError(f"fenêtre invalide : {win}")

    def in_window(onset: int) -> bool:
        if win[1] > win[0]:
            return win[0] <= onset < win[1]
        return onset == win[0]

    background_relative = tuple(
        sorted({pc(p - root) for p in sonority.pitch_classes})
    )
    snapshot = MelodicBackground(
        root=root,
        quality=Quality.DOM7,
        keys=tuple(sonority.keys),
        pitch_classes=tuple(sonority.pitch_classes),
        relative_pcs=background_relative,
        onset=int(sonority.onset),
        span=int(sonority.span),
    )
    allowed = set(SPECS[Quality.DOM7].all_intervals)
    ordered = tuple(sorted(line, key=lambda a: (a.onset, a.key)))
    candidates: list[MelodicTension] = []
    for index, attack in enumerate(ordered):
        if not in_window(attack.onset):
            continue
        relative = pc(attack.key - root)
        if relative not in ALTERATIONS or relative not in allowed:
            continue
        transition: MelodicTransition | None = None
        transition_status = MelodicTransitionStatus.ABSENT
        if index + 1 < len(ordered):
            following = ordered[index + 1]
            if following.layer != attack.layer:
                transition_status = MelodicTransitionStatus.DIFFERENT_LAYER
            elif not in_window(following.onset):
                transition_status = MelodicTransitionStatus.OUTSIDE_WINDOW
            else:
                transition_status = MelodicTransitionStatus.OBSERVED
                transition = MelodicTransition(
                    next_attack=following,
                    next_index=index + 1,
                    movement_semitones=following.key - attack.key,
                    onset_gap_ticks=following.onset - attack.onset,
                    gap_after_carrier_ticks=following.onset - attack.offset,
                    next_relative_pc=pc(following.key - root),
                    next_pitch_class=pc(following.key),
                )
        status = (
            MelodicTensionStatus.ALREADY_IN_BACKGROUND
            if relative in background_relative
            else MelodicTensionStatus.MELODIC
        )
        candidates.append(
            MelodicTension(
                background=snapshot,
                window=win,
                carrier=attack,
                carrier_index=index,
                relative_pc=relative,
                pitch_class=pc(attack.key),
                status=status,
                labels=ALTERATION_LABELS[relative],
                spelling_hypotheses=ALTERATIONS[relative],
                description=alteration_description(
                    root, relative, sonority.pitch_classes
                ),
                transition_status=transition_status,
                transition=transition,
            )
        )
    return MelodicDominantReading(
        background=snapshot,
        window=win,
        line=ordered,
        candidates=tuple(candidates),
    )


def melodic_tensions(
    background: Lecture,
    line: Iterable[Attack],
    *,
    window: tuple[int, int] | None = None,
) -> tuple[MelodicTension, ...]:
    """Tensions mélodiques distinctes du fond (sans les ``already_in_background``)."""
    return melodic_reading(background, line, window=window).tensions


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


def _melodic_example_cases() -> list[dict[str, object]]:
    """Cas mélodiques de démonstration sur fond DOM7 stable explicite.

    - ``hr114_transcribed`` : fenêtre transcrite de HR-114
      (``analysis/examples/altered-dominant-execution.md``) : fond la7
      [45, 57, 61, 64, 67] stable 3840–5664, ligne ``track:0:channel:2``
      69@3840, 70@4320 (♭9 mélodique), 69@4800 (suivante, −1 demi-ton,
      silence de 67 ticks après la porteuse), 65@5280 ;
    - les autres cas sont des gabarits construits sur une racine C pour
      isoler le statut ``already_in_background`` et les transitions nulles
      (absente, hors fenêtre, autre couche) ainsi que la note hors
      ``{1, 3, 6, 8}`` sans tension.
    """

    def _background(
        keys: tuple[int, ...], onset: int, span: int, root: int
    ) -> Lecture:
        return lire(
            Sonority.from_keys(keys, onset=onset, span=span),
            root=root,
            quality=Quality.DOM7,
        )

    layer = "track:0:channel:2"
    melody = "melody"
    cases: list[tuple[str, Lecture, tuple[Attack, ...]]] = [
        (
            "hr114_transcribed",
            _background((45, 57, 61, 64, 67), 3840, 1824, 9),
            (
                Attack(69, 3840, 413, layer=layer),
                Attack(70, 4320, 413, layer=layer),
                Attack(69, 4800, 413, layer=layer),
                Attack(65, 5280, 413, layer=layer),
            ),
        ),
        (
            "already_in_background_constructed_root0",
            _background((48, 49, 52, 58), 0, 960, 0),
            (
                Attack(49, 0, 480, layer=melody),
                Attack(48, 480, 480, layer=melody),
            ),
        ),
        (
            "no_next_note_constructed_root0",
            _background((48, 52, 55, 58), 0, 960, 0),
            (
                Attack(48, 0, 480, layer=melody),
                Attack(49, 480, 480, layer=melody),
            ),
        ),
        (
            "outside_window_next_constructed_root0",
            _background((48, 52, 55, 58), 0, 960, 0),
            (
                Attack(49, 480, 480, layer=melody),
                Attack(48, 960, 480, layer=melody),
            ),
        ),
        (
            "different_layer_next_constructed_root0",
            _background((48, 52, 55, 58), 0, 1920, 0),
            (
                Attack(49, 0, 480, layer=melody),
                Attack(48, 480, 480, layer="other"),
                Attack(47, 960, 480, layer=melody),
            ),
        ),
        (
            "non_altered_note_constructed_root0",
            _background((48, 52, 55, 58), 0, 960, 0),
            (
                Attack(59, 0, 480, layer=melody),
                Attack(48, 480, 480, layer=melody),
            ),
        ),
    ]
    return [
        {
            "name": name,
            "reading": melodic_reading(background, line).to_dict(),
        }
        for name, background, line in cases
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
    touches MIDI porteuses citées, candidats compatibles conservés, et les
    cas mélodiques ``melodic_cases`` (voir ``_melodic_example_cases``) :
    tensions portées par une ligne sur fond DOM7 stable explicite, avec
    leur transition réelle ou ``None`` motivée.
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
        "melodic_cases": _melodic_example_cases(),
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
    "MelodicBackground",
    "MelodicDominantReading",
    "MelodicTension",
    "MelodicTensionStatus",
    "MelodicTransition",
    "MelodicTransitionStatus",
    "ProposalStatus",
    "VoicingTone",
    "VoicingToneKind",
    "alteration_description",
    "describe_collection",
    "example_report",
    "melodic_reading",
    "melodic_tensions",
    "propose_altered_dominant",
    "reading_from_lecture",
    "readings_from_lectures",
    "readings_from_sonority",
    "voicing_report",
]
