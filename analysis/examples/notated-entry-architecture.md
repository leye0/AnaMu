# Organisation des entrées — BWV 846

Reprise locale du relevé externe et des modules vérifiés dans [Variantes notées et amorces](notated-entry-variants.md). Blob de la partition `3070752d4acc73f654f21e44ce11b4c9831e07b9`. Modules exécutés `fugal_architecture.py` `3e97a754469f4539c210feb556890f236e09c25a`, `score_entries.py` `26f7dbfb86023098af7dbbe54409cfbdb577d058`, lecteur et comparateur inchangés. Référence explicitement sélectionnée : spine:3, 14 attaques. Le parcours Python analyse_score_entries est exécuté avec sérialisation JSON; la CLI intégrale et la compilation globale des connaissances restent non exécutées.

Les premières entrées de l'alto, soprano, ténor et basse se succèdent aux ticks 240,3120,6000,8880. La portée de leurs quatre premières entrées est 240–11640, sans autre entrée complète commençant dans cette portée. Il n'y a pas de recouvrement effectif entre ces quatre entrées. Une exposition est compatible avec cet ordre; la fonction n'est pas certifiée.

| Nombre d'énoncés complets en cours (portées temporelles) | Ticks |
|---:|---:|
| 0 | 7560 |
| 1 | 27480 |
| 2 | 14880 |
| 3 | 1200 |
| 4 | 720 |

Au moins un sujet complet est en cours pendant 44280 ticks sur 51840 (85,42 %). Ce calcul couvre les portées des entrées et non la durée sonore d'une voix. Les groupes connexes de recouvrements retardés de notes écrites entre énoncés complets sont :

| Portée (ticks) | Entrées | Arêtes de recouvrement |
|---|---:|---:|
| 11760–15120 | 2 | 1 |
| 18480–24240 | 3 | 2 |
| 25200–34680 | 6 | 8 |
| 34800–42720 | 4 | 3 |
| 44400–48120 | 2 | 1 |

Le groupe central est le plus étendu et le plus connecté. Les 15 arêtes ne sont pas 15 strettes établies. La couverture simultanée des portées atteint quatre entrées pendant 720 ticks.

Neuf plages sans sujet complet, dont une anacrouse silencieuse (0–240), sept intervalles internes (3000–3120,5880–6000,11640–11760,15120–15600,24240–25200,34680–34800,42720–44400) et la fin 48120–51840. Les intervalles internes contiennent de l'activité écrite, de une à quatre voix. La plus longue plage interne, 42720–44400, contient une amorce non incluse dans un sujet complet; les autres ne contiennent pas d'amorce non incluse détectée sous cette portée. La fin après le dernier sujet contient quatre voix actives à différents instants, y compris l'accord-barrière final. Aucun de ces intervalles n'est automatiquement un épisode.

Sur 38 amorces candidates, 22 sont entièrement incluses par leurs identifiants dans une entrée complète de la même voix; 16 ne le sont pas. L'amorce de dix attaques au ténor (tick 25680) se recouvre avec les entrées complètes de l'alto et de la basse; celle de sept attaques au soprano (tick 28080) avec l'entrée complète de la basse. Elles restent distinctes du compte des sujets complets. Le résultat localise ces interactions sans établir une fonction thématique pour toutes les amorces.

En composition, les mêmes opérations permettent de comparer la couverture du matériau, les recouvrements effectifs et l'activité des voix en dehors des entrées. Aucune génération de production, suite de tests ni modification CI.
