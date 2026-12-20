# Exécution — six croches, deux reliefs acoustiques

## Provenance et portée exacte

- Cours : OCMUS-105, « Contrôle C-1 — mêmes six croches, deux organisations du temps : 6/8 / 3/4 » et « Six croches : 6/8 puis 3/4 ». OCWPR-366, « Pulsation stable dans une prise, resserrée dans une autre », soutient la distinction entre récurrence du flux et battue.
- MIDI intégral : `docs/courses/berklee-online/OCMUS-105/six-croches-6-8-vers-3-4.mid`, blob Git `872925146d2b66d7ccafed4e9cec37ba69fc2e77`, SHA-256 `955036b9492c61f5033437756a1c9548c756418ff09e4dc79dd053410d8f7efe`. Lecture par `midi_io.py`, blob `7aa93f64995d5b80156998184184f7957531df99`, sous GM1 explicite ; SysEx non interprété. 48 attaques, PPQ 480, tempo 500000 µs/noire ; signatures 6/8 à 0 et 3/4 à 5760. Les vélocités des six premières subdivisions de chaque bloc sont 105,45,45,105,45,45 et 105,45,105,45,105,45 ; chaque subdivision dure 240 ticks (0,25 s). Le chiffrage est indépendant du relief.
- MP3 existant : même chemin avec extension .mp3, blob Git `b3c2f54b5b73389115a03ee877744f3af6a0252a`, 158130 octets, 504 trames MPEG1 Layer III, 44100 Hz, stéréo. Le réseau direct étant indisponible, les plages compressées ont été récupérées par le connecteur, sans prétendre décoder le fichier intégral. Contrôle de transfert FNV32 sur les octets côté source et côté local :
  - A : trames [0,60), octets [142,18950), 18808 octets, FNV32 438022c3 ; SHA-256 local 256e24311b6adb98e6092ea36ad1ec1aae478d7feb4d6e43ad4e9f9a8c31a1fd.
  - B : trames [226,291), octets [70986,91361), 20375 octets, FNV32 e0efe425 ; SHA-256 local fff990016b21021316d6a0cc6954164b9a65e4305050d1235f7a8279069f4be1.
- Décodage FFmpeg 7.1.5, PCM float32 little-endian sans normalisation ni changement de fréquence, 66863 et 74880 échantillons par canal. A contient la trame Info initiale et le saut de 1105 échantillons, B ne contient pas cette trame. L'origine nominale de la première mesure de B dans son PCM est 6505 échantillons : 6*44100 + 1105 - (226-1)*1152. C'est une projection déclarée d'après les index des trames et le délai du codec, pas un alignement estimé. Mesures sur [0,66150) et [6505,72655), soit exactement une mesure nominale de 1,5 s par section. Aucun fragment de source republié.

## Exécution du noyau

`audio_pulse.py`, blob `4a0cfc8d046ab932451ca497932a62a62d2ac481` exécuté en Python sur les deux PCM, rapports sérialisés strictement en JSON. Fenêtre 882 échantillons (20 ms), hop 441 (10 ms), FFT Hann, énergie moyenne des canaux sans sommation mono, amplitude spectrale comprimée log(1+1000*a), moyenne des différences positives entre trames. Corrélations centrées sur les portions communes et seuil de support 40 % des trames (au moins trois). Grille de six subdivisions à 0,25 s, mesure RMS dans les 50 premières ms de chacune, hypothèses d'accent à base zéro [0,3] et [0,2,4].

| Période candidate | RMS A | Flux A | RMS B | Flux B |
|---|---:|---:|---:|---:|
| 0,25 s | 0,489008 | 0,741320 | 0,400638 | 0,587358 |
| 0,50 s | 0,466585 | 0,673300 | 0,999479 | 0,999948 |
| 0,75 s | 0,996939 | 0,986755 | 0,415476 | 0,589822 |
| 1,00 s | — | — | — | — |
| 1,50 s | — | — | — | — |

À 0,25/0,50/0,75 s, supports RMS 124/99/74 sur 149 trames, flux 123/98/73 sur 148. À 1,00 s (49/48 trames) et 1,50 s (aucun recouvrement), support insuffisant. Une récurrence élevée à 0,75 ou 0,50 s est un indice local sous ce choix de descripteurs et de fenêtres, pas un estimateur certifié de tactus ou de mètre.

| Position | RMS A dBFS | RMS B dBFS |
|---:|---:|---:|
| 0 | -25,792 | -26,284 |
| 1 | -38,488 | -38,296 |
| 2 | -38,169 | -25,971 |
| 3 | -26,800 | -38,322 |
| 4 | -38,302 | -26,058 |
| 5 | -38,295 | -38,352 |

| Hypothèse | Contraste A dB | Corrélation A | Contraste B dB | Corrélation B |
|---|---:|---:|---:|---:|
| 3+3 | +12,045 | 0,995521 | -0,254 | -0,019239 |
| 2+2+2 | +0,913 | 0,058631 | +12,221 | 0,999598 |

Contraste = 10 log10 du rapport des moyennes de puissance des positions accentuées et non accentuées ; corrélation entre RMS par phase et masque binaire déclaré. Les deux méthodes corroborent le changement de groupement encodé, sans changement de subdivision ou de tempo nominal. La périodicité d'un signal ne suffit pas à établir le mètre ressenti. La mesure de niveau n'est pas de la sonie calibrée, la corrélation n'est pas une probabilité ; aucune causalité individuelle, aucune préférence compositionnelle ni écoute certifiée. Le noyau permet aussi d'évaluer ultérieurement des hypothèses de groupement sur un rendu fourni, sans générer de musique.

## Reproduction de la fenêtre

Sur le MP3 intégral, si disponible, deux fenêtres nominales [0,1.5] et [6,7.5] en secondes avec `rhythm` : `periods_seconds=[0.25,0.5,0.75,1,1.5]` ; `subdivision={origin_seconds:0 ou 6,period_seconds:0.25,cycle_subdivisions:6,relative_window_seconds:[0,0.05],hypotheses:[{id:"3+3",accent_phases:[0,3]},{id:"2+2+2",accent_phases:[0,2,4]}]}`. Les résultats de ce rapport sont exclusivement ceux des deux fragments effectivement décodés. Le chemin général d'analyse et la compilation intégrale du corpus n'ont pas été exécutés.

## Sensibilité et parcours CLI

À partir des deux fragments décrits ci-dessus, 24 fenêtres de même durée (1,5 s) ont été évaluées. Pour A : origine nominale, +5 et +10 ms (pas d'origine négative hors PCM), pour B : -10, -5, 0, +5, +10 ms. Chaque variante est observée sur les deux canaux en énergie moyenne, puis sur chaque canal seul. Les décalages sont arrondis en échantillons ; aucun alignement optimal n'est recherché. Les trois périodes candidates sont 0,25, 0,50, 0,75 s. La nouvelle relation `rhythm_sensitivity` conserve les plages et maxima communs, refuse les contrats non comparables et ne classe pas les variantes incomplètes.

| Extrait | Variantes | Période maximale RMS et flux dans toutes les variantes | Hypothèse maximale | Plage de contraste |
|---|---:|---|---|---:|
| A | 9 | 0,75 s | 3+3 | +11,344 à +12,124 dB |
| B | 15 | 0,50 s | 2+2+2 | +11,456 à +12,252 dB |

Flux à la période maximale : 0,985278–0,996784 pour A ; 0,999747–0,999948 pour B. Ces variantes ne sont ni des prises indépendantes ni une validation perceptive ; elles bornent seulement la sensibilité aux choix locaux examinés. Les configurations JSON jointes sont celles pour les fragments (origines locales 0 et 6505/44100 s), pas pour le MP3 intégral.

Vérification d'exécution : `cli.py` blob f78a3abc1c948987feb7abb99dce41c2e9dcd97c, `audio_pulse.py` blob ad3b0b1a2e5f7de23d2cbd17f682a8ba63bc0f21 et `audio_relations.py` blob 2f30d994123e9a2711458e3c3552716be0ce4619 reproduits localement et vérifiés par git hash-object. Les commandes dédiées `spectral-study` (241 intervalles sur les dix pics documentés), `spectral-voicing` (les trois MIDI : 20, 136, 96 attaques retenues) et `audio-study` (deux fragments nominaux, puis deux rapports de sensibilité) ont produit huit rapports JSON lisibles, avec les mêmes résultats que les noyaux directement exécutés, hors ajout des empreintes de spécifications. Les deux rapports de sensibilité contiennent respectivement 414328 et 685579 octets. Pour les commandes dédiées, le seul adaptateur local de knowledge.py fournit sha256 et les chemins ; les fonctions de compilation du corpus, non appelées, échouent explicitement si demandées. Le réseau direct ne permettant pas de récupérer l'intégralité du dépôt, ni `analyse` global ni compilation complète de la connaissance ni suite de tests n'ont été exécutés. Aucune CI ou source de cours modifiée.
