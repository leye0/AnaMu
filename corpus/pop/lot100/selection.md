# Lot 100 pop Billboard — sélection publiée (chantier 54)

Sélection déterministe et rejouable depuis le seul catalogue committé (`manifest.json` + `entries/*.json.gz`, sha256 des shards vérifiés contre le manifeste). Aucune donnée privée, aucun run musical. Générée par `corpus/pop/tools/pop_lot100_selection.py` ; régénérer avec `python3 corpus/pop/tools/pop_lot100_selection.py`, vérifier avec `--check`.

## Source

- Manifeste : `corpus/pop/manifest.json`, sha256 `2c4d7d3ded455494b11fd2079933eb123b18e5e096dbe23baae8ab0d4b4fce20` (13467 octets), 27 shards d'entrées, 1331 entrées catalogue.
- Qualité de la preuve Billboard (manifeste) : `third_party_mirror_exact_title_and_credit_match_not_independently_audited`.

## Filtres (séquentiels) et entonnoir

| Étape | Critère | En entrée | Retenues | Rejetées à cette étape |
|---|---|---:|---:|---:|
| `priority_song_top5` | priority != 'song_top5' | 1331 | 292 | 1039 |
| `genre_tag_pop_in_lyrics_source` | 'pop' absent from lyrics_source_genre_tags | 292 | 118 | 174 |
| `sounding_channel_count_gte_3` | midi_inventory.sounding_channel_count < 3 or missing | 118 | 114 | 4 |
| `midi_sha256_present` | files.score.mid.sha256 missing | 114 | 114 | 0 |

Ordre de prise (stable) : première observation Hot 100 croissante (`first_observed_hot100_date`, NULL en dernier), artiste normalisé (NFKD, diacritiques/casse/ponctuation repliés), titre normalisé, id catalogue. Prise des 100 premières ; éligibles avant coupe : **114**.

Coupe : dernière retenue `someoneyouloved-1a7e3c0b2824` (2019-05-25) ; première exclue au-delà de la coupe `youneedtocalmdown-c41302175457` (2019-06-29).

## Motifs d'exclusion (premier motif séquentiel ; effectifs autonomes par filtre)

| Motif | Nombre |
|---|---:|
| `priority_song_top5` | 1039 |
| `genre_tag_pop_in_lyrics_source` | 174 |
| `sounding_channel_count_gte_3` | 4 |
| `midi_sha256_present` | 0 |
| `beyond_cut_rank_gt_100` | 14 |

Effectifs autonomes (chaque filtre pris isolément sur les 1331 entrées) :

| Filtre | Échouent ce filtre seul |
|---|---:|
| `priority_song_top5` | 1039 |
| `genre_tag_pop_in_lyrics_source` | 765 |
| `sounding_channel_count_gte_3` | 280 |
| `midi_sha256_present` | 0 |

**Biais de sélection (à porter dans chaque livrable ultérieur du chantier)** : ce lot est la tranche la plus chartée (top 5 Billboard), la mieux étiquetée (`pop` dans les étiquettes de la source de paroles) et la mieux transcrite (≥ 3 canaux sonores, sha256 MIDI présent, premières observations Hot 100 les plus anciennes après les filtres) du corpus committé. Ce n'est ni un échantillon représentatif du corpus, ni du Hot 100, ni de la pop.

Années de classement / première observation Hot 100 des retenues : 2011–2019.

## Honnêtetés

- Genre : étiquettes source telles quelles (`lyrics_source_genre_tags`), statut `pop_genre_independently_verified` porté par chanson ; aucun genre promu.
- Année libellée « année de classement / première observation Hot 100 » ; ce n'est jamais une année de sortie. Les années déclarées par la source de paroles (`release_years_declared_by_lyrics_source`) sont portées séparément, non vérifiées de façon indépendante.
- Preuve Billboard : `song_chart_evidence` du catalogue (date/rang, miroir tiers — voir qualité ci-dessus).

## Les 100 identités retenues

| Rang | Id catalogue | Titre | Artiste | sha256 MIDI | Preuve Billboard (date / rang) | Année de classement / première observation Hot 100 | Genre source |
|---:|---|---|---|---|---|---|---|
| 1 | `partyrockanthem-c9956e958f60` | Party Rock Anthem | LMFAO Featuring Lauren Bennett & GoonRock | `92a38e26501aac87b21544ebc8a4b972c7690a8a015a8ec51e39092acb7ff0dc` | 2011-07-16 / 1 | 2011 (2011-02-12) | pop |
| 2 | `setfiretotherain-5a2d480de51a` | Set Fire To The Rain | Adele | `cdf8aeb3315a4744b7fe57f4b6a65c1665a86e0b19964eb8e9f6e6819fe72835` | 2012-02-04 / 1 | 2011 (2011-03-12) | pop |
| 3 | `onthefloor-337c184aa238` | On The Floor | Jennifer Lopez Featuring Pitbull | `e19712f5385401d3bc2215e65bcc4d12332d763c29d9310182b02889289bf3e8` | 2011-05-21 / 3 | 2011 (2011-03-12) | pop |
| 4 | `tilltheworldends-24274cceaec9` | Till The World Ends | Britney Spears Featuring Nicki Minaj & Ke$ha | `1d3053c2a0a21d349a29afd911e3ca617ead101acbc46c59cdcbc530138b1ab7` | 2011-05-14 / 3 | 2011 (2011-03-19) | pop |
| 5 | `givemeeverything-385e027c60db` | Give Me Everything | Pitbull Featuring Ne-Yo, Afrojack & Nayer | `e5c96c6b47652a390620bdaf34035035727deccf0c2369441ca58052f675c634` | 2011-07-09 / 1 | 2011 (2011-04-16) | pop |
| 6 | `pumpedupkicks-3bbc3682723f` | Pumped Up Kicks | Foster The People | `59a7b84eb526b04ca64b6adeb6d81746df773c2b7e8aab1488c943dc7c2cec44` | 2011-09-10 / 3 | 2011 (2011-05-14) | pop |
| 7 | `theedgeofglory-c3ab87006dbc` | The Edge Of Glory | Lady Gaga | `0dc854d559d7cd3bf8f294eb49360fb960927872ae8fc32e92c96f036100b60d` | 2011-05-28 / 3 | 2011 (2011-05-28) | pop |
| 8 | `moveslikejagger-4f7706c06696` | Moves Like Jagger | Maroon 5 Featuring Christina Aguilera | `35231d1191365475f36364b46a6a2d6438b44a9c4ce5eadcaff4a455a73b1fda` | 2011-09-10 / 1 | 2011 (2011-07-09) | pop |
| 9 | `turnmeon-3f6384b1987e` | Turn Me On | David Guetta Featuring Nicki Minaj | `68591b7403cbaedca3e19bf45eceaaec73ffebe4d94c84665798eb0a9b478013` | 2012-02-04 / 4 | 2011 (2011-09-17) | pop |
| 10 | `withoutyou-3ac9a4117639` | Without You | David Guetta Featuring Usher | `9e27ce1eedffcbf3b2aefe012afeb29d4c83449e03372d3170cf9f6529f17a92` | 2011-11-26 / 4 | 2011 (2011-09-17) | pop |
| 11 | `sexyandiknowit-70914e43c1bb` | Sexy And I Know It | LMFAO | `2c0276baebef00cdaea667bb6560dcba7eb91da654092c033d0451c580de9bb2` | 2012-01-07 / 1 | 2011 (2011-09-17) | pop |
| 12 | `wefoundlove-21c8c63bb1ab` | We Found Love | Rihanna Featuring Calvin Harris | `00cf1e5cb3b171e0006199102ddff0cc026d7d7f76b8046775cb7cd30a29630a` | 2011-11-12 / 1 | 2011 (2011-10-08) | pop |
| 13 | `itwillrain-7a811931c4ed` | It Will Rain | Bruno Mars | `f454a49fef04b3cd5dfc3061eaf4eb28a66b91fd94c09a78963ee017ac5133f8` | 2011-12-10 / 3 | 2011 (2011-10-15) | pop |
| 14 | `strongerwhatdoesntkillyou-c73d6aff96d4` | Stronger (What Doesn't Kill You) | Kelly Clarkson | `43bebca386678f96a9ebec8f35ef751330d3b45003548a24f2df9a4439814324` | 2012-02-18 / 1 | 2011 (2011-11-12) | pop |
| 15 | `wherehaveyoubeen-7fb582730879` | Where Have You Been | Rihanna | `fe0cf1232bcb0ec22c384d85aa51989738198b46fa56d1955ceaa15e2d6bb519` | 2012-07-07 / 5 | 2011 (2011-12-10) | pop |
| 16 | `weareyoung-5e787616048e` | We Are Young | fun. Featuring Janelle Monae | `2614b2498c50ae78b3fb7b65753fa5489201c5a85296f3adc0f3f24691f5fd90` | 2012-03-17 / 1 | 2011 (2011-12-24) | pop |
| 17 | `somebodythatiusedtoknow-ef687df3ee24` | Somebody That I Used To Know | Gotye Featuring Kimbra | `f31ab73cb1fbcf977a5538dbe121ab5e59666d6eeffdcf22c5ef26a9821ccbf4` | 2012-04-28 / 1 | 2012 (2012-01-21) | pop |
| 18 | `gladyoucame-a7060fda7950` | Glad You Came | The Wanted | `5be1f2ddcd197d941fc0b392a2621179a4488c67ad06cf02c2cb77a5847fca61` | 2012-03-31 / 3 | 2012 (2012-01-28) | pop |
| 19 | `partofme-1c8cbe6ae86d` | Part Of Me | Katy Perry | `d516cb31fe08d9fd0b37357a4f8fe80948a5b12f51e7a86e3d3ab9bd9ba7a2a1` | 2012-03-03 / 1 | 2012 (2012-03-03) | pop |
| 20 | `starships-f1c141434c3e` | Starships | Nicki Minaj | `478cab0942e730eb7ac624424bec6f8f386ff5797463b9f9086929d58689b26f` | 2012-04-07 / 5 | 2012 (2012-03-03) | pop |
| 21 | `whatmakesyoubeautiful-8c73f3d40d9b` | What Makes You Beautiful | One Direction | `07a3433176c1ca3f92a263474ee949226b4f3396828066ce251eeb0d966c2dd8` | 2012-04-21 / 4 | 2012 (2012-03-03) | pop |
| 22 | `callmemaybe-9cb27aaf2cae` | Call Me Maybe | Carly Rae Jepsen | `895812b79c39cf8d1015e725b70f08c8bdcf8d9cff1e3544f3789024ef93ab16` | 2012-06-23 / 1 | 2012 (2012-03-10) | pop |
| 23 | `payphone-10ad1f72c914` | Payphone | Maroon 5 Featuring Wiz Khalifa | `80dbb446a7fdadb9aef38dd7fdcd863a190a8d945196dbf70be195b0a3ed548a` | 2012-05-26 / 2 | 2012 (2012-05-05) | pop |
| 24 | `wideawake-e6c29fc08166` | Wide Awake | Katy Perry | `a4c9cdb956b433d6ab06b2c9e3a7b3eb84296aeea70d32979f26fcf6660aff39` | 2012-08-11 / 2 | 2012 (2012-06-09) | pop |
| 25 | `onemorenight-fcdf00fe31e1` | One More Night | Maroon 5 | `70f088717630121ca401478b952468e7508d619b6c3508d984555660b0fa5df8` | 2012-09-29 / 1 | 2012 (2012-07-07) | pop |
| 26 | `weareneverevergettingbacktogether-14f3223b8144` | We Are Never Ever Getting Back Together | Taylor Swift | `0be135c6730544ac6f3e6de041b75421a97554e1263a7d9cbf42707019cf5b57` | 2012-09-01 / 1 | 2012 (2012-08-25) | pop |
| 27 | `livewhilewereyoung-408eb2677ce9` | Live While We're Young | One Direction | `90f9d89424f1db80e33ccb3e08ba4ce88f69c0d542e526885fc03290bca33398` | 2012-10-20 / 3 | 2012 (2012-10-20) | pop |
| 28 | `iknewyouweretrouble-058a3b574723` | I Knew You Were Trouble. | Taylor Swift | `59f35f6ee2156ddbf00d0cf73514ed13dca1ededf5f75f7aa2a7a55cdaaf38da` | 2013-01-12 / 2 | 2012 (2012-10-27) | pop |
| 29 | `wheniwasyourman-47f89149c972` | When I Was Your Man | Bruno Mars | `78993af9c4d13ec3e0e7c9763f881e04c144dd08cff14067b07d5327b8ab150c` | 2013-04-20 / 1 | 2012 (2012-12-22) | pop |
| 30 | `suittie-1411a28a01fb` | Suit & Tie | Justin Timberlake Featuring JAY Z | `985a05d422e3c41d4c3054650b3bff0d593b4f32c0c431d3f6b499642fa9ed30` | 2013-04-06 / 3 | 2013 (2013-01-26) | pop |
| 31 | `stay-36419e7eeff8` | Stay | Rihanna Featuring Mikky Ekko | `48f79045dab481f02ee8c3bf30108a9770f07bf916e30af2a26d350819d93269` | 2013-03-02 / 3 | 2013 (2013-02-23) | pop |
| 32 | `getlucky-6a6c8760bf60` | Get Lucky | Daft Punk Featuring Pharrell Williams | `98794198e93c783eb92b6a04990cc47a8cbb0bc4af934c4a0ac26d474d188979` | 2013-06-29 / 2 | 2013 (2013-05-04) | pop |
| 33 | `treasure-62fc3d130797` | Treasure | Bruno Mars | `b09fc7be49d99c834098d7ea0c4cfc511c4ffcbf380f5e190762ce0c186c5864` | 2013-08-03 / 5 | 2013 (2013-06-01) | pop |
| 34 | `wakemeup-8515f9c93981` | Wake Me Up! | Avicii | `e925bc2363f47139b4faeee7de9e3b32fc8c6234936975297db837669119ac49` | 2013-10-05 / 4 | 2013 (2013-07-13) | pop |
| 35 | `royals-73be9d82a599` | Royals | Lorde | `8a686431d265f0c3d57a57874571fb43c91afac1af319be254463f5f4e08f3fe` | 2013-10-12 / 1 | 2013 (2013-07-20) | pop |
| 36 | `lethergo-4acc8758e160` | Let Her Go | Passenger | `daed90c5f37ec22c1d8638107948ce222a85e8e7a1ec06361956a9bfa99a2b40` | 2014-02-22 / 5 | 2013 (2013-08-17) | pop |
| 37 | `roar-6276ae2f085e` | Roar | Katy Perry | `5c314e88735f832dc01915e3a18c5f54a35ea4e7c0c3b1a66510c8cba8ca9347` | 2013-09-14 / 1 | 2013 (2013-08-24) | pop |
| 38 | `pompeii-5d9044835b98` | Pompeii | Bastille | `15887b09f48db3c9348ff50b9224ddb5c1c6bf11cad444588a3b4893e4e3074c` | 2014-03-15 / 5 | 2013 (2013-08-31) | pop |
| 39 | `applause-b7a6351f009b` | Applause | Lady Gaga | `b0878bf4199a700914cfafd51b57ebe121d18ba62b816eb3e743f9c35b2aec7c` | 2013-09-07 / 4 | 2013 (2013-08-31) | pop |
| 40 | `wreckingball-a2b002cdbcea` | Wrecking Ball | Miley Cyrus | `5dd491d45da6951c75ffe78c50f9e43b20573be51281bcef6a769b8be1341c4b` | 2013-09-28 / 1 | 2013 (2013-09-07) | pop |
| 41 | `darkhorse-952bd2449b6f` | Dark Horse | Katy Perry Featuring Juicy J | `28f10fbfc787959fdb3f54adfde6350e7bbcdd5d89ecd9f52092ff1c909c3ed2` | 2014-02-08 / 1 | 2013 (2013-10-05) | pop |
| 42 | `timber-4bd77a6e0fbc` | Timber | Pitbull Featuring Ke$ha | `3416d48c628847d59d65cb1f0c00a6684d03caafe7304b3ccf972b99fe35252a` | 2014-01-18 / 1 | 2013 (2013-10-26) | pop |
| 43 | `letitgo-d423081f5a1b` | Let It Go | Idina Menzel | `ceb9825199cdde047aceeb7a5d90c69c59a991c4013cd67b8860aac1aee5d9f8` | 2014-04-05 / 5 | 2013 (2013-12-14) | pop |
| 44 | `happy-dddfa7cce942` | Happy | Pharrell Williams | `c05a71e98f58b3696d8e5352fb00ac4223dab032f6b699f5a1c47c4bc9058da5` | 2014-03-08 / 1 | 2014 (2014-01-18) | pop |
| 45 | `rude-600e2c9366be` | Rude | MAGIC! | `780b59b1c4e190b1812f0143327e3e20a74d7b4343da2b62fede6654f04fc0f9` | 2014-07-26 / 1 | 2014 (2014-05-10) | pop |
| 46 | `problem-0f027fca7b3c` | Problem | Ariana Grande Featuring Iggy Azalea | `c4c142de4af16965e7e64236980b8cdc4d377c640e00df1d96502c28d5b78122` | 2014-06-07 / 2 | 2014 (2014-05-17) | pop |
| 47 | `wiggle-e07a974a4d10` | Wiggle | Jason Derulo Featuring Snoop Dogg | `f63871f5af5b867614403deba6420421095a76dc83e7d14202677081efc72cb7` | 2014-06-21 / 5 | 2014 (2014-05-17) | pop |
| 48 | `imnottheonlyone-7e67fde6d8a9` | I'm Not The Only One | Sam Smith | `b94614e9862354d1b87df06f1ca013b718c6473a47c3c7e9398628e0ba71075d` | 2014-12-27 / 5 | 2014 (2014-06-21) | pop |
| 49 | `breakfree-9e6d10fd0686` | Break Free | Ariana Grande Featuring Zedd | `f6c088979831e7585affddaccd8f9389c44f670c617e0f607a4d6d66d858e095` | 2014-08-30 / 4 | 2014 (2014-07-19) | pop |
| 50 | `allaboutthatbass-6cf7ee1766d4` | All About That Bass | Meghan Trainor | `db651f9a04a0795b0b79a0ce4e961aa6d2c728fb3d55801e779e8a8ee0d55c81` | 2014-09-20 / 1 | 2014 (2014-07-26) | pop |
| 51 | `takemetochurch-6c10304a975e` | Take Me To Church | Hozier | `dab58e05c15cea72ccb73f6e5cf16dab035adbba992c933be9af8ecca4fd5fd0` | 2014-12-20 / 2 | 2014 (2014-08-30) | pop |
| 52 | `animals-2f122c8c10f2` | Animals | Maroon 5 | `233b0c1eaa54579a9d93f45207e183862c43d8514b17ec096026172c973ef50c` | 2014-11-22 / 3 | 2014 (2014-09-06) | pop |
| 53 | `shakeitoff-a1c2d519cbe1` | Shake It Off | Taylor Swift | `4afd039ebdaebcb4b3045beee0f5ea4bbfafb478c31832a5838dd41322e49c81` | 2014-09-06 / 1 | 2014 (2014-09-06) | pop |
| 54 | `thinkingoutloud-abb363377159` | Thinking Out Loud | Ed Sheeran | `2c40ee67204b0fb0877df69e181e38d7c1fdb39f657bff199e1321560f951db6` | 2015-01-31 / 2 | 2014 (2014-10-25) | pop |
| 55 | `lipsaremovin-4b1d2117fffb` | Lips Are Movin | Meghan Trainor | `7370224b82b1a339915b1b9db0707a4c7e63ffc4ea24241f145e309476cb4f73` | 2014-12-27 / 4 | 2014 (2014-11-08) | pop |
| 56 | `blankspace-32bead03f483` | Blank Space | Taylor Swift | `00fb3582bb5107c479f98c9e175270b647a6c6fb027c601daca401eea49f639e` | 2014-11-29 / 1 | 2014 (2014-11-15) | pop |
| 57 | `wildestdreams-2b73e320c2b3` | Wildest Dreams | Taylor Swift | `4fc1ce6a0224b7664ea9baef08f63b6b58b9a215da2309b2c2754c208bc244a9` | 2015-11-07 / 5 | 2014 (2014-11-15) | pop |
| 58 | `badblood-5adcf26a8f14` | Bad Blood | Taylor Swift Featuring Kendrick Lamar | `e01afa5ae191d6ac18fe0517831a96285e7831747876cc1877393b72f7940d09` | 2015-06-06 / 1 | 2014 (2014-11-15) | pop |
| 59 | `lovemelikeyoudo-37b45121d619` | Love Me Like You Do | Ellie Goulding | `3c2441b49c7b87451d3e2cb7ed36767504f554a0f1b71f12e75b7af7a2a5509c` | 2015-03-07 / 3 | 2015 (2015-01-24) | pop |
| 60 | `wanttowantme-07119d3d2aed` | Want To Want Me | Jason Derulo | `f6a99c4e6275a1235b95725930a7c8d198205875250612676ac1f60df90ab17a` | 2015-06-20 / 5 | 2015 (2015-03-28) | pop |
| 61 | `cheerleader-29f831f81aa7` | Cheerleader | OMI | `1c0522d720a33e2910392981635c2f005c9b38140e0f28f2430e0a7410aff6cf` | 2015-07-25 / 1 | 2015 (2015-05-09) | pop |
| 62 | `stitches-5fd8547b88b8` | Stitches | Shawn Mendes | `de30a8073b0eb7b68b786d7d7f3214eefe98da0942812827d09adfa7bc164bd8` | 2015-11-07 / 4 | 2015 (2015-06-13) | pop |
| 63 | `cantfeelmyface-42c39c833353` | Can't Feel My Face | The Weeknd | `baf92f569cad0dbb4e7316dbcdb8987081e1ee96c20a935cfbe6b8097116e8e6` | 2015-08-22 / 1 | 2015 (2015-06-27) | pop |
| 64 | `goodforyou-ae6d02888b0b` | Good For You | Selena Gomez Featuring A$AP Rocky | `3b653fda5499806c00d7b869621bf48fa84bbeb79e927bb3ac6dd09188a23020` | 2015-10-03 / 5 | 2015 (2015-07-11) | pop |
| 65 | `here-d257e93df750` | Here | Alessia Cara | `3da7723b6cb256e2d72b3f442fd36d838ab37be50a94a8b9befd3e02c7f9f38d` | 2016-02-06 / 5 | 2015 (2015-08-22) | pop |
| 66 | `dragmedown-05997f8d3f98` | Drag Me Down | One Direction | `0ee24aefd7a9248664ddc198f358592bac6a43d93cb9f08369a47e952ec8e036` | 2015-08-22 / 3 | 2015 (2015-08-22) | pop |
| 67 | `whatdoyoumean-e3ef45784ea2` | What Do You Mean? | Justin Bieber | `da7cd7f0207fc602c5f327185d8393100d8c23fb7266aa1465e8128d9dc88c3c` | 2015-09-19 / 1 | 2015 (2015-09-19) | pop |
| 68 | `hello-d3ad1f6cfd1c` | Hello | Adele | `481e398a3c4b5794578b675694bf42a284fdaa57cf7230ebdbb0108f8f947ac9` | 2015-11-14 / 1 | 2015 (2015-11-14) | pop |
| 69 | `sorry-30d5a5650e73` | Sorry | Justin Bieber | `d2d047f1e5a0e2f7b76e3b18735e6e7c930249094d856ac180bd5815df110189` | 2016-01-23 / 1 | 2015 (2015-11-14) | pop |
| 70 | `loveyourself-8facd4cb0d1e` | Love Yourself | Justin Bieber | `87fda7d0c110e55530f70dd2870bcc07585a08b715e64e0e9f2b8683a4375264` | 2016-02-13 / 1 | 2015 (2015-12-05) | pop |
| 71 | `7years-97b9a0657aee` | 7 Years | Lukas Graham | `cae0816ce41143d0a84f3f8a8db8686fb48ca2f31f52097fb0718ea0db52bf01` | 2016-04-09 / 2 | 2016 (2016-02-06) | pop |
| 72 | `dontletmedown-4d08b9ac7c6b` | Don't Let Me Down | The Chainsmokers Featuring Daya | `0e07d924f0c8f5cee5030e53cb07df8889a98322d6ad2e83adae00787c8d1618` | 2016-07-16 / 3 | 2016 (2016-02-27) | pop |
| 73 | `no-c0ad599a34d5` | No | Meghan Trainor | `bb7ff441362923f038b24e0c1df94fdb8fb2a71f85b780a4d52285d04595b244` | 2016-04-16 / 3 | 2016 (2016-03-26) | pop |
| 74 | `thisiswhatyoucamefor-9ebc394c8505` | This Is What You Came For | Calvin Harris Featuring Rihanna | `d206e5ea81c595b7e4e04c8d737f096d4905f9fe92143cda850d5fac34115f2f` | 2016-08-06 / 3 | 2016 (2016-05-21) | pop |
| 75 | `cantstopthefeeling-a677c2358475` | Can't Stop The Feeling! | Justin Timberlake | `da0c96f124dd6c84b2310e6aa295caa56f9db931d2f79cc52f5adca63835d3b7` | 2016-05-28 / 1 | 2016 (2016-05-28) | pop |
| 76 | `heathens-f861cdc29d5b` | Heathens | twenty one pilots | `8b8f6fb0f5176b34006c9e193d8b510012994a026668fb1fd628e48d6f5af67c` | 2016-09-24 / 2 | 2016 (2016-07-09) | pop |
| 77 | `closer-be2cc8173b09` | Closer | The Chainsmokers Featuring Halsey | `1fb0e7c2a803b78c365c79cb15b3ef7ee7e91f29092b1cc8490cc39770345f60` | 2016-09-03 / 1 | 2016 (2016-08-20) | pop |
| 78 | `24kmagic-c9562db30d63` | 24K Magic | Bruno Mars | `57f5f36b397de083fe8a49d39734904b56a9e4a3ff9f704e2657be42279351d6` | 2016-12-10 / 4 | 2016 (2016-10-29) | pop |
| 79 | `millionreasons-42ab8ffef36e` | Million Reasons | Lady Gaga | `fc43abe80526cb99b21fc81f7866121c7ac90946bdb2e09576f574797948dae8` | 2017-02-25 / 4 | 2016 (2016-10-29) | pop |
| 80 | `ifeelitcoming-75e22c71e694` | I Feel It Coming | The Weeknd Featuring Daft Punk | `68e20a59fe88387211380e034543ab3bbc68fd5a6de81f55d39dafc5d9894c80` | 2017-04-15 / 4 | 2016 (2016-12-10) | pop |
| 81 | `lastchristmas-d14c5551c8d2` | Last Christmas | Wham! | `55038c690903564745fd68117cfdd26b9d9b0b62fcc9e4b779ee78a60f681e7b` | 2025-12-13 / 2 | 2017 (2017-01-07) | pop |
| 82 | `shapeofyou-ba2f050b1206` | Shape Of You | Ed Sheeran | `a68dd2fd94973e478552aa1b6a0eb360fa0d9612a18b1318d8dbdfd2bea7693d` | 2017-01-28 / 1 | 2017 (2017-01-28) | pop |
| 83 | `chainedtotherhythm-0edb9a9a3184` | Chained To The Rhythm | Katy Perry Featuring Skip Marley | `4b325d96c10d61214e24b48dae5246362eb52c464ba5c8252b58345cc0c0396a` | 2017-03-04 / 4 | 2017 (2017-03-04) | pop |
| 84 | `perfect-39406821f2d1` | Perfect | Ed Sheeran | `f5c13d92bd17aa8496904da1459ab5c2b59b00adbd42cd5ecce16e0725495ae8` | 2017-12-23 / 1 | 2017 (2017-03-25) | pop |
| 85 | `attention-56f0dd89532b` | Attention | Charlie Puth | `cd9e6caeaffb21a90116da10d8ad9df5aa7218b6c206ae5ee4e33e22e9f273ac` | 2017-08-26 / 5 | 2017 (2017-05-13) | pop |
| 86 | `thunder-85aebd86e1d8` | Thunder | Imagine Dragons | `1b9062845b97e45ac8c6d59cb2eee01edb0d9f7f268cb582b4c59828de960a10` | 2017-12-02 / 4 | 2017 (2017-05-20) | pop, rock |
| 87 | `havana-38561f0b5959` | Havana | Camila Cabello Featuring Young Thug | `aba893a7dfdd1cd945984957e6daba806bfc7a1d4db087ae2ed07f9ba749bbb1` | 2018-01-27 / 1 | 2017 (2017-08-26) | pop |
| 88 | `lookwhatyoumademedo-da44417224ee` | Look What You Made Me Do | Taylor Swift | `8745e63c82d15fda90b245c8f57eb33bffb0f67e80503528a697e919f88d489d` | 2017-09-16 / 1 | 2017 (2017-09-09) | pop |
| 89 | `toogoodatgoodbyes-bb4be80c6ffc` | Too Good At Goodbyes | Sam Smith | `8c9fc798e444b1c7eab67156ee6e63388bbcf50e9430d7f8e659c36b8e889f6a` | 2017-11-25 / 4 | 2017 (2017-09-30) | pop |
| 90 | `notearslefttocry-527b9e24b9d3` | No Tears Left To Cry | Ariana Grande | `9988d1c29fa2539fa6fd43abb9d9221e380c5c7d8d32181e826757c7b72f08d2` | 2018-05-05 / 3 | 2018 (2018-05-05) | pop |
| 91 | `girlslikeyou-be3770df0d03` | Girls Like You | Maroon 5 Featuring Cardi B | `ff50b6e399e9eed00922e46cc54f3b53fc084ab4418fbbba1708059ec370ade2` | 2018-09-29 / 1 | 2018 (2018-06-09) | pop |
| 92 | `highhopes-f025a87af509` | High Hopes | Panic! At The Disco | `1d8eb6e89689d65fc380febd7d6f9491d0b2871194e964409c190d4573e32e48` | 2019-01-26 / 4 | 2018 (2018-06-09) | pop |
| 93 | `withoutme-0965021130f0` | Without Me | Halsey | `ade6a6ad8b1b5c1bbc52c6e1b37ddfd90769a9a6dc2239736945a7213e8ec0df` | 2019-01-12 / 1 | 2018 (2018-10-20) | pop |
| 94 | `talk-94133925e4fd` | Talk | Khalid | `54479f6476fcff362a1bc7e579d897931cd1575deecedb11583e78c2568c7fe4` | 2019-06-08 / 3 | 2019 (2019-02-23) | pop |
| 95 | `sucker-a0fbfb1c88a6` | Sucker | Jonas Brothers | `75ae6f4275b927bffc0f4f6ea14c65219b0d8f8271d9b8034aaf05af50adf3ea` | 2019-03-16 / 1 | 2019 (2019-03-16) | pop |
| 96 | `badguy-f3b86f48cc7b` | Bad Guy | Billie Eilish | `6126947e08aa4a3a59e9afa612b549c309011d4517dc4a01d7039e6f6057c163` | 2019-08-24 / 1 | 2019 (2019-04-13) | pop |
| 97 | `me-9eb6b7741447` | ME! | Taylor Swift Featuring Brendon Urie | `3b9e6c7fb320b3b89b93e549ea8eecc84927a950e9a01f9e60c93905408158f2` | 2019-05-11 / 2 | 2019 (2019-05-04) | pop |
| 98 | `truthhurts-c46a6d75c12d` | Truth Hurts | Lizzo | `5639ce047d786306625036f698e153aa4dd585e086abeffa8a03c9b061f0c6c0` | 2019-09-07 / 1 | 2019 (2019-05-18) | pop |
| 99 | `ificanthaveyou-b7045588bca5` | If I Can't Have You | Shawn Mendes | `c3650b5dde12d9ab9518b25804383c5c030c298e85312b5415ae6081c63e82e6` | 2019-05-18 / 2 | 2019 (2019-05-18) | pop |
| 100 | `someoneyouloved-1a7e3c0b2824` | Someone You Loved | Lewis Capaldi | `f1e80c2ae5e8b270ee4ae967f9f71e69cc4dd234e6f9abdc8a20231c2bdc275a` | 2019-11-02 / 1 | 2019 (2019-05-25) | pop |

## Éligibles au-delà de la coupe

| Rang complet | Id catalogue | Titre | Artiste | Première observation Hot 100 | sha256 MIDI | Motif |
|---:|---|---|---|---|---|---|
| 101 | `youneedtocalmdown-c41302175457` | You Need To Calm Down | Taylor Swift | 2019-06-29 | `d68f247aa508589b0898631acca6825220f50a58b6061d49e769ec5c35e9b8e1` | eligible_but_beyond_the_100_cut |
| 102 | `cruelsummer-6db7bb48af32` | Cruel Summer | Taylor Swift | 2019-09-07 | `b35d94874d27283d1565aaf7939a9207bf55480fbdc619d49d79a62ecdae36aa` | eligible_but_beyond_the_100_cut |
| 103 | `circles-9987bff74bc3` | Circles | Post Malone | 2019-09-14 | `4f9671414dfe5e42494eb981bf904bee7ba43bce14e3f351d24bd023b51ea524` | eligible_but_beyond_the_100_cut |
| 104 | `memories-e38b97e62f4a` | Memories | Maroon 5 | 2019-10-05 | `2831ebebeae126c5bae2b9490699fde9b055dc5e381bfab281c0d2595bf0187b` | eligible_but_beyond_the_100_cut |
| 105 | `dancemonkey-eebd86e510af` | Dance Monkey | Tones And I | 2019-10-19 | `9418bf87c83bb1a52b25db3fd2abb9dfa606fddc14de5a460304014e72707084` | eligible_but_beyond_the_100_cut |
| 106 | `dontstartnow-71e60054d8f9` | Don't Start Now | Dua Lipa | 2019-11-16 | `f31ffca8f103ad0ccb8dd249d09d364fedda1ae8f2bc6b5aeb741b66099815ab` | eligible_but_beyond_the_100_cut |
| 107 | `watermelonsugar-805f17cbb6bb` | Watermelon Sugar | Harry Styles | 2019-11-30 | `e904f71e4ecb8db65b7781679b9b29d90e52b34583c51bc810dd689e3a129fd6` | eligible_but_beyond_the_100_cut |
| 108 | `blindinglights-d50b471f3feb` | Blinding Lights | The Weeknd | 2019-12-14 | `1c92810db063610a24c88716f1636b707f9f01d4c09f51aab5e2496250ad23bc` | eligible_but_beyond_the_100_cut |
| 109 | `sayso-a747bec7e486` | Say So | Doja Cat Featuring Nicki Minaj | 2020-01-18 | `fa4dde4b317c5b4c6d9a02e70d304ac84c216ec9171d1cca22db50f469147607` | eligible_but_beyond_the_100_cut |
| 110 | `stupidlove-ff8f0953a20c` | Stupid Love | Lady Gaga | 2020-03-14 | `bc991e4fbf418889c1f7a6a4bc5a454519c4641601d8f4e799fb2da1fa5d1ffa` | eligible_but_beyond_the_100_cut |
| 111 | `cardigan-04ca8ca26fb0` | Cardigan | Taylor Swift | 2020-08-08 | `843c90098c7c46a80c612cc009d6760252d40afbbad05c1a7602b127064c49ff` | eligible_but_beyond_the_100_cut |
| 112 | `the1-17b29b8d4b36` | The 1 | Taylor Swift | 2020-08-08 | `199f011995a1bdc71e218ef216192040008d39718ea805ade8927d69e0e38089` | eligible_but_beyond_the_100_cut |
| 113 | `dynamite-a474eeed265f` | Dynamite | BTS | 2020-09-05 | `12af7b6bc204d8ae3255bb6da03c0b2615d66ddbaa0e3700bf1aac6dbdc21095` | eligible_but_beyond_the_100_cut |
| 114 | `levitating-f9e5cc57a380` | Levitating | Dua Lipa | 2020-10-17 | `ae5610ba4cb8c9636db11e185e4afc2058de59e7448f90eeed3ad4a00af50b1b` | eligible_but_beyond_the_100_cut |
