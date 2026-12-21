# R44 — Validation d'acceptation : rejeu avant/après et génération régénérée

Rejeu par `analysis/validation/r44_benchmark_generation.py --validation` (un sous-processus à la fois, timeout explicite par étape, sorties lourdes sous `$TMPDIR/r44-benchmark-generation`). Parcours réel `compose()` structuré piano, sans LLM/réseau, seed 42, 12 créneaux (labels du plan : ['I', 'vi', 'I', 'ii', 'I', 'V', 'I', 'vi', 'I', 'ii', 'V', 'I']).

**Statut revendiqué : proposition en attente.** La commande ne prononce aucun verdict musical et n'enregistre aucune écoute : l'acceptation est le jugement d'écoute humaine séparé, porté sur `r44-generation-instantanee.wav` / `.mid` joints. Aucun partiel n'est promu comme succès.

## Tableau avant / après (référence figée du benchmark r44 vs ce rejeu)

| Étape | Avant (benchmark figé) | Après (ce run) |
|---|---|---|
| Symbolique majeur libre seed 42 | > 240 s tuée par timeout explicite, aucun résultat | génération 0.173 s, statut proposed, compteur harmonize_soprano=0 ; étape compose symbolic 0.196 s (budget 2.0 s, within=True) |
| Appels infaisables `harmonize_soprano` | 4.639 s, 19.39 s, > 37 (tué) s | préfixe fautif-11 : 0.005 s (limit=1) / 0.005 s (limit=16), nb_candidats 0/0 ; max corpus doré 0.005 s/appel |
| Plan majeur 12 créneaux | 0.162 s | plan 0.149 s ; étape compose plan 0.002 s (budget 10.0 s, within=True) |
| Critique | 0,003 s (modale) | majeure relue : génération 0.167 s, critique ok en 0.052 s, blocking [] ; étape compose critique 0.058 s (budget 30.0 s, within=True) |
| Exports MIDI/MusicXML | 0,021 / 0,003 s (modal) | modal 0.024 s (MIDI produits=48) ; run borné : MIDI 358 o, MusicXML 7249 o (inclus dans l'étape symbolic ci-dessus) |
| Réanalyse bornée | 3.484 s (MIDI minuscule, budget 60 s) | run borné majeur : 1.54 s (budget 60.0 s, within=True) ; rejeu modal minuscule : status ok, 1.647 s |
| Audio (mix piano) | 1.694 s (modal) | run borné : 0.463 s (budget 20.0 s, within=True) ; rejeu modal : 0.499 s, status ok |
| Intent structuré / LLM | ~0 s ; LLM timeout transport 30 s/120 s, non exercé | structuré sans réseau (no_llm) : intent 0.0 s, LLM non exercé — timeout publié séparément, jamais imputé au symbolique |

## Run-report du run borné livré (`compose()`, seed 42)

- Statut du rapport : `proposed` ; wall total 2.434 s ; seed 42 ; budgets publiés : `{"audio": "plafond déterministe publié, hors budget symbolique", "audio_seconds": 20.0, "critique_seconds": 30.0, "excluded_from_symbolic": ["intent_llm_network", "reanalyse", "audio"], "facade_seconds": 60.0, "llm": {"excluded_from_symbolic": true, "timeout_default_seconds": 30.0, "timeout_max_seconds": 120.0}, "plan_seconds": 10.0, "reanalyse": "chantier 43 : ≤60 s, ≤25 Mio, enveloppe 50 %, hors budget symbolique", "reanalyse_seconds": 60.0, "symbolic": {"17-32_slots_seconds": 5.0, "<=16_slots_seconds": 2.0, "max_slots": 32, "published_budget_seconds": 2.0, "slots": 12}, "version": "anamu.composition-time-budgets/1"}`.

| Étape | Statut | Wall (s) | Budget publié |
|---|---|---:|---|
| intent | ok | 0.0 | — (publié dans time_budgets, hors budget symbolique) |
| traits | skipped | 0.003 | — (publié dans time_budgets, hors budget symbolique) |
| plan | ok | 0.002 | 10.0 s within=True |
| symbolic | ok | 0.196 | 2.0 s within=True |
| reanalyse | ok | 1.54 | 60.0 s within=True |
| facade | ok | 0.156 | 60.0 s within=True |
| critique | ok | 0.058 | 30.0 s within=True |
| audio | ok | 0.463 | 20.0 s within=True |
| review | ok | 0.011 | — (publié dans time_budgets, hors budget symbolique) |

## Fichiers d'écoute livrés (artefacts réels du run borné ci-dessus)

- MIDI : `r44-generation-instantanee.mid` — 358 o, sha256 `7f02cce9fc452a00c1efe5c1d6f33ccf7c599628642488727fa06619544c785b` (copie de `composition.mid` du run-report).
- WAV piano (mix) : `r44-generation-instantanee.wav` — 2160944 o, sha256 `82beb78f6b8df1debf64835c26d0c53c3e8f54802326dddd050c06d0f475c7f9`, 24.5 s, 2 canal(aux) 22050 Hz.
- Sections : clés par créneau ['A', 'A', 'A', 'A', 'A', 'A', 'B', 'B', 'B', 'B', 'B', 'B'] ; cadence finale du plan : ['V', 'I'] (V→I authentique), relue par `critique_realisation` : status ok, blocking [] ; `critique.json` du run : accords obtenus == attendus sur 12 créneaux, blocking [].

## Contre-cas rejoués (refus explicites, aucun partiel promu)

- Mélodie verrouillée infaisable (D mineur, corpus r32) : 0.002 s, status `infeasible`, conflits `['locked_pitch_not_in_chord']` (timeout étape 30 s) — refus nommé rapide.
- Dépassement forcé symbolique (budget 0,001 s explicite) : status `failed`, étape symbolic `budget_exceeded` ; artefacts promus : ['intent', 'plan'] (ni realisation ni mix).
- Dépassement forcé audio (budget 0,001 s explicite) : status `failed`, étape audio `budget_exceeded` ; artefacts promus : ['critique', 'facade', 'intent', 'midi', 'musicxml', 'plan', 'realisation'] (ni mix ni fiche promus ; statut failed, aucun livrable publié).
- > 32 créneaux (18 mesures × 2 sections = 36) : status `failed`, étape symbolic `refused_over_symbolic_limit` — refus explicite, aucun résultat forcé.

## Limites explicites (non présentées comme livrées)

- Réanalyse (≤ 60 s), audio (≤ 20 s) et LLM (timeout transport 30 s/120 s, non exercé : Intent structuré) ont leurs budgets propres, publiés séparément dans `time_budgets` ; jamais agrégés au budget symbolique (≤ 2,0 s ≤ 16 créneaux ; refus > 32).
- Les temps sont ceux de cette machine au moment du rejeu ; le benchmark figé reste la référence avant correction citée dans le tableau, non réécrite par ce run.
- Proposition en attente : aucun verdict d'écoute n'est revendiqué par cette commande ; l'acceptation musicale dépend du jugement humain sur le WAV/MIDI joints, enregistré séparément.

Contrôles du run : {'intent_plan_majeur_12_creneaux': True, 'modal_symbolique_ok': True, 'major_critique_relue': True, 'majeur_libre_le_2s': True, 'verrouillee_refus_rapide': True, 'corpus_dore_conforme': True, 'aucun_appel_golden_gt_0_5s': True, 'compose_borne_proposed': True, 'compose_symbolic_budget': True, 'compose_reanalyse_audio_budgets': True, 'compose_critique_ok': True, 'forced-symbolic_refus_propre': True, 'forced-audio_refus_propre': True, 'over32_refus': True, 'run_report_complet': True, 'critique_json_ok': True, 'artefacts_sources_present': True, 'fichiers_ecoute_livres': True}. Wall total du rejeu : 15.211 s. Sorties lourdes du run borné sous `$TMPDIR/r44-benchmark-generation/compose-assert-bounded` (run-report.json complet relu ci-dessus).
