# H35 — Niveaux d'installation Beaudet par-dessus le contrat de jonctions — 20 décembre 2026

## Changement moteur (couche séparée, contrat v1 inchangé)

`analysis/anamu/tonal/modulation.py` ajoute, **à côté** de
`junction_type_contract` (contrat v1, source inchangée — vérifié par
diff du corps de la fonction contre `HEAD`) :

- le vocabulaire Beaudet (figure 7 de la page « installation » du modèle,
  lue le 20 décembre 2026) : `main_zone`, `secondary_real_zone`,
  `transit_zone`, `affiliated_zone`, statut explicite
  `INSTALLATION_LEVEL_NOT_ESTABLISHED = "not_established"` (« non_établi ») ;
- `InstallationComparison` : comparaison de deux centres ancrés déjà
  produite ailleurs (arrivées, ticks, support, continuation), lue sans
  modification ;
- `installation_levels_from_comparisons` : lecture du niveau sur la
  continuation observée — retour au centre de référence, étendue de
  support en ticks, concordance formelle déclarée
  (`align_form_boundaries`), jonctions typées du contrat v1 et les cinq
  échelles de `confirm_center` — **jamais un seuil numérique de cadences
  seul** ;
- `installation_levels` : pont noyau-seul depuis un `ModulationReport`.
  Faute de régions ancrées distinctes adjacentes (cas CM-212 A/B, où
  `analyze_work` fusionne les centres voisins), il s'abstient
  (`not_established` par région) plutôt que d'inventer une zone
  principale à partir du gagnant de hiérarchie.

Le niveau n'est produit que là où la preuve existe ; sinon la comparaison
reste en `not_established` explicite avec son motif et ses manques.
`installation_degree_and_modulation` cesse donc d'être uniformément
`not_established` uniquement aux comparaisons prouvées. Aucun nouveau
détecteur parallèle : les arrivées viennent de `tonal_region_paths` /
des constats sourcés de `confrontation`, les jonctions de
`analyze_junction`, la forme de `align_form_boundaries` (frontières
déclarées jamais inférées), les confirmations de `confirm_center`.

Lecture des niveaux (motivée par la continuation, pas par un comptage) :

- arrivée unique de la cible puis retour observé au centre de référence
  → `transit_zone` (zone relais) ;
- appuis répétés de la cible sans retour, avec étendue de support en
  ticks observée → `secondary_real_zone` (fermement installée) ;
- arrivée unique non résolue, rupture au-delà du bloc, ou support non
  observé → `not_established`, aucun niveau.

## Exécution

Script (parcours musical réel, aucune suite de tests) :
`analysis/validation/h35_installation_levels.py`. Il exécute les
séquences sourcées de `confrontation.py` et les MIDI réels du dépôt
(empreintes git vérifiées avant lecture : CM-212 `6303dfee…`, CM-227
`bacd38e1…`, OLART-234 `87448c2e…`, MTE-1221 `17700a57…` — conformes).

```bash
python3 analysis/validation/h35_installation_levels.py \
  --jsonl-out /mnt/new-home/leon-linux/home/leon/projects/devagent/data/tmp/opencode/h35i/h35-installation-levels.jsonl \
  > /mnt/new-home/leon-linux/home/leon/projects/devagent/data/tmp/opencode/h35i/h35-installation-levels-stdout.jsonl
```

Exécution locale : code de retour 0, `execution_status=complete`,
`failures=[]`, 10 lignes JSON (4 séquences sourcées + pont noyau + 4 MIDI
+ synthèse), stdout identique au JSONL.

## Résultats

### Séquences sourcées (`confrontation.py`)

| Séquence | Comparaison | Niveau | Arrivées (ticks) | Support (ticks) |
|---|---|---|---|---|
| CM-212-A | do → sol | `transit_zone` | 11520 | [11520, 28800) |
| CM-212-A | sol → do | `secondary_real_zone` | 14400, 21120, 28800 | [14400, 28800) |
| CM-212-B | do → sol | `secondary_real_zone` | 44160, 51840, 61440 | [44160, 63360) |
| MTE-1221-B | do min. → ré♭ | `secondary_real_zone` | 26880, 30720 | [26880, 30720) |
| OLART-234 | ré min. → do min. | `not_established` | 15360 | — (rupture) |

- **CM-212 A/B distincts** : en A, l'arrivée unique en sol à 11520 est
  suivie du retour à do à 14400 (constats `cm212a-arrivee-sol`,
  `cm212a-retour-do`) → transit ; en B, trois arrivées en sol sans retour
  (constats `cm212b-region`, `cm212b-pas-de-retour`, support documenté
  `[44160, 63360]`) → secondaire réelle. La distinction vient de la
  continuation, pas d'un comptage : l'échelle `cadence` de
  `confirm_center` est `absent` sur les deux séquences (elle ne crédite
  qu'après un degré 1 déjà observé) et est citée comme preuve parmi les
  cinq échelles (`frame`/`window` confirmées), sans seuil seul. Chaque
  niveau cite en outre la jonction typée du noyau (`imbrication` pour
  CM-212, `chromatic_junction` pour MTE-1221) et l'alignement de forme
  `no_data` (aucune frontière déclarée dans les séquences sourcées) —
  jamais une forme inférée.
- **OLART-234** : aucun niveau. La comparaison ré mineur → do mineur
  (arrivée unique à 15360) reste `not_established` avec le motif
  « arrivée unique non résolue : la continuation au-delà du bloc n'est
  pas établie, aucun niveau déduit du silence » ; le retour hors bloc à
  19200 reste hors rejeu (`hors_bloc` conservé dans la sortie), et
  aucune juxtaposition n'est fondée sur un silence.

### MIDI réels

- **CM-212 long** (`tonicisation-ou-region-en-sol.mid`, 132 attaques,
  33 trames) : trois comparaisons brutes
  `installation_degree_and_modulation=not_established` reçoivent les
  lectures motivées — do→sol `transit_zone` (arrivée 11520, support
  [11520, 13440), lectures doubles f3/f4 citées), sol→do
  `secondary_real_zone` (14400/21120/28800, support [14400, 30720)),
  do→sol (variante B) `secondary_real_zone` (44160/51840/61440, support
  [44160, 63360), lectures doubles f20/f21 citées). Frontières déclarées
  (6, 8, 23) : alignement `aligned` via `align_form_boundaries`.
- **CM-227** (`exemple.mid`, 17 attaques, 4 trames) : le moteur ne
  produit aucune comparaison (une seule arrivée confirmant sol, aucune
  région initiale) ; la couche ne produit aucun niveau ni région
  inventée (`levels=[]`, `not_established=[]`, statut brut absent car
  aucune ligne de comparaison n'existe).
- **OLART-234** (`cadencer-sans-conclure.mid`, 108 attaques, 27 trames) :
  comparaison ré mineur → do mineur `not_established` explicite
  (arrivée unique 15360, continuation `single_target_unresolved`,
  retour à 19200 au-delà de la rupture conservé hors niveau) ; frontière
  déclarée (21) alignée mais aucun niveau déduit — alignement et niveau
  restent des licences distinctes.
- **MTE-1221** : do mineur → ré♭ majeur `secondary_real_zone`
  (26880/30720, support [26880, 32640), frontière déclarée (13) alignée).

### Pont noyau-seul (`installation_levels`)

Sur les quatre séquences sourcées, le pont ne produit aucun niveau :
`analyze_work` ne sépare pas deux centres ancrés adjacents sur CM-212
A/B (région indécise fusionnée), et OLART-234 est coupé à la rupture
déclarée. C'est l'abstention voulue — la preuve des niveaux distincts
vit sur les comparaisons sourcées/MIDI, pas sur une région inventée.

## Contrat v1 inchangé

Le script vérifie `junction_type_contract` : version 1, les 13 clés
historiques, aucune clé d'installation, statuts épistémiques inchangés
(`THREE_TYPE_EPISTEMIC_STATUS`, certification « non établie », typage
perceptif « non évalué »). La couche d'installation porte son propre
statut (`INSTALLATION_EPISTEMIC_STATUS`) sans toucher au contrat.

## Limites

- Les niveaux sont des lectures motivées par la continuation observée
  sur les comparaisons disponibles ; ils ne certifient ni le modèle
  Beaudet complet, ni une segmentation, ni une région sur répertoire.
- L'échelle `cadence` du noyau symbolique reste absente des séquences
  courtes sourcées ; elle deviendrait une preuve parmi d'autres sur des
  séquences plus longues, toujours sans seuil seul.
- `main_zone` / `affiliated_zone` sont définis dans le vocabulaire mais
  aucun des cas validés ne les produit : les témoins disponibles ne les
  fondent pas, et la couche s'abstient plutôt que de les attribuer.
- Aucune suite de tests créée ni exécutée ; parcours musical réel
  uniquement (séquences sourcées + MIDI du dépôt).
