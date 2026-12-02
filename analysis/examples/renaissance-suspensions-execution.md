# Obrecht, Mille quingentis : quatre phases et rythme contrapuntique

## Matière et témoin
MUTH-202, section « Quatre phases d'un retard Renaissance — ni trois accords
ni trois battues (17 novembre 2026) », cite Alexander Morgan, « Renaissance
Ternary Suspensions in Theory and Practice », Intégral 33 (2019),
[article](https://theory.esm.rochester.edu/integral/33-2019/morgan/), exemples 1–4.
Morgan distingue les unités structurelles et leur groupement, et le double
retard (deux patients) de la ternarité (groupement temporel). Ses analyses
servent de comparateur publié, non d'étiquettes incorporées au détecteur.

Partition JRP, [Obr2018-Mille_quingentis__Requiem.krn](https://github.com/josquin-research-project/jrp-scores/blob/main/Obr/Obr2018-Mille_quingentis__Requiem.krn),
édition électronique Jesse Rodin / Craig Sapp (2010–2013), blob Git renvoyé
par le connecteur 3aaa63b9544f0adbe9eb04b8f48636fba765d0c8. Aucun score
ou annotations de Morgan redistribués. Audit des réciproques de toutes les
lignes par le connecteur : quatre horloges finissent à 929280 ticks
(480 PPQ), aucune divergence de barre ni durée hors grille. Ce n'est
pas une exécution intégrale du lecteur Python.

## Opérations communes
Réciproques à zéro (brève et valeurs plus longues), proportions n%m,
points et grille rationnelle exacte. Le lecteur kern conserve les signatures
uniformes datées, y compris M3/3%2, et marque les déclarations ambiguës
indéterminées. Aucun décalage arrondi. Les signes de mensuration et
altérations éditoriales ne deviennent pas des verdicts historiques.
Une route score-counterpoint sans modèle thématique réutilise le parcours
écrit de paires, le réseau de patients et les profils à quatre phases;
score-entries réutilise également l'observation.

Le modèle examine l'agent note par note, le patient tenu au début de sa
nouvelle rencontre dissonante, la résolution conjointe descendante.
Les durées de dissonance structurelle candidate et de résolution doivent
être égales. Une excursion courte de la note cible à son voisin inférieur
puis retour peut précéder la résolution finale; les sous-phases restent
explicites. La dissonance structurelle ne signifie donc pas que toute sa
durée est acoustiquement dissonante. La perfection distincte est vérifiée
par la géométrie clausulaire existante, les mouvements conjoints écrits
et la graphie; une quinte en mouvement conjoint contraire est admise
seulement si un autre patient du même agent atteint une octave ou unisson
clausulaire au même moment. Ce réseau distingue patients distincts d'un
agent commun des relations multiples d'un seul patient. La durée de
perfection est l'intersection des deux premières notes de perfection,
pas toute la clôture formelle.

Les unités sont mises en relation avec la signature active à la perfection :
deux unités dans une battue écrite, ou trois unités écrites dans un
numérateur impair divisible par trois. Compatibilité locale, non
détermination du tactus (notamment changements métriques ou hemioles).
L'unité dérivée des durées n'impose pas un accent à la dissonance.
Limites : passages strictement monophoniques, résolution descendante,
agent stable, perfection contiguë, une seule famille de broderie.

## Exécution ciblée authentique
Lignes 241–307 (mesures 32–40, barre 41) et 1170–1195
(mesures 197–201, barre 202) : 121 et 38 attaques après fusion des liaisons,
159 au total. Extraits locaux reproduits à l'identique, empreintes
FNV-1a 32 bits 88818248 et c9d9c01e confirmées par le texte source.
Origines absolues 178560 et 883200 ticks, calculées par audit du fichier
entier. Adaptateur local de spines fixes, liaisons, graphies, rangées et
horloges, utilisant reciprocal_ticks; primitives written_interval et
clausula_geometry recopiées localement. Modules exécutés et publiés :
kern_rhythm.py 9bac3b5fecae28cd817a266a403b993e6c930a48,
cadential_suspensions.py 3c61bf6a85c01e11eb68c28202851c41d98d5d05.
Le moteur ne reçoit aucune mesure attendue ni étiquette de suspension,
mais le choix des fenêtres provient du comparateur. Résultat JSON
sérialisé; CLI intégrale et compilation du registre non exécutées
(clone réseau indisponible).

| Mesures | Agent / patient | Préparation | Dissonance candidate | Résolution | Perfection | Unité |
| --- | --- | --- | --- | --- | --- | ---: |
| 34–35 | Altus / Discantus | 192960–193920, 6M | 193920–194880, 7m | 194880–195840, 6M | 195840–197760, 8J | 960 |
| 37–38 | Tenor / Discantus | 208320–209280, 6M | 209280–211200, 7M + excursion | 211200–213120, 6M | 213120–215040, 8J | 1920 |
| 199–200 | Bassus / Altus | 890880–892160, 3m | 892160–893440, 4J | 893440–894720, 3m | 894720–896000, 5J | 1280 |
| 199–200 | Bassus / Discantus | 890880–892160, 6m | 892160–893440, 7m | 893440–894720, 6M | 894720–896000, 8J | 1280 |

Les quatre relations correspondent aux trois passages décrits par Morgan :
premier avec subdivision binaire de la battue, deuxième avec unité de
semibrève et groupement ternaire. La préparation du deuxième dure 960
ticks, la moitié de l'unité, et son patient E se résout par D–C–D :
lignes 276 et 277 documentées comme excursion précoce, note de résolution
finale à 211200. La dernière paire partage l'agent bassus
spine:1:row:1183, patients distincts spine:3:row:1182 et spine:4:row:1182,
perfection à 894720. Une quinte seule n'aurait pas été promue.
Unité proportionnelle 1280 ticks, signature M3/3%2, groupement ternaire.
Toutes les perfections candidates coïncident avec les barres 35, 38, 200.
Aucun autre profil dans les deux extraits sous ce contrat étroit, ce qui
ne prouve ni rappel général ni absence d'autres types de retard.

## Suite et réemploi
Comparer d'autres motets, variantes ornées et changements de groupement
sans barre. Ces mêmes contraintes conditionnelles servent à évaluer des
réalisations selon une intention déclarée. Aucun corpus, suite de tests,
CI ni génération de composition modifié.
