# Relief métrique et décalages — exécution sur trois MIDI pédagogiques

Le 30 novembre 2026, les blobs MIDI ci-dessous ont été récupérés via GitHub et leurs empreintes Git ont été vérifiées localement. Une lecture mido des attaques, signatures, vélocités et ticks a alimenté directement `rhythmic_observations.py` (blob `2b93e23be5bb7cb13a270cc1083ba055042fedbc`) et `rhythmic_relations.py` (blob `4b725c8ecdcd20df950de2721e8275aa62d8b2ce`). Aucun marqueur de variante n'entre dans le calcul. Profil GM1 déclaré. Ce parcours ciblé n'est pas une exécution de la CLI complète, ni une suite de tests.

| Entrée | Résultats calculés |
|---|---|
| `docs/courses/berklee/CM-320/exemple.mid`, `8d539666a74c9ac815237fbcd824612dd2c9d00c` | 14 attaques lues; piste 0, canal 0, mesures 1–4, attaques aux croches 0 et 3 : 3+2 compatible; le canal 1 n'a pas ce groupement. |
| `docs/courses/berklee-online/OCMUS-105/sept-huit-trois-groupements-identiques.mid`, `d4d1029a48facd2e472167789d362855d4309ec9` | 84 attaques; piste 1, canal 9, touche 42; vélocités 98/41. M1–4 : 3+2+2; M5–8 : 2+3+2; M9–12 : 2+2+3. Toutes les attaques restent exactement sur la même grille de 240 ticks et le 7/8 ne change pas. |
| `docs/courses/berklee-online/OMPRD-386/quantization-groove-quatre-variables.mid`, `2ac876c592f2f32d02d883c4fdd84f34d80c5881` | 192 attaques; 48 profils couche-mesure. M1–4 : charleston à vélocité 60 et écart nul. M5–8 : vélocités 47/84 et écart nul. M9–12 : charleston à 0/+24 ticks, vélocité 60. M13–16 : caisse claire +14 ticks, charleston droit; grosse caisse droite partout. |

Les opérations distinguent signature, attaque, vélocité et placement. Le futur moteur de composition pourra calculer les positions de cellules, comparer les reliefs et évaluer des écarts par rapport à une grille explicitement choisie. Les écarts ne sont ni une erreur, ni une preuve de swing, ni une mesure acoustique. Une division plus fine ou ternaire peut expliquer certains écarts. La grille est une hypothèse de phase ancrée sur le message de signature, et les mesures partielles sont omises.

Les résultats ne démontrent pas l'intégralité de la matière rythmique des trois cours. La CLI complète n'a pas été exécutée dans un checkout intégral; aucun test ni CI n'a été modifié.
