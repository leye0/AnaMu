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
from .context import CenterScore, Region, center_name
from .function import DegreeReading, cadence_credits, read_chord_all

__all__ = [
    "ABRUPT_ENTRY",
    "ABSENT",
    "ALIGNED",
    "APPLIED_DOMINANT",
    "CHROMATIC_JUNCTION",
    "COMMON_CHORD",
    "CONFIRMED",
    "IMBRICATION",
    "INCONCLUSIVE",
    "INDETERMINATE",
    "JUXTAPOSITION",
    "MULTI_SCALE",
    "NO_DATA",
    "PARTIAL",
    "PARTIAL_PIVOT",
    "SCALES",
    "SCALE_CADENCE",
    "SCALE_FRAME",
    "SCALE_REGION",
    "SCALE_WINDOW",
    "SCALE_WORK",
    "SINGLE_SCALE",
    "SOURCE_ONLY",
    "UNDETERMINED_JUNCTION",
    "UNMATCHED",
    "CenterConfirmation",
    "Confirmation",
    "FormAlignment",
    "Junction",
    "PivotReading",
    "align_form_boundaries",
    "analyze_junction",
    "analyze_pivot",
    "confirm_center",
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
