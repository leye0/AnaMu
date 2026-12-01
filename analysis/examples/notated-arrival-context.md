# Arrivées écrites et poursuite des entrées — BWV 846

Même partition externe vérifiée (blob Git `3070752d4acc73f654f21e44ce11b4c9831e07b9`) et référence de 14 attaques de l'alto. Exécution Python du parcours `analyse_score_entries`, rapport JSON sérialisé. Modules exécutés : `kern_io.py` `9799fefa058f46ca52437931a95ec4f8e8e94656`, `score_tonal_context.py` `5a55c34444a5a4cea4fdeab556b8f3cd2357ca0e`, `score_entries.py` `6e23127a28a10d0e2e525a366cb10d3a23251901`, noyaux cadentiel et tonal inchangés (`7b8d4c01db93429fbed205b5ee855c97d55bae18`, `f99888075650a9aa9d9e760e38e0d439aebfa4eb`). La CLI intégrale et la compilation globale restent non exécutées.

Les 734 attaques écrites, y compris les deux notes de l'accord-barrière final, produisent 397 tranches de sonorités. Neuf arrivées sont compatibles avec les gabarits cadentiels locaux :

| Tick | Mesure, temps | Cible | Critères compatibles | Entrées complètes en cours |
|---:|---|---|---|---:|
| 6240 | 4, 2 | do → vi | Mouvement déceptif | 1 |
| 8880 | 5, 3,5 | do majeur | Authentique imparfaite | 1 |
| 16320 | 9, 3 | do majeur | Authentique imparfaite | 1 |
| 30720 | 17, 1 | do → vi | Mouvement déceptif | 2 |
| 34800 | 19, 1,5 | ré mineur | Authentique imparfaite | 1 |
| 39360 | 21, 3 | sol majeur | Authentique imparfaite | 1 |
| 42720 | 23, 2 | do majeur | Authentique imparfaite | 0 |
| 44160 | 24, 1 | do majeur | Authentique parfaite | 0 |
| 48240 | 26, 1,5 | fa majeur | Authentique imparfaite | 0 |

Au tick 44160, le mouvement des touches 43/55/62/71 vers 48/55/64/72 correspond au gabarit de cadence authentique parfaite. Il survient dans un intervalle sans sujet complet (42720–44400), seulement 240 ticks avant l'entrée suivante au ténor. Une autre entrée complète suit à l'alto au tick 45360, et se termine au tick 48120. L'arrivée compatible de m. 24 ne constitue donc pas la fin de l'activité thématique.

La sonorité écrite finale, de 50880 à 51840, contient les touches 48,60,76,79,84 (classes 0,4,7, grave do). Le noyau ne produit pas d'arrivée cadentielle authentique compatible à cette dernière attaque : cela n'exclut pas une cadence de fin. L'absence de réduction contrapuntique et de hiérarchie métrique empêche d'établir une lecture harmonique complète. Les cibles locales ré, sol et fa ne prouvent pas des modulations. Les deux mouvements déceptifs sont aussi des relations de sonorités, non des cadences établies.

La carte des entrées (22 complètes, 38 amorces candidates), leurs cinq groupes de recouvrement et les neuf plages sans sujet complet restent inchangés. Le rapport relie les sonorités aux identifiants d'événements, aux positions des entrées et aux mouvements de lignes quand celles-ci sont explicites. Il peut servir à comparer une arrivée suivie de nouveaux sujets et une véritable fin dans une future réalisation. Aucun générateur, suite de tests ni changement CI.
