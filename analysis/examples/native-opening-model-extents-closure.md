# M12 — Étendues d'ouverture, sujets et amorces : clôture descriptive native

## Contrat

`opening_model_extents` propose, sans longueur de sujet fournie, des modèles aux quatre premières positions d'attaque de chaque ligne encodée. Les longueurs sont les préfixes maximaux distincts soutenus par une comparaison interligne selon le contrat M13 (transposition chromatique ou écrite, variante de tête quarte/quinte, proportion temporelle). Chaque étendue est ensuite réexaminée contre tous les départs compatibles avec sa graine rythmique, y compris les retours dans la même ligne et les départs antérieurs ou simultanés. Les comparaisons distinguent retour complet, préfixe, divergence, événements partagés et véritable retour disjoint. Les liens entre modèles renvoient aux identifiants exacts des événements.

Le contexte conserve les attaques précédentes et suivantes, les intervalles entre touches, les barres écrites traversées et la position métrique si disponible. Une interruption ne fixe pas automatiquement une frontière ; une attaque hors temps n'est pas automatiquement une anacrouse fonctionnelle. Les bornes de départ, longueur, vérification et nombre de résultats sont explicites ; aucun résultat bloqué n'est déclaré exhaustif. La sélection perceptive d'une unique segmentation relève de M21, non de ce contrat.

## Exécution musicale

[GitHub Actions — 48081909968](https://github.com/leye0/AnaMu/actions/runs/48081909968), commit `669a255ae7c3aef6da3fce3aaedf9d0e217c083b`. Les cinq jobs ont réussi. Le script `analysis/validation/m12_opening_models.py` utilise les véritables entrées des cours CP-311 et MUTH-304 et les partitions BWV 847/855, avec contrôle des blobs et passage par les détecteurs natifs. Les comparaisons sont reconstruites à partir des notes, des dates et des paramètres de transformation ; la couverture et les cibles des liens sont également contrôlées. Pour les partitions, les recherches de réécritures indépendantes sont limitées à une tranche de référence, sans modifier la recherche d'ouverture.

| Entrée | Modèles | Comparaisons vérifiées | Liens entre modèles | Divergences de reconstruction |
|---|---:|---:|---:|---:|
| CP-311 | 32 | 129 | 84 | 0 |
| MUTH-304 | 8 | 8 | 8 | 0 |
| MUTH-304, sujet complet ou amorce | 18 | 82 | 16 | 0 |
| BWV 847 | 28 | 292 | 64 | 0 |
| BWV 855 | 41 | 644 | 36 | 0 |
| Total | 127 | 1 155 | 208 | 0 |

Ces nombres comptent les modèles et comparaisons structurels, non des sujets indépendants.

* CP-311 : étendues de 8 et 12 attaques proposées pour la première ligne ; la quatrième entrée (tick 5760) est complète sous le premier modèle et partielle sous le second (8/12).
* MUTH-304 : modèle de 7 attaques retrouvé dans les deux lignes, aux ticks 0 et 1920.
* Sujet complet ou amorce : le départ 6240 est entier pour le modèle de 5 attaques, mais seulement 5/8 pour le modèle de 8 attaques. Un modèle de 13 attaques traverse une interruption de 2410 ticks ; les recouvrements réutilisant des événements du modèle ne sont pas comptés comme retours indépendants.
* BWV 847 : modèle de 20 attaques proposé à partir de chacune des trois premières entrées. Celui de l'alto au tick 240 traverse les barres 1920 et 3840 et commence hors du temps encodé ; il retrouve sept retours entiers aux ticks 4080, 11760, 19440, 27120, 36720, 49200 et 54960. Les entrées antérieures sont également accessibles depuis le modèle de la basse.
* BWV 855 : modèle de 25 attaques proposé dans chacune des deux lignes ; sept retours entiers disjoints et un préfixe de 13 attaques au tick 54720, sans requalifier la citation finale en entrée complète. Le modèle initial traverse les barres 1440 et 2880.

## Clôture

M12 est terminé dans son périmètre descriptif : choix concurrents d'étendue, retours entiers et amorces, traversée des frontières métriques et des interruptions, comparaison autonome entre lignes sur les sources musicales et intégration aux parcours MIDI et partition. L'interprétation perceptive, fonctionnelle ou historique unique n'est pas affirmée. Les témoins antérieurs restent disponibles dans [reference-entry-coverage.md](reference-entry-coverage.md), [opening-extent-alternatives.md](opening-extent-alternatives.md) et [imitative-answers-closure.md](imitative-answers-closure.md).
