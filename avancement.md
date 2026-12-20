# Avancement des chantiers

| # | Chantier | Statut | Avancement | Agent | Notes |
|---|----------|--------|------------|-------|-------|
| 01 | Implémentation principale | pending | 0% | — |  |
| 04 | Cadences, demi-cadences, arrivées évitées et clôture | en cours | 85% | agent-04 | Domaine `anamu.domains.harmony` livré, 84 tests unitaires verts, ruff clean |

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

**Reste (prochain tour) :**

- Soprano/basse portés automatiquement par `events_from_symbols` (actuellement à renseigner event par event).
- Pont direct `MusicalDocument`/store : écrire `cadence_analysis` via l'application (dépend coordination C08, non traitée ici).
- Variantes chromatiques élargies (doubles dominantes, cadences modales empruntées) ; conduite de voix/parallèles → renvoi C03 (harmonie), hors périmètre 04.
- Aucune dépendance vers les autres chantiers n'est requise pour poursuivre ; versets 04 autonomes sur `domains/harmony`.