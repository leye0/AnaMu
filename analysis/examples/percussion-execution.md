# Frappes, affectations, commandes et contraintes déclarées

Sources : CM-343, expériences O1–O6 et contraintes de percussion humaine; MIT 21M-351, étude de changement de poste. Les fichiers sont des études pédagogiques préexistantes, pas des exercices universitaires attestés ni des interprétations humaines.

## Exécution réelle

Les sept MIDI suivants ont été récupérés avec le connecteur GitHub et vérifiés par git hash-object. Lecture avec le véritable read_midi (blob 7aa93f64995d5b80156998184184f7957531df99; son seul import local de knowledge, sha256, reproduit à l'identique). Noyau percussion_relations.py exécuté sur les données réelles, blob 795674322071ad4c16734e62af3902881f980459; rapports JSON sérialisés. Les avertissements SysEx non interprétés et, dans les études réparties sur plusieurs pistes, canal partagé restent explicites. Aucun avertissement d'appariement ambigu sur ces sept études. Comparaisons de commandes uniquement, sans simulation de l'état global de canal.

| Étude (CM-343, sauf MIT) | Blob Git | Attaques | Profils de mesure percussion | Contrastes de blocs |
|---|---|---:|---:|---:|
| deux-percussionnistes-hocket-vers-simultaneite | c50f5e3236703d9dfe72035ad6afdb1dd3298427 | 64 | 8 | 1 |
| deux-interpretes-ou-un-meme-motif | 4e06e836198cd0ee78e963e1664aa93ff7d51766 | 64 | 8 | 1 |
| trois-surfaces-simultanees-affectation | 6eeb14c51dca9b2c9413e2a1d3feaeb54f0ffec8 | 96 | 8 | 1 |
| caisse-noteoff-court-long-reverberation-inconnue | 483d07b84e6a2fbc94004a63c17adb967b3ff3b0 | 32 | 8 | 1 |
| triangle-gm80-81-memes-frappes | e0cc6f3a7e0656c6264d8dcf58d160b9b35d53f3 | 32 | 8 | 1 |
| vibraphone-cc64-noteoffs-invariants | e12135d0505ef8c4dd81365868cb30c65287266b | 24 | 0 | 5 CC64 |
| MIT 21M-351/solo-caisse-vers-vibraphone-fenetre-changement | e4d57c7b5013578b5154076e43714d337468f20d | 30 | 4 | 0 |
| Total | | 342 | 44 | 10 |

## Ce que les comparaisons établissent

- Hocket-like : 32 attaques par bloc de quatre mesures, mêmes quantités GM75 et GM76, mais 32 dates distinctes puis 16. Les deux attaques deviennent coïncidentes, sans nouvelle frappe par instrument. Pas de genre ou effet perceptif certifié.
- Deux interprètes ou un : 32 attaques par bloc, 32 dates, mêmes touches, vélocités et durées de commande; 16 groupes changent d'affectation de piste. Les titres des pistes ne sont pas utilisés pour déduire les personnes.
- Trois surfaces : 48 attaques par bloc à 16 dates, mêmes numéros, dates, vélocités, gates; 32 groupes changent d'affectation de piste. Sous configuration déclarée piste 1/2/3 → P1/P2/P3, surface gm_key, max_actions 2 pour chacun, 16 dépassements dans le premier bloc et aucun dans le deuxième. Cette hypothèse une attaque = une action ne prouve pas l'impossibilité d'un dispositif spécial; elle identifie les notes qui dépassent le budget déclaré. Aucune attaque non assignée.
- Triangle : 16 attaques par bloc aux mêmes dates/vélocités, GM81 puis GM80; changement de touche nominale, pas preuve de la manière d'étouffer.
- Caisse claire : 16 attaques par bloc identiques quant à touche, date, vélocité et affectation; gates 45 puis 380 ticks. Aucune conclusion sur les longueurs du son.
- Vibraphone : cinq comparaisons glissantes de quatre mesures, huit attaques identiques et mêmes gates par bloc mais commandes CC64 différentes. Les deux comparaisons A→B et B→C sont parmi ces cinq fenêtres; les trois fenêtres décalées ne sont pas de nouvelles sections établies.

## MIT : fenêtre de changement de poste

Affectation déclarée des pistes 1 canal 9 et 2 canal 0 à un seul P1, surfaces snare et vibraphone. Budget hypothétique de deux actions; minimum snare→vibraphone de 960 ticks (choisi pour illustrer la comparaison, non une règle instrumentale ni une exigence du MIT). Aucun événement non assigné.

| Transition | Dernière attaque → suivante | Délai entre attaques | Délai depuis le relâchement littéral | Confrontation au seuil |
|---|---|---:|---:|---|
| Caisse → vibraphone A | 3360 → 3840 | 480 | 430 | inférieur |
| Vibraphone → caisse | 7200 → 7680 | 480 | 402 | aucun seuil fourni |
| Caisse → vibraphone B | 11040 → 12480 | 1440 | 1390 | non inférieur |

La deuxième version ajoute 960 ticks entre attaques (deux noires), sans inventer une durée de résonance. La configuration ne simule pas le déplacement ou les mains; une absence de dépassement ne suffit pas à établir la jouabilité.

Le détecteur et la configuration sont intégrés au parcours MIDI; le parcours général avec compilation exhaustive et les suites de tests ne sont pas exécutés. Le noyau commun peut évaluer une réalisation analytique ou, ultérieurement, un arrangement envisagé. Aucun nouveau morceau, modification de cours ou CI.
