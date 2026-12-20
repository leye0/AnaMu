> Archive du 19 décembre 2026, conservée pour provenance. Ce bilan décrit une ancienne branche ; le suivi courant est [AVANCEMENT.md](../../../../AVANCEMENT.md) et l’état consolidé est décrit dans [la reprise](../../README.md). Les anciens chemins et pourcentages ne définissent pas le travail restant.

# Bilan de consolidation — chantier 05 : Dominantes secondaires, tonicisation et cibles locales

Date : 2026-12-19
Tâche : `t_d107c38e-e9bf-4627-8b05-cb8ae596b774`
Branche et worktree courants : `chantier/05-dominantes-secondaires-tonicisat`
Périmètre de la tâche : **aucune nouvelle fonctionnalité** — préserver, vérifier et
documenter le travail déjà produit. Aucune fusion, aucun push, aucun registre global
d'avancement modifié.

## 1. Travail déjà produit (inventaire factuel)

### Zone livrée — `src/anamu/tonicization/` (7 modules purs, 1 524 lignes ; 1 620 avec `__init__.py` et `__main__.py`)

| Lot (`avancement.md` § 05) | Modules | Contenu |
| --- | --- | --- |
| L1 | `pitch.py` (278 l.) | graphie exacte (lettre + altération), `Pitch`/`Key`, classes de hauteur, collections, degrés orthographiés (`degree_pitch`, `degree_alteration`, `diatonic_quality`), sensibles exactes (`leading_tone_pitch`), distance en quintes (`fifths_distance`) ; `roman.py` (282 l.) : `Roman`/`parse_roman`, qualité par casse, figures de continuo (`4/3`, `6/5` non confondues avec les cibles) et **cibles emboîtées** `V7/V`, `V7/ii`, `V7/V/V` |
| L2 | `secondary.py` (315 l.) + `targets.py` (112 l.) | dominantes appliquées construites (`build_applied(key, target_degree)` vers degrés 2–6, `V7/x`, `vii°7/x`, inversions), libellés, graphies exactes (`spelled_pitches`, `root_pitch`), preuve chromatique (`Evidence.CHROMATIC_APPLIED` / `AMBIGUOUS_DIATONIC` / abstention, champ `claimed`), résolution sensible ↑ + 7e ↓ (`resolve`), chaînes `applied_chain` vers régions éloignées en ordre de résolution ; profils de cibles (`target_profile`, `available_targets` : nature cadentielle/non cadentielle, éloignement en quintes) |
| L3 | `episodes.py` (244 l.) | détection dans une suite complète (`find_candidates`, `detect_episodes`) — cible déclarée ou **inférée par la racine** (dominante = quinte, vii° = sensible) ; épisodes `confirmed_arrival` / `chained` / `evaded` / `interrupted` (`EpisodeStatus`) ; qualité candidate bornée à maj/dom7/dim/dim7 ; faux positif diatonique (`I` lu `V/IV`) exposé via `include_ambiguous` mais jamais revendiqué |
| L4 | `continuation.py` (232 l.) | après chaque arrivée (`analyze_tonicizations`) — `retour_reference`, `appuis_repetes` (2), `installation_candidat` (3+, **jamais** « modulation »), `cloture_candidat_finale` (arrivée unique finale, seul critère de surface), `appui_isole`, `sans_arrivee` (`Continuation`) ; `closures_established` structurellement toujours 0 ; rapport `TonicizationReport` (`summary`/`lines`/`as_dict`) |
| L5 | `example.py` (61 l.), `__init__.py` (73 l.), `__main__.py` (23 l.) | parcours exécutable : 7 cas contrastés (`CASES`, `walkthrough`, `render`) — retour MTE-1221/CM-212 A, installation CM-212 B, déception, cible non cadentielle iii, chaîne lointaine `V7/V/V`, faux positif diatonique ; 28 symboles publics dans `anamu.tonicization.__all__` ; CLI `python -m anamu.tonicization [--json]` |

### Tests en place — les cinq fichiers nommés par `avancement.md` § 05 (626 lignes)

`tests/test_tonicization_pitch.py` (9), `tests/test_tonicization_secondary.py` (9),
`tests/test_tonicization_episodes.py` (9), `tests/test_tonicization_continuation.py`
(8), `tests/test_tonicization_example.py` (10) : **45 fonctions `def test_`**
observées (AST). Aucune fonction paramétrée ni classe `Test*` dans ces fichiers.

Le registre `avancement.md` annonce « 71 tests unitaires verts » au tour L1–L5,
alors que son propre détail par lot (9 + 9 + 9 + 8 + 10) et les fonctions observées
donnent **45**. L'écart n'est pas tranché ici : décompte rapporté ou autre unité.
**Ces tests n'ont pas été ré-exécutés dans cette tâche**, faute d'autorisation
distincte prévue par `AGENTS.md` pour exécuter des suites de tests unitaires.
L'état « verts » reste un fait daté antérieur, pas une preuve de cette tâche.

### Commits du chantier sur la branche courante (vérifiés ancêtres de HEAD)

| Commit | Objet |
| --- | --- |
| `0e157c78` | L1 — hauteurs, tonalités, chiffres romains avec cibles (`pitch.py`, `roman.py` + `test_tonicization_pitch.py`) |
| `9adfebd5` | L2 — dominantes appliquées, preuve chromatique, résolution, cibles (`secondary.py`, `targets.py` + `test_tonicization_secondary.py`) |
| `5ab23601` | L3 — épisodes de tonicisation dans la suite (`episodes.py` + `test_tonicization_episodes.py`) |
| `32d23092` | L4 — continuations appui/retour/clôture non confondus (`continuation.py` + `test_tonicization_continuation.py`) |
| `4276e0be` | L5 — parcours contrasté, exports, CLI (`example.py`, `__init__.py`, `__main__.py` + `test_tonicization_example.py`) |

Cinq commits seulement portent la mention « chantier 05 » sur toutes les branches
locales consultées : aucune livraison du chantier n'est restée sur une autre branche.

État observé avant consolidation : `git status --porcelain -uall` propre (aucune
modification locale non committée ; seuls caches ignorés `__pycache__/`,
`.pytest_cache/`, `.ruff_cache/`). Tout le travail du chantier est donc déjà
committé ; cette consolidation n'y retire rien et n'y ajoute que le présent bilan.

## 2. Vérifications réellement effectuées (2026-12-19)

1. `git status --porcelain -uall` → arbre propre, aucun fichier utile perdu ou non suivi.
2. `git merge-base --is-ancestor` sur les cinq commits ci-dessus → tous ancêtres de
   `HEAD` sur `chantier/05-dominantes-secondaires-tonicisat`.
3. Imports `python3.12` avec `PYTHONPATH=src` : `anamu.tonicization` → OK, 28
   symboles exportés.
4. Exercice direct (script `python3.12` ad hoc, hors suite de tests) du domaine
   réellement observé :
   - **L1** — `parse_pitch('F#')`, `leading_tone_pitch(C, 5) = F#`,
     `fifths_distance(C, 5) = -1`, `fifths_distance(C, 4) = 1`,
     `degree_pitch(C, 5) = G` / qualité `maj` ; `parse_roman('V7/V/V')` → degré 5,
     figure `7`, cible emboîtée `V/V` (`label() == 'V7/V/V'`) ;
     `parse_roman('V4/3')` → figure `4/3`, `target is None` (figure non confondue
     avec une cible).
   - **L2** — `build_applied(C, 5)` → `V7/V`, racine `D`, membres
     `[D, F#, A, C]`, `Evidence.CHROMATIC_APPLIED`, `claimed=True` ;
     `build_applied(C, 4, seventh=False)` → `Evidence.AMBIGUOUS_DIATONIC`,
     `claimed=False` ; `resolve(C, V7/V)` → `(F#, G, 'up')` (sensible ↑) ;
     `applied_chain(C, 5, depth=3)` → `(V7/V/V/V, V7/V/V, V7/V)` en ordre de
     résolution ; `available_targets(C)` = degrés {2, 3, 4, 5, 6}, degré 3 =
     `NON_CADENTIAL`, degré 5 = `CADENTIAL_CAPABLE`.
   - **L3** — sur `I IV I` : 0 candidat revendiqué, 2 ambigus exposés avec
     `include_ambiguous=True` (faux positif diatonique jamais revendiqué) ;
     `detect_episodes(C, V7/V V V7 I)` → `confirmed_arrival`.
   - **L4** — les 7 cas de `walkthrough()` : `closures_established == 0` pour
     chacun ; CM-212 A = `retour_reference` (1 arrivée, retour observé) ;
     CM-212 B = `installation_candidat` (3 arrivées) + `appuis_repetes` (2) +
     `cloture_candidat_finale` (1), sans occurrence du mot « modulation » dans
     `render()` ; déception = `sans_arrivee` (0 appui) ; cible non cadentielle =
     `appuis_repetes` + `appui_isole` ; chaîne lointaine = 2 `retour_reference` ;
     faux positif = 0 épisode. Note de synthèse présente partout : « un appui
     n'est pas une clôture ; aucune modulation n'est certifiée ».
   - **L5** — `as_dict()` sérialisable (`label`, `claimed`, `expected_arrival`,
     `resolution`) ; CLI `python -m anamu.tonicization` (texte) et `--json`
     exécutés : 7 cas nommés, payload `{'summary', 'readings'}` par cas.
5. `ruff check src/anamu/tonicization tests/test_tonicization_*.py` →
   **All checks passed** (ruff, version de l'environnement).
6. Suites de tests unitaires : **non exécutées** (consigne `AGENTS.md`).

## 3. Limites existantes

### Déjà documentées (`avancement.md` § 05, paragraphe « Reste »)

- **Confrontation sur œuvres complètes** (suite prioritaire historique H05) : le
  mécanisme consomme des suites de chiffres romains, aucune œuvre du corpus n'est
  analysée ici — dépend des corpus C07/D07. Les cas du parcours rejouent les
  situations documentées (CM-212, MTE-1221) à partir de leur transcription
  chiffrée, pas du MIDI.
- **Cibles non cadentielles** : profil `non_cadential` (degré 3) livré et testé ;
  confrontation écoute (répertoire) reste ouverte.
- **Clôture réelle** (métrique, voix, phrase) : hors périmètre module pur — le
  sujet exige de ne pas la confondre avec l'appui ; `cloture_non_etablie` est le
  défaut honnête (`closures_established` structurellement 0).
- **Ponts** vers `anamu.harmony` / `anamu.tonal` (C02/C03) : à faire par contrat ;
  ce module reste autonome (comme `anamu.minor`).
- **Bridges** : `OperationRegistry` (C09) non alimenté — `analyze_tonicizations`
  et `build_applied` sont purs et sérialisables, enregistrables tels quels si C09
  le demande.

### Observées lors de cette consolidation

- Écart de décompte des tests : 45 fonctions `def test_` observées (et détail par
  lot de `avancement.md` qui somme à 45) contre « 71 tests unitaires verts »
  annoncés dans le paragraphe « Fait » ; non tranché (cf. § 1).
- `fifths_distance`, `degree_pitch`, `degree_alteration`, `diatonic_quality`,
  `scale_pcs`, `pitch_class` sont dans `pitch.__all__` mais **pas** re-exportés
  dans `anamu.tonicization.__all__` (28 symboles) : accessibles via le sous-module,
  absents du vocabulaire racine. Choix d'export, pas de comportement erroné observé.
- `build_applied(key, target_degree)` prend un **entier 2–6**, pas un `Roman` : la
  voie construction et la voie lecture (`root_pitch(key, roman)`,
  `find_candidates`) n'ont pas la même entrée. Un appel
  `build_applied(C, parse_roman('V7/V'))` lève `ValueError('degré non tonisable')`,
  comportement de garde cohérent mais API à deux portes.
- `Roman.label` est une **méthode** (`label()`), pas une propriété ; confondu
  facilement avec les champs (`source`, `figure`). Sans effet sur le comportement.
- Aucune confrontation à un corpus importé et aucune écoute : le domaine travaille
  sur des suites chiffrées saisies, conformément au module pur annoncé.
- Aucune réalisation SATB ni conduite de voix : renvoi explicite aux chantiers
  harmonie/sonorité, hors périmètre 05.

## 4. Modifications locales conservées

- Aucune modification locale non committée dans ce worktree avant la consolidation
  (arbre propre) ; les caches ignorés sont laissés en place.
- Le stash `WIP identite/provenance events (preserve, hors chantier 01 H01)` sur
  `chantier/01-impl-mentation-principale` est laissé intact : explicitement hors
  périmètre de cette tâche.
- Registres globaux non modifiés : `avancement.md`, `AVANCEMENT.md`, `goal.md`,
  `architecture.md`, `ARCHITECTURE.md`, `README.md`. Seul ce bilan est ajouté sous
  `docs/preuves/`.