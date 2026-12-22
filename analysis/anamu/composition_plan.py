"""Plan compositionnel typé depuis Intent + traits retenus (r32, chantier 41).

Transformer un ``Intent`` (:mod:`anamu.composition_intent`) et les traits
retenus par la recherche du chantier 41 (:mod:`anamu.trait_index`, résultat
``search``) en un plan exécutable par les opérateurs du noyau : sections,
trajectoire harmonique et cadences, cellules/motifs et transformations,
rythme/métrique déclaré, texture et rôles instrumentaux déclarés,
contraintes, préférences et verrouillages.

Aucune règle musicale n'est dupliquée ici :

- en majeur/mineur, les étiquettes sont réalisées et relues par
  ``harmony.chords.realize``, la progression et ses cadences par
  ``harmony.progression.analyze``, les prédominantes par
  ``harmony.functions.predominant_candidates``, une chaîne de dominantes
  appliquées par ``rootmotion.compose.compose_dominant_chain``, et
  l'harmonisation d'un document verrouillé par
  ``application.harmonization.harmonization_document_proposals`` ;
- en mode modal (dorien, phrygien, lydien, mixolydien, locrien), les degrés
  et qualités viennent de ``tonal.degrees``, la réalisation de
  ``tonal.function.realize_roman``, la lecture de ``tonal.journey`` et le
  verdict de cadence de ``domains.harmony.cadences.classify_cadence``.

Le planificateur ne fait que *choisir des paramètres* (forme issue de
l'Intent, cadence finale demandée, nombre de mesures déclaré, rythme
harmonique déclaré) et les soumettre aux évaluateurs ci-dessus. Un
paramètre LLM éventuel n'est accepté que s'il appartient à la liste blanche
``PARAMETER_SPECS`` (aucune note) ; tout paramètre hors liste, hors bornes
ou touchant un champ verrouillé est rejeté avec motif et consigné.

Chaque décision du plan cite sa source : un trait retenu (``trait_id``,
``piece_id``, empreintes), un champ de l'Intent, un verrouillage, un
  paramètre accepté ou un défaut explicite du planificateur. Un plan
incompatible avec un verrou ou une contrainte stricte reconnue est
``status="conflicted"`` et ``executable=False`` : il est sérialisable pour
relecture, jamais applicable silencieusement.

Consommation du vocabulaire r47 (chantier 47, ``anamu.composition_vocabulary``)
: par défaut (r48, ``vocabulary=None``), le registre versionné du dépôt est
chargé ; chaque emplacement n'est libellé ``vocabulary`` que si une
combinatoire prouvée gouverne son choix : adjacence prédominant→dominant
et continuation dominante pré-terminale (``schema_predominant_dominante``,
concepts ``harmony.predominant_path`` / ``harmony.dominant_continuation``),
ou queue de cadence aux articulations (``cadence_schema_arrivee``,
``harmony.cadential_arrival_shape`` / ``form.cadential_trajectory``), la
forme finale restant soumise comme avant à l'évaluateur de cadence du
domaine. Depuis r49 (registre étendu ``/2`` consommé par défaut), le
corps entier des sections est composé en cycles fonctionnels répétés
tonique→prédominant→dominante (ancres toniques génériques nommées,
paires prédominant→dominante enchaînées par le schéma prouvé, queue de
cadence aux articulations) : chaque emplacement du corps porte sa
combinatoire gouvernante nommée ou son motif ``generic_unproven`` publié,
et ``instanciation_hv.corps_par_position`` cite par position les unités
instanciées (étiquette gouvernée, collection verticale de la sonorité,
position groupée/hiérarchie métrique du créneau, récurrence de période
harmonique — unités étendues r49 comprises, citations vérifiables au
registre). ``chord_label_fill`` ∈ {``vocabulary_prouve``,
``mixte_<n>_generic_unproven``, ``generic_unproven``}. Chaque section cite
ses unités choisies (``concept_id`` + ``evidence_ref`` vérifiables au
garde-fou ``r47_plan_guard``). Le cycle générique historique
(``_fill_labels``) ne sert plus que de repli explicite nommé
(``generic_fallback_explicit`` journalisé : paramètre explicite forcé ou
registre par défaut illisible motivé) : tout emplacement qu'il remplit est
libellé ``generic_unproven`` dans la section, le journal de décisions et le
rapport de trajectoire — jamais présenté comme choix prouvé, jamais de plan
générique silencieux. Un vocabulaire explicite illisible/invalide ou une
unité inconnue/hypothèse demandée explicitement est refusée nommément
(``PlanRejected``, inchangé r47). Les motifs issus de ``trait_index``
restent ``declare_only`` (la génération ne les réalise pas comme matériau) :
aucun statut ``realise`` n'est émis par le planificateur, et un motif sans
unité prouvée correspondante au vocabulaire est ``refuse_nom`` ou libellé
hypothèse, jamais promu.

Depuis r50 (chantier 50, promotion totale), le corps entier consomme en plus
les unités prouvées r50 : l'ancre tonique de cycle suivant une dominante
gouvernée est libellée ``vocabulary`` sous
``r49_continuation_retour_contextuels`` (``form.harmonic_return_context`` /
``memory.relational_continuation`` — retour harmonique en contexte,
combinatoire ``retour_dominante_tonique``) ; les changements de métrique
intra-section déclarés (calendrier ``meter_at_slot``) citent
``r50_rythme_swing_subdivisions_ticks`` (``rhythm.metric_grouping_change`` /
``rhythm.encoded_grouping``) et ``r50_horloge_metrique_ticks``
(``rhythm.metric_clock_relation``) par position, les dates de silence fin
(``silences_dates``) citent ``grille_notation_metrique`` +
``r50_grille_notation_alignement_temoin`` (``rhythm.notated_grid``), les
rôles alternés/solos par patron de section citent
``r50_echanges_reciproques_alternance_prouvee``
(``orchestration.reciprocal_exchange``, jamais un rôle soliste nommé), et les
gabarits modernes annoncés sont publiés comme équivalences nommées de premier
rang (``gabarit_annonce`` : forme chanson non prouvée r50, jamais promue
section détectée). Signature conservée, aucun champ Intent nouveau, LLM
cantonné à l'Intent validé et à la liste blanche de paramètres.

Depuis r51 (chantier 51), le paramètre de plan ``genre_body_template``
(instancié par position sur les sections de l'Intent, jamais de notes,
jamais une forme détectée) branche les unités prouvées et les gabarits
nommés sur le corps entier : ``moderne_chanson`` nomme intro/couplet/
refrain/bridge sur les sections déclarées et exige un solo écrit nommé
(``solo`` : partie soliste seule sur >= 4 mesures, autres parties en
silence vérifié ou accompagnement nommé par la figuration déclarée) ;
``sonate_classique`` nomme exposition (thèmes en régions tonique puis
dominante distincte), développement motivique et réexposition reprise en
tonique, thèmes construits depuis les unités prouvées motif/phrase/
cadence/région citées par position. Samba/rock restent sans preuve
(extension_r50) : refus nommés, jamais promus par analogie canal 9. Le
taux ``generic_unproven`` hors queue de cadence citée est publié par
section et pour la pièce (``genre_body_template_piece``), sans relabeling.

Contraintes strictes reconnues mécaniquement (documentées, jamais étendues
en silence) : cadence exigée/interdite nommée dans ``Intent.constraints``
et accord interdit sous les formes ``accord X interdit``,
``interdire/exclure/sans l'accord X``, ``pas de X``. Tout autre texte libre
de contrainte est conservé verbatim comme préférence non interprétée.
"""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass, field
from fractions import Fraction
from typing import Any, Mapping, Optional, Sequence

PLAN_SCHEMA_VERSION = "anamu.composition-plan/1"

# Formes de l'Intent -> séquence de sections déclarées (clé, rôle, clôture).
# La clôture des sections non finales est un paramètre déclaré du plan ;
# seule la clôture finale est soumise à l'évaluateur de cadence, et toute
# section est relue par le même évaluateur.
FORM_SECTIONS: dict[str, tuple[tuple[str, str, str], ...]] = {
    "aba": (("A", "exposition", "open"), ("B", "developpement", "middle"), ("A", "reprise", "final")),
    "aaba": (("A", "theme", "open"), ("A2", "improvisation", "middle"), ("B", "pont", "middle"), ("A", "reprise", "final")),
    "binary": (("A", "exposition", "open"), ("B", "developpement", "final")),
    "free": (("A", "sequence_libre", "final"),),
    "fugue": (("exposition", "sujet", "open"), ("episode", "divertissement", "middle"), ("reexposition", "retour", "final")),
    "minuet": (("menuet", "exposition", "open"), ("trio", "developpement", "middle"), ("menuet", "reprise", "final")),
    "rondo": (("refrain", "refrain", "open"), ("episode-1", "episode", "middle"), ("refrain", "refrain", "open"), ("episode-2", "episode", "middle"), ("refrain", "refrain", "final")),
    "song": (("intro", "intro", "open"), ("couplet", "couplet", "middle"), ("refrain", "refrain", "middle"), ("bridge", "pont", "middle"), ("refrain", "refrain", "final")),
    # r53 : forme contemporaine alternative complète (6 sections nommées
    # intro/couplet/refrain/bridge/solo/outro). Additif : les anciennes
    # formes restent disponibles (gabarit classique song inchangé).
    "song_alternative": (("intro", "intro", "open"), ("couplet", "couplet", "middle"),
                         ("refrain", "refrain", "middle"), ("bridge", "pont", "middle"),
                         ("solo", "solo", "middle"), ("outro", "outro", "final")),
    "sonata": (("exposition", "exposition", "open"), ("developpement", "developpement", "middle"), ("reexposition", "reprise", "final")),
    "strophic": (("couplet-1", "couplet", "middle"), ("couplet-2", "couplet", "middle"), ("couplet-3", "couplet", "final")),
    "ternary": (("A", "exposition", "open"), ("B", "developpement", "middle"), ("A", "reprise", "final")),
    "theme_and_variations": (("theme", "theme", "middle"), ("variation-1", "variation", "middle"), ("variation-2", "variation", "middle"), ("variation-3", "variation", "final")),
    "through_composed": (("section-1", "sequence", "open"), ("section-2", "sequence", "middle"), ("section-3", "sequence", "middle"), ("section-4", "sequence", "final")),
    "samba_intro_theme_variation_retour": (("introduction", "introduction", "open"), ("theme-a", "theme", "open"), ("variation-b", "variation", "middle"), ("retour-a", "theme", "final")),
}

# Paramètres de plan (jamais des notes) acceptés d'un candidat LLM ou d'un
# appelant structuré : clé -> (type, bornes ou vocabulaire, défaut).
PARAMETER_SPECS: dict[str, dict[str, Any]] = {
    "bars_per_section": {"type": "int", "min": 2, "max": 32, "default": 8},
    "bars_per_chord": {"type": "int", "min": 1, "max": 8, "default": 2},
    "predominant_seventh": {"type": "bool", "default": False},
    "dominant_chain_depth": {"type": "int", "min": 0, "max": 3, "default": 1},
    "texture_density": {"type": "enum", "values": ("sparse", "moderate", "dense"), "default": "moderate"},
    "meter_numerator": {"type": "int", "min": 2, "max": 12, "default": 4},
    "meter_denominator": {"type": "enum", "values": (2, 3, 4, 6, 8, 12), "default": 4},
    "tempo_bpm": {"type": "number", "min": 20, "max": 240, "default": None},
    "figuration_by_section": {"type": "figuration", "default": None},
    "meter_by_section": {"type": "meter_by_section", "default": None},
    "meter_at_slot": {"type": "meter_at_slot", "default": None},
    "silences_at_slot": {"type": "silences_at_slot", "default": None},
    "roles_by_section": {"type": "roles_by_section", "default": None},
    "genre_body_template": {"type": "genre_body_template", "default": None},
    # r51 jazz/blues : grille nommee (jamais de notes) et swing ecrit declare.
    # ``jazz_blues_grid=blues12`` impose mesure par mesure I7-IV7-V7 (voir
    # BLUES12_DEGREES) sur des sections de 12 mesures en 4/4, 1 accord/mesure ;
    # ``swing_written`` declare le rapport de croches inegales realise en ticks
    # par le generateur (320/160 ou 288/192 a PPQ 480, temoin OPERC-160) —
    # jamais un swing percu infere du patron quantifie (CM-320).
    "jazz_blues_grid": {"type": "enum", "values": ("none", "blues12"), "default": "none"},
    "swing_written": {"type": "enum", "values": ("none", "two_to_one", "three_to_two"), "default": "none"},
    # r52 : routage par reconnaissance validée. ``genre_r52`` nomme un genre
    # dont le profil mesuré est promu en concept ``style.*`` (preuve_r52,
    # concepts.json) ; tout autre nom est refusé nommément (« style non
    # identifiable ») par build_composition_plan — jamais un genre inventé
    # ni promu par analogie. Le profil route ses patrons obligatoires
    # (figuration/métriques/swing/silences/rôles) par section, l'appelant
    # gardant la priorité par clé.
    "genre_r52": {"type": "genre_r52", "default": "none"},
    # r52 : objectif mélodique explicite par section {section: {contour,
    # motif_cible, geste_attaque, geste_resolution}} (jamais de notes) ;
    # il gouverne le faisceau de soprano en génération. Une section sans
    # objectif est publiée générique (objectif_statut), jamais gouvernée
    # en silence.
    "melodic_objectives": {"type": "melodic_objectives", "default": None},
    # r53 : basse gouvernante composée en premier. Objet par section
    # {section: {role, registre?}} (jamais de notes) ; rôle obligatoire
    # couvert pour chaque section, ligne complète publiée par mesure au
    # plan (hauteurs, motif nommé, registre écrit, transition nommée).
    # Une mesure sans basse est un silence écrit nommé (role
    # ``silence_ecrit``), relu par absence d'événements sur la piste basse.
    "bass_governing_by_section": {"type": "bass_governing_by_section", "default": None},
    # r53 voix/guitares : rôles alternés par section {section: {porte,
    # voix:{etat, registre?, syllabes?}, guitare_rythmique:{etat},
    # guitare_lead:{etat}, solo?{partie, mode}}} (jamais de notes) ; les trois
    # lignes sont composées et publiées par mesure au plan, la génération les
    # réalise à l'identique. La voix est une ligne chantable guide (GM) :
    # la synthèse vocale chantée réelle reste une limite nommée.
    "lead_roles_by_section": {"type": "lead_roles_by_section", "default": None},
    # r53 structure alternative : {section: {nom, densite?, rupture?}}
    # (jamais de notes) ; impose la forme contemporaine alternative nommée
    # (intro/couplet/refrain/bridge/solo/outro) sur les sections de l'Intent,
    # publie métrique par section (meter_by_section/plan) et densités par
    # section relues au MIDI, et nomme les ruptures aux frontières (fill/
    # crash/métrique/entrée-sortie) relues aux signatures/positions MIDI.
    "structure_alternative": {"type": "alternative_structure", "default": None},
}

# Gabarits de corps entier r51 (paramètre de plan, jamais de notes, jamais de
# forme détectée) : ``moderne_chanson`` instancie par position une forme
# chanson déclarée (intro/couplet/refrain/bridge) sur les sections de
# l'Intent, avec un solo écrit nommé (partie soliste seule >= 4 mesures,
# autres parties en silence vérifié ou accompagnement nommé par la
# figuration déclarée) ; ``sonate_classique`` instancie par position la
# forme sonate complète nommée (exposition à thèmes en régions tonales
# distinctes, développement motivique, réexposition en reprise), thèmes
# construits depuis les unités prouvées motif/phrase/cadence/région citées
# par position. Samba/rock et toute forme chanson *détectée* restent sans
# preuve (extension_r50 du registre) : aucun patron ni gabarit r51 ne les
# promeut, un genre sans preuve demandé est refusé nommément.
GENRE_TEMPLATE_KINDS = ("moderne_chanson", "sonate_classique")
GENRE_SONG_SECTION_NAMES = ("intro", "couplet", "refrain", "bridge", "outro")
GENRE_SOLO_MODES = ("silence_autres", "accompagnement_nommes")
GENRE_THEME_REGIONS = ("tonique", "dominante", "developpement")

# --- r53 : structure contemporaine alternative nommée, commande unique ----- #
#: Noms de sections de la forme contemporaine alternative (ou équivalent
#: prouvé cité par fragment exact ci-dessous). ``solo`` est ici une section
#: nommée — pas seulement un attribut porté par un patron de section.
ALTERNATIVE_SECTION_NAMES = ("intro", "couplet", "refrain", "bridge", "solo", "outro")
#: Ruptures nommées admises aux frontières de section ; chacune est relue
#: au MIDI (signature de temps, fill/crash, entrée/sortie, ou silence écrit).
ALTERNATIVE_RUPTURES = ("metrique", "fill", "crash", "entree", "sortie",
                        "silence_ecrit", "aucune")
#: Sources exactes (chemin + heading) attestant les noms/du programme :
#: MHIS-322 (forme couplet/refrain, entrées, changements de mesure), MLAN-335
#: (développements instrumentaux, changements de mesure), OPIAN-300 (rôles
#: alternés au programme), OMPRD-386 (fills et structure de chanson, leçon 11),
#: OPERC-160 (hiérarchie dynamique des touches batterie). La preuve de forme
#: reste un gabarit déclaré, jamais une section détectée.
ALTERNATIVE_SOURCES: tuple[dict[str, str], ...] = (
    {"concept_id": "form.song_structure_couplet_refrain",
     "path": "docs/courses/berklee/MHIS-322.md",
     "heading": "Apprentissage attesté : History of Rock Music"},
    {"concept_id": "form.song_structure_developpements_changements_mesure",
     "path": "docs/courses/berklee/MLAN-335.md",
     "heading": "Apprentissage — Analysis of Progressive Rock Music"},
    {"concept_id": "orchestration.reciprocal_exchange",
     "path": "docs/courses/berklee-online/OPIAN-300.md",
     "heading": "Entendre deux couches dans une même guitare"},
    {"concept_id": "percussion.fill_position_destination",
     "path": "docs/courses/berklee-online/OMPRD-386.md",
     "heading": "Apprentissage C — un fill doit avoir une position et une destination"},
    {"concept_id": "percussion.attack_layout",
     "path": "docs/courses/berklee-online/OPERC-160.md",
     "heading": "Apprentissage A — ghost notes comme hiérarchie dynamique, pas nouveau coup de grosse caisse"},
)
ALTERNATIVE_NOM_A_ROUTE = {
    "intro": "intro", "introduction": "intro",
    "verse": "couplet", "couplet": "couplet",
    "chorus": "refrain", "refrain": "refrain",
    "bridge": "bridge", "pont": "bridge",
    "solo": "solo", "instrumental": "solo", "developpement_instrumental": "solo",
    "outro": "outro", "final": "outro",
}
ALTERNATIVE_REQUIRED = ("intro", "couplet", "refrain", "bridge", "solo", "outro")

# --- Routage par reconnaissance validée (r52, chantier 52) ------------------- #
#: Genres dont le profil mesuré a été promu en concept ``style.*`` prouvé-de-
#: trait ou déclaré borné (``preuve_r52`` dans concepts.json, profils
#: ``r52-style-study`` : samba/bossa n=1, jazz/blues n=7, rock/funk n=6,
#: moderne/film/voix n=4, classique n=1). Seuls ces genres sont routables par
#: le paramètre ``genre_r52`` ; tout autre nom de genre (pop sans témoin
#: MIDI, swing perçu sans preuve, classeur refusé « style non identifiable »,
#: genre hors profils) est refusé nommément — jamais promu par analogie.
#: Les patterns obligatoires ci-dessous sont les patrons de figuration et
#: métriques déjà prouvés au vocabulaire (r50/r51/r52) que le profil route
#: par section : touches, canaux et durées sont publiés par le générateur
#: (couches percussives nommées), jamais recopiés depuis un témoin d'un
#: autre genre (anti-recyclage, benchmark r52 figé avant reconnaissance).
GENRE_R52_KINDS = ("samba_bossa", "jazz_blues", "rock_funk",
                   "moderne_film_voix", "classique_personnel")
#: Alias acceptés (normalisés) des genres routables — aucun « pop ».
GENRE_R52_ALIASES = {
    "samba": "samba_bossa", "samba_bossa": "samba_bossa", "bossa": "samba_bossa",
    "bossa_nova": "samba_bossa",
    "jazz": "jazz_blues", "jazz_blues": "jazz_blues", "blues": "jazz_blues",
    "jazz-blues": "jazz_blues",
    "rock": "rock_funk", "rock_funk": "rock_funk", "funk": "rock_funk",
    "rock-funk": "rock_funk",
    "moderne": "moderne_film_voix", "moderne_film_voix": "moderne_film_voix",
    "film": "moderne_film_voix", "voix": "moderne_film_voix",
    "moderne_film": "moderne_film_voix",
    "classique": "classique_personnel", "classique_personnel": "classique_personnel",
}
#: Profil conceptuel de chaque genre routable : concept ``style.*`` (preuve
#: r52 citée par concept_id dans le plan), unité prouvée du vocabulaire qui
#: relit ses mesures (concepts déjà prouvés, jamais les hypothèses r52),
#: patrons de percussion obligatoires par section (S1.. en ordre), swing
#: écrit déclaré (jazz/blues), métriques fonctionnelles (moderne), et
#: rôle écrit obligatoire (chaque section porte entrées/sorties/tacet/solo
#: écrits par section avec partie nommée — voir ``roles_by_section`` r52).
GENRE_R52_PROFILES: dict[str, dict[str, Any]] = {
    "samba_bossa": {
        "concept_id": "style.samba_bossa_profil",
        "concept_statut": "declare_borne_n1",
        "preuve": ("GM76 comptée n=1 (r51-samba-non-promue touches "
                   "[42,70,76]) ; clave authentique/montuno sans preuve "
                   "(rapport.md:17-18), confidence plafonnée 0.49"),
        "unite_prouvee": "r52_backbeat_kit_rock_mesure",
        "unite_concepts": ("percussion.attack_layout", "percussion.nominal_key_contrast"),
        "percussion_par_section": ("p7_3_2_gm42_superpose", "p7_2_3_gm42_superpose",
                                   "pr5_maracas_huit", "p7_3_2_gm42_superpose"),
        "swing_written": "none",
        "decision_nom": ("profil_borne_n1_sans_preuve_authenticite : les cinq "
                         "coups P-7 ne sont jamais nommés clave traditionnelle ; "
                         "surdo/tamborim/teleco-teco non promus (R51_NON_PROMOTED)"),
    },
    "jazz_blues": {
        "concept_id": "style.profil_jazz_blues",
        "concept_statut": "declare_borne",
        "preuve": ("4/7 reconnus, 3 refus nommés (classification.md:70) ; swing "
                   "nominal médiane >=1.5 sur témoins OPERC-160"),
        "unite_prouvee": "r52_swing_nominal_mesure",
        "unite_concepts": ("rhythm.subdivision_alternatives", "rhythm.encoded_grouping"),
        "percussion_par_section": ("charleston", "backbeat_charleston",
                                   "backbeat_charleston", "charleston"),
        "swing_written": "two_to_one",
        "decision_nom": ("swing nominal seulement (r52_swing_nominal_mesure) : "
                         "le swing perçu reste sans preuve (perceived_swing=null), "
                         "jamais inféré du patron quantifié"),
    },
    "rock_funk": {
        "concept_id": "style.profil_rock_funk",
        "concept_statut": "declare_borne",
        "preuve": "6/6 reconnus ; confusion entrante moderne->rock n=1 (classification.md:71)",
        "unite_prouvee": "r52_backbeat_kit_rock_mesure",
        "unite_concepts": ("percussion.attack_layout", "percussion.nominal_key_contrast"),
        "percussion_par_section": ("rock_intro", "rock_couplet", "rock_refrain",
                                   "rock_bridge", "rock_refrain"),
        "swing_written": "none",
        "decision_nom": ("kit {36,38,42} + backbeat_presence >=0.5 mesurés "
                         "(r52_backbeat_kit_rock_mesure) ; GM76 présente et "
                         "swing inégal sont des contraires rock publiés"),
    },
    "moderne_film_voix": {
        "concept_id": "style.profil_moderne_film_voix",
        "concept_statut": "declare_borne",
        "preuve": ("1/4 reconnu, 2 refus, 1 confondu (classification.md:72) ; "
                   "voix chantée/film sans preuve mesurable (rapport.md:115-116)"),
        "unite_prouvee": "r52_horloge_moderne_mesuree",
        "unite_concepts": ("rhythm.metric_clock_relation",),
        "percussion_par_section": ("silence", "silence", "silence", "silence"),
        "swing_written": "none",
        "decision_nom": ("horloge_changements >=2 mesurée (clock_context v1) ; "
                         "ni la voix ni le film ne sont prouvés par ce profil "
                         "(profil_borne_voix_film_sans_preuve)"),
    },
    "classique_personnel": {
        "concept_id": "style.profil_classique_opera",
        "concept_statut": "declare_borne_n1",
        "preuve": ("6/12, classique->moderne n=2 sur opéra disjoints "
                   "(classification.md:73,77) ; style stylistique sans preuve "
                   "(rapport.md:129)"),
        "unite_prouvee": "r52_horloge_moderne_mesuree",
        "unite_concepts": ("rhythm.metric_clock_relation",),
        "percussion_par_section": ("silence", "silence", "silence", "silence"),
        "swing_written": "none",
        "decision_nom": ("absence de canal 9 + pulse mesurés seuls ; aucun "
                         "détecteur ne prouve un style classique "
                         "(profil_borne_style_stylistique_sans_preuve)"),
    },
}
#: Refus nommé unique pour tout genre non routable (même libellé que le
#: classifieur r52 ``r52_style_classifier.REFUS``).
STYLE_NON_IDENTIFIABLE = "style non identifiable"
#: Contours mélodiques admis pour un objectif de section (jamais de notes).
MELODIC_CONTOURS = ("ascendant", "descendant", "arc", "conjoint", "repetitif",
                    "sautant", "ondulant")
#: Gestes mélodiques cités (attaque/résolution) admis pour un objectif.
MELODIC_ATTACK_GESTURES = ("attaque_temps_fort", "attaque_contretemps",
                           "attaque_syncopée", "attaque_anacrouse")
MELODIC_RESOLUTION_GESTURES = ("resolution_tonique", "resolution_dominante",
                               "evitement_resolution", "retour_motif")


def _genre_r52_problem(value: Any) -> Optional[str]:
    """Contrôle structurel du paramètre ``genre_r52`` (aucune note)."""
    if not isinstance(value, str) or not value.strip():
        return ("genre_r52 : nom de genre non vide attendu parmi "
                f"{list(GENRE_R52_KINDS)} (reconnaissance validée r52 requise)")
    name = value.strip().lower()
    if name == "none":
        return None
    if name not in GENRE_R52_ALIASES:
        return (f"genre_r52 : {value!r} sans profil validé r52 — « {STYLE_NON_IDENTIFIABLE} » : "
                f"genres routables {list(GENRE_R52_KINDS)} seulement (pop sans témoin MIDI, "
                "swing perçu sans preuve et tout genre hors profils mesurés "
                "refusés nommément, jamais promus par analogie)")
    return None


def _melodic_objectives_problem(value: Any) -> Optional[str]:
    """Contrôle structurel des objectifs mélodiques (aucune note)."""
    if not isinstance(value, Mapping) or not value:
        return ("melodic_objectives : objet non vide {section_id|section_key: "
                "{contour, motif_cible, geste_attaque, geste_resolution}} attendu "
                "(aucune note)")
    for section_key, entry in value.items():
        if not isinstance(section_key, str) or not section_key.strip():
            return f"melodic_objectives : clé de section illisible {section_key!r}"
        if not isinstance(entry, Mapping) or set(entry) != {
                "contour", "motif_cible", "geste_attaque", "geste_resolution"}:
            return (f"melodic_objectives.{section_key} : objet "
                    "{contour, motif_cible, geste_attaque, geste_resolution} "
                    "exactement attendu (aucune note)")
        if entry.get("contour") not in MELODIC_CONTOURS:
            return (f"melodic_objectives.{section_key}.contour : "
                    f"{entry.get('contour')!r} hors contours nommés "
                    f"{list(MELODIC_CONTOURS)}")
        if entry.get("geste_attaque") not in MELODIC_ATTACK_GESTURES:
            return (f"melodic_objectives.{section_key}.geste_attaque : "
                    f"{entry.get('geste_attaque')!r} hors gestes d'attaque "
                    f"nommés {list(MELODIC_ATTACK_GESTURES)}")
        if entry.get("geste_resolution") not in MELODIC_RESOLUTION_GESTURES:
            return (f"melodic_objectives.{section_key}.geste_resolution : "
                    f"{entry.get('geste_resolution')!r} hors gestes de "
                    f"résolution nommés {list(MELODIC_RESOLUTION_GESTURES)}")
        if not isinstance(entry.get("motif_cible"), str) or not entry["motif_cible"].strip():
            return f"melodic_objectives.{section_key}.motif_cible : nom de motif non vide attendu"
    return None


# --- r53 : basse gouvernante composée en premier ---------------------------- #
#: Rôles de basse gouvernante par section (paramètre de plan, jamais de notes).
BASS_GOVERNING_ROLES = ("pulse", "walking", "ostinato_riff", "pedale", "silence_ecrit")
BASS_GOVERNING_ROLE_ALIASES = {
    "pulse": "pulse", "pulsation": "pulse", "pontee": "pulse",
    "walking": "walking", "marche": "walking", "walking_bass": "walking",
    "ostinato_riff": "ostinato_riff", "ostinato": "ostinato_riff", "riff": "ostinato_riff",
    "basse_pontee": "ostinato_riff",
    "pedale": "pedale", "pedal": "pedale", "bourdon": "pedale",
    "silence_ecrit": "silence_ecrit", "silence": "silence_ecrit", "tacet": "silence_ecrit",
}
#: Motif idiomatique nommé exigé par rôle (une ligne SATB renommée basse,
#: sans motif ni octave ni marche, échoue nominativement au garde-fou r53).
BASS_GOVERNING_MOTIFS = {
    "pulse": "pulse_racine_octave_pontee",
    "walking": "marche_racine_tierce_quinte_approche",
    "ostinato_riff": "ostinato_racine_octave_pontee",
    "pedale": "pedale_tenue_reattachee_par_temps",
    "silence_ecrit": "silence_ecrit_nom",
}
BASS_GOVERNING_CONCEPTS = (
    "harmony.persistent_bass_support", "harmony.modal_bass_center",
    "style.walking_bass_ligne", "style.riff_rock_basse_pontee",
)
#: Fragments exacts (chemin + heading) cités avant instanciation : concepts
#: r53 imposés et cours basse/guitare/batterie du dépôt. Vérifiés au fichier.
BASS_GOVERNING_SOURCES: tuple[dict[str, str], ...] = (
    {"concept_id": "harmony.persistent_bass_support",
     "path": "docs/courses/berklee-online/OLART-234.md",
     "heading": "Le bourdon ne fixe pas l’harmonie — Brahms sur un thème de Haendel"},
    {"concept_id": "harmony.persistent_bass_support",
     "path": "docs/courses/udem/MTE-1110.md",
     "heading": "Apprentissage attesté : Deuxième espèce et indépendance des voix"},
    {"concept_id": "harmony.modal_bass_center",
     "path": "docs/courses/berklee/HR-214.md",
     "heading": "Apprentissage 2 — Centre modal ré dorien et pédale"},
    {"concept_id": "style.walking_bass_ligne",
     "path": "docs/courses/berklee-online/OLART-234.md",
     "heading": "Le bourdon ne fixe pas l’harmonie — Brahms sur un thème de Haendel"},
    {"concept_id": "style.riff_rock_basse_pontee",
     "path": "docs/courses/berklee/CM-343.md",
     "heading": "O1 — hocket-like : huit instants répartis contre quatre instants doublés"},
    {"concept_id": "percussion.attack_layout",
     "path": "docs/courses/berklee-online/OMPRD-386.md",
     "heading": "Basse et grosse caisse"},
    {"concept_id": "percussion.attack_layout",
     "path": "docs/courses/berklee-online/OPERC-160.md",
     "heading": "Apprentissage A — ghost notes comme hiérarchie dynamique, pas nouveau coup de grosse caisse"},
    {"concept_id": "orchestration.reciprocal_exchange",
     "path": "docs/courses/berklee-online/OPIAN-300.md",
     "heading": "Entendre deux couches dans une même guitare"},
)
#: Registre grave écrit par défaut d'une partie basse (contrebasse/GM43).
BASS_GOVERNING_REGISTRE_DEFAUT = (33, 55)
#: Transitions nommées admises vers le changement suivant (annoncé ou conformé).
BASS_GOVERNING_TRANSITIONS = (
    "approche", "anticipation", "pedale", "changement_confirme_racine_suivante",
    "aucun_changement", "fin_piece", "silence_ecrit_vers_suivant", "fin_piece_silence_ecrit",
)


def _bass_governing_problem(value: Any, intent: Any) -> Optional[str]:
    """Contrôle structurel du paramètre basse gouvernante (aucune note)."""
    if not isinstance(value, Mapping) or not value:
        return ("bass_governing_by_section : objet non vide "
                "{section_id|section_key: {role, registre?}} attendu (aucune note)")
    template = FORM_SECTIONS.get(str(getattr(intent, "form", "") or ""))
    if template is None:
        return "bass_governing_by_section : forme Intent sans gabarit de sections"
    seen: set[str] = set()
    for section_key, entry in value.items():
        if not isinstance(section_key, str) or not section_key.strip():
            return f"bass_governing_by_section : clé de section illisible {section_key!r}"
        if not isinstance(entry, Mapping) or not entry or set(entry) - {"role", "registre"}:
            return (f"bass_governing_by_section.{section_key} : objet "
                    "{role, registre?} exactement attendu (aucune note)")
        role = entry.get("role")
        if not isinstance(role, str) or role.strip().lower() not in BASS_GOVERNING_ROLE_ALIASES:
            return (f"bass_governing_by_section.{section_key}.role : {role!r} hors rôles nommés "
                    f"{list(BASS_GOVERNING_ROLES)} (pulse/walking/ostinato_riff/pedale/silence_ecrit)")
        registre = entry.get("registre")
        if registre is not None:
            if (not isinstance(registre, (list, tuple)) or len(registre) != 2
                    or any(not isinstance(v, int) or isinstance(v, bool) for v in registre)
                    or not (0 <= int(registre[0]) < int(registre[1]) <= 127)):
                return (f"bass_governing_by_section.{section_key}.registre : "
                        "[min, max] d'entiers 0 <= min < max <= 127 attendu (registre écrit)")
        norm = section_key.strip()
        if norm in {t[0] for t in template}:
            norm = f"S{[t[0] for t in template].index(norm) + 1}"
        if not re.fullmatch(r"S\d+", norm) or not (1 <= int(norm[1:]) <= len(template)):
            return (f"bass_governing_by_section.{section_key} : section hors gabarit "
                    f"{[t[0] for t in template]} de la forme {intent.form}")
        if norm in seen:
            return f"bass_governing_by_section.{section_key} : section {norm} dupliquée"
        seen.add(norm)
    missing = [f"S{i + 1}" for i in range(len(template)) if f"S{i + 1}" not in seen]
    if missing:
        return (f"bass_governing_by_section : rôle manquant pour {missing} — ligne complète "
                "exigée sur toute la pièce (chaque section porte son rôle, silence écrit "
                "nommé compris), jamais une section sans basse par omission")
    return None


def _bass_pitch_near(pc: int, reference: int, registre: Sequence[int]) -> int:
    lo, hi = int(registre[0]), int(registre[1])
    candidates = [p for p in range(lo, hi + 1) if p % 12 == int(pc) % 12]
    return min(candidates, key=lambda p: (abs(p - int(reference)), p))


def _bass_chord_info(label: str, stack: str, harmony_key: Any, intent: Any) -> tuple[tuple[int, ...], int]:
    """(classes, racine pc) d'une étiquette, évaluateurs du domaine commun."""
    if stack == "harmony.major_minor":
        from anamu.harmony.chords import parse_roman, realize

        chord = realize(parse_roman(str(label), harmony_key), harmony_key)
        return tuple(int(pc) % 12 for pc in chord.pcs), int(chord.root) % 12
    from anamu.tonal.function import realize_roman

    chord = realize_roman(str(label), str(intent.tonality.get("tonic") or "C"),
                          str(intent.tonality.get("mode") or "major"))
    return tuple(int(pc) % 12 for pc in chord.stack), int(chord.root_pc) % 12


def compute_bass_governing_line(sections: Sequence[Mapping[str, Any]], *,
                                stack: str, harmony_key: Any, intent: Any,
                                roles_by_section: Mapping[str, Mapping[str, Any]],
                                default_registre: Sequence[int] = BASS_GOVERNING_REGISTRE_DEFAUT,
                                ) -> list[dict[str, Any]]:
    """Ligne de basse complète publiée par mesure (une mesure = un créneau).

    Composée avant les autres parties : fondation par mesure depuis la
    racine réalisée par l'évaluateur commun, motif nommé par rôle, registre
    écrit par section, transition nommée vers le changement suivant
    (approche de marche, anticipation de pulsation, pédale tenue, ou
    racine confirmée au temps fort suivant). Aucune hauteur hors registre
    écrit ; les hauteurs sont des tons de l'accord courant sauf la pédale
    publiée (tenue assumée) et l'anticipation publiée (racine suivante).
    """
    flat: list[tuple[Mapping[str, Any], str, int]] = []
    for section in sections:
        for pos, label in enumerate(section.get("chord_labels") or []):
            flat.append((section, str(label), pos))
    infos = [_bass_chord_info(label, stack, harmony_key, intent) for _s, label, _p in flat]
    measures: list[dict[str, Any]] = []
    prev_pitch: Optional[int] = None
    pedal_pitch_by_section: dict[str, int] = {}
    for idx, (section, label, pos) in enumerate(flat):
        sid = str(section.get("section_id"))
        entry = roles_by_section[sid]
        role = BASS_GOVERNING_ROLE_ALIASES[str(entry["role"]).strip().lower()]
        registre = list(entry.get("registre") or default_registre)
        meter = section.get("meter") if isinstance(section.get("meter"), Mapping) else {}
        num = int(meter.get("numerator") or 4)
        den = int(meter.get("denominator") or 4)
        beats = max(1, round(num * 4 / den))
        pcs, root_pc = infos[idx]
        if sid not in pedal_pitch_by_section:
            first_pcs, first_root = _bass_chord_info(
                str((section.get("chord_labels") or ["I"])[0]), stack, harmony_key, intent)
            pedal_pitch_by_section[sid] = _bass_pitch_near(first_root, 43, registre)
        root_ref = prev_pitch if prev_pitch is not None else 43
        root_pitch = _bass_pitch_near(root_pc, root_ref, registre)
        octave_pitch = root_pitch + 12 if root_pitch + 12 <= int(registre[1]) else root_pitch
        next_info = infos[idx + 1] if idx + 1 < len(infos) else None
        next_root_pc = next_info[1] if next_info else None
        approach_pitch: Optional[int] = None
        if role == "silence_ecrit":
            pitches: list[int] = []
            subdivisions = 0
        elif role == "pedale":
            pitches = [pedal_pitch_by_section[sid]] * beats
            subdivisions = 1
        elif role == "ostinato_riff":
            pitches = []
            for _i in range(beats * 2):
                pitches.append(root_pitch if _i % 2 == 0 else octave_pitch)
            subdivisions = 2
        elif role == "walking":
            third_pc = pcs[1] if len(pcs) > 1 else (root_pc + 4) % 12
            fifth_pc = pcs[2] if len(pcs) > 2 else (root_pc + 7) % 12
            if root_pitch > (int(registre[0]) + int(registre[1])) // 2:
                second = _bass_pitch_near(fifth_pc, root_pitch - 2, registre)
                third = _bass_pitch_near(third_pc, second - 2, registre)
            else:
                second = _bass_pitch_near(third_pc, root_pitch + 2, registre)
                third = _bass_pitch_near(fifth_pc, second + 2, registre)
            contour = [root_pitch, second, third]
            while len(contour) < beats - 1:
                contour.append(_bass_pitch_near(third_pc, contour[-1] - 2, registre))
            if next_root_pc is not None:
                cands = [p for p in range(max(int(registre[0]), contour[-1] - 7),
                                          min(int(registre[1]), contour[-1] + 7) + 1)
                         if p % 12 in pcs and p % 12 != next_root_pc] or \
                    [p for p in range(int(registre[0]), int(registre[1]) + 1)
                     if p % 12 in pcs and p % 12 != next_root_pc]

                def _dist(_p: int) -> int:
                    d = (int(_p) - int(next_root_pc)) % 12
                    return min(d, 12 - d)

                approach_pitch = min(cands, key=lambda p: (_dist(p), abs(p - contour[-1]), p))
            else:
                seventh_pc = pcs[3] if len(pcs) > 3 else (root_pc + 10) % 12
                approach_pitch = _bass_pitch_near(seventh_pc, contour[-1] + 1, registre)
            # r53 structure : en mesure courte (3 temps, ex. 6/8 après
            # changement de métrique), la note d'approche finale pouvait
            # sauter de >7 demi-tons depuis le son précédent (constat :
            # marche S5-1 [40, 43, 52], pas [3, 9]) — l'idiomatisme la
            # nommait BASSE_WALKING_NON_CONJOINTE et le plan devenait
            # conflicted. Correction ciblée : seulement si un pas dépasse
            # 7 demi-tons, on remplace la dernière hauteur par le ton
            # d'accord conjoint (±7 du son précédent, hors racine suivante,
            # le plus proche de la racine suivante) ; toute ligne déjà
            # conjointe reste bit-identique (chemin historique inchangé).
            pitches = contour[:beats - 1] + [int(approach_pitch)]
            if pitches and any(abs(b - a) > 7 for a, b in zip(pitches, pitches[1:])) and len(pitches) >= 2:
                _prev_pitch = int(pitches[-2])
                _jcands = [p for p in range(max(int(registre[0]), _prev_pitch - 7),
                                            min(int(registre[1]), _prev_pitch + 7) + 1)
                           if p % 12 in pcs and (next_root_pc is None or p % 12 != next_root_pc)]
                if _jcands:
                    def _jdist(_p: int) -> int:
                        if next_root_pc is None:
                            return 0
                        _d = (int(_p) - int(next_root_pc)) % 12
                        return min(_d, 12 - _d)
                    pitches[-1] = int(min(_jcands, key=lambda p: (_jdist(p), abs(p - _prev_pitch), p)))
            subdivisions = 1
        else:  # pulse
            pitches = [root_pitch if _i % 2 == 0 else octave_pitch for _i in range(beats)]
            subdivisions = 1
            if next_root_pc is not None and next_root_pc != root_pc and beats >= 2:
                pitches[-1] = _bass_pitch_near(next_root_pc, pitches[-2], registre)
        next_root_pitch = (_bass_pitch_near(next_root_pc, pitches[-1], registre)
                           if next_root_pc is not None and pitches else None)
        delay = (int(next_root_pitch - pitches[-1])
                 if next_root_pitch is not None and pitches else None)
        if role == "silence_ecrit":
            transition_kind = "fin_piece_silence_ecrit" if next_info is None else "silence_ecrit_vers_suivant"
        elif next_info is None:
            transition_kind = "fin_piece"
        elif role == "pedale":
            transition_kind = "pedale"
        elif next_root_pc == root_pc and flat[idx + 1][1] == label:
            transition_kind = "aucun_changement"
        elif pitches and pitches[-1] % 12 == next_root_pc:
            transition_kind = "anticipation"
        elif role == "walking" and delay is not None and abs(delay) <= 6:
            transition_kind = "approche"
        else:
            transition_kind = "changement_confirme_racine_suivante"
        measures.append({
            "measure_index": idx,
            "section_id": sid,
            "section_key": section.get("key"),
            "position_in_section": pos,
            "slot_id": f"{sid}-{pos + 1}",
            "chord_label": label,
            "root_pc": int(root_pc),
            "role": role,
            "motif": BASS_GOVERNING_MOTIFS[role],
            "registre": [int(registre[0]), int(registre[1])],
            "beats": beats,
            "subdivisions_per_beat": subdivisions,
            "pitches": [int(p) for p in pitches],
            "silence_nom": (f"silence_ecrit_{sid}_m{pos + 1}" if role == "silence_ecrit" else None),
            "transition": {
                "kind": transition_kind,
                "next_chord_label": flat[idx + 1][1] if next_info else None,
                "next_root_pc": int(next_root_pc) if next_root_pc is not None else None,
                "approach_pitch": int(pitches[-1]) if pitches else None,
                "delay_semitones_to_next_root": delay,
                "next_root_pitch": int(next_root_pitch) if next_root_pitch is not None else None,
            },
        })
        if pitches:
            prev_pitch = int(pitches[-1])
    return measures


def bass_idiomatism_errors(measures: Sequence[Mapping[str, Any]]) -> list[str]:
    """Idiomatisme de basse relu : motifs nommés, registre écrit, marches.

    Une ligne SATB plaquée renommée basse (une hauteur de squelette par
    mesure, motif absent/``none``, registre SATB, aucun motif de basse)
    échoue nominativement ``BASSE_SATB_RENAMMEE``.
    """
    errors: list[str] = []
    for m in measures:
        where = f"mesure {m.get('measure_index')} ({m.get('slot_id')})"
        role = str(m.get("role") or "")
        motif = str(m.get("motif") or "")
        pitches = [int(p) for p in (m.get("pitches") or [])]
        registre = m.get("registre") or list(BASS_GOVERNING_REGISTRE_DEFAUT)
        if role == "silence_ecrit":
            if pitches:
                errors.append(f"BASSE_SILENCE_ECRIT_NON_SILENCIEUX: {where} hauteurs {pitches} malgré le silence écrit nommé")
            continue
        if not pitches:
            errors.append(f"BASSE_ABSENTE_NON_NOMMEE: {where} aucune hauteur et aucun silence écrit nommé")
            continue
        if motif != BASS_GOVERNING_MOTIFS.get(role):
            errors.append(
                f"BASSE_SATB_RENAMMEE: {where} motif {motif!r} != motif de basse nommé "
                f"{BASS_GOVERNING_MOTIFS.get(role)!r} pour le rôle {role!r} — ligne SATB "
                "plaquée renommée basse, jamais une basse gouvernante")
        lo, hi = int(registre[0]), int(registre[1])
        if any(p < lo or p > hi for p in pitches):
            errors.append(f"BASSE_HORS_REGISTRE_ECRIT: {where} hauteurs {pitches} hors registre écrit [{lo}, {hi}]")
        if role == "walking":
            steps = [b - a for a, b in zip(pitches, pitches[1:])]
            if len(pitches) != int(m.get("beats") or 4):
                errors.append(f"BASSE_WALKING_INCOMPLETE: {where} {len(pitches)} hauteurs (une par temps exigée)")
            if any(abs(s) > 7 for s in steps):
                errors.append(f"BASSE_WALKING_NON_CONJOINTE: {where} pas {steps} > 7 demi-tons (marche non conjointe)")
        elif role in ("pulse", "ostinato_riff"):
            has_octave = any(abs(b - a) == 12 for a, b in zip(pitches, pitches[1:]))
            has_repetition = len(set(pitches)) < len(pitches)
            if not (has_octave or has_repetition):
                errors.append(
                    f"BASSE_SATB_RENAMMEE: {where} aucune octave ni ponctuation répétée "
                    f"dans {pitches} — motif de basse ({role}) absent, ligne SATB renommée")
        elif role == "pedale":
            if len(pitches) < 2 or len(set(pitches)) != 1:
                errors.append(f"BASSE_PEDALE_NON_TENUE: {where} hauteurs {pitches} != pédale tenue unique")
    return errors



# --- r53 : voix lead chantable + deux guitares à rôles alternés ------------ #
LEAD_ROLE_CARRIERS = ("voix", "guitare_solo", "riff_guitare_rythmique",
                      "basse_ostinato", "batterie_seule")
LEAD_ROLE_CARRIER_ALIASES = {
    "voix": "voix", "voice": "voix", "chant": "voix", "voix_lead": "voix",
    "guitare_solo": "guitare_solo", "solo_guitare": "guitare_solo", "guitare_lead": "guitare_solo",
    "riff_guitare_rythmique": "riff_guitare_rythmique", "riff": "riff_guitare_rythmique",
    "guitare_rythmique": "riff_guitare_rythmique",
    "basse_ostinato": "basse_ostinato", "basse": "basse_ostinato", "ostinato": "basse_ostinato",
    "batterie_seule": "batterie_seule", "batterie": "batterie_seule", "batterie_seule_drums": "batterie_seule",
}
LEAD_VOICE_ETATS = ("lead", "accompagnement", "tacet")
LEAD_VOICE_ETAT_ALIASES = {"lead": "lead", "principal": "lead", "solo": "lead",
                           "accompagnement": "accompagnement", "accomp": "accompagnement",
                           "texture": "accompagnement", "tacet": "tacet", "silence": "tacet", "silence_ecrit": "tacet"}
LEAD_G1_ETATS = ("accompagnement", "riff", "tacet")
LEAD_G1_ETAT_ALIASES = {"accompagnement": "accompagnement", "accomp": "accompagnement", "rythmique": "accompagnement",
                        "plaque": "accompagnement", "riff": "riff", "lead": "riff",
                        "tacet": "tacet", "silence": "tacet", "silence_ecrit": "tacet"}
LEAD_G2_ETATS = ("lead", "texture", "tacet")
LEAD_G2_ETAT_ALIASES = {"lead": "lead", "solo": "lead", "principal": "lead",
                        "texture": "texture", "accompagnement": "texture", "contre_ligne": "texture", "arpege": "texture",
                        "tacet": "tacet", "silence": "tacet", "silence_ecrit": "tacet"}
LEAD_SOLO_MODES = ("silence_autres", "accompagnement_discret_nommes")
LEAD_SOLO_PARTS = ("voix", "guitare_rythmique", "guitare_lead")
LEAD_G2_TRANSFORMATIONS = ("motif", "repetition_motif_transposee_sequence",
                           "fragmentation_motif", "augmentation_motif")
LEAD_G1_ARTICULATIONS = ("accord", "power_chord", "etouffe")
LEAD_ROLES_CONCEPTS = ("vocal.text_alignment", "voice.writing_tessitura_and_breath",
                       "guitar.idiomatic_voicings", "orchestration.reciprocal_exchange")
LEAD_ROLES_SOURCES: tuple[dict[str, str], ...] = (
    {"concept_id": "vocal.text_alignment",
     "path": "docs/courses/berklee/CM-355.md",
     "heading": "Q1 — Alignement syllabe, accent linguistique et accent musical"},
    {"concept_id": "voice.writing_tessitura_and_breath",
     "path": "docs/courses/berklee/CM-355.md",
     "heading": "Q2 — Tessiture, passages difficiles et respiration d'une voix entraînée"},
    {"concept_id": "guitar.idiomatic_voicings",
     "path": "docs/courses/berklee/CM-225.md",
     "heading": "Apprentissage 1 — Voicings idiomatiques à la guitare"},
    {"concept_id": "guitar.idiomatic_voicings",
     "path": "docs/courses/berklee/CM-225.md",
     "heading": "Apprentissage 2 — Arpèges, superpositions et continuité musicale"},
    {"concept_id": "orchestration.reciprocal_exchange",
     "path": "docs/courses/berklee/CM-225.md",
     "heading": "Q3 — Interaction de l'instrument et d'une autre voix : climax par complémentarité, pas doublure"},
    {"concept_id": "orchestration.reciprocal_exchange",
     "path": "docs/courses/berklee/MHIS-322.md",
     "heading": "La guitare ne donne pas toujours la barre"},
)
LEAD_VOICE_REGISTRE_DEFAUT = (57, 76)
LEAD_G1_REGISTRE_DEFAUT = (40, 64)
LEAD_G2_REGISTRE_DEFAUT = (52, 79)


def _lead_roles_problem(value: Any, intent: Any) -> Optional[str]:
    """Contrôle structurel voix/guitares (aucune note, rôles par section)."""
    if not isinstance(value, Mapping) or not value:
        return ("lead_roles_by_section : objet non vide {section: {porte, voix, "
                "guitare_rythmique, guitare_lead, solo?}} attendu (aucune note)")
    template = FORM_SECTIONS.get(str(getattr(intent, "form", "") or ""))
    if template is None:
        return "lead_roles_by_section : forme Intent sans gabarit de sections"
    instrumentation = [str(i).strip().lower() for i in (getattr(intent, "instrumentation", ()) or ())]
    n_voice = sum(1 for i in instrumentation if i.startswith("voice_"))
    n_guitar = sum(1 for i in instrumentation if i == "guitar")
    if n_voice < 1 or n_guitar < 1:
        return (f"lead_roles_by_section : instrumentation {instrumentation} sans voix "
                "lead déclarée et/ou guitare déclarée : rôles voix/guitare rythmique/"
                "guitare lead impossibles, refus nommé (la seconde guitare est "
                "déclarée par ce paramètre de rôles, l'Intent dédoublonnant "
                "l'instrumentation)")
    seen: set[str] = set()
    solo_count = 0
    for section_key, entry in value.items():
        if not isinstance(section_key, str) or not section_key.strip():
            return f"lead_roles_by_section : clé de section illisible {section_key!r}"
        if not isinstance(entry, Mapping) or not entry or set(entry) - {
                "porte", "voix", "guitare_rythmique", "guitare_lead", "solo"}:
            return (f"lead_roles_by_section.{section_key} : objet "
                    "{porte, voix, guitare_rythmique, guitare_lead, solo?} exactement "
                    "attendu (aucune note)")
        porte_raw = entry.get("porte")
        if not isinstance(porte_raw, str) or porte_raw.strip().lower() not in LEAD_ROLE_CARRIER_ALIASES:
            return (f"lead_roles_by_section.{section_key}.porte : {porte_raw!r} hors "
                    f"porteurs nommés {list(LEAD_ROLE_CARRIERS)} (voix/guitare_solo/"
                    "riff_guitare_rythmique/basse_ostinato/batterie_seule)")
        porte = LEAD_ROLE_CARRIER_ALIASES[porte_raw.strip().lower()]
        etats: dict[str, str] = {}
        for part, aliases, allowed, extra in (
                ("voix", LEAD_VOICE_ETAT_ALIASES, LEAD_VOICE_ETATS, {"etat", "registre", "syllabes"}),
                ("guitare_rythmique", LEAD_G1_ETAT_ALIASES, LEAD_G1_ETATS, {"etat", "registre"}),
                ("guitare_lead", LEAD_G2_ETAT_ALIASES, LEAD_G2_ETATS, {"etat", "registre"})):
            sub = entry.get(part)
            if not isinstance(sub, Mapping) or not sub or set(sub) - extra:
                return (f"lead_roles_by_section.{section_key}.{part} : objet "
                        f"{sorted(extra)} attendu (etat obligatoire, aucune note)")
            etat_raw = sub.get("etat")
            if not isinstance(etat_raw, str) or etat_raw.strip().lower() not in aliases:
                return (f"lead_roles_by_section.{section_key}.{part}.etat : {etat_raw!r} "
                        f"hors états nommés {list(allowed)}")
            etats[part] = aliases[etat_raw.strip().lower()]
            registre = sub.get("registre")
            if registre is not None and (not isinstance(registre, (list, tuple)) or len(registre) != 2
                    or any(not isinstance(v, int) or isinstance(v, bool) for v in registre)
                    or not (0 <= int(registre[0]) < int(registre[1]) <= 127)):
                return (f"lead_roles_by_section.{section_key}.{part}.registre : "
                        "[min, max] d'entiers 0 <= min < max <= 127 attendu (registre écrit)")
            if part == "voix" and sub.get("syllabes") is not None:
                syl = sub.get("syllabes")
                if (not isinstance(syl, (list, tuple))
                        or any(not isinstance(s, str) or not s.strip() for s in syl)):
                    return (f"lead_roles_by_section.{section_key}.voix.syllabes : "
                            "liste de syllabes non vides attendue (alignement texte, aucune note)")
        if porte == "voix" and etats["voix"] != "lead":
            return (f"lead_roles_by_section.{section_key} : porte='voix' mais voix "
                    f"etat={etats['voix']!r} (lead exigé, porteur divergent nommé)")
        if porte == "guitare_solo" and etats["guitare_lead"] != "lead":
            return (f"lead_roles_by_section.{section_key} : porte='guitare_solo' mais "
                    f"guitare_lead etat={etats['guitare_lead']!r} (lead exigé)")
        if porte == "riff_guitare_rythmique" and etats["guitare_rythmique"] != "riff":
            return (f"lead_roles_by_section.{section_key} : porte='riff_guitare_rythmique' "
                    f"mais guitare_rythmique etat={etats['guitare_rythmique']!r} (riff exigé)")
        if porte == "batterie_seule" and any(e != "tacet" for e in etats.values()):
            return (f"lead_roles_by_section.{section_key} : porte='batterie_seule' mais "
                    f"états {etats} (les trois parties mélodiques en tacet exigées)")
        solo = entry.get("solo")
        if solo is not None:
            solo_count += 1
            if not isinstance(solo, Mapping) or set(solo) != {"partie", "mode"}:
                return (f"lead_roles_by_section.{section_key}.solo : objet "
                        "{partie, mode} exactement attendu (aucune note)")
            partie = str(solo.get("partie") or "").strip().lower()
            if partie not in LEAD_SOLO_PARTS:
                return (f"lead_roles_by_section.{section_key}.solo.partie : {solo.get('partie')!r} "
                        f"hors parties nommées {list(LEAD_SOLO_PARTS)}")
            if solo.get("mode") not in LEAD_SOLO_MODES:
                return (f"lead_roles_by_section.{section_key}.solo.mode : {solo.get('mode')!r} "
                        f"hors modes nommés {list(LEAD_SOLO_MODES)}")
            others = [p for p in LEAD_SOLO_PARTS if p != partie]
            if solo.get("mode") == "silence_autres" and any(etats[p] != "tacet" for p in others):
                return (f"lead_roles_by_section.{section_key}.solo : mode silence_autres "
                        f"mais autres parties non tacet {etats} (divergentes nommées)")
            if solo.get("mode") == "accompagnement_discret_nommes" and any(
                    etats[p] not in ("accompagnement", "texture") for p in others):
                return (f"lead_roles_by_section.{section_key}.solo : mode "
                        f"accompagnement_discret_nommes mais autres parties {etats} "
                        "sans accompagnement discret nommé")
            need = "riff" if partie == "guitare_rythmique" else "lead"
            if etats[partie] != need:
                return (f"lead_roles_by_section.{section_key}.solo : partie {partie} "
                        f"etat={etats[partie]!r} != {need!r} exigé pour le solo écrit")
        norm = section_key.strip()
        if norm in {t[0] for t in template}:
            norm = f"S{[t[0] for t in template].index(norm) + 1}"
        if not re.fullmatch(r"S\d+", norm) or not (1 <= int(norm[1:]) <= len(template)):
            return (f"lead_roles_by_section.{section_key} : section hors gabarit "
                    f"{[t[0] for t in template]} de la forme {intent.form}")
        if norm in seen:
            return f"lead_roles_by_section.{section_key} : section {norm} dupliquée"
        seen.add(norm)
    missing = [f"S{i + 1}" for i in range(len(template)) if f"S{i + 1}" not in seen]
    if missing:
        return (f"lead_roles_by_section : rôle manquant pour {missing} — alternance "
                "publiée exigée sur toute la pièce (chaque section porte son porteur "
                "et ses tacet, jamais une section par omission)")
    if solo_count < 1:
        return ("lead_roles_by_section : aucun solo écrit déclaré — au moins un solo "
                "écrit nommé (>= 4 mesures relues, autres parties en silence vérifié "
                "ou accompagnement discret nommé) exigé par la pièce")
    return None


def _voice_line_pitches(pcs: Sequence[int], root_pc: int, registre: Sequence[int],
                        count: int) -> list[int]:
    """Ligne chantable conjointe en arc de phrase, tons d'accord, tessiture écrite."""
    lo, hi = int(registre[0]), int(registre[1])
    pc_set = {int(pc) % 12 for pc in pcs}
    ladder = [p for p in range(lo, hi + 1) if p % 12 in pc_set]
    if not ladder:
        return []
    prev = _bass_pitch_near(int(root_pc), (lo + hi) // 2, list(registre))
    if prev not in ladder:
        prev = min(ladder, key=lambda p: (abs(p - (lo + hi) // 2), p))
    out = [int(prev)]
    for j in range(1, count):
        direction = 1 if j <= count // 2 else -1
        def _key(p: int, _prev: int = out[-1], _dir: int = direction) -> tuple:
            step = int(p) - int(_prev)
            conjoint = 0 if 1 <= abs(step) <= 4 else 1
            sens = 0 if step == 0 or (step > 0) == (_dir > 0) else 1
            return (conjoint, sens, abs(abs(step) - 2), abs(step), int(p))
        out.append(int(min(ladder, key=_key)))
    return out


def _g1_attack_pitches(articulation: str, pcs: Sequence[int], root_pc: int,
                       registre: Sequence[int]) -> list[int]:
    """Hauteurs d'une attaque rythmique (power chord / accord / étouffé nommé)."""
    hi = int(registre[1])
    root = _bass_pitch_near(int(root_pc), 48, list(registre))
    if articulation == "etouffe":
        return [int(root)]
    fifth_pc = int(pcs[2]) if len(pcs) > 2 else (int(root_pc) + 7) % 12
    fifth = _bass_pitch_near(fifth_pc, root + 7, list(registre))
    if articulation == "power_chord":
        octave = root + 12 if root + 12 <= hi else root
        return sorted({int(root), int(fifth), int(octave)})
    third_pc = int(pcs[1]) if len(pcs) > 1 else (int(root_pc) + 4) % 12
    third = _bass_pitch_near(third_pc, root + 4, list(registre))
    return sorted({int(root), int(third), int(fifth)})


def _g2_line_notes(transformation: str, pcs: Sequence[int], root_pc: int,
                   registre: Sequence[int]) -> list[dict[str, Any]]:
    """Notes (offset/durée en fractions de mesure, hauteur) de la ligne lead."""
    pc_set = {int(pc) % 12 for pc in pcs}
    lo, hi = int(registre[0]), int(registre[1])
    ladder = [p for p in range(max(0, lo - 12), min(128, hi + 13)) if p % 12 in pc_set]
    candidates = [i for i, p in enumerate(ladder) if p % 12 == int(root_pc) % 12 and p <= 64]
    root_idx = candidates[-1] if candidates else 0
    def _at(deg: int) -> int:
        idx = min(max(root_idx + int(deg), 0), len(ladder) - 1) if ladder else 0
        return int(ladder[idx]) if ladder else 64
    eighth = Fraction(1, 8)
    if transformation == "repetition_motif_transposee_sequence":
        degs, offs, dur = [2, 4, 3, 5, 4, 6], [0, 1, 2, 3, 4, 6], eighth
    elif transformation == "fragmentation_motif":
        degs, offs, dur = [0, 2, 1], [0, 2, 4], eighth
    elif transformation == "augmentation_motif":
        degs, offs, dur = [0, 2, 4], [0, 2, 4], eighth * 2
    else:
        degs, offs, dur = [0, 2, 1, 3, 2, 4], [0, 1, 2, 3, 4, 6], eighth
    return [{"offset_fraction": [int((eighth * o).numerator), int((eighth * o).denominator)],
             "duree_fraction": [int(dur.numerator), int(dur.denominator)],
             "pitch": _at(d)} for d, o in zip(degs, offs)]


def _lead_g1_key(m: Mapping[str, Any]) -> tuple:
    return tuple((tuple(a.get("offset_fraction") or []), tuple(a.get("pitches") or ()))
                 for a in (m.get("attacks") or []))


def _lead_g2_key(m: Mapping[str, Any]) -> tuple:
    return tuple((tuple(n.get("offset_fraction") or []), int(n.get("pitch") or -1))
                 for n in (m.get("notes") or []))


def compute_lead_role_lines(sections: Sequence[Mapping[str, Any]], *,
                            stack: str, harmony_key: Any, intent: Any,
                            roles_by_section: Mapping[str, Mapping[str, Any]],
                            ) -> dict[str, Any]:
    """Les trois lignes mélodiques/rythmiques publiées mesure par mesure.

    Voix lead chantable : tessiture écrite par section, phrase en arc avec
    respiration écrite (silence nommé sur le dernier quart de la mesure,
    relu par absence), syllabes alignées note à note quand fournies.
    Guitare rythmique : attaques nommées (accord/power chord/étouffé), riff
    à la racine quand elle porte. Guitare lead/texture : motif et ses
    transformations nommées par mesure, ligne distincte de la rythmique.
    """
    voice_measures: list[dict[str, Any]] = []
    g1_measures: list[dict[str, Any]] = []
    g2_measures: list[dict[str, Any]] = []
    flat: list[tuple[Mapping[str, Any], str, int]] = []
    for section in sections:
        for pos, label in enumerate(section.get("chord_labels") or []):
            flat.append((section, str(label), pos))
    syllable_cursor: dict[str, int] = {}
    for idx, (section, label, pos) in enumerate(flat):
        sid = str(section.get("section_id"))
        entry_raw = roles_by_section[sid]
        porte = LEAD_ROLE_CARRIER_ALIASES[str(entry_raw["porte"]).strip().lower()]
        meter = section.get("meter") if isinstance(section.get("meter"), Mapping) else {}
        num = int(meter.get("numerator") or 4)
        den = int(meter.get("denominator") or 4)
        beats = max(1, round(num * 4 / den))
        eighths = beats * 2
        pcs, root_pc = _bass_chord_info(label, stack, harmony_key, intent)
        base = {"measure_index": idx, "section_id": sid, "section_key": section.get("key"),
                "position_in_section": pos, "slot_id": f"{sid}-{pos + 1}",
                "chord_label": label, "root_pc": int(root_pc), "porte": porte,
                "beats": beats}
        vsub = entry_raw.get("voix") or {}
        v_etat = LEAD_VOICE_ETAT_ALIASES[str(vsub.get("etat") or "tacet").strip().lower()]
        v_reg = list(vsub.get("registre") or LEAD_VOICE_REGISTRE_DEFAUT)
        if v_etat == "tacet":
            voice_measures.append({**base, "partie": "voix", "etat": v_etat,
                                   "registre": [int(v_reg[0]), int(v_reg[1])],
                                   "pitches": [], "onsets_fraction": [], "durees_fraction": [],
                                   "contour": {"steps": [], "direction": "tacet"},
                                   "silence_phrase": None,
                                   "silence_nom": f"tacet_voix_{sid}_m{pos + 1}",
                                   "syllabes": [], "alignement_statut": "tacet_sans_texte"})
        else:
            n_notes = max(1, (eighths * 3) // 4) if v_etat == "lead" else max(1, eighths // 2)
            pitches = _voice_line_pitches(pcs, root_pc, v_reg, n_notes)
            eighth_f = Fraction(1, eighths)
            onsets = [[int((eighth_f * j).numerator), int((eighth_f * j).denominator)]
                      for j in range(len(pitches))]
            durees = [[int(eighth_f.numerator), int(eighth_f.denominator)] for _ in pitches]
            breath_start = eighth_f * len(pitches)
            syllables_all = list(vsub.get("syllabes") or [])
            cur = syllable_cursor.get(sid, 0)
            syllables = syllables_all[cur:cur + len(pitches)]
            syllable_cursor[sid] = cur + len(pitches)
            steps = [b - a for a, b in zip(pitches, pitches[1:])]
            voice_measures.append({**base, "partie": "voix", "etat": v_etat,
                                   "registre": [int(v_reg[0]), int(v_reg[1])],
                                   "pitches": [int(p) for p in pitches],
                                   "onsets_fraction": onsets, "durees_fraction": durees,
                                   "contour": {"steps": [int(s) for s in steps],
                                               "direction": "arc_phrase"},
                                   "silence_phrase": {
                                       "nom": f"respiration_voix_{sid}_m{pos + 1}",
                                       "start_fraction": [int(breath_start.numerator), int(breath_start.denominator)],
                                       "end_fraction": [1, 1]},
                                   "silence_nom": None,
                                   "syllabes": list(syllables),
                                   "alignement_statut": ("aligne" if len(syllables) == len(pitches)
                                                         else "texte_desaligne_nom")})
        g1sub = entry_raw.get("guitare_rythmique") or {}
        g1_etat = LEAD_G1_ETAT_ALIASES[str(g1sub.get("etat") or "tacet").strip().lower()]
        g1_reg = list(g1sub.get("registre") or LEAD_G1_REGISTRE_DEFAUT)
        if g1_etat == "tacet":
            g1_measures.append({**base, "partie": "guitare_rythmique", "etat": g1_etat,
                                "registre": [int(g1_reg[0]), int(g1_reg[1])],
                                "silence_nom": f"tacet_guitare_rythmique_{sid}_m{pos + 1}",
                                "attacks": []})
        elif g1_etat == "riff":
            root = _bass_pitch_near(int(root_pc), 48, list(g1_reg))
            octave = root + 12 if root + 12 <= int(g1_reg[1]) else root
            seq = [root, octave]
            attacks = [{"offset_fraction": [j, eighths], "duree_fraction": [1, eighths],
                        "articulation": "riff_racine_octave_pontee",
                        "pitches": [int(seq[j % 2])]}
                       for j in range(eighths)]
            g1_measures.append({**base, "partie": "guitare_rythmique", "etat": g1_etat,
                                "registre": [int(g1_reg[0]), int(g1_reg[1])],
                                "silence_nom": None, "attacks": attacks})
        else:
            articulations = ("power_chord", "accord", "power_chord", "etouffe", "accord")
            offsets_idx = [0, eighths // 4, eighths // 2, (3 * eighths) // 4,
                           max(0, eighths - 1)]
            attacks = []
            for oi, art in zip(offsets_idx, articulations):
                dur = Fraction(1, eighths) if art == "etouffe" else Fraction(2, eighths)
                attacks.append({
                    "offset_fraction": [int(oi), int(eighths)],
                    "duree_fraction": [int(dur.numerator), int(dur.denominator)],
                    "articulation": art,
                    "pitches": _g1_attack_pitches(art, pcs, root_pc, g1_reg)})
            g1_measures.append({**base, "partie": "guitare_rythmique", "etat": g1_etat,
                                "registre": [int(g1_reg[0]), int(g1_reg[1])],
                                "silence_nom": None, "attacks": attacks})
        g2sub = entry_raw.get("guitare_lead") or {}
        g2_etat = LEAD_G2_ETAT_ALIASES[str(g2sub.get("etat") or "tacet").strip().lower()]
        g2_reg = list(g2sub.get("registre") or LEAD_G2_REGISTRE_DEFAUT)
        transformation = LEAD_G2_TRANSFORMATIONS[pos % len(LEAD_G2_TRANSFORMATIONS)]
        if g2_etat == "tacet":
            g2_measures.append({**base, "partie": "guitare_lead", "etat": g2_etat,
                                "registre": [int(g2_reg[0]), int(g2_reg[1])],
                                "silence_nom": f"tacet_guitare_lead_{sid}_m{pos + 1}",
                                "transformation": None, "notes": []})
        else:
            g2_measures.append({**base, "partie": "guitare_lead", "etat": g2_etat,
                                "registre": [int(g2_reg[0]), int(g2_reg[1])],
                                "silence_nom": None, "transformation": transformation,
                                "notes": _g2_line_notes(transformation, pcs, root_pc, g2_reg)})
    identical = sum(1 for a, b in zip(g1_measures, g2_measures) if _lead_g1_key(a) == _lead_g2_key(b))
    total = len(g1_measures)
    roles_par_section: dict[str, Any] = {}
    for section in sections:
        sid = str(section.get("section_id"))
        raw_e = roles_by_section[sid]
        solo_e = raw_e.get("solo")
        roles_par_section[sid] = {
            "porte": LEAD_ROLE_CARRIER_ALIASES[str(raw_e["porte"]).strip().lower()],
            "voix": LEAD_VOICE_ETAT_ALIASES[str((raw_e.get("voix") or {}).get("etat") or "").strip().lower()],
            "guitare_rythmique": LEAD_G1_ETAT_ALIASES[str((raw_e.get("guitare_rythmique") or {}).get("etat") or "").strip().lower()],
            "guitare_lead": LEAD_G2_ETAT_ALIASES[str((raw_e.get("guitare_lead") or {}).get("etat") or "").strip().lower()],
            "solo": ({"partie": str(solo_e.get("partie") or "").strip().lower(),
                      "mode": str(solo_e.get("mode") or "")} if isinstance(solo_e, Mapping) else None),
        }
    solo_ecrit = None
    for section in sections:
        sid = str(section.get("section_id"))
        solo_e = roles_by_section[sid].get("solo")
        if isinstance(solo_e, Mapping):
            partie = str(solo_e.get("partie") or "").strip().lower()
            src = {"voix": voice_measures, "guitare_rythmique": g1_measures,
                   "guitare_lead": g2_measures}[partie]
            sec_measures = [m for m in src if m.get("section_id") == sid]
            solo_ecrit = {"section_id": sid, "partie": partie,
                          "mode": str(solo_e.get("mode") or ""),
                          "mesures": len(sec_measures),
                          "mesure_ids": [m.get("slot_id") for m in sec_measures],
                          "transformations": [m.get("transformation") for m in g2_measures
                                              if m.get("section_id") == sid] if partie == "guitare_lead" else []}
            break
    return {
        "actif": True,
        "concepts": list(LEAD_ROLES_CONCEPTS),
        "sources": [dict(s) for s in LEAD_ROLES_SOURCES],
        "registre_voix_defaut": list(LEAD_VOICE_REGISTRE_DEFAUT),
        "roles_par_section": roles_par_section,
        "voix": {"mesures": voice_measures},
        "guitare_rythmique": {"mesures": g1_measures},
        "guitare_lead": {"mesures": g2_measures},
        "recouvrement_guitares": {
            "mesures_total": total, "mesures_identiques": identical,
            "ratio": (identical / total if total else 0.0)},
        "solo_ecrit": solo_ecrit,
        "politique": ("trois lignes composées et publiées par mesure au plan "
                      "(voix chantable en tessiture écrite avec respiration et "
                      "texte alignés, guitare rythmique en attaques nommées, "
                      "guitare lead/texture en motif transformé) ; alternance "
                      "par section avec porteur nommé ; tacet relu par absence"),
        "limites": ["la voix est une ligne chantable guide au programme GM de la "
                    "partie déclarée : la synthèse vocale chantée réelle (timbre, "
                    "prosodie sonore, vibrato) n'est pas livrée et reste une limite "
                    "nommée, jamais présentée comme réalisée",
                    "les hauteurs d'attaque guitare sont des hauteurs MIDI écrites : "
                    "doigtés et jouabilité physique ne sont pas prouvés"],
    }


def lead_role_line_errors(block: Mapping[str, Any]) -> list[str]:
    """Relit le bloc voix/guitares : erreurs nommées (contre-cas du garde-fou)."""
    errors: list[str] = []
    if not block or not block.get("actif"):
        return ["VOIX_GUITARES_ABSENTES: bloc voix_guitares_roles inactif/absent "
                "(trois lignes jamais publiées)"]
    voice = list(((block.get("voix") or {}).get("mesures") or []))
    g1 = list(((block.get("guitare_rythmique") or {}).get("mesures") or []))
    g2 = list(((block.get("guitare_lead") or {}).get("mesures") or []))
    if not (voice and g1 and g2) or not (len(voice) == len(g1) == len(g2)):
        errors.append(f"VOIX_GUITARES_LIGNES_INCOMPLETES: voix={len(voice)} "
                      f"g1={len(g1)} g2={len(g2)} mesures (trois lignes complètes exigées)")
    sounding_voice = [m for m in voice if m.get("etat") != "tacet"]
    for m in voice:
        where = f"mesure {m.get('slot_id')} voix"
        pitches = [int(p) for p in (m.get("pitches") or [])]
        reg = m.get("registre") or list(LEAD_VOICE_REGISTRE_DEFAUT)
        if m.get("etat") == "tacet":
            if pitches:
                errors.append(f"TACET_NON_SILENCIEUX: {where} tacet mais hauteurs {pitches}")
            continue
        if any(p < int(reg[0]) or p > int(reg[1]) for p in pitches):
            errors.append(f"VOIX_HORS_TESSITURE_ECRITE: {where} hauteurs {pitches} "
                          f"hors tessiture écrite {list(reg)}")
        if not m.get("silence_phrase"):
            errors.append(f"VOIX_RESPIRATION_ABSENTE: {where} voix sonnante sans "
                          "silence de respiration écrit nommé (ligne SATB sans phrase ?)")
        syl = list(m.get("syllabes") or [])
        if len(syl) != len(pitches) or any(not str(s).strip() for s in syl):
            errors.append(f"VOIX_TEXTE_DESALIGNE: {where} {len(syl)} syllabes pour "
                          f"{len(pitches)} notes (alignement 1-1 exigé)")
        if m.get("alignement_statut") not in ("aligne", None):
            errors.append(f"VOIX_TEXTE_DESALIGNE: {where} statut "
                          f"{m.get('alignement_statut')!r}")
    if sounding_voice and all(not m.get("silence_phrase") for m in sounding_voice):
        errors.append("VOIX_SATB_RENAMMEE: voix sonnante sans aucun silence de phrase "
                      "ni tessiture chantable publiée — soprano SATB renommée, "
                      "jamais une voix lead chantable")
    for m in g1:
        where = f"mesure {m.get('slot_id')} guitare rythmique"
        if m.get("etat") == "tacet":
            if m.get("attacks"):
                errors.append(f"TACET_NON_SILENCIEUX: {where} tacet mais attaques présentes")
            continue
        for a in m.get("attacks") or []:
            if str(a.get("articulation") or "") not in LEAD_G1_ARTICULATIONS + ("riff_racine_octave_pontee",):
                errors.append(f"GUITARE_RYTHMIQUE_SANS_ARTICULATION_NOMMEE: {where} "
                              f"articulation {a.get('articulation')!r}")
            if not a.get("pitches"):
                errors.append(f"GUITARE_RYTHMIQUE_SANS_HAUTEUR: {where} attaque sans hauteur")
    for m in g2:
        where = f"mesure {m.get('slot_id')} guitare lead"
        if m.get("etat") == "tacet":
            if m.get("notes"):
                errors.append(f"TACET_NON_SILENCIEUX: {where} tacet mais notes présentes")
            continue
        if m.get("transformation") not in LEAD_G2_TRANSFORMATIONS:
            errors.append(f"GUITARE_LEAD_SANS_TRANSFORMATION_NOMMEE: {where} "
                          f"transformation {m.get('transformation')!r}")
    rec = block.get("recouvrement_guitares") or {}
    if g1 and g2:
        ident = sum(1 for a, b in zip(g1, g2) if _lead_g1_key(a) == _lead_g2_key(b))
        ratio = ident / max(1, min(len(g1), len(g2)))
        if ratio >= 0.80:
            errors.append(f"GUITARES_RECOUVREMENT_EXCESSIF: lignes identiques sur "
                          f"{ident}/{min(len(g1), len(g2))} mesures (ratio {ratio:.2f} >= 0.80)")
        if rec and abs(float(rec.get("ratio") or 0) - ratio) > 1e-9:
            errors.append(f"GUITARES_RECOUVREMENT_MENSONGER: ratio publié "
                          f"{rec.get('ratio')} != ratio relu {ratio:.4f}")
    solo = block.get("solo_ecrit")
    if not solo:
        errors.append("SOLO_ECRIT_ABSENT: aucun solo écrit publié (partie seule "
                      ">= 4 mesures exigée)")
    elif int(solo.get("mesures") or 0) < 4:
        errors.append(f"SOLO_ECRIT_TROP_COURT: {solo.get('mesures')} mesures "
                      "(>= 4 exigées pour le solo écrit)")
    return errors


def _alternative_structure_problem(value: Any, intent: Any) -> Optional[str]:
    """Contrôle structurel de la forme contemporaine alternative (aucune note).

    Exige une entrée par section de la forme Intent (S1.. ou clés), un nom
    routé vers intro/couplet/refrain/bridge/solo/outro, une densité déclarée
    nommée facultative (sparse/moderate/dense — la densité relue au MIDI est
    publiée par section, jamais recopiée), et une rupture nommée facultative
    par section (frontière entrante). La forme complète (les six noms) est
    exigée : une structure sans solo ou sans outro nommé est refusée, pas
    publiée tronquée.
    """
    if not isinstance(value, Mapping) or not value:
        return ("structure_alternative : objet non vide "
                "{section_id|section_key: {nom, densite?, rupture?}} attendu (aucune note)")
    template = FORM_SECTIONS.get(str(getattr(intent, "form", "") or ""))
    if template is None:
        return "structure_alternative : forme Intent sans gabarit de sections"
    if len(template) < 6:
        return (f"structure_alternative : forme contemporaine alternative "
                f"(intro/couplet/refrain/bridge/solo/outro) requiert >= 6 sections "
                f"Intent, reçu {len(template)} ({intent.form!r} = "
                f"{[t[0] for t in template]}) ; refus nommé, jamais six noms plaqués "
                "sur moins de sections")
    seen: dict[str, str] = {}
    names_seen: list[str] = []
    for section_key, entry in value.items():
        if not isinstance(section_key, str) or not section_key.strip():
            return f"structure_alternative : clé de section illisible {section_key!r}"
        if not isinstance(entry, Mapping) or not entry or set(entry) - {"nom", "densite", "rupture"}:
            return (f"structure_alternative.{section_key} : objet "
                    "{nom, densite?, rupture?} exactement attendu (aucune note)")
        nom_raw = entry.get("nom")
        if not isinstance(nom_raw, str) or not nom_raw.strip():
            return f"structure_alternative.{section_key}.nom : nom de section non vide attendu"
        nom = ALTERNATIVE_NOM_A_ROUTE.get(nom_raw.strip().lower())
        if nom is None:
            return (f"structure_alternative.{section_key}.nom : {nom_raw!r} hors noms "
                    f"de forme alternative {list(ALTERNATIVE_SECTION_NAMES)} "
                    "(ou équivalent prouvé cité ci-dessus)")
        densite = entry.get("densite")
        if densite is not None and densite not in ("sparse", "moderate", "dense"):
            return (f"structure_alternative.{section_key}.densite : {densite!r} hors "
                    "densités nommées [sparse, moderate, dense]")
        rupture = entry.get("rupture")
        if rupture is not None and rupture not in ALTERNATIVE_RUPTURES:
            return (f"structure_alternative.{section_key}.rupture : {rupture!r} hors "
                    f"ruptures nommées {list(ALTERNATIVE_RUPTURES)}")
        norm = section_key.strip()
        if norm in {t[0] for t in template}:
            norm = f"S{[t[0] for t in template].index(norm) + 1}"
        if not re.fullmatch(r"S\d+", norm) or not (1 <= int(norm[1:]) <= len(template)):
            return (f"structure_alternative.{section_key} : section hors gabarit "
                    f"{[t[0] for t in template]} de la forme {intent.form}")
        if norm in seen:
            return f"structure_alternative.{section_key} : section {norm} dupliquée"
        seen[norm] = nom
        names_seen.append(nom)
    missing = [f"S{i + 1}" for i in range(len(template)) if f"S{i + 1}" not in seen]
    if missing:
        return (f"structure_alternative : section(s) {missing} sans nom — une entrée "
                "par section exigée (forme alternative complète nommée au plan), "
                "jamais une section sans nom par omission")
    for required in ALTERNATIVE_REQUIRED:
        if required not in names_seen:
            return (f"structure_alternative : section {required!r} absente des noms "
                    f"déclarés {names_seen} (forme intro/couplet/refrain/bridge/"
                    "solo/outro incomplète, refus nommé)")
    return None


def alternative_structure_errors(block: Mapping[str, Any],
                                 sections: Sequence[Mapping[str, Any]]) -> list[str]:
    """Relit le bloc structure alternative publié (gardes + contre-cas).

    Erreurs nommées si une section est sans nom, si un nom exigé manque, si
    les densités publiées sont absentes, ou si une rupture annoncée ne
    correspond à aucun changement de métrique publié aux frontières.
    """
    errors: list[str] = []
    if not block or not block.get("actif"):
        return ["STRUCTURE_ALTERNATIVE_ABSENTE: bloc structure_alternative_r53 "
                "inactif/absent (forme alternative jamais nommée au plan)"]
    rows = list(block.get("sections") or [])
    if len(rows) != len(sections):
        errors.append(f"STRUCTURE_SECTIONS_INCOMPLETES: {len(rows)} sections publiées "
                      f"!= {len(sections)} sections du plan")
    names = [str(r.get("nom") or "") for r in rows]
    for required in ALTERNATIVE_REQUIRED:
        if required not in names:
            errors.append(f"STRUCTURE_SECTION_MANQUANTE: {required!r} absente de "
                          f"{names} (intro/couplet/refrain/bridge/solo/outro exigés)")
    for r in rows:
        if not r.get("nom"):
            errors.append(f"STRUCTURE_SECTION_SANS_NOM: {r.get('section_id')}")
        if r.get("densite_declaree") not in ("sparse", "moderate", "dense", None):
            errors.append(f"STRUCTURE_DENSITE_SANS_NOM: {r.get('section_id')} "
                          f"densite={r.get('densite_declaree')!r}")
        if r.get("rupture") not in ALTERNATIVE_RUPTURES + (None,):
            errors.append(f"STRUCTURE_RUPTURE_SANS_NOM: {r.get('section_id')} "
                          f"rupture={r.get('rupture')!r}")
    # ruptures métriques aux frontières : concordance au plan des sections
    for idx, sec in enumerate(sections):
        row = rows[idx] if idx < len(rows) else {}
        meter = (sec.get("meter") or {}) if isinstance(sec.get("meter"), Mapping) else {}
        if row.get("meter") and meter:
            if (int(row["meter"].get("numerator") or 0) != int(meter.get("numerator") or 0)
                    or int(row["meter"].get("denominator") or 0) != int(meter.get("denominator") or 0)):
                errors.append(f"STRUCTURE_METRIQUE_DIVERGENTE: {row.get('section_id')}")
        if idx > 0 and rows and row.get("rupture") == "metrique":
            prev_meter = (sections[idx - 1].get("meter") or {})
            cur_meter = meter
            if (prev_meter.get("numerator"), prev_meter.get("denominator")) == \
                    (cur_meter.get("numerator"), cur_meter.get("denominator")):
                errors.append(f"STRUCTURE_RUPTURE_METRIQUE_FANTOME: {row.get('section_id')} "
                              "rupture 'metrique' annoncée sans changement de métrique")
    return errors


def _genre_body_template_problem(value: Any, intent: Any) -> Optional[str]:
    """Contrôle structurel du gabarit de corps entier r51 (aucune note).

    Sexe/section references are checked against the Intent form template
    (section ids ``S1..`` in order, or their keys); span bounds against declared
    section length are checked at build time (bars/bars_per_chord known there).
    """
    if not isinstance(value, Mapping) or not value:
        return ("genre_body_template : objet non vide {kind, sections} attendu "
                "(aucune note)")
    if set(value) - {"kind", "sections"}:
        return (f"genre_body_template : champs {sorted(set(value) - {'kind', 'sections'})} "
                "hors contrat (kind + sections seulement ; aucune note)")
    kind = value.get("kind")
    if kind not in GENRE_TEMPLATE_KINDS:
        return (f"genre_body_template.kind : {kind!r} hors kinds nommés "
                f"{list(GENRE_TEMPLATE_KINDS)} (samba/rock et genres sans preuve "
                "r50/r51 refusés nommément, jamais promus par analogie)")
    form_template = FORM_SECTIONS.get(str(getattr(intent, "form", "") or ""))
    if form_template is None:
        return "genre_body_template : forme Intent sans gabarit de sections"
    if kind == "sonate_classique" and str(intent.form) != "sonata":
        return ("genre_body_template sonate_classique : requiert la forme Intent "
                "'sonata' (exposition/developpement/reexposition), reçu "
                f"{intent.form!r}")
    if kind == "moderne_chanson" and len(form_template) < 4:
        return ("genre_body_template moderne_chanson : forme chanson déclarée "
                "intro/couplet/refrain/bridge requiert >= 4 sections Intent, reçu "
                f"{len(form_template)}")
    entries = value.get("sections")
    if not isinstance(entries, (list, tuple)) or not entries:
        return "genre_body_template.sections : liste non vide attendue (aucune note)"
    if len(entries) != len(form_template):
        return (f"genre_body_template.sections : {len(entries)} entrées pour "
                f"{len(form_template)} sections de la forme {intent.form} "
                "(une entrée par section, par position)")
    instrumentation = [str(i).strip().lower() for i in (getattr(intent, "instrumentation", ()) or ())]
    names_seen: list[str] = []
    solo_count = 0
    for idx, entry in enumerate(entries):
        where = f"genre_body_template.sections[{idx}]"
        if not isinstance(entry, Mapping) or not entry:
            return f"{where} : objet non vide attendu"
        if set(entry) - {"section", "nom", "themes", "solo"}:
            return (f"{where} : champs {sorted(set(entry) - {'section', 'nom', 'themes', 'solo'})} "
                    "hors contrat (section/nom/themes/solo ; aucune note)")
        ref = entry.get("section")
        want_id, want_key = f"S{idx + 1}", form_template[idx][0]
        if ref not in (want_id, want_key):
            return (f"{where}.section : {ref!r} != position {idx} "
                    f"({want_id!r} ou clé {want_key!r})")
        nom = entry.get("nom")
        if not isinstance(nom, str) or not nom.strip():
            return f"{where}.nom : nom de section/gabarit non vide attendu"
        nom = nom.strip().lower()
        names_seen.append(nom)
        if kind == "moderne_chanson" and nom not in GENRE_SONG_SECTION_NAMES:
            return (f"{where}.nom : {nom!r} hors noms de forme chanson déclarée "
                    f"{list(GENRE_SONG_SECTION_NAMES)}")
        if kind == "sonate_classique" and nom != want_key:
            return (f"{where}.nom : {nom!r} != nom de forme sonate {want_key!r} "
                    "(exposition/developpement/reexposition nommés)")
        themes = entry.get("themes") or []
        if not isinstance(themes, (list, tuple)):
            return f"{where}.themes : liste attendue"
        for t_idx, theme in enumerate(themes):
            t_where = f"{where}.themes[{t_idx}]"
            if not isinstance(theme, Mapping) or set(theme) != {"nom", "start", "end", "region"}:
                return (f"{t_where} : objet {{nom, start, end, region}} exactement "
                        "attendu (aucune note)")
            if not isinstance(theme.get("nom"), str) or not theme["nom"].strip():
                return f"{t_where}.nom : nom de thème non vide attendu"
            start, end = theme.get("start"), theme.get("end")
            if not isinstance(start, int) or isinstance(start, bool) or start < 0 \
                    or not isinstance(end, int) or isinstance(end, bool) or end <= start:
                return f"{t_where} : span [start, end) d'entiers avec 0 <= start < end attendu"
            if theme.get("region") not in GENRE_THEME_REGIONS:
                return (f"{t_where}.region : {theme.get('region')!r} hors régions nommées "
                        f"{list(GENRE_THEME_REGIONS)}")
        solo = entry.get("solo")
        if solo is not None:
            solo_count += 1
            s_where = f"{where}.solo"
            if not isinstance(solo, Mapping) or set(solo) != {"partie", "start", "end", "mode"}:
                return (f"{s_where} : objet {{partie, start, end, mode}} exactement "
                        "attendu (aucune note)")
            partie = solo.get("partie")
            if not isinstance(partie, str) or partie.strip().lower() not in instrumentation:
                return (f"{s_where}.partie : {partie!r} hors instrumentation déclarée "
                        f"{instrumentation} (solo écrit nommé sur une partie déclarée)")
            start, end = solo.get("start"), solo.get("end")
            if not isinstance(start, int) or isinstance(start, bool) or start < 0 \
                    or not isinstance(end, int) or isinstance(end, bool) or end <= start:
                return f"{s_where} : span [start, end) d'entiers avec 0 <= start < end attendu"
            if solo.get("mode") not in GENRE_SOLO_MODES:
                return (f"{s_where}.mode : {solo.get('mode')!r} hors modes nommés "
                        f"{list(GENRE_SOLO_MODES)}")
    if kind == "moderne_chanson":
        for required in ("couplet", "refrain", "bridge"):
            if required not in names_seen:
                return (f"genre_body_template moderne_chanson : section {required!r} "
                        "absente des noms déclarés "
                        f"{names_seen} (forme chanson intro/couplet/refrain/bridge "
                        "incomplète, refus nommé)")
        if solo_count != 1:
            return (f"genre_body_template moderne_chanson : exactement un solo écrit "
                    f"nommé attendu, reçu {solo_count}")
    else:
        if solo_count:
            return ("genre_body_template sonate_classique : champ solo hors gabarit "
                    "sonate (thèmes exposition/developpement/reexposition, pas de "
                    "solo nommé déclaré)")
        expo_regions = [str(t.get("region")) for t in (entries[0].get("themes") or [])]
        if len(expo_regions) < 2 or expo_regions[0] != "tonique" or expo_regions[1] != "dominante":
            return ("genre_body_template sonate_classique.exposition : au moins deux "
                    "thèmes, le premier en région tonique et le second en région "
                    "dominante distincte, attendus")
        dev = entries[1].get("themes") or []
        if len(dev) < 1 or "motif" not in str(dev[0].get("nom") or "").lower():
            return ("genre_body_template sonate_classique.developpement : au moins un "
                    "thème motivique nommé ('motif' dans le nom) attendu")
        reexp_regions = [str(t.get("region")) for t in (entries[2].get("themes") or [])]
        if len(reexp_regions) < 2 or any(r != "tonique" for r in reexp_regions):
            return ("genre_body_template sonate_classique.reexposition : au moins deux "
                    "thèmes repris en région tonique attendus")
    return None

FIGURATION_PARAMETER = "figuration_by_section"
FIGURATION_PARAMETER_ALIAS = "figuration"
#: Patrons de figuration/texture (jamais de notes) : mélodique (une ligne)
#: et piano (plusieurs lignes du même instrument). ``none`` = squelette
#: homorythmique historique, conservé par défaut quand le paramètre absent.
FIGURATION_PATTERNS_MELODIC = ("none", "arpege", "passage", "silence", "basse_pontee")
FIGURATION_PATTERNS_PIANO = ("none", "plaque", "arpege", "pulsation", "silence",
                             "riff", "riff_transposition", "riff_augmentation",
                             "riff_fragmentation", "montuno_mg_ostinato_md_variation", "comping")
#: Patrons r51 jazz/blues : ``walking_bass`` (basse : une note par temps,
#: ligne conjointe publiee par mesure au generateur) reserve aux parties
#: dont l'allocation primaire est la ligne de basse ; ``comping`` (piano/
#: guitare : accords courts en contretemps declares, distincts du plaque).
FIGURATION_PATTERNS_BASS = ("none", "arpege", "passage", "silence", "basse_pontee", "walking_bass")
BASS_PARTS = frozenset({"double_bass", "voice_bass", "cello", "violoncello",
                        "bassoon", "trombone", "tuba"})
#: Patrons de batterie par section (chantier 50) : touches nominales GM1
#: canal 9 publiees par le generateur, gouvernees par l'unite prouvee
#: ``r50_batterie_canal9_dispersion`` (percussion_context v1, temoins
#: OPERC-160/OMPRD-386/OCMUS-105). ``backbeat`` = GM38 aux temps 2 et 4 ;
#: ``charleston`` = GM42 a chaque croche + GM44 pedale au temps 1 ;
#: ``backbeat_charleston`` = superposition des deux. Jamais de swing percu
#: promu : les rapports de ticks restent ceux de la grille declaree.
FIGURATION_PATTERNS_PERCUSSION = ("silence", "backbeat", "charleston", "backbeat_charleston",
                                  "rock_intro", "rock_couplet", "rock_refrain", "rock_bridge",
                                  "cinq_coups_3_2_p7", "cinq_coups_2_3_p7",
                                  "p7_3_2_gm42_superpose", "p7_2_3_gm42_superpose",
                                  "pr5_maracas_huit", "pr5_claves_huit")
PERCUSSION_PARTS = frozenset({"percussion", "timpani", "drums"})
FIGURATION_PATTERN_ALIASES = {
    "squelette": "none", "homorythmique": "none", "homorythmic": "none",
    "arpeggio": "arpege", "arpège": "arpege", "arpegio": "arpege",
    "passage": "passage", "passing": "passage", "voisinage": "passage",
    "neighbor": "passage", "broderie": "passage",
    "plaque": "plaque", "plaqué": "plaque", "blocked": "plaque", "chord": "plaque",
    "pulsation": "pulsation", "pulse": "pulsation",
    "silence": "silence", "rest": "silence", "soupir": "silence",
    "tacet": "silence", "repos": "silence",
    "backbeat": "backbeat", "charleston": "charleston", "hi_hat": "charleston",
    "charleston_pedale": "charleston",
    "backbeat_charleston": "backbeat_charleston", "batterie": "backbeat_charleston",
    "drums": "backbeat_charleston",
    "batterie_rock": "rock_couplet", "rock": "rock_couplet",
    "rock_intro": "rock_intro", "rock_couplet": "rock_couplet",
    "rock_refrain": "rock_refrain", "rock_bridge": "rock_bridge",
    "basse_pontee": "basse_pontee", "basse_poignee": "basse_pontee",
    "riff": "riff", "riff_transposition": "riff_transposition",
    "riff_augmentation": "riff_augmentation", "riff_fragmentation": "riff_fragmentation",
    "montuno": "montuno_mg_ostinato_md_variation",
    "clave_3_2": "cinq_coups_3_2_p7", "clave_2_3": "cinq_coups_2_3_p7",
    "cinq_coups_3_2": "cinq_coups_3_2_p7", "cinq_coups_2_3": "cinq_coups_2_3_p7",
    "maracas": "pr5_maracas_huit", "claves": "pr5_claves_huit",
    "walking": "walking_bass", "walking_bass": "walking_bass", "marche": "walking_bass",
    "comping": "comping", "comping_rythmique": "comping",
}
FIGURATION_PIANO_PARTS = frozenset({"piano", "organ", "guitar", "harp"})

#: Patrons r51 samba/bossa promus uniquement sur fragment cite des sources
#: imposees, mesure relue en ticks PPQ 480 (mesure 4/4 = 1920 ticks, cycle
#: deux mesures = 3840). Aucune touche/position hors fragment n'est promue :
#: les lignes sans ticks cites sont nommees dans ``R51_NON_PROMOTED``.
#: Decision nommee : la source P-7 interdit d'appeler ses cinq coups la
#: clave traditionnelle 3-2/2-3 ; les slugs publies disent donc
#: ``cinq_coups_*_p7``, jamais une authenticite de clave.
_R51_EIGHTHS_2M = [0, 240, 480, 720, 960, 1200, 1440, 1680,
                   1920, 2160, 2400, 2640, 2880, 3120, 3360, 3600]
R51_PATTERN_SOURCES: dict[str, dict[str, Any]] = {
    "cinq_coups_3_2_p7": {
        "source_path": "docs/courses/berklee-online/OMPRD-386.md",
        "heading": "P-7 — cinq coups par deux mesures : 3+2 ou 2+3 ne nomme pas un genre",
        "cycle_ticks_ppq480": [0, 720, 1440, 2400, 3120],
        "touches_by_tick": {76: [0, 720, 1440, 2400, 3120]},
        "touches_roles": {"76": "hi_wood_block_cinq_coups_p7"},
        "canal": 9, "ppq": 480, "mesures_cycle": 2,
        "decision_nom": "pas_clave_traditionnelle_source_p7",
    },
    "cinq_coups_2_3_p7": {
        "source_path": "docs/courses/berklee-online/OMPRD-386.md",
        "heading": "P-7 — cinq coups par deux mesures : 3+2 ou 2+3 ne nomme pas un genre",
        "cycle_ticks_ppq480": [0, 960, 1920, 2640, 3360],
        "touches_by_tick": {76: [0, 960, 1920, 2640, 3360]},
        "touches_roles": {"76": "hi_wood_block_cinq_coups_p7"},
        "canal": 9, "ppq": 480, "mesures_cycle": 2,
        "decision_nom": "pas_clave_traditionnelle_source_p7",
    },
    "p7_3_2_gm42_superpose": {
        "source_path": "docs/courses/berklee-online/OMPRD-386.md",
        "heading": "P-7 — cinq coups par deux mesures : 3+2 ou 2+3 ne nomme pas un genre",
        "cycle_ticks_ppq480": [0, 720, 1440, 2400, 3120],
        "touches_by_tick": {42: list(_R51_EIGHTHS_2M), 76: [0, 720, 1440, 2400, 3120]},
        "touches_roles": {"42": "closed_hi_hat_huit_croches_p7",
                          "76": "hi_wood_block_cinq_coups_p7"},
        "canal": 9, "ppq": 480, "mesures_cycle": 2,
        "decision_nom": "deux_lignes_p7_gm42_et_gm76_superposees_dans_la_source",
    },
    "p7_2_3_gm42_superpose": {
        "source_path": "docs/courses/berklee-online/OMPRD-386.md",
        "heading": "P-7 — cinq coups par deux mesures : 3+2 ou 2+3 ne nomme pas un genre",
        "cycle_ticks_ppq480": [0, 960, 1920, 2640, 3360],
        "touches_by_tick": {42: list(_R51_EIGHTHS_2M), 76: [0, 960, 1920, 2640, 3360]},
        "touches_roles": {"42": "closed_hi_hat_huit_croches_p7",
                          "76": "hi_wood_block_cinq_coups_p7"},
        "canal": 9, "ppq": 480, "mesures_cycle": 2,
        "decision_nom": "deux_lignes_p7_gm42_et_gm76_superposees_dans_la_source",
    },
    "pr5_maracas_huit": {
        "source_path": "docs/courses/berklee-online/OMPRD-386.md",
        "heading": "Témoin PR-5 — changer la percussion sans changer les attaques ni la dynamique numérique",
        "cycle_ticks_ppq480": list(_R51_EIGHTHS_2M[:8]),
        "touches_by_tick": {70: list(_R51_EIGHTHS_2M[:8])},
        "touches_roles": {"70": "maracas_pr5_huit_attaques_egales_par_mesure"},
        "canal": 9, "ppq": 480, "mesures_cycle": 1,
        "decision_nom": "substitution_timbre_pr5_grille_invariante",
    },
    "pr5_claves_huit": {
        "source_path": "docs/courses/berklee-online/OMPRD-386.md",
        "heading": "Témoin PR-5 — changer la percussion sans changer les attaques ni la dynamique numérique",
        "cycle_ticks_ppq480": list(_R51_EIGHTHS_2M[:8]),
        "touches_by_tick": {75: list(_R51_EIGHTHS_2M[:8])},
        "touches_roles": {"75": "claves_pr5_huit_attaques_egales_par_mesure"},
        "canal": 9, "ppq": 480, "mesures_cycle": 1,
        "decision_nom": "substitution_timbre_pr5_grille_invariante",
    },
    "montuno_mg_ostinato_md_variation": {
        "source_path": "docs/courses/berklee-online/OPIAN-300.md",
        "heading": "Q1 — Une main peut soutenir le cycle pendant que l’autre transforme la phrase",
        "cycle_ticks_ppq480": None,
        "touches_by_tick": {},
        "touches_roles": {},
        "canal": None, "ppq": 480, "mesures_cycle": 1,
        "decision_nom": "mains_non_encodees_au_dela_des_lignes_separees",
        "cellules_par_ligne": {
            "tenor": "pulsation_mg_ostinato", "bass": "pulsation_mg_ostinato",
            "alto": "arpege_md_variation", "soprano": "none_squelette_separe"},
        "limite_source": "aucun tick ni pitch de montuno dans le fragment : "
                         "subdivision moteur par slot, roles par ligne seulement",
    },
}
R51_DECISION_MAINS = (
    "decision_mains_non_encodees_au_dela_des_lignes_separees : les lignes "
    "tenor/bass (ostinato pulsation) et alto (variation arpege) sont des "
    "proxys de lignes separees, pas des mains ni des doigts encodes ; "
    "aucun doigte n'est produit (OPIAN-300 Q1/Q2, MIDI_PROXY attaques, "
    "AUDIO_REQUIRED/CONTEXT_REQUIRED pour geste et style)")
R51_NON_PROMOTED: tuple[dict[str, Any], ...] = (
    {"nom": "surdo_tamborim_touches_non_nommees_sources_imposees",
     "detail": "aucun des quatre fichiers imposes ne nomme surdo/tamborim ni "
               "leur touche GM : jamais rebaptises depuis GM70/75/76/42, qui "
               "gardent leurs noms PR-5/P-7"},
    {"nom": "teleco_teco_ticks_non_cites",
     "source_path": "docs/courses/berklee-online/OPIAN-300.md",
     "detail": "lecon 6 nomme le motif teleco-teco sans aucune position tick "
               "ni touche : ligne non promue, jamais reconstruite"},
    {"nom": "bossa_piano_positions_accords_non_cites",
     "source_path": "docs/courses/berklee-online/OPIAN-300.md",
     "heading": "Trier les indices avant de nommer le style",
     "detail": "roles grave gauche / accords droite cites sans positions "
               "ticks ni hauteurs : aucun patron bossa exact promu par analogie"},
    {"nom": "clave_traditionnelle_authentifiee",
     "source_path": "docs/courses/berklee-online/OMPRD-386.md",
     "heading": "P-7 — cinq coups par deux mesures : 3+2 ou 2+3 ne nomme pas un genre",
     "detail": "la source interdit le nom clave traditionnelle 3-2/2-3 pour "
               "ces cinq coups : slugs cinq_coups_*_p7 seulement"},
    {"nom": "forme_samba_authentique",
     "detail": "le gabarit intro/theme-A/variation-B/retour-A est un template "
               "declare de sections, pas une forme samba authentifiee par les "
               "sources imposees (retour A/B cite, nom de genre non cite)"},
    {"nom": "montuno_pitches_ticks_sources_absents",
     "source_path": "docs/courses/berklee-online/OPIAN-300.md",
     "heading": "Q1 — Une main peut soutenir le cycle pendant que l’autre transforme la phrase",
     "detail": "fraction roles seulement : pitches et ticks du montuno "
               "historique non cites, non promus ; cellules moteur nommees"},
)

# --- r51 : grille blues 12 mesures et swing ecrit -------------------------- #
#: Degres de la grille blues12 mesure par mesure (temoin du depot :
#: analysis/examples/jazz-idioms-execution.md, grille C7/F7/G7 en 4/4 ;
#: CM-373 : 12 mesures en trois plages A(1-4)/B(5-8)/C(9-12)). Chaque degre
#: est realise en dominante septieme (I->X7, IV->X7, V->X7) par
#: ``harmony.chords.realize`` via les etiquettes du plan — jamais le cycle
#: generique I-ii-V du remplissage par defaut.
BLUES12_DEGREES = ("I", "I", "I", "I", "IV", "IV", "I", "I", "V", "V", "I", "V")
BLUES12_UNIT = "r51_grille_blues_12_dominantes"
BLUES12_CONCEPTS = ("harmony.functional_unit_candidate", "harmony.dominant_continuation")
WALKING_COMPING_UNIT = "r51_walking_bass_comping"
SWING_WRITTEN_UNIT = "r51_swing_ecrit_ticks"
SWING_WRITTEN_CONCEPTS = ("rhythm.subdivision_alternatives", "rhythm.encoded_grouping")
#: Rapports de croches ecrits (temoins OPERC-160 a PPQ 480, noire constante) :
#: cle -> (split = fraction de noire de la premiere croche, ratio, ticks).
SWING_WRITTEN_RATIOS = {
    "two_to_one": {"split": (2, 3), "ratio": (2, 1), "ticks_per_quarter_480": (320, 160)},
    "three_to_two": {"split": (3, 5), "ratio": (3, 2), "ticks_per_quarter_480": (288, 192)},
}


def blues12_labels(roles: Mapping[str, str]) -> list[str]:
    """Etiquettes dominantes-septiemes de la grille blues12, mesure par mesure."""
    degree_labels = {
        "I": f"{roles['tonic']}7",
        "IV": f"{roles['plagal_predominant']}7",
        "V": f"{roles['dominant']}7",
    }
    return [degree_labels[degree] for degree in BLUES12_DEGREES]


def jazz_role_for_section(index: int, section_key: str, first_key: str) -> str:
    """Role jazz nomme d'une section (r51) : theme, improvisation ecrite, retour.

    Forme AABA (r52, CM-371) : S1 theme (A), S2 improvisation ecrite (A2,
    transformation citee du theme), S3 pont (B, jazz_role pont — jamais
    improvisation, jamais retour), S4 retour_theme (A reprise exacte).
    Hors AABA, les sections centrales restent improvisation_ecrite (ABA r51).
    """
    if index == 0:
        return "theme"
    if section_key == first_key and index > 0:
        return "retour_theme"
    if section_key in ("B", "pont") and index > 1:
        return "pont"
    return "improvisation_ecrite"


def canonical_figuration_pattern(value: Any) -> Optional[str]:
    if not isinstance(value, str):
        return None
    key = value.strip().lower()
    if key in FIGURATION_PATTERNS_MELODIC or key in FIGURATION_PATTERNS_PIANO \
            or key in FIGURATION_PATTERNS_PERCUSSION or key in FIGURATION_PATTERNS_BASS:
        return key
    return FIGURATION_PATTERN_ALIASES.get(key)

_MODAL_MODES = frozenset({"dorian", "phrygian", "lydian", "mixolydian", "locrian"})
_MAJOR_ALIASES = frozenset({"major", "ionian", "majeur"})
_MINOR_ALIASES = frozenset({"minor", "aeolian", "natural_minor", "mineur"})

_FORBIDDEN_PATTERNS = (
    re.compile(r"\baccord\s+([IViv][^\s,;.\"]*)\s+(?:interdit|exclu)"),
    re.compile(r"\b(?:interdire?|exclure|sans)\s+(?:l['’]accord\s+|les\s+accords?\s+|le\s+chiffrage\s+)?([IViv][^\s,;.\"]*)"),
    re.compile(r"\bpas\s+de\s+([IViv][^\s,;.\"]*)"),
)
_STRICT_CADENCE_RE = re.compile(r"\b(exig\w*|requis\w*|obligatoire|interdit\w*)\b[^.\n]{0,40}?\b(authentique|plagal\w*)\b"
                                r"|\b(authentique|plagal\w*)\b[^.\n]{0,40}?\b(exig\w*|requis\w*|obligatoire|interdit\w*)\b")


class PlanRejected(ValueError):
    """Entrée structurellement invalide : rien n'est planifié."""


def _figuration_parameter_problem(value: Any) -> Optional[str]:
    """Contrôle structurel du paramètre de figuration (aucune note admise)."""
    if not isinstance(value, Mapping) or not value:
        return "figuration_by_section : objet non vide {section_id: {partie: patron}} attendu"
    for section_key, entry in value.items():
        if not isinstance(section_key, str) or not section_key.strip():
            return f"figuration_by_section : clé de section illisible {section_key!r}"
        if not isinstance(entry, Mapping) or not entry:
            return (f"figuration_by_section.{section_key} : objet non vide "
                    "{instrument_key: patron} attendu (aucune note)")
        for part_key, pat in entry.items():
            if not isinstance(part_key, str) or not part_key.strip():
                return f"figuration_by_section.{section_key} : clé de partie illisible {part_key!r}"
            pattern = pat.get("pattern") if isinstance(pat, Mapping) else pat
            if canonical_figuration_pattern(pattern) is None:
                allowed = sorted(set(FIGURATION_PATTERNS_MELODIC) | set(FIGURATION_PATTERNS_PIANO)
                                 | set(FIGURATION_PATTERNS_PERCUSSION) | set(FIGURATION_PATTERNS_BASS))
                return (f"figuration_by_section.{section_key}.{part_key} : patron "
                        f"{pattern!r} hors vocabulaire de patrons {allowed} "
                        "ou sans unité prouvée associée ; refus nommé, jamais promu")
            if isinstance(pat, Mapping):
                for extra in sorted(set(pat) - {"pattern", "vocabulary_unit"}):
                    return (f"figuration_by_section.{section_key}.{part_key} : champ "
                            f"{extra!r} hors contrat (patron + éventuelle unité déclarée "
                            "seulement ; aucune note)")
                unit = pat.get("vocabulary_unit")
                if unit is not None and (not isinstance(unit, str) or not unit.strip()):
                    return (f"figuration_by_section.{section_key}.{part_key} : "
                            "vocabulary_unit illisible")
    return None


def _meter_by_section_problem(value: Any) -> Optional[str]:
    """Contrôle structurel {section: {numerator, denominator}} (aucune note)."""
    if not isinstance(value, Mapping) or not value:
        return ("meter_by_section : objet non vide {section_id|section_key: "
                "{numerator, denominator}} attendu")
    for section_key, entry in value.items():
        if not isinstance(section_key, str) or not section_key.strip():
            return f"meter_by_section : clé de section illisible {section_key!r}"
        if not isinstance(entry, Mapping) or set(entry) != {"numerator", "denominator"}:
            return (f"meter_by_section.{section_key} : objet "
                    "{numerator, denominator} exactement attendu (aucune note)")
        num, den = entry.get("numerator"), entry.get("denominator")
        if not isinstance(num, int) or isinstance(num, bool) or not 2 <= num <= 12:
            return f"meter_by_section.{section_key}.numerator : entier dans [2, 12] attendu"
        if den not in (2, 3, 4, 6, 8, 12):
            return (f"meter_by_section.{section_key}.denominator : valeur dans "
                    "[2, 3, 4, 6, 8, 12] attendue")
    return None


# Gabarits modernes/classiques de premier rang (r50). La forme chanson
# (intro/couplet/refrain/bridge) n'est PAS prouvée r50
# (lacune.formes_chanson_intro_couplet_refrain_bridge, décision
# d_detecteur_nouveau_requis_gel_r43 ; unité hypothèse
# hyp_structures_chanson_actuelle) : jamais promue section détectée. Les
# formes classiques Intent restent ancrées sur leurs sections déclarées.
_GABARIT_EQUIVALENCES = {
    "strophic": ("couplet", "équivalence nommée strophic/couplet-1..3 : strophes "
                 "déclarées par l'Intent, jamais une forme chanson détectée"),
    "rondo": ("refrain/épisode", "équivalence nommée refrain/épisode : refrain récurrent "
              "et épisodes déclarés par l'Intent, jamais une forme chanson détectée"),
    "sonata": ("exposition/développement/reprise", "équivalence nommée exposition/"
               "développement/réexposition : gabarit classique déclaré par l'Intent"),
    "theme_and_variations": ("thème/variations", "équivalence nommée thème/variations : "
                             "gabarit classique déclaré par l'Intent"),
    "aaba": ("AABA", "équivalence nommée AABA (A/A2/B/A, CM-371 forme standard de "
             "chanson jazz en phrases de huit mesures relue par comparaison, "
             "pas par étiquetage) : gabarit déclaré par l'Intent, jamais une "
             "forme détectée"),
}


def _gabarit_for_form(form: str, form_template: Sequence[Any]) -> dict[str, Any]:
    keys = [str(item[0]) for item in form_template]
    named, equivalence = _GABARIT_EQUIVALENCES.get(
        form, ("section", f"équivalence nommée sections {keys} : gabarit déclaré "
               "par l'Intent, jamais une forme chanson détectée"))
    gabarit = {
        "gabarit": form,
        "statut": "gabarit_de_premier_rang",
        "equivalence": equivalence,
        "ancrage": (f"sections planifiées {keys}" if keys else None),
        "jamais_promu_section_detectee": True,
        "forme_chanson_prouvee_r50": False,
        "forme_chanson_prouvee_r51": False,
        "decisions_non_promues_r50": [
            "lacune.formes_chanson_intro_couplet_refrain_bridge",
            "lacune.role_solo_nomme"],
        "unite_hypothese_non_selectionnable": "hyp_structures_chanson_actuelle",
        "rôle_ancre": named,
    }
    if form == "song":
        # r51 : MHIS-322 (couplet/refrain, entrees guitare/basse/batterie,
        # fenetre intro+couplet) et MLAN-335 (couplets/reprises/
        # developpements instrumentaux) attestent ces cles declarees ;
        # unite prouvee r51_structure_chanson, sections jamais detectees.
        gabarit.update({
            "equivalence": ("structure chanson nommée r51 intro/couplet/refrain/"
                            "bridge/refrain : gabarit declare par l'Intent (form=song), "
                            "jamais une forme chanson detectee"),
            "rôle_ancre": "intro/couplet/refrain/bridge/refrain",
            "forme_chanson_prouvee_r51": True,
            "decisions_non_promues_r50": [],
            "unite_r51": "r51_structure_chanson",
            "sources_r51": [
                "docs/courses/berklee/MHIS-322.md:13",
                "docs/courses/berklee/MHIS-322.md:35",
                "docs/courses/berklee/MLAN-335.md:13",
                "docs/courses/berklee/MLAN-335.md:15"],
            "positions_sections": keys,
        })
    return gabarit


def _meter_at_slot_problem(value: Any) -> Optional[str]:
    if not isinstance(value, Mapping) or not value:
        return ("meter_at_slot : objet non vide {section_id|section_key: "
                "{position: {numerator, denominator}}} attendu (aucune note)")
    for section_key, entry in value.items():
        if not isinstance(section_key, str) or not section_key.strip():
            return f"meter_at_slot : clé de section illisible {section_key!r}"
        if not isinstance(entry, Mapping) or not entry:
            return (f"meter_at_slot.{section_key} : objet non vide "
                    "{position: {numerator, denominator}} attendu")
        for pos_key, meter in entry.items():
            if not isinstance(pos_key, (int, str)) \
                    or (isinstance(pos_key, str) and not pos_key.strip().isdigit()) \
                    or (isinstance(pos_key, int) and isinstance(pos_key, bool)) \
                    or (isinstance(pos_key, int) and pos_key < 0):
                return f"meter_at_slot.{section_key} : position illisible {pos_key!r}"
            if not isinstance(meter, Mapping) or set(meter) != {"numerator", "denominator"}:
                return (f"meter_at_slot.{section_key}.{pos_key} : objet "
                        "{numerator, denominator} exactement attendu")
            num, den = meter.get("numerator"), meter.get("denominator")
            if not isinstance(num, int) or isinstance(num, bool) or not 2 <= num <= 12:
                return f"meter_at_slot.{section_key}.{pos_key}.numerator : entier [2, 12]"
            if den not in (2, 3, 4, 6, 8, 12):
                return f"meter_at_slot.{section_key}.{pos_key}.denominator : [2,3,4,6,8,12]"
    return None


def _silences_at_slot_problem(value: Any) -> Optional[str]:
    if not isinstance(value, Mapping) or not value:
        return ("silences_at_slot : objet non vide {section_id|section_key: "
                "{partie: [positions]}} attendu (aucune note)")
    for section_key, entry in value.items():
        if not isinstance(section_key, str) or not section_key.strip():
            return f"silences_at_slot : clé de section illisible {section_key!r}"
        if not isinstance(entry, Mapping) or not entry:
            return f"silences_at_slot.{section_key} : objet non vide attendu"
        for part_key, positions in entry.items():
            if not isinstance(part_key, str) or not part_key.strip():
                return f"silences_at_slot.{section_key} : clé de partie illisible {part_key!r}"
            if isinstance(positions, (str, bytes)) or not isinstance(positions, (list, tuple)) \
                    or not positions:
                return (f"silences_at_slot.{section_key}.{part_key} : liste non vide "
                        "de positions (entiers >= 0) attendue")
            for pos in positions:
                if not isinstance(pos, int) or isinstance(pos, bool) or pos < 0:
                    return (f"silences_at_slot.{section_key}.{part_key} : "
                            f"position illisible {pos!r}")
    return None


_ROLES_ALLOWED = frozenset({
    "soliste", "accompagnement", "tacet", "alternance", "batterie", "basse",
    "melodie_principale", "harmonie", "solo", "accompaniment",
    "alternating", "tacet",
})


def _roles_by_section_problem(value: Any) -> Optional[str]:
    if not isinstance(value, Mapping) or not value:
        return ("roles_by_section : objet non vide {section_id|section_key: "
                "{partie: rôle}} attendu (aucune note)")
    for section_key, entry in value.items():
        if not isinstance(section_key, str) or not section_key.strip():
            return f"roles_by_section : clé de section illisible {section_key!r}"
        if not isinstance(entry, Mapping) or not entry:
            return f"roles_by_section.{section_key} : objet non vide attendu"
        for part_key, role in entry.items():
            if not isinstance(part_key, str) or not part_key.strip():
                return f"roles_by_section.{section_key} : clé de partie illisible {part_key!r}"
            norm = str(role).strip().lower() if isinstance(role, str) else ""
            if norm not in _ROLES_ALLOWED and canonical_figuration_pattern(role) is None:
                return (f"roles_by_section.{section_key}.{part_key} : rôle "
                        f"{role!r} hors vocabulaire de rôles alternés/solos "
                        "(soliste/solo, accompagnement, tacet, alternance, batterie...)")
    return None


def _section_meter(section_id: str, section_key: str, accepted: Mapping[str, Any],
                   default_numerator: int, default_denominator: int) -> dict[str, Any]:
    """Métrique effective d'une section : override déclaré ou défaut global."""
    raw = accepted.get("meter_by_section") or {}
    entry = None
    if isinstance(raw, Mapping):
        if section_id in raw:
            entry = raw[section_id]
        elif section_key in raw:
            entry = raw[section_key]
    if isinstance(entry, Mapping):
        return {"numerator": int(entry["numerator"]),
                "denominator": int(entry["denominator"]), "source": "llm_parameter"}
    return {"numerator": int(default_numerator), "denominator": int(default_denominator),
            "source": "llm_parameter" if "meter_numerator" in accepted
            or "meter_denominator" in accepted else "plan_default"}


def _meter_at_slot_for(section_id: str, section_key: str,
                       accepted: Mapping[str, Any]) -> dict[int, dict[str, Any]]:
    """Calendrier intra-section déclaré : {position: {numerator, denominator}}."""
    raw = accepted.get("meter_at_slot") or {}
    entry: Mapping[str, Any] = {}
    if isinstance(raw, Mapping):
        if section_id in raw:
            entry = raw[section_id]
        elif section_key in raw:
            entry = raw[section_key]
    out: dict[int, dict[str, Any]] = {}
    if isinstance(entry, Mapping):
        for pos_key, meter in entry.items():
            try:
                pos = int(pos_key)
            except (TypeError, ValueError):
                continue
            if pos < 0 or not isinstance(meter, Mapping):
                continue
            out[pos] = {"numerator": int(meter["numerator"]),
                        "denominator": int(meter["denominator"]),
                        "source": "llm_parameter"}
    return out


def _section_param_entry(section_id: str, section_key: str,
                         raw: Any) -> Mapping[str, Any]:
    if isinstance(raw, Mapping):
        if section_id in raw and isinstance(raw[section_id], Mapping):
            return raw[section_id]
        if section_key in raw and isinstance(raw[section_key], Mapping):
            return raw[section_key]
    return {}


def validate_plan_parameters(candidate: Any, intent: Any) -> tuple[dict[str, Any], list[dict[str, Any]], list[dict[str, Any]]]:
    """Valide les paramètres de plan contre la liste blanche.

    Retourne (acceptés, rejetés, conflits). Un paramètre touchant un champ
    verrouillé produit à la fois un rejet et un conflit nommé.
    """
    accepted: dict[str, Any] = {}
    rejected: list[dict[str, Any]] = []
    conflicts: list[dict[str, Any]] = []
    if candidate is None:
        candidate = {}
    if isinstance(candidate, Mapping) and FIGURATION_PARAMETER_ALIAS in candidate \
            and FIGURATION_PARAMETER not in candidate:
        candidate = {**dict(candidate), FIGURATION_PARAMETER: candidate[FIGURATION_PARAMETER_ALIAS]}
        candidate.pop(FIGURATION_PARAMETER_ALIAS, None)
    if not isinstance(candidate, Mapping):
        rejected.append({"parameter": "<racine>", "reason": f"objet attendu, reçu {type(candidate).__name__}"})
        return accepted, rejected, conflicts
    lockings: Mapping[str, Any] = intent.lockings or {}
    locked_duration = lockings.get("duration") if isinstance(lockings, Mapping) else None
    locked_bars = locked_duration.get("bars") if isinstance(locked_duration, Mapping) else None
    for key in sorted(str(k) for k in candidate):
        value = candidate[key]
        def reject(reason: str, *, conflict_kind: str | None = None) -> None:
            rejected.append({"parameter": key, "value": repr(value)[:120], "reason": reason})
            if conflict_kind:
                conflicts.append({"kind": conflict_kind, "parameter": key, "value": repr(value)[:120],
                                  "detail": reason, "sources": [{"source_kind": "locked_field", "field": "duration"}]})
        if key not in PARAMETER_SPECS:
            reject("paramètre hors liste blanche du plan (aucune note, aucun champ libre accepté)")
            continue
        spec = PARAMETER_SPECS[key]
        if key == "bars_per_section" and locked_bars is not None:
            reject("bars_per_section modifierait le nombre de mesures verrouillé (duration.bars)",
                   conflict_kind="locked_override_attempt")
            continue
        kind = spec["type"]
        if kind == "figuration":
            problem = _figuration_parameter_problem(value)
            if problem:
                reject(problem)
            else:
                accepted[key] = value
        elif kind == "meter_by_section":
            problem = _meter_by_section_problem(value)
            if problem:
                reject(problem)
            else:
                accepted[key] = value
        elif kind == "meter_at_slot":
            problem = _meter_at_slot_problem(value)
            if problem:
                reject(problem)
            else:
                accepted[key] = value
        elif kind == "silences_at_slot":
            problem = _silences_at_slot_problem(value)
            if problem:
                reject(problem)
            else:
                accepted[key] = value
        elif kind == "roles_by_section":
            problem = _roles_by_section_problem(value)
            if problem:
                reject(problem)
            else:
                accepted[key] = value
        elif kind == "genre_body_template":
            problem = _genre_body_template_problem(value, intent)
            if problem:
                reject(problem)
            else:
                accepted[key] = value
        elif kind == "genre_r52":
            problem = _genre_r52_problem(value)
            if problem:
                reject(problem)
            else:
                accepted[key] = GENRE_R52_ALIASES.get(
                    str(value).strip().lower(), "none") if str(value).strip().lower() != "none" else "none"
        elif kind == "bass_governing_by_section":
            problem = _bass_governing_problem(value, intent)
            if problem:
                reject(problem)
            else:
                _template = FORM_SECTIONS.get(str(intent.form), ())
                _keys = [t[0] for t in _template]
                _normalized: dict[str, Any] = {}
                for _sk, _entry in dict(value).items():
                    _sid = f"S{_keys.index(str(_sk).strip()) + 1}" if str(_sk).strip() in _keys else str(_sk).strip()
                    _seat = {"role": BASS_GOVERNING_ROLE_ALIASES[str(_entry["role"]).strip().lower()]}
                    if _entry.get("registre") is not None:
                        _seat["registre"] = [int(_entry["registre"][0]), int(_entry["registre"][1])]
                    _normalized[_sid] = _seat
                accepted[key] = _normalized
        elif kind == "lead_roles_by_section":
            problem = _lead_roles_problem(value, intent)
            if problem:
                reject(problem)
            else:
                _template = FORM_SECTIONS.get(str(intent.form), ())
                _keys = [t[0] for t in _template]
                _normalized: dict[str, Any] = {}
                for _sk, _entry in dict(value).items():
                    _sid = f"S{_keys.index(str(_sk).strip()) + 1}" if str(_sk).strip() in _keys else str(_sk).strip()
                    def _sub(_part: str, _aliases: dict) -> dict[str, Any]:
                        _raw = dict(_entry.get(_part) or {})
                        _seat: dict[str, Any] = {"etat": _aliases[str(_raw.get("etat") or "").strip().lower()]}
                        if _raw.get("registre") is not None:
                            _seat["registre"] = [int(_raw["registre"][0]), int(_raw["registre"][1])]
                        if _part == "voix" and _raw.get("syllabes") is not None:
                            _seat["syllabes"] = [str(s) for s in _raw["syllabes"]]
                        return _seat
                    _seat_all: dict[str, Any] = {
                        "porte": LEAD_ROLE_CARRIER_ALIASES[str(_entry["porte"]).strip().lower()],
                        "voix": _sub("voix", LEAD_VOICE_ETAT_ALIASES),
                        "guitare_rythmique": _sub("guitare_rythmique", LEAD_G1_ETAT_ALIASES),
                        "guitare_lead": _sub("guitare_lead", LEAD_G2_ETAT_ALIASES),
                    }
                    if isinstance(_entry.get("solo"), Mapping):
                        _seat_all["solo"] = {
                            "partie": str(_entry["solo"].get("partie") or "").strip().lower(),
                            "mode": str(_entry["solo"].get("mode") or "")}
                    _normalized[_sid] = _seat_all
                accepted[key] = _normalized
        elif kind == "alternative_structure":
            problem = _alternative_structure_problem(value, intent)
            if problem:
                reject(problem)
            else:
                _template = FORM_SECTIONS.get(str(intent.form), ())
                _keys = [t[0] for t in _template]
                _normalized = {}
                for _sk, _entry in dict(value).items():
                    _sid = f"S{_keys.index(str(_sk).strip()) + 1}" if str(_sk).strip() in _keys else str(_sk).strip()
                    _seat = {"nom": ALTERNATIVE_NOM_A_ROUTE[str(_entry["nom"]).strip().lower()]}
                    if _entry.get("densite") is not None:
                        _seat["densite"] = str(_entry["densite"])
                    if _entry.get("rupture") is not None:
                        _seat["rupture"] = str(_entry["rupture"])
                    _normalized[_sid] = _seat
                accepted[key] = _normalized
        elif kind == "melodic_objectives":
            problem = _melodic_objectives_problem(value)
            if problem:
                reject(problem)
            else:
                accepted[key] = value
        elif kind == "bool" and not isinstance(value, bool):
            reject("booléen attendu")
        elif kind == "int" and (not isinstance(value, int) or isinstance(value, bool)
                                or not spec["min"] <= value <= spec["max"]):
            reject(f"entier dans [{spec['min']}, {spec['max']}] attendu")
        elif kind == "number" and (not isinstance(value, (int, float)) or isinstance(value, bool)
                                  or not spec["min"] <= float(value) <= spec["max"]):
            reject(f"nombre dans [{spec['min']}, {spec['max']}] attendu")
        elif kind == "enum" and value not in spec["values"]:
            reject(f"valeur dans {list(spec['values'])} attendue")
        else:
            accepted[key] = value
    return accepted, rejected, conflicts


@dataclass(frozen=True)
class CompositionPlan:
    status: str  # "proposed" | "conflicted"
    intent_dict: dict[str, Any]
    intent_sha256: str
    key_block: dict[str, Any]
    sources: dict[str, Any]
    sections: tuple[dict[str, Any], ...]
    harmonic_trajectory: dict[str, Any]
    motifs: tuple[dict[str, Any], ...]
    rhythm: dict[str, Any]
    texture: dict[str, Any]
    constraints_block: dict[str, Any]
    preferences: tuple[dict[str, Any], ...]
    decisions: tuple[dict[str, Any], ...]
    conflicts: tuple[dict[str, Any], ...]
    parameters: dict[str, Any]
    alerts: tuple[dict[str, Any], ...] = ()
    limits: tuple[str, ...] = ()

    @property
    def executable(self) -> bool:
        return self.status == "proposed" and not self.conflicts

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": PLAN_SCHEMA_VERSION,
            "status": self.status,
            "executable": self.executable,
            "intent": self.intent_dict,
            "intent_canonical_sha256": self.intent_sha256,
            "key": self.key_block,
            "plan_parameters": self.parameters,
            "sources": self.sources,
            "sections": list(self.sections),
            "harmonic_trajectory": self.harmonic_trajectory,
            "motifs_and_transformations": list(self.motifs),
            "rhythm": self.rhythm,
            "texture_and_roles": self.texture,
            "constraints": self.constraints_block,
            "preferences": list(self.preferences),
            "decisions": list(self.decisions),
            "conflicts": list(self.conflicts),
            "alerts": list(self.alerts),
            "limits": list(self.limits),
        }

    def canonical_sha256(self) -> str:
        raw = json.dumps(self.to_dict(), sort_keys=True, ensure_ascii=False, separators=(",", ":"))
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "CompositionPlan":
        if not isinstance(data, Mapping) or data.get("schema_version") != PLAN_SCHEMA_VERSION:
            raise PlanRejected(f"schéma {data.get('schema_version') if isinstance(data, Mapping) else type(data).__name__!r} != {PLAN_SCHEMA_VERSION!r}")
        for key in ("status", "intent", "key", "sections", "decisions", "conflicts"):
            if key not in data:
                raise PlanRejected(f"plan incomplet : champ {key!r} manquant")
        plan = cls(
            status=str(data["status"]),
            intent_dict=dict(data["intent"]),
            intent_sha256=str(data.get("intent_canonical_sha256") or ""),
            key_block=dict(data.get("key") or {}),
            sources=dict(data.get("sources") or {}),
            sections=tuple(data.get("sections") or ()),
            harmonic_trajectory=dict(data.get("harmonic_trajectory") or {}),
            motifs=tuple(data.get("motifs_and_transformations") or ()),
            rhythm=dict(data.get("rhythm") or {}),
            texture=dict(data.get("texture_and_roles") or {}),
            constraints_block=dict(data.get("constraints") or {}),
            preferences=tuple(data.get("preferences") or ()),
            decisions=tuple(data.get("decisions") or ()),
            conflicts=tuple(data.get("conflicts") or ()),
            parameters=dict(data.get("plan_parameters") or {}),
            alerts=tuple(data.get("alerts") or ()),
            limits=tuple(data.get("limits") or ()),
        )
        missing = verify_traceability(plan)
        if missing:
            raise PlanRejected("décisions sans source traçable : " + "; ".join(missing[:5]))
        return plan


def verify_traceability(plan: CompositionPlan) -> list[str]:
    """Chaque décision référence un trait source, un champ Intent, un verrou,
    un paramètre accepté ou un défaut déclaré du planificateur."""
    trait_refs = {(t.get("piece_id"), t.get("trait_id")) for t in plan.sources.get("traits") or []}
    intent_fields = set(plan.intent_dict) | {"duration.bars", "tonality.tonic", "tonality.mode"}
    problems: list[str] = []
    accepted_params = set((plan.parameters.get("accepted") or {}).keys())
    for decision in plan.decisions:
        sources = decision.get("sources") or []
        if not sources:
            problems.append(f"décision {decision.get('id')!r} sans source")
            continue
        for src in sources:
            kind = src.get("source_kind")
            if kind == "trait":
                if (src.get("piece_id"), src.get("trait_id")) not in trait_refs:
                    problems.append(f"décision {decision.get('id')!r} : trait source absent des sources du plan ({src.get('trait_id')!r})")
            elif kind in ("intent_field", "locked_field"):
                if src.get("field") not in intent_fields and src.get("field") not in (plan.intent_dict.get("lockings") or {}):
                    problems.append(f"décision {decision.get('id')!r} : champ Intent inconnu {src.get('field')!r}")
            elif kind == "llm_parameter":
                if src.get("parameter") not in accepted_params:
                    problems.append(f"décision {decision.get('id')!r} : paramètre non accepté cité {src.get('parameter')!r}")
            elif kind == "vocabulary":
                if not src.get("unit_id") or not src.get("concept_id") or not src.get("evidence_ref"):
                    problems.append(f"décision {decision.get('id')!r} : citation vocabulaire incomplète {src!r}")
            elif kind != "plan_default":
                problems.append(f"décision {decision.get('id')!r} : type de source inconnu {kind!r}")
    return problems


def _intent_source(field_name: str) -> dict[str, Any]:
    return {"source_kind": "intent_field", "field": field_name}


def _locked_source(field_name: str) -> dict[str, Any]:
    return {"source_kind": "locked_field", "field": field_name}


def _trait_source(piece_id: Any, trait_id: Any) -> dict[str, Any]:
    return {"source_kind": "trait", "piece_id": piece_id, "trait_id": trait_id}


def _retained_traits(search_result: Any) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    traits: list[dict[str, Any]] = []
    alerts: list[dict[str, Any]] = []
    if not isinstance(search_result, Mapping):
        return traits, alerts
    alerts = [dict(a) for a in search_result.get("alerts") or [] if isinstance(a, Mapping)]
    seen: set[tuple[Any, Any]] = set()
    for suggestion in search_result.get("suggestions") or []:
        if not isinstance(suggestion, Mapping):
            continue
        for cited in suggestion.get("cited_traits") or []:
            if not isinstance(cited, Mapping) or not cited.get("trait_id"):
                continue
            key = (suggestion.get("piece_id"), cited.get("trait_id"))
            if key in seen:
                continue
            seen.add(key)
            prov = cited.get("provenance") if isinstance(cited.get("provenance"), Mapping) else {}
            traits.append({
                "piece_id": suggestion.get("piece_id"),
                "trait_id": cited.get("trait_id"),
                "kind": cited.get("kind"),
                "detector": cited.get("detector"),
                "concept_ids": list(cited.get("concept_ids") or []),
                "scope_kind": cited.get("scope_kind"),
                "functions_derived": list(cited.get("functions_derived") or []),
                "abstraction": cited.get("abstraction") if isinstance(cited.get("abstraction"), Mapping) else {},
                "matched_requested": [m.get("requested") for m in suggestion.get("matched_requests") or []
                                       if isinstance(m, Mapping) and m.get("trait_id") == cited.get("trait_id")],
                "provenance": {
                    "piece_id": suggestion.get("piece_id"),
                    "report_input_fingerprint": prov.get("report_input_fingerprint") or suggestion.get("report_fingerprint"),
                    "report_file_sha256": prov.get("report_file_sha256") or suggestion.get("report_file_sha256"),
                    "midi_sha256": prov.get("midi_sha256") or suggestion.get("midi_sha256"),
                    "evidence_observation_ids": list(prov.get("evidence_observation_ids") or []),
                },
                "limits": list(cited.get("limits") or []),
            })
    traits.sort(key=lambda t: (str(t["piece_id"]), str(t["trait_id"])))
    return traits, alerts


def _strict_cadence_and_forbidden(intent: Any) -> tuple[dict[str, str], list[str]]:
    strict: dict[str, str] = {}
    for text in intent.constraints:
        low = text.lower()
        m = _STRICT_CADENCE_RE.search(low)
        if not m:
            continue
        groups = [g for g in m.groups() if g]
        cadence_word = next((g for g in groups if g.startswith(("authentique", "plagal"))), "")
        kind = "authentic" if cadence_word.startswith("authentique") else "plagal"
        actuator = next((g for g in groups if g != cadence_word), "")
        if "interdit" in actuator:
            strict.setdefault(f"forbidden_{kind}", text)
        else:
            strict.setdefault(kind, text)
    forbidden: list[str] = []
    for text in intent.constraints:
        for pattern in _FORBIDDEN_PATTERNS:
            for match in pattern.finditer(text):
                label = match.group(1).strip(" ,;.")
                if label and label.lower() not in ("l", "les", "pas"):
                    forbidden.append(label)
    return strict, sorted(set(forbidden))


def _harmony_key(intent: Any) -> tuple[dict[str, Any], Any, str]:
    from anamu.harmony.pitch import Key
    tonic = str(intent.tonality.get("tonic") or "C")
    mode = str(intent.tonality.get("mode") or "major").lower()
    if mode in _MAJOR_ALIASES:
        stack, canonical, suffix = "harmony.major_minor", "major", ""
    elif mode in _MINOR_ALIASES:
        stack, canonical, suffix = "harmony.major_minor", "minor", "m"
    elif mode in _MODAL_MODES:
        return ({"tonic": tonic, "mode": mode, "evaluation_stack": "tonal.modal",
                 "evaluators": ["anamu.tonal.degrees", "anamu.tonal.function.realize_roman",
                                "anamu.tonal.journey.read_chord_all", "anamu.domains.harmony.cadences.classify_cadence"]}, None, "tonal.modal")
    else:  # pragma: no cover - Intent déjà validé
        raise PlanRejected(f"mode non planifiable : {mode!r}")
    key = Key.parse(f"{tonic}{suffix}")
    return ({"tonic": key.to_dict()["tonic"], "mode": canonical, "evaluation_stack": stack,
             "evaluators": ["anamu.harmony.chords.realize", "anamu.harmony.progression.analyze",
                            "anamu.harmony.functions.predominant_candidates",
                            "anamu.rootmotion.compose.compose_dominant_chain"]}, key, "harmony.major_minor")


def _degree_labels_modal(tonic: str, mode: str) -> dict[int, str]:
    from anamu.harmony.pitch import parse_tonic
    from anamu.tonal.degrees import degree_alteration, diatonic_quality, mode_by_name, roman_for_degree
    resolved = mode_by_name(mode)
    pc = parse_tonic(tonic)
    labels: dict[int, str] = {}
    for degree in range(1, 8):
        root_pc = (pc + resolved.intervals[degree - 1]) % 12
        quality = diatonic_quality(pc, mode, root_pc, 3)
        label = roman_for_degree(degree, degree_alteration(mode, degree), quality in ("min", "dim"))
        if quality == "dim":
            label += "°"
        elif quality == "aug":
            label += "+"
        labels[degree] = label
    return labels


def _fill_labels(labels_by_role: dict[str, str], count: int, closing: str, cadence_kind: str) -> list[str]:
    """Repli générique historique — n'est plus la source par défaut (r47).

    Conservé uniquement comme repli explicite nommé ``generic_fallback_explicit``
    (r48 : paramètre explicite forcé ou registre par défaut illisible).
    """
    prefix_cycle = [labels_by_role["tonic"], labels_by_role["submediant"], labels_by_role["tonic"], labels_by_role["predominant"]]
    if closing == "final" and cadence_kind == "plagal":
        closing_pair = [labels_by_role["plagal_predominant"], labels_by_role["tonic"]]
    elif closing == "final":
        closing_pair = [labels_by_role["dominant"], labels_by_role["tonic"]]
        if count >= 3:
            closing_pair = [labels_by_role["predominant"], labels_by_role["dominant"], labels_by_role["tonic"]]
    elif closing == "open":
        closing_pair = [labels_by_role["dominant"]]
    else:
        closing_pair = [labels_by_role["predominant"]]
    room = max(0, count - len(closing_pair))
    fill = [prefix_cycle[i % len(prefix_cycle)] for i in range(room)]
    return (fill + closing_pair)[:count] if count >= len(closing_pair) else closing_pair[-count:]


# Unités prouvées du vocabulaire r47 consommées par le planificateur.
# Aucune règle musicale nouvelle : le schéma prédominant → dominante porte
# les emplacements intérieurs, le schéma de cadence porte les articulations
# (fermeture de section / clôture finale) ; l'évaluateur du domaine reste
# seul juge de la cadence effectivement lue.
_VOCAB_SCHEMA_UNIT = "schema_predominant_dominante"
_VOCAB_SCHEMA_CONCEPTS = ("harmony.predominant_path", "harmony.dominant_continuation")
_VOCAB_CADENCE_UNIT = "cadence_schema_arrivee"
_VOCAB_CADENCE_CONCEPTS = ("harmony.cadential_arrival_shape", "form.cadential_trajectory")
_VOCAB_SECTION_UNIT = "section_forme_retours_contrastes"
_VOCAB_SECTION_CONCEPT = "form.independent_returns"
# --- Unités prouvées r50 consommées par position sur le corps entier -------- #
_BODY_RETURN_UNIT = "r49_continuation_retour_contextuels"
_BODY_RETURN_CONCEPT = "form.harmonic_return_context"
_BODY_RETURN_COMBINATOIRE = "retour_dominante_tonique"
_R50_SWING_UNIT = "r50_rythme_swing_subdivisions_ticks"
_R50_SWING_CONCEPTS = ("rhythm.metric_grouping_change", "rhythm.encoded_grouping")
_R50_CLOCK_UNIT = "r50_horloge_metrique_ticks"
_R50_CLOCK_CONCEPT = "rhythm.metric_clock_relation"
_R50_GRID_UNIT = "r50_grille_notation_alignement_temoin"
_R50_GRID_CONCEPT = "rhythm.notated_grid"
_R50_EXCHANGE_UNIT = "r50_echanges_reciproques_alternance_prouvee"
_R50_EXCHANGE_CONCEPT = "orchestration.reciprocal_exchange"
_R50_BATTERIE_UNIT = "r50_batterie_canal9_dispersion"
_VOCAB_MOTIF_UNITS = (
    "motif_cellule_adjacente", "motif_reprise_exacte",
    "motif_transformation_ordonnee", "motif_reseau_transformations",
    "ligne_tons_etrangers",
)
_MOTIF_ABSTRACTION_TO_UNIT = {
    "motif_transformable": ("motif_transformation_ordonnee", "motif.direct_pitch_transposition"),
    "plan": ("motif_cellule_adjacente", "motif.adjacent_cell_sequence"),
    "texture": ("texture_couches_synchrones", "orchestration.synchronized_layer_relation"),
}


# --- Instanciation horizontal × vertical par niveau (r48 hv-niveaux) ------- #
# Jeu fermé des combinatoires nommé depuis les unités/relations prouvées du
# vocabulaire (``relations`` du registre, ``combinatoire_horizontale`` /
# ``combinatoire_verticale`` des unités) : enchaînement, reprise, séquence,
# transformation, imitation seulement si opérateur existant + relation
# prouvée, accord, espacement/voicing, conduite, couches. Aucune combinatoire
# hors de ce jeu n'est jamais écrite.
HV_COMBINATORIES_CLOSED = (
    "enchainement", "reprise", "sequence", "transformation", "imitation",
    "accord", "espacement_voicing", "conduite", "couches",
)

# Les 9 niveaux publiés par section (événement, sonorité, accord/fonction,
# ligne, motif, phrase/cadence, section/forme, œuvre, texture).
HV_LEVELS = (
    "evenement", "sonorite", "accord_fonction", "ligne", "motif",
    "phrase_cadence", "section_forme", "oeuvre", "texture",
)

# Statuts fermés du bloc ``instanciation_hv`` : prouve (unités pilotantes avec
# citations concept+preuve), generic_unproven, declare_only, refuse_nom.
HV_STATUSES = ("prouve", "generic_unproven", "declare_only", "refuse_nom")

# Correspondance niveau publié -> ``niveau`` du registre / unités du niveau.
_HV_RAW_LEVEL_ALIASES = {
    "evenement_note": "evenement",
    "sonorite_voicing": "sonorite",
    "accord_fonction_en_contexte": "accord_fonction",
    "ligne_melodie_tons_etrangers": "ligne",
    "motif_cellule_transformations": "motif",
    "phrase_unite_fonctionnelle_cadence": "phrase_cadence",
    "section_forme_region_tonale": "section_forme",
    "oeuvre_trajectoire": "oeuvre",
    "texture_couches": "texture",
}

# Relations prouvées du registre -> combinatoire fermée (réutilisation des
# relations existantes, aucun nouvel opérateur). Imitation n'a aucune
# relation/opérateur : jamais employée (nommée non instanciée au bloc).
_HV_RELATION_TO_COMBINATORY = {
    "schema_predominant_dominante": ("enchainement", "horizontal"),
    "accord_fonction_en_contexte": ("accord", "vertical"),
    "cadence_schema_arrivee": ("enchainement", "horizontal"),
    "phrase_hierarchie_harmonique": ("enchainement", "horizontal"),
    "centre_modal_appui_grave": ("enchainement", "horizontal"),
    "section_forme_retours_contrastes": ("reprise", "horizontal"),
    "region_tonale_installation_pivot": ("enchainement", "horizontal"),
    "motif_reprise_exacte": ("reprise", "horizontal"),
    "ligne_tons_etrangers": ("conduite", "horizontal"),
    "paire_contrepoint_note_contre_note": ("conduite", "horizontal"),
    "sonorite_classes_hauteurs": ("espacement_voicing", "vertical"),
    "voicing_position_grave": ("espacement_voicing", "vertical"),
    "voicing_reallocation_exacte": ("espacement_voicing", "vertical"),
    "texture_couches_synchrones": ("couches", "vertical"),
    "evenement_attaque_duree": ("accord", "vertical"),
    "grille_notation_metrique": ("enchainement", "horizontal"),
}
_HV_RELATION_ID_TO_COMBINATORY = {
    "rel_sequence_pred_cadence": ("sequence", "horizontal"),
    "rel_sequence_cellules": ("sequence", "horizontal"),
    "rel_transformation_motifs": ("transformation", "horizontal"),
    "rel_reprise_section": ("reprise", "horizontal"),
    "rel_transformation_ligne_motif": ("transformation", "horizontal"),
    "rel_superposition_texture": ("couches", "vertical"),
    "rel_superposition_sonorite_voicing": ("espacement_voicing", "vertical"),
    "rel_contact_evenement_sonorite": ("accord", "vertical"),
}
# Orientation des unités de figuration (conduite horizontale / couches verticales).
_HV_FIGURATION_ORIENTATION = {
    "arpege": ("horizontal",),
}
# Niveaux publiés dont une combinatoire peut être portée par une unité
# pilotante (absorption : le niveau hérite des combinaisons déclarées de
# l'unité / des relations prouvées, nommées ; l'objet n'est jamais inventé).
_HV_LEVEL_UNITS_NOT_PILOT = frozenset({
    "evenement", "sonorite", "oeuvre", "texture",
})


def _hv_level_for_unit(unit: Mapping[str, Any]) -> Optional[str]:
    raw = str(unit.get("niveau") or "")
    return _HV_RAW_LEVEL_ALIASES.get(raw)


def _hv_citations_for(vocabulary: Any, unit_id: str,
                        concept_ids: Sequence[str]) -> list[dict[str, Any]]:
    """Citations ``citation_for`` filtrées : seules les citations vérifiables."""
    out: list[dict[str, Any]] = []
    for concept_id in concept_ids:
        try:
            cit = vocabulary.citation_for(unit_id, str(concept_id))
        except Exception:
            continue
        out.append({"unit_id": cit["unit_id"], "concept_id": cit["concept_id"],
                    "evidence_ref": dict(cit["evidence_ref"])})
    return out


def _hv_unit_combinatories_raw(unit: Mapping[str, Any]) -> list[dict[str, Any]]:
    """Combinatoires déclarées d'une unité (registre), normalisées au jeu fermé."""
    out: list[dict[str, Any]] = []
    for orientation, key in (("horizontal", "combinatoire_horizontale"),
                             ("vertical", "combinatoire_verticale")):
        for item in unit.get(key) or []:
            if isinstance(item, Mapping):
                name = str(item.get("id") or item.get("nom") or item.get("combinatoire") or "")
                concept = str(item.get("concept_id") or "")
                ref = item.get("evidence_ref") if isinstance(item.get("evidence_ref"), Mapping) else {}
            elif isinstance(item, str):
                name, concept, ref = item, "", {}
            else:
                continue
            out.append({"name": name, "orientation": orientation,
                        "concept_id": concept or None,
                        "evidence_ref": dict(ref) if ref else None})
    return out


def _hv_combinatory_from_raw(raw_name: str) -> Optional[str]:
    """Normalise un libellé de combinatoire du registre vers le jeu fermé."""
    text = raw_name.lower()
    if "imitation" in text:
        return "imitation"
    if "reprise" in text or "retour" in text:
        return "reprise"
    if "séquence" in text or "sequence" in text:
        return "sequence"
    if "transformation" in text:
        return "transformation"
    if "couche" in text:
        return "couches"
    if "conduite" in text:
        return "conduite"
    if "espacement" in text or "voicing" in text:
        return "espacement_voicing"
    if "accord" in text:
        return "accord"
    return "enchainement"


def _hv_level_entry(*, statut: str, unites: Sequence[Mapping[str, Any]],
                      citations: Sequence[Mapping[str, Any]],
                      horizontale: Sequence[str], verticale: Sequence[str],
                      contacts: Sequence[Mapping[str, Any]],
                      detail: str) -> dict[str, Any]:
    return {
        "statut": statut,
        "unites_pilotantes": [dict(u) for u in unites],
        "citations": [dict(c) for c in citations],
        "combinatoire_horizontale": sorted(set(horizontale) & set(HV_COMBINATORIES_CLOSED)),
        "combinatoire_verticale": sorted(set(verticale) & set(HV_COMBINATORIES_CLOSED)),
        "points_de_contact": [dict(c) for c in contacts],
        "detail": detail,
    }


def _hv_contact_entry(vocabulary: Any, *, niveau: str, nom: str,
                        unit_id: str, concept_id: str) -> Optional[dict[str, Any]]:
    """Point de contact cité (evidence_ref du vocabulaire), ou None."""
    if vocabulary is None:
        return None
    try:
        cit = vocabulary.citation_for(unit_id, concept_id)
    except Exception:
        return None
    return {"niveau": niveau, "nom": nom, "unite": unit_id,
            "concept_id": cit["concept_id"], "evidence_ref": dict(cit["evidence_ref"])}


def _hv_points_of_contact(vocabulary: Any, *, closing: str, final_cadence: str,
                            is_reuse: bool, role: str,
                            figuration_block: Mapping[str, Any]) -> list[dict[str, Any]]:
    """Points de contact aux articulations (registre ``points_de_contact``).

    Cadence aux fermetures (``cadence_schema_arrivee``), ponctuation
    (``phrase_hierarchie_harmonique``), articulation formelle
    (``section_forme_retours_contrastes`` / reprise), articulation
    prédominant→dominante, ponctuation métrique (grille). Chacun porte son
    ``evidence_ref`` vérifiable au vocabulaire ; sans vocabulaire, aucun
    contact n'est inventé (liste vide, zones nommées génériques).
    """
    if vocabulary is None:
        return []
    contacts: list[dict[str, Any]] = []

    def add(entry: Optional[dict[str, Any]]) -> None:
        if entry is not None and entry not in contacts:
            contacts.append(entry)

    if closing in ("open", "middle", "final"):
        add(_hv_contact_entry(
            vocabulary, niveau="phrase_cadence", nom="cadence (arrivee cadentielle)",
            unit_id=_VOCAB_CADENCE_UNIT, concept_id="harmony.cadential_arrival_shape"))
    add(_hv_contact_entry(
        vocabulary, niveau="phrase_cadence", nom="ponctuation (coupe candidate de partition)",
        unit_id="phrase_hierarchie_harmonique", concept_id="form.harmonic_phrase_hierarchy"))
    add(_hv_contact_entry(
        vocabulary, niveau="section_forme", nom="articulation formelle (frontiere/retour de section)",
        unit_id=_VOCAB_SECTION_UNIT, concept_id="form.independent_returns"))
    add(_hv_contact_entry(
        vocabulary, niveau="accord_fonction",
        nom="articulation predominant->dominant",
        unit_id=_VOCAB_SCHEMA_UNIT, concept_id="harmony.predominant_path"))
    add(_hv_contact_entry(
        vocabulary, niveau="evenement", nom="ponctuation metrique (position groupee)",
        unit_id="grille_notation_metrique", concept_id="notation.grouped_attack_positions"))
    patterns_by_part = (figuration_block or {}).get("patterns_by_part") or {}
    if any(isinstance(v, Mapping) and v.get("status") == "prouve"
           for v in patterns_by_part.values()):
        add(_hv_contact_entry(
            vocabulary, niveau="oeuvre",
            nom="ponctuation globale (reduction metrique)",
            unit_id="oeuvre_reduction_trajectoire",
            concept_id="form.harmonic_reduction_metric"))
    return contacts


def _hv_contacts_for_level(contacts: Sequence[Mapping[str, Any]], level: str) -> list[dict[str, Any]]:
    return [dict(c) for c in contacts if c.get("niveau") == level]


def _hv_entry_generic(level: str, *, detail: str,
                        contacts: Sequence[Mapping[str, Any]] = ()) -> dict[str, Any]:
    return _hv_level_entry(statut="generic_unproven", unites=(), citations=(),
                             horizontale=(), verticale=(), contacts=contacts,
                             detail=detail)


# --- Corps entier par position (r49 planificateur-corps-entier) ------------ #
# Dimensions réellement déterminées par les paramètres déclarés du plan à
# chaque créneau harmonique : l'étiquette choisie détermine la collection
# verticale de la sonorité (sonorite_classes_hauteurs + unité étendue r49
# collections) ; le début de créneau dans la section détermine sa position
# groupée et son niveau de hiérarchie métrique (grille + unité étendue
# métrique r49) ; le rythme harmonique déclaré détermine la récurrence de
# période d'un créneau à l'autre (unité étendue r49 rythmes, positions ≥ 1).
_BODY_SONORITY_UNITS = (
    ("sonorite_classes_hauteurs", "harmony.sonority"),
    ("r49_collections_hauteurs_regions", "pitch.collection_class"),
)
_BODY_METRIC_UNITS = (
    ("grille_notation_metrique", "notation.grouped_attack_positions"),
    ("r49_metrique_hierarchie_groupement", "rhythm.metric_hierarchy"),
)
_BODY_PERIOD_UNITS = (
    ("r49_rythme_periodes_subdivisions", "rhythm.measure_period_recurrence"),
)
_BODY_RETURN_UNITS = (
    ("r49_continuation_retour_contextuels", "form.harmonic_return_context"),
    ("r49_continuation_retour_contextuels", "memory.relational_continuation"),
)
_BODY_R50_METRIC_UNITS = (
    ("r50_rythme_swing_subdivisions_ticks", "rhythm.metric_grouping_change"),
    ("r50_rythme_swing_subdivisions_ticks", "rhythm.encoded_grouping"),
    ("r50_horloge_metrique_ticks", "rhythm.metric_clock_relation"),
)
_BODY_R50_GRID_UNITS = (
    ("grille_notation_metrique", "notation.grouped_attack_positions"),
    ("r50_grille_notation_alignement_temoin", "rhythm.notated_grid"),
)


def _corps_par_position(vocabulary: Any, *, chord_labels: Sequence[str],
                          label_origins: Sequence[Mapping[str, Any]],
                          generic_slots: Sequence[int],
                          generic_motifs: Mapping[int, str],
                          bars_per_chord: int,
                          meter_numerator: int,
                          meter_denominator: int,
                          meter_at_slot: Optional[Mapping[int, Mapping[str, Any]]] = None,
                          silences_dates: Optional[Sequence[Mapping[str, Any]]] = None,
                          roles_by_section: Optional[Mapping[str, Any]] = None) -> list[dict[str, Any]]:
    """Citations par position du corps d'une section (r49).

    Chaque créneau cite les unités prouvées réellement instanciées par le
    choix d'étiquette et les paramètres déclarés (dimension nommée +
    combinatoire), avec citation concept+preuve vérifiable au registre
    étendu ; un créneau générique cite ses dimensions verticales/métriques
    déterminées mais porte ``statut_etiquette=generic_unproven`` et son
    motif publié — jamais d'étiquette promue sans combinatoire gouvernante.
    Sans vocabulaire chargé, aucune citation n'est inventée.
    """
    def dimension_citations(pairs: Sequence[tuple[str, str]], dimension: str,
                            combinatoire: str) -> list[dict[str, Any]]:
        out: list[dict[str, Any]] = []
        if vocabulary is None:
            return out
        for unit_id, concept_id in pairs:
            for cit in _hv_citations_for(vocabulary, unit_id, [concept_id]):
                out.append({**cit, "dimension": dimension,
                            "combinatoire": combinatoire})
        return out

    sonority = dimension_citations(_BODY_SONORITY_UNITS, "sonorite_verticale",
                                   "collection_verticale")
    metric = dimension_citations(_BODY_METRIC_UNITS, "groupement_metrique",
                                 "position_groupee_hierarchie")
    period = dimension_citations(_BODY_PERIOD_UNITS, "periode_harmonique",
                                 "recurrence_periode")
    retour = dimension_citations(_BODY_RETURN_UNITS, "etiquette_harmonique",
                                 _BODY_RETURN_COMBINATOIRE)
    r50_metric = dimension_citations(_BODY_R50_METRIC_UNITS, "groupement_metrique",
                                     "changement_groupement_intra_section")
    r50_grid = dimension_citations(_BODY_R50_GRID_UNITS, "grille_notation",
                                   "grille_declaree_silences_dates")
    r50_roles = dimension_citations(
        (("r50_echanges_reciproques_alternance_prouvee",
          "orchestration.reciprocal_exchange"),),
        "roles_par_section", "alternance_prouvee")
    meter_at_slot = {int(p): dict(m) for p, m in (meter_at_slot or {}).items()
                     if isinstance(m, Mapping)}
    silences_by_pos: dict[int, list[dict[str, Any]]] = {}
    for _sil in silences_dates or ():
        if isinstance(_sil, Mapping) and isinstance(_sil.get("position"), int):
            silences_by_pos.setdefault(int(_sil["position"]), []).append(dict(_sil))
    generic = {int(g) for g in generic_slots or ()}
    out: list[dict[str, Any]] = []
    for pos, label in enumerate(chord_labels or ()):
        origin = (label_origins[pos] if pos < len(label_origins or ())
                  and isinstance(label_origins[pos], Mapping) else {})
        is_vocab = origin.get("origin") == "vocabulary"
        unites: list[dict[str, Any]] = []
        if is_vocab and origin.get("unit_id") and origin.get("concept_id") \
                and isinstance(origin.get("evidence_ref"), Mapping):
            unites.append({"unit_id": str(origin["unit_id"]),
                           "concept_id": str(origin["concept_id"]),
                           "evidence_ref": dict(origin["evidence_ref"]),
                           "dimension": "etiquette_harmonique",
                           "combinatoire": str(origin.get("combinatoire_gouvernante")
                                                or "combinatoire_vocabulary")})
        unites.extend(dict(c) for c in sonority)
        unites.extend(dict(c) for c in metric)
        if pos >= 1:
            unites.extend(dict(c) for c in period)
        if is_vocab and origin.get("combinatoire_gouvernante") == _BODY_RETURN_COMBINATOIRE:
            unites.extend(dict(c) for c in retour)
        effective_num = int(meter_at_slot.get(pos, {}).get("numerator") or meter_numerator)
        effective_den = int(meter_at_slot.get(pos, {}).get("denominator") or meter_denominator)
        meter_changed = pos in meter_at_slot and (
            int(meter_at_slot[pos].get("numerator") or 0) != int(meter_numerator)
            or int(meter_at_slot[pos].get("denominator") or 0) != int(meter_denominator)
            or pos > 0 and meter_at_slot.get(pos - 1) is not None
            and (int(meter_at_slot[pos].get("numerator") or 0)
                 != int(meter_at_slot[pos - 1].get("numerator") or 0)
                 or int(meter_at_slot[pos].get("denominator") or 0)
                 != int(meter_at_slot[pos - 1].get("denominator") or 0)))
        if meter_changed:
            unites.extend(dict(c) for c in r50_metric)
        pos_silences = silences_by_pos.get(pos) or []
        if pos_silences:
            unites.extend(dict(c) for c in r50_grid)
        if roles_by_section:
            unites.extend(dict(c) for c in r50_roles)
        entry: dict[str, Any] = {
            "position": pos,
            "chord_label": str(label),
            "statut_etiquette": "prouve" if is_vocab else "generic_unproven",
            "combinatoire_gouvernante": (str(origin.get("combinatoire_gouvernante"))
                                         if is_vocab and origin.get("combinatoire_gouvernante")
                                         else None),
            "unites_instanciees": unites,
            "motif_generique": (str(generic_motifs.get(pos) or
                                    "emplacement sans combinatoire gouvernante prouvee : "
                                    "etiquette libellee generic_unproven, jamais presentee prouvee")
                                if pos in generic or not is_vocab else None),
            "bar_in_section": pos * int(bars_per_chord),
            "metric_position": {"numerator": effective_num,
                                "denominator": effective_den,
                                "bar_in_section": pos * int(bars_per_chord),
                                "harmonic_rhythm_bars_per_chord": int(bars_per_chord),
                                "section_numerator": int(meter_numerator),
                                "section_denominator": int(meter_denominator),
                                "intra_section_declared": pos in meter_at_slot,
                                "meter_changed_from_previous": bool(meter_changed)},
        }
        if pos_silences:
            entry["silences_dates"] = [dict(s) for s in pos_silences]
        if roles_by_section:
            entry["roles_par_partie"] = {str(k): str(v) for k, v in roles_by_section.items()
                                         if isinstance(v, str)}
        out.append(entry)
    return out


def _genre_citations(vocabulary: Any, pairs: Sequence[tuple[str, str, str, str]]) -> list[dict[str, Any]]:
    """Citations r51 par dimension ``(unit, concept, dimension, combinatoire)``."""
    out: list[dict[str, Any]] = []
    if vocabulary is None:
        return out
    for unit_id, concept_id, dimension, combinatoire in pairs:
        for cit in _hv_citations_for(vocabulary, unit_id, [concept_id]):
            out.append({**cit, "dimension": dimension, "combinatoire": combinatoire})
    return out


def _genre_apply_template(vocabulary: Any, *, sections: list[dict[str, Any]],
                          template: Mapping[str, Any], form_template: Sequence[Any],
                          tonic_pc: int, bars_per_chord: int,
                          instrumentation: Sequence[str],
                          final_cadence: str) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Instancie un gabarit r51 par position sur les sections déjà construites.

    Publie sur chaque section un bloc ``genre_template`` (nom de gabarit,
    thèmes résolus avec région tonale et signature de fin de thème, solo
    écrit résolu) et enrichit chaque entrée ``corps_par_position`` (section
    et copie ``instanciation_hv``) : nom de gabarit, thème/région/solo par
    position, unités prouvées citées par dimension (motif/transformation,
    phrase, reprise, pivot de région, rôle solo). Toute incohérence
    (span hors section, recouvrement, solo < 4 mesures, régions sonate non
    distinctes, figuration contraire au mode solo déclaré) est un conflit
    nommé ``genre_template_*`` : le plan n'est pas exécutable, jamais un
    relabeling silencieux. Les étiquettes d'accords et leurs origines
    gouvernées/génériques ne sont pas modifiées : le taux
    ``generic_unproven`` reste celui publié par position.
    """
    conflicts: list[dict[str, Any]] = []
    blocks: list[dict[str, Any]] = []
    kind = str(template.get("kind") or "")
    entries = list(template.get("sections") or [])
    region_pcs = {"tonique": int(tonic_pc) % 12,
                  "dominante": (int(tonic_pc) + 7) % 12,
                  "developpement": None}
    for index, section in enumerate(sections):
        entry: Mapping[str, Any] = entries[index] if index < len(entries) else {}
        sid = str(section.get("section_id") or f"S{index + 1}")
        nom = str(entry.get("nom") or "").strip().lower()
        labels = [str(x) for x in (section.get("chord_labels") or [])]
        count = len(labels)
        closing = str(form_template[index][2]) if index < len(form_template) else "final"
        _head_len, tail_len = _vocabulary_head_tail_len(count, closing, final_cadence)
        resolved_themes: list[dict[str, Any]] = []
        theme_by_pos: dict[int, dict[str, Any]] = {}
        raw_themes = [dict(t) for t in (entry.get("themes") or []) if isinstance(t, Mapping)]
        prev_end: Optional[int] = None
        for theme in raw_themes:
            start, end = int(theme["start"]), int(theme["end"])
            t_nom = str(theme["nom"]).strip().lower()
            region = str(theme["region"])
            if start < 0 or end > count or end <= start:
                conflicts.append({"kind": "genre_template_theme_out_of_range",
                                  "detail": f"section {sid} thème {t_nom!r} : span "
                                            f"[{start}, {end}) hors section ({count} créneaux)"})
                continue
            if prev_end is not None and start < prev_end:
                conflicts.append({"kind": "genre_template_theme_overlap",
                                  "detail": f"section {sid} thème {t_nom!r} : span "
                                            f"[{start}, {end}) recouvre le thème précédent"})
                continue
            if kind == "sonate_classique":
                want_start = 0 if prev_end is None else prev_end
                if start != want_start:
                    conflicts.append({"kind": "genre_template_theme_gap",
                                      "detail": f"section {sid} thème {t_nom!r} : départ "
                                                f"{start} != fin du thème précédent {want_start} "
                                                "(thèmes sonate contigus attendus)"})
            prev_end = end
            resolved = {"nom": t_nom, "start": start, "end": end, "region": region,
                        "region_tonic_pc": region_pcs.get(region),
                        "chord_labels": labels[start:end],
                        "end_label": labels[end - 1] if labels else None,
                        "cadence_tail_labels": (labels[count - tail_len:]
                                                if end == count and tail_len else [])}
            resolved_themes.append(resolved)
            for _pos in range(start, end):
                theme_by_pos[_pos] = resolved
        if kind == "sonate_classique" and resolved_themes and prev_end != count:
            conflicts.append({"kind": "genre_template_theme_uncovered_tail",
                              "detail": f"section {sid} : thèmes sonate jusqu'à {prev_end} "
                                        f"pour {count} créneaux (couverture complète attendue)"})
        if kind == "sonate_classique" and index in (0, 2):
            regs = [str(t["region"]) for t in resolved_themes]
            want = ["tonique", "dominante"] if index == 0 else ["tonique", "tonique"]
            if regs[:2] != want:
                conflicts.append({"kind": "genre_template_regions_not_distinct",
                                  "detail": f"section {sid} : régions des deux premiers thèmes "
                                            f"{regs[:2]} != {want} (exposition : tonique puis "
                                            "dominante distincte ; réexposition : reprise tonique)"})
        # --- solo écrit ---
        solo_resolved: Optional[dict[str, Any]] = None
        solo_by_pos: dict[int, dict[str, Any]] = {}
        raw_solo = entry.get("solo") if isinstance(entry.get("solo"), Mapping) else None
        if raw_solo is not None:
            partie = str(raw_solo["partie"]).strip().lower()
            s_start, s_end = int(raw_solo["start"]), int(raw_solo["end"])
            mode = str(raw_solo["mode"])
            mesures = (s_end - s_start) * int(bars_per_chord)
            if s_start < 0 or s_end > count or s_end <= s_start:
                conflicts.append({"kind": "genre_template_solo_out_of_range",
                                  "detail": f"section {sid} solo {partie!r} : span "
                                            f"[{s_start}, {s_end}) hors section ({count} créneaux)"})
            elif mesures < 4:
                conflicts.append({"kind": "genre_template_solo_too_short",
                                  "detail": f"section {sid} solo {partie!r} : {mesures} mesure(s) "
                                            "(>= 4 mesures requises pour un solo écrit nommé)"})
            patterns = ((section.get("figuration") or {}).get("patterns_by_part") or {})
            def _pattern_of(part_key: str) -> Optional[str]:
                pres = patterns.get(part_key)
                if isinstance(pres, Mapping):
                    return canonical_figuration_pattern(pres.get("pattern"))
                return canonical_figuration_pattern(pres) if pres is not None else None
            others = [str(p).strip().lower() for p in instrumentation
                      if str(p).strip().lower() != partie]
            if mode == "silence_autres":
                bad = [p for p in others if _pattern_of(p) != "silence"]
                if bad:
                    conflicts.append({"kind": "genre_template_solo_silence_not_instanciated",
                                      "detail": f"section {sid} solo {partie!r} mode "
                                                "silence_autres : parties "
                                                f"{bad} sans patron figuration 'silence' déclaré "
                                                "(les autres parties doivent être tacet sur tout "
                                                "le solo, vérifié en génération/MIDI)"})
            elif mode == "accompagnement_nommes":
                bad = [p for p in others if not _pattern_of(p) or _pattern_of(p) == "silence"]
                if bad:
                    conflicts.append({"kind": "genre_template_solo_accompaniment_not_named",
                                      "detail": f"section {sid} solo {partie!r} mode "
                                                "accompagnement_nommes : parties "
                                                f"{bad} sans patron d'accompagnement nommé déclaré"})
            if _pattern_of(partie) == "silence":
                conflicts.append({"kind": "genre_template_solo_part_silent",
                                  "detail": f"section {sid} : partie soliste {partie!r} déclarée "
                                            "'silence' sur son propre solo"})
            solo_resolved = {"partie": partie, "start": s_start, "end": s_end,
                             "mode": mode, "mesures": mesures,
                             "autres_parties": others,
                             "patterns_autres": {p: _pattern_of(p) for p in others},
                             "pattern_soliste": _pattern_of(partie)}
            for _pos in range(max(0, s_start), min(count, s_end)):
                solo_by_pos[_pos] = solo_resolved
        meter_changes: list[dict[str, Any]] = []
        _mas = section.get("meter_at_slot") or {}
        for _pos_key in sorted(_mas, key=lambda k: int(k)):
            _m = _mas[_pos_key]
            meter_changes.append({"position": int(_pos_key),
                                  "numerator": int(_m["numerator"]),
                                  "denominator": int(_m["denominator"]),
                                  "scope": "intra_section"})
        sec_meter = section.get("meter") if isinstance(section.get("meter"), Mapping) else {}
        if index > 0:
            _prev = sections[index - 1].get("meter") or {}
            if sec_meter and (int(sec_meter.get("numerator") or 0), int(sec_meter.get("denominator") or 0)) != \
                    (int(_prev.get("numerator") or 0), int(_prev.get("denominator") or 0)):
                meter_changes.insert(0, {"position": 0,
                                         "numerator": int(sec_meter["numerator"]),
                                         "denominator": int(sec_meter["denominator"]),
                                         "scope": "section_boundary"})
        block = {
            "kind": kind, "nom": nom, "section_id": sid,
            "section_key": str(section.get("key") or ""),
            "statut": "declaree_au_plan_jamais_detectee",
            "themes": resolved_themes,
            "solo_ecrit": solo_resolved,
            "meter_changes": meter_changes,
            "tail_len": tail_len,
            "tail_labels": labels[count - tail_len:] if tail_len else [],
        }
        blocks.append(block)
        section["genre_template"] = block
        section["nom_gabarit"] = nom
        # --- enrichissement par position (corps section + copie hv) ---
        # Sections réutilisées : le corps copié partage les dicts de la
        # première occurrence ; copies indépendantes avant mutation pour
        # que l'enrichissement r51 d'une reprise n'écrase pas l'originale.
        def _independent_copy(corps: Sequence[Any]) -> list[Any]:
            out_copy: list[Any] = []
            for _e in corps:
                if isinstance(_e, Mapping):
                    _ce = dict(_e)
                    _ce["unites_instanciees"] = [dict(u) for u in (_e.get("unites_instanciees") or [])
                                                 if isinstance(u, Mapping)]
                    out_copy.append(_ce)
                else:
                    out_copy.append(_e)
            return out_copy
        section["corps_par_position"] = _independent_copy(list(section.get("corps_par_position") or []))
        _hv0 = section.get("instanciation_hv")
        if isinstance(_hv0, dict) and isinstance(_hv0.get("corps_par_position"), list):
            _hv0["corps_par_position"] = _independent_copy(list(_hv0.get("corps_par_position") or []))
        def _enrich(corps: Sequence[Any]) -> None:
            for corps_entry in corps:
                if not isinstance(corps_entry, dict):
                    continue
                pos = int(corps_entry.get("position") or 0)
                corps_entry["gabarit_nom"] = nom
                corps_entry["genre_kind"] = kind
                theme = theme_by_pos.get(pos)
                corps_entry["theme"] = (dict(theme) if theme else None)
                corps_entry["region_tonale"] = (theme.get("region") if theme else None)
                corps_entry["solo_ecrit"] = (dict(solo_by_pos[pos]) if pos in solo_by_pos else None)
                additions: list[dict[str, Any]] = []
                if theme is not None:
                    additions += _genre_citations(vocabulary, (
                        ("motif_transformation_ordonnee", "motif.direct_pitch_transposition",
                         "theme_motif_transformation", "transformation"),
                        ("phrase_hierarchie_harmonique", "form.harmonic_phrase_hierarchy",
                         "theme_phrase", "enchainement"),
                    ))
                    if kind == "sonate_classique" and index == 2:
                        additions += _genre_citations(vocabulary, (
                            ("motif_reprise_exacte", "motif.exact_recurrence",
                             "theme_reprise", "reprise"),
                        ))
                    if pos == int(theme["start"]):
                        _rc = ("harmony.diatonic_pivot" if theme["region"] == "dominante"
                               else "harmony.tonal_installation_evidence")
                        additions += _genre_citations(vocabulary, (
                            ("region_tonale_installation_pivot", _rc,
                             "region_tonale", "enchainement"),
                        ))
                    if pos == int(theme["end"]) - 1:
                        additions += _genre_citations(vocabulary, (
                            ("cadence_schema_arrivee", "harmony.cadential_arrival_shape",
                             "theme_cadence", "enchainement"),
                        ))
                if pos in solo_by_pos and solo_resolved is not None:
                    additions += _genre_citations(vocabulary, (
                        ("r50_echanges_reciproques_alternance_prouvee",
                         "orchestration.reciprocal_exchange",
                         "solo_role_ecrit", "alternance_prouvee"),
                    ))
                    if solo_resolved["mode"] == "accompagnement_nommes":
                        additions += _genre_citations(vocabulary, (
                            ("r49_figuration_entrees_accompagnement",
                             "motif.recurring_entry_accompaniment",
                             "accompagnement_nommes", "enchainement"),
                        ))
                    else:
                        additions += _genre_citations(vocabulary, (
                            ("grille_notation_metrique", "rhythm.notated_grid",
                             "solo_silence_autres", "grille_declaree_silences_dates"),
                        ))
                if additions:
                    existing = corps_entry.setdefault("unites_instanciees", [])
                    seen = {(str(u.get("unit_id")), str(u.get("concept_id")),
                             str(u.get("dimension"))) for u in existing if isinstance(u, Mapping)}
                    for add in additions:
                        key = (str(add.get("unit_id")), str(add.get("concept_id")),
                               str(add.get("dimension")))
                        if key not in seen:
                            existing.append(dict(add)); seen.add(key)
        _enrich(list(section.get("corps_par_position") or []))
        _hv = section.get("instanciation_hv") or {}
        if isinstance(_hv, Mapping):
            _enrich(list(_hv.get("corps_par_position") or []))
    return blocks, conflicts


def build_instanciation_hv(*, vocabulary: Any,
                            vocabulary_unit_details: Sequence[Mapping[str, Any]],
                            label_origins: Sequence[Mapping[str, Any]],
                            chord_labels: Sequence[str],
                            generic_slots: Sequence[int],
                            closing: str, final_cadence: str,
                            role: str, is_reuse: bool,
                            is_modulation_section: bool,
                            chain_labels: Sequence[str],
                            contamination_origin: Optional[str] = None,
                            figuration_block: Optional[Mapping[str, Any]] = None,
                            motifs_for_section: Sequence[Mapping[str, Any]] = (),
                            corps_positions: Optional[Sequence[Mapping[str, Any]]] = None) -> dict[str, Any]:
    """Bloc additif ``instanciation_hv`` d'une section (r48 hv-niveaux).

    Distingue strictement :

    - **citations de contexte** (``unites_de_contexte`` = ``vocabulary_unit_details``
      de la section, héritées de ``_vocabulary_units_for_section``) : jamais
      comptées instanciées ;
    - **unités pilotantes** (``unites_pilotantes`` par niveau) : seules les
      unités dont un choix réel du planificateur a consommé la combinatoire
      prouvée pour cette section — adjacence prédominant→dominant /
      continuation dominante et queue de cadence (``label_origins`` d'origine
      ``vocabulary``), reprise exacte de section existante (réutilisation),
      modulation par chaîne appliquée composée et réévaluée, figuration
      résolue ``prouve`` (patron vocabulaire-lié r46, consommé en génération).
      Chacune porte ses citations concept+preuve vérifiables.

    Toute zone non gouvernée est nommée ``generic_unproven`` / ``declare_only``
    / ``refuse_nom`` par niveau ; imitation/séquence/motif ne sont revendiqués
    que s'ils sont réellement instanciés par un opérateur existant relu,
    sinon nommés non instanciés (``non_instancies`` au bloc).
    """
    figuration_block = dict(figuration_block or {})
    contacts = _hv_points_of_contact(
        vocabulary, closing=closing, final_cadence=final_cadence,
        is_reuse=is_reuse, role=role, figuration_block=figuration_block)
    levels: dict[str, dict[str, Any]] = {}

    # --- unités pilotantes accord/fonction & phrase/cadence (étiquettes) --- #
    pilot_chord: dict[str, dict[str, Any]] = {}
    for origin in label_origins:
        if not isinstance(origin, Mapping) or origin.get("origin") != "vocabulary":
            continue
        unit_id = str(origin.get("unit_id") or "")
        concept_id = str(origin.get("concept_id") or "")
        ref = origin.get("evidence_ref")
        if not unit_id or not concept_id or not isinstance(ref, Mapping):
            continue
        key = (unit_id, concept_id)
        if key not in pilot_chord:
            pilot_chord[key] = {"unit_id": unit_id, "concept_id": concept_id,
                                "evidence_ref": dict(ref)}
    # niveau registre de chaque unité pilotante d'étiquette
    pilot_by_level: dict[str, list[dict[str, Any]]] = {}
    if vocabulary is None:
        units_by_id: dict[str, Mapping[str, Any]] = {}
    else:
        try:
            units_by_id = dict(vocabulary.units_by_id)
        except Exception:
            units_by_id = {}
    for unit_id, concept_id in sorted({(u, c) for (u, c) in pilot_chord}):
        unit = units_by_id.get(unit_id) or {}
        level = _hv_level_for_unit(unit) or ("phrase_cadence" if unit_id == _VOCAB_CADENCE_UNIT
                                             else "accord_fonction")
        pilot_by_level.setdefault(level, []).append(
            {"unit_id": unit_id, "concept_id": concept_id,
             "evidence_ref": dict(pilot_chord[(unit_id, concept_id)]["evidence_ref"])})

    def _level_from_pilots(level: str, *, combinatory: str, orientation: str,
                             detail: str) -> dict[str, Any]:
        pilots = pilot_by_level.get(level) or []
        if not pilots:
            return _hv_level_entry(
                statut="generic_unproven", unites=(), citations=(),
                horizontale=(), verticale=(),
                contacts=_hv_contacts_for_level(contacts, level),
                detail=detail + " ; aucun emplacement gouverne par une combinatoire prouvee dans cette section")
        horiz = (combinatory,) if orientation == "horizontal" else ()
        vert = (combinatory,) if orientation == "vertical" else ()
        return _hv_level_entry(
            statut="prouve", unites=pilots, citations=pilots,
            horizontale=horiz, verticale=vert,
            contacts=_hv_contacts_for_level(contacts, level), detail=detail)

    levels["accord_fonction"] = _level_from_pilots(
        "accord_fonction", combinatory="enchainement", orientation="horizontal",
        detail=("corps entier en cycles repetes predominant->dominant gouvernes "
                "(label_origins d'origine vocabulary, schema_predominant_dominante, "
                "combinatoire_gouvernante par emplacement) ; "
                "l'ancre initiale et la parite isolee sont generic_unproven motives"
                if pilot_by_level.get("accord_fonction") else
                "aucun emplacement gouverne par schema_predominant_dominante"))
    levels["phrase_cadence"] = _level_from_pilots(
        "phrase_cadence", combinatory="enchainement", orientation="horizontal",
        detail=("queue de cadence aux articulations gouvernee (cadence_schema_arrivee, "
                "relue par l'evaluateur commun) ; cadence aux fermetures marquee en points_de_contact"
                if pilot_by_level.get("phrase_cadence") else
                "queue non gouvernee ou sans citation de cadence : generic_unproven nomme"))

    # --- événement : grille métrique (contexte) vs patron none (piloté) --- #
    patterns = figuration_block.get("patterns_by_part") or {}
    # Les citations du bloc figuration sont produites par _unit_citations()
    # (registre brut) : elles portent concept_id+evidence_ref sans unit_id
    # (l'unité est connue par le mapping du patron, ``unit_ids``). On les
    # re-cite donc via ``vocabulary.citation_for`` (preuve vérifiable au
    # registre) et on ne retient que les concepts réellement dans l'unité.
    fig_prouve_units: dict[str, list[dict[str, Any]]] = {}
    _fig_patterns_map: Mapping[str, Any] = {}
    if vocabulary is not None:
        try:
            _fig_patterns_map = dict((vocabulary.raw or {}).get("figuration_patterns") or {})
        except Exception:
            _fig_patterns_map = {}
    for part_key in sorted(patterns):
        pres = patterns[part_key]
        if not isinstance(pres, Mapping) or pres.get("status") != "prouve":
            continue
        pattern = str(pres.get("pattern") or "none")
        if pattern == "none":
            continue
        spec = _fig_patterns_map.get(pattern) if isinstance(_fig_patterns_map, Mapping) else None
        mapped_units = [str(u) for u in ((spec or {}).get("unites") or [])] if isinstance(spec, Mapping) else []
        declared_units = [str(u) for u in (pres.get("unit_ids") or [])]
        unit_ids = mapped_units or declared_units
        concepts_seen: list[str] = []
        for cit in pres.get("citations") or []:
            if isinstance(cit, Mapping) and cit.get("concept_id"):
                concepts_seen.append(str(cit["concept_id"]))
        for unit_id in unit_ids:
            unit = units_by_id.get(unit_id) or {}
            held = [str(c) for c in (unit.get("concept_ids") or [])]
            for concept_id in concepts_seen:
                if concept_id not in held:
                    continue
                if vocabulary is not None:
                    recited = _hv_citations_for(vocabulary, unit_id, [concept_id])
                    if not recited:
                        continue
                    fig_prouve_units.setdefault(unit_id, []).append(recited[0])
                else:
                    ref = next((dict(c.get("evidence_ref") or {}) for c in (pres.get("citations") or [])
                                if isinstance(c, Mapping) and str(c.get("concept_id") or "") == concept_id), {})
                    if ref:
                        fig_prouve_units.setdefault(unit_id, []).append(
                            {"unit_id": unit_id, "concept_id": concept_id, "evidence_ref": ref})
    # événement/sonorité : pilotés seulement via la figuration déjà résolue
    # (patron vocabulaire-lié r46 consommé en génération). Le squelette
    # homorythmique (none) ne pilote rien au-delà du défaut déclaré.
    def _hv_from_figuration(level: str, *, combinatory: str, orientation: str,
                              unit_ids: Sequence[str], detail: str) -> dict[str, Any]:
        pilots: list[dict[str, Any]] = []
        seen: set[tuple[str, str]] = set()
        for uid in unit_ids:
            for cit in fig_prouve_units.get(str(uid)) or []:
                k = (cit["unit_id"], cit["concept_id"])
                if k not in seen:
                    seen.add(k); pilots.append(cit)
        if not pilots:
            return _hv_level_entry(
                statut="generic_unproven", unites=(), citations=(),
                horizontale=(), verticale=(),
                contacts=_hv_contacts_for_level(contacts, level),
                detail=detail + " ; aucun patron de figuration prouve ne pilote ce niveau dans cette section")
        horiz = (combinatory,) if orientation == "horizontal" else ()
        vert = (combinatory,) if orientation == "vertical" else ()
        return _hv_level_entry(
            statut="prouve", unites=pilots, citations=pilots,
            horizontale=horiz, verticale=vert,
            contacts=_hv_contacts_for_level(contacts, level), detail=detail)

    levels["evenement"] = _hv_from_figuration(
        "evenement", combinatory="accord", orientation="vertical",
        unit_ids=("evenement_attaque_duree",),
        detail="attaques/durees pilotees seulement via un patron de figuration prouve (arpege/plaque/pulsation/passage) consomme en generation")
    levels["sonorite"] = _hv_from_figuration(
        "sonorite", combinatory="espacement_voicing", orientation="vertical",
        unit_ids=("sonorite_classes_hauteurs", "voicing_position_grave",
                  "voicing_reallocation_exacte"),
        detail="classes et espacement du voicing pilote seulement via un patron prouve ; le squelette SATB homorythmique par defaut est declare, non prouve a ce niveau")

    # --- ligne : conduite (pilotée via passage / paire, sinon générique) --- #
    levels["ligne"] = _hv_from_figuration(
        "ligne", combinatory="conduite", orientation="horizontal",
        unit_ids=("ligne_tons_etrangers", "paire_contrepoint_note_contre_note"),
        detail="conduite/broderie pilotee seulement via patron passage (ligne_tons_etrangers relu par harmony.voices en generation) ou paire prouvee ; la ligne squelette libre n'est pas presentee comme conduite prouvee")
    if levels["ligne"]["statut"] != "prouve":
        levels["ligne"] = _hv_entry_generic(
            "ligne",
            detail=("aucun patron passage prouve : ligne_melodie/tons etrangers non pilotee "
                    "(generic_unproven nomme) ; aucune conduite revendiquee"),
            contacts=_hv_contacts_for_level(contacts, "ligne"))

    # --- motif : jamais realise ici ; declare_only / refuse_nom --- #
    motif_entries: list[dict[str, Any]] = []
    for motif in motifs_for_section or ():
        if isinstance(motif, Mapping):
            motif_entries.append(dict(motif))
    motif_pilots: list[dict[str, Any]] = []
    motif_statuses: list[str] = []
    motif_detail_parts: list[str] = []
    for motif in motif_entries:
        status = str(motif.get("realization_status") or "declare_only")
        motif_statuses.append(status)
        if status == "declare_only" and motif.get("vocabulary_citation"):
            cit = motif["vocabulary_citation"]
            motif_pilots.append({"unit_id": str(cit.get("unit_id") or motif.get("vocabulary_unit_id") or ""),
                                 "concept_id": str(cit.get("concept_id") or ""),
                                 "evidence_ref": dict(cit.get("evidence_ref") or {})})
            motif_detail_parts.append(
                f"motif {motif.get('cell_id')} declare_only : unite citee en contexte "
                f"({motif.get('vocabulary_unit_id')}), jamais realise comme materiau")
        elif status == "refuse_nom":
            motif_detail_parts.append(
                f"motif {motif.get('cell_id')} refuse_nom : aucun concept du trait ne correspond "
                "a une unite motif/texture prouvee du vocabulaire")
        elif status == "hypothese_a_verifier":
            motif_detail_parts.append(
                f"motif {motif.get('cell_id')} hypothese_a_verifier : libelle hypothe se, non realise")
    if not motif_entries:
        levels["motif"] = _hv_entry_generic(
            "motif",
            detail=("aucun motif de trait dans cette section : motif non instancie "
                    "(generic_unproven nomme) ; aucun statut realise sans materiau genere relu"))
    elif motif_statuses and all(s == "refuse_nom" for s in motif_statuses):
        levels["motif"] = _hv_level_entry(
            statut="refuse_nom", unites=(), citations=(), horizontale=(), verticale=(),
            contacts=_hv_contacts_for_level(contacts, "motif"),
            detail="; ".join(motif_detail_parts) + " ; motif nomme non instancie")
    else:
        levels["motif"] = _hv_level_entry(
            statut="declare_only", unites=motif_pilots, citations=motif_pilots,
            horizontale=(), verticale=(),
            contacts=_hv_contacts_for_level(contacts, "motif"),
            detail="; ".join(motif_detail_parts)
            + " ; aucun motif n'est realise par le planificateur (generation ne realise pas les motifs de trait)")
        if motif_pilots:
            levels["motif"]["unites_context_only"] = [dict(p) for p in motif_pilots]
            levels["motif"]["unites_pilotantes"] = []

    # --- section/forme : pilotée si reprise exacte réelle --- #
    if is_reuse:
        sec_cits: list[dict[str, Any]] = []
        if vocabulary is not None:
            sec_cits = _hv_citations_for(vocabulary, _VOCAB_SECTION_UNIT, [_VOCAB_SECTION_CONCEPT])
        if sec_cits:
            levels["section_forme"] = _hv_level_entry(
                statut="prouve", unites=sec_cits, citations=sec_cits,
                horizontale=("reprise",), verticale=(),
                contacts=_hv_contacts_for_level(contacts, "section_forme"),
                detail="reprise exacte de section existante (trajectoire recopiee de la premiere occurrence, generation relit la reprise) : combinatoire reprise pilotee")
        else:
            levels["section_forme"] = _hv_entry_generic(
                "section_forme",
                detail="reprise de section sans citation section_forme_retours_contrastes verifiable : generic_unproven nomme",
                contacts=_hv_contacts_for_level(contacts, "section_forme"))
    elif role == "reprise":
        levels["section_forme"] = _hv_entry_generic(
            "section_forme",
            detail="role reprise declare sans reutilisation exacte de trajectoire : aucune reprise pilotee ici, generic_unproven nomme",
            contacts=_hv_contacts_for_level(contacts, "section_forme"))
    else:
        levels["section_forme"] = _hv_entry_generic(
            "section_forme",
            detail="premiere occurrence : forme declaree par l'Intent (paramètre plan), aucune reutilisation pilotee ; generic_unproven nomme, contexte cite en unites_de_contexte jamais compte instancie",
            contacts=_hv_contacts_for_level(contacts, "section_forme"))

    # --- œuvre : contenance déclarée, jamais pilotée ici --- #
    oeuvre_cits: list[dict[str, Any]] = []
    if vocabulary is not None:
        oeuvre_cits = _hv_citations_for(vocabulary, "oeuvre_reduction_trajectoire",
                                        ["form.harmonic_reduction_metric"])
    if oeuvre_cits:
        levels["oeuvre"] = _hv_level_entry(
            statut="declare_only", unites=[], citations=oeuvre_cits,
            horizontale=(), verticale=(),
            contacts=_hv_contacts_for_level(contacts, "oeuvre"),
            detail="reduction oeuvre/form citee en contexte (oeuvre_reduction_trajectoire) : declare_only, jamais une unite pilotante de cette section")
        levels["oeuvre"]["unites_context_only"] = [dict(c) for c in oeuvre_cits]
    else:
        levels["oeuvre"] = _hv_entry_generic(
            "oeuvre",
            detail="aucune citation oeuvre_reduction_trajectoire verifiable : generic_unproven nomme",
            contacts=_hv_contacts_for_level(contacts, "oeuvre"))

    # --- texture : couches synchrones seulement via patron prouvé --- #
    tex_levels = _hv_from_figuration(
        "texture", combinatory="couches", orientation="vertical",
        unit_ids=("texture_couches_synchrones",),
        detail="couches synchrones pilotees seulement via un patron plaque/pulsation prouve consomme en generation")
    if tex_levels["statut"] == "prouve":
        levels["texture"] = tex_levels
    else:
        # texture de trait (declare_only) éventuelle : nommée, jamais pilotée
        texture_motifs = [m for m in motif_entries if str(m.get("type") or "") == "texture"]
        if texture_motifs:
            levels["texture"] = _hv_level_entry(
                statut="declare_only", unites=(), citations=(),
                horizontale=(), verticale=(),
                contacts=_hv_contacts_for_level(contacts, "texture"),
                detail="texture issue d'un trait retenu : declare_only (abstraction seule, aucun materiau genere)")
        else:
            levels["texture"] = tex_levels

    # --- modulation (section ciblée) : pilote la section/forme si chaîne réelle --- #
    modulation_detail = None
    if is_modulation_section and chain_labels:
        mod_cits: list[dict[str, Any]] = []
        if vocabulary is not None:
            mod_cits = _hv_citations_for(vocabulary, "region_tonale_installation_pivot",
                                         ["harmony.modulation"])
        if mod_cits:
            modulation_detail = {
                "unites_pilotantes": mod_cits,
                "citations": mod_cits,
                "combinatoire_horizontale": ["enchainement"],
                "combinatoire_verticale": [],
                "chain_labels": [str(c) for c in chain_labels],
                "detail": "chaine de dominantes appliquees composee et re-evaluee par compose_dominant_chain, inseree a cette section : enchainement pilote vers la region cible",
            }

    generic_zones = [
        {"niveau": lvl, "statut": levels[lvl]["statut"]}
        for lvl in HV_LEVELS if levels[lvl]["statut"] != "prouve"
    ]
    corps = [dict(c) for c in (corps_positions or ()) if isinstance(c, Mapping)]
    return {
        "schema_version": "anamu.instanciation-hv/1",
        "niveaux": {lvl: levels[lvl] for lvl in HV_LEVELS},
        "corps_par_position": corps,
        "compteur_corps_prouve": sum(
            1 for c in corps if c.get("statut_etiquette") == "prouve"),
        "compteur_corps_generique": sum(
            1 for c in corps if c.get("statut_etiquette") != "prouve"),
        "unites_citees_par_position": sorted({
            str(u.get("unit_id") or "")
            for c in corps for u in (c.get("unites_instanciees") or [])
            if isinstance(u, Mapping) and u.get("unit_id")}),
        "unites_de_contexte": [dict(u) for u in vocabulary_unit_details or []],
        "points_de_contact": [dict(c) for c in contacts],
        "zones_generiques": generic_zones,
        "compteur_zones_generiques": len(generic_zones),
        "compteur_zones_non_prouvees": sum(
            1 for lvl in HV_LEVELS if levels[lvl]["statut"] in ("generic_unproven", "declare_only", "refuse_nom")),
        "non_instancies": {
            "imitation": "aucun operateur d'imitation existant ni relation prouvee dans le registre : imitation non instanciee, jamais revendiquee",
            "sequence": ("sequence horizontale pilotee seulement si relation prouvee rel_sequence_* consommee ; "
                         "aucune sequence de motifs n'est instanciee par le planificateur (motifs declare_only)")
            if not is_reuse else
            "reprise exacte pilotee (voir section_forme) ; sequence de motifs non instanciee par le planificateur",
            "motif": ("motif non instancie : statut declare_only/refuse_nom au niveau motif, "
                      "aucun materiau genere relu ne le realise")
            if motif_entries else "aucun motif de trait dans cette section : motif non instancie",
            "transformation": "transformation de motif non instanciee par le planificateur (motifs declare_only, aucun operateur de transformation de motif consomme en generation)",
        },
        **({"modulation": modulation_detail} if modulation_detail else {}),
        "jeu_ferme_combinatoires": list(HV_COMBINATORIES_CLOSED),
        "detail": ("chaque niveau non prouve est nomme generic_unproven/declare_only/refuse_nom ; "
                   "corps_par_position (r49) cite les unites instanciees par emplacement avec motif "
                   "publie pour tout emplacement generique ; "
                   "les unites de contexte ne sont jamais comptees instanciees"),
    }


def _hv_piece_summary(sections: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    pilotees_par_niveau: dict[str, list[str]] = {lvl: [] for lvl in HV_LEVELS}
    zones_par_statut: dict[str, int] = {s: 0 for s in HV_STATUSES}
    zones_generiques_total = 0
    zones_non_prouvees_total = 0
    corps_prouve_total = 0
    corps_generique_total = 0
    corps_unites: set[str] = set()
    for section in sections:
        hv = section.get("instanciation_hv") or {}
        niveaux = hv.get("niveaux") or {}
        zones_generiques_total += int(hv.get("compteur_zones_generiques") or 0)
        zones_non_prouvees_total += int(hv.get("compteur_zones_non_prouvees") or 0)
        corps_prouve_total += int(hv.get("compteur_corps_prouve") or 0)
        corps_generique_total += int(hv.get("compteur_corps_generique") or 0)
        corps_unites.update(str(u) for u in (hv.get("unites_citees_par_position") or []) if u)
        for lvl in HV_LEVELS:
            entry = niveaux.get(lvl) or {}
            statut = str(entry.get("statut") or "generic_unproven")
            zones_par_statut[statut] = zones_par_statut.get(statut, 0) + 1
            if statut == "prouve":
                for unit in entry.get("unites_pilotantes") or []:
                    uid = str(unit.get("unit_id") or "")
                    if uid and uid not in pilotees_par_niveau[lvl]:
                        pilotees_par_niveau[lvl].append(uid)
    return {
        "niveaux": list(HV_LEVELS),
        "unites_pilotantes_par_niveau": pilotees_par_niveau,
        "zones_par_statut": zones_par_statut,
        "zones_generiques_total": zones_generiques_total,
        "zones_non_prouvees_total": zones_non_prouvees_total,
        "compteur_zones_generiques": zones_generiques_total,
        "compteur_zones_non_prouvees": zones_non_prouvees_total,
        "corps_prouve_total": corps_prouve_total,
        "corps_generique_total": corps_generique_total,
        "unites_citees_par_position": sorted(corps_unites),
        "detail": ("resume piece : unites pilotantes par niveau (seules citees avec "
                   "concept+preuve), zones generiques/declarees/refusees nommees par niveau"),
    }


def _vocabulary_citations(vocabulary: Any, unit_id: str,
                            concept_ids: Sequence[str]) -> list[dict[str, Any]]:
    """Citations vérifiables (unit/concept/evidence_ref) ou [] si indisponibles."""
    if vocabulary is None:
        return []
    out: list[dict[str, Any]] = []
    for concept_id in concept_ids:
        try:
            out.append(vocabulary.citation_for(unit_id, concept_id))
        except Exception:
            continue
    return out


def _vocabulary_source(citation: Mapping[str, Any]) -> dict[str, Any]:
    return {"source_kind": "vocabulary", "unit_id": citation["unit_id"],
            "concept_id": citation["concept_id"], "evidence_ref": dict(citation["evidence_ref"])}


def _vocabulary_head_tail_len(count: int, closing: str, cadence_kind: str) -> tuple[int, int]:
    """(head_len, tail_len) d'une section — frontière unique tête/queue.

    La queue est l'articulation gouvernée par ``cadence_schema_arrivee`` ;
    la tête est la zone ``schema_predominant_dominante`` où seuls
    l'adjacence prédominant→dominant et la continuation dominante
    pré-terminale sont gouvernées (r48).
    """
    if closing == "final" and cadence_kind == "plagal":
        tail_len = 2
    elif closing == "final":
        tail_len = 3 if count >= 3 else 2
    elif closing == "open":
        tail_len = 1
    else:
        tail_len = 1
    tail_len = min(tail_len, count)
    return count - tail_len, tail_len


# --- Harmonie depuis les unités prouvées (r52, chantier 52) ------------------ #
#: Rotations fonctionnelles gouvernées par des unités prouvées, nommées
#: par position. Le cycle bouclé tonique→prédominante→dominante n'est plus
#: le moteur par défaut du corps entier (r49) : chaque section choisit sa
#: rotation depuis ce catalogue fermé — prolongation tonique (I–IV–I,
#: unité ``accord_fonction_en_contexte``), descente de tierces (I–iii–vi,
#: même unité), retour par sous-médiante (vi–IV–I), ouverture par
#: sous-médiante (vi–IV–I–ii–V), prédominant→dominant seulement aux
#: articulations/queues gouvernées (``schema_predominant_dominante``).
#: Toute position sans rotation citable est ``generic_unproven`` avec motif,
#: comptée ; le repli ``_fill_labels`` n'est jamais silencieux.
_HARMONY_ROTATIONS: dict[str, tuple[str, tuple[str, ...]]] = {
    # (unité, concepts) gouvernant la rotation entière de la section.
    "prolongation_tonique": (
        "accord_fonction_en_contexte", ("harmony.functional_unit_candidate",)),
    "descente_tierces": (
        "accord_fonction_en_contexte", ("harmony.functional_unit_candidate",)),
    "retour_sous_mediante": (
        "accord_fonction_en_contexte", ("harmony.functional_unit_candidate",)),
    "ouverture_sous_mediante": (
        "accord_fonction_en_contexte", ("harmony.functional_unit_candidate",)),
    "predominant_dominant_preterminal": (
        "schema_predominant_dominante",
        ("harmony.predominant_path", "harmony.dominant_continuation")),
}
#: Séquences de degrés (1-indexées) de chaque rotation, tête = corps avant
#: la queue de cadence gouvernée ; toutes se terminent par une articulation
#: lisible par les évaluateurs communs (prolongation, descente, retour,
#: ouverture) sauf la queue finale qui reste celle du schéma de cadence.
_HARMONY_ROTATION_DEGREES: dict[str, tuple[int, ...]] = {
    "prolongation_tonique": (1, 4, 1),
    "descente_tierces": (1, 3, 6),
    "retour_sous_mediante": (6, 4, 1),
    "ouverture_sous_mediante": (6, 4, 1, 2, 5),
    "predominant_dominant_preterminal": (2, 5),
}


def _major_minor_degree_labels(tonic: str, mode: str) -> Optional[dict[int, str]]:
    """Étiquettes par degré du mode majeur/mineur via l'opérateur harmony."""
    if mode not in ("major", "minor"):
        return None
    from anamu.harmony.pitch import Key
    from anamu.harmony.functions import predominant_candidates
    text = f"{tonic}m" if mode == "minor" else f"{tonic} major"
    try:
        key = Key.parse(text)
    except Exception:
        return None
    folk = "I" if mode == "major" else "i"
    pred = predominant_candidates(key, seventh=False)[0]
    if mode == "major":
        return {1: "I", 2: pred, 3: "iii", 4: "IV", 5: "V", 6: "vi", 7: "vii°"}
    return {1: "i", 2: pred, 3: "III", 4: "iv", 5: "v", 6: "VI", 7: "VII"}


def _fill_labels_from_units(roles: dict[str, str], count: int, closing: str,
                            cadence_kind: str, vocabulary: Any,
                            *, rotation_degrees: Optional[dict[int, str]] = None,
                            rotation_name: Optional[str] = None,
                            ) -> tuple[list[str], list[dict[str, Any]], list[str], list[int], dict[str, Any]]:
    """Étiquettes d'une section depuis des unités prouvées (r52).

    Retourne (étiquettes, citations, concepts, indices génériques, rotation).
    La queue d'articulation reste gouvernée par ``cadence_schema_arrivee``
    (inchangée) ; le corps choisit sa rotation dans le catalogue fermé
    ``_HARMONY_ROTATIONS`` (prolongation tonique, descente de tierces,
    retour/ouverture par sous-médiante, prédominant→dominant pré-terminal
    seulement) — plus jamais le cycle bouclé I–pred–V par défaut. Sans
    rotation citable (vocabulaire absent, concept non vérifiable), les
    positions de corps sont ``generic_unproven`` avec motif publié par
    l'appelant ; le repli ``_fill_labels`` n'est invoqué que là, nommé.
    """
    schema_citations = _vocabulary_citations(vocabulary, _VOCAB_SCHEMA_UNIT, _VOCAB_SCHEMA_CONCEPTS)
    cadence_citations = _vocabulary_citations(vocabulary, _VOCAB_CADENCE_UNIT, _VOCAB_CADENCE_CONCEPTS)
    return_citations = _vocabulary_citations(vocabulary, _BODY_RETURN_UNIT, [_BODY_RETURN_CONCEPT])
    if closing == "final" and cadence_kind == "plagal":
        tail = [roles["plagal_predominant"], roles["tonic"]]
    elif closing == "final":
        tail = ([roles["predominant"], roles["dominant"], roles["tonic"]]
                if count >= 3 else [roles["dominant"], roles["tonic"]])
    elif closing == "open":
        tail = [roles["dominant"]]
    else:
        tail = [roles["predominant"]]
    tail = tail[-count:] if count < len(tail) else tail
    head_len, tail_len = _vocabulary_head_tail_len(count, closing, cadence_kind)
    head_room = max(0, head_len)
    # Rotation choisie : catalogue fermé, degrés par position (mod majeur/
    # mineur uniquement ; en modal, degrés via tonal.degrees ci-dessous).
    rotation_info: dict[str, Any] = {"nom": None, "unite": None, "statut": "generic_unproven",
                                     "rotation_degrees": None}
    body: list[str] = []
    governed: set[int] = set()
    prefix_cycle = [roles["tonic"], roles["submediant"], roles["tonic"], roles["predominant"]]
    if rotation_degrees and rotation_name and rotation_name in _HARMONY_ROTATION_DEGREES:
        seq_degrees = _HARMONY_ROTATION_DEGREES[rotation_name]
        unit_id, concepts = _HARMONY_ROTATIONS[rotation_name]
        unit_cits = _vocabulary_citations(vocabulary, unit_id, concepts)
        body = [rotation_degrees[seq_degrees[pos % len(seq_degrees)]] for pos in range(head_room)]
        if unit_cits:
            rotation_info = {"nom": rotation_name, "unite": unit_id,
                             "statut": "prouvee",
                             "rotation_degrees": list(seq_degrees)}
            governed.update(range(head_room))
            # Adjacence prédominant→dominant franchissant tête→queue reste
            # gouvernée par le schéma (queue ouvre par la dominante).
            if head_room and tail and tail[0] == roles["dominant"] \
                    and body and body[-1] == roles["predominant"] and schema_citations:
                governed.add(head_room - 1)
        else:
            rotation_info = {"nom": rotation_name, "unite": unit_id,
                             "statut": "generic_unproven",
                             "rotation_degrees": list(seq_degrees),
                             "motif": (f"rotation {rotation_name} nommée mais unité "
                                       f"{unit_id} sans citation vérifiable au "
                                       "vocabulaire chargé : positions génériques")}
    else:
        body = [prefix_cycle[i % len(prefix_cycle)] for i in range(head_room)]
    if cadence_citations:
        governed.update(range(count - tail_len, count))
    else:
        if closing == "final" and schema_citations and tail and cadence_kind != "plagal" \
                and len(tail) >= 2 and tail[0] == roles["predominant"] \
                and tail[1] == roles["dominant"]:
            governed.add(count - tail_len); governed.add(count - tail_len + 1)
    generic = sorted(set(range(head_room)) - governed
                     | (set(range(count - tail_len, count)) - governed))
    citations: list[dict[str, Any]] = []
    concepts: list[str] = []
    for cit in schema_citations + cadence_citations + return_citations:
        if cit not in citations:
            citations.append(cit); concepts.append(cit["concept_id"])
    if rotation_info["statut"] == "prouvee":
        _unit_id, _concepts = _HARMONY_ROTATIONS[str(rotation_info["nom"])]
        for cit in _vocabulary_citations(vocabulary, _unit_id, _concepts):
            if cit not in citations:
                citations.append(cit); concepts.append(cit["concept_id"])
    return body + tail, citations, concepts, generic, rotation_info


def _fill_labels_from_vocabulary(roles: dict[str, str], count: int, closing: str,
                                 cadence_kind: str, vocabulary: Any) -> tuple[list[str], list[dict[str, Any]], list[str], list[int]]:
    """Choisit les étiquettes d'une section depuis des unités prouvées r47.

    Retourne (étiquettes, citations des unités consommatrices, concepts
    couverts, indices génériques). Chaque emplacement n'est gouverné que si
    une combinatoire prouvée détermine son choix (r49 corps entier) :
    cycles répétés prédominant→dominante sur tout le corps
    (``schema_predominant_dominante`` : adjacence prédominant→dominant et
    continuation dominante, y compris franchissant la frontière
    tête→queue quand la queue ouvre par la dominante) et queue de cadence
    aux articulations (``cadence_schema_arrivee``). L'ancre tonique
    initiale (position 0), le prédominant de parité isolé et toute tête
    sans schéma citable restent des indices génériques libellés
    ``generic_unproven`` par l'appelant — jamais de choix silencieux ni
    de repli repeint en prouvé : la baisse des zones génériques ne vient
    que de la répétition gouvernée du schéma, jamais d'un relabeling.
    """
    schema_citations = _vocabulary_citations(vocabulary, _VOCAB_SCHEMA_UNIT, _VOCAB_SCHEMA_CONCEPTS)
    cadence_citations = _vocabulary_citations(vocabulary, _VOCAB_CADENCE_UNIT, _VOCAB_CADENCE_CONCEPTS)
    return_citations = _vocabulary_citations(vocabulary, _BODY_RETURN_UNIT, [_BODY_RETURN_CONCEPT])
    citations: list[dict[str, Any]] = []
    concepts: list[str] = []
    for cit in schema_citations + cadence_citations + return_citations:
        if cit not in citations:
            citations.append(cit); concepts.append(cit["concept_id"])
    if count <= 0:
        return [], citations, concepts, []
    # Queue d'articulation (schéma de cadence prouvé), selon la clôture.
    if closing == "final" and cadence_kind == "plagal":
        tail = [roles["plagal_predominant"], roles["tonic"]]
    elif closing == "final":
        tail = ([roles["predominant"], roles["dominant"], roles["tonic"]]
                if count >= 3 else [roles["dominant"], roles["tonic"]])
    elif closing == "open":
        tail = [roles["dominant"]]
    else:
        tail = [roles["predominant"]]
    tail = tail[-count:] if count < len(tail) else tail
    head_len, tail_len = _vocabulary_head_tail_len(count, closing, cadence_kind)
    head_room = head_len
    governed: set[int] = set()
    generic: list[int] = []
    if not schema_citations:
        # Schéma prédominant → dominante indisponible : tête générique libellée.
        head = [roles["tonic"], roles["submediant"], roles["tonic"], roles["predominant"]]
        body = [head[i % len(head)] for i in range(head_room)]
        generic.extend(range(head_room))
    else:
        # Corps entier (r49) : cycles fonctionnels répétés
        # tonique→prédominant→dominante. Seules les paires
        # prédominant→dominante du cycle sont gouvernées par le schéma
        # prouvé (y compris franchissant tête→queue quand la queue ouvre
        # par la dominante) ; les ancres toniques de cycle restent
        # génériques nommées (aucune résolution intérieure n'est libellée
        # cadence hors queue dans ce planificateur).
        body: list[str] = []
        for pos in range(head_room):
            phase = pos % 3
            body.append(roles["tonic"] if phase == 0
                        else roles["predominant"] if phase == 1
                        else roles["dominant"])
        for pos in range(head_room):
            if pos % 3 != 1:
                continue
            if pos + 1 < head_room and body[pos + 1] == roles["dominant"]:
                governed.add(pos); governed.add(pos + 1)
            elif pos + 1 == head_room and tail and tail[0] == roles["dominant"]:
                governed.add(pos)  # adjacence prédominant→dominante de queue
        # r50 corps entier : ancre tonique de cycle gouvernée par le retour
        # harmonique en contexte quand elle suit immédiatement une dominante
        # elle-même gouvernée (paire prédominant→dominante) ; l'ancre initiale
        # (position 0, sans prédécesseur) reste générique nommée, jamais promue.
        if return_citations:
            for pos in range(1, head_room):
                if body[pos] == roles["tonic"] and (pos - 1) in governed \
                        and body[pos - 1] == roles["dominant"]:
                    governed.add(pos)
        generic.extend(i for i in range(head_room) if i not in governed)
    # Queue gouvernée seulement si le schéma de cadence est citable ;
    # queue de clôture finale dont le prédominant d'ouverture est aussi
    # l'adjacence prédominant→dominant est gouvernée par le schéma.
    queue_start = count - tail_len
    if cadence_citations:
        governed.update(range(queue_start, count))
    else:
        generic.extend(range(queue_start, count))
        if closing == "final" and schema_citations and tail and cadence_kind != "plagal":
            # Ouverture de queue prédominant→dominant (tail[0]→tail[1]).
            if len(tail) >= 2 and tail[0] == roles["predominant"] and tail[1] == roles["dominant"]:
                governed.add(queue_start); governed.add(queue_start + 1)
                generic = [g for g in generic if g not in governed]
    generic = sorted(set(generic) - governed)
    return body + tail, citations, concepts, generic




_VOCABULARY_CACHE: Optional[dict[str, Any]] = None
_VOCABULARY_PATH = None
_DEFAULT_VOCABULARY_CACHE: Optional[Any] = None


def _chord_label_fill(generic_slots: Sequence[int], chord_count: int) -> str:
    """État de remplissage honnête (r48) : trois états seulement.

    - ``generic_unproven`` : tous les emplacements génériques ;
    - ``vocabulary_prouve`` : aucun emplacement générique ;
    - ``mixte_<n>_generic_unproven`` : mixte, n = nombre d'emplacements
      génériques nommés dans ``generic_unproven_slots``.
    """
    n_generic = len(generic_slots)
    if chord_count > 0 and n_generic >= chord_count:
        return "generic_unproven"
    if n_generic == 0:
        return "vocabulary_prouve"
    return f"mixte_{n_generic}_generic_unproven"


def _vocab_fill_detail(generic_slots: Sequence[int], chord_count: int,
                       vocab_loaded: bool) -> str:
    fill = _chord_label_fill(generic_slots, chord_count)
    if fill == "generic_unproven":
        return (("repli explicite nomme generic_fallback_explicit (r48) : cycle "
                 "_fill_labels integralement libelle generic_unproven, aucun choix "
                 "presente comme prouve")
                if not vocab_loaded else
                ("aucun emplacement gouverne par une combinatoire prouvee : cycle/"
                 "alternance residuale integralement libelle generic_unproven"))
    if fill == "vocabulary_prouve":
        return ("tous les emplacements gouvernes par une combinatoire prouvee "
                "(cycles repetes predominant->dominant sur le corps entier ou queue "
                "de cadence aux articulations) ; relus par les evaluateurs communs")
    return (f"remplissage {fill} (r49) : cycles repetes predominant->dominant "
            "gouvernes sur le corps entier et queue de cadence aux articulations "
            "libelles vocabulary ; tout emplacement residuel (ancre initiale, "
            "parite isolee, repli explicite) est generic_unproven avec motif "
            "publie dans corps_par_position")


def _load_default_vocabulary_cached(load_vocabulary: Any) -> Any:
    """Registre versionné par défaut (r48), mis en cache module.

    ``load_vocabulary`` lève ``VocabularyRejected`` si le registre est
    illisible ; l'appelant décide alors du repli explicite nommé.
    """
    global _DEFAULT_VOCABULARY_CACHE
    if _DEFAULT_VOCABULARY_CACHE is None:
        _DEFAULT_VOCABULARY_CACHE = load_vocabulary()
    return _DEFAULT_VOCABULARY_CACHE


def _load_composition_vocabulary() -> Optional[dict[str, Any]]:
    """Registre versionné r47 (lecture seule, mise en cache module)."""
    global _VOCABULARY_CACHE, _VOCABULARY_PATH
    if _VOCABULARY_CACHE is not None:
        return _VOCABULARY_CACHE
    try:
        from pathlib import Path as _P
        path = _P(__file__).resolve().parents[1] / "knowledge" / "composition_vocabulary.json"
        _VOCABULARY_PATH = str(path)
        data = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(data, Mapping):
            return None
        _VOCABULARY_CACHE = dict(data)
        return _VOCABULARY_CACHE
    except Exception:
        return None


def _vocabulary_units_for_section(section_key: str, role: str, closing: str, *,
                                  is_reuse: bool, is_modulation_section: bool) -> list[dict[str, Any]]:
    """Unités prouvées r47 citées par section (concept_id + evidence_ref).

    Sélection par rôle/clôture uniquement parmi ``units_prouvees`` via
    :func:`select_vocabulary_units` (refus nommé sinon) ; jamais une
    hypothèse promue. Le remplissage intérieur des étiquettes est libellé
    par emplacement (r48) : gouverné = ``vocabulary``, résiduel =
    ``generic_unproven``, jamais présenté comme trajectoire composée prouvée.
    """
    vocabulary = _load_composition_vocabulary()
    if vocabulary is None:
        return []
    unit_ids = ["section_forme_retours_contrastes", "accord_fonction_en_contexte",
                "schema_predominant_dominante", "phrase_hierarchie_harmonique"]
    if closing in ("open", "final", "middle"):
        unit_ids.append("cadence_schema_arrivee")
    if is_modulation_section or role == "developpement":
        unit_ids.append("region_tonale_installation_pivot")
    if role == "developpement":
        unit_ids.append("motif_transformation_ordonnee")
    if is_reuse or role == "reprise":
        unit_ids.append("motif_reprise_exacte")
    try:
        selected = select_vocabulary_units(unit_ids, vocabulary)
    except PlanRejected:
        return []
    out: list[dict[str, Any]] = []
    for unit in selected:
        citations: list[dict[str, Any]] = []
        seen: set[tuple[Any, Any]] = set()
        for entry in unit.get("transformations_attestees") or []:
            if isinstance(entry, Mapping) and entry.get("concept_id") and entry.get("evidence_ref"):
                _ref = entry["evidence_ref"] if isinstance(entry["evidence_ref"], Mapping) else {}
                key = (str(entry["concept_id"]), str(_ref.get("path")), _ref.get("line"))
                if key not in seen:
                    seen.add(key)
                    citations.append({"concept_id": str(entry["concept_id"]),
                                      "evidence_ref": dict(entry["evidence_ref"])})
        for preuve in unit.get("preuves") or []:
            if isinstance(preuve, Mapping) and preuve.get("concept_id"):
                ref = {"path": preuve.get("path"), "line": preuve.get("line"),
                       "concept_id": preuve.get("concept_id"),
                       "detector": preuve.get("detector"),
                       "detector_version": preuve.get("detector_version")}
                key = (str(preuve["concept_id"]), str(preuve.get("path")), preuve.get("line"))
                if key not in seen:
                    seen.add(key)
                    citations.append({"concept_id": str(preuve["concept_id"]), "evidence_ref": ref})
        out.append({"unit_id": str(unit.get("id")), "niveau": unit.get("niveau"),
                    "status": unit.get("status") or "prouve", "citations": citations})
    return out


def _unit_citations(unit: Mapping[str, Any]) -> list[dict[str, Any]]:
    citations: list[dict[str, Any]] = []
    seen: set[tuple[Any, Any, Any]] = set()
    for entry in unit.get("transformations_attestees") or []:
        if isinstance(entry, Mapping) and entry.get("concept_id") and entry.get("evidence_ref"):
            ref = entry["evidence_ref"] if isinstance(entry["evidence_ref"], Mapping) else {}
            key = (str(entry["concept_id"]), str(ref.get("path")), ref.get("line"))
            if key not in seen:
                seen.add(key)
                citations.append({"concept_id": str(entry["concept_id"]),
                                  "evidence_ref": dict(entry["evidence_ref"])})
    for preuve in unit.get("preuves") or []:
        if isinstance(preuve, Mapping) and preuve.get("concept_id"):
            ref = {"path": preuve.get("path"), "line": preuve.get("line"),
                   "concept_id": preuve.get("concept_id"),
                   "detector": preuve.get("detector"),
                   "detector_version": preuve.get("detector_version")}
            key = (str(preuve["concept_id"]), str(preuve.get("path")), preuve.get("line"))
            if key not in seen:
                seen.add(key)
                citations.append({"concept_id": str(preuve["concept_id"]), "evidence_ref": ref})
    return citations


def _resolve_figuration_pattern(part_key: str, entry: Any,
                                vocabulary: Optional[Mapping[str, Any]]) -> dict[str, Any]:
    """Résout un patron déclaré en unité(s) prouvée(s) du vocabulaire r47.

    Tout échec (patron inconnu, catégorie inapplicable, unité déclarée
    hypothèse/inconnue/sans preuve, vocabulaire indisponible) est une
    erreur nommée portée par le bloc : jamais un patron promu sans preuve.
    """
    raw_pattern = entry.get("pattern") if isinstance(entry, Mapping) else entry
    claimed_unit = entry.get("vocabulary_unit") if isinstance(entry, Mapping) else None
    pattern = canonical_figuration_pattern(raw_pattern)
    key = str(part_key).strip().lower()
    if key in PERCUSSION_PARTS:
        category = "percussion"
    elif key in BASS_PARTS:
        category = "basse"
    elif key in FIGURATION_PIANO_PARTS:
        category = "piano"
    else:
        category = "melodique"
    if category == "percussion":
        allowed = FIGURATION_PATTERNS_PERCUSSION
    elif category == "basse":
        allowed = FIGURATION_PATTERNS_BASS
    elif category == "piano":
        allowed = FIGURATION_PATTERNS_PIANO
    else:
        allowed = FIGURATION_PATTERNS_MELODIC
    base: dict[str, Any] = {"pattern": pattern, "declared_pattern": raw_pattern,
                            "category": category, "claimed_vocabulary_unit": claimed_unit,
                            "status": "prouve", "unit_ids": [], "citations": []}
    if pattern is None:
        return {**base, "status": "refuse_sans_preuve",
                "error": f"patron {raw_pattern!r} inconnu ou sans unité prouvée associée"}
    if pattern not in allowed:
        return {**base, "status": "refuse_categorie",
                "error": f"patron {pattern!r} inapplicable à la partie {part_key!r} "
                         f"(catégorie {category} : {list(allowed)} admis)"}
    if vocabulary is None:
        return {**base, "status": "refuse_sans_preuve",
                "error": "vocabulaire de composition r47 indisponible : patron non résolu, "
                         "jamais présenté comme prouvé"}
    patterns_map = vocabulary.get("figuration_patterns") or {}
    spec = patterns_map.get(pattern) if isinstance(patterns_map, Mapping) else None
    unit_ids = list((spec or {}).get("unites") or []) if isinstance(spec, Mapping) else []
    if not unit_ids:
        return {**base, "status": "refuse_sans_preuve",
                "error": f"patron {pattern!r} sans mapping vers une unité prouvée "
                         "dans composition_vocabulary.json"}
    if claimed_unit is not None and str(claimed_unit) not in unit_ids:
        return {**base, "status": "refuse_sans_preuve",
                "error": f"unité déclarée {claimed_unit!r} hors mapping prouvé du patron "
                         f"{pattern!r} ({unit_ids}) : hypothèse ou preuve absente, refus nommé"}
    try:
        selected = select_vocabulary_units([str(u) for u in unit_ids], vocabulary)
    except PlanRejected as exc:
        return {**base, "status": "refuse_sans_preuve", "error": str(exc)}
    citations: list[dict[str, Any]] = []
    for unit in selected:
        citations.extend(_unit_citations(unit))
    if not citations:
        return {**base, "status": "refuse_sans_preuve",
                "error": f"patron {pattern!r} : unité(s) {unit_ids} sans citation concept_id+preuve"}
    resolved = {**base, "unit_ids": [str(u) for u in unit_ids], "citations": citations}
    _r51 = R51_PATTERN_SOURCES.get(str(pattern))
    if _r51 is not None:
        resolved["r51_source"] = json.loads(json.dumps(_r51, ensure_ascii=False, default=str))
        resolved["r51_decision_mains"] = R51_DECISION_MAINS
    return resolved


def _figuration_block_for_section(section_id: str, section_key: str,
                                  accepted: Mapping[str, Any],
                                  instrumentation: Sequence[str],
                                  *, genre_percussion: Optional[str] = None) -> dict[str, Any]:
    """Bloc figuration résolu d'une section (défaut homorythmique si absent)."""
    vocabulary = _load_composition_vocabulary()
    raw = accepted.get(FIGURATION_PARAMETER) or {}
    entry: dict[str, Any] = {}
    matched_by: Optional[str] = None
    if isinstance(raw, Mapping):
        if section_id in raw:
            entry, matched_by = dict(raw[section_id]), "section_id"
        elif section_key in raw:
            entry, matched_by = dict(raw[section_key]), "section_key"
    # r52 : le profil de genre routé fournit le patron de percussion
    # obligatoire de cette section ; une figuration explicite de
    # l'appelant reste prioritaire par clé (jamais écrasée).
    _declared = [str(i) for i in instrumentation]
    _perc_parts = [p for p in _declared if p in PERCUSSION_PARTS]
    if genre_percussion and _perc_parts:
        for _pk in _perc_parts:
            if _pk not in entry:
                entry[_pk] = genre_percussion
                matched_by = matched_by or "genre_r52_profil"
    declared = [str(i) for i in instrumentation]
    patterns: dict[str, Any] = {}
    errors: list[dict[str, Any]] = []
    if entry:
        for part_key in sorted(str(k) for k in entry):
            resolved = _resolve_figuration_pattern(part_key, entry[part_key], vocabulary)
            patterns[part_key] = resolved
            if part_key not in declared:
                errors.append({"kind": "figuration_part_not_declared",
                               "detail": f"section {section_id} : partie {part_key!r} du "
                                         "paramètre de figuration absente de l'instrumentation "
                                         f"déclarée {declared}",
                               "part_key": part_key})
            if resolved.get("status") != "prouve":
                errors.append({"kind": "figuration_pattern_refused",
                               "detail": f"section {section_id} partie {part_key!r} : "
                                         f"{resolved.get('error')}",
                               "part_key": part_key, "pattern": resolved.get("declared_pattern")})
    else:
        for instrument in declared:
            _default = "backbeat_charleston" if str(instrument).strip().lower() in PERCUSSION_PARTS else "none"
            patterns[instrument] = _resolve_figuration_pattern(instrument, _default, vocabulary)
    return {"status": "declared" if entry else "homorythmique_defaut",
            "matched_by": matched_by,
            "patterns_by_part": patterns,
            "errors": errors,
            "vocabulary_schema": (vocabulary or {}).get("schema_version")}


def build_composition_plan(intent: Any, search_result: Any = None, llm_parameters: Any = None, *,
                           default_bars_per_section: int = 8, vocabulary: Any = None,
                           vocabulary_unit_ids: Optional[Sequence[str]] = None,
                           generic_fallback_explicit: bool = False) -> CompositionPlan:
    """Construit le plan typé. ``intent`` : ``Intent`` validé ou ``Mapping`` (validé ici).

    ``search_result`` : sortie de ``trait_index.search`` (traits retenus,
    alertes) ou ``None`` (provenance limitée à l'Intent, signalé).
    ``llm_parameters`` : candidat de paramètres de plan, filtré par la liste
    blanche ; aucun paramètre accepté ne produit de note.
    ``vocabulary`` : registre r47 (``anamu.composition_vocabulary`` — objet
    ``CompositionVocabulary``, mapping brut ou chemin) consommé pour choisir
    les unités par section avec citation concept+preuve ; ``None`` (défaut
    r48) charge le registre versionné du dépôt par défaut.
    ``generic_fallback_explicit`` : repli générique explicite nommé
    (compatibilité/contre-cas) — force ``_fill_labels`` journalisé
    ``generic_fallback_explicit`` ; jamais le défaut.
    ``vocabulary_unit_ids`` : sélection explicite supplémentaire, validée
    strictement (unité hypothèse/inconnue/sans preuve = ``PlanRejected``).
    """
    from anamu.composition_intent import Intent, validate_intent
    if isinstance(intent, Mapping):
        intent = validate_intent(dict(intent))
    if not isinstance(intent, Intent):
        raise PlanRejected(f"Intent attendu, reçu {type(intent).__name__}")
    if not (2 <= int(default_bars_per_section) <= 32):
        raise PlanRejected("default_bars_per_section hors [2, 32]")

    accepted, rejected_params, param_conflicts = validate_plan_parameters(llm_parameters, intent)
    params: dict[str, Any] = {k: spec["default"] for k, spec in PARAMETER_SPECS.items()}
    params.update(accepted)
    if "bars_per_section" not in accepted:
        params["bars_per_section"] = int(default_bars_per_section)
    blues_active = accepted.get("jazz_blues_grid") == "blues12"
    swing_written_name = str(accepted.get("swing_written") or "none")
    # --- r52 : routage par reconnaissance validée --------------------------- #
    # Un genre demandé sans profil validé (paramètre genre_r52 rejeté par la
    # liste blanche, ou genre nommé dans le style_frame sans profil) est
    # refusé nommément « style non identifiable » : PlanRejected ici, donc
    # compose()/build_composition_plan rejettent la demande avant toute
    # génération — jamais un repli générique silencieux. Un genre reconnu
    # route ses patterns de profil (voir GENRE_R52_PROFILES) par section.
    genre_r52_name = str(accepted.get("genre_r52") or "none")
    if any(p.get("parameter") == "genre_r52" for p in rejected_params):
        _bad = next((p for p in rejected_params if p.get("parameter") == "genre_r52"), {})
        raise PlanRejected(
            f"{STYLE_NON_IDENTIFIABLE} : {_bad.get('reason')}")
    if any(p.get("parameter") == "bass_governing_by_section" for p in rejected_params):
        _bad_bass = next((p for p in rejected_params
                          if p.get("parameter") == "bass_governing_by_section"), {})
        raise PlanRejected(
            f"basse gouvernante invalide : {_bad_bass.get('reason')}")
    _bass_governing_raw = accepted.get("bass_governing_by_section") or {}
    if any(p.get("parameter") == "lead_roles_by_section" for p in rejected_params):
        _bad_lead = next((p for p in rejected_params
                          if p.get("parameter") == "lead_roles_by_section"), {})
        raise PlanRejected(
            f"voix/guitares rôles invalides : {_bad_lead.get('reason')}")
    _lead_roles_raw = accepted.get("lead_roles_by_section") or {}
    if any(p.get("parameter") == "structure_alternative" for p in rejected_params):
        _bad_alt = next((p for p in rejected_params
                         if p.get("parameter") == "structure_alternative"), {})
        raise PlanRejected(
            f"structure alternative invalide : {_bad_alt.get('reason')}")
    _alternative_raw = accepted.get("structure_alternative") or {}
    if _bass_governing_raw:
        _bass_parts = [str(i).strip().lower() for i in (intent.instrumentation or ())
                       if str(i).strip().lower() in BASS_PARTS]
        if not _bass_parts:
            raise PlanRejected(
                "basse gouvernante sans partie basse déclarée : instrumentation "
                f"{list(intent.instrumentation or ())} sans partie basse "
                f"{sorted(BASS_PARTS)} ; ligne gouvernante non réalisable, refus nommé")
        if int(params.get("bars_per_chord") or 1) != 1:
            raise PlanRejected(
                "basse gouvernante : bars_per_chord="
                f"{params.get('bars_per_chord')} != 1 — la ligne publiée est par mesure "
                "(un créneau = une mesure) ; refus nommé, jamais une mesure confondue avec un créneau")
        if accepted.get("meter_at_slot"):
            raise PlanRejected(
                "basse gouvernante + meter_at_slot inta-section : nombre de temps par "
                "mesure variable non publié par la ligne r53 ; refus nommé (limite r53)")
    if any(p.get("parameter") == "melodic_objectives" for p in rejected_params):
        _bad_obj = next((p for p in rejected_params
                         if p.get("parameter") == "melodic_objectives"), {})
        raise PlanRejected(
            f"objectif mélodique invalide : {_bad_obj.get('reason')}")
    _lf_style = str(getattr(intent, "style_frame", "") or "").lower()
    _genre_tokens = ("samba", "bossa", "jazz", "blues", "rock", "funk",
                     "pop", "moderne", "film", "classique")
    _named_genre = next((t for t in _genre_tokens if t in _lf_style), None)
    # « piece moderne » / « moderne » seul n'est pas un genre routable sauf
    # via genre_r52 explicite ; seule une demande de genre explicite
    # (paramètre) ou un profil reconnu déclenche le routage. Le rejet
    # nommé ci-dessus couvre tout nom non validé passé en paramètre.
    genre_profile: Optional[dict[str, Any]] = None
    if genre_r52_name != "none" and genre_r52_name in GENRE_R52_PROFILES:
        genre_profile = GENRE_R52_PROFILES[genre_r52_name]
        if genre_profile.get("swing_written") not in (None, "none") \
                and "swing_written" not in accepted:
            swing_written_name = str(genre_profile["swing_written"])
            accepted = {**accepted, "swing_written": swing_written_name}
            params["swing_written"] = swing_written_name
    # patrons de percussion du profil, par section (S1.. en ordre, cyclés) :
    # seul un appelant sans figuration explicite pour la couche reçoit le
    # patron de profil ; une figuration explicite reste prioritaire par clé.
    _genre_percussion_by_section: dict[str, str] = {}
    if genre_profile is not None:
        _pats = list(genre_profile.get("percussion_par_section") or ())
        for _i in range(len(FORM_SECTIONS.get(str(intent.form), ()))):
            if _pats:
                _genre_percussion_by_section[f"S{_i + 1}"] = _pats[_i % len(_pats)]
    _raw_fig = accepted.get(FIGURATION_PARAMETER) or {}
    # objectifs mélodiques explicites par section (r52) : {section_id: objectif}
    _melodic_objectives_raw = accepted.get("melodic_objectives") or {}
    _melodic_by_section: dict[str, dict[str, Any]] = {}
    if isinstance(_melodic_objectives_raw, Mapping):
        for _sec_key, _entry in _melodic_objectives_raw.items():
            if isinstance(_entry, Mapping):
                _melodic_by_section[str(_sec_key)] = {
                    "contour": str(_entry.get("contour") or ""),
                    "motif_cible": str(_entry.get("motif_cible") or ""),
                    "geste_attaque": str(_entry.get("geste_attaque") or ""),
                    "geste_resolution": str(_entry.get("geste_resolution") or ""),
                }

    def param_source(name: str) -> dict[str, Any]:
        kind = "llm_parameter" if name in accepted else "plan_default"
        return {"source_kind": kind, "parameter": name}

    key_block, harmony_key, stack = _harmony_key(intent)
    lockings: dict[str, Any] = dict(intent.lockings or {})
    retained_traits, alerts = _retained_traits(search_result)
    decisions: list[dict[str, Any]] = []
    conflicts: list[dict[str, Any]] = [dict(c) for c in param_conflicts]
    limits: list[str] = []

    # --- vocabulaire r47 : défaut branché (r48), repli explicite nommé ------ #
    # vocabulary=None charge le registre versionné par défaut (cache module).
    # Un registre explicite illisible/invalide lève PlanRejected (refus nommé
    # r47 inchangé, jamais un repli silencieux). Le registre par défaut
    # illisible ou le forçage explicite generic_fallback_explicit basculent
    # en repli générique intégralement libellé, journalisé ci-dessous.
    vocab_obj = None
    vocab_block: dict[str, Any] = {"status": "not_loaded", "schema_version": None,
                                   "source": None, "extra_units": [], "extra_citations": [],
                                   "fallback": None, "fallback_reason": None}
    explicit_citations: list[dict[str, Any]] = []
    _generic_fallback_reason: Optional[str] = None
    _vocab_load_error: Optional[str] = None
    if generic_fallback_explicit:
        _generic_fallback_reason = ("generic_fallback_explicit=True force par l'appelant "
                                    "(compatibilite/contre-cas r48)")
    else:
        from anamu.composition_vocabulary import (CompositionVocabulary, VocabularyRejected,
                                                  load_vocabulary)
        _explicit_vocab = vocabulary is not None or bool(vocabulary_unit_ids)
        try:
            if isinstance(vocabulary, CompositionVocabulary):
                vocab_obj = vocabulary
            elif vocabulary is not None:
                vocab_obj = load_vocabulary(vocabulary)
            else:
                vocab_obj = _load_default_vocabulary_cached(load_vocabulary)
        except VocabularyRejected as exc:
            if _explicit_vocab:
                raise PlanRejected(str(exc)) from exc
            _vocab_load_error = str(exc)
            _generic_fallback_reason = f"defaut r48 : registre versionne illisible ({exc})"
        if vocab_obj is not None and vocabulary_unit_ids:
            try:
                selected_units = vocab_obj.select_units(list(vocabulary_unit_ids))
            except VocabularyRejected as exc:
                raise PlanRejected(str(exc)) from exc
            for unit in selected_units:
                for concept_id in unit.get("concept_ids") or []:
                    explicit_citations.append(vocab_obj.citation_for(str(unit.get("id")), str(concept_id)))
        if vocab_obj is not None:
            vocab_block = {"status": "loaded", "schema_version": vocab_obj.version,
                           "source": vocab_obj.source_path,
                           "extra_units": [str(u.get("id")) for u in vocab_obj.select_units(list(vocabulary_unit_ids or []))] if vocabulary_unit_ids else [],
                           "extra_citations": explicit_citations,
                           "fallback": None, "fallback_reason": None}
        elif _generic_fallback_reason:
            vocab_block = {"status": "not_loaded", "schema_version": None,
                           "source": None, "extra_units": [], "extra_citations": [],
                           "fallback": "generic_fallback_explicit",
                           "fallback_reason": _generic_fallback_reason}
    if generic_fallback_explicit:
        vocab_obj = None
        vocab_block = {"status": "not_loaded", "schema_version": None,
                       "source": None, "extra_units": [], "extra_citations": [],
                       "fallback": "generic_fallback_explicit",
                       "fallback_reason": _generic_fallback_reason}

    def add_decision(kind: str, summary: str, sources: list[dict[str, Any]], status: str = "declared", **extra: Any) -> dict[str, Any]:
        decision = {"id": f"{len(decisions) + 1:03d}-{kind}", "kind": kind, "summary": summary,
                    "status": status, "sources": sources,
                    "vocabulary_version": vocab_obj.version if vocab_obj is not None else None}
        decision.update(extra)
        decisions.append(decision)
        return decision

    if vocab_block.get("fallback") == "generic_fallback_explicit":
        add_decision("generic_fallback_explicit",
                     f"repli generique explicite nomme (r48) : {_generic_fallback_reason} ; "
                     "tout le plan est libelle generic_unproven, aucun choix presente comme prouve",
                     [{"source_kind": "plan_default", "parameter": "generic_fallback_explicit",
                       "value": "generic_unproven"}],
                     "declared", fallback_reason=_generic_fallback_reason,
                     load_error=_vocab_load_error,
                     vocabulary_status=vocab_block.get("status"))

    # --- cadence finale : verrou > contrainte stricte > trait désiré > défaut #
    lockings_traits = [str(t) for t in (lockings.get("desired_motifs_traits") or [])] if isinstance(lockings, Mapping) else []
    def cadence_from(values: Sequence[str]) -> Optional[str]:
        if any(v == "cadence_plagale" for v in values):
            return "plagal"
        if any(v == "cadence_authentique" for v in values):
            return "authentic"
        return None

    locked_cadence = cadence_from(lockings_traits) if "desired_motifs_traits" in lockings else None
    strict_cadences, forbidden_labels = _strict_cadence_and_forbidden(intent)
    strict_required = strict_cadences.get("authentic") or strict_cadences.get("plagal")
    strict_kind = ("authentic" if "authentic" in strict_cadences else "plagal" if "plagal" in strict_cadences else None)
    if "authentic" in strict_cadences and "plagal" in strict_cadences:
        conflicts.append({"kind": "strict_cadence_conflict",
                          "detail": "cadences authentique et plagale toutes deux exigées strictement",
                          "sources": [_intent_source("constraints")]})
    if locked_cadence and strict_kind and locked_cadence != strict_kind:
        conflicts.append({"kind": "locked_vs_strict_cadence",
                          "detail": f"verrouillage cadence={locked_cadence} contredit la contrainte stricte {strict_kind}",
                          "sources": [_locked_source("desired_motifs_traits"), _intent_source("constraints")]})
    if strict_kind and not locked_cadence and ("forbidden_authentic" in strict_cadences or "forbidden_plagal" in strict_cadences):
        conflicts.append({"kind": "strict_cadence_conflict",
                          "detail": "cadence exigée et interdite simultanément",
                          "sources": [_intent_source("constraints")]})
    desired_cadence = cadence_from(list(intent.desired_motifs_traits))
    if locked_cadence:
        final_cadence, cadence_sources, cadence_origin = locked_cadence, [_locked_source("desired_motifs_traits")], "verrou Intent"
    elif strict_kind:
        final_cadence, cadence_sources, cadence_origin = strict_kind, [_intent_source("constraints")], "contrainte stricte Intent"
    elif desired_cadence:
        final_cadence, cadence_sources, cadence_origin = desired_cadence, [_intent_source("desired_motifs_traits")], "trait désiré Intent"
    else:
        final_cadence, cadence_sources, cadence_origin = "authentic", [{"source_kind": "plan_default", "parameter": "final_cadence", "value": "authentic"}], "défaut déclaré du planificateur"
    if blues_active and cadence_origin == "défaut déclaré du planificateur":
        # r51 : la grille blues12 se termine sur le turnaround V7 (dominante
        # de reprise de cycle), jamais sur une cadence authentique forcee ;
        # une cadence verrouillee/contrainte/-desivee reste prioritaire et
        # sera confrontee a l'evaluateur (conflit nomme si elle ne tient pas).
        final_cadence = "half"
        cadence_sources = [param_source("jazz_blues_grid")]
        cadence_origin = "parametre jazz_blues_grid (turnaround V7 de la grille blues12)"
    add_decision("cadence_finale", f"cadence finale visée : {final_cadence} ({cadence_origin})",
                 cadence_sources, "declared", cadence_kind=final_cadence)
    if vocab_obj is not None:
        cadence_vocab = _vocabulary_citations(vocab_obj, _VOCAB_CADENCE_UNIT, _VOCAB_CADENCE_CONCEPTS)
        if cadence_vocab:
            decision = decisions[-1]
            decision["vocabulary_citations"] = cadence_vocab
            decision["sources"] = list(decision["sources"]) + [_vocabulary_source(c) for c in cadence_vocab]
    for label in forbidden_labels:
        kind = "authentic" if final_cadence == "authentic" else "plagal"
        if label.upper().startswith("V") and final_cadence == "authentic":
            conflicts.append({"kind": "strict_forbidden_chord",
                              "detail": f"accord {label} interdit par contrainte stricte mais requis par la cadence authentique visée",
                              "sources": [_intent_source("constraints")]})
        elif label.upper().startswith("IV") and final_cadence == "plagal":
            conflicts.append({"kind": "strict_forbidden_chord",
                              "detail": f"accord {label} interdit par contrainte stricte mais requis par la cadence plagale visée",
                              "sources": [_intent_source("constraints")]})
        _ = kind

    # --- sections, mesures, rythme harmonique -------------------------------- #
    form_template = FORM_SECTIONS.get(intent.form)
    if form_template is None:  # pragma: no cover - Intent déjà validé
        raise PlanRejected(f"forme Intent sans gabarit de sections : {intent.form!r}")
    duration_lock = lockings.get("duration") if isinstance(lockings.get("duration"), Mapping) else {}
    total_bars: Optional[int] = None
    total_source: dict[str, Any] = param_source("bars_per_section")
    if isinstance(duration_lock, Mapping) and isinstance(duration_lock.get("bars"), int):
        total_bars = int(duration_lock["bars"]); total_source = _locked_source("duration")
    elif isinstance(intent.duration.get("bars"), int):
        total_bars = int(intent.duration["bars"]); total_source = _intent_source("duration")
    if total_bars is None:
        total_bars = int(params["bars_per_section"]) * len(form_template)
    base, remainder = divmod(total_bars, len(form_template))
    section_bars = [base + (1 if i < remainder else 0) for i in range(len(form_template))]
    bars_per_chord = int(params["bars_per_chord"])
    add_decision("forme_et_sections",
                 f"forme {intent.form} : {len(form_template)} sections, {total_bars} mesures déclarées au total",
                 [_intent_source("form"), total_source], "declared",
                 sections=[key for key, _, _ in form_template], total_bars=total_bars)
    _gabarit = _gabarit_for_form(str(intent.form), form_template)
    if blues_active:
        blues_problems: list[str] = []
        if stack != "harmony.major_minor" or str(key_block.get("mode") or "") != "major":
            blues_problems.append("grille blues12 I7-IV7-V7 : mode majeur requis (la grille "
                                  "mineure n'est pas cette grille ; refus nomme, jamais etendue en silence)")
        if bars_per_chord != 1:
            blues_problems.append(f"grille blues12 : 1 accord par mesure exige (bars_per_chord=1), "
                                  f"recu {bars_per_chord}")
        if (int(params["meter_numerator"]), int(params["meter_denominator"])) != (4, 4):
            blues_problems.append("grille blues12 : mesure 4/4 declaree requise (12 mesures de 4 temps)")
        for _bi, _bb in enumerate(section_bars):
            if _bb != 12:
                blues_problems.append(f"grille blues12 : section S{_bi + 1} de {_bb} mesures "
                                      "(12 mesures par section exigees, total divisible par le nombre de sections)")
        for _bp in blues_problems:
            conflicts.append({"kind": "jazz_blues_grid_incompatible", "detail": _bp,
                              "sources": [param_source("jazz_blues_grid"), _intent_source("tonality"),
                                          _intent_source("duration")]})
        add_decision("grille_blues_12",
                     "grille blues12 declaree (parametre jazz_blues_grid) : etiquettes "
                     "dominantes-septiemes mesure par mesure I7x4 IV7x2 I7x2 V7x2 I7 V7 "
                     "(BLUES12_DEGREES), realisees par harmony.chords.realize et relues par "
                     "harmony.progression.analyze ; jamais le cycle generique I-ii ; sections "
                     "nommees theme / improvisation_ecrite / retour_theme en forme jazz",
                     [param_source("jazz_blues_grid"), _intent_source("form"), _intent_source("tonality")],
                     "declared",
                     grille_degrees=list(BLUES12_DEGREES),
                     unit_id=BLUES12_UNIT)
    add_decision("gabarit_annonce",
                 f"gabarit {intent.form} : {_gabarit['equivalence']}"
                 + (f" ; ancrage {_gabarit['ancrage']}" if _gabarit.get("ancrage") else "")
                 + " ; statut gabarit_de_premier_rang, jamais section détectée promue",
                 [_intent_source("form")], "declared",
                 sections=[key for key, _, _ in form_template],
                 gabarit=dict(_gabarit))

    # --- étiquettes harmoniques par rôle (vocabulaire des opérateurs) ------- #
    if stack == "harmony.major_minor":
        from anamu.harmony.functions import predominant_candidates
        candidates = predominant_candidates(harmony_key, seventh=bool(params["predominant_seventh"]))
        folk_tonic = "I" if harmony_key.mode == "major" else "i"
        roles = {
            "tonic": folk_tonic,
            "predominant": candidates[0],
            "plagal_predominant": ("IV" if harmony_key.mode == "major" else "iv"),
            "dominant": "V",
            "submediant": ("vi" if harmony_key.mode == "major" else "VI"),
        }
    else:
        modal_labels = _degree_labels_modal(str(intent.tonality.get("tonic") or "C"),
                                            str(intent.tonality.get("mode") or "major"))
        roles = {"tonic": modal_labels[1], "predominant": modal_labels[4],
                 "plagal_predominant": modal_labels[4], "dominant": modal_labels[5],
                 "submediant": modal_labels[6]}
        limits.append("mode modal : l'harmonisation documentaire SATB (harmony.major_minor uniquement) "
                      "n'est pas applicable ; la trajectoire est relue par tonal.journey et domains.harmony.cadences.")

    # --- modulation : chaîne appliquée par l'opérateur, ou refus motivé ------ #
    modulation_requested = ("modulation" in intent.desired_motifs_traits
                            or any("modulat" in str(t.get("kind") or "") or "modulat" in str(t.get("detector") or "")
                                   or any("modulat" in str(fn) for fn in t.get("functions_derived") or [])
                                   for t in retained_traits))
    modulation_locked = "modulation" in lockings_traits
    chain_labels: list[str] = []
    chain_detail: dict[str, Any] = {}
    modulation_section_index = len(form_template) - 2 if len(form_template) >= 2 else 0
    if modulation_requested and int(params["dominant_chain_depth"]) > 0 and not blues_active:
        if stack != "harmony.major_minor":
            msg = "modulation demandée en mode modal : compose_dominant_chain exige une clé harmony majeure/mineure ; aucune chaîne inventée"
            if modulation_locked:
                conflicts.append({"kind": "locked_modulation_unsupported_modal", "detail": msg,
                                  "sources": [_locked_source("desired_motifs_traits")]})
            add_decision("modulation", msg, [_intent_source("desired_motifs_traits")], "unsupported")
        else:
            try:
                from anamu.rootmotion.compose import compose_dominant_chain
                proposal = compose_dominant_chain(harmony_key, 2, int(params["dominant_chain_depth"]))
                detail = proposal.to_dict()
                chain_labels = [d.get("harmony_evaluation_label") for d in detail.get("proposed_dominants") or []]
                chain_detail = {"proposed_labels_source": detail.get("proposed_labels"),
                                "harmony_labels": chain_labels,
                                "declared_target_harmony_label": detail.get("declared_target_harmony_label"),
                                "reevaluation_confirmed": bool(detail.get("reevaluation_confirmed")),
                                "notice": detail.get("notice")}
                chain_labels = [str(x) for x in chain_labels if x] + [str(detail.get("declared_target_harmony_label"))] if detail.get("declared_target_harmony_label") else chain_labels
                if not detail.get("reevaluation_confirmed"):
                    conflicts.append({"kind": "dominant_chain_not_confirmed", "detail": "chaîne réévaluée non confirmée ; non insérée",
                                      "sources": [_intent_source("desired_motifs_traits"), param_source("dominant_chain_depth")]})
                    chain_labels = []
                else:
                    trait_refs = [t for t in retained_traits if any("modulat" in str(f) for f in t.get("functions_derived") or [])]
                    sources = [_intent_source("desired_motifs_traits"), param_source("dominant_chain_depth")]
                    sources += [_trait_source(t["piece_id"], t["trait_id"]) for t in trait_refs[:3]]
                    add_decision("modulation",
                                 f"chaîne de dominantes appliquées vers {detail.get('declared_target_harmony_label')} insérée en section {modulation_section_index}",
                                 sources, "evaluated", chain=chain_detail)
            except Exception as exc:  # DominantChainError et assimilés : refus nommé, pas d'invention
                msg = f"modulation : {type(exc).__name__}: {exc} ; aucune chaîne insérée"
                if modulation_locked:
                    conflicts.append({"kind": "locked_modulation_failed", "detail": msg,
                                      "sources": [_locked_source("desired_motifs_traits")]})
                add_decision("modulation", msg, [_intent_source("desired_motifs_traits")], "unsupported")

    # --- trajectoire complète, relue par les évaluateurs --------------------- #
    sections: list[dict[str, Any]] = []
    flat_labels: list[str] = []
    first_by_key: dict[str, tuple[list[str], dict[str, Any]]] = {}
    for index, ((section_key, role, closing), bars) in enumerate(zip(form_template, section_bars)):
        chord_count = max(2, bars // bars_per_chord) if bars >= 2 else 0
        is_final = closing == "final"
        _vocab_units = _vocabulary_units_for_section(
            section_key, role, closing,
            is_reuse=section_key in first_by_key and not is_final,
            is_modulation_section=(index == modulation_section_index and bool(chain_labels)))
        _vocab_block = {
            "vocabulary_units": _vocab_units,
            "vocabulary_status": "prouve_r47" if _vocab_units else "generic_unproven_vocabulary_unavailable",
            "chord_label_fill": "generic_unproven",
            "fill_detail": ("cycle _fill_labels libelle generic_unproven : remplissage "
                            "interieur non presente comme trajectoire composee prouvee ; "
                            "clotures et schemas cites relus par les evaluateurs communs"),
        }
        _figuration_block = _figuration_block_for_section(
            f"S{index + 1}", section_key, accepted, list(intent.instrumentation),
            genre_percussion=_genre_percussion_by_section.get(f"S{index + 1}"))
        _sec_meter = _section_meter(
            f"S{index + 1}", section_key, accepted,
            int(params["meter_numerator"]), int(params["meter_denominator"]))
        _sec_meter_at_slot = _meter_at_slot_for(f"S{index + 1}", section_key, accepted)
        _sec_roles_raw = _section_param_entry(
            f"S{index + 1}", section_key, accepted.get("roles_by_section") or {})
        _sec_silences_raw = _section_param_entry(
            f"S{index + 1}", section_key, accepted.get("silences_at_slot") or {})
        for _ferr in _figuration_block.get("errors") or []:
            conflicts.append({"kind": _ferr.get("kind") or "figuration_pattern_refused",
                              "detail": _ferr.get("detail"),
                              "sources": [param_source(FIGURATION_PARAMETER)]})
        # r51 : en grille blues12, la reprise finale du theme est aussi une
        # reprise exacte (reuse_of_section_key pose -> soprano fixee par le
        # generateur, motif exact_recurrence relu dans le MIDI produit).
        if section_key in first_by_key and (not is_final or blues_active):
            labels, reused = list(first_by_key[section_key][0]), first_by_key[section_key][1]
            prior = sections[next(i for i, s in enumerate(sections) if s.get("key") == section_key)]
            section_record: dict[str, Any] = {"section_id": f"S{index + 1}", "key": section_key, "role": role,
                                              "meter": _sec_meter,
                                              "bars": bars, "reuse_of_section_key": section_key,
                                              "chord_labels": labels, "realization": reused,
                                              "label_origins": list(prior.get("label_origins") or []),
                                              "vocabulary_units": list(prior.get("vocabulary_units") or []),
                                              "generic_unproven_slots": list(prior.get("generic_unproven_slots") or []),
                                              "vocabulary_unit_details": _vocab_block["vocabulary_units"],
                                              "vocabulary_status": _vocab_block["vocabulary_status"],
                                               "chord_label_fill": _chord_label_fill(
                                                   list(prior.get("generic_unproven_slots") or []),
                                                   len(labels)),
                                                "fill_detail": _vocab_fill_detail(
                                                    list(prior.get("generic_unproven_slots") or []),
                                                    len(labels), vocab_obj is not None),
                                              "corps_par_position": list(prior.get("corps_par_position") or []),
                                              "harmony_rotation": dict(prior.get("harmony_rotation") or {}),
                                              "figuration": _figuration_block,
                                                "meter_at_slot": prior.get("meter_at_slot"),
                                                 "silences_dates": list(prior.get("silences_dates") or []),
                                                 "roles_by_section": prior.get("roles_by_section"),
                                                 # r52 : la reprise exacte herite des roles
                                                 # ecrits, de l'objectif et du genre routes
                                                 # de sa section d'origine — jamais une
                                                 # section muette au plan alors que le MIDI
                                                 # la joue a l'identique (S4 AABA relue).
                                                 "roles_ecrits": dict(prior.get("roles_ecrits") or {}),
                                                 "objectif_melodique": dict(prior.get("objectif_melodique") or {}),
                                                 "harmony_rotation": dict(prior.get("harmony_rotation") or {}),
                                                 "genre_r52": (dict(prior.get("genre_r52") or {})
                                                               if prior.get("genre_r52") else None),
                                                **({"jazz_role": jazz_role_for_section(index, section_key, form_template[0][0]),
                                                    "jazz_blues_grid": {"degrees": list(BLUES12_DEGREES),
                                                                        "labels": list(labels),
                                                                        "unit_id": BLUES12_UNIT,
                                                                        "mesure_par_mesure": True}}
                                                   if blues_active else {}),
                                                "instanciation_hv": build_instanciation_hv(
                                                  vocabulary=vocab_obj,
                                                  vocabulary_unit_details=_vocab_block["vocabulary_units"],
                                                  label_origins=list(prior.get("label_origins") or []),
                                                  chord_labels=labels,
                                                  generic_slots=list(prior.get("generic_unproven_slots") or []),
                                                  closing=closing, final_cadence=final_cadence,
                                                  role=role, is_reuse=True,
                                                  is_modulation_section=False,
                                                  chain_labels=(),
                                                  figuration_block=_figuration_block,
                                                  corps_positions=list(prior.get("corps_par_position") or []))}
            sections.append(section_record); flat_labels.extend(labels)
            reprise_sources = [_intent_source("form")]
            reprise_extra: dict[str, Any] = {}
            if vocab_obj is not None:
                section_citations = _vocabulary_citations(vocab_obj, _VOCAB_SECTION_UNIT, [_VOCAB_SECTION_CONCEPT])
                if section_citations:
                    reprise_sources += [_vocabulary_source(c) for c in section_citations]
                    reprise_extra["vocabulary_citations"] = section_citations
            add_decision("reprise_section", f"section {section_key} : trajectoire reprise de sa première occurrence (forme {intent.form})",
                         reprise_sources, "declared", section_id=f"S{index + 1}", **reprise_extra)
            _reuse_generic = list(prior.get("generic_unproven_slots") or [])
            _reuse_motifs = {
                str(_e.get("position")): str(_e.get("motif_generique") or "")
                for _e in (prior.get("corps_par_position") or [])
                if isinstance(_e, Mapping)
                and int(_e.get("position")) in _reuse_generic}
            _prior_citations = list(prior.get("vocabulary_citations") or [])
            _prior_units = list(prior.get("vocabulary_units") or [])
            add_decision(
                "section_vocabulaire" if _prior_citations else "section_generic_unproven",
                f"section {section_key} (S{index + 1}, reprise) : emplacements "
                f"generic_unproven {sorted(_reuse_generic)} repris de la première "
                "occurrence, motifs publiés par emplacement (corps_par_position)",
                [_intent_source("tonality")]
                + [_vocabulary_source(_c) for _c in _prior_citations],
                "declared", section_id=f"S{index + 1}",
                vocabulary_units=_prior_units,
                vocabulary_citations=_prior_citations,
                generic_unproven_slots=sorted(_reuse_generic),
                generic_unproven_motifs=_reuse_motifs)
            continue
        if chord_count < 2:
            conflicts.append({"kind": "insufficient_section_bars",
                              "detail": f"section {section_key} : {bars} mesure(s) pour bars_per_chord={bars_per_chord}, cadence illisible",
                              "sources": [_intent_source("form"), param_source("bars_per_chord")]})
            chord_count = 2
        generic_motifs: dict[int, str] = {}
        # r52 : rotation harmonique nommée depuis les unités prouvées
        # (catalogue fermé _HARMONY_ROTATIONS) — le cycle I–pred–V bouclé
        # n'est plus le moteur par défaut ; sans rotation citable, les
        # positions restent generic_unproven avec motif (repli ci-dessous).
        _rot_name = ("prolongation_tonique" if index % 3 == 0
                     else "descente_tierces" if index % 3 == 1
                     else "retour_sous_mediante")
        _rot_degrees: Optional[dict[int, str]] = None
        if stack == "harmony.major_minor":
            _rot_degrees = _major_minor_degree_labels(
                str(key_block.get("tonic") or "C"), str(key_block.get("mode") or "major"))
            # la prédominante gouvernée reste celle de predominant_candidates
            if _rot_degrees is not None:
                _rot_degrees[2] = roles["predominant"]
        else:
            _rot_degrees = dict(modal_labels)
        _harmony_rotation: dict[str, Any] = {"nom": None, "unite": None,
                                             "statut": "generic_unproven",
                                             "rotation_degrees": None}
        if vocab_obj is not None:
            labels, vocab_citations, _covered, generic_from_fill, _harmony_rotation = \
                _fill_labels_from_units(
                    roles, chord_count, closing, final_cadence, vocab_obj,
                    rotation_degrees=_rot_degrees, rotation_name=_rot_name)
            schema_cits = [c for c in vocab_citations if c["unit_id"] == _VOCAB_SCHEMA_UNIT]
            cadence_cits = [c for c in vocab_citations if c["unit_id"] == _VOCAB_CADENCE_UNIT]
            return_cits = [c for c in vocab_citations if c["unit_id"] == _BODY_RETURN_UNIT]
            rotation_cits = [c for c in vocab_citations
                             if c["unit_id"] not in (_VOCAB_SCHEMA_UNIT, _VOCAB_CADENCE_UNIT,
                                                     _BODY_RETURN_UNIT)]
            head_len, tail_len = _vocabulary_head_tail_len(chord_count, closing, final_cadence)
            governed_queue = bool(cadence_cits)
            generic_set = set(generic_from_fill)
            label_origins: list[dict[str, Any]] = []
            for pos in range(chord_count):
                if pos in generic_set:
                    label_origins.append({"origin": "generic_unproven"})
                elif pos < head_len and rotation_cits:
                    cit = rotation_cits[0]
                    label_origins.append({"origin": "vocabulary", "unit_id": cit["unit_id"],
                                          "concept_id": cit["concept_id"],
                                          "evidence_ref": cit["evidence_ref"],
                                          "combinatoire_gouvernante": f"harmonie_depuis_unites_{_rot_name}"})
                elif pos < head_len:
                    # Tête gouvernée : adjacence prédominant→dominant ou
                    # continuation dominante (schema_predominant_dominante).
                    if not schema_cits:
                        label_origins.append({"origin": "generic_unproven"})
                        generic_set.add(pos)
                        continue
                    if labels[pos] == roles.get("tonic") and return_cits \
                            and pos >= 1 and label_origins[pos - 1].get("origin") == "vocabulary" \
                            and labels[pos - 1] == roles.get("dominant"):
                        cit = return_cits[0]
                        label_origins.append({"origin": "vocabulary", "unit_id": cit["unit_id"],
                                              "concept_id": cit["concept_id"],
                                              "evidence_ref": cit["evidence_ref"],
                                              "combinatoire_gouvernante": _BODY_RETURN_COMBINATOIRE})
                        continue
                    # Concept selon le rôle gouverné : dominante pré-terminale
                    # = continuation, prédominant d'adjacence = chemin prédominant.
                    if labels[pos] == roles.get("dominant"):
                        wanted = "harmony.dominant_continuation"
                    else:
                        wanted = "harmony.predominant_path"
                    cit = next((c for c in schema_cits if c["concept_id"] == wanted), schema_cits[0])
                    label_origins.append({"origin": "vocabulary", "unit_id": cit["unit_id"],
                                          "concept_id": cit["concept_id"],
                                          "evidence_ref": cit["evidence_ref"],
                                          "combinatoire_gouvernante": (
                                              "continuation_dominante"
                                              if cit["concept_id"] == "harmony.dominant_continuation"
                                              else "adjacence_predominant_dominant")})
                elif governed_queue:
                    # Queue d'articulation gouvernée par le schéma de cadence.
                    if not cadence_cits:
                        label_origins.append({"origin": "generic_unproven"})
                        generic_set.add(pos)
                        continue
                    cit = cadence_cits[0]
                    label_origins.append({"origin": "vocabulary", "unit_id": cit["unit_id"],
                                          "concept_id": cit["concept_id"],
                                          "evidence_ref": cit["evidence_ref"],
                                          "combinatoire_gouvernante": "queue_de_cadence"})
                elif pos >= head_len and schema_cits and closing == "final" and final_cadence != "plagal":
                    # Queue finale sans citation de cadence mais dont
                    # l'ouverture est l'adjacence prédominant→dominant.
                    rel = pos - head_len
                    if rel in (0, 1) and len(labels) > pos:
                        wanted = ("harmony.predominant_path" if labels[pos] == roles.get("predominant")
                                  else "harmony.dominant_continuation")
                        cit = next((c for c in schema_cits if c["concept_id"] == wanted), schema_cits[0])
                        label_origins.append({"origin": "vocabulary", "unit_id": cit["unit_id"],
                                              "concept_id": cit["concept_id"],
                                              "evidence_ref": cit["evidence_ref"],
                                              "combinatoire_gouvernante": (
                                                  "continuation_dominante"
                                                  if cit["concept_id"] == "harmony.dominant_continuation"
                                                  else "adjacence_predominant_dominant")})
                    else:
                        label_origins.append({"origin": "generic_unproven"})
                        generic_set.add(pos)
                else:
                    label_origins.append({"origin": "generic_unproven"})
                    generic_set.add(pos)
            generic_slots = sorted(generic_set)
            vocabulary_units = sorted({c["unit_id"] for c in vocab_citations})
            for _pos in generic_slots:
                if _pos == 0:
                    generic_motifs[_pos] = (
                        "ancre tonique d'ouverture du cycle fonctionnel : aucun schema "
                        "prouve ne gouverne l'etiquette initiale hors adjacence "
                        "predominant->dominant et queues de cadence ; defaut declare, "
                        "jamais presente prouve")
                elif labels[_pos] == roles.get("tonic"):
                    generic_motifs[_pos] = (
                        "ancre tonique de cycle fonctionnel : la resolution "
                        "dominante->tonique interieure n'est libellee ni schema "
                        "predominant ni cadence de queue ; etiquette generique nommee, "
                        "jamais presentee prouvee")
                elif not schema_cits:
                    generic_motifs[_pos] = (
                        "tete sans schema predominant->dominant citable au vocabulaire "
                        "charge : cycle residuel libelle generic_unproven, jamais prouve")
                else:
                    generic_motifs[_pos] = (
                        "emplacement de parite isole en fin de corps : aucune "
                        "dominante gouvernee ne le suit dans cette section ; "
                        "libelle generic_unproven, jamais presente prouve")
        else:
            labels = _fill_labels(roles, chord_count, closing, final_cadence)
            vocab_citations = []
            generic_slots = list(range(len(labels)))
            label_origins = [{"origin": "generic_unproven"} for _ in labels]
            vocabulary_units = []
            _fb_reason = _generic_fallback_reason or "vocabulaire indisponible"
            generic_motifs = {
                _pos: (f"repli generique explicite nomme ({_fb_reason}) : cycle "
                       "_fill_labels integralement libelle generic_unproven, "
                       "aucun choix presente comme prouve")
                for _pos in generic_slots}
        if blues_active and bars == 12 and chord_count == 12 \
                and stack == "harmony.major_minor" and str(key_block.get("mode") or "") == "major":
            # r51 : la grille nommee remplace integralement le remplissage
            # generique de cette section (jamais le squelette I-ii). Origines
            # ``vocabulary`` citees mesure par mesure (unite r51), grille
            # relue ensuite par _evaluate_section ci-dessous.
            labels = blues12_labels(roles)
            _blues_cits: list[dict[str, Any]] = []
            if vocab_obj is not None:
                for _cid in BLUES12_CONCEPTS:
                    try:
                        _blues_cits.append(vocab_obj.citation_for(BLUES12_UNIT, _cid))
                    except Exception:
                        pass
            if _blues_cits:
                _cit0 = _blues_cits[0]
                label_origins = [{"origin": "vocabulary", "unit_id": _cit0["unit_id"],
                                  "concept_id": _cit0["concept_id"],
                                  "evidence_ref": _cit0["evidence_ref"],
                                  "combinatoire_gouvernante": f"grille_blues_12_mesure_{_pos + 1}",
                                  "degree": BLUES12_DEGREES[_pos]}
                                 for _pos in range(len(labels))]
                vocab_citations = _blues_cits
                vocabulary_units = [BLUES12_UNIT]
                generic_slots = []
                generic_motifs = {}
            else:
                label_origins = [{"origin": "generic_unproven",
                                  "combinatoire_gouvernante": f"grille_blues_12_mesure_{_pos + 1}",
                                  "degree": BLUES12_DEGREES[_pos]}
                                 for _pos in range(len(labels))]
                generic_slots = list(range(len(labels)))
                generic_motifs = {_pos: "grille blues12 declaree sans vocabulaire charge : "
                                        "etiquettes dominantes-septiemes libellees "
                                        "generic_unproven, jamais presentees prouvees"
                                  for _pos in generic_slots}
        if index == modulation_section_index and chain_labels:
            keep = max(1, chord_count - len(chain_labels) - 1)
            tail = labels[-(1 if closing != "final" else 2):]
            labels = (labels[:keep] + chain_labels + tail)[:chord_count]
            while len(labels) < chord_count:
                labels.insert(-len(tail) if tail else None, roles["tonic"])
            # Les étiquettes insérées viennent de l'opérateur de chaîne, pas
            # du schéma prédominant : origines/motifs du corps alignés dessus
            # (la gouvernance de modulation reste citée au niveau section).
            # Le prédominant juste avant l'insertion, quand sa dominante
            # gouvernée (partenaire de paire) est remplacée par la chaîne,
            # perd son adjacence gouvernée : dégradé générique motivé.
            if 0 < keep <= len(label_origins):
                _prev = label_origins[keep - 1]
                if _prev.get("origin") == "vocabulary" \
                        and _prev.get("concept_id") == "harmony.predominant_path":
                    label_origins[keep - 1] = {"origin": "generic_unproven"}
                    if keep - 1 not in generic_slots:
                        generic_slots.append(keep - 1)
                    generic_motifs[keep - 1] = (
                        "predominant precedant la chaine de modulation : la "
                        "dominante gouvernee qui le suivait est remplacee par "
                        "l'etiquette inseree ; adjacence perdue, libelle "
                        "generic_unproven motive")
            for _pos in range(keep, min(chord_count, keep + len(chain_labels))):
                if _pos < len(label_origins):
                    label_origins[_pos] = {"origin": "generic_unproven"}
                if _pos not in generic_slots:
                    generic_slots.append(_pos)
                generic_motifs[_pos] = (
                    "etiquette inseree par la chaine de dominantes appliquees "
                    "(compose_dominant_chain, modulation) : gouvernee au niveau "
                    "section par region_tonale_installation_pivot, non libellee "
                    "schema_predominant_dominante au corps")
            generic_slots = sorted(set(generic_slots))
        _sec_silences_dates: list[dict[str, Any]] = []
        for _part_key in sorted(str(k) for k in _sec_silences_raw):
            for _pos in sorted(int(p) for p in (_sec_silences_raw.get(_part_key) or ())):
                if _pos >= len(labels):
                    conflicts.append({"kind": "silences_at_slot_out_of_range",
                                      "detail": f"section {f'S{index + 1}'} ({section_key}) partie "
                                                f"{_part_key!r} : position {_pos} hors section "
                                                f"({len(labels)} créneaux) — silence non daté, refus nommé",
                                      "sources": [param_source("silences_at_slot")]})
                    continue
                _sec_silences_dates.append({
                    "part": _part_key, "position": _pos,
                    "bar_in_section": _pos * bars_per_chord,
                    "section_id": f"S{index + 1}", "section_key": section_key,
                    "source": "llm_parameter"})
        _sec_roles: dict[str, str] = {}
        for _part_key in sorted(str(k) for k in _sec_roles_raw):
            _role_val = _sec_roles_raw.get(_part_key)
            _sec_roles[_part_key] = str(_role_val).strip().lower() if isinstance(_role_val, str) else str(_role_val)
            if _part_key not in [str(i) for i in intent.instrumentation]:
                conflicts.append({"kind": "roles_by_section_part_not_declared",
                                  "detail": f"section {f'S{index + 1}'} ({section_key}) : partie "
                                            f"{_part_key!r} absente de l'instrumentation déclarée",
                                  "sources": [param_source("roles_by_section")]})
        # --- r52 : rôles écrits par section (entrée/sortie/tacet/solo) --------- #
        # Chaque section déclare par partie nommée : entree (attaque à la
        # frontière), sortie (dernière position sonnante), tacet (silence
        # daté publié) ou solo (partie soliste seule). Sans paramètre
        # explicite, le profil de genre routé (ou le défaut) écrit la
        # première partie mélodique en entree/sortie et les autres en
        # accompagnement ; un tacet explicite exige un silence daté.
        _sec_roles_ecrits: dict[str, dict[str, Any]] = {}
        _instruments_r52 = [str(i) for i in (intent.instrumentation or ())]
        _melodic_parts = [p for p in _instruments_r52
                          if p not in PERCUSSION_PARTS] or _instruments_r52
        _lead = _melodic_parts[0] if _melodic_parts else None
        _tacet_parts = {str(s["part"]) for s in _sec_silences_dates
                        if str(s.get("part") or "")}
        _explicit_solo = next((p for p, r in _sec_roles.items()
                               if r in ("solo", "soliste")), None)
        for _p in _instruments_r52:
            if _p in _tacet_parts:
                _kind = "tacet"
            elif _explicit_solo == _p:
                _kind = "solo"
            elif _sec_roles.get(_p) in ("tacet",):
                _kind = "tacet"
            elif _p == _lead:
                _kind = "entree"
            else:
                _kind = "accompagnement"
            _sec_roles_ecrits[_p] = {"role_ecrit": _kind,
                                     "partie": _p,
                                     "entree_position": 0 if _kind == "entree" else None,
                                     "sortie_position": (len(labels) - 1
                                                         if _kind in ("entree", "solo")
                                                         and labels else None),
                                     "tacet_positions": sorted(
                                         int(s["position"]) for s in _sec_silences_dates
                                         if str(s.get("part") or "") == _p)}
        if any(v["role_ecrit"] == "tacet" for v in _sec_roles_ecrits.values()) \
                and not _sec_silences_dates and _sec_roles:
            conflicts.append({"kind": "r52_tacet_without_dated_silence",
                              "detail": f"section {f'S{index + 1}'} : rôle "
                                        "tacet écrit sans silence daté publié "
                                        "(silences_at_slot requis) ; refus nommé",
                              "sources": [param_source("roles_by_section")]})
        # objectif mélodique explicite de la section (r52), jamais de notes :
        # sans objectif, la section est publiée générique (objectif_statut).
        _objectif = (_melodic_by_section.get(f"S{index + 1}")
                     or _melodic_by_section.get(str(section_key)))
        _objectif_block: dict[str, Any] = (
            {"statut": "gouverne", **dict(_objectif)}
            if _objectif else
            {"statut": "generique", "contour": None, "motif_cible": None,
             "geste_attaque": None, "geste_resolution": None,
             "motif": ("section sans objectif mélodique explicite : ligne "
                       "générique publiée, faisceau non gouverné")})
        _corps = _corps_par_position(
            vocab_obj, chord_labels=labels, label_origins=label_origins,
            generic_slots=generic_slots, generic_motifs=generic_motifs,
            bars_per_chord=bars_per_chord,
            meter_numerator=int(_sec_meter["numerator"]),
            meter_denominator=int(_sec_meter["denominator"]),
            meter_at_slot=_sec_meter_at_slot,
            silences_dates=_sec_silences_dates,
            roles_by_section=_sec_roles or None)
        evaluation = _evaluate_section(labels, harmony_key, stack, intent)
        section_block: dict[str, Any] = {"section_id": f"S{index + 1}", "key": section_key, "role": role,
                                         "meter": _sec_meter,
                                         "bars": bars, "closing": closing, "chord_labels": labels,
                                         "evaluation": evaluation,
                                         "label_origins": label_origins,
                                         "vocabulary_units": vocabulary_units,
                                         "vocabulary_citations": vocab_citations,
                                         "generic_unproven_slots": sorted(generic_slots),
                                         "vocabulary_unit_details": _vocab_block["vocabulary_units"],
                                         "vocabulary_status": _vocab_block["vocabulary_status"],
                                          "chord_label_fill": _chord_label_fill(generic_slots, len(labels)),
                                          "fill_detail": _vocab_fill_detail(generic_slots, len(labels), vocab_obj is not None),
                                           "corps_par_position": _corps,
                                           "figuration": _figuration_block,
                                           "meter_at_slot": (
                                               {str(_p): dict(_m) for _p, _m in sorted(_sec_meter_at_slot.items())}
                                               if _sec_meter_at_slot else None),
                                            "silences_dates": list(_sec_silences_dates),
                                             "roles_by_section": (dict(_sec_roles) if _sec_roles else None),
                                             "roles_ecrits": dict(_sec_roles_ecrits),
                                             "objectif_melodique": dict(_objectif_block),
                                             "harmony_rotation": dict(_harmony_rotation),
                                             "genre_r52": ({"kind": genre_r52_name,
                                                            "concept_id": (genre_profile or {}).get("concept_id"),
                                                            "concept_statut": (genre_profile or {}).get("concept_statut"),
                                                            "unite_prouvee": (genre_profile or {}).get("unite_prouvee"),
                                                            "percussion_pattern": _genre_percussion_by_section.get(f"S{index + 1}"),
                                                            "swing_written": (str((genre_profile or {}).get("swing_written") or "none"))}
                                                           if genre_profile is not None else None),
                                            **({"jazz_role": jazz_role_for_section(index, section_key, form_template[0][0]),
                                                "jazz_blues_grid": {"degrees": list(BLUES12_DEGREES),
                                                                    "labels": list(labels),
                                                                    "unit_id": BLUES12_UNIT,
                                                                    "mesure_par_mesure": True}}
                                               if blues_active else {}),
                                            "instanciation_hv": build_instanciation_hv(
                                             vocabulary=vocab_obj,
                                             vocabulary_unit_details=_vocab_block["vocabulary_units"],
                                             label_origins=label_origins,
                                             chord_labels=labels,
                                             generic_slots=sorted(generic_slots),
                                             closing=closing, final_cadence=final_cadence,
                                             role=role, is_reuse=False,
                                             is_modulation_section=(index == modulation_section_index and bool(chain_labels)),
                                              chain_labels=tuple(chain_labels) if index == modulation_section_index else (),
                                              figuration_block=_figuration_block,
                                              corps_positions=_corps)}
        sections.append(section_block)
        if vocab_citations:
            section_sources = [_intent_source("tonality")] + [_vocabulary_source(c) for c in vocab_citations]
            add_decision("section_vocabulaire",
                         f"section {section_key} ({section_block['section_id']}) : unités prouvées "
                         f"{vocabulary_units} ({len(vocab_citations)} citations concept+preuve)"
                         + (f" ; {len(generic_slots)} emplacement(s) generic_unproven explicite(s)" if generic_slots else ""),
                          section_sources, "declared", section_id=section_block["section_id"],
                          vocabulary_units=vocabulary_units, vocabulary_citations=vocab_citations,
                          generic_unproven_slots=sorted(generic_slots),
                          generic_unproven_motifs={str(p): generic_motifs[p]
                                                   for p in sorted(generic_motifs)})
        elif generic_slots:
            add_decision("section_generic_unproven",
                         f"section {section_key} ({section_block['section_id']}) : "
                         f"{len(generic_slots)} emplacement(s) issu(s) du cycle générique, "
                         f"libellés generic_unproven (aucun vocabulaire prouvé chargé ou couvrant ce rôle)",
                          [{"source_kind": "plan_default", "parameter": "generic_fallback", "value": "generic_unproven"},
                           _intent_source("tonality")], "declared",
                          section_id=section_block["section_id"],
                          generic_unproven_slots=sorted(generic_slots),
                          generic_unproven_motifs={str(p): generic_motifs[p]
                                                   for p in sorted(generic_motifs)})
        first_by_key[section_key] = (labels, evaluation["realization"])
        flat_labels.extend(labels)
        if _sec_meter_at_slot:
            add_decision("meter_at_slot_intra_section",
                         f"section {section_key} ({section_block['section_id']}) : métriques "
                         f"intra-section déclarées {sorted(_sec_meter_at_slot.items())} ; "
                         "changements cités par position (r50_rythme_swing_subdivisions_ticks, "
                         "r50_horloge_metrique_ticks) dans corps_par_position",
                         [param_source("meter_at_slot")], "declared",
                         section_id=section_block["section_id"],
                         meter_at_slot={str(_p): dict(_m) for _p, _m in sorted(_sec_meter_at_slot.items())})
        if _sec_silences_dates:
            add_decision("silences_dates",
                         f"section {section_key} ({section_block['section_id']}) : "
                         f"{len(_sec_silences_dates)} silence(s) daté(s) publiés "
                         f"{[(s['part'], s['position']) for s in _sec_silences_dates]} ; "
                         "grille r50 citée par position (silences_dates)",
                         [param_source("silences_at_slot")], "declared",
                         section_id=section_block["section_id"],
                         silences_dates=list(_sec_silences_dates))
        if _sec_roles:
            add_decision("roles_by_section",
                         f"section {section_key} ({section_block['section_id']}) : rôles "
                         f"alternés/solos écrits par patron de section {_sec_roles} ; "
                         "alternance prouvée citée "
                         "(r50_echanges_reciproques_alternance_prouvee), jamais de rôle "
                         "soliste nommé promu",
                         [param_source("roles_by_section")], "declared",
                         section_id=section_block["section_id"],
                         roles_by_section=dict(_sec_roles))
        add_decision("roles_ecrits_r52",
                     f"section {section_key} ({section_block['section_id']}) : rôles "
                     f"écrits par partie nommée "
                     f"{{ {', '.join(f'{k}={v.get('role_ecrit')}' for k, v in sorted(_sec_roles_ecrits.items()))} }} "
                     f"(entrée/sortie/tacet/solo ; tacet = silences datés "
                     f"{[ (s['part'], s['position']) for s in _sec_silences_dates ]})",
                     [param_source("roles_by_section")] if "roles_by_section" in accepted
                     else [_intent_source("instrumentation")],
                     "declared", section_id=section_block["section_id"],
                     roles_ecrits=dict(_sec_roles_ecrits))
        if _objectif_block["statut"] == "gouverne":
            add_decision("objectif_melodique_section",
                         f"section {section_key} ({section_block['section_id']}) : objectif "
                         f"mélodique explicite contour={_objectif_block.get('contour')!r} "
                         f"motif_cible={_objectif_block.get('motif_cible')!r} "
                         f"geste_attaque={_objectif_block.get('geste_attaque')!r} "
                         f"geste_resolution={_objectif_block.get('geste_resolution')!r} "
                         "gouvernant le faisceau de soprano en génération",
                         [param_source("melodic_objectives")], "declared",
                         section_id=section_block["section_id"],
                         objectif_melodique=dict(_objectif_block))
        else:
            add_decision("objectif_melodique_generique",
                         f"section {section_key} ({section_block['section_id']}) : section "
                         "sans objectif mélodique explicite nommée générique "
                         "(objectif_statut=generique), faisceau non gouverné",
                         [{"source_kind": "plan_default", "parameter": "melodic_objectives",
                           "value": "generique"}], "declared",
                         section_id=section_block["section_id"],
                         objectif_melodique=dict(_objectif_block))
        if labels and forbidden_labels:
            hit = [lab for lab in labels if lab in forbidden_labels]
            if hit:
                conflicts.append({"kind": "strict_forbidden_chord",
                                  "detail": f"section {section_key} : accord(s) interdit(s) présent(s) {hit}",
                                  "sources": [_intent_source("constraints")]})
        if is_final:
            confirmed = evaluation["cadence_at_final"]
            expected = final_cadence
            agrees = (expected == "authentic" and confirmed in ("authentic", "perfect_authentic", "imperfect_authentic")) or \
                     (expected == "plagal" and confirmed == "plagal") or \
                     (expected == "half" and confirmed in ("half", "phrygian_half"))
            if not agrees:
                conflicts.append({"kind": "cadence_not_confirmed",
                                  "detail": f"section finale {section_key} : cadence visée {expected}, évaluateur={confirmed!r}",
                                  "sources": cadence_sources})
            else:
                add_decision("cadence_finale_evaluee",
                             f"section finale {section_key} : cadence {confirmed} confirmée par l'évaluateur commun ({evaluation['evaluator']})",
                             cadence_sources + [_intent_source("tonality")], "evaluated",
                             cadence_kind=confirmed, expected_cadence=expected)
    # --- gabarit de corps entier r51 (moderne_chanson / sonate_classique) ---- #
    if isinstance(accepted.get("genre_body_template"), Mapping):
        from anamu.harmony.pitch import parse_tonic as _parse_tonic_genre
        _genre_template = dict(accepted["genre_body_template"])
        _genre_blocks, _genre_conflicts = _genre_apply_template(
            vocab_obj, sections=sections, template=_genre_template,
            form_template=form_template,
            tonic_pc=_parse_tonic_genre(str(intent.tonality.get("tonic") or "C")),
            bars_per_chord=bars_per_chord,
            instrumentation=list(intent.instrumentation),
            final_cadence=final_cadence)
        for _gc in _genre_conflicts:
            conflicts.append({"kind": _gc.get("kind") or "genre_template_conflict",
                              "detail": _gc.get("detail"),
                              "sources": [param_source("genre_body_template"),
                                          _intent_source("form")]})
        _genre_total = 0
        _genre_total_body = 0
        _genre_generic_body = 0
        _genre_by_section: list[dict[str, Any]] = []
        for _idx, (_blk, _sec) in enumerate(zip(_genre_blocks, sections)):
            _labels_n = len(_sec.get("chord_labels") or [])
            _gen = sorted(int(x) for x in (_sec.get("generic_unproven_slots") or []))
            _body_gen = [g for g in _gen if g < _labels_n - int(_blk.get("tail_len") or 0)]
            _genre_total += _labels_n
            _genre_total_body += max(0, _labels_n - int(_blk.get("tail_len") or 0))
            _genre_generic_body += len(_body_gen)
            _genre_by_section.append({
                "section_id": _sec.get("section_id"), "nom": _blk.get("nom"),
                "slots": _labels_n, "generic_unproven": len(_gen),
                "tail_len": int(_blk.get("tail_len") or 0),
                "generic_body_hors_queue": len(_body_gen),
                "body_slots_hors_queue": max(0, _labels_n - int(_blk.get("tail_len") or 0)),
                "generic_positions": _gen,
                "themes": [{"nom": t.get("nom"), "start": t.get("start"),
                            "end": t.get("end"), "region": t.get("region"),
                            "region_tonic_pc": t.get("region_tonic_pc"),
                            "end_label": t.get("end_label")}
                           for t in (_blk.get("themes") or [])],
                "solo_ecrit": _blk.get("solo_ecrit"),
                "meter_changes": _blk.get("meter_changes") or []})
            add_decision(
                "genre_template_section",
                f"section {_sec.get('section_id')} ({_sec.get('key')}) gabarit "
                f"{_genre_template.get('kind')} nom {_blk.get('nom')!r} : thèmes "
                f"{[t.get('nom') for t in (_blk.get('themes') or [])]} "
                f"(régions {[t.get('region') for t in (_blk.get('themes') or [])]}), "
                f"solo écrit {_blk.get('solo_ecrit') or 'aucun'} ; unités prouvées "
                "citées par position dans corps_par_position (motif/phrase/"
                "cadence/région/solo), déclarations au plan jamais détectées",
                [param_source("genre_body_template"), _intent_source("form")],
                "declared", section_id=_sec.get("section_id"),
                genre_template=dict(_blk),
                generic_unproven_slots=_gen)
        add_decision(
            "genre_body_template_piece",
            f"gabarit corps entier {_genre_template.get('kind')} instancié par "
            f"position sur {_genre_total} créneaux : generic_unproven corps "
            f"hors queue de cadence citée {_genre_generic_body}/{_genre_total_body} "
            f"(seuil r51 <= 25 % corps hors queue, par pièce) ; détail par section "
            "publié au plan et relu par le garde-fou r51",
            [param_source("genre_body_template"), _intent_source("form")],
            "declared",
            genre_kind=str(_genre_template.get("kind") or ""),
            sections=_genre_by_section,
            generic_body_hors_queue=_genre_generic_body,
            body_slots_hors_queue=_genre_total_body,
            generic_share_hors_queue=(round(_genre_generic_body / _genre_total_body, 4)
                                      if _genre_total_body else None),
            seuil_r51=0.25)
        limits.append("gabarit de corps entier r51 (genre_body_template, liste "
                      "blanche) : forme chanson déclarée et sonate complète "
                      "nommée instanciées par position sur les sections de "
                      "l'Intent, jamais formes détectées ; samba/rock sans "
                      "preuve r50 refusés nommément ; le taux generic_unproven "
                      "reste publié par emplacement, jamais repeint par le "
                      "gabarit.")

    whole_evaluation = _evaluate_section(flat_labels, harmony_key, stack, intent) if flat_labels else {}
    _flat_generic_count = sum(len(s.get("generic_unproven_slots") or []) for s in sections)
    add_decision("trajectoire_harmonique",
                 f"{len(flat_labels)} emplacements d'accords sur {total_bars} mesures "
                 f"(rythme harmonique déclaré : 1 accord / {bars_per_chord} mesure(s))"
                 + (f" ; {_flat_generic_count} emplacement(s) generic_unproven explicite(s)"
                    if _flat_generic_count else " ; aucun emplacement generic_unproven"),
                 [_intent_source("tonality"), _intent_source("duration"), param_source("bars_per_chord")],
                 "evaluated", evaluator=whole_evaluation.get("evaluator"),
                 generic_unproven_slots_total=_flat_generic_count)
    for _sec in sections:
        _details = _sec.get("vocabulary_unit_details") or []
        _unit_ids = [(u.get("unit_id") if isinstance(u, Mapping) else u)
                     for u in (_details or _sec.get("vocabulary_units") or [])]
        add_decision("vocabulary_units_section",
                     f"section {_sec.get('section_id')} ({_sec.get('key')}) : "
                     f"{len(_unit_ids)} unite(s) prouvee(s) r47 citee(s) concept_id+evidence_ref ; "
                     f"remplissage interieur libelle generic_unproven",
                     [_intent_source("form"), {"source_kind": "plan_default", "parameter": "vocabulary_r47"}],
                     "declared", section_id=_sec.get("section_id"),
                     unit_ids=_unit_ids,
                     chord_label_fill=_sec.get("chord_label_fill"))
    for _sec in sections:
        _fig = _sec.get("figuration") or {}
        _pats = _fig.get("patterns_by_part") or {}
        _declared = _fig.get("status") == "declared"
        add_decision("figuration_section",
                     f"section {_sec.get('section_id')} ({_sec.get('key')}) : figuration "
                     f"{_fig.get('status') or 'homorythmique_defaut'} "
                     f"patrons={{ {', '.join(f'{k}={v.get('pattern')}' for k, v in sorted(_pats.items()))} }} ; "
                     "chaque patron cite son unité prouvée (concept_id+evidence_ref), "
                     "un patron sans preuve est refusé nommément",
                     [param_source(FIGURATION_PARAMETER)] if _declared
                     else [{"source_kind": "plan_default", "parameter": FIGURATION_PARAMETER}],
                     "declared", section_id=_sec.get("section_id"),
                     figuration_status=_fig.get("status"),
                     patterns={k: v.get("pattern") for k, v in sorted(_pats.items())},
                     unit_ids={k: v.get("unit_ids") for k, v in sorted(_pats.items())})
    limits.append("figuration par section (r46 roles/figuration) : paramètre additif "
                  "figuration_by_section validé par la liste blanche (jamais de notes), "
                  "résolu en unités prouvées du vocabulaire versionné ; absent = "
                  "squelette homorythmique historique inchangé ; patron sans preuve "
                  "ou unité hypothèse refusé nommément au plan.")
    limits.append("meter_by_section (additif, liste blanche) : métrique declarée par "
                  "section (override du defaut global meter_numerator/denominator, "
                  "jamais de notes) ; le corps par position cite la metrique effective "
                  "de sa section (unites grille + r49_metrique), la generation date les "
                  "creaneaux avec la metrique de leur section et publie les changements "
                  "de metrique aux frontieres de section. Patron de figuration "
                  "'silence' : partie tacet sur toute la section (repos ecrit, aucun "
                  "evenement emis pour cette partie/section), resolu par les unites "
                  "prouvees grille_notation_metrique et r49_familles_motif_variations "
                  "(motif.measured_block_returns) ; une partie silencieuse partout "
                  "reste signalee par la critique (declared_part_without_event).")
    limits.append("vocabulaire consomme par section (registre versionne par defaut, "
                  "etendu /2 depuis r49) : chaque section cite ses unites "
                  "prouvees avec concept_id+evidence_ref ; provenances honnetes par "
                  "emplacement : cycles repetes predominant->dominant sur le corps "
                  "entier et queue de cadence sont libelles vocabulary avec "
                  "combinatoire_gouvernante nommee, tout emplacement residuel "
                  "(ancre initiale, parite isolee, repli _fill_labels explicite) est "
                  "generic_unproven motive dans corps_par_position, jamais silencieux.")

    # --- motifs : abstractions des traits retenus, jamais des passages ------- #
    motifs: list[dict[str, Any]] = []
    matched_requested: set[str] = set()
    for position, trait in enumerate(retained_traits):
        for req in trait.get("matched_requested") or []:
            matched_requested.add(str(req))
        abstraction = trait.get("abstraction") or {}
        atype = str(abstraction.get("type") or "texture")
        section_id = f"S{(position % len(form_template)) + 1}"
        cell = {"cell_id": f"cell-{position + 1:02d}", "type": atype,
                "description": abstraction.get("description"),
                "transform_hint": abstraction.get("transform_hint"),
                "source_passage_copied": bool(abstraction.get("source_passage_copied", False)),
                "section_id": section_id,
                "sources": [_trait_source(trait["piece_id"], trait["trait_id"])]}
        # Statut de réalisation réel (r47) : le planificateur ne réalise aucun
        # motif comme matériau — tout motif de trait_index reste declare_only.
        # `realise` n'est jamais émis ici ; un motif sans correspondance
        # prouvée au vocabulaire est refuse_nom ou libellé hypothèse.
        motif_status = "declare_only"
        motif_unit: Optional[str] = None
        motif_citation: Optional[dict[str, Any]] = None
        motif_refusal: Optional[str] = None
        if vocab_obj is not None:
            mapped = _MOTIF_ABSTRACTION_TO_UNIT.get(atype)
            trait_concepts = [str(c) for c in trait.get("concept_ids") or []]
            matched_citations = vocab_obj.units_for_concepts(trait_concepts)
            matched_citations = [c for c in matched_citations if c["unit_id"] in _VOCAB_MOTIF_UNITS]
            if matched_citations:
                motif_citation = matched_citations[0]
                motif_unit = motif_citation["unit_id"]
            else:
                hyp_concepts = [c for c in trait_concepts
                                if vocab_obj.classify_concept(c) in ("hypothese_a_verifier", "non_promu", "hors_perimetre")]
                if hyp_concepts:
                    motif_status = "hypothese_a_verifier"
                    motif_refusal = (f"motif {cell['cell_id']} : concepts du trait "
                                     f"{sorted(set(hyp_concepts))} sans unité prouvée au vocabulaire "
                                     f"(hypothèse/non promu/hors périmètre) — libellé hypothèse, non réalisé")
                elif trait_concepts:
                    motif_status = "refuse_nom"
                    motif_refusal = (f"motif {cell['cell_id']} : aucun concept du trait "
                                     f"({trait.get('trait_id')}) ne correspond à une unité "
                                     f"motif/texture prouvée du vocabulaire — refusé nommément")
                elif mapped is not None:
                    # Trait sans concept déclaré : correspondance par type
                    # d'abstraction vers l'unité prouvée du même rôle.
                    try:
                        motif_citation = vocab_obj.citation_for(mapped[0], mapped[1])
                        motif_unit = mapped[0]
                    except Exception:
                        motif_status = "refuse_nom"
                        motif_refusal = (f"motif {cell['cell_id']} : unité mappée {mapped[0]!r} "
                                         f"non citable au vocabulaire — refusé nommément")
                else:
                    motif_status = "refuse_nom"
                    motif_refusal = (f"motif {cell['cell_id']} : aucun concept ni type prouvé "
                                     f"au vocabulaire — refusé nommément")
        cell["realization_status"] = motif_status
        if motif_unit:
            cell["vocabulary_unit_id"] = motif_unit
        if motif_citation is not None:
            cell["vocabulary_citation"] = motif_citation
        if motif_refusal:
            cell["motif_refusal"] = motif_refusal
        motifs.append(cell)
        motif_extra: dict[str, Any] = {"cell_id": cell["cell_id"], "realization_status": motif_status}
        motif_sources = [_trait_source(trait["piece_id"], trait["trait_id"])]
        if motif_citation is not None:
            motif_sources.append(_vocabulary_source(motif_citation))
            motif_extra["vocabulary_citation"] = motif_citation
        if motif_refusal:
            motif_extra["motif_refusal"] = motif_refusal
        if atype == "motif_transformable":
            add_decision("motif_transformable",
                         f"cellule {cell['cell_id']} ({section_id}) : {abstraction.get('transform_hint')} "
                         f"— statut {motif_status} (jamais réalisé comme matériau par le plan)",
                         motif_sources, "declared", **motif_extra)
        elif atype == "plan":
            add_decision("organisation_conforme_trait",
                         f"trait {trait['trait_id']} : organisation reprise comme abstraction en {section_id} — statut {motif_status}",
                         motif_sources, "declared", **motif_extra)
        else:
            add_decision("texture_trait",
                         f"trait {trait['trait_id']} : indication de texture en {section_id} (abstraction seule) — statut {motif_status}",
                         motif_sources, "declared", **motif_extra)
    for wanted in intent.desired_motifs_traits:
        if wanted in matched_requested:
            continue
        trait_hits = [t for t in retained_traits if wanted in (t.get("matched_requested") or [])]
        if trait_hits:
            continue
        if wanted == "modulation" and chain_labels:
            continue
        if wanted in ("cadence_authentique", "cadence_plagale"):
            # déjà portée par la décision de cadence finale évaluée ci-dessus
            continue
        status_text = "aucun trait source concordant retenu pour cette demande"
        add_decision("trait_desire_sans_source", f"{wanted} : {status_text}",
                     [_intent_source("desired_motifs_traits")], "unresolved", requested=wanted)
        if wanted in lockings_traits:
            conflicts.append({"kind": "locked_trait_without_source",
                              "detail": f"trait verrouillé {wanted} sans source retenue ni réalisation déclarée dans ce plan",
                              "sources": [_locked_source("desired_motifs_traits")]})
    if search_result is None:
        limits.append("aucune recherche de traits fournie : provenance limitée à l'Intent ; "
                      "aucune source externe n'est inventée.")

    # --- rythme / métrique déclarés ------------------------------------------ #
    tempo = params.get("tempo_bpm")
    duration_estimate: dict[str, Any] = {"status": "unknown_no_tempo"}
    if tempo is not None:
        if "meter_by_section" in accepted:
            _total_quarters = sum(
                float(_s.get("bars") or 0)
                * float(((_s.get("meter") or {}).get("numerator") or params["meter_numerator"]))
                * (4.0 / float(((_s.get("meter") or {}).get("denominator") or params["meter_denominator"])))
                for _s in sections)
            beats_per_bar = _total_quarters / float(total_bars) if total_bars else 0.0
        else:
            _total_quarters = float(total_bars) * float(params["meter_numerator"]) * (4.0 / float(params["meter_denominator"]))
            beats_per_bar = float(params["meter_numerator"]) * (4.0 / float(params["meter_denominator"]))
        seconds = _total_quarters * 60.0 / float(tempo)
        duration_estimate = {"status": "estimated_from_declared_parameters", "tempo_bpm": float(tempo),
                             "estimated_seconds": round(seconds, 3)}
        target = intent.duration.get("target_seconds")
        tolerance = intent.duration.get("tolerance_seconds")
        if isinstance(target, (int, float)) and tolerance is not None:
            if abs(seconds - float(target)) > float(tolerance) + 1e-9:
                conflicts.append({"kind": "duration_incompatible_with_tempo_parameter",
                                  "detail": f"estimation {seconds:.1f}s hors cible {target} ± {tolerance}s avec tempo_bpm={tempo}",
                                  "sources": [_intent_source("duration"), param_source("tempo_bpm")]})
    rhythm = {"meter": {"numerator": int(params["meter_numerator"]), "denominator": int(params["meter_denominator"]),
                        "source": "llm_parameter" if "meter_numerator" in accepted or "meter_denominator" in accepted else "plan_default"},
              "meters_by_section": {
                  str(_s.get("section_id")): {"numerator": int((_s.get("meter") or {}).get("numerator") or params["meter_numerator"]),
                                              "denominator": int((_s.get("meter") or {}).get("denominator") or params["meter_denominator"]),
                                              "source": (_s.get("meter") or {}).get("source", "plan_default")}
                  for _s in sections},
              "meters_at_slot": {
                  str(_s.get("section_id")): dict(_s.get("meter_at_slot") or {})
                  for _s in sections if _s.get("meter_at_slot")},
              "gabarit": dict(_gabarit),
              "harmonic_rhythm_bars_per_chord": bars_per_chord,
              "jazz_blues_grid": ({"grid": "blues12", "degrees": list(BLUES12_DEGREES),
                                   "unit_id": BLUES12_UNIT,
                                   "sections": {str(_s.get("section_id")): {
                                       "key": _s.get("key"), "jazz_role": _s.get("jazz_role"),
                                       "labels": list(_s.get("chord_labels") or [])}
                                       for _s in sections}}
                                  if blues_active else None),
              "swing_written": ({"declared": swing_written_name,
                                 "split_fraction": list(SWING_WRITTEN_RATIOS[swing_written_name]["split"]),
                                 "ratio": list(SWING_WRITTEN_RATIOS[swing_written_name]["ratio"]),
                                 "ticks_per_quarter_480": list(SWING_WRITTEN_RATIOS[swing_written_name]["ticks_per_quarter_480"]),
                                 "unit_id": SWING_WRITTEN_UNIT,
                                 "concepts": list(SWING_WRITTEN_CONCEPTS),
                                 "limite": "swing ecrit en ticks seulement : le swing percu/groove "
                                           "n'est jamais infere du patron quantifie (CM-320)"}
                                if swing_written_name != "none" else None),
              "total_bars": total_bars,
              "tempo_bpm": tempo,
              "duration_estimate": duration_estimate}
    _meters_summary = ""
    if "meter_by_section" in accepted:
        _meters_summary = (" ; métriques par section déclarées : " + ", ".join(
            f"{_sid}={_m['numerator']}/{_m['denominator']}"
            for _sid, _m in sorted(rhythm["meters_by_section"].items())))
    add_decision("rythme_metrique",
                 f"mesure déclarée {params['meter_numerator']}/{params['meter_denominator']}, "
                 f"1 accord / {bars_per_chord} mesure(s)" + _meters_summary + (f", tempo déclaré {tempo}" if tempo else ", tempo inconnu (durée non convertie)"),
                 [param_source("meter_numerator"), param_source("meter_denominator"),
                  param_source("bars_per_chord"), _intent_source("duration")]
                 + ([param_source("meter_by_section")] if "meter_by_section" in accepted else []),
                 "declared",
                 meters_by_section=rhythm["meters_by_section"] if "meter_by_section" in accepted else None)
    if swing_written_name != "none":
        _swing_sources = [param_source("swing_written")]
        _swing_cits: list[dict[str, Any]] = []
        if vocab_obj is not None:
            for _cid in SWING_WRITTEN_CONCEPTS:
                try:
                    _swing_cits.append(vocab_obj.citation_for(SWING_WRITTEN_UNIT, _cid))
                except Exception:
                    pass
            _swing_sources += [_vocabulary_source(_c) for _c in _swing_cits]
        _ratio = SWING_WRITTEN_RATIOS[swing_written_name]
        add_decision("swing_ecrit_declare",
                     f"swing ecrit declare {swing_written_name} : croches inegales "
                     f"{_ratio['ticks_per_quarter_480'][0]}/{_ratio['ticks_per_quarter_480'][1]} ticks "
                     f"a PPQ 480 (ratio {_ratio['ratio'][0]}/{_ratio['ratio'][1]}), realise en ticks "
                     "dans le MIDI produit et relu par section ; swing percu jamais infere",
                     _swing_sources, "declared",
                     swing_written=rhythm["swing_written"],
                     vocabulary_citations=_swing_cits)
        limits.append("swing ecrit (r51, parametre swing_written) : subdivisions inegales "
                      "declarees en rapports de ticks et realisees aux contretemps ecrits ; "
                      "aucun swing percu, groove ou laid-back n'est infere du patron quantifie "
                      "(limites CM-320 conservees, unite r50_rythme_swing_subdivisions_ticks).")
    if blues_active:
        _motif_cits: list[dict[str, Any]] = []
        _motif_sources = [param_source("jazz_blues_grid"), _intent_source("form")]
        if vocab_obj is not None:
            try:
                _mc = vocab_obj.citation_for("motif_reprise_exacte", "motif.exact_recurrence")
                _motif_cits = [_mc]
                _motif_sources.append(_vocabulary_source(_mc))
            except Exception:
                pass
        add_decision("forme_jazz_theme_improvisation_retour",
                     "forme jazz nommee : section theme, improvisation ecrite (variation "
                     "motivicienne de la section centrale, soprano distincte publiee par le "
                     "generateur), retour du theme en reprise exacte (reuse_of_section_key, "
                     "soprano fixee) ; motif cite par concept_id motif.exact_recurrence "
                     "(unite motif_reprise_exacte), retrouve a la relecture du MIDI produit",
                     _motif_sources, "declared",
                     sections=[{"section_id": str(_s.get("section_id")), "key": _s.get("key"),
                                "jazz_role": _s.get("jazz_role")} for _s in sections],
                     vocabulary_citations=_motif_cits)

    # --- texture et rôles instrumentaux déclarés ------------------------------ #
    instruments = list(intent.instrumentation)
    role_rows: list[dict[str, Any]] = []
    for position, instrument in enumerate(instruments):
        if instrument == "voice_soprano":
            role = "melodie_principale"
        elif instrument == "voice_bass":
            role = "basse"
        elif position == 0 and len(instruments) > 1:
            role = "melodie_principale"
        elif position == len(instruments) - 1 and len(instruments) > 1:
            role = "basse"
        else:
            role = "harmonie"
        role_rows.append({"instrument": instrument, "declared_role": role})
    texture = {"density": params["texture_density"], "roles": role_rows,
               "trait_texture_cells": [m["cell_id"] for m in motifs if m["type"] == "texture"],
               "figuration_by_section": {
                   _s.get("section_id"): {"status": (_s.get("figuration") or {}).get("status"),
                                          "patterns_by_part": {
                                              _k: {"pattern": _v.get("pattern"),
                                                   "unit_ids": _v.get("unit_ids"),
                                                   "status": _v.get("status"),
                                                   "citations": _v.get("citations")}
                                              for _k, _v in sorted(
                                                  ((_s.get("figuration") or {}).get("patterns_by_part") or {}).items())}}
                   for _s in sections}}
    add_decision("texture_roles",
                 f"rôles déclarés pour {len(role_rows)} instrument(s) de l'Intent, densité {params['texture_density']}",
                 [_intent_source("instrumentation"), param_source("texture_density")], "declared")

    # --- contraintes / préférences conservées, jamais perdues ----------------- #
    strict_rows = [{"field": k, "value": v, "source_kind": "locked_field"}
                   for k, v in sorted(lockings.items())]
    constraints_block = {
        "strict_locked_fields": strict_rows,
        "strict_recognized": [{"text": t, "cadence_kind": strict_kind} for t in intent.constraints
                              if _STRICT_CADENCE_RE.search(t.lower())],
        "forbidden_chord_labels": forbidden_labels,
        "free_text_constraints": [{"text": t, "interpretation": "texte libre conservé, non interprété mécaniquement"}
                                  for t in intent.constraints],
    }
    preferences = ([{"kind": "desired_trait", "value": t, "sources": [_intent_source("desired_motifs_traits")]}
                    for t in intent.desired_motifs_traits]
                   + [{"kind": "style_frame", "value": intent.style_frame, "sources": [_intent_source("style_frame")]}]
                   + [{"kind": "acceptance_criterion", "value": c, "sources": [_intent_source("acceptance_criteria")]}
                      for c in intent.acceptance_criteria])

    sources_block = {
        "intent_canonical_sha256": intent.canonical_sha256(),
        "index_fingerprint": search_result.get("index_fingerprint") if isinstance(search_result, Mapping) else None,
        "traits": retained_traits,
        "trait_search_status": (search_result or {}).get("status") if isinstance(search_result, Mapping) else "not_provided",
        "vocabulary": vocab_block,
    }
    parameters_block = {
        "accepted": accepted,
        "rejected": rejected_params,
        "effective": params,
        "whitelist": sorted(PARAMETER_SPECS),
    }
    if not retained_traits and search_result is not None:
        limits.append("recherche fournie sans trait cité retenu : aucune abstraction source ; "
                      "les demandes de traits restent des préférences Intent non sourceées.")
    limits.extend([
        "plan de paramètres seulement : aucune note n'est produite ici ; la réalisation relève "
        "des opérateurs (harmonization_document_proposals, instrumentation) sous verrous explicites.",
        "mesure et tempo par défaut déclarés du planificateur quand l'Intent ne les porte pas : "
        "hypothèses explicites, pas des faits de la demande.",
        "les abstractions de traits (plan/motif_transformable/texture) ne copient aucun passage source.",
        "vocabulaire r47 : " + ("registre chargé (défaut r48 ou explicite), unités citées par "
                                  "section avec concept_id+evidence_ref ; seuls les emplacements "
                                  "gouvernés sont libellés vocabulary, l'alternance intérieure "
                                  "résiduelle est generic_unproven nommée."
                                  if vocab_obj is not None else
                                  "repli générique explicite nommé (generic_fallback_explicit "
                                  "journalisé) : tous les emplacements sont libellés "
                                  "generic_unproven, jamais silencieux.")
        + " motifs de trait_index : statut declare_only (jamais realise par le plan).",
    ])
    # --- instanciation hv : motifs par section réinjectés (declare_only) --- #
    _motifs_by_section: dict[str, list[dict[str, Any]]] = {}
    for _motif in motifs:
        _motifs_by_section.setdefault(str(_motif.get("section_id") or ""), []).append(dict(_motif))
    for _section in sections:
        _sid = str(_section.get("section_id") or "")
        _section["instanciation_hv"] = build_instanciation_hv(
            vocabulary=vocab_obj,
            vocabulary_unit_details=_section.get("vocabulary_unit_details") or [],
            label_origins=_section.get("label_origins") or [],
            chord_labels=_section.get("chord_labels") or [],
            generic_slots=_section.get("generic_unproven_slots") or [],
            closing=str(_section.get("closing") or ("middle" if not _section.get("reuse_of_section_key") else "middle")),
            final_cadence=final_cadence,
            role=str(_section.get("role") or ""),
            is_reuse=bool(_section.get("reuse_of_section_key")),
            is_modulation_section=(_sid == f"S{modulation_section_index + 1}" and bool(chain_labels)),
            chain_labels=tuple(chain_labels) if (_sid == f"S{modulation_section_index + 1}" and chain_labels) else (),
            figuration_block=_section.get("figuration") or {},
            motifs_for_section=tuple(_motifs_by_section.get(_sid) or ()),
            corps_positions=list(_section.get("corps_par_position") or []),
        )
    _hv_piece = _hv_piece_summary(sections)
    # --- r52 : bloc genre routé + harmonie depuis unités + objectifs --------- #
    _r52_generic_fallback_count = 0
    for _s in sections:
        for _o in _s.get("label_origins") or []:
            if isinstance(_o, Mapping) and _o.get("origin") == "generic_unproven":
                _r52_generic_fallback_count += 1
    _r52_block: dict[str, Any] = {
        "genre": genre_r52_name, "profil_reconnu": bool(genre_profile),
        "concept_id": (genre_profile or {}).get("concept_id"),
        "concept_statut": (genre_profile or {}).get("concept_statut"),
        "preuve": (genre_profile or {}).get("preuve"),
        "unite_prouvee": (genre_profile or {}).get("unite_prouvee"),
        "unite_concepts": list((genre_profile or {}).get("unite_concepts") or ()),
        "decision_nom": (genre_profile or {}).get("decision_nom"),
        "swing_written": swing_written_name,
        "percussion_par_section": dict(_genre_percussion_by_section),
        "sections": [{"section_id": _s.get("section_id"),
                      "objectif_statut": (_s.get("objectif_melodique") or {}).get("statut"),
                      "harmony_rotation": dict(_s.get("harmony_rotation") or {}),
                      "generic_unproven_slots": list(_s.get("generic_unproven_slots") or []),
                      "roles_ecrits": dict(_s.get("roles_ecrits") or {})}
                     for _s in sections],
        "generic_unproven_total": _flat_generic_count,
        "generic_fallback_slots": _r52_generic_fallback_count,
        "politique_harmonie": ("harmonie depuis unites prouvees citees par position "
                               "(rotations nommees) ; le cycle tonique->predominante->"
                               "dominante boucle n'est plus le moteur par defaut ; "
                               "repli _fill_labels seulement nomme avec motif, "
                               "compte dans generic_fallback_slots/generic_unproven_total"),
        "limite": ("reconnaissance validee r52 seulement : tout genre sans profil "
                   "valide est refuse nomme « style non identifiable » ; les "
                   "patterns routes sont les patrons prouves du vocabulaire "
                   "instancies par section, jamais recopies d'un temoin d'un "
                   "autre genre (anti-recyclage)"),
    }
    if genre_profile is not None:
        _genre_cits_r52: list[dict[str, Any]] = []
        if vocab_obj is not None:
            for _cid in (genre_profile.get("unite_concepts") or ()):
                try:
                    _genre_cits_r52.append(vocab_obj.citation_for(
                        str(genre_profile.get("unite_prouvee")), str(_cid)))
                except Exception:
                    pass
        add_decision("genre_r52_route",
                     f"genre {genre_r52_name} reconnu (profil "
                     f"{genre_profile.get('concept_id')} "
                     f"{genre_profile.get('concept_statut')}) : patterns de profil "
                     f"routes par section (percussion "
                     f"{_genre_percussion_by_section}, swing_written="
                     f"{swing_written_name}) cites par position dans les sections",
                     [param_source("genre_r52")]
                     + [_vocabulary_source(_c) for _c in _genre_cits_r52],
                     "declared", genre_r52=dict(_r52_block),
                     vocabulary_citations=_genre_cits_r52)
        limits.append("routage r52 (genre_r52) : reconnaissance validee d'abord "
                      f"({genre_profile.get('concept_id')}) ; patrons obligatoires "
                      "du profil routes par section, citations par position ; "
                      "tout genre sans profil valide refuse nomme "
                      "« style non identifiable ».")
    limits.append("instanciation hv par niveau (r48 hv-niveaux) : chaque section publie "
                  "instanciation_hv sur les 9 niveaux (evenement, sonorite, accord_fonction, "
                  "ligne, motif, phrase_cadence, section_forme, oeuvre, texture) ; seules les "
                  "unites pilotantes portent des citations concept+preuve, les unites de contexte "
                  "(_vocabulary_units_for_section) ne sont jamais comptees instanciees ; "
                  "toute zone non gouvernee est nommee generic_unproven/declare_only/refuse_nom "
                  "par niveau ; imitation/sequence/motif ne sont revendiques que s'ils sont "
                  "reellement instances par un operateur existant relu, sinon nommes non instancies.")
    # --- r53 : basse gouvernante composée en premier ------------------------ #
    _bass_block: dict[str, Any] = {
        "actif": bool(_bass_governing_raw),
        "concepts": list(BASS_GOVERNING_CONCEPTS),
        "sources": [dict(s) for s in BASS_GOVERNING_SOURCES],
        "registre_defaut": list(BASS_GOVERNING_REGISTRE_DEFAUT),
        "roles_par_section": {},
        "mesures": [],
        "politique": ("ligne de basse complète publiée par mesure au plan avant toute "
                      "autre partie ; la génération conforme la partie basse à ces "
                      "hauteurs exactes et les autres parties gardent leurs rôles "
                      "déclarés — jamais l'inverse ; mesure sans basse = silence "
                      "écrit nommé, relu par absence d'événements"),
        "limites": ["une mesure = un créneau (bars_per_chord=1 exigé) ; meter_at_slot "
                    "refusé avec la basse gouvernante ; la pédale publiée peut porter "
                    "une hauteur étrangère à l'accord courant, assumée et nommée"],
    }
    if _bass_governing_raw:
        _bass_measures = compute_bass_governing_line(
            sections, stack=stack, harmony_key=harmony_key, intent=intent,
            roles_by_section=_bass_governing_raw)
        _bass_idio_errors = bass_idiomatism_errors(_bass_measures)
        if _bass_idio_errors:
            conflicts.append({"kind": "bass_governing_not_idiomatic",
                              "detail": "; ".join(_bass_idio_errors[:4]),
                              "sources": [param_source("bass_governing_by_section")]})
        _bass_block["roles_par_section"] = {
            str(_s.get("section_id")): str((_bass_governing_raw.get(str(_s.get("section_id"))) or {}).get("role"))
            for _s in sections}
        _bass_block["mesures"] = _bass_measures
        _bass_block["partie_basse"] = next(
            (str(i).strip().lower() for i in (intent.instrumentation or ())
             if str(i).strip().lower() in BASS_PARTS), None)
        _bass_by_slot = {str(_m["slot_id"]): _m for _m in _bass_measures}
        for _s in sections:
            _s["bass_gouvernante"] = {
                "roles_par_section": dict(_bass_block["roles_par_section"]),
                "mesures": [_bass_by_slot[str(_lbl_slot)] for _lbl_slot in
                            [f"{_s.get('section_id')}-{_i + 1}"
                             for _i in range(len(_s.get("chord_labels") or []))]],
            }
        add_decision("basse_gouvernante_r53",
                     f"basse gouvernante composée en premier : ligne complète de "
                     f"{len(_bass_measures)} mesure(s) publiée par mesure "
                     f"(rôles {_bass_block['roles_par_section']}, motifs nommés, "
                     f"registre écrit, transitions approche/anticipation/pédale "
                     f"nommées) ; sources citées par fragment exact avant "
                     f"instanciation {list(BASS_GOVERNING_CONCEPTS)}",
                     [param_source("bass_governing_by_section")],
                     "declared", bass_gouvernante=dict(_bass_block))
        limits.append("basse gouvernante r53 : ligne publiée intégralement au plan "
                      "(hauteurs par mesure, rôle par section, silence écrit nommé) "
                      "et reprise au run-report ; chaque changement suivant est "
                      "annoncé (approche/anticipation) ou conformé (racine/pédale) "
                      "par la ligne, relue mesure par mesure.")
    # --- r53 : voix lead chantable + deux guitares à rôles alternés --------- #
    _lead_block: dict[str, Any] = {
        "actif": bool(_lead_roles_raw),
        "concepts": list(LEAD_ROLES_CONCEPTS),
        "sources": [dict(s) for s in LEAD_ROLES_SOURCES],
        "registre_voix_defaut": list(LEAD_VOICE_REGISTRE_DEFAUT),
        "roles_par_section": {},
        "voix": {"mesures": []},
        "guitare_rythmique": {"mesures": []},
        "guitare_lead": {"mesures": []},
        "recouvrement_guitares": {"mesures_total": 0, "mesures_identiques": 0, "ratio": 0.0},
        "solo_ecrit": None,
        "politique": ("trois lignes distinctes composées avant génération et "
                      "publiées par mesure : voix chantable (tessiture écrite, "
                      "respirations, texte aligné), guitare rythmique "
                      "(accords/power chords/étouffements nommés), guitare "
                      "lead/texture (motif transformé, entrées/sorties par "
                      "section) ; porteur nommé par section, tacet relu par "
                      "absence ; la génération réalise ces hauteurs exactes"),
        "limites": ["la voix est une ligne chantable guide au programme GM de la "
                    "partie déclarée : la synthèse vocale chantée réelle n'est "
                    "pas livrée (limite nommée)"],
    }
    if _lead_roles_raw:
        if int(params.get("bars_per_chord") or 1) != 1:
            conflicts.append({"kind": "lead_roles_requires_one_bar_slot",
                              "detail": "lead_roles_by_section : bars_per_chord="
                              f"{params.get('bars_per_chord')} != 1 — les lignes "
                              "publiées sont par mesure (un créneau = une mesure) ; "
                              "refus nommé",
                              "sources": [param_source("lead_roles_by_section")]})
        _lead_block = compute_lead_role_lines(
            sections, stack=stack, harmony_key=harmony_key, intent=intent,
            roles_by_section=_lead_roles_raw)
        _lead_errors = lead_role_line_errors(_lead_block)
        if _lead_errors:
            conflicts.append({"kind": "lead_roles_not_conforme",
                              "detail": "; ".join(_lead_errors[:4]),
                              "sources": [param_source("lead_roles_by_section")]})
        _lead_by_slot = {
            "voix": {str(m["slot_id"]): m for m in _lead_block["voix"]["mesures"]},
            "guitare_rythmique": {str(m["slot_id"]): m for m in _lead_block["guitare_rythmique"]["mesures"]},
            "guitare_lead": {str(m["slot_id"]): m for m in _lead_block["guitare_lead"]["mesures"]},
        }
        for _s in sections:
            _slots_s = [f"{_s.get('section_id')}-{_i + 1}"
                        for _i in range(len(_s.get("chord_labels") or []))]
            _s["voix_guitares_roles"] = {
                "roles_par_section": dict(_lead_block["roles_par_section"]),
                "voix": {"mesures": [_lead_by_slot["voix"][x] for x in _slots_s]},
                "guitare_rythmique": {"mesures": [_lead_by_slot["guitare_rythmique"][x] for x in _slots_s]},
                "guitare_lead": {"mesures": [_lead_by_slot["guitare_lead"][x] for x in _slots_s]},
            }
        add_decision("voix_guitares_roles_r53",
                     f"voix lead chantable + deux guitares distinctes : trois lignes "
                     f"publiées par mesure (porteurs "
                     f"{_lead_block['roles_par_section']}, tessiture voix écrite, "
                     f"respirations et texte alignés, attaques rythmique nommées, "
                     f"transformations lead citées, recouvrement guitares "
                     f"{_lead_block['recouvrement_guitares']}, solo écrit "
                     f"{_lead_block.get('solo_ecrit')}) ; sources citées par "
                     f"fragment exact avant instanciation {list(LEAD_ROLES_CONCEPTS)}",
                     [param_source("lead_roles_by_section")],
                     "declared", voix_guitares_roles=dict(_lead_block))
        limits.append("voix/guitares r53 : voix guide GM chantable composée (jamais "
                      "une soprano SATB renommée : tessiture, respirations et "
                      "contour publiés) ; synthèse vocale chantée réelle = limite "
                      "nommée au bloc, jamais présentée comme livrée.")
    # --- r53 : structure contemporaine alternative nommée ------------------- #
    _alt_raw = accepted.get("structure_alternative") or {}
    _alt_block: dict[str, Any] = {
        "actif": bool(_alt_raw),
        "concepts": [str(_s["concept_id"]) for _s in ALTERNATIVE_SOURCES],
        "sources": [dict(_s) for _s in ALTERNATIVE_SOURCES],
        "sections": [],
        "ruptures": [],
        "densites_publiees": {},
        "politique": ("forme contemporaine alternative nommée au plan "
                      "(intro/couplet/refrain/bridge/solo/outro) sur les "
                      "sections de l'Intent ; métrique par section publiée "
                      "(meter_by_section) et relue aux signatures MIDI ; "
                      "ruptures nommées aux frontières (métrique/fill/crash/"
                      "entrée/sortie/silence écrit) relues aux positions MIDI ; "
                      "densités par section publiées par la génération et "
                      "recalculées depuis les octets, jamais recopiées du plan"),
        "limites": ["forme déclarée au plan, jamais une forme détectée promue ; "
                    "le gabarit classique (song) reste disponible hors de cette pièce"],
    }
    if _alt_raw:
        _alt_sections: list[dict[str, Any]] = []
        _alt_ruptures: list[dict[str, Any]] = []
        for _idx, _s in enumerate(sections):
            _sid = str(_s.get("section_id"))
            _entry = _alt_raw.get(_sid) or {}
            _meter_s = (_s.get("meter") or {}) if isinstance(_s.get("meter"), Mapping) else {}
            _row = {
                "section_id": _sid,
                "key": _s.get("key"),
                "nom": _entry.get("nom"),
                "role": _s.get("role"),
                "closing": _s.get("closing"),
                "bars": int(_s.get("bars") or 0),
                "meter": {"numerator": int(_meter_s.get("numerator") or params["meter_numerator"]),
                          "denominator": int(_meter_s.get("denominator") or params["meter_denominator"]),
                          "source": (_meter_s.get("source") or "plan_default")},
                "densite_declaree": _entry.get("densite"),
                "rupture": _entry.get("rupture"),
                "chord_labels": list(_s.get("chord_labels") or []),
            }
            _alt_sections.append(_row)
            _s["structure_alternative"] = dict(_row)
            if _idx > 0:
                _prev_meter = (sections[_idx - 1].get("meter") or {})
                _cur_meter = _meter_s
                _meter_changed = (
                    (int(_prev_meter.get("numerator") or 0), int(_prev_meter.get("denominator") or 0))
                    != (int(_cur_meter.get("numerator") or 0), int(_cur_meter.get("denominator") or 0)))
                _declared_rupture = _entry.get("rupture")
                _alt_ruptures.append({
                    "section_id": _sid,
                    "from_section_id": str(sections[_idx - 1].get("section_id")),
                    "nom_from": _alt_raw.get(str(sections[_idx - 1].get("section_id")), {}).get("nom"),
                    "nom_to": _entry.get("nom"),
                    "rupture_declaree": _declared_rupture,
                    "rupture_metrique": "metrique" if _meter_changed else None,
                    "meter_from": {"numerator": int(_prev_meter.get("numerator") or 0),
                                   "denominator": int(_prev_meter.get("denominator") or 0)},
                    "meter_to": {"numerator": int(_cur_meter.get("numerator") or 0),
                                 "denominator": int(_cur_meter.get("denominator") or 0)},
                    "meter_changed": bool(_meter_changed),
                    "position_in_section": 0,
                })
        _alt_block["sections"] = _alt_sections
        _alt_block["ruptures"] = _alt_ruptures
        _alt_errors = alternative_structure_errors(_alt_block, sections)
        if _alt_errors:
            conflicts.append({"kind": "alternative_structure_not_conforme",
                              "detail": "; ".join(_alt_errors[:4]),
                              "sources": [param_source("structure_alternative")]})
        add_decision("structure_alternative_r53",
                     f"structure contemporaine alternative nommée : sections "
                     f"{[(_r.get('section_id'), _r.get('nom')) for _r in _alt_sections]} "
                     f"(métriques {[(_r.get('meter') or {}).get('numerator') for _r in _alt_sections]}"
                     f"/{[_r.get('meter', {}).get('denominator') for _r in _alt_sections]}, "
                     f"densités déclarées {[(_r.get('section_id'), _r.get('densite_declaree')) for _r in _alt_sections]}, "
                     f"ruptures aux frontières {[(_r.get('section_id'), _r.get('rupture_declaree') or _r.get('rupture_metrique')) for _r in _alt_ruptures]}) ; "
                     f"sources citées par fragment exact avant instanciation "
                     f"{_alt_block['concepts']} ; densités relues au MIDI publiées "
                     "par la génération",
                     [param_source("structure_alternative"), _intent_source("form")],
                     "declared", structure_alternative=dict(_alt_block))
        limits.append("structure alternative r53 : forme intro/couplet/refrain/"
                      "bridge/solo/outro nommée au plan (paramètre additif "
                      "structure_alternative, jamais de notes) ; changements de "
                      "métrique et ruptures relus aux signatures/positions MIDI ; "
                      "densités par section publiées par mesure depuis les octets.")
    conflicts = list({json.dumps(c, sort_keys=True, ensure_ascii=False): c for c in conflicts}.values())
    status = "conflicted" if conflicts else "proposed"
    plan = CompositionPlan(
        status=status, intent_dict=intent.to_dict(), intent_sha256=intent.canonical_sha256(),
        key_block=key_block, sources=sources_block, sections=tuple(sections),
        harmonic_trajectory={"evaluation_stack": stack, "roles": roles,
                             "evaluator": whole_evaluation.get("evaluator"),
                             "whole_progression_evaluation": whole_evaluation,
                             "flat_chord_labels": flat_labels,
                             "dominant_chain": chain_detail or None,
                             "vocabulary": {**vocab_block, "fill_policy": "generic_unproven_libelle_par_section"},
                             "generic_unproven_slots_total": _flat_generic_count,
                             "genre_r52": dict(_r52_block),
                             "bass_gouvernante": dict(_bass_block),
                             "voix_guitares_roles": dict(_lead_block),
                             "structure_alternative_r53": dict(_alt_block),
                             "instanciation_hv_piece": _hv_piece},
        motifs=tuple(motifs), rhythm=rhythm, texture=texture,
        constraints_block=constraints_block, preferences=tuple(preferences),
        decisions=tuple(decisions), conflicts=tuple(conflicts),
        parameters=parameters_block, alerts=tuple(alerts), limits=tuple(limits),
    )
    problems = verify_traceability(plan)
    if problems:  # construction interne défectueuse : conflit, jamais un plan présenté propre
        plan = CompositionPlan(**{**plan.__dict__, "status": "conflicted",
                                  "conflicts": plan.conflicts + ({"kind": "traceability_defect", "detail": "; ".join(problems)},)})
    return plan


def _evaluate_section(labels: list[str], harmony_key: Any, stack: str, intent: Any) -> dict[str, Any]:
    """Relit une suite d'étiquettes par l'évaluateur commun du domaine choisi."""
    if stack == "harmony.major_minor":
        from anamu.harmony.chords import parse_roman, realize
        from anamu.harmony.progression import analyze
        try:
            romans = [parse_roman(label, harmony_key) for label in labels]
            realization = []
            for label, roman in zip(labels, romans):
                chord = realize(roman, harmony_key)
                realization.append({"label": label, "root_pc": chord.root_pc if hasattr(chord, "root_pc") else None,
                                    "pcs": list(chord.pcs), "bass_pc": chord.bass_pc})
            analysis = analyze(harmony_key, romans).to_dict()
        except Exception as exc:
            return {"evaluator": "anamu.harmony.progression.analyze", "error": f"{type(exc).__name__}: {exc}",
                    "chord_labels": labels, "cadence_at_final": None, "realization": []}
        cadence_at_final = None
        for cadence in analysis.get("cadences") or []:
            if cadence.get("at") == len(labels) - 1:
                cadence_at_final = cadence.get("kind")
        return {"evaluator": "anamu.harmony.progression.analyze (+ harmony.chords.realize)",
                "chord_labels": labels, "cadences": analysis.get("cadences") or [],
                "motions": analysis.get("motions") or [], "sequence": analysis.get("sequence"),
                "cadence_at_final": cadence_at_final, "realization": realization, "key": analysis.get("key")}
    # mode modal : degrés/qualités et lectures tonal.*, cadence par domains.*
    from anamu.domains.harmony.cadences import classify_cadence
    from anamu.domains.harmony.chords import ChordQuality, TonalChord
    from anamu.domains.harmony.tonal import Degree, Key as DomainKey, Mode as DomainMode
    from anamu.harmony.pitch import parse_tonic
    from anamu.tonal.degrees import mode_by_name
    from anamu.tonal.function import realize_roman
    from anamu.tonal.journey import read_chord_all
    tonic = str(intent.tonality.get("tonic") or "C")
    mode = str(intent.tonality.get("mode") or "major")
    pc = parse_tonic(tonic)
    quality_map = {"maj": ChordQuality.MAJOR, "min": ChordQuality.MINOR, "dim": ChordQuality.DIMINISHED,
                   "aug": ChordQuality.AUGMENTED, "dom7": ChordQuality.DOMINANT_SEVENTH}
    try:
        readings = []
        tonal_chords = []
        for label in labels:
            chord = realize_roman(label, tonic, mode)
            options = read_chord_all(chord, pc, mode)
            first = options[0] if options else None
            readings.append({"label": label, "symbol": chord.symbol, "root_pc": chord.root_pc,
                             "degree": first.degree if first else None,
                             "quality": first.quality if first else None,
                             "function": first.function.value if first and hasattr(first.function, "value") else str(first.function) if first else None,
                             "status": first.status if first else "no_reading"})
            tonal_chords.append((label, first))
        cadence_kind = None
        cadence_detail = None
        if len(tonal_chords) >= 2 and tonal_chords[-1][1] is not None and tonal_chords[-2][1] is not None:
            def to_domain(reading: Any) -> TonalChord:
                return TonalChord(Degree(int(reading.degree), int(reading.alteration or 0)),
                                  quality_map.get(str(reading.quality), ChordQuality.MAJOR))
            domain_mode = DomainMode.MINOR if mode_by_name(mode).minor_leaning else DomainMode.MAJOR
            verdict = classify_cadence(to_domain(tonal_chords[-2][1]), to_domain(tonal_chords[-1][1]),
                                       DomainKey(pc, domain_mode))
            cadence_detail = verdict.to_dict() if hasattr(verdict, "to_dict") else {"kind": str(getattr(verdict, "kind", None))}
            cadence_kind = cadence_detail.get("kind")
        return {"evaluator": "anamu.tonal.function.realize_roman + tonal.journey.read_chord_all + domains.harmony.cadences.classify_cadence",
                "chord_labels": labels, "readings": readings, "cadence_detail": cadence_detail,
                "cadence_at_final": cadence_kind,
                "realization": [{"label": r["label"], "symbol": r["symbol"], "root_pc": r["root_pc"],
                                 "degree": r["degree"], "quality": r["quality"]} for r in readings]}
    except Exception as exc:
        return {"evaluator": "anamu.tonal.journey.read_chord_all", "error": f"{type(exc).__name__}: {exc}",
                "chord_labels": labels, "cadence_at_final": None, "realization": []}


def evaluate_plan_harmonization(plan: CompositionPlan, document: Any,
                                locked_event_ids: Sequence[str], *, limit: int = 4) -> dict[str, Any]:
    """Soumet les étiquettes du plan à l'opérateur documentaire d'harmonisation.

    Réemploi direct de ``harmonization_document_proposals`` : aucun document
    n'est muté, les événements verrouillés restent à l'identique, et un
    échec musical est rapporté (``infeasible``/``exhausted``), jamais masqué.
    En mode modal, l'opérateur harmony (majeur/mineur) ne s'applique pas :
    refus nommé, pas de conversion silencieuse.
    """
    if plan.key_block.get("evaluation_stack") != "harmony.major_minor":
        return {"status": "not_applicable_modal", "proposals": 0,
                "detail": "harmonization_document_proposals exige une clé harmony majeure/mineure ; "
                          "le plan modal est relue par tonal.journey uniquement.",
                "conflicts": list(plan.conflicts)}
    from anamu.application.harmonization import harmonization_document_proposals
    labels = list(plan.harmonic_trajectory.get("flat_chord_labels") or [])
    ids = list(locked_event_ids)
    if len(labels) < len(ids):
        return {"status": "insufficient_plan_chords", "proposals": 0, "plan_chords": len(labels),
                "locked_events": len(ids),
                "detail": "moins d'étiquettes planifiées que d'événements verrouillés : aucun alignement inventé"}
    key_text = f"{plan.key_block.get('tonic')}{'m' if plan.key_block.get('mode') == 'minor' else ''}"
    outcome = harmonization_document_proposals(document, ids, labels[:len(ids)], key=key_text, limit=limit)
    slim_proposals = []
    for proposal in outcome.proposals[:2]:
        slim_proposals.append({"ok": proposal.ok, "produced_event_ids": list(proposal.produced_event_ids)[:12],
                               "conflicts": [c for c in proposal.conflicts if c.get("kind") != "voice_leading_warning"][:5],
                               "warnings": [c for c in proposal.conflicts if c.get("kind") == "voice_leading_warning"][:5]})
    return {"status": outcome.status, "feasible": outcome.feasible, "key": outcome.key.to_dict(),
            "chords": [r.label() for r in outcome.romans], "locked_event_ids": list(ids),
            "proposal_count": len(outcome.proposals), "proposals": slim_proposals,
            "conflicts": [c.to_dict() for c in outcome.conflicts],
            "evaluation_operator": "anamu.application.harmonization.harmonization_document_proposals",
            "limits": list(outcome.limits)}


VOCABULARY_SCHEMA_VERSION = "anamu.composition-vocabulary/2"


def select_vocabulary_units(unit_ids: Sequence[str], vocabulary: Mapping[str, Any]) -> list[dict[str, Any]]:
    """Sélection prouvée du vocabulaire r47 : refuse nomination explicite.

    Seules les ``units_prouvees`` du registre ``composition_vocabulary.json``
    sont sélectionnables ; une unité hypothèse, inconnue ou sans preuve lève
    ``PlanRejected``. Délègue à ``anamu.composition_vocabulary`` (aucune
    théorie dupliquée) ; signature conservée pour compatibilité r47 amont.
    """
    from anamu.composition_vocabulary import CompositionVocabulary, VocabularyRejected
    if not isinstance(vocabulary, Mapping):
        raise PlanRejected(f"vocabulaire r47 invalide : mapping attendu, reçu {type(vocabulary).__name__}")
    try:
        vocab = CompositionVocabulary.from_dict(vocabulary)
        return [dict(u) for u in vocab.select_units(list(unit_ids))]
    except VocabularyRejected as exc:
        raise PlanRejected(str(exc)) from exc


def main(argv: Optional[Sequence[str]] = None) -> int:
    import argparse
    from pathlib import Path
    parser = argparse.ArgumentParser(prog="anamu-composition-plan",
                                     description="Plan compositionnel typé (Intent + traits retenus).")
    parser.add_argument("--intent", type=Path, required=True)
    parser.add_argument("--search", type=Path, help="JSON de sortie trait_index.search")
    parser.add_argument("--parameters", type=Path, help="JSON de paramètres de plan candidats")
    parser.add_argument("--out", type=Path)
    args = parser.parse_args(argv)
    intent_data = json.loads(args.intent.read_text(encoding="utf-8"))
    search_result = json.loads(args.search.read_text(encoding="utf-8")) if args.search else None
    parameters = json.loads(args.parameters.read_text(encoding="utf-8")) if args.parameters else None
    plan = build_composition_plan(intent_data, search_result, parameters)
    text = json.dumps(plan.to_dict(), ensure_ascii=False, indent=2)
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(text, encoding="utf-8")
    print(text)
    return 0 if plan.executable else 2


if __name__ == "__main__":
    raise SystemExit(main())
