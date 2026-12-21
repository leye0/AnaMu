# R48 — Validation d'acceptation : écoute humaine via le vocabulaire

Rejeu **lecture seule** de la campagne r48 publiée (`analysis/validation/r48_validation_ecoute_vocabulaire.py`) : aucun nouvel audio généré, aucun réseau, campagne non relancée. Chaque pièce confrontée est celle produite via le vocabulaire consommé par défaut (commit `61990dd3`, aucun `vocabulary=` explicite : plan → symbolique figuré → MIDI à programmes GM → conversion Timidity/SoundFont GM) ; le moteur relu est `midi-reel-timidity` et le sha256 d'entrée du mix est identique au MIDI publié.

**Statut : proposed, en attente de verdict humain explicite.** Aucune acceptation musicale n'est revendiquée par la commande : l'acceptation de la sonate et de la variation vaut uniquement après verdict d'écoute humaine (`ListeningReview`) enregistré par le relecteur sur les fichiers déclarés ci-dessous. Tant que ce verdict n'est pas enregistré, tout concept annoncé non confirmé à l'écoute reste « à juger », jamais prouvé.

## Fichiers soumis à l'écoute humaine

| Fichier | Présent | sha256 | Octets | Durée WAV (s) |
|---|---|---|---:|---:|
| `analysis/examples/r48-via-vocabulaire/sonate-violon-piano-mix.wav` | True | `943e59e0a7ac8a0f…` | 34221724 | 194.000454 |
| `analysis/examples/r48-via-vocabulaire/variation-trio-mix.wav` | True | `8866a0b3cc09fa86…` | 13053724 | 74.000454 |
| `analysis/examples/r48-via-vocabulaire/campagne.md` | True | `2cfe7b78bd089842…` | 17764 | — (non-WAV) |
| `analysis/examples/r48-via-vocabulaire/sonate-violon-piano.mid` | True | `a0b09baeafbe81ff…` | 9299 | — (non-WAV) |
| `analysis/examples/r48-via-vocabulaire/variation-trio.mid` | True | `f6194dcb985b9314…` | 2925 | — (non-WAV) |

Les stems publiés (`*_piano_1.wav`, `*_violin_1.wav`, `*_cello_1.wav`) dans le même dossier servent à l'identité des timbres par partie ; leurs sha256 sont vérifiés contre les run-reports ci-dessous.

## sonate — proposed (96 créneaux, palier <60 nommé : False)

- Densité publiée : 1216 événements (squelette 384, figurés 832), par partie `{'piano_1': 864, 'violin_1': 352}`, onsets distincts 448, partition des durées ok=True ; figuration par section `{'S1': {'piano': 'plaque', 'violin': 'arpege'}, 'S2': {'piano': 'pulsation', 'violin': 'passage'}, 'S3': {'piano': 'arpege', 'violin': 'arpege'}}`.
- Programmes GM relus indépendamment dans le MIDI publié : `{'piano_1': [0], 'violin_1': [40]}` (conformes au run-report : True). Moteur `midi-reel-timidity`, SoundFont `/usr/share/sounds/sf2/FluidR3_GM.sf2` (licence MIT).
- Durées : WAV mix 194.000454 s ; MIDI relu 192.0 s au tempo par défaut du lecteur (aucun `set_tempo` déclaré : []) ; écart WAV−MIDI 2.000454 s (queue de conversion publiée) ; tempo_bpm au plan = `None` (non déclaré, nommé).
- Conversions MIDI : stem:piano_1=converti 2.429 s/20.0 s; stem:violin_1=converti 1.801 s/20.0 s; mix=converti 2.975 s/20.0 s.
- Modulation : confirmée=True étiquettes=['V7/II'] (source ['V7/ii']).
- Critique : `ok` ; écarts d'instanciation relus : `[]` ; motifs relus : `None` (vide/None : aucun motif réalisé n'est confirmé par ce rejeu — écart nommé ci-dessous, à juger au verdict).

### Temps par étape vs budgets publiés

| Étape | Statut | Temps (s) | Budget (s) | Dans le budget |
|---|---|---:|---:|---|
| intent | ok | 0.0 | None | None |
| traits | skipped | 0.004 | None | None |
| plan | ok | 0.12 | 10.0 | True |
| symbolic | ok | 8.437 | 16.0 | True |
| reanalyse | skipped | 0.0 | None | None |
| facade | skipped | 0.01 | 60.0 | True |
| critique | ok | 0.169 | 30.0 | True |
| audio | ok | 7.582 | 20.0 | True |
| review | ok | 0.191 | None | None |

Budgets publiés : symbolique ≤ 16.0 s pour 96 créneaux, plan ≤ 10.0 s, critique ≤ 30.0 s, conversion MIDI ≤ 20.0 s par conversion, réanalyse séparée ≤ 60.0 s (ici `skipped`, non relancée). Tout dépassement serait nommé ; palier moindre que 60 créneaux nommé ci-dessus sans partiel promu.

### Table d'instanciation_hv section par section — à confronter à l'écoute

| Section | Rôle | Créneaux | Remplissage | Patrons par couche | Slots génériques | Cadence finale relue | Unités pilotantes | Zones hv non prouvées |
|---|---|---:|---|---|---:|---|---|---|
| S1 `exposition` | exposition | 32 | `mixte_29_generic_unproven` | piano:plaque[prouve]; violin:arpege[prouve] | 29/32 | half | ['cadence_schema_arrivee', 'schema_predominant_dominante'] pos=[29, 30, 31] | ligne=generic_unproven; motif=generic_unproven; section_forme=generic_unproven; oeuvre=declare_only |
| S2 `developpement` | developpement | 32 | `mixte_29_generic_unproven` | piano:pulsation[prouve]; violin:passage[prouve] | 29/32 | None | ['cadence_schema_arrivee', 'schema_predominant_dominante'] pos=[29, 30, 31] | evenement=generic_unproven; sonorite=generic_unproven; motif=generic_unproven; section_forme=generic_unproven; oeuvre=declare_only |
| S3 `reexposition` | reprise | 32 | `mixte_27_generic_unproven` | piano:arpege[prouve]; violin:arpege[prouve] | 27/32 | authentic | ['cadence_schema_arrivee', 'schema_predominant_dominante'] pos=[27, 28, 29, 30, 31] | ligne=generic_unproven; motif=generic_unproven; section_forme=generic_unproven; oeuvre=declare_only; texture=generic_unproven |

Cadences relues par section (à juger à l'écoute aux articulations) : S1=@2:plagal/ii-I,@4:plagal/ii-I,@6:plagal/ii-I,@8:plagal/ii-I,@10:plagal/ii-I,@12:plagal/ii-I,@14:plagal/ii-I,@16:plagal/ii-I,@18:plagal/ii-I,@20:plagal/ii-I,@22:plagal/ii-I,@24:plagal/ii-I,@26:plagal/ii-I,@28:plagal/ii-I,@31:half/V-V; S2=@2:plagal/ii-I,@4:plagal/ii-I,@6:plagal/ii-I,@8:plagal/ii-I,@10:plagal/ii-I,@12:plagal/ii-I,@14:plagal/ii-I,@16:plagal/ii-I,@18:plagal/ii-I,@20:plagal/ii-I,@22:plagal/ii-I,@24:plagal/ii-I,@26:plagal/ii-I,@28:plagal/ii-I; S3=@2:plagal/ii-I,@4:plagal/ii-I,@6:plagal/ii-I,@8:plagal/ii-I,@10:plagal/ii-I,@12:plagal/ii-I,@14:plagal/ii-I,@16:plagal/ii-I,@18:plagal/ii-I,@20:plagal/ii-I,@22:plagal/ii-I,@24:plagal/ii-I,@26:plagal/ii-I,@31:authentic/V-I.

## trio — proposed (36 créneaux, palier <60 nommé : True)

- Densité publiée : 348 événements (squelette 144, figurés 204), par partie `{'cello_1': 36, 'piano_1': 216, 'violin_1': 96}`, onsets distincts 132, partition des durées ok=True ; figuration par section `{'S1': {'cello': 'none', 'piano': 'plaque', 'violin': 'none'}, 'S2': {'cello': 'none', 'piano': 'pulsation', 'violin': 'passage'}, 'S3': {'cello': 'none', 'piano': 'arpege', 'violin': 'arpege'}}`.
- Programmes GM relus indépendamment dans le MIDI publié : `{'cello_1': [42], 'piano_1': [0], 'violin_1': [40]}` (conformes au run-report : True). Moteur `midi-reel-timidity`, SoundFont `/usr/share/sounds/sf2/FluidR3_GM.sf2` (licence MIT).
- Durées : WAV mix 74.000454 s ; MIDI relu 72.0 s au tempo par défaut du lecteur (aucun `set_tempo` déclaré : []) ; écart WAV−MIDI 2.000454 s (queue de conversion publiée) ; tempo_bpm au plan = `None` (non déclaré, nommé).
- Conversions MIDI : stem:cello_1=converti 0.647 s/20.0 s; stem:piano_1=converti 0.826 s/20.0 s; stem:violin_1=converti 0.815 s/20.0 s; mix=converti 1.172 s/20.0 s.
- Critique : `ok` ; écarts d'instanciation relus : `[]` ; motifs relus : `None` (vide/None : aucun motif réalisé n'est confirmé par ce rejeu — écart nommé ci-dessous, à juger au verdict).

### Temps par étape vs budgets publiés

| Étape | Statut | Temps (s) | Budget (s) | Dans le budget |
|---|---|---:|---:|---|
| intent | ok | 0.0 | None | None |
| traits | skipped | 0.003 | None | None |
| plan | ok | 0.036 | 10.0 | True |
| symbolic | ok | 0.786 | 5.0 | True |
| reanalyse | skipped | 0.0 | None | None |
| facade | skipped | 0.009 | 60.0 | True |
| critique | ok | 0.103 | 30.0 | True |
| audio | ok | 3.749 | 20.0 | True |
| review | ok | 0.091 | None | None |

Budgets publiés : symbolique ≤ 5.0 s pour 36 créneaux, plan ≤ 10.0 s, critique ≤ 30.0 s, conversion MIDI ≤ 20.0 s par conversion, réanalyse séparée ≤ 60.0 s (ici `skipped`, non relancée). Tout dépassement serait nommé ; palier moindre que 60 créneaux nommé ci-dessus sans partiel promu.

### Table d'instanciation_hv section par section — à confronter à l'écoute

| Section | Rôle | Créneaux | Remplissage | Patrons par couche | Slots génériques | Cadence finale relue | Unités pilotantes | Zones hv non prouvées |
|---|---|---:|---|---|---:|---|---|---|
| S1 `A` | exposition | 12 | `mixte_9_generic_unproven` | cello:none[prouve]; piano:plaque[prouve]; violin:none[prouve] | 9/12 | half | ['cadence_schema_arrivee', 'schema_predominant_dominante'] pos=[9, 10, 11] | evenement=generic_unproven; ligne=generic_unproven; motif=generic_unproven; section_forme=generic_unproven; oeuvre=declare_only |
| S2 `B` | developpement | 12 | `mixte_9_generic_unproven` | cello:none[prouve]; piano:pulsation[prouve]; violin:passage[prouve] | 9/12 | None | ['cadence_schema_arrivee', 'schema_predominant_dominante'] pos=[9, 10, 11] | evenement=generic_unproven; sonorite=generic_unproven; motif=generic_unproven; section_forme=generic_unproven; oeuvre=declare_only |
| S3 `A` | reprise | 12 | `mixte_7_generic_unproven` | cello:none[prouve]; piano:arpege[prouve]; violin:arpege[prouve] | 7/12 | authentic | ['cadence_schema_arrivee', 'schema_predominant_dominante'] pos=[7, 8, 9, 10, 11] | ligne=generic_unproven; motif=generic_unproven; section_forme=generic_unproven; oeuvre=declare_only; texture=generic_unproven |

Cadences relues par section (à juger à l'écoute aux articulations) : S1=@2:plagal/ii-I,@4:plagal/ii-I,@6:plagal/ii-I,@8:plagal/ii-I,@11:half/V-V; S2=@2:plagal/ii-I,@4:plagal/ii-I,@6:plagal/ii-I,@8:plagal/ii-I; S3=@2:plagal/ii-I,@4:plagal/ii-I,@6:plagal/ii-I,@11:authentic/V-I.

## Avant/après vs benchmark r48 figé (commit d02b2c02)

```json
{"benchmark_source": "commit d02b2c02 (benchmark figé avant branchement)", "r48_via_defaut_sonate96": {"generic_share": 0.8854, "generic_slots": 85, "slots": 96, "events_per_slot": 12.6667, "figuration": {"events_by_pattern": {"arpege": 640, "passage": 96, "plaque": 96, "pulsation": 384}, "figured_events": 832, "patterns_distincts": ["arpege", "passage", "plaque", "pulsation"]}, "program_changes_midi_livre": [{"track": 0, "channel": 0, "program": 0}, {"track": 1, "channel": 1, "program": 40}], "pilot_units": ["cadence_schema_arrivee", "schema_predominant_dominante"]}, "avant_defaut_fige": {"generic_share": 1.0, "generic_slots": 96, "slots": 96, "events_per_slot": 12.6667, "figuration": {"events_by_pattern": {"arpege": 640, "passage": 96, "plaque": 96, "pulsation": 384}, "figured_events": 832, "patterns_distincts": ["arpege", "passage", "plaque", "pulsation"]}, "program_changes": [{"track": 0, "channel": 0, "program": 0}, {"track": 1, "channel": 1, "program": 40}], "vocabulary_status": "not_loaded"}, "avant_explicite_fige": {"generic_share": 0.0, "generic_slots": 0, "slots": 96, "events_per_slot": 12.6667, "figuration": {"events_by_pattern": {"arpege": 640, "passage": 96, "plaque": 96, "pulsation": 384}, "figured_events": 832, "patterns_distincts": ["arpege", "passage", "plaque", "pulsation"]}, "program_changes": [{"track": 0, "channel": 0, "program": 0}, {"track": 1, "channel": 1, "program": 40}], "vocabulary_status": "loaded"}}
```

## Refus publiés par la campagne (contre-cas, aucun WAV promu)

- `moteur_absent_simule` : {"status": "echec", "motif": "moteur_midi_absent:timidity+fluidsynth", "wall_seconds": 0.436, "exit_code": 0, "stderr_tail": "", "aucun_wav": true, "moteur": null}
- `plan_123_creaneaux` : {"run_status": "failed", "error": "symbolic_refused_over_limit: plan de 123 créneaux > 120 créneaux budgétés (≤16: ≤2,0 s ; 17-32: ≤5,0 s ; 33-64: ≤5,0 s ; 65-120: ≤16,0 s) ; refus explicite, aucun artefact promu, aucune attente non bornée ; hors budget nommés : réanalyse ≤60 s, audio, réseau LLM", "midi_present": false, "wav_present": false, "wall_seconds": 0.528}

## Écarts nommés avant écoute (à confronter au verdict, jamais maquillés)

- sonate : motifs relus vides (None) alors que le critère motifs/transformations est annoncé — niveau hv motif=generic_unproven sur toutes les sections ; tout motif annoncé non identifiable doit être nommé au verdict.
- sonate S1 : remplissage mixte_29_generic_unproven (29/32 slots génériques), zones hv non prouvées [('ligne', 'generic_unproven'), ('motif', 'generic_unproven'), ('section_forme', 'generic_unproven'), ('oeuvre', 'declare_only')] ; cadence finale relue=half ; patrons {'piano': {'pattern': 'plaque', 'statut': 'prouve'}, 'violin': {'pattern': 'arpege', 'statut': 'prouve'}}.
- sonate S2 : remplissage mixte_29_generic_unproven (29/32 slots génériques), zones hv non prouvées [('evenement', 'generic_unproven'), ('sonorite', 'generic_unproven'), ('motif', 'generic_unproven'), ('section_forme', 'generic_unproven'), ('oeuvre', 'declare_only')] ; cadence finale relue=None ; patrons {'piano': {'pattern': 'pulsation', 'statut': 'prouve'}, 'violin': {'pattern': 'passage', 'statut': 'prouve'}}.
- sonate S3 : remplissage mixte_27_generic_unproven (27/32 slots génériques), zones hv non prouvées [('ligne', 'generic_unproven'), ('motif', 'generic_unproven'), ('section_forme', 'generic_unproven'), ('oeuvre', 'declare_only'), ('texture', 'generic_unproven')] ; cadence finale relue=authentic ; patrons {'piano': {'pattern': 'arpege', 'statut': 'prouve'}, 'violin': {'pattern': 'arpege', 'statut': 'prouve'}}.
- sonate : tempo_bpm=None au plan et aucun set_tempo au MIDI relu ; la cohérence de durée est constatée au tempo par défaut du lecteur MIDI (500000 µs/noire), pas à un tempo de demande déclaré.
- sonate : instanciation.motifs=None (aucun motif réalisé confirmé par ce rejeu).
- trio : motifs relus vides (None) alors que le critère motifs/transformations est annoncé — niveau hv motif=generic_unproven sur toutes les sections ; tout motif annoncé non identifiable doit être nommé au verdict.
- trio S1 : remplissage mixte_9_generic_unproven (9/12 slots génériques), zones hv non prouvées [('evenement', 'generic_unproven'), ('ligne', 'generic_unproven'), ('motif', 'generic_unproven'), ('section_forme', 'generic_unproven'), ('oeuvre', 'declare_only')] ; cadence finale relue=half ; patrons {'cello': {'pattern': 'none', 'statut': 'prouve'}, 'piano': {'pattern': 'plaque', 'statut': 'prouve'}, 'violin': {'pattern': 'none', 'statut': 'prouve'}}.
- trio S2 : remplissage mixte_9_generic_unproven (9/12 slots génériques), zones hv non prouvées [('evenement', 'generic_unproven'), ('sonorite', 'generic_unproven'), ('motif', 'generic_unproven'), ('section_forme', 'generic_unproven'), ('oeuvre', 'declare_only')] ; cadence finale relue=None ; patrons {'cello': {'pattern': 'none', 'statut': 'prouve'}, 'piano': {'pattern': 'pulsation', 'statut': 'prouve'}, 'violin': {'pattern': 'passage', 'statut': 'prouve'}}.
- trio S3 : remplissage mixte_7_generic_unproven (7/12 slots génériques), zones hv non prouvées [('ligne', 'generic_unproven'), ('motif', 'generic_unproven'), ('section_forme', 'generic_unproven'), ('oeuvre', 'declare_only'), ('texture', 'generic_unproven')] ; cadence finale relue=authentic ; patrons {'cello': {'pattern': 'none', 'statut': 'prouve'}, 'piano': {'pattern': 'arpege', 'statut': 'prouve'}, 'violin': {'pattern': 'arpege', 'statut': 'prouve'}}.
- trio : tempo_bpm=None au plan et aucun set_tempo au MIDI relu ; la cohérence de durée est constatée au tempo par défaut du lecteur MIDI (500000 µs/noire), pas à un tempo de demande déclaré.
- trio : palier moindre (36 créneaux < 60), nommé sans partiel promu en longueur prouvée.
- trio : instanciation.motifs=None (aucun motif réalisé confirmé par ce rejeu).

## Critères du verdict d'écoute (ListeningReview, à enregistrer par le relecteur)

- **identite_timbres** — Identité audible des timbres aux pistes déclarées : violon programme GM 40 vs piano 0 (sonate) ; violon 40, violoncelle 42 et piano 0 distinguables (variation trio) ; les stems séparés confirment l'identité de chaque partie. → verdict : `à juger à l'écoute` (non rempli par la commande).
- **motifs_transformations** — Motifs annoncés et leurs transformations identifiables aux sections annoncées par la table d'instanciation ; sinon écart nommé au verdict, jamais accepté silencieusement. → verdict : `à juger à l'écoute` (non rempli par la commande).
- **cadences_articulations** — Cadences audibles aux articulations annoncées : cadence finale relue par section (half / authentic / None) et cadences intermédiaires publiées à juger à l'écoute aux positions nommées. → verdict : `à juger à l'écoute` (non rempli par la commande).
- **textures_couches** — Textures par couches distinguables : patron de figuration par partie et par section (plaque/pulsation/arpege/passage/none) perceptible couche par couche dans le mix et les stems. → verdict : `à juger à l'écoute` (non rempli par la commande).
- **densite_benchmark** — Densité/figuration perceptible conforme aux comptes publiés (événements par créneau, par partie, patrons) et au benchmark figé d02b2c02 (avant défaut 100 % générique, avant explicite 0 % labellé, r48 via défaut 85/96 génériques nommés). → verdict : `à juger à l'écoute` (non rempli par la commande).
- **budgets_refus** — Temps par étape conformes aux budgets publiés et refus publiés présents : moteur MIDI absent = échec nommé sans WAV ; plan 123 créneaux > palier 120 = refus explicite sans artefact. → verdict : `à juger à l'écoute` (non rempli par la commande).
- **identifiabilite_concepts** — Identifiabilité des concepts du vocabulaire consommé par défaut : unités pilotantes, zones hv génériques restantes par niveau et slots generic_unproven nommés section par section ; tout concept annoncé non identifiable à l'écoute est nommé comme écart au verdict. → verdict : `à juger à l'écoute` (non rempli par la commande).

## Gabarit de verdict (vide — à remplir par le relecteur uniquement)

- Relecteur : 
- Date d'écoute : 
- Fichiers effectivement écoutés (chemins + sha256 ci-dessus) : 
- Verdict global par pièce (sonate, trio) : `acceptée / refusée / acceptée avec limites nommées` : 
- Verdict par critère (identité des timbres, motifs/transformations, cadences aux articulations, textures par couches, densité/benchmark, budgets/refus, identifiabilité des concepts) : 
- Concepts annoncés non identifiables à l'écoute (nommés un par un, section par section) : 
- Zones generic_unproven / hv non prouvées jugées comme limites (pas comme succès) : 

## Limites restantes nommées

- Seule la sonate (96 créneaux) est dans le palier long prouvé (65–120 créneaux ≤16 s) ; la variation trio (36 créneaux) est un palier moindre, nommé sans partiel promu.
- Réanalyse complète non relancée dans ce rejeu (`skipped`) : la relecture est la critique de la réalisation et la relecture indépendante du MIDI/WAV publiés.
- Tempo non déclaré au plan (`tempo_bpm=None`) ni au MIDI (aucun `set_tempo`) : cohérence de durée seulement au tempo par défaut du lecteur MIDI, plus queue de conversion publiée.
- Idiomatisme limité à la table GM unique (programmes relus) : aucun doigté ni écriture instrumentale réelle n'est prouvé ; un moteur MIDI absent ailleurs est un échec nommé sans WAV (contre-cas publiés ci-dessus).
- `--verify-only` absent de `r48_campaign_vocabulaire.py` : la commande de validation annoncée par la spec échoue en usage (code 2) ; ce rejeu lecture seule et `r48_consumption_guard.py` la remplacent, sans relancer la campagne.

Rejeu lecture seule : OK (29/29 confrontations conformes). Ce résultat technique ne vaut pas acceptation musicale.

JSON machine joint : `r48-validation-ecoute-via-vocabulaire.json`.
