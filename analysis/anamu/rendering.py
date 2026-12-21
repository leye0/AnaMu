"""Rendu sonore du chantier 41 — façade mince sur la réalisation existante.

Décision consignée dans ``analysis/examples/r32-choix-rendu-sonore.md``
(21 décembre 2026) : synthèse algorithmique locale (numpy) par défaut,
FluidSynth+SoundFont cartographié en option future (licences vérifiées
LGPL-2.1+/MIT, non retenu par défaut faute de portabilité). Cette façade
ne duplique ni la synthèse ni ses limites : elle importe paresseusement
``anamu_analysis.realization`` et échoue explicitement, avec le nom de
l'extra à installer, quand numpy est absent. Le noyau symbolique
(composition/analyse/exports) ne dépend pas de ce module.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

EXTRA_AUDIO = "audio"
INSTALL_HINT = "pip install 'anamu-analysis[audio]'  (extra optionnel : numpy>=1.26)"


def _require_numpy():
    try:
        import numpy  # noqa: F401
    except ImportError as exc:
        raise ImportError(
            f"rendu sonore indisponible : extra optionnel absent. Installer : {INSTALL_HINT}"
        ) from exc
    return numpy


def render_document_audio(document: Any, **kwargs: Any) -> dict[str, Any]:
    """Rend un ``MusicalDocument`` en buffer + rapport, via la réalisation existante.

    Lève ``ImportError`` explicite si numpy (extra ``audio``) est absent ;
    sinon délègue à ``render_document`` de ``realization.render`` sans
    modifier ses paramètres ni ses limites déclarées.
    """
    _require_numpy()
    from anamu_analysis.realization.render import render_document

    resultat = render_document(document, **kwargs)
    rapport = resultat.to_dict()
    rapport["moteur"] = "synthese-numpy-locale (realization.render)"
    rapport["extra_requis"] = EXTRA_AUDIO
    return rapport


def document_to_wav(document: Any, path: Any, **kwargs: Any) -> tuple[Any, dict[str, Any]]:
    """Écrit le WAV (PCM16, stdlib ``wave``) et retourne ``(chemin, rapport)``."""
    _require_numpy()
    from anamu_analysis.realization.render import render_document_wav

    chemin, rapport = render_document_wav(document, path, **kwargs)
    rapport = dict(rapport)
    rapport["moteur"] = "synthese-numpy-locale (realization.render)"
    rapport["extra_requis"] = EXTRA_AUDIO
    return chemin, rapport


def rendering_capabilities() -> dict[str, Any]:
    """Capacités déclarées sans importer numpy : sûr pour le noyau symbolique."""
    return {
        "moteur_defaut": "synthese-numpy-locale",
        "extra_optionnel": EXTRA_AUDIO,
        "install_hint": INSTALL_HINT,
        "option_future": {
            "moteur": "FluidSynth",
            "licence_moteur": "LGPL-2.1+",
            "banque_verifiee": "FluidR3_GM.sf2",
            "licence_banque": "MIT",
            "statut": "non retenu par defaut (portabilite) ; licence verifiee, qualite d'ecoute superieure par famille",
        },
        "ressources_non_verifiees": "ecartees (aucune banque ni sample externe reference)",
    }


__all__ = ["render_document_audio", "document_to_wav", "rendering_capabilities", "EXTRA_AUDIO", "INSTALL_HINT"]
