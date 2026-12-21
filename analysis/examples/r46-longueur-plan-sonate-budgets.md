# R46 — Longueur bornée prouvée : paliers budget et plan sonate

Garde-fou `analysis/validation/r46_longueur_budgets.py` ; benchmark figé `analysis/examples/r46-benchmark-echelle.md` (machine {'platform': 'Linux-6.17.0-35-generic-x86_64-with-glibc2.39', 'python': '3.14.6', 'cpus': 4, 'loadavg_1_5_15': [1.53, 1.6, 2.0], 'ram_total_kib': 8056276, 'numpy': '2.5.5'}). Paliers publiés : ≤16: 2 s (inchangé), 17-32: 5 s (inchangé), 33-64: 5 s (mesuré 3,158 s à 64), 65-120: 16 s (mesuré 10,589 s à 120) ; plafond prouvé 120 créneaux, au-delà refus nommé. Un seul worker séquentiel à la fois, timeouts explicites, sorties sous $TMPDIR purgées.

## Cas rejoués

- sonate96 : worker_ok=True wall=19.424 s run=proposed midi_present=True symbolic={'status': 'ok', 'wall_seconds': 11.009, 'budget': {'budget_seconds': 16.0, 'budget_status': 'within_budget', 'slots': 96, 'step': 'symbolic', 'wall_seconds': 10.914, 'within_budget': True}} critique_status=ok reanalyse_status=ok erreur=None
- depasse_budget : worker_ok=True wall=1.462 s run=failed midi_present=False symbolic={'status': 'budget_exceeded', 'wall_seconds': 0.295, 'budget': {'budget_seconds': 0.001, 'budget_status': 'budget_exceeded', 'step': 'symbolic', 'wall_seconds': 0.295, 'within_budget': False}} critique_status=None reanalyse_status=None erreur=symbolic_budget_exceeded: étape symbolique 0.295 s > budget 0.001 s pour 12 créneaux ; aucun artefact promu, aucune relance parallèle
- depasse_palier : worker_ok=True wall=0.535 s run=failed midi_present=False symbolic={'status': 'refused_over_symbolic_limit', 'wall_seconds': 0.0, 'budget': {'budget_seconds': None, 'budget_status': 'refused_over_symbolic_limit', 'slots': 123, 'step': 'symbolic', 'within_budget': False}} critique_status=None reanalyse_status=None erreur=symbolic_refused_over_limit: plan de 123 créneaux > 120 créneaux budgétés (≤16: ≤2,0 s ; 17-32: ≤5,0 s ; 33-64: ≤5,0 s ; 65-120: ≤16,0 s) ; refus explicite, aucun artefact promu, aucune attente non bornée ; hors budget nommés : réanalyse ≤60 s, audio, réseau LLM

## Plan sonate (96 créneaux, violon-piano, modulation exigée)

- S1 `exposition` (exposition) : 32 créneaux, remplissage libellé `generic_unproven`, unités r47 ['section_forme_retours_contrastes', 'accord_fonction_en_contexte', 'schema_predominant_dominante', 'phrase_hierarchie_harmonique', 'cadence_schema_arrivee'] (11 citations concept_id+evidence_ref).
- S2 `developpement` (developpement) : 32 créneaux, remplissage libellé `generic_unproven`, unités r47 ['section_forme_retours_contrastes', 'accord_fonction_en_contexte', 'schema_predominant_dominante', 'phrase_hierarchie_harmonique', 'cadence_schema_arrivee', 'region_tonale_installation_pivot', 'motif_transformation_ordonnee'] (19 citations concept_id+evidence_ref).
- S3 `reexposition` (reprise) : 32 créneaux, remplissage libellé `generic_unproven`, unités r47 ['section_forme_retours_contrastes', 'accord_fonction_en_contexte', 'schema_predominant_dominante', 'phrase_hierarchie_harmonique', 'cadence_schema_arrivee', 'motif_reprise_exacte'] (12 citations concept_id+evidence_ref).
- Modulation : chaîne réévaluée confirmée=True étiquettes=['V7/II'].

## Contrôles

- OK `benchmark_present` /mnt/new-home/leon-linux/home/leon/projects/devagent/data/worktrees/p_pso0zum515/tasks/r46-longueur-plan-sonate-budgets/analysis/examples/r46-benchmark-echelle.json
- OK `palier_33_64` 5.0 vs benchmark 5.0
- OK `palier_65_120` 16.0 vs benchmark 16.0
- OK `paliers_historiques_inchanges` {(0, 16): 2.0, (17, 32): 5.0, (33, 64): 5.0, (65, 120): 16.0}
- OK `plafond_prouve_120` max=120 bench=120
- OK `budgets_publies_v2` {"<=16_slots_seconds": 2.0, "17-32_slots_seconds": 5.0, "33-64_slots_seconds": 5.0, "65-120_slots_seconds": 16.0, "max_slots": 120, "slots": 96, "published_budget_seconds": 16.0, "benchmark_provenance": {"source": "analysis/examples/r46-benchmark-echelle.md", "machine": "Linux-6.17.0-35-generic-x86_64-with-glibc2.39, python 3.14.6, 4 cpus, numpy 2.5.5", "envelope": "un worker sequentiel a la fois,
- OK `sonate_run_proposed` run=proposed error=None worker_ok=True
- OK `sonate_symbolic_dans_budget` {"budget_seconds": 16.0, "budget_status": "within_budget", "slots": 96, "step": "symbolic", "wall_seconds": 10.914, "within_budget": true}
- OK `sonate_midi_present` 
- OK `sonate_critique_reanalyse_presentes` critique=ok reanalyse=ok
- OK `sonate_runreport_paliers` {"17-32_slots_seconds": 5.0, "33-64_slots_seconds": 5.0, "65-120_slots_seconds": 16.0, "<=16_slots_seconds": 2.0, "benchmark_provenance": {"envelope": "un worker sequentiel a la fois, threads bornes a 1, reanalyse bornee chantier 42/43 interne", "formula": "ceil(mur_mesure x 1,5 x 2) / 2", "machine"
- OK `sonate_sections_nommes` ['exposition', 'developpement', 'reexposition']
- OK `sonate_96_creneaux` slots=96
- OK `sonate_modulation_confirmee_ou_refus_nomme` {"declared_target_harmony_label": null, "harmony_labels": ["V7/II"], "notice": "proposition bornée : nœuds issus de tonicization.secondary.applied_chain, racines relues par harmony.chords.realize et chaîne réévaluée par rootmotion.symbolic ; la cible déclarée n'est incluse ni dans les dominantes ni 
- OK `sonate_vocabulaire_r47_par_section` 
- OK `depasse_budget_refus_nomme` status=failed error=symbolic_budget_exceeded: étape symbolique 0.295 s > budget 0.001 s pour 12 créneaux ; aucun artefact promu, aucune relance parallèle midi=False
- OK `depasse_palier_refus_nomme` status=failed error=symbolic_refused_over_limit: plan de 123 créneaux > 120 créneaux budgétés (≤16: ≤2,0 s ; 17-32: ≤5,0 s ; 33-64: ≤5,0 s ; 65-120: ≤16,0 s) ; refus explicite, aucun artefact promu, aucune attente non bo midi=False

Verdict garde-fou : OK
Aucun contrôle contourné : critique et réanalyse présentes au run sonate, aucun override de budget au cas nominal, dépassements forcés refusés nommément sans MIDI promu.
