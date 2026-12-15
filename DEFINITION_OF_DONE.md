# Definition of Done — AnaMu

## 1. Objectif et portée

Ce document fixe les critères communs de clôture des sujets de développement d'AnaMu, indépendamment du domaine musical ou technique et de l'agent responsable. Il complète les consignes du projet ([AGENTS.md](AGENTS.md), [analysis/AGENTS.md](analysis/AGENTS.md)) sans modifier les autorisations de tests et de CI existantes. La décision du 14 décembre 2026 ([goal.md](goal.md)) autorise le développement bidirectionnel.

Notre objectif est de transformer toute la matière musicale académique disponible en une intelligence opérationnelle, capable de comprendre et d'expliquer les œuvres avec profondeur, de composer, critiquer, corriger et transformer en réinvestissant cette même connaissance. Nous cherchons un moteur musical cohérent et utilisable, non une collection de détecteurs superficiels ni une solution définitive à tous les problèmes de recherche en musicologie.

## 2. Le risque à éviter : une définition de « terminé » qui recule

Un sujet musical peut presque toujours être approfondi : nouvelles variantes, corpus, représentations, contextes stylistiques, interactions avec d'autres domaines, meilleures interprétations, optimisation de la précision.

Ces approfondissements sont utiles, mais ne doivent pas devenir automatiquement de nouvelles conditions de clôture. Sans limite explicite, l'agent peut développer indéfiniment un sujet déjà opérationnel tandis que d'autres connaissances restent incomplètes. La validation peut alors devenir un programme de recherche autonome, et les pourcentages d'avancement peuvent stagner sans refléter les capacités effectivement livrées.

La rigueur consiste à rendre les capacités et leurs limites explicites, non à éliminer toute limite avant de livrer.

## 3. Définir le résultat avant de prolonger le chantier

Pour chaque sujet, identifier à partir de la matière académique disponible et des besoins du moteur :

- les connaissances et capacités essentielles attendues ;
- les principales variantes et distinctions nécessaires à une interprétation musicalement correcte ;
- les entrées et représentations requises, ainsi que les interactions indispensables avec le reste du moteur ;
- une manière proportionnée de démontrer que la capacité fonctionne réellement.

S'appuyer sur le périmètre déjà défini dans le projet et sur les apprentissages sourcés. Ne pas créer une procédure documentaire parallèle, un nouveau catalogue de sous-tâches ou une grille administrative pour satisfaire cette règle.

Le périmètre ne doit être ni réduit artificiellement pour déclarer un sujet terminé, ni étendu à chaque possibilité de perfectionnement découverte. Une exigence essentielle oubliée doit être intégrée ; une amélioration non indispensable doit être distinguée du travail de clôture.

## 4. Critères obligatoires de clôture

Un sujet peut être déclaré **terminé (100 % dans son périmètre défini)** lorsque les conditions applicables suivantes sont remplies :

1. **Couverture du savoir.** Les apprentissages essentiels attestés par la matière disponible sont pris en compte. Aucun mécanisme central ou distinction indispensable n'est laissé de côté. Les connaissances nécessitant un jugement humain, un contexte ou des données indisponibles sont représentées avec leur statut réel, sans simulation trompeuse.
2. **Capacité opérationnelle.** Le savoir est transformé en représentations, relations, contraintes, transformations ou opérations effectivement utilisables. Pour un sujet analytique, AnaMu sait observer, interpréter et contextualiser le phénomène, et pas seulement le nommer. Pour un sujet technique, la capacité attendue est utilisable par le moteur.
3. **Robustesse musicale essentielle.** Les principales variantes, les ambiguïtés pertinentes, les conditions d'application et les contre-cas déterminants sont traités. Une observation n'est pas présentée comme une certitude lorsque les preuves sont insuffisantes.
4. **Intégration.** La capacité est accessible par les parcours pertinents du moteur et exploitable par les autres domaines qui en dépendent. Les primitives communes sont réutilisées ; les interfaces et coordonnées nécessaires sont cohérentes. La connaissance est effectivement réutilisable dans les sens d'usage pertinents au périmètre livré, dont la composition, la critique et la transformation lorsque cela a un sens musical, sans imposer une symétrie artificielle ni dupliquer la théorie.
5. **Preuve musicale ou fonctionnelle.** La capacité a été réellement exécutée sur des entrées appropriées et ses résultats ont été examinés. Les preuves permettent de constater le comportement attendu, les distinctions importantes et les limites significatives. Une compilation, une définition théorique ou un workflow déclenché ne suffit pas.
6. **Livraison et traçabilité.** Le code et les preuves sont intégrés au projet selon le flux de travail convenu. Le suivi d'avancement décrit succinctement les acquis, les sources pertinentes et les limites qui subsistent.

Le statut 100 % signifie que le résultat convenu est livré et démontré. Il ne signifie pas que le phénomène est résolu pour toute la musique, toutes les écoles théoriques, tous les styles et toutes les représentations possibles.

## 5. Validation proportionnée, pas validation infinie

La validation doit répondre à une question concrète : **dispose-t-on d'une preuve suffisante que la capacité attendue est réellement opérationnelle et musicalement pertinente ?**

Un passage bien choisi, une œuvre existante ou quelques cas contrastés peuvent suffire si les distinctions essentielles sont effectivement démontrées. Un corpus plus vaste est justifié lorsqu'il répond à un défaut, à une ambiguïté importante ou à une question de généralisation qui fait partie du résultat attendu.

- Privilégier l'exécution du vrai moteur sur les entrées existantes, localement ou via les workflows musicaux autorisés.
- Examiner les sorties, les contre-cas et les échecs significatifs ; conserver les observations contraires à l'hypothèse.
- Ne fixer aucun quota arbitraire de cas, de sources, de corpus, de citations, de tests, de taux de concordance ou d'experts.
- Ne pas répéter une confrontation déjà concluante sans raison nouvelle. Ne pas retarder une clôture uniquement pour obtenir davantage de preuves du même comportement.
- Ne pas masquer un défaut essentiel sous prétexte d'éviter le perfectionnisme. Ne jamais inventer de résultat, de preuve ni de taux de réussite.

Les règles existantes concernant les suites de tests, la CI, les sources et l'exécution musicale restent applicables.

## 6. Distinguer les lacunes bloquantes des améliorations

Avant de poursuivre un sujet avancé, qualifier chaque manque selon son impact sur le résultat attendu.

| Nature du manque | Décision |
| --- | --- |
| Connaissance essentielle absente ou résultat fondamentalement incorrect | Bloque la clôture ; corriger. |
| Capacité essentielle implémentée mais non accessible ou non démontrée | Bloque la clôture ; intégrer ou exécuter. |
| Dépendance externe indispensable indisponible | Signaler le blocage, sa conséquence et la condition de reprise ; avancer ailleurs. |
| Variante marginale, précision supplémentaire, optimisation, corpus additionnel ou généralisation hors périmètre | Documenter comme amélioration non bloquante si les critères de clôture sont satisfaits. |
| Question de recherche ouverte ou phénomène dont l'interprétation reste intrinsèquement ambiguë | Conserver l'incertitude et les alternatives ; bloque seulement si l'objectif essentiel exige une capacité non encore obtenue. |

Une nouvelle découverte ne rouvre pas automatiquement un sujet terminé. Le rouvrir si elle révèle un défaut essentiel, une exigence académique indispensable omise ou une évolution explicitement décidée du périmètre.

## 7. Choisir le travail qui augmente le plus l'intelligence commune

Le développement doit progresser à la fois en largeur et en profondeur, avec priorité aux lacunes qui empêchent une compréhension musicale cohérente.

- Terminer les capacités déjà proches de la clôture lorsque les efforts restants sont substantiels pour leur usage.
- Privilégier les mécanismes communs et les intégrations qui débloquent plusieurs connaissances ou domaines.
- Équilibrer l'achèvement des sujets essentiels ; ne pas monopoliser les itérations sur un sujet déjà utilisable pour perfectionner des cas marginaux.
- Examiner progressivement des œuvres entières et les interactions entre domaines, plutôt que multiplier les mécanismes isolés.
- Coordonner les dépendances et les interfaces avec les autres agents. Une extension transversale doit avoir un périmètre propre et ne pas empêcher la clôture des capacités qui fonctionnent déjà indépendamment.

Aucune phase de recherche, d'architecture ou de documentation supplémentaire ne constitue un préalable général à la livraison d'une capacité opérationnelle.

## 8. Suivi honnête de l'avancement

Les pourcentages dans [avancement.md](avancement.md) et [AVANCEMENT.md](AVANCEMENT.md) reflètent le travail réellement restant pour satisfaire les critères de clôture, pas la quantité de code écrite, le nombre d'exécutions ou une estimation de la perfection théorique.

Réexaminer les sujets existants à la lumière de cette définition à partir du code et des preuves déjà disponibles. Ne pas exiger de nouvelles validations redondantes pour appliquer le présent document. Promouvoir un sujet lorsque les critères sont effectivement satisfaits, y compris directement à 100 % ; ne pas imposer des paliers arbitraires. À l'inverse, ne pas augmenter un pourcentage pour donner une impression de rapidité.

Pour tout sujet encore ouvert, indiquer le manque essentiel restant et le prochain résultat concret à livrer. Pour un sujet terminé, distinguer les limites connues des éventuelles améliorations futures. Un blocage doit être explicite et ne doit pas immobiliser les autres chantiers.

Le 100 % d'un sujet ne déclenche pas automatiquement une nouvelle phase du projet. La composition incrémentale est déjà autorisée par goal.md ; elle n'exige pas la clôture préalable de tous les sujets analytiques. Les six critères de clôture restent applicables.

## Principe directeur

**Livrer une intelligence musicale complète au regard des objectifs définis, et non une recherche sans fin de perfection.**

Un agent doit savoir non seulement approfondir une connaissance, mais également reconnaître quand celle-ci est suffisamment opérationnelle, intégrée et démontrée pour clôturer le sujet et consacrer ses efforts à la prochaine lacune réelle.
