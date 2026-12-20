"""Rendu symbolique -> audio : synthese, mixage, export WAV."""

from __future__ import annotations

from anamu_pipeline.render.mixer import mixdown, place_signal, soft_clip
from anamu_pipeline.render.score_renderer import MultiInstrumentRenderer, ScoreRenderer
from anamu_pipeline.render.synth import SimpleSynth, adsr, oscillator, render_note

__all__ = [
    "MultiInstrumentRenderer",
    "ScoreRenderer",
    "SimpleSynth",
    "adsr",
    "mixdown",
    "oscillator",
    "place_signal",
    "register",
    "render_note",
    "soft_clip",
]


def register() -> None:
    """Enregistre les renderers dans le registre global."""
    from anamu_pipeline.contracts.registry import RENDERERS

    RENDERERS.register("score-renderer", ScoreRenderer, overwrite=True)
    RENDERERS.register("multi-instrument-renderer", MultiInstrumentRenderer, overwrite=True)
