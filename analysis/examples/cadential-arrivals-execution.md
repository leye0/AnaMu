# Configurations d'arrivée et articulation — exécution musicale

2026-11-30. Parcours du noyau `cadential_relations.py` sur les événements MIDI originaux de trois études du dépôt, lus avec mido; les identifiants d'événement et les intervalles de touches sont conservés. Le fichier du noyau exécuté localement correspond au blob Git `7b8d4c01db93429fbed205b5ee855c97d55bae18`. Les adaptateurs de lecture complète et la CLI n'ont pas été exécutés : cette session ne dispose pas d'un checkout complet.

## OLART-234 : même chant, basses différentes

Source : `docs/courses/berklee-online/OLART-234/exemple.mid` (blob Git `b09c0a7f89583904efbe81279de9be170f622ad0`), 57 attaques; fiche, section « Cas et MIDI — résoudre le chant ne suffit pas à conclure ».

| Ancrage (ticks) | Arrivée (tick) | Configuration | Silence après arrivée |
|---|---:|---|---|
| 5280–5720 | 5760 | V7–I : critères parfaits compatibles | 140 ticks |
| 12960–13400 | 13440 | V7–vi : déceptif en majeur compatible | 140 ticks |
| 20640–21080 | 21120 | V7–I : critères parfaits compatibles | Aucune activité de hauteur ultérieure |

Dans chaque cas, le mouvement de la hauteur supérieure vaut +1 demi-ton. La sonorité complète de dominante est suivie de 39 ticks de relâchement partiel et d'un tick sans touche active. La lecture continue ne doit pas effacer ces événements ni considérer chacun de ces silences comme une frontière de phrase.

## MUTH-150 et HR-212

MUTH-150 (16 attaques) : le moteur relève deux formes V–I possibles, dont une triadique interne C–F au tick 1920 avec +1 demi-ton supérieur et aucune pause ensuite; la forme G7–C au tick 5760 arrive avec mi comme hauteur supérieure (critères imparfaits compatibles) et sans activité de hauteur ultérieure. La première est une **forme locale**, non un changement de tonalité ou une cadence établie.

HR-212 (100 attaques) : aux ticks 7680, 24960 et 42240, les arrivées compatibles avec les critères parfaits se poursuivent sans pause. Au tick 11520, l'arrivée sur do a mi au sommet; au tick 28800, le mouvement déceptif est compatible. Aucune de ces configurations internes n'établit la clôture de la phrase.

La classification porte sur les sonorités observées et les extrema, non les voix musicales certaines. La contrainte de rapprochement temporel est un paramètre de recherche : le silence ne doit pas excéder la durée du plus court ancrage. L'identification du centre, la fonction de phrase, les graphies et l'écoute restent nécessaires. Aucun seuil n'est utilisé pour déclarer une cadence effective. La demi-cadence et la hiérarchie des phrases restent à intégrer. Les résultats sont également réutilisables pour vérifier les relations dans de futures réalisations compositionnelles.
