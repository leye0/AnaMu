# Trajectoires de dominante — parcours du 2 décembre 2026

## Périmètre

Noyau `dominant_paths.py`, blob Git recalculé localement et vérifié après publication : `3877d2643a3e319c239efd7f5ae70b9b4808e39c`. Lecture Python locale avec mido des cinq MIDI récupérés via GitHub ; tranches de touches actives, identifiants d'événements et correspondances piste/canal. Aucun marqueur harmonique lu. Extraits nécessaires des primitives existantes reproduits localement. La CLI intégrale et le compilateur de connaissances n'ont pas été exécutés : DNS GitHub indisponible dans le terminal. Aucun test automatisé, aucune nouvelle œuvre, aucune modification des corpus ou de la CI.

Les cours mobilisés sont HR-216 (chaîne de dominantes, destination finale), HR-213 (ii associé, substitution avec quinte omise et tension ♯11), HR-212 (résolution détournée et contre-exemple de structures constantes), MUTH-151 (cadence rompue en mineur chez Mozart). Les fiches restent des documents de matière attestée et des applications AnaMu, non des syllabus exhaustifs.

## Exécutions

| Fichier original dans docs/courses/ | Attaques | Empreinte et résultats |
| --- | ---: | --- |
| berklee/HR-216/exemple.mid | 45 | Empreinte annoncée `3355aaf3d7b24531202f8d05b1988cf91d254c84`, empreinte des octets récupérés `79b9a718e0044dffad02ab9f0e36c8f2ec69929b`, 416 octets. Deux chaînes E7–A7–D7–G7–Cmaj7 (0–9528 ticks) et D7–G7–Cmaj7 (11520–17179). Les trois cibles intermédiaires sont des dominantes, non des toniques établies. Gaps 72 ticks, queues de relâchement conservées. Résultat **provisoire** : incohérence de SHA non résolue malgré nouvelle récupération à main et à son SHA. |
| berklee/HR-213/exemple.mid | 30 | SHA vérifié `3d8f53e6a5205a34146cbeb06063894123bdc506`. Dm7–G7–Cmaj7 (0–5664) et Dm7–D♭7♯11 sans quinte–Cmaj7 (5760–11424). Les deux parcours partagent fa et si/do♭ comme classes guides ; les mouvements des voix sont inconnus, car les parties polyphoniques partagent un canal. Gaps 96 ticks. |
| berklee/CM-212/exemple.mid | 15 | SHA vérifié `b2101b340652b80c0295bfd536bc4f6dc66af07a`. D–G–C n'est pas assimilé à une chaîne de septièmes, ni C à une dominante de F sans preuve. |
| berklee/HR-212/dominante-resout-devie-ou-glisse.mid | 100 | SHA vérifié `592bfb038863ab39d81b03fa150dd163644c4dd2`. G7→Am (26880–30720), appui antérieur C à 23040, sensible et septième résolues par les lignes sources ; Dm7–G7–C (7680–13440). La branche G7–A♭7–B♭7 ne produit pas de chaîne dirigée. |
| berklee/HR-212/exemple.mid | 56 | SHA vérifié `2643d211fa70f5d649f84a720feb0a6ae348d5fc`. G7→Am7 avec Cmaj7 antérieur, écart 101 ticks après la queue de relâchement ; lecture vi du majeur étayée localement sans cadence établie. |

246 attaques : 201 sur quatre fichiers dont le SHA est confirmé ; 45 sur HR-216 dont le SHA demeure incohérent. Sept résultats candidats, dont deux provisoires de HR-216. Une première exécution confondait les triades majeures de CM-212 et plusieurs successions de HR-212 avec des dominantes chaînées ; le noyau a été corrigé pour exiger deux septièmes exactes successives en position fondamentale. Le parcours corrigé ne produit plus ces faux positifs. Une deuxième correction recherche les appuis tonals avant d'interrompre la recherche sur une septième concurrente, et conserve les preuves intermédiaires.

## Apports et limites

- Chaînes maximales de septièmes dont les racines successives réalisent les cibles attendues, arrivée finale séparée (triade ou septième explicite), cibles intermédiaires et mouvements de tendance par arête.
- V–vi en majeur ou V–VI en mineur, triade ou septième, avec appui modal local borné et tendances observables séparément. L'exemple de Mozart K.310 est documenté dans MUTH-151, mais le dépôt ne fournit pas de MIDI correspondant identifié ; **la variante mineure n'a pas été exécutée sur un exemple positif**.
- ii associé à une dominante ordinaire ou substituée, jusque sur maj7 ou m7 ; reconnaissance limitée de la coquille ♯11 sans quinte effectivement présente dans HR-213. Pas de généralisation arbitraire à toutes les tensions ou substitutions.
- Les silences sont mesurés, non remplis. Seules les queues de relâchement prouvées par inclusion stricte des identifiants sont traversées ; aucun autre événement intermédiaire n'est éliminé. La recherche ne franchit pas un gap plus long que la plus courte des deux tranches d'ancrage. Pas de réduction harmonique générale, de voix reconstituées, de graphie ni de preuve de clôture.

Le noyau commun peut comparer des réalisations proposées dans une composition future sans autre jeu de règles. Le détecteur tonal_context existant reçoit les nouveaux résultats et les rattache à leurs concepts. La CLI intégrale reste à vérifier sur un checkout complet. Prochain lot : valider les variantes mineures et les sixtes italienne/française, élargir les préparations et les relations entre dominantes dans les renversements, puis confronter les pivots chromatiques sur partition.
