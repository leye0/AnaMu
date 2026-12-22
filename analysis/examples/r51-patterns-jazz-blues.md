# r51 — Patterns jazz/blues nommés : grille 12 mesures, walking bass, comping, swing écrit

Branchements réels au planificateur/générateur (`composition_plan.py`,
`composition_generation.py`), unités versionnées
(`composition_vocabulary.json` : `r51_grille_blues_12_dominantes`,
`r51_walking_bass_comping`, `r51_swing_ecrit_ticks`), garde-fou
`analysis/validation/r51_jazz_patterns_guard.py`. Aucune pièce finale ici :
elle est la tâche `r51-piece-jazz-blues`.

Paramètres de plan (liste blanche, jamais de notes) :

- `jazz_blues_grid="blues12"` : grille nommée mesure par mesure
  `I7 I7 I7 I7 | IV7 IV7 | I7 I7 | V7 V7 | I7 V7` (`BLUES12_DEGREES`),
  réalisée par `harmony.chords.realize` et relue par
  `harmony.progression.analyze` ; sections de 12 mesures en 4/4,
  1 accord/mesure, mode majeur — toute incompatibilité est un conflit
  nommé `jazz_blues_grid_incompatible`. Jamais le remplissage générique
  I-ii : les origines sont `vocabulary` par mesure (unité r51).
- `swing_written="two_to_one"|"three_to_two"` : croches inégales écrites
  en ticks (320/160 ou 288/192 à PPQ 480, témoins OPERC-160 relus par
  `swing_relations`), réalisées aux subdivisions en croches (comping,
  charleston, subdivisions) ; le swing **perçu** n'est jamais inféré du
  patron quantifié (limites CM-320 conservées).
- Patrons de figuration : `walking_bass` (parties basse uniquement) et
  `comping` (piano/guitare/orgue/harpe), résolus vers les unités r51 ;
  patron inapplicable = refus nommé au plan.

Forme jazz nommée (forme `aba`) : S1 `theme`, S2 `improvisation_ecrite`
(variation motivique : soprano distincte du thème, publiée), S3
`retour_theme` (reprise exacte, `reuse_of_section_key` : soprano fixée
par le générateur). Décision `forme_jazz_theme_improvisation_retour`
citant `motif.exact_recurrence` (unité `motif_reprise_exacte`).

## Mesures rejouées (garde-fou, seed 7, do majeur)

Commandes :

```
timeout 300 python3 analysis/validation/r51_jazz_patterns_guard.py
timeout 300 python3 analysis/validation/r51_jazz_patterns_guard.py --countercase
```

Résultats observés au commit de la tâche : 3 cas PASS en ~0,3 s ;
contre-cas (grille mutée en ii7, saut de walking, mismatch
publié/MIDI, comping plaqué sur les temps, ratio médian 1:1) tous
détectés nommément.

- **Grille** : les 3 sections portent les 12 étiquettes
  `I7×4 IV7×2 I7×2 V7×2 I7 V7`, origines `vocabulary` mesure par mesure.
- **Walking bass** (contrebasse, 144 notes = 100 % des temps ≥ 90 %,
  pas ≤ 5 demi-tons y compris aux frontières, hauteurs publiées =
  hauteurs MIDI). Section thème, hauteurs par mesure (approche =
  note d'accord du 4e temps, écart en demi-tons vers la racine suivante) :

  | m. | accord | hauteurs | approche | écart→racine |
  |---|---|---|---|---|
  | 1 | I7 | 48 52 55 58 | 58 | +2 (→60) |
  | 2 | I7 | 60 55 52 46 | 46 | +2 (→48) |
  | 3 | I7 | 48 52 55 58 | 58 | +2 (→60) |
  | 4 | I7 | 60 55 52 52 | 52 | +1 (→53) |
  | 5 | IV7 | 53 57 60 63 | 63 | +2 (→65) |
  | 6 | IV7 | 65 60 57 57 | 57 | +3 (→60) |
  | 7 | I7 | 60 55 52 46 | 46 | +2 (→48) |
  | 8 | I7 | 48 52 55 52 | 52 | +3 (→55) |
  | 9 | V7 | 55 59 62 65 | 65 | +2 (→67) |
  | 10 | V7 | 67 62 59 59 | 59 | +1 (→60) |
  | 11 | I7 | 60 55 52 52 | 52 | +3 (→55) |
  | 12 | V7 | 55 59 62 59 | 59 | +1 (→60, turnaround) |

- **Comping** (piano alto+ténor) : 72 onsets, tous décalés de 320 ticks
  dans la noire (contretemps des temps 2 et 4, durée 160 ticks) ;
  aucun onset sur les temps — distinct du plaqué (`plaque` : attaque
  sur le temps du créneau) et de la pulsation régulière.
- **Swing écrit** : 71 paires relues au MIDI par
  `swing_relations.pair_observation` (S1 24, S2 24, S3 23 — la dernière
  battue finale n'a pas de borne suivante), toutes au ratio 2/1
  (320/160 ticks) ; médiane publiée 2.0, hors [0,9; 1,1], cohérente
  avec le témoin OPERC-160. La variante `three_to_two` (288/192,
  médiane 3/2) est vérifiée au rejeu de la tâche.
- **Motif** : soprano du thème
  `[64,64,64,64,63,63,64,64,65,65,64,65]`, improvisation écrite distincte
  `[70,70,70,70,69,69,70,70,71,74,70,74]`, retour du thème identique au
  thème à la relecture du MIDI (`motif.exact_recurrence`).

## Sources et limites

- CM-373 (`docs/courses/berklee/CM-373.md:25`) : 12 mesures 4/4 en trois
  plages A/B/C — cadre de la grille, pas ses étiquettes.
- Grille témoin du dépôt (`analysis/examples/jazz-idioms-execution.md`) :
  douze mesures C7/F7/G7 lues par `jazz_grid_io` — même schéma de degrés.
- CM-320 (`docs/courses/berklee/CM-320.md:242`) et preuves r50
  (`analysis/examples/r50-preuves-rythme-percussion.md:56`) : rapports
  240/240, 320/160, 288/192 à PPQ 480 ; swing perçu explicitement non
  promu. CM-371/OCOMP-367/OCOMP-485 ne documentent pas de grille blues
  détaillée : rien n'y est transféré au-delà de la forme AABA/retour.
- L'approche du walking est une note d'accord (jamais un ton étranger
  non classé forcé) ; son écart signé vers la racine suivante est
  publié par mesure. Le comping exige un créneau d'une mesure 4/4 ;
  swing déclaré sans subdivision en croches = conflit nommé
  `swing_written_without_pair`, jamais un ratio sans ticks.
- Aucune audition n'est prétendue : les ratios publiés sont des
  rapports de ticks relus dans le MIDI produit.
