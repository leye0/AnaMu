# M13 — Clôture des relations imitatives et réponses adaptées

## Savoir et contrat

[MUTH-304](../../docs/courses/mcgill/MUTH-304.md) (Q1, réponse réelle/tonale ; cas BWV 846 et transfert BWV 847), [CP-311](../../docs/courses/berklee/CP-311.md) (Q1, sujet et réponse) et [CP-215](../../docs/courses/berklee/CP-215.md) (imitation et fragments) distinguent l'invariant du modèle, la modification de l'intervalle, le délai entre voix et la fonction tonale. Les fiches documentent ces apprentissages, pas des syllabi complets. Les parcours précédents de patrons explicites, allongement initial, broderie, note de passage, octave terminale et variantes thématiques restent inchangés.

`imitative_answers.reference_answers` compare un seul modèle choisi à toutes les fenêtres ultérieures de même nombre de positions, y compris dans la même ligne ; pas de second patron obligatoire. `autonomous_imitations` indexe les rapports exacts des écarts d'attaque des amorces et recherche toutes les paires de départs différés dans des lignes distinctes, sans modèle donné. Les fenêtres de départ sont monophoniques (barrière de groupe), la réponse peut sélectionner un membre de chaque groupe simultané. Toutes les alternatives sous le même déplacement sont conservées, y compris les autres membres et leurs identifiants ; pas de séparation de voix implicite ni de règle dessus/dessous. Un rapport autonome donne des préfixes maximaux sous chaque hypothèse et la limite de la fenêtre, pas une délimitation de sujet. Comparaison intégrale dans la route de référence.

Trois hypothèses indépendantes : transposition chromatique constante ; translation écrite constante (graphie requise) ; un échange de quarte/quinte parfaite parmi les quatre premières attaques (par défaut), reste en translation écrite constante avec au moins la moitié des attaques du corps à l'intervalle chromatique correspondant. Les dates doivent être sous une seule proportion positive rationnelle ; les durées de touche sont comparées séparément. La classe chromatique de l'attaque modifiée doit être l'autre intervalle parfait, pas une simple similarité de contour. Un énoncé de hauteur constante est exclu du noyau. La troisième hypothèse est un candidat d'adaptation, **pas** une preuve de réponse tonale. Le mécanisme peut évaluer une réalisation proposée en composition avec les mêmes paramètres.

La route autonome de partition examine 6–64 attaques par défaut ; MIDI 4–64, axe chromatique uniquement, lignes GM1 monophoniques explicites. Budgets déclarés (60000 amorces, 250000 paires, 20000 comparaisons émises, 20000 expansions de membres par paire dans la route autonome) : le dépassement bloque explicitement, sans préfixe tronqué présenté comme résultat complet. La route de référence est séparée (100000 paires, 10000 comparaisons). `attach_arrival_context` associe les sonorités de départ et les arrivées harmoniques candidates du fournisseur cadentiel existant (arrivées dans la plage et dernière date précédente avec sa distance). Une sonorité, une adaptation et une arrivée ne suffisent pas à déduire une tonalité, une strette ou un rôle formel. Pas d'inférence rétroactive de la graphie sur MIDI. Les répétitions synchrones, inversions, changements internes arbitraires et choix de sujet relèvent des autres opérations.

## Exécution musicale effective

Nouveau module exécuté en Python : blob `520e0b583bb9c55906d6126c8770dcfa83c0f3f8`. Sources complètes externes récupérées avec le connecteur : [BWV 846](https://github.com/humdrum-tools/bach-wtc-fugues/blob/master/kern/wtc1f01.krn) blob `3070752d4acc73f654f21e44ce11b4c9831e07b9`, [BWV 847](https://github.com/humdrum-tools/bach-wtc-fugues/blob/master/kern/wtc1f02.krn) `4d273662cf70443b94392e69cc95c5d731e1e507`, [Josquin, Missa Ad fugam, Kyrie, JRP](https://github.com/josquin-research-project/jrp-scores/blob/main/Jos/Jos1201a-Missa_Ad_fugam-Kyrie.krn) `3ae8b892b32fbc6029432f7ce3944d4c7166709e`. Josquin porte une indication écrite de canon à la quinte inférieure ; elle n'est pas une entrée du détecteur. Adaptateur de lecture des spines fixes, liaisons réunies, version sic pour BWV 846, accords conservés, réciproques longues 0 de Josquin et positions de lignes source. Les coordonnées complètes de BWV 846 sont reprises du relevé M10 ; pour BWV 847 et Josquin les 7 flux d'événements encodés ont été transférés avec empreinte FNV-1a et contrôlés localement (comptes, liaisons et horloges). Les blobs bruts des trois partitions n'ont pas été recalculés localement, seuls les événements ont été transférés. MIDI pédagogique MUTH-304/exemple.mid : blob recalculé `afc57cb885991f2c02576dd97b927c193acc1d14`, mido et appariement des touches, deux lignes monophoniques. Aucun fichier de corpus tiers republié.

Tranches verticales reconstruites localement sur tous les événements de chaque entrée. Noyau cadentiel natif exécuté (blob identique `7b8d4c01db93429fbed205b5ee855c97d55bae18`) avec les deux primitives `collection` et `dominant_roots` reprises du module tonal ; l'intégralité de ce dernier fichier n'a pas été vérifiée par empreinte. Les wrappers complets, la CLI et la compilation globale n'ont pas été exécutés (clone réseau indisponible). Aucun morceau créé, aucune suite de tests ni CI modifiée.

| Entrée | Attaques / positions | Paires candidates sans modèle | Chromatique | Écrit | Échange de tête | Arrivées |
|---|---:|---:|---:|---:|---:|---:|
| BWV 846 | 732 / 732 | 1869 | 1077 | 1866 | 3 | 9 |
| BWV 847 | 754 / 747 | 1147 | 459 | 1116 | 31 | 2 |
| Josquin Kyrie | 542 / 542 | 111 | 88 | 111 | 0 | 0 |
| MUTH-304 MIDI | 18 / 18 | 4 | 4 | 0 | 0 | 0 |

2046 attaques distinctes. Les comptes par axe se recouvrent ; des départs imbriqués sont conservés, et **3131 paires candidates ne signifient pas 3131 sujets**. Vérification indépendante de toutes les 4751 comparaisons émises sur les trois partitions (décalages, produits croisés des dates, positions d'adaptation et gates) : aucun écart. Ce contrôle vérifie les preuves émises, pas le rappel exhaustif de la segmentation musicale. Rapports JSON strict ; budget de paires forcé à un sur BWV 846 : blocage explicite. MIDI : quatre départs imbriqués, relation la plus longue sept attaques à +7 demi-tons, délai 1920 ticks. Pas d'axe écrit disponible.

## BWV 847 : une réponse déduite sans patron fourni

Le sujet initial est les 20 premières positions de l'alto, tick 240. La recherche de toutes les fenêtres postérieures avec ce seul modèle trouve sept départs, exactement les sept reprises du relevé MUTH-304 (donc huit entrées sujet compris). Dix comparaisons complètes, vérifiées séparément par les mêmes produits croisés et différences. Aucun départ supplémentaire par rapport au relevé publié dans la fiche, sans utiliser les départs attendus pour chercher.

| Partie / tick | Relation complète (proportion 1) |
|---|---|
| Soprano 4080 | +7 demi-tons sur 19 notes, +5 sur la quatrième |
| Basse 11760 | −12 demi-tons |
| Soprano 19440 | translation écrite, 17 offsets +3 et 3 offsets +4 demi-tons |
| Alto 27120 | −5 demi-tons sur 19 notes, −7 sur la quatrième |
| Soprano 36720 | 0 demi-ton |
| Basse 49200 | −24 demi-tons |
| Soprano 54960 | translation écrite, 19 offsets nuls et dernier +1 demi-ton ; ré5 parmi ré5/si4 à la neuvième position |

L'échange exact entre la quinte et la quarte est localisé sur la quatrième note dans les deux réponses. La première, sur sonorité [71,79], ne possède pas d'arrivée candidate précédente ni dans sa plage ; la seconde, sur [67,83], contient une arrivée candidate en sol mineur au tick 30720. Les repères de la fiche attestent l'interprétation de réponse tonale dans cette fugue, pas une règle générale tirée du seul contexte du moteur. Le retour final sélectionne l'événement de ré écrit à la ligne source 442 et conserve le si simultané ; aucune décision de séparation de voix. Les résultats de l'ancienne route sur les trois premières fugues (42/42 avec patrons et variantes explicites) sont des preuves antérieures, pas une réexécution de ces 42 entrées dans cette passe.

## Josquin : transfert à la polyphonie modale, quatre voix entières

La recherche libre, sans utiliser l'indication du canon ou le nom des voix, retrouve le superius à 0 et le ténor à 5760 : 24 attaques, translation chromatique −7 demi-tons et écrite −4 degrés, mêmes dates relatives, 23 gates concordantes. Les étendues réelles se chevauchent sur 35520 ticks. Plus loin, superius [182400,269760], ténor [188160,280320] : 53 attaques, même délai 5760, translation écrite −4 degrés, 52 offsets −7 demi-tons et un −6 ; 52 gates concordantes. La translation chromatique stricte s'arrête à 31 attaques sur ce même départ. Ce résultat distingue une imitation à la quinte écrite de l'égalité absolue des demi-tons et n'impose pas une grammaire de fugue baroque au canon modal. Aucun candidat d'arrivée du noyau commun-practice ; ce n'est pas la preuve d'une absence de cadences modales. Les 111 paires incluent des fenêtres emboîtées, non autant d'imitations indépendantes.

## Intégration et clôture

Les deux routes partagent le même comparateur. `score_entry_context` ajoute le relevé indépendant d'un seul modèle dans le résultat de l'entrée, sans changer les comptes hérités ni les décisions d'architecture. `score_motif_context` ajoute le relevé autonome avec membres groupés et deux axes ; `formal_context` ajoute la route MIDI sur les lignes monophoniques et les tranches verticales existantes. Les concepts existants sont étendus, les autres agents conservent leurs périmètres. Les sorties des nouveaux noyaux et de leur lien cadentiel ont été exécutées sur les entrées décrites ; les wrappers intégrés n'ont pas été exécutés ici.

M13 est clos pour les relations imitatives différées directement transposées ou proportionnelles, adaptation quarte/quinte bornée, groupes simultanés de réponse, comparaison des étendues et contexte d'arrivées. 100 % concerne ce contrat, pas une détection automatique infaillible du sujet ni de toutes les réponses tonales. Le choix des sujets, les réécritures internes non couvertes, les inversions, les doublures synchrones et les fonctions tonales/modalité/perception restent aux chantiers voisins. Prochaine direction D03 : M03 et M04.
