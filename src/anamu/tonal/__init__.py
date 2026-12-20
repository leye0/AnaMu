"""Savoir tonal : hauteurs, modes, degrés, fonctions et contexte de tonalité.

Module pur (sans DSP ni I/O) partagé par l'analyse et la composition : les mêmes
relations servent à décrire une œuvre et à évaluer une réalisation proposée.

Points d'entrée principaux :

- `parse_pitch` / `scale_pitches` : graphie exacte et collections diatoniques ;
- `parse_chord` / `parse_roman` : symboles d'accords et chiffres romains ;
- `read_chord` / `readings_for_centers` : lecture d'un accord **par centre** ;
- `analyze_chords` : hiérarchie de centres concurrents sur une séquence ;
- `analyze_work` : régions, pivots et lectures au fil d'une œuvre complète ;
- `analyze_journey` / `describe_journey` : parcours narratif trame par trame
  (fonctions concurrentes, cadences fermées, transitions) ;
- `cadence_credits` : cadences réellement observées, sans chiffrage prématuré ;
- `confronter` : confrontation du pipeline de modulation aux constats datés
  des cas réels CM-212, MTE-1221 et OLART-234 (H06.f).

Parcours d'exemple (aucun chiffrage prématuré) : `python -m anamu.tonal`.
"""

from __future__ import annotations

from .confrontation import (
    CAS,
    ETAT_ACCORD,
    ETAT_ECART,
    ETAT_INCONNU,
    ETAT_NON_COVERT,
    ETATS_VALIDES,
    GENRE_ABSENCE_ACCORD_COMMUN,
    GENRE_APPUI_REPETE,
    GENRE_ARRIVEE,
    GENRE_COQUILLE,
    GENRE_CONTINUITE,
    GENRE_JONCTION,
    GENRE_LECTURE_DOUBLE,
    GENRE_PIVOT_CERTAIN,
    GENRE_REGION,
    GENRE_SEPARATION_BLOC,
    GENRE_SILENCE,
    GENRE_SUPPORT,
    LIMITES_NON_COUVERTES,
    RAPPORT_ANCRAGES,
    RAPPORT_ANCRAGES_DATE,
    RAPPORT_CONTEXTE,
    RAPPORT_CONTEXTE_DATE,
    RAPPORT_INSTALLATION,
    RAPPORT_INSTALLATION_DATE,
    RAPPORTS_DATES,
    Cas,
    ConstatAttendu,
    EtatConstat,
    Evenement,
    FrontiereCandidate,
    LectureDoubleObservee,
    NonCouverture,
    RapportCas,
    RapportConfrontation,
    RapportSequence,
    SequenceSourcee,
    confronter,
)

__all__ = [
    "CAS",
    "ETAT_ACCORD",
    "ETAT_ECART",
    "ETAT_INCONNU",
    "ETAT_NON_COVERT",
    "ETATS_VALIDES",
    "GENRE_ABSENCE_ACCORD_COMMUN",
    "GENRE_APPUI_REPETE",
    "GENRE_ARRIVEE",
    "GENRE_COQUILLE",
    "GENRE_CONTINUITE",
    "GENRE_JONCTION",
    "GENRE_LECTURE_DOUBLE",
    "GENRE_PIVOT_CERTAIN",
    "GENRE_REGION",
    "GENRE_SEPARATION_BLOC",
    "GENRE_SILENCE",
    "GENRE_SUPPORT",
    "LIMITES_NON_COUVERTES",
    "RAPPORT_ANCRAGES",
    "RAPPORT_ANCRAGES_DATE",
    "RAPPORT_CONTEXTE",
    "RAPPORT_CONTEXTE_DATE",
    "RAPPORT_INSTALLATION",
    "RAPPORT_INSTALLATION_DATE",
    "RAPPORTS_DATES",
    "Cas",
    "ConstatAttendu",
    "EtatConstat",
    "Evenement",
    "FrontiereCandidate",
    "LectureDoubleObservee",
    "NonCouverture",
    "RapportCas",
    "RapportConfrontation",
    "RapportSequence",
    "SequenceSourcee",
    "confronter",
]
