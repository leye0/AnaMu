# Mémoire causale et interaction harmonique : deux études OLART-234

## Exécution effective

HEAD de départ b3fcc2ac7c8492a3cbb842fe99f6712e79c643aa. Le lot mémoire précédent était resté local, sans commit. Clonage direct de GitHub bloqué (DNS). Les deux MIDI intégraux récupérés via le connecteur sont vérifiés par git hash-object :

| Entrée | Blob Git | Attaques | Groupes ensemble |
|---|---|---:|---:|
| docs/courses/berklee-online/OLART-234/exemple.mid | b09c0a7f89583904efbe81279de9be170f622ad0 | 57 | 21 |
| docs/courses/berklee-online/OLART-234/double-retour-chez-haydn.mid | 5bd0835d0a12fe51f9fc2e52a1548368dc42cccb | 179 | 65 |

Le module memory_relations.py (blob local 4e477cd79c233c65ef7e062b44db9362b26b5625) et harmonic_memory.py (f2e78ff89b0d9487ebe46d20fd84a00723bfe3b2) ont été exécutés en Python sur ces deux fichiers. Le noyau tonal_relations.py est intégral et vérifié (f99888075650a9aa9d9e760e38e0d439aebfa4eb). Le lecteur local utilise mido et l'appariement FIFO des notes avec identifiants piste/événement ; les trames sont reconstruites localement par bornes de gates demi-ouvertes, clés uniques, lignes uniquement si une note par piste/canal. Ce sont des adaptateurs locaux de la sémantique de lecture, pas une exécution des fichiers midi_io.py et detectors.py complets. Le raccord publié appelle les vrais monophonic_source_lines et pitched_segments existants, mais le parcours général et la compilation du registre n'ont pas été exécutés. Les résultats JSON sont sérialisés en mode strict. 4 et 12 observations d'interaction harmonique respectivement, rapports de 10836 et 24034 octets. Aucun test, CI, génération ou modification des corpus.

## Rappel avant observation de la suite

Les paramètres des deux études sont identiques : contextes de 2, 4, 8 groupes d'attaques, horizons de 1 et 3 groupes ; mémoire récente = dernière attaque de la suite historique dans les 16 noires précédant la dernière attaque du contexte courant. Les témoins doivent avoir terminé leurs attaques strictement avant le début du contexte courant. Pas de regard vers l'avenir dans la sélection ; les suites réellement jouées servent uniquement à une évaluation rétrospective. Les signatures comprennent dates relatives, pistes/canaux et hauteurs, pas durées ni vélocités. Au plus 128 occurrences les plus récentes par horizon, deux témoins détaillés par suite, omissions explicites. Une requête non soutenue n'est pas un échec de prédiction ; fin de fichier censurée.

Pour contexte 4, suite 1 :

| Étude/périmètre | Requêtes soutenues évaluables récentes | Exact récent | Soutenues historiques | Exact historique |
|---|---:|---:|---:|---:|
| exemple / ensemble | 6 | 4 | 6 | 5 |
| exemple / chant piste 3 canal 2 | 10 | 10 | 10 | 10 |
| Haydn / ensemble | 2 | 1 | 16 | 15 |

Exact signifie que la suite jouée figure parmi les candidats, non que le modèle l'a sélectionnée seule. Ces petits exemples pédagogiques répètent intentionnellement du matériau. Les nombres ne sont pas un benchmark de généralisation ou une étude de perception.

## Interactions harmoniques

Le noyau harmonique existant est appliqué à la sonorité active lors de la requête, et aux sonorités historiques de contexte et d'attaque suivante, seulement pour une même racine de septième candidate. Il n'assimile pas une attaque à l'ensemble de la sonorité. Le modèle tonal fournit une cible (racine + 5 modulo 12) et des compatibilités, pas un jugement de tonalité. Des relâchements ou silences intermédiaires restent possibles ; l'attaque suivante ne constitue pas forcément une résolution fonctionnelle. Les fréquences de rappel ne sont pas des fréquences harmoniques exhaustivement annotées.

exemple.mid, contexte 4 : à 12960 ticks, touches 55 62 65 71, sol7. Les deux horizons ne retrouvent que la destination historique do majeur (48 60 64 72, à 5760). L'arrivée réelle à 13440 est la mineur (45 60 64 72), compatible avec une résolution trompeuse en do majeur. À 20640, mêmes touches de dominante, cible théorique do. La mémoire récente contient seulement la mineur ; l'historique contient la mineur et do majeur, chacun un témoin. L'arrivée à 21120 est do majeur. La voix supérieure reste si–do dans les deux cas ; la différence est la basse. Les preuves de rappel et de relation tonale sont distinctes, et les candidats non réalisés ne sont pas retirés après coup.

double-retour-chez-haydn.mid : à 22080 ticks, contexte 4, mémoire récente : une attaque après 720 ticks (52 64 80) ; historique : cette même suite et une attaque après 960 ticks (45 57 64 73), qui est celle réalisée à 23040. Ce point n'est pas une septième dominante candidate ; le rapprochement tonal s'abstient. À 24000, le contexte 4 de si7 (47 57 63 78) appelle une arrivée attendue de mi, mais le témoin historique et la sonorité réelle à 24960 (44 59 64 76) sont une collection de mi majeur sur sol dièse : le noyau existant n'y reconnaît pas une arrivée en position fondamentale. À 25920, le rappel porte sur une nouvelle attaque maintenant si7. À 26400, le rappel et la cible convergent vers mi majeur en position fondamentale à 26880 (40 59 68 76). Ce ne sont pas des décisions sur la reprise d'un mouvement authentique de Haydn : le fichier est l'étude pédagogique originale déjà présente.

## Réemploi et limites

Une continuation proposée peut être confrontée à des signatures historiques et à la relation tonale sans apprentissage séparé pour la composition. Il reste à intégrer les transformations motiviques, plusieurs destinations temporelles harmoniques, les indices de rythme, la mémoire d'œuvres antérieures et les preuves perceptives. Pas de modèle de mémoire humaine, pas d'inférence automatique de hiérarchie ni de fermeture. Le noyau ne propose pas de morceau.
