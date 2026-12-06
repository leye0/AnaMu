# C11 — Clôture, suppléments postcadentiels et raccord C09–C10

## Contrat

Complète [l'exécution initiale](modal-cadences-execution.md), MUTH-202 et Megan Kaes Long, [Reassessing the Plagal Cadence in Byrd and Morley](https://www.mtosmt.org/issues/mto.22.28.3/mto.22.28.3.long.php), §2.1–2.4, §4.4–4.9, [exemples musicaux](https://mtosmt.org/issues/mto.22.28.3/long_examples.pdf). La clausula et sa basse peuvent partager une cible ou non. La fonction de clôture ne découle pas de la seule direction du saut grave.

cadential_closure.py compare les dernières clausulae régulières d'une même section et leurs destinations (alternatives simultanées conservées). Un supplément candidat exige un précurseur régulier soutenu par bassizans vers la même cible, au moins une autre voix qui maintient exactement cette hauteur et graphie (tenue ou réattaques contiguës) et une frontière, sans formule mi associée. Un intervalle de temps entre deux cibles égales ne suffit pas. Ce filtre conservateur n'est pas la définition historique exhaustive du supplementum.

La frontière peut être un relâchement terminal, une section encodée, une frontière de phrase déclarée par l'appelant ou un plateau de cible jusqu'à la fin de section/œuvre : la basse reste continue, réellement la plus grave et de même hauteur; une voix supérieure conserve la cible, même si d'autres parties poursuivent des ornements. Les accords-barrières ne sont pas décomposés. La frontière textuelle ou perçue n'est pas déduite. Le centre modal, si fourni indépendamment, permet de distinguer destination sur le centre et sur sa quinte; le dernier son grave n'est jamais imposé comme finalis.

Les profils C09 se raccordent aux formules C11 par date de perfection et deux identifiants de notes exacts, jamais par seule hauteur. Les indices C10 de liens et composantes sont conservés. La quinte de soutien d'un retard multiple est rattachée à la formule primaire du même groupe d'agent/unité/perfection, pas comptée comme une seconde clausula. Ces connaissances sont intégrées via suspension_observation au rapport de contrepoint écrit et au rapport d'entrées, et réutilisables pour évaluer une réalisation selon une cible et des frontières explicitement choisies.

## Exécution native

[Run dédié 47699655893](https://github.com/leye0/AnaMu/actions/runs/47699655893) et [parcours général 47699655790](https://github.com/leye0/AnaMu/actions/runs/47699655790), checkout consolidé 081fda5e8e9221e53d7e358d3099c483ad3abadb, contenant les deux commits concurrents depuis 2b16d36. Le parcours réutilise les dix partitions épinglées de C10 (quatre projections de notation), puis trois extraits historiques projetés. Les sources complètes ne sont pas redistribuées. Les projections historiques sont de brèves transcriptions de voix sélectionnées de l'édition reproduite par Long, non des compositions ni des partitions complètes. Le début de Byrd ex.11 est tronqué à la dernière demi-note de m.98; les durées et les identités sont relatives à cette fenêtre.

Sur les dix partitions (12725 événements, 1112 dates d'arrivée, 715 formules conservées) : 162 profils primaires C09 correspondent exactement à une formule C11, 46 profils possèdent au moins une composante de chaîne C10, six quintes de soutien sont liées à une formule primaire (cinq Obrecht, une Josquin L'homme armé super voces). Aucun supplément ne satisfait le filtre conservateur dans ces dix sources; onze frontières plagales indépendantes candidates, dont une nouvelle grâce au plateau de cible. Aucun compte n'est une vérité musicologique exhaustive.

- Obrecht, 894720, ligne 1186 : quinte de soutien, profils 38/39, formule primaire 111 (indices zéro). Les deux patients sont distincts; le soutien ne devient pas une clausula supplémentaire.
- Josquin, L'homme armé super voces, 120960, ligne 239 : profil de soutien 3 vers formule primaire 14, profil 4.
- Da pacem, 610560 : plateau terminal sur sol, sans supplément admis, nouvel exemple de clôture avec activité intérieure.

| Comparateur historique | Projection native | Résultat |
| --- | --- | --- |
| Byrd, Contumelias et terrores, ex.11, fin m.98 à m.102 | 3 des 5 voix (basse, quatrième staff, superius); SHA256 73becec6185197787d3aff20f9cb12a2e48f826f3e718f25a8537bc71a1c7ee8 | Clausula régulière vers la avec bassizans à 960, basse plagale à 12480, superius la4 continu par cinq attaques; plateau la2/la4 jusqu'à 16320 malgré ornement intérieur. Supplementum candidat, centre la déclaré. |
| Morley, ex.8 no 31, dernière minime et finale | 4 voix projetées depuis les deux dernières verticales; SHA256 0d23bb687df80ff68a3991f306d6666fda16d996119be82be778208f2202b3fd | Basse ré3→la2, aucune clausula de paire locale; frontière de l'extrait à 2880, indépendante candidate. Ce n'est pas une fin d'œuvre attestée. Centre non déclaré. |
| Byrd, Messe à cinq voix, Kyrie, ex.14, m.24–25 | 4 voix, tenor primus omis; SHA256 9910b5a75a889ea076a820434392d628cd02725a49568be63b401a64921277f0 | Basse ré3→la2 à 3840, plateau jusqu'à 7680, activité intérieure; destination sur le cinquième degré de ré, centre fourni par Long pour la Messe. Pas de prétention à l'absence de clausula dans la voix omise. |

Long distingue aussi les clôtures plagales non préparées (ex.12), les échos de clausula mi (ex.13) et les frontières internes de vers sur la quinte (ex.15). Ces exemples sont comparateurs documentaires, pas exécutions supplémentaires. L'interface accepte une frontière de phrase explicite, mais la détection textuelle automatique, les échos transposés et les suppléments sans continuité stricte restent différés. L'analyse historique de la force de clôture et du mode n'est pas certifiée.

C11 clôturé dans le périmètre opérationnel : formules écrites, rôles de basse, soutien de quinte lié, frontières et plateaux, supplément à cible continue et distinction de destination selon centre déclaré. C11.d/e restent partiels pour les fonctions historiques plus larges. Aucun cours, corpus, suite de tests ou CI existante modifié; workflow d'exécution musicale dédié.
