# Avancement des chantiers

| # | Chantier | Statut | Avancement | Agent | Notes |
|---|----------|--------|------------|-------|-------|
| 01 | Implémentation principale | pending | 0% | — |  |
| 04 | Cadences, demi-cadences, arrivées évitées et clôture | en cours | 90% | agent-04 | Domaine `anamu.domains.harmony` livré, 90 tests unitaires verts, ruff clean |

## Briefs

### 01 - Implémentation principale

Continuer le projet, qui est avancé. On veut couvrir les chantiers bien définis 

### 04 - Cadences, demi-cadences, arrivées évitées et clôture

**Fait (commits `524397da`, `4eed770f`, `6f8b1801` sur `chantier/04-cadences-demi-cadences-arriv-es-`) :**

- `src/anamu/domains/harmony/tonal.py` — `Key`/`Mode`/`Degree`, gammes (majeur, mineur naturel/harmonique/mélangé), degré ↔ classe de hauteur, parse de tonalité (`Eb`, `F#m`...).
- `src/anamu/domains/harmony/chords.py` — `TonalChord` (degré, qualité, renversement, basse, soprano, appliqué) ; parse/format chiffres romains (`V7`, `vi`, `iv6`, `I64`, `V65`, `V/V`, `bVI`, `vii°`, `viiø7`) ; sérialisation dict.
- `src/anamu/domains/harmony/cadences.py` — classification : PAC, IAC (sous-types), demi-cadence, demi-cadence phrygienne (iv6→V mineur), rompue (V→vi et cibles étendues), plagale, **arrivée évitée** (dominante non résolue / appliqué / pré-cadence abandonnée), **arrivée élidée** ; quarte-et-sixte cadentielle ; force de clôture 0–5 (`ClosureStrength`) ; `detect_phrase_cadences`, `closure_profile`, `assess_closure` ; **`dominant_resolutions` / `find_avoided_resolutions`** pour tout geste cadentiel de la progression, pas seulement en fin de phrase.
- `src/anamu/domains/harmony/planning.py` — face création du même savoir (G01) : `CadencePlan` (type, tonalité, soprano imposé, strict), `propose_realizations` (gabarits V–I, I64–V–I, V7–I, HC, phrygienne, rompue, plagale, évitée), `evaluate_realization` (codes d'écart typés), `propose_evasions` (stratégies substitution_rompue / prolongation / élision), `propose_closing_extension` (prolonge une phrase existante par la clôture voulue).
- `src/anamu/domains/harmony/phrase.py` — `HarmonicEvent` (accord + poids métrique + élision), `ProgressionAnalysis` (cadences, profil de clôture, comptages, lignes de synthèse), inférence automatique des fins de phrase par poids, pont document : payload `harmony` ↔ `cadence_analysis` pour `MusicalDocument`.
- Tests : `test_tonal.py`, `test_chords.py`, `test_cadences.py`, `test_planning.py`, `test_phrase.py` — **84 tests unitaires verts** (pytest local uniquement), `ruff check` propre sur le domaine.

**Lot 3 (part 3, commits `3d35b939`, `49eba798`) :**

- Correction théorique : une dominante appliquée **résolue sur son objectif** (ex. `V/V → V`) est une **demi-cadence**, plus une arrivée évitée ; `V/ii → ii` devient « résolue localement sans clôture tonale » ; gabarit HC `V/V → V` ajouté à `propose_realizations`.
- Sous-type rompue affiné : `V → bVI` = `DECEPTIVE_TO_OTHER` (seul `vi` diatonique garde `DECEPTIVE_TO_VI`) ; raison cite l'accord réel (`format_roman`).
- `format_roman` : cible appliquée en notation standard (`V/V`, `V/vi` — pas `V/5`).
- `events_from_symbols(..., sopranos=[...])` : degré de soprano par événement.
- Scénario directeur d'`architecture.md` (« la mélodie empêche la cadence envisagée ») : `check_arrival_melody(plan, soprano)` retourne `CadenceIssue` typées (`melody_blocks_cadence`, `soprano_mismatch`) ; `propose_compatible_plans(plan, soprano)` propose les alternatives par force décroissante (PAC → IAC → plagale → rompue → HC), vérifiées par les mêmes règles que l'analyse.
- Tests : 90 unitaires verts, ruff clean.

**Reste (prochain tour) :**

- Pont direct `MusicalDocument`/store : écrire `cadence_analysis` via l'application (dépend coordination C08, non traitée ici).
- Variantes chromatiques élargies (doubles dominantes, cadences modales empruntées) ; conduite de voix/parallèles → renvoi C03 (harmonie), hors périmètre 04.
- Aucune dépendance vers les autres chantiers n'est requise pour poursuivre ; versets 04 autonomes sur `domains/harmony`.