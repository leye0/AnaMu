# Collections mineures et emprunts : huit études MIDI

Base 80c385919f63970340d3b102517b3a555574e2be. Exécution locale du module minor_context.py (blob 944dd2ac8693532ba06831c018c5c12478c4d81d), harmonic_paths.py intégral (ea70f616ecb4034e3e7b306d47a1eb95ff266150), tonal_relations.py intégral (f99888075650a9aa9d9e760e38e0d439aebfa4eb), tables et chord_candidates de jazz_voicings reprises dans l'adaptateur local des itérations précédentes. Le nouveau diatonic_roles_for_scale et son wrapper ont été exécutés à l'identique dans un adaptateur de tonal_context; le reste du module n'a pas été exécuté. Lecture mido FIFO avec identifiants piste/événement, huit MIDI complets vérifiés par git hash-object, JSON strict. Aucun parcours analyse intégral, suite de tests, CI ni génération.

| Entrée | Blob Git | Attaques | Ancrages | Arrivées | Fenêtres |
|---|---|---:|---:|---:|---:|
| docs/courses/berklee/HR-114/exemple.mid | eeb3fdb800e61bf4d3512419db0eefe60c7a36b9 | 46 | 7 | 2 | 2 |
| docs/courses/berklee/HR-211/une-note-change-iv-majeur-mineur.mid | 7405cb89eddbeda05c0d6949ac268de12a81110c | 64 | 16 | 4 | 4 |
| docs/courses/berklee/HR-112/exemple.mid | d4f4ce1055ef66ef67c9257e08d7284de273464b | 35 | 7 | 3 | 0 |
| docs/courses/berklee/HR-213/exemple.mid | 3d8f53e6a5205a34146cbeb06063894123bdc506 | 30 | 6 | 1 | 0 |
| docs/courses/berklee/HR-215/exemple.mid | e7228ce4e0f16bda129b444e26fa2105b7d28846 | 46 | 6 | 0 | 0 |
| docs/courses/berklee/HR-216/exemple.mid | 3355aaf3d7b24531202f8d05b1988cf91d254c84 | 45 | 9 | 2 | 1 |
| docs/courses/mcgill/MUTH-251/diminue-ornement-ou-dominante.mid | 8f41d6c7c4aed04d3ac0dcbb8084ada742d68752 | 64 | 16 | 2 | 2 |
| docs/courses/mcgill/MUTH-251/septieme-diminuee-quatre-destinations.mid | 3350cbbcab0140236d16b06c6a311d2515b0fe13 | 128 | 26 | 4 | 2 |

458 attaques, 93 ancrages, 18 arrivées, 11 fenêtres. Les bornes communes sont comptées dans chaque fenêtre. 24 hypothèses de septièmes à quinte omise (8 attaques × 3 collections). Six rôles compatibles avec mineur naturel dans HR-114, deux occurrences de septième degré haussé et une hypothèse d'emprunt dans HR-211. Aucun cas de sixième degré haussé reconnu dans une fenêtre mineure de cet ensemble.

HR-114 : rém–solm–la7–rém, ticks 0–5760. Solm est iv naturel/harmonique, la7 contient do dièse (61) et est V7 exact du mineur harmonique et de la collection mélodique ascendante; la collection majeure contient aussi V7. À 7680, si bémol majeur [46,58,62,65,70] est VI naturel/harmonique; il n'est pas marqué emprunt. Puis la7 à 9600 et rém à 11520. La dominante ne suffit pas à choisir une seule collection mineure.

HR-211 : deux versions de 32 attaques, do majeur aux bornes 7680→13440 et 24960→30720. Fa majeur [41,53,57,60] à 9600 est IV majeur et IV compatible avec mineur mélodique ascendant; fa mineur [41,53,56,60] à 26880 est iv naturel/harmonique et extérieur à la collection majeure par la bémol. L'emprunt est une lecture locale étayée; aucun centre mineur établi. Les quatre sol7 sans quinte [43,55,65,71] fournissent des arrivées en do; leurs rôles V7 sans quinte sont distingués des septièmes complètes.

HR-112 : la7→rém7 au milieu de deux arrivées en do interrompt la fenêtre de même cible. Ce blocage ne nie pas le centre do, mais évite de confondre l'appliquée avec une confirmation tonale; harmonic_paths conserve la préparation imbriquée. HR-213 : substitut tritonique non reconnu comme arrivée ordinaire de septième, une seule arrivée, pas de fenêtre. HR-215 : diminué→domaj7 ne constitue pas une arrivée de dominante de ce contrat. HR-216 : la seconde fenêtre en do conserve IVmaj7 puis ré7 étranger à la collection majeure; pas d'étiquette emprunt pour ce V/V potentiel. Les deux MUTH-251 conservent les collections des branches distinctes, sans attribuer une modulation aux diminués.

Le noyau ne déduit pas une tonalité ni les sens ascendant/descendant du mineur mélodique, ne suit pas les inflexions note à note, et peut s'abstenir au moindre changement de cible locale. L'usage compositionnel ultérieur pourra comparer la compatibilité d'accords candidats avec les mêmes collections, sans imposer un unique choix stylistique.
