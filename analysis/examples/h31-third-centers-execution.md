# H31 — Centres éloignés par tierce OLART-234 : do majeur ↔ la majeur

## Objet et limites d'emblée

Cette livraison versionne une preuve déjà produite par le moteur, elle
n'ajoute ni détecteur ni kind d'intention. Sur
`docs/courses/berklee-online/OLART-234/la-tonique-avant-le-theme.mid`
(blob git `9598f9b54f52eae747458f73d9dd42b7ad0fc229`, SHA-256
`1f5a22cec121ae809a33e49b48f822da610467f9bee3efcb50bffa677236a57e`,
PPQ 480, 244 attaques, fin 36480 ticks), `tonal_region_paths` compare
des installations candidates fondées sur des arrivées V7–I groupées :
do majeur (pc 0) vers la majeur (pc 9), puis la majeur vers do majeur,
deux fois de suite.

Il s'agit d'une **comparaison d'installation**, pas d'une modulation
établie : chaque observation porte
`installation_degree_and_modulation=not_established` et
`boundary_evidence.juxtaposition=not_established_without_formal_boundary`.
Aucune région n'est certifiée, aucune frontière formelle n'est posée,
et aucune classification générale des modulations n'est introduite.
Le rapport d'intention conserve ses deux limites verbatim :
`exact scoped candidate evidence only; absence is not musical impossibility`
et `no certified function, key, style, or aesthetic score`.

## Géométrie de tierce des centres

`third_geometry` (même classement triadique canonique que les
relations littérales de tierces) appliquée aux centres candidats
donne, dans les deux directions :

- C(0, majeur) → A(9, majeur) : déplacement de racine 9 pc,
  classes communes `[4]`, gauche seules `[0, 7]`, droite seules
  `[1, 9]`, `collection_relation=chromatic_mediant_compatible` ;
- A(9, majeur) → C(0, majeur) : déplacement 3 pc, classes
  `[4]`, gauche `[1, 9]`, droite `[0, 7]`, même relation.

Le même mode (majeur) et une unique classe commune (4, mi) fondent
le qualificatif `chromatic_mediant_compatible`. Ces classes sont
celles des triades canoniques théoriques des centres candidats,
non des notes entendues : la classe commune n'est ni une voix tenue
ni une preuve de conduite des voix, et la relation des centres reste
distincte des `literal_third_relations` entre triades effectivement
succédées.

## Observations relues (CLI gm1 sans intention)

| idx | Référence → destination | Arrivée réf. | Arrivées destination (ticks) | n | Continuation |
|---|---|---|---|---|---|
| 617 | C0 majeur → A9 majeur | 1440 | 5280 | 1 | `single_target_then_reference_return` |
| 618 | A9 majeur → C0 majeur | 5280 | 7680, 11040, 13440, 16800 | 4 | `repeated_target_support` |
| 619 | C0 majeur → A9 majeur | 20640 | 24480 | 1 | `single_target_then_reference_return` |
| 620 | A9 majeur → C0 majeur | 24480 | 26880, 30240, 32640, 36000 | 4 | `repeated_target_support` |

`destination_arrival_count` compte les dates d'arrivée distinctes
du centre de destination dans son bloc (non les lectures répétées
d'un même événement). Les portées d'observation sont respectivement
1440–8400, 5280–21120, 20640–27312 et 24480–36480 ; elles s'étendent
jusqu'à la fin d'évidence retenue par `tonal_region_paths`. Les
quatre lignes de `summary.third_related_centers` portent les deux
directions avec la géométrie ci-dessus.

## Spec versionnée et intention relue

[`analysis/validation/intents/olart234-third-centers.json`](../validation/intents/olart234-third-centers.json),
sur le modèle de `cm212-region.json` (kind existant
`tonal_installation`, aucun nouveau kind), contient en
`coordinate_system: midi_ticks` quatre contraintes `require`. Pour
ce kind, la portée d'intention est
`[arrivée de référence, première arrivée de destination]` — plus
courte que la portée d'observation ci-dessus. Les modes majeur des
deux centres sont épinglés dans chaque `match`, avec les pc et la
continuation observés.

| Contrainte | Portée (ticks) | Statut relu | Témoin |
|---|---|---|---|
| `c-to-a-single-return` | 1440–5280 | supported | observation 617 `tonal_installation_comparison` |
| `a-to-c-repeated-support` | 5280–7680 | supported | observation 618 `tonal_installation_comparison` |
| `c-to-a-single-return-second-cycle` | 20640–24480 | supported | observation 619 `tonal_installation_comparison` |
| `a-to-c-repeated-support-second-cycle` | 24480–26880 | supported | observation 620 `tonal_installation_comparison` |

Compteurs du rapport `harmonic_intent` : 4 `supported`, aucun
autre statut. `supported` signifie seulement qu'une observation
déjà émise par le moteur satisfait exactement la portée et le
prédicat déclarés ; ce n'est ni un taux de réussite musical ni
une notation esthétique, et la même réalisation pourrait être
confrontée à d'autres intentions sans modifier les notes.

## Rejeu

Le script versionné
[`analysis/validation/h31_third_centers_witness.py`](../validation/h31_third_centers_witness.py)
exécute la CLI gm1 sans puis avec `--harmonic-intent` (sorties
temporaires sous le répertoire tmp imposé par l'environnement),
puis relit `summary.third_related_centers`, les quatre observations
`tonal_installation_comparison` (dont
`destination_arrival_count`) et les statuts d'intention. Son statut
global n'est `complete` que si les six étapes sont observées ; ce
n'est pas une suite de tests.

```sh
python analysis/validation/h31_third_centers_witness.py
python -m anamu_analysis --repo . analyse docs/courses/berklee-online/OLART-234/la-tonique-avant-le-theme.mid --midi-profile gm1 --harmonic-intent analysis/validation/intents/olart234-third-centers.json
```

Exécution locale sur le checkout `3adf03bd49c1ec5f36ecb74b10e1527179421105`
(moteur inchangé par cette tâche, qui n'ajoute que la spec, le script
et ce rapport) : les deux CLI sortent avec le code 0, le script
rapporte `global_status: complete` (6 étapes `observed`),
244 attaques, et la ligne native affiche
`harmonic_intent_status: {supported: 4}` avec les quatre entrées
`third_related_centers` des deux directions.

## Ce que cette preuve n'établit pas

- Ni le degré d'installation ni la modulation : le champ
  `installation_degree_and_modulation` vaut `not_established` sur
  les quatre observations, et la juxtaposition des blocs n'est pas
  établie sans frontière formelle.
- Aucune région certifiée, aucune tonalité globale élue, aucune
  classification générale des modulations (médiante chromatique,
  double médiante ou autre) déduite de ce seul témoin : la relation
  `chromatic_mediant_compatible` décrit la compatibilité des
  collections triadiques canoniques des deux centres candidats
  (même mode, une classe commune), rien de plus.
- Aucune preuve de voix tenue ou de graphie : la classe commune 4
  est une classe de hauteurs théorique, pas un événement maintenu.
- Aucune composition produite : le même évaluateur
  `tonal_installation` pourra être rappelé sur une proposition,
  mais cette livraison ne contient aucune musique nouvelle, au-delà
  des entrées existantes en lecture seule.
