# C09 — Groupements concurrents, perfection et hémiole candidate

## Matière et opération

MUTH-202 et Alexander Morgan, [Renaissance Ternary Suspensions in Theory and Practice](https://theory.esm.rochester.edu/integral/33-2019/morgan/), Intégral 33 (2019), exemples 2–4, 10, 12, 14–16. Le rythme contrapuntique n'est pas nécessairement la battue écrite. L'unité de durée d'un retard complet et la place de sa perfection permettent de confronter plusieurs organisations temporelles; elles ne déterminent pas à elles seules le tactus historique.

suspension_meter.py ajoute aux profils existants un ensemble de grilles explicites à deux et trois unités. Le même point de départ de barre encodé dans une région métrique est conservé, sans réancrage sur chaque dissonance ou cadence. Si la mesure contient six unités, deux découpages internes (3×2 et 2×3) sont possibles. Une mesure de trois unités permet en plus une projection binaire couvrant deux mesures; les deux déphasages binaires sont conservés. Les emplacements nominaux des quatre phases sont calculés à partir de l'unité et non de la durée réelle éventuellement raccourcie de la préparation. La position de la perfection par rapport à la barre écrite et par rapport au groupe hypothétique reste distincte.

compare_groupings compare les dates distinctes de perfection de même unité/région, sans compter un retard double comme deux témoins temporels. Un témoin manquant ne devient pas un succès; une grille contradictoire à une date ne peut prétendre soutenir toutes les perfections. Les régions indéterminées, changements de mesure durant le retard et grilles irrégulières sont signalés et exclus des comparaisons continues. Le changement à la perfection est explicitement conservé : la nouvelle mesure n'est pas projetée rétrospectivement sur la dissonance. Les barres encodées ne sont pas nécessairement des accents audibles, et un regroupement mathématiquement possible n'est pas une hémiole attestée.

Le module est appelé par four_phase_profiles sans modifier le filtre mélodique existant ni les anciens champs metric_evidence et grouping_counts. Le rapport écrit expose le nombre de comparaisons; l'analyse des entrées réutilise la même observation.

## Exécution musicale

Le module Python exact (blob 82de3ab37fbe8b0cad71262c3c7f746058a4a971) a été exécuté localement sur les dates et signatures des témoins ci-dessous. Compilation syntaxique du module réalisée. Les partitions ont été lues via le connecteur GitHub : audit indépendant des réciproques en JavaScript, horloges synchronisées aux barres jusqu'à la fin des fenêtres, puis balayage des deux voix (consonance chromatique de paire, préparation tenue, résolution descendante conjointe et perfection contraire). Ce balayage exploratoire n'est pas une exécution du détecteur Python écrit ni une certification de toutes ses conditions (notamment graphie/basse réelle). Les données de dates et signatures ainsi obtenues alimentent le nouveau module exact. Les barres de chaque région pertinente sont vérifiées régulières, sans reconstruire un tactus. Les anciens témoins d'Obrecht proviennent du [rapport initial](renaissance-suspensions-execution.md). Le lecteur complet et la CLI ne sont pas exécutés (DNS du conteneur indisponible).

Partitions JRP, empreintes de blobs :
- [Alma redemptoris mater / Ave regina celorum](https://github.com/josquin-research-project/jrp-scores/blob/main/Jos/Jos2302-Alma_redemptoris_mater__Ave_regina_celorum.krn), 162a3aa62905f05966b1ce3153aebd6034ec78d3.
- [Missa Da pacem, Gloria (attribuée à Josquin)](https://github.com/josquin-research-project/jrp-scores/blob/main/Jos/Jos0302b-Missa_Da_pacem-Gloria.krn), 410f3f10f3fc3003c259ca1d4710eaec1cfa18d7.
- [Missa De beata virgine, Sanctus](https://github.com/josquin-research-project/jrp-scores/blob/main/Jos/Jos0303d-Missa_De_beata_virgine-Sanctus.krn), 69f54efb4f294f08fc600deaaaf15f087ab8a99f.
- [Busnoys, Missa L'homme armé, Sanctus](https://github.com/josquin-research-project/jrp-scores/blob/main/Bus/Bus1001d-Missa_Lhomme_arme-Sanctus.krn), 2d6238eb549ae829ee2fe2d08e562c60935b9841.

Les quatre nouvelles fenêtres (43, 57, 38 et 29 événements projetés, soit 167, comprenant les tenues entrantes) fournissent huit dates de perfection candidates. Les indices de parties comptent uniquement les spines kern, hors texte. Toutes les dates sont en ticks, PPQ 480. Trois dates d'Obrecht déjà documentées sont réévaluées, sans recompter les deux patients du dernier retard. Total : onze configurations temporelles.

| Œuvre, perfection | Lignes, agent/patient | Dissonance → résolution → perfection | Unité | Lecture métrique |
| --- | --- | --- | ---: | --- |
| Alma, m.34 début | 274–278, 4/3 | 188160 → 189120 → 190080 | 960 | Binaire et ternaire au début de groupe |
| Alma, m.34 milieu | 278–281, 3/4 | 191040 → 192000 → 192960 | 960 | Binaire slot 2, ternaire slot 1 |
| Alma, m.36 début | 289–293, 4/3 | 199680 → 200640 → 201600 | 960 | Binaire et ternaire au début de groupe |
| Da pacem, m.79 | 545–551, 2/4 | 395520 → 396480 → 397440 | 960 | Changement 2/1 → 3/1 à la perfection; exclu de la comparaison continue |
| Da pacem, m.83 | 564–568, 4/3 | 416640 → 418560 → 420480 | 1920 | Ternaire slot 1; binaire phase 0 slot 1, phase 1 slot 2 |
| Da pacem, m.86 | 577–583, 2/1 | 433920 → 435840 → 437760 | 1920 | Ternaire slot 1; binaire phase 0 slot 2, phase 1 slot 1 |
| De beata, m.85 | 558–562, 3/2 | 391680 → 393600 → 395520 | 1920 | Ternaire et une phase de projection binaire possibles |
| Busnoys, m.44 troisième semibrève | 376–379, 3/4 | 249600 → 250560 → 251520 | 960 | Binaire slot 1, ternaire slot 2; perfection hors barre |
| Obrecht, m.35 | rapport initial | 193920 → 194880 → 195840 | 960 | 6 unités/barre, deux lectures au début de groupe |
| Obrecht, m.38 | rapport initial | 209280 → 211200 → 213120 | 1920 | 3 unités/barre, ternaire et projection binaire |
| Obrecht, m.200 | rapport initial | 892160 → 893440 → 894720 | 1280 | 3 unités/barre, signature 3/3%2, calcul rationnel exact |

Alma : origine 0, signature 3/1, 37 barres contrôlées. La perfection au milieu de m.34 est à 3/2 battue depuis la barre. Les deux dates sur barre ne tranchent pas localement. En imposant un début de groupe à toutes les perfections sélectionnées, le modèle ternaire satisfait les trois dates, le binaire seulement deux. Cela ne suffit pas à attribuer un mètre unique à l'ensemble du motet; Morgan distingue précisément l'ambiguïté de ce type de passage. Le balayage a trouvé deux perfections sur barre et la médiane, mais n'atteste pas toutes les relations discutées pour m.34.

Da pacem : région 3/1 à 397440, barres 79–87 contrôlées. Deux perfections à trois mesures de distance; aucune phase binaire fixe sur deux barres n'aligne les deux. La lecture ternaire aligne les deux, concordant avec le raisonnement de Morgan sur la répétition du module. Le passage m.85 contient une excursion fa dièse–mi–fa dièse (lignes 579–581) dans la dissonance structurelle; c'est une seconde occurrence de la famille déjà prise en charge, non une nouvelle géométrie ornementale.

Busnoys : origine régionale 213120, signature 3/1, unité 960. La perfection à 251520 est au début du groupe binaire mais pas au début de barre, ni de groupe ternaire. Cette nuance est conforme au comparateur musicologique; un classement binaire/ternaire ne donne pas la force cadentielle à lui seul.

De beata : la perfection finale du passage de chaîne décrit par Morgan est retrouvée dans le balayage. La première suspension de la chaîne, avec anticipation et changement d'agent, reste hors filtre de quatre phases complet; ne pas la considérer absente musicalement. C10 devra relier les phases sans inventer une perfection manquante.

## Suite

C09 passe à 80 % pour les groupements et comparaisons métriques. Le tactus demeure une hypothèse non établie; le nouveau mécanisme compare des grilles, pas une interprétation de mensuration historique. Les ornements autres que la broderie inférieure et les changements d'agent dans la résolution restent à approfondir, ainsi que la lecture native du corpus et le lien aux chaînes C10. Aucun cours, corpus, test logiciel, CI ou générateur modifié.
