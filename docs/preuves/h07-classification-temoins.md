# H07 — classification cadentielle / de passage / de pédale / arpégiante sur témoins réels

Confrontation de `classify.classify_six_four` (H07.d) aux figures exactes des
cinq témoins MIDI et des deux partitions MusicXML du chantier 7, avec les
tranches voisines (`prev`/`nxt`, `following`, `previous`), aux constats
documentés de `analysis/examples/six-four-closure-execution.md` sur
`origin/main` (cas CM-211 et Rameau 35) et de
`six-four-inventory-execution.md` : **10 lectures candidates et 7 figures
sans lecture sur 15 figures MIDI groupées**. Données : `h07-classification-temoins.json`
(même dossier), produit par exécution locale des modules du dépôt sur les
octets réels (`git show origin/main:` pour les MIDI, fichiers de partitions
pour les MusicXML). La classification n'impose jamais de fonction : les
lectures concurrentes et les figures sans lecture sont conservées avec
preuves et contre-preuves (`KindEvidence`, sérialisables).

## Comptes : 10 lectures, 7 figures sans lecture — reproduits

Unités de comptage, comme dans les rapports de clôture : les **figures
groupées** de l'inventaire (tranches consécutives à même triade et même basse
enregistrée, collection historique `{0,5,8}`/`{0,5,9}` au-dessus du grave) et,
à l'intérieur, les **lectures candidates par tranche évaluée**
(`six_four_inventory` évalue chaque tranche d'une figure). Lecture =
`KindEvidence.supported` (preuves non vides, aucune contre-preuve).

| Témoin | Figures | Lectures par tranche évaluée | Figures sans lecture (groupées) |
|---|---:|---:|---:|
| CM-211 | 3 | 3 | 0 |
| MTE-1221 | 1 | 1 | 0 |
| Rameau 12 | 4 | 3 | 2 |
| Rameau 3 | 2 | 1 | 1 |
| Rameau 35 | 5 | 2 | 4 |
| **Total** | **15** | **10** | **7** |

Détail par figure groupée (union de ses tranches) :

| Témoin | Figure (ticks) | Lectures supportées |
|---|---|---|
| CM-211 | 11520 | cadentielle |
| CM-211 | 29760 | de passage |
| CM-211 | 47040 | de pédale (+ cadentielle concurrente bloquée, voir ci-dessous) |
| MTE-1221 | 9600 | cadentielle |
| Rameau 12 | 0–192 | cadentielle (aux deux tranches 0 et 192) |
| Rameau 12 | 1536–1728 | — sans lecture |
| Rameau 12 | 4608–4992 | — sans lecture |
| Rameau 12 | 6144–6336 | cadentielle |
| Rameau 3 | 17664 | cadentielle (résolution décalée) |
| Rameau 3 | 37056–37248 | — sans lecture |
| Rameau 35 | 3840–4224 | — sans lecture |
| Rameau 35 | 5376 | — sans lecture |
| Rameau 35 | 11520–11904 | — sans lecture |
| Rameau 35 | 13056 | — sans lecture |
| Rameau 35 | 13824 | cadentielle **et** arpégiante (concurrence conservée) |

Le total de 10 lectures par tranche évaluée se décompose en 9 figures lues
portant 10 lectures (Rameau-35/13824 en porte deux) ; les 7 figures restantes
n'en portent aucune — exactement le constat documenté (« 15 figures groupées,
10 lectures, 7 figures sans lecture »). Le décompte historique par entrée
(4, 1, 2, 1, 2 lectures pour CM-211, MTE-1221, Rameau 12, Rameau 3, Rameau 35)
est reproduit à l'unité près pour MTE-1221, Rameau 3 et Rameau 35 ; pour
CM-211 et Rameau 12 l'écart est localisé ci-dessous (unité de comptage et
pédale stricte).

### Écart localisé — CM-211 : 4 lectures documentées, 3 par tranche

Le rapport d'inventaire compte « 3/4 » pour CM-211 (3 figures / 4 lectures) :
la quatrième lecture est la cadentielle concurrente de la figure de pédale
47040, comptée au titre de la géométrie (« Une lecture cadentielle
concurrente présente également 4→3 et 6→5 »). `classify_six_four` conserve
les deux faits séparément et fidèlement : la lecture cadentielle porte les
trois preuves (résolution simultanée à 48000, basse C3 préservée, accord
fondamental à l'arrivée) **et** la contre-preuve bloquante « retour de pédale
observé : lecture cadentielle concurrente, non retenue seule » ; la lecture
de pédale est la seule supportée, `primary="de pédale"`, avec la note
« retour de pédale : lecture concurrente de la résolution conservée ». Ni la
résolution n'efface le retour, ni le retour n'efface la résolution — mais une
seule lecture est *supportée* au sens `supported`. L'écart est donc une
différence de convention de comptage (lecture concurrente comptée ou non),
localisée en figure (CM-211 @47040) et en tranche (unique) ; aucun fait n'est
perdu.

### Écart localisé — Rameau 12 : 2 lectures documentées, 3 par tranche

Le rapport d'inventaire compte 2 lectures pour Rameau 12 (figures 0–384 et
6144–6336 en cadentielle par lignes). Le classifieur local, qui évalue chaque
tranche du groupe 0–192 séparément, produit une lecture cadentielle à 0 et
une seconde à 192 (même figure groupée, résolution à 384 depuis chacune) :
3 lectures par tranche évaluée sur la même figure lue. La géométrie
historique, elle, ne compte que la tranche d'arrivée de la figure. L'écart
est localisé en figure (Rameau 12, 0–192) et en tranches (0, 192) : même
figure, même lecture, comptée deux fois par tranche. Les deux autres figures
de Rameau 12 (1536, 4608–4992) restent sans lecture, comme documenté.

## Cas imposés par le périmètre

### CM-211 — le concurrent de pédale bloque la cadentielle isolée ; le passage reste passage

- **47040 (C3)** : `primary = de pédale` (unique supportée). La cadentielle
  conserve ses trois preuves mais est bloquée par le retour de pédale observé
  à 48000 (collection de la tranche précédente 46080 restaurée sur C3) :
  `supported=False`, contre-preuve explicite. Aucune lecture cadentielle
  isolée n'est produite.
- **29760 (D3)** : `primary = de passage`, unique. Basse C3→D3→E3 en pas
  écrits conjoints ascendants entre deux collections extérieures C majeur
  identiques et distinctes de la figure. Résolution locale `non observée`
  (basse D3→E3 dès 30720) : aucune résolution à basse constante n'est forcée.
  Même résultat sur la partition écrite (fraction 62).
- **11520 (G2)** : cadentielle unique (résolution simultanée à 12480) — le
  témoin positif de contraste.

### Rameau 35 — arpégiation et cadentielle coexistent sans étiquette unique

Figure **13824** (sol mineur/ré, grave D4, collection `{2,7,10}`) :
`primary = indéterminée`, `ambiguous = True`, alternatives
`[cadentielle, arpégiante]` — aucune étiquette unique imposée.

- *Arpégiante* : voisine précédente 13632 à la même collection exacte, grave
  G3 (55) → D4 (62) ; le trajet est attesté par les lignes correspondantes
  (préfixes d'identité par piste/canal : `t7:c7` et `t11:c12` portent G3 à
  13632 puis D4 à 13824, déplacement commun +7 demi-tons ; aucun événement
  identique partagé entre les tranches, la ligne `t5:c5` restant sur D4
  réattaquée — conformément au rapport de clôture).
- *Cadentielle* : résolution simultanée à 14208 (G4→F♯4, A♯4→A4 sonnant sous
  graphie convention), basse D4 préservée, accord fondamental D majeur à
  l'arrivée.

Les deux lectures sont supportées simultanément ; `FigureReading.alternatives`
les conserve toutes deux.

### Rameau 3 — 37056–37248 reste non classée ; 17664 cadentielle décalée

- **37056** (C3) : `primary = indéterminée`, aucune lecture supportée
  (« aucune fonction supportée : figure conservée sans fonction imposée »).
  Résolution `non observée` (basse C3→D3 dès 37248). La figure demeure non
  classée, comme documenté.
- **17664** (A2) : cadentielle unique par résolution **décalée** (sixte F5→E5
  à 18432, quarte D5 réattaquée à 18816 puis C♯5 à 19008, grave MIDI 45 tenu
  17664→19200). La preuve « accord fondamental » est prise à la tranche
  d'arrivée 19008 (collection `{1,4,9}` sur A2), non à la tranche
  intermédiaire 18432 — voir correctif ci-dessous.

## Correctifs bornés dans `classify.py` révélés par la confrontation

Le code antérieur produisait, sur les mêmes fenêtres : CM-211 correct sur les
trois figures ; MTE-1221 correct ; Rameau-12/1536 faussement « de passage » ;
Rameau-3/17664 faussement sans lecture (cadentielle refusée) ; Rameau-35/13824
faussement « cadentielle » seule (arpège manquant). Quatre écarts réels,
corrigés sans toucher aux autres modules :

1. **Cadentielle décalée (Rameau-3/17664).** Le fait « accord fondamental »
   était jugé sur `nxt` (18432, collection intermédiaire `{2,4,9}` non
   fondamentale) au lieu de la tranche d'arrivée de la résolution décalée
   (19008). `_arrival_slice` prend désormais, quand la résolution est
   complète, la tranche où la dernière voix atteint sa cible
   (`fourth/sixth_resolved_at`). Sans résolution complète, l'arrivée reste
   `nxt` : comportement inchangé.
2. **Passage entre collections distinctes (Rameau-12/1536).** La basse
   F♯3→E3→D3 forme bien deux pas écrits conjoints descendants, mais sous
   trois collections différentes (`{2,6,9}`, `{1,4,9}`, `{2}`) : la figure
   n'est pas traversée par le pas, elle en est un membre. Correction :
   le passage exige en outre des collections extérieures identiques entre
   elles et distinctes de la figure (géométrie historique
   `before == after != p`). Le pas conjoint reste en preuve ; la
   contre-preuve est explicite. CM-211/29760 (C→D→E entre deux C majeurs)
   reste « de passage ».
3. **Pédale de continuation intra-groupe.** Une tranche de continuation
   d'une figure groupée (même collection, même basse des deux côtés :
   Rameau-12/4800, Rameau-35/3840 et 11520 lus depuis leur première tranche)
   recevait une lecture « de pédale » par simple constance bilatérale.
   Correction : la pédale suit la géométrie historique stricte — basse
   constante des deux côtés **entre deux collections extérieures identiques
   et distinctes de la figure**. Les continuations littérales restent sans
   lecture de pédale (« continuation littérale de la figure, pédale non
   établie » en contre-preuve) ; CM-211/47040 (C majeur des deux côtés)
   reste « de pédale ».
4. **Arpège unilatéral et voisine fondamentale (Rameau-35/13824).** L'ancien
   code exigeait la même collection des deux côtés avec basse déplacée :
   le cas documenté (13632 même collection, puis résolution) était invisible.
   Correction en deux temps, fidèle à la géométrie historique *et* au
   parcours existant : (a) une voisine à la même collection à basse
   déplacée sur un membre **non fondamental** de la triade suffit
   (unilatéral) ; (b) une voisine **fondamentale** (basse = racine de la
   collection commune, ex. G3 pour sol mineur) ne fonde l'arpège que si le
   trajet des lignes graves correspondantes entre voisine et figure est
   attesté par les identités d'événements des tranches (préfixe
   piste/canal, déplacement commun non nul). Sans ce trajet, la voisine
   fondamentale reste le départ usuel des cadentielles/pédales
   historiques (I–64–V, I–IV64–I) et bloque la pédale seule sans fonder
   l'arpège. Le cas historique « arpégienne » (do–mi–sol–mi) et les cas
   cadentiels/pédale du parcours restent inchangés.

Aucun autre module modifié. Aucune fonction n'est déduite d'une simple
collection de notes : chaque lecture exige des faits de tranches voisines
(résolution locale et tranche d'arrivée, pas conjoints et collections
extérieures, constance bilatérale, trajet de lignes graves) ; les
`KindEvidence` (kind, preuves, contre-preuves) et les `FigureReading`
(primary, alternatives, ambiguous, notes) restent sérialisables via
`as_dict()` — le JSON livré les expose intégralement par tranche.

## Figures hors collection historique (pour mémoire, hors des 15)

Les groupes sonnants exacts hors `{0,5,8}`/`{0,5,9}` de Rameau 3 (inventaire
H07 : diminuées à 13824–14208, 15744, 34944 ; augmentée à 38592) sont
classifiés par le même code sans être comptés dans les 15 figures : sans
lecture pour 13824–14208, 34944 et 38592 ; `de pédale` pour 15744 (A♯2 tenu
des deux côtés entre collections identiques distinctes). Ils ne modifient ni
les comptes ni le périmètre.

## Route écrite : 4 figures en recouvrement, lectures concordantes

| Partition | Figure (fraction) | Lecture |
|---|---|---|
| CM-211 | 24 (G2) | cadentielle |
| CM-211 | 62 (D3) | de passage |
| CM-211 | 98 (C3) | de pédale (cadentielle bloquée par le retour, comme en MIDI) |
| MTE-1221 | 20 (G2) | cadentielle (mode mineur) |

Mêmes positions et mêmes lectures que les témoins MIDI correspondants ; graphies
de source (pas diatonique écrit, sixte mineure Eb4 de MTE-1221) conservées à
côté des hauteurs de concert, jamais fusionnées en un fait de source unique.
Aucune partition vérifiée pour Rameau 3/12/35 : aucune graphie ne leur est
attribuée.

## Limites

- Le classifieur suit la géométrie historique par tranches adjacentes : les
  excursions ornées, réductions non simultanées et clôtures formelles de
  phrase (H18/H26/H28/H29) restent hors périmètre ; aucune hiérarchie de
  phrase n'est déduite.
- Sous graphie convention (MIDI nu), la résolution locale observe le pas
  sonnant (1–2 demi-tons) sans nombre diatonique revendiqué ; la cible reste
  l'intervalle écrit tierce/quinte que la triade sonnante exacte impose
  (cf. `h07-resolutions-temoins.md`).
- Le trajet arpégiant fondamental exige des identités d'événements par ligne
  dans les tranches fournies ; sans elles (tranches construites sans
  `event_ids` par ligne), la voisine fondamentale seule ne fonde pas l'arpège
  — lacune signalée, pas contournement.
- Les figures sans lecture conservent leurs contre-preuves par lecture dans
  le JSON : l'absence de lecture est inspectable tranche par tranche.

## Validations exécutées

- Parcours existant inchangé : `python -m anamu.sixfour` (depuis `analysis/`)
  → 10 cas, 7 figures exactes, lectures {cadentielle: 2, de passage: 1,
  de pédale: 1, arpégiante: 1}, identiques à l'avant-correctif.
- Suite existante : `PYTHONPATH=analysis python3.12 -m pytest analysis/tests -q`
  → **204 passed**.
- Confrontation réexécutée localement (script ad hoc non conservé, sorties
  dans `/mnt/new-home/leon-linux/home/leon/projects/devagent/data/tmp/h07class/`
  et JSON livré) : 15 figures MIDI groupées historiques → 10 lectures par
  tranche évaluée, 7 figures sans lecture ; CM-211 @47040 cadentielle bloquée
  par le retour de pédale, @29760 de passage sans résolution forcée ;
  Rameau-35 @13824 cadentielle + arpégiante concurrentes (`ambiguous`) ;
  Rameau-3 @37056 non classée, @17664 cadentielle décalée ; 4 figures écrites
  concordantes.
- Aucune nouvelle suite de tests ni workflow CI.
