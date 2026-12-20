# Chantier 7 — consolidation du travail déjà produit (20 décembre 2026)

Tâche de consolidation `t_a1bee957-6f2b-4256-a1af-e4ef95e51fc8` : aucune nouvelle
fonctionnalité. Ce bilan décrit factuellement ce qui est présent sur la branche
`chantier/07-sixte-et-quarte-cadentielle-de-p`, ce qui a été vérifié ici, et les
limites conservées. Aucun registre global d'avancement n'est modifié.

## État du worktree avant ce bilan

- Branche courante : `chantier/07-sixte-et-quarte-cadentielle-de-p`.
- `HEAD` = `4e1be769` (merge de `69f9bde6`, tête de `main`) ; l'arbre résultant
  est identique à celui de `main` (`git diff HEAD^2..HEAD` vide, `git diff --stat HEAD` vide).
- Aucune modification suivie ni indexée avant ce fichier (`git status` propre) ;
  seuls des restes ignorés existent sous `src/` et `tests/__pycache__/` (`git status --ignored`).

## Livraisons existantes préservées

### Couche pure sixfour (branche chantier 07, intégrée dans `main`)

Commits du premier parent de `HEAD` (`HEAD^1`) :

- `dda9b5d2` graphies, collections exactes 6/4 et inventaire à grave constant (H07, L1)
- `e17b044d` identités d'événements, réattaques, tenues et grille (H07, L2)
- `0f3afa23` résolutions locales M/m, décalées et retour de pédale (H07.c/f)
- `2b1efbec` classification cadentielle / de passage / de pédale / arpégienne (H07.d)
- `f2d42854` basses doublées, tenues, interruptions et arpégiation (H07.e/g)
- `33d18640` parcours exécutable 10 cas, ligne notée, exports (H07, L6)
- `4e7daaac` documentation d'avancement du chantier 07

Dans l'arbre courant, ce code est suivi sous `analysis/anamu/sixfour/`
(`__init__.py`, `__main__.py`, `pitch.py`, `figures.py`, `events.py`,
`resolution.py`, `classify.py`, `bass.py`, `example.py`).
Vérification d'identité (`git rev-parse`) : chaque fichier
`analysis/anamu/sixfour/<module>.py` à `HEAD` a le même hash Git que le
`src/anamu/sixfour/<module>.py` correspondant à `HEAD^1`. Le déplacement
`src/` → `analysis/` lors de l'intégration dans `main` n'a donc pas altéré le code.

Le module expose, sans fonction imposée : graphies et intervalles écrits,
inventaire à grave enregistré constant, identités/réattaques/grille,
résolutions locales et décalées avec concurrence du retour de pédale,
classification cadentielle / de passage / de pédale / arpégiante avec
`UNDETERMINED`, basses doublées/tenues/interruptions, arpégiation et lignes
correspondantes (`analysis/anamu/sixfour/__init__.py:1-96`).

### Rapports historiques du moteur

Conservés tels quels sous `analysis/examples/` :

- `six-four-closure-execution.md` — clôture H07 dans son périmètre :
  273 tranches MIDI distinctes (191 via lecteur natif sur deux MIDI intégraux,
  82 par adaptateur), 15 figures, 7 résolutions dont une décalée ;
  43 tranches de deux MusicXML intégraux via lecteur natif, 4 figures.
- `six-four-inventory-execution.md`, `six-four-resolution-traces-execution.md`
- `cm211-six-four-context-execution.md` (+ traces JSON associées)
- `held-bass-arpeggio-six-four-execution.md`

Ces rapports sont des preuves historiques datées ; ils n'ont pas été réexécutés
dans cette consolidation (voir limites).

### Tests unitaires du chantier 07 : historique non reverifié ici

`avancement.md:493-500` (branche chantier 07) déclare 7 fichiers
`tests/test_sixfour_*.py` et « 53 tests unitaires verts localement ».
Ces fichiers ne sont **pas** dans l'arbre suivi courant : seul
`tests/test_project_docs.py` est suivi, et seuls des `__pycache__` ignorés
subsistent localement. Conformément aux consignes du dépôt
(`AGENTS.md` racine : ne pas créer/modifier/exécuter de suites de tests
unitaires sans autorisation distincte ; `analysis/AGENTS.md` : les suites de
tests sont hors périmètre), ils ne sont ni restaurés ni relancés ici.
L'affirmation « 53 tests verts » reste donc une déclaration historique de la
branche chantier 07, non une vérification de cette consolidation.

## Vérification réellement exécutée ici

Parcours musical existant uniquement (aucune suite de tests) :

- `PYTHONPATH="$PWD/analysis" python3 -m anamu.sixfour` → code de sortie 0 ;
  résumé observé : « 10 cas, 7 figures exactes, lectures
  {'cadentielle': 2, 'de passage': 1, 'de pédale': 1, 'arpégiante': 1} »,
  avec résolution décalée, ligne de basse, lignes correspondantes,
  graphies/intervalles écrits et refus motivé sur note étrangère.
- `PYTHONPATH="$PWD/analysis" python3 -m anamu.sixfour --json` → code de sortie 0, JSON sérialisable.
- `python3 -m py_compile analysis/anamu/sixfour/*.py` → OK.

Transparence d'environnement : sans `PYTHONPATH` explicite, `anamu.sixfour`
s'importe depuis un autre worktree présent dans l'environnement
(`.../tasks/t_c1608ff1-.../analysis/...`). Les exécutions ci-dessus forcent
donc `PYTHONPATH="$PWD/analysis"` et le fichier importé vérifié est bien
`<ce worktree>/analysis/anamu/sixfour/__init__.py`.

## Limites existantes (conservées, non levées par cette consolidation)

- Confrontation corpus/MusicXML : les preuves 273 tranches MIDI / 43 tranches
  MusicXML sont celles des rapports historiques cités ; elles n'ont pas été
  réexécutées sur la branche courante dans cette tâche. `AVANCEMENT.md` (H07)
  note pour la réimplémentation locale : « confrontation corpus/MusicXML
  impossible ici (moteur absent du workspace) » au moment du chantier 07.
- Textures non simultanées et excursions ornées : renvoyées à H18/H26.
- Validation CLI globale et contexte de phrase : renvoyés à H28/H29.
- H07.h partiel pour la couche pure du chantier 07 (`avancement.md:521-522`) :
  intervalles écrits, enharmonie et lignes notées livrés ; lecture MusicXML
  et concordance MIDI/écrit restant au moteur importé (la route écrite
  historique est décrite dans `six-four-closure-execution.md`).
- Les 10 cas du parcours sont des comparateurs pédagogiques construits,
  déclarés non-corpus (`avancement.md:515-520`) : ils ne certifient pas une
  capacité sur le répertoire complet.
- `avancement.md` et `AVANCEMENT.md` coexistent dans l'arbre
  suivi ; cette consolidation n'y touche pas (registres globaux exclus).

## Conclusion de la consolidation

Le travail du chantier 7 est préservé sur la branche courante : code sixfour
identique par hash à la version chantier 07 (déplacé sous `analysis/`),
rapports historiques conservés, parcours musical `python -m anamu.sixfour`
vérifié localement avec succès. Aucune nouvelle fonctionnalité n'est ajoutée ;
les limites ci-dessus restent ouvertes et renvoyées aux chantiers indiqués.
