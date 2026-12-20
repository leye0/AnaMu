# Associations contrapuntiques récurrentes — 2 décembre 2026

## Matière
CP-311, Q2 (« Contre-sujet : reconnaître la récurrence d'une deuxième ligne indépendante »),
et MUTH-304, Q2 (« Contre-sujet et contrepoint renversable : exiger la récurrence effective »)
distinguent récurrence d'une deuxième ligne, contrepoint libre, sujet imité, et renversement
effectivement réalisé. Il faut contrôler les rencontres verticales, non seulement le contour.
Les fiches décrivent des démarches AnaMu, non des exercices garantis de ces cours.

Le nouveau module réutilise entry_prefix, split_at_extended_silences et BASS_CONSONANT.
Il reprend les étendues candidates de entry_coverage et opening_extent_candidates et
cherche toutes les entrées exactes dans les lignes sources monophoniques. Les notes
accompagnatrices doivent être entièrement comprises dans une entrée et les segments
comparés avoir au moins trois attaques consécutives, transposables aux mêmes positions
relatives. Deux réalisations ne peuvent partager des identifiants d'attaque. La
couverture de l'accompagnement par des fragments du modèle, y compris plusieurs
fragments successifs, et l'appartenance à d'autres entrées complètes restent explicites.
La récurrence n'est donc pas une certification de contre-sujet indépendant.

Les intervalles signés sont calculés sur les intersections réelles des touches. Une
transposition commune avec la même grille coactive conserve les rencontres. Un
changement de transposition relative peut modifier les consonances; même en présence
de relâchements différents, le moteur compare seulement la durée coactive commune.
Une permutation de registre observée exige un ordre strictement opposé dans les deux
réalisations; la permutation à l'octave exige en outre un déplacement relatif de douze
demi-tons et la même grille d'intersections. Ce n'est pas la projection contrefactuelle
de l'itération 1. Aucun verdict sur une troisième voix, une consonance historique, un
contre-sujet, ni une intention. Bornes par référence : 4096 notes, 64 entrées, 12000
comparaisons de fenêtres; un dépassement est signalé.

## Exécutions musicales
Module Python exécuté localement, blob fc54a43ec5adeeffe03d6bf929ea054020def31f.
Lecture mido, empreintes Git SHA-1 des quatre MIDI vérifiées; adaptateur monophonique
local et fonctions entry_prefix, split_at_extended_silences et BASS_CONSONANT
recopiées. Les étendues de l'ouverture sont obtenues en comparant les premières
fenêtres (minimum quatre attaques), sans marqueurs ni réponses du cours. Ce parcours
ne lance ni la CLI ni la compilation complète des concepts : le clone Git est bloqué
par DNS. Aucun test logiciel, CI, morceau ou corpus modifié.

| Fichier / étendue candidate | Attaques fichier | Entrées complètes | Comparaisons | Associations | Transposition commune | Autre disposition |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| CP-311/exemple.mid / 8 | 44 | 4 | 23 | 7 | 3 | 4 |
| CP-311/exemple.mid / 12 | 44 | 3 | 21 | 4 | 2 | 2 |
| MUTH-304/exemple.mid / 7 | 18 | 2 | 1 | 0 | 0 | 0 |
| MUTH-204/exemple.mid / 9 | 32 | 2 | 1 | 0 | 0 | 0 |
| MUTH-304/sujet-complet-ou-amorce.mid / 8 | 45 | 5 | 10 | 4 | 4 | 0 |

139 attaques dans quatre fichiers distincts; 56 comparaisons de fenêtres et 15 associations
sur cinq étendues, dont neuf transpositions communes et six autres dispositions.
Les étendues 8 et 12 de CP-311 sont concurrentes : ne pas additionner les occurrences
comme quinze contre-sujets ni comme quinze preuves indépendantes. Toutes les associations
positives sont entièrement couvertes par des fragments exacts du modèle; aucune
permutation stricte de registre ni contre-sujet indépendant n'est attesté.

### CP-311 — blob ee84a47a5496a84d53dee6a844a0a54a215e3997
Sous la référence de huit attaques, deux réalisations aux ticks 1920–5669 et
5760–9509 associent les lignes 0:1/0:0 puis 0:3/0:2. Huit attaques de la deuxième
ligne, transposition commune -12, mêmes durées et intervalles signés
[-2,-5,-9,-14,-5,-2,2,7]. La recherche de fragments multiples couvre les huit
attaques (pas un fragment unique); quatre appartiennent à une entrée complète
dans chacune des réalisations. La ligne composite ne suffit pas à établir
un contre-sujet indépendant. Le même sujet de huit notes aux ticks 0 et 3840
comporte aussi une autre association de quatre attaques, avec décalages respectifs
-12 (entrée) et +7 (accompagnement), soit +19 relativement. Les intervalles
[2,5,9,14] deviennent [21,24,28,33]. Trois pertes de dissonance relative aux
positions 1920–2294, 2400–2774 et 3360–3734 (ticks relatifs) sont observées malgré
les durées différentes. Ce sont des changements de classe de la paire, non une
amélioration esthétique ni un renversement à l'octave.

### MUTH-304 — blobs afc57cb885991f2c02576dd97b927c193acc1d14
et 3b4ae2be764a5a3d0fc360dc18636e7481fc9ddd
Le premier témoin (18 attaques) ne fournit qu'une continuation non répétée.
Dans le second (45 attaques), trois occurrences du premier modèle, aux ticks
0,4800,9600, présentent des accompagnements de quatre attaques à +1440, avec
intervalles [12,12,15,16]. La comparaison avec le retour central, dont la réponse
n'est pas une entrée complète selon ce modèle, garde l'amorce compatible sans la
promouvoir en entrée complète ni contre-sujet. Une autre paire compare le fragment
terminal de trois attaques aux ticks 1440 et 11040 sous la réponse complète.
Les quatre associations conservent les rencontres, non une preuve de renversement.

### MUTH-204 — blob bc48d7b04d6e19dbc0094af6408958e29b864962
Deux entrées compatibles sous l'étendue de neuf attaques, aucune association
récurrente retenue. L'accompagnement unique et la basse ne suffisent pas.

## Suite
Les 15 associations attestent la comparaison de dispositions et la distinction
entre fragments et rôle de contre-sujet; elles ne valident pas un contrepoint
renversable effectivement réalisé. Il faut des partitions de fugues avec références
explicites, réponses tonales et graphie, et étendre la comparaison des dispositions
aux segments d'accompagnement ornés, aux mouvements entre rencontres et aux
partenaires simultanés. Le noyau peut comparer deux réalisations en composition
avec les mêmes critères, sans lancer une génération.
