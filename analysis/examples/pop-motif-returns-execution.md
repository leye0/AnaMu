# Retours motiviques dans quatre transcriptions Billboard (2020–2024)

## Corpus et limites d'accès

Le corpus interne décrit dans `corpus/pop/README.md` contient 1 331 candidats MIDI/paroles, dont 440 titres associés au Top 10 et 292 au Top 5. L'archive privée `AnaMu-pop-lot-01.zip` n'était pas disponible dans l'environnement d'exécution ; les requêtes vers Hugging Face échouaient à la résolution DNS. Aucun fichier de ce corpus n'a donc été analysé ni modifié ici.

Le corpus alternatif [BiMMuDa](https://github.com/madelinehamilton/BiMMuDa/tree/d9b2222f723432ab1b6474cf059d9c9c1e1f73fe), révision `d9b2222f723432ab1b6474cf059d9c9c1e1f73fe`, fournit des transcriptions de mélodies principales complètes et des sections annotées. Les années et rangs ci-dessous sont ceux du classement annuel dans les métadonnées, pas nécessairement ceux de la sortie originale. Les fichiers sont des transcriptions mélodiques, non des arrangements multipistes ni des enregistrements originaux. Aucun fichier musical ou contenu de paroles externe n'est republié dans AnaMu.

| Titre | Artiste | Année, rang | Style (métadonnées) | Fichier complet, relatif à bimmuda_dataset/ | Blob Git SHA-1 |
|---|---|---|---|---|---|
| Blinding Lights | The Weeknd | 2020, 1 | Electropop, synthwave, synth-pop | 2020/1/2020_01_full.mid | 42482d06c9fcb5725645603fc7ba9828820486ac |
| Last Night | Morgan Wallen | 2023, 1 | Country, pop, hick hop | 2023/1/2023_01_full.mid | f50a6f2686d6a5050322ea520527aeb9a213a6df |
| Lose Control | Teddy Swims | 2024, 1 | Rock, funk-soul | 2024/1/2024_01_full.mid | 43a3d2044dd8f6eedda2b7c668d42eb5312c2383 |
| A Bar Song (Tipsy) | Shaboozey | 2024, 2 | Country rap | 2024/2/2024_02_full.mid | 9d224f1d705daa2d67873efd175e2e77bacd8b96 |

Métadonnées : `metadata/bimmuda_per_song_metadata.csv` (blob `629a3c871e01c3019af543c6a35c0b4f8824febb`) et `metadata/bimmuda_per_melody_metadata.csv` (blob `5248e4bc7f516ac154243e844f05b95c48e66af4`). Les huit fichiers MIDI complets/sections ont été récupérés individuellement, les blobs recalculés et vérifiés avant lecture.

## Nouveau mécanisme : retours de blocs mesurés

La découverte stricte par fragments monophoniques à hauteurs non constantes coupe certains retours pop aux silences prolongés. Elle n'admet pas non plus un motif de récitation sur une hauteur répétée. Le mécanisme complémentaire `motif_metric_returns.metric_returns` compare des blocs complets d'une à 32 mesures, à grille métrique écrite explicite, sur une même ligne source et avec mêmes métrique et durée. Les mesures silencieuses internes restent dans le bloc. Il exige une égalité exacte des attaques relatives à la limite du bloc et des intervalles sous transposition directe ; il n'exige pas de variation de hauteur. Au moins deux occurrences disjointes sont nécessaires. Les rapports distinguent les retours littéraux, transposés, les correspondances de rythme seul, les durées de touches, les notes traversant les limites et les silences internes. Une famille fermée n'est pas contenue dans une extension commune ayant les mêmes occurrences ; un retour séparé a un intervalle strictement positif entre occurrences. Les familles strictes sont jointes par identifiants exacts des notes si disponibles, sans relancer la découverte. La couverture est l'union des attaques dans les blocs fermés à retour séparé, et non une mesure de qualité perceptive.

Le détecteur indépendant `motif_metric_context` utilise `formal_observations(..., include_partial=True)`, exclut les mesures partielles, refuse les appariements ambigus et ne traverse pas de changement de métrique. Il est relié au registre par `motif.measured_block_returns`. Budgets : 25 000 fenêtres, 30 000 appartenances et 8 000 familles ; blocage explicite, sans transformer une recherche incomplète en résultat négatif. L'observation ne prétend pas déterminer la fonction de refrain, ni inférer la métrique ou l'harmonie.

## Exécution réelle

Lecteur natif `midi_io.py` blob `7aa93f64995d5b80156998184184f7957531df99`, fournisseurs `formal_observations.py` `35964e794efd2f427e5115df4c6aa228b025523f` et `formal_relations.py` `d4f51de1df8e3225fc5c19e511558e90a7cae44e`, nouveaux retours `motif_metric_returns.py` `a8ae0367659c7bb0a82a96ebf7f3537dbc0b20a4`. Noyaux préexistants exécutés : découverte `d9b32e38fb36db2c53af88082f39588b13bfe57a`, passerelles `b3ed0de0e1e91236a72652773228279bfa6605c3`, variantes éparses `0c676503d5d16e7fc1b125cae635d3ffca796b45`, réseau `28675d7b7f50bbfb0284049152de71e591d1a650`. Les fonctions natives du détecteur (`finding`, `monophonic_source_lines`, `motif_family_context`, `motif_metric_context`) ont été extraites sans modification dans un lanceur local avec les modules correspondants ; un shim fournit uniquement `knowledge.sha256` au lecteur. Cinq observations sérialisées en JSON strict par morceau, PPQ 480, aucun avertissement du lecteur ni blocage des recherches considérées. Le compilateur global de connaissances, la CLI et l'ensemble de `run_detectors` n'ont pas été exécutés. Les annotations de sections n'ont pas été fournies aux détecteurs.

| Titre | Attaques | Familles strictes / fermées | Variantes éparses | Chemins 2 sauts / chronologiques | Familles métriques | Fermées à retour séparé | Couverture (attaques) |
|---|---:|---:|---:|---:|---:|---:|---:|
| Blinding Lights | 296 | 243 / 18 | 0 | 0 / 0 | 595 | 12 | 272/296 |
| Last Night | 429 | 910 / 31 | 13 | 0 / 0 | 164 | 5 | 417/429 |
| Lose Control | 462 | 264 / 45 | 45 | 17 / 13 | 55 | 12 | 232/462 |
| A Bar Song (Tipsy) | 504 | 527 / 37 | 102 | 31 / 31 | 72 | 8 | 356/504 |

Les 1 944 familles strictes et 886 familles métriques sont des familles calculées (souvent emboîtées), pas autant de thèmes musicaux indépendants. 48 chemins vérifiés dont 44 chronologiques montrent que le réseau de transformations se transfère aussi à la pop, sans inférer de filiation causale.

### Plus grands blocs séparés découverts

| Titre | Mesures | Attaques par occurrence | Deux spans (ticks) | Silences prolongés internes par occurrence | Durées de touches égales |
|---|---:|---:|---|---:|---|
| Blinding Lights | 32 | 98 | 51840–113280 ; 128640–190080 | 11 | oui |
| Last Night | 16 | 123 | 23040–53760 ; 61440–92160 | 8 | oui |
| Lose Control | 8 (6/8) | 38 | 25920–37440 ; 72000–83520 | 5 | non |
| A Bar Song (Tipsy) | 12 | 117 | 24000–47040 ; 54720–77760 | 9 | oui |

Le bloc de 32 mesures atteint le plafond : son extension éventuelle n'est pas établie. La transcription de Shaboozey comporte des changements 2/4–4/4 : seuls les deux segments complets 4/4 contenant des attaques sont comparés ici. Les régions silencieuses 2/4 ne sont pas transformées en motifs. Dans Lose Control, une famille d'une mesure de six attaques à hauteur constante apparaît sept fois littéralement ; la même grille rythmique apparaît quatorze fois au total. L'identité rythmique seule n'implique donc pas l'identité mélodique. Le réseau y trouve également un chemin à six appuis communs, sur les spans 35040–36947, 46080–47987 et 80880–82787 ; sa transformation composée est l'identité relative sur ces appuis, malgré des changements du matériau intérieur.

## Confrontation indépendante aux refrains annotés

Les sections ci-dessous ont été lues après la découverte, par un lecteur MIDI indépendant (mido). On recherche les occurrences exactes de leur séquence relative d'attaques/hauteurs dans la ligne complète, puis on mesure leur intersection avec les blocs fermés à retour séparé. Ce n'est pas une évaluation exhaustive de la détection de refrain : les variantes du refrain, l'interprétation des limites et les paroles ne sont pas validées.

| Titre | Section annotée (relative à bimmuda_dataset/) | Blob Git | Attaques | Occurrences exactes (ticks) | Résultat |
|---|---|---|---:|---|---|
| Blinding Lights | 2020/1/2020_01_3.mid | dea8d40ac1c34408245abc8b658a98e668fdf746 | 40 | 84480, 161280 | Les deux sont entièrement incluses dans le même retour de 32 mesures. |
| Last Night | 2023/1/2023_01_1.mid | 4591e833cf102d88c8e8dc5b258e2842764c28db | 70 | 37680 | 67/70 dans le meilleur bloc ; 70/70 dans l'union des blocs séparés. |
| Lose Control | 2024/1/2024_01_2.mid | 05764490246a751ea499d250797e8dc3aca06c33 | 82 | 26640 | 38/82 dans le meilleur bloc ; 75/82 dans l'union. |
| A Bar Song (Tipsy) | 2024/2/2024_02_3.mid | 2eac177f3fd266f940bae41b0cb24fbb5a8bec5a | 69 | 31920, 62640 | Les deux sont entièrement incluses dans le même retour de 12 mesures. |

Les deux premières et dernières occurrences exactes ne prouvent pas que toutes les reprises annotées sont détectées. Les blocs peuvent inclure plus que le refrain. Le cas Lose Control donne un chantier concret : faire correspondre des reprises de sections avec transformations locales, sans imposer une segmentation fixe.

## Suite

Élargir à davantage de titres et d'années, mélodies avec reprises variées, arrangements multipistes (dont le corpus interne lorsque l'archive privée sera accessible), et répertoires non pop. Croiser les retours motiviques avec rythme, basses et fonctions harmoniques quand ces informations sont réellement présentes. Les résultats ci-dessus n'autorisent aucune inférence sur les enregistrements audio, la production sonore ou les intentions des artistes.
