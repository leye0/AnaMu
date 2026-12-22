# Projection v2 du corpus pop — schéma `anamu-pop-projection/v2` (chantier 56, tâche schéma)

**Ce document est le contrat, publié avant tout code de masse.** Il fixe quelles
valeurs observées sont conservées par chanson dans les projections v2 du lot
pop, d'où vient chaque champ, comment l'absence est publiée, et prouve
arithmétiquement le budget dur de **65 536 octets sérialisés par chanson**.
La forme machine est [`schema.json`](schema.json) (même schéma, même liste de
champs, mêmes bornes, mêmes raisons fermées). Le rejeu v1→v2 sur le lot de 100
et la comparaison champ par champ sont les livrables des tâches suivantes du
chantier 56, pas de ce contrat ; rien n'est ici rejoué ni annoncé comme tel.

## Contribution à l'usage idéal

Pour que le lookup humain puisse répondre « en tempo médian », « en quelles
métriques », « quelle batterie » en langage musical, ce schéma conserve enfin
des **valeurs observées bornées** (tempo en bpm **en tête**, signatures,
histogramme de touches du canal 9, densités et étendues par canal,
vélocités, patron rythmique de basse par la méthode publiée, répétitions
mesurées, effectifs par détecteur) au lieu des seules facettes agrégées v1 —
avec, pour chaque champ, sa source exacte, sa méthode de calcul en une passe
bornée et sa politique `non_porte`. Tout champ absent est publié `non_porte`
nommé, jamais estimé : le lookup répondra donc avec dénominateurs et échecs
nommés, sans jamais recevoir de passage copié d'une œuvre source.

## Sources réutilisées (rien n'est réimplémenté ici)

- **Lecture MIDI stricte** : `analysis/anamu_analysis/midi_io.py:read_midi`
  (mido, division PPQ stricte, aucun appariement de voix automatique). Les
  champs `features['tempo_events']` (événements `set_tempo`, µs/noire bruts),
  `features['time_signature_events']`, `features['notes']`,
  `features['ticks_per_quarter']`, `features['end_tick']` sont les sources
  MIDI-directes de tous les champs agrégats de la v2.
- **Horloge tempo / conversion** :
  `analysis/anamu_analysis/tempo_relations.py:TempoClock` et
  `DEFAULT_QUARTER_US = 500000` (défaut SMF de lecture, jamais déclaré).
- **Conflits simultanés** : `analysis/anamu_analysis/detectors.py:notated_timing`
  (champ `simultaneous_conflicts`, axes tempo et meter).
- **Grille rythmique publiée (patron de basse)** :
  `analysis/anamu_analysis/rhythmic_observations.py:rhythmic_observations`,
  exposée par le détecteur `rhythmic_context`/`rhythmic_grid_profile`
  (`analysis/anamu_analysis/detectors.py:rhythmic_context`).
- **Vélocités (contre-épreuve publiée)** :
  `analysis/anamu_analysis/detectors.py:velocity_commands`
  (`encoded_velocity_distribution`, comptes des vélocités par `(track,
  channel)` sur les mêmes notes).
- **Répétitions mesurées et effectifs par détecteur** : traits du rapport
  `analyse-piece --evidence traits`, agrégés par les fonctions publiées
  `analysis/validation/r54_pop_lot100.py:facet_aggregate` et
  `analysis/validation/r54_pop_lot100.py:family_facets` /
  `REPETITION_KINDS` (les 5 kinds fermés ci-dessous). Étiquette conservée :
  répétitions mesurées, jamais nommées couplet/refrain, aucune forme affirmée.
- **Catalogue** : `corpus/pop/lot100/selection.json` (identité, sha256,
  titre, artiste, rang), sha256 relu et confronté avant tout run comme en 54.5.

## Règles générales

1. **Sérialisation et budget.** JSON compact UTF-8, séparateurs
   `(",", ":")`, `ensure_ascii=false`, sans indentation. Le budget de
   65 536 octets s'applique à la projection **entière sérialisée**, mesurée
   avant écriture. En dépassement — cardinalité au-delà d'une borne de champ,
   texte catalogue au-delà de 256 octets UTF-8, ou total sérialisé >
   65 536 — le rejeu refuse la chanson sous le nom fermé
   **`projection_v2_trop_volumineuse`**, compte le refus dans ses totaux, et
   n'écrit **aucune** projection pour cette chanson : jamais de troncature
   silencieuse, jamais de projection partielle promue.
2. **Aucune estimation.** Un champ non porté vaut l'objet
   `{"non_porte": "<raison>"}` avec une raison prise dans la liste fermée
   ci-dessous, ou un tableau/compteur vide publié quand le champ publie
   explicitement son absence par le compte (cas précisés champ par champ).
   Les défauts de convention (500 000 µs/noire SMF, 4/4) ne sont jamais
   publiés comme des déclarations : `duree_secondes_base` les nomme.
3. **Forme `non_porte`.** Les champs à valeur scalaire ou objet portent
   l'objet `{"non_porte": raison}` ; les champs en tableau portent un tableau
   vide **plus** le compteur associé à 0, sauf quand le tableau lui-même est
   le seul porteur (patron de basse : `non_porte` sur la partition, raisons
   sur `par_signature` vide — voir le tableau des champs).
4. **Ordres déterministes.** Tout tableau est trié selon l'ordre publié du
   champ (tick, canal, `(numerator, denominator)`, `(kind, detector)`,
   `midi_key`, …) ; aucun ordre d'itération de hachage ne fuit dans la sortie.
5. **Interdits.** Aucune liste de notes (ni onsets/pitches individuels),
   aucun payload complet de rapport ou d'événements, aucun champ libre non
   borné. Seuls `catalogue.titre` et `catalogue.artiste` sont textuels,
   bornés à 256 octets UTF-8 chacun (constat mesuré sur le lot : max 39 et
   44 octets). Les textes libres de la v1 (`limits`, `concept_ids` par
   facette) sont **exclus** de la v2 : non bornés, ils ne peuvent pas entrer
   dans un schéma à budget dur.

## Raisons fermées de `non_porte`

Treize raisons, et aucune autre. Toute absence hors de cette liste est un
bug du rejeu, pas une raison improvisée :

| Raison | Portée |
|---|---|
| `aucun_evenement_tempo_declare` | tempo (tous champs `tempo.*` à valeur) |
| `aucune_signature_metrique_declaree` | signatures métriques, patron de basse |
| `aucune_note` | densités, étendues, vélocités par canal |
| `aucune_note_canal_9` | histogramme du canal 9 (tableau vide + total 0) |
| `signature_metrique_non_eligible_grille_huitiemes` | patron de basse (conditions exactes de `rhythmic_observations`) |
| `aucune_mesure_complete_dans_region_eligible` | patron de basse |
| `aucune_partition_de_basse_eligible` | patron de basse, partition sélectionnée |
| `partitions_basses_differentes_selon_region` | partition sélectionnée (pas de partition unique pour la chanson) |
| `conflits_signatures_metriques_simultanees` | patron de basse (`rhythmic_observations` s'abstient sur conflit) |
| `poids_temporel_nul` | réservée : médiane tempo pondérée impossible (poids total nul) — la définition publiée retombe alors sur la médiane non pondérée, donc cette raison n'est émise que si même les événements dédupliqués sont absents, cas déjà couvert par `aucun_evenement_tempo_declare` ; elle est gardée fermée pour interdire tout repli improvisé |
| `pas_de_centre_tonal_etabli` | `tonalite_mode`, `degres_distincts` (valeur par défaut, voir ci-dessous) |
| `duree_ticks_nulle` | `densites_par_canal` (division par `duree_noires` = 0/ppq) |
| `aucun_trait_de_repetition` | positions de répétitions (tableau vide quand le total vaut 0) |

## Le tempo, en tête et en double unité

Le bloc `tempo` est le premier bloc de valeurs après l'identité : c'est lui
que le lookup lira en premier (« en tempo médian »). Chaque valeur existe en
**double unité** — bpm lisible humain **et** µs/noire source — avec la
conversion publiée au champ `tempo.conversion` :

```
bpm = 60000000 / microseconds_per_quarter     (arrondi à 3 décimales)
```

- `tempo.mediane_us_per_quarter` / `tempo.mediane_bpm` : médiane **pondérée
  par la durée en ticks** jusqu'à l'événement déclaré suivant (dernier
  événement pondéré jusqu'à `end_tick`) sur les événements `set_tempo`
  dédupliqués par `(tick, µs/noire)` ; si le poids total est nul, médiane
  non pondérée des événements dédupliqués. Les conflits simultanés restent
  des événements distincts (comptés dans `tempo.conflits_simultanes`).
- `tempo.etendue_us_per_quarter` / `tempo.etendue_bpm` : `[min, max]`.
- `tempo.changements` : chaque événement déclaré dédupliqué
  `{tick, us_per_quarter, bpm}`, trié par `(tick, us_per_quarter)`, borné à
  64 objets.
- `tempo.positions_changement_ticks` : ticks des seuls changements de
  valeur (le premier événement n'est pas un changement), borné à 64.
- `tempo.nombre_evenements_declares`, `tempo.nombre_changements`,
  `tempo.conflits_simultanes` : compteurs jamais absents (0 publié).

Aucun événement déclaré → médianes et étendues valent
`{"non_porte": "aucun_evenement_tempo_declare"}`. Le défaut SMF
`500000 µs/noire` de `tempo_relations.DEFAULT_QUARTER_US` n'est **jamais**
substitué à une déclaration absente dans le bloc tempo ; il n'intervient que
dans `duree_secondes`, et `duree_secondes_base` publie alors
`defaut_smf_500000_us_per_quarter_non_declare` ou le cas mixte. À ce jour le
schéma v1 publiait déjà la limite « valeurs tempo non portées au niveau
traits » : la v2 lève exactement cette absence par la lecture MIDI-directe
bornée ci-dessus, pas par une expansion des rapports (purgés en 54.5).

## Tonalité et degrés : `non_porte` par défaut, condition exacte de portage

L'analyse actuelle **n'établit aucun centre tonal** : les détecteurs
`tonal_context` publient explicitement « no established modal center »,
« no center or mode is elected », « center_and_modal_function =
not_established » (`analysis/anamu_analysis/detectors.py`, `tonal_context`),
et les armures ne sont pas récupérées (`midi_io.read_midi` range les
`key_signature` dans `text_events` : nombre de caractères + sha256, valeur
perdue). La primitive `tonal_context.diatonic_roles(keys, tonic, mode)`
exige un tonique explicite qu'aucun détecteur n'élect.

Donc, dans la v2 :

- `tonalite_mode` vaut **par défaut**
  `{"non_porte": "pas_de_centre_tonal_etabli"}` pour toute chanson.
  **Condition exacte de portage** : publiée seulement si un détecteur émet,
  pour la pièce entière, un trait **non candidat** (claim_level hors
  conditionnel/candidat) portant explicitement `tonic_pc` (0..11) et `mode`
  parmi `{major, natural_minor, harmonic_minor, melodic_minor}` (les quatre
  valeurs de `TONAL_SCALE_VARIANTS`), sans limite établissant l'absence de
  centre élu. Aucun détecteur actuel ne satisfait cette condition : sur le
  lot rejoué, le champ vaudra donc toujours `non_porte`, et c'est le résultat
  correct, pas un manque du schéma.
- `degres_distincts` vaut **par défaut** le même `non_porte`
  (`pas_de_centre_tonal_etabli`). **Condition exacte de portage** :
  `tonalite_mode` porté en valeur pour la même chanson ; les degrés sont
  alors les intervalles `(pitch_class − tonic_pc) mod 12` distincts observés
  sur les notes, triés (12 valeurs fermées 0..11).

## Champ par champ : source, calcul en une passe, borne, absence

La table ci-dessous est exhaustive : chaque champ de `schema.json` y figure
une fois. La colonne « borne » donne la taille maximale **encodée** (JSON
compact) utilisée dans la démonstration de budget de la section suivante.
« Une passe » = balayage unique et borné de la source indiquée (notes,
événements déclarés, ou traits du rapport), sans matérialisation d'une liste
de notes ni d'un rapport complet dans la projection.

| Champ | Source exacte et méthode (une passe bornée) | Borne (encodé) | Absence publiée |
|---|---|---|---|
| `schema` | Constante du présent contrat. | 1 chaîne, 24 car. | jamais absent |
| `catalogue_id` | `selection.json` `catalogue_id`, copie. | ≤ 64 car. ASCII | jamais absent |
| `rank_in_lot` | `selection.json` `rank_in_lot`, copie. | ≤ 4 chiffres | jamais absent |
| `midi_sha256` | `selection.json` `midi_sha256`, re-vérifié en lecture séquentielle avant run (refus en amont si non-conforme). | 64 car. hex | jamais absent |
| `midi_octets` | Octets relus pendant la lecture sha du `score.mid`. | ≤ 10 chiffres | jamais absent |
| `catalogue.titre` | `selection.json` `title`, copie. | ≤ 256 o UTF-8 | jamais absent |
| `catalogue.artiste` | `selection.json` `artist`, copie. | ≤ 256 o UTF-8 | jamais absent |
| `ticks_per_quarter` | `features['ticks_per_quarter']` (`midi_io.read_midi`). | ≤ 7 chiffres | jamais absent (erreur nommée si non-PPQ) |
| `tempo.mediane_us_per_quarter` | `features['tempo_events']` (`midi_io`, `set_tempo`) ; médiane pondérée par durée en ticks entre événements déclarés dédupliqués ; repli médiane non pondérée si poids nul. | entier ≤ 8 chiffres | `non_porte: aucun_evenement_tempo_declare` |
| `tempo.mediane_bpm` | Dérivé de la médiane µs/noire ci-dessus : `60000000 / µs`, 3 décimales. | ≤ 10 car. | même `non_porte` |
| `tempo.etendue_us_per_quarter` | Min/max des µs/noire déclarés dédupliqués (une passe). | 2 entiers ≤ 8 chiffres | `non_porte: aucun_evenement_tempo_declare` |
| `tempo.etendue_bpm` | Conversion publiée appliquée à chaque borne, ordre croissant restauré. | 2 nombres ≤ 10 car. | même `non_porte` |
| `tempo.nombre_evenements_declares` | Compte des événements tempo dédupliqués `(tick, µs)`. | ≤ 6 chiffres | jamais absent (0 publié) |
| `tempo.nombre_changements` | Passe triée par tick : événements dédupliqués de valeur ≠ précédente. | ≤ 6 chiffres | jamais absent (0 publié) |
| `tempo.conflits_simultanes` | Ticks à ≥ 2 valeurs distinctes (`notated_timing`, axe tempo). | ≤ 6 chiffres | jamais absent (0 publié) |
| `tempo.changements` | Événements déclarés dédupliqués `{tick, us_per_quarter, bpm}`, tri `(tick, µs)`, conversion publiée. | ≤ 64 objets | tableau vide (compteur à 0) |
| `tempo.positions_changement_ticks` | Ticks des seuls changements (même passe). | ≤ 64 entiers | tableau vide |
| `tempo.conversion` | Constante publiée `bpm = 60000000 / microseconds_per_quarter`. | 38 car. | jamais absent |
| `signatures_metriques.distinctes` | Couples `(numerator, denominator)` distincts de `features['time_signature_events']`. | ≤ 16 objets | tableau vide + compteur 0 |
| `signatures_metriques.positions_premiere_occurrence` | Premier tick par couple distinct (min des ticks, une passe), aligné sur `distinctes`. | ≤ 16 entiers | tableau vide (aligné) |
| `signatures_metriques.nombre_evenements_declares` | Compte dédupliqué `(tick, num, den)`. | ≤ 6 chiffres | jamais absent (0 publié) |
| `signatures_metriques.nombre_changements` | Passe triée : couple ≠ précédent. | ≤ 6 chiffres | jamais absent (0 publié) |
| `signatures_metriques.positions_changement_ticks` | Ticks des seuls changements. | ≤ 64 entiers | tableau vide |
| `signatures_metriques.conflits_simultanes` | Ticks à ≥ 2 couples distincts (`notated_timing`, axe meter). | ≤ 6 chiffres | jamais absent (0 publié) |
| `duree_ticks` | `features['end_tick']` (`midi_io`). | ≤ 9 chiffres | jamais absent (0 publié) |
| `duree_noires` | `duree_ticks / ticks_per_quarter`, 6 décimales. | ≤ 16 car. | jamais absent (0 publié) |
| `duree_secondes` | Segments de `TempoClock` entre événements déclarés, `Σ ticks × µs / 1e6`, 6 décimales ; segment avant première déclaration (ou sans déclaration) au défaut SMF publié par `duree_secondes_base`. | ≤ 16 car. | jamais absent, base toujours publiée |
| `duree_secondes_base` | Position du premier événement tempo vs tick 0 : `declare` / `mixte_declare_et_defaut_smf` / `defaut_smf_500000_us_per_quarter_non_declare`. | 1 des 3 valeurs fermées | jamais absent : c'est la publication de l'absence |
| `tonalite_mode` | **Aucune passe en v2** (voir section tonalité) : forme réservée `{tonic_pc 0..11, mode ∈ 4 valeurs fermées}`. | valeur ≤ 80 o ; `non_porte` ≤ 60 o | **défaut** `non_porte: pas_de_centre_tonal_etabli` |
| `degres_distincts` | **Aucune passe en v2** tant que `tonalite_mode` n'est pas porté ; sinon intervalles mod 12 distincts sur les notes. | ≤ 12 entiers 0..11 | **défaut** `non_porte: pas_de_centre_tonal_etabli` |
| `batterie_canal_9.histogramme` | `features['notes']` canal 9 (zéro-based) : compteurs par `midi_key`, une passe. Libellé honnête : canal 9, **pas** une preuve de batterie (profil `unknown`, pas `gm1`) ; `midi_io` exclut le canal 9 des sonorités pitched seulement sous hypothèse `gm1` explicite. | ≤ 128 paires `[key, compte]` | tableau vide (`aucune_note_canal_9`, total 0) |
| `batterie_canal_9.total_attaques` | Somme des comptes de l'histogramme (même passe). | ≤ 7 chiffres | jamais absent (0 publié) |
| `batterie_canal_9.nombre_touches_distinctes` | Cardinalité des `midi_key` du canal 9 (même passe). | 0..128 | jamais absent (0 publié) |
| `patron_basse.par_signature` | Méthode publiée `rhythmic_observations` : grille en croches (`unité = ppq/2`, slots `num×(8//den)`), régions de signature disjointes ; partition basse = `(track, channel)` hors canal 9 de médiane de `midi_key` la plus basse parmi celles à attaque sur grille dans les mesures complètes (.**départage** `(track, channel)` croissant) ; `attaques_par_slot` = nombre de mesures complètes où cette partition attaque exactement sur le slot. | ≤ 16 objets × ≤ 24 slots | `non_porte` par raison : aucune signature / non éligible / aucune mesure complète / aucune partition / conflits |
| `patron_basse.partition_basse_selectionnee` | Partition retenue (même passe) ; une seule pour toute la chanson, sinon `non_porte: partitions_basses_differentes_selon_region`. | ≤ 60 o | raisons fermées du patron |
| `densites_par_canal` | `features['notes']` : attaques par canal ; `attaques_par_noire = attaques / duree_noires`. Aucun canal inventé. | ≤ 16 objets | tableau vide (`aucune_note`) ; taux 0.0 si `duree_noires` = 0 (`duree_ticks_nulle`) |
| `etendues_hauteurs_par_canal` | `features['notes']` : min/max/`ecart` de `midi_key` par canal. | ≤ 16 objets | tableau vide (`aucune_note`) |
| `velocites_par_canal` | `features['notes']` : médiane (demi-entier possible), min, max de `velocity` par canal ; contre-épreuve `velocity_commands`. | ≤ 16 objets | tableau vide (`aucune_note`) |
| `repetitions_mesurees.comptes_par_kind` | Traits du rapport filtrés sur les 5 kinds fermés `REPETITION_KINDS` de `r54_pop_lot100.py`, comptés en une passe ; jamais nommées couplet/refrain. | objet à 5 clés fermées | jamais absent (0 publié par clé) |
| `repetitions_mesurees.total` | Somme des 5 comptes (même passe). | ≤ 7 chiffres | jamais absent (0 publié) |
| `repetitions_mesurees.positions_debut_ticks` | Ticks de début de scope des traits des 5 kinds (`scope_span_ticks` de `r54_pop_lot100.py`), tri croissant, doublons conservés. | ≤ 512 entiers | tableau vide (`aucun_trait_de_repetition`) |
| `effectifs_par_kind_detecteur` | Traits du rapport agrégés par `(kind, detector)` (`facet_aggregate` de `r54_pop_lot100.py`, sans `concept_ids`/`limits` libres de la v1). | ≤ 96 objets | tableau vide seulement si 0 trait |
| `effectifs.traits_total` | Somme des comptes `effectifs_par_kind_detecteur`. | ≤ 7 chiffres | jamais absent (0 publié) |
| `provenance.methode` | Constante du rejeu : `analyse-piece --evidence traits` (profil `unknown`) + passe MIDI-directe bornée `midi_io.read_midi`. | ≤ 90 car. | jamais absent |
| `provenance.schema_version_rapport` | Champ `schema_version` du rapport d'analyse (copie). | ≤ 32 car. | jamais absent (rapport illisible refusé en amont) |
| `provenance.genere_le_utc` | Horodatage ISO 8601 UTC du rejeu. | 20 car. | jamais absent |

Deux précisions de vocabulaire, pour que le lookup ne sur-interprète pas :
le canal 9 n'est pas « la batterie » (le profil `unknown` ne garantit ni
timbre GM ni batterie effective — `midi_io` le dit explicitement) et la
« basse » du patron est une **partition source** `(track, channel)` retenue
par la règle publiée de médiane de hauteur, jamais une voix de basse
inférée. Les deux champs publient leurs règles ; aucun ne nomme un
instrument réel ni une voix.

## Budget ≤ 64 Ko : démonstration arithmétique

Convention d'encodage pour le calcul : JSON compact, chiffres au maximum de
leur borne, noms de clés réels du schéma, une virgule par élément. Chaque
ligne = **cardinalité maximale bornée × taille maximale encodée par élément**
(la taille d'un élément inclut ses clés, accolades/crochets et sa virgule
raisonnée à l'entier supérieur). Le total doit rester ≤ 65 536 octets ; le
rejeu (tâche suivante) revérifie en outre le total sérialisé réel de chaque
chanson et refuse sous `projection_v2_trop_volumineuse` tout dépassement.

| Bloc / champ | Cardinalité max | Taille max encodée / élément | Sous-total (o) |
|---|---:|---:|---:|
| Identité (`schema`, `catalogue_id`, rang, sha256, octets, titre, artiste, `ticks_per_quarter`) | 8 champs scalaires | — (somme des maxima : constante 42 + id 72 + rang 22 + sha 84 + octets 20 + titre 272 + artiste 272 + ppq 28, arrondie) | 900 |
| `tempo` — médianes, étendues, conversion, compteurs (`mediane_us`, `mediane_bpm`, `etendue_us` [2], `etendue_bpm` [2], `nombre_evenements_declares`, `nombre_changements`, `conflits_simultanes`, `conversion`) | 9 valeurs | ≤ 30 o chacune en moyenne encodée (clé + valeur max) | 280 |
| `tempo.changements` | 64 objets `{tick,us_per_quarter,bpm}` | 75 o | 4 800 |
| `tempo.positions_changement_ticks` | 64 entiers | 9 o | 576 |
| `signatures_metriques.distinctes` | 16 objets `{numerator,denominator}` | 55 o | 880 |
| `signatures_metriques.positions_premiere_occurrence` | 16 entiers | 9 o | 144 |
| `signatures_metriques.positions_changement_ticks` | 64 entiers | 9 o | 576 |
| `signatures_metriques` — compteurs (`nombre_evenements_declares`, `nombre_changements`, `conflits_simultanes`) | 3 entiers | ≤ 10 o | 40 |
| `duree_*` (`duree_ticks`, `duree_noires`, `duree_secondes`, `duree_secondes_base`) | 4 scalaires | ≤ 62 o (base fermée la plus longue) | 160 |
| `tonalite_mode` + `degres_distincts` (forme valeur maximale réservée ; forme `non_porte` réelle ≤ 60 o chacun) | 2 champs | 80 o et 60 o | 140 |
| `batterie_canal_9.histogramme` | 128 paires `[midi_key, compte]` | 38 o | 4 864 |
| `batterie_canal_9` — total + touches distinctes | 2 entiers | entiers courts | 120 |
| `patron_basse.par_signature` | 16 objets `{numerator, denominator, attaques_par_slot[≤24], nombre_mesures_completees}` | 200 + 24×7 = 368 o | 5 888 |
| `patron_basse.partition_basse_selectionnee` + compteurs | 1 objet + entiers | ≤ 60 o + entiers | 350 |
| `densites_par_canal` | 16 objets (canaux 0..15) | 95 o | 1 520 |
| `etendues_hauteurs_par_canal` | 16 objets (canaux 0..15) | 80 o | 1 280 |
| `velocites_par_canal` | 16 objets (canaux 0..15) | 90 o | 1 440 |
| `repetitions_mesurees.comptes_par_kind` (5 clés fermées longues) + `total` | objet fermé | ≤ 45 o/clé | 300 |
| `repetitions_mesurees.positions_debut_ticks` | 512 entiers | 9 o | 4 608 |
| `effectifs_par_kind_detecteur` | 96 objets `{kind ≤40 car., detector ≤32 car., count}` | 210 o | 20 160 |
| `effectifs.traits_total` | 1 entier | ≤ 7 chiffres | 40 |
| `provenance` (`methode`, `schema_version_rapport`, `genere_le_utc`) | 3 chaînes | 90 + 32 + 20 car. encodés max | 200 |
| Squelette JSON (accolades racine et de blocs, clés de blocs restantes, virgules inter-champs) | — | estimation haute | 600 |
| **Total borné** | | | **49 866** |

**Total : 49 866 octets ≤ 65 536 octets, marge 15 670 octets (24 %).**
Le champ dominant est `effectifs_par_kind_detecteur` (96 × 210 = 20 160 o) :
même avec 96 couples — très au-delà des 35 couples maximum observés sur le
lot v1 (44 kinds distincts sur 99 chansons, 9 détecteurs) — le budget tient.
La marge couvre les écarts d'arrondi d'encodage (virgules, échappements
UTF-8 de titre/artiste jusqu'à 256 o chacun déjà inclus à leur maximum).

### Comportement en dépassement (nommé, compté, jamais tronqué)

Si une cardinalité dépasse sa borne (par exemple > 64 événements tempo
déclarés, > 512 positions de répétition, > 96 couples kind/détecteur) **ou**
si le total sérialisé réel dépasse 65 536 octets, le rejeu v2 :

1. refuse la chanson sous le nom fermé **`projection_v2_trop_volumineuse`** ;
2. compte ce refus dans ses totaux publiés (par cause, comme les
   `refus_par_cause` de la v1 : `timeout_enveloppe_60s`, etc.) ;
3. n'écrit **aucune** projection partielle pour cette chanson.

Aucune troncature silencieuse, aucun champ raccourci, aucun « en voici 64
sur 300 » : la liste tronquée de la v1 (positions de répétitions coupées à
200 avec `positions_tronquees_a`) est précisément le comportement que la v2
interdit pour ses propres listes — si la valeur vraie ne tient pas dans la
borne, la chanson est refusée nommément, pas dégradée.

## Ce que ce schéma ne porte pas (et ne promet pas)

- **Aucun rejeu ici.** Ce livrable est le contrat ; la passe bornée sur le
  lot de 100 et la comparaison v1→v2 champ par champ relèvent des tâches
  suivantes du chantier 56 (`lot-01/` en lecture seule, rapports purgés un à
  un, cache sha inchangé, projections v1 non modifiées).
- **Pas de tonalité établie, pas de degrés** tant que la condition de
  portage ci-dessus n'est pas remplie par le moteur (`non_porte` par défaut).
- **Pas de batterie ni de voix de basse assertées** : canal 9 et partition
  source publiés sous leurs noms honnêtes, avec leurs règles.
- **Pas de textes libres** : `limits`, `concept_ids` et notes individuelles
  de la v1 sont hors schéma ; seules les valeurs numériques bornées et les
  chaînes fermées/constantes entrent dans le budget.

## Validation de ce contrat

```bash
timeout 60 python3 -c "import json; json.load(open('corpus/pop/projection-v2/schema.json')); print('schema json valide')"
```

plus le contrôle borné de cohérence (chaque champ de `schema.json` cité dans
ce fichier avec source, borne et politique `non_porte`), exécuté dans la
tâche et consigné dans son bilan.
