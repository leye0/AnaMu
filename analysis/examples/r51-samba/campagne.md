# r51 — Tentative samba/bossa bout en bout (non promue)

Pièce produite par `compose()` (défaut étendu, Intent structuré `no_llm`),
forme déclarée `samba_intro_theme_variation_retour`, jamais présentée comme
samba authentique ni comme genre prouvé : les lignes non promues imposées
(surdo/tamborim, téléco-téco, clave traditionnelle, forme authentique,
pitches/ticks de montuno) restent nommées ci-dessous et au run-report.

- MIDI type 1 relu : sha256 `ad0c10a20f34f01cff9a6f45fe0ef2e75ad26ca71f70a9af79a17c388e427b7b`
- Mix Timidity réel : sha256 sortie `299acd5714ddcda01d5f5dce9c6f3ec01b320d8c16f7731782fb1569af78b1a3` (sha d'entrée = MIDI ci-dessus)
- Clave = cinq coups P-7 (jamais « clave traditionnelle ») : 6/6 cycles à ±1 tick (ratio 1.0, seuil 0.8)
- Montuno dissocié : 16/16 mesures piano (ratio 1.0, seuil 0.75)
- Rôles percussion distincts par touche canal 9 : [42, 70, 76] (42 charleston P-7, 76 cinq coups, 70 maracas PR-5 ; surdo/tamborim non promus)
- Degrés (suite) : I ii V I V I ii V I V I ii V I ii I ii ii V I
- Accords distincts (3) : I, V, ii
- `generic_unproven` par section : {"S1": [0], "S2": [0], "S3": [0], "S4": [0, 1]} (total 5/20)
- Diversité de patterns (plan) : montuno_mg_ostinato_md_variation, p7_2_3_gm42_superpose, p7_3_2_gm42_superpose, pr5_maracas_huit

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
| traits | skipped | 0.041 | None | None |
| plan | ok | 0.091 | 10.0 | True |
| symbolic | ok | 0.695 | 5.0 | True |
| reanalyse | skipped | 0.0 | None | None |
| facade | skipped | 0.058 | 60.0 | True |
| critique | ok | 0.299 | 30.0 | True |
| audio | ok | 3.241 | 20.0 | True |
| review | ok | 0.068 | None | None |

## Vérifications

- PASS `midi_type1` : type=1
- PASS `forme_nommee_relue` : keys=['introduction', 'theme-a', 'variation-b', 'retour-a']
- PASS `patterns_associes_par_section` : [{"drums": "p7_3_2_gm42_superpose", "piano": "montuno_mg_ostinato_md_variation"}, {"drums": "p7_2_3_gm42_superpose", "piano": "montuno_mg_ostinato_md_variation"}, {"drums": "pr5_maracas_huit", "piano": "montuno_mg_ostinato_md_variation"}, {"drums": "p7_3_2_gm42_superpose", "piano": "montuno_mg_ostinato_md_variation"}]
- PASS `clave_au_seuil` : 6/6 ratio=1.0
- PASS `montuno_au_seuil` : 16/16 ratio=1.0
- PASS `roles_percussion_distincts` : touches=[42, 70, 76]
- PASS `silences_totaux_par_section` : {"S1": {"mesure": 0, "sans_evenement": true}, "S2": {"mesure": 0, "sans_evenement": true}, "S3": {"mesure": 0, "sans_evenement": true}, "S4": {"mesure": 0, "sans_evenement": true}}
- PASS `canal9_sans_programme_melodique` : drums_prog=[] drums_canaux=[9] piano_canaux=[0]
- PASS `mix_sha_entree_egale_midi` : mix_entree=ad0c10a20f34f01cff9a6f45fe0ef2e75ad26ca71f70a9af79a17c388e427b7b midi=ad0c10a20f34f01cff9a6f45fe0ef2e75ad26ca71f70a9af79a17c388e427b7b
- PASS `backend_timidity_reel` : backend=midi-reel moteur=midi-reel-timidity
- PASS `wav_committe_est_le_mix` : mix_sha=299acd5714ddcda01d5f5dce9c6f3ec01b320d8c16f7731782fb1569af78b1a3 wav_committe=299acd5714ddcda01d5f5dce9c6f3ec01b320d8c16f7731782fb1569af78b1a3
- PASS `stems_hashes_publies` : stems=[('drums_1', 'converti'), ('piano_1', 'converti')]
- PASS `touches_midi_egales_generation` : generation=[42, 70, 76] midi=[42, 70, 76]

## Reproduction

```
timeout 600 python3 analysis/validation/r51_campaign_samba.py --verify-only
```
