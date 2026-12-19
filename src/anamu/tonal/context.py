"""Contexte de tonalité : centres concurrents, hiérarchie et régions d'une œuvre.

Le principe du module est de **ne jamais imposer un centre unique trop tôt** :

- chaque centre (tonique + mode) reçoit un score fondé sur des lectures observées ;
- les centres concurrents restent visibles tant qu'ils sont soutenus ;
- ``best()`` rend ``None`` en cas d'égalité ou d'absence de donnée, avec les états
  ``no_data``, ``unknown`` et ``inconclusive`` explicites ;
- les régions d'une œuvre sont des regroupements de fenêtres, et un pivot n'est
  déclaré que s'il est réellement observé sur une trame (sinon
  ``no_pivot_observed``).
"""

from __future__ import annotations

from dataclasses import dataclass
from itertools import pairwise

from .chords import Chord, parse_chord
from .function import DegreeReading, is_cadence, read_chord_all
from .pitch import pc_to_name

__all__ = [
    "DEFAULT_MODES",
    "CenterScore",
    "FrameAnalysis",
    "Pivot",
    "Region",
    "TonalContext",
    "WorkAnalysis",
    "analyze_chords",
    "analyze_work",
    "candidate_centers",
]

#: Modes proposés par défaut aux centres candidats (recherche bornée : 24 centres).
DEFAULT_MODES: tuple[str, ...] = ("major", "natural_minor")

#: Toniques dont la graphie usuelle est en bémol (Db, Eb, Ab, Bb).
_FLAT_TONICS = frozenset({1, 3, 8, 10})


def center_name(tonic_pc: int, mode: str) -> str:
    """Nom lisible d'un centre : ``C/major``, ``Bb/natural_minor``."""
    return f"{pc_to_name(tonic_pc, prefer_flats=tonic_pc in _FLAT_TONICS)}/{mode}"

#: États d'un contexte / d'une région, alignés sur les états d'architecture.
NO_DATA = "no_data"
INCONCLUSIVE = "inconclusive"
SUPPORTED = "supported"
UNKNOWN = "unknown"


def candidate_centers(modes: tuple[str, ...] = DEFAULT_MODES) -> tuple[tuple[int, str], ...]:
    """Ensemble borné de centres candidats : 12 toniques × modes déclarés."""
    return tuple((tonic, mode) for tonic in range(12) for mode in modes)


def _as_chord(item: Chord | str) -> Chord:
    return item if isinstance(item, Chord) else parse_chord(item)


@dataclass(frozen=True, slots=True)
class CenterScore:
    """Score d'un centre sur une séquence : lectures observées, expliquées, écarts."""

    tonic_pc: int
    mode: str
    observed: int
    explained: int
    mismatched: int
    foreign: int
    total: int
    cadences: int = 0
    closing_cadence: int = 0
    evidence: tuple[str, ...] = ()

    @property
    def key(self) -> tuple[int, str]:
        return (self.tonic_pc, self.mode)

    @property
    def name(self) -> str:
        return center_name(self.tonic_pc, self.mode)

    @property
    def score(self) -> int:
        """Score combiné : observations + cadences, avec l'arrivée finale comptée double."""
        return self.observed + self.cadences + self.closing_cadence

    @property
    def support(self) -> float:
        """Fraction d'accords expliqués exactement (0 sans donnée)."""
        if self.total == 0:
            return 0.0
        return self.observed / self.total

    def rank(self) -> tuple[int, int, int, int]:
        """Classement : score combiné, observations, explications, puis -écarts."""
        return (self.score, self.observed, self.explained, -self.mismatched)

    def as_dict(self) -> dict[str, object]:
        return {
            "tonic_pc": self.tonic_pc,
            "mode": self.mode,
            "observed": self.observed,
            "explained": self.explained,
            "mismatched": self.mismatched,
            "foreign": self.foreign,
            "total": self.total,
            "cadences": self.cadences,
            "closing_cadence": self.closing_cadence,
            "score": self.score,
            "support": self.support,
            "evidence": list(self.evidence),
        }


@dataclass(frozen=True, slots=True)
class TonalContext:
    """Contexte de tonalité sur une séquence (mesure, phrase, ou toute fenêtre)."""

    centers: tuple[CenterScore, ...]
    total_chords: int
    status: str

    @property
    def hierarchy(self) -> tuple[CenterScore, ...]:
        """Centres classés sans suppression des concurrents."""
        return self.centers

    @property
    def inconclusive(self) -> bool:
        return self.status == INCONCLUSIVE

    @property
    def no_data(self) -> bool:
        return self.status == NO_DATA

    def best(self) -> CenterScore | None:
        """Centre dominant, ou ``None`` si égalité ou absence de donnée."""
        if not self.centers or self.status == NO_DATA:
            return None
        if len(self.centers) > 1 and self.centers[0].rank() == self.centers[1].rank():
            return None
        return self.centers[0]

    def concurrent(self, limit: int = 3) -> tuple[CenterScore, ...]:
        """Jusqu'à ``limit`` centres encore soutenus, centre dominant compris."""
        if not self.centers or self.status == NO_DATA:
            return ()
        top = self.centers[0]
        kept = [c for c in self.centers if c.observed > 0][: max(limit, 1)]
        if top not in kept and top.observed > 0:
            kept.insert(0, top)
        return tuple(kept)

    def readings(self, chord: Chord | str) -> tuple[DegreeReading, ...]:
        """Lectures concurrentes d'un accord dans ce contexte (un par centre soutenu)."""
        target = _as_chord(chord)
        return tuple(
            read_chord_all(target, center.tonic_pc, center.mode)[0]
            for center in self.concurrent(limit=len(self.centers) or 1)
        )

    def as_dict(self) -> dict[str, object]:
        return {
            "status": self.status,
            "total_chords": self.total_chords,
            "centers": [c.as_dict() for c in self.centers],
        }


def _cadence_credits(readings: list[DegreeReading]) -> dict[int, int]:
    """Cadences retenues, index de trame → 1.

    Une cadence ne crédite un centre que si ce centre avait **déjà** observé son
    propre degré plus tôt dans la séquence : une simple suite V–I ne suffit pas à
    installer un centre concurrent, ce qui évite de déclarer prématurément une
    tonique là où deux lectures restent également possibles.
    """
    credits: dict[int, int] = {}
    seen_tonic = False
    previous: DegreeReading | None = None
    for index, reading in enumerate(readings):
        if previous is not None and seen_tonic and is_cadence(previous, reading):
            credits[index] = 1
        if reading.status == DegreeReading.OBSERVED and reading.degree == 1:
            seen_tonic = True
        previous = reading
    return credits


def analyze_chords(
    chords: list[Chord | str] | tuple[Chord | str, ...],
    centers: tuple[tuple[int, str], ...] | None = None,
    evidence_limit: int = 6,
) -> TonalContext:
    """Score de chaque centre candidat sur une séquence d'accords."""
    sequence = [_as_chord(item) for item in chords]
    if centers is None:
        centers = candidate_centers()
    if not sequence:
        return TonalContext(centers=(), total_chords=0, status=NO_DATA)

    scores = []
    for tonic_pc, mode in centers:
        readings = [read_chord_all(chord, tonic_pc, mode)[0] for chord in sequence]
        observed = sum(1 for r in readings if r.status == DegreeReading.OBSERVED)
        mismatched = sum(1 for r in readings if r.status == DegreeReading.QUALITY_MISMATCH)
        foreign = sum(
            1 for r in readings if r.status == DegreeReading.NO_MATCHING_OBSERVATION
        )
        explained = len(sequence) - foreign
        credits = _cadence_credits(readings)
        evidence: list[str] = []
        for reading in readings:
            if (
                reading.status == DegreeReading.OBSERVED
                and len(evidence) < evidence_limit
                and reading.label not in evidence
            ):
                evidence.append(reading.label)
        scores.append(
            CenterScore(
                tonic_pc=tonic_pc,
                mode=mode,
                observed=observed,
                explained=explained,
                mismatched=mismatched,
                foreign=foreign,
                total=len(sequence),
                cadences=len(credits),
                closing_cadence=credits.get(len(sequence) - 1, 0)
                if len(sequence) > 1
                else 0,
                evidence=tuple(evidence),
            )
        )

    scores.sort(
        key=lambda c: (-c.score, -c.observed, -c.explained, c.mismatched, c.tonic_pc, c.mode)
    )
    status = UNKNOWN
    if len(scores) > 1 and scores[0].rank() == scores[1].rank():
        status = INCONCLUSIVE
    elif scores[0].observed > 0:
        status = SUPPORTED
    return TonalContext(centers=tuple(scores), total_chords=len(sequence), status=status)


@dataclass(frozen=True, slots=True)
class FrameAnalysis:
    """Analyse d'une trame (un accord ou plusieurs accords simultanés/coordonnés)."""

    index: int
    chords: tuple[Chord, ...]
    scores: tuple[CenterScore, ...]
    supported: tuple[tuple[int, str], ...]
    best: tuple[int, str] | None
    status: str

    def supports(self, center: tuple[int, str]) -> bool:
        return center in self.supported

    def as_dict(self) -> dict[str, object]:
        return {
            "index": self.index,
            "chords": [str(c) for c in self.chords],
            "supported": [center_name(pc, mode) for pc, mode in self.supported],
            "best": None if self.best is None else center_name(*self.best),
            "status": self.status,
        }


@dataclass(frozen=True, slots=True)
class Region:
    """Segment de l'œuvre dont la fenêtre dominante reste la même."""

    start: int
    end: int
    center: tuple[int, str] | None
    status: str
    concurrent: tuple[tuple[int, str], ...] = ()

    @property
    def length(self) -> int:
        return self.end - self.start

    @property
    def label(self) -> str:
        if self.center is None:
            return "—"
        return center_name(self.center[0], self.center[1])

    def as_dict(self) -> dict[str, object]:
        return {
            "start": self.start,
            "end": self.end,
            "center": self.label,
            "status": self.status,
            "concurrent": [center_name(pc, mode) for pc, mode in self.concurrent],
        }


@dataclass(frozen=True, slots=True)
class Pivot:
    """Candidat de pivot : une trame lisible dans les centres de deux régions voisines."""

    frame_index: int | None
    centers: tuple[tuple[int, str], tuple[int, str]]
    status: str
    evidence: tuple[str, ...] = ()

    @property
    def labels(self) -> tuple[str, str]:
        return (
            center_name(*self.centers[0]),
            center_name(*self.centers[1]),
        )

    def as_dict(self) -> dict[str, object]:
        return {
            "frame_index": self.frame_index,
            "centers": list(self.labels),
            "status": self.status,
            "evidence": list(self.evidence),
        }


@dataclass(frozen=True, slots=True)
class WorkAnalysis:
    """Analyse d'une œuvre trame par trame : hiérarchie, régions et pivots."""

    frames: tuple[FrameAnalysis, ...]
    regions: tuple[Region, ...]
    pivots: tuple[Pivot, ...]
    hierarchy: tuple[CenterScore, ...]
    window: int
    status: str

    def center_at(self, index: int) -> tuple[int, str] | None:
        for region in self.regions:
            if region.start <= index < region.end:
                return region.center
        return None

    def readings_at(self, index: int) -> tuple[DegreeReading, ...]:
        """Lectures concurrentes (centre + fonction) sur une trame donnée."""
        frame = self.frames[index]
        return tuple(
            read_chord_all(chord, center[0], center[1])[0]
            for chord in frame.chords
            for center in frame.supported
        )

    def as_dict(self) -> dict[str, object]:
        return {
            "status": self.status,
            "window": self.window,
            "frames": [f.as_dict() for f in self.frames],
            "regions": [r.as_dict() for r in self.regions],
            "pivots": [p.as_dict() for p in self.pivots],
            "hierarchy": [c.as_dict() for c in self.hierarchy],
        }


def _frame_analysis(
    index: int, chords: tuple[Chord, ...], centers: tuple[tuple[int, str], ...], limit: int
) -> FrameAnalysis:
    if not chords:
        return FrameAnalysis(index, (), (), (), None, NO_DATA)
    context = analyze_chords(list(chords), centers=centers)
    supported = tuple(c.key for c in context.centers if c.observed > 0)
    best = None if context.best() is None else context.best().key
    return FrameAnalysis(
        index=index,
        chords=chords,
        scores=context.centers[:limit],
        supported=supported,
        best=best,
        status=context.status,
    )


def _score_maps(contexts: tuple[TonalContext, ...]) -> tuple[dict[tuple[int, str], CenterScore], ...]:
    return tuple({score.key: score for score in context.centers} for context in contexts)


def _window_leader(
    score_maps: tuple[dict[tuple[int, str], CenterScore], ...],
    cadence_maps: tuple[dict[tuple[int, str], int], ...],
    start: int,
    end: int,
) -> tuple[tuple[int, str] | None, list[tuple[tuple[int, str], tuple[int, int, int]]]]:
    """Leader de la fenêtre [start, end) : score combiné, observations, explications."""
    totals: dict[tuple[int, str], list[int]] = {}
    for offset in range(start, end):
        for key, score in score_maps[offset].items():
            bucket = totals.setdefault(key, [0, 0, 0])
            bucket[1] += score.observed
            bucket[2] += score.explained
            bucket[0] += cadence_maps[offset].get(key, 0)
    closing = cadence_maps[end - 1] if end > 0 else {}
    for key, value in totals.items():
        value[0] += value[1] + closing.get(key, 0)
    ranked: list[tuple[tuple[int, str], tuple[int, int, int]]] = sorted(
        ((key, (value[0], value[1], value[2])) for key, value in totals.items()),
        key=lambda item: (-item[1][0], -item[1][1], -item[1][2], item[0]),
    )
    leader = None
    if ranked and ranked[0][1][0] > 0 and (len(ranked) == 1 or ranked[0][1] != ranked[1][1]):
        leader = ranked[0][0]
    return leader, ranked


def analyze_work(
    chords: list[Chord | str] | tuple[Chord | str, ...],
    centers: tuple[tuple[int, str], ...] | None = None,
    window: int = 4,
    limit: int = 4,
) -> WorkAnalysis:
    """Analyse continue d'une œuvre : fenêtres glissantes, régions, pivots, hiérarchie.

    ``window`` est le nombre de trames agrégées pour décider d'une région (borné à
    au moins 1). Aucune région ni pivot n'est inventé : les cas indécis sont rendus
    avec ``status = inconclusive`` / ``no_pivot_observed``.
    """
    if window < 1:
        raise ValueError("la fenêtre doit être au moins égale à 1")
    if centers is None:
        centers = candidate_centers()

    sequence = [_as_chord(item) for item in chords]
    if not sequence:
        return WorkAnalysis(
            frames=(), regions=(), pivots=(), hierarchy=(), window=window, status=NO_DATA
        )

    contexts = tuple(analyze_chords([chord], centers=centers) for chord in sequence)
    score_maps = _score_maps(contexts)
    readings_maps = tuple(
        {center: read_chord_all(chord, center[0], center[1])[0] for center in centers}
        for chord in sequence
    )
    cadence_maps: list[dict[tuple[int, str], int]] = [{} for _ in sequence]
    for center in centers:
        readings = [readings_maps[index][center] for index in range(len(sequence))]
        for index, credit in _cadence_credits(readings).items():
            cadence_maps[index][center] = credit
    cadence_maps_tuple = tuple(cadence_maps)
    frames = tuple(
        FrameAnalysis(
            index=index,
            chords=(chord,),
            scores=context.centers[:limit],
            supported=tuple(c.key for c in context.centers if c.observed > 0),
            best=None if context.best() is None else context.best().key,
            status=context.status,
        )
        for index, (chord, context) in enumerate(zip(sequence, contexts, strict=True))
    )

    # 1. Leader par fenêtre glissante [i-window+1, i+1]
    leaders: list[tuple[int, str] | None] = []
    for i in range(len(frames)):
        leader, _ = _window_leader(
            score_maps, cadence_maps_tuple, max(0, i - window + 1), i + 1
        )
        leaders.append(leader)

    # 2. Régions : trames consécutives au même leader
    regions: list[Region] = []
    run_start = 0
    for i in range(1, len(leaders) + 1):
        if i == len(frames) or leaders[i] != leaders[run_start]:
            regions.append(
                _build_region(
                    frames, score_maps, cadence_maps_tuple, run_start, i, leaders[run_start]
                )
            )
            run_start = i

    # 3. Pivots aux frontières : la trame de jonction soutient-elle les deux centres ?
    #    Les régions indécises sont ignorées comme régions mais leurs trames restent
    #    candidates : on cherche la trame la plus proche de la frontière lisible dans
    #    les deux centres, sinon aucun pivot n'est déclaré.
    anchored = [region for region in regions if region.center is not None]
    pivots: list[Pivot] = []
    for previous, following in pairwise(anchored):
        if previous.center is None or following.center is None:
            continue
        boundary = following.start
        candidates = sorted(
            (i for i in range(max(0, boundary - 2), min(len(frames), boundary + 2))),
            key=lambda i: (abs(i - boundary), i),
        )
        observed_pivot = None
        for index in candidates:
            if frames[index].supports(previous.center) and frames[index].supports(
                following.center
            ):
                observed_pivot = index
                break
        if observed_pivot is None:
            pivots.append(
                Pivot(
                    frame_index=None,
                    centers=(previous.center, following.center),
                    status="no_pivot_observed",
                )
            )
        else:
            evidence = tuple(str(chord) for chord in frames[observed_pivot].chords)
            pivots.append(
                Pivot(
                    frame_index=observed_pivot,
                    centers=(previous.center, following.center),
                    status="pivot_candidate",
                    evidence=evidence,
                )
            )

    # 4. Hiérarchie globale sur l'œuvre entière
    context = analyze_chords(sequence, centers=centers)
    return WorkAnalysis(
        frames=frames,
        regions=tuple(regions),
        pivots=tuple(pivots),
        hierarchy=context.centers,
        window=window,
        status=context.status,
    )


def _build_region(
    frames: tuple[FrameAnalysis, ...],
    score_maps: tuple[dict[tuple[int, str], CenterScore], ...],
    cadence_maps: tuple[dict[tuple[int, str], int], ...],
    start: int,
    end: int,
    leader: tuple[int, str] | None,
) -> Region:
    _, ranked = _window_leader(score_maps, cadence_maps, start, end)
    if leader is None:
        has_data = any(frame.supported for frame in frames[start:end])
        status = INCONCLUSIVE if has_data else NO_DATA
    else:
        status = SUPPORTED
    concurrent = tuple(key for key, value in ranked if key != leader and value[1] > 0)[:3]
    return Region(start=start, end=end, center=leader, status=status, concurrent=concurrent)
