# Motifs — alignements internes concurrents

Itération du 2 décembre 2026, base `95c50e3a2181c0cc251f5a8e9016e09eef02cdad`.

## Connaissance et contrat

MUCO-242 (apprentissage 2 et Q2), CM-221 (Q2), MUTH-304 (variantes de BWV 848) distinguent noyau, figuration, rythme, contexte et étendue. Le mécanisme ne présuppose ni une note structurelle parce qu'elle est sur le temps, ni un ornement parce qu'elle est intercalaire.

`compare_internal_variants` énumère les correspondances ordonnées de cardinalité maximale sous translation ou inversion chromatique. Les lacunes avant, entre et après les appuis restent localisées avec les notes réelles. Une lacune de même cardinalité de part et d'autre autorise une hypothèse de substitution, non une histoire d'édition. Les correspondances conservent séparément positions relatives, rapports exacts entre attaques et gates. `attach_context` consulte les mêmes trames key-down que l'harmonie : notes d'autres couches actives, minimum de registre et intervalles signés depuis chaque note appariée. Aucune fonction harmonique n'est attribuée. Une trame manquante ne devient pas un fond vide.

La recherche du détecteur existant porte sur mesures complètes à huit mesures de distance au plus, au maximum 128 mesures par région, 16 attaques par fenêtre et 64 alternatives; au-delà de ces budgets, blocage explicite. Le minimum est trois attaques, non toutes de même hauteur, et la moitié de chaque fenêtre. Les alternatives moins longues ne sont pas explorées. Les mesures ne sont pas des frontières motiviques établies. Le noyau sur des réalisations sélectionnées pourra servir à évaluer une variation en composition.

## Exécution sur trois MIDI préexistants

Octets GitHub vérifiés par SHA-1 de blob, lecture effective avec mido et exécution locale du module publié (blob `80e8199fe9a7098a2dc76a830fec748dcf151c50`). Pour cette exécution ciblée, les événements sont convertis localement aux contrats des lignes, mesures et trames key-down ; les adaptateurs originaux et la CLI intégrale ne sont pas exécutés. Aucun morceau ni suite de tests n'a été créé.

| Exemple | Blob | Attaques | Paires candidates | Alignements |
|---|---|---:|---:|---:|
| CM-221 | 7c0df1958e99a1fc888e1013e26c273e2545057f | 14 | 2 | 4 |
| MUCO-242 | d5fc583485675ca0bf23499b830d9782dbc78ce3 | 46 | 6 | 24 |
| OCOMP-485 | 3bc14a95fc7103f59aeabdbbd6d437f3cde5306a | 144 | 0 | 0 |

### MUCO-242 : une cellule conserve tous ses appuis malgré les insertions

M1, canal 0 : do–ré–mi–sol (72,74,76,79) aux offsets 0/480/960/1440, 480 PPQ. M4 : do–do–ré–do–mi–mi–sol–fa, une attaque tous les 240 ticks. Quatre correspondances de hauteur maximales restent possibles, car do et mi sont répétés. Une seule conserve les quatre dates relatives et un rapport temporel uniforme de 1. Elle localise trois ajouts internes (do à 240, do à 720, mi à 1200) et un ajout final (fa à 1680). La même relation s'applique à M5 par transposition de deux demi-tons. Les six couples M1–M4, M1–M5, M2–M4, M2–M5, M3–M4, M3–M5 donnent quatre alignements chacun, dont un seul conserve les quatre dates. M6 est partielle et hors périmètre.

Le contexte n'est pas invariant : par exemple M2–M5, noyau identique ré–mi–fa dièse–la, notes actives de l'autre couche [69,69,71,71] puis [67,67,69,69] aux quatre attaques. Il ne s'agit pas d'accords complets; la comparaison établit une différence de soutien écrit, pas une réharmonisation fonctionnelle certaine.

### CM-221 : départager sans supprimer une lecture

M1–M2 conserve do–ré–mi, mais le mi peut être associé au premier ou au dernier mi de M2. Les deux alignements ont une position métrique identique sur trois. Le premier conserve une compression temporelle exacte de 1/2 et une extension finale sol–mi. Le second relie le dernier mi, avec ajout intérieur mi–sol et rapports 1/2 puis 5/2. La première lecture est mieux étayée par la régularité temporelle ; la seconde n'est pas supprimée. Dans les deux cas les trois notes correspondantes changent de fond de 48 à 53. M2–M3 fournit les deux lectures inverses, avec facteur 2 pour la première. La récurrence exacte M1–M3 n'est pas comptée comme variante interne.

### OCOMP-485 : séparation des mécanismes

Les 144 attaques de percussion ne sont pas assimilées à des lignes mélodiques GM1. Aucun alignement interne pitché n'est produit; le processus cyclique de l'itération précédente relève d'un autre mécanisme. Ce contre-cas vérifie la séparation de périmètre, pas la généralisation du nouvel alignement à un corpus entier.

## Couverture et limites

L'insertion interne et l'omission inverse, la concurrence des correspondances, la comparaison des métriques, et le contexte des appuis sont exécutés. Pas de cas positif distinct de substitution interne ou d'inversion avec insertion dans ces exemples. Pas de segmentation hors mesures, de modèle perceptif, de hiérarchie de réduction ni d'attribution de cadence. La prochaine extension utile est de comparer des fragments décalés à l'intérieur de sujets plus longs, en exploitant les partitions de fugue existantes et les variantes déjà implémentées sans les dupliquer.
