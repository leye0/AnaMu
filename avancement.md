# Avancement des chantiers

| # | Chantier | Statut | Avancement | Agent | Notes |
|---|----------|--------|------------|-------|-------|
| 01 | Implémentation principale | pending | 0% | — |  |
| 07 | Sixte et quarte cadentielle, de passage, de pédale et arpégiante (figures triadiques exactes) | En cours | **80 %** | agent 07 | Brief hérité **H07** ; `src/anamu/sixfour/` + 53 tests unitaires verts localement ; parcours `python -m anamu.sixfour` (10 cas). Voir détail ci-dessous. Blocage : corpus/moteur historique absents du workspace. |

## Briefs

### 01 - Implémentation principale

Continuer le projet, qui est avancé. On veut couvrir les chantiers bien définis 

### 07 - Sixte et quarte cadentielle, de passage, de pédale et arpégiante (figures triadiques exactes)

Sujet hérité **H07** du tableau `AVANCEMENT.md` (palier historique 100 % dans le
périmètre moteur/rapports, preuves conservées telles quelles). Branche :
`chantier/07-sixte-et-quarte-cadentielle-de-p`. Ce tour livre la couche pure du
savoir — les figures triadiques exactes 6/4 — dans `src/anamu/sixfour/`.

## 07 — Sixte et quarte, de passage, de pédale et arpégiante (détail)

**Brief reçu par l'agent 07 :** « 07 - Sixte et quarte cadentielle, de passage,
de pédale et arpégiante (figures triadiques exactes) », sujet hérité **H07**
(domaine D01) avec ses huit sous-sujets H07.a–H07.h.

**Zone :** `src/anamu/sixfour/` — module pur (aucun DSP, aucune I/O),
consommable par l'analyse et par la composition. Tests :
`tests/test_sixfour_pitch.py`, `test_sixfour_figures.py`, `test_sixfour_events.py`,
`test_sixfour_resolution.py`, `test_sixfour_classify.py`, `test_sixfour_bass.py`,
`test_sixfour_example.py` — **53 tests unitaires verts** localement ; suite
complète du dépôt : 79 verts. Exécution locale uniquement :
`python3.12 -m pytest` (aucun workflow, aucune PR). Parcours exécutable :
`python -m anamu.sixfour` (`--json` pour le rapport sérialisable).

### Lots — tous livrés

| Lot | Contenu | Preuve |
| --- | --- | --- |
| L1 | `pitch` : graphies exactes (lettre+altération+octave), MIDI/classe dérivés, intervalles écrits (nombre diatonique composé, qualité), enharmonie conservée ; `figures` : `TriadFacts` avec lectures concurrentes (augmentée ×3), `exact_six_four` (refus motivés : étrangère, basse hors quinte, sixte non écrite), doublures permises, `inventory_constant_bass` (regroupement à grave enregistré constant) | `tests/test_sixfour_pitch.py`, `tests/test_sixfour_figures.py` |
| L2 | `events` : `NoteEvent`/`SliceRecord`, distinction **réattaque / tenue** dérivée des chevauchements, position sur grille déclarée (`onset/beat`), `group_figures` (tranches consécutives même triade + même basse, identité par `event_ids`) | `tests/test_sixfour_events.py` |
| L3 | `resolution` : `resolve_local` — 4→3 et 6→5 observés (majeur/mineur), sensible haussée en graphie attendue, cibles `expected_targets`, **résolution décalée** (voix résolues à des tranches différentes), **interruption** (une seule voix), **retour de pédale** en lecture concurrente conservée (`competing`) | `tests/test_sixfour_resolution.py` |
| L4 | `classify` : cadentielle / de passage / de pédale / arpégiante — preuves et contre-preuves par lecture (`KindEvidence`), retour de pédale bloquant la lecture cadentielle isolée, `UNDETERMINED` quand plusieurs lectures tiennent ou qu'aucune ne tient ; aucune fonction imposée | `tests/test_sixfour_classify.py` |
| L5 | `bass` : `analyze_bass` (doublures de registre, tenues sur plusieurs tranches, interruptions observées sur la ligne), `arpeggio_segments` (même triade exacte, basse sur les membres, figures 6/4 repérées ; segment isolé = contre-cas), `corresponding_lines` (deux lignes à motif identique, correspondance à l'octave) | `tests/test_sixfour_bass.py` |
| L6 | `example` + `python -m anamu.sixfour` : 10 cas contrastés (cadentiel M/m, passage, pédale, arpégienne, décalée, trace de basse, lignes correspondantes, graphies/intervalles écrits, refus motivé), `WalkthroughReport.as_dict/summary/lines`, `noted_line` (lignes notées H07.h), exports `anamu.sixfour` | `tests/test_sixfour_example.py` |

### Reste (non démontré dans ce tour)

- **Blocage dur — corpus et moteur historique absents du workspace** : les
  preuves H07.a–H07.h historiques (273 tranches MIDI, 43 MusicXML, Rameau 3/12/35,
  CM-211, route MusicXML native) portent sur `analysis/` qui n'est pas présent
  (voir `summary_of_existing_project.md`). La confrontation corpus/partition ne
  peut pas être exécutée ici : les cas livrés sont des **comparateurs
  pédagogiques construits**, déclarés comme tels, pas des témoins de répertoire.
- **H07.h partiel** : intervalles écrits, enharmonie et lignes notées livrés ;
  la lecture MusicXML et la concordance MIDI/écrit restent au moteur importé.
- **Hors périmètre du brief** : textures non simultanées et excursions ornées
  (H18/H26), CLI globale et contexte de phrase (H28/H29) — autres chantiers.
- Aucun autre chantier touché ; aucune dépendance à un autre chantier pour ce
  périmètre.

### Signalement à d'autres chantiers

- **C03 (harmonie)** : `anamu.sixfour` fournit la lecture des figures 6/4
  exactes, leur classification et leurs résolutions, purs et sérialisables
  (`as_dict()`), enregistrables dans `OperationRegistry` (C09). Zone dédiée :
  pas de chevauchement avec `anamu.harmony` / `anamu.tonal`.
- **C09** : `walkthrough()` expose `as_dict()` sérialisable pour un parcours
  d'intégration ; `main(["--json"])` code de sortie 0.