# Lot 100 pop Billboard — rejeu reproductible depuis les projections committées (chantier 54, validation)

## Contribution à l'usage idéal

Ce rejeu prouve, sans aucune donnée privée, l'usage « interroger la mémoire empirique » : depuis les seules projections committées du lot, un compositeur ou un outil externe peut demander quels traits mesurés caractérisent une période (année ou plage de classement) ou un artiste présent dans le lot, avec effectifs et écart au reste, et quelles chansons partagent un faisceau de traits donné — réponses déterministes, citées (titre, artiste, sha256 MIDI, preuve Billboard datée), avec dénominateurs, limites, biais du lot et échecs nommés, et sans aucun passage copié d'une œuvre source. Le garde-fou [`analysis/validation/r54_pop_lookup_guard.py`](../../analysis/validation/r54_pop_lookup_guard.py) rejoue tout cela en une commande bornée et échoue si une réponse omet un effectif, une citation ou une limite, ou si un MIDI, des paroles ou un rapport complet du lot apparaît dans l'arbre committé.

## Protocole de rejeu (borné, sans données sources)

- Entrées lues par le rejeu : uniquement `corpus/pop/lot100/projections.json` (sha256 `190f097c0a6ae1f4df08d3584fd06608bcb9d7407f0c5cb4b3961235fe41e180`, 3590288 octets, schéma `anamu-pop-lot100-projections/v1`), `mesure.json` et ce fichier `rejeu.md` lui-même. Aucun accès à `~/projects/anamu-data/pop/`, aucun MIDI relu, aucune ré-analyse : les rapports complets de 54.5 restent purgés.
- Index : `build_pop_index()` (trait-index v1, bloc additif `pop`), 99 pièces, fingerprint `sha256:4110223f836f35197fd3b8e2f50a543c964628a5f784a161313968e01c469f24`. Le refus nommé de 54.5 est conservé tel quel dans `build_errors` (voir § Échecs nommés).
- Commande unique de validation : `timeout 600 python3 analysis/validation/r54_pop_lookup_guard.py` (sortie bornée sur stdout, code retour 0 seulement si toutes les vérifications passent).
- Empreinte canonique d'une réponse : sha256 du JSON sérialisé en clés triées, séparateurs compactés, `ensure_ascii=False`. Les empreintes ci-dessous sont recalculées par le garde-fou à chaque rejeu ; toute divergence fait échouer le garde-fou.

## Questions canoniques — empreintes des réponses reproduites

| Question | Statut | Effectifs (lot/groupe/reste ou concordantes) | Empreinte canonique sha256 |
|---|---|---|---|
| `periode_annee_2011` | `ok` | 99/16/83 | `1fd54525eecfd8dd4dd2decd3591034e9221f10572bfd48cadda172aeb64f8ee` |
| `periode_plage_2018_2019` | `ok` | 99/11/88 | `37e0f72d58f6400304811b37b2a8fa30537d695648be1bef8de0daa5c71d1587` |
| `artiste_taylor_swift` | `ok` | 99/8/91 | `415ee4f1b135c3f6e1498943d592cf68ee67c64d34ec44fed435182c305844a8` |
| `genre_pop` | `ok_sans_lift` | 99/99/0 | `8007f9e0c38f5d52225727d0eb41c480377de299937b1ad4d27705e38e40f8bb` |
| `faisceau_declared_timing_recurrence` | `ok` | 99/99 concordantes | `f8cdcba8b45ef044b3020e27069d0e45b01fcbbbb441ad056f8dcf3b1ba530fa` |
| `refus_artiste_bruno_mars` | `refus` (`effectif_faible`) | 99/4/95 | `44b4d6f20efc06f34a2c6c14a62c9510b9627c27f0f326a893ae44460aec31e2` |
| `refus_genre_rock` | `refus` (`effectif_faible`) | 99/1/98 | `facdbf4406dd40a778c9b6ecac32310fd98c25c89310f0864d467b7848d60b9e` |
| `refus_annee_2018` | `refus` (`effectif_faible`) | 99/4/95 | `b437076a4ae277d58d466f7c81b55de61d9df1306a7025c3a2b90b2336f89124` |

### Période — année de classement 2011 (top 5 des facettes par lift)

Effectifs : lot 99, groupe 16, reste 83 (médiane des traits totaux par chanson : groupe 1722.0, reste 1505.0). Année toujours libellée « année de classement » (première observation Hot 100), jamais année de sortie. Aucun pourcentage sans dénominateur : fractions `k/N` publiées, lift = proportion du groupe / proportion du reste.

| kind / detector | concepts | groupe k/N | reste k/N | lift | lift_refus | médiane compte (groupe/reste) | médiane span ticks | médiane start ticks | médiane durée (noires) |
|---|---|---|---|---|---|---|---|---|---|
| `reference_layer_change` / `rhythmic_context` | rhythm.reference_projection | 1/16 | 1/83 | 5.1875 | — | 2.0/1.0 | 28800.0 | 180480.0 | 30.0 |
| `rhythmic_preparation_contrast` / `rhythmic_context` | rhythm.preparation_contrast | 5/16 | 11/83 | 2.357955 | — | 3.0/4.0 | 35840.0 | 29696.0 | 140.0 |
| `stable_surface_pulse_readings` / `rhythmic_context` | rhythm.competing_pulse_levels | 5/16 | 12/83 | 2.161458 | — | 6.0/3.0 | 3840.0 | 16320.0 | 8.0 |
| `local_clock_placement_contrast` / `rhythmic_context` | rhythm.interlayer_timing | 4/16 | 11/83 | 1.886364 | — | 1.5/1.0 | 9408.0 | 91904.0 | 20.0 |
| `metric_grouping_change` / `rhythmic_context` | rhythm.metric_grouping_change | 3/16 | 9/83 | 1.729167 | — | 3.0/7.0 | 3840.0 | 10752.0 | 8.0 |

#### Citations complètes — année de classement 2011, groupe complet (16 chansons)

| Titre | Artiste | catalogue_id | sha256 MIDI | Preuve Billboard (date / rang) | Année de classement (première obs. Hot 100) | Genre source |
|---|---|---|---|---|---|---|
| Give Me Everything | Pitbull Featuring Ne-Yo, Afrojack & Nayer | `givemeeverything-385e027c60db` | `e5c96c6b47652a390620bdaf34035035727deccf0c2369441ca58052f675c634` | 2011-07-09 / rang 1 | 2011 (2011-04-16) | pop |
| It Will Rain | Bruno Mars | `itwillrain-7a811931c4ed` | `f454a49fef04b3cd5dfc3061eaf4eb28a66b91fd94c09a78963ee017ac5133f8` | 2011-12-10 / rang 3 | 2011 (2011-10-15) | pop |
| Moves Like Jagger | Maroon 5 Featuring Christina Aguilera | `moveslikejagger-4f7706c06696` | `35231d1191365475f36364b46a6a2d6438b44a9c4ce5eadcaff4a455a73b1fda` | 2011-09-10 / rang 1 | 2011 (2011-07-09) | pop |
| On The Floor | Jennifer Lopez Featuring Pitbull | `onthefloor-337c184aa238` | `e19712f5385401d3bc2215e65bcc4d12332d763c29d9310182b02889289bf3e8` | 2011-05-21 / rang 3 | 2011 (2011-03-12) | pop |
| Party Rock Anthem | LMFAO Featuring Lauren Bennett & GoonRock | `partyrockanthem-c9956e958f60` | `92a38e26501aac87b21544ebc8a4b972c7690a8a015a8ec51e39092acb7ff0dc` | 2011-07-16 / rang 1 | 2011 (2011-02-12) | pop |
| Pumped Up Kicks | Foster The People | `pumpedupkicks-3bbc3682723f` | `59a7b84eb526b04ca64b6adeb6d81746df773c2b7e8aab1488c943dc7c2cec44` | 2011-09-10 / rang 3 | 2011 (2011-05-14) | pop |
| Set Fire To The Rain | Adele | `setfiretotherain-5a2d480de51a` | `cdf8aeb3315a4744b7fe57f4b6a65c1665a86e0b19964eb8e9f6e6819fe72835` | 2012-02-04 / rang 1 | 2011 (2011-03-12) | pop |
| Sexy And I Know It | LMFAO | `sexyandiknowit-70914e43c1bb` | `2c0276baebef00cdaea667bb6560dcba7eb91da654092c033d0451c580de9bb2` | 2012-01-07 / rang 1 | 2011 (2011-09-17) | pop |
| Stronger (What Doesn't Kill You) | Kelly Clarkson | `strongerwhatdoesntkillyou-c73d6aff96d4` | `43bebca386678f96a9ebec8f35ef751330d3b45003548a24f2df9a4439814324` | 2012-02-18 / rang 1 | 2011 (2011-11-12) | pop |
| The Edge Of Glory | Lady Gaga | `theedgeofglory-c3ab87006dbc` | `0dc854d559d7cd3bf8f294eb49360fb960927872ae8fc32e92c96f036100b60d` | 2011-05-28 / rang 3 | 2011 (2011-05-28) | pop |
| Till The World Ends | Britney Spears Featuring Nicki Minaj & Ke$ha | `tilltheworldends-24274cceaec9` | `1d3053c2a0a21d349a29afd911e3ca617ead101acbc46c59cdcbc530138b1ab7` | 2011-05-14 / rang 3 | 2011 (2011-03-19) | pop |
| Turn Me On | David Guetta Featuring Nicki Minaj | `turnmeon-3f6384b1987e` | `68591b7403cbaedca3e19bf45eceaaec73ffebe4d94c84665798eb0a9b478013` | 2012-02-04 / rang 4 | 2011 (2011-09-17) | pop |
| We Are Young | fun. Featuring Janelle Monae | `weareyoung-5e787616048e` | `2614b2498c50ae78b3fb7b65753fa5489201c5a85296f3adc0f3f24691f5fd90` | 2012-03-17 / rang 1 | 2011 (2011-12-24) | pop |
| We Found Love | Rihanna Featuring Calvin Harris | `wefoundlove-21c8c63bb1ab` | `00cf1e5cb3b171e0006199102ddff0cc026d7d7f76b8046775cb7cd30a29630a` | 2011-11-12 / rang 1 | 2011 (2011-10-08) | pop |
| Where Have You Been | Rihanna | `wherehaveyoubeen-7fb582730879` | `fe0cf1232bcb0ec22c384d85aa51989738198b46fa56d1955ceaa15e2d6bb519` | 2012-07-07 / rang 5 | 2011 (2011-12-10) | pop |
| Without You | David Guetta Featuring Usher | `withoutyou-3ac9a4117639` | `9e27ce1eedffcbf3b2aefe012afeb29d4c83449e03372d3170cf9f6529f17a92` | 2011-11-26 / rang 4 | 2011 (2011-09-17) | pop |

### Période — plage d'années de classement 2018–2019 (top 5)

Effectifs : lot 99, groupe 11, reste 88 (médiane des traits totaux par chanson : groupe 1107.0, reste 1725.5). Année toujours libellée « année de classement » (première observation Hot 100), jamais année de sortie. Aucun pourcentage sans dénominateur : fractions `k/N` publiées, lift = proportion du groupe / proportion du reste.

| kind / detector | concepts | groupe k/N | reste k/N | lift | lift_refus | médiane compte (groupe/reste) | médiane span ticks | médiane start ticks | médiane durée (noires) |
|---|---|---|---|---|---|---|---|---|---|
| `rhythmic_grid_profile` / `rhythmic_context` | rhythm.competing_pulse_levels, rhythm.grid_residual, rhythm.metric_grouping_change, rhythm.subdivision_alternatives | 6/11 | 7/88 | 6.857143 | — | 110.0/150.0 | 1920.0 | 28320.0 | 4.0 |
| `source_partition_recurrence_scope` / `maximal_recurrence_context` | — | 9/11 | 40/88 | 1.8 | — | 3.0/2.0 | 10505.0 | 21034.0 | 21.885416666666668 |
| `source_partition_maximal_recurrence` / `maximal_recurrence_context` | motif.exact_recurrence | 11/11 | 49/88 | 1.795918 | — | 8.0/8.0 | 28790.0 | 4207.0 | 59.979166666666664 |
| `source_partition_recurrence` / `exact_recurrence` | motif.exact_recurrence | 10/11 | 48/88 | 1.666667 | — | 55.0/84.0 | 9521.25 | 15118.0 | 17.419270833333332 |
| `layer_timing_change` / `rhythmic_context` | rhythm.interlayer_timing | 2/11 | 10/88 | 1.6 | — | 1.5/2.0 | 5760.0 | 4800.0 | 12.0 |

#### Citations complètes — plage 2018–2019, groupe complet (11 chansons)

| Titre | Artiste | catalogue_id | sha256 MIDI | Preuve Billboard (date / rang) | Année de classement (première obs. Hot 100) | Genre source |
|---|---|---|---|---|---|---|
| Bad Guy | Billie Eilish | `badguy-f3b86f48cc7b` | `6126947e08aa4a3a59e9afa612b549c309011d4517dc4a01d7039e6f6057c163` | 2019-08-24 / rang 1 | 2019 (2019-04-13) | pop |
| Girls Like You | Maroon 5 Featuring Cardi B | `girlslikeyou-be3770df0d03` | `ff50b6e399e9eed00922e46cc54f3b53fc084ab4418fbbba1708059ec370ade2` | 2018-09-29 / rang 1 | 2018 (2018-06-09) | pop |
| High Hopes | Panic! At The Disco | `highhopes-f025a87af509` | `1d8eb6e89689d65fc380febd7d6f9491d0b2871194e964409c190d4573e32e48` | 2019-01-26 / rang 4 | 2018 (2018-06-09) | pop |
| If I Can't Have You | Shawn Mendes | `ificanthaveyou-b7045588bca5` | `c3650b5dde12d9ab9518b25804383c5c030c298e85312b5415ae6081c63e82e6` | 2019-05-18 / rang 2 | 2019 (2019-05-18) | pop |
| ME! | Taylor Swift Featuring Brendon Urie | `me-9eb6b7741447` | `3b9e6c7fb320b3b89b93e549ea8eecc84927a950e9a01f9e60c93905408158f2` | 2019-05-11 / rang 2 | 2019 (2019-05-04) | pop |
| No Tears Left To Cry | Ariana Grande | `notearslefttocry-527b9e24b9d3` | `9988d1c29fa2539fa6fd43abb9d9221e380c5c7d8d32181e826757c7b72f08d2` | 2018-05-05 / rang 3 | 2018 (2018-05-05) | pop |
| Someone You Loved | Lewis Capaldi | `someoneyouloved-1a7e3c0b2824` | `f1e80c2ae5e8b270ee4ae967f9f71e69cc4dd234e6f9abdc8a20231c2bdc275a` | 2019-11-02 / rang 1 | 2019 (2019-05-25) | pop |
| Sucker | Jonas Brothers | `sucker-a0fbfb1c88a6` | `75ae6f4275b927bffc0f4f6ea14c65219b0d8f8271d9b8034aaf05af50adf3ea` | 2019-03-16 / rang 1 | 2019 (2019-03-16) | pop |
| Talk | Khalid | `talk-94133925e4fd` | `54479f6476fcff362a1bc7e579d897931cd1575deecedb11583e78c2568c7fe4` | 2019-06-08 / rang 3 | 2019 (2019-02-23) | pop |
| Truth Hurts | Lizzo | `truthhurts-c46a6d75c12d` | `5639ce047d786306625036f698e153aa4dd585e086abeffa8a03c9b061f0c6c0` | 2019-09-07 / rang 1 | 2019 (2019-05-18) | pop |
| Without Me | Halsey | `withoutme-0965021130f0` | `ade6a6ad8b1b5c1bbc52c6e1b37ddfd90769a9a6dc2239736945a7213e8ec0df` | 2019-01-12 / rang 1 | 2018 (2018-10-20) | pop |

Lecture honnête de la plage 2018–2019 : `rhythmic_grid_profile`/`rhythmic_context` est portée par 6/11 chansons du groupe contre 7/88 du reste (lift 6.857143, médiane de compte 110 par chanson la portant) ; les facettes de récurrence mesurée (`source_partition_*`) suivent avec des lifts de 1.666667 à 1.8. Ce sont des répétitions mesurées, jamais nommées couplet/refrain.

### Artiste présent dans le lot — Taylor Swift (top 5)

Effectifs : lot 99, groupe 8, reste 91 (médiane des traits totaux par chanson : groupe 3441.5, reste 1586.0). Année toujours libellée « année de classement » (première observation Hot 100), jamais année de sortie. Aucun pourcentage sans dénominateur : fractions `k/N` publiées, lift = proportion du groupe / proportion du reste.

| kind / detector | concepts | groupe k/N | reste k/N | lift | lift_refus | médiane compte (groupe/reste) | médiane span ticks | médiane start ticks | médiane durée (noires) |
|---|---|---|---|---|---|---|---|---|---|
| `hypermetric_section_contrast` / `rhythmic_context` | rhythm.measure_period_recurrence | 1/8 | 1/91 | 11.375 | — | 13.0/2.0 | 180480.0 | 318720.0 | 188.0 |
| `reference_layer_change` / `rhythmic_context` | rhythm.reference_projection | 1/8 | 1/91 | 11.375 | — | 1.0/2.0 | 2880.0 | 26400.0 | 24.0 |
| `rhythmic_transformed_preparation` / `rhythmic_context` | rhythm.preparation_contrast | 4/8 | 15/91 | 3.033333 | — | 3.0/2.0 | 14400.0 | 44880.0 | 20.0 |
| `metric_grouping_context` / `rhythmic_context` | rhythm.metric_grouping_change | 5/8 | 21/91 | 2.708333 | — | 5.0/7.0 | 1920.0 | 155520.0 | 4.0 |
| `metric_grouping_change` / `rhythmic_context` | rhythm.metric_grouping_change | 2/8 | 10/91 | 2.275 | — | 5.5/5.5 | 3840.0 | 102240.0 | 8.0 |

#### Citations complètes — Taylor Swift, groupe complet (artiste principal, crédits « Featuring » inclus par préfixe normalisé) (8 chansons)

| Titre | Artiste | catalogue_id | sha256 MIDI | Preuve Billboard (date / rang) | Année de classement (première obs. Hot 100) | Genre source |
|---|---|---|---|---|---|---|
| Bad Blood | Taylor Swift Featuring Kendrick Lamar | `badblood-5adcf26a8f14` | `e01afa5ae191d6ac18fe0517831a96285e7831747876cc1877393b72f7940d09` | 2015-06-06 / rang 1 | 2014 (2014-11-15) | pop |
| Blank Space | Taylor Swift | `blankspace-32bead03f483` | `00fb3582bb5107c479f98c9e175270b647a6c6fb027c601daca401eea49f639e` | 2014-11-29 / rang 1 | 2014 (2014-11-15) | pop |
| I Knew You Were Trouble. | Taylor Swift | `iknewyouweretrouble-058a3b574723` | `59f35f6ee2156ddbf00d0cf73514ed13dca1ededf5f75f7aa2a7a55cdaaf38da` | 2013-01-12 / rang 2 | 2012 (2012-10-27) | pop |
| Look What You Made Me Do | Taylor Swift | `lookwhatyoumademedo-da44417224ee` | `8745e63c82d15fda90b245c8f57eb33bffb0f67e80503528a697e919f88d489d` | 2017-09-16 / rang 1 | 2017 (2017-09-09) | pop |
| ME! | Taylor Swift Featuring Brendon Urie | `me-9eb6b7741447` | `3b9e6c7fb320b3b89b93e549ea8eecc84927a950e9a01f9e60c93905408158f2` | 2019-05-11 / rang 2 | 2019 (2019-05-04) | pop |
| Shake It Off | Taylor Swift | `shakeitoff-a1c2d519cbe1` | `4afd039ebdaebcb4b3045beee0f5ea4bbfafb478c31832a5838dd41322e49c81` | 2014-09-06 / rang 1 | 2014 (2014-09-06) | pop |
| We Are Never Ever Getting Back Together | Taylor Swift | `weareneverevergettingbacktogether-14f3223b8144` | `0be135c6730544ac6f3e6de041b75421a97554e1263a7d9cbf42707019cf5b57` | 2012-09-01 / rang 1 | 2012 (2012-08-25) | pop |
| Wildest Dreams | Taylor Swift | `wildestdreams-2b73e320c2b3` | `4fc1ce6a0224b7664ea9baef08f63b6b58b9a215da2309b2c2754c208bc244a9` | 2015-11-07 / rang 5 | 2014 (2014-11-15) | pop |

Note de fiabilité : les deux premières facettes de Taylor Swift sont portées par 1/8 chansons du groupe (`effectif_unitaire_dans_le_groupe`, lift 11.375) — descriptives, elles ne caractérisent pas l'artiste. La facette suivante, `rhythmic_transformed_preparation`/`rhythmic_context`, est portée par 4/8 contre 15/91 (lift 3.033333, médiane de compte 3).

### Genre source — pop (cas limite publié, pas de lift inventé)

Le genre source `pop` couvre 99/99 chansons du lot projeté : le reste est vide (0 chanson), donc statut `ok_sans_lift`, chaque ligne porte `lift: null` avec `lift_refusal: reste_du_lot_insuffisant_ou_vide`. Premières lignes (tri publié : proportion du groupe décroissante) : `declared_timing` portée par 99/99 (médiane de compte 1.0) ; `encoded_velocity_distribution` portée par 99/99 (médiane de compte 1.0) ; `literal_sustain_commands` portée par 99/99 (médiane de compte 1.0). Appeler ce genre « caractéristique du reste » serait vide de sens sur ce lot : le garde-fou l'interdit.

### Faisceau de traits → chansons partageant le faisceau

Faisceau demandé : `declared_timing source_partition_recurrence`. Distance déterministe : `1 - matched_count / requested_count_effectif` (0 = faisceau entièrement porté). Effectifs : {'n_chansons_lot': 99, 'n_chansons_avec_au_moins_un_trait': 99, 'n_traits_demandes_effectifs': 2}. Tri publié : distance croissante, traits concordants décroissant, `catalogue_id`, sha256 MIDI.

| Rang | Distance | Concordants | Titre | Artiste | sha256 MIDI | Preuve Billboard |
|---:|---:|---|---|---|---|---|
| 1 | 0.0 | 2/2 | 24K Magic | Bruno Mars | `57f5f36b397de083fe8a49d39734904b56a9e4a3ff9f704e2657be42279351d6` | 2016-12-10 / rang 4 |
| 2 | 0.0 | 2/2 | 7 Years | Lukas Graham | `cae0816ce41143d0a84f3f8a8db8686fb48ca2f31f52097fb0718ea0db52bf01` | 2016-04-09 / rang 2 |
| 3 | 0.0 | 2/2 | All About That Bass | Meghan Trainor | `db651f9a04a0795b0b79a0ce4e961aa6d2c728fb3d55801e779e8a8ee0d55c81` | 2014-09-20 / rang 1 |
| 4 | 0.0 | 2/2 | Animals | Maroon 5 | `233b0c1eaa54579a9d93f45207e183862c43d8514b17ec096026172c973ef50c` | 2014-11-22 / rang 3 |
| 5 | 0.0 | 2/2 | Applause | Lady Gaga | `b0878bf4199a700914cfafd51b57ebe121d18ba62b816eb3e743f9c35b2aec7c` | 2013-09-07 / rang 4 |
| 6 | 0.0 | 2/2 | Attention | Charlie Puth | `cd9e6caeaffb21a90116da10d8ad9df5aa7218b6c206ae5ee4e33e22e9f273ac` | 2017-08-26 / rang 5 |
| 7 | 0.0 | 2/2 | Bad Blood | Taylor Swift Featuring Kendrick Lamar | `e01afa5ae191d6ac18fe0517831a96285e7831747876cc1877393b72f7940d09` | 2015-06-06 / rang 1 |
| 8 | 0.0 | 2/2 | Bad Guy | Billie Eilish | `6126947e08aa4a3a59e9afa612b549c309011d4517dc4a01d7039e6f6057c163` | 2019-08-24 / rang 1 |
| 9 | 0.0 | 2/2 | Blank Space | Taylor Swift | `00fb3582bb5107c479f98c9e175270b647a6c6fb027c601daca401eea49f639e` | 2014-11-29 / rang 1 |
| 10 | 0.0 | 2/2 | Break Free | Ariana Grande Featuring Zedd | `f6c088979831e7585affddaccd8f9389c44f670c617e0f607a4d6d66d858e095` | 2014-08-30 / rang 4 |

Agrégats du faisceau (distance moyenne sur toutes les chansons du groupe dans le lot) : artistes — taylor swift : 6 chanson(s), distance moyenne 0.0, min 0.0 ; ed sheeran : 3 chanson(s), distance moyenne 0.0, min 0.0 ; justin bieber : 3 chanson(s), distance moyenne 0.0, min 0.0 ; genres sources — rock (non vérifié) : 1 chanson(s), distance moyenne 0.0 ; pop (non vérifié) : 99 chanson(s), distance moyenne 0.020202.

### Refus nommés des questions canoniques (sans aucun lift)

| Question | Code de refus | Effectifs | Lemme publié |
|---|---|---|---|
| `refus_artiste_bruno_mars` | `effectif_faible` | lot 99, groupe 4, reste 95 | Groupe de 4 chanson(s) (< seuil publié 5) : effectif trop faible, aucun lift n'est publié. |
| `refus_genre_rock` | `effectif_faible` | lot 99, groupe 1, reste 98 | Groupe de 1 chanson (< seuil 5) : effectif trop faible, aucun lift. |
| `refus_annee_2018` | `effectif_faible` | lot 99, groupe 4, reste 95 | Groupe de 4 chansons (< seuil 5) : la plage 2018–2019 (11 chansons) est la réponse licite, pas l'année seule. |

## Limites et biais (répétés dans chaque réponse du rejeu)

- Genre source non vérifié indépendamment : les étiquettes de genre source sont publiées telles quelles (pop_genre_independently_verified=False), aucun genre n'est promu.
- Année toujours libellée « année de classement » (première observation Hot 100), jamais année de sortie ; les années de sortie déclarées par la source de paroles restent séparées et non vérifiées.
- Biais du lot : tranche la plus chartée (song_top5), la mieux étiquetée (pop dans les étiquettes de la source de paroles) et la mieux transcrite (sounding_channel_count >= 3, sha256 MIDI présent, premières observations Hot 100 les plus anciennes) — ni un échantillon représentatif du corpus, ni du Hot 100, ni de la pop.
- Répétitions mesurées seulement ; jamais nommées couplet/refrain ni promues en forme.
- Index construit depuis les projections committées de 54.5 (rapports complets purgés) : aucune ré-analyse, aucun MIDI lu ; les facettes sont au niveau agrégé kind/détecteur de la projection.
- This lot is the most-charted (song_top5), best-tagged ('pop' in the lyrics source tags) and best-transcribed (>=3 sounding channels, MIDI sha256 present, earliest first Hot 100 observations) slice of the committed corpus. It is not a representative sample of the corpus, of the Hot 100, or of pop music; every downstream chantier-54 deliverable must carry this bias.
- Traits vocal_dependent exclus du lookup principal par défaut : l'identification vocale n'est pas validée sur MIDI seul (vocal non validé) ; les inclure demande include_vocal_dependent=True explicite.
- Biais du lot (rappel mesure 54.4) : tranche la plus chartée (`song_top5`), étiquetée `pop` par la source paroles, ≥3 canaux sonores, premières observations Hot 100 les plus anciennes — non représentative du corpus committé, du Hot 100 ni de la pop. Les réponses par période héritent donc des effectifs inégaux par année de classement (2011=16 … 2018=4 dans la mesure 54.4 sur 100 ; 99 projetées ici).
- Aucun trait `vocal_dependent` n'existe dans les projections 54.5 du lot (vérifié en 54.6 par cas synthétiques) ; le mécanisme d'exclusion reste actif et testé par le garde-fou sur données synthétiques copiées en mémoire.

## Échecs nommés de 54.4 / 54.5 — toujours présents dans les réponses qu'ils concernent

- **54.4 (mesure sha, lecture seule)** : 100/100 identités sha-conformes, 255/255 fichiers-rôles présents (score.mid 100/100, lyrics.txt 100/100, lyrics-timed.tsv 55/55), classes `ok/manquant/mismatch/extra` = 255/0/0/0, aucune discordance, aucun doublon de sha256 entre chansons, `sha_conforme.exclus` = []. Les 22 candidats invalides du catalogue sont absents du lot (0 présent). Aucun échec 54.4 ne s'applique donc aux chansons du lot — le garde-fou rejoue ces comptes depuis `mesure.json` committé et échoue s'ils changent.
- **54.5 (enveloppe d'analyse)** : 1 refus nommé sur 100 — `timeout_enveloppe_60s` pour `livewhilewereyoung-408eb2677ce9` (rang de lot 27, sha256 MIDI `90f9d89424f1db80e33ccb3e08ba4ce88f69c0d542e526885fc03290bca33398`) : run borné en échec (timeout 60 s), aucun rapport promu, aucune projection fabriquée. Cette chanson est absente des 99 projections interrogées et présente dans les réponses comme échec conservé : `build_errors` de l'index et § ci-dessous. Toute réponse du rejeu porte donc un dénominateur de lot à 99 projetées sur 100 sha-conformes, jamais 100 réponses silencieuses.
- **Refus de lookup** : seuil publié `MIN_GROUP_SONGS = 5` chansons ; sous le seuil, refus nommé sans lift (Bruno Mars 4, rock 1, année 2018 seule 4 — tableau ci-dessus). Genre `pop` : reste vide, `ok_sans_lift` motivé, jamais de division par zéro déguisée.

## Garde-fou d'absence de données sources

Le garde-fou (`analysis/validation/r54_pop_lookup_guard.py`, sections « rejeu 54 » ajoutées aux vérifications 54.6 existantes) échoue (code retour 1, échecs listés) si l'une des conditions suivantes se produit :

1. **Arbre committé du lot** : un chemin suivi par git (`git ls-files -- corpus/pop/lot100`, index + fichiers non suivis du même dossier) autre que la liste blanche publiée ci-dessous — en particulier tout `score.mid`, `lyrics.txt`, `lyrics-timed.tsv`, tout autre `.mid`, et tout rapport complet du lot (tout fichier hors liste blanche, ex. un `rapport.json`). Liste blanche du lot committé : `selection.json`, `selection.md`, `mesure.json`, `mesure.md`, `projections.json`, `enveloppe.md`, `lookup.md`, `rejeu.md`. Le contrôle est borné au dossier du lot : les pièces d'opéra committées ailleurs dans le dépôt (hors pop) ne sont pas concernées par ce garde-fou et ne le font pas échouer.
2. **Copie hors emplacement canonique (contrôle déclaré borné)** : le garde-fou ne lit jamais `~/projects/anamu-data/pop/` ni aucun MIDI ; son périmètre déclaré est `corpus/pop/lot100/` committé + `git ls-files` de ce dossier. Une copie des sources dans le dépôt serait un fichier hors liste blanche sous `corpus/pop/lot100/` (cas 1) ; hors du dépôt, aucun contrôle exhaustif n'est prétendu — le contrôle est borné et déclaré comme tel, pas extrapolé.
3. **Réponse incomplète** : une réponse canonique sans `effectifs` (avec dénominateurs), sans citations complètes (titre, artiste, sha256 MIDI, preuve Billboard datée rang+date) ou sans `limites` (genre source non vérifié, vocal non validé, biais du lot) est rejetée par le validateur structurel du garde-fou, applique aussi aux refus nommés.
4. **Empreinte divergente** : si une réponse canonique recalculée depuis les projections committées ne reproduit pas à l'identique l'empreinte publiée dans ce fichier, le garde-fou échoue.
5. **Échec nommé disparu** : si le refus 54.5 (`timeout_enveloppe_60s`, `livewhilewereyoung-408eb2677ce9`) ou les comptes 54.4 (100 sha-conformes, 0 discordance) ne sont plus présents dans les projections/mesure committées, ou ne sont plus cités dans ce fichier, le garde-fou échoue.
6. **SUPERSEDED r59-fiabilite-effectifs** : les empreintes canoniques r54 ci-dessous sont supersédées par les seuils relevés de r59 (`MIN_GROUP_SONGS=8`, `MIN_REST_SONGS_FOR_LIFT=20`, `MIN_PRINCIPAL_FACET_SONGS=3`, `MIN_REST_FACET_SONGS_FOR_LIFT=3`, bloc `effectif_unitaire` séparé). Elles sont nommées supersédées ici, jamais réécrites en silence ; les nouvelles empreintes r59 sont publiées dans la section « Supersession r59 » ci-dessous et vérifiées par le garde-fou.

### Contre-cas documenté (démonstration d'échec du garde-fou)

Le garde-fou exécute lui-même, à chaque rejeu, les contre-cas suivants sur des copies synthétiques en mémoire (jamais écrites dans l'arbre) et vérifie qu'ils sont rejetés :

- chemins interdits injectés dans la liste des fichiers du lot (`corpus/pop/lot100/x/score.mid`, `.../lyrics.txt`, `.../lyrics-timed.tsv`, `.../rapport-complet.json`) → rejetés comme hors liste blanche, tandis que `corpus/opera/.../score.mid` (hors dossier du lot) n'est pas rejeté par ce contrôle borné ;
- réponse canonique 2011 amputée de `effectifs`, puis de `citations`, puis de `limites` → trois rejets distincts du validateur structurel (effectif manquant, citation incomplente, limite manquante) ;
- réponse canonique du faisceau amputée de ses citations → rejet.

Résultat attendu du rejeu propre : les contre-cas sont rejetés (lignes `OK` du garde-fou les nommant), l'arbre réel du lot passe, et les empreintes canoniques ci-dessus sont reproduites à l'identique. Si le garde-fou acceptait l'un de ces contre-cas, il sortirait en échec — c'est la preuve exécutée, pas une affirmation. Contre-cas réel transitoire vérifié pendant cette validation : un fichier `score.mid` temporairement placé sous `corpus/pop/lot100/__contre_cas__/` a fait sortir le garde-fou en code 1 avec l'échec nommé sur ce chemin exact ; le fichier a été supprimé aussitôt et l'arbre final ne le contient pas.

## Décision d'extension au-delà de 100 — recommandation chiffrée (non exécutée)

Mesures publiées du lot (54.4 + 54.5 + ce rejeu), sans extrapolation automatique :

| Mesure | Valeur | Source |
|---|---|---|
| Réconciliation sha (54.4) | 100/100 identités, 255/255 fichiers, 0 manquant/mismatch/extra, 0 discordance | `mesure.json` |
| Projections committées / refus | 99 projections, 1 refus nommé `timeout_enveloppe_60s` (taux 1/100) | `projections.json` (`totaux`) |
| Temps appelant par chanson | médian 7.3477 s, total projections 1149.7425 s, total tous runs 1210.2229 s ; p90 28.3639 s, max 53.0638 s, 8/99 > 30 s, 3/99 > 45 s | enveloppe 54.5 |
| Rapport complet avant purge | médian 2813531 o, total cumulé 469887310 o purgés un à un, max 26181940 o pour un plafond de 26214400 o (marge 32460 o, soit 4/99 > 20 Mio) | enveloppe 54.5 |
| Rendement en traits | médian 1586 traits/chanson, total 272425, min 4, max 15167 | projections 54.5 |
| Taille committée du lot | projections.json 3590288 o pour 99 projections (+ mesure/sélection) | ce rejeu |
| RAM pic observé (caps) | max 1288.6 Mio (15.6207 % de la RAM totale) | enveloppe 54.5 |
| Rejeu/lookup (ce garde-fou) | index + questions canoniques en quelques secondes, lecture seule des projections committées | validation ci-dessous |

**Recommandation : extension conditionnelle par une tranche bornée supplémentaire de 100 chansons maximum, aux mêmes critères de sélection, et non extension massive.** Fondement chiffré : le coût mesuré est linéaire et borné — médiane 7.35 s/chanson, soit ~19 minutes de runs séquentiels pour 100 chansons supplémentaires au taux médian (total tous runs observé 1210 s pour le lot actuel), avec ~470 Mio de rapports temporaires purgés un à un (pic réel : un seul rapport ≤25 Mio à la fois) et un taux d'échec nommé de 1/100 en 54.5 (le timeout est conservé comme refus, jamais promu). Le rejeu lui-même coûte quelques secondes et ne dépend que des projections committées (3.59 Mio pour 99), donc doubler le lot doublerait environ la taille committée des projections (~7 Mio) sans changer le coût d'interrogation de façon significative.

Conditions d'arrêt/attention avant toute extension (mesurées, pas rhétoriques) : (1) la marge au plafond de taille est quasi nulle sur le max observé — 32460 o sous le plafond de 26214400 o pour la plus grosse chanson (`Rude`) ; toute extension doit conserver le plafond de 25 Mio par chanson et traiter tout dépassement comme refus nommé, pas comme rapport promu ; (2) la queue temps est réelle : 8/99 chansons >30 s et 3/99 >45 s, avec le plafond de 60 s déjà atteint une fois — le budget séquentiel d'une tranche de 100 doit donc être « ~20 minutes au médian, jusqu'à ~100 minutes au pire borné (100 × 60 s) », pas un chiffre unique ; (3) si une tranche supplémentaire produisait un taux de refus nommé supérieur à quelques pour cent ou un second dépassement de plafond, l'extension devrait s'arrêter et être réévaluée sur ces mesures — pas extrapolée. Aucune extension n'est exécutée par ce livrable.

## Supersession r59-fiabilite-effectifs — empreintes canoniques r54 supersédées (SUPERSEDED)

Tâche `r59-fiabilite-effectifs` : seuils relevés pour le corpus entier
(`MIN_GROUP_SONGS` 5→8, `MIN_REST_SONGS_FOR_LIFT` 5→20) et règle d'effectif
principal (`MIN_PRINCIPAL_FACET_SONGS=3`, `MIN_REST_FACET_SONGS_FOR_LIFT=3`),
bloc `effectif_unitaire` séparé (descriptif, non caractéristique, sans lift).
Les empreintes du tableau « Questions canoniques » ci-dessus sont donc
**supersédées** (valeurs r54 conservées pour l'histoire, jamais réécrites en
silence). Nouvelles empreintes r59 (mêmes questions canoniques, mêmes
projections committées) :

| Question | Statut | Effectifs (lot/groupe/reste) | Empreinte canonique sha256 r59 |
|---|---|---|---|
| `periode_annee_2011` | `ok` | 99/16/83 | `3b1b4f6de4fb69ee20580d21f36ded6dc7dd6cf73d7c1710a2a3a4178bdaf40c` |
| `periode_plage_2018_2019` | `ok` | 99/11/88 | `4dbaa5d4b90186fd013e7175649003e936877f9094c3ac7ea76eba11b659e79d` |
| `artiste_taylor_swift` | `ok` | 99/8/91 | `1c7776f6f53c4473fec0b119a9714fd5b05199b2aaf8ef6e1818465e7ae2c20f` |
| `genre_pop` | `ok_sans_lift` | 99/99/0 | `cdfef760f798d4df2d1c771a9d341e1a24e5afdc5063508069e216d7ae3cb333` |
| `faisceau_declared_timing_recurrence` | `ok` | 99/99 concordantes | `3ee899c6cd768dc8c1589c1fc263ff559251300bb94bef019d4cb865df62a56e` |
| `refus_artiste_bruno_mars` | `refus` (`effectif_faible`) | 99/4/95 | `83d0560be97775cf4605c4a0e2f2942bc63c323e1ff7acd286b8f4f35f4d6ae0` |
| `refus_genre_rock` | `refus` (`effectif_faible`) | 99/1/98 | `0b9ba5b1fa953ed3c32c58184a0729a8fa550716a83b48993571c4df172a4cc9` |
| `refus_annee_2018` | `refus` (`effectif_faible`) | 99/4/95 | `48afce5d87e7b120e067bb0e1ff0abf871a97a51df5db220c3114f3ee37afff7` |

Avant/après publié — cas Taylor Swift (groupe 8/99, reste 91) :

- Avant r59 (rejeu r54) : `hypermetric_section_contrast`/`rhythmic_context`
  (rhythm.measure_period_recurrence) `1/8` contre `1/91`, lift 11.375, en
  tête des lignes principales ; `reference_layer_change` idem `1/8` / `1/91`,
  lift 11.375, deuxième.
- Après r59 : ces deux facettes sont dans le bloc `effectif_unitaire`
  (k=1 < 3, `lift: null`, `lift_refusal: effectif_unitaire_ou_paire_dans_le_groupe`,
  marquées descriptives non caractéristiques) et ont disparu des lignes
  principales. Nouvelle tête principale :
  `rhythmic_transformed_preparation`/`rhythmic_context` `4/8` contre `15/91`,
  lift 3.033333. Année 2011 : même bascule — `reference_layer_change`
  `1/16`/`1/83` lift 5.1875 sort de la tête ; nouvelle tête principale
  `rhythmic_preparation_contrast` `5/16`/`11/83` lift 2.357955.

Chaque réponse r59 publie le bloc `seuil` (constantes du module) et les
effectifs `n_lignes_principales` / `n_lignes_effectif_unitaire` ; les refus
sous seuil restent nommés sans lift, et le genre `pop` (reste vide) garde
`ok_sans_lift` avec `lift` nul motivé `reste_du_lot_insuffisant_ou_vide`.

## Validation exécutée

- `timeout 600 python3 analysis/validation/r54_pop_lookup_guard.py` — rejouée après génération de ce fichier ; sortie et code retour consignés dans le bilan de la tâche.
- `git ls-files -- corpus/pop/lot100` — aucun `score.mid`, `lyrics.txt`, `lyrics-timed.tsv` ni rapport complet du lot ; seuls les fichiers en liste blanche ci-dessus.

