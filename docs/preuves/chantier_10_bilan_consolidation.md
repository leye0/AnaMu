# Bilan de consolidation — chantier 10 : Septièmes diminuées, symétrie, note commune et réinterprétation

Date : 2026-12-20
Tâche : `t_c428b654-1836-4f75-bc68-d9bb86968999`
Branche et worktree courants : `chantier/10-septi-mes-diminu-es-sym-trie-not`
Périmètre de la tâche : **aucune nouvelle fonctionnalité** — préserver, vérifier et
documenter le travail déjà produit. Aucune fusion, aucun push, aucun registre global
d'avancement modifié.

## 1. Travail déjà produit (inventaire factuel)

### Zone livrée — `analysis/anamu/diminished/` (9 modules, 1 313 lignes)

Module pur (aucun I/O, stdlib seule), consommable par l'analyse et la composition
(« une seule connaissance, deux usages »). À l'origine livré sous
`src/anamu/diminished/` (voir § 1, commits), il a été renommé sans modification de
contenu (similarité 100 % vérifiée par `git diff e483fd36 HEAD`) vers
`analysis/anamu/diminished/` lors de la reprise consolidée du 20 décembre 2026
(commit `70e3c5bf`).

| Lot (registre `avancement.md` § 10) | Modules | Contenu |
| --- | --- | --- |
| L1 | `core.py` (143 l.) | `DIM7_INTERVALS = (0,3,6,9)`, `DiminishedCollection` (validation stricte du pas de tierce mineure, `roots` — les quatre fondamentales candidates, `rotate` invariant par rotation, `transposition`), `DiminishedReading` (fondamentale + collection, `notes` empilées), `is_diminished7`, `readings` (vide si non diminuée — ambiguïté exposée), `all_collections` (3 collections distinctes), `common_tones` |
| L2 | `spellings.py` (208 l.) | **graphies réelles** — lettres empilées par tierces, altération calculée (`spell_diminished7("C#")` → C#, E, G, Bb), `spelling_candidates` (4 graphies par collection), `best_spelling` (score d'altération extrême minimal, ordre stable), `respell` / `enharmonic_shift` (réinterprétation : classes conservées, lettres changées), `parse_note_name`, pertes hors gabarit déclarées `ValueError` |
| L3 | `interpretation.py` (238 l.) | `common_tone_report` (tons communs / unilatéraux), `leading_tone_targets` (chaque fondamentale vise fond.+1 ; filtre major/minor/both — 8 cibles), `passage_function` — rôles **mesurés** `neighbor` (retour, ≥2 tons tenus), `passing` (voisins distincts), `common_tone` (≥1 tenu de chaque côté), `undetermined` ; `reinterpretation_routes` (12 passages entre les 4 graphies d'une collection), `reinterpretation_targets` (composition : cible tonique voulue → lecture adéquate) |
| L4 | `resolution.py` (254 l.) | `resolve_leading_tone` (conduite mesurée vers la triade cible, égalités exposées en `alternatives` — B°7→do : ↑1, ↓1, ↓1, ↓2 avec 2̂→mi ou ut), `direct_resolution` (vii°7→I/i), **`deferred_toward_v`** (suite prioritaire H10 : vii°7/V → V, et chemins **différés** avec accord intermédiaire — V6/4, ii6, IV6 — `deferred` calculé sur les étapes), `passing_paths`, `reinterpret_path` (lecture + graphie qui résolvent vers une tonique voulue) |
| L5 | `example.py` (158 l.) + `__main__.py` (5 l.) | parcours déterministe `python -m anamu.diminished [--json]` (3 collections, 4 graphies, 8 cibles, 3 fonctions de passage contrastées, 4 chemins vers V dont 3 différés, 3 réinterprétations), `WalkthroughReport.to_dict()/summary()`, rendu texte stable |
| L6 | `bridge.py` (89 l.) | `roman_for_reading` (même critère que `harmony.label` : altération nulle d'abord — `vii°7` pour la sensible, `#i°7` pour le chromatisme), `chord_from_spelling`, `harmony_bridge(spelling, key)` avec **pertes déclarées** (secondaires `vii°7/x` non réalisables par `harmony.realize` — réservées aux dominantes ; renversement non porté) |
| L7 | `satb.py` (114 l.) | `realize_resolution(reading, key)` — **réalisation SATB** `vii°7 → I/i` par `harmony.voices.realize_pair` (violations dures exclues, mêmes évaluateurs que C03), guides conservés à côté des paires, pertes déclarées (secondaire non réalisable, cible hors degrés, aucune paire) ; niveau théorique et niveau musical confrontés dans le même objet `ResolutionSatb` |
| Exports | `__init__.py` (104 l.) | vocabulaire `core`/`spellings`/`interpretation`/`resolution`/`bridge`/`satb` ré-exporté |

### Moteur historique distinct — `analysis/anamu_analysis/diminished_paths.py`

H10 historique (60 % dans `AVANCEMENT.md`/`analysis/progress/HISTORIQUE.md`) :
quatre lectures symétriques, arrivées enrichies et confirmations différées sur
MIDI réels (`analysis/examples/diminished-paths-execution.md` : 238 attaques,
8 occurrences, 32 lectures symétriques sur HR-215 et MUTH-251). Ce lecteur
historique n'est pas le module `anamu.diminished` ci-dessus ; les deux coexistent
et ne sont pas fusionnés ici.

### Tests — présents dans l'historique Git, absents de l'arbre courant

`tests/test_diminished_{core,spellings,interpretation,resolution,example,satb}.py`
(73 fonctions `def test_` comptées au commit `e483fd36` : core 15 dont
`TestEquivalenceSonority`, spellings 12, interpretation 14, resolution 14,
example 10, satb 8) ont été livrés avec le module puis retirés de l'arbre lors de
la fusion `83be216f` avec `main` (`69f9bde6`), simultanément au renommage
`src/` → `analysis/`. Il ne reste dans l'arbre courant que
`tests/test_project_docs.py` ; les fichiers retirés subsistent uniquement en
caches `__pycache__` ignorés et dans l'historique Git. Le registre `avancement.md`
(commit `e483fd36`) indique « 73 tests unitaires verts » et « suite complète du
dépôt : 625 verts » lors de la dernière exécution antérieure. **Ces tests n'ont
pas été ré-exécutés ni restaurés dans cette tâche** : les créer/restaurer et
exécuter des suites relèvent d'une autorisation distincte (`AGENTS.md` racine et
`analysis/AGENTS.md` interdisent les suites sans autorisation distincte). L'état
« verts » reste un fait daté antérieur, pas une preuve de cette tâche.

### Commits du chantier (vérifiés ancêtres de HEAD `83be216f`)

| Commit | Objet |
| --- | --- |
| `2d4bcfd1` | L1–L6 — septièmes diminuées : symétrie, graphies, note commune, résolutions différées vers V (module + 5 fichiers de tests) |
| `fd3756ec` | docs : avancement 75 % — lots L1–L6 |
| `02212f99` | test : équivalence `sonority.symmetric_readings` ↔ `readings` sur les trois collections |
| `cd8a1de2` | L7 — réalisation SATB vii°7→I/i via `harmony.voices`, pertes déclarées (+ `test_diminished_satb.py`) |
| `e483fd36` | docs : avancement 80 % — L1–L7, 73 tests, SATB livré |
| `70e3c5bf` | reprise consolidée : renommage `src/anamu/diminished/` → `analysis/anamu/diminished/` (similarité 100 %) |

État observé avant consolidation : `git status` propre (aucune modification locale
non committée ni fichier utile non suivi ; seuls caches ignorés `__pycache__/`,
`.pytest_cache/`, `.ruff_cache/` et le reliquat `src/anamu/**/__pycache__` sans
sources). Tout le travail du chantier est donc déjà committé sur la branche
courante ; cette consolidation n'y retire rien et ne restaure pas les tests
retirés (voir limites).

## 2. Vérifications réellement effectuées (2026-12-20)

1. `git status --porcelain -b` → branche `chantier/10-septi-mes-diminu-es-sym-trie-not`,
   arbre propre avant consolidation.
2. `git log --all -- src/anamu/diminished tests/test_diminished_*` et
   `git ls-files` / `git ls-tree HEAD` → module présent sous
   `analysis/anamu/diminished/` (9 fichiers suivis), tests diminués absents de
   l'arbre (voir § 1).
3. `git merge-base --is-ancestor 2d4bcfd1 HEAD` et `e483fd36 HEAD` → oui pour les
   deux ; `git diff e483fd36 HEAD -- analysis/anamu/diminished src/anamu/diminished`
   → renommage seul, similarité 100 %, aucun changement de contenu.
4. `PYTHONPATH=analysis python3.12 -m anamu.diminished` (parcours existant L5) →
   observé : 3 collections distinctes, graphies `C#°7 = C#, E, G, Bb` /
   `E°7` / `G°7` / `A#°7`, 8 lectures et cibles, fonctions `neighbor` / `passing` /
   `common_tone`, 4 chemins vers V (1 direct, 3 différés : V6/4, ii6, IV6),
   3 réinterprétations.
5. `PYTHONPATH=analysis python3.12 -m anamu.diminished --json` → compteurs
   `collections=3, spellings=4, targets=8, passage=3, deferred_v=4, reinterprets=3`,
   cohérents avec le parcours texte.
6. Imports et appels bornés sur les opérateurs existants (aucune suite de tests) :
   `anamu.diminished.satb.realize_resolution(B°7 lecture, Key(tonic=0))` →
   `source='vii°7', target='I', pair_count=8, losses=()` avec guides mesurés ;
   `anamu.diminished.bridge.harmony_bridge(spell_diminished7('B'), Key(0))` →
   `roman='vii°7'`, perte déclarée « renversement non porté » ;
   `harmony_bridge(spell_diminished7('C#'), Key(0))` → `roman='#i°7'`.
7. Équivalence avec le moteur commun, reproduite ponctuellement (même critère que
   l'ancien `TestEquivalenceSonority`) : pour les trois collections
   `{0,3,6,9}`, `{1,4,7,10}`, `{2,5,8,11}`, les racines `symmetric_readings`
   (qualité DIM7) égalent `{r.root_pc for r in readings(obs)}` ; la demi-diminuée
   `{0,3,6,10}` donne `readings == ()` (refus limité à la septième complète)
   contre 2 lectures `sonority`, conformément à la limite documentée.
8. `ruff check analysis/anamu/diminished/` → `All checks passed!`
9. Suites de tests unitaires : **non exécutées** (consigne `AGENTS.md`) ; les
   fichiers de tests du chantier sont de toute façon absents de l'arbre courant
   (voir § 1).

## 3. Limites existantes

### Déjà documentées (`avancement.md` § 10, paragraphe « Reste », au commit `e483fd36`)

- **Confrontation sur le répertoire** : exécuter le module `anamu.diminished` sur
  MIDI/partitions natives reste à faire ; le sujet H10 historique est étayé par
  le lecteur distinct `anamu_analysis.diminished_paths`
  (`analysis/examples/diminished-paths-execution.md`), présent dans ce worktree
  mais non relié au nouveau module. C'est ce qui sépare le palier 80 % d'une
  clôture complète sur preuve répertoire.
- **Pont SATB — extension restante** : `satb.realize_resolution` réalise les
  paires directes `vii°7 → I/i` ; l'extension aux fonctions de passage et aux
  résolutions différées à quatre voix (ii6, IV6 comme étapes intermédiaires)
  reste ouverte.
- **Ambiguïté Ger+6** : une septième diminuée enharmonique d'une sixte allemande ;
  la coïncidence est documentée (`harmony.chords`) mais la désambiguïsation
  contextuelle n'est pas traitée ici (H12/C03).
- **Graphie extrême** : `Fb°7` échoue hors gabarit (altération > 2 sur un membre)
  et est déclaré plutôt que tronqué — `best_spelling` propose la graphie usuelle.
- Aucun blocage dur ; aucune dépendance à un autre chantier pour ce périmètre.

### Observées lors de cette consolidation

- **Tests retirés de l'arbre** : les 73 tests du chantier ne sont plus dans
  `tests/` depuis la fusion `83be216f` avec `main` ; ils ne subsistent que dans
  l'historique Git (`e483fd36`) et en caches ignorés. Leur restauration et leur
  ré-exécution ne sont pas faites ici (autorisation distincte requise) ; l'état
  « 73 verts » n'a donc pas été re-vérifié. Le module livré n'a par ailleurs subi
  aucune modification de contenu depuis `e483fd36` (renommage seul), ce qui rend
  l'ancien état vert plausible mais non prouvé par cette tâche.
- **Chemin documenté périmé** : `avancement.md` § 10 cite encore
  `src/anamu/diminished/` et `tests/test_diminished_*.py` alors que le module vit
  sous `analysis/anamu/diminished/` et que les tests ont disparu de l'arbre.
  Non corrigé ici : `avancement.md` est un registre global, hors périmètre de
  cette tâche.
- **Workflow C10 sans lien avec ce module** : `.github/workflows/c10-musical-execution.yml`
  exécute `analysis/validation/c10_native.py` (chaînes de suspensions), pas
  `anamu.diminished` ; l'exécution du parcours L5 ci-dessus est locale et bornée,
  sans workflow dédié ni preuve sur corpus MIDI natif via ce module.
- Le stash `WIP identite/provenance events (preserve, hors chantier 01 H01)` sur
  `chantier/01-impl-mentation-principale` est laissé intact : explicitement hors
  périmètre de cette tâche.

## 4. Modifications locales conservées

- Aucune modification locale non committée dans ce worktree avant la consolidation
  (arbre propre) ; les caches ignorés et le reliquat `src/anamu/**/__pycache__`
  sans sources sont laissés en place tels quels.
- Seul ajout de cette tâche : le présent bilan
  `docs/preuves/chantier_10_bilan_consolidation.md`, commité sur la branche
  courante. Aucun code modifié, aucun test restauré ou créé.
- Registres globaux non modifiés : `avancement.md`, `AVANCEMENT.md`, `goal.md`,
  `architecture.md`, `README.md`, `analysis/planning/WORK_PLAN.json`.
