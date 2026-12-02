# Comparaison de rendus, interaction énergétique et horloge MIDI déclarée

Sources : OCWPR-366, « Doublure, fusion et masquage à l'écoute »; MUS-3322X, « Égaliser le total sans régler la place du thème »; OCOMP-507, Q1. Le cours identifie une maquette originale à clarinette et flûte, flûte atténuée dans B, retirée dans B0 sans changer le gain de clarinette; le violoncelle du MIDI est omis dans les deux. Ne pas confondre ce témoin avec un panel perceptif.

## Exécution réelle et provenance

Le clonage direct reste indisponible (DNS). Les octets [44,3805) des deux MP3 mono 44,1 kHz (trames 0–11, Info incluse, bornes finales exclues) ont été transférés via le connecteur et vérifiés par FNV-1a sur les octets côté connecteur et côté local. Les fichiers complets de 69320 octets n'ont pas été décodés.
- B : b-flute-attenuee.mp3, blob 901b09087707b45df420517ef2083912f668e6b4; fragment FNV-1a c53b9643, SHA-256 92c7b4858cea2f3efecc360280ee782e1f89b729c026652eebd38387ec90f4df.
- B0 : b0-clarinette-seule.mp3, blob 11e0cacf4a4a4c24b8225bfaab8bd064501baf76; fragment FNV-1a 6dc4b9c5, SHA-256 b8079a5459175ccfa2b359f15f9a89cc590b0784ca63266d4c16087f46a16998.
- MIDI complet OCWPR-366/exemple.mid, blob 9747c4bc404c3adcf9c82325c0dd89aaf2cfd416 vérifié par git hash-object, 120 attaques sans avertissement. SHA-256 766176735d5da74c4c61b65be74e6c4e1ceee5c84bfd9e5aee0a0c7a7b6ee7de.

Les deux fragments sont décodés en 11567 échantillons mono chacun (0,262290 s) avec FFmpeg 7.1.5. La trame Info annonce la durée complète; seuls les échantillons effectivement décodés servent aux mesures. Noyau audio_comparison.py blob ef5206106d0c10170fd8cb642856864e85aed1e1, tempo_relations.py blob 4fd459ea6a59168e9a50dbfe8b8ba6a4259d3bdc, audio_relations.py intégré blob 39435d2f10329c4be5efbcb51b62796483be7577; parcours analyze_audio exécuté, rapports JSON sérialisés. Le début des deux fragments est apparié sans recalage ni normalisation, à partir du même index de trame source. La compilation intégrale du référentiel et l'analyse principale restent non exécutées.

## Résultat : presque le même niveau, des différences localisées

| Fenêtre locale commune | RMS B/B0 | RMS du résidu/B0 | Cosinus des signaux | Recouvrement des distributions de puissance FFT |
|---|---:|---:|---:|---:|
| Fragment entier | -0,003393 dB | -20,47595 dB | 0,995517 | 0,989911 |
| 0,19–0,25 s | -0,008941 dB | -20,26572 dB | 0,995292 | 0,987607 |

Dans la seconde fenêtre, FFT de Hann de 16384 points (2646 échantillons réels). La bande 450–750 Hz a une puissance B0 de 1,114e-6 et B de 1,95439e-4, soit +22,44 dB. En 0–450 Hz, +0,00028 dB; en 1150–2500 Hz, -0,56144 dB. Le niveau de l'ensemble ne décrit pas ces changements locaux. La bande 450–750 contient le mi bémol 5 nominal de la flûte, mais également le deuxième harmonique possible de mi bémol 4. Le résidu numérique comprend toute différence de rendu et d'encodage; ce n'est pas une estimation certifiée du niveau de la flûte.

## Terme croisé et choix non unique

Décomposition numérique B = B0 + D (D = différence). Pour la fenêtre 0,19–0,25 s, P(B0)=0,0297797319, P(D)=0,0002801230, 2 moyenne(B0*D)=-0,0003413690. Le total vaut 0,0297184859, et non la somme naïve 0,0300598549. Le gain scalaire de moindres carrés B0→B vaut 0,994268; il ne supprime pas le résidu. Le noyau a évalué l'équation P(B0 + g D) = P(B), sous cette seule décomposition numérique : deux gains non négatifs 0,2186397 (-13,2054 dB) et 1 (0 dB) atteignent la cible. Ceci ne représente pas deux prescriptions de mixage ni deux gains réels de flûte; aucune réalisation n'a été rendue. C'est un exemple exact de non-unicité du critère de puissance. La même primitive est réutilisable pour deux pistes séparées effectivement fournies.

## Projection de la source écrite

Carte PPQ 480, 652174 microsecondes par noire (92 BPM nominal). Pour illustrer l'interface, décalage hypothétique choisi à 0,15 s d'après le début d'activité du fragment; pas une calibration indépendante. Couches déclarées piste 1/canal 0 et piste 2/canal 1; le violoncelle exclu selon le protocole du cours. Deux attaques à tick 0 sont projetées sur l'échantillon 6615 : touches 63 et 75, mi bémol 4 et 5 nominaux (311,127 et 622,254 Hz). 94 autres attaques sélectionnées sont hors du fragment et 24 du violoncelle exclues; aucun événement inventé. Les relâchements nominaux (tick 408) sont hors du fragment. Autour de ce repère, B mesure -129,18 dBFS sur 20 ms avant et -22,01 dBFS sur 40 ms après; le très faible niveau précédent est compatible avec silence numérique et résidus du codec, pas une mesure perceptive. La coattaque écrite et la bande spectrale sont des preuves distinctes, pas une identification de voix par l'audio.

Aucune mesure de seuil, sonie, fusion, masquage, ni détection humaine de la différence B/B0. Les quatre versions complètes et leurs pistes séparées restent à comparer lorsque disponibles. Aucun test, CI, changement de cours ni composition.
