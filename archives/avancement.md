# Avancement des chantiers

Plan de reprise bidirectionnelle — neuf chantiers C01–C09.
Références directrices : [goal.md](goal.md), [architecture.md](architecture.md),
[mapping D→C](docs/MAPPING_D_C.md), historique `AVANCEMENT.md` (sujets D01–D13, non renommés).

Conventions : statuts **À faire / En cours / Bloqué / Terminé** ; « — » = non évalué
(pas 0 %) ; un pourcentage n'est porté que par la ligne du chantier concerné, justifié
par le travail restant. Chaque agent met à jour **sa ligne** et **ses modules**.

| # | Chantier | Statut | Avancement | Agent | Notes |
|---|----------|--------|------------|-------|-------|
| 01 | Modèle, représentation et IO (brief livré : **sonorités, fondamentales, renversements et accords incomplets**) | En cours | **85 %** | agent 01 | Voir détail ci-dessous ; `src/anamu/sonority/` + 140 tests unitaires verts ; H01 ; pont `anamu.harmony` (relevé chantier 03 : 80 %, 78 tests unitaires verts). |
| 02 | Savoir, graphe et raisonnement coopératif (brief livré : **fonctions tonales, degrés et contexte de tonalité**) | Terminé | **100 %** | agent 02 | Voir détail ci-dessous ; `src/anamu/tonal/` + 95 tests unitaires verts ; L1–L5 livrés (sens analyse **et** composition) ; branche `chantier/02-...-recovered-a9b7b832`. |
| 03 | Harmonie et polyphonie (brief : **prédominantes, ii/IV, napolitaine, préparation de V**) | En cours | **90 %** | agent C03 | Voir détail ci-dessous ; `src/anamu/harmony/` + 448 tests verts localement (dont 35 tour 2) ; brief couvert (ii/IV/N6/6aug/6/4) ; reste H30/contrepoint (dépendances externes). |
| 04 | Cadences, demi-cadences, arrivées évitées et clôture | en cours | 90% | agent-04 | Domaine `anamu.domains.harmony` livré, 90 tests unitaires verts, ruff clean |
| 04 | Matériau, rythme et architecture musicale | À faire | — | agent C04 | D03/D04/D05/D09/D10 ; réutiliser motifs et rythme. |
| 05 | Dominantes secondaires, tonicisation et cibles locales (H05) | En cours | **80 %** | agent 05 | **L1–L5 livrés** : `src/anamu/tonicization/` (7 modules purs) + **71 tests unitaires verts** + parcours CLI `python -m anamu.tonicization [--json]` sur 7 cas contrastés. Appui ≠ clôture : `closures_established` toujours 0 ; faux positif diatonique jamais revendiqué ; jamais de « modulation » (seulement `installation_candidat`). Reste : confrontation sur œuvres complètes (corpus C07), ponts `harmony`/`tonal` par contrat. |
| 05 | Arrangement, voix et interprétation | À faire | — | agent C05 | D06/D08/D11 ; établir les capacités réelles. |
| 06 | Acoustique, synthèse et production | À faire | — | agent C06 | D07 ; rendu et retour analytique. |
| 06 | Modulation, pivots et confirmations multi-échelles | En cours | **80 %** | agent 06 | H06 ; `src/anamu/tonal/modulation.py` + 46 tests unitaires verts (L1–L4) ; reste confrontation répertoire réel. |
| 07 | Sixte et quarte cadentielle, de passage, de pédale et arpégiante (figures triadiques exactes) | En cours | **80 %** | agent 07 | Brief hérité **H07** ; `src/anamu/sixfour/` + 53 tests unitaires verts localement ; parcours `python -m anamu.sixfour` (10 cas). Voir détail ci-dessous. Blocage : corpus/moteur historique absents du workspace. |
| 07 | Empirique et mémoire | À faire | — | agent C07 | D12 empirique ; disponibilité/droits des corpus. |
| 08 | API et service applicatif (brief livré : **mineur naturel, harmonique, mélodique et inflexions de degrés**) | En cours | **80 %** | agent 08 | Socle C08 API livré sur `main` (précédent) ; **H08** livré ce tour : `src/anamu/minor/` + 64 tests verts — voir détail ci-dessous. |
| 09 | Intégration verticale et clôture (brief livré : **emprunts modaux et échange majeur/mineur** — H09) | En cours | **85 %** | agent 09 | Voir détails ci-dessous : travail C09 antérieur (L1–L6) préservé + brief H09 livré L1–L3 (`analysis/anamu/tonal/borrowing.py`, 35 tests) + surface publique `anamu.tonal` complétée (`EXCHANGE_SOURCES`, `PARALLEL_MODES`, docstring d'emprunt) + parcours d'exemple `--borrowings` livré (`analysis/anamu/tonal/example.py`, 13 tests dont mode emprunts) ; confrontation partition exécutée sur HR-211 (voir détail : `iv` retrouvé sur le Fm exactement extrait, 4 G7 incomplets non résolus) — artefact `docs/preuves/confrontation_emprunts_partition.json`. |
| 10 | Septièmes diminuées, symétrie, note commune et réinterprétation (brief hérité **H10**) | Terminé | **80 %** | agent 10 | Voir détail ci-dessous ; `src/anamu/diminished/` + 73 tests unitaires verts (suite complète 625 verts), `ruff` propre, `python -m anamu.diminished [--json]` ; L1–L7 livrés : quatre lectures symétriques, graphies réelles, note commune/passage, **résolutions différées vers V**, réinterprétation enharmonique, **réalisation SATB** `vii°7→I/i` via `harmony.voices` sans violation dure, équivalence `sonority.symmetric_readings` vérifiée. Reste : confrontation sur MIDI/parts du répertoire (corpus absent de ce worktree), ambiguïté Ger+6 enharmonique, changements de registre. |
| 40 | Interface produit d'analyse : CLI pièce complète et traits doctoraux (`c_mxuzfs45_40`, besoin r_32fc577b) | À faire | — | agent 40 | **Plan seulement — rien de livré.** Analyse d'impact : `analysis/requirements/r_32fc577b-fa04-41c7-9e95-3ecb351195a1.md`. Brief : schéma de traits versionné additif au report.json v1 → assemblage des opérateurs livrés → `anamu-analyze analyse-piece` (JSON + rapport doctoral markdown) → confrontation à des analyses exhaustives publiées → validation sur répertoire réel. Voir section 40 ci-dessous. |
| 41 | Interface produit de génération musicale guidée par prompt — dépend du 40 (`c_mxuzfs45_41`, besoin r_32fc577b) | À faire | — | agent 41 | **Plan seulement — rien de livré.** Dépend de `r32-validation-repertoire-produit` (chantier 40). Brief : prompt → Intent validé (LLM optionnel, sans-LLM préservé, `.env` gitignoré) → inspiration par traits de l'outil 1 → plan/réalisation par le noyau + réanalyse → rendu sonore par instruments + mixage simple → révision humaine des sons obligatoire avant acceptation. Voir section 41 ci-dessous. |

> **Note de coordination (2026-12-19)** : la version riche d'`avancement.md` produite
> par le planificateur a disparu de l'arbre de travail de `main` pendant ce tour
> (suppression en index, non committée). Ce fichier est donc réécrit ici de façon
> complète et additive ; toute réintroduction de la version planificateur doit
> fusionner les deux sans perdre la ligne 09 ni les briefs. `README.md` et `goal.md`
> n'ont **pas** été modifiés (synchronisation planificateur en cours) afin d'éviter
> tout écrasement.


## 01 — Sonorités, fondamentales, renversements et accords incomplets (détail)

**Brief reçu par l'agent 01 :** « 01 - Sonorités, fondamentales, renversements et
accords incomplets », qui correspond au sujet hérité **H01** du tableau
`AVANCEMENT.md` (palier 60 %), suite prioritaire : *unifier les renversements,
basses indépendantes et notes étrangères ; vérifier arpèges et accords sans
fondamentale*. La branche est `chantier/01-sonorites-fondamentales` : le brief est
livré dans la ligne 01 ci-dessus, et aucun autre chantier n'est traité ici.

**Zone :** `src/anamu/sonority/` — module pur (aucun DSP, aucun I/O), réutilisable
par l'analyse et par la composition. Tests : `tests/test_sonority_models.py`,
`tests/test_sonority_incomplete.py`, `tests/test_sonority_reading.py`.
Exécution locale uniquement : `python3.12 -m pytest` (aucun workflow, aucune PR).

### Lots

| Lot | Contenu | Preuve |
| --- | --- | --- |
| L1 | `sonority.models` : `Sonority` (touches MIDI enregistrées, basse, doublures, étalement), `Attack` (attaque + couche) ; `sonority.qualities` : vocabulaire orienté voicing — **coquille** (fondamentale + tierce [+ septième]), **quinte omisable**, extensions ; 12 qualités (triades + septièmes + sixtes + majeur/mineur septième) | `tests/test_sonority_models.py` |
| L2 | `sonority.fundamental` : candidats fondamentale + qualité avec score, manques explicites (`missing_core`, `missing_shell`, `extras`), `rootless_candidates` (accords sans fondamentale déclarée), `shell_candidates` (coquilles), `symmetric_readings` (diminuée → 4 fondamentales, augmentée → 3) ; ambiguité exposée, jamais tranchée en silence | `tests/test_sonority_incomplete.py` |
| L3 | `sonority.inversion` : figures exactes (fondamentale, 6, 6/4, 7, 6/5, 4/3, 4/2), membre porté par la basse, **basse indépendante** (hors noyau → aucune figure fabriquée), extensions ne changeant pas la figure ; `sonority.incomplete` : constats `complet` / `coquille` / `sans fondamentale` / `quinte seule`, noms lisibles des membres absents | `tests/test_sonority_incomplete.py` |
| L4 | `sonority.reading` : `lire` (lecture unifiée fondamentale + renversement + incompletude + notes étrangères candidates), `lire_avec_alternatives` (ambiguité), `group_arpeggio` / `lire_arpege` (agrégation d'attaques non simultanées, écart maximal) ; une seule sonorité sert aux quatre constats | `tests/test_sonority_reading.py` |
| L5 | `sonority.example` + `python -m anamu.sonority` : parcours exécutable sur 10 cas contrastés (complet, coquille, sans fondamentale, 6, 6/4, basse indépendante, note étrangère, quinte seule, diminuée symétrique) + 2 arpèges ; rapport `CaseReport` sérialisable, compteurs `summary()` | `tests/test_sonority_example.py` |
| L6 | `sonority.bridge` : conversion vers `anamu.harmony` (`Chord`, `RomanChord`) avec **déclaration des pertes** (minmaj7, sixtes, sans fondamentale, basse indépendante, incomplet) ; pont C03 sans duplication de vocabulaire | `tests/test_sonority_bridge.py` |
| L7 | `sonority.sequence` : `analyze_sequence` (mouvements de basse, figures, complétude, pédale, basse indépendante, notes étrangères récurrentes), `inversion_chain`, `bass_line` ; unifie renversements/basses/notes à l'échelle d'une progression | `tests/test_sonority_sequence.py` |
| L8 | `sonority.voicing` : `voicing_geometry` (étalement, intervalles adjacents, registres, doublures, multiplicité), `register_name`, `spread_ratio`, `register_distribution` ; voicing serré/étalé, croisement de doublure | `tests/test_sonority_voicing.py` |
| L9 | `sonority.report` : `build_report` (rapport unifié lecture + séquence + géométrie), `SonorityReport` / `UnifiedReport` sérialisables, `python -m anamu.sonority.report_main` ; compteurs de familles (complets, coquilles, sans fondamentale, basses indépendantes, renversements, notes étrangères) | `tests/test_sonority_report.py` |
| L10 | `sonority.voice_leading` : `voice_leading` (tons communs, mouvements conjoints/disjoints, appariement glouton), `sequence_voice_leading` ; **parallèles de quintes (7) et d'octaves (12)** détectées par intervalle entre voix + direction commune | `tests/test_sonority_voice_leading.py` |

### Reste

- Confrontation aux partitions de référence du répertoire historique (Bach, jazz)
  — hors périmètre de ce tour, nécessite les corpus de D07/C07.
- Extension aux voicings à quatre voix réparties et à la conduite de voix (lien C03).
- **Suite prioritaire H01 couverte** : renversements unifiés, basses indépendantes
  déclarées, notes étrangères candidates, arpèges agrégeés, accords sans fondamentale
  vérifiés (déclarés, jamais fabriqués) — les quatre points de la suite historique sont
  traités dans un seul mécanisme de lecture, étendu aux séquences et à la géométrie de
  voicing.
- Extension aux voicings à quatre voix réparties et aux conduite de voix (lien C03)
  — coordonné avec le chantier 03 (Harmonie et polyphonie).
- Aucun blocage dur ; aucune dépendance à un autre chantier pour ce périmètre.

### Signalement à d'autres chantiers

- **C03 (Harmonie et polyphonie)** : `anamu.sonority` fournit la lecture verticale
  (fondamentale, renversement, complétude) consommable par `anamu.harmony` ; pas de
  chevauchement de zone (`sonority/` vs `harmony/`), passerelle par contrat si besoin.
- **C01 (Modèle, représentation)** : les identités d'événements restent chez C01 ;
  `sonority.Attack` porte une `layer` simple (provenance), à enrichir par le modèle C01.

## 02 — Fonctions tonales, degrés et contexte de tonalité (détail)

**Brief reçu par l'agent 02 :** « 02 — Fonctions tonales, degrés et contexte de tonalité »,
qui correspond au sujet hérité **H02** du tableau `AVANCEMENT.md` (palier 60 %), suite
prioritaire : *hiérarchiser plusieurs centres et fonctions concurrents au fil d'une
œuvre complète, sans chiffrage prématuré*. La branche s'appelle
`chantier/02-savoir-graphe-et-raisonnement-co` (libellé C02 de l'architecture) : les
deux libellés désignent la même ligne 02 ci-dessus ; c'est le **brief** qui est livré,
et aucun autre chantier n'est traité ici.

**Zone :** `src/anamu/tonal/` — module pur (aucun DSP, aucun I/O), réutilisable par
l'analyse et par la composition, conformément à « une seule connaissance musicale,
deux usages ». Tests : `tests/test_tonal_pitch.py`, `test_tonal_degrees.py`,
`test_tonal_chords.py`, `test_tonal_function.py`, `test_tonal_context.py`,
`test_tonal_journey.py`, `test_tonal_example.py`, `test_tonal_api.py` — **90 tests
unitaires verts** localement. Exécution locale uniquement : `python3.12 -m pytest`
(aucun workflow, aucune PR). Parcours exécutable : `python -m anamu.tonal`
(`--json` pour le rapport sérialisable).

### Lots — tous livrés

| Lot | Contenu | Preuve |
| --- | --- | --- |
| L1 | `tonal.pitch` : graphie exacte (lettre + altération), classes dérivées, enharmonie, distances ; `tonal.degrees` : 9 modes, collections orthographiées (7 lettres consécutives), degrés, altérations relatives au majeur, empilement diatonique → qualité | `tests/test_tonal_pitch.py`, `tests/test_tonal_degrees.py` |
| L2 | `tonal.chords` : symboles (`Cmaj7`, `G7/B`, `F#m7b5`, `Bb°7`, `Csus4`), basses et renversements ; `tonal.function` : chiffres romains (`bVI`, `vii°6`, `V4/3`, `V/V`, `V7/ii`), fonctions T/S/D, lectures d'accord **par centre** avec états `observed` / `quality_mismatch` / `tonicization_candidate` / `no_matching_observation` (aucun degré fabriqué hors collection) | `tests/test_tonal_chords.py`, `tests/test_tonal_function.py` |
| L3 | `tonal.context` : centres candidats pondérés, hiérarchie multi-centres, régions et pivots au fil d'une œuvre, états `unknown` / `no_data` / `inconclusive` / `supported` ; `analyze_chords` (séquence), `analyze_work` (fenêtres glissantes, régions, pivots observés seulement), `is_cadence` (cadrage étroit, pas de V–I fabriqué), pas de chiffrage prématuré en cas d'égalité | `tests/test_tonal_context.py` |
| L4a | `tonal.journey` : `analyze_journey` / `describe_journey` — parcours narratif trame par trame (lectures concurrentes, fonction du centre régional, drapeaux `cadence`/`pivot`), `JourneyReport` sérialisable (`as_dict`, `lines`, `summary`), `RegionTransition` (pivot observé ou `no_pivot_observed`), helper `cadence_credits` public dans `tonal.function` (partagé avec `tonal.context`) | `tests/test_tonal_journey.py` |
| L4b | Exemple de parcours complet et API publique : `tonal.example` (`walkthrough`, `render`, `WORK_PROGRESSION` ternaire do→sol→do) + point d'entrée `python -m anamu.tonal` (`--json`) ; libellés de dominantes secondaires (`V7/V`, `V7/bVII`, `V7/i`), marqueurs `sus2`/`sus4`, degré 1 prioritaire sur la spéculation de dominante secondaire (tierce de Picardie) ; exports `anamu.tonal` complets et testés | `tests/test_tonal_example.py`, `tests/test_tonal_api.py` |
| L4c | Clôture : parcours exécutable déterministe, états indécis explicites (trames sans centre de région, pivots absents déclarés `no_pivot_observed`), hiérarchie sans écrasement des centres concurrents, 90 tests verts | `python -m anamu.tonal`, `python3.12 -m pytest` |
| L5 | **Sens composition** : `realize_roman` (chiffre romain → `Chord` orthographié, altérations et figures/renversements compris, dominantes secondaires mesurées depuis leur cible) + **correction** `RomanChord.root_pc`/`roman_pcs` pour `V/V`, `V7/ii` (la cible sert de tonique temporaire) ; aller-retour `read_chord` ↔ `realize_roman` testé | `tests/test_tonal_function.py` |

### Reste

- **Aucun lot bloquant** : L1–L5 sont livrés sur la branche courante (95 tests
  unitaires verts ; aucun test fonctionnel, aucune CI, aucune PR).
- **Extensions identifiées, non commencées** (hors périmètre bloquant du brief) :
  `Chord.transposed` (transposition de progression), profil de fonctions par région
  dans `journey` — à prendre par un tour ultérieur si besoin.
- **Hors périmètre du brief** (à prendre par d'autres chantiers si besoin) :
  - graphe de dépendances de raisonnement et arbitrage multi-agents (C02 élargi) ;
  - opérations réelles enregistrées dans `OperationRegistry` (attendu de C03/C04) ;
  - analyse au-delà du cadre tonal conventionnel (C04, systèmes non strictement tonals).
- Aucun blocage dur ; aucune dépendance à un autre chantier pour ce périmètre.

### Diagnostic du blocage git (tour reçu en échec)

- **Symptôme** : « Conflit Git préexistant dans le worktree : avancement.md — fichiers
  et index préservés ». `avancement.md` est le fichier partagé que chaque agent édite
  (une ligne + une section par chantier) : les branches se le disputent à la fusion.
- **État vérifié à la reprise** : worktree propre, aucun marqueur de conflit, index
  sans entrées non fusionnées, pas de `MERGE_HEAD`. La récupération a créé la branche
  `chantier/02-fonctions-tonales-degr-s-et-cont-recovered-a9b7b832` à la pointe de
  `main` (`da4cbd1e`). **Tout le travail L1–L4 est préservé** (historique + arbre) ;
  aucune livraison n'a été refaite.
- **Prévention** : mises à jour d'`avancement.md` strictement **chirurgicales**
  (ligne 02 + section 02 uniquement), sans réécriture du fichier partagé.

### Notes de production (2026-12-19)

- Travail intégré directement sur `main` avec `[skip ci]` (lots L1–L4) ; la branche
  `chantier/02-savoir-graphe-et-raisonnement-co` a servi pour L1–L3 puis fusion
  fast-forward sur `main`.
- Deux exécutions ont produit en parallèle des lots complémentaires du même chantier
  (`tonal.journey` d'un côté, `tonal.example` + API publique de l'autre) dans le même
  workspace ; les deux ont été intégrés, dédupliqués au niveau des exports, et le
  dépôt est vert au moment de la clôture.

## 03 — Prédominantes, ii/IV, napolitaine, préparation de V (détail)

**Brief reçu par l'agent 03 :** « 03 - Prédominantes, ii/IV, napolitaine, préparation
de V », sujet hérité **D01** (harmonie : relations, évaluateurs, réalisations) avec
**D02** (conduite des voix) pour la partie réalisation. La branche est
`chantier/03-harmonie-et-polyphonie` : le brief est livré dans la ligne 03 ci-dessus,
et aucun autre chantier n'est traité ici.

**Zone :** `src/anamu/harmony/` — module pur (aucun DSP, aucun I/O), consommable par
l'analyse et par la construction (« une seule relation, deux usages »). Tests :
`tests/test_harmony_pitch.py`, `test_harmony_chords.py`, `test_harmony_functions.py`,
`test_harmony_progression.py`, `test_harmony_voices.py`, `test_harmony_harmonize.py` —
**153 tests unitaires verts** localement ; suite complète du dépôt : 413 verts.
Exécution locale uniquement : `python3.12 -m pytest` (aucun workflow, aucune PR).

### Lots — tous livrés

| Lot | Contenu | Preuve |
| --- | --- | --- |
| L1 | `harmony.pitch` : classes de hauteur, tonalités (`Key` avec orthographe de la tonique conservée), degrés 1–7, orthographe par degré et par classe (`prefer=sharp/flat`) ; `harmony.chords` : `Chord` / `RomanChord`, vocabulaire chromatique documenté (dont bII, bVI, bIII), réalisation (`realize`), étiquetage (`label`, `parse_roman` à casse significative : capitale = tierce majeure, minuscule = tierce mineure, `vii` = diminué), reconnaissance (`recognize`) avec **ambiguité déclarée** | `tests/test_harmony_pitch.py`, `tests/test_harmony_chords.py` |
| L2 | `harmony.functions` : lectures tonique / pré-dominante / dominante / indéterminée par degré (les emprunts gardent leur fonction), dominantes secondaires = dominante, `is_neapolitan` (triade majeure sur bII ; `bII7` exclue — sixte augmentée), `is_cadential_64`, `describes_dominant`, `predominant_candidates` (ii/ii6/IV/IV6/iv/iv6/bII6 + septièmes) | `tests/test_harmony_functions.py` |
| L3 | `harmony.progression` : `classify_motion` (préparé / non préparé, chaînes de dominantes, plagal, trompée), `cadence_at` (authentique avec candidat parfait, trompée, plagale, demi-cadence **fin de suite seulement**, phrygienne iv6–V), `analyze` (mouvements + cadences + lecture terminale **ii–V–I littéral / substitué (IV, N6) / indéterminé**, signalement des V non préparées) ; `prepare_v` (propositions de préparation de V, du plus courant au plus marqué, `only`/`seventh`/`neapolitan`) | `tests/test_harmony_progression.py` |
| L4 | `harmony.voices` : `Voicing` SATB (numéros MIDI), `voicings_for` (renversement respecté, couverture des degrés, pas de croisement, espacement, ordre stable, `soprano` verrouillable) ; `check_voice_leading` — **violations dures** (quintes/octaves parallèles, sensible non résolue en voix supérieure, croisement) et **avertissements de convention** (sensible doublée, sensible descendue à la 5e en voix intérieure = liberté d'usage, napolitaine dont la tierce n'est pas doublée, b2 résolue hors sensible/2e) ; `realize_pair` (ii–V, IV–V, N6–V, V–i sans violation dure) | `tests/test_harmony_voices.py` |
| L5 | `harmony.harmonize` : `harmonize_soprano` (voix supérieure **verrouillée**, voix intérieures choisies, mêmes évaluateurs que L3/L4, tuple vide si impossible — jamais de résultat partiel présenté comme complet) ; `cadence_proposals` (patrons ii/IV/N6 → V → I en majeur, ii°/ii°6/iv/iv6/N6 → V → i en mineur) ; contre-cas testé : ut5–sol4–ut5 sur V/I fondamentales = octaves parallèles externes, aucune réalisation | `tests/test_harmony_harmonize.py` |

### Tour 2 — sixtes augmentées, accord d'attente, exécutable (tous livrés)

**Brief reçu :** même brief (« 03 — Prédominantes, ii/IV, napolitaine, préparation
de V »), approfondissement chromatique. Branche `chantier/03-harmonie-et-polyphonie`
(commits `[skip ci]` sur la branche, **aucune fusion** — l'orchestrateur intègre).
Suite de 448 tests unitaires verts localement.

| Lot | Contenu | Preuve |
| --- | --- | --- |
| L6 | `chords`/`functions` : **sixtes augmentées** `Quality.ITA6/GER6/FRA6` — fondamentale = 6e degré (b6 en majeur, 6 en mineur), intervalles (0,4,10)/(0,4,7,10)/(0,4,6,10) ; parse `It+6`/`Ger+6`/`Fr+6` (+ `It6`, `ger6`), libellé stable, `realize` (Ab-C-F# en do, F-A-D# en la), `label` depuis l'accord, reconnaissance **ambiguë** (Ger+6 = enharmonie V7) ; `function_of` → pré-dominante, `is_augmented_sixth`, `predominant_candidates(aug6=True)` | `tests/test_harmony_chords.py`, `tests/test_harmony_functions.py` |
| L7 | `progression` : `MotionKind.CADENTIAL_PREPARATION` (I6/4 → V, résolution 6→5 / 4→3), notes `NOTE_AUG6_RESOLUTION` / `NOTE_CADENTIAL_64`, résolution de 6aug sur I signalée, `_terminal_sequence` accepte l'accord d'attente (I6/4-V-I = substitué), `prepare_v(aug6=True)` (It/Fr/Ger après N6, rôles et conduite documentés) | `tests/test_harmony_progression.py` |
| L8 | `voices` : **résolution caractéristique 6aug → V/I6/4** en violations dures (b6→5 et #4→5 obligatoires, `realize_pair` It/Fr/Ger strict), doublure de 1̂ de l'italienne (avertissement), **saut d'octave** averti (conduite), paires manuelles positives/négatives | `tests/test_harmony_voices.py` |
| L9 | `harmonize` : patrons `It+6/Fr+6/Ger+6 → V → I` et `I6/4 → V → I` (majeur + mineur), `limit` **par patron** (les patrons suivants ne sont plus évincés) | `tests/test_harmony_harmonize.py` |
| L10 | `harmony.example` + `python -m anamu.harmony [--json]` : parcours déterministe (6 progressions analysées, 8 options de préparation, mélodie fa#4-sol4-mi4 harmonisée), `WalkthroughReport.to_dict()/summary()`, rendu stable | `tests/test_harmony_example.py` |

### Reste (au sein de D01/D02, hors brief de ce tour)

- **Reprise H30** : l'évaluateur harmonique historique (`harmonic_intent.py`, chemin
  `engine.py`) n'est pas présent dans ce workspace (voir `summary_of_existing_project.md`
  et le blocage moteur de C09) — la confrontation du candidat à H30 telle que décrite
  par architecture.md (amorçage J1) ne peut pas être démontrée ici. À reprendre dès
  l'import du moteur.
- **Contrepoint / polyphonie au-delà de la paire** : indépendance des voix, imitation,
  dissonances non harmoniques (appoggiatures, broderies) — `voices.py` couvre la
  conduite sur une paire d'accords, pas les textures contrapuntiques documentées en D02.
- **Extension chromatique et jazz** : substitutions étendues (tritonique, emblèmes),
  dominantes secondaires en préparation ; le vocabulaire chromatique les accepte
  (`CHROMATIC_VOCAB`) — les sixtes augmentées (famille du brief) sont **livrées**
  en tour 2 ; reste les substitutions de triton et emblèmes jazz.
- **Accord d'attente comme non-chord tones** : la figure 6/4 est traitée en accords
  (voix de soprano sur les tons d'accord) ; les suspensions 6-5 / 4-3 avec non-chord
  tones au soprano relèvent du contrepoint (voir reste D02).
- **Conflit harmonie / voix** : arbitrage conditionnel (une tessiture ou un verrou
  bloquant une réalisation) — attend C05 pour les contraintes d'instrumentation.
- **Enregistrement `OperationRegistry`** (C09/J1) : les opérations de ce module ne sont
  pas encore publiées dans le registre d'intégration.

### Signalement à d'autres chantiers

- **C01 (sonorités)** : `anamu.sonority.bridge` convertit déjà vers `anamu.harmony`
  (`Chord`, `RomanChord`) — compatible avec L1/L2 livrés ici ; toute extension de
  `Quality` devra être proposée par contrat, pas par import privé.
- **C02 (tonal)** : frontière tenue sans duplication de zone — `anamu.tonal` porte les
  **lectures par centre** (centres concurrents, régions) ; `anamu.harmony` porte la
  **construction et l'évaluation fonctionnelle** (préparation de V, conduite). Les
  deux expriment des fonctions T/S/D ; une conversion reste à faire par contrat si
  C02/C09 en ont besoin.
- **C09** : `analyze`, `harmonize_soprano` et `realize_pair` sont purs et sérialisables
  (`to_dict`) — enregistrables tels quels dans `OperationRegistry` pour J1.

## 08 — Mineur naturel, harmonique, mélodique et inflexions de degrés (détail)

**Brief reçu par l'agent 08 :** « 08 — Mineur naturel, harmonique, mélodique et
inflexions de degrés », qui correspond au sujet hérité **H08** du tableau
`AVANCEMENT.md` historique (palier 60 %), suite prioritaire : *valider le VI haussé
distinctif et suivre les degrés variables dans les lignes ascendantes et descendantes*.
La branche `chantier/08-mineur-naturel` porte le livrable ; le libellé C08 de la
ligne 08 (API et service applicatif) reste celui de l'architecture, les deux libellés
désignant la même ligne — c'est le **brief** H08 qui est livré ici.

**Zone :** `src/anamu/minor/` — module pur (aucun DSP, aucun I/O), indépendant des
autres chantiers (pas d'import privé de `anamu.tonal` ni `anamu.harmony`). Tests :
`tests/test_minor_collections.py`, `test_minor_inflections.py`, `test_minor_lines.py`,
`test_minor_evidence.py`, `test_minor_example.py` — **64 tests unitaires verts**
localement (373 au dépôt entier). Exécution locale uniquement : `python3.12 -m pytest`
(aucun workflow, aucune PR). Parcours exécutable : `python -m anamu.minor`
(`--json` pour le rapport sérialisable).

### Lots — tous livrés

| Lot | Contenu | Preuve |
| --- | --- | --- |
| L1 | `minor.collections` : les trois formes du mineur (naturel, harmonique, mélodique ascendant, mélodique descendant), **degrés variables 6 et 7** avec inflexions `raised`/`lowered`, orthographe exacte (7 lettres consécutives depuis la tonique), formes par état de degrés variables, degré par graphie (aucun degré fabriqué hors collection) | `tests/test_minor_collections.py` |
| L2 | `minor.inflections` : observations d'inflexion (`DegreeInflection`, `InflectionObservation`), **sixte haussée** (intervalle 9) et **sensible haussée** (intervalle 11) nommées, signatures par forme (seconde augmentée b6–7 du harmonique), formes explicatives par inflexion, classification d'une hauteur en degré variable | `tests/test_minor_inflections.py` |
| L3 | `minor.lines` : suivi **note à note** des degrés variables dans les lignes — direction par pas (ascendante/descendante/répétition), segmentation par direction, convention classique du mélodique (montée → 6+7 haussés, descente → b7+b6) avec états `follows_classical_convention` / `diverges_from_classical_convention` / `no_variable_degrees`, divergences **nommées sans correction**, formes par segment et pour l'ensemble | `tests/test_minor_lines.py` |
| L4 | `minor.evidence` : **validation du VI haussé distinctif** — preuve mineure (b3), contexte de septième **par segment de direction** (les septièmes des autres segments ne contaminent pas la sixte), verdicts `distinctive_melodic_minor` / `compatible_with_dorian` / `compatible_with_major_degree_sixth` / `ambiguous_multiple_explanations` / `raised_sixth_not_observed`, explications concurrentes conservées (dorien, degré 6 du majeur, septième non observée) | `tests/test_minor_evidence.py` |
| L5 | `minor.example` : parcours d'exemple complet (`python -m anamu.minor`, `--json`) — collections orthographiées, ligne mélodique classique montée+descente, ligne naturelle et ligne dorienne en comparaison, validation du VI haussé et rapports sérialisables | `tests/test_minor_example.py` |

### Reste

- **Suite prioritaire historique traitée** : le VI haussé est validé (distinctif vs
  dorien vs degré 6 du majeur, contexte de septième par segment) et les degrés
  variables sont suivis note à note dans les lignes ascendantes et descendantes,
  avec la convention classique du mélodique nommée et les divergences nommées.
- **Limites explicites** (non démontrées dans ce tour) :
  - aucune confrontation au corpus MIDI/MusicXML historique (`docs/courses/`) —
    les fichiers ne sont pas présents dans ce workspace ; la validation est
    vérifiée sur des lignes de test contrastées, pas sur répertoire ;
  - direction sans octave : l'intervalle le plus court est utilisé, le triton est
    rapporté ascendant (limite documentée) ;
  - contexte harmonique et par accords non couvert (lignes mélodiques seules) ;
  - styles autres que la convention classique (mélodique ascendant dans les deux
    sens en jazz, emprunts, inflexions chromatiques) : observables mais non
    classifiés stylistiquement ;
  - perception, exécution et notation : hors périmètre H08.
- **Hors périmètre du brief** (autres chantiers si besoin) :
  - intégration aux détecteurs historiques (`minor_context.py`, `tonal_mode_relations.py`
    de l'arbre amont) — adaptation C09 ;
  - enregistrement comme opération dans `OperationRegistry` (C02/C03) ;
  - analyse harmonique des collections mineures par accords (C03).
- Aucun blocage dur ; aucune dépendance à un autre chantier pour ce périmètre.

## 09 — Intégration verticale et clôture (détail)

**Zone** : intégration transversale, adaptation du moteur historique, parcours de bout
en bout, preuves communes, documents de pilotage partagés.
Pas de savoir musical propre : les domaines restent chez C01–C07, le contrat externe
chez C08.

### Fait (lots intégrés sur `main`)

92 tests unitaires verts localement (`python3.12 -m pytest`), aucun test fonctionnel, aucun workflow CI déclenché, pas de PR.

| Lot | Contenu | Preuve |
| --- | --- | --- |
| L1 | Documents de pilotage : `docs/MAPPING_D_C.md` (mapping D01–D13 → C01–C09, G01–G11 → propriétaire, jalons J1–J5, frontières), `avancement.md` remis à jour avec les neuf chantiers | lecture, cohérence avec architecture.md |
| L2 | Contrat d'intégration des opérations de domaine : `anamu.integration.ports` (`OperationContext`, `OperationSpec`, `OperationRegistry`) — enregistrement/remplacement, découverte domaine/capacité, exécution bornée par budget (troncature `max_results`, `max_duration_ms`), erreurs système converties en `RunResult`, catalogue public `describe()` ; adaptateurs de parcours `anamu.integration.operations` marqués `placeholder=True` | `tests/test_integration_ports.py` |
| L3 | Import/export historique : `anamu.integration.adaptateurs` — conversion des événements legacy vers `MusicalDocument` en fractions exactes, **pertes déclarées** (canal MIDI jamais converti en voix, tempo/mesure renvoyé à TimeMap, champs inconnus, identité absente dérivée), rejets d'entrées invalides, export inverse, rapport `RapportConversion` serialisable | `tests/test_integration_adaptateurs.py` |
| L4 | Parcours vertical J1 : `anamu.integration.parcours.ParcoursVertical` — création projet/révision, édition append-only par commandes C08 (intent, contrainte, verrou, patch), contrôle de concurrence optimiste (`RevisionConflict` sans rebasement), exécution via registre avec idempotence C08, adoption **re-vérifiant verrouillages + base de proposition**, rejet tracé, trace `Etape` examinable | `tests/test_integration_parcours.py` |
| L5 | Preuves communes : `anamu.integration.preuves` — préservation des identités, respect des verrouillages, comparaison d'horloges cible par cible, pertes déclarées (détection des pertes silencieuses), reproductibilité, contre-cas (document absent, voix non inférée, cadre non tonal, verrou actif), couverture G01–G11 en statuts `demontré / partiel / non démontré / bloqué`, rapport `RapportPreuves` sérialisable | `tests/test_integration_preuves.py` |
| L6 | Scénario intégrateur exécutable : `python -m anamu.integration.runner` — parcours J1 complet (import → projet → intention → verrouillage → observation → proposition → adoption → contre-cas → rapport), artefact versionné `docs/preuves/c09_parcours_j1.json`, code de sortie 0/1 | `tests/test_integration_scenario.py` |

### Lots restants

Aucun lot n'est resté au plan dans ce tour : **L1 à L6 sont livrés** (92 tests unitaires
verts localement). Ce qui suit n'est pas un lot retardé par manque de temps, mais des
dépendances vers d'autres chantiers ou un blocage documenté.

### Reste (non démontré dans ce tour)

- **Blocage dur — moteur historique absent du dépôt** : `engine.py`, `detectors.py`,
  `cli.py`, `analysis/` et `analysis/validation/` décrits dans architecture.md ne sont
  pas présents dans ce workspace (voir `summary_of_existing_project.md`). L'adaptation
  littérale du moteur historique et la compatibilité CLI ne peuvent donc pas être
  démontrées ici : le contrat d'adaptation prévu (`adaptateurs.py`) cible le **format
  d'événements legacy** décrit par architecture.md, pas le code absent. À reprendre
  dès que le moteur est importé.
- **Domaines non enregistrés** : aucune opération C01–C07 n'est encore enregistrée
  dans le registre ; le parcours s'exécutera avec des adaptateurs de parcours marqués
  `placeholder=True` (pas de savoir musical, usage contractuel uniquement). Le remplacement
  par les opérations réelles de C03/C04/C05 est la condition de J1 complet.
- **Rendu audio et voix** (G08) : non démontré ici — dépend de C05/C06.
- **Corpus empirique** (G06) : hors périmètre C09, aucun résultat Billboard revendiqué.
- **REST et client externe** (G09) : à consommer via la façade Python de C08 ; l'exemple
  HTTP reste à livrer par C08.
- **Harmonisation documentaire** : `README.md` et `goal.md` sont synchronisés par le
  planificateur (état `main` en cours de synchronisation) — non modifiés ici pour
  éviter l'écrasement ; `AGENTS.md`, `DEFINITION_OF_DONE.md` et `AVANCEMENT.md`
  (historique D01–D13) suivis tels quels, sans renommage.

### Signalement à d'autres chantiers

- **C08 — bug de codec** : `application/model._thaw_json` devine dictionnaire/liste
  sur la forme figée et confond une liste de deux paires avec un dictionnaire de
  deux entrées (ex. `ops` de patch contenant des opérations à deux champs, ou
  `[[0,1],[1,2]]`). Reproduit dans `tests/test_integration_parcours.py`.
  C09 n'a **pas** modifié `application/` : le parcours utilise un dégel local
  corrigé (`anamu.integration.parcours._degele`). Correction attendue chez C08.

### Dépendances vers d'autres chantiers

- C08 : façade d'application (cas d'usage, session, transaction) et example HTTP — **attendu**.
- C01 : objets modèle partagés au-delà du document JSON générique — **attendu**.
- C02/C03 : opérations réelles enregistrées dans `OperationRegistry` — **attendu**.
- C05/C06 : performance et rendu audio pour J3/G08 — **attendu**.
- C07 : données autorisées pour G06 — **hors périmètre C09**.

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

## Briefs

### 01 - Implémentation principale

Continuer le projet, qui est avancé. On veut couvrir les chantiers bien définis


### 06 - Modulation, pivots et confirmations multi-échelles

Brief livré : sujet hérité **H06** (`AVANCEMENT.md`, D01). Branche `chantier/06`,
lots L1–L4 committés avec `[skip ci]`, exécution locale uniquement
(`python3 -m pytest`, 162 tests verts au total).

- **L1** `analyze_pivot` : lectures doubles à la jonction (Am7 = vi7/ii7),
  typage `common_chord` / `partial_pivot` / `applied_dominant` / `abrupt_entry`.
- **L2** `analyze_junction` : imbrication, jonction chromatique, juxtaposition
  aux frontières de régions ; `align_form_boundaries` sur forme déclarée.
- **L3** `confirm_center` : confirmations multi-échelles (trame, fenêtre à
  appuis répétés, cadence, région, œuvre) — cas sol/ré♭ couvert.
- **L4** `analyze_modulation` + `example_report` : rapport intégré (3 jonctions
  typées, 15 comparaisons de centres, confirmations C/G/Db/Ab).

**Reste (H06.f, 0 %)** : confrontation à la partition et au répertoire réel —
aucun corpus disponible dans le repo ; coordonnées possibles avec H35
(classement des trois types d'installation) et H12 (jonctions enharmoniques).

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

## 09 (brief H09) — Emprunts modaux et échange majeur/mineur (détail)

**Brief reçu par l'agent 09 :** « 09 — Emprunts modaux et échange majeur/mineur »,
qui correspond au sujet hérité **H09** du tableau `AVANCEMENT.md` amont (palier
60 % : *Fm et A♭ en contexte candidat de do majeur*), suite prioritaire :
*« Élargir aux autres degrés empruntés et distinguer inflexion, appliquée,
emprunt et modulation avec partition. »* La branche s'appelle
`chantier/09-int-gration-verticale-et-cl-ture` (libellé C09 de l'architecture) :
les deux libellés désignent la même ligne 09 ci-dessus ; c'est le **brief** qui
est livré ici, et aucun autre chantier n'est traité. Le travail C09 antérieur
(L1–L6, intégration verticale) est **préservé** dans sa section ci-dessus.

**Zone :** `analysis/anamu/tonal/borrowing.py` — module pur (aucun DSP, aucun I/O),
construit sur `tonal.degrees` / `tonal.function` / `tonal.chords` du brief 02 ;
une seule connaissance musicale, deux usages (analyse et composition). Tests :
`tests/test_tonal_borrowing.py`, `tests/test_tonal_api.py`, `tests/test_tonal_example.py`. Exécution locale uniquement :
`PYTHONPATH=analysis python3.12 -m pytest` (aucun workflow, aucune PR, commits `[skip ci]` sur la
branche puis merge `main`).

Surface publique complétée : `EXCHANGE_SOURCES` et `PARALLEL_MODES` importés
dans `anamu.tonal` (mêmes objets que `borrowing`), ajoutés à `tonal.__all__`
sans doublon ; docstring d'entrée listant `analyze_borrowings`,
`classify_chord`, `exchange_catalog`. Aucune modification de `borrowing.py`.

### Lots

| Lot | Contenu | Preuve |
| --- | --- | --- |
| L3 | `borrowing.analyze_borrowings` : analyse d'une progression complète — centre **déclaré ou inféré** (`analyze_chords`, aucun centre imposé si indécis), classification trame par trame avec voisins, régions étrangères via `analyze_work` (modulation seulement si région observée), `BorrowingReport` sérialisable (`as_dict`, `lines`, `summary`, effectifs par phénomène) ; contre-cas : progression strictement diatonique sans emprunt fabriqué, `G7`/`bVI` en do mineur non comptés comme emprunts, contexte indécis → `undetermined` | `tests/test_tonal_borrowing.py` |
| L2 | `borrowing.classify_chord` : lectures **concurrentes** d'un accord pour un centre — diatonique (variantes du mineur H08 distinguées), **emprunt** (catalogue L1), **appliquée** (V/x et vii°/x, `supported` seulement si arrivée observée sur la cible, jamais de nouveau centre installé), **inflexion** (fondamentale diatonique, une seule hauteur altérée), **modulation** (seulement si région étrangère observée par l'appelant), **indéterminé** sinon ; états `supported` / `candidate` / `inconclusive` + preuves explicites ; `ChordPhenomena` avec priorité stricte et lectures concurrentes conservées | `tests/test_tonal_borrowing.py` |
| L1 | `borrowing.exchange_catalog` : catalogue des degrés empruntés d'un centre (tonique + mode) — échange majeur/mineur (ionien ↔ éolien, famille `major_minor`) et emprunts modaux (dorien, phrygien, mixolydien, lydien, famille `modal`) ; une entrée par identité (degré, altération, qualité triadique ou de septième) ; `home_variant_modes` / `is_home_explained` : les degrés variables du mineur (naturel, harmonique, mélodique — H08) **ne sont jamais** des emprunts (`G7` en do mineur reste diatonique du mineur harmonique) ; couverture des degrés déjà attestés (`iv` = Fm, `bVI` = A♭) **et** des autres degrés empruntés (`i`, `ii°`, `iiø7`, `bIII`, `v`, `bVII`, `bII` napolitaine, ...) | `tests/test_tonal_borrowing.py` |

### Reste

- Parcours d'exemple exécutable (`python -m anamu.tonal` étendu ou script dédié)
  et export complet dans la surface publique — export complété (`EXCHANGE_SOURCES`,
  `PARALLEL_MODES` dans `tonal.__all__`, docstring d'emprunt) ; parcours d'exemple
  livré (voir détail ci-dessous).
- Confrontation « avec partition » exécutée (bornée) : partition MusicXML
  HR-211 (`partition-une-note-change-iv-majeur-mineur.musicxml`) lue par le
  lecteur consolidé `witness_musicxml`, événements passés par `import_legacy`
  puis le pont `document_to_tonal_chords`, centre do majeur déclaré :
  12 accords extraits exactement, `Fm` de la mesure 15 retrouvé `iv`
  borrowing `supported` comme sur les symboles ; les 4 attaques `G7`
  incomplètes ({5,7,11}, sans correspondance exacte) restent non résolues
  dans l'artefact, sans emprunt fabriqué. Artefact versionné :
  `docs/preuves/confrontation_emprunts_partition.json`, rejeu vérifié par
  le test de cohérence `test_confrontation_partition_emprunts_artefact_coherent`
  (`analysis/tests/test_tonal_borrowing.py`).
- Parcours d'exemple exécutable livré : `python -m anamu.tonal --borrowings`
  (`analysis/anamu/tonal/example.py`, mode bâti sur `BorrowingReport.lines()/
  summary()/as_dict()` sans classification ajoutée ; parcours par défaut
  `WORK_PROGRESSION`, 19 accords, inchangé). Fenêtres : C–Fm–G7–C (`iv`
  supported), C–Ab–D–G–C (`bVI` + appliquée `V/V` supported), Cm–Ab–G7–Cm
  (mineur, `borrowing=0`), C–G (`undetermined`, aucun centre imposé) ;
  `--borrowings --json` sérialisable (`borrowing=2`, `modulation=0`),
  rendu déterministe. Preuve : `tests/test_tonal_example.py` (13 tests),
  `tests/test_tonal_borrowing.py` restauré (48 tests verts au total avec
  l'exemple, `PYTHONPATH=analysis python3.12 -m pytest ... -q`).

### Limites déclarées (H09)

- **« avec partition »** : exécutée de façon bornée sur la seule partition
  HR-211 ci-dessus (artefact `docs/preuves/confrontation_emprunts_partition.json`) :
  le statut « vérifié sur partition » ne vaut que pour les accords
  effectivement extraits exactement de ce fichier (12 sur 16 attaques ;
  les 4 `G7` incomplets {5,7,11} sont non résolus, sans lecture fabriquée).
  Hors ce fichier, les statuts `supported` restent « soutenus par le
  contexte symbolique » et les partitions non confrontées restent
  `UNKNOWN`.
- Frontière H08/H09 : un accord expliqué par une variante du mineur (ex. `IV`
  majeur par le mineur mélodique) est traité comme **diatonique d'une variante**,
  pas comme emprunt ; les deux lectures restent conciliables par la note de
  variante portée dans les preuves.

## 10 — Septièmes diminuées, symétrie, note commune et réinterprétation (détail)

**Brief reçu :** « 10 - Septièmes diminuées, symétrie, note commune et
réinterprétation », sujet hérité **H10** du tableau `AVANCEMENT.md` (palier
60 %), suite prioritaire : *suivre les résolutions différées vers V, graphies
réelles et fonctions de passage*. Branche
`chantier/10-septi-mes-diminu-es-sym-trie-not` (commits `[skip ci]` sur la
branche, **aucune fusion** — l'orchestrateur intègre). Aucun autre chantier
n'est traité ici.

**Zone :** `src/anamu/diminished/` — module pur (aucun I/O, stdlib seule),
consommable par l'analyse et la composition (« une seule connaissance, deux
usages »). Tests : `tests/test_diminished_{core,spellings,interpretation,
resolution,example,satb}.py` — **73 tests unitaires verts** localement (suite
complète du dépôt : 625 verts), `ruff check` propre. Exécution locale
uniquement : `python3.12 -m pytest` (aucun workflow, aucune PR). Parcours
exécutable : `python -m anamu.diminished [--json]`.

### Lots

| Lot | Contenu | Preuve |
| --- | --- | --- |
| L1 | `diminished.core` : `DIM7_INTERVALS = (0,3,6,9)`, `DiminishedCollection` (validation stricte du pas de tierce mineure, `roots` — les quatre fondamentales candidates, `rotate` invariant par rotation, `transposition`), `DiminishedReading` (fondamentale + collection, `notes` empilées), `is_diminished7`, `readings` (vide si non diminuée — ambiguité exposée), `all_collections` (3 collections distinctes), `common_tones` | `tests/test_diminished_core.py` |
| L2 | `diminished.spellings` : **graphies réelles** — lettres empilées par tierces, altération calculée (`spell_diminished7("C#")` → C#, E, G, Bb), `spelling_candidates` (4 graphies par collection), `best_spelling` (score d'altération extrême minimal, ordre stable), `respell` / `enharmonic_shift` (réinterprétation : classes conservées, lettres changées), `parse_note_name`, pertes hors gabarit déclarées `ValueError` | `tests/test_diminished_spellings.py` |
| L3 | `diminished.interpretation` : `common_tone_report` (tons communs / unilatéraux), `leading_tone_targets` (chaque fondamentale vise fond.+1 ; filtre major/minor/both — 8 cibles), `passage_function` — rôles **mesurés** `neighbor` (retour, ≥2 tons tenus), `passing` (voisins distincts), `common_tone` (≥1 tenu de chaque côté), `undetermined` ; `reinterpretation_routes` (12 passages entre les 4 graphies d'une collection), `reinterpretation_targets` (composition : cible tonique voulue → lecture adéquate) | `tests/test_diminished_interpretation.py` |
| L4 | `diminished.resolution` : `resolve_leading_tone` (conduite mesurée vers la triade cible, égalités exposées en `alternatives` — B°7→do : ↑1, ↓1, ↓1, ↓2 avec 2̂→mi ou ut), `direct_resolution` (vii°7→I/i), **`deferred_toward_v`** (suite prioritaire H10 : vii°7/V → V, et chemins **différés** avec accord intermédiaire — V6/4, ii6, IV6 — `deferred` calculé sur les étapes), `passing_paths`, `reinterpret_path` (lecture + graphie qui résolvent vers une tonique voulue) | `tests/test_diminished_resolution.py` |
| L5 | `diminished.example` + `python -m anamu.diminished [--json]` : parcours déterministe (3 collections, 4 graphies, 8 cibles, 3 fonctions de passage contrastées, 4 chemins vers V dont 3 différés, 3 réinterprétations), `WalkthroughReport.to_dict()/summary()`, rendu texte stable | `tests/test_diminished_example.py` |
| L6 | `diminished.bridge` : `roman_for_reading` (même critère que `harmony.label` : altération nulle d'abord — `vii°7` pour la sensible, `#i°7` pour le chromatisme), `chord_from_spelling`, `harmony_bridge` avec **pertes déclarées** (secondaires `vii°7/x` non réalisables par `harmony.realize` — réservées aux dominantes ; renversement non porté) | `tests/test_diminished_example.py` (classe `TestPont`) |
| L7 | `diminished.satb` : `realize_resolution(reading, key)` — **réalisation SATB** `vii°7 → I/i` par `harmony.voices.realize_pair` (violations dures exclues, mêmes évaluateurs que C03), guides conservés à côté des paires, pertes déclarées (secondaire non réalisable, cible hors degrés, aucune paire) ; perte `vs` niveau théorique et niveau musical confrontés dans le même objet `ResolutionSatb` | `tests/test_diminished_satb.py` (8 tests) |

### Reste

- **Confrontation sur le répertoire** : le sujet H10 historique est étayé par
  `analysis/examples/diminished-paths-execution.md` (quatre lectures, arrivées
  enrichies) qui n'est **pas présent dans ce worktree** (`analysis/` absent —
  voir architecture.md §état réel). Exécuter le module sur MIDI/partitions
  natives reste à faire dès l'import du corpus ; c'est ce qui sépare le palier
  80 % d'une clôture complète sur preuve répertoire.
- **Pont SATB — livré (L7)** : `satb.realize_resolution` réalise les paires
  `vii°7 → I/i` par `harmony.voices.realize_pair` (violations dures exclues) ;
  reste l'extension aux fonctions de passage et aux résolutions différées à
  quatre voix (ii6, IV6 comme étapes intermédiaires).
- **Ambiguïté Ger+6** : une septième diminuée enharmonique d'une sixte
  allemande ; la coïncidence est connue (`harmony.chords` la documente) mais la
  désambiguïsation contextuelle n'est pas traitée ici (H12/C03).
- **Graphie extreme** : `Fb°7` échoue hors gabarit (altération > 2 sur un
  membre) et est déclaré plutôt que tronqué — la lecture réévaluée
  (`best_spelling`) propose la graphie usuelle.
- Aucun blocage dur ; aucune dépendance à un autre chantier pour ce périmètre.

### Signalement à d'autres chantiers

- **C03 (harmonie)** : `diminished.roman_for_reading` / `harmony_bridge`
  convertissent vers `harmony.chords.RomanChord`/`Chord` sans dupliquer le
  vocabulaire ; l'appliquée `vii°7/x` a besoin d'un support dans `realize` si
  C03 l'ouvre (perte déclarée en l'état).
- **C01 (sonorities)** : `sonority.fundamental.symmetric_readings` expose déjà
  les quatre fondamentales au niveau vertical ; `diminished` porte l'approfondi
  sémantique (fonctions, conduite, réinterprétation) — concordance vérifiée
  par `TestEquivalenceSonority` (mêmes quatre fondamentales sur les trois
  collections).
- **C09** : `readings`, `passage_function`, `deferred_toward_v` sont purs et
  sérialisables (`to_dict`) — enregistrables tels quels dans `OperationRegistry`.
## Bilan du lot de reprise (20 décembre 2026)

Ce lot de 9 chantiers (consolidation autour du MusicalDocument) a été remplacé par le plan
harmonique à 39 chantiers. Son travail terminé est conservé ici et sur les branches `task/*`.

### #01 — Document stable et conversions MIDI (done)
- t1 [done] Stabiliser la conversion des événements et coordonnées MIDI — commit `28736709be`
  - Aller-retour MIDI borné stabilisé (commit local 28736709) : IDs source et dates rationnelles conservés ; durée/voix/graphie absentes = inconnus explicites signalés par événement ; retour MIDI notes-seules préservant les 
- t2 [done] Garantir la stabilité des révisions utilisées par les opérations — commit `7b02dd2135`
  - Commit local 7b02dd21 (branche courante, aucun push) : codec JSON typé _FrozenMapping/_FrozenList dans model.py (genre explicite, feuilles autorisées validées), payload/params/meta/commandes/patchs gelés en copie profond

### #02 — Opérations musicales et révision de propositions (done)
- t1 [done] Exposer un évaluateur musical existant sous un port d’opération unique — commit `dbf02bbc97`
  - Port unique choisi: anamu.integration.ports (seul consommé par ParcoursVertical/façade verticale). evaluate_harmonic_intent_operation l'adapte (import paresseux) vers anamu_analysis.harmonic_intent.evaluate_harmonic_inte
- t2 [done] Réévaluer une proposition après changement d’intention — commit `6b3e495acc`
  - Commit local 6b3e495a (2 fichiers du lot) : provenance proposition→intention→révision→opération capturée au run, refus explicite d'adoption obsolète, réévaluation ciblée du seul run dépendant de l'intention modifiée (ou 

### #03 — Cadences et mélodie verrouillée (done)
- t1 [done] Relier les réalisations de cadence au document existant — commit `2d09440003`
  - Commit local 2d094400 (3 fichiers) : cadence_document_proposals dans application_bridge.py réalise un CadencePlan sous soprano verrouillée du document via les opérateurs récupérés (planning.propose_realizations/with_lock
- t2 [done] Proposer une harmonisation avec soprano verrouillé — commit `cdcfa7c0ec`
  - Commit local cdcfa7c0 (2 fichiers) : nouveau harmonization_document_proposals dans analysis/anamu/application/harmonization.py (+ export dans application/__init__.py). Lit les événements verrouillés d'un MusicalDocument 
- t3 [done] Comparer les variantes avec les évaluateurs communs — commit `ba72415561`
  - Commit local ba724155 : nouveau module analysis/anamu/application/variant_comparison.py (+ export application/__init__.py) comparant les propositions de harmonization_document_proposals sur le même passage verrouillé, ré

### #04 — Transformation motivique bornée (done)
- t1 [done] Appliquer une transformation motivique existante au document — commit `905adfc2ec`
  - Transformation motivique bornée livrée (commit 905adfc2) : apply_motif_transformation + propose_motif_transformation dans motif_development.py, cellule explicitement sélectionnée, proposition create-only C08, aucun nouve
- t2 [done] Respecter des frontières déclarées dans un développement motivique — commit `050c352a2d`
  - Commit local 050c352a : plan local déclaré (zone_ticks) bornant propose_motif_transformation — dérivé hors zone refusé sans patch avec objections par événement ; hypothèses analytiques confrontées aux axes describe_spans

### #05 — Répartition instrumentale explicite (done)
- t1 [done] Confronter une partie aux contraintes instrumentales documentées — commit `c5d2c5e50c`
  - Confrontation d'une partie déclarée aux registres écrits documentés (table Brooks via IntMus 12a) ajoutée au noyau de transposition existant et au parcours CLI transposition-study ; validation sur les préfixes réels Muto
- t2 [done] Répartir les rôles en conservant la mélodie verrouillée — commit `477642ecbd`
  - Commit local 477642ec : nouveau application/instrumentation.py (export dans __init__.py). instrumental_distribution redistribue les rôles SATB d'une réalisation bornée entre PartAssignment explicites (clé documentaire Br

### #06 — Rendu et retour analytique (done)
- t1 [done] Extraire le rendu utile du prototype vers le document courant — commit `67ea92b65c`
  - Tâche déjà livrée au commit 108fff5e (ancêtre de HEAD 67ea92b6, arbre propre). Revalidée en session par trois parcours locaux ; aucun nouveau commit, aucun push, aucun autre chantier.
- t2 [done] Analyser le rendu et comparer une variante explicite — commit `1d39219526`
  - Retour analytique chantier 6 livré (commit 1d392195) : analyse_rendu réutilise analyze_audio sur le WAV du rendu et une variante explicite (waveform), mesures reliées aux SHA-256 et paramètres complets, comparaison appar

### #07 — Mémoire sur corpus autorisé (done)
- t1 [done] Extraire des observations contextualisées depuis le corpus déjà disponible — commit `88f9ff6e5e`
  - Contexte optionnel œuvre canonique/variante/méthode/provenance ajouté aux observations mémoire et relationnelles (mission inchangée sans contexte) ; extracteur corpus groupé par work_id depuis les manifestes existants, c
- t2 [done] Retrouver puis réinstancier une solution abstraite — commit `49b20fbd0c`
  - Commit local 49b20fbd (2 fichiers) : extraction de solutions abstraites dédupliquées sur la seule structure depuis les témoins de relational_memory, réinstanciation exacte sur un contexte cible déclaré via apply_motif_tr

### #08 — Façade et adoption atomique (done)
- t1 [done] Exposer la façade Python sur les opérations réelles — commit `1485b2c882`
  - Façade Python AnaMuClient (anamu.application.facade, réexportée depuis anamu) : import + appel de l’opération réelle harmony.evaluate_harmonic_intent (port unique anamu.integration.ports → évaluateur historique inchangé)
- t2 [done] Adopter atomiquement une proposition avec contrôle de révision et de locks — commit `1072fe152a`
  - Commit local 1072fe15 (2 fichiers) : Store.adopt_revision atomique (append+tête+idempotence, mémoire et SQLite transactionnel, aucune révision orpheline) ; ParcoursVertical.adopter idempotent et nouveau adopter_propositi
- t3 [done] Fournir un transport HTTP minimal de la façade validée — commit `7ea717cee1`
  - Transport HTTP stdlib borné (commit local 7ea717ce, 3 fichiers) autour d'AnaMuClient : découverte, projets, exécution générique, raccourci harmonic-intent et adoption, sans nouvelle dépendance ni règle musicale propre.

### #09 — Verticale de cocomposition réelle (pending)
- t1 [done] Exécuter import, lock, proposition, évaluation et adoption sur un passage — commit `c189e161de`
  - Verticale réelle exécutée et commitée localement (c189e161) : import du passage vocal MF4-ArieScore-1 avec provenance vérifiée, verrou explicite, proposition SATB réelle, comparaison, évaluation d'intention via AnaMuClie
- t2 [pending] Relier transformation, répartition, rendu et retour analytique

## 40 — Interface produit d'analyse : CLI pièce complète et traits doctoraux (brief, plan seulement)

**Besoin r_32fc577b-fa04-41c7-9e95-3ecb351195a1, outil 1.** L'analyse étant déclarée complète (39 chantiers, 212 tâches terminées — conservés tels quels), il s'agit d'exposer le moteur existant en produit : un CLI unique produisant les éléments d'une analyse musicale de niveau doctoral, confrontables par un agent aux analyses exhaustives publiées de morceaux classiques. **Rien n'est livré à ce stade.**

- Tâches : `r32-traits-schema` → `r32-assemblage-traits` → `r32-cli-analyse-piece` → `r32-rapport-doctoral` → `r32-confrontation-analyses-exhaustives` → `r32-validation-repertoire-produit`.
- Invariants : report.json v1 et commande `analyse` inchangés ; aucune théorie dupliquée ; aucune affirmation sans trait localisé ; limites et alternatives toujours visibles.
- Détail : `analysis/requirements/r_32fc577b-fa04-41c7-9e95-3ecb351195a1.md` et `.json`.

## 41 — Interface produit de génération musicale guidée par prompt (brief, plan seulement)

**Besoin r_32fc577b, outil 2 — dépend du chantier 40.** Point d'entrée : un prompt. Un LLM optionnel ne remplit qu'une `Intent` validée par le noyau (chemin structuré sans LLM préservé, G10) ; `.env` local accepté hors dépôt, gitignoré, jamais commité ni journalisé. L'inspiration vient des traits analysés par l'outil 1 — index existant ou analyse à la demande d'une pièce pertinente fournie et licite, puis indexation (provenance, alertes de similarité, abstractions seulement) ; la réalisation est symbolique par les opérateurs communs puis réanalysée ; le son est rendu par instruments déclarés (stack simple décidée par licences + écoute) avec mixage élémentaire mesuré. **L'acceptation exige une révision humaine des sons.** **Rien n'est livré à ce stade.**

- Tâches : `r32-intent-prompt-contrat` → `r32-recherche-traits-exemples` → `r32-plan-composition` → `r32-realisation-symbolique` → `r32-choix-rendu-sonore` → `r32-rendu-instruments` → `r32-mixage-effets` → `r32-revision-humaine-sons` → `r32-cli-generation-produit` → `r32-validation-generation-confrontation`.
- Détail : mêmes fichiers requirements que le chantier 40.
