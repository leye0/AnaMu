# Entrées complètes et amorces — MUTH-304

Exécution Python locale le 1er décembre 2026 sur `docs/courses/mcgill/MUTH-304/sujet-complet-ou-amorce.mid`, 621 octets, blob Git recalculé `3b4ae2be764a5a3d0fc360dc18636e7481fc9ddd`. Lecture native `midi_io.py` (blob `7aa93f64995d5b80156998184184f7957531df99`) et fonction originale `monophonic_source_lines` extraite du détecteur; 45 attaques, aucun avertissement, PPQ 480, fin 14400. Le nouveau module `subject_relations.py` (blob `7b1af8aebb9e1b07169508e2701c9b8726174b16`) a été exécuté avec les fonctions existantes `split_at_extended_silences` et `key_interval_overlap` reproduites textuellement. Aucun marqueur ni nom d'instrument n'est utilisé. Pas de CLI complète.

La référence est la première fenêtre de la piste 1/canal 0, huit attaques (touches 60,64,67,64,62,60,64,60), 0–2390 ticks. Le calcul trouve les six entrées suivantes :

| Couche | Départ | Couverture | Transposition | Arrêt |
|---|---:|---:|---:|---|
| 1/0 | 0 | 8/8 | 0 | complet |
| 2/1 | 1440 | 8/8 | +12 | complet |
| 1/0 | 4800 | 8/8 | 0 | complet |
| 2/1 | 6240 | 5/8 | +12 | fin de fenêtre |
| 1/0 | 9600 | 8/8 | 0 | complet |
| 2/1 | 11040 | 8/8 | +12 | complet |

Les durées des attaques correspondantes sont identiques. Chaque paire inter-couche présente un retard de 1440 ticks, un recouvrement de portée de 950 ticks et un recouvrement des touches effectivement actives de 898 ticks. Les deux entrées sont complètes dans la première et la troisième paire; la seconde est partielle malgré un chevauchement identique. Les identifiants natifs des 45 attaques sont conservés dans les occurrences; la sortie a été sérialisée en JSON.

Le modèle n'est pas une définition automatique du sujet. Ce comparateur pédagogique n'est pas la fugue BWV 846 et ne reproduit pas ses réponses adaptées. En composition, le même opérateur peut vérifier une intention de reprise entière ou tronquée, indépendamment du placement temporel. Aucun test, changement de CI ni génération de production.
