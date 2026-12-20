# Proximité directionnelle : doublure et répartition des rôles

## Exécution effective et limites
Deux MIDI existants, intégralement récupérés et contrôlés par git hash-object :
- OCWPR-366/exemple.mid : 9747c4bc404c3adcf9c82325c0dd89aaf2cfd416, SHA-256 766176735d5da74c4c61b65be74e6c4e1ceee5c84bfd9e5aee0a0c7a7b6ee7de, 120 attaques, PPQ 480, 96 sélectionnées (pistes/canaux 1/0 et 2/1, violoncelle exclu).
- AR-201/grille-voicing-jazz.mid : 5a549ee5fd57178a96ec76b8b88ae3b376b0535b, SHA-256 ee72fc8dfefbfc8ce9ed649cce01587f8bed459c813c3dd6c6c81e44f4770e23, 136 attaques, PPQ 480, 104 sélectionnées (basse exclue).

Le nouveau module layer_exposure.py (blob local 7adbcc762f07a126931f07e138ff9ed4defe6a79) a été exécuté en Python sur les événements lus avec mido dans les deux MIDI. Le petit lecteur local reproduit les identifiants piste/événement et l'appariement FIFO des gates, sans prétendre être le fichier midi_io.py intégral. Les primitives existantes positive, erb_rate, active_frames et la réalisation fréquentielle sont reproduites localement ; pas de compilation du corpus. Les rapports des cinq configurations de chaque entrée sont sérialisés en JSON strict. Le raccord à spectral-voicing et analyse est ajouté dans ce lot mais pas encore exécuté sur l'intégralité du moteur. Aucun audio généré, aucune écoute, aucun test ni CI.

## Contrat
Profil commun issu des dix pics du tableau MUS-3322X (cf. spectral-grid-roughness-execution.md), amplitudes 10^(dB/20), référence A4=440, fréquences transposées proportionnellement à la touche. Hypothèses : full (profil identique, gains 1) ; quiet (gain 0,1 seulement sur flûte ou piano) ; H1 (fondamentale seule sur cette couche, gain 1) ; narrow et wide (full, voisinage 0,5 ou 2 unités ERB-rate au lieu de 1). Les trois premiers scénarios sont dans les configurations JSON jointes ; pour les deux derniers, changer near_erb_distance et retenir full. Pas de lookup instrument.

Pour une composante cible de masse p=amplitude² dans le domaine 100–10000 Hz, q est la somme des masses des composantes du concurrent dans le voisinage ERB-rate déclaré. Couverture = somme des p ayant q positif / somme des p. Indice local = somme de p·q/(p+q) / somme des p. Les deux sont pondérés par durée de touche (ticks), avec les instants cible seule à zéro. Les composantes hors domaine, cible absente, cible sans masse positive dans le domaine et preuve bloquée ne deviennent pas une preuve négative. Ce modèle directionnel ne mesure pas une énergie acoustique, une sonie, un seuil de masquage ou une probabilité de détection. La même composante concurrente peut être réutilisée dans plusieurs voisinages. Les autres couches ne sont pas incluses dans un couple ; on n'additionne pas ces indices.

## Doublure puis changement de contour
Trois blocs de 7680 ticks, 6600 ticks coactifs et mesurables pour chacune des deux directions dans chacun. A et retour A ont 16 coattaques à l'octave (+12 de clarinette vers flûte), B a 16 coattaques mais neuf intervalles différents (+7 à +17 sans +12). La simultanéité seule ne départage pas la doublure et le contour distinct.

| Hypothèse | A clarinette cible couverture / indice | A flûte cible couverture / indice | B clarinette cible couverture / indice | B flûte cible couverture / indice |
|---|---:|---:|---:|---:|
| full | 0,011819 / 0,003322 | 0,974680 / 0,003316 | 0,388070 / 0,101494 | 0,630735 / 0,101037 |
| quiet | 0,011819 / 0,002086 | 0,974680 / 0,187913 | 0,388070 / 0,005754 | 0,630735 / 0,457035 |
| H1 | 0,000136 / 0,000136 | 1,000000 / 0,000316 | 0,043173 / 0,023832 | 0,404545 / 0,055524 |
| narrow | 0,010365 / 0,001878 | 0,974680 / 0,001878 | 0,184077 / 0,047778 | 0,384525 / 0,047737 |
| wide | 0,221899 / 0,150233 | 0,975710 / 0,142202 | 0,516807 / 0,151908 | 0,907664 / 0,151492 |

Retour A : mêmes valeurs qu'A à six décimales, dans les cinq hypothèses. L'asymétrie géométrique ne signifie pas une grande concurrence énergétique : à l'octave, la fondamentale de la couche haute est proche de H2 de la couche basse, faible dans le profil documenté (-35 dB). Dans quiet, la couverture ne change pas (mêmes fréquences, masses positives), mais les deux indices évoluent en sens opposés. Le modèle à voisinage large atténue fortement le contraste d'indice A/B : aucune conclusion de séparation perceptive ne découle de l'un des indices pris seul.

## Redistribution jazz
Deux blocs de 7680 ticks. Cible sax ténor (2/1) : 5920 ticks actifs dans chacun ; piano (3/2) coactif avec lui 5680 en A et 290 en B ; trompette 1 (5/4) coactive 290 en A et 5680 en B. Les rôles sont ceux documentés dans AR-201, pas inférés du programme GM. Sous profil commun :

| Couple (cible puis concurrent) | Couverture A / B | Indice A / B |
|---|---:|---:|
| Sax / piano | 0,959332 / 0,048983 | 0,538881 / 0,024032 |
| Piano / sax | 0,499203 / 0,180679 | 0,187334 / 0,051846 |
| Sax / trompette 1 | 0,029925 / 0,764741 | 0,012783 / 0,190140 |
| Trompette 1 / sax | 0,196101 / 0,510343 | 0,065362 / 0,152798 |

La redistribution de la même matière vers les cuivres modifie l'exposition conditionnelle de la ligne du sax selon les couples. Avec piano quiet, sax/piano A passe à 0,014115 d'indice et piano/sax A à 0,369887 ; sax/trompette reste identique puisque le piano n'est pas dans ce couple. L'ablation H1 change aussi la couverture sax/piano A à 0,395867. Le contraste directionnel reste visible à 0,5 et 2 unités ERB-rate, mais les amplitudes d'indice varient. Cette relation combine coactivité, rôles écrits et profils, sans prétendre que la grille B sonne moins masquée ou préférer un arrangement.

## Réemploi
Une intention de préserver un premier plan peut déclarer une cible et comparer des registres, réaffectations et gains envisagés avec le même évaluateur, en contrôlant aussi harmonie et continuité des lignes. Aucune création de morceau ni choix de rendu automatisé. Les observations perceptives de MUS-3321 et OCWPR-366 demandent encore de vraies captations et des jugements d'écoute. Les configurations ne constituent pas une validation de ces jugements.

## Exécution du parcours spectral intégré après publication

Le lecteur MIDI exact `midi_io.py` (blob 7aa93f64995d5b80156998184184f7957531df99), `spectral_pitch.py` (bf1c05924969a1c20c694ba76333063cc7b58d3e), `spectral_voicing.py` (12bab3812b85c9e0583d53bb23aa856af9105ab1) et `layer_exposure.py` (7adbcc762f07a126931f07e138ff9ed4defe6a79) ont été reproduits localement et contrôlés par git hash-object. Seul `knowledge.sha256` est fourni par un petit adaptateur local qui refuse explicitement la compilation du corpus. Les deux configurations JSON publiées (8c55f2b077ada2d9051114505578ca9e91b45cf9 et 05b100f823036d7ffef575bf6fb560681735d09c) sont aussi vérifiées par empreinte. Le vrai lecteur a lu 120 et 136 attaques sans avertissement. Le vrai `analyze_spectral_voicing` a exécuté les trois scénarios déclarés puis les deux variations de seuil par entrée : six rapports JSON stricts (927410, 326059, 424061, 3846971, 1295574 et 1474318 octets). Les 70 synthèses directionnelles retrouvent les chiffres précédents à six décimales ; l'interaction spectrale et l'exposition directionnelle sont calculées conjointement. Ce n'est ni une exécution de la CLI entière ni une compilation complète de `analyse`.
