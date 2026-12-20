"""AnaMu — analyse et creation musicale algorithmique.

Facade Python (chantier 8) : `AnaMuClient` expose l'operation reelle
`harmony.evaluate_harmonic_intent` sans connaissance des modules
internes. Les imports de la facade sont paresseux au niveau du package
pour ne pas imposer `anamu_analysis` a l'import de `anamu`.
"""

__version__ = "0.1.0"

__all__ = ["AnaMuClient", "HARMONIC_INTENT_OPERATION", "create_client"]


def __getattr__(name: str):
    if name in __all__:
        from anamu.application.facade import HARMONIC_INTENT_OPERATION, AnaMuClient, create_client

        return {"AnaMuClient": AnaMuClient, "HARMONIC_INTENT_OPERATION": HARMONIC_INTENT_OPERATION, "create_client": create_client}[name]
    raise AttributeError(f"module 'anamu' has no attribute {name!r}")
