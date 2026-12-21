# Chantier 42 — Cycle de vie des temporaires : espace imposé, purge par run, quota avec éviction

Livraison bornée de `r42-cycle-vie-temporaires-quota` (2026-12-20), sur l'inventaire
`CHANTIER-42-AUDIT-REPRESENTATION-TEMPORAIRES.md` (91e8f656).

## Ce qui est livré dans AnaMu

- **Helper unique** `analysis/anamu_analysis/run_workspace.py` :
  - racine résolue dans l'ordre `$ANAMU_RUN_ROOT` (choix explicite, toujours
    accepté), `$TMPDIR`, le `data/tmp` imposé du projet
    (`/mnt/new-home/leon-linux/home/leon/projects/devagent/data/tmp`), puis
    `analysis/.cache/runs` en dernier recours. Un candidat implicite égal ou
    sous `/tmp`, `/var/tmp` ou le dossier personnel est écarté.
  - chaque run écrit dans `anamu-runs/<label>-<AAAAmmjjTHHMMSS>-<pid>/`,
    **purgé à la fin par défaut** ; conservation seulement sur opt-in explicite
    (`--keep` du CLI, `$ANAMU_RUN_KEEP=1`, `keep=True`, ou fichier marqué preuve).
  - **quota** `$ANAMU_RUN_QUOTA_BYTES` (octets), défaut borné **512 Mio**
    (`DEFAULT_QUOTA_BYTES`). `enforce_quota` évicte les runs conservés les plus
    anciens (mtime du dossier) jusqu'à ce que le total évictable tienne dans le
    quota. Un run contenant un marqueur de preuve (`KEEP_PROOF` ou
    `<fichier>.keep-proof`) n'est **jamais** évicté et ses octets sont exclus du
    total évicté : des preuves explicitement marquées peuvent donc dépasser le
    quota à elles seules.
  - `run_tempdir(label)` : remplaçant direct de `TemporaryDirectory()` pour les
    scripts de validation (purge par défaut, racine imposée).
- **CLI** (`cli.py`) : les 21 défauts `--out` `MODULE_ROOT/.cache/<commande>`
  sont réorientés sous la racine imposée (`default_out`) ; un `--out` par défaut
  déclenche un workspace daté purgé en fin de run sauf `--keep` ; un `--out`
  explicite fourni par l'appelant est utilisé tel quel et jamais purgé.
  `write_json` émet du JSON compact (`separators=(",",":")`, comme le
  `knowledge.json.gz` préexistant) au lieu de `indent=2`.
- **`traits.dumps`** : sérialisation compacte triée (même schéma
  `anamu.doctoral-analysis/1`, lecture inchangée).
- **`validation/run.py`** : sortie locale sous la racine imposée dans un
  dossier **daté** `anamu-runs/anamu-musical-<date>-<pid>/` (créé par
  `dated_run_dir`, jamais un dossier fixe partagé ; `folder.mkdir(exist_ok=True)`
  par cas) au lieu de `analysis/.cache/anamu-musical` ; **purgé en fin de run
  par défaut**, conservé seulement sur opt-in explicite (`$ANAMU_RUN_KEEP=1`) ;
  `RUNNER_TEMP` (GitHub Actions) reste accepté comme choix explicite de l'hôte,
  auquel cas le dossier daté n'est pas purgé localement : le workflow le
  téléverse en artefact (`${{ runner.temp }}/anamu-runs/anamu-musical-*`)
  avant toute purge, et la rétention y est alors celle de l'artefact (14 j) ;
  `execution.json` compact ; quota appliqué en début/fin de run et total mesuré
  publié (`runs_total_bytes` / `runs_evictable_bytes` vs `runs_quota_bytes`) ;
  queues de journaux déjà bornées (12 000 caractères par cas) inchangées.
- **`h33_cycle_interventions_execution.py`** : défaut `OUT_BASE` réorienté vers
  la racine imposée (`$H33_OUT` explicite inchangé).

## Migration des scripts de validation (périmètre 40/42)

Remplacés par `_run_tempdir(<label>)` (import explicité par fichier, aucun
changement de sémantique — le dossier reste supprimé en fin de bloc) dans les
scripts qui relancent le CLI et lisent `report.json`, plus ceux qui téléchargent
des sources épinglées dans le temporaire, inventoriés au §7 de l'audit :
`c01_native`, `c11_native`, `c12_native`, `c13_native`, `c20_native`,
`c21_native`, `c23_native`, `c24_c27_native`, `c25_native`, `c26_c28_native`,
`m07_m09_native`, `m09_reduction_native`, `m11_free_cycles`,
`m12_opening_models`, `m14_thematic_concordance`, `m15_fragment_axes`,
`m17_companion_roles`, `m18_motif_harmony`, `h23_nonadjacent_ostinato`,
`h25_symbol_midi_confrontation`, `h26_kern_metric_reduction`,
`h26_metric_reduction_intent`, `h26_double_split_native`,
`h26_register_witness_search` (+ `h33…` ci-dessus).

### Correction de revue (2026-12-21) : backlog migré

Les 22 sites `TemporaryDirectory()` sans `dir=` précédemment inventoriés en
backlog sont désormais migrés par la même recette (`_run_tempdir(<label>)`,
purge par défaut sous la racine imposée) : `c03_native`, `c06_feedback_native`,
`c09_native`, `c09_vertical_native`, `c10_native`, `c11_closure_native`,
`c14_native`, `c15_native`, `c16_native`, `c17_native`, `c18_native`,
`c19_native`, `c22_native`, `h27_external_written`, `h28_written_overview`,
`h29_hierarchy_tonal_regions`, `h30_dominant_phrase_intents`,
`h30_score_ticks_intents`, `h32_bwv846_ush`, `m09_contextual_ornaments`.
Les sorties explicites de `h27/h28/h29` (`$RUNNER_TEMP/...`, sinon
`tempfile.gettempdir()`) sont réorientées : `$RUNNER_TEMP` explicite accepté,
sinon racine imposée `anamu-runs/…`. Il ne reste dans `analysis/validation/`
aucun `TemporaryDirectory()` sans `dir=` imposé et aucun `gettempdir()`
(grep vérifié). Le module `run_workspace.py` intègre en outre, sans les
remplacer, la sérialisation des analyses lourdes (`guard_heavy_run`, flock,
budget mémoire) livrée en parallèle sur le même fichier : les deux contrats
cohabitent dans l'en-tête du module.

## Dépendance externe — diagnostic opencode de l'hôte (hors dépôt)

Le diagnostic des journaux/métriques de l'hôte (opencode) est **hors dépôt** :
les artefacts correspondants vivent sous le runtime de l'hôte, pas dans AnaMu.
Cette tâche ne les borne donc **pas** et ne prétend pas les corriger. Ce qui
est livré ici est uniquement la rotation/plafond des journaux et rapports
produits par le repo (CLI, `validation/run.py`, scripts migrés, quota ci-dessus).

Exigence côté hôte, à traiter par l'opérateur de l'environnement (dépendance
externe, non livrable dans AnaMu) : plafonner et faire tourner les journaux et
métriques opencode de l'hôte (taille maximale par fichier, nombre de fichiers
conservés, purge des runs anciens), avec le même principe que ci-dessus —
éviction des plus anciens, jamais des preuves explicitement désignées.

## Mesures

Voir le bilan de la tâche : série de runs `analyse` répétés sur la plus petite
pièce du dépôt (`docs/courses/berklee/CM-103/exemple.mid`, 8 notes), mesure
`du -sb`/équivalent du total `anamu-runs/` avant/après purge par défaut et
après éviction forcée (petit quota), preuve marquée protégée, et relecture des
défauts de sortie (aucun `.cache` créé dans le dépôt par les parcours migrés).
Aucune analyse lourde, aucune suite de tests (consignes du dépôt).

### Correction de revue (2026-12-21, 2e passe) : sites h31 `dir=` migrés

Les trois sites précédemment « conformes » avec `dir=` (`h31_double_mediant_*` :
`dir=MANDATORY_TMP ou $TMPDIR ou None` ; `h31_third_centers_*` et
`h31_written_third_summary` : `dir=$TMPDIR ou None`, sans rejet `/tmp`/home)
sont migrés vers `_run_tempdir(...)` (`h31-double-mediant`, `h31-third-centers`,
`h31-written-thirds`) : racine unique imposée via `resolve_run_root`
(`$ANAMU_RUN_ROOT`/`$TMPDIR`/`data/tmp`, rejet implicite `/tmp`, `/var/tmp`,
home), dossier daté purgé en fin de bloc, compté par `measure_runs`. Il ne
reste dans `analysis/validation/` aucun `TemporaryDirectory(...)` (avec ou
sans `dir=`), hors lignes d'import devenues inertes — grep vérifié.

Correction associée (déclencheur CLI) : la redirection workspace ne vise que
le `--out` par défaut exact de chaque commande (table commande→label,
`analyse`→`analysis` comprise) ; un `--out` explicite de l'appelant — y
compris sous la racine imposée, cas des scripts `run_tempdir` qui relisent
`report.json` — est utilisé tel quel et jamais purgé par le CLI. Sans cela,
un `--out` explicite sous `anamu-runs/` déclenchait à tort le workspace
daté du CLI et le rapport disparaissait avant relecture (régression
constatée puis corrigée sur `h31_third_centers`, revenu à
`global_status=complete`, identique à la base non migrée).

Note de mesure : `h31_double_mediant` et `h31_written_third_summary`
échouent à l'identique avant/après migration (`compact_report: note id …
with conflicting content`, codec préexistant, hors périmètre temporaires) ;
leur mécanique de temporaire migrée est vérifiée par le grep (zéro
`TemporaryDirectory(`) et par `h31_third_centers` complet.
