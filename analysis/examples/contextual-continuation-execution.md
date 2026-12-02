# Continuations rappelées sous contexte écrit fixé

Départ bd02a18baaf0bc80a9d5d693b4d651e9b88e2570. Exécution locale Python du nouveau continuation_context.py, blob f4e1d0088cb28b7da693826aeeb4bff4aa5e2c7c, avec relational_memory.py (452c3052489e27a154424dc838a18145699c1999), melodic_relations.py (00dd0e35bd61ec9d2bd28169dfb6b12569c0bf35) et tonal_relations.py (f99888075650a9aa9d9e760e38e0d439aebfa4eb) intégraux et vérifiés. La constante BASS_CONSONANT et la fonction line_pairs de contrapuntal_relations.py ont été reprises à l'identique dans un adaptateur local; le fichier complet n'a pas été exécuté. Le lecteur mido local conserve les identifiants piste/événement, FIFO des appariements et notes de fond y compris partitions polyphoniques; l'adaptateur filtre les partitions monophoniques comme monophonic_source_lines. Le parcours analyse complet et la compilation du registre ne sont pas exécutés. Clonage direct indisponible; les fichiers MIDI complets récupérés précédemment ont été revérifiés par git hash-object. Aucun test de suite, génération, CI ni changement de corpus.

| Entrée | Blob Git | Attaques |
|---|---|---:|
| docs/courses/berklee-online/OCOMP-250/exemple.mid | 82fe0ad301e5d1a49cc4a3612e8971419e8ed39c | 48 |
| docs/courses/mcgill/MUTH-304/sujet-complet-ou-amorce.mid | 3b4ae2be764a5a3d0fc360dc18636e7481fc9ddd | 45 |
| docs/courses/berklee/CP-311/exemple.mid | ee84a47a5496a84d53dee6a844a0a54a215e3997 | 44 |
| docs/courses/mcgill/MUCO-242/exemple.mid | d5fc583485675ca0bf23499b830d9782dbc78ce3 | 46 |
| docs/courses/berklee-online/OLART-234/exemple.mid | b09c0a7f89583904efbe81279de9be170f622ad0 | 57 |

Total 240 attaques. Les cinq rapports JSON stricts mesurent respectivement 92822, 85068, 104049, 78109 et 65772 octets.

## Contrat

Rappel historique causal (transformations déterminées uniquement sur le contexte). L'évaluation contextualisée, elle, est rétrospective: le fond des autres pistes/canaux est fixé aux dates écrites, y compris leurs événements postérieurs à la requête. Le candidat ne remplace la partie cible qu'à ses attaques projetées, sans gate prévu. Aucun changement de rythme ou de note du fond. Les intervalles attribuables à la cible sont ceux de la cible au grave, ou de toutes les autres notes à la cible si celle-ci est le grave. Une absence de fond n'est ni une consonance ni une dissonance. Comparaison au réel uniquement aux dates d'attaque communes si la suite réelle complète est observable. Le mouvement entre deux échantillons n'est pas forcément adjacent; aucune faute de contrepoint, cadence ou jugement esthétique. Les relations tonales réutilisent dominant_relation; une tendance de la cible peut être décrite même si une partition polyphonique bloque la correspondance globale de voix. Comparaison à chaque témoin historique séparément; des requêtes qui se recouvrent et des témoins multiples comptent plusieurs fois. Budgets explicites de 4096 notes pitchées et 50000 échantillons candidat/témoin (aucun blocage dans ces cinq exécutions); projections hors fichier arrêtées.

## Résultats

Contextes de quatre attaques, horizons d'une et de trois attaques combinés (les contextes de huit attaques n'ont aucun échantillon dans le fichier dans ces exemples).

| Étude | Attaques projetées échantillonnées | Avec fond | Dissonance cible conventionnelle | Historique même statut | Projeté seul dissonant | Historique seul dissonant | Historique non comparable |
|---|---:|---:|---:|---:|---:|---:|---:|
| OCOMP-250 | 40 | 20 | 0 | 30 | 0 | 0 | 90 |
| MUTH-304 | 41 | 16 | 0 | 24 | 0 | 0 | 82 |
| CP-311 | 47 | 47 | 29 | 33 | 20 | 11 | 0 |
| MUCO-242 | 40 | 40 | 17 | 36 | 12 | 2 | 0 |
| OLART-234 | 37 | 37 | 4 | 46 | 0 | 0 | 0 |

205 échantillons, 160 avec fond; 50 dissonants selon convention. 386 comparaisons attaque/témoin (214 comparables: 169 même statut, 32 projeté seul, 13 historique seul; 172 non comparables). 177 attaques candidates appariées au réel, 135 même statut, 1 candidate seule dissonante, 3 réel seul dissonant, 38 sans fond comparable. Les 45 changements sur 214 ne sont pas un taux de faux positifs ou un taux de prédiction; ce sont des comparaisons contextualisées sur des études volontairement répétitives.

## Preuves musicales

CP-311, contexte canal 2 aux ticks 5760–7200, clés 53 52 50 48. Suite retrouvée et réellement jouée: sol3 (55) à 7680, avec do4 (60) dans canal 3. La quarte au-dessus du grave sol est dissonante dans la convention. Le témoin canal 0 à 3840 jouait sol4 (67) sur do3 (48), avec do5 (72); classe de quinte, consonante. La relation mélodique demeure exacte par transformation, mais sa fonction verticale ne demeure pas. Aucun verdict de faute.

MUCO-242, canal 0, contexte ticks 3840 4320 4800 5280, clés 72 74 76 79. La continuation rappelée de trois attaques et le réel divergent. Au tick 5760, le candidat ré4/5 (clé 74, ré5 selon MIDI do4=60) donne l'unisson avec le canal 1 (74), alors que le réel do5 (72) produit une seconde. Au tick 6240, le candidat mi5 (76) produit une seconde au-dessus du même ré5 tenu (note track:0:event:37); le réel ré5 (74) produit l'unisson. Déplacer la dissonance n'est pas améliorer la continuation; les deux dates et le même fond sont conservés. À 10080, dans une autre requête, fa dièse5 (78) candidat donne une sixte au-dessus de la4 (69), alors que ré5 (74) réel donne une quarte. La dissonance réelle ne réfute pas la qualité de l'écriture.

OLART-234, chant piste 3 canal 2. À 12960 et 20640, le contexte sol7 [55,62,65,71] soutient la cible do. La même continuation rappelée, do5 (72) après 480 ticks, réalise le mouvement si–do dans les deux cas. À 13440 le fond fixe donne [45,60,64,72], la mineur compatible avec une destination trompeuse en contexte majeur; à 21120 [48,60,64,72], do majeur en position fondamentale. La relation de voix complète est bloquée par la polyphonie des voix intérieures dans une partition, mais la sensible montante de la partie cible est directement observable. Huit échantillons de transition depuis une septième candidate, quatre arrivées de cible, répétés selon les fenêtres/horizons; pas huit cadences distinctes.

## Réemploi

Le mécanisme peut comparer des hypothèses d'attaque avec un accompagnement déclaré, mais il ne sélectionne pas de continuation, ne génère ni gates ni musique, ne connaît pas le fond futur en situation causale. La prochaine étape est de rendre les relations de tension/résolution explicites sur des intervalles réellement continus, avec préparation et résolution, puis de comparer plusieurs critères sans confondre conformité et pertinence musicale.
