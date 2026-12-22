# R52 — Style-study : profils mesurables par genre

Profils = projections bornées des détecteurs existants (`rhythmic_context`/swing, `pulse_context`, `clock_context`, `percussion_context`, `tonal_context`, `formal_context`, `orchestral_texture_context`), témoins réels nommés. Aucun nouveau détecteur. Trait sans témoin = absent du profil, nommé sans preuve.

## samba/bossa — n=1 témoin(s) : r51-samba-non-promue
- `swing_ratio_nominal_mediane` (rhythmic_context v1) : médiane 1, min 1, max 1, étendue 0, n=1
  - `r51-samba-non-promue` = 1 {'n_paires_nominales': 64, 'min': 1.0, 'max': 1.0}
- `touches_canal9_distinctes` (percussion_context v1) : médiane 3, min 3, max 3, étendue 0, n=1
  - `r51-samba-non-promue` = 3 {'touches': [42, 70, 76]}
- `clave_presence_gm76` (percussion_context v1) : médiane 1, min 1, max 1, étendue 0, n=1
  - `r51-samba-non-promue` = 1 {'present': True}
- `registre_couches_mediane` (orchestral_texture_context v1) : médiane 1, min 1, max 1, étendue 0, n=1
  - `r51-samba-non-promue` = 1 {'min': 1.0, 'max': 1.0, 'n_barres_texture': 16}
- `blocs_formels` (formal_context v1) : médiane 20, min 20, max 20, étendue 0, n=1
  - `r51-samba-non-promue` = 20 {'axes_partitionnes': 1}
- traits candidats sans témoin mesuré ici : backbeat_presence
- sans preuve — `clave_presence_gm76_samba_authentique` : OPIAN-300 : aucun dossier de MIDI au dépôt (fiche seule) ; r51-samba est une tentative non promue (benchmark r52 : samba non promue 0,25). Aucune touche ne prouve la clave traditionnelle.
- sans preuve — `montuno_mains_separees` : OPIAN-300 annonce clave/guajeo/montuno/tumbao mais ne publie aucun MIDI ; séparation des mains non encodée (CONTEXT_REQUIRED).

## jazz/blues — n=7 témoin(s) : CM-371/exemple, OPERC-160/gmd-groove2-drummer1, OPERC-160/gmd-groove2-drummer5, OPERC-160/gmd-groove2-drummer7, OPERC-160/shuffle-droit-inegal-demi-temps, OPERC-160/swing-croches-trois-rapports, r51-jazz-blues-secondaire
- `swing_ratio_nominal_mediane` (rhythmic_context v1) : médiane 2.236, min 1.5, max 2.692, étendue 1.192, n=4
  - `OPERC-160/swing-croches-trois-rapports` = 1.5 {'n_paires_nominales': 48, 'min': 1.0, 'max': 2.0}
  - `OPERC-160/shuffle-droit-inegal-demi-temps` = 2 {'n_paires_nominales': 48, 'min': 1.0, 'max': 2.0}
  - `OPERC-160/gmd-groove2-drummer5` = 2.472 {'n_paires_nominales': 2, 'min': 0.9433198380566802, 'max': 4.0}
  - `OPERC-160/gmd-groove2-drummer7` = 2.692 {'n_paires_nominales': 1, 'min': 2.6923076923076925, 'max': 2.6923076923076925}
- `swing_ratio_nominal_dispersion_etendue` (rhythmic_context v1) : médiane 1, min 0, max 3.057, étendue 3.057, n=4
  - `OPERC-160/swing-croches-trois-rapports` = 1 {'n_paires_nominales': 48}
  - `OPERC-160/shuffle-droit-inegal-demi-temps` = 1 {'n_paires_nominales': 48}
  - `OPERC-160/gmd-groove2-drummer5` = 3.057 {'n_paires_nominales': 2}
  - `OPERC-160/gmd-groove2-drummer7` = 0 {'n_paires_nominales': 1}
- `backbeat_presence` (rhythmic_context v1) : médiane 1, min 1, max 1, étendue 0, n=2
  - `OPERC-160/swing-croches-trois-rapports` = 1 {'barres_avec_support': 12, 'barres_total': 12}
  - `OPERC-160/shuffle-droit-inegal-demi-temps` = 1 {'barres_avec_support': 12, 'barres_total': 12}
- `touches_canal9_distinctes` (percussion_context v1) : médiane 5, min 3, max 9, étendue 6, n=5
  - `OPERC-160/swing-croches-trois-rapports` = 3 {'touches': [36, 38, 51]}
  - `OPERC-160/shuffle-droit-inegal-demi-temps` = 3 {'touches': [36, 38, 42]}
  - `OPERC-160/gmd-groove2-drummer1` = 9 {'touches': [22, 26, 36, 37, 38, 40, 42, 44, 52]}
  - `OPERC-160/gmd-groove2-drummer5` = 8 {'touches': [22, 26, 36, 37, 38, 40, 42, 44]}
  - `OPERC-160/gmd-groove2-drummer7` = 5 {'touches': [36, 38, 42, 44, 46]}
- `pivot_tonal_presence` (tonal_context v1) : médiane 1, min 1, max 1, étendue 0, n=2
  - `CM-371/exemple` = 1 {'kinds': {'bass_free_modal_compatibility': 1}}
  - `r51-jazz-blues-secondaire` = 1 {'kinds': {'bass_free_modal_compatibility': 1}}
- `registre_couches_mediane` (orchestral_texture_context v1) : médiane 3, min 3, max 3, étendue 0, n=2
  - `CM-371/exemple` = 3 {'min': 3.0, 'max': 3.0, 'n_barres_texture': 32}
  - `r51-jazz-blues-secondaire` = 3 {'min': 3.0, 'max': 3.0, 'n_barres_texture': 36}
- `blocs_formels` (formal_context v1) : médiane 100.5, min 93, max 108, étendue 15, n=2
  - `CM-371/exemple` = 93 {'axes_partitionnes': 3}
  - `r51-jazz-blues-secondaire` = 108 {'axes_partitionnes': 3}
- sans preuve — `grille_blues_12_mesures` : Aucun témoin nommé ne porte une grille 12 mesures mesurée par tonal_context ; CM-371 est une forme AABA annotée, pas une preuve de grille blues.
- sans preuve — `swing_percu` : swing_relations publie perceived_swing=null : ratios nominaux mesurés, jamais un swing perçu promu.

## rock/funk — n=6 témoin(s) : OMPRD-386/backbeat-deplacement-tension-retour, OMPRD-386/basse-kick-alignement-anticipation-retard, OMPRD-386/quantization-groove-quatre-variables, OPERC-160/deplacement-backbeat-ab, OPERC-160/ghost-notes-ab, r51-rock-secondaire
- `swing_ratio_nominal_mediane` (rhythmic_context v1) : médiane 1, min 1, max 1, étendue 0, n=6
  - `OMPRD-386/quantization-groove-quatre-variables` = 1 {'n_paires_nominales': 64, 'min': 1.0, 'max': 1.2222222222222223}
  - `OMPRD-386/backbeat-deplacement-tension-retour` = 1 {'n_paires_nominales': 64, 'min': 1.0, 'max': 1.0}
  - `OMPRD-386/basse-kick-alignement-anticipation-retard` = 1 {'n_paires_nominales': 48, 'min': 1.0, 'max': 1.0}
  - `OPERC-160/ghost-notes-ab` = 1 {'n_paires_nominales': 40, 'min': 1.0, 'max': 3.0}
  - `OPERC-160/deplacement-backbeat-ab` = 1 {'n_paires_nominales': 32, 'min': 1.0, 'max': 1.0}
  - `r51-rock-secondaire` = 1 {'n_paires_nominales': 188, 'min': 1.0, 'max': 2.0}
- `backbeat_presence` (rhythmic_context v1) : médiane 0.75, min 0.5, max 1, étendue 0.5, n=5
  - `OMPRD-386/quantization-groove-quatre-variables` = 0.75 {'barres_avec_support': 12, 'barres_total': 16}
  - `OMPRD-386/backbeat-deplacement-tension-retour` = 0.5 {'barres_avec_support': 8, 'barres_total': 16}
  - `OMPRD-386/basse-kick-alignement-anticipation-retard` = 1 {'barres_avec_support': 12, 'barres_total': 12}
  - `OPERC-160/ghost-notes-ab` = 1 {'barres_avec_support': 8, 'barres_total': 8}
  - `OPERC-160/deplacement-backbeat-ab` = 0.5 {'barres_avec_support': 4, 'barres_total': 8}
- `touches_canal9_distinctes` (percussion_context v1) : médiane 3, min 3, max 4, étendue 1, n=6
  - `OMPRD-386/quantization-groove-quatre-variables` = 3 {'touches': [36, 38, 42]}
  - `OMPRD-386/backbeat-deplacement-tension-retour` = 3 {'touches': [36, 38, 42]}
  - `OMPRD-386/basse-kick-alignement-anticipation-retard` = 3 {'touches': [36, 38, 42]}
  - `OPERC-160/ghost-notes-ab` = 3 {'touches': [36, 38, 42]}
  - `OPERC-160/deplacement-backbeat-ab` = 3 {'touches': [36, 38, 42]}
  - `r51-rock-secondaire` = 4 {'touches': [36, 38, 42, 46]}
- `backbeat_frappe_gm38_mediane` (rhythmic_context v1) : médiane 2, min 2, max 4, étendue 2, n=5
  - `OMPRD-386/quantization-groove-quatre-variables` = 2 {'min': 2, 'max': 2}
  - `OMPRD-386/backbeat-deplacement-tension-retour` = 2 {'min': 2, 'max': 2}
  - `OMPRD-386/basse-kick-alignement-anticipation-retard` = 2 {'min': 2, 'max': 2}
  - `OPERC-160/ghost-notes-ab` = 4 {'min': 2, 'max': 6}
  - `OPERC-160/deplacement-backbeat-ab` = 2 {'min': 2, 'max': 2}
- `pivot_tonal_presence` (tonal_context v1) : médiane 1, min 1, max 1, étendue 0, n=1
  - `r51-rock-secondaire` = 1 {'kinds': {'bass_free_modal_compatibility': 1}}
- `registre_couches_mediane` (orchestral_texture_context v1) : médiane 1.5, min 1, max 2, étendue 1, n=2
  - `OMPRD-386/basse-kick-alignement-anticipation-retard` = 1 {'min': 1.0, 'max': 1.0, 'n_barres_texture': 12}
  - `r51-rock-secondaire` = 2 {'min': 1.0, 'max': 2.0, 'n_barres_texture': 20}
- `blocs_formels` (formal_context v1) : médiane 26, min 12, max 40, étendue 28, n=2
  - `OMPRD-386/basse-kick-alignement-anticipation-retard` = 12 {'axes_partitionnes': 1}
  - `r51-rock-secondaire` = 40 {'axes_partitionnes': 2}
- sans preuve — `groove_rock_stylistique` : OMPRD-386/OPERC-160 mesurent backbeat/quantization/ghost notes ; le style rock n'est pas un sortie de détecteur.
- sans preuve — `mlan335_rock_progressif` : MLAN-335 : « aucun MIDI ne serait représentatif du cours » (fiche) ; aucun témoin MIDI nommé.

## moderne/film/voix — n=4 témoin(s) : CM-320/exemple, CM-320/quatre-temps-deux-horloges, CM-320/six-croches-deux-reliefs, r51-moderne-secondaire
- `horloge_changements` (clock_context v1) : médiane 3, min 2, max 4, étendue 2, n=2
  - `CM-320/quatre-temps-deux-horloges` = 4 {'quarter_ratio_mediane': 1.0}
  - `r51-moderne-secondaire` = 2 {'quarter_ratio_mediane': 1.0}
- `swing_ratio_nominal_mediane` (rhythmic_context v1) : médiane 1, min 1, max 1, étendue 0, n=2
  - `CM-320/six-croches-deux-reliefs` = 1 {'n_paires_nominales': 160, 'min': 1.0, 'max': 2.0}
  - `r51-moderne-secondaire` = 1 {'n_paires_nominales': 97, 'min': 1.0, 'max': 3.0}
- `pulse_relations` (pulse_context v1) : médiane 25, min 5, max 60, étendue 55, n=3
  - `CM-320/quatre-temps-deux-horloges` = 5 {'kinds': {'layer_pulse_relation': 5}}
  - `CM-320/six-croches-deux-reliefs` = 60 {'kinds': {'layer_pulse_relation': 60}}
  - `r51-moderne-secondaire` = 25 {'kinds': {'layer_pulse_relation': 16, 'cross_boundary_pulse': 9}}
- `pivot_tonal_presence` (tonal_context v1) : médiane 2, min 1, max 4, étendue 3, n=3
  - `CM-320/quatre-temps-deux-horloges` = 2 {'kinds': {'bass_free_modal_compatibility': 2}}
  - `CM-320/six-croches-deux-reliefs` = 4 {'kinds': {'bass_free_modal_compatibility': 4}}
  - `r51-moderne-secondaire` = 1 {'kinds': {'bass_free_modal_compatibility': 1}}
- `registre_couches_mediane` (orchestral_texture_context v1) : médiane 3.5, min 2, max 5, étendue 3, n=4
  - `CM-320/quatre-temps-deux-horloges` = 4 {'min': 4.0, 'max': 4.0, 'n_barres_texture': 29}
  - `CM-320/six-croches-deux-reliefs` = 5 {'min': 5.0, 'max': 5.0, 'n_barres_texture': 48}
  - `CM-320/exemple` = 2 {'min': 1.0, 'max': 2.0, 'n_barres_texture': 6}
  - `r51-moderne-secondaire` = 3 {'min': 1.0, 'max': 3.0, 'n_barres_texture': 41}
- `blocs_formels` (formal_context v1) : médiane 119.5, min 10, max 280, étendue 270, n=4
  - `CM-320/quatre-temps-deux-horloges` = 116 {'axes_partitionnes': 36}
  - `CM-320/six-croches-deux-reliefs` = 280 {'axes_partitionnes': 5}
  - `CM-320/exemple` = 10 {'axes_partitionnes': 2}
  - `r51-moderne-secondaire` = 123 {'axes_partitionnes': 9}
- sans preuve — `voix_chantee` : Aucun témoin voix mesurable nommé au dépôt dans le périmètre borné ; r51-moderne n'est pas une pièce chantée. Trait absent, jamais inventé.
- sans preuve — `film_narratif` : Aucun détecteur existant ne mesure une fonction film ; seuls horloge/pulse/registre/blocs sont projetés.

## classique — n=1 témoin(s) : r51-classique-secondaire
- `pulse_relations` (pulse_context v1) : médiane 16, min 16, max 16, étendue 0, n=1
  - `r51-classique-secondaire` = 16 {'kinds': {'layer_pulse_relation': 16}}
- `pivot_tonal_presence` (tonal_context v1) : médiane 1, min 1, max 1, étendue 0, n=1
  - `r51-classique-secondaire` = 1 {'kinds': {'bass_free_modal_compatibility': 1}}
- `registre_couches_mediane` (orchestral_texture_context v1) : médiane 2, min 2, max 2, étendue 0, n=1
  - `r51-classique-secondaire` = 2 {'min': 2.0, 'max': 2.0, 'n_barres_texture': 48}
- `blocs_formels` (formal_context v1) : médiane 96, min 96, max 96, étendue 0, n=1
  - `r51-classique-secondaire` = 96 {'axes_partitionnes': 2}
- traits candidats sans témoin mesuré ici : swing_ratio_nominal_mediane, backbeat_presence, touches_canal9_distinctes, horloge_changements
- sans preuve — `corpus_pop_rock_rb_rap_country` : corpus/pop : MIDI en paquet privé absent du dépôt et genre non vérifié indépendamment (manifeste) ; aucun témoin pop instancié.
- sans preuve — `style_classique_stylistique` : Aucun détecteur ne prouve un style classique ; seuls les traits mesurés (registre, blocs, pulse...) sont publiés, la contre-épreuve opéra est séparée.

## Contre-épreuve opéra — n=11 témoin(s) : opera/handel-giulio-baacoro, opera/mutopia-1035-lesFetesDeRamire-10, opera/mutopia-1176-Voi_che_le_mie_vicende, opera/mutopia-1651-DavidEtJonathas-1, opera/mutopia-1652-LWV61Phaeton-1, opera/mutopia-189-main, opera/mutopia-2227-main, opera/mutopia-2243-WhatPowerArtThou, opera/mutopia-2246-main, opera/mutopia-915-main, opera/mutopia-960-main

Chaque trait des genres populaires est compté présent/absent sur l'opéra mesuré ; un trait absent n'est jamais présenté comme présent sur le classique.

- `backbeat_frappe_gm38_mediane` (rhythmic_context v1) : absent_des_temoins_opera_mesures, n=0 — jamais présenté comme présent sans mesure
- `backbeat_presence` (rhythmic_context v1) : absent_des_temoins_opera_mesures, n=0 — jamais présenté comme présent sans mesure
- `blocs_formels` (formal_context v1) : present, n=11, médiane 258, min 24, max 640
- `clave_presence_gm76` (percussion_context v1) : absent_des_temoins_opera_mesures, n=0 — jamais présenté comme présent sans mesure
- `horloge_changements` (clock_context v1) : present, n=4, médiane 3, min 1, max 11
- `pivot_tonal_presence` (tonal_context v1) : absent_des_temoins_opera_mesures, n=0 — jamais présenté comme présent sans mesure
- `pulse_relations` (pulse_context v1) : present, n=7, médiane 77, min 32, max 139
- `registre_couches_mediane` (orchestral_texture_context v1) : absent_des_temoins_opera_mesures, n=0 — jamais présenté comme présent sans mesure
- `swing_ratio_nominal_dispersion_etendue` (rhythmic_context v1) : present, n=8, médiane 4.5, min 0, max 13.36
- `swing_ratio_nominal_mediane` (rhythmic_context v1) : present, n=8, médiane 1, min 0.1294, max 3
- `touches_canal9_distinctes` (percussion_context v1) : absent_des_temoins_opera_mesures, n=0 — jamais présenté comme présent sans mesure

## Périmètre sans preuve (jamais instancié)

- `corpus/pop (manifeste entries/*.json.gz, tags rock137/rb24/rap18/country27/pop566)` : MIDI absents du dépôt (paquet privé AnaMu-pop-lot-01.zip, cf. corpus/pop/README.md) ; pop_genre_independently_verified=false. Aucun octet mesurable : témoins pop jamais instanciés.
- `docs/courses/berklee-online/OPIAN-300.md` : Syllabus latin piano (clave, montuno, samba/bossa leçon 6) sans aucun fichier MIDI au dépôt : contexte cours seul, aucun trait mesuré.
- `docs/courses/berklee/MLAN-335.md` : Fiche : « aucun MIDI ne serait représentatif du cours » ; aucun témoin mesurable.

## Fichiers écartés (bornes)


Durée totale mesurée : 215.253 s. Détail par témoin (sha256, notes, versions) : `profils.json`.
