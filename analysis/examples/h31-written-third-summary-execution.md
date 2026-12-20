# H31 — Centres écrits exposés dans le résumé et les régions

## Objet

Corriger l'invisibilité des comparaisons écrites dans deux résumés
uniquement, sans toucher aux détecteurs, à `third_geometry` ni à
`tonal_region_paths` :

- `engine.py` ne retenait dans `summary.third_related_centers` que les
  observations `tonal_installation_comparison` (MIDI) **excluant** celles
  dont la géométrie était absente (`and o["observed"].get(...)`).
  Les comparaisons écrites `written_tonal_installation_comparison`
  (`score_notation_context`) en étaient donc absentes en silence.
- `harmonic_overview.py` construisait les `regions` des deux
  coordonnées (`midi_ticks` et `score_ticks`) sans porter la clé
  `third_related_centers`, alors que l'observation la contient déjà
  (géométrie ou `null` explicite).

Le résumé liste désormais les deux kinds, chacun avec
`coordinate_system` explicite (`score_ticks` pour les écrites,
`midi_ticks` pour les MIDI), `relation` valant la géométrie présente
ou `null` explicite, sans mélanger les deux systèmes de coordonnées.
Les entrées MIDI à géométrie absente (ex. CM-212 do↔sol) sont
également listées avec `relation=null` plutôt qu'omises : l'absence
de géométrie de tierce est un fait explicite, pas un silence.

## Voie écrite exercée sur CM-212

Entrées : `docs/courses/berklee/CM-212/tonicisation-ou-region-en-sol.mid`
(132 attaques) avec `--score docs/courses/berklee/CM-212/partition-tonicisation-ou-region-en-sol.musicxml`,
CLI native gm1. Avant la correction, `summary.third_related_centers`
était vide sur ce parcours alors que les observations écrites et MIDI
existaient déjà.

Après correction, le résumé liste 6 entrées (3 écrites + 3 MIDI),
toutes do majeur ↔ sol majeur avec `relation=null` (delta 7 dans le
sens do→sol, 5 dans le sens inverse ; `third_geometry` ne retient que
3/4/8/9, donc aucun qualificatif de tierce n'est inventé) :

| Système | Référence → destination | Portée | Continuation |
|---|---|---|---|
| `score_ticks` | do (0) → sol (7) | 5760–15360 | `single_target_then_reference_return` |
| `score_ticks` | sol (7) → do (0) | 11520–40320 | `repeated_target_support` |
| `score_ticks` | do (0) → sol (7) | 38400–63360 | `repeated_target_support` |
| `midi_ticks` | do (0) → sol (7) | 5760–15360 | `single_target_then_reference_return` |
| `midi_ticks` | sol (7) → do (0) | 11520–40320 | `repeated_target_support` |
| `midi_ticks` | do (0) → sol (7) | 38400–63360 | `repeated_target_support` |

Les `region_comparisons` des deux overviews portent la clé
`third_related_centers` (ici `null` explicite, 3 régions par système).

La voie écrite littérale était déjà présente et reste distincte des
centres : `summary.literal_third_relations` contient une entrée
`score_ticks` avec `relation_counts={two_common_tones: 3}` (et l'entrée
`midi_ticks` jumelle, également ×3). Ces relations entre triades
effectivement succédées ne sont ni des voix tenues ni des centres.

## OLART-234 : centres existants inchangés

Sur `docs/courses/berklee-online/OLART-234/la-tonique-avant-le-theme.mid`
en gm1 sans partition, les quatre entrées historiques do↔la
(`chromatic_mediant_compatible`, une classe commune [4]) sont
inchangées hormis le tag `coordinate_system: midi_ticks` ajouté ;
les quatre régions de l'overview portent désormais la même géométrie
sous la clé `third_related_centers`. Vérifié par comparaison avant/après
du résumé (identique à extraction du tag près).

## Absence de centre écrit par tierce dans le lot `docs/courses`

Parcours des 11 partitions MusicXML de `docs/courses` via
`analyze_score_notation` + `score_notation_context` (lecture seule) :

- 2 partitions produisent des comparaisons écrites :
  CM-212 (3, do↔sol, géométrie `null`), MTE-1221 (1, do mineur →
  do♯ majeur, géométrie `null`). Aucune n'a de géométrie de tierce
  non nulle.
- Les 9 autres partitions n'en produisent aucune : CM-211, CM-343,
  les deux HR-211, HR-212, les deux OMPRD-386 et les deux MUTH-251.
  Total : 2 partitions avec comparaisons écrites, 9 sans, sur 11.

Donc **aucun centre écrit par tierce** (géométrie non nulle dans une
comparaison écrite) n'existe dans le lot `docs/courses` : la voie
écrite de géométrie reste à démontrer sur une partition tierce
réelle hors lot pédagogique. Les relations littérales écrites existent
en revanche (CM-211 `two_common_tones` ×6, HR-211 ×2, MUTH-251 ×2,
CM-212 ×3), ce qui confirme que la voie écrite littérale fonctionne
indépendamment des centres.

## Rejeu

```sh
python analysis/validation/h31_written_third_summary.py
```

Le script exécute les CLI natives (CM-212 MIDI+score, OLART-234 MIDI
gm1) avec sorties temporaires sous le répertoire tmp imposé, puis relit
les rapports JSON. Exécution locale sur le checkout de cette tâche :
8 étapes `observed`, `global_status: complete`, code de sortie 0.
Ce n'est pas une suite de tests.

## Limites

- Aucun détecteur, aucune géométrie ni aucun calcul de centre n'a été
  modifié : seuls la construction de `summary` dans `engine.py` et le
  dict `regions` dans `harmonic_overview.py` changent.
- `relation=null` signifie « centres non éloignés par tierce au sens
  de `third_geometry` », pas une absence de comparaison : l'entrée
  reste listée avec ses centres, sa continuation et sa portée.
- Aucune région n'est certifiée et aucun mélange `midi_ticks` /
  `score_ticks` n'est introduit : les deux systèmes restent des
  coordonnées distinctes, jamais converties.
