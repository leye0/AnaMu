> Archive du 19 décembre 2026, conservée pour provenance. Ce bilan décrit une ancienne branche ; le suivi courant est [AVANCEMENT.md](../../../../AVANCEMENT.md) et l’état consolidé est décrit dans [la reprise](../../README.md). Les anciens chemins et pourcentages ne définissent pas le travail restant.

# Bilan de consolidation — chantier 06 : Modulation, pivots et confirmations multi-échelles

Date : 2026-12-19
Tâche : `t_8add70cd-f853-40ae-9d24-4d99c31528c7`
Branche et worktree courants : `chantier/06-modulation-pivots-et-confirmatio`
Périmètre de la tâche : **aucune nouvelle fonctionnalité** — préserver, vérifier et
documenter le travail déjà produit. Aucune fusion, aucun push, aucun registre global
d'avancement modifié.

## 1. Travail déjà produit (inventaire factuel)

### Zone livrée — `src/anamu/tonal/modulation.py` (1 038 lignes, 44 symboles publics)

Module pur (aucune I/O, aucun DSP), importé via `anamu.tonal.modulation`.
Il n'est **pas** re-exporté dans `anamu.tonal.__init__` : accès direct par le
sous-module, choix d'export constaté, pas de comportement erroné.

| Lot | Contenu | Preuve |
| --- | --- | --- |
| L1 | `analyze_pivot` : lecture double d'un accord entre deux centres `(pc, mode)` — typage `common_chord` (observé des deux côtés, ex. Am7 = vi7/ii7 en do/sol), `partial_pivot` (degré structurel 1 ou 5 à qualité divergente), `applied_dominant` (dominante du centre d'arrivée sans observation côté départ), `abrupt_entry`, `source_only`, `indeterminate` ; `PivotReading` avec lectures alternatives visibles (`source_readings`/`target_readings`), libellés `labels` (`('vi7','ii7')`), `pivot_kind_label` | `tests/test_tonal_modulation.py` (11 tests L1) |
| L2 | `analyze_junction` : typage de la jonction à la frontière `boundary` dans la zone `[boundary−span, boundary]` — priorité pivot commun > dominante appliquée > pivot partiel > entrée abrupte ; `imbrication` / `chromatic_junction` / `juxtaposition` / `undetermined_junction` ; les candidats non retenus restent listés (`candidates`), `evidence` conservée, `at_form_boundary` ; `align_form_boundaries` sur forme déclarée : `no_data` / `aligned` / `partial` / `unmatched`, écarts des deux côtés listés (`unbacked` / `unmatched_form`) | `tests/test_tonal_modulation.py` (13 tests L2) |
| L3 | `confirm_center` : confirmations à cinq échelles — `frame` (appuis observés dans la fenêtre), `window` (appuis répétés, `min_supports`), `cadence` (cadences observées, clôture signalée), `region` (ancrage / concurrence de centres), `work` (hiérarchie globale) ; états `confirmed` / `partial` / `absent` / `inconclusive` / `no_data` ; agrégat `multi_scale` dès deux échelles confirmées, `single_scale` sinon ; cas historique sol/ré♭ couvert (`Confirmation`, `CenterConfirmation`, `SCALES`) | `tests/test_tonal_modulation.py` (16 tests L3) |
| L4 | `analyze_modulation` + `example_report` : rapport intégré `ModulationReport` (`as_dict`, `lines`, `summary`) — régions détectées, jonctions typées, confirmations par région ancrée, alignement de forme, comparaisons de centres ; statuts `modulations_typed` / `partially_typed` / `untyped` / `single_region` ; exemple : 20 accords, 3 jonctions typées, 15 comparaisons, confirmations multi-échelles C/G/Db/Ab ; rendu déterministe | `tests/test_tonal_modulation.py` (6 tests L4) |

### Tests en place — `tests/test_tonal_modulation.py` (497 lignes)

**46 fonctions `def test_`** observées (compte direct). Aucune fonction paramétrée
ni classe `Test*` dans ce fichier. Le registre `avancement.md` annonce
« 46 tests unitaires verts (L1–L4) » et `AVANCEMENT.md` « 46 tests unitaires verts
localement » : **concordance exacte** avec les 46 fonctions observées.

Le fichier `tests/test_tonal_context.py` (15 tests) appartient au socle copié
depuis `main` (chantier 02) — il n'est pas une livraison H06.

**Ces tests n'ont pas été ré-exécutés dans cette tâche**, faute d'autorisation
distincte prévue par `AGENTS.md` pour exécuter des suites de tests unitaires.
L'état « verts » reste un fait daté antérieur (exécution locale mentionnée dans
`avancement.md`), pas une preuve de cette tâche.

### Commits du chantier sur la branche courante (vérifiés ancêtres de HEAD)

| Commit | Objet |
| --- | --- |
| `78db6c53` | Socle local H06 — copie conforme `main` (`tonal` + tests) |
| `534bf55c` | L1 — pivots et lectures doubles à la jonction (`modulation.py`, `test_tonal_modulation.py`) |
| `1906d037` | L2 — typage des jonctions et frontières de régions (+ `AVANCEMENT.md`) |
| `d51ee7ef` | L3 — confirmations multi-échelles trame/fenêtre/cadence/région/œuvre (+ `AVANCEMENT.md`) |
| `d592f300` | L4 — rapport intégré `analyze_modulation` + parcours H06 (+ `AVANCEMENT.md`) |
| `66c261a1` | Docs — `AVANCEMENT.md` bilan L1–L4, sous-sujets H06.a–f, 80 % |

Six commits portent la mention « H06 » sur la branche courante ; les autres
commits visibles dans l'historique proviennent de fusions de chantiers voisins
(05, 07–12) et ne sont pas des livraisons du chantier 06.

État observé avant consolidation : `git status --porcelain -uall` propre (aucune
modification locale non committée ; seuls caches ignorés `__pycache__/`,
`.pytest_cache/`, `.ruff_cache/`). Tout le travail du chantier est déjà
committé ; cette consolidation n'y retire rien et n'y ajoute que le présent bilan.

## 2. Vérifications réellement effectuées (2026-12-19)

1. `git status --porcelain -uall` → arbre propre, aucun fichier utile perdu ou non suivi.
2. `git merge-base --is-ancestor` sur les six commits ci-dessus → tous ancêtres de
   `HEAD` sur `chantier/06-modulation-pivots-et-confirmatio`.
3. Imports `python3` avec `PYTHONPATH=src` : `anamu.tonal.modulation` → OK, **44
   symboles** exportés dans `__all__` ; `anamu.tonal.context` et
   `anamu.tonal.function` (dépendances) → OK.
4. Exercice direct (script `python3` ad hoc, hors suite de tests) du domaine
   réellement observé :
   - **L1** — `analyze_pivot('Am7', (0,'major'), (7,'major'))` → `common_chord`,
     `labels == ('vi7', 'ii7')` ; `analyze_pivot('D7', C, G)` → `applied_dominant` ;
     `analyze_pivot('Bb', C, (10,'major'))` → `abrupt_entry` ;
     `analyze_pivot('F', C, G)` → `source_only`, `labels == ('IV', '—')`.
   - **L2** — `analyze_junction(['C','F','Am7','D7','G','D7','G'], 3, C, G)` →
     `imbrication`, pivot `('vi7','ii7')`, `junction_frame == 2` ;
     `analyze_junction(['C','F','D7','G','D7','G'], 2, C, G)` →
     `chromatic_junction`, pivot `applied_dominant` ;
     `analyze_junction(['C','F','G','C','Bb','Eb','Bb'], 4, C, Bb)` →
     `juxtaposition` ; `align_form_boundaries([3,7], [3,7])` → `aligned`.
   - **L3** — `confirm_center(['C','G7','C','F'], C)` → `frame` confirmé (count 4) ;
     cas historique sol/ré♭ : `confirm_center(g_part+db_part, G, 0, 6, window=3)`
     et `confirm_center(..., Db, 6, 12, window=3)` → `window` confirmé des deux
     côtés ; `confirm_center(['C','F','G7','C'], C)` → `cadence` confirmé.
   - **L4** — `example_report()` → statut `modulations_typed`, `as_dict()` avec
     clés `junctions` (3), `confirmations` (4), `multi_scale_centers`
     `['C/major','G/major','Db/major','Ab/major']`, `form_alignment` `partial`,
     `work_status` `supported` ; `lines()` → 16 lignes ; `summary()` déterministe.
     Appel direct `analyze_modulation([...])` fonctionne (statut `single_region`
     sur progression courte sans région secondaire observée).
5. `python3.12 -m ruff check src/anamu/tonal/modulation.py tests/test_tonal_modulation.py` →
   **All checks passed**.
6. Suites de tests unitaires : **non exécutées** (consigne `AGENTS.md`).

## 3. Limites existantes

### Déjà documentées (`avancement.md` § 06, `AVANCEMENT.md` H06.a–f)

- **H06.f — Confrontation à la partition et au répertoire réel (0 %)** : aucun
  corpus de partitions ni MIDI disponible dans ce worktree ; la confrontation
  annoncée en suite prioritaire historique reste ouverte. Perception, graphie,
  rythme harmonique et validation par tradition distincte non couverts.
- **Typage perceptif/historique des jonctions** non certifié : le classement
  imbrication / chromatique / juxtaposition est purement structurel (lectures
  degrés), sans validation historique ou perceptive.
- **Coordonnées possibles** : H35 (classement des trois types d'installation),
  H12 (jonctions enharmoniques) — non engagées ici.

### Observées lors de cette consolidation

- `modulation.py` n'est **pas** re-exporté dans `anamu.tonal.__init__` :
  accessible uniquement via `anamu.tonal.modulation`. Choix d'export, pas de
  comportement erroné observé.
- `analyze_modulation` détecte automatiquement les régions à partir de la
  séquence ; sur une progression courte sans second centre observé, il retourne
  `single_region` (0 jonction typée) — comportement honnête, pas un défaut, mais
  l'entrée `centers=None` auto-détectée peut sous-estimer les régions sur
  matériel partiel.
- La signature `analyze_pivot(chord, source, target)` attend des tuples
  `(pitch_class, mode_name)` (ex. `(0, 'major')`), pas des noms de tonalités
  (`'C'`) : confusion facile si appelé depuis un vocabulaire de clés.
- Les 46 tests annoncés et observés concordent ; contrairement au chantier 05,
  aucun écart de décompte n'a été constaté.
- Aucune confrontation à un corpus importé et aucune écoute : le domaine
  travaille sur des accords saisis en symbolique (lettres + altérations),
  conformément au module pur annoncé.
- Aucune réalisation SATB ni conduite de voix : renvoi explicite aux chantiers
  harmonie/sonorité, hors périmètre 06.

## 4. Modifications locales conservées

- Aucune modification locale non committée dans ce worktree avant la consolidation
  (arbre propre) ; les caches ignorés sont laissés en place.
- Le stash `WIP identite/provenance events (preserve, hors chantier 01 H01)` sur
  `chantier/01-impl-mentation-principale` est laissé intact : explicitement hors
  périmètre de cette tâche.
- Registres globaux non modifiés : `avancement.md`, `AVANCEMENT.md`, `goal.md`,
  `architecture.md`, `ARCHITECTURE.md`, `README.md`. Seul ce bilan est ajouté sous
  `docs/preuves/`.
