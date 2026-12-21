# R48 — Campagne via le vocabulaire par défaut

Commande unique bornée `analysis/validation/r48_campaign_vocabulaire.py` (machine {'platform': 'Linux-6.17.0-35-generic-x86_64-with-glibc2.39', 'python': '3.14.6', 'cpus': 4}) : `compose()` **sans `vocabulary=` explicite** (défaut exercé, `no_llm=True`, aucun réseau), un worker séquentiel à la fois, threads bornés à 1, timeouts explicites, sorties sous $TMPDIR puis copies uniques commitées. Budgets publiés : symbolique par palier (≤16: 2 s, 17-64: 5 s, 65-120 créneaux: 16 s, plafond prouvé 120), plan ≤10 s, critique ≤30 s, réanalyse ≤60 s séparée (non relancée ici : `skip_reanalyse`), audio ≤20 s, conversion MIDI ≤20 s/conversion.

**Statut revendiqué : propositions en attente.** Aucune acceptation musicale n'est revendiquée ; l'écoute humaine est séparée.

## Créations via le défaut

### Sonate violon-piano (palier prouvé r46) — proposed (96 créneaux, seed 42)

- Vocabulaire par défaut : `sources.vocabulary` = `{"extra_citations": [], "extra_units": [], "fallback": null, "fallback_reason": null, "schema_version": "anamu.composition-vocabulary/2", "source": "/mnt/new-home/leon-linux/home/leon/projects/devagent/data/worktrees/p_pso0zum515/tasks/r48-campagne-rejeu-via-vocabulaire/analysis/knowledge/compositio`.
- Densité : 1216 événements (12.6667 événement(s)/créneau ; squelette 384, figurés 832), par partie `{'piano_1': 864, 'violin_1': 352}`, patrons `{'arpege': 640, 'passage': 96, 'plaque': 96, 'pulsation': 384}`, onsets 448, partition des durées ok=True.
- Temps par étape vs budgets : `{"intent": {"status": "ok", "wall_seconds": 0.0, "budget_seconds": null, "budget_status": null, "within_budget": null}, "traits": {"status": "skipped", "wall_seconds": 0.004, "budget_seconds": null, "budget_status": null, "within_budget": null}, "plan": {"status": "ok", "wall_seconds": 0.12, "budget_seconds": 10.0, "budget_status": "within_budget", "within_budget": true}, "symbolic": {"status": "ok", "wall_seconds": 8.437, "budget_seconds": 16.0, "budget_status": "within_budget", "within_budget": true}, "reanalyse": {"status": "skipped", "wall_seconds": 0.0, "budget_seconds": null, "budget_status": null, "within_budget": null}, "facade": {"status": "skipped", "wall_seconds": 0.01, "budget_se`.
- MIDI relu : type 1, 2 pistes, programmes `{'piano_1': [0], 'violin_1': [40]}` (program_change [{'track': 0, 'channel': 0, 'program': 0}, {'track': 1, 'channel': 1, 'program': 40}]), sha256 `a0b09baeafbe81fffb5583098b17899dc076e2fd500de654ac8b289b391513ef` (9299 o). Moteur `midi-reel-timidity`, SoundFont `/usr/share/sounds/sf2/FluidR3_GM.sf2`.
- Conversions Timidity/SoundFont (mix = MIDI complet, sha256 d'entrée identique au MIDI publié) : stem:piano_1=2.429 s/20.0 s (converti); stem:violin_1=1.801 s/20.0 s (converti); mix=2.975 s/20.0 s (converti).
- Modulation : confirmée=True étiquettes=['V7/II'] (source ['V7/ii']).
- Critique : `ok` ; écarts de relecture : `[]` ; motifs relus : `[]`.

Relecture section par section (unités annoncées retrouvées — étiquettes pilotantes, cadences aux articulations, figuration par couche — ou écarts nommés ; zones hv génériques restantes nommées par niveau) :

| Section | Rôle | Créneaux | Génériques | Fill | Pilotantes retrouvées | Cadence relue | Figuration (par couche) | Zones hv non prouvées | Écarts |
|---|---|---:|---:|---|---|---|---|---|---|
| S1 `exposition` | exposition | 32 | 29 | `mixte_29_generic_unproven` | 3/3 pos. (`['cadence_schema_arrivee', 'schema_predominant_dominante']`) | `half` | `piano:plaque[prouve]; violin:arpege[prouve]` | `['ligne=generic_unproven', 'motif=generic_unproven', 'oeuvre=declare_only', 'section_forme=generic_unproven']` | `[]` |
| S2 `developpement` | developpement | 32 | 29 | `mixte_29_generic_unproven` | 3/3 pos. (`['cadence_schema_arrivee', 'schema_predominant_dominante']`) | `None` | `piano:pulsation[prouve]; violin:passage[prouve]` | `['evenement=generic_unproven', 'motif=generic_unproven', 'oeuvre=declare_only', 'section_forme=generic_unproven', 'sonorite=generic_unproven']` | `[]` |
| S3 `reexposition` | reprise | 32 | 27 | `mixte_27_generic_unproven` | 5/5 pos. (`['cadence_schema_arrivee', 'schema_predominant_dominante']`) | `authentic` | `piano:arpege[prouve]; violin:arpege[prouve]` | `['ligne=generic_unproven', 'motif=generic_unproven', 'oeuvre=declare_only', 'section_forme=generic_unproven', 'texture=generic_unproven']` | `[]` |

- Artefacts dans `analysis/examples/r48-via-vocabulaire/` : `['midi', 'mix', 'musicxml', 'plan']` + stems `['piano_1', 'violin_1']` (sha256/tailles au `sonate-violon-piano-run-report.json`).

### Variation trio violon/violoncelle/piano — proposed (36 créneaux, seed 42)

- Vocabulaire par défaut : `sources.vocabulary` = `{"extra_citations": [], "extra_units": [], "fallback": null, "fallback_reason": null, "schema_version": "anamu.composition-vocabulary/2", "source": "/mnt/new-home/leon-linux/home/leon/projects/devagent/data/worktrees/p_pso0zum515/tasks/r48-campagne-rejeu-via-vocabulaire/analysis/knowledge/compositio`.
- Densité : 348 événements (9.6667 événement(s)/créneau ; squelette 144, figurés 204), par partie `{'cello_1': 36, 'piano_1': 216, 'violin_1': 96}`, patrons `{'arpege': 144, 'none': 48, 'passage': 36, 'plaque': 24, 'pulsation': 96}`, onsets 132, partition des durées ok=True.
- Temps par étape vs budgets : `{"intent": {"status": "ok", "wall_seconds": 0.0, "budget_seconds": null, "budget_status": null, "within_budget": null}, "traits": {"status": "skipped", "wall_seconds": 0.003, "budget_seconds": null, "budget_status": null, "within_budget": null}, "plan": {"status": "ok", "wall_seconds": 0.036, "budget_seconds": 10.0, "budget_status": "within_budget", "within_budget": true}, "symbolic": {"status": "ok", "wall_seconds": 0.786, "budget_seconds": 5.0, "budget_status": "within_budget", "within_budget": true}, "reanalyse": {"status": "skipped", "wall_seconds": 0.0, "budget_seconds": null, "budget_status": null, "within_budget": null}, "facade": {"status": "skipped", "wall_seconds": 0.009, "budget_s`.
- MIDI relu : type 1, 3 pistes, programmes `{'cello_1': [42], 'piano_1': [0], 'violin_1': [40]}` (program_change [{'track': 0, 'channel': 0, 'program': 42}, {'track': 1, 'channel': 1, 'program': 0}, {'track': 2, 'channel': 2, 'program': 40}]), sha256 `f6194dcb985b93144e4c0cd851c88340bdb05a9ec5346f80765e82d1273c022d` (2925 o). Moteur `midi-reel-timidity`, SoundFont `/usr/share/sounds/sf2/FluidR3_GM.sf2`.
- Conversions Timidity/SoundFont (mix = MIDI complet, sha256 d'entrée identique au MIDI publié) : stem:cello_1=0.647 s/20.0 s (converti); stem:piano_1=0.826 s/20.0 s (converti); stem:violin_1=0.815 s/20.0 s (converti); mix=1.172 s/20.0 s (converti).
- Critique : `ok` ; écarts de relecture : `[]` ; motifs relus : `[]`.

Relecture section par section (unités annoncées retrouvées — étiquettes pilotantes, cadences aux articulations, figuration par couche — ou écarts nommés ; zones hv génériques restantes nommées par niveau) :

| Section | Rôle | Créneaux | Génériques | Fill | Pilotantes retrouvées | Cadence relue | Figuration (par couche) | Zones hv non prouvées | Écarts |
|---|---|---:|---:|---|---|---|---|---|---|
| S1 `A` | exposition | 12 | 9 | `mixte_9_generic_unproven` | 3/3 pos. (`['cadence_schema_arrivee', 'schema_predominant_dominante']`) | `half` | `cello:none[prouve]; piano:plaque[prouve]; violin:none[prouve]` | `['evenement=generic_unproven', 'ligne=generic_unproven', 'motif=generic_unproven', 'oeuvre=declare_only', 'section_forme=generic_unproven']` | `[]` |
| S2 `B` | developpement | 12 | 9 | `mixte_9_generic_unproven` | 3/3 pos. (`['cadence_schema_arrivee', 'schema_predominant_dominante']`) | `None` | `cello:none[prouve]; piano:pulsation[prouve]; violin:passage[prouve]` | `['evenement=generic_unproven', 'motif=generic_unproven', 'oeuvre=declare_only', 'section_forme=generic_unproven', 'sonorite=generic_unproven']` | `[]` |
| S3 `A` | reprise | 12 | 7 | `mixte_7_generic_unproven` | 5/5 pos. (`['cadence_schema_arrivee', 'schema_predominant_dominante']`) | `authentic` | `cello:none[prouve]; piano:arpege[prouve]; violin:arpege[prouve]` | `['ligne=generic_unproven', 'motif=generic_unproven', 'oeuvre=declare_only', 'section_forme=generic_unproven', 'texture=generic_unproven']` | `[]` |

- Artefacts dans `analysis/examples/r48-via-vocabulaire/` : `['midi', 'mix', 'musicxml', 'plan']` + stems `['cello_1', 'piano_1', 'violin_1']` (sha256/tailles au `variation-trio-run-report.json`).

## Avant/après vs benchmark r48 figé (même demande sonate 96 créneaux)

Source du « avant » : `commit d02b2c02 (benchmark figé avant branchement)` (défaut produit AVANT branchement vs explicite ; le JSON courant régénéré après branchement conflaterait les deux — d'où la source figée nommée).

- **Avant — défaut figé (not_loaded)** : vocab `not_loaded` ; génériques 96/96 (part 1.0) ; densité 12.6667 événement(s)/créneau ; figuration `{'events_by_pattern': {'arpege': 640, 'passage': 96, 'plaque': 96, 'pulsation': 384}, 'figured_events': 832, 'patterns_distincts': ['arpege', 'passage', 'plaque', 'pulsation']}` ; program_change MIDI `[{'track': 0, 'channel': 0, 'program': 0}, {'track': 1, 'channel': 1, 'program': 40}]`.
- **Avant — explicite figé (loaded, labellé sans frontière)** : vocab `loaded` ; génériques 0/96 (part 0.0) ; densité 12.6667 événement(s)/créneau ; figuration `{'events_by_pattern': {'arpege': 640, 'passage': 96, 'plaque': 96, 'pulsation': 384}, 'figured_events': 832, 'patterns_distincts': ['arpege', 'passage', 'plaque', 'pulsation']}` ; program_change MIDI `[{'track': 0, 'channel': 0, 'program': 0}, {'track': 1, 'channel': 1, 'program': 40}]`.
- **Après — r48 via défaut (loaded, frontière honnête)** : vocab `loaded (via défaut)` ; génériques 85/96 (part 0.8854) ; densité 12.6667 événement(s)/créneau ; figuration `{'events_by_pattern': {'arpege': 640, 'passage': 96, 'plaque': 96, 'pulsation': 384}, 'figured_events': 832, 'patterns_distincts': ['arpege', 'passage', 'plaque', 'pulsation']}` ; program_change MIDI `[{'track': 0, 'channel': 0, 'program': 0}, {'track': 1, 'channel': 1, 'program': 40}]`.

Lecture honnête : le « avant explicite » à 0 % générique labellait prouvé l'alternance mécanique intérieure entière ; le défaut r48 ne pilote que les positions gouvernées (tête prédominant→dominant + queue de cadence) et nomme le reste `generic_unproven` — d'où la part générique résiduelle, pas une régression.

## Contre-cas bornés

- Moteur MIDI absent simulé (PATH vide) : statut `echec`, motif `moteur_midi_absent:timidity+fluidsynth`, aucun WAV = True.
- Plan 123 créneaux > palier 120 : statut `failed`, erreur `symbolic_refused_over_limit: plan de 123 créneaux > 120 créneaux budgétés (≤16: ≤2,0 s ; 17-32: ≤5,0 s ; 33-64: ≤5,0 s ; 65-120: ≤16,0 s) ; refus explicite, aucun artefact promu, aucune attente non bornée ; hors budget n`, MIDI=False, WAV=False.

## Contrôles

- OK `budgets_publies_v2` {"<=16_slots_seconds": 2.0, "17-32_slots_seconds": 5.0, "33-64_slots_seconds": 5.0, "65-120_slots_seconds": 16.0, "max_slots": 120, "slots": 96, "published_budget_seconds": 16.0, "benchmark_provenance": {"source": "analysis/examples/r46-benchmark-echelle.md", "machine": "Linux-6.17.0-35-generic-x86_
- OK `aucun_vocabulary_explicite_dans_worker` aucun appel compose(vocabulary=...) dans _worker (défaut exercé)
- OK `sonate_proposed_dans_budgets_via_defaut` status=proposed vocab=loaded sym=ok budget={'budget_seconds': 16.0, 'budget_status': 'within_budget', 'slots': 96, 'step': 'symbolic', 'wall_seconds': 8.173, 'within_budget': True} critique=ok audio=ok err=None
- OK `sonate_programmes_gm_relus` {'piano_1': 0, 'violin_1': 40} vs {'violin_1': 40, 'piano_1': 0}
- OK `sonate_mix_conversion_entree_identique` mix_entree=a0b09baeafbe81fffb5583098b17899dc076e2fd500de654ac8b289b391513ef midi=a0b09baeafbe81fffb5583098b17899dc076e2fd500de654ac8b289b391513ef
- OK `sonate_conversions_dans_budget` [{"label": "stem:piano_1", "statut": "converti", "temps_mural_secondes": 2.429, "budget_secondes": 20.0, "duree_wav_secondes": 194.000454, "ecart_duree_secondes": 2.000454}, {"label": "stem:violin_1", "statut": "converti", "temps_mural_secondes": 1.801, "budget_secondes": 20.0, "duree_wav_secondes":
- OK `sonate_midi_type1_program_change` type=1 pcs=[{'track': 0, 'channel': 0, 'program': 0}, {'track': 1, 'channel': 1, 'program': 40}]
- OK `sonate_densite_et_partition_publiees` {"slots": 96, "total_events": 1216, "skeleton_events": 384, "figured_events": 832, "events_by_part": {"piano_1": 864, "violin_1": 352}, "events_by_pattern": {"arpege": 640, "passage": 96, "plaque": 96, "pulsation": 384}, "distinct_onsets": 448, "figuration_patterns_by_section": {"S1": {"piano": "pla
- OK `sonate_relecture_sections_sans_ecart` ecarts=[] anomalies=[]
- OK `sonate_cadence_finale_relue` cadence_at_final=authentic cadences=[{'at': 2, 'kind': 'plagal', 'label': 'ii-I', 'notes': []}, {'at': 4, 'kind': 'plagal', 'label': 'ii-I', 'notes': []}, {'at': 6, 'kind': 'plagal', 'label': 'ii-I', 'notes': []}, {'at': 8, 'kind': 'plagal', 'label': 'ii-I', 'notes': []}, {'at': 10, 'kind': 'plagal'
- OK `sonate_figuration_prouvee_par_couche` [{"piano": "prouve", "violin": "prouve"}, {"piano": "prouve", "violin": "prouve"}, {"piano": "prouve", "violin": "prouve"}]
- OK `sonate_motifs_publies_honnetes` 0 motif(s) ; statuts=[]
- OK `trio_proposed_dans_budgets_via_defaut` status=proposed vocab=loaded sym=ok budget={'budget_seconds': 5.0, 'budget_status': 'within_budget', 'slots': 36, 'step': 'symbolic', 'wall_seconds': 0.713, 'within_budget': True} critique=ok audio=ok err=None
- OK `trio_programmes_gm_relus` {'cello_1': 42, 'piano_1': 0, 'violin_1': 40} vs {'violin_1': 40, 'cello_1': 42, 'piano_1': 0}
- OK `trio_mix_conversion_entree_identique` mix_entree=f6194dcb985b93144e4c0cd851c88340bdb05a9ec5346f80765e82d1273c022d midi=f6194dcb985b93144e4c0cd851c88340bdb05a9ec5346f80765e82d1273c022d
- OK `trio_conversions_dans_budget` [{"label": "stem:cello_1", "statut": "converti", "temps_mural_secondes": 0.647, "budget_secondes": 20.0, "duree_wav_secondes": 74.000454, "ecart_duree_secondes": 2.000454}, {"label": "stem:piano_1", "statut": "converti", "temps_mural_secondes": 0.826, "budget_secondes": 20.0, "duree_wav_secondes": 7
- OK `trio_midi_type1_program_change` type=1 pcs=[{'track': 0, 'channel': 0, 'program': 42}, {'track': 1, 'channel': 1, 'program': 0}, {'track': 2, 'channel': 2, 'program': 40}]
- OK `trio_densite_et_partition_publiees` {"slots": 36, "total_events": 348, "skeleton_events": 144, "figured_events": 204, "events_by_part": {"cello_1": 36, "piano_1": 216, "violin_1": 96}, "events_by_pattern": {"arpege": 144, "none": 48, "passage": 36, "plaque": 24, "pulsation": 96}, "distinct_onsets": 132, "figuration_patterns_by_section
- OK `trio_relecture_sections_sans_ecart` ecarts=[] anomalies=[]
- OK `trio_cadence_finale_relue` cadence_at_final=authentic cadences=[{'at': 2, 'kind': 'plagal', 'label': 'ii-I', 'notes': []}, {'at': 4, 'kind': 'plagal', 'label': 'ii-I', 'notes': []}, {'at': 6, 'kind': 'plagal', 'label': 'ii-I', 'notes': []}, {'at': 11, 'kind': 'authentic', 'label': 'V-I', 'notes': ['qualité de la cadence selon
- OK `trio_figuration_prouvee_par_couche` [{"cello": "prouve", "piano": "prouve", "violin": "prouve"}, {"cello": "prouve", "piano": "prouve", "violin": "prouve"}, {"cello": "prouve", "piano": "prouve", "violin": "prouve"}]
- OK `trio_motifs_publies_honnetes` 0 motif(s) ; statuts=[]
- OK `avant_apres_timbres_identiques_program_change` r48=[{'track': 0, 'channel': 0, 'program': 0}, {'track': 1, 'channel': 1, 'program': 40}] avant_defaut=[{'track': 0, 'channel': 0, 'program': 0}, {'track': 1, 'channel': 1, 'program': 40}]
- OK `avant_apres_generique_reduit_vs_defaut_fige` r48=0.8854 avant_defaut=1.0
- OK `avant_apres_densite_figuration_publiees` r48 eps=12.6667 avant=12.6667
- OK `garde_fou_consommation_r48` exit=0 VERT garde-fou r48_consumption (plan par défaut) : statut=loaded version=anamu.composition-vocabulary/2 sections=2 emplacements_generic_unproven=4 zones_hv_generiques=14 instanciation_hv présente sur les 9 niveaux, défaut chargé, citations conformes. 
- OK `contre_moteur_absent_refus_nomme` echec motif=moteur_midi_absent:timidity+fluidsynth aucun_wav=True
- OK `contre_palier_depasse_refus_nomme` status=failed error=symbolic_refused_over_limit: plan de 123 créneaux > 120 créneaux budgétés (≤16: ≤2,0 s ; 17-32: ≤5,0 s ; 33-64: ≤5,0 s ; 65-120: ≤16,0 s) ; refus explicite, aucun artefact promu, aucune attente non bo

## Limites restantes nommées

- Zones `generic_unproven` résiduelles : les positions intérieures hors combinatoires gouvernantes restent génériques explicites (compteur par section ci-dessus) ; aucune promotion ne maquille l'alternance mécanique en langage prouvé.
- Motifs : tout motif de trait non instancié est publié en `declare_only` (table motifs au JSON) ; les transformations/reprises non réalisées sont déclarées non réalisées, jamais inventées.
- Réanalyse complète (chantier 43, ≤60 s) non relancée ici (`skip_reanalyse` explicite) : relecture = critique de la réalisation + MIDI relu indépendamment ; tout dépassement de budget serait publié nommé, aucun partiel promu.
- Timbre : uniquement la table GM via Timidity/SoundFont vus au rapport de rendu ; moteur absent = échec nommé sans WAV.

Verdict campagne : OK

JSON machine joint : `campagne.json` (ce dossier) ; rapports détaillés `<prefix>-run-report.json`. Runs sous `$TMPDIR/r48-campagne-vocabulaire` purgés sauf `--keep`.
