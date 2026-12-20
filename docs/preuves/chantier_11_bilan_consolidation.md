# Bilan de consolidation — chantier 11 : Triades augmentées, ambiguïté de fondamentale et destinations

Date : 2026-12-20
Tâche : `t_38eb4c66-c99a-45f2-b900-d48dbe9d301c`
Branche et worktree courants : `chantier/11-triades-augment-es-ambigu-t-de-f`
Périmètre de la tâche : **aucune nouvelle fonctionnalité** — préserver, vérifier et
documenter le travail déjà produit. Aucune fusion, aucun push, aucun registre global
d'avancement modifié.

## 1. Travail déjà produit (inventaire factuel)

### Zone livrée — `analysis/anamu/harmony/augmented.py` (741 lignes, module unique)

Module pur (stdlib seule, `from anamu.harmony.pitch import LETTER_PC, LETTERS, pc`),
consommable par l'analyse et la composition (« une seule connaissance, deux usages »).
À l'origine livré sous `src/anamu/harmony/augmented.py` (commit `193f549c`), il a été
renommé sans modification de contenu (similarité 100 % vérifiée par
`git diff 193f549c HEAD` : `rename src/... → analysis/...`, 0 ligne changée) vers
`analysis/anamu/harmony/augmented.py` lors de la reprise consolidée du 20 décembre 2026
(commit `70e3c5bf`, « Recover application and musical libraries … »).

| Détail (docstring du module, lignes 1–25) | Opérateur | Contenu |
| --- | --- | --- |
| Primitives (l. 65–95) | `augmented_collection(root)`, `reading_roots(pcs)`, `triad_readings(pcs)` | Collection exacte `{r, r+4, r+8}` triée ; trois racines pour une triade augmentée complète, `()` sinon (ambiguïté exposée, aucune racine promue) ; lectures majeures/mineures exactes d'une collection à 3 classes |
| Mouvement de voix par classes (l. 103–192) | `ClassMove`, `MotionReport` (`parsimonious`, `max_semitones`), `_signed_semitones`, `class_motion` | Appariemment déterministe à distance totale minimale (permutations, tie-break lexicographique) ; tons communs conservés ; bornes explicites si tailles différentes |
| Destinations (l. 201–287) | `Destination`, `destination_options(root)`, `DestinationKind`, `TargetMode` | **Quatre destinations par lecture** : `augmented_fifth_down` (majeure sur la fondamentale, quinte −1), `augmented_fifth_up` (mineure sur r+9, quinte +1), deux `augmented_dominant_target` (majeure et mineure sur r+5, V augmenté). Contrat repris de `harmonic_geometry.destination_options` (historique, `analysis/anamu_analysis/harmonic_geometry.py:97-102`). `common`/`removed`/`added` et mouvement de la quinte écrite (`altered_semitones` −1/0/+1) explicites |
| Graphie écrite (l. 295–450) | `parse_note`, `SpellingHypothesis`, `SpellingAssessment`, `assess_spelling`, `Concordance`, `confront_destination` | Deux patrons positionnels : empilement de tierces (`C-E-G#`, quinte haussée, tendance `up`) et sixte abaissée (`C-E-Ab`, tendance `down`) ; la même collection écrite autrement endosse une autre racine (`Ab-C-E` → racine 8) ; confrontation `concordant`/`discordant`/`undetermined` (ton commun respellé jamais décidé) ; endossement de racine signalé séparément de la concordance de mouvement |
| Analyse de séquence (l. 458–699) | `Arrival`, `ArrivalBasis` (`direct_collection` offset 1 / `later_collection_only` offset 2), `ReadingAnalysis`, `SharedDestination`, `AugmentedWindow`, `_group`, `shared_destinations`, `analyze_sequence`, `analyze_window` | Fenêtres augmentées : arrivée directe sur le successeur triadique immédiat contre arrivée différée après une autre collection (jamais une résolution directe) ; collections identiques consécutives absorbées ; destinations partagées entre lectures (coïncidences pivot) ; rapport sérialisable avec confrontation graphie/voix par hypothèse quand `spelling` est fourni |
| Exemple exécutable (l. 702–741) | `MUTH251_WINDOW`, `DIRECT_WINDOW`, `example_report`, `main` | Fenêtre MUTH-251 `{0,4,8}` → B°7 `{11,2,5,8}` → C majeur `{0,4,7}` (destination différée de la lecture C) + contre-fenêtre synthétique de résolution directe ; `python -m anamu.harmony.augmented` imprime le JSON |

Le module n'est **pas** ré-exporté par `analysis/anamu/harmony/__init__.py`
(seuls `augmented` — le sous-module — et `is_augmented_sixth` y figurent via
`harmony.chords`/`aug6`) ; il s'importe directement
(`from anamu.harmony.augmented import …`), comme le faisaient ses tests d'origine.

### Moteur historique distinct — `analysis/anamu_analysis/harmonic_geometry.py`

H11 historique (80 % dans `AVANCEMENT.md`, sous-sujets H11.a–f) :
`augmented_triad_context(frames)` rend trois fondamentales compatibles, deux
destinations parsimonieuses et deux cibles de V augmenté, avec classes
communes/ajoutées/retirées, la destination après une autre collection n'étant
jamais une résolution directe (`arrival_basis`), et
`enharmonic_spelling_and_function='not_established'`. Exécution sur MIDI réels
documentée dans `analysis/examples/harmonic-geometry-modal-execution.md`
(2 décembre 2026) : MUTH-251 0–1920 `{C,E,G♯}`, fondamentales 0/4/8, aucun
successeur triadique immédiat, B°7 1920–3840, C majeur 3840–5760 — la lecture C
reçoit une destination différée compatible (0,4 communes, 8 retirée, 7 ajoutée),
sans mouvement individuel ni fonction affirmés. Ce lecteur historique opère sur
des trames MIDI (`frames` avec `keys`/`lines`/`span`) ; le module
`anamu.harmony.augmented` opère sur des collections de classes de hauteur et
ajoute la graphie écrite et sa confrontation. Les deux coexistent et ne sont
pas fusionnés ici ; le second reprend explicitement le contrat de destinations
du premier (docstring l. 10, 255).

### Concepts de connaissance reliés

`analysis/knowledge/concepts.json` porte `harmony.augmented_symmetry`
(« Symétrie de la triade augmentée », apprentissage 1 MUTH-251) et
`harmony.augmented_triad_destinations` (« Triade augmentée : fondamentales
symétriques et destinations concurrentes » : abaissement de la quinte vers une
majeure de même fondamentale, élévation vers la relative mineure, destination à
la quinte descendante compatible avec une lecture de dominante augmentée ;
arrivée directe et rencontre après une autre collection = indices différents,
jamais preuve de fonction ni de graphie). Le contrat du module est aligné sur
cette définition. Le concept est aussi mobilisé par la couverture de cours
(`analysis/knowledge/course-coverage.csv`, MUTH-251).

### Tests — présents dans l'historique Git, absents de l'arbre courant

`tests/test_harmony_augmented.py` (316 lignes, **34 fonctions `def test_`**,
8 classes : `TestPrimitives`, `TestMouvementDeVoix`, `TestDestinations`,
`TestContraste`, `TestSequence`, `TestGraphie`, `TestConfrontationGraphieVoix`,
`TestRapportIntegre`) a été livré avec le module au commit `193f549c`, puis
retiré de l'arbre lors de la reprise consolidée (`70e3c5bf`) qui a renommé
`src/` → `analysis/` ; `git diff 193f549c HEAD` confirme 316 suppressions pour
ce fichier et 0 changement de contenu pour le module. Il ne reste dans l'arbre
courant que `tests/test_project_docs.py` (et des caches `__pycache__` ignorés).
Le registre `AVANCEMENT.md` (sous-sujets H11, commit `5c5c083b`) indique
« 34 tests unitaires verts localement » et « 586 au total » lors de la dernière
exécution antérieure. **Ces tests n'ont pas été ré-exécutés ni restaurés dans
cette tâche** : les créer/restaurer et exécuter des suites relèvent d'une
autorisation distincte (`AGENTS.md` racine et `analysis/AGENTS.md` interdisent
les suites sans autorisation distincte). L'état « verts » reste un fait daté
antérieur, pas une preuve de cette tâche. Le module livré n'a par ailleurs
subi aucune modification de contenu depuis `193f549c` (renommage seul), ce qui
rend l'ancien état vert plausible mais non prouvé par cette tâche.

### Commits du chantier (vérifiés ancêtres de HEAD)

| Commit | Objet |
| --- | --- |
| `193f549c` | feat(harmony) : triades augmentées — lectures, destinations, graphie, conduite (H11) — module `src/anamu/harmony/augmented.py` (741 l.) + `tests/test_harmony_augmented.py` (316 l., 34 tests) |
| `5c5c083b` | docs : AVANCEMENT H11 — bilan sous-sujets H11.a–f, 80 % (H11.a/b/d/e 100 %, H11.c 80 %, H11.f 0 %) |
| `cccb3c95` | merge `chantier/11-…` dans `main` : `AVANCEMENT.md` + module + tests |
| `70e3c5bf` | reprise consolidée : renommage `src/anamu/harmony/augmented.py` → `analysis/anamu/harmony/augmented.py` (similarité 100 %) |

État observé avant consolidation : `git status` propre sur
`chantier/11-triades-augment-es-ambigu-t-de-f` (HEAD `8fa452e7`, merge de
`origin/main` `8beb7b2f`), aucune modification locale non committée ni fichier
utile non suivi — seul un fichier parasite `analysis===` (13 octets, artefact
de redirection d'une commande d'inspection de cette session, contenu
`===diff src-`) a été retiré avant bilan. Les reliquats ignorés
(`src/anamu/**/__pycache__` sans sources, `.pytest_cache/`, `.ruff_cache/`)
sont laissés tels quels. Tout le travail du chantier est donc déjà committé sur
la branche courante ; cette consolidation n'y retire rien et ne restaure pas
les tests retirés (voir limites).

## 2. Vérifications réellement effectuées (2026-12-20)

1. `git status --porcelain -b` → branche
   `chantier/11-triades-augment-es-ambigu-t-de-f`, arbre propre avant
   consolidation (après retrait du parasite `analysis===` ci-dessus).
2. `git log --all --oneline --grep=augment -i` et
   `git show --stat 193f549c` / `cccb3c95` →
   module et tests du chantier identifiés ; `git merge-base --is-ancestor
   193f549c HEAD` et `cccb3c95 HEAD` → oui pour les deux.
3. `git diff 193f549c HEAD -- src/anamu/harmony/augmented.py
   analysis/anamu/harmony/augmented.py` → renommage seul, similarité 100 %,
   0 ligne changée ; `git ls-tree HEAD` → module présent, tests augmentés
   absents de l'arbre (voir § 1).
4. `PYTHONPATH=analysis python3 -m anamu.harmony.augmented` (parcours
   existant du module) → JSON imprimé, code de sortie 0 : fenêtre MUTH-251
   avec graphie `C-E-G#`, contre-fenêtre de résolution directe, lectures des
   trois racines avec leurs quatre destinations.
5. Imports et appels bornés sur les opérateurs existants (aucune suite de
   tests) :
   - `reading_roots((0,4,8)) == (0,4,8)`, `reading_roots((0,4,7)) == ()` ;
   - `destination_options(0)` → `augmented_fifth_down` vers do majeur
     (quinte −1), `augmented_fifth_up` vers la mineur (quinte +1, racine r+9),
     deux `augmented_dominant_target` sur fa (r+5) majeur (quinte +1) et
     mineur (quinte 0, ton commun respellé) — conforme au contrat historique ;
   - `shared_destinations((0,4,8))` → 3 cibles mineures partagées par paires
     (fa mineur 0↔8, la mineur 0↔4, do♯ mineur 4↔8) ;
   - fenêtre MUTH-251 : racines 0/4/8, **aucune arrivée directe** pour aucune
     lecture (B°7 non triadique), seule la lecture C (racine 0, endossée par
     la graphie `C-E-G#`) reçoit l'arrivée différée offset 2
     `augmented_fifth_down` vers C majeur ; les lectures 4 et 8 restent sans
     arrivée observée — contraste exposé, pas arbitré ;
   - contre-fenêtre directe `{0,4,8} → {0,4,7}` : arrivée
     `direct_collection` offset 1 pour la lecture C ;
   - graphies : `C-E-G#` → hypothèse `tertian_thirds` tendance `up` racine 0 ;
     `C-E-Ab` → `lowered_sixth` tendance `down` racine 0 ; `Ab-C-E` → racine 8
     tendance `up` ; `C-E-G` (non augmentée) → `ValueError` déclarée ;
   - confrontation : hypothèse `up` (`C-E-G#`) contre destination
     `fifth_down` (−1) → `DISCORDANT` ; hypothèse `down` (`C-E-Ab`) contre la
     même destination → `CONCORDANT` ; destination à ton commun → déterminé
     séparément (`UNDETERMINED` si la quinte écrite ne bouge pas).
6. `python3 -m py_compile analysis/anamu/harmony/augmented.py` → OK ;
   `ruff check analysis/anamu/harmony/augmented.py` → `All checks passed!`
   (invocation via le binaire `ruff` installé ; `python3 -m ruff` absent de
   l'environnement).
7. Suites de tests unitaires : **non exécutées** (consigne `AGENTS.md`) ; les
   fichiers de tests du chantier sont de toute façon absents de l'arbre
   courant (voir § 1). Aucune validation métier inventée : les vérifications
   ci-dessus sont les parcours et appels bornés existants du module.

## 3. Limites existantes

### Déjà documentées (`AVANCEMENT.md` H11 et sous-sujets H11.a–f, commit `5c5c083b`)

- **H11.f (0 %) — confrontation sur MIDI, basse observée et graphies réelles :
  non exécuté.** Aucun corpus MIDI dans le worktree au moment de la livraison ;
  basse observée (`observed_bass_intervals` du lecteur historique),
  arpégiation et graphies notées de partitions restent ouverts. La fenêtre
  MUTH-251 du module est une collection de classes transcrite depuis le témoin
  historique, pas une relecture MIDI par ce module.
- **H11.c (80 %) — témoin direct sur œuvre réelle manquant.** Le mécanisme
  distingue directe (offset 1) et différée (offset 2) et reproduit la fenêtre
  MUTH-251 différée, mais la résolution directe n'est observée que sur la
  contre-fenêtre synthétique `DIRECT_WINDOW` du module, pas sur une œuvre.
- **Diversité des destinations sur répertoire** : le témoin historique ne montre
  qu'une destination différée (C majeur par abaissement, lecture C) ; les
  autres destinations (élévation vers la relative mineure, cibles de V
  augmenté) restent possibles mais non observées dans cette fenêtre
  (`harmonic-geometry-modal-execution.md` § Suite : « résolution directe de
  triades augmentées et plusieurs destinations » restent à confronter).
- **Aucun mouvement individuel de voix ni fonction affirmés** : le module
  raisonne par classes de hauteur ; `harmonic_geometry` conserve
  `enharmonic_spelling_and_function='not_established'` et la preuve par lignes
  MIDI n'est pas reliée au nouveau module. Une destination observée n'est
  jamais une preuve de fonction ni de graphie (concept
  `harmony.augmented_triad_destinations`).
- **Graphies positionnelles bornées** : `assess_spelling` ne reconnaît que les
  patrons où la note la plus grave porte la racine (tierce puis quinte haussée
  ou sixte) ; un empilement hors ordre écrit n'adopte aucune hypothèse (liste
  vide), sans fabriquer de lecture. Les graphies réelles de partitions
  (renversements écrits, doublures, arpégiation) ne sont pas confrontées (H11.f).
- Aucun blocage dur ; aucune dépendance à un autre chantier pour ce périmètre.

### Observées lors de cette consolidation

- **Tests retirés de l'arbre** : les 34 tests du chantier ne sont plus dans
  `tests/` depuis la reprise consolidée `70e3c5bf` ; ils ne subsistent que
  dans l'historique Git (`193f549c`). Leur restauration et leur ré-exécution
  ne sont pas faites ici (autorisation distincte requise) ; l'état
  « 34 verts » n'a donc pas été re-vérifié. Le contenu du module n'a subi
  aucune modification depuis `193f549c` (renommage seul), ce qui rend l'ancien
  état vert plausible mais non prouvé par cette tâche.
- **Chemin documenté périmé** : `AVANCEMENT.md` H11 cite encore
  `src/anamu/harmony/augmented.py` et `tests/test_harmony_augmented.py` alors
  que le module vit sous `analysis/anamu/harmony/augmented.py` et que les
  tests ont disparu de l'arbre. Non corrigé ici : `AVANCEMENT.md` est un
  registre global, hors périmètre de cette tâche.
- **Workflow C11 sans lien avec ce module** : `.github/workflows/c11-*.yml`
  exécutent `analysis/validation/c11_native.py` /
  `c11_closure_native.py` (clausulae C11), pas `anamu.harmony.augmented` ;
  l'exécution du parcours du module ci-dessus est locale et bornée, sans
  workflow dédié ni preuve sur corpus MIDI natif via ce module.
- **Exports** : le module n'est pas ré-exporté par
  `anamu.harmony.__init__` (import direct requis) ; aucun autre fichier du
  dépôt ne l'importe actuellement (seul le contrat historique
  `harmonic_geometry.destination_options` est partagé par construction).
- **Témoin MUTH-251 fragile dans un autre rapport** :
  `analysis/examples/altered-dominant-execution.md` signale que le blob local
  du `exemple.mid` MUTH-251 ne correspondait pas au blob annoncé lors d'une
  étude séparée ; dans l'arbre courant le blob Git est bien
  `eeba8bf3…` (conforme au rapport géométrie du 2 décembre). Non re-vérifié
  au-delà de `git ls-tree` dans cette tâche.
- Le stash `WIP identite/provenance events (preserve, hors chantier 01 H01)`
  sur `chantier/01-impl-mentation-principale` est laissé intact :
  explicitement hors périmètre de cette tâche.

## 4. Modifications locales conservées

- Aucune modification locale non committée utile dans ce worktree avant la
  consolidation (arbre propre) ; le fichier parasite `analysis===` créé par
  une commande d'inspection de cette session a été retiré, et les caches
  ignorés / reliquat `src/anamu/**/__pycache__` sans sources sont laissés en
  place tels quels.
- Seul ajout de cette tâche : le présent bilan
  `docs/preuves/chantier_11_bilan_consolidation.md`, commité sur la branche
  courante. Aucun code modifié, aucun test restauré ou créé.
- Registres globaux non modifiés : `avancement.md`, `AVANCEMENT.md`, `goal.md`,
  `architecture.md`, `README.md`, `analysis/planning/WORK_PLAN.json`.
