# Avancement des chantiers

Plan de reprise bidirectionnelle — neuf chantiers C01–C09.
Références directrices : [goal.md](goal.md), [architecture.md](architecture.md),
[mapping D→C](docs/MAPPING_D_C.md), historique `AVANCEMENT.md` (sujets D01–D13, non renommés).

Conventions : statuts **À faire / En cours / Bloqué / Terminé** ; « — » = non évalué
(pas 0 %) ; un pourcentage n'est porté que par la ligne du chantier concerné, justifié
par le travail restant. Chaque agent met à jour **sa ligne** et **ses modules**.

| # | Chantier | Statut | Avancement | Agent | Notes |
|---|----------|--------|------------|-------|-------|
| 01 | Modèle, représentation et IO | En cours | — | agent C01 | Branche active ; D13 ; contrats minimaux en priorité. |
| 02 | Savoir, graphe et raisonnement coopératif (brief livré : **fonctions tonales, degrés et contexte de tonalité**) | Terminé | **100 %** | agent 02 | Voir détail ci-dessous ; `src/anamu/tonal/` + 90 tests unitaires verts (`tests/test_tonal_*.py`) sur `main`. |
| 03 | Harmonie et polyphonie | À faire | — | agent C03 | D01/D02 ; reprise H30 et contrepoint existants. |
| 04 | Matériau, rythme et architecture musicale | À faire | — | agent C04 | D03/D04/D05/D09/D10 ; réutiliser motifs et rythme. |
| 05 | Arrangement, voix et interprétation | À faire | — | agent C05 | D06/D08/D11 ; établir les capacités réelles. |
| 06 | Acoustique, synthèse et production | À faire | — | agent C06 | D07 ; rendu et retour analytique. |
| 07 | Empirique et mémoire | À faire | — | agent C07 | D12 empirique ; disponibilité/droits des corpus. |
| 08 | API et service applicatif (brief livré : **mineur naturel, harmonique, mélodique et inflexions de degrés**) | En cours | **80 %** | agent 08 | Socle C08 API livré sur `main` (précédent) ; **H08** livré ce tour : `src/anamu/minor/` + 64 tests verts — voir détail ci-dessous. |
| 09 | Intégration verticale et clôture | En cours | **90 %** | agent C09 | Voir détail ci-dessous. |

> **Note de coordination (2026-12-19)** : la version riche d'`avancement.md` produite
> par le planificateur a disparu de l'arbre de travail de `main` pendant ce tour
> (suppression en index, non committée). Ce fichier est donc réécrit ici de façon
> complète et additive ; toute réintroduction de la version planificateur doit
> fusionner les deux sans perdre la ligne 09 ni les briefs. `README.md` et `goal.md`
> n'ont **pas** été modifiés (synchronisation planificateur en cours) afin d'éviter
> tout écrasement.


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

### Reste

- **Aucun lot restant** : L1–L4 sont livrés sur `main` (90 tests unitaires verts,
  267 tests au dépôt entier ; aucun test fonctionnel, aucune CI, aucune PR).
- **Hors périmètre du brief** (à prendre par d'autres chantiers si besoin) :
  - graphe de dépendances de raisonnement et arbitrage multi-agents (C02 élargi) ;
  - opérations réelles enregistrées dans `OperationRegistry` (attendu de C03/C04) ;
  - analyse au-delà du cadre tonal conventionnel (C04, systèmes non strictement tonals).
- Aucun blocage dur ; aucune dépendance à un autre chantier pour ce périmètre.

### Notes de production (2026-12-19)

- Travail intégré directement sur `main` avec `[skip ci]` (lots L1–L4) ; la branche
  `chantier/02-savoir-graphe-et-raisonnement-co` a servi pour L1–L3 puis fusion
  fast-forward sur `main`.
- Deux exécutions ont produit en parallèle des lots complémentaires du même chantier
  (`tonal.journey` d'un côté, `tonal.example` + API publique de l'autre) dans le même
  workspace ; les deux ont été intégrés, dédupliqués au niveau des exports, et le
  dépôt est vert au moment de la clôture.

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