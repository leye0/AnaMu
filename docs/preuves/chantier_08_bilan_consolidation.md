# Bilan de consolidation — chantier 08 : Mineur naturel, harmonique, mélodique et inflexions de degrés

Date : 2026-12-20
Tâche : `t_eec71f29-c76e-45db-ad04-c1a7688feba1`
Branche et worktree courants : `chantier/08-mineur-naturel` (HEAD `16b0b5d5`)
Périmètre de la tâche : **aucune nouvelle fonctionnalité** — préserver, vérifier et
documenter le travail déjà produit. Aucune fusion, aucun push, aucun autre chantier,
aucun registre global d'avancement modifié.

> **Homonymie à ne pas confondre.** La branche contient deux livraisons « 08 » distinctes :
> (a) le chantier musical **H08 mineur** (`analysis/anamu/minor/`, objet de la présente
> tâche d'après son titre) ; (b) le chantier **C08 façade/adoption**
> (`analysis/anamu/application/operations.py` + `examples/reference_ops.py`), porté par
> le commit WIP `8c7bab44` puis mergé dans HEAD (`16b0b5d5`, merge de `60aace7c`).
> `analysis/planning/WORK_PLAN.json` numérote « chantier 8 » au sens (b)
> (« Façade et adoption atomique », tâches `c08-facade`/`c08-adoption`/`c08-http`).
> Le présent bilan décrit les deux sans les fusionner.

## 1. Travail déjà produit (inventaire factuel)

### 1a. Zone mineur livrée — `analysis/anamu/minor/` (7 fichiers, 1 575 lignes)

Module pur (aucun DSP ni I/O, bibliothèque standard seule), pensé pour les deux usages
analyse/composition (« une seule connaissance, deux usages »). À l'origine livré sous
`src/anamu/minor/` (lots L1–L5, commits `9c9711a3` → `cd177f29`, tous `[skip ci]`),
il a été récupéré sans modification de contenu vers `analysis/anamu/minor/` lors de la
reprise consolidée du 20 décembre 2026 (commit `70e3c5bf`) ; `git diff 70e3c5bf HEAD`
sur ce répertoire est vide à la date de cette consolidation.

| Lot | Modules | Contenu |
| --- | --- | --- |
| L1 | `collections.py` (330 l.) | Trois formes + descendante mélodique (`natural` b6/b7, `harmonic` b6/7, `melodic_asc` 6/7, `melodic_desc` b6/b7 identique au naturel) ; degrés variables 6 et 7 seuls variables (b3 constant) ; **orthographe exacte** (7 lettres consécutives depuis la tonique, altération dérivée de l'intervalle visé, jamais de la seule classe de hauteur) ; hauteur hors collection → pas d'observation forcée (`None`) |
| L2 | `inflections.py` (222 l.) | Inflexions **observées** (graphie exacte) : `raised_sixth` (6, int. 9), `lowered_sixth` (b6, int. 8), `raised_seventh`/sensible (7, int. 11), `lowered_seventh` (b7, int. 10) ; `AUGMENTED_SECOND_PAIR` (b6–7 du mineur harmonique), `SIGNATURE_INFLECTIONS` ; les explications concurrentes sont conservées, tranchées seulement en L4 |
| L3 | `lines.py` (390 l.) | `track_line` / `follow_variable_degrees` : suivi note à note, direction observée (montée/descente/répétition — octave explicite prioritaire, sinon intervalle le plus court en classes de hauteur, triton rapporté ascendant, limite documentée) ; convention classique (`follows_classical_convention` / `diverges_from_classical_convention` / `no_variable_degrees`), formes par segment et pour l'ensemble, divergences nommées jamais corrigées |
| L4 | `evidence.py` (300 l.) | `validate_raised_sixth` : VI haussé **distinctif** seulement si tierce basse observée + sensible haussée co-occurrente (écarte le dorien) ; explications concurrentes conservées (`dorian`, degré 6 du majeur, `ambiguous_multiple_explanations` si septième non observée) ; une explication non éliminée n'est jamais supprimée |
| L5 | `example.py` (202 l.) + `__main__.py` (8 l.) | Parcours déterministe `python -m anamu.minor [--json]` en la mineur : montée mélodique classique (F#, G# puis G, F à la descente), ligne naturelle et ligne dorienne de comparaison ; validation du VI distinctif vs compatible-dorien |
| Exports | `__init__.py` (123 l.) | 48 noms ré-exportés (`MinorForm`, `minor_scale`, `parse_pitch`, `track_line`, `validate_raised_sixth`, …) |

### 1b. Lecteur historique distinct — `analysis/anamu_analysis/minor_context.py`

Contrastes en mode parallèle et inflexions mineures dans des paires d'arrivée bornées
(97 l.), avec sa preuve d'exécution publiée `analysis/examples/minor-collection-context-execution.md` :
huit MIDI réels de cours (HR-112/114/211/213/215/216, MUTH-251 ×2 ; 458 attaques,
93 ancrages, 18 arrivées, 11 fenêtres ; aucun VI haussé reconnu dans cet ensemble).
Ce lecteur n'est **pas** le module `anamu.minor` ci-dessus : il ne déduit pas une
tonalité ni le sens ascendant/descendant du mélodique et ne suit pas les inflexions
note à note (limites déjà écrites dans l'exemple). Les deux coexistent, non fusionnés ici.

### 1c. Port Operations déjà présent sur la branche (sens C08)

`8c7bab44` (« port Operations + ops de référence + correctif d'isolation model ») a
ajouté, puis le merge `16b0b5d5` les a résolus de `src/` vers `analysis/` :

- `analysis/anamu/application/operations.py` (199 l.) : `OperationSpec`,
  `OperationRegistry` (découverte + exécution bornée), `CancellationToken` ;
  `default_registry()` est **volontairement vide** — aucun placeholder inscrit
  comme capacité de production ;
- `analysis/anamu/examples/reference_ops.py` (391 l.) : opérations de démonstration
  (`demo_registry()` → `evaluate.locks`, `observe.document_summary`,
  `propose.variants`, `transform.transpose_field`), explicitement de démonstration ;
- `analysis/anamu/application/model.py` : correctif d'isolation — `RevisionCommand.to_dict`
  / `PatchOp.to_dict` passent par `_freeze_json`, sorties en `dict(...)` (le diff vs
  `60aace7c` se limite à ces deux lignes + une ligne de docstring + l'export `demo_registry`) ;
- `analysis/tests/test_operations.py` (222 l.) : tests du port existants dans l'arbre.

Aucun pont `anamu.minor` → port Operations n'existe dans l'arbre (recherche `minor`
dans `analysis/anamu/application/` et `reference_ops.py` : aucune occurrence hors
docstrings du module mineur lui-même). Cette intégration n'est pas faite ici : elle
serait une nouvelle fonctionnalité, hors périmètre de cette consolidation.

### Tests mineur — présents dans l'historique Git, absents de l'arbre courant

`tests/test_minor_{collections,inflections,lines,evidence,example}.py` ont été livrés
avec chaque lot L1–L5 sous l'ancien arbre `src/`/`tests/`, puis retirés lors de la
reprise consolidée / fusion avec `main` (même sort que les tests du chantier 10,
voir `chantier_10_bilan_consolidation.md` §1). Il ne reste dans l'arbre courant
aucun fichier `test_minor_*` (seule occurrence : `test_minor_home_variant_is_not_a_borrowing`
dans `analysis/tests/test_tonal_borrowing.py`). **Ces tests n'ont pas été restaurés
ni exécutés dans cette tâche** : les créer/restaurer et exécuter des suites relèvent
d'une autorisation distincte (`AGENTS.md` racine et `analysis/AGENTS.md` interdisent
les suites sans autorisation distincte). Tout état « verts » antérieur reste un fait
daté, non revérifié ici.

## 2. Vérifications réellement exécutées (sans suite de tests)

1. `git status` : arbre de travail propre avant consolidation ; branche
   `chantier/08-mineur-naturel`, HEAD `16b0b5d5` (merge `8c7bab44` + `60aace7c`) ;
   aucun fichier non suivi hors caches ignorés.
2. `python3 -m py_compile` sur `analysis/anamu/minor/*.py`,
   `analysis/anamu/application/model.py`, `operations.py`,
   `analysis/anamu/examples/reference_ops.py` → OK (aucune erreur).
3. `PYTHONPATH=analysis python3 -m anamu.minor` → sortie 0, conforme à l'exemple
   livré : formes orthographiées (natural/harmonic/melodic_asc/melodic_desc),
   ligne mélodique `follows_classical_convention`, VI haussé
   `distinctive_melodic_minor` ; ligne naturelle et ligne dorienne
   `diverges_from_classical_convention`, VI dorien `compatible_with_dorian`, non distinctif.
4. `PYTHONPATH=analysis python3 -m anamu.minor --json` → sortie 0, JSON structuré
   cohérent (formes, comptages d'inflexions, états de convention et d'évidence).
5. Registres Operations : `default_registry().list()` → `[]` (vide par construction) ;
   `demo_registry().list()` → les 4 identifiants de démonstration du §1c, aucun autre.
6. `ruff check` (mineur + operations + reference_ops) → 15 findings préexistants
   (style/imports, 13 corrigeables automatiquement) ; **non corrigés ici** —
   correction hors périmètre « préserver et documenter », et la compilation (point 2)
   est saine.
7. Suites de tests unitaires : **non exécutées** (consigne `AGENTS.md`) ; les fichiers
   de tests mineur sont de toute façon absents de l'arbre courant (§1).

## 3. Limites existantes

### Déjà documentées dans le code et l'exemple publiés

- Le module `anamu.minor` ne déduit pas une tonalité à partir d'une collection ;
  aucune fonction/cadence/forme n'est déduite d'une simple collection de notes.
- Le lecteur historique `minor_context` ne suit pas les inflexions note à note et
  peut s'abstenir au moindre changement de cible locale ; sa preuve sur huit MIDI
  n'a reconnu aucun VI haussé (ensemble borné, pas une preuve d'absence générale).
- Direction sans octave : intervalle le plus court en classes de hauteur, triton
  rapporté ascendant (limite assumée de `lines.py`).
- L'usage compositionnel (comparer des accords candidats aux mêmes collections)
  est seulement évoqué comme piste dans l'exemple publié, pas implémenté par
  `anamu.minor` ni exposé sous le port Operations (§1c).

### Observées lors de cette consolidation

- **Tests mineur absents de l'arbre** : voir §1. Leur restauration/ré-exécution
  exigerait une autorisation distincte ; l'état vert historique n'est donc pas
  prouvé par cette tâche.
- **Preuve répertoire du module nouveau absente** : le parcours exécuté au §2.3 est
  l'exemple synthétique en la mineur livré avec le module ; aucun MIDI de répertoire
  n'a été passé dans `anamu.minor` ici. La preuve MIDI publiée concerne le lecteur
  historique distinct (§1b), pas ce module.
- **Aucun pont vers la façade C08** : `anamu.minor` n'est enregistré ni dans
  `default_registry()` (vide) ni dans `demo_registry()` ; l'exposition d'une
  opération mineure réelle est un développement futur, pas un acquis à consolider.
- **Reliquat `src/anamu/**/__pycache__`** sans sources dans le worktree : caches
  ignorés par Git, laissés en place tels quels (aucune source `src/` n'est trackée
  à HEAD ; tout le code vit sous `analysis/`).
- **15 findings `ruff` préexistants** sur les fichiers vérifiés (§2.6), non traités
  dans cette tâche de préservation ; ils ne bloquent pas la compilation ni le parcours.

## 4. Modifications locales conservées

- Aucune modification locale non committée avant consolidation (arbre propre
  vérifié au §2.1) ; le travail existant était déjà intégralement commité sur la
  branche courante (HEAD `16b0b5d5`).
- Seul ajout de cette tâche : le présent bilan
  `docs/preuves/chantier_08_bilan_consolidation.md`, commité sur la branche courante.
  Aucun code modifié, aucun test restauré ou créé, aucun finding corrigé.
- Registres globaux non modifiés : `AVANCEMENT.md`, `goal.md`, `architecture.md`,
  `README.md`, `analysis/planning/WORK_PLAN.json`, `docs/data/*`.
