# Diminués : destinations enrichies, renversements et confirmations

Base 95c50e3a2181c0cc251f5a8e9016e09eef02cdad. Exécution Python locale de diminished_paths.py (b8b33c31c2f3a2ab79625588e4f63c8507afd49c) et harmonic_paths.py (ea70f616ecb4034e3e7b306d47a1eb95ff266150). La fonction diminished_relations et ses trois auxiliaires sont repris à l'identique dans un adaptateur local, pas le module chromatic_relations intégral. Adaptateur chord_candidates et tables de jazz_voicings comme au rapport précédent. Lecture mido FIFO et identifiants piste/événement; fichiers MIDI intégraux vérifiés par git hash-object. Le parcours analyse complet reste non exécuté. JSON strict. Aucun test de suite, changement de CI ou génération.

| Fichier | Blob | Attaques | Diminués |
|---|---|---:|---:|
| docs/courses/berklee/HR-215/exemple.mid | e7228ce4e0f16bda129b444e26fa2105b7d28846 | 46 | 2 |
| docs/courses/mcgill/MUTH-251/septieme-diminuee-quatre-destinations.mid | 3350cbbcab0140236d16b06c6a311d2515b0fe13 | 128 | 4 |
| docs/courses/mcgill/MUTH-251/diminue-ornement-ou-dominante.mid | 8f41d6c7c4aed04d3ac0dcbb8084ada742d68752 | 64 | 2 |

238 attaques, 8 occurrences, 32 lectures symétriques, 7 lectures avec cible et montée de sensible observées, un retour ornemental. Le premier parcours à trois classes manque les quatre confirmations dont la quinte est omise. La vue complémentaire à deux classes récupère ces quatre arrivées (sans confondre avec un noyau complet). Elle ne modifie pas le seuil original des ii associés et chemins de dominantes.

HR-215 : si diminué à 1920 puis 7680, do maj7 aux ticks 3840 puis 9600. Le si grave 35 monte à do 36 (canal 1), tandis que la classe si est présente dans l'arrivée enrichie. Le mouvement de sensible peut coexister avec la septième majeure de la cible. Les autres lectures ne sont pas confirmées par l'accord suivant. Pas de preuve de chaque mouvement intérieur.

MUTH-251 quatre destinations : mêmes touches [48,54,57,63] à 0, 17280, 34560, 51840. Arrivées respectives sol/si, si bémol, ré bémol, mi/si, sensibles montantes dans les partitions 2, 3, 1, 4. Huit arrivées de dominante ultérieures : sol à 7680/13440 (deux classes, sol-si); si bémol à 24960/30720 (triades complètes); ré bémol à 42240/48000 (triades complètes); mi à 59520/65280 (deux classes, mi-sol dièse). Les écarts entre variantes arrêtent la recherche au premier intervalle entre ancrages supérieur à quatre noires. Première arrivée renversée distincte des confirmations au grave fondamental. Pas quatre modulations depuis un ton commun.

MUTH-251 ornement : à 3840, [48,54,63,69] entre deux [48,55,64,67]. Le do reste dans la même partition et les trois autres font des voisins conjoints. Certaines montées de demi-ton ne suffisent pas à confirmer une cible : fa dièse→sol et mi bémol→mi sont observées, mais le résultat est do majeur, non sol ou mi. À 21120, mêmes touches, arrivée sol [43,55,62,71] à 23040; la lecture de sensible fa dièse→sol est soutenue, aucune arrivée ultérieure par dominante vers sol dans cette fenêtre. Les deux variantes retrouvent do après sol7; un centre sol établi n'est donc pas déduit. Les attaques ne prouvent ni graphie ni perception.

La recherche se limite aux ancrages de coattaque. Les classes de hauteurs sont compatibles avec les qualités déclarées mais une note de basse attaquée ne prouve pas une fondamentale; les notes tenues sont rapportées séparément. Les correspondances singleton ne constituent pas une séparation de voix. Les candidats sont des relations conditionnelles, réutilisables pour évaluer un enchaînement, non un classement ni une composition générée.
