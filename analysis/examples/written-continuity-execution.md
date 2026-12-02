# Continuité écrite, repos local et repos collectif

## Matière et contrat

- [CM-211, Q3 et atelier sonore](../../docs/courses/berklee/CM-211.md) : distinguer note commune réattaquée et note liée, et mesures de séparation entre variantes.
- [MUTH-202, Q3 et quatre phases du retard](../../docs/courses/mcgill/MUTH-202.md) : articulations locales et collectives, maintien d'une voix tandis qu'une autre change.
- [CM-343, Q2–Q3, O1](../../docs/courses/berklee/CM-343.md) : répartition des frappes, distinction entre tenue écrite et résonance.
- [OMPRD-386, apprentissages B–C](../../docs/courses/berklee-online/OMPRD-386.md) : activité complémentaire, silence et position structurelle.

Ces passages motivent un opérateur de représentation, non une nouvelle règle harmonique. Les adresses écrites et les identités de chaînes liées sont conservées, sans inférence de voix musicales, d'effectif, de phrase ou de son. Les intervalles demi-ouverts sont découpés aux changements d'événements et aux barres de mesure. Chaque ligne observée distingue matériau, repos explicite, absence de donnée, et preuves mixtes; les identifiants des événements et des chaînes continuées/terminées à chaque début de tranche sont disponibles. Les événements terminés à la fin de la partition n'ont pas de tranche suivante; les relâchements restent dans les notes. La simultanéité de deux événements ne prouve pas deux interprètes. Une ligne absente de l'encodage n'est pas inventée.

Le résultat est exposé sous written_continuity par analyze_score_notation, également appelé par le moteur MIDI avec partition. La même fonction peut examiner des événements écrits proposés par une future composition; aucun générateur ajouté.

## Exécutions musicales ciblées du 2 décembre 2026

Le DNS GitHub bloque le clonage direct. Les deux partitions ont été lues via le connecteur, avec leurs SHA de blob retournés; une extraction des événements XML (partie, portée, voix, ordre de note, divisions, curseur backup/forward, chord, durée, nature) a fourni une projection temporelle exacte pour ces exemples sans liaison. Les projections régulières ont été transcrites localement sous forme compacte en unités de double-croches (PPQ 4). L'opérateur Python livré a été exécuté localement sur ces événements, pas sur des compositions nouvellement créées. Ni le lecteur MusicXML complet ni la CLI intégrée n'ont été exécutés ici; l'intégration est une modification de code inspectée. Aucun test automatisé ou CI.

| Partition existante | Blob Git | Événements | Tranches | Repos collectif | Matériau et repos local |
|---|---|---:|---:|---:|---:|
| [CM-211, trois six-quartes](../../docs/courses/berklee/CM-211/partition-six-quartes-trois-fonctions.musicxml) | 4fa8f23ae604769683c07c0c52571f8f680a2672 | 116 (108 attaques, 8 repos) | 29 | 8 noires sur 104 | 0 |
| [CM-343, trois parties](../../docs/courses/berklee/CM-343/partition-peaux-trois-interpretes.musicxml) | 239c47e03e46dfe7de1ef46c763ad57cab7f3d19 | 320 (288 attaques, 32 repos) | 128 | 0 | 48 noires sur 64 |

CM-211 : les mesures 9 et 18 sont entièrement en repos explicite sur les quatre lignes (unités PPQ 4 : [128,144], [272,288]); les mesures 10 et 19 réattaquent les quatre lignes. Chaque ligne est active 96 noires. Le repos écrit sépare les trois variantes, sans prouver une cadence ou une extinction acoustique.

CM-343 : les deux premières parties sont actives chacune 32 noires; la troisième présente du matériau écrit pendant 64 noires. Aux mesures 1–8 les deux premières sont actives ensemble sur la première moitié; aux mesures 9–16 elles alternent les demi-mesures. La troisième partie comporte des coattaques de plusieurs événements sur une même adresse. L'opérateur distingue les 48 noires de matériau + repos local des 16 noires sans repos explicite. Aucun repos collectif; aucune conclusion sur la résonance ou la distribution humaine.

## Limites et couverture

Partiel sur branche : preuve locale contrastée pour les repos et les coattaques; la liaison entre segments, les adresses non documentées et les preuves mixtes n'ont pas de témoin positif dans ces deux partitions. Le lecteur existant refuse déjà les structures non linéaires. L'état collectif ne représente que les adresses encodées quelque part dans le document. L'extraction locale a exclu les attributs non nécessaires à cette opération. Les paliers du tableau de bord ne sont pas relevés avant fusion et aucune section de ce tableau n'est attribuée à la représentation dans sa version consultée. Prochaine étape : récupérer des exemples réels de liaison ou de lacunes d'encodage, vérifier le parcours complet et rapprocher les identités écrites de la comparaison MIDI sans déduire d'affectation unique à partir d'une coïncidence.
