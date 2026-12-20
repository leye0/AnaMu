"""Rendu sonore borné du document courant (chantier 6).

Extrait du prototype archivé (tag ``archive/consolidation-20261220``,
``anamu_pipeline/render``) : synthèse oscillateur + enveloppe ADSR,
mixage (gain/panoramique/soft-clip) et écriture WAV. Aucun ancien modèle
musical parallèle (Score, génération Markov, pipeline MIR) n'est réintroduit :
l'entrée est le ``MusicalDocument`` courant (``anamu.application.model``),
ses événements ``pitch/start/duration`` rationnels et son horloge déclarée.

Temps : les événements sont en noires rationnelles sur l'horloge déclarée
(``clock_id`` par événement, ``clock_id`` du document). La conversion en
secondes n'utilise que la carte de tempo déclarée dans le document
(``payload.tempo_map`` ou ``payload.meta_unmapped.tempos`` hérités de
l'import MIDI) ; à défaut, un tempo par défaut explicite (120 BPM) est
appliqué et signalé dans le rapport. Une horloge autre que celle déclarée
par le document n'est jamais convertie silencieusement : l'événement est
refusé et signalé, comme dans ``export_midi_notes``.
"""

from __future__ import annotations

from anamu_analysis.realization.feedback import (
    FEEDBACK_LIMITATIONS,
    analyse_rendu,
    lecture_mesures,
)
from anamu_analysis.realization.render import (
    EVENT_LIMITATIONS,
    LIMITATIONS,
    RENDER_LIMITATIONS,
    RapportRendu,
    RenduResultat,
    render_document,
    render_document_wav,
)

__all__ = [
    "EVENT_LIMITATIONS",
    "FEEDBACK_LIMITATIONS",
    "LIMITATIONS",
    "RENDER_LIMITATIONS",
    "RapportRendu",
    "RenduResultat",
    "analyse_rendu",
    "lecture_mesures",
    "render_document",
    "render_document_wav",
]
