# R46 — Benchmark d'échelle borné : reproduction 12/32 et sondes 48/64/96/120

Rejoué par `analysis/validation/r46_benchmark_scale.py` : chemin produit structuré sans réseau (`compose()` : Intent -> plan -> symbolique -> critique -> exports -> réanalyse bornée enveloppe 42/43 -> audio numpy actuel), seed 42, `duration.bars=N`, `bars_per_chord=1`. Un sous-processus worker à la fois, timeout explicite par échelle consigné ci-dessous, sorties lourdes sous `$TMPDIR/r46-benchmark-echelle` purgées après mesure. Aucune modification du moteur ni d'aucun budget existant.

Machine/enveloppe : {'platform': 'Linux-6.17.0-35-generic-x86_64-with-glibc2.39', 'python': '3.14.6', 'cpus': 4, 'loadavg_1_5_15': [1.53, 1.6, 2.0], 'ram_total_kib': 8056276, 'numpy': '2.5.5'} ; un sous-processus worker à la fois, séquentiel ; threads numpy/OpenMP bornés à 1 dans l'environnement du worker ; réanalyse bornée chantier 42/43 (RAM em<=50 %, CPU <=50 %, ≤60 s) en interne de compose ; aucun scan récursif ; sorties sous /mnt/new-home/leon-linux/home/leon/projects/devagent/data/tmp/r46-benchmark-echelle purgées sauf --keep.

## Temps par étape, compteurs et événements par échelle

| Créneaux cible | Mode | Statut | Timeout worker | Intent | Traits | Plan | Symbolic | Facade | Réanalyse | Critique | Audio | Review | harmonize_soprano (appels, s cumulées) | voicings_for | check_voice_leading | check_foreign_resolutions | classify_foreign_tones | Événements exportés |
|---:|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 12 | reference | termine (run=proposed, créneaux plan réels=12) | 240 s | 0.0 (ok) | 0.004 (skipped) | 0.002 (ok) | 0.292 (ok) | 0.158 (ok) | 1.752 (ok) | 0.064 (ok) | 0.5 (ok) | 0.013 (ok) | 0 (0.0 s) | 21 | 2606 | 2606 | 2606 | 48 |
| | | statut run=proposed ; symbolic=ok slots_reels=12 | | | | | | | | | | | | | | | | |
| 32 | reference | termine (run=proposed, créneaux plan réels=32) | 300 s | 0.0 (ok) | 0.005 (skipped) | 0.004 (ok) | 1.031 (ok) | 0.181 (ok) | 2.078 (ok) | 0.057 (ok) | 1.101 (ok) | 0.027 (ok) | 0 (0.0 s) | 21 | 7294 | 7294 | 7294 | 128 |
| | | statut run=proposed ; symbolic=ok slots_reels=32 | | | | | | | | | | | | | | | | |
| 48 | probe | termine (run=proposed, créneaux plan réels=48) | 360 s | 0.0 (ok) | 0.004 (skipped) | 0.005 (ok) | 1.674 (ok) | 0.251 (ok) | 2.122 (ok) | 0.071 (ok) | 2.008 (ok) | 0.039 (ok) | 0 (0.0 s) | 21 | 10710 | 10710 | 10710 | 192 |
| | | sonde : budget symbolique forcé explicite 900.0 s, audio 900.0 s (mesure seule) | | | | | | | | | | | | | | | | |
| | | statut run=proposed ; symbolic=ok slots_reels=48 | | | | | | | | | | | | | | | | |
| 64 | probe | termine (run=proposed, créneaux plan réels=64) | 420 s | 0.0 (ok) | 0.004 (skipped) | 0.007 (ok) | 3.158 (ok) | 0.245 (ok) | 2.28 (ok) | 0.063 (ok) | 2.405 (ok) | 0.054 (ok) | 0 (0.0 s) | 21 | 15242 | 15242 | 15242 | 256 |
| | | sonde : budget symbolique forcé explicite 900.0 s, audio 900.0 s (mesure seule) | | | | | | | | | | | | | | | | |
| | | statut run=proposed ; symbolic=ok slots_reels=64 | | | | | | | | | | | | | | | | |
| 96 | probe | termine (run=proposed, créneaux plan réels=96) | 540 s | 0.0 (ok) | 0.004 (skipped) | 0.01 (ok) | 7.12 (ok) | 0.372 (ok) | 2.719 (ok) | 0.082 (ok) | 3.633 (ok) | 0.082 (ok) | 0 (0.0 s) | 21 | 23190 | 23190 | 23190 | 384 |
| | | sonde : budget symbolique forcé explicite 900.0 s, audio 900.0 s (mesure seule) | | | | | | | | | | | | | | | | |
| | | statut run=proposed ; symbolic=ok slots_reels=96 | | | | | | | | | | | | | | | | |
| 120 | probe | termine (run=proposed, créneaux plan réels=120) | 660 s | 0.0 (ok) | 0.004 (skipped) | 0.012 (ok) | 10.589 (ok) | 0.425 (ok) | 2.947 (ok) | 0.095 (ok) | 5.101 (ok) | 0.227 (ok) | 0 (0.0 s) | 21 | 29151 | 29151 | 29151 | 480 |
| | | sonde : budget symbolique forcé explicite 900.0 s, audio 900.0 s (mesure seule) | | | | | | | | | | | | | | | | |
| | | statut run=proposed ; symbolic=ok slots_reels=120 | | | | | | | | | | | | | | | | |

Compteurs lus dans le worker (flush continu sous `$TMPDIR/r46-benchmark-echelle/counters-<échelle>.json`, valables même en cas de timeout tué) et recoupés avec les `generation_metrics` publiés par l'étape symbolic ; les murs par étape sont ceux du `run-report.json` publié par chaque run, relu par le parent après retour du worker.

## Constat MIDI (relecture du fichier généré par échelle)

| Créneaux | Fichier | Octets | Pistes | Canaux (note_on/program_change) | note_on | program_change | program_change par piste |
|---:|---|---:|---:|---|---:|---:|---|
| 12 | `composition.mid` (type 0) | 358 | 1 | [0] | 48 | **0** | [0] |
| 32 | `composition.mid` (type 0) | 898 | 1 | [0] | 128 | **0** | [0] |
| 48 | `composition.mid` (type 0) | 1330 | 1 | [0] | 192 | **0** | [0] |
| 64 | `composition.mid` (type 0) | 1762 | 1 | [0] | 256 | **0** | [0] |
| 96 | `composition.mid` (type 0) | 2626 | 1 | [0] | 384 | **0** | [0] |
| 120 | `composition.mid` (type 0) | 3274 | 1 | [0] | 480 | **0** | [0] |

**0 `program_change` sur le chemin actuel** — attendu confirmé sur les 6 MIDI relus (valeurs : [0, 0, 0, 0, 0, 0]) : aucun canal ni programme n'est émis par l'export MIDI ; l'instrumentation reste déclarative (Intent/parts), jamais déduite d'un programme. Le rendu Timidity/SoundFont GM reste donc hors de ce chemin (le son livré ici est l'audio numpy actuel de `compose()`).

## Proposition de paliers budget (à partir des mesures, aucun budget modifié ici)

Budgets moteur avant/après ce run : `{'SYMBOLIC_MAX_SLOTS': 32, 'SYMBOLIC_BUDGET_SECONDS brutes': '{(0, 16): 2.0, (17, 32): 5.0}'}` → `{'SYMBOLIC_MAX_SLOTS': 32, 'SYMBOLIC_BUDGET_SECONDS brutes': '{(0, 16): 2.0, (17, 32): 5.0}'}` ; inchangés (True ; paliers historiques ≤16 : 2,0 s et 17-32 : 5,0 s intacts). Formule de proposition publiée : budget = mur symbolique mesuré à la plus grande échelle terminée du palier × 1,5, arrondi au 0,5 s supérieur, sur la machine ci-dessus.

- Palier 33-64 : **propose_sur_mesures**, budget proposé **5.0 s** (mesuré 3.158 s à 64 créneaux) — mur symbolique de l'étape compose « symbolic » (génération + exports) au worker de cette échelle
- Palier 65-120 : **propose_sur_mesures**, budget proposé **16.0 s** (mesuré 10.589 s à 120 créneaux) — mur symbolique de l'étape compose « symbolic » (génération + exports) au worker de cette échelle
- Palier maximal prouvé : **120 créneaux**. Au-delà, l'écart à 60-120 créneaux est déclaré non livré tant qu'une échelle refusée/timeoutée ci-dessus n'a pas de mesure terminée ; aucune échelle ne tient par extrapolation.

## Limites

- Les sondes >32 créneaux mesurent avec un budget forcé explicite consigné par échelle : le refus produit actuel (`refused_over_symbolic_limit`) reste la règle hors sonde et n'est pas modifié par cette tâche.
- Réanalyse (chantier 42/43, ≤60 s/enveloppe 50 %) et audio (numpy actuel, plafond produit 20 s sur les échelles de référence) sont chronométrés par étape dans le tableau, hors budget symbolique ; le rendu Timidity/SoundFont GM n'est pas exercé (0 program_change relu ci-dessus).
- Wall total du rejeu : 57.568 s ; timeouts consignés : {'12': 240.0, '32': 300.0, '48': 360.0, '64': 420.0, '96': 540.0, '120': 660.0} ; données machine-relisibles dans `r46-benchmark-echelle.json`.
