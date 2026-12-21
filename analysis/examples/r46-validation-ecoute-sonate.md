# R46 — Validation d'acceptation : dossier d'écoute humaine (sonate, trio, pièce vocale)

Rejeu **lecture seule** de la campagne publiée (`analysis/validation/r46_validation_ecoute_sonate.py`) : aucun nouvel audio généré, aucun réseau, campagne non relancée. Chaque création confrontée est celle du parcours réel publié (plan → symbolique figuré → MIDI à programmes GM → conversion Timidity/SoundFont GM) ; aucun artefact numpy n'est présenté comme conversion MIDI — le moteur relu est `midi-reel-timidity` et le sha256 d'entrée du mix est identique au MIDI publié.

**Statut : proposed, en attente de verdict humain explicite.** Aucune acceptation musicale n'est revendiquée par la commande : l'acceptation de la sonate (et des variantes) vaut uniquement après verdict d'écoute humaine (`ListeningReview`) enregistré par le relecteur sur les fichiers déclarés ci-dessous. Tant que ce verdict n'est pas enregistré, tout concept annoncé non confirmé à l'écoute reste « à juger », jamais prouvé.

## Fichiers soumis à l'écoute humaine

| Fichier | Présent | sha256 | Octets | Durée WAV (s) |
|---|---|---|---:|---:|
| `analysis/examples/r46-sonate-violon-piano/sonate-violon-piano-mix.wav` | True | `975f90b1dda47baa…` | 34221724 | 194.0 |
| `analysis/examples/r46-sonate-violon-piano/sonate-violon-piano-violin.wav` | True | `d0873265626015a1…` | 34221724 | 194.0 |
| `analysis/examples/r46-sonate-violon-piano/sonate-violon-piano-piano.wav` | True | `1edcc0bf641ad587…` | 34221724 | 194.0 |
| `analysis/examples/r46-sonate-violon-piano/sonate-violon-piano.mid` | True | `143a68166d908baf…` | 9299 | — (MIDI) |
| `analysis/examples/r46-trio/trio-mix.wav` | True | `7cad78af62ee207a…` | 13053724 | 74.0 |
| `analysis/examples/r46-piece-vocale/piece-vocale-mix.wav` | True | `c99aa520e8b1a964…` | 6174124 | 35.0 |

Copies d'écoute des stems de la sonate : les fichiers aux noms `sonate-violon-piano-violin.wav` / `sonate-violon-piano-piano.wav` sont des copies octet-pour-octet des stems publiés `sonate-violon-piano_violin.wav` / `sonate-violon-piano_piano.wav` (sha256 identiques, vérifiés contre le run-report) ; aucun autre fichier audio n'a été créé par ce rejeu.

## sonate — proposed (96 créneaux, palier <60 nommé : False)

- Densité publiée : 1216 événements (squelette 384, figurés 832), par partie `{'piano_1': 864, 'violin_1': 352}`, onsets distincts 448, partition des durées ok=True ; figuration par section `{'S1': {'piano': 'plaque', 'violin': 'arpege'}, 'S2': {'piano': 'pulsation', 'violin': 'passage'}, 'S3': {'piano': 'arpege', 'violin': 'arpege'}}`.
- Programmes GM relus dans le MIDI publié : `{'piano_1': [0], 'violin_1': [40]}` (conformes au run-report : True). Moteur `midi-reel-timidity`, SoundFont sha256 `74594e8f4250680a…` (licence MIT).
- Conversions MIDI : stem:piano_1=converti 2.364 s/20.0 s; stem:violin_1=converti 2.11 s/20.0 s; mix=converti 2.948 s/20.0 s.
- Modulation : chaîne réévaluée confirmée=True étiquettes=['V7/II'] (source ['V7/ii']).
- Critique : `ok` ; écarts d'instanciation relus : `[]` ; motifs relus : `[]` (liste vide : aucun motif réalisé n'est confirmé par ce rejeu).

### Temps par étape vs budgets publiés du palier prouvé

| Étape | Statut | Temps (s) | Budget (s) | Dans le budget |
|---|---|---:|---:|---|
| intent | ok | 0.0 | None | None |
| traits | skipped | 0.004 | None | None |
| plan | ok | 0.1 | 10.0 | True |
| symbolic | ok | 11.39 | 16.0 | True |
| reanalyse | skipped | 0.0 | None | None |
| facade | skipped | 0.01 | 60.0 | True |
| critique | ok | 0.161 | 30.0 | True |
| audio | ok | 7.78 | 20.0 | True |
| review | ok | 0.185 | None | None |

Budgets publiés du palier : symbolique ≤ 16.0 s pour 96 créneaux, plan ≤ 10.0 s, critique ≤ 30.0 s, conversion MIDI ≤ 20.0 s par conversion, réanalyse séparée ≤ 60.0 s (ici `skipped`, non relancée — chantier séparé), LLM séparé : no_llm=True (Intent structuré) : aucun appel réseau ; timeout LLM publié 30 s/120 s hors symbolique si configuré. Tout dépassement serait nommé ici ; palier moindre que 60 créneaux nommé ci-dessus sans partiel promu.

### Table d'instanciation section par section — à confronter à l'écoute

| Section | Rôle | Créneaux | Remplissage | Patrons annoncés | Zones génériques | Cadence finale relue | Unités r47 annoncées (statut vocabulaire / concepts) |
|---|---|---:|---|---|---:|---|---|
| S1 `exposition` | exposition | 32 | `generic_unproven` | {'piano': 'plaque', 'violin': 'arpege'} | 32/32 | half | section_forme_retours_contrastes [prouve/annonce_sans_relecture_critique] concepts=['form.attack_block_order', 'form.contrasting_continuations', 'form.independent_returns']; accord_fonction_en_contexte [prouve/annonce_sans_relecture_critique] concepts=['harmony.functional_unit_candidate']; schema_predominant_dominante [prouve/annonce_sans_relecture_critique] concepts=['harmony.dominant_continuation', 'harmony.predominant_path']; phrase_hierarchie_harmonique [prouve/annonce_sans_relecture_critique] concepts=['form.harmonic_phrase_hierarchy']; cadence_schema_arrivee [prouve/annonce_sans_relecture_critique] concepts=['form.cadential_trajectory', 'harmony.cadential_anchor_alignment', 'harmony.cadential_arrival_shape', 'harmony.terminal_dominant_direction'] |
| S2 `developpement` | developpement | 32 | `generic_unproven` | {'piano': 'pulsation', 'violin': 'passage'} | 32/32 | None | section_forme_retours_contrastes [prouve/annonce_sans_relecture_critique] concepts=['form.attack_block_order', 'form.contrasting_continuations', 'form.independent_returns']; accord_fonction_en_contexte [prouve/annonce_sans_relecture_critique] concepts=['harmony.functional_unit_candidate']; schema_predominant_dominante [prouve/annonce_sans_relecture_critique] concepts=['harmony.dominant_continuation', 'harmony.predominant_path']; phrase_hierarchie_harmonique [prouve/annonce_sans_relecture_critique] concepts=['form.harmonic_phrase_hierarchy']; cadence_schema_arrivee [prouve/annonce_sans_relecture_critique] concepts=['form.cadential_trajectory', 'harmony.cadential_anchor_alignment', 'harmony.cadential_arrival_shape', 'harmony.terminal_dominant_direction']; region_tonale_installation_pivot [prouve/annonce_sans_relecture_critique] concepts=['harmony.diatonic_pivot', 'harmony.modulation', 'harmony.tonal_installation_evidence', 'harmony.tonicization']; motif_transformation_ordonnee [prouve/annonce_sans_relecture_critique] concepts=['motif.direct_pitch_transposition', 'motif.ordered_rewriting', 'motif.piecewise_transformations', 'motif.prefix_variation'] |
| S3 `reexposition` | reprise | 32 | `generic_unproven` | {'piano': 'arpege', 'violin': 'arpege'} | 32/32 | authentic | section_forme_retours_contrastes [prouve/annonce_sans_relecture_critique] concepts=['form.attack_block_order', 'form.contrasting_continuations', 'form.independent_returns']; accord_fonction_en_contexte [prouve/annonce_sans_relecture_critique] concepts=['harmony.functional_unit_candidate']; schema_predominant_dominante [prouve/annonce_sans_relecture_critique] concepts=['harmony.dominant_continuation', 'harmony.predominant_path']; phrase_hierarchie_harmonique [prouve/annonce_sans_relecture_critique] concepts=['form.harmonic_phrase_hierarchy']; cadence_schema_arrivee [prouve/annonce_sans_relecture_critique] concepts=['form.cadential_trajectory', 'harmony.cadential_anchor_alignment', 'harmony.cadential_arrival_shape', 'harmony.terminal_dominant_direction']; motif_reprise_exacte [prouve/annonce_sans_relecture_critique] concepts=['motif.exact_recurrence'] |

Cadences relues par section (à juger à l'écoute aux articulations) : S1=@4:plagal/ii-I,@8:plagal/ii-I,@12:plagal/ii-I,@16:plagal/ii-I,@20:plagal/ii-I,@24:plagal/ii-I,@28:plagal/ii-I,@31:half/I-V; S2=@4:plagal/ii-I,@8:plagal/ii-I,@12:plagal/ii-I,@16:plagal/ii-I,@20:plagal/ii-I,@24:plagal/ii-I,@28:plagal/ii-I; S3=@4:plagal/ii-I,@8:plagal/ii-I,@12:plagal/ii-I,@16:plagal/ii-I,@20:plagal/ii-I,@24:plagal/ii-I,@28:plagal/ii-I,@31:authentic/V-I.

Écart nommé avant écoute : le remplissage intérieur est `generic_unproven` sur la totalité des créneaux de chaque section et les unités sont relues en statut `annonce_sans_relecture_critique` ; les motifs relus sont vides alors que des unités de motif sont annoncées. Tout concept ainsi annoncé mais non identifiable à l'écoute, et toute zone générique/en hypothèse, doit être nommé au verdict plutôt que compté comme langage prouvé.

## trio — proposed (36 créneaux, palier <60 nommé : True)

- Densité publiée : 348 événements (squelette 144, figurés 204), par partie `{'cello_1': 36, 'piano_1': 216, 'violin_1': 96}`, onsets distincts 132, partition des durées ok=True ; figuration par section `{'S1': {'cello': 'none', 'piano': 'plaque', 'violin': 'none'}, 'S2': {'cello': 'none', 'piano': 'pulsation', 'violin': 'passage'}, 'S3': {'cello': 'none', 'piano': 'arpege', 'violin': 'arpege'}}`.
- Programmes GM relus dans le MIDI publié : `{'cello_1': [42], 'piano_1': [0], 'violin_1': [40]}` (conformes au run-report : True). Moteur `midi-reel-timidity`, SoundFont sha256 `74594e8f4250680a…` (licence MIT).
- Conversions MIDI : stem:cello_1=converti 0.685 s/20.0 s; stem:piano_1=converti 0.835 s/20.0 s; stem:violin_1=converti 0.847 s/20.0 s; mix=converti 1.242 s/20.0 s.
- Critique : `ok` ; écarts d'instanciation relus : `[]` ; motifs relus : `[]` (liste vide : aucun motif réalisé n'est confirmé par ce rejeu).

### Temps par étape vs budgets publiés du palier prouvé

| Étape | Statut | Temps (s) | Budget (s) | Dans le budget |
|---|---|---:|---:|---|
| intent | ok | 0.0 | None | None |
| traits | skipped | 0.003 | None | None |
| plan | ok | 0.018 | 10.0 | True |
| symbolic | ok | 1.053 | 5.0 | True |
| reanalyse | skipped | 0.0 | None | None |
| facade | skipped | 0.01 | 60.0 | True |
| critique | ok | 0.103 | 30.0 | True |
| audio | ok | 3.903 | 20.0 | True |
| review | ok | 0.084 | None | None |

Budgets publiés du palier : symbolique ≤ 5.0 s pour 36 créneaux, plan ≤ 10.0 s, critique ≤ 30.0 s, conversion MIDI ≤ 20.0 s par conversion, réanalyse séparée ≤ 60.0 s (ici `skipped`, non relancée — chantier séparé), LLM séparé : no_llm=True (Intent structuré) : aucun appel réseau ; timeout LLM publié 30 s/120 s hors symbolique si configuré. Tout dépassement serait nommé ici ; palier moindre que 60 créneaux nommé ci-dessus sans partiel promu.

### Table d'instanciation section par section — à confronter à l'écoute

| Section | Rôle | Créneaux | Remplissage | Patrons annoncés | Zones génériques | Cadence finale relue | Unités r47 annoncées (statut vocabulaire / concepts) |
|---|---|---:|---|---|---:|---|---|
| S1 `A` | exposition | 12 | `generic_unproven` | {'cello': 'none', 'piano': 'plaque', 'violin': 'none'} | 12/12 | half | section_forme_retours_contrastes [prouve/annonce_sans_relecture_critique] concepts=['form.attack_block_order', 'form.contrasting_continuations', 'form.independent_returns']; accord_fonction_en_contexte [prouve/annonce_sans_relecture_critique] concepts=['harmony.functional_unit_candidate']; schema_predominant_dominante [prouve/annonce_sans_relecture_critique] concepts=['harmony.dominant_continuation', 'harmony.predominant_path']; phrase_hierarchie_harmonique [prouve/annonce_sans_relecture_critique] concepts=['form.harmonic_phrase_hierarchy']; cadence_schema_arrivee [prouve/annonce_sans_relecture_critique] concepts=['form.cadential_trajectory', 'harmony.cadential_anchor_alignment', 'harmony.cadential_arrival_shape', 'harmony.terminal_dominant_direction'] |
| S2 `B` | developpement | 12 | `generic_unproven` | {'cello': 'none', 'piano': 'pulsation', 'violin': 'passage'} | 12/12 | None | section_forme_retours_contrastes [prouve/annonce_sans_relecture_critique] concepts=['form.attack_block_order', 'form.contrasting_continuations', 'form.independent_returns']; accord_fonction_en_contexte [prouve/annonce_sans_relecture_critique] concepts=['harmony.functional_unit_candidate']; schema_predominant_dominante [prouve/annonce_sans_relecture_critique] concepts=['harmony.dominant_continuation', 'harmony.predominant_path']; phrase_hierarchie_harmonique [prouve/annonce_sans_relecture_critique] concepts=['form.harmonic_phrase_hierarchy']; cadence_schema_arrivee [prouve/annonce_sans_relecture_critique] concepts=['form.cadential_trajectory', 'harmony.cadential_anchor_alignment', 'harmony.cadential_arrival_shape', 'harmony.terminal_dominant_direction']; region_tonale_installation_pivot [prouve/annonce_sans_relecture_critique] concepts=['harmony.diatonic_pivot', 'harmony.modulation', 'harmony.tonal_installation_evidence', 'harmony.tonicization']; motif_transformation_ordonnee [prouve/annonce_sans_relecture_critique] concepts=['motif.direct_pitch_transposition', 'motif.ordered_rewriting', 'motif.piecewise_transformations', 'motif.prefix_variation'] |
| S3 `A` | reprise | 12 | `generic_unproven` | {'cello': 'none', 'piano': 'arpege', 'violin': 'arpege'} | 12/12 | authentic | section_forme_retours_contrastes [prouve/annonce_sans_relecture_critique] concepts=['form.attack_block_order', 'form.contrasting_continuations', 'form.independent_returns']; accord_fonction_en_contexte [prouve/annonce_sans_relecture_critique] concepts=['harmony.functional_unit_candidate']; schema_predominant_dominante [prouve/annonce_sans_relecture_critique] concepts=['harmony.dominant_continuation', 'harmony.predominant_path']; phrase_hierarchie_harmonique [prouve/annonce_sans_relecture_critique] concepts=['form.harmonic_phrase_hierarchy']; cadence_schema_arrivee [prouve/annonce_sans_relecture_critique] concepts=['form.cadential_trajectory', 'harmony.cadential_anchor_alignment', 'harmony.cadential_arrival_shape', 'harmony.terminal_dominant_direction']; motif_reprise_exacte [prouve/annonce_sans_relecture_critique] concepts=['motif.exact_recurrence'] |

Cadences relues par section (à juger à l'écoute aux articulations) : S1=@4:plagal/ii-I,@8:plagal/ii-I,@11:half/I-V; S2=@4:plagal/ii-I,@8:plagal/ii-I; S3=@4:plagal/ii-I,@8:plagal/ii-I,@11:authentic/V-I.

Écart nommé avant écoute : le remplissage intérieur est `generic_unproven` sur la totalité des créneaux de chaque section et les unités sont relues en statut `annonce_sans_relecture_critique` ; les motifs relus sont vides alors que des unités de motif sont annoncées. Tout concept ainsi annoncé mais non identifiable à l'écoute, et toute zone générique/en hypothèse, doit être nommé au verdict plutôt que compté comme langage prouvé.

## vocale — proposed (16 créneaux, palier <60 nommé : True)

- Densité publiée : 64 événements (squelette 64, figurés 0), par partie `{'voice_alto_1': 16, 'voice_bass_1': 16, 'voice_soprano_1': 16, 'voice_tenor_1': 16}`, onsets distincts 16, partition des durées ok=True ; figuration par section `{'S1': {'voice_alto': 'none', 'voice_bass': 'none', 'voice_soprano': 'none', 'voice_tenor': 'none'}, 'S2': {'voice_alto': 'none', 'voice_bass': 'none', 'voice_soprano': 'none', 'voice_tenor': 'none'}}`.
- Programmes GM relus dans le MIDI publié : `{'voice_alto_1': [52], 'voice_bass_1': [52], 'voice_soprano_1': [52], 'voice_tenor_1': [52]}` (conformes au run-report : True). Moteur `midi-reel-timidity`, SoundFont sha256 `74594e8f4250680a…` (licence MIT).
- Conversions MIDI : stem:voice_alto_1=converti 0.347 s/20.0 s; stem:voice_bass_1=converti 0.354 s/20.0 s; stem:voice_soprano_1=converti 0.335 s/20.0 s; stem:voice_tenor_1=converti 0.36 s/20.0 s; mix=converti 0.522 s/20.0 s.
- Critique : `ok` ; écarts d'instanciation relus : `[]` ; motifs relus : `[]` (liste vide : aucun motif réalisé n'est confirmé par ce rejeu).

### Temps par étape vs budgets publiés du palier prouvé

| Étape | Statut | Temps (s) | Budget (s) | Dans le budget |
|---|---|---:|---:|---|
| intent | ok | 0.0 | None | None |
| traits | skipped | 0.003 | None | None |
| plan | ok | 0.015 | 10.0 | True |
| symbolic | ok | 0.278 | 2.0 | True |
| reanalyse | skipped | 0.0 | None | None |
| facade | skipped | 0.01 | 60.0 | True |
| critique | ok | 0.059 | 30.0 | True |
| audio | ok | 2.164 | 20.0 | True |
| review | ok | 0.055 | None | None |

Budgets publiés du palier : symbolique ≤ 2.0 s pour 16 créneaux, plan ≤ 10.0 s, critique ≤ 30.0 s, conversion MIDI ≤ 20.0 s par conversion, réanalyse séparée ≤ 60.0 s (ici `skipped`, non relancée — chantier séparé), LLM séparé : no_llm=True (Intent structuré) : aucun appel réseau ; timeout LLM publié 30 s/120 s hors symbolique si configuré. Tout dépassement serait nommé ici ; palier moindre que 60 créneaux nommé ci-dessus sans partiel promu.

### Table d'instanciation section par section — à confronter à l'écoute

| Section | Rôle | Créneaux | Remplissage | Patrons annoncés | Zones génériques | Cadence finale relue | Unités r47 annoncées (statut vocabulaire / concepts) |
|---|---|---:|---|---|---:|---|---|
| S1 `A` | exposition | 8 | `generic_unproven` | {'voice_alto': 'none', 'voice_bass': 'none', 'voice_soprano': 'none', 'voice_tenor': 'none'} | 8/8 | half | section_forme_retours_contrastes [prouve/annonce_sans_relecture_critique] concepts=['form.attack_block_order', 'form.contrasting_continuations', 'form.independent_returns']; accord_fonction_en_contexte [prouve/annonce_sans_relecture_critique] concepts=['harmony.functional_unit_candidate']; schema_predominant_dominante [prouve/annonce_sans_relecture_critique] concepts=['harmony.dominant_continuation', 'harmony.predominant_path']; phrase_hierarchie_harmonique [prouve/annonce_sans_relecture_critique] concepts=['form.harmonic_phrase_hierarchy']; cadence_schema_arrivee [prouve/annonce_sans_relecture_critique] concepts=['form.cadential_trajectory', 'harmony.cadential_anchor_alignment', 'harmony.cadential_arrival_shape', 'harmony.terminal_dominant_direction'] |
| S2 `B` | developpement | 8 | `generic_unproven` | {'voice_alto': 'none', 'voice_bass': 'none', 'voice_soprano': 'none', 'voice_tenor': 'none'} | 8/8 | authentic | section_forme_retours_contrastes [prouve/annonce_sans_relecture_critique] concepts=['form.attack_block_order', 'form.contrasting_continuations', 'form.independent_returns']; accord_fonction_en_contexte [prouve/annonce_sans_relecture_critique] concepts=['harmony.functional_unit_candidate']; schema_predominant_dominante [prouve/annonce_sans_relecture_critique] concepts=['harmony.dominant_continuation', 'harmony.predominant_path']; phrase_hierarchie_harmonique [prouve/annonce_sans_relecture_critique] concepts=['form.harmonic_phrase_hierarchy']; cadence_schema_arrivee [prouve/annonce_sans_relecture_critique] concepts=['form.cadential_trajectory', 'harmony.cadential_anchor_alignment', 'harmony.cadential_arrival_shape', 'harmony.terminal_dominant_direction']; region_tonale_installation_pivot [prouve/annonce_sans_relecture_critique] concepts=['harmony.diatonic_pivot', 'harmony.modulation', 'harmony.tonal_installation_evidence', 'harmony.tonicization']; motif_transformation_ordonnee [prouve/annonce_sans_relecture_critique] concepts=['motif.direct_pitch_transposition', 'motif.ordered_rewriting', 'motif.piecewise_transformations', 'motif.prefix_variation'] |

Cadences relues par section (à juger à l'écoute aux articulations) : S1=@4:plagal/ii-I,@7:half/I-V; S2=@4:plagal/ii-I,@7:authentic/V-I.

Écart nommé avant écoute : le remplissage intérieur est `generic_unproven` sur la totalité des créneaux de chaque section et les unités sont relues en statut `annonce_sans_relecture_critique` ; les motifs relus sont vides alors que des unités de motif sont annoncées. Tout concept ainsi annoncé mais non identifiable à l'écoute, et toute zone générique/en hypothèse, doit être nommé au verdict plutôt que compté comme langage prouvé.

## Refus publiés par la campagne (contre-cas, aucun WAV promu)

- `moteur_absent_simule` : {"status": "echec", "motif": "moteur_midi_absent:timidity+fluidsynth", "wall_seconds": 0.384, "exit_code": 0, "stderr_tail": "", "aucun_wav": true, "mix_statut": "echec"}
- `plan_123_creaneaux` : {"run_status": "failed", "error": "symbolic_refused_over_limit: plan de 123 créneaux > 120 créneaux budgétés (≤16: ≤2,0 s ; 17-32: ≤5,0 s ; 33-64: ≤5,0 s ; 65-120: ≤16,0 s) ; refus explicite, aucun artefact promu, aucune attente non bornée ; hors budget nommés : réanalyse ≤60 s, audio, réseau LLM", "midi_present": false, "wav_present": false, "wall_seconds": 0.45}
- `sans_programme_gm` : {"run_status": "failed", "audio_status": "failed", "audio_detail": "piste_sans_evenement: aucun evenement note dans cette piste relue dans le MIDI d'entree", "gm_refus_dans_pertes_midi": true, "wav_present": false}

## Critères du verdict d'écoute (ListeningReview, à enregistrer par le relecteur)

- **identite_timbres** — Identite des timbres : dans le mix converti de la sonate, le violon se distingue nettement du piano (programmes GM differents, aucun oscillateur generique unique) ; les stems separes confirment l'identite de chaque partie. → verdict : `à juger à l'écoute` (non rempli par la commande).
- **densite_figuration** — Densite et figuration audibles : la ligne de violon est continue et subdivisee (pas de bloc homorythmique), le piano alterne les patrons declares par section ; la longueur entendue correspond aux creneaux/evenements publies. → verdict : `à juger à l'écoute` (non rempli par la commande).
- **forme_cadences** — Forme et cadences audibles : exposition, developpement et reexposition identifiables a l'ecoute, modulation et cadences aux articulations audibles ; trio et piece vocale distinguables par leurs instrumentations declarees. → verdict : `à juger à l'écoute` (non rempli par la commande).
- **temps_budgets_limites** — Temps et budgets publies conformes aux run-reports joints ; tout reste non prouve (palier moindre, idiomatisme limite au GM, moteur absent ailleurs) est nomme et juge comme limite, jamais comme succes. → verdict : `à juger à l'écoute` (non rempli par la commande).
- **identifiabilite_concepts** — Identifiabilite des concepts du vocabulaire : les motifs, schemas de cadence aux articulations formelles et patrons de figuration annonces dans la table d'instanciation section par section sont identifiables a l'ecoute ; tout concept annonce non identifiable, ou zone declaree generique/en hypothese dans la table, est nomme au verdict plutot que compte comme langage prouve. → verdict : `à juger à l'écoute` (non rempli par la commande).

## Gabarit de verdict (vide — à remplir par le relecteur uniquement)

- Relecteur : 
- Date d'écoute : 
- Fichiers effectivement écoutés (chemins + sha256 ci-dessus) : 
- Verdict global sur la sonate : `acceptée / refusée / acceptée avec limites nommées` : 
- Verdict par critère (identité des timbres, densité/figuration, forme/cadences, temps/budgets et limites, identifiabilité des concepts) : 
- Concepts annoncés non identifiables à l'écoute (nommés un par un, section par section) : 
- Zones generic_unproven / hypothèse jugées comme limites (pas comme succès) : 

## Limites restantes nommées

- Seule la sonate (96 créneaux) est dans le palier long prouvé (65–120 créneaux ≤16 s) ; le trio (36) et la pièce vocale (16) sont nommés comme paliers moindres que 60 créneaux, sans partiel promu en longueur prouvée.
- Réanalyse complète non relancée dans ce rejeu (`skipped`) : la relecture est la critique de la réalisation et la relecture indépendante du MIDI/WAV publiés.
- Idiomatisme limité à la table GM unique (programmes relus) : aucun doigté ni écriture instrumentale réelle n'est prouvé ; un moteur MIDI absent ailleurs est un échec nommé sans WAV (contre-cas publiés ci-dessus).
- Pièce vocale : patrons `none` partout (homorythmique par défaut), aucune figuration à juger au-delà du squelette.

Rejeu lecture seule : OK (37/37 confrontations conformes). Ce résultat technique ne vaut pas acceptation musicale.

JSON machine joint : `r46-validation-ecoute-sonate.json`.
