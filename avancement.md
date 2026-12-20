# Avancement des chantiers

| # | Chantier | Statut | Avancement | Agent | Notes |
|---|----------|--------|------------|-------|-------|
| 01 | Implémentation principale | pending | 0% | — |  |
| 05 | Dominantes secondaires, tonicisation et cibles locales (H05) | En cours | 80 % | agent 05 | `src/anamu/tonicization/` ; L1–L4 livrés (61 tests verts) : dominantes appliquées + épisodes + **continuations** (appui ≠ clôture : `appui_isole`, `retour_reference`, `appuis_repetes`, `installation_candidat`, `cloture_candidat_finale` seulement ; `closures_established` toujours 0). Reste : L5 example/CLI + bilan. |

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
| L5 | Propositions de composition (`propose_tonicization`, chaînes), parcours exécutable contrasté (`python -m anamu.tonicization`), exports publics | `tests/test_tonicization_example.py` | À faire |

### Reste

- Lots L2–L5 du même chantier.
- Confrontation aux œuvres complètes annotées (corpus D07/C07) : hors périmètre
  de ce tour, nécessite les corpus ; le mécanisme est prêt à consommer des
  suites de chiffres romains entières.
- Ponts vers `anamu.harmony` / `anamu.tonal` (C02/C03) : à faire par contrat si
  l'orchestrateur le demande ; ce module reste autonome (comme `anamu.minor`).
