"""Septièmes diminuées : symétrie, note commune et réinterprétation (chantier 10).

Sujet hérité **H10** (AVANCEMENT.md) : mécanismes de la septième diminuée —
symétrie (quatre lectures d'une même collection), graphies réelles, tons
communs et fonctions de passage, réinterprétation enharmonique, résolutions
directes et **différées vers V**. Une seule connaissance, deux usages : les
lectures servent à l'analyse (`interpretation`, `resolution`) comme à la
composition (`reinterpret_path`, `deferred_toward_v`, `passing_paths`).
"""

from anamu.diminished.bridge import (
    BridgeNote,
    chord_from_spelling,
    harmony_bridge,
    roman_for_reading,
)
from anamu.diminished.core import (
    DIM7_INTERVALS,
    DiminishedCollection,
    DiminishedReading,
    RegisteredDiminishedCollection,
    RegisteredDiminishedReading,
    all_collections,
    collection_from_keys,
    collection_of,
    common_tones,
    is_diminished7,
    readings,
    readings_from_keys,
)
from anamu.diminished.interpretation import (
    CandidateKind,
    CommonToneReport,
    ContextualCandidate,
    ContextualComparison,
    PassageAnalysis,
    ReinterpretationRoute,
    Role,
    SupportStatus,
    TargetReading,
    VoiceMotionEvidence,
    common_tone_report,
    compare_contextual_candidates,
    leading_tone_targets,
    passage_function,
    reinterpretation_routes,
    reinterpretation_targets,
)
from anamu.diminished.resolution import (
    ResolutionKind,
    ResolutionPath,
    VoiceLeadingGuide,
    deferred_toward_v,
    direct_resolution,
    passing_paths,
    reinterpret_path,
    resolve_leading_tone,
)
from anamu.diminished.satb import ResolutionSatb, realize_resolution
from anamu.diminished.spellings import (
    DiminishedSpelling,
    SpelledNote,
    best_spelling,
    enharmonic_shift,
    parse_note_name,
    respell,
    spell_diminished7,
    spell_reading,
    spelling_candidates,
)

__all__ = [
    "DIM7_INTERVALS",
    "BridgeNote",
    "CandidateKind",
    "CommonToneReport",
    "ContextualCandidate",
    "ContextualComparison",
    "DiminishedCollection",
    "DiminishedReading",
    "DiminishedSpelling",
    "PassageAnalysis",
    "RegisteredDiminishedCollection",
    "RegisteredDiminishedReading",
    "ReinterpretationRoute",
    "ResolutionKind",
    "ResolutionPath",
    "ResolutionSatb",
    "Role",
    "SpelledNote",
    "SupportStatus",
    "TargetReading",
    "VoiceLeadingGuide",
    "VoiceMotionEvidence",
    "all_collections",
    "best_spelling",
    "chord_from_spelling",
    "collection_from_keys",
    "collection_of",
    "common_tone_report",
    "common_tones",
    "compare_contextual_candidates",
    "deferred_toward_v",
    "direct_resolution",
    "enharmonic_shift",
    "harmony_bridge",
    "is_diminished7",
    "leading_tone_targets",
    "parse_note_name",
    "passage_function",
    "passing_paths",
    "readings",
    "readings_from_keys",
    "realize_resolution",
    "reinterpret_path",
    "reinterpretation_routes",
    "reinterpretation_targets",
    "resolve_leading_tone",
    "respell",
    "roman_for_reading",
    "spell_diminished7",
    "spell_reading",
    "spelling_candidates",
]
