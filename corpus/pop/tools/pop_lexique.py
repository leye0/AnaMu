#!/usr/bin/env python3
"""Inventaire fermé des détecteurs exposés par le lookup pop (chantier 59).

Contribution à l'usage idéal : pour que le lookup puisse répondre en français
ordinaire de musicien sans laisser aucun code technique orphelin dans les
réponses principales, ce module ferme l'ensemble à traduire — chaque couple
``(kind, detector)`` présent dans les projections v2 committées du lot et
exposé par ``anamu.pop_lookup`` (via ``anamu.trait_index``) reçoit exactement
une entrée de lexique (nom français, définition relue contre le code du
détecteur, sens à l'écoute, formulation-type) ou le repli explicite nommé
(nom technique conservé + limite écrite). Aucune entrée ne fusionne deux
détecteurs, aucune n'en omet : la couverture « 0 exposé sans entrée ni repli »
est le critère de sortie, vérifié à chaque génération.

Sources lues en lecture seule (aucune ré-analyse, aucun MIDI) :

- ``corpus/pop/lot100/projections-v2.json`` :
  ``effectifs_par_kind_detecteur`` des 96 projections (couples fermés) ;
- ``corpus/pop/lot100/projections.json`` : ``traits_summary``
  ``.facettes_par_kind_detecteur`` des 99 projections v1 (``concept_ids``,
  ``vocal_dependent``, ``claim_levels``) — jointure nécessaire et publiée :
  la v2 ne porte ni les concepts ni le marquage vocal ;
- les fichiers détecteurs cités par entrée (``citation_source``), relus pour
  chaque définition : ``analysis/anamu_analysis/detectors.py`` et les modules
  de relations qu'il délègue (``rhythmic_context``/``pulse_context``/
  ``clock_context`` rendent les kinds produits par ces modules).

Le lookup courant (``pop_lookup.build_pop_index``) lit ``projections.json``
(v1) par défaut ; il ``slugifie`` kind/detector/concept_ids dans
``_facet_key``. L'inventaire couvre donc l'union des couples v1 et v2 exposés
(44 couples distincts sur le lot committé, vérifiés identiques des deux
côtés), avec les concepts observés publiés par couple.

Validation bornée (lecture seule, sorties bornées dans le fichier ``--out``) ::

    timeout 300 python3 corpus/pop/tools/pop_lexique.py --inventaire \
        --out corpus/pop/lexique/inventaire.json

Vérification d'un lexique de famille (schéma, couverture fermée de la
famille contre ``inventaire.json``, citations relues, formulations en
unités humaines sans pourcentage nu, effectifs des facettes v2 nommées
séparément recomptés dans les projections committées) ::

    timeout 300 python3 corpus/pop/tools/pop_lexique.py --check \
        corpus/pop/lexique/hauteur-harmonie.json

    timeout 300 python3 corpus/pop/tools/pop_lexique.py --check \
        corpus/pop/lexique/rythme-metrique.json

Code retour 0 seulement si l'inventaire est fermé (0 couple exposé sans
entrée ni repli, 0 entrée sans couple exposé, 0 doublon) et si chaque entrée
respecte ``corpus/pop/lexique/schema.json``. Tout écart est nommé sur stdout
et le code retour est 1 — jamais un inventaire tronqué présenté comme clos.

``--check FILE`` valide un lexique de famille committé (une famille fermée,
p. ex. ``rythme-metrique.json``) contre ``inventaire.json`` du même dossier :
couverture exacte des couples de la famille, schéma d'entrée, citations de
fichiers détecteurs existantes, limite vocale quand ``vocal_dependent``,
formulations-types en unités humaines k/N sans pourcentage sans effectif, et
aucune nomination couplet/refrain comme vérité dans les entrées.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
SCHEMA_PATH = REPO / "corpus/pop/lexique/schema.json"
DEFAULT_V2 = REPO / "corpus/pop/lot100/projections-v2.json"
DEFAULT_V1 = REPO / "corpus/pop/lot100/projections.json"

FAMILLES_FERMEES = (
    "rythme_metrique",
    "hauteur_harmonie",
    "batterie",
    "basse",
    "densite",
    "repetition_forme_mesuree",
    "voix",
    "autre_nomme",
)

# ---------------------------------------------------------------------------
# Lexique : une entrée par couple (kind, detector), relue contre le code.
# Format interne : (kind, detector) -> dict(famille, mode, nom_francais,
#   definition_courte, citation_source{fichier, fonction, ligne_min},
#   sens_ecoute, formulation_type, repli?{limite_ecrite})
# `ligne_min` est la ligne du `yield` (ou de la définition) relue dans le
# fichier cité à la date de la tâche ; la vérification ci-dessous contrôle
# seulement que la fonction citée existe toujours dans le fichier.
# ---------------------------------------------------------------------------

LEXIQUE: dict[tuple[str, str], dict] = {}


def _entree(kind, detector, *, famille, nom_francais, definition_courte,
            fichier, fonction, ligne_min, sens_ecoute, formulation_type,
            mode="traduit", limite_ecrite=None):
    cle = (kind, detector)
    if cle in LEXIQUE:
        raise ValueError(f"doublon de lexique: {cle}")
    e = {
        "kind": kind,
        "detector": detector,
        "famille": famille,
        "mode": mode,
        "nom_francais": nom_francais,
        "definition_courte": definition_courte,
        "citation_source": {
            "fichier": fichier,
            "fonction": fonction,
            "ligne_min": ligne_min,
        },
        "sens_ecoute": sens_ecoute,
        "formulation_type": formulation_type,
    }
    if mode == "repli_nom_technique":
        if not limite_ecrite:
            raise ValueError(f"repli sans limite: {cle}")
        e["repli"] = {
            "nom_technique_conserve": f"{kind} / {detector}",
            "limite_ecrite": limite_ecrite,
        }
    elif limite_ecrite is not None:
        raise ValueError(f"limite sans repli: {cle}")
    LEXIQUE[cle] = e


# --- détecteurs monolithiques (detectors.py, fonctions dédiées) -----------

_entree(
    "declared_timing", "notated_timing",
    famille="rythme_metrique",
    nom_francais="tempo et mesure déclarés dans le fichier",
    definition_courte=(
        "Recopie des événements tempo (microsecondes par noire) et des "
        "signatures métriques déclarés dans le fichier MIDI, avec leurs "
        "conflits simultanés éventuels. Un tempo absent n'est pas remplacé "
        "par le défaut SMF et une mesure absente n'est jamais lue comme un "
        "4/4 : les deux politiques sont publiées telles quelles."
    ),
    fichier="analysis/anamu_analysis/detectors.py",
    fonction="notated_timing",
    ligne_min=253,
    sens_ecoute=(
        "À l'écoute : le tempo déclaré, s'il existe, donne la vitesse "
        "nominalement prévue ; il ne prouve ni la pulsation perçue ni les "
        "groupements d'accents, et un tempo non déclaré ne dit rien de la "
        "vitesse réelle."
    ),
    formulation_type=(
        "« Tempo déclaré dans le fichier : médiane … bpm (… chansons sur "
        "…), aucun tempo déclaré dans … chansons » (declared_timing / "
        "notated_timing)"
    ),
)

_entree(
    "midi_inventory", "event_inventory",
    famille="autre_nomme",
    nom_francais="inventaire des événements du fichier",
    definition_courte=(
        "Comptes bruts du fichier : attaques de notes, relâchements "
        "appariés, pistes, canaux utilisés, contrôles, événements de texte, "
        "avertissements de lecture. C'est un inventaire de fichier, pas une "
        "mesure musicale : ni le nombre de voix réelles, ni l'identité des "
        "instruments, ni la durée sonore des notes n'en découlent."
    ),
    fichier="analysis/anamu_analysis/detectors.py",
    fonction="event_inventory",
    ligne_min=139,
    sens_ecoute=(
        "À l'écoute : rien de directement audible — ce trait compte ce que "
        "le fichier contient, pas ce qui sonne ni qui joue."
    ),
    formulation_type=(
        "« Fichier : … attaques, … pistes, … canaux utilisés » "
        "(midi_inventory / event_inventory)"
    ),
)

_entree(
    "encoded_velocity_distribution", "velocity_commands",
    famille="autre_nomme",
    nom_francais="répartition des vélocités encodées",
    definition_courte=(
        "Par partition source (piste, canal), distribution des valeurs de "
        "vélocité MIDI des attaques : comptes par valeur, minimum, maximum. "
        "La vélocité est une commande encodée, pas une intensité sonore "
        "mesurée : aucune dynamique acoustique, aucun accent perçu, aucun "
        "effort d'interprète ne sont établis par ce trait."
    ),
    fichier="analysis/anamu_analysis/detectors.py",
    fonction="velocity_commands",
    ligne_min=270,
    sens_ecoute=(
        "À l'écoute : des vélocités plus élevées suggèrent souvent des "
        "attaques plus fortes au rendu, mais le trait seul ne prouve ni le "
        "volume entendu ni un accent perçu."
    ),
    formulation_type=(
        "« Vélocités encodées par canal : médiane …, minimum …, maximum … "
        "(valeurs MIDI 0-127, pas une mesure de volume) » "
        "(encoded_velocity_distribution / velocity_commands)"
    ),
)

_entree(
    "literal_sustain_commands", "sustain_commands",
    famille="autre_nomme",
    nom_francais="commandes de pédale encodées",
    definition_courte=(
        "Liste littérale des événements de contrôle de pédale présents dans "
        "le fichier (contrôleurs 64, 66, 67 : damper, sostenuto, soft). Le "
        "modèle de durée reste celui des relâchements de touche : geste de "
        "pédale réel, durée sonore et extinction acoustique ne sont pas "
        "établis."
    ),
    fichier="analysis/anamu_analysis/detectors.py",
    fonction="sustain_commands",
    ligne_min=279,
    sens_ecoute=(
        "À l'écoute : une pédale encodée peut suggérer une liaison plus "
        "longue au rendu, mais le trait seul ne dit ni si elle a été jouée "
        "ni ce qui a réellement sonné."
    ),
    formulation_type=(
        "« Pédale encodée : … événements de contrôle 64/66/67 dans le "
        "fichier (geste réel non établi) » "
        "(literal_sustain_commands / sustain_commands)"
    ),
)

_entree(
    "source_partition_recurrence", "exact_recurrence",
    famille="repetition_forme_mesuree",
    nom_francais="motif répété à l'identique dans une partition",
    definition_courte=(
        "Fenêtres d'attaques (au moins trois groupes d'attaques) qui "
        "réapparaissent à l'identique — mêmes hauteurs relatives et même "
        "rythme noté, ou hauteurs transposées d'une constante — dans la même "
        "partition source (piste, canal). Les vélocités, contrôles, timbre "
        "et fonction de phrase sont exclus de la comparaison ; l'identité "
        "d'un motif musical et la voix qui le porterait ne sont pas établies."
    ),
    fichier="analysis/anamu_analysis/detectors.py",
    fonction="exact_recurrence",
    ligne_min=214,
    sens_ecoute=(
        "À l'écoute : le même geste mélodique/rythmique entendu deux fois "
        "dans la même couche du fichier. Le trait ne dit pas s'il s'agit "
        "d'un motif, d'un refrain ou d'une simple coïncidence de "
        "transcription."
    ),
    formulation_type=(
        "« Geste répété à l'identique dans la même couche : … occurrences, "
        "dans … chansons sur … du groupe » "
        "(source_partition_recurrence / exact_recurrence)"
    ),
)

_entree(
    "source_partition_maximal_recurrence", "maximal_recurrence_context",
    famille="repetition_forme_mesuree",
    nom_francais="plus longue répétition alignée entre occurrences",
    definition_courte=(
        "Paires maximales alignées de groupes d'attaques identiques (dates "
        "relatives littérales, hauteurs identiques ou transposées d'une "
        "constante, repos internes conservés) entre deux endroits de la même "
        "partition source, avec les budgets de recherche publiés. Les "
        "chevauchements d'événements restent distingués des chevauchements "
        "acoustiques ; ni identité de motif ni fonction ne sont établies."
    ),
    fichier="analysis/anamu_analysis/exact_recurrence.py",
    fonction="source_partition_recurrences",
    ligne_min=96,
    sens_ecoute=(
        "À l'écoute : une même séquence d'attaques qui revient, éventuellement "
        "transposée. Plus la paire est longue, plus elle s'entend comme un "
        "retour, mais le trait ne nomme aucun retour de forme."
    ),
    formulation_type=(
        "« Plus longue répétition alignée dans une couche : … paires, "
        "dans … chansons sur … » "
        "(source_partition_maximal_recurrence / maximal_recurrence_context)"
    ),
)

_entree(
    "source_partition_recurrence_scope", "maximal_recurrence_context",
    famille="repetition_forme_mesuree",
    nom_francais="portée de la recherche de répétitions",
    definition_courte=(
        "Quand aucune paire de répétition maximale n'est trouvée dans une "
        "partition, le détecteur publie la portée de sa recherche (groupes "
        "d'attaques par partition, budgets) plutôt qu'une occurrence. Une "
        "portée vide n'est pas une preuve d'absence de répétition : une "
        "partition bloquée par les budgets reste « non conclue », jamais un "
        "zéro."
    ),
    fichier="analysis/anamu_analysis/detectors.py",
    fonction="maximal_recurrence_context",
    ligne_min=199,
    sens_ecoute=(
        "À l'écoute : rien — c'est la publication d'une absence de résultat "
        "de recherche, pas un phénomène entendu."
    ),
    formulation_type=(
        "« Recherche de répétition sans paire trouvée (portée publiée, "
        "absence non prouvée) » "
        "(source_partition_recurrence_scope / maximal_recurrence_context)"
    ),
)

_entree(
    "metric_clock_change", "clock_context",
    famille="rythme_metrique",
    nom_francais="changement d'horloge tempo/métrique déclaré",
    definition_courte=(
        "Points où l'horloge déclarée change : nouvelle valeur de tempo ou "
        "de signature métrique, avec la relation entre l'ancienne et la "
        "nouvelle mesure nominale (la durée de mesure nominale suppose un "
        "tempo local constant). Ni pulsation perçue, ni modulation métrique "
        "choisie, ni temps acoustique réel ne sont établis."
    ),
    fichier="analysis/anamu_analysis/tempo_observations.py",
    fonction="clock_observations",
    ligne_min=27,
    sens_ecoute=(
        "À l'écoute : un changement de vitesse ou de mesure nominale peut "
        "s'entendre comme un nouveau tempo ou une nouvelle mesure, mais "
        "le trait ne prouve ni l'un ni l'autre tel que perçu."
    ),
    formulation_type=(
        "« Changement d'horloge déclarée : … changements de tempo/métrique "
        "dans … chansons sur … » (metric_clock_change / clock_context)"
    ),
)

# --- rhythmic_grid_profile et contextes d'attaque (rhythmic_context) -----

_entree(
    "rhythmic_grid_profile", "rhythmic_context",
    famille="rythme_metrique",
    nom_francais="profil de grille rythmique par mesure",
    definition_courte=(
        "Pour chaque mesure complète d'une région de mesure déclarée "
        "(grille en croches), occupations des emplacements par partition "
        "source, résidus hors grille, niveaux de pulsation concurrents et "
        "lectures métriques conditionnelles. Les lectures conditionnelles "
        "ne sont pas des accents établis ; pulsation perçue, subdivisions "
        "des notes hors grille et frontières de phrases restent hors de "
        "portée."
    ),
    fichier="analysis/anamu_analysis/rhythmic_observations.py",
    fonction="rhythmic_observations",
    ligne_min=9,
    sens_ecoute=(
        "À l'écoute : où tombent les attaques par rapport à la mesure "
        "déclarée — sur les temps, entre les temps, en croches. Le trait "
        "ne dit pas quels temps sont accentués tels qu'entendus."
    ),
    formulation_type=(
        "« Grille de mesure : … attaques sur …, …, hors grille … » "
        "(rhythmic_grid_profile / rhythmic_context)"
    ),
)

_entree(
    "metric_displacement_context", "rhythmic_context",
    famille="rythme_metrique",
    nom_francais="déplacement des attaques dans la hiérarchie métrique",
    definition_courte=(
        "Pour une hiérarchie métrique explicitement proposée sur des "
        "mesures complètes déclarées, rang métrique des attaques (et "
        "notes tenues traversant une frontière) dans une partition source, "
        "avec le contraste de vélocités associé quand il existe. Une attaque "
        "sur un temps faible n'est pas à elle seule une syncope, et aucun "
        "accent perçu n'est établi."
    ),
    fichier="analysis/anamu_analysis/metric_displacement.py",
    fonction="displacement_observations",
    ligne_min=97,
    sens_ecoute=(
        "À l'écoute : des attaques placées sur des positions métriquement "
        "faibles — ce qui peut donner un effet de déplacement, sans que le "
        "trait prouve une syncope ni un accent entendu."
    ),
    formulation_type=(
        "« Attaques en position métrique faible : … dans … chansons sur "
        "… » (metric_displacement_context / rhythmic_context)"
    ),
)

_entree(
    "multiaxis_accent_context", "rhythmic_context",
    famille="rythme_metrique",
    nom_francais="accents encodés selon plusieurs axes",
    definition_courte=(
        "Pour chaque découpage d'une hiérarchie métrique proposée, "
        "comparaison stricte des plages de vélocité et des occupations "
        "d'attaques entre positions fortes et faibles, axe par axe, sans "
        "vote pondéré : un axe peut soutenir, contredire ou rester "
        "indécis. Aucun accent perçu n'est établi ; une position vide "
        "n'est pas une attaque faible."
    ),
    fichier="analysis/anamu_analysis/accent_evidence.py",
    fonction="accent_contexts",
    ligne_min=74,
    sens_ecoute=(
        "À l'écoute : des indices convergents (vélocités plus élevées, "
        "attaques présentes) sur certaines positions de la mesure. Le "
        "trait ne prouve pas que ces positions sont entendues accentuées."
    ),
    formulation_type=(
        "« Indices d'accent encodé convergents sur … positions, dans "
        "… chansons sur … (accent perçu non établi) » "
        "(multiaxis_accent_context / rhythmic_context)"
    ),
)

_entree(
    "rational_subdivision_context", "rhythmic_context",
    famille="rythme_metrique",
    nom_francais="subdivisions possibles des temps",
    definition_courte=(
        "Positions d'attaques dans des cellules égales explicites "
        "comparées à plusieurs subdivisions rationnelles (2, 3, 4, 5, 6, 8) "
        "et à des groupements additifs observés, sans quantification. Une "
        "attaque à l'origine n'est pas une preuve de subdivision ; aucune "
        "écriture en triolets ni aucun swing entendu ne sont établis."
    ),
    fichier="analysis/anamu_analysis/subdivision_relations.py",
    fonction="subdivision_contexts",
    ligne_min=191,
    sens_ecoute=(
        "À l'écoute : des attaques qui tombent en moitiés, en tiers ou "
        "d'autres parts égales du temps. Le trait décrit la géométrie des "
        "positions, pas la subdivision telle qu'entendue ni notée."
    ),
    formulation_type=(
        "« Attaques compatibles avec une subdivision en … par temps, dans "
        "… chansons sur … » "
        "(rational_subdivision_context / rhythmic_context)"
    ),
)

_entree(
    "unequal_pair_context", "rhythmic_context",
    famille="rythme_metrique",
    nom_francais="paires inégales dans un temps parent",
    definition_courte=(
        "Triples de dates d'attaques consécutives distinctes dans une "
        "période parente explicite, dont les deux intervalles forment une "
        "paire inégale (fraction de partage mesurée, chaînes observées des "
        "deux parités conservées). Un triple approximatif ou décalé n'est "
        "pas automatiquement une paire de croches notées ; aucun swing "
        "perçu n'est identifié."
    ),
    fichier="analysis/anamu_analysis/swing_relations.py",
    fonction="swing_contexts",
    ligne_min=127,
    sens_ecoute=(
        "À l'écoute : deux attaques dans un temps qui ne partagent pas le "
        "temps en deux moitiés égales. Le trait mesure le rapport des "
        "durées encodées, pas un swing entendu."
    ),
    formulation_type=(
        "« Paires de durées inégales dans le temps : rapport mesuré …, "
        "dans … chansons sur … (swing perçu non établi) » "
        "(unequal_pair_context / rhythmic_context)"
    ),
)

_entree(
    "metric_grouping_context", "rhythmic_context",
    famille="rythme_metrique",
    nom_francais="groupements métriques comparés entre couches",
    definition_courte=(
        "Pour une même fenêtre, lectures de groupement soutenues par les "
        "positions d'attaques et les niveaux de vélocité par couche source, "
        "comparées entre couches (lecture commune, emboîtée, disjointe). "
        "Une couche sans groupement soutenu n'est pas une couche en "
        "conflit ; aucune perception de groupement n'est établie."
    ),
    fichier="analysis/anamu_analysis/grouping_transitions.py",
    fonction="metric_grouping_context",
    ligne_min=115,
    sens_ecoute=(
        "À l'écoute : des couches qui semblent découper la mesure de la "
        "même façon, ou différemment. Le trait compare des soutiens "
        "encodés, pas des groupements entendus."
    ),
    formulation_type=(
        "« Groupements de mesure comparés entre couches : relation …, "
        "dans … chansons sur … » "
        "(metric_grouping_context / rhythmic_context)"
    ),
)

_entree(
    "metric_grouping_change", "rhythmic_context",
    famille="rythme_metrique",
    nom_francais="changement de lectures de groupement à une frontière",
    definition_courte=(
        "À une frontière de mesure, comparaison des lectures de "
        "groupement soutenues avant et après : lectures conservées, "
        "alternatives changées, soutien gagné ou perdu, échange "
        "binaire/ternaire possible. Le même nom de fichier MIDI et les "
        "mêmes dates ne prouvent ni une égalité de tempo physique ni une "
        "hémiole notée ou perçue."
    ),
    fichier="analysis/anamu_analysis/grouping_transitions.py",
    fonction="metric_grouping_observations",
    ligne_min=101,
    sens_ecoute=(
        "À l'écoute : après une frontière, les attaques encodées "
        "soutiennent un autre découpage de la mesure. Le trait ne prouve "
        "pas que l'auditeur regroupe effectivement la mesure."
    ),
    formulation_type=(
        "« Lectures de groupement changées à la mesure … : … dans "
        "… chansons sur … » "
        "(metric_grouping_change / rhythmic_context)"
    ),
)

_entree(
    "contextual_pulse_grid", "rhythmic_context",
    famille="rythme_metrique",
    nom_francais="grilles de pulsation compatibles par couche",
    definition_courte=(
        "Pour une mesure, réseaux de dates entières (période, phase) que les "
        "attaques de chaque couche rendent compatibles, complètes ou "
        "partielles, avec les phases maximales au même période comparées "
        "sans vote majoritaire. L'inclusion d'ensembles observés ne désigne "
        "aucune pulsation préférée ni perçue ; une mesure manquante "
        "n'autorise aucune inférence de tempo physique."
    ),
    fichier="analysis/anamu_analysis/pulse_contextual.py",
    fonction="contextual_pulse_observations",
    ligne_min=203,
    sens_ecoute=(
        "À l'écoute : des attaques alignées sur une grille régulière "
        "dans le temps encodé. Le trait ne dit pas quelle grille est "
        "entendue comme pulsation."
    ),
    formulation_type=(
        "« Grille régulière compatible avec les attaques : période …, "
        "phase …, dans … chansons sur … » "
        "(contextual_pulse_grid / rhythmic_context)"
    ),
    mode="repli_nom_technique",
    limite_ecrite=(
        "Le détecteur compare des réseaux de dates entières conditionnels "
        "à des fenêtres métriques déclarées complètes et refuse explicitement "
        "toute préférence perçue : aucune traduction française honnête par "
        "« pulsation » ou « temps fort » n'existe. Le nom technique est "
        "conservé ; la formulation-type ci-dessus décrit la seule géométrie "
        "mesurée."
    ),
)

_entree(
    "contextual_phase_change", "rhythmic_context",
    famille="rythme_metrique",
    nom_francais="changement de phase de grille entre mesures adjacentes",
    definition_courte=(
        "Entre deux mesures adjacentes de même signature et même ancre "
        "métrique, comparaison des phases soutenues à période égale dans "
        "une couche : la phase retenue change-t-elle entre les deux "
        "fenêtres ? Seules les phases effectivement soutenues sont "
        "comparées ; rien n'est inféré sur une mesure manquante ni sur un "
        "tempo physique."
    ),
    fichier="analysis/anamu_analysis/pulse_contextual.py",
    fonction="contextual_pulse_observations",
    ligne_min=203,
    sens_ecoute=(
        "À l'écoute : les attaques régulières d'une couche peuvent sembler "
        "se décaler d'une mesure à l'autre. Le trait mesure le décalage "
        "des dates encodées, pas un déphasage entendu."
    ),
    formulation_type=(
        "« Phase de grille changée entre mesures adjacentes dans … "
        "chansons sur … » "
        "(contextual_phase_change / rhythmic_context)"
    ),
)

_entree(
    "floating_pulse_run", "rhythmic_context",
    famille="rythme_metrique",
    nom_francais="suite d'attaques régulières sans mesure complète de référence",
    definition_courte=(
        "Suite de dates d'attaques régulièrement espacées (au moins deux "
        "positions sur une même grille entière) dans une couche, pouvant "
        "parcourir plusieurs mesures sans que la période soit la "
        "longueur de mesure. La phase absolue se répète toutes les "
        "mesures selon le pgcd période/mesure ; aucune pulsation perçue "
        "n'est établie."
    ),
    fichier="analysis/anamu_analysis/pulse_contextual.py",
    fonction="contextual_pulse_observations",
    ligne_min=203,
    sens_ecoute=(
        "À l'écoute : une suite d'attaques à intervalles égaux qui ne "
        "coïncide pas nécessairement avec les barres de mesure. Le trait "
        "ne dit pas si elle est entendue comme une pulsation."
    ),
    formulation_type=(
        "« Suite d'attaques à intervalles égaux (période … ticks), "
        "indépendamment des mesures, dans … chansons sur … » "
        "(floating_pulse_run / rhythmic_context)"
    ),
    mode="repli_nom_technique",
    limite_ecrite=(
        "« Floating » signale que la grille n'est ancrée à aucune mesure "
        "déclarée : traduire par « pulsation » ou « rythme flottant » "
        "promettrait une perception que le détecteur refuse d'établir "
        "(metrics conditionnelles, aucune préférence). Nom technique "
        "conservé, géométrie seule décrite."
    ),
)

_entree(
    "stable_surface_pulse_readings", "rhythmic_context",
    famille="rythme_metrique",
    nom_francais="lectures de pulsation stables entre mesures",
    definition_courte=(
        "Niveaux de pulsation exacte (dates d'attaques distinctes) dont "
        "les lectures restent stables d'une mesure à la suivante dans une "
        "couche, niveaux de vitesse et groupements inchangés inclus. "
        "L'occupation d'une grille grossière et des durées de groupes "
        "égales ne prouvent pas un tactus ; l'égalité des durées physiques "
        "relève de l'horloge de tempo séparée."
    ),
    fichier="analysis/anamu_analysis/pulse_levels.py",
    fonction="stable_surface_observations",
    ligne_min=113,
    sens_ecoute=(
        "À l'écoute : les mêmes positions d'attaques reviennent d'une "
        "mesure à l'autre. Le trait ne prouve pas que ces positions "
        "forment la pulsation entendue."
    ),
    formulation_type=(
        "« Positions d'attaques stables d'une mesure à l'autre dans … "
        "chansons sur … » "
        "(stable_surface_pulse_readings / rhythmic_context)"
    ),
)

_entree(
    "layer_timing_change", "rhythmic_context",
    famille="rythme_metrique",
    nom_francais="relations de dates entre couches modifiées",
    definition_courte=(
        "Entre mesures complètes, comparaison des dates d'attaques "
        "ordonnées de deux couches sources : décalage commun à toutes les "
        "couches ou décalage propre à une couche, multiplicités égales "
        "requises à chaque date. Aucune identité de geste, de hauteur ou "
        "de vélocité entre occurrences n'est affirmée ; ni groove perçu ni "
        "intention ne sont inférés."
    ),
    fichier="analysis/anamu_analysis/interlayer_timing.py",
    fonction="interlayer_observations",
    ligne_min=57,
    sens_ecoute=(
        "À l'écoute : une couche peut sembler arriver un peu avant ou "
        "après une autre, puis changer. Le trait compare les dates "
        "encodées, pas un couplage entendu entre interprètes."
    ),
    formulation_type=(
        "« Relations de dates entre couches modifiées entre mesures dans "
        "… chansons sur … » "
        "(layer_timing_change / rhythmic_context)"
    ),
)

_entree(
    "layer_timing_return", "rhythmic_context",
    famille="rythme_metrique",
    nom_francais="relations de dates entre couches revenues à un état antérieur",
    definition_courte=(
        "L'état des relations de dates entre couches (décalages ordonnés) "
        "revient, après un changement, à un état déjà vu dans la même "
        "région. La correspondance est ordinale et conditionnelle aux "
        "mesures complètes ; aucun geste commun ni résolution formelle "
        "n'est inféré."
    ),
    fichier="analysis/anamu_analysis/interlayer_timing.py",
    fonction="interlayer_observations",
    ligne_min=57,
    sens_ecoute=(
        "À l'écoute : l'écart entre couches revient à son dessin "
        "initial. Le trait constate le retour des dates encodées, pas "
        "une résolution entendue."
    ),
    formulation_type=(
        "« Écart entre couches revenu à un état antérieur dans … "
        "chansons sur … » "
        "(layer_timing_return / rhythmic_context)"
    ),
)

_entree(
    "layer_translation_context", "rhythmic_context",
    famille="rythme_metrique",
    nom_francais="géométrie d'attaques d'une couche translatée ou déformée",
    definition_courte=(
        "Entre mesures complètes de référence, géométrie des dates "
        "d'attaques d'une couche comparée à elle-même : translation "
        "uniforme (toutes les dates décalées du même nombre de ticks), "
        "déformation temporelle, ou support partiel. Les classes de "
        "translation conservent tous les décalages inter-couches "
        "conditionnels ; aucune identité de geste n'est affirmée."
    ),
    fichier="analysis/anamu_analysis/layer_translation.py",
    fonction="translation_contexts",
    ligne_min=155,
    sens_ecoute=(
        "À l'écoute : le même dessin d'attaques peut revenir décalé dans "
        "la mesure. Le trait mesure le décalage des dates, pas un "
        "glissement entendu ni une intention."
    ),
    formulation_type=(
        "« Dessin d'attaques d'une couche translaté de … ticks dans … "
        "chansons sur … » "
        "(layer_translation_context / rhythmic_context)"
    ),
)

_entree(
    "partial_layer_correspondence", "rhythmic_context",
    famille="rythme_metrique",
    nom_francais="correspondances partielles de dates entre couches",
    definition_courte=(
        "À l'intérieur de mesures complètes, appariements monotones "
        "optimaux entre groupes de dates de deux couches, bornés par un "
        "retard maximal explicite : arêtes possibles et arêtes forcées "
        "dans tous les optima sont distinguées. Un groupe de dates "
        "partagé n'apparie pas les notes d'accords individuellement ; ni "
        "synchronisation causale ni groove perçu ne sont inférés."
    ),
    fichier="analysis/anamu_analysis/partial_layer_timing.py",
    fonction="partial_layer_contexts",
    ligne_min=182,
    sens_ecoute=(
        "À l'écoute : certaines attaques de deux couches tombent "
        "ensemble ou presque, d'autres non. Le trait énumère les "
        "appariements possibles des dates, pas des gestes communs."
    ),
    formulation_type=(
        "« Dates partagées entre deux couches : … dates communes, … "
        "appariements possibles dans … chansons sur … » "
        "(partial_layer_correspondence / rhythmic_context)"
    ),
)

_entree(
    "ordered_layer_lag", "rhythmic_context",
    famille="rythme_metrique",
    nom_francais="retard ordonné entre couches appariées",
    definition_courte=(
        "Correspondance ordonnée conditionnelle entre les dates "
        "d'attaques de deux couches de même nombre de groupes : décalages "
        "signés date à date. Dates et multiplicités seulement — ni "
        "hauteurs, ni vélocités, ni identité de geste entre couches ne "
        "sont établies."
    ),
    fichier="analysis/anamu_analysis/interlayer_timing.py",
    fonction="interlayer_observations",
    ligne_min=57,
    sens_ecoute=(
        "À l'écoute : une couche peut arriver systématiquement un peu "
        "avant ou après une autre. Le trait mesure les écarts de dates "
        "encodées, pas un retard entendu entre interprètes."
    ),
    formulation_type=(
        "« Retard ordonné entre deux couches : décalages mesurés …, dans "
        "… chansons sur … » "
        "(ordered_layer_lag / rhythmic_context)"
    ),
)

_entree(
    "performance_timing_profile", "rhythmic_context",
    famille="rythme_metrique",
    nom_francais="profil temporel des attaques par rapport à une grille fine",
    definition_courte=(
        "Distribution des écarts entre dates d'attaques réelles et leur "
        "emplacement le plus proche sur une grille hypothétique en "
        "seizièmes, sans quantifier les événements. L'assignation au "
        "slot le plus proche est une correspondance géométrique, pas une "
        "notation intentionselle ; un slot partagé n'est pas une "
        "simultanéité, et les assignations ambiguës sont exclues des "
        "statistiques."
    ),
    fichier="analysis/anamu_analysis/performance_timing.py",
    fonction="performance_timing_observations",
    ligne_min=103,
    sens_ecoute=(
        "À l'écoute : des attaques légèrement en avance ou en retard sur "
        "la grille fine. Le trait mesure les écarts encodés, sans dire "
        "s'ils sont joués ainsi ni entendus comme tels."
    ),
    formulation_type=(
        "« Écarts médians des attaques à la grille en seizièmes : …, dans "
        "… chansons sur … (notation intentionnelle non établie) » "
        "(performance_timing_profile / rhythmic_context)"
    ),
)

_entree(
    "rhythmic_arrival_context", "rhythmic_context",
    famille="rythme_metrique",
    nom_francais="arrivée : frontière préparée ou continuation à la frontière",
    definition_courte=(
        "À une frontière de mesure, indices explicites d'arrivée ou de "
        "départ tardif : notes à la frontière issues d'une couche entrante, "
        "levées candidates, fenêtres de préparation (densité, espacements, "
        "inactivité de touche) avant la frontière. Les étiquettes restent "
        "des indices de dates encodées : aucune fonction de phrase ni "
        "d'anacrouse perçue n'est établie."
    ),
    fichier="analysis/anamu_analysis/arrival_relations.py",
    fonction="arrival_observations",
    ligne_min=50,
    sens_ecoute=(
        "À l'écoute : un moment où une couche entre ou où la texture "
        "avant la mesure se raréfie. Le trait décrit les fenêtres "
        "mesurées avant la frontière, pas une arrivée formelle entendue."
    ),
    formulation_type=(
        "« Frontière de mesure avec indices d'arrivée (couche entrante, "
        "fenêtre avant …) dans … chansons sur … » "
        "(rhythmic_arrival_context / rhythmic_context)"
    ),
)

_entree(
    "rhythmic_preparation_contrast", "rhythmic_context",
    famille="rythme_metrique",
    nom_francais="même continuation après des préparations différentes",
    definition_courte=(
        "Deux mesures de continuation identiques (mêmes commandes "
        "d'attaques, début sur la frontière) qui suivent des mesures de "
        "préparation différentes. La comparaison porte sur les profils "
        "d'attaques littéraux ; aucune fonction formelle de la préparation "
        "ni de la continuation n'est établie, et l'inactivité de touche "
        "n'est pas un silence acoustique."
    ),
    fichier="analysis/anamu_analysis/structural_rhythm.py",
    fonction="preparation_contrasts",
    ligne_min=51,
    sens_ecoute=(
        "À l'écoute : la même mesure qui revient après des abords "
        "différents — l'arrivée peut donc sonner différemment selon ce "
        "qui la précède. Le trait constate l'identité des dates, pas "
        "l'effet perçu."
    ),
    formulation_type=(
        "« Même mesure de continuation après des préparations "
        "différentes, dans … chansons sur … » "
        "(rhythmic_preparation_contrast / rhythmic_context)"
    ),
)

_entree(
    "rhythmic_transformed_preparation", "rhythmic_context",
    famille="rythme_metrique",
    nom_francais="préparation dont la continuation change de hauteur ou de dynamique",
    definition_courte=(
        "Même dessin de dates et de sources entre une préparation et sa "
        "continuation, mais hauteurs ou vélocités changées (les "
        "continuations exactes relèvent du détecteur voisin). La "
        "comparaison est limitée aux commandes encodées des fenêtres "
        "comparées ; aucune fonction ni intention n'est établie."
    ),
    fichier="analysis/anamu_analysis/arrival_relations.py",
    fonction="arrival_observations",
    ligne_min=50,
    sens_ecoute=(
        "À l'écoute : le même rythme revient avec d'autres notes ou "
        "d'autres forces. Le trait mesure ce qui change entre les deux "
        "passages, pas une variation entendue comme telle."
    ),
    formulation_type=(
        "« Même rythme de continuation, hauteurs ou vélocités "
        "changées, dans … chansons sur … » "
        "(rhythmic_transformed_preparation / rhythmic_context)"
    ),
)

_entree(
    "measure_period_recurrence", "rhythmic_context",
    famille="repetition_forme_mesuree",
    nom_francais="profil de mesure répété à période fixe",
    definition_courte=(
        "Runs de mesures complètes contiguës dont le profil d'attaques "
        "d'une couche (dates relatives, multiplicités) se répète à pas "
        "constant de 2, 3 ou 4 mesures. Une mesure d'ensemble vide "
        "interrompt le run ; la récurrence de mesures n'est pas une "
        "hypermesure perçue."
    ),
    fichier="analysis/anamu_analysis/structural_rhythm.py",
    fonction="recurring_measure_profiles",
    ligne_min=90,
    sens_ecoute=(
        "À l'écoute : le même dessin de mesure revient toutes les deux, "
        "trois ou quatre mesures. Le trait constate la répétition des "
        "dates encodées, sans nommer de cycle entendu."
    ),
    formulation_type=(
        "« Même profil de mesure répété toutes les … mesures, dans … "
        "chansons sur … » "
        "(measure_period_recurrence / rhythmic_context)"
    ),
)

_entree(
    "hypermetric_dynamic_recurrence", "rhythmic_context",
    famille="repetition_forme_mesuree",
    nom_francais="vecteurs de vélocités aux frontières répétés en cycle",
    definition_courte=(
        "Vecteurs de vélocités des attaques aux frontières de mesures qui "
        "se répètent avec une période de 2, 3 ou 4 mesures dans une même "
        "couche. La stricte supériorité sur les autres frontières "
        "comparables est publiée à part ; aucune comparaison entre "
        "instruments ni aucune hypermesure perçue n'est établie."
    ),
    fichier="analysis/anamu_analysis/hypermeter.py",
    fonction="hypermetric_observations",
    ligne_min=85,
    sens_ecoute=(
        "À l'écoute : les forces encodées aux débuts de mesures peuvent "
        "dessiner un cycle de deux, trois ou quatre mesures. Le trait ne "
        "prouve pas un temps fort supra-métrique entendu."
    ),
    formulation_type=(
        "« Cycle de forces encodées aux frontières de mesures (période "
        "… mesures), dans … chansons sur … » "
        "(hypermetric_dynamic_recurrence / rhythmic_context)"
    ),
)

_entree(
    "hypermetric_grouping_change", "rhythmic_context",
    famille="rythme_metrique",
    nom_francais="espacements entre occurrences de mesure qui changent",
    definition_courte=(
        "Distances littérales entre occurrences d'un même profil de "
        "mesure : une anomalie unique est distinguée d'un nouveau run à "
        "un autre pas. Le changement de groupement supra-métrique reste "
        "une lecture des dates encodées ; aucune mesure forte perçue "
        "n'est établie."
    ),
    fichier="analysis/anamu_analysis/hypermeter.py",
    fonction="hypermetric_observations",
    ligne_min=85,
    sens_ecoute=(
        "À l'écoute : le retour d'un profil de mesure peut se resserrer "
        "ou s'espacer après quelques cycles. Le trait mesure les pas "
        "encodés entre occurrences."
    ),
    formulation_type=(
        "« Pas entre occurrences de mesure changé (… mesures), dans … "
        "chansons sur … » "
        "(hypermetric_grouping_change / rhythmic_context)"
    ),
)

_entree(
    "hypermetric_competing_groupings", "rhythmic_context",
    famille="rythme_metrique",
    nom_francais="groupements supra-métriques concurrents sur mesures",
    definition_courte=(
        "Deux cycles de mesures soutenus (périodes 2, 3 ou 4) dont les "
        "phases ou périodes entrent en concurrence sur leur support "
        "observé commun, avec leurs indices de rencontre publiés. Aucun "
        "vainqueur n'est désigné et l'hypermesure perçue reste "
        "indéterminée."
    ),
    fichier="analysis/anamu_analysis/hypermeter.py",
    fonction="hypermetric_observations",
    ligne_min=85,
    sens_ecoute=(
        "À l'écoute : deux découpages possibles des mesures en groupes "
        "de deux, trois ou quatre. Le trait ne dit pas lequel est "
        "entendu."
    ),
    formulation_type=(
        "« Groupements de mesures concurrents (périodes … et …), dans "
        "… chansons sur … » "
        "(hypermetric_competing_groupings / rhythmic_context)"
    ),
)

_entree(
    "hypermetric_section_contrast", "rhythmic_context",
    famille="rythme_metrique",
    nom_francais="période de mesures différente entre sections séparées par des mesures vides",
    definition_courte=(
        "De part et d'autre d'une barrière de mesures vides (aucune "
        "attaque dans l'ensemble), le même profil soutient une période "
        "de mesures différente (période ou phase changée). Les mesures "
        "vides intermédiaires ne sont jamais comptées comme des "
        "événements de cycle observés."
    ),
    fichier="analysis/anamu_analysis/hypermeter.py",
    fonction="hypermetric_observations",
    ligne_min=85,
    sens_ecoute=(
        "À l'écoute : après un silence de mesures, le retour du même "
        "profil peut sembler regroupé autrement. Le trait compare les "
        "périodes encodées de chaque section."
    ),
    formulation_type=(
        "« Période de mesures différente après des mesures vides "
        "(… mesures avant, … après), dans … chansons sur … » "
        "(hypermetric_section_contrast / rhythmic_context)"
    ),
)

_entree(
    "two_measure_timeline", "rhythmic_context",
    famille="repetition_forme_mesuree",
    nom_francais="alternance de deux mesures répétée",
    definition_courte=(
        "Séquences maximales alternant deux profils de mesures (A B A B "
        "…) dans une couche, les deux origines de pairing possibles "
        "conservées. Un motif de deux mesures n'est ni un genre ni une "
        "frontière de phrase inférée ; la première mesure de la paire "
        "n'est pas désignée comme « temps fort »."
    ),
    fichier="analysis/anamu_analysis/pulse_projection.py",
    fonction="two_measure_timelines",
    ligne_min=98,
    sens_ecoute=(
        "À l'écoute : deux mesures qui alternent régulièrement. Le "
        "trait décrit l'alternance des dates encodées, sans la nommer "
        "groove, ostinato ni forme."
    ),
    formulation_type=(
        "« Alternance de deux mesures répétée au moins trois fois, "
        "dans … chansons sur … » "
        "(two_measure_timeline / rhythmic_context)"
    ),
)

_entree(
    "reference_layer_gap", "rhythmic_context",
    famille="repetition_forme_mesuree",
    nom_francais="couche absente entre deux passages identiques (projection non observée)",
    definition_courte=(
        "Une couche présente dans des mesures de référence disparaît "
        "pendant un intervalle borné pendant que d'autres couches "
        "restent invariantes, puis éventuellement revient à l'identique. "
        "Les événements projetés dans l'intervalle sont explicitement "
        "non observés et publiés comme tels ; aucun métronome intérieur "
        "n'est inféré."
    ),
    fichier="analysis/anamu_analysis/pulse_projection.py",
    fonction="reference_gaps",
    ligne_min=31,
    sens_ecoute=(
        "À l'écoute : une couche disparaît quelques mesures puis peut "
        "revenir. Le trait ne dit ni ce qui aurait continué pendant "
        "l'absence ni si l'absence s'entend comme un trou."
    ),
    formulation_type=(
        "« Couche absente entre deux passages identiques (événements "
        "projetés non observés), dans … chansons sur … » "
        "(reference_layer_gap / rhythmic_context)"
    ),
)

_entree(
    "reference_layer_change", "rhythmic_context",
    famille="rythme_metrique",
    nom_francais="dates relatives d'une couche changées à une frontière",
    definition_courte=(
        "Deux passages répétés d'une même couche dont les dates "
        "relatives d'attaques diffèrent à une frontière (décalage "
        "uniforme éventuel publié). Les événements projetés restent "
        "non observés ; aucune frontière de phrase ni aucun changement "
        "de phase perçu n'est établi."
    ),
    fichier="analysis/anamu_analysis/pulse_projection.py",
    fonction="reference_changes",
    ligne_min=69,
    sens_ecoute=(
        "À l'écoute : le même passage peut revenir avec ses attaques "
        "décalées dans la mesure. Le trait mesure le décalage des dates "
        "encodées."
    ),
    formulation_type=(
        "« Dates d'une couche changées à la frontière (décalage … "
        "ticks), dans … chansons sur … » "
        "(reference_layer_change / rhythmic_context)"
    ),
)

_entree(
    "local_spacing_contrast", "rhythmic_context",
    famille="rythme_metrique",
    nom_francais="espacements locaux contrastés entre notes répétées",
    definition_courte=(
        "Groupes de hauteurs répétés à la même phase métrique et sous "
        "horloge constante : comparaison des quatre axes mesurés de la "
        "note médiane (espacements avant/après en ticks et en durée "
        "physique, porte de touche, intervalle signé avant l'attaque "
        "suivante). Ni accents perçus ni arrangement environnant invariant "
        "ne sont établis."
    ),
    fichier="analysis/anamu_analysis/temporal_expression.py",
    fonction="spacing_contrasts",
    ligne_min=11,
    sens_ecoute=(
        "À l'écoute : le même petit groupe de notes peut être espacé "
        "différemment d'une occurrence à l'autre. Le trait mesure les "
        "espacements encodés, pas un rallentissement entendu."
    ),
    formulation_type=(
        "« Espacements différents pour le même groupe répété (avant "
        "… ticks, après … ticks), dans … chansons sur … » "
        "(local_spacing_contrast / rhythmic_context)"
    ),
)

_entree(
    "agogic_context_contrast", "rhythmic_context",
    famille="rythme_metrique",
    nom_francais="contraste d'espacements d'attaques à phase égale",
    definition_courte=(
        "Groupes de hauteurs répétés à la même phase métrique encodée : "
        "comparaison des contextes d'attaque complet (espacements "
        "voisins dans l'horloge, portes de touche, notes tenues, autres "
        "couches actives littérales). Fonction harmonique et articulation "
        "acoustique restent indéterminées ; ce n'est ni une preuve de "
        "rubato ni d'accent perçu."
    ),
    fichier="analysis/anamu_analysis/agogic_relations.py",
    fonction="agogic_observations",
    ligne_min=65,
    sens_ecoute=(
        "À l'écoute : le même groupe de notes à la même place dans la "
        "mesure peut être entouré d'espacements différents. Le trait "
        "compare les contextes encodés, pas une intention expressive."
    ),
    formulation_type=(
        "« Même groupe à la même phase, espacements contrastés (… "
        "secondes avant, … après), dans … chansons sur … » "
        "(agogic_context_contrast / rhythmic_context)"
    ),
)

_entree(
    "local_clock_placement_contrast", "rhythmic_context",
    famille="rythme_metrique",
    nom_francais="même groupe, durée totale égale mais placement différent",
    definition_courte=(
        "Groupes de hauteurs ordonnés répétés : même durée physique "
        "totale mais répartition différente entre l'effet de l'horloge "
        "déclarée et le placement des attaques à l'intérieur. La "
        "décomposition horloge/placement est publiée ; l'intention de "
        "rubato reste indéterminée."
    ),
    fichier="analysis/anamu_analysis/temporal_expression.py",
    fonction="local_clock_contrasts",
    ligne_min=199,
    sens_ecoute=(
        "À l'écoute : le même petit groupe peut occuper la même durée "
        "totale mais avec des attaques internes déplacées. Le trait "
        "décompose l'écart mesuré, sans prouver un geste expressif."
    ),
    formulation_type=(
        "« Même groupe, durée égale, placement interne changé (écart "
        "… ticks), dans … chansons sur … » "
        "(local_clock_placement_contrast / rhythmic_context)"
    ),
)

_entree(
    "declared_clock_trajectory", "rhythmic_context",
    famille="rythme_metrique",
    nom_francais="trajectoire dirigée des tempos déclarés",
    definition_courte=(
        "Suites maximales de changements de tempo déclaré dans le même "
        "sens (ralentissement ou accélération des valeurs déclarées), "
        "avec les points de tempo et le nombre de changements. Aucune "
        "courbe continue n'est établie entre les points déclarés."
    ),
    fichier="analysis/anamu_analysis/temporal_expression.py",
    fonction="clock_trajectories",
    ligne_min=218,
    sens_ecoute=(
        "À l'écoute : le tempo nominal peut monter ou descendre par "
        "paliers déclarés. Le trait ne prouve pas un accelerando ou un "
        "ritardando continu entendu."
    ),
    formulation_type=(
        "« Tempos déclarés en ralentissement/accélération par paliers "
        "(… changements), dans … chansons sur … » "
        "(declared_clock_trajectory / rhythmic_context)"
    ),
)

_entree(
    "attack_rate_contrast", "rhythmic_context",
    famille="densite",
    nom_francais="taux d'attaques contrasté entre fenêtres",
    definition_courte=(
        "Fenêtres actives comparées par couches : dates relatives "
        "identiques ou non, attaques et dates par noire et par seconde "
        "avant/après, rapports de taux publiés. Le taux d'attaques "
        "n'est pas un tactus inféré ; ni accent perçu, ni intention de "
        "rubato, ni fonction formelle ne sont établis."
    ),
    fichier="analysis/anamu_analysis/temporal_expression.py",
    fonction="temporal_expression_observations",
    ligne_min=131,
    sens_ecoute=(
        "À l'écoute : une fenêtre peut être plus ou moins dense en "
        "attaques qu'une fenêtre précédente. Le trait mesure les taux "
        "encodés par couche, pas une densité perçue."
    ),
    formulation_type=(
        "« Taux d'attaques contrasté entre fenêtres (… dates par noire "
        "avant, … après), dans … chansons sur … » "
        "(attack_rate_contrast / rhythmic_context)"
    ),
)

_entree(
    "multiscale_density_profile", "rhythmic_context",
    famille="densite",
    nom_francais="densité d'attaques à trois échelles (noire, mesure, quatre mesures)",
    definition_courte=(
        "Par région de mesure déclarée, profils de densité littérale aux "
        "échelles de la noire (unité nominale), de la mesure et de quatre "
        "mesures : attaques et dates distinctes par couche et par seconde, "
        "changements entre fenêtres adjacentes, fenêtres vides et mesures "
        "partielles conservées. Densité perçue, notation de subdivision et "
        "tactus restent indéterminés."
    ),
    fichier="analysis/anamu_analysis/density_relations.py",
    fonction="density_observations",
    ligne_min=89,
    sens_ecoute=(
        "À l'écoute : la texture peut s'alléger ou se densifier d'une "
        "mesure à l'autre. Le trait compte les attaques encodées à trois "
        "échelles, pas une densité entendue."
    ),
    formulation_type=(
        "« Densité d'attaques par mesure : … attaques par noire en "
        "médiane, changements entre mesures publiés, dans … chansons "
        "sur … » "
        "(multiscale_density_profile / rhythmic_context)"
    ),
)

# --- pulse_context (pulse_observations) ------------------------------------

_entree(
    "layer_pulse_relation", "pulse_context",
    famille="rythme_metrique",
    nom_francais="relation de pulsation entre deux couches dans une mesure",
    definition_courte=(
        "Profils de grille rythmique de deux couches dans la même mesure "
        "comparés (relation de pulsation, changement de distribution "
        "éventuel entre mesures de référence). Les couches sont des "
        "partitions source piste/canal (touche de batterie brute sur le "
        "canal 9 quand applicable) ; aucune identité d'instrument ni "
        "mètre perçu n'est établi."
    ),
    fichier="analysis/anamu_analysis/pulse_observations.py",
    fonction="pulse_observations",
    ligne_min=17,
    sens_ecoute=(
        "À l'écoute : deux couches peuvent partager la même grille "
        "d'attaques ou s'y opposer dans la mesure. Le trait compare les "
        "dates encodées, pas un couplage entendu."
    ),
    formulation_type=(
        "« Relation de pulsation entre deux couches dans la mesure : "
        "…, dans … chansons sur … » "
        "(layer_pulse_relation / pulse_context)"
    ),
)

_entree(
    "cross_boundary_pulse", "pulse_context",
    famille="rythme_metrique",
    nom_francais="pulsation régulière traversant une frontière de mesure",
    definition_courte=(
        "Suite régulière de dates d'attaques qui traverse une frontière "
        "de mesure par rapport à l'ancre métrique déclarée, ou relations "
        "concurrentes de deux cycles sur leur recouvrement observé. Ni "
        "mètre perçu, ni phase intentionnelle ou réduction, ni "
        "identification stylistique ne sont établis."
    ),
    fichier="analysis/anamu_analysis/pulse_observations.py",
    fonction="pulse_observations",
    ligne_min=17,
    sens_ecoute=(
        "À l'écoute : des attaques à intervalles égaux qui continuent "
        "au-delà de la barre de mesure. Le trait ne prouve pas une "
        "pulsation continue entendue à travers la frontière."
    ),
    formulation_type=(
        "« Suite régulière traversant la frontière de mesure (période "
        "… ticks), dans … chansons sur … » "
        "(cross_boundary_pulse / pulse_context)"
    ),
)


# ---------------------------------------------------------------------------
# Inventaire
# ---------------------------------------------------------------------------

def _charger_projections_v2(path: Path) -> dict:
    data = json.loads(path.read_text(encoding="utf-8"))
    couples: Counter = Counter()
    traits_par_couple: Counter = Counter()
    n_proj = 0
    for proj in data.get("projections") or []:
        if not isinstance(proj, dict):
            continue
        n_proj += 1
        for e in proj.get("effectifs_par_kind_detecteur") or []:
            if isinstance(e, dict) and e.get("kind") and e.get("detector"):
                cle = (str(e["kind"]), str(e["detector"]))
                couples[cle] += 1
                traits_par_couple[cle] += int(e.get("count") or 0)
    return {
        "n_projections": n_proj,
        "refus_nommes": len(data.get("refus_nommes") or []),
        "couples": dict(couples),
        "traits_par_couple": dict(traits_par_couple),
        "schema": data.get("schema"),
    }


def _charger_projections_v1(path: Path) -> dict:
    """Concepts/claim/vocal par couple depuis les facettes v1 (si absent : {})."""
    if not path.is_file():
        return {"n_projections": 0, "par_couple": {}}
    data = json.loads(path.read_text(encoding="utf-8"))
    par_couple: dict[tuple[str, str], dict] = {}
    n_proj = 0
    for proj in data.get("projections") or []:
        if not isinstance(proj, dict):
            continue
        n_proj += 1
        summary = proj.get("traits_summary") or {}
        for f in summary.get("facettes_par_kind_detecteur") or []:
            if not isinstance(f, dict) or not f.get("kind") or not f.get("detector"):
                continue
            cle = (str(f["kind"]), str(f["detector"]))
            slot = par_couple.setdefault(cle, {
                "chansons": 0, "concepts": set(), "vocal_dependent": False,
                "claim_levels": set(),
            })
            slot["chansons"] += 1
            slot["concepts"].update(str(c) for c in (f.get("concept_ids") or []))
            if bool(f.get("vocal_dependent")):
                slot["vocal_dependent"] = True
            slot["claim_levels"].update(str(c) for c in (f.get("claim_levels") or []))
    return {"n_projections": n_proj, "par_couple": par_couple}


def _verifier_citation(cit, cle) -> list[str]:
    """Contrôle borné d'une citation_source : fichier et fonction relus."""
    ecarts = []
    if not isinstance(cit, dict):
        return [f"{cle}: citation_source absente"]
    path = REPO / str(cit.get("fichier") or "")
    if not path.is_file():
        ecarts.append(f"{cle}: fichier cité absent {cit.get('fichier')}")
        return ecarts
    texte = path.read_text(encoding="utf-8", errors="ignore")
    if f"def {cit.get('fonction')}(" not in texte:
        ecarts.append(
            f"{cle}: fonction {cit.get('fonction')} introuvable dans "
            f"{cit.get('fichier')}")
    try:
        ligne = int(cit.get("ligne_min"))
    except (TypeError, ValueError):
        ecarts.append(f"{cle}: ligne_min illisible")
    else:
        if not (1 <= ligne <= len(texte.splitlines())):
            ecarts.append(f"{cle}: ligne_min hors fichier")
    return ecarts


def _verifier_citations() -> list[str]:
    """Contrôle borné : chaque fichier cité existe et définit la fonction."""
    ecarts = []
    for cle, e in sorted(LEXIQUE.items()):
        cit = e["citation_source"]
        path = REPO / cit["fichier"]
        if not path.is_file():
            ecarts.append(f"{cle}: fichier cité absent {cit['fichier']}")
            continue
        texte = path.read_text(encoding="utf-8", errors="ignore")
        if f"def {cit['fonction']}(" not in texte:
            ecarts.append(
                f"{cle}: fonction {cit['fonction']} introuvable dans "
                f"{cit['fichier']}")
        if not (1 <= int(cit["ligne_min"]) <= len(texte.splitlines())):
            ecarts.append(f"{cle}: ligne_min hors fichier")
    return ecarts


def construire_inventaire(v2_path: Path = DEFAULT_V2,
                          v1_path: Path = DEFAULT_V1,
                          schema_path: Path = SCHEMA_PATH) -> tuple[dict, list[str]]:
    """Construit l'inventaire fermé et retourne (document, écarts nommés)."""
    schema_doc = json.loads(schema_path.read_text(encoding="utf-8"))
    familles = tuple(schema_doc.get("familles_fermees") or FAMILLES_FERMEES)
    v2 = _charger_projections_v2(v2_path)
    v1 = _charger_projections_v1(v1_path)

    couples_v2 = set(v2["couples"])
    couples_v1 = set(v1["par_couple"])
    couples_exposes = couples_v2 | couples_v1
    couples_lexique = set(LEXIQUE)

    ecarts: list[str] = []
    orphelins = sorted(couples_exposes - couples_lexique)
    superflus = sorted(couples_lexique - couples_exposes)
    for cle in orphelins:
        ecarts.append(f"couple exposé sans entrée ni repli: {cle[0]} / {cle[1]}")
    for cle in superflus:
        ecarts.append(f"entrée de lexique sans couple exposé: {cle[0]} / {cle[1]}")
    if len(couples_lexique) != len(LEXIQUE):
        ecarts.append("doublon de couple dans le lexique")
    ecarts.extend(_verifier_citations())

    entrees = []
    par_famille: Counter = Counter()
    for cle in sorted(couples_exposes):
        base = dict(LEXIQUE.get(cle) or {})
        if not base:
            continue
        kind, detector = cle
        slot1 = v1["par_couple"].get(cle) or {}
        entree = {
            "kind": kind,
            "detector": detector,
            "concepts": sorted(slot1.get("concepts") or []),
            "famille": base["famille"],
            "mode": base["mode"],
            "nom_francais": base["nom_francais"],
            "definition_courte": base["definition_courte"],
            "citation_source": base["citation_source"],
            "sens_ecoute": base["sens_ecoute"],
            "formulation_type": base["formulation_type"],
            "effectifs_lot": {
                "chansons_v2": int(v2["couples"].get(cle, 0)),
                "chansons_v1": int(slot1.get("chansons", 0)),
                "traits_v2_total": int(v2["traits_par_couple"].get(cle, 0)),
            },
            "vocal_dependent": bool(slot1.get("vocal_dependent", False)),
        }
        if base["mode"] == "repli_nom_technique":
            entree["repli"] = base["repli"]
        # contrôles du schéma par entrée
        if entree["famille"] not in familles:
            ecarts.append(f"{cle}: famille hors liste fermée: {entree['famille']}")
        for champ in ("nom_francais", "definition_courte", "sens_ecoute",
                      "formulation_type"):
            if not str(entree.get(champ) or "").strip():
                ecarts.append(f"{cle}: champ vide {champ}")
        if entree["mode"] == "repli_nom_technique":
            repli = entree.get("repli") or {}
            if repli.get("nom_technique_conserve") != f"{kind} / {detector}":
                ecarts.append(f"{cle}: repli.nom_technique_conserve incorrect")
            if not str(repli.get("limite_ecrite") or "").strip():
                ecarts.append(f"{cle}: repli.limite_ecrite vide")
        elif entree["mode"] == "traduit":
            if "repli" in entree:
                ecarts.append(f"{cle}: repli présent en mode traduit")
        else:
            ecarts.append(f"{cle}: mode hors enum: {entree['mode']}")
        par_famille[entree["famille"]] += 1
        entrees.append(entree)

    document = {
        "schema": "anamu-pop-lexique-inventaire/v1",
        "tache": "r59-lexique-schema-inventaire",
        "statut": "inventaire fermé" if not ecarts else "inventaire_non_clos",
        "sources": {
            "projections_v2": "corpus/pop/lot100/projections-v2.json",
            "projections_v2_schema": v2.get("schema"),
            "projections_v2_n": v2["n_projections"],
            "projections_v2_refus_nommes": v2["refus_nommes"],
            "projections_v1": "corpus/pop/lot100/projections.json",
            "projections_v1_n": v1["n_projections"],
            "lookup": "analysis/anamu/pop_lookup.py + analysis/anamu/trait_index.py",
            "schema_lexique": "corpus/pop/lexique/schema.json",
        },
        "compte_total_couples_exposes": len(couples_exposes),
        "compte_couples_v2": len(couples_v2),
        "compte_couples_v1": len(couples_v1),
        "compte_entrees_traduites": sum(
            1 for e in entrees if e["mode"] == "traduit"),
        "compte_replis_nommes": sum(
            1 for e in entrees if e["mode"] == "repli_nom_technique"),
        "compte_par_famille": {f: par_famille.get(f, 0) for f in familles},
        "couverture": {
            "exposes_sans_entree_ni_repli": len(orphelins),
            "orphelins": [f"{k} / {d}" for k, d in orphelins],
            "entrees_sans_couple_expose": len(superflus),
            "superflues": [f"{k} / {d}" for k, d in superflus],
            "criteres_sortie": "0 exposé sans entrée ni repli nommé",
        },
        "limites": [
            "Inventaire fermé sur le lot committé (96 projections v2 / 99 v1) : tout nouveau couple (kind, detector) apparaissant dans de futures projections doit recevoir une entrée (ou un repli nommé) avant traductions du chantier 59.",
            "Les concepts sont publiés depuis la v1 (v2 ne les porte pas) ; le lookup courant lit la v1 par défaut (projections.json) et accepte tout chemin — les couples v1 et v2 du lot sont identiques (44/44).",
            "vocal_dependent vaut false pour les 44 couples du lot committé ; la limite vocale du lookup principal reste applicable dès qu'un couple vocal_dependent paraît.",
            "Aucune entrée ne prouve une perception, une voix chantée, une batterie effective ou une fonction formelle : les formulations-types restent bornées par les limites relues dans le code.",
        ],
        "entrees": entrees,
    }
    return document, ecarts


# ---------------------------------------------------------------------------
# Vérification d'un lexique de famille (--check)
#
# Union des trois contrats committés, sans en écarter aucun :
# - famille à couples exposés ou à zéro couple avec facettes nommées
#   séparément (hauteur-harmonie.json : ``entrees`` = couples,
#   ``facettes_v2_nommes`` = facettes v2 à effectifs recomptés) ;
# - famille à zéro couple dont les facettes v2 vivent dans ``entrees``
#   (basse.json : entrées ``facette`` sans kind/detector, couverture
#   ``patron_basse.*`` dans les projections v2 committées) ;
# - famille à couples exposés mono-famille déclarée par
#   ``compte_par_famille`` à une clé, relecteur attesté au niveau du
#   document quand les entrées n'ont pas de champ ``relecteur`` propre
#   (rythme-metrique.json).
# ``_verifier_citation`` (côté hauteur), ``verifier_fichier_lexique``
# (côté basse) et le contrôle mono-famille de ``compte_par_famille``
# (côté rythme) sont conservés ; ``verifier_lexique_famille`` les compose.
# ---------------------------------------------------------------------------

def _compter_facettes_v2(v2_path: Path = DEFAULT_V2) -> dict:
    """Effectifs recomptés des facettes v2 de hauteur dans le lot committé."""
    data = json.loads(v2_path.read_text(encoding="utf-8"))
    projs = [p for p in (data.get("projections") or []) if isinstance(p, dict)]
    tonalite = degres = etendues = canaux = 0
    basse_par_signature = basse_partition = 0
    for p in projs:
        t = p.get("tonalite_mode")
        if isinstance(t, dict) and "tonic_pc" in t:
            tonalite += 1
        if isinstance(p.get("degres_distincts"), list):
            degres += 1
        lst = p.get("etendues_hauteurs_par_canal") or []
        if lst:
            etendues += 1
            canaux += len(lst)
        pb = p.get("patron_basse")
        if isinstance(pb, dict):
            if "par_signature" in pb:
                basse_par_signature += 1
            if "partition_basse_selectionnee" in pb:
                basse_partition += 1
    return {
        "total": len(projs),
        "tonalite_mode": tonalite,
        "degres_distincts": degres,
        "etendues_hauteurs_par_canal": etendues,
        "canaux_etendues": canaux,
        "patron_basse.par_signature": basse_par_signature,
        "patron_basse.partition_basse_selectionnee": basse_partition,
    }


def _controler_entree_lexique(entree, cle, famille, ecarts,
                              relecteur_famille=""):
    if entree.get("famille") != famille:
        ecarts.append(f"{cle}: famille {entree.get('famille')!r} != {famille}")
    for champ in ("nom_francais", "definition_courte", "sens_ecoute",
                  "formulation_type"):
        if not str(entree.get(champ) or "").strip():
            ecarts.append(f"{cle}: champ vide {champ}")
    for champ in ("definition_courte", "sens_ecoute", "formulation_type",
                  "nom_francais"):
        texte = str(entree.get(champ) or "")
        if "%" in texte:
            ecarts.append(f"{cle}: pourcentage dans {champ} (effectif k/N requis)")
        if "couplet" in texte.lower() or "refrain" in texte.lower():
            ecarts.append(f"{cle}: fonction de forme nommée dans {champ}")
    formulation = str(entree.get("formulation_type") or "")
    if "chansons sur" not in formulation and "chanson sur" not in formulation:
        ecarts.append(f"{cle}: formulation sans effectif humain k/N")
    ecarts.extend(_verifier_citation(entree.get("citation_source"), cle))
    if not str(entree.get("relecteur") or relecteur_famille or "").strip():
        ecarts.append(f"{cle}: relecteur absent")
    if entree.get("mode") == "repli_nom_technique":
        repli = entree.get("repli") or {}
        if not str(repli.get("limite_ecrite") or "").strip():
            ecarts.append(f"{cle}: repli sans limite_ecrite")
    elif entree.get("mode") == "traduit":
        if "repli" in entree:
            ecarts.append(f"{cle}: repli présent en mode traduit")
    else:
        ecarts.append(f"{cle}: mode hors enum fermée: {entree.get('mode')}")
    if entree.get("vocal_dependent"):
        bloc = (str(entree.get("definition_courte") or "") + " "
                + str(entree.get("sens_ecoute") or ""))
        if "partie chantée non validée" not in bloc:
            ecarts.append(f"{cle}: trait vocal sans limite "
                          "« partie chantée non validée »")


def verifier_lexique_famille(path: Path, inventaire_path: Path,
                             v2_path: Path = DEFAULT_V2):
    """Contrôle borné d'un lexique de famille contre l'inventaire fermé.

    Compose les trois contrats committés : couples exposés de la famille
    couverts par ``entrees`` (ou repli nommé), facettes v2 nommées
    séparément recomptées (``facettes_v2_nommes``), et — pour une famille
    à zéro couple dont les facettes v2 vivent dans ``entrees`` sans
    kind/detector (basse) — couverture de ces facettes dans les
    projections v2 committées. Les contrôles d'entrée des trois côtés
    (citation relue, relecteur nommé par entrée ou attesté au niveau du
    document, formulations en unités humaines, limites vocales,
    mono-famille de ``compte_par_famille`` quand il est déclaré) sont
    tous appliqués.
    """
    doc = json.loads(path.read_text(encoding="utf-8"))
    inventaire = json.loads(inventaire_path.read_text(encoding="utf-8"))
    ecarts: list[str] = []
    famille = doc.get("famille")
    if famille not in FAMILLES_FERMEES:
        ecarts.append(f"famille hors liste fermée: {famille!r}")
        famille = ""
    if doc.get("compte_par_famille") is not None:
        cles_familles = set(doc.get("compte_par_famille") or {})
        if cles_familles != {famille}:
            ecarts.append(
                "lexique mono-famille requis (compte_par_famille à une "
                f"clé = famille du document): {sorted(cles_familles)}")
    relecteur_famille = str(doc.get("relecteur") or "")
    attendus = {
        (e["kind"], e["detector"])
        for e in (inventaire.get("entrees") or [])
        if e.get("famille") == famille
    }
    entrees = doc.get("entrees") or []
    presents: list[tuple] = []
    vues_couples: set = set()
    vues_facettes: set = set()
    for e in entrees:
        if not isinstance(e, dict):
            ecarts.append("entrée de couple non-objet")
            continue
        if e.get("kind"):
            cle = (str(e.get("kind") or ""), str(e.get("detector") or ""))
            presents.append(cle)
            if not cle[1]:
                ecarts.append("entrée de couple sans kind/detector")
                continue
            if cle in vues_couples:
                ecarts.append(f"{cle}: doublon de couple")
            vues_couples.add(cle)
            _controler_entree_lexique(e, cle, famille, ecarts,
                                      relecteur_famille)
            if e.get("mode") == "repli_nom_technique":
                if (e.get("repli") or {}).get("nom_technique_conserve") != \
                        f"{cle[0]} / {cle[1]}":
                    ecarts.append(f"{cle}: repli.nom_technique_conserve incorrect")
        elif e.get("facette"):
            cle = str(e.get("facette"))
            if cle in vues_facettes:
                ecarts.append(f"{cle}: doublon de facette")
            vues_facettes.add(cle)
            _controler_entree_lexique(e, cle, famille, ecarts,
                                      relecteur_famille)
        else:
            ecarts.append("entrée de couple sans kind/detector ni facette")
    for cle in sorted(attendus - set(presents)):
        ecarts.append(f"couple exposé de la famille sans entrée ni repli: {cle}")
    for cle in sorted(set(presents) - attendus):
        ecarts.append(f"entrée sans couple exposé de la famille: {cle}")
    # Facettes v2 nommées séparément (pas des couples kind/detector).
    effectifs = _compter_facettes_v2(v2_path)
    facettes = doc.get("facettes_v2_nommes") or []
    for f in facettes:
        nom = str(f.get("facette") or "?")
        _controler_entree_lexique(f, nom, famille, ecarts,
                                  relecteur_famille)
        lot = f.get("effectifs_lot") or {}
        attendu = effectifs.get(nom)
        if attendu is None:
            ecarts.append(f"{nom}: facette v2 inconnue du recompte")
        elif lot.get("chansons_portees") != attendu or \
                lot.get("chansons_total") != effectifs["total"]:
            ecarts.append(
                f"{nom}: effectifs_lot {lot.get('chansons_portees')}/"
                f"{lot.get('chansons_total')} != recompte v2 "
                f"{attendu}/{effectifs['total']}")
    # Familles à zéro couple : facettes v2 déclarées dans ``entrees``
    # (basse : patron_basse.*) présentes dans les projections v2 committées.
    if famille == "basse":
        presentes_basse = {e.get("facette") for e in entrees
                           if isinstance(e, dict)}
        for fac in ("patron_basse.par_signature",
                    "patron_basse.partition_basse_selectionnee"):
            if fac not in presentes_basse:
                ecarts.append(f"facette v2 basse non couverte: {fac}")
            elif effectifs.get(fac) != effectifs["total"]:
                ecarts.append(
                    f"{fac}: structure patron_basse absente de "
                    f"{effectifs['total'] - (effectifs.get(fac) or 0)} "
                    f"projection(s) sur {effectifs['total']}")
    resume = {
        "schema": doc.get("schema"),
        "famille": famille,
        "statut": "conforme" if not ecarts else "non_conforme",
        "couples_exposes_famille": len(attendus),
        "entrees_couples": sum(1 for e in entrees
                               if isinstance(e, dict) and e.get("kind")),
        "entrees_facettes": len(vues_facettes),
        "facettes_v2_nommes": len(facettes),
        "effectifs_v2_recomptes": effectifs,
        "fichier": str(path),
        "ecarts": ecarts,
    }
    return resume, ecarts


def verifier_fichier_lexique(path: Path) -> list[str]:
    """Contrôle borné d'un fichier de lexique de famille (mode --check).

    Schéma d'entrée (champs requis, famille fermée, mode/repli, citation
    existante et fonction présente), relecteur nommé, formulations avec
    effectifs humains, absence de pourcentage nu, et couverture : chaque
    couple exposé de la famille dans l'inventaire fermé a une entrée ou un
    repli nommé ; pour une famille à zéro couple (basse : facette v2
    patron_basse hors couples de traits), chaque facette déclarée couverte
    doit figurer dans les projections v2 committées avec la même structure.

    Conservée du côté basse de la fusion : délégue au contrôle unifié
    ``verifier_lexique_famille`` (mêmes contrôles) et rend ses écarts.
    """
    _resume, ecarts = verifier_lexique_famille(
        path, REPO / "corpus/pop/lexique/inventaire.json")
    return ecarts


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        prog="pop_lexique",
        description="Inventaire fermé des détecteurs du lookup pop (chantier 59).")
    parser.add_argument("--inventaire", action="store_true",
                        help="Générer l'inventaire fermé des couples exposés")
    parser.add_argument("--check", type=Path,
                        help="Vérifier un lexique de famille committé "
                             "(schéma, couverture fermée et facettes v2 "
                             "recomptées ; sortie bornée)")
    parser.add_argument("--out", type=Path,
                        help="Fichier inventaire.json à écrire (--inventaire)")
    parser.add_argument("--inventaire-file", type=Path,
                        default=REPO / "corpus/pop/lexique/inventaire.json",
                        help="Inventaire fermé lu par --check")
    parser.add_argument("--projections-v2", type=Path, default=DEFAULT_V2)
    parser.add_argument("--projections-v1", type=Path, default=DEFAULT_V1)
    args = parser.parse_args(argv)
    if args.check is not None:
        try:
            resume, ecarts = verifier_lexique_famille(
                args.check, args.inventaire_file, args.projections_v2)
        except (OSError, ValueError, json.JSONDecodeError) as exc:
            print(f"REFUS lexique illisible: {type(exc).__name__}: {exc}")
            return 1
        print(json.dumps(resume, ensure_ascii=False, indent=2))
        if ecarts:
            print("ÉCARTS (lexique non conforme):")
            for e in ecarts:
                print(f"  - {e}")
            return 1
        return 0
    if not args.inventaire or args.out is None:
        parser.error("--inventaire et --out sont requis hors --check")
    try:
        document, ecarts = construire_inventaire(
            args.projections_v2, args.projections_v1)
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"REFUS inventaire illisible: {type(exc).__name__}: {exc}")
        return 1
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(
        json.dumps(document, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")
    resume = {
        "schema": document["schema"],
        "statut": document["statut"],
        "compte_total_couples_exposes":
            document["compte_total_couples_exposes"],
        "compte_entrees_traduites": document["compte_entrees_traduites"],
        "compte_replis_nommes": document["compte_replis_nommes"],
        "compte_par_famille": document["compte_par_famille"],
        "exposes_sans_entree_ni_repli":
            document["couverture"]["exposes_sans_entree_ni_repli"],
        "out": str(args.out),
        "octets": args.out.stat().st_size,
    }
    print(json.dumps(resume, ensure_ascii=False, indent=2))
    if ecarts:
        print("ÉCARTS (inventaire non clos):")
        for e in ecarts:
            print(f"  - {e}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
