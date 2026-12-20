"""Sonorites, fondamentales, renversements et accords incomplets — chantier 01 (H01).

Module pur de lecture verticale : une sonorite (tranche de hauteurs
enregistrees) est lue en fondamentale + qualite + renversement + constat
d'incompletude + notes etrangeres candidates, sans jamais fabriquer de note
ni trancher une ambiguite en silence.

Vocabulaire cle :

- **fondamentale** : classe de hauteur candidate du fondement de l'accord ;
- **coquille** (shell) : fondamentale + tierce [+ septieme], quinte omise ;
- **renversement** : position de la basse enregistree dans le noyau
  (fondamentale, 6, 6/4, 7, 6/5, 4/3, 4/2) ;
- **basse independante** : basse hors noyau, aucune figure fabriquee ;
- **accord sans fondamentale** : fondamentale candidate absente de la
  sonorite, declaree et non reconstituee ;
- **arpège** : attaques non simultanees agregees en sonorite virtuelle.

Sous-modules :

- `models`      : `Sonority`, `Attack` ;
- `qualities`   : gabarits coquille / quinte omisable / extensions ;
- `fundamental`: candidats fondamentale + qualite, ambiguite exposee ;
- `inversion`   : renversements, figures, basses independantes ;
- `incomplete`  : accords incomplets, coquilles, sans fondamentale ;
- `reading`     : lecture unifiee, notes etrangeres, arpèges.
"""

from __future__ import annotations

from .bridge import HarmonyBridge, bridge, to_harmony_chord, to_roman
from .four_voice import (
    ExtraKey,
    FourVoiceLayout,
    RoleDoubling,
    VoiceGap,
    VoiceRole,
    four_voice_layout,
    member_for,
)
from .fundamental import (
    Fundamental,
    ambiguity,
    best_fundamental,
    fundamental_candidates,
    rootless_candidates,
    shell_candidates,
    symmetric_readings,
)
from .incomplete import (
    Completeness,
    analyze_completeness,
    completeness_from_fundamental,
    rootless,
    shell_voicing,
)
from .inversion import (
    BASS_MEMBER_NAMES,
    SEVENTH_FIGURES,
    TRIAD_FIGURES,
    Inversion,
    bass_role,
    figure_for,
    inversion_candidates,
    inversion_state,
)
from .models import Attack, Sonority
from .qualities import (
    ALL_QUALITIES,
    SEVENTHS,
    SPECS,
    TRIADS,
    Quality,
    QualitySpec,
    base_quality,
    chord_pcs,
    is_seventh,
    is_triad,
    spec,
)
from .reading import (
    ArpeggioGroup,
    Lecture,
    group_arpeggio,
    lire,
    lire_arpege,
    lire_avec_alternatives,
)

__all__ = [
    "ALL_QUALITIES",
    "BASS_MEMBER_NAMES",
    "SEVENTHS",
    "SEVENTH_FIGURES",
    "SPECS",
    "TRIADS",
    "TRIAD_FIGURES",
    "ArpeggioGroup",
    "ExtraKey",
    "FourVoiceLayout",
    "HarmonyBridge",
    "Attack",
    "Completeness",
    "Fundamental",
    "Inversion",
    "Lecture",
    "Quality",
    "QualitySpec",
    "RoleDoubling",
    "Sonority",
    "VoiceGap",
    "VoiceRole",
    "ambiguity",
    "analyze_completeness",
    "base_quality",
    "bridge",
    "bass_role",
    "best_fundamental",
    "chord_pcs",
    "completeness_from_fundamental",
    "figure_for",
    "four_voice_layout",
    "fundamental_candidates",
    "group_arpeggio",
    "inversion_candidates",
    "inversion_state",
    "is_seventh",
    "is_triad",
    "lire",
    "lire_arpege",
    "lire_avec_alternatives",
    "member_for",
    "rootless",
    "rootless_candidates",
    "shell_candidates",
    "shell_voicing",
    "symmetric_readings",
    "spec",
    "to_harmony_chord",
    "to_roman",
]
