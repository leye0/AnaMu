# Chaînes harmoniques et structures constantes — HR-212

Exécution locale le 1er décembre 2026 : `docs/courses/berklee/HR-212/dominante-resout-devie-ou-glisse.mid` (1406 octets, blob Git recalculé `592bfb038863ab39d81b03fa150dd163644c4dd2`, 100 attaques, aucun avertissement) et `docs/courses/mcgill/MUTH-151/exemple.mid` (261 octets, blob `01d28b82458c73425e26d8c29ee2522f8824df67`, 26 attaques). Lecteur MIDI natif, fonctions originales de construction des tranches, sans lecture des marqueurs. Modules exécutés : `harmonic_sequences.py` `8f1821626284ae80575c22653e1d462fe5a33e20`, `tonal_relations.py` `f99888075650a9aa9d9e760e38e0d439aebfa4eb`. La CLI intégrale n'est pas exécutée.

Trois chaînes relevées dans HR-212 :

| Portée (ticks) | Fondamentales compatibles | Gabarits | Déplacements | Arrivées de dominante compatibles |
|---|---|---|---|---|
| 7680–15360 | ré–sol–do | m7, 7, majeur sans quinte | +5, +5 modulo 12 | 0, 1 |
| 28800–32640 | la–ré–sol | mineur, m7, 7 sans quinte | +5, +5 modulo 12 | 0, 0 |
| 44160–49920 | sol–la♭–si♭ | 7, 7, 7 | +1, +2 demi-tons des lignes | 0, 0 |

La première chaîne contient une arrivée compatible G7→C sans quinte; les deux tranches de C réattaqué sont regroupées, leurs identifiants restent séparés. La deuxième chaîne ne fournit pas d'arrivée de dominante compatible dans sa portée. La troisième conserve le gabarit et toutes les lignes se déplacent de +1 puis +2 demi-tons, sans arrivée de la dominante vers sa cible immédiate. Cela ne prouve pas une absence de fonction tonale. Les déplacements du deuxième pas sont +2 entre la♭ et si♭, soit +3 depuis sol.

MUTH-151 ne produit aucune chaîne de deux déplacements successifs sous ce contrat. Les trois observations de HR-212 ont été sérialisées en JSON. Les renversements, fondamentales incertaines, événements non harmoniques et lectures de modulation ne sont pas résolus par ce mécanisme. Ces relations peuvent servir à comparer une marche de quintes ou une suite de sonorités parallèles en composition. Aucune génération de production, modification de CI ou suite de tests.
