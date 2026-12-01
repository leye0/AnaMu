# Collections, ordre et transformations — premières exécutions post-tonales

Les fiches [MUTH-350](../../docs/courses/mcgill/MUTH-350.md), [OCOMP-367](../../docs/courses/berklee-online/OCOMP-367.md), [OCOMP-485](../../docs/courses/berklee-online/OCOMP-485.md), [CM-311](../../docs/courses/berklee/CM-311.md), [CP-350](../../docs/courses/berklee/CP-350.md) et [MTE-1403](../../docs/courses/udem/MTE-1403.md) distinguent collections, ordre, transformations, contexte et paramètres indépendants. Les sources de section et les comparateurs demeurent distincts.

Les six MIDI préexistants ci-dessous ont été récupérés par le connecteur, leurs blobs Git recalculés et les fichiers lus avec `read_midi` du dépôt (blob `7aa93f64995d5b80156998184184f7957531df99`, Mido; le seul import de `knowledge` nécessaire ici est sa fonction SHA-256 reproduite localement). Les modules Python du noyau et des observations ont été exécutés sur les événements réels et les rapports sérialisés localement. Profil GM1 déclaré. La reconstruction locale a utilisé le sélecteur de lignes monophoniques existant et un adaptateur de tranches reproduisant le balayage demi-ouvert de `sonority_candidates`/`pitched_segments`. Le parcours global `run_detectors`, la CLI complète et la compilation de toutes les connaissances n'ont pas été exécutés; pas de suites de tests ni de modification de CI.

| Entrée existante | Attaques | Relations de collections de mesures | Appartenances de mesure | Comparaisons de douze attaques | Descriptions verticales / relations |
|---|---:|---:|---:|---:|---:|
| MUTH-350/exemple.mid | 16 | 3 | 0 | 0 | 0 / 0 |
| CP-350/exemple.mid | 48 | 8 | 0 | 0 | 12 / 6 |
| OCOMP-485/serie-ou-agregat.mid | 48 | 10 | 0 | 5 | 0 / 0 |
| CM-311/exemple.mid | 36 | 3 | 0 | 1 | 0 / 0 |
| MTE-1403/exemple.mid | 40 | 6 | 0 | 0 | 0 / 0 |
| OCOMP-367/retours-decales.mid | 120 | 11 | 12 | bloqué | bloqué |

## Ordre différent, mêmes ensembles

OCOMP-485 : deux lignes ont douze classes distinctes aux débuts des blocs A (tick 0) et B (tick 5760). Les deux fenêtres sont sélectionnées par première attaque de chaque mesure explicite, sans annotations de rangées injectées. A vérifie T6 : douze différences de rang égales à 6. Dans B, les différences aux rangs 6 et 7 deviennent respectivement 1 et 11, les dix autres restent 6. Aucune des quatre familles T/I/R/RI ne convient au deuxième bloc. Les fenêtres glissées aux mesures 2 et 3 restent des alternatives, pas des rangées supplémentaires établies (T6 à m.2, aucun opérateur à m.3). La clarinette répète exactement ses douze classes dans le même ordre (T0) entre les deux blocs. CM-311 : la flûte possède deux fenêtres disjointes de douze attaques en relation T2, de tick 0 à 6216; le début du deuxième ordre ne doit pas être forcé à une barre de mesure.

MUTH-350 : les trois premières mesures de la ligne mélodique donnent {0,1,4} → {2,3,6} → {4,5,8}, deux T2 ordonnés et non seulement des ensembles égaux modulo transposition. L'extension de la grille à la portion finale permet d'observer aussi la dernière mesure réelle, sans inventer une durée complète. CP-350 : les cellules réparties sur trois canaux présentent des équivalences T2 même lorsque certaines coupes par mesure ne coïncident pas avec la cellule entière. Dans la texture, douze tranches à trois classes sont décrites; six successions donnent des inversions exactes de collections, dont {3,7,8} → {6,7,11}, I2, sur ticks 2400–3278. L'opérateur vertical ne prouve pas une inversion mélodique des voix. Les silences inter-tranches sont mesurés et ne sont jamais remplis.

## Collections et indépendance des paramètres

OCOMP-367 : 120 attaques, 12 avertissements d'empilement d'une même touche. La route d'attaques localise exactement les quatre mesures initiales par tons, les deux mesures pentatoniques (5–6), le retour par tons dès m.7 et les six mesures par tons finales; m.7 est à tick 5760, m.9 à 7680. La collection {0,2,4,6,8,10} et la pentatonique {1,3,6,8,10} partagent {6,8,10}. La première admet douze auto-transformations T/I, la seconde deux; le calcul ne désigne aucun axe saillant ni centre. L'ancien dessin initial n'est pas réputé revenir avec la collection. Les observations de durées et sonorités du nouveau détecteur sont bloquées par contrat pour ce fichier; les attaques ne le sont pas.

MTE-1403 : le registre supérieur donne cinq classes {2,4,5,7,9} dans chacune des quatre mesures. L'égalité des ensembles ne démontre pas à elle seule un centre dorien, ni une relation ordonnée entre toutes les mesures. Les deux couches sont conservées.

## Provenance et portée

Blobs des MIDI, dans l'ordre du tableau : `965148d637339852a35728a7fb206bff3631f6ab`, `44963f3d1cfd84cec99b393028b1d1c67383dda8`, `d51108e2f174b31b00732c62e929665a887210cf`, `da70f9b783d91fe4ea6201d08aaf3d6190d3b945`, `b0ad78303ebc8e0a3da3294dc236caad97326c7a`, `0e9758a70a7515d9b6da0010cb777ef633db0555`. Blobs des modules exécutés : `pitch_class_relations.py` `729ce097be74d4d6bf6b7d8c8065a71d0ecb47bf`, `posttonal_observations.py` `124febf57fe53f67b29501dcc027c8e264353be0`, `formal_observations.py` `35964e794efd2f427e5115df4c6aa228b025523f`, `formal_relations.py` `d4f51de1df8e3225fc5c19e511558e90a7cae44e`. Noyau mélodique antérieur `00dd0e35bd61ec9d2bd28169dfb6b12569c0bf35`.

Les opérations T/I/R/RI, classes, vecteurs et symétries sont utilisables directement pour évaluer des choix de composition; seule la stratégie de sélection des fenêtres appartient à l'analyse. La segmentation explicite par mesures ou par fenêtres de douze attaques reste une hypothèse de recherche. Les études n'établissent ni une validation indépendante des relations Z ou des collections octatoniques sur un répertoire réel, ni le traitement du sérialisme polyphonique à ordre partiel, de la microtonalité, de l'écoute ou du timbre. La composition de production demeure fermée.
