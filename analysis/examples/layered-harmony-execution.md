# Structures constantes et triades de couche : exécution sur cinq études

Base e15b7ba36ca134c0073645c0ff1d48f333fc7d68. Exécution Python locale du nouveau noyau layered_harmony.py (blob a191994fd62bfe1d183e92c93100c0a2b7ac1fa7), melodic_harmony.py intégral (33c4c865c56f6f0bfcd41b120f9425d65cc73e90), tonal_relations.py intégral (f99888075650a9aa9d9e760e38e0d439aebfa4eb), chord_candidates, QUALITIES, SCALES et voicing_geometry repris à l'identique de jazz_voicings.py dans un adaptateur local avec primitives de classes et transposition. Le module jazz_voicings complet et le parcours général analyse ne sont pas exécutés. Lecture mido FIFO. Cinq fichiers MIDI entiers vérifiés par git hash-object; JSON strict (84420 octets). Aucun test de suite, CI, génération ou modification de corpus.

| Entrée | Blob Git | Attaques | Blocs | Tranches | Déplacements constants | Triades sur fond |
|---|---|---:|---:|---:|---:|---:|
| docs/courses/berklee/AR-201/exemple.mid | 59582fba52f85aefc0cf88e44edb6681bac83cba | 20 | 4 | 4 | 3 | 0 |
| docs/courses/berklee/HR-214/exemple.mid | ba02e2c01adf996765433944420a868f5a756d28 | 64 | 8 | 56 | 7 | 0 |
| docs/courses/berklee/AR-201/grille-voicing-jazz.mid | 5a549ee5fd57178a96ec76b8b88ae3b376b0535b | 136 | 24 | 128 | 0 | 4 |
| docs/courses/udem/MTE-2316/exemple.mid | af04e2bafd3dd32f1d5ee0db6fa6b796bf95468b | 36 | 8 | 64 | 1 | 0 |
| docs/courses/berklee/HR-213/exemple.mid | 3d8f53e6a5205a34146cbeb06063894123bdc506 | 30 | 12 | 12 | 0 | 0 |

286 attaques, 56 blocs co-gatés, 264 tranches d'activité écrite, 11 déplacements à structure constante (10 quartaux), 4 blocs triadiques confrontés au fond. Aucune triade strictement au-dessus de toutes les notes de son fond sur tout le gate, aucune paire de blocs triadiques à partitions disjointes simultanées. Le chemin de comparaison des paires est implémenté mais n'a pas de témoin positif dans ces cinq études; ne pas en conclure que les polyaccords sont maîtrisés.

AR-201 : quatre blocs de cinq hauteurs, [60,65,70,75,80] → [62,67,72,77,82] → [64,69,74,79,84] → retour initial, intervalles adjacents [5,5,5,5], déplacements +2,+2,-4. Aucun fond distinct. Les cinq touches ne prouvent pas cinq instrumentistes.

HR-214 : huit blocs de trois touches du canal 0, [62,67,72], [64,69,74], [71,76,81], [67,72,77], [62,67,72], [71,76,81], [64,69,74], [62,67,72]. Sept déplacements +2,+7,-4,-5,+9,-7,-2 préservent [5,5]. À chaque tranche où le fond est présent dans ces blocs, sa basse est ré2 (38); les notes de la ligne supérieure changent, donc le gabarit constant ne s'applique pas à toute la sonorité. Ce mécanisme ne déduit pas une modalité à partir de la pédale.

AR-201/grille : à 2400 et 3360, les trois canaux de cuivres co-gatent [55,64,71] (mi mineur, sol au grave du bloc). À 10080 et 11040, le piano réalise la même triade aux mêmes décalages dans la reprise. Fond actif [47,53,59,64], chevauchement de registre, union de classes [4,5,7,11]. Lecture de sol7 avec extension relative 9 (mi), quinte omise et basse si; cette lecture était manquée si l'on exigeait la fondamentale au grave. Le bloc apporte le sol fondamental, le mi extension et le si tierce de la lecture; le fa du fond complète le triton. Les groupes ont une preuve indépendante de co-gate, non une preuve de bitonalité ni de triade strictement supérieure. Un mouvement individuel n'est pas inféré. Les quatre occurrences de triade ne sont pas quatre types différents.

MTE-2316 : [60,64,67,71] → [65,69,72,76], même gabarit [4,3,4], +5, avec basse du fond do2 puis fa2. Un exemple tertiaire de déplacement à structure constante distinct des quartes. HR-213 : aucun déplacement co-gaté de même géométrie non nul ni bloc triadique avec fond selon le contrat; les ii–V restent analysés par harmonic_paths.

Le contrat exige des gates égaux dans un groupe; l'arpeggiation, le legato différencié et les regroupements orchestraux implicites lui échappent. Les comparaisons d'une couche prennent les groupes consécutifs (y compris groupes non qualifiants) avec écart maximal quatre noires. Les triades sont exactes en classes; les lectures enrichies et inversions de l'union demeurent hypothétiques. Des chevauchements de preuves sont possibles entre blocs de partition et blocs d'ensemble; les comptes ne sont pas un taux de reconnaissance. Aucun jugement de fonction, de centre modal, d'orchestration perceptive ou de composition.
