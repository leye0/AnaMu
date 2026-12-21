"""Modulation, pivots et confirmations multi-échelles (sujet H06).

Ce module décrit **comment un centre tonal en remplace un autre** : lectures
doubles d'un accord de jonction, typage de la jonction entre deux centres
(imbrication, jonction chromatique, juxtaposition), puis confirmations d'un
centre à plusieurs échelles (trame, fenêtre, cadence, région, œuvre).

Principes hérités du module ``tonal`` :

- aucun centre n'est imposé : les lectures concurrentes restent visibles ;
- un pivot n'est déclaré que s'il est **observé** dans les deux centres ;
- les cas indécis gardent un statut explicite (``indeterminate``,
  ``inconclusive``, ``no_data``), jamais un verdict fabriqué.

Lecture multiple (N > 2 centres) : un même accord de frontière peut être lu face
à N centres (`analyze_pivot_multi`, ou `analyze_pivot` avec ``extra_centers``),
et une zone de jonction peut être confrontée à plus de deux centres ancrés
(`analyze_junction` avec ``extra_centers``). Les comparaisons pairwise
existantes restent visibles ; la priorité de typage reste inchangée pour deux
centres ; une concurrence non départageable entre plus de deux centres reçoit
un statut explicite (``indeterminate`` / ``undetermined_junction``) avec
``arbitration = not_arbitrated`` et les candidats listés — aucun verdict forcé.

Vocabulaire historique (H06, H35) : *imbrication* (pivot commun), *jonction
chromatique* (dominante appliquée ou altération à la frontière), *juxtaposition*
(entrée abrupte sans accord commun). Ce classement est un vocabulaire
historique du pivotement, cité par les rapports datés d'après le modèle
Beaudet ; il n'est **pas certifié** : la certification historique sur
répertoire n'est pas établie et le typage perceptif n'a pas été évalué
(`THREE_TYPE_EPISTEMIC_STATUS`). Les types ajoutés pour la lecture multiple
portent le statut épistémique `EPISTEMIC_STATUS` : vocabulaire historique, non
certifié. Le contrat structuré `junction_type_contract` expose ce statut, le
classement des trois types, les frontières de régions, l'alignement de forme
et les constats de jonction pour H35, sans produire — dans le contrat v1 —
de niveau d'installation Beaudet ni de certification perceptive ou historique.
La fonction séparée `installation_levels` (H35, niveau par région ancrée)
construit ses degrés **par-dessus** ce contrat : retour au centre de
référence, étendue de support en ticks, concordance formelle déclarée et
jonctions typées alimentent le niveau, aucun seuil numérique de cadences
ne suffit seul, et toute preuve manquante laisse le statut explicite
``not_established`` / ``non_établi`` plutôt qu'un niveau inventé.

Jonction enharmonique à la frontière (coordination H12, sans production H12) :
quand un accord de frontière n'a **aucune lecture commune exacte** (pas de pivot
commun ni partiel), une réécriture enharmonique **exacte** de ses altérations —
mêmes classes de hauteurs, graphie différente, par exemple sol♭/fa♯ — peut relier
la graphie littérale (lecture côté arrivée) à une lecture côté départ. La lecture
enharmonique reste alors visible (`EnharmonicReading`, paire de graphies en
preuve), **à côté** de la lecture dominante appliquée éventuelle, sans fabriquer
de pivot diatonique. Priorité documentée : pivot commun, dominante appliquée,
pivot partiel, entrée abrupte, puis seulement jonction enharmonique ; sans
réécriture exacte, la jonction reste ``undetermined_junction``. Aucune catégorie
historique de sixte augmentée n'est produite ici (inventaire réservé à H12) et la
graphie littérale n'est pas certifiée : le type ajouté porte `EPISTEMIC_STATUS`.
"""

from __future__ import annotations

from dataclasses import dataclass
from itertools import combinations, pairwise
from typing import Any

from .chords import Chord, parse_chord
from .context import CenterScore, Region, WorkAnalysis, analyze_work, center_name
from .degrees import mode_by_name, scale_pitches
from .function import DegreeReading, cadence_credits, read_chord_all
from .pitch import LETTERS, NATURAL_PC, Pitch, parse_pitch, spellings_for_pc

__all__ = [
    "ABRUPT_ENTRY",
    "ABSENT",
    "ALIGNED",
    "APPLIED_DOMINANT",
    "ARBITRATED",
    "CHROMATIC_JUNCTION",
    "COMMON_CHORD",
    "CONFIRMED",
    "ENHARMONIC_JUNCTION",
    "EPISTEMIC_STATUS",
    "EXAMPLE_PROGRESSION",
    "HISTORICAL_CERTIFICATION",
    "IMBRICATION",
    "INCONCLUSIVE",
    "INDETERMINATE",
    "JUNCTION_TYPE_EPISTEMIC_STATUSES",
    "JUXTAPOSITION",
    "MODULATIONS_TYPED",
    "MULTI_SCALE",
    "NOT_ARBITRATED",
    "NO_DATA",
    "PARTIAL",
    "PARTIALLY_TYPED",
    "PARTIAL_PIVOT",
    "PERCEPTUAL_TYPING",
    "PIVOT_TYPE_EPISTEMIC_STATUSES",
    "SCALES",
    "SCALE_CADENCE",
    "SCALE_FRAME",
    "SCALE_REGION",
    "SCALE_WINDOW",
    "SCALE_WORK",
    "SINGLE_REGION",
    "SINGLE_SCALE",
    "SOURCE_ONLY",
    "THREE_JUNCTION_TYPES",
    "THREE_TYPE_EPISTEMIC_STATUS",
    "UNDETERMINED_JUNCTION",
    "UNMATCHED",
    "UNTYPED",
    "AFFILIATED_ZONE",
    "INSTALLATION_EPISTEMIC_STATUS",
    "INSTALLATION_LEVEL_NOT_ESTABLISHED",
    "INSTALLATION_LEVELS",
    "MAIN_ZONE",
    "SECONDARY_REAL_ZONE",
    "TRANSIT_ZONE",
    "InstallationComparison",
    "InstallationLevel",
    "installation_level_label",
    "installation_levels",
    "CenterConfirmation",
    "CenterFrameReading",
    "CenterReading",
    "Confirmation",
    "EnharmonicReading",
    "FormAlignment",
    "Junction",
    "ModulationReport",
    "MultiPivotReading",
    "PivotReading",
    "align_form_boundaries",
    "analyze_junction",
    "analyze_modulation",
    "analyze_pivot",
    "analyze_pivot_multi",
    "arbitration_label",
    "confirm_center",
    "example_report",
    "junction_kind_label",
    "junction_type_contract",
    "junction_type_epistemic_status",
    "pivot_kind_label",
    "pivot_type_epistemic_status",
]

#: L'accord est observé exactement dans les deux centres : pivot commun (imbrication).
COMMON_CHORD = "common_chord"
#: Lecture exacte dans un centre, degré lisible à qualité divergente dans l'autre.
PARTIAL_PIVOT = "partial_pivot"
#: L'accord est la dominante du centre d'arrivée, étranger ou appliqué côté départ.
APPLIED_DOMINANT = "applied_dominant"
#: Le centre d'arrivée commence sans accord commun ni dominante préparée.
ABRUPT_ENTRY = "abrupt_entry"
#: L'accord n'appartient qu'au centre de départ : ce n'est pas un pivot.
SOURCE_ONLY = "source_only"
#: Aucune lecture exploitable dans les deux centres : rôle indéterminé.
INDETERMINATE = "indeterminate"

_KIND_LABELS: dict[str, str] = {
    COMMON_CHORD: "pivot commun (imbrication)",
    PARTIAL_PIVOT: "pivot partiel (qualité divergente)",
    APPLIED_DOMINANT: "jonction chromatique (dominante du centre d'arrivée)",
    ABRUPT_ENTRY: "juxtaposition (entrée abrupte)",
    SOURCE_ONLY: "accord du centre de départ",
    INDETERMINATE: "indéterminé",
}


def pivot_kind_label(kind: str) -> str:
    """Libellé français d'un type de pivot/jonction."""
    return _KIND_LABELS.get(kind, kind)


#: Statut épistémique des types ajoutés pour la lecture multiple : vocabulaire
#: historique, non certifié — aucune certification historique ou perceptive
#: n'est revendiquée.
EPISTEMIC_STATUS = "vocabulaire historique, non certifié"

#: Statut épistémique complet du typage des jonctions (contrat H35) : le
#: classement imbrication / jonction chromatique / juxtaposition est un
#: vocabulaire historique du pivotement, cité par les rapports datés d'après
#: le modèle Beaudet. La certification historique sur répertoire n'est pas
#: établie et le typage perceptif n'a pas été évalué ; rien ici ne produit de
#: niveau d'installation Beaudet, de certification perceptive ou de conclusion
#: historique.
THREE_TYPE_EPISTEMIC_STATUS = (
    "vocabulaire historique des trois types du pivotement "
    "(imbrication, jonction chromatique, juxtaposition), cité par les "
    "rapports datés d'après le modèle Beaudet ; "
    "certification historique : non établie ; typage perceptif : non évalué"
)

#: Certification historique du classement sur répertoire : non établie (H35
#: et la confrontation relèvent d'un autre chantier).
HISTORICAL_CERTIFICATION = "non établie"

#: Typage perceptif du classement : non évalué.
PERCEPTUAL_TYPING = "non évalué"

#: Typage décidé : concordance des lectures entre les centres concernés.
ARBITRATED = "arbitrated"
#: Concurrence entre plus de deux centres que la priorité à deux centres ne
#: départage pas : statut explicite, aucun verdict forcé.
NOT_ARBITRATED = "not_arbitrated"

_ARBITRATION_LABELS: dict[str, str] = {
    ARBITRATED: f"typage décidé (concordance des centres) — {EPISTEMIC_STATUS}",
    NOT_ARBITRATED: (
        f"non départagé entre plus de deux centres — {EPISTEMIC_STATUS}"
    ),
}


def arbitration_label(arbitration: str) -> str:
    """Libellé français d'un résultat d'arbitrage multi-centres."""
    return _ARBITRATION_LABELS.get(arbitration, arbitration)


def _as_chord(item: Chord | str) -> Chord:
    return item if isinstance(item, Chord) else parse_chord(item)


def _is_observed(reading: DegreeReading) -> bool:
    return reading.status == DegreeReading.OBSERVED


def _is_structural_mismatch(reading: DegreeReading) -> bool:
    return reading.status == DegreeReading.QUALITY_MISMATCH and reading.degree in (1, 5)


def _is_dominant_of_center(reading: DegreeReading) -> bool:
    return (
        reading.degree == 5
        and reading.function is not None
        and reading.function.value == "DOMINANT"
        and reading.status in (DegreeReading.OBSERVED, DegreeReading.QUALITY_MISMATCH)
    )


@dataclass(frozen=True, slots=True)
class CenterReading:
    """Lecture d'un même accord dans un centre (vue multi-centres).

    Type ajouté pour la lecture multiple : statut épistémique explicite
    (`EPISTEMIC_STATUS`), vocabulaire historique, non certifié.
    """

    center: tuple[int, str]
    reading: DegreeReading
    readings: tuple[DegreeReading, ...]

    #: Statut épistémique du type : vocabulaire historique, non certifié.
    epistemic_status: str = EPISTEMIC_STATUS

    @property
    def center_name(self) -> str:
        return center_name(*self.center)

    @property
    def labels(self) -> tuple[str, ...]:
        """Toutes les formes chiffrées visibles pour ce centre."""
        return tuple(r.label for r in self.readings)

    @property
    def observed(self) -> bool:
        """Vrai si l'accord est observé exactement dans ce centre."""
        return any(_is_observed(r) for r in self.readings)

    def as_dict(self) -> dict[str, Any]:
        return {
            "center": self.center_name,
            "label": self.reading.label,
            "labels": list(self.labels),
            "status": self.reading.status,
            "observed": self.observed,
            "epistemic_status": self.epistemic_status,
        }


@dataclass(frozen=True, slots=True)
class EnharmonicReading:
    """Réécriture enharmonique exacte reliant deux lectures d'un accord de frontière.

    Type ajouté pour la jonction enharmonique : statut épistémique explicite
    (`EPISTEMIC_STATUS`), vocabulaire historique, non certifié. La graphie
    littérale n'est pas certifiée : elle est déduite de l'empilement tertian
    du symbole d'accord, sans confrontation à une partition notée.

    ``literal_pitches`` est la graphie littérale des tons de l'accord ;
    ``rewritten_pitches`` est la même collection réécrite (mêmes classes de
    hauteurs, graphies différentes) ; ``pairs`` liste les graphies réécrites
    (avant → après) — par exemple ``("Gb", "F#")`` pour la septième d'``Ab7``.
    Aucune catégorie historique de sixte augmentée n'est produite ici.
    """

    literal_pitches: tuple[Pitch, ...]
    rewritten_pitches: tuple[Pitch, ...]
    pairs: tuple[tuple[Pitch, Pitch], ...]
    source_center: tuple[int, str]
    target_center: tuple[int, str]

    #: Statut épistémique du type : vocabulaire historique, non certifié.
    epistemic_status: str = EPISTEMIC_STATUS

    @property
    def pitch_classes(self) -> frozenset[int]:
        """Classes de hauteurs, identiques avant et après réécriture (exactitude)."""
        return frozenset(p.pc for p in self.literal_pitches)

    @property
    def exact(self) -> bool:
        """Vrai si la réécriture conserve exactement les classes de hauteurs."""
        return tuple(p.pc for p in self.literal_pitches) == tuple(
            p.pc for p in self.rewritten_pitches
        ) and any(before != after for before, after in self.pairs)

    @property
    def pair_names(self) -> tuple[tuple[str, str], ...]:
        """Paires de graphies en noms courts, ex. ``(("Gb", "F#"),)``."""
        return tuple((before.name, after.name) for before, after in self.pairs)

    @property
    def source_name(self) -> str:
        return center_name(*self.source_center)

    @property
    def target_name(self) -> str:
        return center_name(*self.target_center)

    def as_dict(self) -> dict[str, Any]:
        return {
            "literal": [p.name for p in self.literal_pitches],
            "rewritten": [p.name for p in self.rewritten_pitches],
            "pairs": [[before, after] for before, after in self.pair_names],
            "pitch_classes": sorted(self.pitch_classes),
            "exact": self.exact,
            "source": self.source_name,
            "target": self.target_name,
            "epistemic_status": self.epistemic_status,
        }


#: Qualités à graphie tertiane (lettres empilées de tierces) : la graphie
#: littérale des tons y est bien définie. Hors de ces qualités (``sus2``,
#: ``sus4``, ``min6``, ``maj6``), aucune lecture enharmonique n'est construite.
_TERTIAN_QUALITIES = frozenset(
    {"maj", "min", "dim", "aug", "maj7", "min7", "dom7", "dim7", "min7b5", "aug7"}
)

#: Borne d'altération relative acceptée pour rattacher un ton réécrit à un
#: degré du centre de départ (degré altéré lisible, ex. #4).
_MAX_DEGREE_REL_ALTER = 2


def _literal_spelling(chord: Chord) -> tuple[Pitch, ...] | None:
    """Graphie littérale des tons de ``chord`` (empilement de tierces).

    ``None`` hors qualités tertianes : la graphie littérale n'y est pas
    définie par empilement, aucune lecture enharmonique n'est alors construite.
    """
    if chord.quality not in _TERTIAN_QUALITIES:
        return None
    start = LETTERS.index(chord.root.letter)
    pitches: list[Pitch] = []
    for step, interval in enumerate(chord.intervals):
        letter = LETTERS[(start + 2 * step) % 7]
        pc = (chord.root_pc + interval) % 12
        alter = ((pc - NATURAL_PC[letter] + 18) % 12) - 6
        if abs(alter) > _MAX_DEGREE_REL_ALTER:
            return None
        pitches.append(Pitch(letter, alter))
    return tuple(pitches)


def _written_degrees(center: tuple[int, str]) -> tuple[Pitch, ...]:
    """Degrés écrits du centre (tonique canonique de ``center_name``).

    La lettre de tonique est celle que `center_name` affiche déjà pour le
    centre ; elle n'est pas certifiée comme graphie notée.
    """
    tonic_name = center_name(*center).split("/", 1)[0]
    return scale_pitches(parse_pitch(tonic_name), mode_by_name(center[1]))


def _degree_of(pitch: Pitch, written: tuple[Pitch, ...]) -> tuple[int, int] | None:
    """(degré, altération relative) d'un ton pour les degrés écrits d'un centre."""
    for index, degree_pitch in enumerate(written):
        if degree_pitch.letter == pitch.letter:
            return (index + 1, pitch.alter - degree_pitch.alter)
    return None


def _enharmonic_reading(
    chord: Chord,
    source: tuple[int, str],
    target: tuple[int, str],
) -> EnharmonicReading | None:
    """Lecture enharmonique exacte d'`chord` entre `source` et `target`, ou ``None``.

    Conditions cumulatives (aucune n'est relâchée) :

    - la graphie littérale est entièrement diatonique dans le centre d'arrivée
      (chaque ton littéral est un degré écrit de `target`) ;
    - côté départ, l'accord n'a ni lecture observée ni dominante appliquée
      candidate : sans réécriture, rien ne relie l'accord au centre de départ
      (seule une qualité divergente non structurelle est tolérée) ;
    - une réécriture exacte (mêmes classes de hauteurs, graphie différente)
      d'une altération d'un ton de l'accord — fondamentale conservée, seule
      l'altération d'un ton interne est réécrite — rend la collection lisible
      côté départ : chaque ton non réécrit est un degré écrit diatonique du
      départ, et le ton réécrit est rattaché à un degré du départ (altération
      relative bornée) ;
    - le ton réécrit n'est pas un degré écrit du centre d'arrivée : la
      réécriture déplace réellement la lecture vers le départ.

    Conserver la fondamentale est requis : c'est elle qui ancre la lecture côté
    arrivée (p. ex. la dominante ``V7``) à laquelle la réécriture doit rester
    reliée ; réécrire la racine détruirait ce lien. Le premier candidat dans
    l'ordre déterministe des tons et des graphies simples est retenu ; la paire
    de graphies reste en preuve. Sans candidat, ``None`` : aucun typage
    enharmonique n'est fabriqué.
    """
    literal = _literal_spelling(chord)
    if literal is None:
        return None
    target_written = _written_degrees(target)
    source_written = _written_degrees(source)
    target_names = {(p.letter, p.alter) for p in target_written}
    if any((p.letter, p.alter) not in target_names for p in literal):
        return None
    source_readings = read_chord_all(chord, source[0], source[1])
    if any(
        r.status in (DegreeReading.OBSERVED, DegreeReading.TONICIZATION_CANDIDATE)
        for r in source_readings
    ):
        return None
    for index, before in enumerate(literal):
        if index == 0 or before.alter == 0:
            continue
        alternatives = [
            candidate
            for candidate in spellings_for_pc(before.pc)
            if (candidate.letter, candidate.alter) != (before.letter, before.alter)
        ]
        alternatives.sort(key=lambda p: (abs(p.alter), p.letter))
        for after in alternatives:
            if (after.letter, after.alter) in target_names:
                continue
            rewritten = list(literal)
            rewritten[index] = after
            if tuple(p.pc for p in rewritten) != tuple(p.pc for p in literal):
                continue
            attachable = True
            for tone_index, tone in enumerate(rewritten):
                degree = _degree_of(tone, source_written)
                if degree is None:
                    attachable = False
                    break
                if tone_index == index:
                    if abs(degree[1]) > _MAX_DEGREE_REL_ALTER:
                        attachable = False
                        break
                elif degree[1] != 0:
                    attachable = False
                    break
            if not attachable:
                continue
            return EnharmonicReading(
                literal_pitches=literal,
                rewritten_pitches=tuple(rewritten),
                pairs=((before, after),),
                source_center=source,
                target_center=target,
            )
    return None


@dataclass(frozen=True, slots=True)
class PivotReading:
    """Lecture double d'un même accord pour deux centres voisins.

    Exemple historique (H06) : ``Am7`` lu ``vi7`` en do majeur et ``ii7`` en sol
    majeur — les deux lectures restent attachées à l'accord, sans trancher.

    Le typage relève du vocabulaire historique du pivotement
    (`THREE_TYPE_EPISTEMIC_STATUS`) : certification historique non établie,
    typage perceptif non évalué.
    """

    chord: Chord
    source_center: tuple[int, str]
    target_center: tuple[int, str]
    source_reading: DegreeReading
    target_reading: DegreeReading
    source_readings: tuple[DegreeReading, ...]
    target_readings: tuple[DegreeReading, ...]
    kind: str
    enharmonic: EnharmonicReading | None = None

    #: Statut épistémique du typage : vocabulaire historique des trois types
    #: du pivotement, non certifié (voir `THREE_TYPE_EPISTEMIC_STATUS`).
    epistemic_status: str = THREE_TYPE_EPISTEMIC_STATUS

    @property
    def labels(self) -> tuple[str, str]:
        """Formes chiffrées des lectures prioritaires dans les deux centres."""
        return (self.source_reading.label, self.target_reading.label)

    @property
    def source_name(self) -> str:
        return center_name(*self.source_center)

    @property
    def target_name(self) -> str:
        return center_name(*self.target_center)

    @property
    def observed_in_source(self) -> bool:
        return _is_observed(self.source_reading)

    @property
    def observed_in_target(self) -> bool:
        return _is_observed(self.target_reading)

    @property
    def observed_in_both(self) -> bool:
        """Vrai si l'accord est observé exactement dans les deux centres."""
        return self.observed_in_source and self.observed_in_target

    @property
    def is_pivot(self) -> bool:
        """Vrai pour un pivot commun ou partiel : double lecture réellement visible."""
        return self.kind in (COMMON_CHORD, PARTIAL_PIVOT)

    @property
    def evidence(self) -> tuple[str, ...]:
        """Lectures qui justifient le typage, bornées aux lectures prioritaires.

        La lecture enharmonique éventuelle est ajoutée en preuve (paire de
        graphies), sans remplacer les lectures des deux centres.
        """
        items = [
            f"{self.source_name}: {self.source_reading.label} ({self.source_reading.status})",
            f"{self.target_name}: {self.target_reading.label} ({self.target_reading.status})",
        ]
        if self.enharmonic is not None:
            for before, after in self.enharmonic.pair_names:
                items.append(
                    f"réécriture enharmonique exacte {before}→{after} "
                    f"({EPISTEMIC_STATUS})"
                )
        return tuple(items)

    def as_dict(self) -> dict[str, Any]:
        return {
            "chord": str(self.chord),
            "source": self.source_name,
            "target": self.target_name,
            "labels": list(self.labels),
            "kind": self.kind,
            "kind_label": pivot_kind_label(self.kind),
            "observed_in_source": self.observed_in_source,
            "observed_in_target": self.observed_in_target,
            "source_readings": [
                {"label": r.label, "status": r.status} for r in self.source_readings
            ],
            "target_readings": [
                {"label": r.label, "status": r.status} for r in self.target_readings
            ],
            "enharmonic": None if self.enharmonic is None else self.enharmonic.as_dict(),
            "evidence": list(self.evidence),
            "epistemic_status": self.epistemic_status,
        }


def _analyze_pivot_pair(
    chord: Chord | str,
    source: tuple[int, str],
    target: tuple[int, str],
) -> PivotReading:
    """Lecture double de ``chord`` entre deux centres — noyau pairwise inchangé."""
    item = _as_chord(chord)
    source_readings = read_chord_all(item, source[0], source[1])
    target_readings = read_chord_all(item, target[0], target[1])
    source_reading = source_readings[0]
    target_reading = target_readings[0]

    source_observed = any(_is_observed(r) for r in source_readings)
    target_observed = any(_is_observed(r) for r in target_readings)
    source_mismatch = any(_is_structural_mismatch(r) for r in source_readings)
    target_mismatch = any(_is_structural_mismatch(r) for r in target_readings)
    target_is_dominant = any(_is_dominant_of_center(r) for r in target_readings)

    if source_observed and target_observed:
        kind = COMMON_CHORD
    elif target_is_dominant and not source_observed:
        kind = APPLIED_DOMINANT
    elif (source_observed and target_mismatch and not target_observed) or (
        target_observed and source_mismatch and not source_observed
    ):
        kind = PARTIAL_PIVOT
    elif target_observed and not source_observed:
        kind = ABRUPT_ENTRY
    elif source_observed and not target_observed:
        kind = SOURCE_ONLY
    else:
        kind = INDETERMINATE

    enharmonic = _enharmonic_reading(item, source, target) if kind != COMMON_CHORD else None

    return PivotReading(
        chord=item,
        source_center=source,
        target_center=target,
        source_reading=source_reading,
        target_reading=target_reading,
        source_readings=source_readings,
        target_readings=target_readings,
        kind=kind,
        enharmonic=enharmonic,
    )


def analyze_pivot(
    chord: Chord | str,
    source: tuple[int, str],
    target: tuple[int, str],
    *extra_centers: tuple[int, str],
) -> PivotReading | MultiPivotReading:
    """Lecture double de ``chord`` entre le centre ``source`` et le centre ``target``.

    Typage déterministe et conservateur :

- ``common_chord`` : observé exactement dans les deux centres (imbrication) ;
- ``partial_pivot`` : observé d'un côté, degré structurel (1 ou 5) à qualité
  divergente de l'autre (tierce de Picardie, mélange de modes) ;
- ``applied_dominant`` : dominante du centre d'arrivée, sans observation côté
  départ (jonction chromatique, préparée ou non par une dominante appliquée) ;
- ``abrupt_entry`` : observé seulement dans le centre d'arrivée, sans observation
  côté départ (juxtaposition) ;
- ``source_only`` : observé seulement dans le centre de départ ;
- ``indeterminate`` : aucune lecture exploitable des deux côtés.

Sans lecture commune exacte, une lecture enharmonique exacte peut en outre être
attachée au résultat (``enharmonic``) : mêmes classes de hauteurs, graphie
différente, paire de graphies en preuve — visible à côté de la lecture dominante
appliquée éventuelle, sans fabriquer de pivot. Sans réécriture exacte,
``enharmonic`` reste ``None`` et le typage ci-dessus est inchangé.

    Sans ``extra_centers``, retour `PivotReading` exactement comme avant
    l'extension. Avec un ou plusieurs ``extra_centers`` (N > 2 centres), retour
    `MultiPivotReading` : lecture multiple face à N centres, centres observés et
    lectures correspondantes visibles, comparaisons pairwise préservées.
    """
    if not extra_centers:
        return _analyze_pivot_pair(chord, source, target)
    return analyze_pivot_multi(chord, (source, target) + extra_centers)


@dataclass(frozen=True, slots=True)
class MultiPivotReading:
    """Lecture multiple d'un même accord face à N centres (N ≥ 2).

    Type ajouté pour la lecture multiple : statut épistémique explicite
    (`EPISTEMIC_STATUS`), vocabulaire historique, non certifié.

    Les centres où l'accord est observé (`observed_in`) et les lectures
    correspondantes (`centers`, `labels`) restent visibles sans écraser les
    comparaisons pairwise (`pairwise`). Pour deux centres, le type est
    exactement celui de `analyze_pivot`. Au-delà, une concurrence non
    départageable entre plus de deux centres donne ``kind = indeterminate`` et
    ``arbitration = not_arbitrated`` — aucun verdict forcé.
    """

    chord: Chord
    centers: tuple[CenterReading, ...]
    pairwise: tuple[PivotReading, ...]
    kind: str
    arbitration: str | None = None

    #: Statut épistémique du type : vocabulaire historique, non certifié.
    epistemic_status: str = EPISTEMIC_STATUS

    @property
    def n_centers(self) -> int:
        return len(self.centers)

    @property
    def labels(self) -> tuple[str, ...]:
        """Lecture prioritaire dans chaque centre, dans l'ordre des centres."""
        return tuple(c.reading.label for c in self.centers)

    @property
    def observed_in(self) -> tuple[str, ...]:
        """Noms des centres où l'accord est observé exactement."""
        return tuple(c.center_name for c in self.centers if c.observed)

    @property
    def is_pivot(self) -> bool:
        return self.kind in (COMMON_CHORD, PARTIAL_PIVOT)

    @property
    def evidence(self) -> tuple[str, ...]:
        items = [
            f"{c.center_name}: {c.reading.label} ({c.reading.status})"
            for c in self.centers
        ]
        items.extend(
            f"pairwise {p.source_name}/{p.target_name}: {p.kind}" for p in self.pairwise
        )
        return tuple(items)

    def as_dict(self) -> dict[str, Any]:
        return {
            "chord": str(self.chord),
            "kind": self.kind,
            "kind_label": pivot_kind_label(self.kind),
            "labels": list(self.labels),
            "observed_in": list(self.observed_in),
            "centers": [c.as_dict() for c in self.centers],
            "pairwise": [p.as_dict() for p in self.pairwise],
            "arbitration": self.arbitration,
            "arbitration_label": (
                None if self.arbitration is None else arbitration_label(self.arbitration)
            ),
            "epistemic_status": self.epistemic_status,
            "evidence": list(self.evidence),
        }


def analyze_pivot_multi(
    chord: Chord | str,
    centers: tuple[tuple[int, str], ...] | list[tuple[int, str]],
) -> MultiPivotReading:
    """Lecture multiple de ``chord`` face à l'ensemble ``centers`` (N ≥ 2).

    Les comparaisons pairwise (`analyze_pivot`) restent attachées à la lecture
    multiple. Pour N = 2, le type est exactement celui de la lecture double.
    Pour N > 2, si les types pairwise concordent (les paires sans lecture
    exploitable ne concurrencent pas), le type est décidé (``arbitrated``) ;
    sinon la concurrence non départageable donne ``indeterminate`` et
    ``not_arbitrated``, candidats listés — la priorité de typage à deux centres
    n'est pas utilisée pour forcer un verdict entre plus de deux centres.
    """
    seq = tuple(centers)
    if len(seq) < 2:
        raise ValueError("la lecture multiple exige au moins deux centres")
    item = _as_chord(chord)
    center_readings: list[CenterReading] = []
    for center in seq:
        readings = read_chord_all(item, center[0], center[1])
        center_readings.append(
            CenterReading(center=center, reading=readings[0], readings=readings)
        )
    pair_items = tuple(
        _analyze_pivot_pair(item, seq[i], seq[j])
        for i, j in combinations(range(len(seq)), 2)
    )
    if len(seq) == 2:
        kind: str = pair_items[0].kind
        arbitration: str | None = None
    else:
        contenders = tuple(dict.fromkeys(p.kind for p in pair_items if p.kind != INDETERMINATE))
        if len(contenders) == 1:
            kind, arbitration = contenders[0], ARBITRATED
        elif not contenders:
            kind, arbitration = INDETERMINATE, None
        else:
            kind, arbitration = INDETERMINATE, NOT_ARBITRATED
    return MultiPivotReading(
        chord=item,
        centers=tuple(center_readings),
        pairwise=pair_items,
        kind=kind,
        arbitration=arbitration,
    )


# --------------------------------------------------------------------------- #
# Jonctions entre régions : imbrication, jonction chromatique, juxtaposition
# --------------------------------------------------------------------------- #

#: Les deux régions se chevauchent sur un accord commun (pivot observé des deux côtés).
IMBRICATION = "imbrication"
#: La frontière passe par un élément chromatique : dominante du centre d'arrivée.
CHROMATIC_JUNCTION = "chromatic_junction"
#: Les deux régions se touchent sans accord commun ni préparation.
JUXTAPOSITION = "juxtaposition"
#: Frontière sans lecture commune exacte, reliée par une réécriture enharmonique
#: exacte (mêmes classes de hauteurs, graphie différente) — type ajouté, statut
#: épistémique `EPISTEMIC_STATUS` (vocabulaire historique, non certifié).
ENHARMONIC_JUNCTION = "enharmonic_junction"
#: Frontière présente mais non classable avec les lectures disponibles.
UNDETERMINED_JUNCTION = "undetermined_junction"

#: Alignement des frontières de régions sur les frontières de forme déclarées.
NO_DATA = "no_data"
ALIGNED = "aligned"
PARTIAL = "partial"
UNMATCHED = "unmatched"

_JUNCTION_LABELS: dict[str, str] = {
    IMBRICATION: "imbrication (pivot commun)",
    CHROMATIC_JUNCTION: "jonction chromatique",
    JUXTAPOSITION: "juxtaposition",
    ENHARMONIC_JUNCTION: "jonction enharmonique (réécriture exacte, non certifiée)",
    UNDETERMINED_JUNCTION: "jonction indéterminée",
}

#: Priorité de typage dans la zone de jonction : l'emboîtement l'emporte sur la
#: chromatique, la chromatique sur le pivot partiel, l'entrée abrupte ensuite,
#: et la jonction enharmonique en dernier recours (uniquement si aucun type
#: existant ne s'applique mais qu'une réécriture enharmonique exacte relie les
#: lectures) — les types existants et leur priorité restent inchangés pour les
#: cas non enharmoniques.
_JUNCTION_PRIORITY: tuple[str, ...] = (
    COMMON_CHORD,
    APPLIED_DOMINANT,
    PARTIAL_PIVOT,
    ABRUPT_ENTRY,
)

_KIND_TO_JUNCTION: dict[str, str] = {
    COMMON_CHORD: IMBRICATION,
    PARTIAL_PIVOT: IMBRICATION,
    APPLIED_DOMINANT: CHROMATIC_JUNCTION,
    ABRUPT_ENTRY: JUXTAPOSITION,
}

#: Les trois types du pivotement du vocabulaire historique (contrat H35), dans
#: l'ordre de priorité de typage décroissant.
THREE_JUNCTION_TYPES: tuple[str, ...] = (
    IMBRICATION,
    CHROMATIC_JUNCTION,
    JUXTAPOSITION,
)

#: Types de pivot définis dans ce module (dérivés de `_KIND_LABELS` pour que
#: la table de statuts couvre tout type défini, sans omission possible).
_PIVOT_KINDS: tuple[str, ...] = tuple(_KIND_LABELS)

#: Types de jonction définis dans ce module (dérivés de `_JUNCTION_LABELS` :
#: imbrication, jonction chromatique, juxtaposition, jonction enharmonique,
#: jonction indéterminée — aucun type défini ne peut manquer à la table).
_JUNCTION_KINDS: tuple[str, ...] = tuple(_JUNCTION_LABELS)

#: Statut épistémique de chaque type de pivot défini : vocabulaire historique
#: des trois types du pivotement, certification historique non établie,
#: typage perceptif non évalué (`THREE_TYPE_EPISTEMIC_STATUS`).
PIVOT_TYPE_EPISTEMIC_STATUSES: dict[str, str] = {
    kind: THREE_TYPE_EPISTEMIC_STATUS for kind in _PIVOT_KINDS
}

#: Statut épistémique de chaque type de jonction défini, même base historique
#: non certifiée que les types de pivot.
JUNCTION_TYPE_EPISTEMIC_STATUSES: dict[str, str] = {
    kind: THREE_TYPE_EPISTEMIC_STATUS for kind in _JUNCTION_KINDS
}


def pivot_type_epistemic_status(kind: str) -> str:
    """Statut épistémique explicite d'un type de pivot défini dans le module.

    Tout type connu porte `THREE_TYPE_EPISTEMIC_STATUS` ; un type inconnu
    reçoit le même statut par défaut, sans affirmation de certification.
    """
    return PIVOT_TYPE_EPISTEMIC_STATUSES.get(kind, THREE_TYPE_EPISTEMIC_STATUS)


def junction_type_epistemic_status(kind: str) -> str:
    """Statut épistémique explicite d'un type de jonction défini dans le module."""
    return JUNCTION_TYPE_EPISTEMIC_STATUSES.get(kind, THREE_TYPE_EPISTEMIC_STATUS)


def junction_kind_label(kind: str) -> str:
    """Libellé français d'un type de jonction entre régions."""
    return _JUNCTION_LABELS.get(kind, kind)


@dataclass(frozen=True, slots=True)
class CenterFrameReading:
    """Candidat de lecture d'une trame de la zone pour un centre concerné.

    Type ajouté pour la lecture multiple : statut épistémique explicite
    (`EPISTEMIC_STATUS`), vocabulaire historique, non certifié.
    """

    frame: int
    center: tuple[int, str]
    readings: tuple[DegreeReading, ...]

    #: Statut épistémique du type : vocabulaire historique, non certifié.
    epistemic_status: str = EPISTEMIC_STATUS

    @property
    def center_name(self) -> str:
        return center_name(*self.center)

    @property
    def reading(self) -> DegreeReading:
        return self.readings[0]

    @property
    def labels(self) -> tuple[str, ...]:
        return tuple(r.label for r in self.readings)

    @property
    def observed(self) -> bool:
        return any(_is_observed(r) for r in self.readings)

    def as_dict(self) -> dict[str, Any]:
        return {
            "frame": self.frame,
            "center": self.center_name,
            "label": self.reading.label,
            "labels": list(self.labels),
            "status": self.reading.status,
            "observed": self.observed,
            "epistemic_status": self.epistemic_status,
        }


@dataclass(frozen=True, slots=True)
class Junction:
    """Jonction entre deux centres à une frontière de région.

    Le typage suit la zone ``[boundary - span, boundary]`` : la trame de la
    frontière et les ``span`` trames précédentes. Parmi les lectures doubles de
    cette zone, la priorité est pivot commun, dominante appliquée, pivot partiel,
    entrée abrupte ; les autres candidats restent listés dans ``candidates``.

    Avec ``extra_centers`` (zone confrontée à plus de deux centres ancrés), les
    candidats de chaque centre concerné restent listés dans
    ``center_candidates``. La priorité de typage reste inchangée pour deux
    centres ; une concurrence non départageable entre plus de deux centres
    reste ``undetermined_junction`` avec ``arbitration = not_arbitrated`` —
    aucun verdict forcé.

    La lecture enharmonique exacte du pivot retenu (le cas échéant) est exposée
    dans ``enharmonic``, à côté de la lecture dominante appliquée éventuelle ;
    le kind reste celui des types existants. ``enharmonic_junction`` n'est
    choisi que si aucun type existant ne s'applique dans la zone mais qu'une
    réécriture exacte relie les lectures.

    Le typage relève du vocabulaire historique du pivotement
    (`THREE_TYPE_EPISTEMIC_STATUS`) : certification historique non établie,
    typage perceptif non évalué — aucun niveau d'installation n'est produit.
    """

    boundary: int
    source_center: tuple[int, str] | None
    target_center: tuple[int, str] | None
    kind: str
    junction_frame: int | None
    pivot: PivotReading | None
    candidates: tuple[PivotReading, ...] = ()
    evidence: tuple[str, ...] = ()
    at_form_boundary: bool = False
    extra_centers: tuple[tuple[int, str], ...] = ()
    center_candidates: tuple[CenterFrameReading, ...] = ()
    arbitration: str | None = None
    enharmonic: EnharmonicReading | None = None

    #: Statut épistémique du typage : vocabulaire historique des trois types
    #: du pivotement, non certifié (voir `THREE_TYPE_EPISTEMIC_STATUS`).
    epistemic_status: str = THREE_TYPE_EPISTEMIC_STATUS

    @property
    def source_name(self) -> str | None:
        return None if self.source_center is None else center_name(*self.source_center)

    @property
    def target_name(self) -> str | None:
        return None if self.target_center is None else center_name(*self.target_center)

    @property
    def label(self) -> str:
        return junction_kind_label(self.kind)

    @property
    def concerned_centers(self) -> tuple[str, ...]:
        """Noms des centres ancrés confrontés à la zone (source, target, extras)."""
        names: list[str] = []
        for center in (self.source_center, self.target_center, *self.extra_centers):
            if center is not None:
                names.append(center_name(*center))
        return tuple(names)

    @property
    def candidates_by_center(self) -> tuple[tuple[str, tuple[CenterFrameReading, ...]], ...]:
        """Candidats de la zone groupés pour chaque centre concerné."""
        grouped: dict[str, list[CenterFrameReading]] = {}
        order: list[str] = []
        for item in self.center_candidates:
            if item.center_name not in grouped:
                grouped[item.center_name] = []
                order.append(item.center_name)
            grouped[item.center_name].append(item)
        return tuple((name, tuple(grouped[name])) for name in order)

    def as_dict(self) -> dict[str, Any]:
        return {
            "boundary": self.boundary,
            "source": self.source_name,
            "target": self.target_name,
            "kind": self.kind,
            "kind_label": self.label,
            "junction_frame": self.junction_frame,
            "pivot": None if self.pivot is None else self.pivot.as_dict(),
            "candidates": [c.as_dict() for c in self.candidates],
            "evidence": list(self.evidence),
            "at_form_boundary": self.at_form_boundary,
            "extra_centers": [center_name(*c) for c in self.extra_centers],
            "concerned_centers": list(self.concerned_centers),
            "center_candidates": [c.as_dict() for c in self.center_candidates],
            "arbitration": self.arbitration,
            "arbitration_label": (
                None if self.arbitration is None else arbitration_label(self.arbitration)
            ),
            "enharmonic": None if self.enharmonic is None else self.enharmonic.as_dict(),
            "epistemic_status": self.epistemic_status,
        }


def _zone_typing(
    sequence: list[Chord],
    boundary: int,
    start: int,
    source: tuple[int, str],
    target: tuple[int, str],
) -> tuple[str, int | None, PivotReading | None, tuple[PivotReading, ...]]:
    """Typage d'une zone de jonction pour une paire de centres (priorité inchangée).

    Priorité : pivot commun, dominante appliquée, pivot partiel, entrée abrupte,
    puis — en dernier recours seulement — jonction enharmonique si une lecture
    enharmonique exacte existe dans la zone sans qu'aucun type existant ne
    s'applique. Sans réécriture exacte ni lecture exploitable, la zone reste
    ``undetermined_junction``.
    """
    candidates: list[PivotReading] = []
    for index in range(boundary, start - 1, -1):
        candidates.append(_analyze_pivot_pair(sequence[index], source, target))
    by_kind: dict[str, list[tuple[int, PivotReading]]] = {}
    for offset, reading in enumerate(candidates):
        by_kind.setdefault(reading.kind, []).append((boundary - offset, reading))

    for kind in _JUNCTION_PRIORITY:
        bucket = by_kind.get(kind)
        if bucket:
            frame_index, pivot = bucket[0]
            return (_KIND_TO_JUNCTION[pivot.kind], frame_index, pivot, tuple(candidates))
    for offset, reading in enumerate(candidates):
        if reading.enharmonic is not None:
            return (ENHARMONIC_JUNCTION, boundary - offset, reading, tuple(candidates))
    return (UNDETERMINED_JUNCTION, None, None, tuple(candidates))


def analyze_junction(
    chords: list[Chord | str] | tuple[Chord | str, ...],
    boundary: int,
    source: tuple[int, str] | None,
    target: tuple[int, str] | None,
    span: int = 1,
    form_boundaries: tuple[int, ...] | list[int] = (),
    extra_centers: tuple[tuple[int, str], ...] = (),
) -> Junction:
    """Typage de la jonction à la frontière ``boundary`` entre ``source`` et ``target``.

    ``boundary`` est l'indice de la première trame du centre d'arrivée (convention
    des régions de `analyze_work`). La zone de jonction couvre ``[boundary - span,
    boundary]``. Sans centre ancré d'un côté, la jonction reste
    ``undetermined_junction`` : aucun typage n'est fabriqué.

    Priorité de typage (inchangée pour les cas non enharmoniques) : pivot commun,
    dominante appliquée, pivot partiel, entrée abrupte, puis jonction
    enharmonique en dernier recours — uniquement si une réécriture enharmonique
    exacte relie les lectures et qu'aucun type existant ne s'applique. La lecture
    enharmonique du pivot retenu est exposée dans ``enharmonic`` (paire de
    graphies en preuve, statut `EPISTEMIC_STATUS`), à côté de la lecture
    dominante appliquée éventuelle ; sans réécriture exacte, elle reste ``None``
    et la jonction peut rester ``undetermined_junction``.

    ``extra_centers`` confronte la zone à plus de deux centres ancrés : les
    candidats de chaque centre concerné sont listés (``center_candidates``) et
    les comparaisons pairwise restent visibles (``candidates``). La priorité de
    typage reste inchangée pour deux centres ; pour plus de deux centres, le
    typage n'est décidé (``arbitrated``) qu'avec concordance des paires ; une
    concurrence non départageable reste ``undetermined_junction`` avec
    ``arbitration = not_arbitrated`` — aucun verdict forcé.
    """
    sequence = [_as_chord(item) for item in chords]
    if not 0 <= boundary < len(sequence):
        raise ValueError(f"frontière hors séquence: {boundary}")
    if span < 0:
        raise ValueError("l'étendue ne peut pas être négative")
    at_form = boundary in tuple(form_boundaries)
    extra = tuple(extra_centers)
    if source is None or target is None:
        return Junction(
            boundary=boundary,
            source_center=source,
            target_center=target,
            kind=UNDETERMINED_JUNCTION,
            junction_frame=None,
            pivot=None,
            evidence=("centre non ancré d'un côté de la frontière",),
            at_form_boundary=at_form,
            extra_centers=extra,
        )

    start = max(0, boundary - span)
    if not extra:
        kind, frame_index, pivot, candidates = _zone_typing(
            sequence, boundary, start, source, target
        )
        evidence = (
            ("aucune lecture double dans la zone de jonction",)
            if pivot is None
            else pivot.evidence
        )
        return Junction(
            boundary=boundary,
            source_center=source,
            target_center=target,
            kind=kind,
            junction_frame=frame_index,
            pivot=pivot,
            candidates=candidates,
            evidence=evidence,
            at_form_boundary=at_form,
            enharmonic=None if pivot is None else pivot.enharmonic,
        )

    all_centers = (source, target) + extra
    center_candidates = tuple(
        CenterFrameReading(
            frame=index,
            center=center,
            readings=read_chord_all(sequence[index], center[0], center[1]),
        )
        for center in all_centers
        for index in range(boundary, start - 1, -1)
    )
    pair_candidates: list[PivotReading] = []
    pair_results: list[
        tuple[tuple[tuple[int, str], tuple[int, str]], str, int | None, PivotReading | None]
    ] = []
    for left, right in combinations(all_centers, 2):
        pair_kind, pair_frame, pair_pivot, pair_zone = _zone_typing(
            sequence, boundary, start, left, right
        )
        pair_candidates.extend(pair_zone)
        pair_results.append(((left, right), pair_kind, pair_frame, pair_pivot))

    contenders = tuple(
        dict.fromkeys(k for _, k, _, _ in pair_results if k != UNDETERMINED_JUNCTION)
    )
    if len(contenders) == 1:
        decided = contenders[0]
        frame_index: int | None = None
        pivot: PivotReading | None = None
        for pair, pair_kind, pair_frame, pair_pivot in pair_results:
            if pair_kind != decided:
                continue
            if pair == (source, target):
                frame_index, pivot = pair_frame, pair_pivot
                break
            if pivot is None:
                frame_index, pivot = pair_frame, pair_pivot
        return Junction(
            boundary=boundary,
            source_center=source,
            target_center=target,
            kind=decided,
            junction_frame=frame_index,
            pivot=pivot,
            candidates=tuple(pair_candidates),
            evidence=(pivot.evidence if pivot is not None else ())
            + (f"centres concernés : {', '.join(center_name(*c) for c in all_centers)}",),
            at_form_boundary=at_form,
            extra_centers=extra,
            center_candidates=center_candidates,
            arbitration=ARBITRATED,
            enharmonic=None if pivot is None else pivot.enharmonic,
        )

    if contenders:
        evidence = tuple(
            f"{center_name(*pair[0])}/{center_name(*pair[1])}: "
            f"{junction_kind_label(pair_kind)}"
            for pair, pair_kind, _, _ in pair_results
        ) + ("concurrence non départagée entre plus de deux centres",)
        return Junction(
            boundary=boundary,
            source_center=source,
            target_center=target,
            kind=UNDETERMINED_JUNCTION,
            junction_frame=None,
            pivot=None,
            candidates=tuple(pair_candidates),
            evidence=evidence,
            at_form_boundary=at_form,
            extra_centers=extra,
            center_candidates=center_candidates,
            arbitration=NOT_ARBITRATED,
        )

    return Junction(
        boundary=boundary,
        source_center=source,
        target_center=target,
        kind=UNDETERMINED_JUNCTION,
        junction_frame=None,
        pivot=None,
        candidates=tuple(pair_candidates),
        evidence=("aucune lecture double dans la zone de jonction",),
        at_form_boundary=at_form,
        extra_centers=extra,
        center_candidates=center_candidates,
    )


# --------------------------------------------------------------------------- #
# Frontières de régions confrontées à la forme déclarée
# --------------------------------------------------------------------------- #


@dataclass(frozen=True, slots=True)
class FormAlignment:
    """Confrontation des frontières de régions aux frontières de forme déclarées.

    Sans frontière de forme déclarée, l'état reste ``no_data`` : aucune forme
    n'est inventée. Les changements de région sans appui de forme et les
    frontières de forme sans changement de région restent listés.
    """

    region_boundaries: tuple[int, ...]
    form_boundaries: tuple[int, ...]
    matched: tuple[int, ...]
    unbacked: tuple[int, ...]
    unmatched_form: tuple[int, ...]
    status: str

    def as_dict(self) -> dict[str, Any]:
        return {
            "status": self.status,
            "region_boundaries": list(self.region_boundaries),
            "form_boundaries": list(self.form_boundaries),
            "matched": list(self.matched),
            "unbacked": list(self.unbacked),
            "unmatched_form": list(self.unmatched_form),
        }


def align_form_boundaries(
    region_boundaries: tuple[int, ...] | list[int],
    form_boundaries: tuple[int, ...] | list[int],
) -> FormAlignment:
    """Alignement exact des frontières de régions sur les frontières de forme."""
    regions = tuple(sorted({int(i) for i in region_boundaries}))
    forms = tuple(sorted({int(i) for i in form_boundaries}))
    if not forms:
        return FormAlignment(
            region_boundaries=regions,
            form_boundaries=(),
            matched=(),
            unbacked=(),
            unmatched_form=(),
            status=NO_DATA,
        )
    matched = tuple(i for i in regions if i in forms)
    unbacked = tuple(i for i in regions if i not in forms)
    unmatched_form = tuple(i for i in forms if i not in regions)
    if matched and not unbacked and not unmatched_form:
        status = ALIGNED
    elif matched:
        status = PARTIAL
    else:
        status = UNMATCHED
    return FormAlignment(
        region_boundaries=regions,
        form_boundaries=forms,
        matched=matched,
        unbacked=unbacked,
        unmatched_form=unmatched_form,
        status=status,
    )


# --------------------------------------------------------------------------- #
# Confirmations multi-échelles d'un centre
# --------------------------------------------------------------------------- #

#: Un appui observé sur une trame.
SCALE_FRAME = "frame"
#: Des appuis répétés dans une fenêtre glissante (« appuis répétés » de H06).
SCALE_WINDOW = "window"
#: Une cadence réellement observée pour le centre dans la fenêtre étudiée.
SCALE_CADENCE = "cadence"
#: La région étudiée est ancrée à ce centre.
SCALE_REGION = "region"
#: Le centre domine la hiérarchie globale de l'œuvre.
SCALE_WORK = "work"

#: Ordre stable des échelles de confirmation.
SCALES: tuple[str, ...] = (
    SCALE_FRAME,
    SCALE_WINDOW,
    SCALE_CADENCE,
    SCALE_REGION,
    SCALE_WORK,
)

#: Confirmation présente à cette échelle.
CONFIRMED = "confirmed"
#: Élément partiel : visible mais insuffisant pour confirmer.
# PARTIAL est déjà défini pour l'alignement de forme (valeur "partial").
#: Aucun élément de confirmation à cette échelle.
ABSENT = "absent"
#: Échelle non évaluable (région ou hiérarchie non fournie, région indécise).
INCONCLUSIVE = "inconclusive"

#: Confirmation portée par au moins deux échelles distinctes.
MULTI_SCALE = "multi_scale"
#: Confirmation portée par une seule échelle.
SINGLE_SCALE = "single_scale"

_SCALE_LABELS: dict[str, str] = {
    SCALE_FRAME: "trame",
    SCALE_WINDOW: "fenêtre",
    SCALE_CADENCE: "cadence",
    SCALE_REGION: "région",
    SCALE_WORK: "œuvre",
}


def _slice_readings(
    sequence: list[Chord], center: tuple[int, str], start: int, end: int
) -> list[DegreeReading]:
    return [read_chord_all(chord, center[0], center[1])[0] for chord in sequence[start:end]]


def _frame_confirmation(
    center: tuple[int, str], readings: list[DegreeReading], start: int
) -> Confirmation:
    if not readings:
        return Confirmation(SCALE_FRAME, center, NO_DATA, 0, ("fenêtre vide",))
    observed = [(index, r) for index, r in enumerate(readings) if _is_observed(r)]
    if not observed:
        return Confirmation(
            SCALE_FRAME, center, ABSENT, 0, ("aucun appui observé sur les trames",)
        )
    labels: list[str] = []
    for _, reading in observed:
        if reading.label not in labels and len(labels) < 6:
            labels.append(reading.label)
    evidence = (
        f"{len(observed)} appui(s) observé(s) depuis la trame {start}",
        "lectures : " + ", ".join(labels),
    )
    return Confirmation(SCALE_FRAME, center, CONFIRMED, len(observed), evidence)


def _window_confirmation(
    center: tuple[int, str],
    readings: list[DegreeReading],
    start: int,
    window: int,
    min_supports: int,
) -> Confirmation:
    if not readings:
        return Confirmation(SCALE_WINDOW, center, NO_DATA, 0, ("fenêtre vide",))
    length = len(readings)
    span = min(window, length)
    repeated: list[tuple[int, int]] = []
    total_observed = sum(1 for r in readings if _is_observed(r))
    for offset in range(length - span + 1):
        count = sum(1 for r in readings[offset : offset + span] if _is_observed(r))
        if count >= min_supports:
            repeated.append((start + offset, count))
    if repeated:
        shown = ", ".join(f"trame {i} ({c} appuis)" for i, c in repeated[:4])
        return Confirmation(
            SCALE_WINDOW,
            center,
            CONFIRMED,
            len(repeated),
            (f"{len(repeated)} fenêtre(s) à appuis répétés : {shown}",),
        )
    if total_observed > 0:
        return Confirmation(
            SCALE_WINDOW,
            center,
            PARTIAL,
            0,
            (f"{total_observed} appui(s) sans répétition dans une fenêtre de {span} trame(s)",),
        )
    return Confirmation(
        SCALE_WINDOW, center, ABSENT, 0, ("aucun appui observé sur les fenêtres",)
    )


def _cadence_confirmation(
    center: tuple[int, str], readings: list[DegreeReading]
) -> Confirmation:
    if not readings:
        return Confirmation(SCALE_CADENCE, center, NO_DATA, 0, ("fenêtre vide",))
    credits = cadence_credits(readings)
    if not credits:
        return Confirmation(
            SCALE_CADENCE, center, ABSENT, 0, ("aucune cadence observée pour le centre",)
        )
    closing = (len(readings) - 1) in credits
    items = [f"cadence à la position {index}" for index in sorted(credits)]
    if closing:
        items.append("clôture en fin de fenêtre")
    return Confirmation(SCALE_CADENCE, center, CONFIRMED, len(credits), tuple(items))


def _region_confirmation(center: tuple[int, str], region: Region | None) -> Confirmation:
    if region is None:
        return Confirmation(
            SCALE_REGION, center, NO_DATA, 0, ("région non fournie",)
        )
    scope = f"région [{region.start}, {region.end})"
    if region.center == center:
        if region.status == "supported":
            return Confirmation(
                SCALE_REGION, center, CONFIRMED, 1, (f"{scope} ancrée à ce centre",)
            )
        return Confirmation(
            SCALE_REGION,
            center,
            INCONCLUSIVE,
            1,
            (f"{scope} converge vers ce centre sans être ancrée ({region.status})",),
        )
    if center in region.concurrent:
        return Confirmation(
            SCALE_REGION,
            center,
            PARTIAL,
            1,
            (f"{scope} : centre concurrent, non dominant",),
        )
    return Confirmation(
        SCALE_REGION, center, ABSENT, 0, (f"{scope} ancrée à un autre centre",)
    )


def _work_confirmation(
    center: tuple[int, str], hierarchy: tuple[CenterScore, ...] | list[CenterScore] | None
) -> Confirmation:
    if not hierarchy:
        return Confirmation(
            SCALE_WORK, center, NO_DATA, 0, ("hiérarchie globale non fournie",)
        )
    ordered = tuple(hierarchy)
    position = next(
        (index for index, score in enumerate(ordered) if score.key == center), None
    )
    if position is None:
        return Confirmation(
            SCALE_WORK, center, ABSENT, 0, ("centre absent de la hiérarchie globale",)
        )
    score = ordered[position]
    if score.observed == 0:
        return Confirmation(
            SCALE_WORK, center, ABSENT, 0, ("centre présent sans appui observé",)
        )
    tied = len(ordered) > 1 and ordered[0].rank() == ordered[1].rank()
    if position == 0 and not tied:
        return Confirmation(
            SCALE_WORK,
            center,
            CONFIRMED,
            score.score,
            (f"centre en tête de la hiérarchie globale (score {score.score})",),
        )
    if position < 3:
        return Confirmation(
            SCALE_WORK,
            center,
            PARTIAL,
            score.score,
            (f"centre concurrent en position {position + 1} (score {score.score})",),
        )
    return Confirmation(
        SCALE_WORK,
        center,
        ABSENT,
        score.score,
        (f"centre en position {position + 1} de la hiérarchie globale",),
    )


@dataclass(frozen=True, slots=True)
class Confirmation:
    """Constat de confirmation d'un centre à une échelle donnée."""

    scale: str
    center: tuple[int, str]
    status: str
    count: int
    evidence: tuple[str, ...] = ()

    @property
    def center_name(self) -> str:
        return center_name(*self.center)

    @property
    def scale_label(self) -> str:
        return _SCALE_LABELS.get(self.scale, self.scale)

    def as_dict(self) -> dict[str, Any]:
        return {
            "scale": self.scale,
            "scale_label": self.scale_label,
            "center": self.center_name,
            "status": self.status,
            "count": self.count,
            "evidence": list(self.evidence),
        }


@dataclass(frozen=True, slots=True)
class CenterConfirmation:
    """Confirmations d'un centre sur les cinq échelles (trame → œuvre)."""

    center: tuple[int, str]
    start: int
    end: int
    window: int
    min_supports: int
    confirmations: tuple[Confirmation, ...]
    status: str

    @property
    def center_name(self) -> str:
        return center_name(*self.center)

    def confirmation(self, scale: str) -> Confirmation | None:
        for item in self.confirmations:
            if item.scale == scale:
                return item
        return None

    @property
    def confirmed_scales(self) -> tuple[str, ...]:
        return tuple(c.scale for c in self.confirmations if c.status == CONFIRMED)

    @property
    def missing_scales(self) -> tuple[str, ...]:
        return tuple(c.scale for c in self.confirmations if c.status != CONFIRMED)

    @property
    def multi_scale(self) -> bool:
        return self.status == MULTI_SCALE

    def as_dict(self) -> dict[str, Any]:
        return {
            "center": self.center_name,
            "start": self.start,
            "end": self.end,
            "window": self.window,
            "min_supports": self.min_supports,
            "status": self.status,
            "confirmed_scales": list(self.confirmed_scales),
            "missing_scales": list(self.missing_scales),
            "confirmations": [c.as_dict() for c in self.confirmations],
        }


def confirm_center(
    chords: list[Chord | str] | tuple[Chord | str, ...],
    center: tuple[int, str],
    start: int = 0,
    end: int | None = None,
    *,
    window: int = 3,
    min_supports: int = 2,
    region: Region | None = None,
    hierarchy: tuple[CenterScore, ...] | list[CenterScore] | None = None,
) -> CenterConfirmation:
    """Confirmations multi-échelles de ``center`` sur ``chords[start:end]``.

    Cinq échelles, jamais inventées : trame (appuis observés), fenêtre (appuis
    répétés sur ``window`` trames), cadence (cadences réellement observées),
    région (ancrage de la région fournie) et œuvre (place dans la hiérarchie
    globale fournie). L'agrégat est ``multi_scale`` dès deux échelles confirmées,
    ``single_scale`` pour une seule, ``absent`` sinon ; une fenêtre vide reste
    ``no_data``.
    """
    sequence = [_as_chord(item) for item in chords]
    if window < 1:
        raise ValueError("la fenêtre doit être au moins égale à 1")
    if min_supports < 1:
        raise ValueError("le nombre minimal d'appuis doit être au moins 1")
    stop = len(sequence) if end is None else end
    if not 0 <= start <= stop <= len(sequence):
        raise ValueError(f"fenêtre hors séquence: [{start}, {stop})")

    readings = _slice_readings(sequence, center, start, stop)
    items = (
        _frame_confirmation(center, readings, start),
        _window_confirmation(center, readings, start, window, min_supports),
        _cadence_confirmation(center, readings),
        _region_confirmation(center, region),
        _work_confirmation(center, hierarchy),
    )
    if stop <= start:
        status = NO_DATA
    else:
        confirmed = sum(1 for item in items if item.status == CONFIRMED)
        if confirmed >= 2:
            status = MULTI_SCALE
        elif confirmed == 1:
            status = SINGLE_SCALE
        else:
            status = ABSENT
    return CenterConfirmation(
        center=center,
        start=start,
        end=stop,
        window=window,
        min_supports=min_supports,
        confirmations=items,
        status=status,
    )


# --------------------------------------------------------------------------- #
# Rapport intègrè de modulation
# --------------------------------------------------------------------------- #

#: Toutes les jonctions entre centres ancrés ont un typage observé.
MODULATIONS_TYPED = "modulations_typed"
#: Certaines jonctions sont typées, d'autres restent indéterminées.
PARTIALLY_TYPED = "partially_typed"
#: Des jonctions existent mais aucune n'est typable.
UNTYPED = "untyped"
#: Moins de deux centres ancrés : aucune modulation à typer.
SINGLE_REGION = "single_region"

#: Progression d'exemple H06 : double lecture Am7 (vi7/ii7) visible dans les
#: comparaisons de la première jonction, appuis répétés en sol et en ré♭,
#: jonction chromatique vers la bémol via la dominante de ré♭.
EXAMPLE_PROGRESSION: tuple[str, ...] = (
    "C", "F", "G7", "C",
    "Am7",
    "D7", "G", "D7", "G", "Em", "D7", "G",
    "Db", "Ab7", "Db",
    "Gb", "Eb7", "Ab", "Eb7", "Ab",
)


@dataclass(frozen=True, slots=True)
class ModulationReport:
    """Analyse de modulation d'une œuvre : régions, jonctions, confirmations.

    Les régions viennent de `analyze_work` ; les jonctions sont typées entre
    centres ancrés consécutifs (imbrication, jonction chromatique, juxtaposition)
    ; chaque région ancrée reçoit ses confirmations multi-échelles ; les
    frontières de régions sont confrontées à la forme déclarée.
    """

    work: WorkAnalysis
    junctions: tuple[Junction, ...]
    confirmations: tuple[CenterConfirmation, ...]
    form_alignment: FormAlignment
    status: str

    @property
    def typed_junctions(self) -> tuple[Junction, ...]:
        return tuple(j for j in self.junctions if j.kind != UNDETERMINED_JUNCTION)

    @property
    def undetermined_junctions(self) -> tuple[Junction, ...]:
        return tuple(j for j in self.junctions if j.kind == UNDETERMINED_JUNCTION)

    @property
    def comparisons(self) -> tuple[PivotReading, ...]:
        """Lectures doubles accumulées sur toutes les zones de jonction."""
        items: list[PivotReading] = []
        for junction in self.junctions:
            items.extend(junction.candidates)
        return tuple(items)

    @property
    def multi_scale_centers(self) -> tuple[str, ...]:
        return tuple(c.center_name for c in self.confirmations if c.multi_scale)

    def as_dict(self) -> dict[str, Any]:
        return {
            "status": self.status,
            "work_status": self.work.status,
            "epistemic_status": THREE_TYPE_EPISTEMIC_STATUS,
            "junctions": [j.as_dict() for j in self.junctions],
            "confirmations": [c.as_dict() for c in self.confirmations],
            "form_alignment": self.form_alignment.as_dict(),
            "multi_scale_centers": list(self.multi_scale_centers),
        }

    def lines(self) -> tuple[str, ...]:
        """Rendu textuel déterministe (sans I/O)."""
        head = (
            f"modulation — {self.status} — {len(self.work.regions)} régions, "
            f"{len(self.typed_junctions)} jonction(s) typée(s)"
        )
        out: list[str] = [head]
        out.append(f"statut épistémique — {THREE_TYPE_EPISTEMIC_STATUS}")
        for region in self.work.regions:
            out.append(f"[{region.start}, {region.end}) {region.label} ({region.status})")
        for junction in self.junctions:
            pivot = "—" if junction.pivot is None else " ".join(junction.pivot.labels)
            form = " @forme" if junction.at_form_boundary else ""
            out.append(
                f"@{junction.boundary}  {junction.source_name or '—'} → "
                f"{junction.target_name or '—'}  {junction.kind}  [{pivot}]{form}"
            )
        for confirmation in self.confirmations:
            scales = ",".join(confirmation.confirmed_scales) or "—"
            out.append(
                f"confirmation {confirmation.center_name} "
                f"[{confirmation.start}, {confirmation.end})  "
                f"{confirmation.status}  échelles : {scales}"
            )
        align = self.form_alignment
        out.append(
            f"forme : {align.status} — accordées {list(align.matched)} "
            f"sans appui {list(align.unbacked)} sans région {list(align.unmatched_form)}"
        )
        return tuple(out)

    def summary(self) -> str:
        """Phrase courte de clôture du rapport."""
        if self.status == NO_DATA:
            return "aucune donnée"
        lead = ", ".join(self.multi_scale_centers) or "aucun centre multi-échelle"
        return (
            f"{self.status} — {len(self.typed_junctions)} jonction(s) typée(s), "
            f"{len(self.comparisons)} comparaison(s) de centres, "
            f"confirmations multi-échelles : {lead}"
        )


def analyze_modulation(
    chords: list[Chord | str] | tuple[Chord | str, ...],
    *,
    window: int = 4,
    span: int = 1,
    support_window: int = 3,
    min_supports: int = 2,
    form_boundaries: tuple[int, ...] | list[int] = (),
    centers: tuple[tuple[int, str], ...] | None = None,
) -> ModulationReport:
    """Analyse de modulation complète d'une séquence d'accords.

    ``window`` agrège les trames pour les régions (`analyze_work`), ``span``
    délimite la zone de jonction, ``support_window``/``min_supports`` pilotent les
    appuis répétés des confirmations. Les frontières de forme déclarées sont
    optionnelles : sans elles, l'alignement reste ``no_data``.
    """
    sequence = [_as_chord(item) for item in chords]
    if not sequence:
        empty = analyze_work(sequence, window=window)
        return ModulationReport(
            work=empty,
            junctions=(),
            confirmations=(),
            form_alignment=align_form_boundaries((), form_boundaries),
            status=NO_DATA,
        )

    work = analyze_work(sequence, centers=centers, window=window)
    anchored = tuple(r for r in work.regions if r.center is not None)
    junctions: list[Junction] = []
    for previous, following in pairwise(anchored):
        junctions.append(
            analyze_junction(
                sequence,
                following.start,
                previous.center,
                following.center,
                span=span,
                form_boundaries=form_boundaries,
            )
        )
    confirmations = tuple(
        confirm_center(
            sequence,
            region.center,
            region.start,
            region.end,
            window=support_window,
            min_supports=min_supports,
            region=region,
            hierarchy=work.hierarchy,
        )
        for region in anchored
        if region.center is not None
    )
    region_boundaries = tuple(region.start for region in work.regions[1:])
    alignment = align_form_boundaries(region_boundaries, form_boundaries)

    typed = sum(1 for j in junctions if j.kind != UNDETERMINED_JUNCTION)
    if len(anchored) < 2:
        status = SINGLE_REGION
    elif typed == len(junctions):
        status = MODULATIONS_TYPED
    elif typed:
        status = PARTIALLY_TYPED
    else:
        status = UNTYPED

    return ModulationReport(
        work=work,
        junctions=tuple(junctions),
        confirmations=confirmations,
        form_alignment=alignment,
        status=status,
    )


def junction_type_contract(report: ModulationReport) -> dict[str, Any]:
    """Contrat structuré du classement des trois types, pour H35.

    Export stable et consommable sans recopie de la logique de modulation :
    statut épistémique du typage (vocabulaire historique des trois types du
    pivotement, certification historique non établie, typage perceptif non
    évalué), classement des trois types avec leurs types de pivot sources et
    les frontières où ils sont observés, tables de statut par type de pivot
    et de jonction, frontières des régions, alignement de forme déclaré et
    constats de jonction (lectures doubles, candidats, preuves).

    Aucun niveau d'installation Beaudet, aucune certification perceptive et
    aucune conclusion historique ne sont produits : seuls les constats
    d'observation et leurs statuts explicites sont exportés. H35 construira
    ses niveaux d'installation par-dessus ce contrat.
    """
    three_types: list[dict[str, Any]] = []
    for kind in THREE_JUNCTION_TYPES:
        three_types.append(
            {
                "kind": kind,
                "label": junction_kind_label(kind),
                "epistemic_status": JUNCTION_TYPE_EPISTEMIC_STATUSES[kind],
                "pivot_kinds": [
                    pivot_kind
                    for pivot_kind, junction_kind in _KIND_TO_JUNCTION.items()
                    if junction_kind == kind
                ],
                "boundaries": [
                    junction.boundary
                    for junction in report.junctions
                    if junction.kind == kind
                ],
            }
        )
    return {
        "contract": "three_type_junction_contract",
        "version": 1,
        "report_status": report.status,
        "epistemic_status": THREE_TYPE_EPISTEMIC_STATUS,
        "historical_certification": HISTORICAL_CERTIFICATION,
        "perceptual_typing": PERCEPTUAL_TYPING,
        "three_types": three_types,
        "pivot_type_statuses": dict(PIVOT_TYPE_EPISTEMIC_STATUSES),
        "junction_type_statuses": dict(JUNCTION_TYPE_EPISTEMIC_STATUSES),
        "region_boundaries": list(report.form_alignment.region_boundaries),
        "regions": [region.as_dict() for region in report.work.regions],
        "form_alignment": report.form_alignment.as_dict(),
        "junctions": [junction.as_dict() for junction in report.junctions],
    }


def example_report() -> ModulationReport:
    """Parcours d'exemple H06 sur `EXAMPLE_PROGRESSION` (sans I/O)."""
    return analyze_modulation(
        EXAMPLE_PROGRESSION,
        window=4,
        span=4,
        form_boundaries=(3, 8, 14, 21),
    )



# --------------------------------------------------------------------------- #
# Niveaux d'installation par région (H35, par-dessus le contrat v1)
# --------------------------------------------------------------------------- #
#
# Vocabulaire Beaudet (figure 7 de la page « installation » du modèle,
# lue le 20 décembre 2026) :
#
# - ``MAIN_ZONE`` — zone principale : « toujours fermement installée (même
#   si très brèvement et du seul fait de la place qu'elle occupe) » ;
# - ``SECONDARY_REAL_ZONE`` — zone secondaire réelle : « fermement installée » ;
# - ``TRANSIT_ZONE`` — zone secondaire de transit : « zone relais permettant
#   seulement de passer d'une autre [zone] à une autre » ;
# - ``AFFILIATED_ZONE`` — zone secondaire affiliée : perçue comme se
#   rapportant (en tant que degré constitutif) à la zone principale ou à
#   une zone secondaire importante, compte tenu du lieu formel où elle se
#   présente.
#
# La source subordonne les degrés aux éléments structurels — cadre formel,
# relations des parties entre elles et au tout (proportions dans le temps
# et dans l'espace), nature de l'événement, intensité, attaque et surtout
# durée — et non à un nombre mécanique de cadences.  Le niveau produit
# ici est donc une **lecture motivée par la continuation observée** d'une
# comparaison entre deux centres ancrés : retour au centre de référence,
# étendue de support en ticks, concordance formelle déclarée
# (`align_form_boundaries`) et jonctions typées (`junction_type_contract`
# v1, inchangé) ; les cinq échelles de `confirm_center` (trame, fenêtre,
# cadence, région, œuvre) entrent comme preuves, jamais comme seuil
# numérique suffisant seul — en particulier l'échelle cadence du noyau
# symbolique ne crédite une cadence qu'après un degré 1 déjà observé,
# ce qui la rend structurellement absente des séquences sourcées courtes.
#
# Entrée principale : `installation_levels_from_comparisons`, qui lit les
# comparaisons de centres déjà produites par le moteur historique
# (`tonal_region_paths` : arrivées ancrées, ticks, étendue de support,
# continuation, lectures doubles, jonctions chromatiques étroites, gaps)
# enrichies, côté noyau symbolique, des confirmations multi-échelles et
# des jonctions typées du contrat v1.  Aucune région ni frontière n'est
# inventée : une comparaison sans centre de référence ancré (CM-227 : une
# seule arrivée, aucune région initiale), une arrivée unique non résolue
# au-delà d'une rupture (OLART-234 : continuité non établie, aucun niveau
# déduit du silence) ou toute preuve structurante manquante laissent le
# statut explicite ``not_established`` (« non_établi ») et ne produisent
# **aucun** `InstallationLevel`.  Le statut
# ``installation_degree_and_modulation`` cesse donc d'être uniformément
# ``not_established`` uniquement aux comparaisons où ces preuves existent.
#
# Pont symbolique : `installation_levels` applique la même lecture à un
# `ModulationReport` du noyau seul.  Faute de régions ancrées distinctes
# dans le rapport (cas CM-212 A/B, où `analyze_work` fusionne les deux
# centres voisins), elle s'abstient — niveau ``not_established`` —
# plutôt que d'inventer une zone principale à partir du seul gagnant de
# hiérarchie.  Les niveaux distincts CM-212 A/B sont établis sur les
# comparaisons MIDI réelles et les constats sourcés de `confrontation`.

#: Zone principale, toujours fermement installée (Beaudet, figure 7).
MAIN_ZONE = "main_zone"
#: Zone secondaire réelle, fermement installée (Beaudet, figure 7).
SECONDARY_REAL_ZONE = "secondary_real_zone"
#: Zone secondaire de transit, relais entre deux zones (Beaudet, figure 7).
TRANSIT_ZONE = "transit_zone"
#: Zone secondaire affiliée, rapportée comme degré constitutif à la zone
#: principale ou à une zone secondaire importante (Beaudet, figure 7).
AFFILIATED_ZONE = "affiliated_zone"

#: Les quatre niveaux d'installation du vocabulaire Beaudet, dans l'ordre
#: de la figure 7 (principale, puis secondaire réelle / transit / affiliée).
INSTALLATION_LEVELS: tuple[str, ...] = (
    MAIN_ZONE,
    SECONDARY_REAL_ZONE,
    TRANSIT_ZONE,
    AFFILIATED_ZONE,
)

#: Statut porté quand aucun niveau ne peut être établi faute de preuve :
#: « non_établi » (valeur explicite, jamais un niveau inventé).
INSTALLATION_LEVEL_NOT_ESTABLISHED = "not_established"

#: Statut épistémique des niveaux d'installation H35 : vocabulaire Beaudet
#: appliqué aux observations du noyau, sans certification historique du
#: modèle complet ni typage perceptif.  Le contrat v1
#: (`junction_type_contract`) garde son propre statut
#: `THREE_TYPE_EPISTEMIC_STATUS`, inchangé.
INSTALLATION_EPISTEMIC_STATUS = (
    "niveaux d'installation Beaudet (zone principale, secondaire réelle, "
    "transit, affiliée) lus sur les observations du noyau ; "
    "certification historique du modèle complet : non établie ; "
    "typage perceptif : non évalué"
)

_INSTALLATION_LEVEL_LABELS: dict[str, str] = {
    MAIN_ZONE: "zone principale (fermement installée)",
    SECONDARY_REAL_ZONE: "zone secondaire réelle (fermement installée)",
    TRANSIT_ZONE: "zone secondaire de transit (relais)",
    AFFILIATED_ZONE: "zone secondaire affiliée (degré constitutif rapporté)",
}


def installation_level_label(level: str) -> str:
    """Libellé français d'un niveau d'installation Beaudet."""
    return _INSTALLATION_LEVEL_LABELS.get(level, level)


@dataclass(frozen=True, slots=True)
class InstallationComparison:
    """Comparaison de centres ancrés, entrée de la couche d'installation.

    Forme minimale consommée par `installation_levels_from_comparisons` :
    les champs sont ceux déjà publiés par le moteur historique
    (`tonal_region_paths`), lus sans les modifier — centre de référence et
    centre de destination (pc/mode), ticks des arrivées de référence et de
    destination, étendue de support de destination en ticks, lecture de
    continuation observée, et statut du bloc (``new_block`` / rupture).
    """

    reference_center: tuple[int, str]
    destination_center: tuple[int, str]
    continuation: str
    reference_arrival_tick: int | None = None
    destination_arrival_ticks: tuple[int, ...] = ()
    support_span_ticks: tuple[int, int] | None = None
    reference_arrival_frame: int | None = None
    destination_anchor_frame: int | None = None
    new_block: bool = False
    dual_role_frames: tuple[int, ...] = ()
    chromatic_junction_count: int = 0
    gap_frames: tuple[int, ...] = ()
    source: str = ""


@dataclass(frozen=True, slots=True)
class InstallationLevel:
    """Niveau d'installation Beaudet d'une destination ancrée, avec preuves.

    Produit uniquement là où les preuves existent ; sinon la comparaison
    reste en ``not_established`` explicite dans le rapport de la couche.
    Chaque niveau cite ses preuves : arrivées (ticks de référence et de
    destination), étendue de support en ticks, alignement de forme
    déclaré, jonctions typées aux frontières, confirmations multi-échelles
    du noyau, et la continuation observée qui motive la lecture — jamais
    un comptage de cadences seul.
    """

    center: tuple[int, str]
    level: str
    reference_center: tuple[int, str] | None = None
    reference_arrival_tick: int | None = None
    arrival_ticks: tuple[int, ...] = ()
    support_span_ticks: tuple[int, int] | None = None
    continuation: str = ""
    form_alignment: dict[str, Any] | None = None
    junctions: tuple[dict[str, Any], ...] = ()
    confirmations: tuple[dict[str, Any], ...] = ()
    evidence: tuple[str, ...] = ()
    missing: tuple[str, ...] = ()
    region_start: int | None = None
    region_end: int | None = None

    epistemic_status: str = INSTALLATION_EPISTEMIC_STATUS

    @property
    def center_name(self) -> str:
        return center_name(*self.center)

    @property
    def level_label(self) -> str:
        return installation_level_label(self.level)

    def as_dict(self) -> dict[str, Any]:
        return {
            "center": self.center_name,
            "level": self.level,
            "level_label": self.level_label,
            "reference_center": (
                None
                if self.reference_center is None
                else center_name(*self.reference_center)
            ),
            "reference_arrival_tick": self.reference_arrival_tick,
            "arrival_ticks": list(self.arrival_ticks),
            "support_span_ticks": (
                list(self.support_span_ticks)
                if self.support_span_ticks is not None
                else None
            ),
            "continuation": self.continuation,
            "form_alignment": self.form_alignment,
            "junctions": [dict(j) for j in self.junctions],
            "confirmations": [dict(c) for c in self.confirmations],
            "evidence": list(self.evidence),
            "missing": list(self.missing),
            "installation_degree_and_modulation": self.level,
            "epistemic_status": self.epistemic_status,
        }


def _comparison_level(comp: InstallationComparison) -> tuple[str | None, str, tuple[str, ...]]:
    """Niveau motivé par la continuation observée, ou ``(None, motif, manques)``.

    Aucun seuil numérique seul : la lecture combine continuation,
    étendue de support observée en ticks, présence d'arrivées ancrées des
    deux côtés et statut de bloc.  Rupture (``new_block``) ou arrivée
    unique non résolue laissent le niveau ``not_established``.
    """
    if comp.reference_arrival_tick is None and not comp.destination_arrival_ticks:
        return None, "aucune arrivée ancrée d'un côté ni de l'autre", ()
    if comp.new_block:
        return (
            None,
            "rupture au-delà du bloc : continuité non établie, "
            "aucun niveau déduit du silence",
            ("continuité au-delà du bloc",),
        )
    support = comp.support_span_ticks
    has_support = support is not None and support[1] > support[0]
    repeated = len(comp.destination_arrival_ticks) >= 2
    if comp.continuation == "repeated_target_then_reference_return":
        return (
            TRANSIT_ZONE,
            "appuis répétés de la cible puis retour observé au centre "
            "de référence : zone relais",
            (),
        )
    if comp.continuation == "repeated_target_support":
        if has_support and (comp.reference_arrival_tick is not None or comp.destination_arrival_ticks):
            return (
                SECONDARY_REAL_ZONE,
                "appuis répétés sans retour au centre de référence dans "
                "la continuation observée, étendue de support "
                f"[{support[0]}, {support[1]}) ticks",
                (),
            )
        return None, "appuis répétés sans étendue de support observée", ("étendue de support en ticks",)
    if repeated and has_support:
        return (
            SECONDARY_REAL_ZONE,
            "appuis répétés sans retour au centre de référence",
            (),
        )
    if comp.continuation == "single_target_then_reference_return":
        return (
            TRANSIT_ZONE,
            "arrivée unique de la cible puis retour observé au centre "
            "de référence à "
            + (str(comp.destination_arrival_ticks[0]) if comp.destination_arrival_ticks else "—"),
            ("installation ferme propre de la cible",),
        )
    if comp.continuation == "single_target_unresolved":
        return (
            None,
            "arrivée unique non résolue : la continuation au-delà du bloc "
            "n'est pas établie, aucun niveau déduit du silence",
            ("continuation établie au-delà de l'arrivée unique",),
        )
    return None, f"continuation non qualifiée pour un niveau : {comp.continuation!r}", ()


def installation_levels_from_comparisons(
    comparisons: list[InstallationComparison] | tuple[InstallationComparison, ...],
    *,
    junctions: tuple[dict[str, Any], ...] = (),
    confirmations: tuple[CenterConfirmation, ...] = (),
    form_boundaries: tuple[int, ...] | list[int] = (),
    region_boundary_frames: tuple[int, ...] = (),
    sequence: list[Chord | str] | tuple[Chord | str, ...] | None = None,
    source: str = "",
) -> dict[str, Any]:
    """Niveaux d'installation par comparaison de centres ancrés (H35).

    Lit les `InstallationComparison` (arrivées ancrées, ticks, étendue de
    support, continuation) en les enrichissant des jonctions typées du
    contrat v1 et des confirmations multi-échelles `confirm_center`
    (cinq échelles) lorsque `sequence` est fourni ; la concordance
    formelle est déléguée à `align_form_boundaries` sur les frontières
    déclarées, jamais inférée.  Le niveau est motivé par la continuation
    observée — retour au centre de référence, étendue de support en
    ticks, jonctions typées — jamais par un comptage de cadences seul.

    Toute comparaison sans preuve structurante (rupture, arrivée unique
    non résolue, support non observé) reste ``not_established`` explicite
    et ne produit aucun niveau ; une entrée sans aucune comparaison
    (centre unique, CM-227) ne reçoit ni niveau ni région inventée.
    Chaque niveau produit cite ses preuves et porte
    ``installation_degree_and_modulation`` à son niveau.
    """
    declared_form = tuple(form_boundaries)
    alignment = align_form_boundaries(
        tuple(region_boundary_frames), declared_form
    ).as_dict()

    # Confirmations noyau par centre, calculées une fois si séquence fournie.
    conf_by_center: dict[tuple[int, str], CenterConfirmation] = {}
    if sequence is not None:
        seq = [_as_chord(item) for item in sequence]
        seen: set[tuple[int, str]] = set()
        for comp in comparisons:
            for ctr in (comp.reference_center, comp.destination_center):
                if ctr not in seen:
                    seen.add(ctr)
                    conf_by_center[ctr] = confirm_center(seq, ctr, 0, len(seq))
    for conf in confirmations:
        conf_by_center.setdefault(conf.center, conf)

    levels: list[InstallationLevel] = []
    not_established: list[dict[str, Any]] = []
    for comp in comparisons:
        level, motif, missing = _comparison_level(comp)
        junction_records = tuple(
            {
                "boundary": j.get("boundary"),
                "source": j.get("source"),
                "target": j.get("target"),
                "kind": j.get("kind"),
                "kind_label": j.get("kind_label"),
            }
            for j in junctions
            if j.get("target") == center_name(*comp.destination_center)
            or j.get("source") == center_name(*comp.reference_center)
        )
        conf_records = tuple(
            conf_by_center[c].as_dict()
            for c in (comp.destination_center,)
            if c in conf_by_center
        )
        if level is None:
            not_established.append(
                {
                    "reference_center": center_name(*comp.reference_center),
                    "destination_center": center_name(*comp.destination_center),
                    "status": INSTALLATION_LEVEL_NOT_ESTABLISHED,
                    "reason": motif,
                    "missing": list(missing),
                    "arrival_ticks": list(comp.destination_arrival_ticks),
                    "support_span_ticks": (
                        list(comp.support_span_ticks)
                        if comp.support_span_ticks is not None
                        else None
                    ),
                    "continuation": comp.continuation,
                }
            )
            continue

        evidence: list[str] = [f"continuation observée : {motif}"]
        if comp.reference_arrival_tick is not None:
            evidence.append(f"arrivée de référence ancrée au tick {comp.reference_arrival_tick}")
        if comp.destination_arrival_ticks:
            evidence.append(
                "arrivées de destination aux ticks "
                + ", ".join(str(t) for t in comp.destination_arrival_ticks)
            )
        if comp.support_span_ticks is not None:
            evidence.append(
                f"étendue de support de destination "
                f"[{comp.support_span_ticks[0]}, {comp.support_span_ticks[1]}) ticks"
            )
        if junction_records:
            evidence.append(
                "jonctions typées (contrat v1) : "
                + "; ".join(
                    f"@{j['boundary']} {j['source']}→{j['target']} {j['kind']}"
                    for j in junction_records
                )
            )
        for record in conf_records:
            scales = ", ".join(record.get("confirmed_scales") or []) or "—"
            evidence.append(
                f"confirmations multi-échelles {record['center']} : "
                f"{record['status']} (échelles confirmées : {scales}) — "
                "échelle cadence lue parmi les cinq, sans seuil seul"
            )
        if declared_form:
            evidence.append(
                f"alignement de forme déclaré : statut {alignment['status']} "
                f"(accordées {alignment['matched']}, sans appui "
                f"{alignment['unbacked']}, sans région "
                f"{alignment['unmatched_form']}) via align_form_boundaries"
            )
        else:
            evidence.append(
                "alignement de forme : no_data (aucune frontière déclarée) — "
                "le niveau ne s'appuie pas sur une forme inférée"
            )
        if comp.dual_role_frames:
            evidence.append(
                "lectures doubles observées aux trames "
                + ", ".join(str(f) for f in comp.dual_role_frames)
                + " (compatibles, jamais pivot certain)"
            )

        levels.append(
            InstallationLevel(
                center=comp.destination_center,
                level=level,
                reference_center=comp.reference_center,
                reference_arrival_tick=comp.reference_arrival_tick,
                arrival_ticks=tuple(comp.destination_arrival_ticks),
                support_span_ticks=comp.support_span_ticks,
                continuation=comp.continuation,
                form_alignment=alignment,
                junctions=junction_records,
                confirmations=conf_records,
                evidence=tuple(evidence),
                missing=tuple(missing),
            )
        )

    return {
        "contract": "installation_levels",
        "version": 1,
        "base_contract": "three_type_junction_contract",
        "base_contract_version": 1,
        "source": source or "comparisons",
        "epistemic_status": INSTALLATION_EPISTEMIC_STATUS,
        "levels": [level.as_dict() for level in levels],
        "not_established": not_established,
        "form_alignment": alignment,
    }


def installation_levels(
    report: ModulationReport,
    *,
    ticks: tuple[int | None, ...] | list[int | None] | None = None,
    form_boundaries: tuple[int, ...] | list[int] = (),
    ruptured_after_frame: int | None = None,
) -> dict[str, Any]:
    """Pont noyau : niveaux depuis un `ModulationReport` seul (H35).

    Applique la même lecture que `installation_levels_from_comparisons`
    aux régions ancrées distinctes du rapport.  Faute de deux centres
    ancrés distincts adjacents — cas des séquences sourcées CM-212 A/B,
    où `analyze_work` fusionne les centres voisins en une région
    indécise — la couche s'abstient : aucun niveau, statut explicite
    ``not_established`` par région, aucune zone principale inventée à
    partir du seul gagnant de hiérarchie.  Les lectures distinctes A/B
    vivent sur les comparaisons sourcées/MIDI.  Une rupture déclarée
    (``ruptured_after_frame``, convention de `confrontation` : événement
    hors bloc) coupe la continuité : les régions à partir de la rupture
    restent ``not_established``, aucun niveau déduit d'un silence.
    """
    contract = junction_type_contract(report)
    regions = report.work.regions
    declared_form = tuple(form_boundaries)
    alignment = align_form_boundaries(
        tuple(r.start for r in regions[1:]), declared_form
    )

    # Comparaisons adjacentes de régions ancrées distinctes, mêmes ticks.
    tick_tuple = tuple(ticks) if ticks is not None else None
    anchored = [(i, r) for i, r in enumerate(regions) if r.center is not None and r.status == "supported"]
    comparisons: list[InstallationComparison] = []
    for (i, prev), (j, nxt) in pairwise(anchored):
        if prev.center is None or nxt.center is None or prev.center == nxt.center:
            continue
        support: tuple[int, int] | None = None
        if tick_tuple is not None and nxt.start < len(tick_tuple):
            start_tick = tick_tuple[nxt.start]
            end_tick = tick_tuple[nxt.end] if nxt.end < len(tick_tuple) else None
            if start_tick is not None:
                support = (start_tick, end_tick if end_tick is not None else start_tick)
        ruptured = (
            ruptured_after_frame is not None and nxt.start >= ruptured_after_frame
        )
        comparisons.append(
            InstallationComparison(
                reference_center=prev.center,
                destination_center=nxt.center,
                continuation=(
                    "single_target_unresolved" if ruptured else "repeated_target_support"
                ),
                reference_arrival_tick=(
                    tick_tuple[prev.start]
                    if tick_tuple is not None and prev.start < len(tick_tuple)
                    else None
                ),
                destination_arrival_ticks=(
                    (tick_tuple[nxt.start],)
                    if tick_tuple is not None and nxt.start < len(tick_tuple)
                    and tick_tuple[nxt.start] is not None
                    else ()
                ),
                support_span_ticks=support,
                new_block=ruptured,
            )
        )

    layer = installation_levels_from_comparisons(
        comparisons,
        junctions=tuple(contract.get("junctions", [])),
        confirmations=report.confirmations,
        form_boundaries=declared_form,
        region_boundary_frames=tuple(r.start for r in regions[1:]),
        source="modulation_report",
    )
    layer["form_alignment"] = alignment.as_dict()
    layer["report_status"] = report.status
    if not comparisons:
        layer["not_established"] = [
            {
                "region": [region.start, region.end],
                "center": region.label,
                "status": INSTALLATION_LEVEL_NOT_ESTABLISHED,
                "reason": (
                    "aucune paire de régions ancrées distinctes adjacentes : "
                    "aucun niveau ni région inventée"
                ),
            }
            for region in regions
        ]
    return layer
