# Conservation et transformation du matériau lors de la réorchestration

Ancrages : CM-441 Q1, CM-375 Q3, AR-228 Q2, AR-331, AR-201. Les opérations réutilisent les relations affines mélodiques et les tranches actives du moteur. Les correspondances de classe sont des intersections de multiensembles, pas une séparation ou un appariement de voix.

## Exécution

Même cinq MIDI vérifiés que dans [texture-geometry-execution.md](texture-geometry-execution.md). Le noyau orchestral_material.py, blob ba8f828606c0b9d352dcf095d2fb644f9dbfa524, a été exécuté sur les événements de read_midi et les tranches demi-ouvertes reconstruites comme dans pitched_segments. Rapports JSON produits. Le chemin choisi est comparé via compare_realizations; aucune voix inférée. Les blocs de quatre mesures glissent, doivent être disjoints et partager les dates de la grille; un dernier segment incomplet ne crée pas de ticks fictifs. Un bloc précédent compatible et non chevauchant par couche et type de sélection est retenu si le fond change ou si la couche change.

| Étude | Comparaisons candidates | Résultat principal |
|---|---:|---|
| CM-341 | 0 | Seulement deux mesures, hors contrat de recherche |
| CM-441 | 1 | Piano m.1–4 vers flûte m.5–8 |
| CM-375 | 6 | Bois A→D, violoncelle B→D, trois fenêtres glissantes |
| AR-331 | 3 | Saxophone, ancre supérieure du piano, basse conservés |
| AR-201 | 4 | Deux chemins réalloués, basse et saxophone conservés |

### CM-441 : la réduction reste reconnaissable, mais n'est pas copiée à l'identique

Bloc 0–7680 → 7680–15288 (dernière mesure partielle, comparaison de 7608 ticks). Les seize attaques aiguës du piano et les seize de la flûte ont les mêmes hauteurs, dates relatives et durées. Les 29 attaques de hauteur de la réduction correspondent en classe et date à 29 des 53 de l'orchestration, mais seulement 24 coïncident en registre. Hors chemin choisi : 13 attaques dans la source, 37 dans l'orchestration, 13 correspondances de classes et seulement 8 de registre. Aucune correspondance individuelle entre doublures n'est inventée.

Les classes actives de la réduction sont contenues dans celles de l'orchestration pendant 7332 des 7392 ticks où la réduction est active (99,19 %). L'égalité d'ensembles vaut 4678 ticks sur la grille entière, dont 216 où les deux sont vides : 4462 ticks actifs égaux. Il reste 60 ticks actifs où des classes de la réduction ne sont pas contenues. Ce sont des mesures exactes de touches, pas une proportion de fidélité musicale ou de fonction harmonique. Le contraste porte sur registre, multiplicité, durées et nouvelles lignes; il ne démontre pas une orchestration acoustiquement équilibrée.

### CM-375 : synthèse de matériaux

Le bloc final m.13–16 possède deux chemins de bois de seize attaques identiques à ceux de m.1–4, et un chemin de violoncelle de seize attaques identique à m.5–8. Les dates et hauteurs sont égales mais les durées ne sont pas toutes égales. Les 32 événements des bois A et les 28 événements de hauteur de la région B sont retrouvés dans les 60 événements du bloc final au registre et aux dates correspondantes. Ce sont deux comparaisons distinctes, pas une affectation de toutes les notes à une origine unique. Les fenêtres glissantes supplémentaires de violoncelle (4, 8 et 12 attaques) incluent des silences de couche et ne définissent pas de nouvelles sections.

### AR-331 et AR-201 : deux formes différentes d'enrichissement

AR-331 : les 32 attaques du saxophone conservent hauteur, rythme et durée; les 49 événements de hauteur du premier bloc sont retrouvés au registre dans les 81 du second. Toute classe active du premier bloc est contenue dans le second pendant ses 7528 ticks d'activité. Deux vents supplémentaires épaississent le matériau, sans preuve d'indépendance mélodique complète.

AR-201 : mêmes 68 événements dans les deux blocs, et égalité des multiensembles enregistrés actifs pendant les 7680 ticks, dont 80 ticks où les deux sont vides. Deux chemins passent de la couche de trompette à l'ancre supérieure du piano et inversement (8 et 4 attaques). La basse et le saxophone restent identiques pendant que le reste est réalloué. Ce cas relie l'ancienne observation de réallocation exacte aux profils de densité et à la conservation harmonique active.

## Limites

Les blocs sont des fenêtres de recherche, non des phrases ou sections certifiées. Comparaison à rythme exact, sans insertion ni omission de notes du chemin choisi. La sélection d'extrêmes n'infère aucune voix. Les profils actifs tiennent compte de la durée des touches, non de l'acoustique, des pédales ou de la dynamique réelle. La percussion reste hors comparaison de hauteurs. Aucune composition ni modification des cours. Intégration au moteur MIDI réalisée; parcours MIDI global et compilation complète non exécutés, aucune suite de tests ni modification de CI.
