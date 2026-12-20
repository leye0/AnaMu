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
| 02 | Savoir, graphe et raisonnement coopératif (brief livré : **fonctions tonales, degrés et contexte de tonalité**) | En cours | **75 %** | agent 02 | Voir détail ci-dessous ; `src/anamu/tonal/` + `tests/test_tonal_*.py` ; L1–L3 livrés, L4 en cours. |
| 03 | Harmonie et polyphonie | À faire | — | agent C03 | D01/D02 ; reprise H30 et contrepoint existants. |
| 04 | Matériau, rythme et architecture musicale | À faire | — | agent C04 | D03/D04/D05/D09/D10 ; réutiliser motifs et rythme. |
| 05 | Arrangement, voix et interprétation | À faire | — | agent C05 | D06/D08/D11 ; établir les capacités réelles. |
| 06 | Acoustique, synthèse et production | À faire | — | agent C06 | D07 ; rendu et retour analytique. |
| 07 | Empirique et mémoire | À faire | — | agent C07 | D12 empirique ; disponibilité/droits des corpus. |
| 08 | API et service applicatif | En cours | — | agent C08 | **Livré sur main** : socle contrat externe (ids, erreurs, documents, révisions, runs) + persistance mémoire/SQLite + idempotence ; façade métier et REST à venir. |
| 09 | Intégration verticale et clôture (brief livré : **emprunts modaux et échange majeur/mineur** — H09) | En cours | **85 %** | agent 09 | Voir détails ci-dessous : travail C09 antérieur (L1–L6) préservé + brief H09 livré L1–L3 (`src/anamu/tonal/borrowing.py`, 35 tests) ; reste parcours d'exemple + confrontation partition. |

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
`test_tonal_chords.py`, `test_tonal_function.py`, `test_tonal_context.py`.
Exécution locale uniquement : `python3.12 -m pytest` (aucun workflow, aucune PR).

### Lots

| Lot | Contenu | Preuve |
| --- | --- | --- |
| L1 | `tonal.pitch` : graphie exacte (lettre + altération), classes dérivées, enharmonie, distances ; `tonal.degrees` : 9 modes, collections orthographiées (7 lettres consécutives), degrés, altérations relatives au majeur, empilement diatonique → qualité | `tests/test_tonal_pitch.py`, `tests/test_tonal_degrees.py` |
| L2 | `tonal.chords` : symboles (`Cmaj7`, `G7/B`, `F#m7b5`, `Bb°7`, `Csus4`), basses et renversements ; `tonal.function` : chiffres romains (`bVI`, `vii°6`, `V4/3`, `V/V`, `V7/ii`), fonctions T/S/D, lectures d'accord **par centre** avec états `observed` / `quality_mismatch` / `tonicization_candidate` / `no_matching_observation` (aucun degré fabriqué hors collection) | `tests/test_tonal_chords.py`, `tests/test_tonal_function.py` |
| L3 | `tonal.context` : centres candidats pondérés, hiérarchie multi-centres, régions et pivots au fil d'une œuvre, états `unknown` / `no_data` / `inconclusive` / `supported` ; `analyze_chords` (séquence), `analyze_work` (fenêtres glissantes, régions, pivots observés seulement), `is_cadence` (cadrage étroit, pas de V–I fabriqué), pas de chiffrage prématuré en cas d'égalité | `tests/test_tonal_context.py` |
| L4 — *en cours* | API publique `anamu.tonal`, exemple de parcours sur une progression complète, clôture du chantier | `src/anamu/tonal/__init__.py` |
| L4a | `tonal.journey` : `analyze_journey` / `describe_journey` — parcours narratif trame par trame (lectures concurrentes, fonction du centre régional, drapeaux `cadence`/`pivot`), `JourneyReport` sérialisable (`as_dict`, `lines`, `summary`), `RegionTransition` (pivot observé ou `no_pivot_observed`), helper `cadence_credits` public dans `tonal.function` (partagé avec `tonal.context`) | `tests/test_tonal_journey.py` |

### Reste

- L4a livré : parcours narratif (`tonal.journey`) + 11 tests. Reste L4b (exemple de parcours complet + API publique testée) et L4c (clôture).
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

**Zone :** `src/anamu/tonal/borrowing.py` — module pur (aucun DSP, aucun I/O),
construit sur `tonal.degrees` / `tonal.function` / `tonal.chords` du brief 02 ;
une seule connaissance musicale, deux usages (analyse et composition). Tests :
`tests/test_tonal_borrowing.py`. Exécution locale uniquement :
`python3.12 -m pytest` (aucun workflow, aucune PR, commits `[skip ci]` sur la
branche puis merge `main`).

### Lots

| Lot | Contenu | Preuve |
| --- | --- | --- |
| L3 | `borrowing.analyze_borrowings` : analyse d'une progression complète — centre **déclaré ou inféré** (`analyze_chords`, aucun centre imposé si indécis), classification trame par trame avec voisins, régions étrangères via `analyze_work` (modulation seulement si région observée), `BorrowingReport` sérialisable (`as_dict`, `lines`, `summary`, effectifs par phénomène) ; contre-cas : progression strictement diatonique sans emprunt fabriqué, `G7`/`bVI` en do mineur non comptés comme emprunts, contexte indécis → `undetermined` | `tests/test_tonal_borrowing.py` |
| L2 | `borrowing.classify_chord` : lectures **concurrentes** d'un accord pour un centre — diatonique (variantes du mineur H08 distinguées), **emprunt** (catalogue L1), **appliquée** (V/x et vii°/x, `supported` seulement si arrivée observée sur la cible, jamais de nouveau centre installé), **inflexion** (fondamentale diatonique, une seule hauteur altérée), **modulation** (seulement si région étrangère observée par l'appelant), **indéterminé** sinon ; états `supported` / `candidate` / `inconclusive` + preuves explicites ; `ChordPhenomena` avec priorité stricte et lectures concurrentes conservées | `tests/test_tonal_borrowing.py` |
| L1 | `borrowing.exchange_catalog` : catalogue des degrés empruntés d'un centre (tonique + mode) — échange majeur/mineur (ionien ↔ éolien, famille `major_minor`) et emprunts modaux (dorien, phrygien, mixolydien, lydien, famille `modal`) ; une entrée par identité (degré, altération, qualité triadique ou de septième) ; `home_variant_modes` / `is_home_explained` : les degrés variables du mineur (naturel, harmonique, mélodique — H08) **ne sont jamais** des emprunts (`G7` en do mineur reste diatonique du mineur harmonique) ; couverture des degrés déjà attestés (`iv` = Fm, `bVI` = A♭) **et** des autres degrés empruntés (`i`, `ii°`, `iiø7`, `bIII`, `v`, `bVII`, `bII` napolitaine, ...) | `tests/test_tonal_borrowing.py` |

### Reste

- Parcours d'exemple exécutable (`python -m anamu.tonal` étendu ou script dédié)
  et export complet dans la surface publique — partiellement fait (imports dans
  `tonal/__init__.py`), rendu d'exemple à finir.
- Confrontation « avec partition » : bloquée sur l'absence du moteur historique
  (voir limite déclarée ci-dessous).

### Limites déclarées (H09)

- **« avec partition »** : non exécuté dans ce tour — le module travaille sur
  données symboliques (symboles d'accords / chiffres romains) ; la confrontation
  aux partitions notées (lecteur MIDI/MusicXML du moteur historique) reste à
  faire dès que le moteur est importé (blocage documenté C09 : moteur absent du
  dépôt). Les statuts `supported` signifient « soutenu par le contexte
  symbolique », pas « vérifié sur partition ».
- Frontière H08/H09 : un accord expliqué par une variante du mineur (ex. `IV`
  majeur par le mineur mélodique) est traité comme **diatonique d'une variante**,
  pas comme emprunt ; les deux lectures restent conciliables par la note de
  variante portée dans les preuves.
