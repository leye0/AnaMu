# C22 — Articulation polyphonique et fins décalées

Sources : MUTH-202, MUTH-204, profils de [trajectoires et articulations](modal-counterpoint-execution.md), [clausulae](modal-cadences-closure.md) et [canons](internal-canon-execution.md). Le moteur réemploie les événements écrits et la continuité des chaînes de liaison, sans assimiler une lacune à un silence ni une fin de note à une fin de phrase.

[Run 48229605013](https://github.com/leye0/AnaMu/actions/runs/48229605013), checkout 35ca7935f2bf0a525e57e8ed37aaf04baf496e94, et [run général 48229598450](https://github.com/leye0/AnaMu/actions/runs/48229598450) réussis. Les quatre partitions sont épinglées et contrôlées par hash. BWV 846 est aussi exécutée avec la route d'entrées : mêmes résultats d'articulation.

| Source | Frontières | Interruptions | Avec autre tenue | Avec autre attaque | Formules | Relâchements synchrones / décalés |
|---|---:|---:|---:|---:|---:|---:|
| Josquin Agnus | 126 | 124 | 100 | 102 | 54 | 22 / 32 |
| Josquin Ad fugam Kyrie | 37 | 37 | 12 | 35 | 35 | 14 / 21 |
| BWV 846 | 18 | 18 | 9 | 17 | 22 | 10 / 12 |
| BWV 847 | 38 | 38 | 5 | 36 | 39 | 15 / 24 |
| Total | 219 | 217 | 126 | 190 | 150 | 61 / 89 |

229 interruptions de ligne positives sont intégralement couvertes par des silences écrits. Les deux catégories de continuation peuvent coexister. 37 formules ont au moins une interruption sur les notes d'arrivée; les autres ne sont pas invalidées pour autant. Une frontière de silence collectif a été observée.

## Témoins contrastés

- Agnus I, tick 19200 : l'altus libère sa note puis reste silencieux 1920 ticks (ligne source 46), pendant que le bassus tient et le superius attaque. La clausula régulière arrivée à 17280 a deux relâchements synchrones, mais une seule interruption : ce n'est pas une fin collective. Formule in mi à 48960 : fins décalées 49920/50400, réarticulations contiguës.
- Agnus I → II : trois lignes relâchent au tick 201600, le tenor a cessé 11520 ticks avant. Agnus II → III : les trois parties actives relâchent ensemble à 297600, malgré 47/23/68 attaques et taux différents; le tenor est explicitement non participant. L'absence d'une formule liée à cette frontière n'est pas une invalidation de la clôture écrite.
- Kyrie, tick 13440 : silence de 1920 ticks du superius, deux chaînes tenues, nouvelle attaque de l'altus. La paire arrivée à 11520 relâche à 12480/13440; les liens conservent les identités de notes.
- BWV 846, clausula arrivée à 6720 : la voix 3 relâche à 6960 et se tait 480 ticks, la voix 2 continue jusqu'à 7080 puis réattaque. Cinq points d'orgue littéraux à 51840, dont deux sur les composantes d'un accord-barrière et un sur la continuation de la chaîne de basse initiée ligne 399. Aucune segmentation de voix de l'accord n'est inventée.
- BWV 847, tick 53280 : trois relâchements et trois silences écrits de 240 ticks, reprise collective à 53520. Distinction positive avec le silence d'une voix seule.

## Clôture et limites

Les frontières écrites, reprises, tenues, silences attestés, points d'orgue, fins de sections et relâchements de clausulae sont intégrés à la route écrite commune. Les accolades de phrase sont conservées quand encodées, mais aucun témoin avec accolades n'a été observé dans ces quatre sources. Ni respiration physiologique, ni phrasé perceptif, ni intention historique ne sont inférés. Les marques explicites de phrase hors du sous-ensemble de notation et l'analyse audio restent des extensions. Le moteur ne produit aucune nouvelle musique; aucun corpus, CI existante ni suite de tests modifiés.
