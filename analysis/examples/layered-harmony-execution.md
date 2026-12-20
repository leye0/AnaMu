# Structures constantes, hybrides et parallélismes à fond variable : exécution H21 datée — 20 décembre 2026

Base `60aace7c1f37223a2824de73201283109fa68f13`. Parcours analytique complet du moteur (`analyse --midi-profile gm1`), exécuté localement en lecture seule sur sept entrées déjà citées par H21 et leurs contre-cas, puis relecture des observations `layered_harmony_scope`, `constant_layer_structure`, `triad_layer_background` et `nontertiary_layer_background` dans les `report.json` produits (`/tmp/opencode/h21Now/<entree>/report.json`). Aucune suite de tests créée ni exécutée, CI documentaire inchangée, aucun nouveau détecteur, aucune consolidation de l'ancien travail.

Code exécuté (blobs Git vérifiés par `git hash-object`) : `layered_harmony.py` `85601eb6ae398413e2232bf80161ef3497223c14`, `detectors.py` `d2547bfd7849dc8dd10404e92b312e8637e4e068`, `jazz_voicings.py` (classification des familles d'empilement `70213701`) `e7f7d3ea79beb501908f921f377314f8e7800a41`, `harmonic_intent.py` `5cdb65331be741e3d8dc7051bdd10ad48ef537ab`. Dépendances intégrées à la base : couche non tertienne sur fond actif `eb112675`, mouvement du fond entre blocs constants `34cf28be`, séparation couleur/fonction `4f9e3061`, intention `constant_structure` `408de81b`.

Commandes (depuis la racine du worktree) :

```text
PYTHONPATH=$PWD/analysis python3 -m anamu_analysis --repo . analyse <MIDI> --midi-profile gm1 --out /tmp/opencode/h21Now/<entree>
PYTHONPATH=$PWD/analysis python3 -m anamu_analysis --repo . analyse docs/courses/berklee/HR-214/exemple.mid --midi-profile gm1 --harmonic-intent analysis/examples/harmonic-intent-constant-structure.json --out /tmp/opencode/h21Now/hr214intent
```

Le profil `gm1` déclaré est requis par le contrat de `jazz_voicing_context` (sémantique des canaux mélodiques/percussifs) ; sans lui le détecteur est bloqué et ne produit aucune de ces relations. Les sept exécutions déclarent `jazz_voicing_context` en statut `executed`.

| Entrée | Blob Git | Attaques | Blocs | Tranches | Constantes par famille | Hybrides triade / non-tertiaire | Fond des constantes |
|---|---|---:|---:|---:|---|---:|---|
| `docs/courses/berklee/AR-201/exemple.mid` | `59582fba52f85aefc0cf88e44edb6681bac83cba` | 20 | 4 | 4 | 3 `pure_fourth` | 0 / 0 | `absent` ×3 |
| `docs/courses/berklee/AR-201/grille-voicing-jazz.mid` | `5a549ee5fd57178a96ec76b8b88ae3b376b0535b` | 136 | 24 | 128 | 0 | 4 / 20 | — |
| `docs/courses/berklee/HR-214/exemple.mid` | `ba02e2c01adf996765433944420a868f5a756d28` | 64 | 8 | 56 | 7 `pure_fourth` | 0 / 8 | `held` ×7 |
| `docs/courses/udem/MTE-2316/exemple.mid` | `af04e2bafd3dd32f1d5ee0db6fa6b796bf95468b` | 36 | 8 | 64 | 1 `pure_third` | 0 / 8 | `changed` ×1 |
| `docs/courses/berklee/HR-213/exemple.mid` | `3d8f53e6a5205a34146cbeb06063894123bdc506` | 30 | 12 | 12 | 0 | 0 / 6 | — |
| `docs/courses/berklee/HR-212/dominante-resout-devie-ou-glisse.mid` | `592bfb038863ab39d81b03fa150dd163644c4dd2` | 100 | 25 | 25 | 0 | 0 / 0 | — |
| `analysis/examples/constant-cluster-witness.mid` (témoin pédagogique original AnaMu) | `97a2ebfbda734a01eec0ad52c9f04580899ba387` | 34 | 10 | 10 | 1 `pure_chromatic_cluster`, 2 `pure_second`, 1 `pure_fifth` | 0 / 0 | `absent` ×4 |

420 attaques, 91 blocs co-gatés, 299 tranches d'activité écrite, 15 transitions constantes (10 `pure_fourth`, 1 `pure_third`, 1 `pure_chromatic_cluster`, 2 `pure_second`, 1 `pure_fifth`) : fond `absent` ×7, `held` ×7, `changed` ×1. 4 blocs triadiques et 42 blocs non tertiaires confrontés à un fond actif ; aucun bloc strictement au-dessus de toutes les notes de son fond sauf les 6 hybrides de HR-213 (voir ci-dessous), aucune paire de blocs triadiques à partitions disjointes simultanées (`independent_triad_overlap` = 0 partout). Les six entrées de cours sont des exemples pédagogiques attachés aux cours, lus en entrée seule ; le septième fichier est un témoin synthétique original ajouté pour la classification des empilements. Les deux statuts restent distincts : ni l'une ni l'autre catégorie ne prouve un comportement de répertoire, et aucun statut de cours ou de corpus n'est promu par cette exécution.

## AR-201/exemple.mid — quartes constantes sans fond

Quatre blocs de cinq hauteurs, `[60,65,70,75,80]` → `[62,67,72,77,82]` → `[64,69,74,79,84]` → retour au premier, intervalles adjacents `[5,5,5,5]`, déplacements `+2, +2, −4`, régime `pure_fourth`. Fond `absent` sur les trois transitions : aucune touche de fond mutualisée sur les tranches des blocs, basse et classe restent `null`, jamais inventées depuis les notes du bloc. Les cinq touches ne prouvent pas cinq instrumentistes.

## AR-201/grille-voicing-jazz.mid — hybrides triadique et non tertiaire, aucune constante promue

Aucune transition constante. Triade sur fond ×4 : `[55,64,71]` (mi mineur, `root_pc` 4, basse du bloc non fondamentale) aux intervalles 2400 et 3360 en bloc d'ensemble des trois canaux de cuivres, et 10080 et 11040 en partition piano dans la reprise ; fond `[47,53,59,64]`, basse 47, relation de registre `overlapping_or_interleaved` (chevauchement, donc 0 bloc strictement supérieur). La lecture enrichie de l'union (sol7 avec extension 9, quinte omise) reste une alternative candidate portée par les tranches, pas une élection.

Hybride non tertiaire ×20 (18 `mixed`, 2 `pure_fourth` `[52,57,62]` à 5760 en partition et 13440 en ensemble), tous avec fond actif et `function_status: not_established`. Exemples relus : `[53,60,64]` `[7,4]` à 0 et 7680, `[52,57,62]` `[5,5]` à 5760/13440, `[57,65,69]` `[8,4]` aux cuivres et en ensemble. Aucune des 20 n'est strictement au-dessus de son fond sur tout le gate. Les quatre occurrences triadiques ne sont pas quatre types différents, et les groupes ont une preuve indépendante de co-gate, non une preuve de bitonalité ni de polyaccord.

## HR-214/exemple.mid — parallélisme quartal à fond tenu, hybride quartal

Huit blocs de trois touches du canal 0, `[62,67,72]`, `[64,69,74]`, `[71,76,81]`, `[67,72,77]`, `[62,67,72]`, `[71,76,81]`, `[64,69,74]`, `[62,67,72]`. Sept déplacements `+2, +7, −4, −5, +9, −7, −2` préservent `[5,5]` (`pure_fourth`). Fond `held` sur les sept transitions : basse enregistrée 38 (classe 2) des deux côtés, union de classes `[2,4,5,9]`, `total_sonority_constant: false` — les notes de la ligne supérieure changent entre les tranches, donc le gabarit constant ne s'applique pas à toute la sonorité, et aucune modalité n'est déduite de la pédale.

Les huit blocs portent aussi la relation hybride `nontertiary_layer_background` (`pure_fourth`, fond actif, `function_status: not_established`) ; 0 strictement supérieur sur tout le gate (des notes supérieures étrangères entrent dans certaines tranches de fond). L'intention `constant_structure` de `harmonic-intent-constant-structure.json` (blob `2926f297c1b3eabd730b521cff95747d7dae2df0`), relue sur ce même parcours, donne : `quartal-plus-two-held` **supported** (témoin 0–3739, `+2`, `held`), `quartal-plus-three-held` **not_demonstrated**, `avoid-quartal-plus-two-held` **avoidance_conflict** — exactement le comportement du noyau d'observation partagé, sans score esthétique ni fonction certifiée.

## MTE-2316/exemple.mid — constante tertiaire à fond changé

`[60,64,67,71]` → `[65,69,72,76]`, même gabarit `[4,3,4]`, déplacement `+5`, régime `pure_third`. Fond `changed` : basse 36 (classe 0) → 41 (classe 5), union de classes `[0,4,5,7,9]`, `total_sonority_constant: false`. Exemple tertiaire de déplacement à structure constante, distinct des quartes.

Hybride non tertiaire ×8 : 4 blocs de partition `pure_third` (les piles de quatre hauteurs ci-dessus et leurs suites `[57,60,64,67]`, `[55,59,62,65]` — quatre classes distinctes, donc aucune lecture triadique exacte au sens du contrat, bien que le régime d'empilement soit tertiaire) et 4 blocs d'ensemble `mixed` incluant la basse séparée (`[36,60,64,67,71]` etc.). Le libellé « non tertiaire » du kind signifie ici absence de lecture triadique exacte, pas une qualité non tertiaire perçue ; les alternatives couleur/fonction restent séparées et la fonction n'est pas établie.

## HR-213/exemple.mid — contre-cas conservé

Aucune transition constante promue (0), aucun bloc triadique sur fond (0) selon le contrat, comme attendu : les ii–V de l'exemple restent analysés par les autres détecteurs (`harmonic_paths` et voisins), pas par une géométrie constante co-gatée absente. En revanche, l'exécution complète rapporte 6 hybrides non tertiaires strictement au-dessus de leur fond (les seuls des sept entrées) : 5 `pure_third` (`[62,65,69,72]`, `[55,59,62,65]`, `[60,64,67,71]` ×2, `[62,65,69,72]`) et 1 `mixed` `[61,65,67,71]` `[4,2,4]`, basses de fond uniques 38, 43, 36, 38, 37, 36. Ce résultat hybride ne promeut aucune constante : les deux kinds restent distincts et le contre-cas constant est inchangé.

## HR-212/dominante-resout-devie-ou-glisse.mid — parallélisme chromatique de sonorités complètes, hors couche co-gatée

Le périmètre `layered_harmony` s'abstient (0 constante, 0 hybride) : le fichier oppose quatre lignes monophoniques (25 attaques × 4 pistes/canaux), donc les partitions source ont moins de trois hauteurs et aucune séquence de couche ne peut porter une transition constante. Ce n'est ni une preuve d'absence de structure ni une conclusion d'absence de fonction tonale.

Le parallélisme est relu dans `voicing_geometry`/`voicing_transition` sur la sonorité complète : les trois dernières géométries partagent les intervalles adjacents `[7,9,6]` (régime `mixed`) — `[43,50,59,65]` à 44160, `[44,51,60,66]` à 46080, `[46,53,62,68]` à 48000 — avec `registered_parallel_shift` `+1` puis `+2` et, sur ces deux transitions, aucune arrivée de quinte candidate (`arrival_candidates: []`). Les lectures dominantes restent des candidats concurrents (`dominant_context_occurrence` racines 7, 8, 10 aux trois ancres, parmi d'autres alternatives dont un mineur6) et le reste du parcours émet 16 `harmonic_formula_candidate` (prédominant–dominante–tonique en do majeur, terminaisons `tonic_arrival`/`deceptive`) ainsi que 4 transitions antérieures à arrivée de quinte candidate 7→0 sans décalage parallèle enregistré. La chaîne chromatique finale n'est donc pas conclue comme absence de fonction : elle est un glissement de géométrie de sonorité complète que le contrat de couche co-gatée, par construction, ne qualifie pas.

## Témoin original h21-stack-geometry — secondes, cluster chromatique, quintes

`analysis/examples/constant-cluster-witness.mid`, témoin pédagogique original AnaMu (ajouté avec la classification des familles, `70213701`), 10 blocs co-gatés. Quatre constantes, toutes à fond `absent` et déplacement `+2` : cluster chromatique pur `[60,61,62,63]` → `[62,63,64,65]` (`[1,1,1]`) ; seconde pure `[60,61,63]` → `[62,63,65]` (`[1,2]`) ; seconde pure `[60,62,64]` → `[62,64,66]` (`[2,2]`) ; quinte pure `[60,67,74]` → `[62,69,76]` (`[7,7]`). Aucun hybride (aucun fond). Ce témoin prouve la classification par famille (`pure_chromatic_cluster`, `pure_second`, `pure_fifth`) sur entrées construites pour cela ; il ne préjuge ni des exemples de cours ni du répertoire.

## Limites conservées

Le contrat exige des gates égaux dans un groupe : l'arpégiation, le legato différencié et les regroupements orchestraux implicites lui échappent. Les comparaisons d'une couche prennent les groupes consécutifs d'une même partition source (y compris non qualifiants pour les blocs), avec au moins trois hauteurs enregistrées, intervalles adjacents égaux, écart au plus quatre noires et décalage non nul. Le fond d'un bloc est mutualisé sur ses tranches ; `held` exige la même basse enregistrée (même touche) des deux côtés, `absent` laisse basse et classe à `null`. Chaque transition constante rapporte `total_sonority_constant: false` : union et basse peuvent changer même quand la géométrie de couche est constante.

Les relations `constant_layer_structure` et `nontertiary_layer_background` portent les champs couleur/fonction séparés (`geometric_description`, alternatives de lecture concurrentes, `function_status: not_established`, `tonal_function_established: false`, `elected_fundamental_pc: null`). Aucune fonction, modalité ou qualité perceptive n'est déduite des seules géométries ; aucune fusion avec `parallel.py` ni `registered_parallel_shift` n'est opérée — le parallélisme HR-212 de sonorité complète reste rapporté par son propre détecteur. Des chevauchements de preuves sont possibles entre blocs de partition et blocs d'ensemble ; les comptes ne sont pas un taux de reconnaissance. Aucun jugement d'orchestration perceptive ou de composition.
