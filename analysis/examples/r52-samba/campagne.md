# r52 — Tentative samba/bossa bout en bout (non promue)

Pièce produite par `compose()` (routée `genre_r52=samba_bossa`, Intent structuré `no_llm`),
forme déclarée `samba_intro_theme_variation_retour`, jamais présentée comme
samba authentique ni comme genre prouvé : les lignes non promues imposées
(surdo/tamborim, téléco-téco, clave traditionnelle, forme authentique,
pitches/ticks de montuno) restent nommées ci-dessous et au run-report.

- MIDI type 1 relu : sha256 `2ef7b210519bd7bf48a6be6b0a9d6bc1fa848ae10a1da8caa07d17d0c2788b86`
- MusicXML commis : sha256 `e8b1c1441a082d71b5d3ea7c9b6af95a94e2751c9bebf33caf46ade8ee384e37`
- Routage r52 relu au plan : `genre_r52={"genre": "samba_bossa", "profil_reconnu": true, "concept_id": "style.samba_bossa_profil", "concept_statut": "declare_borne_n1", "unite_prouvee": "r52_backbeat_kit_rock_mesure", "percussion_par_section": {"S1": "p7_3_2_gm42_superpose", "S2": "p7_2_3_gm42_superpose", "S3": "pr5_maracas_huit", "S4": "p7_3_2_gm42_superpose"}}`
- Mix Timidity réel : sha256 sortie `a11b07d08db24f546029e429f3826e48942802f2f9b7f2f625cab4999fdb9e3f` (sha d'entrée = MIDI ci-dessus)
- Clave = cinq coups P-7 (jamais « clave traditionnelle ») : 6/6 cycles à ±1 tick (ratio 1.0, seuil 0.8)
- Montuno dissocié : 16/16 mesures piano (ratio 1.0, seuil 0.75)
- Rôles percussion distincts par touche canal 9 : [42, 70, 76] (42 charleston P-7, 76 cinq coups, 70 maracas PR-5 ; surdo/tamborim non promus)
- Degrés (suite) : I IV I I V I iii vi I V vi IV I vi ii I IV ii V I
- Accords distincts (6) : I, IV, V, ii, iii, vi
- `generic_unproven` par section : {"S1": [], "S2": [], "S3": [], "S4": []} (total 0/20) ; corps (hors introduction) 0/15 = 0.0 (seuil ≤ 0.25)
- Diversité de patterns (plan) : montuno_mg_ostinato_md_variation, p7_2_3_gm42_superpose, p7_3_2_gm42_superpose, pr5_maracas_huit

## Citations sources exactes par pattern (chemin + heading)

- `p7_3_2_gm42_superpose` : `docs/courses/berklee-online/OMPRD-386.md` — « P-7 — cinq coups par deux mesures : 3+2 ou 2+3 ne nomme pas un genre » (ticks publiés [0, 720, 1440, 2400, 3120], touches GM [42, 76])
- `p7_2_3_gm42_superpose` : `docs/courses/berklee-online/OMPRD-386.md` — « P-7 — cinq coups par deux mesures : 3+2 ou 2+3 ne nomme pas un genre » (ticks publiés [0, 960, 1920, 2640, 3360], touches GM [42, 76])
- `pr5_maracas_huit` : `docs/courses/berklee-online/OMPRD-386.md` — « Témoin PR-5 — changer la percussion sans changer les attaques ni la dynamique numérique » (ticks publiés [0, 240, 480, 720, 960, 1200, 1440, 1680], touches GM [70])
- `montuno_mg_ostinato_md_variation` : `docs/courses/berklee-online/OPIAN-300.md` — « Q1 — Une main peut soutenir le cycle pendant que l’autre transforme la phrase » (ticks publiés None, touches GM [])

## Écarts nommés (tentative non promue)

- `ligne_non_promue:surdo_tamborim_touches_non_nommees_sources_imposees`
- `ligne_non_promue:teleco_teco_ticks_non_cites`
- `ligne_non_promue:bossa_piano_positions_accords_non_cites`
- `ligne_non_promue:clave_traditionnelle_authentifiee`
- `ligne_non_promue:forme_samba_authentique`
- `ligne_non_promue:montuno_pitches_ticks_sources_absents`

## Temps par étape vs budgets publiés

| Étape | Statut | Wall (s) | Budget (s) | Dans budget |
|---|---|---|---|---|
| intent | ok | 0.0 | None | None |
| traits | skipped | 0.012 | None | None |
| plan | ok | 0.25 | 10.0 | True |
| symbolic | ok | 0.601 | 5.0 | True |
| reanalyse | skipped | 0.0 | None | None |
| facade | skipped | 0.009 | 60.0 | True |
| critique | ok | 0.115 | 30.0 | True |
| audio | ok | 2.025 | 20.0 | True |
| review | ok | 0.052 | None | None |

## Vérifications

- PASS `midi_type1` : type=1
- PASS `forme_nommee_relue` : keys=['introduction', 'theme-a', 'variation-b', 'retour-a']
- PASS `patterns_associes_par_section` : [{"drums": "p7_3_2_gm42_superpose", "piano": "montuno_mg_ostinato_md_variation"}, {"drums": "p7_2_3_gm42_superpose", "piano": "montuno_mg_ostinato_md_variation"}, {"drums": "pr5_maracas_huit", "piano": "montuno_mg_ostinato_md_variation"}, {"drums": "p7_3_2_gm42_superpose", "piano": "montuno_mg_ostinato_md_variation"}]
- PASS `genre_r52_route_samba_bossa` : route={'genre': 'samba_bossa', 'profil_reconnu': True, 'concept_id': 'style.samba_bossa_profil', 'concept_statut': 'declare_borne_n1', 'unite_prouvee': 'r52_backbeat_kit_rock_mesure', 'percussion_par_section': {'S1': 'p7_3_2_gm42_superpose', 'S2': 'p7_2_3_gm42_superpose', 'S3': 'pr5_maracas_huit', 'S4': 'p7_3_2_gm42_superpose'}} par_section=[{'concept_id': 'style.samba_bossa_profil', 'concept_statut': 'declare_borne_n1', 'kind': 'samba_bossa', 'percussion_pattern': 'p7_3_2_gm42_superpose', 'swing_written': 'none', 'unite_prouvee': 'r52_backbeat_kit_rock_mesure'}, {'concept_id': 'style.samba_bossa_profil', 'concept_statut': 'declare_borne_n1', 'kind': 'samba_bossa', 'percussion_pattern': 'p7_2_3_gm42_superpose', 'swing_written': 'none', 'unite_prouvee': 'r52_backbeat_kit_rock_mesure'}, {'concept_id': 'style.samba_bossa_profil', 'concept_statut': 'declare_borne_n1', 'kind': 'samba_bossa', 'percussion_pattern': 'pr5_maracas_huit', 'swing_written': 'none', 'unite_prouvee': 'r52_backbeat_kit_rock_mesure'}, {'concept_id': 'style.samba_bossa_profil', 'concept_statut': 'declare_borne_n1', 'kind': 'samba_bossa', 'percussion_pattern': 'p7_3_2_gm42_superpose', 'swing_written': 'none', 'unite_prouvee': 'r52_backbeat_kit_rock_mesure'}]
- PASS `objectifs_melodiques_gouvernes` : [{"contour": "arc", "geste_attaque": "attaque_contretemps", "geste_resolution": "resolution_dominante", "motif_cible": "motif_introduction", "statut": "gouverne"}, {"contour": "conjoint", "geste_attaque": "attaque_temps_fort", "geste_resolution": "resolution_tonique", "motif_cible": "motif_theme_a",
- PASS `roles_ecrits_par_section` : [{"drums": "tacet", "piano": "tacet"}, {"drums": "tacet", "piano": "tacet"}, {"drums": "tacet", "piano": "tacet"}, {"drums": "tacet", "piano": "tacet"}]
- PASS `generic_unproven_corps_au_seuil` : corps=0/15 part=0.0 total_part=0.0
- PASS `citations_patterns_exactes_sources` : 4 patrons cites chemin+heading
- PASS `clave_au_seuil` : 6/6 ratio=1.0
- PASS `montuno_au_seuil` : 16/16 ratio=1.0
- PASS `roles_percussion_distincts` : touches=[42, 70, 76]
- PASS `silences_totaux_par_section` : {"S1": {"mesure": 0, "sans_evenement": true}, "S2": {"mesure": 0, "sans_evenement": true}, "S3": {"mesure": 0, "sans_evenement": true}, "S4": {"mesure": 0, "sans_evenement": true}}
- PASS `canal9_sans_programme_melodique` : drums_prog=[] drums_canaux=[9] piano_canaux=[0]
- PASS `mix_sha_entree_egale_midi` : mix_entree=2ef7b210519bd7bf48a6be6b0a9d6bc1fa848ae10a1da8caa07d17d0c2788b86 midi=2ef7b210519bd7bf48a6be6b0a9d6bc1fa848ae10a1da8caa07d17d0c2788b86
- PASS `backend_timidity_reel` : backend=midi-reel moteur=midi-reel-timidity
- PASS `wav_committe_est_le_mix` : mix_sha=a11b07d08db24f546029e429f3826e48942802f2f9b7f2f625cab4999fdb9e3f wav_committe=a11b07d08db24f546029e429f3826e48942802f2f9b7f2f625cab4999fdb9e3f
- PASS `stems_hashes_publies` : stems=[('drums_1', 'converti'), ('piano_1', 'converti')]
- PASS `touches_midi_egales_generation` : generation=[42, 70, 76] midi=[42, 70, 76]

## Reproduction

```
timeout 600 python3 analysis/validation/r52_campaign_samba.py --verify-only
```
