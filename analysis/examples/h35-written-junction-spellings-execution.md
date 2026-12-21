# H35 — Jonctions MIDI confrontées à la graphie écrite (MTE-1221 et couples appariés)

## Objet et statut

Cette livraison exécute le typage des trois jonctions historiques
(`imbrication`, `jonction chromatique`, `juxtaposition`) sur les
sources écrites appariées MIDI/partition du dépôt et compare, frontière
par frontière, le type obtenu depuis les classes de hauteurs MIDI et
celui obtenu depuis les graphies écrites lues.

Le classement conserve son statut, repris verbatim dans la sortie du
script et dans ce rapport : **vocabulaire historique, certification
non établie, typage perceptif non évalué**
(`THREE_TYPE_EPISTEMIC_STATUS` du noyau `anamu.tonal.modulation`).
Aucune certification perceptive ou historique nouvelle, aucune
modification du noyau : réemploi du lecteur de partitions existant
(`read_musicxml` + `score_frames`/`enharmonic_groups`), du lecteur MIDI
gm1 (`read_midi` + trames par span) et de la lecture enharmonique
exacte du noyau (`EnharmonicReading`, paire de graphies en preuve).

Script borné : `analysis/validation/h35_written_junction_spellings.py`
(exécution musicale réelle en lecture seule, JSON sur stdout ; aucune
suite de tests créée ou exécutée).

## Couples appariés effectivement consommés

Appariement vérifié par recalcul dans le script : multisets de touches
égaux par span entre partition et MIDI. Huit couples passent ce
contrôle exact (64 à 132 notes pitchées chacun) :

| Couple | Partition / MIDI | Trames | Frontières typées* |
|---|---|---:|---:|
| MTE-1221 | `partition-meme-touche-fa-diese-sol-bemol` | 16 | 5 |
| CM-212 | `partition-tonicisation-ou-region-en-sol` | 33 | 7 |
| CM-211 | `partition-six-quartes-trois-fonctions` | 27 | 5 |
| HR-211 (une note) | `partition-une-note-change-iv-majeur-mineur` | 16 | 5 |
| HR-211 (substitution) | `partition-substitution-deux-notes-guides` | 16 | 0 |
| HR-212 | `partition-dominante-resout-devie-ou-glisse` | 25 | 5 |
| MUTH-251 (diminué) | `partition-diminue-ornement-ou-dominante` | 16 | 1 |
| MUTH-251 (septième) | `partition-septieme-diminuee-quatre-destinations` | 32 | 9 |

\* Frontières = frontières de régions `analyze_modulation` sur les
accords lus, plus trames de groupes enharmoniques lus
(`enharmonic_groups`) confrontées à la paire de centres ancrée par
leurs voisines lues. Total : 37 frontières localisées (ticks et
mesures ci-dessous pour MTE-1221 ; ticks/mesures dans la sortie JSON
pour les sept autres couples).

Non couverts, explicitement : les MusicXML de percussion OMPRD-386
(×2) et CM-343, sans hauteurs pitchées appariées consommables ici —
graphie non couverte, jamais comblée par les classes MIDI. De même,
chaque trame sans lecture tertiane (`sans_lecture_tertiane` : 1 à
MTE-1221, 0 à 8 par couple) reste sans type écrit ; le type MIDI ne la
remplit pas. HR-211 (substitution) ne produit aucune frontière typée
(8 trames sur 16 sans lecture tertiane, pas de paire ancrée) : zéro
est rapporté comme zéro, pas comme un échec déguisé.

## Deux vues jamais fusionnées

- **Vue MIDI (classes seules).** Par trame de jonction, candidats
  exacts (racine pc + qualité de `QUALITY_INTERVALS`, `dom7` admis
  complet ou sans quinte) et graphies de racine **énumérées**
  (`spellings_for_pc`) sans choix : le résultat MIDI est l'ensemble
  des kinds compatibles (`analyze_pivot`), pas un type unique. Quand
  l'énumération change la lecture enharmonique (racine Sol♯ vs La♭),
  les deux branches restent listées.
- **Vue écrite (graphies lues).** Orthographes `written_pitch` lues
  dans le MusicXML, candidat tertian bâti sur la racine lue,
  `analyze_junction` sur les accords lus. `EnharmonicReading` du noyau
  (`Gb→F#` pour Ab7) est confrontée aux graphies **réellement lues**,
  jamais à une graphie déduite du MIDI.

## MTE-1221 — le couple fa♯/sol♭, équivalence visible et écart

Même multiset de touches {44, 51, 60, 66} (pcs {0, 3, 6, 8}), deux
graphies lues distinctes — le groupe enharmonique lu le montre
directement :

| Trame | Span ticks | Mesure | Graphies lues (bas → haut) |
|---|---:|---|---|
| 4 | 7680–9600 | 5 | La♭2, Mi♭3, Do4, **Fa♯4** |
| 12 | 24960–26880 | 14 | La♭2, Mi♭3, Do4, **Sol♭4** |

Aux deux frontières (paire ancrée Do mineur → Ré♭ majeur, trame
précédente Cm lue observée côté départ, Ab7 observé V7 côté arrivée) :

| Frontière | Type MIDI (énuméré) | Type écrit | Lecture enharmonique |
|---|---|---|---|
| m.5, 7680–9600 | `chromatic_junction` (racines énumérées Sol♯/La♭) | `chromatic_junction` | noyau `Gb→F#` ; lu : **Fa♯4** (m.5) — la réécriture du noyau rejoint la graphie lue |
| m.14, 24960–26880 | `chromatic_junction` (Sol♯/La♭) | `chromatic_junction` | noyau `Gb→F#` ; lu : **Sol♭4** (m.14) — graphie littérale tertiane du noyau confirmée par la lecture, réécriture non lue ici |

Verdict factuel, sans certification depuis le MIDI : l'équivalence
enharmonique est **visible comme paire de graphies lues** (Fa♯ m.5 /
Sol♭ m.14, mêmes touches), et **écart** avec la lecture unique du
noyau selon la trame : à m.5 la partition lit la forme réécrite du
noyau, à m.14 la forme littérale. Le MIDI seul ne tranche ni l'une ni
l'autre (racines Sol♯ et La♭ énumérées, `analyze_pivot` ne produit
`Gb→F#` que pour La♭) : **la graphie littérale n'est jamais certifiée
depuis le MIDI** — seule la partition l'atteste, trame par trame. Les
trois autres frontières MTE-1221 sont des `imbrication` concordantes
(m.8 Cm→Cm, m.11 Cm→Fm, m.13 Fm→Cm ; spans et mesures dans le JSON).

## Autres couples — concordances limitées, jamais forzées

Sur les 37 frontières : 32 concordent en kind entre les deux vues
(`imbrication` dominante ; 3 `chromatic_junction` dont les 2
MTE-1221 ci-dessus et 1 MUTH-251-septième m.22) ; 4 frontières
MUTH-251-septième (m.1, 10, 19, 28 — le groupe enharmonique à quatre
graphies du même multiset {48, 54, 57, 63}) restent sans paire de
centres ancrée donc sans type écrit ni MIDI énuméré (`pas_de_type_ecrit_a_cette_frontiere`) :
elles sont listées avec leurs graphies lues, pas comblées. Aucune
frontière ne présente de désaccord de kind Midi/écrit dans ce lot
pédagogique ; ce constat borné ne vaut pas certification du
classement (voir statut ci-dessus).

## Validation exécutée

```
PYTHONPATH=analysis python3 analysis/validation/h35_written_junction_spellings.py
```
(sortie JSON relue ; code retour 0, 8 couples appariés exacts par
multisets recomputés, 37 frontières avec ticks/mesures, statut
épistémique présent dans la sortie). Localisations écrites recoupées
aux mesures de la partition source (`measure_label` de la première
note de trame). Aucun fichier d'entrée modifié ; sorties temporaires
sous le répertoire tmp imposé par l'environnement.
