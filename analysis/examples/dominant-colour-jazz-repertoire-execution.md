# Contrat de couleur de dominante confronté au répertoire jazz existant — chantier 24

Parcours en lecture seule du noyau natif `dominant_contrasts` (profil `gm1`) sur
six MIDI existants non confrontés à ce contrat dans
[`dominant-contrast-execution.md`](dominant-contrast-execution.md). Script dédié :
[`analysis/validation/h24_dominant_colour_repertoire.py`](../validation/h24_dominant_colour_repertoire.py).
Commit examiné : `4e89ebafcbd6f831512dd25bf1198831a862b617`. Noyau
`dominant_contrasts.py` blob `92a243c9448466afffa7274b48d9f0ecd1d42cf5` ;
limites du détecteur dans `detectors.py` blob
`a6ec5477d6ba9b1fb47a8a5114c4d05b46f10274`. Aucune acquisition de corpus,
aucune nouvelle composition, aucune requalification stylistique ; HR-112
n'est pas requalifié en blues et n'est pas relu ici.

Commandes exécutées depuis la racine du dépôt, en lecture seule :

```text
PYTHONPATH=analysis python3 analysis/validation/h24_dominant_colour_repertoire.py
PYTHONPATH=analysis python3 -m anamu_analysis analyse <MIDI> --midi-profile gm1 --out /tmp/opencode/h24-rep/cli/<entrée>
```

La seconde commande a été lancée une fois par entrée ; les `report.json`
produits ont été relus et comparés occurrence par occurrence au parcours
direct du script (mêmes ancrages, issues, statuts d'évidence, compteurs de
portée et `function_status=not_established` /
`tonal_function_established=false`). Aucune suite de tests unitaires, aucune
modification de la CI documentaire.

## Empreintes vérifiées et résultat par entrée

Le script vérifie le blob Git SHA-1 de chaque fichier lu avant l'exécution ;
un écart fait échouer le parcours avant tout comptage. Les SHA-256 ci-dessous
sont ceux des fichiers effectivement lus.

| Entrée (docs/courses/berklee/) | Blob Git vérifié | SHA-256 du fichier lu | Attaques | Ancrages | Occurrences | Issues immédiates | Statuts d'évidence | Altérées admises | Différées | Séquences de planing | Abstentions |
|---|---|---|---:|---:|---:|---|---|---:|---:|---:|---:|
| AR-201/exemple.mid | `59582fba52f85aefc0cf88e44edb6681bac83cba` | `13711ef07b2d224a461163d59d0d70a965dadb12132a316b96e205be0932ef18` | 20 | 4 | 0 | aucune | aucun | 0 | 0 | 0 | 0 occurrence ; abstention au niveau du fichier |
| AR-201/grille-voicing-jazz.mid | `5a549ee5fd57178a96ec76b8b88ae3b376b0535b` | `ee72fc8dfefbfc8ce9ed649cce01587f8bed459c813c3dd6c6c81e44f4770e23` | 136 | 32 | 2 | 2 hors contrat | 2 hors contrat non classé | 0 | 0 | 0 | 2 |
| HR-211/substitution-deux-notes-guides.mid | `3f6bb3b1a5d7cc87f23f6c59ad34814762ce376e` | `5ddb668e29a914e8f88b7a9dacd207030841b699752b07fb37b77c4c013cf1e6` | 64 | 16 | 4 | 3 arrivées, 1 substitut tritonique | 3 soutenues, 1 continuation observée sans soutien de cible de segment | 0 | 0 | 0 | 0 |
| HR-211/une-note-change-iv-majeur-mineur.mid | `7405cb89eddbeda05c0d6949ac268de12a81110c` | `25b908edc4b120355b914465b3866c12bd578532d7e5dc1463d119e26bb16905` | 64 | 16 | 4 | 4 arrivées | 4 soutenues | 0 | 0 | 0 | 0 |
| HR-214/exemple.mid | `ba02e2c01adf996765433944420a868f5a756d28` | `54a0c786d31bfc8980ab78af43bef803a146a9ab92cb77be79bf7a01426b35f3` | 64 | 8 | 0 | aucune | aucun | 0 | 0 | 0 | 0 occurrence ; abstention au niveau du fichier |
| HR-215/exemple.mid | `e7228ce4e0f16bda129b444e26fa2105b7d28846` | `a5e039e79ba0a26c3c2fb7ce55101191c480e56e0a87277ec894d5fcaadf6fca` | 46 | 6 | 0 | aucune | aucun | 0 | 0 | 0 | 0 occurrence ; abstention au niveau du fichier |

Totaux du parcours : 394 attaques, 82 ancrages, 10 occurrences — 7
`target_arrival`, 1 `tritone_substitute_arrival_candidate`, 2
`out_of_contract` ; 7 `supported_by_direct_reference_arrival_in_segment`,
1 `observed_continuation_without_segment_target_support`,
2 `abstention_out_of_contract_not_classified` (2 abstentions) ; 0 altérée
admise, 0 différée, 0 relation `repeated_dominant_contrast`, 0 séquence
`uniform_translation_dominant_sequence`. Ces totaux ne sont que la somme des
six entrées ci-dessus ; ils ne sont pas additionnés aux témoins déjà
consignés (HR-112, HR-114, HR-212, HR-213, HR-216) et ne doivent pas être
recomptés comme témoins indépendants supplémentaires de ces entrées-là.

## Détail par entrée

### AR-201/exemple.mid — aucune dominante admissible produite

Statut de portée `observed`, 4 ancrages (ticks 0, 1920, 3840, 5760), 0
occurrence. Les quatre ancrages portent un candidat de co-attaque `minor7`
et 5 classes de hauteur chacun ; aucune lecture exacte, altérée admise ni
hors contrat explicite n'est produite par le noyau sur ces ancrages. Le
script consigne donc une abstention au niveau du fichier
(`abstention_aucune_dominante_admissible`). Ce constat borne l'observation
de ce parcours : il n'affirme ni l'absence de dominante dans l'entrée ni
l'absence de structure musicale.

### AR-201/grille-voicing-jazz.mid — occurrences uniquement hors contrat

Statut de portée `observed`, 32 ancrages, 2 occurrences, toutes hors contrat
en abstention : à 1920 et à 9600, touches `[43, 53, 59, 59, 64]`, fondamentale
7, cible 0, `extension_intervals=[9]`,
raison `extension_without_admitted_alteration`,
`evidence_status=abstention_out_of_contract_not_classified`,
`is_abstention=true`, `excluded_from_contrast_outcome_counts=true`,
`prolongation_status=not_attempted_out_of_contract`. Aucun `dominant_edge`
n'est rapporté et aucune arrivée immédiate, différée ou séquence de planing
n'est produite pour ces deux occurrences. Les 18 autres ancrages n'ont pas
de candidat de co-attaque ; l'absence d'occurrence sur eux borne
l'observation, sans affirmer une absence de structure.

### HR-211/substitution-deux-notes-guides.mid — arrivées immédiates et un substitut tritonique exact

Quatre occurrences exactes (`admitted_exact`), aucune altérée :

- à 5760, 11520 et 23040 : touches `[43, 50, 59, 65]`, fondamentale 7,
  cible 0, ancrages suivants à 7680 (`[48, 55, 64, 72]`),
  13440 (`[48, 52, 60, 64]`) et 24960 (`[48, 55, 64, 72]`),
  `outcome=target_arrival`, `target_modes=[major]`,
  arête `dominant_edge_to_following.relation=ordinary_fifth`
  (`root_motion_delta_semitones=5`),
  `evidence_status=supported_by_direct_reference_arrival_in_segment`
  (`basis=direct_target_arrival_observed_for_this_occurrence`),
  `prolongation_status=immediate_arrival_no_deferred_prolongation`. Ces
  trois occurrences sont des arrivées immédiates, distinctes d'une
  prolongation différée (aucune `deferred_arrival` n'est rapportée).
- à 28800 : touches `[49, 56, 59, 65]`, fondamentale 1, cible 0 pour le
  substitut (lire `target_pc=6` comme cible ordinaire du contrat),
  ancrage suivant à 30720 (`[48, 52, 60, 64]`),
  `outcome=tritone_substitute_arrival_candidate`,
  `substitute_target_modes=[major]`, arête
  `dominant_edge_to_following.relation=tritone_substitute_root`
  (`root_motion_delta_semitones=11` depuis la fondamentale 1),
  `evidence_status=observed_continuation_without_segment_target_support`
  (`basis=substitute_arrival_without_segment_reference_support_for_ordinary_target`).
  La continuation est observée ; elle n'est pas présentée comme une arrivée
  ordinaire soutenue par une référence directe de segment pour sa cible
  ordinaire, et aucun verdict de fonction n'est porté
  (`function_status=not_established`, `tonal_function_established=false`).

Aucune occurrence altérée admise, différée (`deferred_arrival_count=0`) ni
séquence de planing n'est rapportée sur cette entrée ; aucune relation de
contraste répétée n'est produite.

### HR-211/une-note-change-iv-majeur-mineur.mid — quatre arrivées immédiates exactes

Quatre occurrences exactes à 5760, 11520, 23040 et 28800, touches
`[43, 55, 65, 71]`, fondamentale 7, cible 0, ancrages suivants à 7680,
13440, 24960 et 30720 (à chaque fois `[48, 55, 64, 72]`),
`outcome=target_arrival`, `target_modes=[major]`, arête
`ordinary_fifth` (`root_motion_delta_semitones=5`),
`evidence_status=supported_by_direct_reference_arrival_in_segment`.
Aucune altérée admise, aucune différée, aucune séquence de planing et
aucune relation de contraste ne sont rapportées. Le nom du fichier ne
qualifie à lui seul ni une fonction ni un style dans ce rapport.

### HR-214/exemple.mid — aucune dominante admissible produite

Statut de portée `observed`, 8 ancrages, 0 occurrence. Un seul ancrage
porte un candidat `minor7` (à 5760) ; les sept autres n'ont pas de candidat
de co-attaque. Aucune lecture admissible ni hors contrat explicite n'est
produite ; abstention au niveau du fichier
(`abstention_aucune_dominante_admissible`), bornant l'observation du
parcours sans affirmer une absence de dominante ni de structure musicale.

### HR-215/exemple.mid — aucune dominante admissible produite

Statut de portée `observed`, 6 ancrages, 0 occurrence. Les ancrages portent
un candidat `minor7` (2), `dim7` (2) et `major7` (2) ; aucune lecture
exacte, altérée admise ni hors contrat explicite n'est produite par le
contrat de couleur sur ces ancrages. Abstention au niveau du fichier
(`abstention_aucune_dominante_admissible`), avec la même limite que
ci-dessus : le parcours n'observe pas de dominante admissible sur ces
ancrages retenus, ce qui ne prouve pas qu'il n'y en ait pas musicalement
ailleurs ou sous un autre découpage.

## Issues effectivement présentes, et issues non observées dans ce parcours

Sur les six entrées, le noyau rapporte effectivement des arrivées
immédiates exactes (7) et une issue de substitut tritonique exact (1),
toutes distinguées des arrivées différées et des séquences de planing :
`deferred_arrival_count=0` et `uniform_translation_sequence_count=0` sur
chaque entrée, `prolongation_status=immediate_arrival_no_deferred_prolongation`
sur les huit occurrences admises exactes. Aucune occurrence altérée admise
(`altered_source_count=0` partout), aucune `target_dominant_continuation`,
aucune `deceptive_shape_candidate`, aucune `parallel_dominant_shape`,
aucune `other_observed_destination`, aucune `no_next_anchor_within_horizon`
ni `confounded_next_anchor` n'est rapportée sur ces six entrées. Les deux
occurrences hors contrat d'AR-201/grille-voicing-jazz produisent une
abstention motivée exclue des comptages d'issues de contraste, et non une
arrivée. Ces non-observations sont des limites du parcours sur ces
ancrages et ce contrat ; elles ne sont pas présentées comme des absences
de structure musicale, et aucune n'est recomptée depuis les entrées déjà
couvertes par `dominant-contrast-execution.md`.

## Limites du parcours

Ancrages de co-attaque du moteur (`harmonic_anchors`, minimum 2 notes),
gap d'attaque au plus quatre noires entre ancrages consécutifs pour une
continuation, soutiens de référence antérieurs/postérieurs bornés à
32 noires dans le même segment délimité par les gaps. Admission exacte :
septième de dominante en position fondamentale ou coquille sans quinte,
classes actives et basse concordantes avec la fondamentale. Admission
altérée : extensions seulement parmi les altérations admises {1, 3, 6, 8}
et les degrés naturels concurrents {2, 9} comme extensions déclarées de
`dominant7` (aucune occurrence altérée admise n'est observée sur les six
entrées ici). Une co-attaque dominante-like hors contrat (extension hors
de cet ensemble ou sans altération admise, classes actives discordantes
ou basse non fondamentale) est rapportée `out_of_contract` avec ses
raisons et une abstention structurée, jamais classée silencieusement.
Les collections incomplètes et les ancrages sans candidat ne produisent
pas d'occurrence. Aucun rapport ici n'affirme de blues, de style, de
fonction, de cadence, de centre, de modulation ni de couleur perçue
depuis les seules qualités d'accords ; chaque occurrence relue porte
`function_status=not_established` et `tonal_function_established=false`.
Aucune graphie n'est élue et aucune résolution de tension n'est affirmée.
Les comptes sont des comptes d'observations de ce parcours, non des
mesures de précision ni une généralisation à l'harmonie non fonctionnelle.
Exécution complète sur les six entrées : aucun `blocked_anchor_budget`,
aucun statut de portée différent de `observed`.
