# H25/H39 — Grilles blues et formules de retour jazz

## Matière et mécanisme commun

Les fiches HR-112 (dominantes secondaires, ii associés, résolution, blues), ISKB-211 (accompagnement et forme blues), HR-211 Q1/Q3 (substitution et accord-gamme), HR-213 Q2 (ii associé et destination), et le lot McGill MUJZ 225/226 (structure harmonique, expression et histoire du blues) fondent la portée. Les notices attestent les familles ; les critères opérationnels sont une formalisation AnaMu bornée, pas un syllabus détaillé. Les MIDI pédagogiques HR-112 et ISKB-211 illustrent des progressions tonales, pas un chorus de blues attesté.

Le module `jazz_idioms.py` reçoit les déclarations décodées par H27, leurs intervalles de validité et la grille de mesures explicite. Il conserve les coordonnées écrites, basses déclarées et identifiants de symboles ; les répétitions identiques peuvent être regroupées sans perdre leurs sources. Les déclarations concurrentes, non interprétées ou non contiguës interrompent un chemin. Les qualités majeure, mineure et de dominante proviennent des degrés effectivement décodés, pas du nom du genre. Le noyau n'exige pas qu'une septième de dominante conduise à une tonique par quinte : I7/IV7 peuvent être des appuis de blues.

- Une fenêtre candidate de douze mesures consécutives et complètes exige les appuis I aux positions 1, 7, 11, IV à 5 et V ou ii à 9. Elle distingue le IV précoce, la prolongation du IV et du I, et la terminaison sur V7. Les alignements chevauchants sont conservés ; une récurrence à exactement douze mesures fournit une preuve de phase supplémentaire. Pas d'élection automatique du chorus ni de reconnaissance universelle du blues.
- Les formes ii–V–I et ii–subV–I sont des arrivées candidates. Un turnaround exige une préparation supplémentaire : I ou iii, vi ou VI7 (ou bIII7), ii, V ou subV, I. Les symboles, qualités et racines restent explicites ; ni substitution historiquement intentionnelle ni fonction définitive ne sont inférées.
- Les classes b3/b5/b7 relatives au centre candidat sont localisées dans les tranches de la mélodie et reliées au symbole réellement actif. Elles peuvent être chordales ou non ; aucune intonation expressive ni blue note perçue n'est établie. Les observations réapparaissant dans des fenêtres concurrentes ne sont pas des attaques indépendantes.
- Intégration additive au détecteur `score_notation_context` sous `declared_jazz_idioms`, avec les concepts existants `harmony.written_symbol_context`, `harmony.formula_variants`, `harmony.jazz_guide_arrivals`. Le noyau de relations peut aussi comparer des plans harmoniques proposés sans générer de musique.

## Exécutions réelles

[Premier run 47261326383](https://github.com/leye0/AnaMu/actions/runs/47261326383), commit `ab21b598613133f47caec742ec930191fd83ea93`, et [second run 47261434615](https://github.com/leye0/AnaMu/actions/runs/47261434615), commit `3dd1e1d97b7fd216187fc6c1977cf68c2ab50f05`, réussis ; journaux musicaux lus. Le script existant H27 récupère les mêmes partitions publiques épinglées et vérifie les empreintes Git. Aucune acquisition supplémentaire, aucune source ajoutée au dépôt. Voir [provenance et modalités](harmony-symbols-repertoire-execution.md). Sept sources acceptées (2 200 attaques), dix abstentions inchangées ; cinq sources avec symboles. Les trois témoins positifs passent aussi le détecteur intégré. Joplin (sans symboles) passe le noyau ciblé, non le détecteur global.

| Source | Fenêtres blues | Arrivées ii–V–I | Turnarounds |
|---|---:|---:|---:|
| West End Blues (King Oliver) | 5 | 0 | 0 |
| Honeysuckle Rose (Fats Waller) | 0 | 4 | 2 |
| Jeanie with the Light Brown Hair (Stephen Foster) | 0 | 1 | 0 |
| Alexander's Ragtime Band | 0 | 0 | 0 |
| Limehouse Blues | 0 | 0 | 0 |
| BWV 66.6 et Maple Leaf Rag (sans symboles) | 0 | 0 | 0 |

### West End Blues

Centre candidat mi bémol. Indices de mesure natifs 2–13 (ticks 40320–524160) puis 14–25 (524160–1008000) : les deux fenêtres sont adjacentes à douze mesures, commencent leurs mesures 5/7/9/11 sur les appuis attendus, prolongent IV et I respectivement aux mesures 6 et 8 et finissent sur V7. La seconde présente IV7 dès la mesure 2. Première grille : Eb, Eb, Eb, Eb7, Ab7, Ab7, Eb, Eb, Bb7, Bb7, Eb, Eb/Bb7. Les qualités dominantes dans la première fenêtre se répartissent en 1 I7, 2 IV7, 3 V7 par position de mesure (pas six événements indépendants). La seconde a 1 I7, 3 IV7 et 3 V7. Les alternatives débutant aux indices 3, 24 et 25 restent visibles : 3 et 25 perdent les prolongations attendues aux mesures 6/8 ; 24 conserve les appuis mais chevauche le début 14 et n'a pas de pair à douze mesures. Deux fenêtres adjacentes étayées ne suffisent pas à certifier toutes les frontières de chorus. La première fenêtre relève quatre occurrences note/symbole de b3 et trois de b7 ; la seconde cinq de b3 ; aucune b5 dans ces fenêtres. Ce sont des classes écrites, non des jugements sur l'intonation blues.

### Honeysuckle Rose et contre-cas

En fa, ticks 161280–282240 et 887040–1008000 : F–Dm–Gm–C7–F, deux formules I–vi–ii–V–I. Quatre arrivées ii–V–I, dont deux incluses dans les turnarounds : les preuves ne sont pas indépendantes. Le parcours écrit linéaire sans développement des reprises est celui de H27. Foster, ticks 184–200 : Dm–G7–C en do, une arrivée sans le contexte de départ et de vi exigé pour un turnaround. Limehouse Blues ne satisfait pas le squelette malgré son titre ; l'absence de candidat n'est pas un verdict de genre. Les sources sans symboles ne prouvent pas l'absence de ces structures.

## Limites et suite

H25 et H39 atteignent le palier 60 % après intégration et exécution ciblée. Les variantes de blues mineur, de jazz blues avec ii à la mesure 9, les VI7/bIII7 et subV dans les turnarounds sont des branches opérationnelles non encore attestées ici. Il reste à trouver des grilles contrastées, à relier la forme aux frontières et à la mélodie, à confronter les symboles aux voicings réellement joués et à relier cette route écrite à la route MIDI existante. Les formes non douze mesures, l'harmonie de blues hors grille, l'histoire et la perception ne sont pas couvertes. Aucune suite de tests, aucun changement de CI et aucune composition produite.


## Extension — Variantes de grilles et chaînes de dominantes (4 décembre 2026)

Les mêmes connaissances de HR-112, HR-211 Q1/Q3, HR-213 Q2 et MUJZ 225/226 sont approfondies : le noyau sépare désormais les préparations mineures, demi-diminuées et diminuées d'après leurs degrés effectivement déclarés. La neuvième mesure d'une grille candidate peut être V, ii, subV ou bVI–V dans une famille mineure ; plusieurs routes compatibles sont conservées. L'opérateur compare deux fenêtres de douze mesures contiguës par positions homologues, racines relatives, qualités, degrés et proportions temporelles. Le maintien des racines n'implique donc pas une identité de rythme harmonique. Les chaînes de deux dominantes successives distinguent les mouvements de quarte ascendante et de demi-ton descendant compatibles avec la substitution tritonique. Le mouvement de racine ne certifie ni la substitution intentionnelle ni la résolution des voix ; les classes de notes-guides de chaque relation locale restent accessibles.

[Run 47350373326](https://github.com/leye0/AnaMu/actions/runs/47350373326), commit `1b5ba0be6ebff7afcf64cdfa736127f30681331f`, réussi, journaux examinés. Neuf partitions supplémentaires du même corpus OpenEWLD, révision `ec03cbd809ca5296ee708591b970d0423dcbe31c`, avec empreintes Git blob explicites dans le script existant. Sept nouvelles sources sont acceptées et deux refusées (Dinah : déclaration MIDI invalide ; Nobody Knows You When You're Down and Out : XML invalide). Aucune modification ni réparation silencieuse du corpus ; aucune source ajoutée au dépôt. Total : 26 sources examinées, 14 exécutées, 12 abstentions, 2 924 attaques. Le détecteur intégré est exécuté sur toutes les sources acceptées de moins de 501 tranches ; Joplin reste un parcours ciblé. Le workflow commun a aussi réussi ([47350373177](https://github.com/leye0/AnaMu/actions/runs/47350373177)), mais ses résultats ne sont pas utilisés comme preuves de ces mécanismes.

| Source ajoutée acceptée | Attaques | Destinations de dominante | Chaînes | ii–V–I |
|---|---:|---:|---:|---:|
| Tin Roof Blues | 138 | 9 | 2 | 0 |
| See See Rider | 85 | 7 | 1 | 0 |
| Trouble in Mind | 53 | 7 | 2 | 1 |
| Oh, Lady Be Good! | 67 | 6 | 0 | 0 |
| Squeeze Me | 136 | 28 | 13 | 1 |
| Fascinating Rhythm | 147 | 8 | 2 | 2 |
| Black and Blue | 98 | 8 | 2 | 0 |

Totaux sur les quatorze sources : 101 relations de destination, 22 chaînes candidates, 9 ii–V–I, 2 turnarounds, 5 fenêtres de blues, 1 comparaison de grilles. Ces observations se recouvrent ; elles ne sont pas des événements indépendants.

### Deux réalisations contiguës de West End Blues

Indices natifs de mesures 2–13 et 14–25, même centre mi bémol, dix profils de mesures inchangés sur douze. Mesure 2 : Eb majeur sur toute la mesure devient Ab7 sur toute la mesure (quick IV). Mesure 12 : Eb puis Bb7 dans les deux cas, mais la frontière passe de 1/2 à 5/8 de la mesure ; la dominante occupe donc 3/8 au lieu de 1/2. Le noyau distingue la transformation de racine et qualité de la transformation du rythme harmonique. Les cinq fenêtres et leurs alternatives de phase restent présentes. Aucun autre blues à douze mesures répondant au contrat strict ne ressort des nouvelles sources ; le titre Tin Roof Blues ne suffit pas.

### Chaînes chromatiques dans le jazz

- Fascinating Rhythm, ticks 1028160–1088640 : Bb7–A7–Dm, mouvement chromatique descendant puis quarte ascendante, compatible avec subV de A suivi de V de ré mineur. La chaîne G7–C7–F (1189440–1290240) sert de contraste ordinaire.
- Black and Blue, ticks 544320–645120 : Ab7–G7–C ; ticks 917280–1008000 : F7–E7–Am. Les deux mouvements initiaux sont compatibles avec une substitution tritonique vers la dominante suivante ; la destination finale est majeure puis mineure. Pas de preuve de résolution des guides individuels.
- Squeeze Me : treize chaînes candidates ; notamment G7–C7–F, ticks 40320–120960 et 120960–181440. See See Rider et Trouble in Mind : D7–G7–C, avec deux occurrences dans le second morceau. Tin Roof Blues : C7–F7–Bb7 aux ticks 806400–927360 et 1290240–1411200. La destination peut elle-même rester de qualité dominante : ne pas imposer une fermeture sur tonique majeure.

### Limites

Les branches blues mineur, ii demi-diminué et neuvième mesure par bVI ou subV, ainsi que les turnarounds VI7/bIII7/subV, n'ont pas de nouveau témoin positif explicitement vérifié dans les résumés. Les exemples de chaînes chromatiques ne certifient pas une réharmonisation de turnaround. Les identités de composition et de chorus ne sont pas déduites des comparaisons ; l'intonation des blue notes et les voicings sonores restent inconnus. H25 et H39 demeurent à 60 % malgré la progression opérationnelle. La prochaine étape est de confronter les variantes mineures et les réharmonisations à des grilles annotées plus diversifiées, puis de relier les déclarations aux réalisations MIDI et à la forme. Aucun changement de CI, nouveau morceau ou suite de tests.


## Extension du 4 décembre — Jazz Harmony Treebank et fins conditionnelles de chorus

Le [Jazz Harmony Treebank](https://github.com/DCMLab/JazzHarmonyTreebank), Harasim et al. (2020), [DOI 10.5281/zenodo.4245406](https://doi.org/10.5281/zenodo.4245406), révision `26ec6170939054f08ba1b63db44712636d0d1db3`, blob `be331f050cdbaf87c18fa900ad0d7ec2cfa84327`, est consulté uniquement comme corpus de recherche CC BY-NC-SA 4.0. Aucun corpus ni code tiers n'est incorporé. Les résumés contiennent des observations limitées, non les grilles complètes. Le nouveau module `jazz_grid_io.py` normalise la grammaire simplifiée documentée vers le décodeur de symboles existant ; il conserve les index de déclaration et la mesure/temps d'origine, sans fabriquer de notes ni de partition. La route JHT est exécutée par le script de validation, pas encore par une commande CLI publique dédiée. Le noyau idiomatique reste commun à la route MusicXML déjà intégrée et à cette route de grilles annotées.

[Premier run 47351173509](https://github.com/leye0/AnaMu/actions/runs/47351173509), commit `43b116126dbbe56ffc471b4cc44b524da0e34967`, puis [run 47351430654](https://github.com/leye0/AnaMu/actions/runs/47351430654), commit `7fe752833441e7ba6de990c1f916a33d56e4bcc5` : réussis, résumés lus dans les journaux. Le premier établit le retour conditionnel au premier accord en cas de répétition ; le second ajoute les fins courtes après une tonique observée (V/subV, ii–V/subV, vi/VI7 ou bIII7–ii–V/subV). Aucun événement de résolution fictif n'est ajouté au résultat : la cible est référencée au premier symbole réellement annoté, et la répétition reste hypothétique. Les annotations humaines de turnaround ne participent pas à la détection ; elles servent de comparaison après calcul.

| Indicateur | Résultat du second run |
|---|---:|
| Grilles examinées / acceptées | 1 170 / 1 071 |
| Déclarations d'accord dans les grilles acceptées | 50 324 |
| Destinations de dominante | 12 293 |
| Chaînes de dominantes | 2 148 |
| ii–V–I internes | 5 495 |
| Turnarounds internes | 1 050 |
| ii–V conditionnels au retour | 309 |
| Turnarounds longs conditionnels au retour | 70 |
| Fins courtes conditionnelles au retour | 286 |
| Fenêtres de blues / comparaisons de grilles | 52 / 5 |

Ces familles se recouvrent, et les déclarations ne constituent pas des attaques sonores. 99 grilles sont refusées : 92 pour mesures/temps invalides au sens du contrat entier, 6 pour numérotation discontinue et 1 pour ordre/downbeat initial incompatible. Dans les grilles acceptées, 1 145 symboles de forme non documentée `^` seule interrompent les chemins (pas de conversion silencieuse en maj7). Les mesures dont le dénominateur n'est pas 4 ne font pas partie du contrat de cet adaptateur. Aucune preuve d'intonation, de conduite réelle, d'improvisation ni de voicing sonore n'est tirée de JHT.

### Témoins contrastés
- Bessie's Blues : fenêtre 1–12 en mi bémol, route V ; Blues In The Closet : fenêtre 1–12 en la bémol, route ii. 18 lectures majeures/dominantes par V et 26 par ii.
- Equinox : fenêtre 1–12 en do dièse mineur, route bVI–V ; Why Don't You Do Right? : ré mineur, deux routes V et bVI–V simultanément compatibles. Huit lectures mineures bVI–V et une V, avec un chevauchement de routes.
- The Kicker : C demi-diminué–F7–Bbm, positions 32–44 ; Red Clay : D demi-diminué–G7 à la fin, résolution vers Cm conditionnelle au retour. Le noyau distingue 1 168 ii demi-diminués avec V ordinaire et 23 avec subV dans les arrivées internes.
- Lennie's Pennies : Cm–A7–D demi-diminué–G7–Cm, positions 104–128 ; One Note Samba : Dm–Db7–Cm–B7–Bb, positions 48–64, lecture à double substitution candidate. Seize turnarounds internes combinent préparation mineure et deux routes substituées. La graphie et la fonction sont distinctes de la réalisation sonore.
- Interplay : Fm–G demi-diminué–C7, retour conditionnel vers Fm ; Booker's Waltz : Ab–A7, retour conditionnel vers Ab, annotation terminale positive ; Someday My Prince Will Come : Bb–G7–Cm–F7, retour conditionnel vers Bb. Les fins courtes se répartissent en 60 à un accord (dont 5 subV), 162 à deux accords et 64 à trois.

### Comparaison indépendante des annotations terminales
Parmi les grilles acceptées, 105 ont une annotation positive de nombre de symboles après la tonique terminale et 103 une annotation nulle. Les modèles longs seuls retrouvent la position annotée dans 3 des 105 grilles positives ; les fins courtes émettent un candidat dans 43 de ces grilles, dont 42 contiennent effectivement l'index annoté dans la tonique de départ regroupée. Aucun candidat de ces deux familles parmi les 103 annotations nulles. Il s'agit d'une comparaison ciblée de frontière, non d'une mesure générale de précision ; les cas négatifs de l'annotation (retour au début) et les absences d'annotation ne sont pas inclus dans ces dénominateurs. Les deux familles peuvent se recouvrir ; ne pas additionner 3 et 42. Le rappel de frontière demeure incomplet et appelle une extension des modèles et de l'adaptateur.

H25 passe à 80 % pour le périmètre des squelettes blues à douze mesures écrits et annotés ; H39 passe à 80 % pour les formules internes et les variantes contrastées, avec clôture des fins de chorus explicitement non acquise. Les pourcentages sont des paliers de maturité, non une couverture statistique de la musique. Restent les autres formes de blues, les réharmonisations appariées de versions indépendantes, les familles de fins hors contrat, et les liens aux réalisations et aux annotations hiérarchiques. Les arbres JHT n'ont pas été exploités dans cette itération. Aucun changement de CI ni suite de tests. Les évolutions concurrentes de contrepoint sont conservées.

## Extension — Fenêtre blues à huit mesures sous contrat distinct (20 décembre 2026)

### Inventaire préalable, avant tout contrat

HR-112 nomme le blues dans un syllabus en douze leçons (dominantes secondaires, ii associés, emprunts modaux et blues) sans jamais nommer une longueur de forme ; son MIDI produit illustre un ii–V–I, pas une grille. ISKB-211 annonce « formes de chanson et blues » au niveau de la notice du cours, et son exemple décrit une boucle I–IV–V–I puis des septièmes, pas une grille attestée. Les notices McGill MUJZ 225/226 (lot du 11 novembre 2026) attestent « fonction et expression du blues » puis « formes et structures harmoniques du blues », sans mesure ni squelette. Aucune de ces sources ne fonde donc, à elle seule, un contrat à huit ou seize mesures : les prolonger dans le noyau serait les inventer. La forme documentée extérieurement comme *eight-bar blues* — décrite comme la deuxième forme de blues la plus répandue, avec entrée sur IV habituellement à la mesure 3 (contre 5 dans le douze mesures) et exemples nommés (« Trouble in Mind », « Nobody Knows You When You're Down and Out », « Worried Life Blues ») — est citée ici comme source écrite de mécanisme, au même titre que les sources de mesure déjà admises ailleurs dans le dépôt, sans attribution de syllabus. Le seize mesures y est mentionné comme la même progression lue en demi-notes ou en 2/2 : c'est une relecture métrique, pas une fenêtre à seize mesures complètes distincte, et elle reste hors contrat ci-dessous. Les formes à neuf mesures citées dans la même page (« Sitting on Top of the World », prolongation d'un V) ne sont pas retenues : un seul exemple nommé, sans pattern de placements stabilisé, ne suffit pas à déclarer des appuis positionnels.

Dans les partitions épinglées de H27, « Trouble in Mind » (Richard M. Jones) est exécuté : sur la portée annotée, la mesure 1 ne porte aucun symbole, et les accords déclarés en do majeur dessinent localement G–D7–G–C–G… sans les appuis positionnels du contrat ci-dessous ; le candidat reste absent, ce qui est le résultat attendu puisque le titre ne produit jamais un blues. « Nobody Knows You When You're Down and Out » est refusé par l'analyseur XML natif (ligne 1, colonne 107) et reste une abstention déclarée, inchangée. Aucun témoin réel à huit mesures au sens du contrat n'est donc revendiqué dans le corpus épinglé ; la preuve mécanique est portée par des réalisations pédagogiques originales déclarées (ci-dessous), et JHT fournit le comptage de compatibilité sur grilles annotées, pas des témoins de forme attestés.

### Contrat déclaré : `eight_bar_blues_window`

Le nouvel opérateur `eight_bar_blues_window` dans `jazz_idioms.py` est un contrat séparé, `eight_bar_blues_backbone_candidate`, qui ne modifie ni les seuils ni la sortie de `blues_window`. Il exige, sur huit mesures consécutives complètes de même signature vues dans la fenêtre de symboles : famille tonique majeure/dominante ou mineure à la mesure 1 ; entrée IV (qualités mineure, majeure ou dominante) à la mesure 3 ou 5 ; retour I de la même famille à la mesure 5 ou 6 ; route de dominante à la mesure 7 parmi V, ii (mineur ou demi-diminué), subV, et — famille mineure seulement — bVI de qualité majeure/dominante avec vraie dominante en fin de mesure 8 ; dernier accord de la mesure 8 de qualité dominante sur degré 7 ou 1. Les routes compatibles sont toutes conservées (`dominant_bar_routes`), sans élection. Les placements observés mais non requis sont enregistrés (`V_in_bar_two`, entrées IV et retours I effectifs). L'opérateur conserve les chevauchements et expose, comme le douze mesures, les démarrages adjacents à exactement huit mesures (`adjacent_eight_measure_candidates`) : aucune frontière de chorus n'est élue. Les classes b3/b5/b7 de la mélodie sont observées dans le même cadre, toujours séparées de l'expression de blue note, non établie. Les familles majeure/mineure et les routes de neuvième mesure du douze mesures restent des alternatives explicites inchangées.

### Exécution H27 relue (20 décembre 2026)

Parcours `h27_external_written.py` exécuté localement avec `PYTHONPATH=analysis` sur les 26 partitions épinglées (empreintes Git vérifiées par le script) puis la route JHT intégrée au même script : 1 170 grilles lues, 1 071 acceptées, 50 324 déclarations. Comparaison ligne à ligne avec l'exécution de référence capturée avant modification : les exemples douze mesures et tous les comptages autres que le nouveau type sont identiques sur les 26 sources (différence vide) ; les 52 fenêtres JHT douze mesures et les 5 comparaisons de grilles sont inchangées. Le contrat douze mesures produit donc les mêmes candidats sur les témoins existants.

Le nouveau contrat trouve 147 candidats compatibles sur les grilles JHT acceptées (routes à la mesure 7 : majeure/dominante — V 33, ii 79, subV 1 ; mineure — V 11, ii 14, subV 2, bVI–V 23 ; les routes se recouvrent, ce ne sont pas des événements indépendants). Témoins de comptage : Blues Five Spot (V), Blues In The Closet (ii), Equinox (bVI–V), Why Don't You Do Right? (V), St. Thomas (ii). Ces grilles sont des choruses de douze ou trente-deux mesures : un candidat à huit mesures y est un sous-segment compatible, pas la preuve que la pièce est en forme à huit mesures. Sur les partitions épinglées, West End Blues produit 3 candidats chevauchants et Tin Roof Blues 1, tous internes à des fenêtres douze mesures déjà candidates ou à des progressions sans squelette douze mesures ; ils sont conservés comme alternatives concurrentes, jamais promus en forme de la pièce. Limehouse Blues, dont le titre seul ne suffit pas, reste sans candidat huit ou douze mesures. Les sources sans symboles ou refusées restent des abstentions explicites.

### Réalisations pédagogiques originales déclarées et contre-cas

Le script construit, par le décodeur de symboles déclarés et le noyau commun, trois grilles originales (aucune œuvre reproduite) : forme « Worried Life Blues » C–C–F–F–F–C–G7–G7 (entrée IV mesures 3/5, retour I mesure 6, route V) ; variante ii à la mesure 7 (Dm7–G7) ; variante mineure bVI–V (Cm…Ab7–G7, famille mineure). Chacune produit exactement un candidat huit mesures et aucun candidat douze mesures. Trois contre-cas produisent zéro candidat huit mesures : absence de route à la mesure 7 (Am, fin G7), absence de toute entrée IV, fin tonique à la mesure 8 sans dominante finale. Le script échoue si un positif manque ou si un contre-cas en produit un : l'abstention sans appuis suffisants est donc vérifiée, jamais un blues déduit d'un titre.

### Hors contrat, nommément

Restent hors contrat et ne produisent aucun candidat : formes à seize mesures complètes, à neuf mesures par prolongation de V, à quatre mesures, tournures blues hors grille, et toute lecture qui déduirait une forme du seul titre d'une œuvre. Le seize mesures comme relecture métrique (demi-notes / 2/2) n'est pas une fenêtre distincte dans ce contrat. Aucune suite de tests créée ni exécutée ; aucun workflow modifié ; les registres globaux d'avancement ne sont pas touchés par cette tâche.

## Témoins explicites des routes subV, bVI–V, VI7 et bIII7 (20 décembre 2026)

Le noyau `jazz_idioms.py` émet désormais, pour chaque route rapportée, un témoin explicite : indices de déclaration (`direction_indices`), degrés effectivement décodés (`degree_coordinates`), racine relative, qualité et base de lecture. Les routes concurrentes compatibles sont conservées simultanément (`ninth_bar_routes` + `ninth_bar_route_witnesses`, statut `competing_routes_preserved`) ; l'ancienne élection singulière `ninth_bar_route = ninth_routes[0]` est supprimée. Une chaîne chromatique de racines reste une compatibilité de mouvement (`compatible_only_not_attested`), jamais une substitution tritonique attestée : seuls les degrés décodés et la position dans la formule (fenêtre de douze mesures ou turnaround écrit) fondent l'attestation `attested_declared`. Sans témoin explicite, le statut reste `not_attested` — sur le parcours h27 MusicXML, `bVI_to_V`, `VI7` et `bIII7` restent non attestés (13 sources exécutées sur 16), `subV` n'étant attesté que sur Squeeze Me (6 témoins de destination), Fascinating Rhythm (1) et Black and Blue (5), en destinations de dominante déclarées, pas en chaîne promue.

Parcours h27 relancé sur les sources épinglées le 20 décembre 2026 (même script, mêmes empreintes) : 16 exécutées / 10 abstentions, compteurs inchangés par rapport à la baseline du même jour. Relecture route par route : fenêtre West End Blues (mesures 2–13) — route `V` seule, témoin indice 6, degrés [[0,0],[2,4],[4,7],[6,10]], relatif 7, dominante ; `subV`/`bVI_to_V` `not_attested`. Honeysuckle Rose — turnaround `vi` (pas VI7), témoins indices 8–12 et 28–32. Fascinating Rhythm (Bb7–A7–Dm) et Black and Blue (Ab7–G7–C) — chaînes `compatible_only_not_attested`, indices explicites, aucune promotion en substitution intentionnelle. Sur les grilles annotées JHT du même parcours (1 071 acceptées sur 1 170), l'inventaire explicite compte 2 096 témoins `subV` attestés (arrivées ii–subV–I et destinations), 8 `bVI_to_V` (Equinox, indice 8 degrés dominants relatif 8 puis indice 9 relatif 7 ; Why Don't You Do Right? conserve simultanément `V` et `bVI_to_V`), 668 `VI7` et 63 `bIII7` en position de turnaround (formule I/iii–VI7|bIII7–ii–V|subV–I). Ce sont des déclarations écrites/annotées, pas des voicings sonores ni des intentions de réharmonisation certifiées.

### Correction — témoins explicites du contrat à huit mesures (20 décembre 2026)

L'état intégré avait laissé `eight_bar_blues_window` sans témoins : routes `dominant_bar_routes`/`ending_dominant_route` exposées sans `direction_indices`/`degree_coordinates`, ignorées par `route_witness_inventory`, avec élection singulière `dominant_bar_route=routes[0]`. Correction dans le même noyau : chaque route de mesure 7 (V, ii, subV, bVI–V) émet son témoin (`dominant_bar_route_witnesses`, statut `competing_routes_preserved`/`single_route_attested`, attestation par route) et la fin de mesure 8 son témoin (`ending_dominant_route_witness`, `ending_attestation`) ; l'élection singulière est supprimée, `summarize_jazz_idioms` et `route_witness_inventory` incluent ces témoins, et les témoins JHT huit mesures les portent. Cas rejoués : grille mineure Cm…Ab7–G7 rapportée `bVI_to_V` avec témoins indices 6→7 (degrés dominants, relatifs 8→7) et inventaire `bVI_to_V attested_declared` ; grille Db7 en mesure 7 rapportée `subV` avec témoin indice 6 relatif 1 ; mesure 7 portant G7 puis Db7 conserve `['V','subV']` simultanément. Parcours h27 relancé : 16 exécutées / 10 abstentions, pédagogiques originaux 3 positifs / 3 contre-cas à zéro, JHT 1 071 grilles (147 candidats huit mesures) ; inventaire explicite global 2 110 `subV`, 31 `bVI_to_V`, 668 `VI7`, 63 `bIII7`.

## Extension — Fenêtres blues et frontières formelles déclarées (20 décembre 2026)

`jazz_idioms.declared_formal_boundaries` rassemble uniquement des frontières formelles explicites : ticks fournis par l'appelant, `section_markers` du score, marques de rehearsal et commandes de navigation sonore (`rehearsals`, `dacapo`/`dalsegno`/`segno`/`fine`/`tocoda`/`coda` dans les directions et déclarations de son), et barres explicites lourdes ou de reprise lorsque le contrat de grille les porte. Les bornes du conteneur (0 et fin de partition) ne sont jamais promues frontières, et un mot libre sans commande sonore n'est pas promu non plus — même refus des symboles visuels seuls que `score_navigation`. `formal_boundary_alignment` compare ensuite les ticks exacts de début et de fin de chaque fenêtre candidate à ces frontières ; les frontières strictement intérieures restent listées et une fenêtre qui en franchit une n'est ni rejetée ni interprétée silencieusement.

Chaque candidat de douze mesures conserve ses alternatives de phase (`adjacent_twelve_measure_candidates`, `overlapping_candidate_starts`, toutes rapportées) et reçoit un soutien de phase distingué : `declared_boundary_and_adjacent_recurrence`, `declared_boundary_aligned`, `adjacent_recurrence_with_declared_end`, `adjacent_recurrence_only`, `overlapping_sliding_only` ou `isolated_sliding_window`, avec un statut de preuve séparé (`declared_boundary_support`, `limited_declared_end_only`, `limited_window_not_on_declared_boundary`, `limited_no_declared_formal_boundary_in_input`). L'absence de frontière déclarée produit donc une preuve limitée explicite, jamais une frontière fabriquée ; ni l'alignement ni la récurrence adjacente n'élisent de chorus (`chorus_boundary_certified=False`, `form_and_genre='not_established'` inchangé). `harmonic_overview` liste ces fenêtres sous `blues_windows` à titre navigationnel, sans votes d'arrivée ; un ancien candidat sans ces champs y est rapporté `not_reported_in_source_candidate`, jamais aligné.

### Réexécution locale — West End Blues (sources écrites existantes)

Parcours local du chargeur épinglé h27 existant (blob OpenEWLD `2645c9a…`, lecture native du MusicXML, aucun corpus ajouté au dépôt) : 39 mesures, 5 fenêtres, 1 comparaison de grilles, 8 destinations de dominante — inchangés. La partition ne contient aucune frontière déclarée au sens ci-dessus (aucun rehearsal, aucune commande sonore ; le mot `D.S. al Coda` à 1 411 200, sans commande sonore, n'est pas compté) : `declared_formal_boundaries` vaut `[]`, les cinq fenêtres portent `limited_no_declared_formal_boundary_in_input` et `declared_formal_boundaries_considered=0`. Le balayage des autres sources EWLD acceptées du même parcours ne trouve aucun rehearsal et aucune autre fenêtre blues : le cas aligné réel n'est pas attesté dans ce corpus, ce qui est consigné plutôt que fabriqué.

| Début (mesure native) | Soutien de phase | Preuve formelle | Adjacent ±12 | Chevauchements |
|---:|---|---|---|---|
| 2 | `adjacent_recurrence_only` | limitée (aucune frontière déclarée) | 14 | 3 |
| 3 | `overlapping_sliding_only` | limitée (aucune frontière déclarée) | — | 2, 14 |
| 14 | `adjacent_recurrence_only` | limitée (aucune frontière déclarée) | 2 | 3, 24, 25 |
| 24 | `overlapping_sliding_only` | limitée (aucune frontière déclarée) | — | 14, 25 |
| 25 | `overlapping_sliding_only` | limitée (aucune frontière déclarée) | — | 14, 24 |

Les deux fenêtres adjacentes 2–13 et 14–25 restent distinguées des alternatives glissantes 3, 24, 25 par la récurrence à douze mesures, sans qu'aucune frontière de chorus soit certifiée. Un balayage des sources acceptées confirme qu'aucune autre source EWLD exécutée ne fournit de marque de section : la lecture ci-dessus est la lecture réelle de cette pièce sous le nouveau contrat.

### Vérification du mécanisme d'alignement (pas une preuve sur la pièce)

Sur les mêmes symboles de West End Blues, deux contrôles de mécanisme bornés vérifient la branche alignée : (A) frontières explicites fournies par l'appelant aux ticks 40 320 (début mesure 2) et 524 160 (début mesure 14) — la fenêtre 2 devient `declared_boundary_and_adjacent_recurrence`/`declared_both_ends`, la fenêtre 14 `declared_boundary_and_adjacent_recurrence`/`declared_start`, les trois alternatives restent `limited_window_not_on_declared_boundary` ; (B) un `section_marker` injecté à 40 320 dans une copie superficielle du score — la fenêtre 2 devient `declared_boundary_and_adjacent_recurrence`, les autres inchangées en soutien. Ces injections exercent le classifieur ; elles ne sont ni des frontières de la pièce ni des preuves musicales. Les grilles JHT ne portent aucune frontière : leurs fenêtres restent limitées de la même façon explicite. Les observations formelles MIDI (`formal_observations`, spans d'attaques) ne sont pas consommées par cette route en ticks de partition ; y relier une route MIDI reste à faire.
