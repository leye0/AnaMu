# R45 — Campagne LLM de bout en bout : créations réelles jusqu'à l'audio

Campagne relue contre les `run-report.json` publiés (un dossier par création sous `$TMPDIR/r45-llm-campaign/…`). Chaque création ci-dessous est consignée telle quelle : succès complets (`proposed`, audio mix livré, budgets tenus) et échecs explicites avec motifs — aucun partiel n'est promu comme succès. La tâche livre les artefacts et s'arrête : **l'acceptation musicale est l'écoute humaine de la tâche suivante**, aucun verdict d'écoute n'est revendiqué ici.

## LLM configuré (statut public, sans valeurs)

- Statut : `{"configured": true, "env_files_found": [], "missing_env_names": [], "env_var_names": ["ANAMU_LLM_PROVIDER", "ANAMU_LLM_MODEL", "ANAMU_LLM_BASE_URL", "ANAMU_LLM_API_KEY", "ANAMU_LLM_API_VERSION", "ANAMU_LLM_TIMEOUT_SECONDS"], "search_order": ["repo_root/.env", "cwd/.env", "process environment (prioritaire)"], "provider": "openrouter", "model": "openai/gpt-4o-mini", "api_version": null, "api_key_present": true, "reason": "LLM configuré.", "timeout_per_attempt_seconds": 60.0, "temperature": 0.0}`.
- Aucun secret ni prompt en clair dans cette synthèse ni dans les run-reports : seuls provider/modèle/version et empreintes sha256 (prompt, Intent, essais) sont consignés (`_public_intent_report`).

## Garde-fous appliqués à tous les runs

- Sérialisation : un seul `compose()` à la fois ; chaque création tourne dans un sous-processus fils `--worker` chronométré par le parent (timeout explicite `--timeout` par création).
- Réanalyse bornée chantier 43 : sous-processus unique par création (`reanalyse_bounded`), enveloppe RAM ≤ 50 % / CPU ≤ 50 %, temps ≤ 60 s, rapport ≤ 25 Mio, jamais relancée en parallèle.
- Symbolique chantier 44 : ≤ 2,0 s (≤ 16 créneaux) ; prompts bornés à 12 mesures × 1 accord/mesure = 12 créneaux. Temps réseau LLM publié séparément (étape intent, budget global d'essais = max_attempts × timeout par essai), jamais imputé au symbolique.
- Sorties bornées sous `$TMPDIR/r45-llm-campaign` (espace imposé), threads des sous-processus bornés à 1, aucun scan disque récursif.

## sonata-piano-c-major — Sonate pour piano seul, do majeur : SUCCÈS COMPLET

- Verdict du run-report : `proposed` ; contrôle campagne : complet.
- Dossier de run : `/mnt/new-home/leon-linux/home/leon/projects/devagent/data/tmp/r45-llm-campaign/sonata-piano-c-major/run-report.json` (run-report.json complet relu pour cette synthèse).
- Mix : 2160944 o, sha256 `69cb942ca408af7253a5ca104f57aacb8614d92e9d1ef1fecdf049f7204f2c67` ; MIDI : 358 o.

| Étape | Statut | Wall (s) | Budget publié |
|---|---|---:|---|
| intent | ok | 2.941 | — (voir budgets ci-dessous) |
| traits | skipped | 0.004 | — (voir budgets ci-dessous) |
| plan | ok | 0.003 | 10.0 s within=True |
| symbolic | ok | 0.185 | 2.0 s within=True |
| reanalyse | ok | 1.726 | 60.0 s within=True |
| facade | ok | 0.141 | 60.0 s within=True |
| critique | ok | 0.058 | 30.0 s within=True |
| audio | ok | 0.553 | 20.0 s within=True |
| review | ok | 0.205 | — (voir budgets ci-dessous) |

- Budgets publiés du run : `{"audio": "plafond déterministe publié, hors budget symbolique", "audio_seconds": 20.0, "critique_seconds": 30.0, "excluded_from_symbolic": ["intent_llm_network", "reanalyse", "audio"], "facade_seconds": 60.0, "llm": {"excluded_from_symbolic": true, "timeout_default_seconds": 30.0, "timeout_max_seconds": 120.0}, "plan_seconds": 10.0, "reanalyse": "chantier 43 : ≤60 s, ≤25 Mio, enveloppe 50 %, hors budget symbolique", "reanalyse_seconds": 60.0, "symbolic": {"17-32_slots_seconds": 5.0, "<=16_slots_seconds": 2.0, "max_slots": 32, "published_budget_seconds": 2.0, "slots": 12}, "version": "anamu.composition-time-budgets/1"}`.
- Attendu du prompt : forme `sonata`, tonique `C`, mode `major`, instrumentation ['piano'].
- Intent LLM : mode=`llm`, provider=`openrouter`, modèle=`openai/gpt-4o-mini`, essais=3 max, timeout/essai=60.0 s, budget global=180.0 s, essai sélectionné=1, prompt_sha256=`ba3a34c7d892863fb253f24e658f845018019219ed4c3f9fc67a5d1a1e2467f4`, intent_sha256=`3bde36b5cce5ed0adb1ed2845f0e267f6996bf57de4174ae7134fcbc07f5176b`.
- Temps réseau LLM (étape intent, hors budget symbolique) : 2.941 s.
  - essai 1 : outcome=`accepted` selected=True erreurs=[] sortie_sha256=`3a569a2ee7d222a3…` (368 car., tronquée=False).

## free-trio-d-dorian — Forme libre, trio violon/violoncelle/piano, ré dorien : SUCCÈS COMPLET

- Verdict du run-report : `proposed` ; contrôle campagne : complet.
- Dossier de run : `/mnt/new-home/leon-linux/home/leon/projects/devagent/data/tmp/r45-llm-campaign/free-trio-d-dorian/run-report.json` (run-report.json complet relu pour cette synthèse).
- Mix : 2160944 o, sha256 `96cabe7f699aaa701c41e1f0df3e6e535941e697c92e0511c89d1f971adc432a` ; MIDI : 358 o.

| Étape | Statut | Wall (s) | Budget publié |
|---|---|---:|---|
| intent | ok | 6.209 | — (voir budgets ci-dessous) |
| traits | skipped | 0.009 | — (voir budgets ci-dessous) |
| plan | ok | 0.091 | 10.0 s within=True |
| symbolic | ok | 0.036 | 2.0 s within=True |
| reanalyse | ok | 1.949 | 60.0 s within=True |
| facade | blocked | 0.173 | 60.0 s within=True |
| critique | ok | 0.003 | 30.0 s within=True |
| audio | ok | 0.666 | 20.0 s within=True |
| review | ok | 0.016 | — (voir budgets ci-dessous) |

- Budgets publiés du run : `{"audio": "plafond déterministe publié, hors budget symbolique", "audio_seconds": 20.0, "critique_seconds": 30.0, "excluded_from_symbolic": ["intent_llm_network", "reanalyse", "audio"], "facade_seconds": 60.0, "llm": {"excluded_from_symbolic": true, "timeout_default_seconds": 30.0, "timeout_max_seconds": 120.0}, "plan_seconds": 10.0, "reanalyse": "chantier 43 : ≤60 s, ≤25 Mio, enveloppe 50 %, hors budget symbolique", "reanalyse_seconds": 60.0, "symbolic": {"17-32_slots_seconds": 5.0, "<=16_slots_seconds": 2.0, "max_slots": 32, "published_budget_seconds": 2.0, "slots": 12}, "version": "anamu.composition-time-budgets/1"}`.
- Attendu du prompt : forme `free`, tonique `D`, mode `dorian`, instrumentation ['cello', 'piano', 'violin'].
- Intent LLM : mode=`llm`, provider=`openrouter`, modèle=`openai/gpt-4o-mini`, essais=3 max, timeout/essai=60.0 s, budget global=180.0 s, essai sélectionné=2, prompt_sha256=`fbabf3746cccfd85a06471530c0020ac0cc3473eb2965db64a9107fcaa983705`, intent_sha256=`6d47a78811a412d9d732c7aecdf5dcea8515e58f7656a3782ad0191cdc073549`.
- Temps réseau LLM (étape intent, hors budget symbolique) : 6.209 s.
  - essai 1 : outcome=`rejected` selected=False erreurs=['style_frame: texte vide interdit — chaîne non vide attendue'] sortie_sha256=`d5209b6d67c85a14…` (396 car., tronquée=False).
  - essai 2 : outcome=`accepted` selected=True erreurs=[] sortie_sha256=`17369066fc27c50b…` (456 car., tronquée=False).

## binary-voices-g-mixolydian — Pièce binaire vocale (soprano/alto) et piano, sol mixolydien : SUCCÈS COMPLET

- Verdict du run-report : `proposed` ; contrôle campagne : complet.
- Dossier de run : `/mnt/new-home/leon-linux/home/leon/projects/devagent/data/tmp/r45-llm-campaign/binary-voices-g-mixolydian/run-report.json` (run-report.json complet relu pour cette synthèse).
- Mix : 2160944 o, sha256 `a710f9585ffebaf81d203a09f12208198bcffc82d5ce99ec7caf77ae0b79e737` ; MIDI : 358 o.

| Étape | Statut | Wall (s) | Budget publié |
|---|---|---:|---|
| intent | ok | 3.046 | — (voir budgets ci-dessous) |
| traits | skipped | 0.004 | — (voir budgets ci-dessous) |
| plan | ok | 0.075 | 10.0 s within=True |
| symbolic | ok | 0.041 | 2.0 s within=True |
| reanalyse | ok | 1.782 | 60.0 s within=True |
| facade | blocked | 0.131 | 60.0 s within=True |
| critique | ok | 0.003 | 30.0 s within=True |
| audio | ok | 0.507 | 20.0 s within=True |
| review | ok | 0.013 | — (voir budgets ci-dessous) |

- Budgets publiés du run : `{"audio": "plafond déterministe publié, hors budget symbolique", "audio_seconds": 20.0, "critique_seconds": 30.0, "excluded_from_symbolic": ["intent_llm_network", "reanalyse", "audio"], "facade_seconds": 60.0, "llm": {"excluded_from_symbolic": true, "timeout_default_seconds": 30.0, "timeout_max_seconds": 120.0}, "plan_seconds": 10.0, "reanalyse": "chantier 43 : ≤60 s, ≤25 Mio, enveloppe 50 %, hors budget symbolique", "reanalyse_seconds": 60.0, "symbolic": {"17-32_slots_seconds": 5.0, "<=16_slots_seconds": 2.0, "max_slots": 32, "published_budget_seconds": 2.0, "slots": 12}, "version": "anamu.composition-time-budgets/1"}`.
- Attendu du prompt : forme `binary`, tonique `G`, mode `mixolydian`, instrumentation ['piano', 'voice_alto', 'voice_soprano'].
- Intent LLM : mode=`llm`, provider=`openrouter`, modèle=`openai/gpt-4o-mini`, essais=3 max, timeout/essai=60.0 s, budget global=180.0 s, essai sélectionné=1, prompt_sha256=`49f9109d9a6155378a69a1fb8795ddd376d0e4fe72d7b51d00de9569b44b4a74`, intent_sha256=`1cca76e08bcd866684a6dd9b53a38fdefa0e8c7b519d858de735d581e2f2907d`.
- Temps réseau LLM (étape intent, hors budget symbolique) : 3.046 s.
  - essai 1 : outcome=`accepted` selected=True erreurs=[] sortie_sha256=`f4adf384709af137…` (369 car., tronquée=False).

## invalide-volontaire-reessai — invalide-volontaire-reessai : SUCCÈS COMPLET

- Verdict du run-report : `proposed` ; contrôle campagne : complet.
- Dossier de run : `/mnt/new-home/leon-linux/home/leon/projects/devagent/data/tmp/r45-llm-campaign/invalide-volontaire-reessai/run-report.json` (run-report.json complet relu pour cette synthèse).
- Mix : 2160944 o, sha256 `a710f9585ffebaf81d203a09f12208198bcffc82d5ce99ec7caf77ae0b79e737` ; MIDI : 358 o.

| Étape | Statut | Wall (s) | Budget publié |
|---|---|---:|---|
| intent | ok | 0.0 | — (voir budgets ci-dessous) |
| traits | skipped | 0.004 | — (voir budgets ci-dessous) |
| plan | ok | 0.063 | 10.0 s within=True |
| symbolic | ok | 0.031 | 2.0 s within=True |
| reanalyse | ok | 1.715 | 60.0 s within=True |
| facade | blocked | 0.158 | 60.0 s within=True |
| critique | ok | 0.003 | 30.0 s within=True |
| audio | ok | 0.513 | 20.0 s within=True |
| review | ok | 0.042 | — (voir budgets ci-dessous) |

- Budgets publiés du run : `{"audio": "plafond déterministe publié, hors budget symbolique", "audio_seconds": 20.0, "critique_seconds": 30.0, "excluded_from_symbolic": ["intent_llm_network", "reanalyse", "audio"], "facade_seconds": 60.0, "llm": {"excluded_from_symbolic": true, "timeout_default_seconds": 30.0, "timeout_max_seconds": 120.0}, "plan_seconds": 10.0, "reanalyse": "chantier 43 : ≤60 s, ≤25 Mio, enveloppe 50 %, hors budget symbolique", "reanalyse_seconds": 60.0, "symbolic": {"17-32_slots_seconds": 5.0, "<=16_slots_seconds": 2.0, "max_slots": 32, "published_budget_seconds": 2.0, "slots": 12}, "version": "anamu.composition-time-budgets/1"}`.
- Transport factice déterministe : 2 appel(s) (plafond MAX_ATTEMPTS=3), essai sélectionné=2, Intent corrigé sha256=`6f7cf9031daa52d557ca0dc89a2d8af1fb7567acd04f31fca2cfc0c6cb526665` (forme `None`, instrumentation None).
- Trace rejet -> réessai -> correction (sortie brute bornée à 2000 car. par essai, sha256/longueur consignés ; le hors-schéma n'a jamais été exécuté — seul l'Intent corrigé a été mené jusqu'à l'audio ci-dessus) :
  - essai 1 : outcome=`rejected` selected=False motifs=['instrumentation: liste non vide de chaînes attendue, reçu str — forme attendue ["piano"] (liste JSON, jamais une chaîne)', "lockings.tonality.tonic: champ non verrouillable inconnu — clé pointée interdite : verrouiller le champ de premier niveau 'tonality' entier avec sa valeur complète valide (jamais 'tonality.tonic') — clés admises (premier niveau uniquement) {acceptance_criteria, constraints, desired_motifs_traits, duration, form, instrumentation, lockings, style_frame, tonality}, valeurs complètes valides du champ"] sortie_sha256=`efd85a7ef4a9cbc8…` (359 car., tronquée=False).
  - essai 2 : outcome=`accepted` selected=True motifs=[] sortie_sha256=`b3d995e9f51b49ff…` (387 car., tronquée=False).

## Limites non prouvées (nommées, jamais promues)

- Réseau/modèle : seuls le provider/modèle configurés à l'exécution (ci-dessus) sont prouvés ; tout autre modèle, tout autre endpoint restent non prouvés. Sans configuration LLM ni réseau joignable, chaque création LLM échoue nommément (`llm_unavailable`) — aucun succès simulé.
- Qualité avant écoute : aucun verdict musical, aucune écoute n'est revendiquée par cette campagne ; l'acceptation est l'écoute humaine de la tâche suivante, sur les mix/MIDI consignés ci-dessus.
- Temps : publiés par étape dans les run-reports ci-dessus, sur cette machine au moment du run ; budgets opposables chantier 44 (symbolique) et chantier 43 (réanalyse) vérifiés par le contrôle campagne, temps réseau LLM toujours séparé.

Contrôles de campagne : {'sonata-piano-c-major': True, 'free-trio-d-dorian': True, 'binary-voices-g-mixolydian': True, 'invalide-volontaire-reessai': True}.
