# Géométrie temporelle des textures orchestrales

Ancrage : CM-341 (cordes, registres et doublures), CM-441 (réduction et orchestration), CM-375 (régions et reprise), AR-331 (densité d'un tutti), AR-228 (fonctions instrumentales). Les comparateurs et cours distincts restent identifiés dans les fiches.

## Exécution réelle

Les quatre nouveaux MIDI ci-dessous ont été récupérés via le connecteur GitHub et vérifiés par git hash-object. AR-201 est le fichier déjà vérifié lors de la passe jazz. Lecture avec read_midi du dépôt, profil GM1; aucun avertissement d'appariement. Le noyau texture_relations.py (blob 11178d49c0d32d4a159404f779acab947529dcfe) a été exécuté sur les tranches demi-ouvertes reconstruites localement comme dans sonority_candidates/pitched_segments, avec le sélecteur monophonic_source_lines reproduit exactement. Rapports JSON sérialisés localement. Le branchement dans le moteur est intégré, mais le parcours MIDI global et la compilation intégrale du registre n'ont pas été exécutés.

| Étude | Blob Git | Attaques | Fenêtres | Changements d'inventaire | Suites synchrones |
|---|---|---:|---:|---:|---:|
| CM-341/exemple.mid | 3150e8d6089439b8aa2e678d1b50a854d73a4f7a | 12 | 2 | 0 | 0 |
| CM-441/exemple.mid | 61e594bbda967a917299090650904703e1020fd0 | 82 | 8 | 1 | 4 |
| CM-375/exemple.mid | 6adf2cf8425f65d0de671cd4fdea7708cad2eeb5 | 152 | 16 | 3 | 8 |
| AR-331/exemple.mid | 5d5ac39fe3a385b759e14ea138a85bf160191034 | 146 | 8 | 1 | 0 |
| AR-201/grille-voicing-jazz.mid | 5a549ee5fd57178a96ec76b8b88ae3b376b0535b | 136 | 8 | 0 | 0 |

## Résultats

- CM-341 : m.1, 1920 ticks continus à quatre couches et quatre touches distinctes, mais seulement trois classes. Violoncelle et contrebasse déclarés (commandes GM 42 et 43, base zéro) ne sont pas quatre idées mélodiques indépendantes par le seul comptage des couches.
- CM-441 : frontière de grille à 7680. Le canal piano 0 sort, les canaux 1–5 entrent. M.1 : quatre notes actives pendant 1589 ticks, une seule couche; m.5 : sept notes actives pendant 1416 ticks, cinq couches. M.5 : six touches distinctes pendant 840 ticks, sept pendant 720, mais trois classes pendant 1022 ticks. Les quatre suites flûte/canal 5 sont à -5 ou -7 demi-tons, trois coattaques chacune, aucun relâchement égal; ne pas les qualifier de doublures à l'octave. Le fichier comporte cinq couches après la réduction, et non quatre par extrapolation de la prose.
- CM-375 : frontières 7680, 15360, 23040; d'abord canaux 0–1, puis 2–3, puis 0–1, puis les quatre. À m.13, quatre couches actives ensemble pendant 1536 ticks; six notes pendant 1536 ticks, six touches distinctes pendant 1152 ticks. Les deux bois ont 16 attaques successives à -5 demi-tons en A et D, avec 16 relâchements égaux en A mais aucun en D. Le violoncelle et la flûte sont à deux octaves sur trois coattaques consécutives à trois endroits en D. Les rôles formels de ces retours exigent la comparaison motivique; la frontière d'inventaire seule ne les certifie pas.
- AR-331 : à 7680, deux couches de vents entrent et les trois couches de hauteur précédentes continuent. M.1 : trois couches actives pendant 1510 ticks; m.5 : cinq pendant 1378 ticks, sept notes actives sur la même durée. Les attaques du canal de percussion restent à part. Le nouveau mécanisme ne retrouve pas de suite de trois attaques à intervalle constant sous son contrat, même avec les vents ensemble.
- AR-201 : à m.1 et m.5, l'histogramme du nombre de notes actives est identique, y compris silences, et celui des touches distinctes aussi. En revanche trois couches actives pendant 1180 ticks à m.1, cinq pendant 1470 à m.5. Le piano passe de 1840 à 290 ticks d'activité, chacun des trois vents passe de 290 à 1840. L'ancienne preuve de réallocation exacte et ces profils d'activité expliquent deux aspects complémentaires; aucun changement d'inventaire de mesure n'est détecté, puisque les six couches participent aux deux fenêtres. Les longs silences interrompent les suites synchrones : les ponctuations espacées ne sont pas transformées en une ligne continue.

## Limites et réemploi

Les distributions et relations paires sont réutilisables pour évaluer une orchestration envisagée : mesurer l'effet d'une doublure sur les notes, classes, durée de recouvrement et extrêmes de registre. Pas de prescription de balance sans timbres et écoute, ni contrôle de doigté ou divisi, ni attribution d'une voix ou d'un instrument réel. Les fenêtres de mesure ne constituent pas des frontières de section; une mesure finale partielle est marquée, et la grille issue des profils d'attaque peut omettre les régions sans attaque de hauteur. Les programmes sont les commandes vues dans la piste source, pas la preuve d'un état MIDI global. Aucune suite de tests ou CI, aucun changement des sources pédagogiques.
