# Avancement des chantiers

| # | Chantier | Statut | Avancement | Agent | Notes |
|---|----------|--------|------------|-------|-------|
| 01 | Implémentation principale | pending | 0% | — |  |
| 05 | Dominantes secondaires, tonicisation et cibles locales (H05) | En cours | **80 %** | agent 05 | **L1–L5 livrés** : `src/anamu/tonicization/` (7 modules purs) + **71 tests unitaires verts** + parcours CLI `python -m anamu.tonicization [--json]` sur 7 cas contrastés. Appui ≠ clôture : `closures_established` toujours 0 ; faux positif diatonique jamais revendiqué ; jamais de « modulation » (seulement `installation_candidat`). Reste : confrontation sur œuvres complètes (corpus C07), ponts `harmony`/`tonal` par contrat. |

## Briefs

### 01 - Implémentation principale

Continuer le projet, qui est avancé. On veut couvrir les chantiers bien définis 

### 05 - Dominantes secondaires, tonicisation et cibles locales

Sujet hérité **H05** (`AVANCEMENT.md` historique, palier 60 %) : dominantes
secondaires (dominantes appliquées), tonicisation (orientation momentanée vers
une cible locale) et cibles locales (appui ≠ clôture). Suite prioritaire
historique : *confronter sur œuvres complètes, régions éloignées et cibles non
cadentielles ; ne pas confondre appui et clôture*.

## 05 — Dominantes secondaires, tonicisation et cibles locales (détail)

**Zone :** `src/anamu/tonicization/` — module pur (aucun DSP, aucun I/O),
consommable par l'analyse et par la construction (« une seule connaissance
musicale, deux usages »). Tests : `tests/test_tonicization_*.py`. Exécution
locale uniquement : `python3.12 -m pytest` (aucun workflow, aucune PR).

### Lots

| Lot | Contenu | Preuve | Statut |
| --- | --- | --- | --- |
| L1 | `tonicization.pitch` : graphie exacte (lettre + altération), classes, tonalités, collections, degrés orthographiés, sensibles exactes, distance en quintes ; `tonicization.roman` : chiffres romains avec qualité de casse, figures de continuo (dont `4/3`, `6/5` non confondues avec les cibles) et **cibles emboîtées** `V7/V`, `V7/ii`, `V7/V/V` | `tests/test_tonicization_pitch.py` | **Livré** |
| L2 | `tonicization.secondary` + `tonicization.targets` : dominantes appliquées construites (`V7/ii`, `V7/V`, `vii°7/V`…), libellés, graphies exactes, preuve chromatique (`chromatic_applied` / `ambiguous_diatonic` / abstention), résolution sensible ↑ + 7e ↓, chaînes `applied_chain` vers régions éloignées, profils de cibles (nature cadentielle, éloignement en quintes) | `tests/test_tonicization_secondary.py` (9 tests) | **Livré** |
| L3 | `tonicization.episodes` : détection dans une suite complète (cible déclarée ou **inférée par la racine** : dominante = quinte, vii° = sensible), épisodes `confirmed_arrival` / `chained` / `evaded` / `interrupted`, qualité candidate bornée à maj/dom7/dim/dim7, faux positif diatonique (`I` lu `V/IV`) exposé mais jamais revendiqué | `tests/test_tonicization_episodes.py` (9 tests) | **Livré** |
| L4 | `tonicization.continuation` : après chaque arrivée — `retour_reference` (tonique observée), `appuis_repetes` (2), `installation_candidat` (3+, **jamais** « modulation »), `cloture_candidat_finale` (arrivée unique finale, seul critère de surface), `appui_isole`, `sans_arrivee` ; `closures_established` toujours 0, rapport `TonicizationReport` (`summary`/`lines`/`as_dict`) | `tests/test_tonicization_continuation.py` (8 tests) | **Livré** |
| L5 | Parcours exécutable `anamu.tonicization.example` : 7 cas contrastés (retour MTE-1221/CM-212 A, installation CM-212 B, déception, cible non cadentielle iii, chaîne lointaine `V7/V/V`, faux positif diatonique), exports publics `anamu.tonicization`, CLI `python -m anamu.tonicization [--json]` | `tests/test_tonicization_example.py` (10 tests) | **Livré** |

### Fait (tour complet, lots L1–L5)

71 tests unitaires verts localement (`python3.12 -m pytest`), `ruff check`
propre, aucun workflow CI déclenché, aucune PR, aucune fusion : le travail
reste sur `chantier/05-dominantes-secondaires-tonicisat` pour l'orchestrateur.

- **L1** — `pitch` (graphie exacte, tonalités, degrés, sensibles, distance en
  quintes) + `roman` (chiffres romains, figures `4/3`/`6/5` non confondues avec
  les cibles, cibles emboîtées `V7/V/V`) — 9 tests.
- **L2** — `secondary` (construction `V7/x`, `vii°7/x`, chaînes
  `applied_chain` en ordre de résolution, preuve chromatique
  `chromatic_applied`/`ambiguous_diatonic`/abstention, résolution sensible ↑ +
  7e ↓) + `targets` (cibles 2–6, nature cadentielle/non cadentielle,
  éloignement en quintes) — 9 tests.
- **L3** — `episodes` : détection dans une suite (cible déclarée ou inférée par
  la racine), sort `confirmed_arrival`/`chained`/`evaded`/`interrupted`,
  qualités bornées à maj/dom7/dim/dim7, contre-cas `I` lu `V/IV` exposé via
  `include_ambiguous` mais jamais revendiqué — 9 tests.
- **L4** — `continuation` : après chaque arrivée — `retour_reference`,
  `appuis_repetes` (2), `installation_candidat` (3+, jamais « modulation »),
  `cloture_candidat_finale` (arrivée unique finale = seul critère de surface),
  `appui_isole`, `sans_arrivee` ; `TonicizationReport.summary()/lines()/
  as_dict()` ; **`closures_established` structurellement toujours 0** — 8 tests.
- **L5** — parcours `example` (7 cas contrastés dont les deux continuations
  de CM-212 : même D7–G, retour à do **ou** trois appuis en sol) + CLI
  `python -m anamu.tonicization [--json]` — 10 tests.

### Reste (non démontré dans ce tour)

- **Confrontation sur œuvres complètes** (suite prioritaire H05) : le
  mécanisme consomme des suites de chiffres romains entières, mais aucune
  œuvre du corpus n'est ici analysée — dépend des corpus C07/D07. Les cas du
  parcours rejouent les situations documentées (CM-212, MTE-1221) à partir de
  leur transcription chiffrée, pas du MIDI.
- **Cibles non cadentielles** : le profil `non_cadential` (degré 3) est livré
  et testé ; sa confrontation écoute (répertoire) reste ouverte.
- **Clôture réelle** (métrique, voix, phrase) : hors périmètre module pur —
  le sujet exige explicitement de ne pas la confondre avec l'appui ; l'état
  `cloture_non_etablie` est donc le défaut honnête.
- **Ponts** vers `anamu.harmony` / `anamu.tonal` (C02/C03) : à faire par
  contrat ; ce module reste autonome (comme `anamu.minor`).
- **Bridges** : `OperationRegistry` (C09) non alimenté — `analyze_tonicizations`
  et `build_applied` sont purs et sérialisables, enregistrables tels quels si
  C09 le demande.

### Signalement à d'autres chantiers

- **C02 (tonal)** : `tonal.function` porte les lectures par centre
  (`tonicization_candidate`) ; ce module porte la **construction et le suivi
  d'épisode** (preuve chromatique, sort d'arrivée, continuation). Conversion
  par contrat si besoin.
- **C03 (harmony)** : `harmony.functions` classe les dominantes secondaires en
  fonction de dominante ; ce module ajoute l'**inférence de cible par racine**
  et la résolution guidée. Aucun chevauchement de zone.
- **C09** : rapports sérialisables (`as_dict`) pour `OperationRegistry`. 
