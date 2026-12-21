# R46 — Campagne bornée : sonate violon-piano, trio, pièce vocale

Commande unique bornée `analysis/validation/r46_campaign_sonate.py` (machine {'platform': 'Linux-6.17.0-35-generic-x86_64-with-glibc2.39', 'python': '3.14.6', 'cpus': 4}) : chemin structuré sans réseau (Intent validé champ par champ, `no_llm=True`), un worker séquentiel à la fois, threads bornés à 1, timeouts explicites, sorties sous $TMPDIR puis copies uniques commitées. Budgets publiés : symbolique par palier (≤16: 2 s, 17-32: 5 s, 33-64: 5 s, 65-120 créneaux: 16 s, plafond prouvé 120 créneaux), plan ≤10 s, critique ≤30 s, réanalyse ≤60 s séparée (non relancée ici : `skip_reanalyse` explicite, critique sur la réalisation), audio ≤20 s, conversion MIDI ≤20 s par conversion, LLM séparé (aucun réseau dans ce rejeu).

**Statut revendiqué : propositions en attente.** Aucune acceptation musicale n'est revendiquée par la campagne ; l'écoute humaine est la tâche suivante.

## Créations rejouées

### Sonate violon-piano — proposed (96 créneaux, seed 42)

- Densité publiée : 1216 événements (squelette 384, figurés 832), par partie `{'piano_1': 864, 'violin_1': 352}`, onsets distincts 448, partition des durées ok=True ; figuration par section `{'S1': {'piano': 'plaque', 'violin': 'arpege'}, 'S2': {'piano': 'pulsation', 'violin': 'passage'}, 'S3': {'piano': 'arpege', 'violin': 'arpege'}}`.
- Temps par étape vs budgets : `{"intent": {"status": "ok", "wall_seconds": 0.0, "budget_seconds": null, "budget_status": null, "within_budget": null}, "traits": {"status": "skipped", "wall_seconds": 0.004, "budget_seconds": null, "budget_status": null, "within_budget": null}, "plan": {"status": "ok", "wall_seconds": 0.1, "budget_seconds": 10.0, "budget_status": "within_budget", "within_budget": true}, "symbolic": {"status": "ok", "wall_seconds": 11.39, "budget_seconds": 16.0, "budget_status": "within_budget", "within_budget": true}, "reanalyse": {"status": "skipped", "wall_seconds": 0.0, "budget_seconds": null, "budget_stat`.
- MIDI relu : type 1, 2 pistes, programmes `{'piano_1': [0], 'violin_1': [40]}`, sha256 `143a68166d908bafece6d567f7510db8b51c353e6f06c1692d9795aa73405f03` (9299 o). Moteur `midi-reel-timidity`, SoundFont `/usr/share/sounds/sf2/FluidR3_GM.sf2` (sha256 `74594e8f4250680adf590507a306655a299935343583256f3b722c48a1bc1cb0`, 148398306 o, licence MIT).
- Conversions MIDI (mix = conversion du MIDI complet, sha256 d'entrée identique au MIDI publié) : stem:piano_1=2.364 s/20.0 s (converti); stem:violin_1=2.11 s/20.0 s (converti); mix=2.948 s/20.0 s (converti).
- Modulation : chaîne réévaluée confirmée=True étiquettes=['V7/II'] (source ['V7/ii']).
- Critique : `ok` ; écarts d'instanciation : `[]`.

Table d'instanciation section par section (unités r47 citées au plan, relues contre la réalisation ; `generic_unproven` nommé, jamais présenté comme langage prouvé) :

| Section | Rôle | Créneaux | Remplissage | Unités r47 annoncées | Zones génériques | Cadence relue | Écarts |
|---|---|---:|---|---|---:|---|---|
| S1 `exposition` | exposition | 32 | `generic_unproven` | `['section_forme_retours_contrastes', 'accord_fonction_en_contexte', 'schema_predominant_dominante', 'phrase_hierarchie_harmonique', 'cadence_schema_arrivee']` | 32 emplacement(s) | `half` | `[]` |
| S2 `developpement` | developpement | 32 | `generic_unproven` | `['section_forme_retours_contrastes', 'accord_fonction_en_contexte', 'schema_predominant_dominante', 'phrase_hierarchie_harmonique', 'cadence_schema_arrivee', 'region_tonale_installation_pivot', 'motif_transformation_ordonnee']` | 32 emplacement(s) | `None` | `[]` |
| S3 `reexposition` | reprise | 32 | `generic_unproven` | `['section_forme_retours_contrastes', 'accord_fonction_en_contexte', 'schema_predominant_dominante', 'phrase_hierarchie_harmonique', 'cadence_schema_arrivee', 'motif_reprise_exacte']` | 32 emplacement(s) | `authentic` | `[]` |

- Artefacts publiés dans `analysis/examples/r46-sonate-violon-piano/` : `['midi', 'mix', 'musicxml', 'plan']` + stems `['piano_1', 'violin_1']` (sha256/tailles dans `run-report.json` du dossier).

### Trio violon/violoncelle/piano — proposed (36 créneaux, seed 42)

- Densité publiée : 348 événements (squelette 144, figurés 204), par partie `{'cello_1': 36, 'piano_1': 216, 'violin_1': 96}`, onsets distincts 132, partition des durées ok=True ; figuration par section `{'S1': {'cello': 'none', 'piano': 'plaque', 'violin': 'none'}, 'S2': {'cello': 'none', 'piano': 'pulsation', 'violin': 'passage'}, 'S3': {'cello': 'none', 'piano': 'arpege', 'violin': 'arpege'}}`.
- Temps par étape vs budgets : `{"intent": {"status": "ok", "wall_seconds": 0.0, "budget_seconds": null, "budget_status": null, "within_budget": null}, "traits": {"status": "skipped", "wall_seconds": 0.003, "budget_seconds": null, "budget_status": null, "within_budget": null}, "plan": {"status": "ok", "wall_seconds": 0.018, "budget_seconds": 10.0, "budget_status": "within_budget", "within_budget": true}, "symbolic": {"status": "ok", "wall_seconds": 1.053, "budget_seconds": 5.0, "budget_status": "within_budget", "within_budget": true}, "reanalyse": {"status": "skipped", "wall_seconds": 0.0, "budget_seconds": null, "budget_sta`.
- MIDI relu : type 1, 3 pistes, programmes `{'cello_1': [42], 'piano_1': [0], 'violin_1': [40]}`, sha256 `e87751a0776c97f023d5f411f93d59e537bc1950ee5a3769dacbcca4ac914c89` (2925 o). Moteur `midi-reel-timidity`, SoundFont `/usr/share/sounds/sf2/FluidR3_GM.sf2` (sha256 `74594e8f4250680adf590507a306655a299935343583256f3b722c48a1bc1cb0`, 148398306 o, licence MIT).
- Conversions MIDI (mix = conversion du MIDI complet, sha256 d'entrée identique au MIDI publié) : stem:cello_1=0.685 s/20.0 s (converti); stem:piano_1=0.835 s/20.0 s (converti); stem:violin_1=0.847 s/20.0 s (converti); mix=1.242 s/20.0 s (converti).
- Critique : `ok` ; écarts d'instanciation : `[]`.

Table d'instanciation section par section (unités r47 citées au plan, relues contre la réalisation ; `generic_unproven` nommé, jamais présenté comme langage prouvé) :

| Section | Rôle | Créneaux | Remplissage | Unités r47 annoncées | Zones génériques | Cadence relue | Écarts |
|---|---|---:|---|---|---:|---|---|
| S1 `A` | exposition | 12 | `generic_unproven` | `['section_forme_retours_contrastes', 'accord_fonction_en_contexte', 'schema_predominant_dominante', 'phrase_hierarchie_harmonique', 'cadence_schema_arrivee']` | 12 emplacement(s) | `half` | `[]` |
| S2 `B` | developpement | 12 | `generic_unproven` | `['section_forme_retours_contrastes', 'accord_fonction_en_contexte', 'schema_predominant_dominante', 'phrase_hierarchie_harmonique', 'cadence_schema_arrivee', 'region_tonale_installation_pivot', 'motif_transformation_ordonnee']` | 12 emplacement(s) | `None` | `[]` |
| S3 `A` | reprise | 12 | `generic_unproven` | `['section_forme_retours_contrastes', 'accord_fonction_en_contexte', 'schema_predominant_dominante', 'phrase_hierarchie_harmonique', 'cadence_schema_arrivee', 'motif_reprise_exacte']` | 12 emplacement(s) | `authentic` | `[]` |

- Artefacts publiés dans `analysis/examples/r46-trio/` : `['midi', 'mix', 'musicxml', 'plan']` + stems `['cello_1', 'piano_1', 'violin_1']` (sha256/tailles dans `run-report.json` du dossier).

### Pièce vocale (voix déclarées) — proposed (16 créneaux, seed 42)

- Densité publiée : 64 événements (squelette 64, figurés 0), par partie `{'voice_alto_1': 16, 'voice_bass_1': 16, 'voice_soprano_1': 16, 'voice_tenor_1': 16}`, onsets distincts 16, partition des durées ok=True ; figuration par section `{'S1': {'voice_alto': 'none', 'voice_bass': 'none', 'voice_soprano': 'none', 'voice_tenor': 'none'}, 'S2': {'voice_alto': 'none', 'voice_bass': 'none', 'voice_soprano': 'none', 'voice_tenor': 'none'}}`.
- Temps par étape vs budgets : `{"intent": {"status": "ok", "wall_seconds": 0.0, "budget_seconds": null, "budget_status": null, "within_budget": null}, "traits": {"status": "skipped", "wall_seconds": 0.003, "budget_seconds": null, "budget_status": null, "within_budget": null}, "plan": {"status": "ok", "wall_seconds": 0.015, "budget_seconds": 10.0, "budget_status": "within_budget", "within_budget": true}, "symbolic": {"status": "ok", "wall_seconds": 0.278, "budget_seconds": 2.0, "budget_status": "within_budget", "within_budget": true}, "reanalyse": {"status": "skipped", "wall_seconds": 0.0, "budget_seconds": null, "budget_sta`.
- MIDI relu : type 1, 4 pistes, programmes `{'voice_alto_1': [52], 'voice_bass_1': [52], 'voice_soprano_1': [52], 'voice_tenor_1': [52]}`, sha256 `7fc11813fb645c4f53d2e90a08a777429db2fcecceb5b4858a4f0639028d4a69` (750 o). Moteur `midi-reel-timidity`, SoundFont `/usr/share/sounds/sf2/FluidR3_GM.sf2` (sha256 `74594e8f4250680adf590507a306655a299935343583256f3b722c48a1bc1cb0`, 148398306 o, licence MIT).
- Conversions MIDI (mix = conversion du MIDI complet, sha256 d'entrée identique au MIDI publié) : stem:voice_alto_1=0.347 s/20.0 s (converti); stem:voice_bass_1=0.354 s/20.0 s (converti); stem:voice_soprano_1=0.335 s/20.0 s (converti); stem:voice_tenor_1=0.36 s/20.0 s (converti); mix=0.522 s/20.0 s (converti).
- Critique : `ok` ; écarts d'instanciation : `[]`.

Table d'instanciation section par section (unités r47 citées au plan, relues contre la réalisation ; `generic_unproven` nommé, jamais présenté comme langage prouvé) :

| Section | Rôle | Créneaux | Remplissage | Unités r47 annoncées | Zones génériques | Cadence relue | Écarts |
|---|---|---:|---|---|---:|---|---|
| S1 `A` | exposition | 8 | `generic_unproven` | `['section_forme_retours_contrastes', 'accord_fonction_en_contexte', 'schema_predominant_dominante', 'phrase_hierarchie_harmonique', 'cadence_schema_arrivee']` | 8 emplacement(s) | `half` | `[]` |
| S2 `B` | developpement | 8 | `generic_unproven` | `['section_forme_retours_contrastes', 'accord_fonction_en_contexte', 'schema_predominant_dominante', 'phrase_hierarchie_harmonique', 'cadence_schema_arrivee', 'region_tonale_installation_pivot', 'motif_transformation_ordonnee']` | 8 emplacement(s) | `authentic` | `[]` |

- Artefacts publiés dans `analysis/examples/r46-piece-vocale/` : `['midi', 'mix', 'musicxml', 'plan']` + stems `['voice_alto_1', 'voice_bass_1', 'voice_soprano_1', 'voice_tenor_1']` (sha256/tailles dans `run-report.json` du dossier).

## Contre-cas bornés (refus explicites, aucun WAV de référence promu)

- Moteur MIDI absent simulé (PATH vide) : statut `echec`, motif `moteur_midi_absent:timidity+fluidsynth`, aucun WAV = True.
- Plan de 123 créneaux > palier prouvé 120 : statut `failed`, erreur `symbolic_refused_over_limit: plan de 123 créneaux > 120 créneaux budgétés (≤16: ≤2,0 s ; 17-32: ≤5,0 s ; 33-64: ≤5,0 s ; 65-120: ≤16,0 s) ; refus explicite, aucun artefact promu, aucune attente non bornée ; hors budget n`, MIDI présent=False, WAV présent=False.
- Instrument sans programme GM (partie explicite `theremin`) : statut `failed`, audio `failed` (piste_sans_evenement: aucun evenement note dans cette piste relue dans le MIDI d'entree), refus GM dans les pertes MIDI = True, WAV présent=False.

## Contrôles

- OK `budgets_publies_v2` {"<=16_slots_seconds": 2.0, "17-32_slots_seconds": 5.0, "33-64_slots_seconds": 5.0, "65-120_slots_seconds": 16.0, "max_slots": 120, "slots": 96, "published_budget_seconds": 16.0, "benchmark_provenance": {"source": "analysis/examples/r46-benchmark-echelle.md", "machine": "Linux-6.17.0-35-generic-x86_
- OK `sonate_proposed_dans_budgets` status=proposed sym=ok budget={'budget_seconds': 16.0, 'budget_status': 'within_budget', 'slots': 96, 'step': 'symbolic', 'wall_seconds': 11.108, 'within_budget': True} critique=ok audio=ok err=None
- OK `sonate_programmes_gm_relus` {'piano_1': 0, 'violin_1': 40} vs {'violin_1': 40, 'piano_1': 0}
- OK `sonate_mix_conversion_entree_identique` mix_entree=143a68166d908bafece6d567f7510db8b51c353e6f06c1692d9795aa73405f03 midi=143a68166d908bafece6d567f7510db8b51c353e6f06c1692d9795aa73405f03
- OK `sonate_conversions_dans_budget` [{"label": "stem:piano_1", "statut": "converti", "temps_mural_secondes": 2.364, "budget_secondes": 20.0, "duree_wav_secondes": 194.000454, "ecart_duree_secondes": 2.000454}, {"label": "stem:violin_1", "statut": "converti", "temps_mural_secondes": 2.11, "budget_secondes": 20.0, "duree_wav_secondes": 
- OK `sonate_densite_publiee` {"slots": 96, "total_events": 1216, "events_by_part": {"piano_1": 864, "violin_1": 352}, "distinct_onsets": 448}
- OK `sonate_instanciation_relue` ecarts=[] anomalies=[]
- OK `trio_proposed_dans_budgets` status=proposed sym=ok budget={'budget_seconds': 5.0, 'budget_status': 'within_budget', 'slots': 36, 'step': 'symbolic', 'wall_seconds': 0.981, 'within_budget': True} critique=ok audio=ok err=None
- OK `trio_programmes_gm_relus` {'cello_1': 42, 'piano_1': 0, 'violin_1': 40} vs {'violin_1': 40, 'cello_1': 42, 'piano_1': 0}
- OK `trio_mix_conversion_entree_identique` mix_entree=e87751a0776c97f023d5f411f93d59e537bc1950ee5a3769dacbcca4ac914c89 midi=e87751a0776c97f023d5f411f93d59e537bc1950ee5a3769dacbcca4ac914c89
- OK `trio_conversions_dans_budget` [{"label": "stem:cello_1", "statut": "converti", "temps_mural_secondes": 0.685, "budget_secondes": 20.0, "duree_wav_secondes": 74.000454, "ecart_duree_secondes": 2.000454}, {"label": "stem:piano_1", "statut": "converti", "temps_mural_secondes": 0.835, "budget_secondes": 20.0, "duree_wav_secondes": 7
- OK `trio_densite_publiee` {"slots": 36, "total_events": 348, "events_by_part": {"cello_1": 36, "piano_1": 216, "violin_1": 96}, "distinct_onsets": 132}
- OK `trio_instanciation_relue` ecarts=[] anomalies=[]
- OK `vocale_proposed_dans_budgets` status=proposed sym=ok budget={'budget_seconds': 2.0, 'budget_status': 'within_budget', 'slots': 16, 'step': 'symbolic', 'wall_seconds': 0.249, 'within_budget': True} critique=ok audio=ok err=None
- OK `vocale_programmes_gm_relus` {'voice_alto_1': 52, 'voice_bass_1': 52, 'voice_soprano_1': 52, 'voice_tenor_1': 52} vs {'voice_soprano_1': 52, 'voice_alto_1': 52, 'voice_tenor_1': 52, 'voice_bass_1': 52}
- OK `vocale_mix_conversion_entree_identique` mix_entree=7fc11813fb645c4f53d2e90a08a777429db2fcecceb5b4858a4f0639028d4a69 midi=7fc11813fb645c4f53d2e90a08a777429db2fcecceb5b4858a4f0639028d4a69
- OK `vocale_conversions_dans_budget` [{"label": "stem:voice_alto_1", "statut": "converti", "temps_mural_secondes": 0.347, "budget_secondes": 20.0, "duree_wav_secondes": 35.000454, "ecart_duree_secondes": 3.000454}, {"label": "stem:voice_bass_1", "statut": "converti", "temps_mural_secondes": 0.354, "budget_secondes": 20.0, "duree_wav_se
- OK `vocale_densite_publiee` {"slots": 16, "total_events": 64, "events_by_part": {"voice_alto_1": 16, "voice_bass_1": 16, "voice_soprano_1": 16, "voice_tenor_1": 16}, "distinct_onsets": 16}
- OK `vocale_instanciation_relue` ecarts=[] anomalies=[]
- OK `sonate_garde_fou_r47_plan` exit=0 VERT garde-fou r47_plan (/mnt/new-home/leon-linux/home/leon/projects/devagent/data/worktrees/p_pso0zum515/tasks/r46-campagne-sonate-trio-vocal/analysis/examples/r46-sonate-violon-piano/sonate-violon-p
- OK `trio_garde_fou_r47_plan` exit=0 VERT garde-fou r47_plan (/mnt/new-home/leon-linux/home/leon/projects/devagent/data/worktrees/p_pso0zum515/tasks/r46-campagne-sonate-trio-vocal/analysis/examples/r46-trio/trio-plan.json) : citations pr
- OK `vocale_garde_fou_r47_plan` exit=0 VERT garde-fou r47_plan (/mnt/new-home/leon-linux/home/leon/projects/devagent/data/worktrees/p_pso0zum515/tasks/r46-campagne-sonate-trio-vocal/analysis/examples/r46-piece-vocale/piece-vocale-plan.json
- OK `contre_moteur_absent_refus_nomme` echec motif=moteur_midi_absent:timidity+fluidsynth aucun_wav=True
- OK `contre_palier_depasse_refus_nomme` status=failed error=symbolic_refused_over_limit: plan de 123 créneaux > 120 créneaux budgétés (≤16: ≤2,0 s ; 17-32: ≤5,0 s ; 33-64: ≤5,0 s ; 65-120: ≤16,0 s) ; refus explicite, aucun artefact promu, aucune attente non bo midi=False wav=False
- OK `contre_sans_programme_gm_refus_nomme` status=failed audio=failed gm_refus=True wav=False detail=piste_sans_evenement: aucun evenement note dans cette piste relue dans le MIDI d'entree

## Limites restantes nommées

- Palier réellement prouvé : 120 créneaux (budgets r46) ; la sonate de la campagne est à 96 créneaux, dans le palier 65-120 ≤16 s — tout plan >120 créneaux est refusé nommément (contre-cas ci-dessus). Longueur au-delà non prouvée.
- Idiomatisme non prouvé au-delà de la figuration contrôlée : la figuration par section (arpège/passage pour les lignes mélodiques, plaqué/pulsation/arpège pour le piano) est résolue en unités prouvées r47 et sa partition de durées est relue exacte ; elle ne prouve ni un doigté, ni une écriture instrumentale idiomatique réelle.
- Timbre GM : la conversion utilise le moteur MIDI réel local (Timidity + SoundFont GM système, licence MIT citée au rapport de rendu) ; programmes GM 40/42/0/52 relus dans le MIDI publié. Aucun timbre au-delà de la table GM unique n'est revendiqué, et un moteur absent est un échec nommé sans WAV de référence (contre-cas ci-dessus).
- Réanalyse complète non relancée dans cette campagne (chantier 43 séparé, ≤60 s) : la relecture est la critique de la réalisation et la relecture indépendante du MIDI ; la façade AnaMuClient est sautée faute de traits de réanalyse, ce qui est publié au run-report.
- Zones `generic_unproven` : le remplissage intérieur des sections dont le plan ne charge pas le vocabulaire pour les étiquettes d'accords est libellé générique explicite (table ci-dessus) ; les unités r47 annoncées par section sont citées avec preuves mais relues seulement au niveau accords/cadences/partition — tout écart est nommé, jamais maquillé en langage prouvé.
- Aucun partiel promu comme succès : toute création non `proposed` ou hors budget publie son échec nommé au JSON joint sans artefact promu dans le dépôt.

Verdict campagne : OK

JSON machine joint : `r46-campagne-sonate.json`. Artefacts lourds des runs sous `$TMPDIR/r46-campagne-sonate` (purgés sauf `--keep`) ; copies uniques commitées sous `analysis/examples/r46-sonate-violon-piano/`, `analysis/examples/r46-trio/`, `analysis/examples/r46-piece-vocale/`.
