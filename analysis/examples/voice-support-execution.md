# C14 — Appuis stationnaires et ostinatos dans les voix écrites

## Périmètre et intelligence commune

Les [appuis graves persistants](persistent-bass-support.md) et [réductions locales](local-reduction-context.md) établissent la distinction entre tenue, réattaque et contexte harmonique. [CM-211 Q1/Q3](../../docs/courses/berklee/CM-211.md) demande de suivre séparément basse et voix mobiles, et de confronter les fonctions aux appuis et cadences. [MUTH-528](../../docs/courses/mcgill/MUTH-528.md) relie prolongation et réduction de basse sans assimiler durée et importance.

Le noyau `voice_support.py` étend le contrat aux parties écrites explicites. Une suite contiguë de même hauteur enregistrée constitue un appui stationnaire ; les changements de collection des autres parties sont distingués des changements de registre relatif (basse, intérieur, dessus, extrême partagé). Un accord-barrière ou chevauchement ne fournit pas de voix inventée. Une note retenue et plusieurs réattaques ne sont jamais assimilées. Les autres parties seules peuvent étayer une triade ou une dominante ; l'appartenance de l'appui à leur collection, les états sans lecture et les arrivées candidates du noyau tonal restent séparés. Les frontières encodées traversées sont conservées. Une note stationnaire, même longue, n'est pas automatiquement une pédale fonctionnelle.

Pour l'ostinato, comparer les cellules adjacentes de 2 à 12 attaques, multi-hauteurs, mêmes hauteurs enregistrées et offsets d'attaque, avec durée comparée séparément et période explicite. Les réattaques d'une seule hauteur relèvent de l'appui fixe. Les répétitions ne prouvent pas une fonction formelle ; les changements des autres collections et les arrivées sont localisés. Ces deux relations peuvent évaluer un appui ou un ostinato proposé en composition, sans prescrire son harmonie ni créer une théorie séparée. Route partagée par score-counterpoint et score-entries.

## Exécution musicale

[Run 48225874839](https://github.com/leye0/AnaMu/actions/runs/48225874839), job 148037309714, commit ab73c49ed1be274a38d11af6f532cbd160991c1b. Le parcours natif `analysis/validation/c14_native.py` a lu les quatre fugues de Bach BWV 846–849 déjà utilisées pour C13, à partir des blobs épinglés et vérifiés. Aucun test ou corpus ajouté, aucune CI existante modifiée.

| Fugue | Événements | Appuis tenus | Réattaques contiguës | Cellules répétées | Appuis avec variation d'appartenance harmonique |
| --- | ---: | ---: | ---: | ---: | ---: |
| BWV 846 | 733 | 283 | 9 | 19 | 7 |
| BWV 847 | 747 | 199 | 10 | 6 | 0 |
| BWV 848 | 1414 | 323 | 16 | 20 | 1 |
| BWV 849 | 1326 | 399 | 54 | 44 | 26 |
| Total | 4220 | 1204 | 89 | 89 | 34 |

Les 1293 appuis géométriques comprennent 394 occurrences en basse, 510 intérieures, 403 supérieures et 91 extrêmes partagés (catégories non exclusives, une hauteur tenue peut changer de rang). 69 recouvrent une arrivée candidate ; 87 des 89 cellules répétées accompagnent des collections différentes. Ces nombres ne sont pas des nombres de pédales ou d'ostinatos structurellement certifiés.

### Cas examinés

- BWV 846, 44160–51840, basse spine:1 ligne 399 : do48 tenu pendant 7680 ticks, 28 collections des autres parties, une arrivée vers do majeur au début puis une vers fa majeur à 48240. 7440 ticks de basse unique et 240 d'extrême partagé. La continuité de l'appui n'impose pas une seule harmonie ou fonction.
- BWV 849, 209280–214080, spine:4 lignes 810, 813, 823 : sol dièse68 réattaqué trois fois, entièrement intérieur, 11 collections des autres parties ; la lecture la bémol majeur puis do dièse mineur et la continuité de hauteur sont distinctes.
- BWV 849, 213120–220800, spine:5 ligne 823 : do dièse73 tenu au-dessus des autres voix pendant 7680 ticks, dix collections ; ni la basse ni sa fonction ne sont déduites du dessus.
- BWV 849, 29760–30720, spine:1 ligne 87 : sol dièse44 reste dans la collection sol dièse mineur [3,8,11], puis hors si majeur [3,6,11]. Ce contraste est un témoin de mobilité harmonique au-dessus d'une hauteur fixe, pas à lui seul une preuve de pédale formelle.
- BWV 849, 32160–34080, spine:1 lignes 93,95,96,97 : si47–do dièse49 deux fois, période 960 ticks, mêmes durées, quatre collections différentes des autres voix ; arrivée compatible avec vi de mi au tick 32640. La répétition locale est observée sans extrapoler à toute la fugue.

## Clôture

C14 est clôturable dans le périmètre opérationnel des appuis fixes et cellules répétées de voix explicites, des registres relatifs, et du contexte harmonique et cadentiel concurrent. La portée structurelle globale ou perceptive, les ostinatos variés et non adjacents et les voix implicites restent des extensions. Les analyses de pédales fonctionnelles en termes de hiérarchie formelle sont complémentaires des réseaux H26/C15.
