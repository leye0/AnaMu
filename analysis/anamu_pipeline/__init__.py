"""AnaMu — analyse et creation musicale algorithmique.

Architecture : monolithe modulaire a ports et adaptateurs.
`anamu_pipeline.core` (modele symbolique) ne depend d'aucune librairie tierce.
Les buffers audio et le DSP utilisent numpy.
"""

from __future__ import annotations

__version__ = "0.1.0"

__all__ = ["__version__"]
