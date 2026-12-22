# Enveloppe du lot pop 100 — analyse bornée séquentielle (54.5)

Généré le 2026-12-22T07:43:19Z par `analysis/validation/r54_pop_lot100.py` (schéma `anamu-pop-lot100-projections/v1`). Entrées : sélection 54.3 + mesure sha 54.4 (`sha_conforme.count` = 100).

## Protocole (borné, séquentiel)

- CLI existant `analyse-piece`, `--evidence traits`, profil MIDI par défaut `unknown`, un run lourd à la fois (verrou du CLI, aucun contournement parallèle), sorties uniquement sous `$TMPDIR` imposé, purge de chaque rapport après extraction vérifiée.
- Enveloppe par chanson : ≤60 s, rapport ≤26214400 o (25 Mio), RAM/CPU ≤50 % (caps intégrées du CLI) ; timeout appelant 90 s.
- Niveaux d'évidence `traits` : les charges `observed` ne sont pas expansées ; les projections publient comptes, positions (ticks) et portées des facettes.

## Totaux du lot

- Chansons sha-conformes entrées dans les runs : **100** (les non-conformes de la mesure 54.4 n'entrent jamais dans les runs).
- Projections committées : **99** ; refus nommés : **1** (taux d'échec 1/100 = 0.010).
- Refus par cause : {'timeout_enveloppe_60s': 1}.
- Temps appelant (sur projections) : médian 7.3477 s, total 1149.7425 s ; total tous runs 1210.2229 s.
- Rapports avant purge (sur projections) : médian 2813531 o, max 26181940 o, total 469887310 o (plafond 26214400 o).
- Traits rendus par chanson : médian 1586, min 4, max 15167 ; total 272425.

Ces mesures (temps médian/total, tailles, rendement en traits, taux d'échec nommé) sont la base de décision pour toute extension au-delà de 100 ; aucune extension n'est lancée par ce livrable.

## Par chanson

| Rang | catalogue_id | Statut | Mur (s) | Rapport (o, avant purge) | Traits | Refus/notes |
|---:|---|---|---:|---:|---:|---|
| 1 | partyrockanthem-c9956e958f60 | projection | 7.9523 | 2996692 | 1716 | traits vocaux-dépendants: 0 |
| 2 | setfiretotherain-5a2d480de51a | projection | 4.9047 | 1619292 | 900 | traits vocaux-dépendants: 0 |
| 3 | onthefloor-337c184aa238 | projection | 5.2003 | 1718609 | 960 | traits vocaux-dépendants: 0 |
| 4 | tilltheworldends-24274cceaec9 | projection | 1.8907 | 11889 | 4 | traits vocaux-dépendants: 0 |
| 5 | givemeeverything-385e027c60db | projection | 21.4061 | 8723105 | 5069 | traits vocaux-dépendants: 0 |
| 6 | pumpedupkicks-3bbc3682723f | projection | 27.907 | 11667370 | 6806 | traits vocaux-dépendants: 0 |
| 7 | theedgeofglory-c3ab87006dbc | projection | 6.3187 | 2326145 | 1338 | traits vocaux-dépendants: 0 |
| 8 | moveslikejagger-4f7706c06696 | projection | 7.969 | 2414454 | 1401 | traits vocaux-dépendants: 0 |
| 9 | turnmeon-3f6384b1987e | projection | 7.4891 | 2813531 | 1586 | traits vocaux-dépendants: 0 |
| 10 | withoutyou-3ac9a4117639 | projection | 21.4133 | 8476817 | 4926 | traits vocaux-dépendants: 0 |
| 11 | sexyandiknowit-70914e43c1bb | projection | 1.8397 | 11895 | 4 | traits vocaux-dépendants: 0 |
| 12 | wefoundlove-21c8c63bb1ab | projection | 20.4424 | 5375513 | 3043 | traits vocaux-dépendants: 0 |
| 13 | itwillrain-7a811931c4ed | projection | 10.8405 | 4183176 | 2356 | traits vocaux-dépendants: 0 |
| 14 | strongerwhatdoesntkillyou-c73d6aff96d4 | projection | 8.764 | 3729790 | 2114 | traits vocaux-dépendants: 0 |
| 15 | wherehaveyoubeen-7fb582730879 | projection | 7.7488 | 3099880 | 1728 | traits vocaux-dépendants: 0 |
| 16 | weareyoung-5e787616048e | projection | 10.1416 | 4312846 | 2493 | traits vocaux-dépendants: 0 |
| 17 | somebodythatiusedtoknow-ef687df3ee24 | projection | 12.4496 | 5692461 | 3298 | traits vocaux-dépendants: 0 |
| 18 | gladyoucame-a7060fda7950 | projection | 4.1185 | 1316353 | 697 | traits vocaux-dépendants: 0 |
| 19 | partofme-1c8cbe6ae86d | projection | 10.2699 | 3966321 | 2278 | traits vocaux-dépendants: 0 |
| 20 | starships-f1c141434c3e | projection | 9.07 | 3297752 | 1877 | traits vocaux-dépendants: 0 |
| 21 | whatmakesyoubeautiful-8c73f3d40d9b | projection | 10.9715 | 4073871 | 2411 | traits vocaux-dépendants: 0 |
| 22 | callmemaybe-9cb27aaf2cae | projection | 3.5157 | 877737 | 506 | traits vocaux-dépendants: 0 |
| 23 | payphone-10ad1f72c914 | projection | 33.3257 | 12199010 | 7178 | traits vocaux-dépendants: 0 |
| 24 | wideawake-e6c29fc08166 | projection | 16.0773 | 7537931 | 4329 | traits vocaux-dépendants: 0 |
| 25 | onemorenight-fcdf00fe31e1 | projection | 5.4898 | 1615069 | 893 | traits vocaux-dépendants: 0 |
| 26 | weareneverevergettingbacktogether-14f3223b8144 | projection | 7.7132 | 2721780 | 1527 | traits vocaux-dépendants: 0 |
| 27 | livewhilewereyoung-408eb2677ce9 | refus | 60.4804 | — | — | timeout_enveloppe_60s: run borné en échec exit=124 ; aucun rapport promu. stderr_tail='ak_ram_percent_total": 12.6682, "memory_max_bytes": 4124 |
| 28 | iknewyouweretrouble-058a3b574723 | projection | 28.3639 | 9128454 | 5356 | traits vocaux-dépendants: 0 |
| 29 | wheniwasyourman-47f89149c972 | projection | 2.6681 | 424142 | 232 | traits vocaux-dépendants: 0 |
| 30 | suittie-1411a28a01fb | projection | 13.9952 | 5072337 | 2928 | traits vocaux-dépendants: 0 |
| 31 | stay-36419e7eeff8 | projection | 4.9496 | 1759731 | 995 | traits vocaux-dépendants: 0 |
| 32 | getlucky-6a6c8760bf60 | projection | 7.1564 | 2944664 | 1657 | traits vocaux-dépendants: 0 |
| 33 | treasure-62fc3d130797 | projection | 9.9661 | 4446309 | 2578 | traits vocaux-dépendants: 0 |
| 34 | wakemeup-8515f9c93981 | projection | 5.7744 | 1038860 | 589 | traits vocaux-dépendants: 0 |
| 35 | royals-73be9d82a599 | projection | 3.8304 | 1137530 | 650 | traits vocaux-dépendants: 0 |
| 36 | lethergo-4acc8758e160 | projection | 24.8756 | 7427513 | 4343 | traits vocaux-dépendants: 0 |
| 37 | roar-6276ae2f085e | projection | 5.534 | 2076774 | 1219 | traits vocaux-dépendants: 0 |
| 38 | pompeii-5d9044835b98 | projection | 5.4896 | 1427089 | 823 | traits vocaux-dépendants: 0 |
| 39 | applause-b7a6351f009b | projection | 13.3051 | 4643892 | 2754 | traits vocaux-dépendants: 0 |
| 40 | wreckingball-a2b002cdbcea | projection | 34.7304 | 16370299 | 9695 | traits vocaux-dépendants: 0 |
| 41 | darkhorse-952bd2449b6f | projection | 7.7811 | 3030736 | 1723 | traits vocaux-dépendants: 0 |
| 42 | timber-4bd77a6e0fbc | projection | 47.6265 | 20818978 | 12189 | traits vocaux-dépendants: 0 |
| 43 | letitgo-d423081f5a1b | projection | 6.8915 | 1850890 | 1034 | traits vocaux-dépendants: 0 |
| 44 | happy-dddfa7cce942 | projection | 5.766 | 2151808 | 1246 | traits vocaux-dépendants: 0 |
| 45 | rude-600e2c9366be | projection | 53.0638 | 26181940 | 15167 | traits vocaux-dépendants: 0 |
| 46 | problem-0f027fca7b3c | projection | 4.6146 | 1842720 | 1072 | traits vocaux-dépendants: 0 |
| 47 | wiggle-e07a974a4d10 | projection | 5.5436 | 1817466 | 1042 | traits vocaux-dépendants: 0 |
| 48 | imnottheonlyone-7e67fde6d8a9 | projection | 3.8089 | 973523 | 555 | traits vocaux-dépendants: 0 |
| 49 | breakfree-9e6d10fd0686 | projection | 11.4127 | 5828755 | 3480 | traits vocaux-dépendants: 0 |
| 50 | allaboutthatbass-6cf7ee1766d4 | projection | 45.257 | 22998047 | 13665 | traits vocaux-dépendants: 0 |
| 51 | takemetochurch-6c10304a975e | projection | 5.5174 | 2526848 | 1449 | traits vocaux-dépendants: 0 |
| 52 | animals-2f122c8c10f2 | projection | 34.5432 | 14557279 | 8429 | traits vocaux-dépendants: 0 |
| 53 | shakeitoff-a1c2d519cbe1 | projection | 38.1042 | 22334612 | 12969 | traits vocaux-dépendants: 0 |
| 54 | thinkingoutloud-abb363377159 | projection | 3.3033 | 681368 | 379 | traits vocaux-dépendants: 0 |
| 55 | lipsaremovin-4b1d2117fffb | projection | 6.6321 | 2670003 | 1505 | traits vocaux-dépendants: 0 |
| 56 | blankspace-32bead03f483 | projection | 24.1952 | 11074140 | 6310 | traits vocaux-dépendants: 0 |
| 57 | wildestdreams-2b73e320c2b3 | projection | 3.8561 | 1156890 | 648 | traits vocaux-dépendants: 0 |
| 58 | badblood-5adcf26a8f14 | projection | 4.1189 | 1317893 | 729 | traits vocaux-dépendants: 0 |
| 59 | lovemelikeyoudo-37b45121d619 | projection | 18.0397 | 6921038 | 4044 | traits vocaux-dépendants: 0 |
| 60 | wanttowantme-07119d3d2aed | projection | 13.1467 | 5206070 | 3092 | traits vocaux-dépendants: 0 |
| 61 | cheerleader-29f831f81aa7 | projection | 3.7407 | 1193618 | 676 | traits vocaux-dépendants: 0 |
| 62 | stitches-5fd8547b88b8 | projection | 3.8244 | 843716 | 447 | traits vocaux-dépendants: 0 |
| 63 | cantfeelmyface-42c39c833353 | projection | 3.4957 | 1266211 | 698 | traits vocaux-dépendants: 0 |
| 64 | goodforyou-ae6d02888b0b | projection | 4.6284 | 1799803 | 1054 | traits vocaux-dépendants: 0 |
| 65 | here-d257e93df750 | projection | 6.8897 | 3323639 | 1941 | traits vocaux-dépendants: 0 |
| 66 | dragmedown-05997f8d3f98 | projection | 4.9613 | 1486112 | 838 | traits vocaux-dépendants: 0 |
| 67 | whatdoyoumean-e3ef45784ea2 | projection | 7.1459 | 3440353 | 1961 | traits vocaux-dépendants: 0 |
| 68 | hello-d3ad1f6cfd1c | projection | 22.7328 | 11782061 | 6870 | traits vocaux-dépendants: 0 |
| 69 | sorry-30d5a5650e73 | projection | 31.5167 | 14234765 | 8286 | traits vocaux-dépendants: 0 |
| 70 | loveyourself-8facd4cb0d1e | projection | 3.2893 | 1196936 | 632 | traits vocaux-dépendants: 0 |
| 71 | 7years-97b9a0657aee | projection | 4.3798 | 1366360 | 779 | traits vocaux-dépendants: 0 |
| 72 | dontletmedown-4d08b9ac7c6b | projection | 8.5959 | 4942130 | 2933 | traits vocaux-dépendants: 0 |
| 73 | no-c0ad599a34d5 | projection | 5.7298 | 2154732 | 1231 | traits vocaux-dépendants: 0 |
| 74 | thisiswhatyoucamefor-9ebc394c8505 | projection | 9.6229 | 4197757 | 2485 | traits vocaux-dépendants: 0 |
| 75 | cantstopthefeeling-a677c2358475 | projection | 7.7211 | 3770989 | 2184 | traits vocaux-dépendants: 0 |
| 76 | heathens-f861cdc29d5b | projection | 8.8568 | 3462449 | 2057 | traits vocaux-dépendants: 0 |
| 77 | closer-be2cc8173b09 | projection | 5.8048 | 2490160 | 1427 | traits vocaux-dépendants: 0 |
| 78 | 24kmagic-c9562db30d63 | projection | 9.1744 | 4038707 | 2401 | traits vocaux-dépendants: 0 |
| 79 | millionreasons-42ab8ffef36e | projection | 3.0104 | 546105 | 294 | traits vocaux-dépendants: 0 |
| 80 | ifeelitcoming-75e22c71e694 | projection | 11.1268 | 3611653 | 2131 | traits vocaux-dépendants: 0 |
| 81 | lastchristmas-d14c5551c8d2 | projection | 22.7806 | 9416005 | 5537 | traits vocaux-dépendants: 0 |
| 82 | shapeofyou-ba2f050b1206 | projection | 5.4834 | 1672364 | 945 | traits vocaux-dépendants: 0 |
| 83 | chainedtotherhythm-0edb9a9a3184 | projection | 13.1774 | 4509601 | 2695 | traits vocaux-dépendants: 0 |
| 84 | perfect-39406821f2d1 | projection | 4.4072 | 1418386 | 807 | traits vocaux-dépendants: 0 |
| 85 | attention-56f0dd89532b | projection | 7.3477 | 2375401 | 1397 | traits vocaux-dépendants: 0 |
| 86 | thunder-85aebd86e1d8 | projection | 29.5216 | 14562196 | 8284 | traits vocaux-dépendants: 0 |
| 87 | havana-38561f0b5959 | projection | 17.7326 | 8023589 | 4681 | traits vocaux-dépendants: 0 |
| 88 | lookwhatyoumademedo-da44417224ee | projection | 24.4367 | 9999470 | 5829 | traits vocaux-dépendants: 0 |
| 89 | toogoodatgoodbyes-bb4be80c6ffc | projection | 2.3371 | 514849 | 281 | traits vocaux-dépendants: 0 |
| 90 | notearslefttocry-527b9e24b9d3 | projection | 4.4054 | 1502386 | 847 | traits vocaux-dépendants: 0 |
| 91 | girlslikeyou-be3770df0d03 | projection | 14.23 | 7994404 | 4665 | traits vocaux-dépendants: 0 |
| 92 | highhopes-f025a87af509 | projection | 8.7991 | 2033050 | 1193 | traits vocaux-dépendants: 0 |
| 93 | withoutme-0965021130f0 | projection | 6.0842 | 2322628 | 1338 | traits vocaux-dépendants: 0 |
| 94 | talk-94133925e4fd | projection | 4.3392 | 1513894 | 870 | traits vocaux-dépendants: 0 |
| 95 | sucker-a0fbfb1c88a6 | projection | 7.1755 | 3100453 | 1762 | traits vocaux-dépendants: 0 |
| 96 | badguy-f3b86f48cc7b | projection | 4.106 | 1544798 | 848 | traits vocaux-dépendants: 0 |
| 97 | me-9eb6b7741447 | projection | 6.2768 | 2092509 | 1184 | traits vocaux-dépendants: 0 |
| 98 | truthhurts-c46a6d75c12d | projection | 4.0722 | 1151882 | 632 | traits vocaux-dépendants: 0 |
| 99 | ificanthaveyou-b7045588bca5 | projection | 4.9668 | 1961318 | 1107 | traits vocaux-dépendants: 0 |
| 100 | someoneyouloved-1a7e3c0b2824 | projection | 2.7247 | 411984 | 214 | traits vocaux-dépendants: 0 |

## Limites publiées

- Genre source non vérifié indépendamment (étiquettes lyrics_source_genre_tags publiées telles quelles).
- chart_year = année de classement (première observation Hot 100), jamais année de sortie ; les années de sortie déclarées par la source paroles sont publiées séparément, non vérifiées.
- Répétitions publiées comme répétitions mesurées (exact_recurrence/maximal_recurrence/période de mesure) ; jamais nommées couplet/refrain ni promues en forme.
- Traits marqués vocal_dependent=1 : identification vocale non établie pour ce lot MIDI seul ; pondération/exclusion du lookup principal décidée en 54.6.
- Niveau d'évidence traits : les charges observed ne sont pas expansées dans le rapport ; les médianes publiées portent sur les comptes, positions (ticks) et portées des facettes, pas sur des valeurs observed (tempo en µs/noire notamment non porté à ce niveau).
- MIDI seul analysé (aucun audio, partition ni parole) ; biais de sélection du lot hérité de 54.3/54.4.
- Biais de sélection hérité (rappel mesure 54.4) : tranche la plus chartée (`song_top5`), étiquetée `pop` par la source paroles, ≥3 canaux sonores — non représentative du corpus, du Hot 100 ni de la pop.
