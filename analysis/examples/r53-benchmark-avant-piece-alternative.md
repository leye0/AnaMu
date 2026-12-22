# R53 — Benchmark figé avant pièce alternative

Relecture bornée (`analysis/validation/r53_benchmark_before.py`, commande unique `timeout 600 python3 analysis/validation/r53_benchmark_before.py`, un worker `compose()` à la fois, threads à 1, sorties temporaires purgées sous `$TMPDIR`) : 20 pièces committées r46–r52 relues au MIDI, run-reports relus, reproduction bornée du chemin routé rock r52. **Aucun code produit modifié, aucune pièce nouvelle composée, aucune promotion revendiquée.**

- Vélocités : les 20 pièces relues ont toutes, piste par piste, min=médiane=max=**64**, écart-type **0,0** (constat confirmé chiffre par chiffre,table ci-dessous).
- Touches canal 9 distinctes par pièce : `{'r46-piece-vocale': 0, 'r46-sonate-violon-piano': 0, 'r46-trio': 0, 'r48-sonate-violon-piano': 0, 'r48-variation-trio': 0, 'r49-piece-moderne': 0, 'r50-jazz-blues': 3, 'r50-piece-moderne': 3, 'r51-classique': 0, 'r51-jazz-blues': 0, 'r51-moderne': 3, 'r51-rock': 4, 'r51-samba': 3, 'r52-classique': 0, 'r52-film': 0, 'r52-jazz-blues': 2, 'r52-moderne': 3, 'r52-rock': 4, 'r52-samba': 3, 'r52-voix': 0}`.
- Sans piste `double_bass` : **15/20** `['r46-piece-vocale', 'r46-sonate-violon-piano', 'r46-trio', 'r48-sonate-violon-piano', 'r48-variation-trio', 'r49-piece-moderne', 'r50-piece-moderne', 'r51-classique', 'r51-moderne', 'r51-samba', 'r52-classique', 'r52-film', 'r52-moderne', 'r52-samba', 'r52-voix']` ; basse publiée par mesure au run-report : **3/20** `['r51-jazz-blues', 'r52-jazz-blues', 'r52-rock']`.
- Voix lead unique : `[]` ; deux guitares : `[]` ; types de subtilités écrites relisibles au MIDI : **0**.
- Squelettes inter-pièces : max=1.0 (seuil 0.8), paires > seuil : 6 (publiées au JSON).
- Dépasseurs nommés (budgets r43/r44/r46 + conversion ≤20 s) : `[]`
- Temps réels du rejeu (s) : `{'relecture_20_pieces_midi_runreports': 0.387, 'relecture_budgets_publies_r43_r44_r46': 0.711, 'reproduction_bornee_rock_r52_worker_unique': 3.838}` (total 4.994 s).

## Pièces r46–r52 relues au MIDI committé

| Pièce | Chantier | Notes | Vél. min/méd/max/σ (pièce) | Touches canal 9 | Double-bass (couv.) | Voix/guitares | Créneaux | Générique | Conv. max (s) |
|---|---|---:|---|---|---|---|---:|---:|---:|
| `r46-piece-vocale` | r46 | 64 | 64/64/64/0.0 | `[]` | [] (None) | voix×4 guit×0 | 16 | 16/16 | 0.522 |
| `r46-sonate-violon-piano` | r46 | 1216 | 64/64/64/0.0 | `[]` | [] (None) | voix×0 guit×0 | 96 | 96/96 | 2.948 |
| `r46-trio` | r46 | 348 | 64/64/64/0.0 | `[]` | [] (None) | voix×0 guit×0 | 36 | 36/36 | 1.242 |
| `r48-sonate-violon-piano` | r48 | 1216 | 64/64/64/0.0 | `[]` | [] (None) | voix×0 guit×0 | 96 | 85/96 | 2.975 |
| `r48-variation-trio` | r48 | 348 | 64/64/64/0.0 | `[]` | [] (None) | voix×0 guit×0 | 36 | 25/36 | 1.172 |
| `r49-piece-moderne` | r49 | 448 | 64/64/64/0.0 | `[]` | [] (None) | voix×0 guit×1 | 40 | 15/40 | 1.203 |
| `r50-jazz-blues` | r50 | 537 | 64/64/64/0.0 | `[38, 42, 44]` | ['double_bass_1'] (1.0) | voix×0 guit×0 | 24 | 2/24 | 0.725 |
| `r50-piece-moderne` | r50 | 696 | 64/64/64/0.0 | `[38, 42, 44]` | [] (None) | voix×0 guit×1 | 40 | 6/40 | 0.956 |
| `r51-classique` | r51 | 608 | 64/64/64/0.0 | `[]` | [] (None) | voix×0 guit×0 | 48 | 3/48 | 1.875 |
| `r51-jazz-blues` | r51 | 324 | 64/64/64/0.0 | `[]` | ['double_bass_1'] (1.0) | voix×0 guit×0 | 36 | 0/36 | 0.947 |
| `r51-moderne` | r51 | 688 | 64/64/64/0.0 | `[38, 42, 44]` | [] (None) | voix×0 guit×1 | 40 | 6/40 | 1.055 |
| `r51-rock` | r51 | 816 | 64/64/64/0.0 | `[36, 38, 42, 46]` | ['double_bass_1'] (0.95) | voix×0 guit×1 | 20 | 5/20 | 0.699 |
| `r51-samba` | r51 | 366 | 64/64/64/0.0 | `[42, 70, 76]` | [] (None) | voix×0 guit×0 | 20 | 5/20 | 0.706 |
| `r52-classique` | r52 | 608 | 64/64/64/0.0 | `[]` | [] (None) | voix×0 guit×0 | 48 | 1/48 | 1.656 |
| `r52-film` | r52 | 440 | 64/64/64/0.0 | `[]` | [] (None) | voix×0 guit×0 | 32 | 0/32 | 1.523 |
| `r52-jazz-blues` | r52 | 864 | 64/64/64/0.0 | `[42, 44]` | ['double_bass_1'] (1.0) | voix×0 guit×0 | 48 | 0/48 | 1.502 |
| `r52-moderne` | r52 | 688 | 64/64/64/0.0 | `[38, 42, 44]` | [] (None) | voix×0 guit×1 | 40 | 0/40 | 1.05 |
| `r52-rock` | r52 | 768 | 64/64/64/0.0 | `[36, 38, 42, 46]` | ['double_bass_1'] (0.95) | voix×0 guit×1 | 20 | 0/20 | 0.601 |
| `r52-samba` | r52 | 366 | 64/64/64/0.0 | `[42, 70, 76]` | [] (None) | voix×0 guit×0 | 20 | 0/20 | 0.668 |
| `r52-voix` | r52 | 100 | 64/64/64/0.0 | `[]` | [] (None) | voix×4 guit×0 | 32 | 0/32 | 1.301 |

Détail par piste (vélocités min/médiane/max/σ, programmes, canaux), suites de degrés complètes, generic_unproven par section, silences (mesures sans onset), temps publiés par étape et conversions : JSON figé `r53-benchmark-avant-piece-alternative.json` (relu par la tâche de garde-fou, jamais réécrit).

## Reproduction bornée — chemin routé rock r52 (compose complet)

- Statut worker : `proposed` ; timeout explicite 180.0 s, wall worker 3.82 s, seed 52 ; motif : compose() routé rock_funk terminé, statut='proposed', erreur=None ; sorties temporaires purgées après résumé
- Étapes réelles (s) : `{'intent': {'wall_seconds': 0.0, 'status': 'ok', 'budget': None}, 'plan': {'wall_seconds': 0.25, 'status': 'ok', 'budget': {'budget_seconds': 10.0, 'budget_status': 'within_budget', 'step': 'plan', 'wall_seconds': 0.25, 'within_budget': True}}, 'symbolic': {'wall_seconds': 0.288, 'status': 'ok', 'budget': {'budget_seconds': 5.0, 'budget_status': 'within_budget', 'slots': 20, 'step': 'symbolic', 'wall_seconds': 0.176, 'within_budget': True}}, 'critique': {'wall_seconds': 0.094, 'status': 'ok', 'budget': {'budget_seconds': 30.0, 'budget_status': 'within_budget', 'step': 'critique', 'wall_seconds': 0.094, 'within_budget': True}}, 'conversion_timidity_audio_stems_mix': {'wall_seconds': 2.553, 'status': 'ok', 'budget': {'budget_seconds': 20.0, 'budget_status': 'within_budget', 'step': 'audio', 'wall_seconds': 2.553, 'within_budget': True}}, 'facade': {'wall_seconds': 0.037, 'status': 'skipped', 'budget': {'budget_seconds': 60.0, 'budget_status': 'within_budget', 'step': 'facade', 'wall_seconds': 0.037, 'within_budget': True}}, 'reanalyse': {'wall_seconds': 0.0, 'status': 'skipped', 'budget': None}}`
- Budgets publiés (s) : `None` ; conversions Timidity : 4 conversion(s), max 0.596 s.
- Créneaux reproduits : 20 ; générique total reproduit : 0 ; MIDI reproduit (purgé) sha256 `a0e865b22d78431e67371001fc50161e0600add7269297534d3030e264646bcb`.
- Comparaison vs publié r52-rock : `{'source_publiee': 'analysis/examples/r52-rock/run-report.json (même demande routée)', 'note': 'même demande routée rock_funk rejouée en worker borné ; écarts = temps reproduit − temps publié au run-report r52', 'intent': {'publie_r52_secondes': 0.001, 'reproduit_secondes': 0.0, 'ecart_secondes': -0.001}, 'plan': {'publie_r52_secondes': 0.181, 'reproduit_secondes': 0.25, 'ecart_secondes': 0.069}, 'symbolic': {'publie_r52_secondes': 0.281, 'reproduit_secondes': 0.288, 'ecart_secondes': 0.007}, 'critique': {'publie_r52_secondes': 0.095, 'reproduit_secondes': 0.094, 'ecart_secondes': -0.001}, 'audio': {'publie_r52_secondes': 2.226, 'reproduit_secondes': 2.553, 'ecart_secondes': 0.327}, 'conversion_max_publiee_secondes': 0.601, 'conversion_max_reproduite_secondes': 0.596, 'slots_publies': 20, 'slots_reproduits': 20}`
- Dépasseurs reproduction : `[]`

## Cause racine nommée (compteurs du JSON figé)

CAUSE RACINE (contenu écrit manquant, mesuré piece par piece ci-dessus) : 15/20 pièces sans piste double_bass — aucune basse gouvernante continue publiée par mesure sur la majorité du corpus constaté (3 pièces seulement portent des occurrences de basse par mesure au run-report) ; batterie canal 9 absente ou réduite à <=3 touches sur la majorité des pièces (touches distinctes par pièce publiées ci-dessus, max observé 4) ; voix SATB jamais en voix lead unique composée, jamais deux pistes guitare à rôles alternés ; types de subtilités écrites relisibles au MIDI = 0 dans les 20 pièces relues (vélocité 64 uniforme, écart-type 0 partout) — le défaut est dans le contenu écrit du chemin actuel, pas dans les temps (aucun dépassement mesuré ci-dessous)

## Budgets publiés r43/r44/r46

- Symbolique : ≤2,0 s (≤16 créneaux) / ≤5,0 s (17-32) / ≤5,0 s (33-64) / ≤16,0 s (65-120) ; plan ≤10 s ; critique ≤30 s ; façade ≤60 s ; réanalyse ≤60 s ; audio ≤20 s ; conversion Timidity ≤20 s/conversion ; Intent structuré sans budget publié séparé (mesuré).

## Limites

- la basse « gouvernante publiée par mesure » exige au chantier 53 une ligne complète publiée intégralement ; ici la candidate est mesurée au MIDI (piste double_bass, couverture des mesures sonnantes) et la publication par mesure est cherchée aux sélecteurs de run-report (occurrences basse / walking publiées), jamais déduite du seul nom
- la ligne de basse d'un piano (piste unique) n'est pas séparable au MIDI relu : les pièces piano sans double_bass sont comptées sans basse gouvernante distincte, la plus basse piste réelle est publiée
- les subtilités écrites sont cherchées dans les octets MIDI (messages de contrôle/bend/aftertouch) et dans la statistique des vélocités ; les ornements compensés en hauteurs sans message dédié ne sont pas comptés comme type écrit relisible — limite nommée
- la reproduction rejoue compose() complet du chemin routé rock r52 avec skip_reanalyse (étape bornée hors budget symbolique, déjà publiée aux run-reports) ; l'étape audio porte les conversions Timidity stems+mix, publiées par conversion
- benchmark figé : relu par la tâche de garde-fou du chantier 53, jamais réécrit par elle (--verify-only ne fait que relire)

_Benchmark figé avant correction : la pièce alternative du chantier 53 devra prouver basse gouvernante publiée par mesure, batterie complète ≥5 touches canal 9 en patterns séparés, voix lead + 2 guitares à rôles alternés, ≥3 types de subtilités écrites et vélocités différenciées (σ>0) relues au MIDI committé — références chiffrées ci-dessus._
