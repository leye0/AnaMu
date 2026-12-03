# C04 — Première espèce et cantus explicitement désigné

## Matière et contrat

OCOMP-250 leçon 1 atteste l'étude des rapports 1:1 et 2:1, des consonances et dissonances; CP-210 apprentissage 2/Q3 distingue mouvement et indépendance; MTE-1110 atteste le contraste de deuxième espèce. Les barèmes précis des sections ne sont pas disponibles. Le noyau first_species.py compare deux lignes monophoniques sélectionnées, l'une désignée par l'appelant comme référence de cantus. Il compare les grilles intégrales, sans prendre une seule série interne 1:1 pour un exercice entier. Il conserve les attaques non appariées, relâchements distincts, silences de chaque partie, intervalles enregistrés, consonances, ambitus et contours. Les mouvements réutilisent pair_motion_geometry; les consonances chromatiques réutilisent BASS_CONSONANT. Les transitions entre coattaques successives sont étiquetées avec les gaps, jamais présentées comme des états sonores contigus si ces gaps sont positifs. Un événement non apparié coupe la série. Les conditions d'ouverture et de fermeture (classes parfaites autorisées) sont déclarables : par défaut 0/7 et 0 respectivement. Si les grilles complètes divergent, les deux verdicts d'extrémité sont indéterminés.

Le chemin écrit appelle written_interval pour distinguer qualité et nombre générique; la graphie manquante n'est pas remplacée par une supposition chromatique. Les mouvements restent pour cette livraison des géométries chromatiques, y compris dans ce chemin. La quarte de la paire est contre sa propre basse, sans présumer le rôle d'autres parties. Le rapport écrit expose evaluate_written_first_species; aucun rôle de cantus n'est assigné automatiquement. Ce noyau pourra comparer des propositions au même cantus; aucune génération.

## Exécution musicale ciblée

Module Python exact exécuté localement puis publié, blob ea4076795df0ef4b1eb79257157b5e533aef72c7. Les quatre MIDI existants ont été décodés avec mido après vérification des empreintes Git; adaptateur minimal de pistes/canaux explicites et copie locale de la primitive pair_motion_geometry et BASS_CONSONANT. Pas de tests ni de CI. Les numéros de canaux ci-dessous sont indexés à zéro.

| MIDI (docs/courses) | Blob | Paire | Attaques par ligne | Coattaques | Dates non appariées | Fins égales | Consonances / dissonances |
| --- | --- | --- | --- | --- | ---: | ---: | ---: | --- |
| berklee/CP-210/exemple.mid | 55f54ca500c3b28ce9813bb41a83b3a24061d54b | 0/1 | 16/12 | 12 | 4 | 0 | 5/7 |
| mcgill/MUTH-202/exemple.mid | 1128eb97a814582c6f11a32a3bf3177fc32fad6f | 0/1 | 8/8 | 4 | 8 | 4 | 2/2 |
| udem/MTE-1110/exemple.mid | 8e07e4ac0b1c09bfa857c202b2a53c4d63e6b137 | 0/1 | 8/4 | 4 | 4 | 0 | 4/0 |
| mcgill/MUTH-150/exemple.mid | 10b92adfd8f3dbf41b134e7ac860c9526e2f4627 | 3/0 | 4/4 | 4 | 0 | 4 | 3/1 |
| même MUTH-150 | idem | 3/1 | 4/4 | 4 | 0 | 4 | 4/0 |
| même MUTH-150 | idem | 3/2 | 4/4 | 4 | 0 | 4 | 4/0 |

72 attaques distinctes dans les quatre fichiers (28+16+12+16). Les désignations de référence sont expérimentales : canal 0 pour les trois premières comparaisons, canal 3 (basse) pour les trois comparaisons MUTH-150. MTE-1110 documente en réalité le cantus long (canal 1, quatre attaques) : le profil de l'autre voix plus mobile est cohérent avec 2:1, et le résultat ne dépend pas d'une fausse attribution de première espèce. La désignation expérimentale canal 0 n'est pas une attribution musicologique de cantus.

CP-210 : 11 mouvements contraires sur les 12 coattaques, ambitus 9/9 demi-tons, mais quatre attaques initiales non appariées; ni ouverture ni fermeture évaluables pour l'exercice entier. MUTH-202 : quatre coattaques et huit dates non appariées; les trois mouvements contraires locaux ne certifient pas 1:1. MTE-1110 : les quatre appuis de la voix longue sont des quintes, mais quatre dates intermédiaires de l'autre ligne empêchent l'alignement intégral; aucune transition entre coattaques n'est fabriquée à travers ces attaques.

MUTH-150, étude de conduite à quatre voix, pas un exercice attesté de première espèce : les trois paires choisies avec la basse ont quatre coattaques continues et fins synchrones. Paire 3/1 : intervalles composés 24,19,16,24 demi-tons, mouvement oblique puis deux contraires, quatre consonances et extrémités conformes à la convention choisie. Paire 3/2 : quatre consonances mais fermeture sur dix-neuf demi-tons (classe quinte), incompatible avec la condition terminale déclarée. Paire 3/0 : intervalle de 22 demi-tons à la troisième attaque, dissonant dans la convention de paire, et extrémités de tierce composée. Ces paires illustrent la séparation grille/rencontres/contraintes d'extrémité; elles ne prouvent pas une première espèce autonome en dehors de la texture à quatre voix.

## Limites et suite

Clone Git local bloqué par DNS; chemin écrit et rapport intégré non exécutés de bout en bout. Aucun exercice complet de première espèce avec cantus historiquement ou pédagogiquement attesté n'a été trouvé dans les entrées examinées. Les extrémités autorisées ne garantissent ni une véritable clausula ni la correction d'une phrase. Critères de sauts, indépendance, parallélismes et contraintes d'espèce à combiner avec C02; valider la voie écrite et un témoin positif attesté. Aucun corpus ni CI modifié.
