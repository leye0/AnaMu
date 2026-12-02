# Mesurer une attaque et un spectre de tenue sans les confondre

Source pédagogique : MUS-3322X, sections « Deux lectures du même signal » et « Même hauteur et même tenue, autre attaque », complétées par CM-312 et MUS-2328. L'exemple existant attaque-courte-longue.mp3 (blob Git ffbb2cb0fafb5e8b6281a0d32091118f2d139f3c, 39854 octets) est une synthèse pédagogique à dix sinusoïdes, pas la prise de clarinette de l'Iowa ni une nouvelle composition.

## Périmètre réel d'exécution

Le clonage direct est bloqué par DNS. Seuls deux extraits MPEG ont été transférés à partir des octets du fichier via le connecteur GitHub; aucune revendication de décodage du fichier complet. Le premier comprend les trames 0–11 (dont Info), octets [44,3805), FNV-1a d73f8f00. Le second comprend les trames 63–85, octets [19792,27002), transférés en deux morceaux [19792,24181) et [24181,27002), FNV-1a e3634cee et 58559a51. Indices zéro, bornes finales exclues. Tous les checksums de fragments concordent avec le calcul sur les octets du connecteur. Les fragments n'ont pas été republiés.

Le noyau exécuté `audio_relations.py` (blob 24fe8bfb544bf8b11806c01d1a7f0d24bc1caf47) a décodé chaque fragment en PCM flottant mono 44100 Hz, FFmpeg 7.1.5, sans resampling ni normalisation; rapports JSON sérialisés. SHA-256 de l'entrée A 3abe638791d631b71a8088ce4671804a286e3cfb42e580218a0c26c0ee7ce6de (11567 échantillons), B ea35d78fb4333277023bda7895105c929fa19a8c43a4b56134c65d09f41aca42 (26496 échantillons). La trame Info de A annonce la durée du fichier complet; le moteur utilise la longueur réellement décodée. B ne porte pas l'information de délai de l'encodeur du fichier entier. Les secondes ci-dessous sont locales aux fragments, pas un alignement au fichier original.

## Mesures obtenues

Fenêtres RMS 10 ms, saut arrondi à 88 échantillons (~2 ms), franchissement sur trois trames consécutives; référence médiane sur [0,190;0,250] s pour A et [0,510;0,570] s pour B. Recherche A [0,100;0,255], B [0,150;0,595]. Fenêtres de spectre de même durée (60 ms), Hann, FFT 16384, pas 2,692 Hz, inverse de durée 16,667 Hz : le zéro-padding n'améliore pas la résolution physique. Recherche initiale 220 ±12 Hz, dix rangs.

| Mesure | A | B |
|---|---:|---:|
| Montée RMS 10–90 % | 15,96 ms | 149,66 ms |
| RMS de la fenêtre de tenue | -11,150 dBFS | -11,115 dBFS |
| Pic fondamental ciblé | 219,8280 Hz | 219,8279 Hz |
| H2 relatif | -35,07 dB | -35,09 dB |
| H3 relatif | -0,88 dB | -0,88 dB |
| H5 relatif | -3,44 dB | -3,44 dB |
| H7 relatif | -14,92 dB | -14,93 dB |
| H10 relatif | -30,47 dB | -30,47 dB |

Le contraste de durée mesurée vaut 9,37 fois, et non le rapport 12,5 des réglages de rampes de synthèse 20/250 ms. Ce sont des grandeurs différentes. Le RMS de tenue diffère de +0,0347 dB; la plus grande différence de niveau relatif des dix pics est 0,0207 dB. Dans les bandes 0–350, 350–550, 550–800, 800–1200 et 1200–2500 Hz, les différences de puissance sont toutes inférieures à 0,007 dB en valeur absolue. La bande 2500–22050 Hz diffère de -5,36 dB mais représente moins de 1,2e-9 de la puissance en A : ne pas traiter ce rapport très faible comme un changement de timbre démontré.

L'exécution distingue effectivement l'enveloppe d'attaque des rapports harmoniques. Les pics sont conditionnés par une fondamentale fournie et la tenue choisie; ils ne prouvent pas une source instrumentale réelle. Aucun seuil perceptif, aucune fusion ou sonie ne sont établis. Ces mêmes mesures peuvent ultérieurement évaluer des réalisations proposées sans générateur séparé de théorie acoustique. La décroissance et les contrastes dans un mix restent à confronter sur des extraits appropriés. L'intégration au moteur et la CLI sont livrées; compilation intégrale non exécutée. Aucun test ni CI, aucune modification de source ou composition.
