# R44 — Validation d'acceptation : rejeu avant/après et génération régénérée

Rejeu par `analysis/validation/r44_benchmark_generation.py --validation` (un sous-processus à la fois, timeout explicite par étape, sorties lourdes sous `$TMPDIR/r44-benchmark-generation`). Parcours réel `compose()` structuré piano, sans LLM/réseau, seed 42, 12 créneaux (labels du plan : ['I', 'ii', 'I', 'ii', 'V', 'V', 'I', 'ii', 'V', 'ii', 'V', 'I']).

**Statut revendiqué : proposition en attente.** La commande ne prononce aucun verdict musical et n'enregistre aucune écoute : l'acceptation est le jugement d'écoute humaine séparé, porté sur `r44-generation-instantanee.wav` / `.mid` joints. Aucun partiel n'est promu comme succès.

## Tableau avant / après (référence figée du benchmark r44 vs ce rejeu)

| Étape | Avant (benchmark figé) | Après (ce run) |
|---|---|---|
| Symbolique majeur libre seed 42 | > 240 s tuée par timeout explicite, aucun résultat | génération 0.177 s, statut proposed, compteur harmonize_soprano=0 ; étape compose symbolic 0.214 s (budget 2.0 s, within=True) |
| Appels infaisables `harmonize_soprano` | 4.639 s, 19.39 s, > 37 (tué) s | préfixe fautif-11 : 0.005 s (limit=1) / 0.005 s (limit=16), nb_candidats 0/0 ; max corpus doré 0.005 s/appel |
| Plan majeur 12 créneaux | 0.162 s | plan 0.17 s ; étape compose plan 0.027 s (budget 10.0 s, within=True) |
| Critique | 0,003 s (modale) | majeure relue : génération 0.18 s, critique ok en 0.053 s, blocking [] ; étape compose critique 0.06 s (budget 30.0 s, within=True) |
| Exports MIDI/MusicXML | 0,021 / 0,003 s (modal) | modal 0.022 s (MIDI produits=48) ; run borné : MIDI 372 o, MusicXML 7249 o (inclus dans l'étape symbolic ci-dessus) |
| Réanalyse bornée | 3.484 s (MIDI minuscule, budget 60 s) | run borné majeur : 2.039 s (budget 60.0 s, within=True) ; rejeu modal minuscule : status ok, 1.659 s |
| Audio (mix piano) | 1.694 s (modal) | run borné : 1.094 s (budget 20.0 s, within=True) ; rejeu modal : 1.198 s, status ok |
| Intent structuré / LLM | ~0 s ; LLM timeout transport 30 s/120 s, non exercé | structuré sans réseau (no_llm) : intent 0.0 s, LLM non exercé — timeout publié séparément, jamais imputé au symbolique |

## Run-report du run borné livré (`compose()`, seed 42)

- Statut du rapport : `proposed` ; wall total 3.621 s ; seed 42 ; budgets publiés : `{"audio": "plafond déterministe publié, hors budget symbolique", "audio_seconds": 20.0, "critique_seconds": 30.0, "excluded_from_symbolic": ["intent_llm_network", "reanalyse", "audio"], "facade_seconds": 60.0, "llm": {"excluded_from_symbolic": true, "timeout_default_seconds": 30.0, "timeout_max_seconds": 120.0}, "plan_seconds": 10.0, "reanalyse": "chantier 43 : ≤60 s, ≤25 Mio, enveloppe 50 %, hors budget symbolique", "reanalyse_seconds": 60.0, "symbolic": {"17-32_slots_seconds": 5.0, "33-64_slots_seconds": 5.0, "65-120_slots_seconds": 16.0, "<=16_slots_seconds": 2.0, "benchmark_provenance": {"envelope": "un worker sequentiel a la fois, threads bornes a 1, reanalyse bornee chantier 42/43 interne", "formula": "ceil(mur_mesure x 1,5 x 2) / 2", "machine": "Linux-6.17.0-35-generic-x86_64-with-glibc2.39, python 3.14.6, 4 cpus, numpy 2.5.5", "max_proven_slots": 120, "measured": {"120_slots_wall_seconds": 10.589, "64_slots_wall_seconds": 3.158}, "source": "analysis/examples/r46-benchmark-echelle.md"}, "max_slots": 120, "published_budget_seconds": 2.0, "slots": 12}, "version": "anamu.composition-time-budgets/2"}`.

| Étape | Statut | Wall (s) | Budget publié |
|---|---|---:|---|
| intent | ok | 0.0 | — (publié dans time_budgets, hors budget symbolique) |
| traits | skipped | 0.003 | — (publié dans time_budgets, hors budget symbolique) |
| plan | ok | 0.027 | 10.0 s within=True |
| symbolic | ok | 0.214 | 2.0 s within=True |
| reanalyse | ok | 2.039 | 60.0 s within=True |
| facade | ok | 0.155 | 60.0 s within=True |
| critique | ok | 0.06 | 30.0 s within=True |
| audio | ok | 1.094 | 20.0 s within=True |
| review | ok | 0.021 | — (publié dans time_budgets, hors budget symbolique) |

## Fichiers d'écoute livrés (artefacts réels du run borné ci-dessus)

- MIDI : `r44-generation-instantanee.mid` — 372 o, sha256 `ca6537f5ad35b80bd212514cbfaf07986377736927b5eea380e05b188ed59fb8` (copie de `composition.mid` du run-report).
- WAV piano (mix) : `r44-generation-instantanee.wav` — 4586524 o, sha256 `f61ed04171865f9a97cadcd04eeba4ce65d4e7b3dd49dda8754173edb59e4821`, 26.0 s, 2 canal(aux) 44100 Hz.
- Sections : clés par créneau ['A', 'A', 'A', 'A', 'A', 'A', 'B', 'B', 'B', 'B', 'B', 'B'] ; cadence finale du plan : ['V', 'I'] (V→I authentique), relue par `critique_realisation` : status ok, blocking [] ; `critique.json` du run : accords obtenus == attendus sur 12 créneaux, blocking [].

## Contre-cas rejoués (refus explicites, aucun partiel promu)

- Mélodie verrouillée infaisable (D mineur, corpus r32) : 0.006 s, status `infeasible`, conflits `['locked_pitch_not_in_chord', 'locked_pitch_not_in_chord']` (timeout étape 30 s) — refus nommé rapide.
- Dépassement forcé symbolique (budget 0,001 s explicite) : status `failed`, étape symbolic `budget_exceeded` ; artefacts promus : ['intent', 'plan'] (ni realisation ni mix).
- Dépassement forcé audio (budget 0,001 s explicite) : status `failed`, étape audio `budget_exceeded` ; artefacts promus : ['critique', 'facade', 'intent', 'midi', 'musicxml', 'plan', 'realisation'] (ni mix ni fiche promus ; statut failed, aucun livrable publié).
- > 120 créneaux (rondo 25 mesures × 5 sections = 125, plafond budgets v2 r46) : status `failed`, étape symbolic `refused_over_symbolic_limit` — refus explicite, aucun résultat forcé.

## Limites explicites (non présentées comme livrées)

- Réanalyse (≤ 60 s), audio (≤ 20 s) et LLM (timeout transport 30 s/120 s, non exercé : Intent structuré) ont leurs budgets propres, publiés séparément dans `time_budgets` ; jamais agrégés au budget symbolique (≤ 2,0 s ≤ 16 créneaux, ≤ 5,0 s 17-64, ≤ 16,0 s 65-120 ; refus > 120).
- Les temps sont ceux de cette machine au moment du rejeu ; le benchmark figé reste la référence avant correction citée dans le tableau, non réécrite par ce run.
- Proposition en attente : aucun verdict d'écoute n'est revendiqué par cette commande ; l'acceptation musicale dépend du jugement humain sur le WAV/MIDI joints, enregistré séparément.

Contrôles du run : {'intent_plan_majeur_12_creneaux': True, 'modal_symbolique_ok': True, 'major_critique_relue': True, 'majeur_libre_le_2s': True, 'verrouillee_refus_rapide': True, 'corpus_dore_conforme': True, 'aucun_appel_golden_gt_0_5s': True, 'compose_borne_proposed': True, 'compose_symbolic_budget': True, 'compose_reanalyse_audio_budgets': True, 'compose_critique_ok': True, 'forced-symbolic_refus_propre': True, 'forced-audio_refus_propre': True, 'over120_refus': True, 'run_report_complet': True, 'critique_json_ok': True, 'artefacts_sources_present': True, 'fichiers_ecoute_livres': True}. Wall total du rejeu : 18.599 s. Sorties lourdes du run borné sous `$TMPDIR/r44-benchmark-generation/compose-assert-bounded` (run-report.json complet relu ci-dessus).
