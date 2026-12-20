# Motifs numérotés du catalogue Beaudet — chantier 34 (20 décembre 2026)

## Matière et opération

Lecture directe de Luce Beaudet, *L'œil qui entend, l'oreille qui voit* :
[définition de la formule](https://bw.musique.umontreal.ca/nm/2categorie.htm)
(au moins trois fonctions, terminaison en V admise),
[catalogue](https://bw.musique.umontreal.ca/nm/catalogue.htm) (figure
`petitcatalogue.jpg`, SHA-256 `df1ccf79d9038083134ca57b638c9e849d14acdab0158abf622e1f370b0b17bc`),
[instructions](https://bw.musique.umontreal.ca/nm/instruction.htm)
(« toutes les formules pourraient se terminer par V »),
[illustrations](https://bw.musique.umontreal.ca/nm/illustration.htm)
(étiquettes par motif `etiquetteNN.jpg`),
[définition de la marche](https://bw.musique.umontreal.ca/nm/marche.htm),
[classification](https://bw.musique.umontreal.ca/nm/classification-marche.htm)
(les douze types, figure `revuef17.jpg`, SHA-256
`bf04f5ca6cf32f0011b743265e63500b79c5d377b64f94de17ae78ae6ecd3af5`) et
[combinaisons](https://bw.musique.umontreal.ca/nm/melange.htm).
Vérification motif par motif des schémas graphiques du catalogue le
20 décembre 2026, croisée avec l'étiquette d'illustration de chaque motif.

`BEAUDET_MOTIFS` (`analysis/anamu_analysis/harmonic_syntax.py`) encode,
**à côté des neuf gabarits génériques `FORMULAS`** (ni renommés ni
remplacés, toujours consommés par `harmonic_intent`), les seuls motifs
dont le schéma se traduit en degrés simples sans invention — chaque
position un degré unique de la tonique de l'unité, sans « V de »,
sans N, sans inversion, sans position optionnelle, sans portée double :

| Gabarit | Motif | Figure du catalogue | Étiquette d'illustration | Pattern encodé |
|---|---|---|---|---|
| beaudet_01 | 1 | IV V I (II, N empilés) | IV V I | (4,5,1) |
| beaudet_02_ii | 2 | II V I (VI, IV, II ou N, VII empilés) | II V I | (2,5,1) |
| beaudet_02_ii_open | 2 | II V (cadence à la dominante) | II V I | (2,5) |
| beaudet_03_iv | 3 | I IV II V I (V de IV, V de II, N, V empilés) | I IV II V I | (4,2,5,1) |
| beaudet_06 | 6 | VI V I (IV, V de V empilés) | VI V I | (6,5,1) |
| beaudet_07 | 7 | VI V I (IV, V de V empilés) | IV V I | (6,5,1) |
| beaudet_08_iii | 8 | III IV V I (V, V de V empilés) | III IV V I | (3,4,5,1) |
| beaudet_11 | 11 | VII V I | VII V I | (5,1) |
| beaudet_12 | 12 | I VI IV II V I (II, N empilés) | III IV V I | (1,6,4,2,5,1) |
| beaudet_13 | 13 | VI IV V I (IV, II, N empilés) | III II V I | (6,4,5,1) |
| beaudet_16 | 16 | IVdeIV IV V I | II I V I | (4,5,1) |

Divergences consignées dans le registre, jamais élues : motif 3 (tête
V de V de la figure non encodée, noyau I IV II V I de l'étiquette
encodé) ; motif 7 (VI de la figure contre IV de l'étiquette) ; motif 11
(VII non encodable comme degré simple, seul le noyau V I commun est
encodé) ; motif 12 (figure et étiquette au-delà du noyau terminal
IV V I) ; motif 13 (VI IV V I contre III II V I) ; motif 16 (tête
IVdeIV non encodée, noyau IV V I commun encodé) ; motif 2 ouvert
(« V— » de la figure contre II V I de l'étiquette, lecture ouverte
seulement via l'instruction générale).

**Non encodés, explicitement** (`BEAUDET_MOTIFS_NOT_ENCODED`) : motifs
3 (tête V de V), 4 (I6 / III / IV² / V de V), 5 (I6, V de V), 6a
(V de IV / V de II / N), 6b (traits de degré tenu I —— V —— I), 9
(V de V, V de II), 10 (V de IV / V de II, flèches d'échange à deux
portées), 14 (V de IV), 15 (IVdeIII), 17 (demi-cadence phrygienne IV6
encadrée), 18 (V de IV / V de V, V ouvert), 19 (V de IV / V de II / N /
V), 20a–20g (motifs contrapuntiques renversables à deux portées).
Les **combinaisons** (`melange.htm` : motifs 1+3 puis 4 ; 20, 6a en
marche, 3 ; 7, 3, 2 ; 11, 10, 3 ; 6a et 2 entrelacés ; 20g, 9, 1 ; 10,
1, 3 entrelacés ; 19, 2, 17) et les **douze types de marche** sont
vérifiés à la source mais non encodés : les combinaisons sont des
lectures de partitions, pas des schémas de degrés, et les types de
marche exigent une géométrie modèle/reproduction au-delà des candidates
plurisonores existantes (`BEAUDET_COMBINATIONS_NOT_ENCODED`).

Chaque lecture Beaudet porte `beaudet_motif`, `beaudet_source`
(pattern, degrés de figure et d'étiquette, pages et images sources) et
`catalogue_identity = 'beaudet_motif_<n>'` ; les gabarits génériques
conservent `catalogue_identity = 'not_established'` et aucun champ
Beaudet. Les lectures nommées sortent sous le kind dédié
`beaudet_formula_candidate` (concept `harmony.beaudet_catalogue_motifs`),
de sorte que le kind historique `harmonic_formula_candidate` — et ses
comptes — est inchangé. Les noyaux Beaudet ne sont lus que sur une
arrivée tonique réalisée (les figures du catalogue se terminent sur I) ;
un motif encodé sans témoin produit une abstention explicite dans
`beaudet_motif_report` (`no_witness_in_batch`), jamais une lecture
fabriquée.

## Exécution locale

`python analysis/validation/h34_catalogue_motifs_execution.py` depuis la
racine du dépôt, en lecture seule, sur le lot historique h29 (dix MIDI
pédagogiques des rapports harmonic-syntax / cadential-anchor, blobs Git
SHA-1 vérifiés avant exécution) : statut `complete`, aucun échec.
Le script h29 existant a été rejoué sans modification : `complete`.

Les **neuf gabarits génériques sont inchangés** sur le lot : unités
24→33, lectures de formules 45→63, rapprochements (récurrences
consécutives rejouées depuis les seules lectures génériques) 18→33,
avant (ancrages ordinaires à trois classes) comme après (détecteur
natif avec promotions racine-tierce). Aucun écart de compte à motiver.

Lectures nommées Beaudet (même lot, ancrages ordinaires / après
promotions) : 54 → 87 lectures, dont le noyau (5,1) du motif 11
dominant (20 → 30), beaudet_02_ii (13 → 22), beaudet_01 (8 → 13),
beaudet_16 (8 → 13), beaudet_03_iv (2 → 5), beaudet_13 (3 → 3) et
beaudet_12 (0 → 1, sur l'arrivée promue de CM-212 tonicisation). Six
gabarits seulement ont un témoin sur les ancrages ordinaires ;
`beaudet_02_ii_open`, `beaudet_06`, `beaudet_07`, `beaudet_08_iii` et
`beaudet_12` s'abstiennent explicitement sur ce périmètre (« avant ») —
aucune lecture n'est fabriquée pour eux. Les comptes sont des lectures
candidates qui se recouvrent (un même suffixe peut porter un gabarit
générique et un motif nommé), pas des occurrences indépendantes ni une
mesure de couverture.

## Limites

- Les schémas du catalogue sont graphiques et lus à la source le
  20 décembre 2026 (images SHA-256 consignés ci-dessus et dans le
  registre) ; les divergences figure/étiquette sont consignées motif
  par motif et aucune variante n'est électée quand la source en donne
  deux. Seuls les noyaux en degrés simples partagés par la figure et
  l'étiquette sont encodés.
- Les noyaux courts (motif 2 ouvert (2,5) et noyau du motif 11 (5,1))
  sont lus seulement sur arrivée tonique réalisée ; aucune terminaison
  ouverte ou détournée ne leur est attribuée.
- Aucune suite de tests : le script h34 exécute le moteur natif sur les
  témoins vérifiés et asserte les invariants (registre, identité de
  catalogue, totaux historiques, abstentions). Pas de nouveau morceau.
