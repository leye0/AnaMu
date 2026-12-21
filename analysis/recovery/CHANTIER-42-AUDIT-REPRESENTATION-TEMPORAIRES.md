# Chantier 42 — Audit représentation et temporaires : inventaire mesuré

Inventaire clos, par lecture de code et mesures sur petites pièces uniquement (2026-12-20).
Aucune analyse complète d'opéra (ni d'aucune pièce via `engine.analyse`) n'a été exécutée
dans cette tâche. Seule mesure d'exécution : `read_midi` sur la plus petite pièce du dépôt
(`docs/courses/berklee/CM-103/exemple.mid`, 147 octets, 8 notes) et sérialisations
synthétiques bornées des formes réellement émises, pour estimer les facteurs de duplication.

Périmètre : producteurs JSON du chantier 40/42 (`cli.write_json`, `traits.dumps/write_report`,
`engine.analyse` v1 et ses relations, contextes répétés des détecteurs, défauts `.cache`,
`TemporaryDirectory()` de `analysis/validation/`). Hors périmètre, non migrés : exemples
pédagogiques `indent=2` sous `analysis/anamu/` et sorties stdout de validation (voir §6).

## 1. Producteurs JSON du périmètre 40/42

### 1.1 `cli.write_json` — `analysis/anamu_analysis/cli.py:21-22`

```python
def write_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
```

Un seul point d'émission `indent=2` pour les 23 appels du CLI (aucun autre importateur dans
`analysis/`). Appelants (ligne → commande → fichier) :

| Ligne | Commande | Fichier | Schéma produit |
|---|---|---|---|
| 195 | `inventory` | `coverage.json` | `{schema_version:1, source_fingerprint, coverage, institutions, choice_families, multiple_documents_per_course, contract}` + `knowledge.json.gz` (compact, `separators=(",",":")`, l.202 — déjà borné) |
| 234 | `percussion-study` | `report.json` | `{features, block_measures, observations, setup_sha256, constraints}` — `features.notes` entier ré-embarqué |
| 246 | `spectral-voicing` | `report.json` | sortie `analyze_spectral_voicing` |
| 256 | `spectral-study` | `report.json` | sortie `analyze_spectral_data` |
| 269 | `audio-study` | `report.json` | sortie `analyze_audio` |
| 278 | `transposition-projection` | `report.json` | sortie `audit_projection` |
| 285 | `transposition-study` | `report.json` | sortie `analyze_transposition_prefix` |
| 291 | `navigation-projection` | `report.json` | sortie `audit_repeat_projection` |
| 298 | `score-navigation` | `report.json` | navigation lue |
| 305 | `written-ornament-study` | `report.json` | sortie `audit_written_ornaments` |
| 321, 332, 355 | `score-notation` (3 routes) | `report.json` | microtonal / grilles indépendantes / notation partagée (+ `attribute_projection`) |
| 378 | `midi-correspondence` | `report.json` | découverte d'horloge ou correspondance ancrée |
| 388 | `score-collections` | `report.json` | collections DCML |
| 397 | `score-motifs` | `report.json` | familles de motifs |
| 416 | `posttonal-study` | `report.json` | analyse post-tonale |
| 423 | `counterpoint-compare` | `report.json` | comparaison d'intention |
| 429 | `score-counterpoint` | `report.json` | contrepoint écrit |
| 437 | `score-entries` | `report.json` | entrées écrites (contexte d'imitation/groupées, §2) |
| 507 | `jazz-grid-study` | `report.json` | `{schema_version:1, command, source, entries[{candidates}], …}` |
| 532 | `analyse-piece` | `traits.json` | `traits.to_json_value(...)` — doctoral `/1` (§1.2) |
| 564 | `analyse` (défaut) | `report.json` | **v1** `engine.analyse` (§1.3) + `report.md` |

Les `print(json.dumps(..., indent=2))` des branches CLI (l.204, 216-218, 235-237, …) ne sont
que des résumés stdout, pas des fichiers : hors table de notes, migrer la seule écriture fichier.

### 1.2 `traits.dumps` / `write_report` — `traits.py:1057-1069`

```python
def dumps(report): return json.dumps(to_json_value(report), ensure_ascii=False, indent=2, sort_keys=True) + "\n"
def write_report(path, report): ... target.write_text(dumps(report), ...)   # l.1065-1069
def read_report(path): return loads(Path(path).read_text(...))              # l.1072-1073
```

Schéma `SCHEMA_VERSION = "anamu.doctoral-analysis/1"` (`traits.py:96`). `to_json_value`
(l.957-979) : `{schema_version, report_kind, trait_derivation, input_fingerprint(s),
provenance, observation_index, observations_state, traits[], summary, source_schema_version,
engine_version, knowledge_source_fingerprint, input_modalities, complete_piece_analysis, limits}`
avec paires valeur/`*_state` (`_state_json`, l.912-914). Chaque trait (`_trait_json`, l.935-954) :
`trait_id, kind/mode, detector, detector_version, claim_level, source_observation_id(+index),
scope, evidence_observation_ids, concept_ids, alternatives, limits, observed, input_fingerprint(s),
unmapped_source_fields`. Le volume doctoral vient donc de `traits[].observed` (reconducte du
v1, §1.3) et de `provenance.assemblage` (groupes de preuves recalculés, `traits.py:644-818` :
`identical_observed_groups`, `shared_note_components`, `shared_slice_groups` avec `note_ids`
triés ré-embarqués l.682-688, `scales_attested`, `assembled_traits`). `from_json_value`
(l.1027-1054) rejette tout schéma ≠ `/1` avec message explicite renvoyant au v1 (`schema_version 1`).

### 1.3 `engine.analyse` v1 — `engine.py:122-152`, émis par `cli.py:564`

Clés : `schema_version:1, engine_version, implementation_sha256{*.py}, knowledge_source_fingerprint,
coverage, input_modalities, features, score_notation, audio_signal, spectral_voicing,
performance_setup_sha256, observations[], detector_execution, concept_plan, course_audit,
course_identity_groups, choice_families, harmonic_intent, harmonic_overviews, summary, limits`.
Coûts dominants, par construction :

- `features` = sortie complète de `read_midi` (`midi_io.py:13-…`) : `notes[]` avec
  `{id:"track:{ti}:event:{ei}" (l.35,43), track, channel, midi_key, onset_tick, release_tick,
  key_duration_ticks, velocity, program_seen…, bank_seen…, release_event_id}`, plus
  `tracks/controls/programs/tempos/signatures/text_events/pitch_bends/warnings`. Pour une
  pièce de N attaques, `features.notes` ≈ N × ~250 o compacts (≈ 400 o en `indent=2`).
- `observations[]` = sorties `finding()` (`detectors.py:128-132`) :
  `{detector, detector_version:1, kind, claim_level, concept_ids, span_ticks, observed,
  candidate_interpretations, not_established}`. `observed`/`candidate_interpretations` portent
  les contextes répétés du §2 ; `summary` (l.131-144) **ré-embarque en plus** plusieurs
  `observed` entiers (`composite_harmony_profiles`, `literal_third_relations`,
  `harmonic_phrase_hierarchies`, `harmonic_rhythm_profiles`, `written_harmonic_evidence`,
  `declared_harmony_symbols`) : duplication v1 interne, avant même `indent=2`.
- `concept_plan`/`course_audit` : bornés par le référentiel (concepts/cours), indépendants de N.

## 2. Points de ré-embarquement de contextes (par relation)

Formes réellement émises (champ → producteur) :

| Forme | Producteur | Contenu répété |
|---|---|---|
| `reference_context` / `response_context` | `opening_model_extents.py:context()` l.29-40, émis l.73 (`reference_context=context(ids)`) et l.84 (`response_context=context(response)`) | `{span_ticks:[first.onset,last.release], internal_key_gaps:[{left_note_id,right_note_id,span_ticks,ticks}…], crossed_written_bar_ticks, start_metric, last_attack_metric, end_metric}` — calculé **par modèle et par alternative de réponse**, sur les mêmes `ids` |
| `reference_note_ids` / `response_note_ids` + `source_span_ticks`/`response_span_ticks` + offsets | `imitative_answers._compare` l.76-84 | listes d'ids par comparaison ; `simultaneous_response_members[].other_note_ids` |
| `_context()` → `support_by_tick` | `imitative_answers.py:111-123,128` | par tick source/réponse : `{span_ticks, keys, note_ids}` du frame actif — déjà dédupliqué par tick (clé `str(tick)`) mais non référencé ailleurs |
| `source_note_ids`/`response_note_ids` (renommage) | `imitative_voice_context.py:107-113` | recopie les ids de `_compare` dans un second contexte (`imitation_voice_context`) |
| `note_ids` + `span_ticks` (+ `realization_note_ids`, `source_event_ids`, `chord_positions`) | `notated_entry_relations._describe` l.40-49 ; `grouped_entry_relations.py:99-105,110-111,114-116` | par entrée/comparaison groupée ; `templates[].note_ids` et `reference_note_ids` du gabarit répétés à chaque scan |
| `matched_attack_contexts[].reference/response` = `{tick, note_ids, keys, lowest_key, intervals_from_motif}` | `motif_alignment.attach_context` l.133-163, appelé `detectors.py:1163` | fond sonore par paire d'attaques appariées, `keys`+`note_ids` du même frame réémis à chaque paire |
| `{line, note_ids, onsets_ticks, keys}` (evidence) + `transform` | `relational_memory._evidence` l.52-55 ; témoins l.128-129, requêtes l.113-149 ; `continuation_context` consomme `query.onsets_ticks/keys` (l.69,96-97) et ré-émet des frames `{keys, lines, bass_key, background_note_ids…}` (l.25-29) | contexte source, continuation historique et cible : mêmes notes en `note_ids`+`onsets_ticks`+`keys` dans chaque témoin de chaque requête |
| `active_note_ids`, `midi_keys`, `pitch_classes` | `detectors.sonority_candidates` l.186-191 | par segment actif |
| `note_ids`/`source_onsets_ticks`/`shared_reference_note_ids`/`core_note_ids` | `fragment_lineage.py:103-171`, `motif_formal_extent.py:38-178` | paires et fragments recouvrants |

Récurrence : un même ensemble de notes apparaît dans `features.notes` (1×), dans chaque
relation qui le cite (`reference_*` + `response_*`), dans les contextes dérivés
(`reference_context`/`response_context`, `matched_attack_contexts`, frames de continuation),
dans `support_by_tick`, puis — pour le doctoral — dans `traits[].observed` et les groupes
d'assemblage. Bornes déjà dans le code : `opening_model_extents` `max_models=1000`,
`max_comparisons=30000`, `max_evidence=1500000` (l.8-9) — le volume est donc borné en
comptage, pas en octets sérialisés.

## 3. Mesures bornées (petites pièces uniquement)

Exécuté : `read_midi(CM-103, unknown)` → 8 notes, `end_tick=3696`, `ticks_per_quarter=480`
(frame `midi_io.py`). Aucun `engine.analyse`, aucune pièce d'opéra. Sérialisations
synthétiques des formes du §2 (16 notes) :

| Forme | Compact | `indent=2` | Ratio |
|---|---|---|---|
| `opening_model_extents.context()` 16 notes, 15 gaps | 1 242 o | 2 288 o | ×1,84 |
| même contexte, 0 gap (legato) | 141 o | 179 o | ×1,27 |
| liste de 16 ids | 39 o | 88 o | ×2,3 |
| evidence relational_memory (`note_ids+onsets+keys`) | 213 o | 479 o | ×2,2 |
| tableau de 100 entiers | 291 o | 592 o | ×2,0 |

Estimation du gain d'une table référencée par id (analytique, bornes du code) :
soit C le coût compact d'un contexte de L notes (≈ 80 o/note gaps inclus en `indent=2`,
≈ 40 o/note compact) et R le nombre de relations citant ce contexte. Aujourd'hui :
`R × C` (+ `indent=2` ×~1,8 sur les tableaux). Avec table : `C + R × ~14 o` (référence
`"ctx:<hash>"`). Pour `opening_model_extents`, `max_comparisons=30000` : à L=16, le poste
`response_context` seul vaut jusqu'à 30 000 × 1 242 o ≈ 37 Mo compact (68 Mo en
`indent=2`) dans le pire cas borné ; en table, ≤ nombre de contextes distincts × C
+ 30 000 × 14 o ≈ 0,4 Mo de références. Le gain dominant est la déduplication ;
`indent=2`→compact seul divise par ~1,3–2,3 selon la forme. Ces chiffres sont des
estimations statiques à partir des types émis, pas des mesures d'opéra.

## 4. Conception de la table de notes/contextes (à partir des types émis)

Nouveau schéma compact additif, proposé pour la tâche de migration (pas implémenté ici) :

- **Table `notes`** : une entrée par note MIDI lue, clé = `id` natif du producteur —
  MIDI : `"track:{ti}:event:{ei}"` (`midi_io.py:35`) ; MusicXML : `"{part}:measure:{i}:note:{n}"`
  (`musicxml_io.py:304`) ; kern : `"spine:{i}:row:{r}"` (`kern_io.py:311`). Valeur = les champs
  déjà émis dans `features.notes`/équivalents écrits (onset/release/key/durée/velocity…),
  écrits **une seule fois**. Les relations ne citent que des listes d'ids (déjà leur forme
  dominante : `reference_note_ids`, `note_ids`…), donc la table `notes` ne change aucune
  sémantique de relation.
- **Table `contexts`** : une entrée par contexte dérivé du §2, clé = empreinte de contenu
  canonique : sérialisation JSON triée (clés triées, listes dans l'ordre émis — l'ordre des
  notes est significatif et déjà ordonné par onset) des champs du contexte, hachée
  (SHA-256 tronquée ou identifiant séquentiel attribué dans l'ordre de première rencontre,
  déterministe). Déduplication **exacte** : deux contextes de contenu canonique égal
  partagent la même clé ; les contextes qui diffèrent par un seul champ (`start_metric`,
  `crossed_written_bar_ticks`, `keys`…) restent distincts. Formes couvertes :
  `opening_model_extents.context`, frames `motif_alignment`/`continuation_context`
  (`{tick,note_ids,keys,…}` — `note_ids` internes restent des références à la table `notes`),
  evidence relational_memory (décomposée : `note_ids`→table notes, `onsets_ticks`/`keys`
  dérivables de la table, donc non réémis ; `transform` conservé dans la relation),
  `support_by_tick` (déjà par tick : devient table par tick).
- **Références dans les relations** : `reference_context_ref`/`response_context_ref`
  (ou conservation du nom de champ avec valeur `{"$ctx":"<clé>"}` pendant la transition),
  `span_ticks` et listes d'ids inchangés. `summary` v1 et `traits[].observed` héritent des
  mêmes références (ils sont des projections, §1.2-1.3).
- **Sérialisation** : compacte par défaut (`separators=(",",":")`, sans `indent`) ;
  `indent=2` seulement sur option explicite et bornée (petits rapports/extraits).
  `knowledge.json.gz` (déjà compact, l.202) est le précédent interne.

## 5. Lecteurs existants et stratégie de compatibilité

Producteurs-lecteurs internes au périmètre :

| Lecteur | Lit | Stratégie |
|---|---|---|
| `traits.report_from_v1` (`traits.py:821`) | v1 en mémoire (`engine.analyse` dict), rejette `/1` (l.824-825) | entrée = dict déjà expansé ; le codec compact doit expanser **avant** ce point (adaptateur lecture) |
| `traits.loads`/`read_report`/`from_json_value` (`traits.py:1027-1073`) | JSON doctoral `/1` | accepte `/1` tel quel ; nouveau schéma → expansion des `$ctx`/tables à la lecture, puis construction inchangée |
| `traits.render_markdown`/`doctoral_markdown` (l.1393,1597), via `cli.traits_markdown` (l.29-37) | objet `DoctoralAnalysisReport` en mémoire | inchangé si l'expansion précède la construction |
| `cli.py` branches `analyse`/`analyse-piece` | dict v1 / `to_json_value` | inchangés en mémoire ; seul l'écrivain fichier change |
| `validation/run.py:99-106` | `report.json` de la CI musicale (`json.loads(...)` + sélecteurs de champs) | DOIT passer par l'adaptateur d'expansion ou lire l'ancien format v1 pendant la transition |
| 12 scripts `validation/` lisant `(out/'report.json')` : `c24_c27_native, c25_native, c26_c28_native, h25_symbol_midi_confrontation, h26_kern_metric_reduction, h26_metric_reduction_intent, h30_dominant_phrase_intents, h30_score_ticks_intents, h31_double_mediant_witness, h31_third_centers_witness, h31_written_third_summary, h33_cycle_interventions_execution` (+ `run.py`) | `report.json` v1 produit par le CLI dans un `TemporaryDirectory` | même adaptateur : expansion transparente à la lecture, aucune réécriture des assertions des scripts |
| `validation/c18_native.py:21` | `json.loads(files[0].read_text())` (premier fichier du temporaire) | idem selon le schéma du fichier produit |

Compatibilité : les formats `schema_version 1` (v1) et `anamu.doctoral-analysis/1` restent
lisibles **tels quels** (aucune migration des fichiers existants). Le nouveau format compact
porte son propre `schema_version` ; l'adaptateur de lecture dispatche sur
`schema_version` : `1` → chemin actuel, `/1` → chemin actuel, `compact/N` → expansion des
tables/références vers la structure v1 ou `/1` d'origine, puis code lecteur inchangé.
Aucun détecteur ni théorie musicale n'est modifié : seule la projection sérialisée change.

## 6. Hors périmètre 40/42 (non migrés)

- Exemples pédagogiques `indent=2` stdout : `analysis/anamu/**` (harmony, sixfour, sonority,
  tonal, minor, rootmotion, diminished, tonicization…), `knowledge_routes.py:162`,
  `proof_inputs.py:145`, `proof_planner.py:309`, `application/http_transport.py`,
  `application/store.py` (déjà compacts `sort_keys`), tests (`json.dumps` de contrôle).
- Sorties stdout de validation (`indent=2` sur payloads de démonstration, fichiers
  `execution.json`/`attestation.json` de quelques scripts h27/h28/h29) : backlog, pas de
  réécriture massive dans la migration.
- `validation/run.py:40-41` a son propre `write_json` `indent=2` pour `execution.json`
  (métadonnées de run, petit) — distinct du `cli.write_json` ; à inventorier dans la tâche
  espace de run, pas dans la table de notes.

## 7. Temporaires et défauts de sortie

**Défauts CLI `.cache`** : 21 `--out` par défaut sous `MODULE_ROOT/.cache/<commande>`
(`cli.py` l.45,56,66,74,77,80,91,96,102,108,113,120,129,147,158,167,170,177,180,185,189),
où `MODULE_ROOT = parents[1]` de `knowledge.py:15-16` = `analysis/`. `output_directory`
(l.13-18) refuse l'écriture dans le dépôt hors `analysis/` et crée le dossier sans purge ni
quota. `analysis/.gitignore:2` ignore `.cache/`.

**Validation** : 98 fichiers `analysis/validation/*.py` ; **50 sites** `with TemporaryDirectory(...)`
dans 47 fichiers. Sans `dir=` imposé et sans purge explicite au-delà du context manager :
tous sauf 3 sites. Les 3 conformes : `h31_double_mediant_witness.py:94` (`dir=tmp_base`),
`h31_third_centers_witness.py:152` et `h31_written_third_summary.py:146`
(`dir=str(tmp_parent) if tmp_parent else None`). Reste donc **47 sites sans `dir=`** dans 44 fichiers,
qui héritent de `$TMPDIR`/défaut système au lieu du chemin imposé du projet
(`/mnt/new-home/leon-linux/home/leon/projects/devagent/data/tmp`). À migrer prioritairement
(ceux qui relancent le CLI et lisent `report.json`) : les 12 scripts du §5 + `c01/c11/c12/c13/
c20/c21/c23/c25/c26_native, m07_m09_native, m09_reduction_native, m11_free_cycles,
m12_opening_models, m14_thematic_concordance, m15_fragment_axes, m17_companion_roles,
m18_motif_harmony, h23_nonadjacent_ostinato, h26_*` (liste complète par grep
`TemporaryDirectory` dans `analysis/validation/`). Aucun `mkdtemp`/`NamedTemporaryFile` nu
relevé dans le périmètre.

Autres points `.cache` hors CLI : `validation/run.py:60` (`RUNNER_TEMP` sinon
`analysis/.cache/anamu-musical`), `h33_cycle_interventions_execution.py:72`
(`$H33_OUT` sinon `analysis/.cache/h33`, documenté l.59).

## 8. Vérifications exécutées

- Relecture croisée : grep `json.dumps/indent/write_json/TemporaryDirectory/.cache`
  sur `analysis/` (100+ occurrences triées à la main : périmètre vs pédagogique) ;
  comptages par fichier des clés répétées (`note_ids/keys/onsets_ticks/transform/span_ticks`)
  sur `anamu_analysis/*.py` ; lecture intégrale de `cli.py`, `opening_model_extents.py`,
  `engine.analyse` (l.1-165), `traits.py` (l.82-1073, 644-818), et des producteurs du §2.
- Mesure bornée : `read_midi` sur `CM-103/exemple.mid` (8 notes) + sérialisations
  synthétiques des formes émises (§3). **Aucun** `engine.analyse`, aucune pièce complète,
  aucun opéra exécuté.
- Aucune suite de tests créée ni exécutée (consignes du dépôt).

Résidu connu : les coûts du §3 sont des estimations statiques bornées par les maxima du
code (`max_models/max_comparisons/max_evidence`), pas des tailles mesurées sur œuvre ;
la tâche de migration devra les vérifier sur une petite pièce réelle avant/après.
