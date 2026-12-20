# Lecture de partitions et comparaison avec le MIDI

## Sources et exécution

Les quatre MusicXML existants ont été récupérés et vérifiés par empreinte de blob Git. Les trois MIDI harmoniques associés ont aussi été vérifiés. Le parcours Python `analyze_score_notation` a été exécuté sur les fichiers, avec le lecteur MIDI existant et les noyaux tonaux déjà présents. Le clonage direct est indisponible (DNS); les fichiers nécessaires ont été récupérés via le connecteur. Aucun fichier de cours n'a été modifié, aucun test ou CI ajouté ou exécuté. Le branchement dans la CLI et l'analyse principale est livré, mais la compilation intégrale et le parcours principal n'ont pas été exécutés ici.

| Étude | Blob MusicXML | Mesures | Attaques écrites | Attaques MIDI exactes | Durées concordantes |
|---|---|---:|---:|---:|---:|
| MTE-1221, même touche fa dièse / sol bémol | 4f35db49cfa37d3c62e23a52f6a9c35d7d7fd094 | 17 | 64 | 64 | 64 |
| MUTH-251, septième diminuée et quatre destinations | acbc9655359aecdfd1e470c1f62e0e73e3ea8da3 | 35 | 128 | 128 | 128 |
| HR-211, substitution et notes-guides | dc012c82175481be2d29aebfd0dd635c6993c556 | 17 | 64 | 64 | 64 |
| CM-343, peaux et accessoires | 239c47e03e46dfe7de1ef46c763ad57cab7f3d19 | 16 | 288 | non comparé | non comparé |

Les trois blobs MIDI sont respectivement 17700a57c7d95f4dfb825c63042113fa8970d928, 3350cbbcab0140236d16b06c6a311d2515b0fe13 et 3f6bb3b1a5d7cc87f23f6c59ad34814762ce376e. Au total 544 attaques écrites, dont 256 pitchées comparées exactement au MIDI, et 85 mesures sur les quatre partitions. Les 64, 128 et 64 durées concordantes sont des durées écrites / commandes de touches, pas des durées acoustiques.

## MTE-1221 : une même verticale, deux suites

Mesures 5 et 14 : même multiensemble enregistré [44,51,60,66]. La première graphie la♭–mi♭–do–fa♯ correspond à une sixte allemande (ancrage la♭ à la basse); la seconde la♭–mi♭–do–sol♭ correspond à la dominante de ré♭. Les 22 demi-tons entre notes extrêmes sont identiques, mais l'intervalle écrit est une treizième augmentée (sixte simple) ou une quatorzième mineure (septième simple). La première lecture reçoit l'appui de la convergence vers sol, de la six-quatre et de la dominante suivante. La seconde reçoit l'appui de l'arrivée sur ré♭ majeur. Les lectures concurrentes restent dans les données.

## MUTH-251 : quatre graphies diminuées

Les mesures 1, 10, 19, 28 présentent [48,54,57,63]. Les quatre ancrages orthographiques sont fa♯, la, do, ré♯, avec arrivées compatibles respectivement sur sol, si♭, ré♭, mi. Pour chacune, la sensible ascendante dans une voix explicitement notée et deux arrivées ultérieures de dominante vers la même cible sont observées dans la fenêtre bornée. Les autres lectures chromatiques restent présentes mais n'ont pas cette concordance écrite et immédiate. Cela ne prouve pas quatre modulations autonomes.

## HR-211 : substitution

À la mesure 16, la lecture ré♭7 vers do majeur est compatible avec la graphie; les classes-guides communes à sol7 et ré♭7 sont 5 et 11, la basse descend d'un demi-ton, la sensible monte dans voix 2 et la septième-guide descend dans voix 1 de la portée 1. Le même opérateur de substitution que pour le MIDI est employé, sans règle harmonique dupliquée.

## CM-343 : parties et percussions non pitchées

Trois parties écrites, 16 mesures, 288 attaques non pitchées (64, 64, 160 par partie), 32 silences écrits. Chaque mesure contient 18 attaques, sur 8 dates; la mesure 1 comporte 5 dates de coattaque, la mesure 9 en comporte 8. Les positions graphiques sont séparées des touches nominales déclarées. Aucun effectif réel ni geste n'est déduit. Cette partition a été exécutée seule.

## Limites

Ces quatre fichiers n'exercent pas de transpositions instrumentales ni de chaînes de liaison de prolongation, bien que le lecteur comporte ces branches restreintes. Pas de reprise, notes de grâce, microtons, changement intra-mesure d'attributs, partition compressée, recalage expressif ou appariement automatique des voix. Les sources de notation et de MIDI sont comparées, jamais assimilées à la performance acoustique. Aucun résultat n'est présenté comme analyse musicologique intégrale.
