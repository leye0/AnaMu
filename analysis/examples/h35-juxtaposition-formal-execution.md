# H35 — Juxtapositions seulement sur frontière formelle déclarée — 20 décembre 2026

## Changement moteur (rétrocompatible)

`analysis/anamu_analysis/tonal_region_paths.py` : `compare_boundary` et
`tonal_region_paths` acceptent un paramètre optionnel explicite
`formal_boundaries=()` — des indices de trames **déclarés** par l'appelant
(indice de la première trame de la région suivante, la convention de
`anamu.tonal.modulation.align_form_boundaries`). Aucune forme n'est inférée :
ni arrivée, ni lecture double, ni jonction chromatique, ni silence ne devient
une frontière formelle.

- **Défaut (`formal_boundaries=()`)** : comportement inchangé à l'identique —
  `juxtaposition='not_established_without_formal_boundary'`, aucune clé
  formelle ajoutée. Les appels existants de `detectors.py` (qui appellent sans
  le paramètre) sont inchangés ; vérifié par diff JSON contre `HEAD` (voir
  ci-dessous).
- **Avec frontières déclarées** : chaque comparaison publiée ajoute
  `formal_boundaries`, `formal_boundaries_out_of_range`,
  `region_boundary_frame_index`/`_tick` (première trame de la région de
  destination = `anchor_index + 1` de la première arrivée de destination),
  `coincides_with_declared_formal_boundary`, un verdict motivé
  `juxtaposition`/`juxtaposition_verdict` et `form_alignment` délégué sans
  recopie au noyau (`align_form_boundaries` de `anamu.tonal.modulation`).

Verdict de juxtaposition (`_juxtaposition_verdict`) — **toutes** les conditions
sont requises :

1. les deux centres sont ancrés par des arrivées V7–I uniques (seul cas qui
   atteint la comparaison dans `tonal_region_paths`) ;
2. aucune lecture double (`dual_roles`) dans la fenêtre bornée ;
3. aucune jonction chromatique étroite qualifiée dans la fenêtre (condition
   de la tâche jonctions chromatiques H35, commit local `d66e4f4e` :
   même cardinalité, 1–2 remplacements par demi-ton, classe commune, gap nul,
   gauche compatible départ / droite compatible destination) ;
4. la frontière de région coïncide avec une frontière formelle déclarée ;
5. aucun gap de silence invoqué : un gap dans la fenêtre bloque le verdict
   (motif `silence_gap_in_window_not_a_formal_boundary`) et
   `silence_gap_invoked` reste `false` dans la preuve.

Le verdict établi porte les ticks des deux arrivées (référence et première
destination, dans la ligne de comparaison), le tick du changement de région et
`declared_formal_boundary_tick`. Sinon, le verdict reste `not_established`
avec ses motifs, et l'alignement du noyau liste la non-concordance :
changement de région sans appui formel = `unbacked` ; frontière déclarée sans
changement de région = `unmatched_form` ; jamais promus.
`installation_degree_and_modulation` reste `not_established` : aucun niveau
d'installation dans cette tâche.

## Exécution

Script (parcours moteur réel, aucune suite de tests) :
`analysis/validation/h35_juxtaposition_formal_boundaries.py`. Il exécute
`read_midi` (profil `gm1`) + `pitched_segments` + `tonal_region_paths` sur
OLART-234, CM-212 long et MTE-1221 réels du dépôt (empreintes git vérifiées
avant lecture : `87448c2e…`, `6303dfee…`, `17700a57…` — conformes), sans
frontière déclarée puis avec les frontières déclarées des scénarios
ci-dessous (indices de trames déclarés pour l'exercice, jamais inférés).

```bash
python3 analysis/validation/h35_juxtaposition_formal_boundaries.py \
  --jsonl-out /mnt/new-home/leon-linux/home/leon/projects/devagent/data/tmp/h35juxta/h35-juxtaposition.jsonl \
  > /mnt/new-home/leon-linux/home/leon/projects/devagent/data/tmp/h35juxta/h35-juxtaposition-stdout.jsonl
```

Exécution locale (branche de la tâche, base `9fa656a0`) : code de retour 0,
`execution_status=complete`, `failures=[]`, 4 lignes JSON (une par fichier +
synthèse), stdout identique au JSONL. Identité du défaut vérifiée séparément :
les cinq lignes de comparaison par défaut (tri JSON) sont identiques entre le
fichier `HEAD` et le fichier modifié (`diff` vide, 22377 octets).

## Résultats par fichier

### OLART-234 — `cadencer-sans-conclure.mid` (108 attaques, 27 trames, ppq 480)

- Défaut : 1 comparaison ré mineur → do mineur, arrivée de destination à
  15360, continuation `single_target_unresolved`,
  `juxtaposition=not_established_without_formal_boundary`.
- Déclaré `(21,)` (coïncidant, tick 15360) : verdict `not_established`,
  motif `dual_reading_in_window` — lectures doubles f18 [13920, 14400] et
  f20 [14880, 15360] dans la fenêtre f16–f20 ; `chromatic_junctions`=0,
  `gap_boundaries`=[] dans cette fenêtre. Le silence ne fonde aucune
  juxtaposition, même sous frontière déclarée coïncidante.
  Alignement du noyau : `aligned` (frontière 21 accordée), mais la
  juxtaposition n'est pas établie : licences distinctes, jamais confondues.

### CM-212 long — `tonicisation-ou-region-en-sol.mid` (132 attaques, 33 trames, ppq 480)

Trois comparaisons ; frontières de région observées f6 (11520), f8 (14400),
f23 (44160).

- Défaut : les trois comparaisons rendent
  `not_established_without_formal_boundary`.
- Déclaré `(8,)` : comparaison sol majeur → do majeur (référence à 11520,
  destinations à 14400/21120/28800, fenêtre f6–f7 sans lecture double ni
  jonction étroite) → **`established`**, frontière déclarée f8 = tick 14400
  = tick du premier changement de région. Les deux comparaisons do→sol
  restent `not_established` (`dual_reading_in_window` : f3/f4 et f20/f21).
- Déclaré `(6, 8, 23)` : même verdict établi sur sol→do ; les deux do→sol
  restent bloquées par leurs lectures doubles bien que leurs frontières
  soient déclarées et coïncidentes. Alignement : `aligned`,
  `matched=[6, 8, 23]`.
- Déclaré `(9,)` (non coïncidante) : aucun verdict établi ; alignement
  `unmatched`, `unbacked=[6, 8, 23]`, `unmatched_form=[9]` — un changement de
  région sans appui formel et une frontière déclarée sans changement de
  région restent listés non concordants, jamais promus.
- Déclaré `(6,)` seul : alignement `partial` (`matched=[6]`, `unbacked=[8,
  23]`).

### MTE-1221 — `meme-touche-fa-diese-sol-bemol.mid` (64 attaques, 16 trames, ppq 480)

- Défaut : 1 comparaison do mineur → ré♭ majeur, destinations 26880/30720,
  `repeated_target_support`, `not_established_without_formal_boundary`.
- Déclaré `(13,)` (coïncidant, tick 26880 ; référence à 23040, fenêtre
  f11–f12) : **`established`** avec `dual_roles`=0 et
  `chromatic_junctions`=0 — aucun pivot ni jonction fabriqués ; la paire
  f11→f12 reste rejetée au sens étroit (cardinalités 3≠4, tâche jonctions
  chromatiques), ce qui n'empêche pas la juxtaposition déclarée : les
  statuts restent distincts. Alignement : `aligned`.
- Déclaré `(15,)` (non coïncidante) : `not_established`, motif
  `region_change_without_declared_formal_boundary` ; alignement `unmatched`
  (`unbacked=[13]`, `unmatched_form=[15]`).

## Concordance avec le rapport daté d'installation tonale

Les cinq comparaisons par défaut reproduisent le tableau de
`analysis/examples/tonal-installation-execution.md` :

| Comparateur | Référence → cible | Arrivées vers la cible | Lecture de continuation |
|---|---|---:|---|
| CM-212 long, A | do majeur → sol majeur | 1 (11520) | retour à do à 14400 |
| CM-212 long, A | sol majeur → do majeur | 3 (14400, 21120, 28800) | répétition d'appuis, puis séparation de bloc |
| CM-212 long, B | do majeur → sol majeur | 3 (44160, 51840, 61440) | appuis répétés ; pas de retour dans cette variante |
| MTE-1221, B | do mineur → ré♭ majeur | 2 (26880, 30720) | appuis répétés |
| OLART-234 | ré mineur → do mineur | 1 (15360) | suite à ré mineur à 19200 au-delà d'une rupture, continuité non établie |

Le script vérifie cette concordance par fichier (centres, ticks des arrivées
de destination, lecture de continuation) et l'identité stricte du défaut
contre `HEAD` a été établie par diff JSON (voir Exécution).

## Limites

- Les fenêtres `window_budget_exceeded` (128 trames / 32 noires) et les
  arrivées chevauchantes ne produisent aucun verdict de juxtaposition même
  sous frontière déclarée (`not_evaluated_window_budget_exceeded` /
  `not_evaluated_overlapping_arrivals`), jamais un verdict fabriqué.
- Un `gap_boundaries` non vide dans la fenêtre bloque le verdict ; il n'a
  jamais valeur de frontière formelle.
- Aucun niveau d'installation Beaudet, aucune certification de pivot et
  aucun verdict de modulation : `installation_degree_and_modulation` reste
  `not_established`.
- Les frontières déclarées des scénarios sont des données d'entrée
  explicites du script (indices de trames) ; les produire depuis une
  partition ou une analyse formelle relève d'un autre chantier.
