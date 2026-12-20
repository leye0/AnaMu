# H07 — inventaire des figures 6/4 exactes sur témoins réels

Confrontation de l'inventaire littéral (`figures.exact_six_four`,
`figures.inventory_constant_bass`, `events.group_figures`) aux tranches
réelles livrées par `witness_midi` (cinq témoins) et `witness_musicxml`
(deux partitions), aux comptes documentés de
`analysis/examples/six-four-closure-execution.md` et
`six-four-inventory-execution.md` sur `origin/main` : **15 figures MIDI
groupées (3, 1, 4, 2, 5) et 4 figures écrites recouvrant les témoins MIDI,
sans double comptage**. Données : `h07-inventaire-figures-temoins.json`
(même dossier), produit par exécution locale des modules du dépôt sur les
octets réels (`git show origin/main:` et fichiers de partitions).

## Séparation collection sonnante / compatibilité écrite

`figures.exact_six_four` juge désormais en deux volets disjoints :

- **collection sonnante exacte** — classes actives exactement triadiques
  avec la quinte au grave : c'est ce jugement qui fonde la figure. Sur les
  témoins MIDI (`judge="sounding"`, graphies `convention`) elle seule vaut ;
- **compatibilité de quarte/sixte écrite** — intervalles orthographiés
  quatrième/sixte au-dessus de la basse vers fondamentale/tierce : établie
  (`True`/`False`) seulement sous graphie de source (`Slice.spelling_status
  ="source"`), ``None`` (« non établie ») sinon. Une graphie convention ne
  peut ni créer ni refuser une figure au titre d'un fait de source.

Le constructeur historique (`judge="written"` par défaut, graphies explicites)
exigeait la quarte/sixte écrite et refusait sans elles : sur les témoins MIDI
à graphie convention ce refus écrit masquait la collection sonnante (MTE-1221
refusée à 9600 ticks, Rameau-35 amputé de 3 figures) et, symétriquement,
promouvait des diminuées/augmentées de Rameau-3 qu'une graphie convention
désignait faussement comme quarte/sixte. Le parcours existant
(`python -m anamu.sixfour`) est inchangé : mêmes cas, mêmes lectures, même
refus motivé de l'exemple « refus-motive » (voir validations).

La collection historique documentée de l'inventaire
(`six_four_inventory.figure_key`) est `{0,5,8}`/`{0,5,9}` au-dessus du grave.
Les groupes sonnants exacts hors cette collection (diminuées/augmentées de
Rameau-3) sont recensés séparément comme `non_historical_sounding_groups` —
ni effacés, ni comptés dans les 15.

## Inventaire MIDI : 15 figures reproduites (3, 1, 4, 2, 5)

Tranches aux frontières onset+offset (273 au total, cf. inventaire MIDI).
Par témoin, figures groupées (`group_figures`) dans la collection historique :

| Témoin | Tranches | Figures groupées | Tranches exactes | Refus conservés |
|---|---:|---:|---:|---:|
| CM-211 | 27 | **3** | 3 | 24 |
| MTE-1221 | 16 | **1** | 1 | 15 |
| Rameau 12 | 39 | **4** | 6 | 33 |
| Rameau 3 | 124 | **2** | 7 | 117 |
| Rameau 35 | 67 | **5** | 7 | 60 |
| **Total** | **273** | **15** | 24 | 249 |

Les 15 figures par entrée sont exactement celles des rapports de clôture :
CM-211 à 11520/29760/47040 ticks ; MTE-1221 à 9600 ; Rameau-12 à
0–384, 1536–1728, 4608–4992, 6144–6336 ; Rameau-3 à 17664 (figure
cadentielle à résolution décalée) et 37056–37248 (non classée) ; Rameau-35
à 3840–4224+, 5376, 11520–11904+, 13056 et 13824 (sol mineur/ré arpégiant,
13632–13824 dans le rapport : la tranche à 13632 porte sol3 au grave avec la
même collection, la figure historique est la tranche à 13824 où le grave a
monté à ré4).

**Écart localisé et expliqué — Rameau-3, 4 groupes sonnants hors collection
historique**, recensés mais non comptés dans les 15 : diminuée/C3 à
13824–14208, diminuée/A♯2 à 15744, diminuée/F3 à 34944, augmentée/E3 à 38592.
Leurs collections au-dessus du grave sont `{0,6,9}` (diminuée) et `{0,4,8}`
(augmentée), hors `{0,5,8}`/`{0,5,9}` documenté. Avant séparation, deux de
ces tranches étaient refusées pour « quarte non écrite » sous graphie
convention (15744, 38592) et deux promues en figures (13824–14208, 34944) —
artefact de la graphie convention, désormais sans effet : ni création ni
refus au titre d'un fait de source.

## Partitions écrites : 4 figures en recouvrement, sans double comptage

| Partition | Notes | Tranches | Figures | Compatibilité écrite |
|---|---:|---:|---:|---|
| CM-211 (MusicXML) | 108 | 27 | **3** | `True` (3/3) |
| MTE-1221 (MusicXML) | 64 | 16 | **1** | `True` (1/1) |

Mêmes positions que les témoins MIDI correspondants (CM-211 : fractions 24,
62, 98 = 11520/29760/47040 ticks à PPQ 480 ; MTE-1221 : fraction 20 = 9600
ticks), mêmes classes au-dessus du grave (`{0,5,9}` majeur, `{0,5,8}`
mineur). Les quatre figures écrites **recouvrent** les témoins MIDI et ne
s'ajoutent pas aux quinze — aucun double comptage, conformément aux rapports
de clôture (« quatre figures écrites », « ne s'ajoutent pas au total de
quinze »). La compatibilité écrite n'est revendiquée que sur ces graphies de
source ; sur les témoins MIDI elle vaut `None` partout.

Aucune partition MusicXML vérifiée n'existe pour Rameau 3/12/35 : aucune
graphie ne leur est attribuée comme fait de source (graphie `convention`
partout, identités par `event_ids` MIDI conservées).

## Refus motivés : visibles par groupe de grave constant, aucun effacé

Chaque tranche non exacte garde son verdict motivé dans le JSON, regroupé par
basse enregistrée constante (`inventory_constant_bass`, groupes `bass_groups`
avec leurs refus) et par-kind au niveau témoin :

| Témoin | Basse hors quinte | Classe étrangère / non triadique | Triade incomplète | Quarte/sixte non écrite |
|---|---:|---:|---:|---:|
| CM-211 | 21 | 3 | 0 | 0 |
| MTE-1221 | 9 | 5 | 1 | 0 |
| Rameau 12 | 8 | 6 | 19 | 0 |
| Rameau 3 | 29 | 21 | 67 | 0 |
| Rameau 35 | 35 | 12 | 13 | 0 |

Aucun refus « quarte ou sixte non écrite » n'apparaît sur les témoins MIDI :
sous graphie convention, ce motif ne peut plus ni créer ni refuser une
figure. Sur les partitions écrites, les mêmes refus sonnants sont conservés
(24 + 15) et les quatre figures y sont `written_compatible=True` — le motif
écrit reste disponible sous graphie de source sans avoir été nécessaire ici.
Aucun compte n'a été atteint en effaçant un refus : les 249 refus MIDI et
les 39 refus écrits sont intégralement sérialisés avec leurs motifs.

## Identités, réattaques, grille

Chaque figure groupée porte `identity_event_ids` (union des `event_ids` de
ses tranches), `reattacks`/`held` observés par chevauchement et
`grid_positions` (fractions de noire déclarée, sans accent perçu inventé).
Contrôles effectués sur les groupes multi-tranches :

- **Rameau-12, figures 0–384 et 4608–4992** : deux tranches chacune, **aucun
  `event_id` commun** entre les deux tranches, toutes réattaques
  (`reattacks=6, held=0` par figure) — ce sont des réattaques, non des
  tenues, comme documenté (« sans identifiant de note commun aux deux.
  Elles ne sont donc pas des notes tenues »).
- **Rameau-35, figures 3840–4224 et 11520–11904** : réattaques dominantes
  (8 réattaques, 2 tenues filtrées par lignes : deux lignes tiennent leur
  hauteur pendant que les autres réattaquent) — les identités par ligne sont
  conservées dans les `event_ids` de chaque tranche, sans fusion.
- **Figure 13824 (Rameau-35)** : aucune identité partagée avec la tranche
  précédente à basse sol3 (13632) — « aucun événement identique n'est partagé
  entre ces deux tranches » (rapport de clôture), vérifié sur les `event_ids`.
- **Rameau-3, 17664** : grave A2 tenu au-delà, ré5 maintenu puis réattaqué à
  18816 (hors figure) — la réattaque reste une réattaque, la tenue une tenue.

Les positions de grille sont les fractions elles-mêmes (onset/beat, beat =
noire déclarée) ; aucune position forte n'est déduite d'une fonction
cadentielle (« une position forte ne constitue pas à elle seule une fonction
cadentielle »).

## Limites

- Le jugement sonnant général inclut diminuées/augmentées ; seule la
  collection historique `{0,5,8}`/`{0,5,9}` est comptée dans les 15/4
  documentés. Les 4 groupes hors collection de Rameau-3 sont un constat
  nouveau borné à ce témoin, pas une extension du périmètre H07.
- Textures non simultanées et excursions ornées (H18/H26) hors périmètre :
  aucune figure n'est fabriquée par réduction.
- `resolve_local` exige encore une quarte/sixte écrite : inchangé, hors
  périmètre de cette tâche (les résolutions documentées restent celles des
  rapports de clôture, non réexécutées ici).
- Empreintes des témoins vérifiées par les inhibiteurs existants
  (`witness_midi`/`witness_musicxml`, SHA blob) ; aucune écriture dans
  `corpus/` ni `docs/courses/`.

## Validations exécutées

- `python -m anamu.sixfour` (depuis `analysis/`) : parcours inchangé, 10 cas,
  7 figures exactes, lectures {cadentielle: 2, de passage: 1, de pédale: 1,
  arpégiante: 1}, refus motivé conservé — sortie identique à l'avant-séparation.
- Suite existante : `PYTHONPATH=analysis python3.12 -m pytest analysis/tests -q`
  → **58 passed** (les 53 annoncés + 5 présents sur la branche).
- Inventaire réexécuté : `PYTHONPATH=analysis python3.12 -m
  anamu.sixfour.witness_inventory` (module ad hoc consommé pour produire le
  JSON livré, non conservé dans le dépôt) → 15 figures MIDI historiques
  (3, 1, 4, 2, 5), 4 groupes sonnants hors collection recensés, 4 figures
  écrites en recouvrement, 249 + 39 refus motivés sérialisés.
- Aucune nouvelle suite de tests ni workflow CI.
