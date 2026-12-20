"""Chaînes de dominantes et mouvements de fondamentales — chantier 15.

Module pur consommant les lectures sonority existantes
(`sonority.sequence.SequenceAnalysis`, `sonority.reading.Lecture`) : pour
chaque pas adjacent d'une séquence, fondamentales, intervalle en classes
de hauteur modulo 12 et éligibilité au calcul de chaîne sont exposés.

- `core` : classification des pas (`classify_root_motion`), ruptures
  explicites (renversement, basse étrangère, sans fondamentale, qualité
  non lue) sans jamais fabriquer d'intervalle de chaîne ;
- `core` (au-dessus de la classification) : chaînes maximales de quintes
  descendantes entre sonorités regroupées (`detect_descending_fifth_chains`) :
  répétitions contiguës de même fondamentale/qualité/figure fondamentale
  regroupées avant comptage, runs d'au moins deux arêtes +5 modulo 12 ;
  fonction et modulation ne sont jamais déduites de la régularité.
- `symbolic` : chaînes de dominantes sur suite de chiffrages romains
  (`ExtendedDominantPath`) : runs maximaux de nœuds décrivant une
  dominante à pas +5 modulo 12, `dominant_count`, `target_pc` et arête
  terminale vers la cible racinaire observée, distinguée de la dernière
  dominante et sans verdict cadentiel ; module d'évaluation, il ne
  construit pas la chaîne appliquée.
- `compose` : proposition bornée de dominantes appliquées vers une cible
  déclarée (`tonicization.secondary.applied_chain`, jamais reconstruites),
  racines relues par `harmony.chords.realize` et réévaluées par
  `symbolic` avant confirmation ; cible déclarée hors comptage et jamais
  présentée comme résolue, cible résolue éventuelle évaluée séparément.
- `parallel` : déplacements parallèles de même gabarit, indépendamment
  des quintes (`detect_parallel_chains`) : runs maximaux d'au moins deux
  arêtes où la qualité reste identique et où toutes les touches
  appariées par `sequence_voice_leading` se déplacent littéralement du
  même nombre non nul de demi-tons ; appariement non uniforme = rupture,
  touches insuffisantes = inconnu, arêtes +5 en classes exclues (jamais
  aussi rendues en quintes) ; ni fonction tonale ni arrivée de
  dominante ne sont déduites de cette géométrie.
- `arrivals` : arrivées de dominante annotées arête par arête sur les
  chaînes détectées des deux modules précédents
  (`annotate_dominant_arrivals`) : source dom7 lue en position
  fondamentale à la basse, fondamentale cible attendue à +5 modulo 12
  et effectivement observée ; triade majeure seule sans qualité
  concluante, cible différente jamais rendue comme arrivée, zéro
  explicite par arête sans effacer les chaînes ; aucun verdict de
  cadence, de centre tonal ou de modulation (`cadence_at` reste
  l'autorité cadentielle).
- `example` : parcours d'exemple intégré (`python -m anamu.rootmotion [--json]`) :
  les trois configurations HR-212 en copies construites non-corpus, une rupture
  par renversement, une arête unique sans chaîne, la chaîne symbolique
  V7/V–V7–I et la proposition de profondeur 2 vers V réévaluée ; aucune
  sortie ne certifie fonction tonale, cadence, modulation, voix ni qualité
  perceptive.
"""

from __future__ import annotations

from .core import (
    FUNCTION_MODULATION_NOTICE,
    DescendingFifthChain,
    DescendingFifthEdge,
    RegroupedSonority,
    RootMotionAnalysis,
    RootMotionStep,
    RuptureReason,
    analyze_root_motion,
    classify_root_motion,
    detect_descending_fifth_chains,
    find_descending_fifth_chains,
    lecture_rupture_reasons,
    regroup_contiguous_repeats,
    regrouped_root_motion_steps,
    root_motion_step,
)
from .compose import (
    COMPOSE_NOTICE,
    DominantChainError,
    DominantChainProposal,
    ProposedDominant,
    ResolvedTargetAssessment,
    compose_dominant_chain,
    propose_dominant_chain,
)
from .symbolic import (
    NOTICE,
    ExtendedDominantEdge,
    ExtendedDominantPath,
    ExtendedDominantTerminalEdge,
    analyze_extended_dominant_paths,
    find_extended_dominant_paths,
    maximal_extended_dominant_path,
    roman_root_pc,
)

from .parallel import (
    GEOMETRY_NOTICE,
    PARALLEL_NOTICE,
    ParallelAnalysis,
    ParallelChain,
    ParallelEdge,
    ParallelStep,
    ParallelStepStatus,
    analyze_parallel,
    classify_parallel_steps,
    detect_parallel_chains,
    find_parallel_chains,
)

from .arrivals import (
    ARRIVAL_NOTICE,
    DESCENDING_FIFTH_CHAIN_KIND,
    PARALLEL_CHAIN_KIND,
    AnnotatedDescendingFifthChain,
    AnnotatedParallelChain,
    DominantArrivalAnalysis,
    DominantArrivalEdge,
    DominantArrivalSource,
    DominantArrivalStatus,
    analyze_dominant_arrivals,
    annotate_chain,
    annotate_descending_fifth_chain,
    annotate_descending_fifth_chains,
    annotate_dominant_arrivals,
    annotate_parallel_chain,
    annotate_parallel_chains,
    detect_dominant_arrivals,
    find_dominant_arrivals,
)

from .example import (
    CASE_NOTICE,
    CONSTRUCTED_CASES,
    ConstructedCase,
    RootMotionWalkthrough,
    build_walkthrough,
    walkthrough,
)

__all__ = [
    "ARRIVAL_NOTICE",
    "CASE_NOTICE",
    "COMPOSE_NOTICE",
    "CONSTRUCTED_CASES",
    "ConstructedCase",
    "AnnotatedParallelChain",
    "DominantArrivalAnalysis",
    "DominantArrivalEdge",
    "DominantArrivalSource",
    "DominantArrivalStatus",
    "FUNCTION_MODULATION_NOTICE",
    "GEOMETRY_NOTICE",
    "NOTICE",
    "PARALLEL_NOTICE",
    "DescendingFifthChain",
    "DescendingFifthEdge",
    "DominantChainError",
    "DominantChainProposal",
    "ExtendedDominantEdge",
    "ExtendedDominantPath",
    "ExtendedDominantTerminalEdge",
    "ParallelAnalysis",
    "ParallelChain",
    "ParallelEdge",
    "ParallelStep",
    "ParallelStepStatus",
    "ProposedDominant",
    "RegroupedSonority",
    "ResolvedTargetAssessment",
    "RootMotionAnalysis",
    "RootMotionStep",
    "RootMotionWalkthrough",
    "RuptureReason",
    "analyze_dominant_arrivals",
    "analyze_extended_dominant_paths",
    "analyze_parallel",
    "analyze_root_motion",
    "annotate_chain",
    "build_walkthrough",
    "annotate_descending_fifth_chain",
    "annotate_descending_fifth_chains",
    "annotate_dominant_arrivals",
    "annotate_parallel_chain",
    "annotate_parallel_chains",
    "classify_parallel_steps",
    "classify_root_motion",
    "compose_dominant_chain",
    "detect_descending_fifth_chains",
    "detect_dominant_arrivals",
    "detect_parallel_chains",
    "find_descending_fifth_chains",
    "find_dominant_arrivals",
    "find_extended_dominant_paths",
    "find_parallel_chains",
    "lecture_rupture_reasons",
    "maximal_extended_dominant_path",
    "propose_dominant_chain",
    "regroup_contiguous_repeats",
    "regrouped_root_motion_steps",
    "roman_root_pc",
    "root_motion_step",
    "walkthrough",
]
