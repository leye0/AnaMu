# Clôture progressive C02 : parfaits, contacts et trajectoires par unisson

## Périmètre

Suite de [pair-motion-closure-execution.md](pair-motion-closure-execution.md).
CP-210, apprentissage 2 et Q3, MUTH-150, conduite à quatre voix,
et CM-211, Q3, demandent de séparer la géométrie de la conduite
des parties et la pertinence des parallélismes dans le style choisi.
Les conventions publiées de ces cours ne suffisent pas à reconstituer
un barème complet. Aucun barème historique n'est inféré.

Le noyau pair_motion.py est étendu par trois opérations : conserver
les départs similaires d'unisson vers octave/quinte indépendamment
des arrivées nouvelles à ordre strict; confronter à la graphie les
arrivées à l'unisson et ces départs; reconstruire sur un run contigu
le signe de l'ordre avant/après un plateau d'unisson. Les contacts
qui reviennent dans le même ordre et les croisements passant par
l'unisson sont distingués. Une rencontre non encadrée ou un silence
n'autorise pas à prolonger la trajectoire. Réemploi dans les parcours
MIDI et partition, dont score-entries. Les deux géométries locales
clôturées précédemment restent inchangées.

Le même noyau fournit assess_motion_constraints : l'appelant fournit
la paire, le choix de convention chromatique ou écrite et les règles
à évaluer (quintes/octaves exactes, classes parfaites répétées avec
changement d'intervalle composé, arrivée similaire à une nouvelle
classe parfaite avec saut du dessus, croisement strict, chevauchement,
contact avec hauteur précédente). Les états observés, satisfaits
localement, contraires à la contrainte, ou indéterminés sont distincts.
La règle d'arrivée avec saut ne s'étend pas aux arrivées depuis/vers
l'unisson ni aux croisements. Les règles de croisement strict ne
s'étendent pas au plateau d'unisson. Les données écrites manquantes
ne sont pas remplacées par le chromatique. evaluate_written_motion_pair
dans score_counterpoint_report permet d'évaluer une paire choisie
sur les transitions déjà calculées, sans relancer l'analyse, ni
inventer une fonction d'exercice. Aucun ensemble par défaut, aucun
verdict global de style, aucune génération.

## Exécution ciblée

Module exact exécuté localement, blob
af57cee4caea8bc0a8578bc49f8fd021da873d43.
Adaptateur local de spines fixes, liaisons, intersections de notes
contiguës, graphies et primitive d'intervalle recopiée. Les quatre
extraits ont été sélectionnés par recherche exploratoire de cas
positifs; pas de mesure de rappel ou de précision. Origines absolues
à 480 PPQ calculées depuis les horloges de l'encodage, empreintes
FNV-1a 32 bits des extraits ASCII comparées au texte source. Les
commentaires/indications de section ne guident pas la classification.
Pas d'expansion des reprises; une transition écrite à une frontière
de section peut ne pas représenter une succession en performance.

| Source JRP | Lignes | Origine–fin | FNV-1a | Attaques | Transitions |
| --- | --- | --- | --- | ---: | ---: |
| [Busnoys, Ja que li ne si attende](https://github.com/josquin-research-project/jrp-scores/blob/main/Bus/Bus3026-Ja_que_li_ne_si_attende.krn), blob 9ee9012be5a1351a14c8d886d0e89a375bbe0b93 | 201–233 | 134400–161280 | 1a4fd31b | 36 | 42 |
| [Missa Mon seul plaisir, Agnus](https://github.com/josquin-research-project/jrp-scores/blob/main/Jos/Jos0902e-Missa_Mon_seul_plaisir-Agnus.krn), attribution discutée, blob b114a2557181b68ffdce490177f32fb30381be9c | 74–105 | 42240–65280 | bfc550d4 | 38 | 16 |
| [A l'heure](https://github.com/josquin-research-project/jrp-scores/blob/main/Jos/Jos2801-A_lheure.krn), blob 089bcf65cac1e23de27eae958ba1440dbd1ef3e1 | 256–290 | 172800–195840 | 3b300391 | 60 | 103 |
| [Absalon fili mi](https://github.com/josquin-research-project/jrp-scores/blob/main/Jos/Jos1401-Absalon_fili_mi.krn), attribution Josquin/La Rue discutée, blob 6942a6fbb4f1ab9f6b76ab5e2162090b10ceec95 | 229–252 | 149760–165120 | ac03b9cf | 37 | 72 |

171 attaques retenues, 233 transitions contiguës : 140 obliques,
57 contraires, 27 similaires et 9 parallèles exactes. Une continuation
de liaison déjà commencée hors fenêtre (Agnus, ligne 75) avance
l'horloge sans fabriquer une attaque. Les trois liaisons ouvertes
à droite dans A l'heure et deux dans Absalon sont bornées à la
fenêtre, sans inférence de leur suite. Aucun témoin de changement
d'intervalle parfait composé dans ces quatre extraits.

### Rencontres positives

- Quinte exacte : A l'heure, tick 176640, parties 2/3, (65,58)
  → (62,55), lignes 260/261 puis 262/262 ; graphie de quinte
  juste confirmée. Complète le témoin de L'homme armé.
- Octave exacte : Busnoys, tick 145920, parties 1/2, (48,60)
  → (55,67), lignes 216 puis 226, saut de quinte parallèle.
  C'est une frontière de section (barre 39), non une faute déduite
  automatiquement. Absalon, tick 157440, parties 2/4, (51,63)
  → (53,65), lignes 238/235 puis 240/240, mouvement conjoint
  parallèle dans le passage, graphie d'octave juste confirmée.
- Neuf arrivées similaires nouvelles confirmées par graphie : cinq
  avec dessus conjoint, quatre avec saut. Exemples : Agnus,
  (52,59) → (45,57) au tick 49920, quinte vers octave, dessus -2;
  (50,62) → (48,55) au tick 62400, octave vers quinte, dessus -7.
  Busnoys, (52,67) → (53,72) au tick 139200, dessus +5 vers douzième.
- Deux contacts à hauteur précédente, sans changement d'ordre :
  Agnus au tick 47040, (57,60) → (53,57), ligne 2 atteint la
  hauteur précédente de la ligne 1; Absalon au tick 161280,
  (51,58) → (48,51), ligne 3 atteint celle de la ligne 1.
  Les contacts ne sont ni croisements ni chevauchements stricts.
- Huit plateaux d'unisson encadrés : sept retours au même ordre,
  un croisement. A l'heure, parties 1/3, (54,50) → (55,55)
  → (48,55), unisson aux ticks 190080–191040, écarts -4 puis +7;
  graphie de l'arrivée similaire à l'unisson confirmée. Absalon
  (parties 1/2, ticks 156960–157440) revient au même écart +2.
  Aucun départ similaire d'unisson vers quinte/octave dans ces
  extraits : mécanisme présent mais témoin positif restant à trouver.

### Contraintes explicitement choisies

Application locale des sept contraintes ci-dessus aux 233 transitions
(choix exploratoire, pas attribution d'un style aux œuvres) :
5 croisements stricts, 4 arrivées nouvelles par saut du dessus,
2 octaves exactes, 2 contacts de registre et 1 quinte exacte signalés.
Les autres règles ne rencontrent pas de positif dans ces fenêtres.
L'exécution du même opérateur sur les 202 transitions précédemment
sérialisées d'Obrecht retrouve un chevauchement et un croisement ;
sur les 37 de L'homme armé, une quinte et trois croisements.
Le choix de règles ne transforme jamais une observation en faute
historique. Une sélection vide ne signale aucune contrainte.
Le module a été exécuté, les adaptateurs et le rapport de partition
complet ne l'ont pas été de bout en bout; aucun test/CI ni corpus
modifié.

## Clôtures

C02.c (quintes exactes écrites), C02.d (octaves exactes écrites),
C02.f (arrivées similaires nouvelles avec approche conjointe)
et C02.h (contact de registre à ordre strict conservé) : périmètres
descriptifs désormais couverts par preuves positives contrastées,
clôture à 100 % dans ces limites. C02.e reste à 40 % (changement
de registre composé sans témoin positif), C02.g passe à 60 %
(sauts et arrivée à l'unisson, départ positif manquant), C02.i
à 60 % (plateaux et contraintes déclarées, arbitrage historique
et exécution intégrale encore à valider). Pas de moyenne des
sous-paliers ni clôture globale automatique.
