# Rebuild borné du cache pop et purge explicite — chantier 55

Reconstruit le 2026-12-22T16:17:35Z (UTC) par `corpus/pop/tools/pop_cache_audit.py --rebuild`.
La purge n'a eu lieu qu'après vérification sha256 streaming à 100 % des fichiers matérialisés de `lot-01/` contre son manifeste ; le premier mismatch aurait arrêté tout sans purger un fichier. Aucune suppression récursive : liste explicite ci-dessous.

## Vérification lot-01 avant purge (bloquante)

- Manifeste du lot : sha256 `38ebe64664679c20014befe2edbc77817948442c21f7dc0f1805b86a82e6e9b7` (670307 o), inventaire sha256 `bf937690fef38b60808998847673ce39de6fea47d060822b7267bf9d98fb8797` (355 fichiers inventoriés).
- Fichiers publiés vérifiés : 255/255 (100 %), 2434039 o vérifiés en streaming.

## Avant / après (octets)

| | Fichiers | Octets |
|---|---:|---:|
| Cache avant (audit de référence, mesuré avant purge) | 53 | 173310873 |
| Cache purgé (liste explicite) | 53 | 173310873 |
| Cache reconstruit (intervalles exacts, nouveau régime) | 103 | 14888161 |

- Avant : zip genius entier 169320360 o dans la mesure d'audit ; voir `cache-audit/mesure.md` pour la décomposition d'origine (173310873 o au total).
- Après : union des intervalles par source égale à la somme des tailles de fichiers : True ; doublons sha256 : aucun ; zip genius entier présent : False.

### Détail par source (nouveau cache)

| Source | Fichiers | Somme (o) | Union (o) | Égalité |
|---|---:|---:|---:|---|
| genius | 48 | 11321010 | 11321010 | True |
| genius-queue | 2 | 3159621 | 3159621 | True |
| main | 53 | 407530 | 407530 | True |

Distribution du nouveau régime publiée par materialize.py :
- `cache_download_intervals` : {"buckets": {"genius_members": {"downloaded_bytes": 11321010, "interval_count": 48, "required_bytes": 11321010, "reused_bytes": 0}, "genius_queue": {"downloaded_bytes": 3159621, "downloaded_tail_bytes": 65557, "interval_count": 2, "required_bytes": 3159621, "reused_bytes": 0}, "main": {"downloaded_bytes": 407530, "interval_count": 53, "required_bytes": 407530, "reused_bytes": 0}}, "total": {"downloaded_bytes": 14888161, "interval_count": 103, "required_bytes": 14888161, "reused_bytes": 0}}

## Intégrité lot-01 avant/après

- Manifeste avant : `38ebe64664679c20014befe2edbc77817948442c21f7dc0f1805b86a82e6e9b7` ; après : `38ebe64664679c20014befe2edbc77817948442c21f7dc0f1805b86a82e6e9b7` (identique).
- Inventaire avant : `bf937690fef38b60808998847673ce39de6fea47d060822b7267bf9d98fb8797` ; après : `bf937690fef38b60808998847673ce39de6fea47d060822b7267bf9d98fb8797` (identique).
- Fichiers vérifiés après reconstruction : 255/255.

## Liste purgée explicite (noms + octets)

| Fichier | Octets | sha256 |
|---|---:|---|
| `genius-clean.zip` | 169320360 | `9e7e692c5753c0aa87c427b3ba97b685a085bd975781e0c7ce75c24dacab17ce` |
| `main-4268813891-4268899827.bin` | 85937 | `9513264c49b7224ca7a5d86bf3efcbc822f80fef53c23c89bbcfbe3c93c682fb` |
| `main-4275313023-4275385408.bin` | 72386 | `02c6c456871955888fe4a2089267cb251e2a0c00bf9dd306ee1cbc2de4fc88b2` |
| `main-4277115345-4277192761.bin` | 77417 | `7ff0a9e2e83680f5b1f42e021b1107effa9b0589056993c4e52691032c3390af` |
| `main-4282148944-4282218366.bin` | 69423 | `c0c729b263891287a58789e2ce9ebf8838f209697cc711d56e177eb58f57a191` |
| `main-4296187969-4296263502.bin` | 75534 | `7d6694e1aa9026ad39899602d52a225a2daf22f6f8fe9e8fbf41c51ee63785fd` |
| `main-4301152878-4301220427.bin` | 67550 | `69b9ba4dedf8f531413da6790608ae4f013102a9e0a10c818e859c0444068d9d` |
| `main-4303227458-4303298683.bin` | 71226 | `79d03b9c49eec6f45310db9ab1aa99fb05f2c31caa50ba1a4c7f4148608b764d` |
| `main-4305291616-4305367422.bin` | 75807 | `49d89b485ab539cfcaf15bd305594681900e2a5bde6eb9fc768cb7aff76a975c` |
| `main-4306461228-4306531093.bin` | 69866 | `f0c1083da10f5f1ac6986f4dba46f2cd29f00c04f4552d9cfcdc04d02dff6fb2` |
| `main-4329566173-4329637758.bin` | 71586 | `18cfbc4cec584c615941322397e0b71d2803ea0f9aa569119da91cc0a0ec571f` |
| `main-4354903667-4354975104.bin` | 71438 | `ef96f90aa74443a9b09b9212b39bcfe82763fb508ba6429938746ecbf84b8565` |
| `main-4355232498-4355301088.bin` | 68591 | `86813071f45029d46d9945380560034819acdd8442d38a6fb7c2521e5c689a15` |
| `main-4358363077-4358433689.bin` | 70613 | `a7be308aa734875964e602a987f25121296d62336d7fb6757aefb7e61ab23fa8` |
| `main-4366993211-4367065419.bin` | 72209 | `deaa75dba5e9b7ce2a8737d28fe1fe72635ecd378334e27804c5a553aaec90d6` |
| `main-4370042269-4370113616.bin` | 71348 | `e8eb4014149e019e49c3e74d14912fddc78c356945a7ebdafef5f83a4d863302` |
| `main-4371075136-4371146104.bin` | 70969 | `f289224e5e6e0365af8e7c4731f63cd779632fcd4e9d52afbe25fafbfb5ee413` |
| `main-4386211023-4386282280.bin` | 71258 | `859e48aebfe20630b7d3c304ae825d323047b6ee600798d59d2719bc59f7ff64` |
| `main-4414092624-4414179302.bin` | 86679 | `fa237f243a488afdba8bc596b171b718d91cc002d04ac65702040442d58b3749` |
| `main-4416487013-4416740216.bin` | 253204 | `f40d14deee30ad8f684d53e146be44753836b7a070e3d92c5b4f12bb5d0ad287` |
| `main-4420515699-4420586300.bin` | 70602 | `da10afa7cfcbf02aa239a1e5275c652b80ea34b43b2f4a969e832202d075fe28` |
| `main-4421815782-4421926320.bin` | 110539 | `57e1bf3d9c82a31d403c036f941758bd209b4d34f9a578206e3c2f259a782ac7` |
| `main-4424201804-4424288002.bin` | 86199 | `172e96680f4afb29d6957df60fbd16ce2a2a6a4417e862925a655e67e36cd115` |
| `main-4427126236-4427198045.bin` | 71810 | `fb0dd8d0c2d08d398e5cc82eec70cfd18c781194b12bf9ca0e23b8a5de69e49b` |
| `main-4437687656-4437756815.bin` | 69160 | `0501f56530e41cf5b58fbbf68a91ff5212f8ead8b5074523f92245799ab66bbd` |
| `main-4442095978-4442167957.bin` | 71980 | `1c7582762a5bd29a3459581f01d5b7d3f648b34170352a9dd3624e3d13540789` |
| `main-4458711511-4458780552.bin` | 69042 | `28006f0dddc8e1cdbd4a71ce89c4379031d36d8d1bedc7984f2fe049de8b37d6` |
| `main-4465797509-4465867385.bin` | 69877 | `628b97289ceeb90b95e3feb464425c95a8f24b0e2eccb057510a7612ecf14ae8` |
| `main-4467009906-4467080085.bin` | 70180 | `52b1347ce4fc9ed0f1a291f94abbaeffc44abb159495da260b548221fcfcc2a5` |
| `main-4472711104-4472782759.bin` | 71656 | `83ec450397f21077dec700aaa98487dd70f0a9ace09a6a7744ece9d79c02a2a6` |
| `main-4473577867-4473648659.bin` | 70793 | `f797fdec70b3eba49bfe525ce0b2f8e9def4d595532f2a4ca651255c35fbd8dd` |
| `main-4483426026-4483495645.bin` | 69620 | `62b66ebc0a32f0b3fc1a159ed764e41cb0bda2d415e07406a0e41beb89d5fd05` |
| `main-4486396008-4486475540.bin` | 79533 | `ea832db2b34fbe2326a36efd7b91f4797605a8df7940725f1af887f4d4eff6f2` |
| `main-4494941415-4495011276.bin` | 69862 | `0f8e627c35cb040fcb2ae57a542e4bfd81b8198e200ac729e973f9af090e5474` |
| `main-4504976227-4505049291.bin` | 73065 | `9c05a0b751789d733db5ac74fda0fd531e72f14c7f4e165626deb281dab0cc3e` |
| `main-4507672426-4507760852.bin` | 88427 | `fc33626839d1b0babfc3963964ec4f5c811b7853005bcd93c88e70fa4b9fc0bb` |
| `main-4515527345-4515597792.bin` | 70448 | `0d3b3b434323b0e6e35b4c62c692eaa76eca96e35749c036f9d349e10ec8a1c3` |
| `main-4523098476-4523168507.bin` | 70032 | `12707e30cb8afb829adb8b9ad8c45384863de289a64b2942ef100b98f4a172fb` |
| `main-4523832501-4523902061.bin` | 69561 | `0f90d0160ce1dc11b50bb95fc80437ef987cbca29d627d2116b74a527fba5e79` |
| `main-4531881850-4531952279.bin` | 70430 | `b06c982d20a9f51e380d6b74a8947774b16b753eabfa961e364179635927c442` |
| `main-4546581709-4546651513.bin` | 69805 | `874c35313bedd8cd6480832cb23d74172793f31d0179639f85a3567a81e2c88d` |
| `main-4549834071-4549903474.bin` | 69404 | `b27608fb37ff1d2bc528611b604fb465bdb029290141f2571309fd223b4ebcda` |
| `main-4555334439-4555404732.bin` | 70294 | `3d0e8ee8e233b96833e4ab3745fba61531544a7e34f22f53397cdd70646ec70e` |
| `main-4556149397-4556222092.bin` | 72696 | `afb688241a29f9d0fbaf415479463130505e6c0fee9dce1c45a6c3a9316935ab` |
| `main-4562869810-4562942213.bin` | 72404 | `0ff57156d95f36e27bcf1b4d3dc97d6fc3ef24f5bf48f36a69b1df2149f33807` |
| `main-4566221168-4566291949.bin` | 70782 | `c459ad67aaac0764331820c5cd2b304add78f7cd975e7460096a5de8ebce8301` |
| `main-4566539122-4566606999.bin` | 67878 | `e54a896e55b3f1407f887a1345b37f13f9b3dea58a5776a2c4444efca8bcde16` |
| `main-4568712308-4568782105.bin` | 69798 | `0b6e2b8ffffdd2812a8338c26cffb2b190e082935ead956764e7b293afb6aafa` |
| `main-4571312827-4571381936.bin` | 69110 | `ee08267230b4ed11a84d5a29174af306265b607b66a0fabba8a434d894d3eaf9` |
| `main-4576430253-4576508219.bin` | 77967 | `bf44378e461b345e06a28f378fc59b05d564088d02575f0515ad0419fb21f936` |
| `main-4577269048-4577338789.bin` | 69742 | `b8e8d024d964b2e3598697347199add61f44a73065b1962e44ceee85a03c675b` |
| `main-4579073689-4579145822.bin` | 72134 | `f6befc42a54859e07be3a46b3bba4e392a5d6a01d9e46546731988e4e39e2da2` |
| `main-4581249761-4581322402.bin` | 72642 | `91225d10309eb5e8d986555980896d06db7d1d6210dae280b8a04af41465b532` |

Total purgé : 53 fichiers, 173310873 o. Chaque suppression est un `unlink` borné au nom inventorié ; le dossier cache est conservé.

## Rejeu

```bash
timeout 600 python3 corpus/pop/tools/pop_cache_audit.py --verify-lot01 ~/projects/anamu-data/pop/lot-01
timeout 120 python3 corpus/pop/tools/pop_cache_audit.py --cache ~/projects/anamu-data/pop/cache \
  --selection corpus/pop/lot100/selection.json --out corpus/pop/cache-audit/mesure.json
```
