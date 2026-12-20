# Motifs : conservation de tête, variation et processus cyclique

Itération du 2 décembre 2026, base `1edad2685d806afa000425866593032c7aa96ee6`.

## Apports et provenance

- CM-221, « Apprentissage : Variation motivique et continuité tonale » et Q2 ; MUCO-242, Q2 : séparer la parenté intervallique, le profil temporel et la continuation. Une tête peut survivre à une compression, une extension ou une troncature. Les fonctions harmoniques restent une question séparée.
- OCOMP-485, Q1 et « Cas vérifié et étude MIDI — distinguer une rotation d’une dérive (13 novembre 2026) » : comparer plusieurs cycles complets, silences compris, plutôt que déclarer un processus à partir d'une paire de ressemblances. Une phase symétrique conserve toutes ses solutions.

Le module `motif_development.py` contient des relations réutilisables sur des réalisations choisies (`compare_prefixes`, `rotation_offsets`, `cyclic_process`) et leurs adaptateurs. Il ne construit pas de morceaux. Le détecteur `motif_development_context` utilise les observations de mesure et les couches rythmiques existantes ; deux concepts sont ajoutés au registre commun. Pas de modification de l'engine, de la CI ou des corpus. Les mesures complètes ne sont que des fenêtres de recherche.

## Exécutions musicales ciblées

Les trois fichiers existants ont été lus avec mido depuis leurs octets récupérés par GitHub, et les empreintes de blob recalculées avant interprétation. Le module exécuté localement a le blob `e92d20065a52d5d90bd9f397d331e62be3cac4f2` (identique à la branche). Les notes et dates ont été converties localement au contrat d'entrée des deux adaptateurs ; les adaptateurs existants et la CLI complète n'ont pas été exécutés, faute de clone réseau local. Les identifiants de notes de cette exécution ciblée ne sont donc pas ceux d'un rapport CLI.

| Fichier existant | Blob | Attaques | Résultat |
|---|---|---:|---|
| docs/courses/berklee/CM-221/exemple.mid | 7c0df1958e99a1fc888e1013e26c273e2545057f | 14 | Deux variantes de tête, aucune rotation constante |
| docs/courses/mcgill/MUCO-242/exemple.mid | d5fc583485675ca0bf23499b830d9782dbc78ce3 | 46 | Symétrie de phase, puis incompatibilité de rotation ; aucune variante de tête selon le contrat |
| docs/courses/berklee-online/OCOMP-485/exemple.mid | 3bc14a95fc7103f59aeabdbbd6d437f3cde5306a | 144 | Huit états de trois cycles, sept transitions identiques, retour exact |

**CM-221.** 480 PPQ, trois mesures 4/4, piste 0 canal 0. M1 do–ré–mi (72,74,76), dates 0/480/960 ; M2 mêmes hauteurs aux ticks 1920/2160/2400, suivies de sol–mi (2880/3360). Les intervalles +2,+2 sont conservés, les écarts et gates de la tête sont exactement divisés par deux (gates 480/480/960 → 240/240/480), tandis que deux attaques sont ajoutées à la continuation. M3 revient à l'étendue et au rythme de M1 : comparée à M2, la tête est dilatée par deux et la queue retirée. M1/M3 n'est pas une nouvelle observation de variation : c'est une récurrence exacte. Le changement de basse 48→53→48 est une preuve disponible pour un futur rapprochement harmonique, pas une conclusion de ce module. La lecture est plausible à l'échelle de cet exemple élémentaire ; trois degrés conjoints sont peu spécifiques dans un corpus général.

**MUCO-242.** Dans les trois premières mesures complètes, la couche supérieure admet quatre rotations compatibles (0,480,960,1440 ticks). Les mesures complètes 4–5 ne correspondent à aucune rotation de la première ; une progression à pas constant est rejetée. La sixième mesure partielle est exclue. Aucune variante de tête ne satisfait le contrat monophonique/mesure complet dans ce parcours ; il faut traiter les insertions internes et les limites de segmentation plutôt qu'imputer une absence de parenté. Ce résultat ne valide pas une déformation temporelle non uniforme.

**OCOMP-485.** 480 PPQ, 24 mesures 7/8, cycle 1680 ticks. La partie mobile (piste 2, canal 9, touche 76) produit les phases [0,1440,1200,960,720,480,240,0] modulo 1680 ; maintien trois cycles à chaque état. Le pas 1440 modulo 1680 équivaut à une avance de 240 ticks (une croche). Les 24 cycles concordent, la partie fixe (piste 1, touche 77) ne change pas et ne donne donc pas de candidat de transformation. La constance de la densité n'empêche pas le déplacement de la relation entre les deux couches. Une translation observée à chaque cycle ne certifierait pas une dérive continue dans le temps ; le dernier maintien reste censuré par la fin du fichier.

Les résultats sont ceux des études AnaMu préexistantes, non des œuvres de Reich ni des travaux universitaires attribués. Pas de création de musique ni de suites de tests. Le parcours complet reste à réaliser sur un checkout accessible.

## Couverture et suite

Deux relations supplémentaires intégrées au code du moteur et sourcées ; les compressions/extensions/troncatures et la rotation à paliers sont exécutées. La déformation temporelle non uniforme est représentée par les rapports indépendants mais n'a pas encore de cas positif exécuté. La dérive continue, les insertions/suppressions internes, la segmentation non métrique, la réharmonisation et les fonctions formelles restent ouvertes ; la citation et l'identité perceptive nécessitent d'autres preuves. La priorité suivante est l'alignement de variantes internes, en réutilisant les relations de figuration et les variantes notées de fugue, puis la confrontation harmonique et formelle. Aucun pourcentage académique global ne peut encore être déduit de ces trois exemples.
