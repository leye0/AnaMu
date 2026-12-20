"""Chaine d'analyse : enchainement d'`Analyzer` avec fusion des resultats."""

from __future__ import annotations

from typing import Iterable, Sequence

from anamu_pipeline.contracts.ports import Analyzer, Context, Media
from anamu_pipeline.core import AnalysisResult


class AnalysisChain:
    """Execute une sequence d'analyseurs et fusionne leurs AnalysisResult."""

    name = "chain"
    version = "1.0.0"

    def __init__(self, analyzers: Sequence[Analyzer] | None = None) -> None:
        if analyzers is None:
            analyzers = default_chain()
        self.analyzers = list(analyzers)

    def analyze(self, input: Media, ctx: Context | None = None) -> AnalysisResult:
        ctx = ctx or Context()
        acc = AnalysisResult()
        for ana in self.analyzers:
            res = ana.analyze(input, ctx)
            acc = merge_results(acc, res)
        return acc


def merge_results(base: AnalysisResult, other: AnalysisResult) -> AnalysisResult:
    """Fusionne deux AnalysisResult (les champs de `other` prioritaires s'ils presents)."""
    out = base
    if other.tempo is not None:
        out = out.with_tempo(other.tempo)
    if other.beats is not None:
        out = out.with_beats(other.beats)
    if other.key is not None:
        out = out.with_key(other.key)
    if other.chords:
        out = out.with_chords(other.chords)
    if other.segments:
        out = out.with_segments(other.segments)
    if other.features:
        out = out.with_features(dict(other.features))
    for p in other.provenances:
        out = out.add_provenance(p)
    return out


def default_chain() -> list[Analyzer]:
    from anamu_pipeline.analysis.beats import BeatAnalyzer
    from anamu_pipeline.analysis.chords import ChordAnalyzer
    from anamu_pipeline.analysis.features import FeatureAnalyzer
    from anamu_pipeline.analysis.key import KeyAnalyzer
    from anamu_pipeline.analysis.segment import SegmentAnalyzer
    from anamu_pipeline.analysis.tempo import TempoAnalyzer

    return [
        FeatureAnalyzer(),
        TempoAnalyzer(),
        BeatAnalyzer(),
        KeyAnalyzer(),
        ChordAnalyzer(),
        SegmentAnalyzer(),
    ]


def analyze_media(input: Media, ctx: Context | None = None,
                  analyzers: Iterable[Analyzer] | None = None) -> AnalysisResult:
    chain = AnalysisChain(list(analyzers) if analyzers is not None else None)
    return chain.analyze(input, ctx)
