"""Integration verticale et clôture (chantier C09).

Cette couche ne contient aucune regle musicale : elle relie les contrats
publics des autres chantiers (C01-C08) en un parcours de bout en bout, en
produit des preuves examinables et tient le suivi des ecarts de goal.
"""

from anamu.integration.adaptateurs import (
    Perte,
    RapportConversion,
    Rejet,
    export_legacy,
    export_midi_notes,
    import_legacy,
)
from anamu.integration.parcours import Etape, ParcoursVertical, verifier_verrous
from anamu.integration.ports import (
    HARMONIC_INTENT_ERRORS,
    HARMONIC_INTENT_EVALUATOR,
    HARMONIC_INTENT_INPUT_SCHEMA,
    HARMONIC_INTENT_LIMITATIONS,
    HARMONIC_INTENT_OPERATION_ID,
    HARMONIC_INTENT_OUTPUT_SCHEMA,
    HARMONIC_INTENT_SPEC,
    OperationContext,
    OperationRegistry,
    OperationSpec,
    default_registry,
    evaluate_harmonic_intent_operation,
)
from anamu.integration.preuves import (
    COUVERTURE_GOAL,
    ContreCas,
    RapportPreuves,
    Resultat,
    Statut,
    Verification,
    couverture_goal,
)

__all__ = [
    "COUVERTURE_GOAL",
    "ContreCas",
    "Etape",
    "HARMONIC_INTENT_ERRORS",
    "HARMONIC_INTENT_EVALUATOR",
    "HARMONIC_INTENT_INPUT_SCHEMA",
    "HARMONIC_INTENT_LIMITATIONS",
    "HARMONIC_INTENT_OPERATION_ID",
    "HARMONIC_INTENT_OUTPUT_SCHEMA",
    "HARMONIC_INTENT_SPEC",
    "OperationContext",
    "OperationRegistry",
    "OperationSpec",
    "ParcoursVertical",
    "Perte",
    "RapportConversion",
    "RapportPreuves",
    "Rejet",
    "Resultat",
    "Statut",
    "Verification",
    "couverture_goal",
    "default_registry",
    "evaluate_harmonic_intent_operation",
    "export_legacy",
    "export_midi_notes",
    "import_legacy",
    "verifier_verrous",
]