# R11 — Classes de translation, déformation et repère externe

3 décembre 2026. Prolonge [placement relatif](interlayer-timing-execution.md), [R09](r09-local-dispersion-native.md) et [R10](r10-partial-layer-correspondence-native.md). Sources : [OMPRD-386](../../docs/courses/berklee-online/OMPRD-386.md), apprentissage B, P-6, « La batterie tout entière peut être en retard sans que ses membres soient désynchronisés » et « Un retard qu'on peut enfin comparer à un repère audible » ; [OCMUS-105](../../docs/courses/berklee-online/OCMUS-105.md), contre-rythme 3:2 et changements d'horloge ; [OPERC-160](../../docs/courses/berklee-online/OPERC-160.md), ghost notes et prestations humaines.

## Opérations

`layer_translation.py` compare des groupes de dates relatives à deux mesures complètes d'un même ancrage métrique. Les appariements ordinaux complets exigent mêmes nombres de dates et multiplicités ; les groupes ne sont pas des bijections de notes. Un singleton est conservé comme déplacement conditionnel, non comme preuve de forme. Les couches absentes et les supports inégaux n'interdisent pas l'analyse du reste. `translated_support` cherche toutes les translations maximisant le recouvrement exact de dates de multiplicité égale, avec identifiants appariés et non appariés. Un recouvrement partiel n'est pas une translation intégrale. Un produit supérieur à 65536 dates candidates donne une abstention. Une seule date ou un maximum partagé par de nombreuses translations fournit une faible preuve.

`compare_translation` distingue classes maximales de couches de déplacement constant identique, déformations intra-couche par différences successives des déplacements, et intervalle exact des changements de tous les décalages entre dates ordinales de deux couches (extrêmes des déplacements B moins A). Les classes communes ont au moins deux dates par couche. La conservation de tous les écarts internes d'un sous-ensemble et le déplacement face à un autre sont compatibles. Les inventaires de hauteurs, de couples hauteur/vélocité et hauteur/durée sont comparés indépendamment, conditionnellement aux groupes de dates ; pas d'identité d'interprète ou de timbre. Les durées de touches ne sont utilisées que si l'appariement est fiable. Les touches canal 9 restent des partitions brutes hors GM1.

L'horloge exacte R09 calcule les durées physiques relatives aux deux débuts de mesure, leurs différences, classes uniformes et bornes de changement des écarts inter-couches. Une translation en ticks n'est pas nécessairement une translation physique, notamment si le tempo change. `translation_contexts` conserve références précédente, initiale et retour exact de géométrie (dernière occurrence), sans franchir un ancrage de signature ni une mesure partielle. Les anciennes relations historiques restent disponibles. Le nouveau contexte est intégré à `rhythmic_context` et au concept `rhythm.interlayer_timing`. Ces évaluateurs sont réutilisables pour évaluer une réalisation proposée, sans génération de musique.

## Exécution

[Run natif 47190894261](https://github.com/leye0/AnaMu/actions/runs/47190894261), job 144555787007, commit `8517cc8fff28102ada43afaa94e898e3d3e9a7bc`, succès. Python 3.12, paquet réel, FFmpeg, lecteur natif, `rhythmic_context`, `decode_audio`, `paired_signal_relation` ; journaux JSON examinés. Blob layer_translation.py `9d0482d210d4416ef441a4d34bed325f0bd2dfee`. Premier parcours MIDI [47190672011](https://github.com/leye0/AnaMu/actions/runs/47190672011) également réussi. CLI intégrale [47190887042](https://github.com/leye0/AnaMu/actions/runs/47190887042), job 144555764098, commit `649a20b5134da5a7072b168f1b3459e6e26c6c38`, quatre commandes analyse, toutes code zéro et rapports présents. 192/256/192/320 attaques, 351/645/361/962 observations, soit 960 attaques et 2319 observations tous domaines. Temps respectifs 1,969/9,742/1,568/2,621 s. Pas de nouveau morceau, de tests ni de modification des workflows existants.

| MIDI | Attaques | Contextes R11 |
|---|---:|---:|
| OMPRD-386/microtiming-snare-kick-tous-instruments | 192 | 6 |
| OMPRD-386/microtiming-avec-basse-fixe | 256 | 6 |
| OMPRD-386/basse-kick-alignement-anticipation-retard | 168 | 13 |
| OMPRD-386/backbeat-deplacement-tension-retour | 192 | 6 |
| OMPRD-386/quantization-groove-quatre-variables | 192 | 5 |
| OCMUS-105/meme-groove-tempo-variable | 320 | 15 |
| OCMUS-105/contre-rythme-3-2-trois-phases | 60 | 4 |
| OPERC-160/ghost-note-contraste-faible-moyen-backbeat | 168 | 2 |
| OPERC-160/gmd-groove2-drummer7 | 254 | 27 |
| OCMUS-105/contre-rythme-3-contre-2-linearise | 36 | 2 |
| CM-221/trois-voix-une-descente | 184 | 82 |
| Total | 2022 | 168 |

3558 observations rythmiques natives, 168 contextes R11 : 1 translation intégrale commune, 21 différentielles, 7 déformations non uniformes, 25 géométries inchangées (avec retour ou autre axe), 114 contextes partiels/singletons. 88 références précédentes, 58 initiales, 22 retours exacts de géométrie. 467 couches comparables, 89 supports inégaux dont 78 à maxima multiples, 59 absentes de la référence, 92 absentes du courant. 73 contextes avec changement de couples hauteur/vélocité ; 4 avec dates comparables inchangées mais temps physiques modifiés. Ces comptes réutilisent les attaques et références ; ils ne sont pas des notes indépendantes ni des scores de qualité.

## Interprétations

- Kit seul : par rapport à [0,1920), aux débuts 7680/15360/23040, caisse seule +16, kick seul +16, puis trois couches +16 ticks. Tous les couples hauteur/vélocité et hauteur/durée sont préservés dans ces comparaisons. À 23040, classe commune GM42/38/36 ; tous écarts internes conservés et 571429/30 µs de déplacement physique relatif à la mesure. La transition depuis le bloc C est différentielle.
- Kit avec basse fixe : mêmes trois transitions, mais à 23040 la classe 0 est la basse [1,0,-1], la classe +16 les trois touches [2,9,36/38/42]. Les écarts batterie-basse changent de 16 ticks, tandis que ceux entre parties du kit restent identiques. Les quatre couches conservent les inventaires de commandes face à la première mesure. Pas de confusion entre un déplacement collectif et une perte de coordination interne.
- Basse/kick : la basse se déforme, écarts [0,-120] puis [0,+60] face à la mesure initiale. L'intervalle interne change de -120 puis +60 ticks ; le kit reste fixe. Le changement adjacent du bloc B au C vaut +180 pour la seconde attaque. Les inventaires de la basse restent identiques par rapport à la première mesure, mais pas nécessairement par rapport à la mesure immédiatement précédente.
- Backbeat : +240 puis +120 ticks face à l'origine, retour [23040,24960) à la géométrie de [5760,7680). Inventaires de commandes préservés sur ce retour. Ghost notes : deux contextes de changement de vélocité à géométrie identique, pas de translation. Quantification : à 15360, charleston décalé alternativement 0/+24, différences d'intervalles +24/-24 alternées ; à 23040, caisse +14, autres fixes.
- Horloge variable : OCMUS-105, entre [21120,23040) et [23040,24960), aucune date relative ne change sur les couches comparables. Pourtant le changement de temps physique du charleston couvre [-149569/2,0] µs ; caisse [-64101,-21367], kick [-42734,0]. Ce n'est pas une translation physique globale. Quatre transitions d'horloge identifiées.
- Linéarisation 3:2 : [0,1440) contre [5760,7200), GM67 inchangé, GM68 passe de trois dates à deux ; maxima partiels de deux paires à translations 0 et +480. La disparition d'une attaque n'est pas une translation complète. Drummer7 : 43 couches à support inégal, 32 maxima multiples ; première comparaison de touche brute 36 n'a qu'une date en commun sous chaque maximum, 30 translations possibles. Ne pas déduire un déplacement global d'une seule frappe. CM-221 : 21 retours de géométrie, 44 supports inégaux à maxima multiples, couches absentes et réapparitions conservées.

## Rendus audio existants

Deux MP3 de 37,67 s (kit seul) et 37,62 s (basse fixe), PCM 44100 Hz stéréo. Empreintes SHA256 respectives `d8d4f587db1cad0ec9c3a7578984d6f5a156304dff82aa4c54cf36a18cf44804` et `45d51dc4864ee08794426659bd1f3aadf80c6474562e3a6431b2d31771e97252`. Compare les deux mesures centrales A/D, fenêtres de 201600 échantillons : référence [100800,302400), D nominal [1310401,1512001). Trois décalages candidats déclarés -840, 0, +840 échantillons (~19,05 ms), sans estimation de synchronisation ni rééchantillonnage. Cosinus non centré (plus haut = plus ressemblant sur ce critère) :

| Déplacement de la fenêtre D | Kit seul | Kit avec basse fixe |
|---|---:|---:|
| -840 | 0,02157 | 0,03364 |
| 0 | 0,24628 | 0,53466 |
| +840 | 0,64979 | 0,29091 |

Kit seul : le déplacement de fenêtre positif prévu par le MIDI réduit le résidu relatif de +1,77 à -1,56 dB. Avec basse fixe, il augmente de -0,16 à +1,67 dB. Le signal du mix ne se comporte donc pas comme un simple retard commun des deux ensembles. Les cosinus ne sont pas des preuves d'alignement optimal global ; différences de rendu, phases de synthèse et MP3 demeurent. Aucun résidu n'est un stem, aucune attribution de timbre isolé ni intention expressive ou perception démontrée. Le repère externe audible est conditionnel à ce rendu documenté, pas un clic acoustique mesuré.

## Bilan

R11.a–d clos dans leur périmètre opérationnel. R11.e renforcé par conversion physique, référence indépendante encodée et comparaison acoustique sur rendus existants ; 80 % faute de preuve d'intention et perception humaines. R11 parent 80 %. CLI intégrale confirmée sur quatre témoins, sans prétendre à une validation universelle.
