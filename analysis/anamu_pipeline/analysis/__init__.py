"""Plugins d'analyse MIR : tempo, beats, tonalite, accords, segments, features."""

from __future__ import annotations

from anamu_pipeline.analysis.beats import BeatAnalyzer
from anamu_pipeline.analysis.chain import AnalysisChain, analyze_media, default_chain, merge_results
from anamu_pipeline.analysis.chords import ChordAnalyzer, match_chord
from anamu_pipeline.analysis.features import FeatureAnalyzer, compute_features
from anamu_pipeline.analysis.key import KeyAnalyzer, estimate_key
from anamu_pipeline.analysis.segment import SegmentAnalyzer, find_boundaries, novelty_curve
from anamu_pipeline.analysis.tempo import TempoAnalyzer, estimate_tempo_bpm

__all__ = [
    "AnalysisChain",
    "BeatAnalyzer",
    "ChordAnalyzer",
    "FeatureAnalyzer",
    "KeyAnalyzer",
    "SegmentAnalyzer",
    "TempoAnalyzer",
    "analyze_media",
    "compute_features",
    "default_chain",
    "estimate_key",
    "estimate_tempo_bpm",
    "find_boundaries",
    "match_chord",
    "merge_results",
    "novelty_curve",
    "register",
]


def register() -> None:
    """Enregistre les analyseurs dans le registre global."""
    from anamu_pipeline.contracts.registry import ANALYZERS

    ANALYZERS.register("tempo", TempoAnalyzer, overwrite=True)
    ANALYZERS.register("beats", BeatAnalyzer, overwrite=True)
    ANALYZERS.register("key", KeyAnalyzer, overwrite=True)
    ANALYZERS.register("chords", ChordAnalyzer, overwrite=True)
    ANALYZERS.register("segments", SegmentAnalyzer, overwrite=True)
    ANALYZERS.register("features", FeatureAnalyzer, overwrite=True)
