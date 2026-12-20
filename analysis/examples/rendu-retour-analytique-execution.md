# Analyser un rendu et comparer une variante explicite (chantier 6)

## Source et périmètre réel

Midi de partition du corpus opéra `corpus/opera/items/mutopia-249-MF4-ArieScore-1/score.mid` (SHA-256 `67c4d8cb7350a40edb8d736940c1b6afcc081eb413f8a084b1b2f20c919f2c24`, vérifié contre l'empreinte attendue), importé par `import_and_analyse` (profil gm1) ; piste vocale track 8 extraite (144 événements, horloge `score-qn`, carte de tempo déclarée `meta_unmapped.tempos` : 833333 µs/noire), document courant reconstruit à document_id suffixé `#track8-vocal`.

Deux rendus bornés du même document par `render_document_wav` : base `triangle`, variante explicite `saw` (seul paramètre de rendu modifié, déclaré). Les deux fichiers (100,500 s, 44 100 Hz stéréo, 144/144 événements rendus, aucun refus) sont mesurés par `analyze_audio` et comparés en fenêtres appariées via `analyse_rendu` (`analysis/anamu_analysis/realization/feedback.py`). Chaque mesure est reliée à l'empreinte SHA-256 du WAV produit et au jeu complet de paramètres du rendu qui l'a produite ; la variante est refusée si les paramètres réellement différents ne correspondent pas exactement à la déclaration.

Fenêtre déclarée : tenue centrale de `track:8:event:11` (pitch 70, noire 5–6, soit [4,166665, 4,999998] s sous la carte déclarée), fenêtre [4,374998, 4,791665] s, fondamentale ciblée 466,163762 Hz (pitch 70 tempéré A440), 8 rangs harmoniques, bandes par défaut d'`analyze_audio`.

## Mesures effectivement obtenues

| Mesure | Base (triangle) | Variante (saw) |
|---|---:|---:|
| RMS de la fenêtre (dBFS) | −8,718687 | −8,715197 |
| H2 relatif à H1 (dB) | −106,956 | −5,841 |
| H3 relatif (dB) | −19,136 | −9,507 |
| H4 relatif (dB) | −107,115 | −12,132 |
| H5 relatif (dB) | −28,095 | −14,047 |
| H6 relatif (dB) | −107,081 | −15,474 |
| H7 relatif (dB) | −33,813 | −16,793 |
| H8 relatif (dB) | −107,120 | −18,129 |

Comparaison appariée (variante candidate, base référence) sur la même fenêtre : RMS candidate/référence +0,003490 dB ; résidu/référence +3,011132 dB ; cosinus non centré 0,000210 ; recouvrement spectral normalisé 0,623354. Rapports de puissance candidate/référence par bande : 0–250 Hz +39,510 dB, 250–500 Hz −2,090 dB, 500–1000 Hz +67,996 dB, 1000–2000 Hz +9,480 dB, 2000–4000 Hz +15,168 dB, 4000–8000 Hz +21,439 dB.

Ces nombres décrivent les deux signaux décodés aux fenêtres déclarées, et rien de plus. Le niveau global est quasi identique (+0,0035 dB) alors que la distribution spectrale diffère fortement — exactement le type de constat que les mesures appariées (`paired_signal_relation`) sont faites pour établir sans verdict d'écoute.

## Contre-cas exécutés

- Déclaration de variante incorrecte (`parametres_modifies=['gain']` alors que seul `waveform` diffère) : `analyse_rendu` lève `ValueError` avec les ensembles déclarés et réels.
- Événement à horloge différente (`autre-horloge` sur `track:8:event:5`) : refusé au rendu et signalé (`champ: clock_id`), 143/144 événements rendus, aucune conversion inventée.

## Limites

Aucune qualité perceptive, sonie, masquage, fusion ni identité ou fidélité instrumentale n'est déduite des mesures : l'oscillateur unique du rendu borné ne prétend représenter aucun instrument réel, et les limites d'`analyze_audio` et du rendu sont conservées dans le retour. Une seule fenêtre de tenue de la piste vocale réelle est comparée ; aucune généralisation à un autre passage n'est établie. Le parcours complet (`analyse` intégrale, compilation du corpus) n'a pas été exécuté.

## Exécution

`python analysis/validation/c06_feedback_native.py` depuis la racine du dépôt (checkout `f0e42f46…`) : 5 étapes `observed`/`refused_explicitly`, statut global `complet`, code de retour 0. Aucune suite de tests ; aucune modification de cours, corpus ou registres.
