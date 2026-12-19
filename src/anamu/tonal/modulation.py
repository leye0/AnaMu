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

Vocabulaire historique (H06, H35) : *imbrication* (pivot commun), *jonction
chromatique* (dominante appliquée ou altération à la frontière), *juxtaposition*
(entrée abrupte sans accord commun).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from .chords import Chord, parse_chord
from .context import center_name
from .function import DegreeReading, read_chord_all

__all__ = [
    "ABRUPT_ENTRY",
    "ALIGNED",
    "APPLIED_DOMINANT",
    "CHROMATIC_JUNCTION",
    "COMMON_CHORD",
    "FormAlignment",
    "IMBRICATION",
    "INDETERMINATE",
    "JUXTAPOSITION",
    "Junction",
    "NO_DATA",
    "PARTIAL",
    "PARTIAL_PIVOT",
    "PivotReading",
    "SOURCE_ONLY",
    "UNMATCHED",
    "UNDETERMINED_JUNCTION",
    "align_form_boundaries",
    "analyze_junction",
    "analyze_pivot",
    "junction_kind_label",
    "pivot_kind_label",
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


def _has_foreign_only(readings: tuple[DegreeReading, ...]) -> bool:
    return all(r.status == DegreeReading.NO_MATCHING_OBSERVATION for r in readings)


@dataclass(frozen=True, slots=True)
class PivotReading:
    """Lecture double d'un même accord pour deux centres voisins.

    Exemple historique (H06) : ``Am7`` lu ``vi7`` en do majeur et ``ii7`` en sol
    majeur — les deux lectures restent attachées à l'accord, sans trancher.
    """

    chord: Chord
    source_center: tuple[int, str]
    target_center: tuple[int, str]
    source_reading: DegreeReading
    target_reading: DegreeReading
    source_readings: tuple[DegreeReading, ...]
    target_readings: tuple[DegreeReading, ...]
    kind: str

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
        """Lectures qui justifient le typage, bornées aux lectures prioritaires."""
        items = [
            f"{self.source_name}: {self.source_reading.label} ({self.source_reading.status})",
            f"{self.target_name}: {self.target_reading.label} ({self.target_reading.status})",
        ]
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
            "evidence": list(self.evidence),
        }


def analyze_pivot(
    chord: Chord | str,
    source: tuple[int, str],
    target: tuple[int, str],
) -> PivotReading:
    """Lecture double de ``chord`` entre le centre ``source`` et le centre ``target``.

    Typage déterministe et conservateur :

- ``common_chord`` : observé exactement dans les deux centres (imbrication) ;
- ``partial_pivot`` : observé d'un côté, degré structurel (1 ou 5) à qualité
  divergente de l'autre (tierce de Picardie, mélange de modes) ;
- ``applied_dominant`` : dominante du centre d'arrivée, sans observation côté
  départ (jonction chromatique, préparée ou non par une dominante appliquée) ;
- ``abrupt_entry`` : observé seulement dans le centre d'arrivée, sans lecture
  côté départ (juxtaposition) ;
- ``source_only`` : observé seulement dans le centre de départ ;
- ``indeterminate`` : aucune lecture exploitable des deux côtés.
    """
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
    elif target_observed and _has_foreign_only(source_readings):
        kind = ABRUPT_ENTRY
    elif source_observed and not target_observed:
        kind = SOURCE_ONLY
    else:
        kind = INDETERMINATE

    return PivotReading(
        chord=item,
        source_center=source,
        target_center=target,
        source_reading=source_reading,
        target_reading=target_reading,
        source_readings=source_readings,
        target_readings=target_readings,
        kind=kind,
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
    UNDETERMINED_JUNCTION: "jonction indéterminée",
}

#: Priorité de typage dans la zone de jonction : l'emboîtement l'emporte sur la
#: chromatique, la chromatique sur le pivot partiel, l'entrée abrupte en dernier.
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


def junction_kind_label(kind: str) -> str:
    """Libellé français d'un type de jonction entre régions."""
    return _JUNCTION_LABELS.get(kind, kind)


@dataclass(frozen=True, slots=True)
class Junction:
    """Jonction entre deux centres à une frontière de région.

    Le typage suit la zone ``[boundary - span, boundary]`` : la trame de la
    frontière et les ``span`` trames précédentes. Parmi les lectures doubles de
    cette zone, la priorité est pivot commun, dominante appliquée, pivot partiel,
    entrée abrupte ; les autres candidats restent listés dans ``candidates``.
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

    @property
    def source_name(self) -> str | None:
        return None if self.source_center is None else center_name(*self.source_center)

    @property
    def target_name(self) -> str | None:
        return None if self.target_center is None else center_name(*self.target_center)

    @property
    def label(self) -> str:
        return junction_kind_label(self.kind)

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
        }


def analyze_junction(
    chords: list[Chord | str] | tuple[Chord | str, ...],
    boundary: int,
    source: tuple[int, str] | None,
    target: tuple[int, str] | None,
    span: int = 1,
    form_boundaries: tuple[int, ...] | list[int] = (),
) -> Junction:
    """Typage de la jonction à la frontière ``boundary`` entre ``source`` et ``target``.

    ``boundary`` est l'indice de la première trame du centre d'arrivée (convention
    des régions de `analyze_work`). La zone de jonction couvre ``[boundary - span,
    boundary]``. Sans centre ancré d'un côté, la jonction reste
    ``undetermined_junction`` : aucun typage n'est fabriqué.
    """
    sequence = [_as_chord(item) for item in chords]
    if not 0 <= boundary < len(sequence):
        raise ValueError(f"frontière hors séquence: {boundary}")
    if span < 0:
        raise ValueError("l'étendue ne peut pas être négative")
    at_form = boundary in tuple(form_boundaries)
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
        )

    start = max(0, boundary - span)
    candidates: list[PivotReading] = []
    for index in range(boundary, start - 1, -1):
        candidates.append(analyze_pivot(sequence[index], source, target))
    by_kind: dict[str, list[tuple[int, PivotReading]]] = {}
    for offset, reading in enumerate(candidates):
        by_kind.setdefault(reading.kind, []).append((boundary - offset, reading))

    chosen: tuple[int, PivotReading] | None = None
    for kind in _JUNCTION_PRIORITY:
        bucket = by_kind.get(kind)
        if bucket:
            chosen = bucket[0]
            break

    if chosen is None:
        return Junction(
            boundary=boundary,
            source_center=source,
            target_center=target,
            kind=UNDETERMINED_JUNCTION,
            junction_frame=None,
            pivot=None,
            candidates=tuple(candidates),
            evidence=("aucune lecture double dans la zone de jonction",),
            at_form_boundary=at_form,
        )

    frame_index, pivot = chosen
    return Junction(
        boundary=boundary,
        source_center=source,
        target_center=target,
        kind=_KIND_TO_JUNCTION[pivot.kind],
        junction_frame=frame_index,
        pivot=pivot,
        candidates=tuple(candidates),
        evidence=pivot.evidence,
        at_form_boundary=at_form,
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
    regions = tuple(sorted(set(int(i) for i in region_boundaries)))
    forms = tuple(sorted(set(int(i) for i in form_boundaries)))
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
