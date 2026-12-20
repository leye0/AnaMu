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

Trajectoires temporelles : ``trajectory_report`` relie une suite ordonnée
d'observations de tensions — construites depuis les lectures verticales,
mélodiques ou génériques précédentes (``observation_from_voicing``,
``observations_from_melodic_reading``, ``observation_from_lecture`` ou
``TensionObservation`` explicite) — en segments bornés. Chaque jambe classe
la racine suivante par rapport à la racine attendue ``root + 5`` de la
racine précédente : arrivée en quinte descendante, substitut tritonique de
l'attendue, même racine (persistance si tensions identiques) ou autre
mouvement indéterminé ; une arrivée différée (racine attendue ou son
substitut atteinte depuis une observation antérieure non immédiate) reste
distinguée de l'arrivée immédiate. Une rupture supérieure à l'horizon
``max_gap_ticks`` fourni interrompt le segment sans relier les observations.
Aucun scalaire de tension perçue ni verdict fonctionnel global n'est
produit. Un endpoint individuel n'est affirmé que pour une transition
mélodique observée dans la même ligne/fenêtre ou pour une partition
singleton dans la même couche ; sinon il est ``null`` avec son statut.

En recherche automatique depuis une
``Sonority``, un candidat DOM7 est compatible lorsque sa coquille est
complète (fondamentale, tierce majeure et septième mineure présentes) et
que seul le membre omissible du noyau — la quinte naturelle — peut manquer ;
un candidat imposé par une ``Lecture`` ou par ``root=`` est lu tel quel,
même incomplet ou sans fondamentale.
"""

from __future__ import annotations

import itertools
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


# --------------------------------------------------------------------------- #
# Trajectoires temporelles des tensions : séquence d'observations bornée
# --------------------------------------------------------------------------- #
#
# ``trajectory_report`` consomme une suite **ordonnée** d'observations de
# tensions construites depuis les lectures précédentes du module (verticale
# DOM7, ligne mélodique sur fond, lecture générique d'arrivée) ou explicites
# (``TensionObservation``). Elle ne redétecte rien : racines, classes
# relatives, hypothèses de graphie, conflits et fenêtres des readings
# sources sont conservés tels quels dans chaque observation sérialisée.
#
# Les jambes (mouvements entre deux observations consécutives d'un même
# segment) classent la racine suivante par rapport à la racine attendue
# ``root + 5`` (mod 12) de la racine précédente :
#
# - ``descending_fifth_arrival`` : racine suivante égale à l'attendue ;
# - ``tritone_substitute_of_expected`` : racine suivante égale à
#   l'attendue ± 6 demi-tons (``root + 11``) ;
# - ``same_root`` : même racine ; ``persistence`` si de plus les tensions
#   relatives identiques (non vides) se répètent — chaque fenêtre reste
#   une observation distincte ;
# - ``undetermined`` : tout autre mouvement.
#
# Une arrivée (immédiate ou différée) est distinguée par
# ``arrival_timing`` et les listes ``deferred_*_from_indices`` : si la
# racine suivante égale la racine attendue (ou son substitut tritonique)
# d'une observation antérieure du segment autre que la précédente
# immédiate, l'arrivée est différée depuis cette observation. Aucun
# scalaire de tension perçue, aucun verdict fonctionnel global : seul le
# mouvement de racine observé et sa relation à l'attente ``root + 5``
# sont rapportés.
#
# Une rupture supérieure à l'horizon fourni (``max_gap_ticks`` ; écart
# mesuré de la fin de fenêtre précédente au début de la suivante) interrompt
# la trajectoire : les observations sont réparties en segments distincts
# et la rupture est listée explicitement — jamais reliée en silence.
#
# Endpoints : un endpoint individuel (``Attack`` suivante d'une lignée) n'est
# affirmé que (a) pour une transition mélodique observée dans la même
# ligne et la même fenêtre, ou (b) pour une partition singleton — exactement
# une attaque de la couche du porteur à son onset, et exactement une attaque
# de la même couche à l'onset cible dans l'observation suivante — retenant
# la logique historique ``_endpoint`` de ``anamu_analysis.altered_dominant``.
# Tout autre cas rend l'endpoint ``null`` avec un statut explicite
# (partition polyphonique, aucune lignée individuelle, transition mélodique
# absente/hors fenêtre/autre couche, pas de partition suivante...).

#: Limites déclarées de toute trajectoire du présent chantier.
_TRAJECTORY_LIMITATIONS: tuple[str, ...] = (
    "aucun scalaire de tension perçue produit",
    (
        "aucun verdict fonctionnel global produit : seul le mouvement de racine "
        "face à la racine attendue root+5 est classé"
    ),
    (
        "le mouvement de racine ne prouve ni la résolution des voix, ni "
        "l'intention, ni l'attribution d'un endpoint hors partition singleton"
    ),
    (
        "graphies aux rel3/rel6/rel8 : hypothèses des readings sources "
        "conservées, jamais affirmées depuis les classes"
    ),
)


class TrajectoryMovementKind(str, Enum):
    """Classification d'une jambe entre deux observations consécutives."""

    PERSISTENCE = "persistence"
    """Même racine et mêmes tensions relatives non vides à la fenêtre suivante."""

    SAME_ROOT = "same_root"
    """Même racine, tensions relatives différentes ou vides."""

    DESCENDING_FIFTH_ARRIVAL = "descending_fifth_arrival"
    """Racine suivante égale à la racine attendue ``root + 5`` (quinte descendante)."""

    TRITONE_SUBSTITUTE_OF_EXPECTED = "tritone_substitute_of_expected"
    """Racine suivante égale au substitut tritonique de l'attendue (``root + 11``)."""

    UNDETERMINED = "undetermined"
    """Tout autre mouvement de racine : jamais promu en arrivée."""


class TrajectoryArrivalTiming(str, Enum):
    """Relation temporelle d'une jambe à la racine attendue."""

    IMMEDIATE = "immediate"
    """La jambe arrive immédiatement sur l'attendue (ou son substitut) de la précédente."""

    DEFERRED = "deferred"
    """L'attendue (ou son substitut) d'une observation antérieure non immédiate est atteinte."""

    NOT_AN_ARRIVAL = "not_an_arrival"
    """La jambe n'atteint ni l'attendue immédiate ni une attendue antérieure."""


class TrajectoryEndpointStatus(str, Enum):
    """Issue de l'attribution d'un endpoint individuel à un porteur."""

    AFFIRMED = "affirmed"
    """Endpoint affirmé : transition mélodique même ligne/fenêtre ou partition singleton."""

    NULL_POLYPHONIC_PARTITION = "null_polyphonic_partition"
    """La partition à l'onset du porteur (ou à l'onset cible) n'est pas singleton."""

    NULL_NO_INDIVIDUAL_LINE = "null_no_individual_line"
    """Aucune attaque individuelle de lignée fournie pour ce porteur."""

    NULL_MELODIC_TRANSITION = "null_melodic_transition"
    """Porteur mélodique sans transition observée (absente, hors fenêtre, autre couche)."""

    NULL_NO_FOLLOWING_PARTITION = "null_no_following_partition"
    """Pas d'observation suivante dans le segment pour porter un endpoint."""

    NULL_NO_FOLLOWING_SAME_LINE = "null_no_following_same_line"
    """Aucune attaque de la même couche dans l'observation suivante."""


@dataclass(frozen=True, slots=True)
class TensionCarrier:
    """Un porteur de tension altérée d'une observation, repris d'un reading."""

    relative_pc: int
    carrier_keys: tuple[int, ...] = ()
    carrier_attacks: tuple[Attack, ...] = ()
    labels: tuple[str, ...] = ()
    spelling_hypotheses: tuple[str, ...] = ()
    description: AlterationDescription | None = None
    melodic_transition_status: MelodicTransitionStatus | None = None
    melodic_next_attack: Attack | None = None

    def __post_init__(self) -> None:
        rel = pc(self.relative_pc)
        if rel not in ALTERATIONS:
            raise ValueError(
                f"porteur de tension hors {{1, 3, 6, 8}} : rel{rel} "
                "n'est jamais une tension altérée"
            )
        object.__setattr__(self, "relative_pc", rel)
        object.__setattr__(
            self, "carrier_keys", tuple(sorted({int(k) for k in self.carrier_keys}))
        )
        object.__setattr__(
            self,
            "carrier_attacks",
            tuple(sorted(self.carrier_attacks, key=lambda a: (a.onset, a.key, a.layer))),
        )
        if not self.labels:
            object.__setattr__(self, "labels", ALTERATION_LABELS[rel])
        if not self.spelling_hypotheses:
            object.__setattr__(self, "spelling_hypotheses", ALTERATIONS[rel])

    @property
    def is_melodic_carrier(self) -> bool:
        return self.melodic_transition_status is not None

    @property
    def has_conflict(self) -> bool:
        return self.description.has_conflict if self.description is not None else False

    def to_dict(self) -> dict[str, object]:
        return {
            "relative_pc": self.relative_pc,
            "labels": list(self.labels),
            "spelling_hypotheses": list(self.spelling_hypotheses),
            "carrier_keys": list(self.carrier_keys),
            "carrier_attacks": [
                _attack_dict(attack, index)
                for index, attack in enumerate(self.carrier_attacks)
            ],
            "description": (
                self.description.to_dict() if self.description is not None else None
            ),
            "has_conflict": self.has_conflict,
            "melodic_transition_status": (
                self.melodic_transition_status.value
                if self.melodic_transition_status is not None
                else None
            ),
            "melodic_next_attack": (
                _attack_dict(self.melodic_next_attack, -1)
                if self.melodic_next_attack is not None
                else None
            ),
        }


def _observation_default_limits(source_kind: str) -> tuple[str, ...]:
    if source_kind == "melodic":
        return (
            (
                "tension portée par une ligne sur fond DOM7 stable explicite ; "
                "endpoint affirmé seulement pour la transition observée dans la "
                "même ligne et la même fenêtre"
            ),
        )
    if source_kind == "vertical":
        return (
            (
                "lecture verticale : tensions de classe portées par les touches "
                "citées ; aucune lignée individuelle affirmée sans partition "
                "singleton dans la même couche"
            ),
        )
    return (
        (
            "lecture fournie telle quelle : racine, qualité et fenêtre conservées, "
            "aucune lignée individuelle affirmée sans partition singleton"
        ),
    )


def _sorted_attacks(attacks: Iterable[Attack]) -> tuple[Attack, ...]:
    return tuple(sorted(attacks, key=lambda a: (a.onset, a.key, a.layer)))


def _onset_in_window(onset: int, window: tuple[int, int]) -> bool:
    if window[1] > window[0]:
        return window[0] <= onset < window[1]
    return onset == window[0]


@dataclass(frozen=True, slots=True)
class TensionObservation:
    """Instantané localisé d'une observation de tensions, entrée de trajectoire.

    ``window`` borne l'observation en ticks (``end >= start`` ; fenêtre
    ponctuelle ``start == end`` : seule une attaque à ``start`` est dedans).
    ``tensions`` conserve les porteurs des readings sources (classes
    relatives, hypothèses, conflits, touches/attaques porteuses) ; une
    observation d'arrivée non dominante (Fmaj7, Cmaj7...) a ``tensions=()``
    — sa racine suffit à classer la jambe entrante, sans tension affirmée.
    ``attacks`` est la partition d'attaques de la fenêtre quand l'appelant
    la fournit : elle sert au seul contrôle singleton de l'endpoint.
    """

    window: tuple[int, int]
    root: int
    quality: Quality
    tensions: tuple[TensionCarrier, ...] = ()
    source_kind: str = "lecture"
    attacks: tuple[Attack, ...] = ()
    attribution_limits: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if len(self.window) != 2:
            raise ValueError(f"fenêtre invalide (2 bornes requises) : {self.window}")
        win = (int(self.window[0]), int(self.window[1]))
        if win[1] < win[0]:
            raise ValueError(f"fenêtre invalide (fin < début) : {win}")
        object.__setattr__(self, "window", win)
        object.__setattr__(self, "root", pc(self.root))
        tensions = tuple(self.tensions)
        relatives = [t.relative_pc for t in tensions]
        if len(set(relatives)) != len(relatives):
            raise ValueError(f"tensions relatives dupliquées dans l'observation : {relatives}")
        object.__setattr__(self, "tensions", tensions)
        object.__setattr__(self, "attacks", _sorted_attacks(self.attacks))
        if not self.attribution_limits:
            object.__setattr__(
                self, "attribution_limits", _observation_default_limits(self.source_kind)
            )

    @property
    def duration_ticks(self) -> int:
        return self.window[1] - self.window[0]

    @property
    def relative_tensions(self) -> tuple[int, ...]:
        return tuple(t.relative_pc for t in self.tensions)

    @property
    def expected_root(self) -> int:
        """Racine attendue ``root + 5`` (quinte descendante) de cette observation."""
        return pc(self.root + 5)

    @property
    def tritone_substitute_root(self) -> int:
        """Substitut tritonique de l'attendue : ``root + 11``."""
        return pc(self.root + 11)

    def to_dict(self) -> dict[str, object]:
        return {
            "window": _window_dict(self.window),
            "duration_ticks": self.duration_ticks,
            "root": self.root,
            "quality": self.quality.value,
            "source_kind": self.source_kind,
            "expected_root": self.expected_root,
            "tritone_substitute_root": self.tritone_substitute_root,
            "relative_tensions": list(self.relative_tensions),
            "tensions": [t.to_dict() for t in self.tensions],
            "attacks": [
                _attack_dict(attack, index) for index, attack in enumerate(self.attacks)
            ],
            "attribution_limits": list(self.attribution_limits),
        }


def observation_from_voicing(
    reading: DominantVoicingReading,
    window: tuple[int, int],
    *,
    attacks: Iterable[Attack] = (),
) -> TensionObservation:
    """Construit l'observation d'une lecture verticale DOM7 sur ``window``.

    Les porteurs reprennent les ``VoicingTone`` altérés de la lecture
    (touches citées, hypothèses, conflits). ``attacks`` optionnel fournit la
    partition d'attaques de la fenêtre : sans elle, aucun endpoint
    individuel ne sera affirmé pour ces porteurs (``carrier_attacks`` vide).
    """
    win = (int(window[0]), int(window[1]))
    partition = tuple(
        a for a in _sorted_attacks(attacks) if _onset_in_window(a.onset, win)
    )
    carriers = tuple(
        TensionCarrier(
            relative_pc=tone.relative_pc,
            carrier_keys=tone.carrier_keys,
            carrier_attacks=tuple(
                a for a in partition if a.key in tone.carrier_keys
            ),
            labels=tone.labels,
            spelling_hypotheses=tone.spelling_hypotheses,
            description=tone.description,
        )
        for tone in reading.tensions
    )
    return TensionObservation(
        window=win,
        root=reading.root,
        quality=Quality.DOM7,
        tensions=carriers,
        source_kind="vertical",
        attacks=partition,
    )


def observation_from_lecture(
    lecture: Lecture,
    *,
    window: tuple[int, int] | None = None,
    attacks: Iterable[Attack] = (),
) -> TensionObservation:
    """Construit l'observation d'une ``Lecture`` quelconque sur sa fenêtre.

    La fenêtre par défaut est celle de la sonorité de la lecture
    ``[onset, onset + span)``. Une lecture DOM7 contribue ses tensions
    altérées constitutives ; toute autre qualité (arrivée Fmaj7, Cmaj7...)
    contribue une observation sans tension — racine et qualité conservées.
    """
    sonority = lecture.sonority
    win = (
        (int(sonority.onset), int(sonority.onset) + int(sonority.span))
        if window is None
        else (int(window[0]), int(window[1]))
    )
    partition = tuple(
        a for a in _sorted_attacks(attacks) if _onset_in_window(a.onset, win)
    )
    carriers: tuple[TensionCarrier, ...] = ()
    if lecture.quality is Quality.DOM7:
        reading = reading_from_lecture(lecture)
        if reading is not None:
            carriers = tuple(
                TensionCarrier(
                    relative_pc=tone.relative_pc,
                    carrier_keys=tone.carrier_keys,
                    carrier_attacks=tuple(
                        a for a in partition if a.key in tone.carrier_keys
                    ),
                    labels=tone.labels,
                    spelling_hypotheses=tone.spelling_hypotheses,
                    description=tone.description,
                )
                for tone in reading.tensions
            )
    return TensionObservation(
        window=win,
        root=lecture.root,
        quality=lecture.quality,
        tensions=carriers,
        source_kind="lecture",
        attacks=partition,
    )


def _carrier_from_melodic_tension(tension: MelodicTension) -> TensionCarrier:
    return TensionCarrier(
        relative_pc=tension.relative_pc,
        carrier_keys=(tension.carrier.key,),
        carrier_attacks=(tension.carrier,),
        labels=tension.labels,
        spelling_hypotheses=tension.spelling_hypotheses,
        description=tension.description,
        melodic_transition_status=tension.transition_status,
        melodic_next_attack=tension.transition.next_attack
        if tension.transition is not None
        else None,
    )


def observation_from_melodic_tension(
    tension: MelodicTension,
    *,
    line_attacks: Iterable[Attack] = (),
    window: tuple[int, int] | None = None,
) -> TensionObservation:
    """Construit l'observation d'une tension mélodique, fenêtre du fond ou imposée.

    ``line_attacks`` fournit la ligne complète : seuls les contrôles
    singleton de partition y sont calculés ; la transition mélodique
    (``transition``/``transition_status`` du reading source) est conservée
    telle quelle dans le porteur. Par défaut la fenêtre est celle du fond
    stable du reading ; ``window=`` permet de séquencer temporellement les
    porteurs d'un même fond (par exemple la fenêtre de l'attaque porteuse).
    """
    win = (
        (int(tension.window[0]), int(tension.window[1]))
        if window is None
        else (int(window[0]), int(window[1]))
    )
    partition = tuple(
        a for a in _sorted_attacks(line_attacks) if _onset_in_window(a.onset, win)
    )
    return TensionObservation(
        window=win,
        root=tension.background.root,
        quality=Quality.DOM7,
        tensions=(_carrier_from_melodic_tension(tension),),
        source_kind="melodic",
        attacks=partition,
    )


def observations_from_melodic_reading(
    reading: MelodicDominantReading,
) -> tuple[TensionObservation, ...]:
    """Observation unique d'un reading mélodique : sa fenêtre de fond stable.

    Toutes les tensions mélodiques distinctes du fond y sont conservées
    comme porteurs séparés — chacune avec son attaque porteuse, ses
    hypothèses et son endpoint résolu — sans dupliquer la fenêtre du fond.
    Les candidats ``already_in_background`` ne deviennent pas des tensions :
    ce sont des classes déjà dans le fond. Sans tension distincte, aucune
    observation n'est produite. Pour séquencer les porteurs dans le temps,
    utiliser ``observation_from_melodic_tension(..., window=...)``.
    """
    if not reading.tensions:
        return ()
    win = (int(reading.window[0]), int(reading.window[1]))
    partition = tuple(
        a for a in _sorted_attacks(reading.line) if _onset_in_window(a.onset, win)
    )
    return (
        TensionObservation(
            window=win,
            root=reading.background.root,
            quality=Quality.DOM7,
            tensions=tuple(
                _carrier_from_melodic_tension(tension) for tension in reading.tensions
            ),
            source_kind="melodic",
            attacks=partition,
        ),
    )


@dataclass(frozen=True, slots=True)
class TrajectoryEndpoint:
    """Endpoint individuel résolu d'un porteur, ou ``null`` motivé."""

    status: TrajectoryEndpointStatus
    attack: Attack | None = None
    layer: str | None = None
    movement_semitones: int | None = None
    source_partition_size: int | None = None
    following_partition_size: int | None = None
    reason: str = ""

    @property
    def affirmed(self) -> bool:
        return self.status is TrajectoryEndpointStatus.AFFIRMED

    def to_dict(self) -> dict[str, object]:
        return {
            "status": self.status.value,
            "affirmed": self.affirmed,
            "endpoint": (
                {
                    "key": self.attack.key,
                    "pitch_class": pc(self.attack.key),
                    "onset": self.attack.onset,
                    "duration": self.attack.duration,
                    "offset": self.attack.offset,
                    "layer": self.attack.layer,
                }
                if self.attack is not None
                else None
            ),
            "layer": self.layer,
            "movement_semitones": self.movement_semitones,
            "source_partition_size": self.source_partition_size,
            "following_partition_size": self.following_partition_size,
            "reason": self.reason,
        }


def _partition_size(
    attacks: tuple[Attack, ...], layer: str, onset: int
) -> int | None:
    if not attacks:
        return None
    return sum(1 for a in attacks if a.layer == layer and a.onset == onset)


def _resolve_endpoint(
    carrier: TensionCarrier,
    observation: TensionObservation,
    following: TensionObservation | None,
) -> TrajectoryEndpoint:
    """Résout l'endpoint d'un porteur selon les règles du chantier.

    Porteur mélodique : la transition observée du reading source fait foi,
    sauf si les tailles de partition de la ligne fournie montrent une
    partition non singleton à l'onset du porteur ou de la suivante.
    Porteur vertical/générique : endpoint affirmé seulement si exactement
    une attaque porte la classe dans sa couche à son onset et exactement
    une attaque de la même couche occupe l'onset cible dans l'observation
    suivante du même segment. Sans attaques fournies : jamais affirmé.
    """
    if carrier.is_melodic_carrier:
        attack_carrier = carrier.carrier_attacks[0] if carrier.carrier_attacks else None
        layer = (
            attack_carrier.layer
            if attack_carrier is not None
            else (carrier.melodic_next_attack.layer if carrier.melodic_next_attack else None)
        )
        src_size = (
            _partition_size(observation.attacks, layer, attack_carrier.onset)
            if attack_carrier is not None and layer is not None
            else None
        )
        fol_size = (
            _partition_size(observation.attacks, layer, carrier.melodic_next_attack.onset)
            if carrier.melodic_next_attack is not None and layer is not None
            else None
        )
        if (
            carrier.melodic_transition_status is MelodicTransitionStatus.OBSERVED
            and carrier.melodic_next_attack is not None
            and attack_carrier is not None
        ):
            if (src_size is not None and src_size != 1) or (
                fol_size is not None and fol_size != 1
            ):
                return TrajectoryEndpoint(
                    status=TrajectoryEndpointStatus.NULL_POLYPHONIC_PARTITION,
                    layer=layer,
                    source_partition_size=src_size,
                    following_partition_size=fol_size,
                    reason=(
                        "transition mélodique observée mais partition non singleton "
                        "dans la même ligne : endpoint individuel null"
                    ),
                )
            return TrajectoryEndpoint(
                status=TrajectoryEndpointStatus.AFFIRMED,
                attack=carrier.melodic_next_attack,
                layer=layer,
                movement_semitones=carrier.melodic_next_attack.key - attack_carrier.key,
                source_partition_size=src_size,
                following_partition_size=fol_size,
                reason=(
                    "transition mélodique observée dans la même ligne et la même "
                    "fenêtre"
                    + (
                        " (partition singleton vérifiée)"
                        if src_size is not None
                        else " (tailles de partition non fournies)"
                    )
                ),
            )
        return TrajectoryEndpoint(
            status=TrajectoryEndpointStatus.NULL_MELODIC_TRANSITION,
            layer=layer,
            source_partition_size=src_size,
            following_partition_size=fol_size,
            reason=(
                f"transition mélodique {carrier.melodic_transition_status.value} : "
                "endpoint null, aucune note plus lointaine substituée"
            ),
        )

    if not carrier.carrier_attacks:
        return TrajectoryEndpoint(
            status=TrajectoryEndpointStatus.NULL_NO_INDIVIDUAL_LINE,
            reason=(
                "aucune attaque individuelle de lignée fournie pour ce porteur : "
                "endpoint null"
            ),
        )

    carrier_attack = carrier.carrier_attacks[0]
    layer = carrier_attack.layer
    src_size = _partition_size(observation.attacks, layer, carrier_attack.onset)
    if len(carrier.carrier_attacks) != 1:
        return TrajectoryEndpoint(
            status=TrajectoryEndpointStatus.NULL_POLYPHONIC_PARTITION,
            layer=layer,
            source_partition_size=src_size,
            following_partition_size=None,
            reason=(
                "plusieurs attaques portent cette classe : pas de porteur "
                "individuel singleton, endpoint null"
            ),
        )
    if src_size is not None and src_size != 1:
        return TrajectoryEndpoint(
            status=TrajectoryEndpointStatus.NULL_POLYPHONIC_PARTITION,
            layer=layer,
            source_partition_size=src_size,
            following_partition_size=None,
            reason=(
                "partition polyphonique à l'onset du porteur dans sa couche : "
                "endpoint individuel null"
            ),
        )
    if following is None:
        return TrajectoryEndpoint(
            status=TrajectoryEndpointStatus.NULL_NO_FOLLOWING_PARTITION,
            layer=layer,
            source_partition_size=src_size,
            reason=(
                "pas d'observation suivante dans le segment : endpoint null"
            ),
        )
    same_layer = sorted(
        (a for a in following.attacks if a.layer == layer and a.onset >= carrier_attack.onset),
        key=lambda a: (a.onset, a.key),
    )
    if not same_layer:
        return TrajectoryEndpoint(
            status=TrajectoryEndpointStatus.NULL_NO_FOLLOWING_SAME_LINE,
            layer=layer,
            source_partition_size=src_size,
            following_partition_size=0 if following.attacks else None,
            reason="aucune attaque de la même couche dans l'observation suivante : endpoint null",
        )
    target = same_layer[0]
    fol_size = _partition_size(following.attacks, layer, target.onset)
    if fol_size is not None and fol_size != 1:
        return TrajectoryEndpoint(
            status=TrajectoryEndpointStatus.NULL_POLYPHONIC_PARTITION,
            layer=layer,
            source_partition_size=src_size,
            following_partition_size=fol_size,
            reason=(
                "partition polyphonique à l'onset cible dans la même couche : "
                "endpoint individuel null"
            ),
        )
    return TrajectoryEndpoint(
        status=TrajectoryEndpointStatus.AFFIRMED,
        attack=target,
        layer=layer,
        movement_semitones=target.key - carrier_attack.key,
        source_partition_size=src_size,
        following_partition_size=fol_size,
        reason="partition singleton dans la même couche à l'onset du porteur et à l'onset cible",
    )


@dataclass(frozen=True, slots=True)
class TrajectoryTension:
    """Porteur d'observation enrichi de son endpoint résolu."""

    carrier: TensionCarrier
    endpoint: TrajectoryEndpoint

    def to_dict(self) -> dict[str, object]:
        return {**self.carrier.to_dict(), "endpoint": self.endpoint.to_dict()}


@dataclass(frozen=True, slots=True)
class TrajectoryObservation:
    """Observation sérialisée d'une trajectoire, endpoint résolu par tension."""

    index: int
    observation: TensionObservation
    tensions: tuple[TrajectoryTension, ...] = ()

    @property
    def window(self) -> tuple[int, int]:
        return self.observation.window

    @property
    def duration_ticks(self) -> int:
        return self.observation.duration_ticks

    @property
    def root(self) -> int:
        return self.observation.root

    @property
    def quality(self) -> Quality:
        return self.observation.quality

    def to_dict(self) -> dict[str, object]:
        return {
            "index": self.index,
            "window": _window_dict(self.window),
            "duration_ticks": self.duration_ticks,
            "root": self.root,
            "quality": self.quality.value,
            "source_kind": self.observation.source_kind,
            "expected_root": self.observation.expected_root,
            "tritone_substitute_root": self.observation.tritone_substitute_root,
            "relative_tensions": list(self.observation.relative_tensions),
            "tensions": [t.to_dict() for t in self.tensions],
            "attacks": [
                _attack_dict(attack, attack_index)
                for attack_index, attack in enumerate(self.observation.attacks)
            ],
            "attribution_limits": list(self.observation.attribution_limits),
        }


@dataclass(frozen=True, slots=True)
class TrajectoryLeg:
    """Jambe entre deux observations consécutives du même segment."""

    from_index: int
    to_index: int
    from_window: tuple[int, int]
    to_window: tuple[int, int]
    root_from: int
    root_to: int
    expected_root: int
    tritone_substitute_root: int
    movement_kind: TrajectoryMovementKind
    arrival_timing: TrajectoryArrivalTiming
    deferred_expected_from_indices: tuple[int, ...] = ()
    deferred_tritone_substitute_from_indices: tuple[int, ...] = ()
    gap_ticks: int = 0
    onset_gap_ticks: int = 0
    tensions_from_relative: tuple[int, ...] = ()
    tensions_to_relative: tuple[int, ...] = ()

    @property
    def is_persistence(self) -> bool:
        return self.movement_kind is TrajectoryMovementKind.PERSISTENCE

    @property
    def is_arrival(self) -> bool:
        return self.movement_kind in (
            TrajectoryMovementKind.DESCENDING_FIFTH_ARRIVAL,
            TrajectoryMovementKind.TRITONE_SUBSTITUTE_OF_EXPECTED,
        )

    def to_dict(self) -> dict[str, object]:
        return {
            "from_index": self.from_index,
            "to_index": self.to_index,
            "from_window": _window_dict(self.from_window),
            "to_window": _window_dict(self.to_window),
            "root_from": self.root_from,
            "root_to": self.root_to,
            "expected_root": self.expected_root,
            "tritone_substitute_root": self.tritone_substitute_root,
            "root_movement_semitones_mod12": (self.root_to - self.root_from) % 12,
            "movement_kind": self.movement_kind.value,
            "is_persistence": self.is_persistence,
            "is_arrival": self.is_arrival,
            "arrival_timing": self.arrival_timing.value,
            "deferred_expected_from_indices": list(self.deferred_expected_from_indices),
            "deferred_tritone_substitute_from_indices": list(
                self.deferred_tritone_substitute_from_indices
            ),
            "gap_ticks": self.gap_ticks,
            "onset_gap_ticks": self.onset_gap_ticks,
            "tensions_from_relative": list(self.tensions_from_relative),
            "tensions_to_relative": list(self.tensions_to_relative),
        }


@dataclass(frozen=True, slots=True)
class TrajectoryBreak:
    """Rupture d'horizon entre deux observations non reliées."""

    from_index: int
    to_index: int
    from_window: tuple[int, int]
    to_window: tuple[int, int]
    root_from: int
    root_to: int
    gap_ticks: int
    horizon_ticks: int
    reason: str = "horizon_exceeded"

    def to_dict(self) -> dict[str, object]:
        return {
            "from_index": self.from_index,
            "to_index": self.to_index,
            "from_window": _window_dict(self.from_window),
            "to_window": _window_dict(self.to_window),
            "root_from": self.root_from,
            "root_to": self.root_to,
            "gap_ticks": self.gap_ticks,
            "horizon_ticks": self.horizon_ticks,
            "reason": self.reason,
        }


@dataclass(frozen=True, slots=True)
class DominantTensionTrajectory:
    """Segment borné d'une suite d'observations reliées par ses jambes."""

    segment_index: int
    observations: tuple[TrajectoryObservation, ...]
    legs: tuple[TrajectoryLeg, ...] = ()

    @property
    def observation_indices(self) -> tuple[int, ...]:
        return tuple(o.index for o in self.observations)

    @property
    def roots(self) -> tuple[int, ...]:
        return tuple(o.root for o in self.observations)

    @property
    def has_persistence(self) -> bool:
        return any(leg.is_persistence for leg in self.legs)

    @property
    def start_window(self) -> tuple[int, int] | None:
        return self.observations[0].window if self.observations else None

    @property
    def end_window(self) -> tuple[int, int] | None:
        return self.observations[-1].window if self.observations else None

    @property
    def duration_ticks(self) -> int:
        if not self.observations:
            return 0
        return self.observations[-1].window[1] - self.observations[0].window[0]

    def to_dict(self) -> dict[str, object]:
        return {
            "segment_index": self.segment_index,
            "observation_indices": list(self.observation_indices),
            "observation_count": len(self.observations),
            "leg_count": len(self.legs),
            "start_window": (
                _window_dict(self.start_window) if self.start_window else None
            ),
            "end_window": _window_dict(self.end_window) if self.end_window else None,
            "duration_ticks": self.duration_ticks,
            "roots": list(self.roots),
            "has_persistence": self.has_persistence,
            "movement_kinds": [leg.movement_kind.value for leg in self.legs],
            "observations": [o.to_dict() for o in self.observations],
            "legs": [leg.to_dict() for leg in self.legs],
        }


@dataclass(frozen=True, slots=True)
class TensionTrajectoryReport:
    """Trajectoires complètes d'une suite ordonnée, ruptures explicites."""

    horizon_ticks: int | None
    observations: tuple[TrajectoryObservation, ...]
    trajectories: tuple[DominantTensionTrajectory, ...]
    legs: tuple[TrajectoryLeg, ...] = ()
    breaks: tuple[TrajectoryBreak, ...] = ()
    limitations: tuple[str, ...] = _TRAJECTORY_LIMITATIONS

    @property
    def trajectory_count(self) -> int:
        return len(self.trajectories)

    @property
    def break_count(self) -> int:
        return len(self.breaks)

    def to_dict(self) -> dict[str, object]:
        return {
            "horizon_ticks": self.horizon_ticks,
            "observation_count": len(self.observations),
            "trajectory_count": self.trajectory_count,
            "leg_count": len(self.legs),
            "break_count": self.break_count,
            "observations": [o.to_dict() for o in self.observations],
            "trajectories": [t.to_dict() for t in self.trajectories],
            "legs": [leg.to_dict() for leg in self.legs],
            "breaks": [b.to_dict() for b in self.breaks],
            "limitations": list(self.limitations),
        }


def trajectory_report(
    observations: Iterable[TensionObservation],
    *,
    max_gap_ticks: int | None = None,
) -> TensionTrajectoryReport:
    """Relie une suite ordonnée d'observations en trajectoires bornées.

    L'ordre fourni est conservé tel quel (les débuts de fenêtre doivent être
    non décroissants). ``max_gap_ticks`` est l'horizon fourni : un écart
    ``début_suivant - fin_précédent`` supérieur à l'horizon interrompt la
    trajectoire — les observations passent dans des segments distincts et la
    rupture est listée dans ``breaks``, sans jambe créée. Sans horizon
    (``None``), aucune rupture n'est prononcée pour cause d'écart.

    Chaque jambe classe la racine suivante par rapport à la racine attendue
    ``root + 5`` de la racine précédente (voir ``TrajectoryMovementKind``) ;
    ``arrival_timing`` distingue l'arrivée immédiate de l'arrivée différée
    depuis une observation antérieure du segment. Les endpoints sont
    résolus par porteur selon ``_resolve_endpoint``. Aucun scalaire de
    tension perçue ni verdict fonctionnel global n'est produit.
    """
    if max_gap_ticks is not None and max_gap_ticks < 0:
        raise ValueError(f"horizon invalide (négatif) : {max_gap_ticks}")
    suite = tuple(observations)
    if not suite:
        raise ValueError("suite d'observations vide : aucune trajectoire possible")
    for previous, current in itertools.pairwise(suite):
        if current.window[0] < previous.window[0]:
            raise ValueError(
                "observations non ordonnées : les débuts de fenêtre doivent "
                f"être non décroissants ({previous.window} puis {current.window})"
            )

    groups: list[tuple[int, ...]] = []
    current_group: list[int] = [0]
    breaks: list[TrajectoryBreak] = []
    for index in range(1, len(suite)):
        gap = suite[index].window[0] - suite[index - 1].window[1]
        if max_gap_ticks is not None and gap > max_gap_ticks:
            breaks.append(
                TrajectoryBreak(
                    from_index=index - 1,
                    to_index=index,
                    from_window=suite[index - 1].window,
                    to_window=suite[index].window,
                    root_from=suite[index - 1].root,
                    root_to=suite[index].root,
                    gap_ticks=gap,
                    horizon_ticks=max_gap_ticks,
                )
            )
            groups.append(tuple(current_group))
            current_group = [index]
        else:
            current_group.append(index)
    groups.append(tuple(current_group))

    resolved_by_index: dict[int, TrajectoryObservation] = {}
    segments: list[DominantTensionTrajectory] = []
    all_legs: list[TrajectoryLeg] = []
    for segment_index, group in enumerate(groups):
        resolved: list[TrajectoryObservation] = []
        for position, global_index in enumerate(group):
            observation = suite[global_index]
            following = (
                suite[group[position + 1]] if position + 1 < len(group) else None
            )
            tensions = tuple(
                TrajectoryTension(
                    carrier=carrier,
                    endpoint=_resolve_endpoint(carrier, observation, following),
                )
                for carrier in observation.tensions
            )
            trajectory_observation = TrajectoryObservation(
                index=global_index, observation=observation, tensions=tensions
            )
            resolved.append(trajectory_observation)
            resolved_by_index[global_index] = trajectory_observation

        legs: list[TrajectoryLeg] = []
        for position in range(1, len(group)):
            previous_index = group[position - 1]
            current_index = group[position]
            previous = suite[previous_index]
            current = suite[current_index]
            expected = previous.expected_root
            substitute = previous.tritone_substitute_root
            persistence = (
                current.root == previous.root
                and bool(previous.relative_tensions)
                and tuple(sorted(previous.relative_tensions))
                == tuple(sorted(current.relative_tensions))
            )
            if persistence:
                movement = TrajectoryMovementKind.PERSISTENCE
            elif current.root == previous.root:
                movement = TrajectoryMovementKind.SAME_ROOT
            elif current.root == expected:
                movement = TrajectoryMovementKind.DESCENDING_FIFTH_ARRIVAL
            elif current.root == substitute:
                movement = TrajectoryMovementKind.TRITONE_SUBSTITUTE_OF_EXPECTED
            else:
                movement = TrajectoryMovementKind.UNDETERMINED
            earlier = group[: position - 1]
            deferred_expected = tuple(
                j for j in earlier if suite[j].expected_root == current.root
            )
            deferred_substitute = tuple(
                j for j in earlier if suite[j].tritone_substitute_root == current.root
            )
            if movement in (
                TrajectoryMovementKind.DESCENDING_FIFTH_ARRIVAL,
                TrajectoryMovementKind.TRITONE_SUBSTITUTE_OF_EXPECTED,
            ):
                timing = TrajectoryArrivalTiming.IMMEDIATE
            elif deferred_expected or deferred_substitute:
                timing = TrajectoryArrivalTiming.DEFERRED
            else:
                timing = TrajectoryArrivalTiming.NOT_AN_ARRIVAL
            legs.append(
                TrajectoryLeg(
                    from_index=previous_index,
                    to_index=current_index,
                    from_window=previous.window,
                    to_window=current.window,
                    root_from=previous.root,
                    root_to=current.root,
                    expected_root=expected,
                    tritone_substitute_root=substitute,
                    movement_kind=movement,
                    arrival_timing=timing,
                    deferred_expected_from_indices=deferred_expected,
                    deferred_tritone_substitute_from_indices=deferred_substitute,
                    gap_ticks=current.window[0] - previous.window[1],
                    onset_gap_ticks=current.window[0] - previous.window[0],
                    tensions_from_relative=previous.relative_tensions,
                    tensions_to_relative=current.relative_tensions,
                )
            )
        all_legs.extend(legs)
        segments.append(
            DominantTensionTrajectory(
                segment_index=segment_index,
                observations=tuple(resolved),
                legs=tuple(legs),
            )
        )

    return TensionTrajectoryReport(
        horizon_ticks=max_gap_ticks,
        observations=tuple(resolved_by_index[i] for i in range(len(suite))),
        trajectories=tuple(segments),
        legs=tuple(all_legs),
        breaks=tuple(breaks),
    )


def _trajectory_example_cases() -> list[dict[str, object]]:
    """Cas de trajectoires bornés : chaîne synthétique et fenêtres transcrites.

    - ``synthetic_g7b9_c7sharp11_fmaj7`` : G7♭9 (touches
      55, 59, 62, 65, 68) puis C7♯11 sans quinte (48, 52, 58, 66) puis
      Fmaj7 construit — tensions séparées par fenêtre (rel1 puis rel6),
      deux arrivées en quinte descendante (G→C, C→F) ;
    - ``persistence_g7b9_constructed`` : le même G7♭9 à deux fenêtres
      consécutives — persistance, deux observations distinctes conservées ;
    - ``hr114_transcribed_melodic`` : fenêtre transcrite de HR-114 (fond
      A7 3840–5664, ligne ``track:0:channel:2``, ♭9 mélodique 70@4320) —
      trajectoire à observation unique (les deux porteurs mélodiques du
      fond conservés séparément), endpoint affirmé pour la ♭9 (suivante
      69@4800, −1 demi-ton) et null motivé pour le second porteur sans
      suivante dans la fenêtre ;
    - ``hr213_transcribed_polyphonic`` : fenêtre transcrite de HR-213
      (7680, touches 37/61/65/67/71 dans la partition polyphonique
      ``track:0:channel:0``, racine D♭ candidate, rel6) puis arrivée Cmaj7
      à 9600 (racine transposée telle quelle, sans touches inventées) —
      endpoint null pour partition polyphonique, jambe en substitut
      tritonique de la racine attendue ;
    - ``horizon_break_constructed`` : écart de 4040 ticks pour un horizon
      de 960 — rupture explicite, aucune jambe reliant les observations ;
    - ``deferred_arrival_constructed`` : G7♭9 puis D7 puis Cmaj7 construits —
      la seconde jambe est indéterminée face à sa précédente mais différée
      depuis la première observation (attendue do).
    """

    def _voicing_obs(
        keys: tuple[int, ...], root: int, window: tuple[int, int]
    ) -> TensionObservation:
        reading = readings_from_sonority(
            Sonority.from_keys(keys, onset=window[0], span=window[1] - window[0]),
            root=root,
        ).readings[0]
        return observation_from_voicing(reading, window)

    def _lecture_obs(
        keys: tuple[int, ...],
        root: int,
        quality: Quality,
        window: tuple[int, int],
    ) -> TensionObservation:
        return observation_from_lecture(
            lire(
                Sonority.from_keys(
                    keys, onset=window[0], span=window[1] - window[0]
                ),
                root=root,
                quality=quality,
            ),
            window=window,
        )

    g7b9_keys = (55, 59, 62, 65, 68)
    chain = trajectory_report(
        (
            _voicing_obs(g7b9_keys, 7, (0, 960)),
            _voicing_obs((48, 52, 58, 66), 0, (960, 1920)),
            _lecture_obs((53, 57, 60, 64), 5, Quality.MAJ7, (1920, 2880)),
        ),
        max_gap_ticks=960,
    )
    persistence = trajectory_report(
        (
            _voicing_obs(g7b9_keys, 7, (0, 960)),
            _voicing_obs(g7b9_keys, 7, (960, 1920)),
        ),
        max_gap_ticks=960,
    )

    hr114_background = lire(
        Sonority.from_keys((45, 57, 61, 64, 67), onset=3840, span=1824),
        root=9,
        quality=Quality.DOM7,
    )
    layer114 = "track:0:channel:2"
    hr114 = trajectory_report(
        observations_from_melodic_reading(
            melodic_reading(
                hr114_background,
                (
                    Attack(69, 3840, 413, layer=layer114),
                    Attack(70, 4320, 413, layer=layer114),
                    Attack(69, 4800, 413, layer=layer114),
                    Attack(65, 5280, 413, layer=layer114),
                ),
            )
        )
    )

    layer213 = "track:0:channel:0"
    keys213 = (37, 61, 65, 67, 71)
    hr213_reading = readings_from_sonority(
        Sonority.from_keys(keys213, onset=7680, span=1920), root=1
    ).readings[0]
    hr213 = trajectory_report(
        (
            observation_from_voicing(
                hr213_reading,
                (7680, 9600),
                attacks=tuple(
                    Attack(key, 7680, 1920, layer=layer213) for key in keys213
                ),
            ),
            TensionObservation(
                window=(9600, 11424),
                root=0,
                quality=Quality.MAJ7,
                source_kind="lecture",
            ),
        ),
        max_gap_ticks=1920,
    )

    horizon_break = trajectory_report(
        (
            _voicing_obs(g7b9_keys, 7, (0, 960)),
            _voicing_obs((48, 52, 58, 66), 0, (5000, 5960)),
        ),
        max_gap_ticks=960,
    )
    deferred = trajectory_report(
        (
            _voicing_obs(g7b9_keys, 7, (0, 960)),
            _lecture_obs((50, 54, 57, 60), 2, Quality.DOM7, (960, 1920)),
            TensionObservation(
                window=(1920, 2880),
                root=0,
                quality=Quality.MAJ7,
                source_kind="lecture",
            ),
        ),
        max_gap_ticks=960,
    )

    cases = (
        ("synthetic_g7b9_c7sharp11_fmaj7", chain),
        ("persistence_g7b9_constructed", persistence),
        ("hr114_transcribed_melodic", hr114),
        ("hr213_transcribed_polyphonic", hr213),
        ("horizon_break_constructed", horizon_break),
        ("deferred_arrival_constructed", deferred),
    )
    return [
        {"name": name, "report": report.to_dict()} for name, report in cases
    ]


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
    leur transition réelle ou ``None`` motivée, et les trajectoires
    ``trajectory_cases`` (voir ``_trajectory_example_cases``) : suite
    ordonnée d'observations reliée en segments bornés, jambes classées
    face à la racine attendue ``root + 5``, ruptures d'horizon explicites
    et endpoints seulement pour partitions singleton.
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
        "trajectory_cases": _trajectory_example_cases(),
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
    "DominantTensionTrajectory",
    "DominantVoicingReading",
    "DominantVoicingReport",
    "MelodicBackground",
    "MelodicDominantReading",
    "MelodicTension",
    "MelodicTensionStatus",
    "MelodicTransition",
    "MelodicTransitionStatus",
    "ProposalStatus",
    "TensionCarrier",
    "TensionObservation",
    "TensionTrajectoryReport",
    "TrajectoryArrivalTiming",
    "TrajectoryBreak",
    "TrajectoryEndpoint",
    "TrajectoryEndpointStatus",
    "TrajectoryLeg",
    "TrajectoryMovementKind",
    "TrajectoryObservation",
    "TrajectoryTension",
    "VoicingTone",
    "VoicingToneKind",
    "alteration_description",
    "describe_collection",
    "example_report",
    "melodic_reading",
    "melodic_tensions",
    "observation_from_lecture",
    "observation_from_melodic_tension",
    "observation_from_voicing",
    "observations_from_melodic_reading",
    "propose_altered_dominant",
    "reading_from_lecture",
    "readings_from_lectures",
    "readings_from_sonority",
    "trajectory_report",
    "voicing_report",
]
