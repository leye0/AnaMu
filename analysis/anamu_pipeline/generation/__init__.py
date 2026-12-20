"""Generation de Scores : Markov, harmonie, rythme, regles, seed deterministe."""

from __future__ import annotations

from anamu_pipeline.generation.composer import MelodicComposer, RandomComposer
from anamu_pipeline.generation.harmony import (
    Chord,
    default_progression,
    parse_chord_symbol,
    resolve_progression,
    scale_pitches,
)
from anamu_pipeline.generation.markov import MarkovMelodyModel, degrees_to_pitches
from anamu_pipeline.generation.rhythm import build_rhythm, pick_cell
from anamu_pipeline.generation.rules import RuleSet, fix_leaps

__all__ = [
    "Chord",
    "MarkovMelodyModel",
    "MelodicComposer",
    "RandomComposer",
    "RuleSet",
    "build_rhythm",
    "default_progression",
    "degrees_to_pitches",
    "fix_leaps",
    "parse_chord_symbol",
    "pick_cell",
    "register",
    "resolve_progression",
    "scale_pitches",
]


def register() -> None:
    """Enregistre les generateurs dans le registre global."""
    from anamu_pipeline.contracts.registry import GENERATORS

    GENERATORS.register("melodic-composer", MelodicComposer, overwrite=True)
    GENERATORS.register("random", RandomComposer, overwrite=True)
