# Projeter un spectre mesuré vers des grilles et des interactions conditionnelles

## Entrée existante et provenance

MUS-3322X, « Deux lectures du même signal », tableau de dix pics de clarinette en si bémol, la3 entendu, nuance ff, University of Iowa. Fréquences arrondies au hertz: 220,440,659,879,1099,1319,1539,1759,1978,2198; niveaux relatifs à H1 en dB: 0,-35,-0.9,-32.3,-3.4,-26.2,-14.9,-17,-24.7,-30.5. Le tableau est une mesure antérieure sur le canal gauche, 1,35–1,85 s. Ce passage n'a pas été redécodé ni écouté; le modèle est exécuté sur les valeurs documentées et leur précision limitée. La synthèse pédagogique d'attaque déjà présente n'est pas générée à nouveau.

Sources de transfert: CM-312 Q1 et « Du spectre mesuré à l'écriture »; OCWPR-366 « Doublure, fusion et masquage à l'écoute ». Compléments de modélisation externes (pas contenus universitaires attribués): [Sethares 1993, Local Consonance and the Relationship Between Timbre and Scale](https://sethares.engr.wisc.edu/papers/consance.html), [Harrison et Pearce 2020, Simultaneous Consonance in Music Perception and Composition](https://pmc.ncbi.nlm.nih.gov/articles/PMC7032667/), [Glasberg et Moore 1990, formule ERB telle que reproduite dans la littérature](https://www.amtoolbox.org/amt-1.6.0/doc/common/f2erb.php), [paramètres du noyau dans la littérature](https://pmc.ncbi.nlm.nih.gov/articles/PMC3188968/). Aucun code externe repris.

## Exécution Python

Blob du noyau exécuté spectral_pitch.py bf1c05924969a1c20c694ba76333063cc7b58d3e, vérifié par git hash-object. Conversion amplitude = 10^(dB/20). Référence A4 = 440 Hz; fondamentales cible 220; 12,24,36,72 divisions égales. Les résidus sont signés, en cents depuis le degré le plus proche.

| Rang | Fréquence | 12 | 24 | 36 | 72 |
|---|---:|---:|---:|---:|---:|
| 3 |659|-0,670|-0,670|-0,670|-0,670|
| 5 |1099|-15,261|-15,261|-15,261|+1,406|
| 7 |1539|-32,299|+17,701|+1,035|+1,035|
| 9 |1978|+2,160|+2,160|+2,160|+2,160|

Une division plus fine rapproche certains pics, mais l'alignement mathématique n'est pas un choix de tempérament ni une preuve de hauteur perçue indépendante. En particulier H7 de cette table n'est pas une note jouée à côté du la3.

## Interaction du spectre avec une copie transposée

Le noyau calcule pour chaque paire d'amplitudes a,b et de fréquences f<=g: x=0,24*(g-f)/(0,0207*f+18,96), contribution a*b*(exp(-3,5*x)-exp(-5,75*x)). Choix explicite de pondération produit. Distance ERB-rate distincte, formule 21,4 log10(1+0,00437 f), domaine indicatif 100–10000 Hz. Pas de transformation en jugement d'écoute. Somme entre deux spectres (100 paires), pas somme des contributions internes. Transposition uniforme de toutes les fréquences de la copie, mêmes amplitudes; cette hypothèse ne reproduit pas le changement réel du timbre d'un instrument.

241 offsets de 0 à 1200 cents, pas 5 cents. Minima intérieurs de la grille: 500 (0,09555), 585 (0,06570), 815 (0,12757), 885 (0,03237). Valeurs à 0: 0,003415; 100: 0,388925; 400: 0,130620; 700: 0,091541; 1200: 0,013877. Le spectre comporte des partiels arrondis, non des multiples exacts; même la copie à l'unisson possède des interactions entre rangs différents. Ce sont des minima discrets du modèle et pas des intervalles prescrits.

| Transposition commune du modèle | 100 cents | 400 cents | 700 cents |
|---|---:|---:|---:|
| -1200 | 0,371011 | 0,261530 | 0,213082 |
| 0 | 0,388925 | 0,130620 | 0,091541 |
| +1200 | 0,363897 | 0,048926 | 0,044934 |

Le même intervalle nominal peut donc changer de valeur dans le modèle selon le registre. Cette relation est réutilisable dans les deux directions (évaluer une réalisation ou des paramètres proposés), sans transformer un indice conditionnel en consonance harmonique, préférence ou règle stylistique. Le JSON local a été sérialisé strictement (nombres finis). Le noyau a été exécuté sur les données documentées; le nouveau raccord audio et la CLI générale ne sont pas exécutés ici. Aucun test, CI, changement de cours ou génération audio/composition.
