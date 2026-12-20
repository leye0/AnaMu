# Dispositions de voix et hypothèses spectrales explicites

## Périmètre réel

Trois MIDI originaux existants, intégralement récupérés via le connecteur et vérifiés par git hash-object. Clonage direct indisponible (DNS). Lecteur midi_io.py exact blob 7aa93f64995d5b80156998184184f7957531df99; seule sa dépendance sha256 de knowledge.py est reproduite localement, identique à la primitive, sans compilation du corpus. Noyaux spectral_pitch.py bf1c05924969a1c20c694ba76333063cc7b58d3e et spectral_voicing.py 6d64a2ec600b57e2627d44cbac3fd5e12a70d992 vérifiés par empreinte et exécutés. Rapports JSON sérialisés strictement. Trois scénarios pour chaque MIDI; aucun audio décodé ou généré dans ce lot.

| Entrée | Blob Git | Attaques | Périmètre | Trames éligibles par scénario |
|---|---|---:|---:|---:|
| AR-201/exemple.mid | 59582fba52f85aefc0cf88e44edb6681bac83cba | 20 | 20 | 4 |
| AR-201/grille-voicing-jazz.mid | 5a549ee5fd57178a96ec76b8b88ae3b376b0535b | 136 | 136 | 120 |
| OCWPR-366/exemple.mid | 9747c4bc404c3adcf9c82325c0dd89aaf2cfd416 | 120 | 96 | 48 |

Le dernier périmètre exclut explicitement les 24 attaques de violoncelle (piste 3/canal 2) pour isoler la relation des deux lignes. Aucun avertissement d'appariement. 276 attaques lues, 252 sélectionnées. PPQ 480. Profil complet de 10 composantes issu du tableau arrondi de MUS-3322X, cf. spectral-grid-roughness-execution.md; ablation H1 seul. Tous gains 1, offset 0, A4=440. Profil homogène = dix composantes pour toutes les couches; fondamental seul = H1 pour toutes; mixte = H1 seulement pour piano (piste 3/canal 2) du jazz ou flûte (piste 2/canal 1) de la doublure, autres couches au profil complet. Aucun profil n'est celui de l'instrument GM auquel il est affecté. La configuration mixte quartale, faute d'une autre couche sélectionnée, est identique à l'homogène. Ces hypothèses sont des manipulations mathématiques et ne font l'objet d'aucun jugement sonore.

## Quartes : structure invariante, registre différent

Les quatre accords de cinq touches, durée 1920 ticks chacun, ont quatre intervalles adjacents de cinq demi-tons. Indice = somme entre notes, sur chaque trame entière, sans contribution interne à une note.

| Touches | Profil homogène | H1 seul |
|---|---:|---:|
| 60 65 70 75 80 | 0,675834 | 0,077947 |
| 62 67 72 77 82 | 0,628985 | 0,058417 |
| 64 69 74 79 84 | 0,588944 | 0,043082 |
| 60 65 70 75 80 | 0,675834 | 0,077947 |

Le retour exact retrouve le même indice. Le changement de registre modifie le modèle sous deux hypothèses différentes, mais pas avec la même amplitude de variation. Les deux profils n'ont pas la même masse de composantes; on ne compare pas directement leurs sommes comme une mesure de niveau sonore.

## Jazz : mêmes hauteurs, autre affectation

Deux blocs de 7680 ticks, 7440 ticks avec au moins deux notes actives et affectées chacun, 240 autres ticks. Les invariants du matériau enregistré sont ceux du comparateur AR-201 et de l'exécution précédente des voicings. Avec affectation homogène ou H1 seul, les deux blocs donnent exactement la même moyenne de somme entre notes sur les ticks éligibles. Avec ablation sur la couche piano seule, les valeurs divergent.

| Scénario | Bloc A | Bloc B | Moyenne pondérée par produits d'amplitudes A / B |
|---|---:|---:|---:|
| Homogène | 1,304075 | 1,304075 | 0,012407 / 0,012407 |
| H1 seul | 0,464619 | 0,464619 | 0,041875 / 0,041875 |
| Mixte | 0,742023 | 1,182658 | 0,018920 / 0,013373 |

Le sens du contraste de la somme mixte est opposé à celui de la moyenne pondérée. Il faut donc conserver la masse de composantes et la normalisation séparées. Le résultat n'établit pas que le piano ou les cuivres réels soient plus rugueux, ni une meilleure affectation. Fichier de configuration fourni sous analysis/examples.

## Doublure : deux lignes à l'octave puis permutation

Trois blocs de 7680 ticks, 6600 ticks éligibles par bloc, deux couches seulement. Les première et troisième régions reprennent la doublure à l'octave; le centre permute les hauteurs de la seconde ligne.

| Scénario | Bloc A | Bloc B | Retour A |
|---|---:|---:|---:|
| Homogène | 0,006443 | 0,067398 | 0,006443 |
| H1 seul | 0,000020 | 0,000257 | 0,000020 |
| Mixte | 0,000187 | 0,013423 | 0,000187 |

Dans ces trois hypothèses particulières, le changement de contour modifie l'indice dans le même sens. Le moteur ne déduit pas une fusion de la doublure ni une séparation de sources du contraste. Les notes et les trois plus grandes contributions de paires de composantes de chaque paire de notes restent localisées.

## Réemploi et limites

Même noyau de relations fréquentielles que pour la mesure de spectre. Les paramètres permettent d'évaluer ultérieurement des configurations proposées, sans créer un deuxième système de théorie. Aucune prescription d'accord, voicing ou timbre, aucune génération. Modèle de clés actives, pas de pédale, bends, phases, évolution d'enveloppe ou sonie. Temps pondérés par ticks, pas secondes; trames manquantes ou denses explicitement bloquées. Le raccord CLI et analyse principale est publié, mais non exécuté intégralement ici. Aucun test ni CI ni modification de cours.
