# Installation tonale et charnières candidates — 2 décembre 2026

## Connaissance et opération

Le [modèle Beaudet](https://bw.musique.umontreal.ca/chap2/pivotement.htm) distingue accord à double fonction, relation chromatique entre accords successifs et articulation formelle ; les [degrés d'installation](https://bw.musique.umontreal.ca/chap2/installation.htm) dépendent également de la structure, pas d'un nombre mécanique de cadences. Les cas contrastés CM-212 et CM-227 demandent de séparer tonicisation et installation d'une région.

`tonal_region_paths.py` (blob vérifié `85333c992926b0e072a2379d4f1147b7f1a351a0`) réutilise `cadential_arrivals` et les rôles diatoniques partagés. Il groupe les arrivées V7–I de lecture unique (centre et mode), compte les dates distinctes, compare les appuis successifs et le retour éventuel au centre de référence. Une lacune de touches supérieure à une noire sépare les blocs : un appui ultérieur reste accessible, mais ne confirme pas la continuité. Les ambiguïtés d'arrivée interrompent aussi la comparaison. Dans la fenêtre entre l'appui de référence et la dominante du nouveau centre (128 tranches, 32 noires au maximum), conserver toutes les doubles lectures exactes et les connexions chromatiques possibles entre collections adjacentes, avec les identifiants des événements. Une relation de classes de hauteurs ne prouve pas le mouvement d'une voix. Ne pas attribuer une frontière formelle à un silence.

## Exécution

Python/mido local sur les dix MIDI du [rapport de concordance](cadential-anchor-alignment-execution.md), 624 attaques, 211 tranches ; tous les blobs de musique vérifiés. Module identique au blob publié. L'adaptateur local reconstruit les tranches de touches actives et utilise les extraits des primitives nécessaires ; pas de CLI intégrale (DNS GitHub indisponible). Sortie sérialisée en JSON. Les cinq comparaisons suivantes sont obtenues :

| Comparateur | Référence → cible | Arrivées vers la cible | Lecture de continuation |
|---|---|---:|---|
| CM-212 long, A | do majeur → sol majeur | 1 (11520) | retour à do à 14400 |
| CM-212 long, A | sol majeur → do majeur | 3 (14400, 21120, 28800) | répétition d'appuis, puis séparation de bloc |
| CM-212 long, B | do majeur → sol majeur | 3 (44160, 51840, 61440) | appuis répétés ; pas de retour dans cette variante |
| MTE-1221, B | do mineur → ré♭ majeur | 2 (26880, 30720) | appuis répétés |
| OLART-234 | ré mineur → do mineur | 1 (15360) | suite à ré mineur à 19200 au-delà d'une rupture, continuité non établie |

CM-212 A et B : la mineur septième aux ticks 7680 et 40320 reçoit respectivement les degrés vi de do et ii de sol, dans les deux variantes. L'accord do majeur de référence est également compatible I de do/IV de sol. Aucun de ces accords n'est désigné comme pivot certain. Le contraste des continuations est essentiel : les mêmes accords communs et D7–G ne suffisent pas à distinguer les deux parcours. La première variante revient à do dès 14400 ; la seconde donne trois arrivées en sol à partir de 44160. L'étendue de support en sol est [44160,63360], et non une frontière de région certifiée.

MTE-1221 : passage do mineur → ré♭ majeur dans la seconde variante, sans accord commun exact dans la fenêtre retenue. Aucune jonction chromatique qualifiée selon notre condition étroite (elle exige notamment la même cardinalité). Réutiliser plus tard les preuves enharmoniques pour traiter cette lacune, sans inventer un pivot diatonique. OLART-234 conserve les lectures communes de IV de ré mineur/V de do mineur (13920 et 14880) et le retour à ré mineur hors du bloc ; un silence ne suffit pas à établir une juxtaposition.

Les sept autres fichiers (CM-211, MUTH-251 exemple, HR-214, CM-227, MUTH-251 diminué, CM-212 court et HR-213) n'engendrent pas de comparaison de centres. CM-227 n'a qu'une arrivée de septième confirmant sol, pas d'arrivée précédente V7–I en do ; aucune région initiale n'est inventée. Les autres voies d'analyse restent disponibles. La jonction chromatique n'a pas de témoin positif dans ce lot et les frontières formelles, degrés d'installation complets du modèle Beaudet et classification de toutes les charnières restent ouverts. Les comparaisons sont réutilisables pour évaluer les continuations d'une réalisation proposée, sans générer de musique.

Aucun nouveau morceau, aucune suite de tests ni modification CI.
