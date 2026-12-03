# Conduite des voix : mouvement, croisement, chevauchement et rencontres parfaites

## Périmètre et opération

CP-210, apprentissage 2 et Q3, distinguent les déplacements simultanés,
les tenues et les parallélismes, sans verdict stylistique automatique.
Le module commun pair_motion.py reprend la classification antérieure
de line_pairs et sépare cinq géométries exhaustives sur deux états
de hauteurs explicites : immobilité, mouvement oblique, contraire,
similaire de tailles différentes, parallèle exact. Une même hauteur
réattaquée n'est pas une même note tenue. Un croisement strict exige
un changement de signe de l'écart entre parties; un contact à l'unisson
et sa sortie sont des relations différentes. Un chevauchement compare
les registres successifs sans changement de leur ordre strict;
le contact avec la hauteur précédente de l'autre partie est distinct.

Les unissons, octaves composées et quintes composées sont des classes
distinctes. Une répétition de classe parfaite en mouvement similaire
n'est pas nécessairement une répétition du même intervalle enregistré.
Une arrivée similaire sur une nouvelle classe parfaite se distingue
d'une répétition et d'une arrivée à l'unisson. La graphie de partition
est évaluée par written_interval existant : qualité, numéro générique,
déplacement en degrés, approche conjointe écrite ou saut de la partie
supérieure à l'arrivée. Les données chromatiques et écrites restent
séparées. Ces critères sont réutilisables pour évaluer des réalisations
selon un style explicitement choisi, sans déclarer une faute par défaut.
Les chemins MIDI, score-entries et score-counterpoint réutilisent la
même géométrie; pas de nouvelle théorie parallèle. Les paires écrites
sont parcourues sur leurs états contigus, sans franchir silence ou
accord-barrière. Les trajectoires passant par un unisson sont décrites
par leurs transitions locales, pas reconstruites comme un seul croisement.

## Exécutions ciblées

Module exact exécuté localement puis publié, blob Git
f91d65e910ae040f924073705f086fb494c923ad. Lecture mido des fichiers
existants, SHA Git vérifiés; adaptateur de lignes monophoniques et
intersections de notes (paires contiguës), sans franchir les trous de
relâchement. Deux extraits de partitions JRP comparés aux chaînes source
récupérées (FNV-1a 32 bits), lecture locale de spines fixes, liaisons et
graphies, primitive d'intervalle écrit recopiée localement. Les deux
extraits n'ont pas été sélectionnés aléatoirement; l'un contient une
quinte parallèle positive trouvée par une recherche exploratoire.

| Source | Attaques éligibles | Transitions contiguës |
| --- | ---: | ---: |
| CP-210/exemple.mid | 28 | 0 |
| CP-350/exemple.mid | 48 | 0 |
| CP-215/exemple.mid | 40 | 0 |
| MUTH-204/exemple.mid | 32 | 0 |
| MUTH-150/exemple.mid | 16 | 18 |
| OCOMP-250/retard-appoggiature.mid | 15 | 17 |
| MTE-1110/exemple.mid | 12 | 7 |
| Obrecht, Mille quingentis (m32–40) | 121 | 202 |
| L'homme armé (m9–10 et première tranche de m11) | 23 | 37 |

335 attaques, 281 transitions observées. Les quatre exemples MIDI à
gates séparées ne fournissent pas de transition contiguë selon ce
contrat; leurs coattaques peuvent être analysées séparément par le
profil note contre note déjà présent. Absence de transition ne signifie
ni absence de mouvement musical ni erreur. Répartition : 166 obliques,
52 contraires, 41 similaires, 16 parallèles exactes, 6 stationnaires.

Empreintes MIDI (dans docs/courses) : berklee/CP-210/exemple.mid
55f54ca500c3b28ce9813bb41a83b3a24061d54b ; berklee/CP-350/exemple.mid
44963f3d1cfd84cec99b393028b1d1c67383dda8 ; berklee/CP-215/exemple.mid
dba72947def64487f580200319fa9624a244894c ; mcgill/MUTH-204/exemple.mid
bc48d7b04d6e19dbc0094af6408958e29b864962 ; mcgill/MUTH-150/exemple.mid
10b92adfd8f3dbf41b134e7ac860c9526e2f4627 ; berklee-online/OCOMP-250/retard-appoggiature.mid
e6955a21c7dee51582470efc1f41e172a250270f ; udem/MTE-1110/exemple.mid
8e07e4ac0b1c09bfa857c202b2a53c4d63e6b137.

[Obrecht, source JRP](https://github.com/josquin-research-project/jrp-scores/blob/main/Obr/Obr2018-Mille_quingentis__Requiem.krn),
blob 3aaa63b9544f0adbe9eb04b8f48636fba765d0c8, lignes 241–307,
FNV 88818248. Tick 191040 : altus/discantus (64,60) → (64,72),
un croisement strict. Tick 219840 : (57,62) → (65,69), ordre
strict conservé, la voix inférieure dépasse la hauteur précédente
de la supérieure : chevauchement sans croisement. Tick 189600 :
arrivée à l'unisson (62,64) → (62,62), puis départ au tick 190080
(62,62) → (64,60), non classé comme croisement strict entre deux
états. Trois arrivées similaires sur une nouvelle classe parfaite
confirmées par graphie, avec approche conjointe supérieure :
195840 (52,59) → (45,57), 207360 (43,59) → (48,60),
223680 (60,65) → (57,64). Elles ne sont pas trois répétitions parfaites.

[L'homme armé, source JRP](https://github.com/josquin-research-project/jrp-scores/blob/main/Jos/Jos2823-Lhomme_arme.krn),
blob d52e308f4d0ea044f3d7b383ed2c70338cdab1d2, attribution
incertaine (champ COA, ne pas attribuer définitivement à Josquin).
Lignes 56–67, FNV c4e1e8cd. Tick 51840, altus/superius
(60,67) → (62,69), lignes 60/57 puis 62/62 : quinte parfaite
exacte répétée confirmée par graphie, deux déplacements +2.
Trois autres croisements stricts et une arrivée similaire nouvelle
à l'octave au tick 57600 (50,65) → (55,67), approche supérieure +2.
MUTH-150, tick 1920 : (76,48) → (77,53), arrivée similaire sur
une classe d'octave avec le dessus à +1 (graphie non disponible).
OCOMP-250 et MTE-1110 montrent trois arrivées nouvelles chacun.

## Clôtures et reste

La classification géométrique des cinq mouvements et la distinction
locale croisement/chevauchement/unisson sont définies, intégrées et
appuyées par des contrastes réels : clôture du périmètre descriptif
de ces deux sous-sujets seulement. Il reste à confronter des octaves
parallèles exactes et changements d'intervalle composé, les contacts
avec la hauteur précédente et les arrivées directes par saut du
dessus à des exemples positifs, ainsi qu'à relier les observations
aux conventions de style déclarées. Pas de verdict exhaustif pour
C02. Les modules intégrés n'ont pas été exécutés de bout en bout via
la CLI, ni le registre compilé. Aucun test/CI, corpus ou génération
de production modifié.
