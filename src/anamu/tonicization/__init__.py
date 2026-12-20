"""Dominantes secondaires, tonicisation et cibles locales — H05.

Module pur (aucun DSP, aucune I/O) : lecture d'une suite chiffrée et
proposition de construction, jamais de génération de musique.

- `pitch` / `roman` : graphie exacte et chiffres romains avec cibles emboîtées ;
- `secondary` : dominantes appliquées, preuve chromatique, résolution, chaînes ;
- `targets` : profils de cibles locales (nature, éloignement) ;
- `episodes` : le sort de chaque candidat dans la suite (confirmé, chaîné,
  évadé, interrompu) ;
- `continuation` : **appui ≠ clôture**, retour, appuis répétés, candidat
  d'installation — jamais de modulation certifiée ;
- `example` : parcours contrasté (`python -m anamu.tonicization [--json]`).
"""

from __future__ import annotations

from .continuation import (
    Continuation,
    ContinuationReading,
    TonicizationReport,
    analyze_tonicizations,
)
from .episodes import (
    Candidate,
    EpisodeStatus,
    TonicizationEpisode,
    detect_episodes,
    find_candidates,
)
from .pitch import Key, Pitch, TonicizationError, leading_tone_pitch, parse_pitch
from .roman import Roman, RomanError, parse_roman
from .secondary import (
    Evidence,
    SecondaryDominant,
    applied_chain,
    build_applied,
    resolve,
    root_pitch,
    spelled_pitches,
)
from .targets import TargetNature, TargetProfile, available_targets, target_profile

__all__ = [
    "Candidate",
    "Continuation",
    "ContinuationReading",
    "EpisodeStatus",
    "Evidence",
    "Key",
    "Pitch",
    "Roman",
    "RomanError",
    "SecondaryDominant",
    "TargetNature",
    "TargetProfile",
    "TonicizationEpisode",
    "TonicizationError",
    "TonicizationReport",
    "analyze_tonicizations",
    "applied_chain",
    "available_targets",
    "build_applied",
    "detect_episodes",
    "find_candidates",
    "leading_tone_pitch",
    "parse_pitch",
    "parse_roman",
    "resolve",
    "root_pitch",
    "spelled_pitches",
    "target_profile",
]
