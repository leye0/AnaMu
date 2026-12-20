> Archive du 19 décembre 2026, conservée pour provenance. Ce bilan décrit une ancienne branche ; le suivi courant est [AVANCEMENT.md](../../../../AVANCEMENT.md) et l’état consolidé est décrit dans [la reprise](../../README.md). Les anciens chemins et pourcentages ne définissent pas le travail restant.

# Bilan de consolidation — chantier 04 : Cadences, demi-cadences, arrivées évitées et clôture

Date : 2026-12-19
Tâche : `t_f0703e3c-bd0f-4b54-a0bc-e21401017dfe`
Branche et worktree courants : `chantier/04-cadences-demi-cadences-arriv-es-`
Périmètre de la tâche : **aucune nouvelle fonctionnalité** — préserver, vérifier et
documenter le travail déjà produit. Aucune fusion, aucun push, aucun registre global
d'avancement modifié.

## 1. Travail déjà produit (inventaire factuel)

### Zone livrée — `src/anamu/domains/harmony/` (6 modules, 1 856 lignes)

| Lot (registre `avancement.md` § 04) | Modules | Contenu |
| --- | --- | --- |
| Socle | `tonal.py` (163 l.) | `Key`/`Mode`/`Degree`, gammes (majeur, mineur naturel/harmonique/mélangé), degré ↔ classe de hauteur, parse de tonalité (`Key.from_name('Eb')`, `'F#m'`…) |
| Socle | `chords.py` (317 l.) | `TonalChord` (degré, qualité, renversement, basse, soprano, appliqué) ; parse/format chiffres romains (`V7`, `vi`, `iv6`, `I64`, `V65`, `V/V`, `bVI`, `vii°`, `viiø7`) ; sérialisation dict |
| L1 | `cadences.py` (583 l.) | classification : PAC, IAC (sous-types), demi-cadence, demi-cadence phrygienne (iv6→V mineur), rompue (V→vi et cibles étendues), plagale, **arrivée évitée** (dominante non résolue / appliqué / pré-cadence abandonnée), **arrivée élidée** ; quarte-et-sixte cadentielle ; force de clôture 0–5 (`ClosureStrength`) ; `detect_phrase_cadences`, `closure_profile`, `assess_closure` ; **`dominant_resolutions` / `find_avoided_resolutions`** pour tout geste cadentiel de la progression, pas seulement en fin de phrase |
| L2 | `phrase.py` (274 l.) | `HarmonicEvent` (accord + poids métrique + élision), `ProgressionAnalysis` (cadences, profil de clôture, comptages, lignes de synthèse), inférence automatique des fins de phrase par poids, pont document : payload `harmony` ↔ `cadence_analysis` (`harmony_payload`, `analyze_payload`, `attach_analysis`) |
| L3 | `planning.py` (423 l.) | face création du même savoir (G01) : `CadencePlan` (type, tonalité, soprano imposé, strict), `propose_realizations` (gabarits V–I, I64–V–I, V7–I, HC, phrygienne, rompue, plagale, évitée), `evaluate_realization` (codes d'écart typés), `propose_evasions` (stratégies `substitution_rompue` / `prolongation_ou_derivation` / `elision`), `propose_closing_extension`, **`check_arrival_melody` / `propose_compatible_plans`** (scénario directeur « la mélodie empêche la cadence ») |
| Exports | `__init__.py` (96 l.) | 43 symboles publics (`__all__`), vocabulaire d'analyse et de planification |

### Tests en place — les cinq fichiers nommés par `avancement.md` § 04 (781 lignes)

`tests/test_tonal.py`, `tests/test_chords.py`, `tests/test_cadences.py`,
`tests/test_planning.py`, `tests/test_phrase.py` : **59 fonctions `def test_`**
observées (20 + 7 + 20 + 14 + 10 — répartition : cadences 20, chords 7, planning 14,
phrase 10, tonal 8). Aucune fonction paramétrée ni classe `Test*` dans ces fichiers.

Le registre `avancement.md` indique « 84 tests unitaires verts » au commit
`db203656`, puis « 90 tests unitaires verts » au commit `c1e09811` (ce dernier ne
modifie que le document). L'écart avec les 59 fonctions observées n'est pas tranché
ici : il peut s'agir d'un autre décompte (cas internes aux fonctions) ou d'un
chiffre rapporté. **Ces tests n'ont pas été ré-exécutés dans cette tâche**, faute
d'autorisation distincte prévue par `AGENTS.md` pour exécuter des suites de tests
unitaires. L'état « verts » reste un fait daté antérieur, pas une preuve de cette
tâche.

### Commits du chantier sur la branche courante (vérifiés ancêtres de HEAD)

| Commit | Objet |
| --- | --- |
| `524397da` | cadences, demi-cadences, arrivées évitées et clôture (tonal, chords, cadences, planning + 4 fichiers de tests) |
| `4eed770f` | phrases, analyse de clôture et pont document (`phrase.py` + `test_phrase.py`) |
| `6f8b1801` | résolution des dominantes et arrivées évitées globales (`dominant_resolutions`, `find_avoided_resolutions`) |
| `db203656` | docs : avancement 85 % |
| `3d35b939` | dominante appliquée résolue en demi-cadence + soprano auto, sous-type rompue affiné, `format_roman` appliqué standard |
| `49eba798` | mélodie verrouillée vs cadence → diagnostic (`check_arrival_melody`) et alternatives (`propose_compatible_plans`) |
| `c1e09811` | docs : avancement 90 % |

État observé avant consolidation : `git status` propre (aucune modification locale
non committée ; seuls caches ignorés `__pycache__/`, `.pytest_cache/`). Tout le
travail du chantier est donc déjà committé ; cette consolidation n'y retire rien.

## 2. Vérifications réellement effectuées (2026-12-19)

1. `git status --porcelain -uall` → arbre propre, aucun fichier utile perdu ou non suivi.
2. `git merge-base --is-ancestor` sur les sept commits ci-dessus → tous ancêtres de
   `HEAD` sur `chantier/04-cadences-demi-cadences-arriv-es-`.
3. Imports `python3.12` avec `PYTHONPATH=src` : `anamu.domains.harmony` → OK, 43
   symboles exportés.
4. Exercice direct (script `python3.12` ad hoc, hors suite de tests) du domaine
   réellement observé :
   - `classify_cadence` : `V7→I` = imperfect_authentic/force 4 ; `V→vi` =
     deceptive/deceptive_to_vi/force 2 ; `V→V` = avoided/unresolved_dominant/force 1 ;
     `iv6→V` = half/force 3 ; `I→IV` = none ; phrygienne `iv6→V` en la mineur =
     `phrygian_iv6`.
   - `analyze_events` sur `I IV V7 I ii V` (fins de phrase 3 et 5) → 1 IAC + 1 HC,
     lignes de synthèse et `counts_by_kind` cohérents, 0 arrivée évitée.
   - `propose_realizations` : PAC 3 gabarits (V–I, I64–V–I, V7–I), IAC 3, HC 2 dont
     `V/V→V`, rompue 2, plagale 1, évitée 2, élidée 1, phrygienne 1 en mineur.
   - `propose_evasions` → 5 options (2 rompues, 2 prolongations, 1 élision).
   - `check_arrival_melody(PAC, soprano 2)` → `melody_blocks_cadence` +
     `soprano_mismatch` ; `propose_compatible_plans` → HC seule (seule force dont la
     cible d'arrivée accepte le degré 2), conforme à l'ordre PAC → IAC → plagale →
     rompue → HC.
   - `dominant_resolutions` sur `V I V7 V7 V/V V` → IAC à 0, arrivées évitées à 2 et
     3, demi-cadence appliquée à 4 ; `find_avoided_resolutions` retrouve exactement
     les deux évitées.
   - `propose_closing_extension(I ii, PAC)` → 3 prolongements ; `evaluate_realization`
     (PAC strict sur `V I` sans soprano) → `kind_mismatch` (PAC non confirmable sans
     soprano degré 1, comportement de classification cohérent).
5. `ruff check src/anamu/domains/harmony tests/test_{cadences,chords,planning,phrase,tonal}.py`
   → **All checks passed** (ruff 0.17.8).
6. Suites de tests unitaires : **non exécutées** (consigne `AGENTS.md`).

## 3. Limites existantes

### Déjà documentées (`avancement.md` § 04, paragraphe « Reste »)

- Pont direct `MusicalDocument`/store : écrire `cadence_analysis` via l'application —
  dépend de la coordination C08, non traitée ici. Le pont existe seulement comme
  payload `harmony` ↔ `cadence_analysis` dans `phrase.py`.
- Variantes chromatiques élargies (doubles dominantes, cadences modales empruntées)
  non couvertes.
- Conduite de voix / parallèles : renvoi explicite au chantier 03 (harmonie), hors
  périmètre 04.
- Aucune confrontation à des œuvres du répertoire : le domaine travaille sur des
  progressions symboliques saisies, pas sur un corpus importé.

### Observées lors de cette consolidation

- Écart de décompte des tests : 59 fonctions `def test_` observées contre « 90 tests
  unitaires verts » annoncés dans `avancement.md` ; non tranché (cf. § 1).
- Sous-type `ROOT_SOPRANO_ONE` réutilisé pour le cas IAC « soprano non précisé ou non
  résolu sur 1 » (`cadences.py`, `_classify_authentic`) alors que la raison textuelle
  distingue bien les deux cas ; ambiguïté de nommage, pas de comportement erroné
  observé.
- `CadencePlan.kind` attend un `CadenceKind` ; une valeur hétéroclite (ex. chaîne
  `'PAC'`) n'est pas validée à la construction et fait retomber `propose_realizations`
  sur zéro gabarit silencieusement. Usage hors contrat typé, non corrigé ici.
- Pas de parcours CLI ni de `__main__.py` dans `domains/harmony` (contrairement à
  `anamu.sonority`, `anamu.tonicization`, `anamu.diminished`) : aucun parcours
  exécutable de démonstration propre au chantier.
- Le scénario directeur (mélodie incompatible avec la cadence voulue) n'est couvert
  que côté analyse/planification : pas de réalisation SATB ni de substitution de voix
  (renvoi C03).

## 4. Modifications locales conservées

- Aucune modification locale non committée dans ce worktree avant la consolidation
  (arbre propre) ; les caches ignorés sont laissés en place.
- Le stash `WIP identite/provenance events (preserve, hors chantier 01 H01)` sur
  `chantier/01-impl-mentation-principale` est laissé intact : explicitement hors
  périmètre de cette tâche.
- Registres globaux non modifiés : `avancement.md`, `AVANCEMENT.md`, `goal.md`,
  `architecture.md`, `ARCHITECTURE.md`, `README.md`. Seul ce bilan est ajouté sous
  `docs/preuves/`.
