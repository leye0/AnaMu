# R13 — Rapport de pulsations et continuité conditionnelle

Exécution native sur le checkout `460c263ce966824e6437c0d36d9fd3ad2a1917fd` : [run 47724464344](https://github.com/leye0/AnaMu/actions/runs/47724464344), étape Python réussie, sorties examinées. Fusion du code : `0b506d7f075641bb05059e7832204147b8b5a90c`.

## Observations musicales

| Exemple existant | Attaques | Résultat |
|---|---:|---|
| OCMUS-105/contre-rythme-3-contre-2-linearise.mid | 36 | 4 cycles complets 2:3, 4 réductions avec référence de pulsation partielle |
| OCMUS-105/contre-rythme-3-2-trois-phases.mid | 60 | 12 cycles complets 2:3 |
| OCMUS-105/quatre-quarts-contre-cycle-trois-temps.mid | 68 | 1 cycle transmesure, rapport barre/période 4:3 |
| OMPRD-386/lineaire-versus-superpose.mid | 80 | aucun candidat de rapport non emboîté |
| OPERC-160/shuffle-droit-inegal-demi-temps.mid | 144 | aucun candidat de rapport non emboîté |

388 attaques en tout. Dans la réduction, le flux GM68 perd l'attaque locale 0 mais conserve 480 et 960; GM67 conserve 0 et 720. L'union reste [0,480,720,960]. Le moteur conserve à la fois la réduction et la compatibilité conditionnelle avec le rapport 2:3 antérieur, sans réintroduire d'attaque absente. La grille commune vaut 240 ticks dans la phase initiale, le retour des phases 1440; la distinction des appuis ne démontre pas deux tactus perçus. La relation transmesure conserve les coïncidences 11520 et 17280 et le retour à 5760 ticks.

## Connaissance commune et limites

La correspondance à une pulsation de référence exige au moins deux dates distinctes par couche, une correspondance injective aux positions prévues et un écart maximal d'un douzième de l'espacement. Les positions manquantes et résidus sont explicites. La tolérance est un choix technique borné, pas un seuil perceptif. La référence doit provenir d'un cycle complet et se propage uniquement à travers des mesures contiguës compatibles. Pas d'inférence d'une attaque absente, ni d'indépendance perceptive à partir d'une grille commune. Le noyau est réutilisable pour évaluer des réalisations futures sans écrire une seconde théorie.

Le cas de réduction valide la persistance partielle; les résidus non nuls, la dérive et les rapports simultanés supérieurs à 3:2 n'ont pas de témoin positif dans ce parcours. Le rapport barre/période 4:3 est distinct d'une polyrythmie simultanée 4:3. La CLI intégrale et son rendu Markdown n'ont pas été exécutés ici. Aucun nouveau morceau, suite de tests ou modification de CI existante.
