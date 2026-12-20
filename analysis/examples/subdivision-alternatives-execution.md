# Subdivisions concurrentes et rapports de paires — deux parcours MIDI

2 décembre 2026, main de référence `80c385919f63970340d3b102517b3a555574e2be`. Deux MIDI existants récupérés via GitHub, décodés, empreintes Git vérifiées, attaques lues avec mido. Les dates distinctes par couche GM, la signature et le PPQ ont alimenté directement `subdivision_relations.subdivision_profile`. Aucun marqueur textuel ni nom de section ne participe au calcul. Les profils ci-dessous sont des résultats d'exécution ciblée, pas d'écoute ni de CLI complète.

## OPERC-160 — swing-croches-trois-rapports.mid

Blob `b4bd47ad05cbdd1ad0bb96725c674274349c4479` ; 144 attaques, 12 mesures de 4/4, PPQ 480. Ride GM51, quatre paires ancrées par mesure.

| Mesures | Partage de la noire | Rapport | Divisions exactes informatives | Cellules entièrement occupées |
|---|---|---|---|---|
| 1–4 | 240/240 | 1:1 | 2, 4, 6, 8 | 2 |
| 5–8 | 320/160 | 2:1 | 3, 6 | aucune |
| 9–12 | 288/192 | 3:2 | 5 | aucune |

La compatibilité 2:1 avec les tiers ne démontre pas la présence de trois attaques par temps. Le partage 3:2 ne prouve pas un quintolet noté. Kick et caisse restent sur les temps, avec zéro paire ancrée : leur compatibilité avec toutes les grilles est non discriminante.

## OMPRD-386 — quantization-groove-quatre-variables.mid

Blob `2ac876c592f2f32d02d883c4fdd84f34d80c5881` ; 192 attaques, 16 mesures en 4/4, PPQ 480. Charleston GM42 : mesures 1–8 et 13–16, 1:1 ; mesures 9–12, quatre paires 11:9 (264/216 ticks) par mesure. Aucune grille comparée n'est exacte dans ce bloc : écart maximal de 24 ticks aux divisions 2, 4, 5, 6, 8, et de 56 aux tiers. Caisse GM38 : mesures 13–16, écart maximal de 14 ticks à chacune des grilles, aucune paire ancrée. Kick GM36 : temps exacts partout. La modification dynamique du bloc 5–8 ne modifie pas le rapport du charleston. Les résultats portent sur les dates et non sur la sensation de groove.

## Provenance et limites

[OPERC-160](../../docs/courses/berklee-online/OPERC-160.md), blob `d8f61cdfe5d9432cd1bce15d06d353c7f30e336f`, OP-3 ; [OMPRD-386](../../docs/courses/berklee-online/OMPRD-386.md), blob `7bf36a18b33f31a7ce50ba2c037e1234fa1c671f`, apprentissage A et PR-1 ; [OCMUS-105](../../docs/courses/berklee-online/OCMUS-105.md), leçons 8–11. Le même évaluateur pourra comparer des réalisations proposées en composition, sans prescrire une grille ni un rapport idéal. Les grilles sont ancrées sur la mesure déclarée, non sur une pulsation inférée. Pas de correction des attaques, de déduction de tuplet écrit, de geste ou de qualité perceptive. Les prises humaines, les subdivisions de cellules composées, les changements de tempo dans une cellule et les ancrages flottants restent à examiner. La dernière paire d'une mesure n'a pas de preuve de l'attaque suivante dans ce contrat. Aucun test ni changement de CI. La CLI complète n'a pas été exécutée faute de checkout local.
