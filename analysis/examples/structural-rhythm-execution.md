# Préparations contrastées et récurrences supra-métriques — deux parcours

2 décembre 2026. Deux MIDI pédagogiques existants récupérés du dépôt, décodés et empreintes Git SHA-1 vérifiées dans l'environnement du connecteur. Extraction des notes appariées, signatures, tempo et fin de piste ; transfert compact des événements par mesure vers Python, avec SHA-1 du flux vérifié aux deux extrémités. Identifiants locaux de notes, non identiques à ceux de la CLI. Exécution des trois fonctions `measure_sequences`, `preparation_contrasts`, `recurring_measure_profiles` du module Python (blob `1446e8654f7876b70c312c916177e21d56ee2232`). L'adaptateur de la CLI réutilise measure_grid et gate_evidence_available ; l'exécution de bout en bout reste non vérifiée. Aucun marqueur textuel ni titre de piste utilisé par les fonctions.

## OMPRD-386 : une arrivée, trois préparations

Fichier `docs/courses/berklee-online/OMPRD-386/fills-meme-arrivee-trois-versions.mid`, blob `fb408642f0afca9f83b9c31eb30147421af5e20d`, flux transféré `22895f2a16c69df9101f263af8d52667267b4397`. 294 attaques, 24 mesures 4/4, PPQ 480, 576923 µs/noire. Aucun appariement ambigu dans l'extraction.

Un seul groupe de contrastes de préparation : trois occurrences, mesures 5, 13 et 21. Les deux premières mesures de la continuation sont identiques quant aux dates, touches, vélocités et couches. La préparation précédente diffère :

| Arrivée | Attaques par demi-mesure | Dates distinctes par demi-mesure | Dernière attaque avant arrivée | Intervalle sans touche active |
|---|---|---|---:|---:|
| M5 | 6 / 6 | 4 / 4 | 240 ticks | 188 ticks |
| M13 | 6 / 9 | 4 / 8 | 120 ticks | 73 ticks |
| M21 | 8 / 4 | 8 / 4 | 600 ticks | 556 ticks |

Le dernier cas ne se distingue pas par le total des attaques (12, comme la première préparation), mais par leur répartition puis l'inactivité des touches d'environ 0,668 s. Le second augmente la densité de la seconde moitié. Les trois arrivées ont la même continuation sous le contrat de deux mesures ; le cours documente une invariance de quatre mesures, que ce mécanisme ne vérifie pas entièrement. Pas d'inférence de silence acoustique ni de qualité du fill. Aucun candidat de période supra-métrique dans ce fichier.

## OCOMP-485 : trois mesures ou quatre

Fichier `docs/courses/berklee-online/OCOMP-485/trois-mesures-ou-quatre.mid`, blob `5c1f5c5556aa374785f3b24c57baa62d68cabf09`, flux `2b3252df7041b476dd132197e8bbbc1c58637df7`. 423 attaques, 84 mesures 3/4, PPQ 480, 333333 µs/noire. Étude pédagogique, pas la symphonie de Beethoven. Quatre séparations sans attaque d'ensemble (M21,42,63,84).

16 récurrences supra-métriques au total. Piste 3/canal 2 (timbales d'après la source) : période 4 à M1,5,9,13,17, puis période 3 à M26,29,32,35,38 ; autres séries de trois mesures M48,51,54,57 et M69,72,75,78. Piste 5/canal 4 : périodes de quatre mesures M1,5,9,13,17 ; M22,26,30,34,38 ; M43,47,51,55,59 ; M64,68,72,76,80. Piste 4/canal 3 : deux profils de dates distincts par segment, tous à période 4. Pistes 1 et 2 ne donnent aucune série de période 2–4 car leurs profils reviennent chaque mesure active. Le moteur ne confond donc pas une récurrence à trois mesures avec une disparition du cadre à quatre. Quatre autres groupes de contrastes de préparation sont produits sur ce témoin ; ils décrivent des égalités littérales de deux mesures, non des fills ni des fonctions formelles établies.

## Sources et suite

[OMPRD-386](../../docs/courses/berklee-online/OMPRD-386.md), PR-2 et apprentissage C ; [OCOMP-485](../../docs/courses/berklee-online/OCOMP-485.md), « Trois mesures ou quatre ». Les opérateurs sont utilisables pour évaluer un projet de préparation ou une récurrence proposée, sans les prescrire. Restent à approfondir : variantes de continuation, arrivées sans récurrence exacte, profils accentuels et harmoniques, périodes irrégulières, saillance perceptive, articulation agogique et œuvres complètes. Aucune suite de tests, aucune CI ni aucun corpus modifié.
