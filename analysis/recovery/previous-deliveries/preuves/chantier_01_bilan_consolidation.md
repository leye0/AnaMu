> Archive du 19 décembre 2026, conservée pour provenance. Ce bilan décrit une ancienne branche ; le suivi courant est [AVANCEMENT.md](../../../../AVANCEMENT.md) et l’état consolidé est décrit dans [la reprise](../../README.md). Les anciens chemins et pourcentages ne définissent pas le travail restant.

# Bilan de consolidation — chantier 01 : Sonorités, fondamentales, renversements et accords incomplets

Date : 2026-12-19
Tâche : `t_b7192187-7cf4-4d06-b649-5c808b7ea32d`
Branche et worktree courants : `chantier/01-sonorites-fondamentales`
Périmètre de la tâche : **aucune nouvelle fonctionnalité** — préserver, vérifier et
documenter le travail déjà produit. Aucune fusion, aucun push, aucun registre global
d'avancement modifié.

## 1. Travail déjà produit (inventaire factuel)

### Zone livrée — `src/anamu/sonority/` (15 modules, 2 323 lignes)

| Lot (registre `avancement.md` § 01) | Modules | Contenu |
| --- | --- | --- |
| L1 | `models.py`, `qualities.py` | `Sonority`, `Attack` ; 12 qualités orientées voicing (coquille, quinte omisable, extensions) |
| L2 | `fundamental.py` | candidats fondamentale + qualité avec score, manques explicites, `rootless_candidates`, `shell_candidates`, `symmetric_readings` |
| L3 | `inversion.py`, `incomplete.py` | figures exactes (fondamentale, 6, 6/4, 7, 6/5, 4/3, 4/2), basse indépendante, constats `complet` / `coquille` / `sans fondamentale` / `quinte seule` |
| L4 | `reading.py` | lecture unifiée `lire`, alternatives d'ambiguïté, agrégation d'arpèges |
| L5 | `example.py`, `__main__.py` | parcours exécutable `python -m anamu.sonority` (10 cas + 2 arpèges) |
| L6 | `bridge.py` | pont vers `anamu.harmony` avec déclaration des pertes |
| L7 | `sequence.py` | analyse de séquences (mouvements de basse, pédale, notes étrangères récurrentes) |
| L8 | `voicing.py` | géométrie de voicing (étalement, registres, doublures) |
| L9 | `report.py`, `report_main.py` | rapport unifié sérialisable, `python -m anamu.sonority.report_main` |
| L10 | `voice_leading.py` | tons communs, conjoints/disjoints, parallèles de quintes (7) et d'octaves (12) |

### Tests en place — `tests/test_sonority_*.py` (9 fichiers, 1 096 lignes)

139 fonctions `def test_` observées (140 cas collectés : un test paramétré à deux
valeurs dans `test_sonority_models.py`). Le registre `avancement.md` (commit
`a422591f`) indique « 140 tests unitaires verts » lors de la dernière exécution
antérieure. **Ces tests n'ont pas été ré-exécutés dans cette tâche**, faute
d'autorisation distincte prévue par `AGENTS.md` pour exécuter des suites de tests
unitaires.

### Commits du chantier sur la branche courante

| Commit | Objet |
| --- | --- |
| `57dc6255` | L1 — sonorités, fondamentales, renversements, accords incomplets |
| `81768a57` | L2 — parcours de démonstration H01, CLI |
| `488dfa05` | L3 — pont harmony, exports, cas limites |
| `b49cf09d` | L4 — analyse de séquences |
| `daa6860b` | L5 — géométrie de voicing |
| `8b2488f7` | L7 — rapport unifié |
| `0b709853` | L8 — conduite des voix |
| `20c44178`, `608e38e3`, `a422591f` | mises à jour d'avancement (documents uniquement) |

État observé avant consolidation : `git status` propre (aucune modification locale
non committée ; seuls caches ignorés `__pycache__/`, `.pytest_cache/`). Tout le
travail du chantier est donc déjà committé ; cette consolidation n'y retire rien.

## 2. Vérifications réellement effectuées (2026-12-19)

1. `git status --porcelain -uall` → arbre propre, aucun fichier perdu ou non suivi utile.
2. `git log -- src/anamu/sonority tests/test_sonority_*.py` → les 7 commits
   fonctionnels ci-dessus sont bien sur `chantier/01-sonorites-fondamentales`.
3. Imports python3.12 : `anamu.sonority` + `sequence`, `voicing`, `report`,
   `voice_leading`, `bridge` → OK.
4. `PYTHONPATH=src python3.12 -m anamu.sonority` → parcours exécutable existant
   observé : `--json` donne `cases=10, complete=7, coquille=1, sans_fondamentale=1,
   basse_independante=1, notes_etrangeres=2, renversements=3`, plus 2 arpèges
   (do-mi-sol et coquille do7) rendus dans le parcours texte.
5. `PYTHONPATH=src python3.12 -m anamu.sonority.report_main` → rapport unifié
   observé : 4 sonorités (fondamentale, 6, 6/4, 7-coquille), 2 renversements,
   1 coquille, compteurs cohérents.
6. `ruff check src/anamu/sonority tests/test_sonority_*.py` → 25 constats
   (voir limites) ; non corrigés, hors périmètre de la consolidation.
7. Suites de tests unitaires : **non exécutées** (consigne `AGENTS.md`).

## 3. Limites existantes

### Déjà documentées (`avancement.md` § 01, paragraphe « Reste »)

- Confrontation aux partitions de référence du répertoire historique (Bach, jazz)
  non faite — nécessite les corpus D07/C07, absents de ce worktree.
- Extension aux voicings à quatre voix réparties toujours ouverte.
- Désaccord interne du registre, non tranché ici : le paragraphe « Reste » liste
  encore « la conduite de voix » comme restante alors que `sonority.voice_leading`
  est livré (commit `0b709853`, lot L10 du tableau).

### Observées lors de cette consolidation

- 25 constats `ruff` dans la zone sonorité et ses tests : `__all__` non trié
  (`RUF022`), imports inutilisés (`F401` : `lire_avec_alternatives`, `spec`,
  `Inversion`, `SequenceAnalysis`, `VoicingGeometry`, `pytest`), blocs d'imports
  non triés (`I001`), `typing.Sequence`/`Iterable` au lieu de `collections.abc`
  (`UP035`), `zip` successif au lieu de `itertools.pairwise` (`RUF007`),
  variable locale inutilisée (`F841` dans `reading.py:217`), concaténation
  implicite (`ISC004` dans `report.py:99`), `subprocess.run` sans `check`
  explicite (`PLW1510` dans `test_sonority_example.py`), générateur inutile
  (`C401`). Rien de tout ceci n'a été modifié dans cette tâche.
- L'état « 140 tests verts » n'a pas été re-vérifié ici (cf. § 1) ; il reste un
  fait daté antérieur, pas une preuve de cette tâche.
- `anamu.sonority.__init__` exporte le vocabulaire de lecture (L1–L4) ; les
  modules `sequence`, `voicing`, `report`, `voice_leading` ne sont accessibles
  que par leur sous-module (absents de `__all__`).
- Le pont `anamu.harmony` déclare ses pertes (minmaj7, sixtes, sans fondamentale,
  basse indépendante, incomplet) : conversion volontairement incomplète, conçue
  ainsi.

## 4. Modifications locales conservées

- Aucune modification locale non committée dans ce worktree avant la consolidation
  (arbre propre) ; les caches ignorés sont laissés en place.
- Le stash `WIP identite/provenance events (preserve, hors chantier 01 H01)` sur
  `chantier/01-impl-mentation-principale` est laissé intact : explicitement hors
  périmètre de cette tâche.
- Registres globaux non modifiés : `avancement.md`, `AVANCEMENT.md`, `goal.md`,
  `architecture.md`, `ARCHITECTURE.md`, `README.md`.