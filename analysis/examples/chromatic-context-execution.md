# Lectures chromatiques — parcours musical du 30 novembre 2026

Exécution locale Python du noyau `chromatic_relations.py` sur les originaux MIDI récupérés en base64 et vérifiés par `git hash-object`. Lecture mido et tranches de touches actives; aucun marqueur d'accord lu. Les pistes/canaux correspondent aux lignes sources, pas à une attribution de voix universelle. Le noyau exécuté a pour blob Git `f3266f8251fbfb1632c0128e6a6aff90ade1bb7a`.

## McGill MUTH-251 : diminué ornement ou dominante

`docs/courses/mcgill/MUTH-251/diminue-ornement-ou-dominante.mid` (blob `8f41d6c7c4aed04d3ac0dcbb8084ada742d68752`), 64 attaques, deux segments de huit tranches.

- 3840–5760 : touches 48,54,63,69. Les quatre destinations ré♭, mi, sol et si♭ restent listées, mais aucune triade cible immédiate n'est observée. Le do de la basse est stable et les trois autres lignes reviennent exactement à leurs hauteurs précédentes : candidat de voisinage à note commune.
- 21120–23040 : mêmes touches, puis 43,55,62,71. La seule destination avec collection cible et sensible ascendante est sol majeur, fa♯→sol dans la ligne du ténor. Les autres destinations restent des lectures théoriques sans cible immédiate observée.

## UdeM MTE-1221 : sixte allemande ou septième de dominante

`docs/courses/udem/MTE-1221/meme-touche-fa-diese-sol-bemol.mid` (blob `17700a57c7d95f4dfb825c63042113fa8970d928`), 64 attaques, deux segments de huit tranches.

- 7680–9600 : touches 44,51,60,66. Les lignes extrêmes convergent vers la classe sol, basse sol, puis une sixte et quarte compatible suivie de G. La cible ré♭ de la lecture A♭7 n'est pas observée.
- 24960–26880 : mêmes touches. Do monte à ré♭ et sol♭ descend à fa; arrivée ré♭ majeure sans quinte, convergence vers sol non établie. La lecture de septième est soutenue, sans déduire la graphie ni certifier une modulation.

Limites : le noyau exécuté est celui intégré, mais le parcours local n'a pas compilé l'inventaire complet ni exécuté la CLI intégrale. Les rapports du moteur attachent les événements et les références de cours. Le calcul ne constitue pas une audition ou une validation musicologique indépendante. Aucune suite de tests ou CI modifiée.
