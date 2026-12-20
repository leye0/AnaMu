# C10 — Réseaux de suspensions, résolutions différées et agents communs

## Contrat musical

MUTH-202, « Quatre phases d'un retard Renaissance », MUTH-204, « Retenir une note n'est pas la réattaquer », CP-311, et Alexander Morgan, [Renaissance Ternary Suspensions in Theory and Practice](https://theory.esm.rochester.edu/integral/33-2019/morgan/) (2019). Réutilisation de [C08](ornament-episodes-execution.md), [C09](renaissance-suspensions-closure.md) et du [réseau écrit initial](notated-counterpoint-execution.md).

suspension_chains.py observe une préparation consonante, la persistance du même patient quand son partenaire change de hauteur, puis les rencontres réellement entendues jusqu'à une résolution candidate. Une résolution peut être ascendante (retardation), descendante, ornée ou différée après le pas lorsque le partenaire reste dissonant. Les alternatives de cible sont distinguées par note, date de pas et date de consonance; la première consonance éventuellement antérieure à la cible est conservée. Les chemins ornés réutilisent suspension_patient_path de C09, bornés à sept attaques après le patient, avec boucles, réattaques et détour inférieur par tierce. Un contexte de quarte non déterminé interrompt la preuve d'une cible; un silence ou accord-barrière sépare les suites de paire. Un patient sans cible reste visible, sans faute stylistique inférée.

Les relations sont regroupées par identifiants réels, non par proximité de hauteur. Le même patient avec plusieurs agents ne constitue pas plusieurs patients. Pour un agent commun, les intersections temporelles des dissonances tenues, les patients distincts et les dates candidates de résolution sont séparées : une coexistence n'est pas nécessairement un double retard résolu. Les dates de résolution alignées sont des hypothèses portant sur plusieurs patients, pas des certifications harmoniques globales.

Deux types de liens dirigés : résolution devenue préparation et note d'agent devenue patient. L'identité de la note et l'intersection entre résolution effective et préparation suivante sont obligatoires; un nouveau départ doit être postérieur. Les composantes conservent les alternatives ramifiées, les terminaisons sans cible et les intervalles entre départs, sans énumérer exponentiellement les chemins ni choisir un chemin historique unique. La profondeur inclut les éventuelles terminaisons non résolues; elle n'est pas le nombre de retards stricts. La métrique de chaque départ, résolution et lien est disponible quand la grille écrite est prise en charge, et les profils structuraux C09 sont rattachés par identité de patient et d'agent initial et date, sans exiger une perfection à chaque maillon. Les quatre phases, leurs ornements et leurs groupements ne sont pas dupliqués. Le résultat est intégré aux parcours score-counterpoint et score-entries.

## Exécution native sur le checkout consolidé

[Run C10 47261801057](https://github.com/leye0/AnaMu/actions/runs/47261801057), job 144802786537, commit 2c16063a9ede8c18e7ca5029d268bb7c89cc6db7, intégrant les cinq commits concurrents depuis 3281c79. Installation du paquet réel puis python analysis/validation/c10_native.py. Les neuf partitions JRP sont les sources épinglées et vérifiées de C09 (révision 6f362fbd4af3fb91e158f186957bb83a50961e97), avec les mêmes quatre projections de notation. BWV 846 est ajouté, [wtc1f01.krn](https://github.com/humdrum-tools/bach-wtc-fugues/blob/5095752e0503c63663f28f4b8d21a5b6ea081a08/kern/wtc1f01.krn), blob 3070752d4acc73f654f21e44ce11b4c9831e07b9, lu directement. Les événements comprennent les accords-barrières comme événements groupés. Aucune redistribution des corpus.

| Source | Événements | Liens locaux | Avec cible | Agents communs / alignés | Composantes | Profondeur max |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Obrecht, Mille quingentis | 1808 | 410 | 217 | 91 / 17 | 32 | 5 |
| Da pacem, Gloria | 1285 | 204 | 122 | 43 / 8 | 22 | 4 |
| De beata virgine, Sanctus | 1482 | 407 | 184 | 112 / 18 | 23 | 4 |
| Busnoys, L'homme armé, Sanctus | 1416 | 294 | 158 | 57 / 9 | 27 | 4 |
| Ave maris stella, Sanctus | 1264 | 250 | 123 | 64 / 13 | 19 | 6 |
| Pange lingua, Sanctus (projection) | 1332 | 139 | 81 | 13 / 3 | 5 | 2 |
| Sine nomine, Sanctus (projection) | 990 | 140 | 95 | 21 / 6 | 11 | 3 |
| L'homme armé super voces, Sanctus (projection) | 1436 | 294 | 123 | 57 / 4 | 20 | 3 |
| Hercules dux Ferrarie, Sanctus (projection) | 979 | 126 | 79 | 24 / 3 | 10 | 3 |
| Bach, BWV 846, fugue | 733 | 278 | 152 | 42 / 3 | 29 | 7 |
| Total | 12725 | 2542 | 1334 | 524 / 84 | 198 | 7 |

1819 notes patients distinctes (somme par œuvre), 377 groupes de patients à partenaires multiples, 378 liens résolution→préparation et 270 relais agent→patient. 196 liens avec cible ornée, 39 liens avec un délai positif entre le pas du patient et la consonance. 100 composantes ont au moins une terminaison sans cible établie. Les 167 profils Renaissance C09 sont préservés et rattachés; un profil à quatre phases supplémentaire dans Bach est une géométrie compatible, pas une preuve de style Renaissance. Les 2542 relations locales comprennent des lectures alternatives et des départs sans résolution établie. Aucun de ces comptes n'est un taux de rappel musicologique.

## Comparateurs localisés

- Obrecht, agent spine:1:row:1055, patients spine:3:row:1054 et spine:4:row:1054 : dissonances simultanées 792320–793600, deux cibles à 793600, agent commun. Ce cas se raccorde au double retard du rapport C09 initial; le réseau distingue la quinte de soutien et l'octave de perfection dans les profils structuraux.
- Obrecht, réseau 636000–661440 : cinq maillons dirigés au maximum. Le patient de la partie 2 à la ligne 843 devient patient suivant contre les parties 1 et 4; la ligne 849 est à son tour la cible commune et la préparation suivante. Les relations parallèles ne sont pas comptées comme des patients différents. Autres cibles plus tardives possibles : il s'agit d'une composante ramifiée, non d'une réduction unique.
- De beata, mesures 83–85, parties 2/3 : patient de la partie 3 ligne 552, quarte contre basse à 384960; pas à 387840, consonance à 388800 (960 ticks de délai). Dans la paire inversée, patient partie 2 ligne 554, seconde à 387840, résolution immédiate ligne 556 à 388800 ou réattaque ligne 558 à 389760; cette dernière est la préparation du retard suivant à 391680, résolu ligne 560 à 393600 puis perfection C09 à 395520. Lien attesté par ID ligne 558, intervalle de départs 3840 ticks, de résolution à nouvelle dissonance 1920, signature 3/1. Ce lien correspond à une partie de la chaîne discutée par Morgan; la première anticipation et les événements de relais simultanés ne sont pas tous liés par le critère strict d'intersection. Pas de perfection fabriquée au premier maillon.
- Sine nomine, lignes 42–47 : résolution du patient de partie 1 ligne 44 à 12960, l'agent de partie 4 ligne 43 devient le patient à 13440. 480 ticks séparent résolution et nouveau départ; le même événement est conservé.
- Bach, lignes 59–62, patient partie 2 : neuvième majeure à 6360, pas ascendant à 6480, arrivée consonante à 6600 après changement de partenaire, soit 120 ticks de délai. Ne pas appeler ce cas retard descendant strict. Le réseau de 15360–18480 atteint sept liens dirigés; plusieurs patients et relais coexistent, et les terminaisons indéterminées restent visibles. Bach présente 20 liens avec délai après pas sur les 39 observés, sans en faire une signature statistique du style baroque.

Le [parcours général 47261801010](https://github.com/leye0/AnaMu/actions/runs/47261801010), même checkout, job 144802786136, a produit les cinq rapports de référence avec code 0. Le parcours dédié a produit les dix observations de partition. Les journaux ont été récupérés et examinés; pas seulement le code retour.

## Clôture et limites

C10 couvre les réseaux de notes, agents communs, chaînes par identité, retards simultanés et résolutions différées ou ornées dans le périmètre déclaré, avec comparaison de répertoires. Les chaînes à patient ou agent implicite, relais instantanés sans préparation commune attestée, changements d'identité déduits d'une réduction, chemins au-delà des bornes, graphies non prises en charge, tactus et fonctions harmoniques historiques restent des extensions. Les opérations peuvent servir à évaluer une réalisation future selon des contraintes de continuité, sans deuxième moteur de théorie. Aucun corpus, cours, suite de tests ni CI existante modifié; workflow de parcours musical dédié conformément à AGENTS.md.
