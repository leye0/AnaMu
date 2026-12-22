# Comparaison v1 → v2 — rejeu du lot de 100 (r56-rejeu-v2-lot100)

Contribution à l'usage idéal : valider le format v2 sur le terrain avant
toute analyse de masse — le chantier D ne doit pas extrapoler un format
non prouvé sur 1 331 chansons. Ce document compare champ par champ les
projections v1 (`projections.json`, schéma `anamu-pop-lot100-projections/v1`,
r54.5) et les projections v2 (`projections-v2.json`, schéma
`anamu-pop-projection/v2`) sur les 100 identités de `selection.json`,
re-analysées bornées depuis `lot-01/` (lecture seule).

## Périmètre et dénominateurs

- Lot : 100 identités (`selection.json`), toutes sha-revérifiées depuis
  `lot-01/items/<id>/score.mid` avant run.
- v1 : 99 projections + 1 refus nommé (`timeout_enveloppe_60s`,
  `livewhilewereyoung-408eb2677ce9`, rang 27).
- v2 : **96 projections + 4 refus nommés** (voir §Refus). Dénominateur
  des couvertures ci-dessous : **N=100** (les 4 refus comptent comme
  sans valeur, jamais comme `non_porte`).
- Cache pop : audit lecture seule avant/après identique hors horodatage
  `measured_at` — 14 888 161 o, 103 fichiers, sha par fichier inchangés.
  `lot-01` : 255/255 fichiers sha-conformes avant et après (manifeste
  `38ebe646…`, inventaire `bf937690…` inchangés).

## Refus nommés v2 (4/100, jamais promus)

| Rang | catalogue_id | Cause v2 | Cause v1 correspondante |
|---|---|---|---|
| 27 | livewhilewereyoung-408eb2677ce9 | `run_analyse_piece_en_echec` (enveloppe 60 s dépassée au run `analyse-piece`, mur caller 61,0 s) | `timeout_enveloppe_60s` — **même chanson, même cause rejouée telle quelle** |
| 42 | timber-4bd77a6e0fbc | `projection_v2_trop_volumineuse` (sérialisation v2 > 65 536 o) | — (v1 l'avait projetée) |
| 45 | rude-600e2c9366be | `projection_v2_trop_volumineuse` | — (v1 l'avait projetée) |
| 52 | animals-2f122c8c10f2 | `projection_v2_trop_volumineuse` | — (v1 l'avait projetée) |

Sur les 96 projections communes v1∩v2, `effectifs.traits_total` et
`repetitions_mesurees.comptes_par_kind` sont **identiques** à v1
(96/96, 0 écart) : la moitié traits v2 est une restriction bornée de la
même mesure, pas une re-mesure différente.

## Tempo (nouveau en v2 — en tête, valeur observée)

| Champ v2 | Avec valeur | `non_porte` (raison) | Vide publié |
|---|---|---|---|
| `tempo.mediane_bpm` | **96/100** | 0 (`aucun_evenement_tempo_declare` jamais déclenché) | — |
| `tempo.mediane_us_per_quarter` | 96/100 | 0 | — |
| `tempo.etendue_bpm` / `etendue_us_per_quarter` | 96/100 | 0 | — |
| `tempo.nombre_evenements_declares` | 96/100 (médiane 1, conflits simultanés 0/96) | jamais absent | 0 publié si absent |
| `tempo.nombre_changements` | 96/100 (0 changement: 61, ≥1: 35) | jamais absent | — |
| `tempo.changements` | 96/100 (liste dédupliquée tick/µs/bpm) | — | 0/96 vide |
| `tempo.positions_changement_ticks` | 35/100 non vide | jamais absent | 61/96 vide (publié) |
| `tempo.conflits_simultanes` | 96/100 (0 partout) | jamais absent | — |

- **96/100 chansons avec bpm** ; médiane des médianes = **115 bpm**
  (min 60, max 168 sur les 96 projetées).
- En v1, le tempo n'existait qu'en comptes de facettes
  (`declared_timing`, `metric_clock_change`) avec la limite publiée
  « valeurs tempo (µs/noire) non portées au niveau d'évidence traits ».
  v2 porte la valeur observée en double unité bpm/µs-noire.

## Champs v2 nouveaux : couverture sur les 100

| Champ v2 | Avec valeur | `non_porte` par raison (sur 96 projetées) | Notes |
|---|---|---|---|
| `schema`, `catalogue_id`, `rank_in_lot`, `midi_sha256`, `midi_octets` | 96/100 | jamais absent | identité + sha revérifié |
| `catalogue.titre` / `catalogue.artiste` | 96/100 | jamais absent | copie catalogue bornée ≤256 o UTF-8 |
| `ticks_per_quarter` | 96/100 | jamais absent | division PPQ stricte |
| `signatures_metriques.distinctes` | 94/100 non vide | — (vide publié) | 2/96 vide : aucune signature déclarée |
| `signatures_metriques.positions_premiere_occurrence` | 94/100 | — | aligné sur `distinctes` |
| `signatures_metriques.nombre_evenements_declares` | 96/100 | jamais absent | médiane 1, max 5 |
| `signatures_metriques.nombre_changements` / `positions_changement_ticks` | 96/100 (compteurs) | jamais absent | positions vides publiées quand 0 |
| `signatures_metriques.conflits_simultanes` | 96/100 (0 partout) | jamais absent | — |
| `duree_ticks`, `duree_noires` | 96/100 | jamais absent | 0 publié si vide |
| `duree_secondes` + `duree_secondes_base` | 96/100 | jamais absent | base : `declare` 76/96, `mixte_declare_et_defaut_smf` 20/96, défaut seul 0/96 ; médiane durée 51,0 s / 100,7 noires |
| `tonalite_mode` | **0/100** | `pas_de_centre_tonal_etabli` 96/96 | condition exacte du schéma jamais remplie au niveau `traits` (charges `observed` non fournies) — jamais dérivé de l'histogramme |
| `degres_distincts` | **0/100** | `pas_de_centre_tonal_etabli` 96/96 | suit `tonalite_mode` |
| `batterie_canal_9.histogramme` | 96/100 publiés | — (tableau vide si aucune note canal 9) | 92/96 avec touches >0 ; 4/96 à 0 attaque (vide publié, pas `non_porte`) |
| `batterie_canal_9.total_attaques` / `nombre_touches_distinctes` | 96/100 | jamais absent | 0 publié quand canal 9 absent |
| `patron_basse.par_signature` | 75/100 | `aucune_partition_de_basse_eligible` 19, `aucune_signature_metrique_declaree` 2 | méthode `rhythmic_observations` publiée |
| `patron_basse.partition_basse_selectionnee` | 74/100 | idem + `partitions_basses_differentes_selon_region` 1 | partitions par région comparées |
| `densites_par_canal` | 96/100 | — (vide si aucune note) | médiane 10 canaux/chanson |
| `etendues_hauteurs_par_canal` | 96/100 | — (vide si aucune note) | — |
| `velocites_par_canal` | 96/100 | — (vide si aucune note) | — |
| `repetitions_mesurees.comptes_par_kind` (5 kinds fermés) | 96/100 | jamais absent (0 publié par clé) | identiques à v1 sur 96/96 communes |
| `repetitions_mesurees.total` | 92/100 >0 | jamais absent | 4/96 à 0 |
| `repetitions_mesurees.positions_debut_ticks` | 92/100 non vide | — (vide si total 0) | max 441 ≤512 ; jamais nommées couplet/refrain |
| `effectifs_par_kind_detecteur` | 96/100 | jamais absent (vide si 0 trait) | médiane 26 couples, max 35 ≤96 ; kind/detector/count seulement |
| `effectifs.traits_total` | 96/100 | jamais absent | médiane 1516, min 4, max 13665 ; identique à v1 sur 96/96 |
| `provenance.methode` / `schema_version_rapport` / `genere_le_utc` | 96/100 | jamais absent | `anamu.doctoral-analysis/2` sur 96/96 |

Aucune raison `non_porte` au-delà de celles-ci n'a été déclenchée sur
le lot : `aucun_evenement_tempo_declare`, `aucune_note`,
`aucune_note_canal_9`, `signature_metrique_non_eligible_grille_huitiemes`,
`aucune_mesure_complete_dans_region_eligible`,
`conflits_signatures_metriques_simultanees`, `poids_temporel_nul`,
`duree_ticks_nulle`, `aucun_trait_de_repetition` comptent 0 sur les 96
projetées (ces absences sont publiées en compteurs/tableaux vides selon
la politique du champ, pas en `non_porte`).

## Tailles sérialisées (JSON compact, recommandées par chanson)

| | v1 (99 proj.) | v2 cœur schéma (96 proj.) |
|---|---|---|
| médiane | 23 882 o | **6 520 o** |
| min | 7 980 o | 3 843 o |
| max | 30 771 o | **10 308 o** |
| ≤ 65 536 o vérifiées | oui (toutes) | **oui — 96/96 ≤ budget, max 10 308 o** |

Les 3 refus `projection_v2_trop_volumineuse` de v2 sont des dépassements
de cardinalité du schéma (pas de taille finale) : jamais de projection
tronquée présentée comme complète. La taille v2 cœur est celle de
l'objet schéma sérialisé compact (hors métadonnées de run ajoutées au
fichier committé).

## Temps de run (enveloppe r54.5 inchangée)

- v2 : médiane **7,88 s**/chanson projetée, total projections
  **1 110,0 s**, total tous runs (96+4) **1 315,3 s** — un run lourd à
  la fois, ≤60 s internes, ≤25 Mio, RAM/CPU ≤50 %, timeout appelant 90 s.
- v1 (référence) : médiane 7,35 s, total projections 1 149,7 s,
  total tous runs 1 210,2 s.
- Base de dimensionnement du pilote du chantier D : à médiane ≈8 s et
  total ≈22 min pour 100 chansons, un pilote de quelques centaines de
  chansons reste une session bornée séquentielle ; extrapoler à 1 331
  chansons demanderait ≈3 h au même régime (hors refus), à borner par
  lots plutôt qu'en un seul run.

Chaque projection v2 porte `purge_verifiee: true` et
`wall_seconds_caller_total` ; les rapports complets ont été purgés un
à un après extraction vérifiée (discipline r54.5), sorties uniquement
sous `$TMPDIR` imposé. Aucun MIDI, parole ou rapport dans le dépôt.

## Champs v1 sans équivalent v2 (nommés, perte assumée du contrat v2)

| Champ v1 | Statut en v2 |
|---|---|
| `statut`, `midi_bytes_catalogue`, `midi_bytes_observed` | remplacés par `midi_octets` (octets relus) ; le statut vit au niveau fichier (`projections`/`refus_nommes`), pas par chanson |
| `catalogue.artiste_normalise`, `priorite_billboard`, `billboard_evidence`, `first_observed_hot100_date`, `chart_year*`, `genre_source_tags`, `genre_source_non_verifie_independamment`, `genre_triage`, `pop_genre_independently_verified`, `release_years_declared_by_lyrics_source`, `release_date_independently_verified`, `sounding_channel_count` | **sans équivalent v2** — le schéma v2 ne porte que `catalogue.titre`/`artiste` (bornés) ; ces métadonnées catalogue restent dans `selection.json`/v1, à recharger par jointure sur `catalogue_id` |
| `enveloppe_run.*` (wall caps, cpu, pics RAM/CPU, `report_sha256`, dérivations) | **sans équivalent v2 par chanson** — seule l'enveloppe agrégée subsiste au niveau fichier + `wall_seconds_caller_total`/`octets_*` ajoutés au committé ; les métriques caps détaillées ne sont pas conservées |
| `traits_summary.traits_by_kind`, `traits_by_scope_kind`, `observations_total` | réduits à `effectifs.traits_total` + couples (kind, detector, count) |
| `traits_summary.facettes_par_kind_detecteur[].concept_ids`, `claim_levels`, `scope_kind_counts`, `span_ticks_*`, `start_ticks_median`, `duration_quarters_median`, `vocal_dependent`, `limits` | **sans équivalent v2** — v2 restreint aux couples bornés (≤96) sans texte libre ; les médianes d'étendue/position et le marquage vocal v1 sont perdus dans v2 |
| `traits_summary.vocal_dependent_trait_count` | sans équivalent v2 |
| `facettes_nommees.familles` (8 familles nommées + règles) | **sans équivalent v2** — les familles nommées v1 (tempo_metrique, tonalite_mode, harmonie_progressions, batterie_percussion, basse, densites_texture, motifs_repetitions_mesurees, lignes_melodie) ne sont pas reprises ; le lookup doit les reconstruire depuis les couples v2 |
| `facettes_nommees.tempo_metrique.*` (comptes + `metric_clock_positions_ticks`…) | remplacé par le bloc `tempo` v2 observé (bpm/µs, changements, positions) — équivalent enrichi, sémantique différente |
| `facettes_nommees.repetitions_mesurees.etiquette`, `positions_tronquees_a` | sans équivalent (l'étiquette textuelle et le marqueur de troncature n'existent pas en v2 ; les comptes/positions sont identiques) |
| `report_limits`, `limites` | **sans équivalent v2 par chanson** — les limites vivent dans ce document et le schéma, pas dans chaque projection |
| `provenance.report_source_schema_version`, `input_fingerprint`, `knowledge_source_fingerprint` | remplacés par `provenance.schema_version_rapport` seul |
| `purge_verifiee` | conservé (vrai sur 96/96 projetées) |

## Champs d'identité communs (inchangés)

`catalogue_id`, `rank_in_lot`, `midi_sha256`, `catalogue.titre`,
`catalogue.artiste`, `purge_verifiee`, et — restreints — les effectifs
de traits et les répétitions mesurées (voir ci-dessus, 0 écart sur les
96 communes).

## Lecture pour l'usage idéal

Le lookup peut désormais répondre « tempo médian » (96/100, médiane
des médianes 115 bpm), « en quelles métriques » (94/100 avec signature
déclarée), « quelle batterie » (92/100 avec touches canal 9) et
« quelle basse » (74/100 avec partition unique sélectionnée) depuis
les seuls fichiers committés, avec dénominateurs et refus nommés.
Limites à traiter avant/moins le pilote D : 3/100 refus
`projection_v2_trop_volumineuse` (cardinalité schéma — à dimensionner),
tonalité toujours `non_porte` au niveau `traits` (0/100), et perte des
facettes nommées/enveloppe détaillée v1 (jointure nécessaire via
`catalogue_id` si le lookup en a besoin).
