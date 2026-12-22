# Sélection des 24 traits L1 — verticale chantier 102 phase A (figée avant encodage)

Date de gel : 2026-12-22. Base : `origin/main` 35027667 (schéma v0 vague 1).
Sources de décision : `new_chantiers.md` §3.3–3.4 (proportion par famille,
proposition de départ à figer) ; `analysis/knowledge/language/schema.json` +
`README.md` (vocabulaire fermé d'opérateurs, douze opérateurs v0) ;
`analysis/knowledge/concepts.json` (238 concepts : id, detectors, sources
path+heading, limits, prerequisites, requires) ; clés du dict `DETECTORS`
(`analysis/anamu_analysis/detectors.py`, lecture seule des clés, 41 entrées) ;
`corpus/pop/lot100/projections-v2.json` (96 projections, distributions réelles
utilisées pour les seuils `relatif_lot`) ; `corpus/pop/lexique/schema.json` +
`inventaire.json` (44 couples fermés : 42 traduits, 2 replis) pour `rendu_fr` ;
rubriques du prompt de référence des analyses LLM
(`corpus/pop/llm-analysis/*.md`, 10 sections : 1 Identification, 2 Structure,
3 Mélodie principale, 4 Harmonie par section, 5 Rythme et groove,
6 Orchestration du rendu MIDI, 7 Dynamique/texture/climax, 8 Paroles,
9 Synthèse critique, 10 Niveau de certitude).

Proportion §3.4 imposée par le lot : meta/identification 3,
rythme/métrique 4, hauteur/harmonie 5, mélodie/motif 4, forme/répétition 3,
texture/voix-declarée 5 = **24**.

Critères appliqués, dans cet ordre, à chaque candidat du registre :

1. **Détecteur existant** : le concept porte ≥1 détecteur dans `concepts.json`
   ET ce détecteur figure parmi les 41 clés réelles de `DETECTORS`
   (vérifié par script, §Validation). Exceptions assumées et nommées :
   `orchestration.register` (aucun détecteur au registre : écarté, voir
   ci-dessous) et `vocal.text_alignment` (aucun détecteur : trait de présence
   de paroles alignées, opérateur `presence` sur `notation.key_events`/
   `event_inventory`, voir écart §Paroles).
2. **Observable au MIDI symbolique** : `requires` contient `midi` (les concepts
   `score`-only et `audio`-only sont écartés, §Écartés) ; la portée cite toujours
   le statut d'identification (`piste_declaree`, `canal_9`,
   `programme_gm_declare`, `paroles_alignees_presentes`, `non_identifie`),
   jamais une « voix » supposée.
3. **Utile dans les rubriques du prompt de référence** : chaque trait alimente
   au moins une des 10 sections ci-dessus ; la correspondance est écrite par
   trait dans le tableau de sa famille.

## Seuils : règle appliquée (r561)

- **Absolu seulement si sourcé** : valeur reprise d'une convention du registre
  (`concepts.json` : `style.backbeat_rock` « présence backbeat ≥0,5 et frappe
  GM38 médiane ≥2 », `style.swing_nominal_inegal` « ratio de paires ancrées
  ≥1,5 »), d'un paramètre interne déjà publié d'un concept/détecteur (ex.
  `motif.exact_recurrence` « au moins trois groupes d'attaques », battements
  `rhythm.measure_period_recurrence` « au moins trois occurrences »), ou de la
  définition même du phénomène (ex. deux dates distinctes pour un changement).
  La justification cite la source dans le trait lui-même.
- **Relatif au lot sinon**, avec `distribution_lot` calculée réellement depuis
  les 96 projections de `corpus/pop/lot100/projections-v2.json` : champ,
  effectif n, min/Q1/médiane/Q3/max (quartiles par interpolation linéaire),
  formule de calcul nommée. Aucun seuil relatif n'est inventé : la valeur
  publiée est un quartile/médiane lu dans la distribution calculée, et le
  trait dit que conclure « présent » signifie « au-dessus de ce repère du lot »,
  pas une propriété musicale absolue. Le lot de référence est celui des
  projections v2 committées (`corpus/pop/lot100/projections-v2.json`, n=96) ;
  tout autre lot futur devra republier sa distribution avec sa version.
- **`aucune_conclusion` sinon**, avec justification : le trait publie alors la
  valeur mesurée sans seuil de décision (statuts `present`/`absent` restent
  utilisables seulement quand l'existence même est la question, ex. présence
  d'événements de paroles ; sinon le résultat est descriptif).

Distributions réellement calculées le 2026-12-22 (script temporaire purgé,
voir §Validation ; quartiles par interpolation linéaire entre rangs) :

| Champ projections-v2 | n | min | Q1 | médiane | Q3 | max |
|---|---|---|---|---|---|---|
| `tempo.mediane_bpm` | 96 | 60 | 91,75 | 115 | 128 | 168 |
| `tempo.nombre_changements` | 96 | 0 | 0 | 0 | 1 | 20 |
| `tempo.etendue_bpm` (max−min) | 96 | 0 | 0 | 0 | 20,25 | 90 |
| `signatures_metriques.nombre_changements` | 96 | 0 | 0 | 0 | 0 | 4 |
| `signatures_metriques` signatures distinctes (effectif) | 96 | 0 | 1 | 1 | 1 | 2 |
| `duree_ticks` | 96 | 19968 | 36664 | 49277,5 | 80657,2 | 935232 |
| `duree_secondes` (base déclarée) | 96 | 31,7542 | 46,6737 | 51,0121 | 182,018 | 288 |
| `duree_noires` | 96 | 43,9917 | 73,3036 | 100,738 | 323,837 | 608,125 |
| attaques totales / `duree_noires` (densité globale) | 96 | 1,03 | 7,09 | 10,35 | 14,09 | 34,11 |
| canaux dans `densites_par_canal` (effectif) | 96 | 3 | 7,75 | 10 | 12 | 16 |
| `batterie_canal_9.total_attaques` | 96 | 0 | 137 | 268,5 | 451 | 2690 |
| `batterie_canal_9.nombre_touches_distinctes` | 96 | 0 | 5 | 7 | 9 | 16 |
| ratio touches {35,36}/attaques canal 9 | 96 | 0 | 0,101 | 0,201 | 0,279 | 0,968 |
| `patron_basse.par_signature.nombre_mesures_completees` (somme, listes seules) | 75 | 10 | 20 | 25 | 93 | 152 |
| écart max−min des vélocités, plus grand canal hors canal 9 | 96 | 0 | 37 | 53 | 73 | 112 |
| écart (max−min) des hauteurs, plus grand canal hors canal 9 | 96 | 10 | 25,5 | 31 | 40 | 78 |
| densité max par canal hors canal 9 (attaques/noire) | 96 | 0,32 | 1,54 | 2,28 | 3,78 | 8,82 |
| `repetitions_mesurees.total` | 96 | 0 | 9 | 46 | 100,25 | 441 |
| count `source_partition_recurrence` par chanson | 96 | 0 | 0 | 14,5 | 80,25 | 349 |
| count `source_partition_maximal_recurrence` par chanson | 96 | 0 | 0 | 4 | 8 | 13 |
| count `measure_period_recurrence` par chanson | 96 | 0 | 0 | 4 | 9,25 | 88 |
| count `rational_subdivision_context` par chanson | 96 | 0 | 91 | 135 | 236,75 | 1025 |
| count `metric_displacement_context` par chanson | 96 | 0 | 90 | 130,5 | 230 | 881 |
| paires de canaux de même étendue (min,max) hors canal 9 (proxy, pas doublage) | 96 | 0 | 0 | 1 | 2 | 11 |

* Les queues hautes de `duree_ticks`/`duree_secondes`/`duree_noires`
  (max 935232 ticks, 288 s, 608,125 noires) sont publiées telles quelles ;
  aucun seuil n'est fondé sur le max. Présences ponctuelles calculées : changements de tempo
  >0 dans 35/96 chansons ; changements de signature >0 dans 3/96 ; signatures
  distinctes >1 dans 3/96 ; touche 35 présente au canal 9 dans 46/96, touche
  36 dans 58/96, touche 38 dans 42/96, touche 40 dans 39/96, touche 42 dans
  77/96. `ticks_per_quarter` : 480 dans 69/96 (autres : 96, 120, 192, 240,
  256, 384, 960, 1920) — conséquence : tout trait en ticks publie toujours
  aussi les secondes via la carte de tempo écrite, jamais une conversion
  ticks↔secondes supposée.

## Meta / identification (3) — rubriques 1 (Identification), 10 (certitude)

| # | trait_id | concept_refs | opérateur | détecteurs_source | seuil | justification / rubrique |
|---|---|---|---|---|---|---|
| 1 | `meta.tempo_ecrit_mediane` | `rhythm.notated_grid` | `mediane` | `notated_timing` | `aucune_conclusion` | Le tempo écrit est une primitive L0 publiée (médiane bpm déclaré) ; aucun seuil musical absolu n'existe au registre pour « tempo présent » : la question (§1) est la valeur + l'unité + la source, pas un verdict. Rubrique 1. |
| 2 | `meta.signatures_metriques_ecrites` | `rhythm.notated_grid` | `compte` | `notated_timing` | `aucune_conclusion` | Effectif des signatures distinctes écrites et de leurs changements ; le lot donne 3/96 chansons avec >1 signature, mais « plus d'une signature » n'est pas un seuil : c'est un compte publié. Rubrique 1. |
| 3 | `meta.duree_densite_globale` | `notation.key_events` | `ratio` | `event_inventory` | `relatif_lot` (médiane Q2 = 10,35 attaques/noire, n=96) | Durée (ticks+secondes, carte de tempo écrite) et densité globale attaques/noire : le prompt demande durée et densité (§1, §7) ; le repère est la médiane du lot, nommée comme telle. |

Écart proposition §3.4 : « durée et densité globale » n'est pas un concept du
registre tel quel ; mappé sur `notation.key_events` (détecteur
`event_inventory`, kind `midi_inventory` du lexique) qui compte les événements
et leurs temps. `rhythm.notated_grid` couvre déjà tempo+signatures
(une primitive L0 `tempo_ecrit` existe en exemple vague 1, validée).

## Rythme / métrique (4) — rubriques 5 (Rythme et groove), 2 (Structure)

| # | trait_id | concept_refs | opérateur | détecteurs_source | seuil | justification / rubrique |
|---|---|---|---|---|---|---|
| 4 | `rythme.backbeat_caisse_claire` | `percussion.attack_layout`, `rhythm.subdivision_alternatives`, `rhythm.interlayer_timing`, `style.backbeat_rock` | `ratio` | `rhythmic_context` | `absolu` 0,5 | Reprise de l'exemple vague 1 (même trait_id) durci par la convention du registre `style.backbeat_rock` : « présence backbeat ≥0,5 » (+ frappe GM38 médiane ≥2 publiée en preuve). Le 0,8 de l'exemple vague 1 visait « systématique » ; le seuil retenu ici est celui **sourcé au registre** (0,5), et la systématicité se lit dans le ratio publié, pas dans un seuil inventé. Rubrique 5. |
| 5 | `rythme.subdivisions_par_section` | `rhythm.subdivision_alternatives` | `distribution_slots` | `rhythmic_context` | `relatif_lot` (médiane des counts `rational_subdivision_context` = 135/chanson, n=96) | Subdivisions présentes par section mesurée (slots de phase) ; repère = médiane du lot. Rubrique 5. |
| 6 | `rythme.attaques_hors_temps_forts` | `rhythm.metric_hierarchy` | `ratio` | `rhythmic_context` | `relatif_lot` (médiane des counts `metric_displacement_context` = 130,5/chanson, n=96) | Syncopes **mesurées** comme attaques hors temps forts d'une hiérarchie explicitement proposée — le concept (`rhythm.metric_hierarchy`) refuse « toute affirmation de syncope sans contexte » : le trait publie le ratio et la hiérarchie choisie, jamais le mot « syncope » comme preuve. Rubrique 5. |
| 7 | `rythme.silences_par_couche_declaree` | `rhythm.reference_projection` | `presence` | `rhythmic_context` | `aucune_conclusion` | Silences écrits par couche déclarée = lacunes de dates d'attaque d'une couche entre deux passages où elle était active (`reference_layer_gap`) ; l'existence d'une lacune bornée est la conclusion, aucun taux n'est tranché. Le lexique traduit ce couple (`reference_layer_gap`). Rubrique 5/2. |

Écarts §3.4 : « silences écrits par partie déclarée » n'existe pas tel quel ;
mappé sur `rhythm.reference_projection` (le seul concept du registre qui
publie une couche absente entre passages identiques avec événements projetés
nommés non observés). « Syncopes » mappé sur `rhythm.metric_hierarchy` avec la
limite du concept reprise mot pour mot dans le trait.

## Hauteur / harmonie (5) — rubriques 4 (Harmonie), 1 (tonalité), 3 (tessiture)

| # | trait_id | concept_refs | opérateur | détecteurs_source | seuil | justification / rubrique |
|---|---|---|---|---|---|---|
| 8 | `hauteur.sonorite_classes_fenetre` | `harmony.sonority`, `pitch.collection_class` | `presence` | `sonority_candidates`, `pitch_collection_context` | `aucune_conclusion` | Classes de hauteur simultanément actives par fenêtre (sonorité candidate, sans fonction) ; l'existence d'un ensemble non vide borné est publiée, aucune lecture tonale n'est tranchée. Rubriques 4/1. |
| 9 | `hauteur.basse_declaree_persistante` | `harmony.persistent_bass_support`, `harmony.lowest_pitch` | `ratio` | `contrapuntal_context`, `sonority_candidates` | `absolu` 2 collections | « Basse déclarée » = hauteur la plus grave unique ou portée par une seule partition source, persistante à travers ≥2 collections distinctes des autres notes (condition interne des limits du concept) ; le trait publie la durée de persistance et refuse le mot pédale fonctionnelle. Rubrique 4. |
| 10 | `hauteur.grille_accords_repetee` | `harmony.sonority`, `pitch.vertical_collection` | `repetition_spans` | `pitch_paired_context`, `sonority_candidates` | `aucune_conclusion` | Répétition d'une suite de sonorités par mesure (accords par mesure **sans fonction affirmée**) ; la répétition de spans est le fait, la grille fonctionnelle est hors périmètre du trait. Rubrique 4. |
| 11 | `hauteur.notes_etrangeres_preparees_resolues` | `voices.suspension`, `voices.ornament` | `presence` | `contrapuntal_context` | `aucune_conclusion` | Notes étrangères préparées-résolues : mappé sur `voices.suspension` (retard : préparation, tenue, dissonance, résolution) + `voices.ornament` (appoggiature/passage/broderie candidats). Le concept refuse que tenue MIDI + temps faible suffisent : le trait exige les quatre phases et publie le candidat comme candidat. Rubriques 4/3. |
| 12 | `hauteur.ambitus_tessiture_canal_declare` | `notation.key_events` (+ `voices.modal_endpoint_evidence` en limite) | `etendue` | `event_inventory`, `pitch_collection_context` | `relatif_lot` (médiane de l'écart max par canal hors canal 9 = 31 demi-tons, n=96) | Ambitus par canal déclaré (max−min des touches, canal 9 exclu car touches nominales) ; « tessiture » n'est pas tranchée contre un instrument réel (limite du registre). Rubriques 3/6. |

Écarts §3.4 : « ambitus et tessiture par piste déclarée » — le concept
`orchestration.register` (« Registre encodé et tessiture jouable ») n'a **aucun
détecteur** au registre et exige `score`+`context` : écarté (§Écartés) et
remplacé par le comptage MIDI brut de `notation.key_events` borné par canal
déclaré, avec `voices.modal_endpoint_evidence` cité en limite pour la notion
d'ambitus de ligne (qui, elle, parle de lignes — donc non retenue comme
référence primaire : une ligne n'est pas un canal).

## Mélodie / motif (4) — rubrique 3 (Mélodie principale)

| # | trait_id | concept_refs | opérateur | détecteurs_source | seuil | justification / rubrique |
|---|---|---|---|---|---|---|
| 13 | `melodie.motif_repete_identique` | `motif.exact_recurrence` | `repetition_spans` | `exact_recurrence`, `maximal_recurrence_context` | `absolu` (≥3 groupes d'attaques, paramètre interne du concept/détecteur ; présence ≥1 paire) | Motif répété à l'identique (spans publiés) ; le minimum de 3 groupes est sourcé (`motif.exact_recurrence` limits + lexique). Rubrique 3. |
| 14 | `melodie.motif_transpose` | `motif.direct_pitch_transposition` | `repetition_spans` | `motif_direct_transposition_context` | `absolu` (≥3 attaques par fenêtre, paramètre interne du concept) | Transposition chromatique directe à décalage constant ; hauteurs seules et organisation temporelle publiées séparément (bases indépendantes du concept). Rubrique 3. |
| 15 | `melodie.contour_sauts_recto_tono` | `motif.autonomous_families` | `compte` | `motif_family_context` | `aucune_conclusion` | Contour par fenêtre : mappé sur `motif.autonomous_families`, seul concept du registre dont la question oppose explicitement « simples contours » aux familles (comptes de fenêtres à même contour publiés comme descriptifs). Sauts = intervalles signés d'attaques successives dans la fenêtre publiée ; « recto tono » = fenêtre à hauteur constante comptée, jamais une intention. Aucun seuil : le trait publie les comptes. Rubrique 3. |
| 16 | `melodie.culminant_localise` | `pitch.support_attacks`, `pitch.support_duration` | `classement_temporal` | `pitch_collection_context`, `pitch_paired_context` | `aucune_conclusion` | Culminant localisé = maximum mesuré par fenêtre (extrême aigu atteint, date et canal déclarés), classé temporellement ; aucun concept « culminant/climax » n'existe au registre (recherche par mots-clés : 0 hit) — écart documenté §Écartés. Le trait publie la position du maximum observé, pas un climax perçu (rubrique 7 visée seulement comme localisation). |

Écart §3.4 : « culminant localisé » n'a pas de concept tel quel ; mappé sur les
appuis/extrêmes de `pitch.support_attacks` + `pitch.support_duration`
(« les extrêmes des groupes d'attaques », « classe occupant l'extrême aigu »).

## Forme / répétition (3) — rubriques 2 (Structure), 7 (texture/climax)

| # | trait_id | concept_refs | opérateur | détecteurs_source | seuil | justification / rubrique |
|---|---|---|---|---|---|---|
| 17 | `forme.sections_repetees_mespans` | `motif.exact_recurrence`, `form.independent_returns` | `repetition_spans` | `exact_recurrence`, `formal_context` | `relatif_lot` (médiane `repetitions_mesurees.total` = 46/chanson, n=96) | Sections **par répétition mesurée de spans** (jamais nommées couplet/refrain comme vérité) ; le repère « riche en répétitions » est la médiane du lot. Rubrique 2. |
| 18 | `forme.entree_sortie_couches` | `orchestration.layer_inventory_transition`, `orchestration.active_texture_density` | `variation_inter_fenetres` | `orchestral_texture_context` | `aucune_conclusion` | Entrée/sortie de couches par section mesurée (fenêtres adjacentes de grille explicite) + densité/pistes actives ; le changement d'inventaire entre fenêtres est le fait publié. Rubriques 2/7. |
| 19 | `forme.climax_mesure_densite_registre` | `orchestration.active_texture_density` | `classement_temporal` | `orchestral_texture_context` | `relatif_lot` (médiane densité globale = 10,35 attaques/noire, n=96) | Climax **mesuré** = fenêtre maximisant densité × registre (produit nommé dans la quantification) ; « climax » ici est le nom du classement mesuré, borné par les limites (densité écrite ≠ puissance acoustique, temps de touche ≠ temps acoustique). Rubrique 7. |

Écart §3.4 : les trois concepts de forme §3.4 existent au registre
(`form.independent_returns`, `orchestration.layer_inventory_transition`,
`orchestration.active_texture_density`) — seul « climax » comme mot est absent,
mappé sur le classement densité×registre ci-dessus avec sa limite écrite.

## Texture / voix déclarée (5) — rubriques 6 (Orchestration), 7 (Dynamique/texture), 8 (Paroles)

| # | trait_id | concept_refs | opérateur | détecteurs_source | seuil | justification / rubrique |
|---|---|---|---|---|---|---|
| 20 | `texture.effectif_pistes_actives` | `notation.key_events`, `orchestration.active_texture_density` | `compte` | `event_inventory` | `relatif_lot` (médiane canaux actifs = 10, n=96) | Effectif des pistes/canaux déclarés actifs par fenêtre (densité `densites_par_canal`) ; repère = médiane du lot. Rubrique 6. |
| 21 | `texture.doublages_meme_hauteur` | `orchestration.synchronized_layer_relation`, `orchestration.registral_layer_geometry` | `coincidence_touches` | `orchestral_texture_context` | `absolu` (≥3 attaques consécutives coattaquées sur les deux couches, paramètre interne du concept) | Doublages = mêmes hauteurs/dates sur pistes distinctes déclarées (coïncidence exacte de dates) ; « casse commune ≠ doublure mélodique » (limite du concept). Rubrique 6. |
| 22 | `texture.batterie_role_grosse_caisse` | `percussion.attack_layout`, `style.kit_canal9_rock` | `ratio` | `percussion_context` | `relatif_lot` (médiane du ratio touches {35,36}/canal 9 = 0,201, n=96) | Rôle de batterie par fenêtre : touches candidates grosse caisse GM 35/36 comptées au canal 9 déclaré par rapport aux attaques de percussion de la fenêtre ; jamais « kick entendu ». Rubriques 5/6. |
| 23 | `texture.velocites_canal_declare` | `sound.velocity` | `etendue` | `velocity_commands` | `relatif_lot` (médiane de l'écart max par canal hors canal 9 = 53, n=96) | Vélocités différenciées par canal déclaré (étendue min−max par canal) ; « jamais uniformes présentées comme expressivité » : l'uniformité est publiée comme écart 0 constaté, la vélocité reste une commande de rendu, pas une dynamique perçue. Rubrique 7. |
| 24 | `texture.paroles_alignees` | `vocal.text_alignment`, `notation.key_events` | `presence` | `event_inventory` | `aucune_conclusion` (presence/absence d'événements lyrics alignés = la conclusion) | Présence de paroles alignées et alignement syllabique quand il existe. **Écart majeur assumé** : `vocal.text_alignment` n'a aucun détecteur au registre (`detectors: []`, `requires: midi+lyrics+score+context`) et une de ses deux sources n'a pas de `heading` (forme `role` seule) : le trait cite donc l'autre source exacte du concept (CM-343, heading vérifié), exige `lyrics` présent, et rend `indetermine`/`hors_perimetre_midi` dès que l'alignement n'est pas validé indépendamment. La portée est `paroles_alignees_presentes`, jamais « voix chantée ». Rubrique 8. |

## Concepts écartés notables (décision pour chacun)

Sans détecteur fidèle au registre, `score`/`audio`-only, ou non observables
au MIDI symbolique — décision `déclaré_sans_opérateur` motivée ( §3.4) ou
remplacement mappé documenté ci-dessus :

- `harmony.function`, `harmony.cadence` — `detectors: []`, exigent
  `score`+`context` ; le README vague 1 les nomme explicitement « concepts
  sans détecteur fidèle » relevant d'une décision de phase B. Écartés :
  aucun opérateur de fonction n'est admis en v0. Conséquence : les traits de
  hauteur §8–§12 publient des sonorités candidates et des persistances, jamais
  une fonction ni une cadence.
- `orchestration.register` — `detectors: []`, `requires: midi+score+context`.
  Le « ambitus/tessiture » §3.4 est donc encodé en comptage MIDI brut borné
  par canal (trait 12) avec la limite du concept recopiée.
- `style.swing_percu`, `sound.masking`, `audio.*` (16 concepts), concepts
  `score_*`/`written_*`/`notated_*` de `motif`/`voices`/`harmony`/`form`
  (requires score) — hors périmètre MIDI symbolique déjà tranché (§3.2 :
  spectral/électroacoustique et microtonalité native hors v1). Le swing perçu
  reste `hors_perimetre_midi` nommé dans les limites du trait 5.
- `form.phrase_hierarchy`, `motif.thematic_identity`, `orchestration.local_roles`,
  `rhythm.accent_grouping`, `rhythm.microtiming` — `detectors: []` ou
  `requires` audio/context ; aucune section mesurée ne peut en découler sans
  preuve distincte. La forme §17 publie des répétitions de spans, pas des
  phrases ni des identités thématiques.
- `style.grille_blues_12_mesures`, `style.walking_bass_ligne`,
  `style.compings_accords_courts`, `style.riff_rock_basse_pontee`,
  `style.pop_sans_temoin` — concepts `déclarés sans preuve` au registre
  (`detectors: []`, nommes « déclaré sans preuve de profil ») : les traits
  correspondants des rubriques ne les reprennent pas ; le genre reste
  métadonnée externe, jamais un trait (README §2.6/§7).
- `voices.suspension` seul pour « notes étrangères préparées-résolues » —
  retenu mais seulement en paire avec `voices.ornament` et avec sa limite
  (« tenue MIDI + temps faible ne suffisent pas ») comme condition du trait.
- Aucun concept « contour », « culminant », « climax » au registre (recherche
  plein texte 2026-12-22 : `culminant` 0 hit, `climax` 0 hit, `contour`
  1 hit = `motif.autonomous_families`) : traits 15 et 16 sont des mappages
  documentés, pas des concepts inventés — chaque `trait_id` référence ≥1
  `concept_ref` existant, vérifié par script.

## Validation

Commande utilisée (script temporaire sous `.tmp-vague2/`, purgé en fin de
tâche, jamais committé ; `python3.12`, `jsonschema 4.10.3`, aucune
installation, aucun réseau, aucun run du moteur) :

```
python3.12 .tmp-vague2/valider_traits.py
```

Contrôles exécutés par le script : (1) méta-validation de
`analysis/knowledge/language/schema.json` ; (2) validation des 24 définitions
contre le schéma racine et le sous-schéma `#/$defs/trait` ; (3)
`concept_refs` ⊆ ids réels des 238 concepts de `concepts.json` ; (4)
`sources[].path+heading` exactement présents dans l'entrée du concept
référencé ; (5) `operateur.detecteurs_source` ⊆ 41 clés réelles de
`DETECTORS` (extraites par lecture seule du dict, ligne ~2277) ; (6)
`operateur.operateur_id` ∈ vocabulaire fermé v0 (12) — redondant avec (2),
publié pour traçabilité ; (7) `rendu_fr.kind_detecteur`, quand il est présent,
∈ 44 couples fermés de `corpus/pop/lexique/inventaire.json`, et
`lexique_ref` = `inventaire.json` exactement dans ce cas, et
`lexique_ref` = `a_creer_phase_b` sans `kind_detecteur` quand le couple
n'existe pas dans les 44 (le gabarit est alors marqué proposition dans le
trait, comme l'exemple backbeat vague 1) ; (8) chaque
`seuil.type = relatif_lot` porte une `distribution_lot` contenant l'effectif
`n=96` (ou `n=75` pour le champ basse à listes seules, quand utilisé) et une
médiane ; chaque `seuil.type = absolu` cite sa source dans `justification` ;
(9) comptage des familles 3+4+5+4+3+5 = 24 et unicité des `trait_id` ;
(10) `limites` non vide pour les 24 ; (11) fichiers `traits/<trait_id>.json`
présents pour les 24 ids attendus, aucun fichier orphelin.

Résultat consigné après exécution réelle (2026-12-22, `/usr/bin/python3.12`,
`jsonschema 4.10.3` — le `python3.12` du PATH de cette session est un autre
interpréteur sans le module ; le chemin absolu est celui de la vague 1) :
**24/24 définitions valides** (schéma racine + sous-schéma `#/$defs/trait`),
0 concept_ref orphelin sur 238, 0 détecteur orphelin sur les 41 clés de
`DETECTORS`, 0 source inventée (chaque `path+heading` est présent dans
l'entrée du concept référencé), couples présents ∈ 44 couples fermés,
`a_creer_phase_b` sans `kind_detecteur` sinon, familles 3+4+5+4+3+5=24,
`limites` non vide ×24, slots du gabarit = slots déclarés ×24.
Sortie réelle du script : « OK: 24/24 valides (schema racine + sous-schema
trait), concept_refs ⊆ 238 concepts, detecteurs_source ⊆ cles DETECTORS,
sources exactes, lexique 44 couples, familles 3+4+5+4+3+5=24 ».
Le script temporaire (`.tmp-vague2/valider_traits.py`, ainsi que le
générateur `.tmp-vague2/generer_traits.py` qui recopie automatiquement les
sources depuis `concepts.json`) a été purgé après validation et n'est pas
committé ; `.tmp-vague2/` est entièrement supprimé du worktree.
