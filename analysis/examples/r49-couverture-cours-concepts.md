# r49 — Couverture complète cours → concepts (424 documents / 419 identités)

Carte additive : `analysis/knowledge/course-concepts-coverage.json`.
Garde-fou : `analysis/validation/r49_couverture_guard.py`
(`timeout 300 python3 analysis/validation/r49_couverture_guard.py`,
et `--countercase` pour les quatre contre-cas injectés en mémoire).

## Sources (lecture seule)

- `analysis/knowledge/course-coverage.csv` — 424 lignes document
  (`id`, `course_id`, `institution`, `code`, `title`, `path`,
  `registered_course`, `fragment_count`, `semantic_integration`,
  `concept_ids`) ; 419 identités `course_id` distinctes.
- `analysis/knowledge/coverage.json` — registre amont : 424 documents
  découverts/indexés, 419 identités, 4416 fragments sources au total
  (cours + documents partagés), 8 familles de choix, contrat
  « indexed fragments are not automatically reconciled knowledge ».
- `analysis/knowledge/concepts.json` — lu seul en entrée, jamais modifié.
  220 concepts curatés ; 519 attestations dont la source est un document
  de cours (`path` sous `docs/courses/`, avec `heading` exact sauf une
  référence au gabarit hors périmètre cours).
- Fiches `docs/courses/<institution>/<code>.md` — headings relus pour
  vérifier chaque fragment cité et borner l'extraction moderne.

Aucun run d'analyse d'œuvre, aucun nouveau relevé de syllabus.

## Résultat de la carte

| | |
|---|---|
| Documents cartographiés | **424/424** |
| Identités couvertes | **419/419** |
| Sans couverture | **0** |
| `concept_atteste` | 78 documents |
| `lacune_nommee` | 346 documents |
| Fragments cités distincts (`path`+`heading`) | 279 |
| Attestations `concepts.json` | 519 |
| Attestations extraction bornée r49 | 32 |
| Concepts nouveaux r49 | 16 |
| Familles de choix | 8 (nommées comme familles) |

Par institution (documents attestés / total) : berklee 36/135,
berklee-online 14/21, mcgill 15/63, mit 3/3, udem 10/185,
udem-supplementary 0/17. Les 5 identités McGill à deux documents
(`MUCO 261/360/460`, `MUTH 202/204`, tiret/espace) portent deux lignes
document distinctes chacune, rattachées à la même identité.

Chaque ligne document porte exactement un statut :

- `concept_atteste` — au moins une attestation `{concept_id, path,
  heading, source_kind}` avec heading exact présent dans la fiche ;
  `lacune: null`.
- `lacune_nommee` — aucune attestation ; `lacune: {id, motif}` non vide.
  Trois motifs, dérivés des headings de la fiche (jamais inventés) :
  `lacune_non_reconciliee` (309) — apprentissages attestés mais aucun
  concept mobilisable établi ni par `concepts.json` ni par l'extraction
  bornée ; `lacune_documentaire_sans_apprentissage_atteste` (19) —
  seules des sections de provenance/lacunes sont structurées ;
  `lacune_sans_concept_mobilisable_etabli` (18) — aucun heading
  d'apprentissage/domaine mobilisable repéré.

Aucune ligne n'affirme d'intégration sémantique : `semantic_integration`
du registre amont est conservée telle quelle à titre informatif, et le
statut r49 distingue explicitement cartographié / concept attesté /
lacune nommée. Un concept nouveau n'entre que s'il est attesté par au
moins un fragment cité (voir ci-dessous) ; les 22 concepts curatés
nouveaux éventuels hors extraction bornée ne sont pas promus.

## Familles de choix (8, jamais des cours)

`PIxx-111`, `PIxx-112`, `PIxx-211`, `PIxx-212`, `ILxx`, `ENxx`,
`LMAS-xxx`, `AMAS-xxx` — état amont
`unresolved_choice_family_not_an_individual_course`, statut carte
`famille_nommee_pas_cours_individuel`. Aucune ligne document, aucun
`course_id` individuel créé pour elles ; le garde-fou refuse toute
déclinaison en cours individuel.

## Concepts nouveaux r49 (16, extraction bornée moderne)

Chacun cite 2 fragments exacts (`path`+`heading`, vérifiés à la ligne
par le garde-fou) ; statut
`attested_in_course_fragment_not_yet_integrated_to_generator` — attestation
documentaire, pas encore intégration au générateur.

| Concept | Fragments cités |
|---|---|
| `film.scoring_narrative_entry` | FILM-200 (Berklee), OCOMP-490 (Berklee Online) |
| `film.spotting_sync_points` | FILM-200, OCWPR-300 |
| `film.mockup_articulation_rehearing` | OCOMP-507 (×2 headings) |
| `jazz.aaba_form_development` | CM-371 (×2) |
| `jazz.rhythm_section_entry_alignment` | AR-340 (×2) |
| `jazz.blues_comping_coordination` | MUEN-592 McGill (×2) |
| `jazz.vocal_four_part_rhythm` | MUEN-563 McGill (×2) |
| `jazz.extended_chords_ninth_to_thirteenth` | MTE 1315 UdeM (×2) |
| `jazz.orchestra_vertical_chord_arrangement_function` | 21M.342 MIT (×2) |
| `voice.writing_tessitura_and_breath` | CM-355 (×2) |
| `arranging.vocal_groove_relay_across_voices` | OCWPR-334 (×2) |
| `piano.latin_cycle_hand_role_split` | OPIAN-300 (×2) |
| `piano.two_hand_keyboard_writing` | CM-261 (×2) |
| `guitar.idiomatic_voicings` | CM-225 (×2) |
| `electroacoustic.fixed_vs_live_association` | CM-357 (×2) |
| `electroacoustic.sound_to_form_abstraction` | 21M.361 MIT (×2) |

Aucun cours « songwriting » n'existe dans les 424 titres : pas de concept
inventé pour combler — l'attestation moderne passe par jazz/film/voix/
piano/guitare/électroacoustique effectivement présents dans les fiches.
17 documents modernes nouvellement attestés (les 16 concepts touchent
17 fiches, FILM-200 portant deux concepts).

## Échantillonnage nommé (relecture contre la carte)

Relus contre la carte, heading par heading :

- Berklee : `FILM-200` (film, 2 concepts r49), `CM-371` (jazz AABA),
  `AR-340` (arranging jazz), `CM-355` (voix), `CM-357` (électroacoustique),
  `CM-225` (guitare), `CM-261` (piano/clavier).
- Berklee Online : `OMPRD-386` (production batterie — déjà attesté par
  `concepts.json` : quantification/microtiming/groove), `OCOMP-490`
  (film/TV), `OCWPR-334` (arrangement vocal), `OPIAN-300` (piano latin),
  `OCOMP-507` (mockups d'orchestration film, déjà cité + concept r49).
- McGill : `MUEN-563` (atelier vocal jazz), `MUEN-592` (chamber jazz),
  `MUEN-595` reste `lacune_nommee` (rôles de formation jazz attestés en
  fiche mais non établis comme concept mobilisable — pas d'invention).
- MIT : `21M-342` (orchestre jazz), `21M-361` (composition avec
  ordinateurs) ; `21M-351` déjà attesté par `concepts.json`.
- UdeM : `MTE 1315` (harmonie jazz, accords étendus), `MTE 2316` (déjà
  attesté : réharmonisation, modulation, mixture modale) ;
  `MUL 6262` (tango, supplémentaire) reste `lacune_nommee` avec motif.

## Gardes et limites

- Le garde-fou recalcule à la volée : 424 documents = lignes du CSV,
  419 identités, compteurs par institution, fragments distincts,
  correspondance exacte des attestations `existing_concepts_json` avec
  `concepts.json`, présence exacte de chaque heading cité dans sa fiche,
  absence de collision des identifiants r49 avec `concepts.json`.
- `--countercase` : document sans couverture, concept nouveau sans
  fragment, famille déclinée en cours individuel, intégration affirmée
  sans concept cité — les quatre sont détectés nominalement.
- Limite assumée : la carte prouve la couverture documentaire et les
  attestations citées ; elle ne prouve aucune intégration au générateur.
  Les 346 lacunes nommées sont le travail de réconciliation restant,
  pas des échecs masqués.
