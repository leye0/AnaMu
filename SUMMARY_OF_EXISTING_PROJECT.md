# Existing project summary

> État des lieux réalisé le 19 décembre 2026 à partir du workspace git local (branche `main`, 16 fichiers versionnés au moment de la rédaction), complété par une lecture seule de l'origin `leye0/AnaMu` (`main`, HEAD `ea525266`, 1 920 commits, dernier dépôt le 15 décembre 2026). Les comptages cités ont été revérifiés par lecture de l'arbre (`git ls-tree`) : 5 033 fichiers, 224 modules sous `analysis/anamu_analysis/`, 926 fichiers `docs/`, 3 490 fichiers `corpus/`, 49 workflows. Aucune exécution du moteur, de la CI ni des tests n'a été menée. Ce document décrit l'existant ; il ne propose aucun changement de phase.

AnaMu est un projet d'intelligence musicale bidirectionnelle : transformer des connaissances musicales universitaires en capacités d'analyse, puis réutiliser le même savoir pour composer, critiquer et corriger. La décision du 14 décembre 2026 inscrite dans `goal.md` a remplacé le séquencement « analyser d'abord, composer ensuite » par un développement bidirectionnel incrémental.

## Stack

### Moteur d'analyse (origin/main, absent de ce workspace)

| Couche | Technologie constatée |
|---|---|
| Langage et paquet | Python >= 3.11 ; paquet `anamu-analysis` 0.1.0 (`analysis/pyproject.toml`), setuptools |
| Dépendances | `mido==1.3.3` ; extra audio `numpy>=1.26` |
| Interface | CLI `anamu-analyze` (`anamu_analysis.cli:main`), fonctions Python, JSON de configuration et de rapport |
| Représentations | MIDI SMF, MusicXML restreint, Humdrum **kern, DCML TSV, grilles jazz, fragments LilyPond, audio PCM |
| Volume | 224 fichiers sous `analysis/anamu_analysis/` (`engine.py`, `detectors.py`, `knowledge.py`, `midi_io.py`, ~200 modules spécialisés) |

### Service applicatif (workspace local, nouveau)

| Couche | Technologie constatée |
|---|---|
| Langage et paquet | Python >= 3.11 ; paquet racine `anamu` 0.1.0 (`pyproject.toml`), setuptools, licence MIT |
| Dépendances | aucune ; extra dev `pytest>=8` ; configuration `ruff` (ligne 100, cible py311) |
| Entrée déclarée | `anamu-api = anamu.api.rest:main` — **module `anamu.api` absent** |
| Persistance | `InMemoryStore` et `SQLiteStore` derrière un `Store` protocol (`store.py`, 434 lignes), jetons d'idempotence |
| Contrat externe | IDs opaques `p-`/`r-`/`int-`/`lk-`/`pat-`/`prop-`/`run-`/`art-` (`ids.py`), 11 erreurs de domaine (`errors.py`) |
| Tests | `tests/test_model.py`, `tests/test_store.py` (pytest configuré, non exécutés) |

### Documentation, données, diffusion

| Couche | Technologie constatée |
|---|---|
| Matière académique | Markdown + JSON + CSV sous `docs/` (926 fichiers : fiches de cours, registres, audits, `STATUS.md`, `OBJECTIVES.md`) |
| Corpus | `corpus/` (3 490 fichiers : opéra, pop/Billboard) |
| Site pédagogique | HTML/CSS/JavaScript sans framework, SpessaSynth 4.4.8 + banque GeneralUser GS (`site/`) |
| Construction | `scripts/build_course_site.py`, `scripts/validate_project_docs.py` |
| CI/CD | 49 workflows GitHub Actions : `docs-consistency`, `pages`, `musical-execution` + ~44 dérivés par lot (`r*`, `c*`, `m*`, `h*`), exécution musicale réelle sur `analysis/validation/run.py` |

Deux paquets Python coexistent sans lien d'import : `anamu-analysis` (moteur, `analysis/`) et `anamu` (service, racine). Aucun serveur HTTP, framework web, base de production ou infrastructure d'inférence LLM n'est présent.

## Architecture actuelle

### Documents de pilotage (racine, communs aux deux côtés)

- `goal.md` — décision du 14 décembre 2026 : intelligence bidirectionnelle, cocomposition interactive, API musicale riche, critères G01–G11, hors périmètre explicite (pas de DAW, pas de LLM obligatoire, pas de composition entièrement autonome comme mode prioritaire).
- `architecture.md` — architecture cible : frontières `model/ knowledge/ operations/ domains/ reasoning/ empirical/ realization/ adapters/ application/ api/`, trois boucles (analyse, création/révision, apprentissage empirique), flux F1–F5, découpage en chantiers C01–C09.
- `AVANCEMENT.md` — tableau de bord historique D01–D13 par domaine, marqueurs BEGIN/END par agent.
- `DEFINITION_OF_DONE.md` — clôture par résultat musical concret, validation proportionnée, distinction lacune bloquante / amélioration.
- `AGENTS.md` — consignes, limites de phase, interdiction de créer/modifier/exécuter des suites de tests sans autorisation distincte.

### Flux

```
sources (docs/courses, corpus)
  → connaissances compilées (analysis/knowledge)
  → entrées musicales et observations (MIDI, notation, audio)
  → relations / interprétations conditionnelles + contre-cas
  → rapports, preuves et limites
```

Côté cible, `architecture.md` ajoute : **clients externes → API → service applicatif → orchestrateur → noyau musical / graphe de savoir / modules spécialisés / empirique**, avec stockage des révisions et des artefacts.

### Ce qui est réellement implémenté

| Élément | État vérifié |
|---|---|
| Couche applicative `src/anamu/application/` | **Implémentée** : `MusicalDocument`, `Intent`, `Constraint`, `Lock`, `Patch`, `Observation`, `Evaluation`, `Proposal`, `Budget`, `Artifact`, `RunRecord`, `Revision`, `Project`, `Rational`/`Span` ; validation de profondeur/taille de payload ; verrous (`LockKind`, `Authority`) ; `apply_patch_to_payload` (1 054 lignes) |
| Persistance | **Implémentée** : mémoire + SQLite, idempotence, `open_store()` (434 lignes) |
| Chantier C08 (API et service applicatif) | Socle contrat externe + persistance fusionné sur `main` (commits `eaedd35`, `215d271`) ; branches `chantier/01` à `chantier/09` créées, 7 sur 9 encore à `0887e4b` (documentation seule) |
| Transport API (`anamu.api.rest`) | **Absent** — entry point déclaré mais module inexistant |
| Orchestrateur, graphe de savoir, modules coopératifs, mémoire empirique | **Absents** — décrits dans `architecture.md`, non codés |
| Moteur d'analyse | **Existe sur origin/main uniquement** (224 modules), hors de ce workspace |
| CI et site | **Existent sur origin/main uniquement** (49 workflows, `site/`, `scripts/`) |

Le modèle applicatif ne contient encore aucune notion musicale au-delà de `Rational` et `Span` : la couche service ne consomme pas le savoir du moteur.

## Points forts

- **Décision de phase tracée** : `goal.md` fixe une ambition, un hors périmètre et 11 critères vérifiables (G01–G11) ; `architecture.md` en dérive des frontières et des chantiers.
- **Référence d'architecture complète** : composants, flux, contrats d'échange, politique de migration, risques et découpage C01–C09 documentés avant codage.
- **Moteur d'analyse substantiel** : 224 modules couvrant harmonie, contrepoint, motifs, rythme, forme, réduction, notation et audio, avec preuves d'exécution réelle produites par CI dédiée.
- **Base documentaire et corpus traçables** : 926 fichiers `docs/` avec provenance, 3 490 fichiers de corpus, `STATUS.md` qui distingue explicitement ce qui est établi de ce qui ne l'est pas.
- **Contrat applicatif propre** : IDs opaques et validés, erreurs de domaine typées, séparation modèle/persistance par `Store` protocol, traitement d'idempotence — un socle API cohérent plutôt qu'un enchaînement de routes.
- **Validation proportionnée** : `DEFINITION_OF_DONE.md` interdit les quotas de preuves inventés et les pourcentages artificiels ; la CI musicale exécute le moteur sur des entrées réelles plutôt que des tests unitaires.
- **Coordination multi-agents** : branches `chantier/*`, marqueurs de section par domaine, limites de phase écrites.

## Dette / risques

| Dette ou risque | Conséquence / point de vigilance |
|---|---|
| **Workspace local incomplet** | 16 fichiers versionnés ici contre 5 033 sur `origin/main` : `analysis/`, `docs/`, `corpus/`, `site/`, `scripts/`, `.github/` sont absents. Aucune analyse musicale, aucun site ni aucune CI n'est exécutable depuis ce workspace. |
| **Histoires git sans ancêtre commun** | `main` local et `origin/main` (1 920 commits) divergent totalement : `git merge-base` ne renvoie aucun ancêtre commun, aucun fast-forward n'est possible. Toute livraison GitHub exige une branche + PR depuis `origin/main`, sinon elle écraserait le dépôt réel. |
| **Arbre de travail sale** | Suppression stagiée de `avancement.md`, trois documents de gouvernance (`AGENTS.md`, `AVANCEMENT.md`, `DEFINITION_OF_DONE.md`) présents sur disque mais **non versionnés localement**, trois fichiers modifiés non commités. Un `git commit` global intégrerait des changements qui ne sont pas les miens. |
| **Duplication par casse** | `summary_of_existing_project.md` et `goal.md` existent déjà ; `SUMMARY_OF_EXISTING_PROJECT.md` et `GOAL.md` diffèrent uniquement par la casse. Deux copies divergentes du même document, incompatibles avec un système de fichiers insensible à la casse. |
| **Entry point fantôme** | `anamu-api = "anamu.api.rest:main"` alors que `anamu.api` n'existe pas : l'installation du paquet échoue dès qu'on invoque la commande. |
| **Risque de double noyau** | `anamu` (racine) et `anamu-analysis` (`analysis/`) n'ont aucun import commun. C'est exactement la duplication de théorie que `goal.md` interdit ; rien ne les relie aujourd'hui. |
| **Service déconnecté du moteur** | `model.py` ne référence ni événement musical, ni note, ni relation : le contrat applicatif ne peut pas encore décrire une révision musicale réelle. |
| **Tests non exécutables** | `pyproject.toml` configure pytest, mais `AGENTS.md` interdit de créer, modifier ou exécuter des suites de tests sans autorisation distincte. L'état de `test_model.py`/`test_store.py` est donc inconnu. |
| **CI absente du workspace** | Sans `.github/`, la validation documentaire et musicale n'est pas reproductible ici. |
| **Piste de preuve non vérifiable localement** | `summary_of_existing_project.md` s'ancre au commit d'audit `19ac7d0…`, introuvable dans ce dépôt ; `architecture.md` référence `analysis/architecture/CONTRATS_PREUVES_ET_RAISONNEMENT.md`, absent. |
| **Couverture analytique inégale** | D05–D13 non évaluées dans `AVANCEMENT.md` ; 22 fiches de recherche bloquées ; corpus pop partiellement privé. Le moteur est large mais pas fédéré. |
| **Chantiers C01–C07, C09 non démarrés** | Sept branches sur neuf pointent sur le même commit de documentation : le découpage existe, l'exécution non. |

## Ce qui existe déjà vs à faire

### Vérifié comme présent

- Décision de phase (`goal.md`), architecture cible (`architecture.md`), suivi D01–D13 (`AVANCEMENT.md`), définition de clôture (`DEFINITION_OF_DONE.md`), consignes (`AGENTS.md`).
- Moteur d'analyse de 224 modules avec CLI, rapports JSON et exécutions musicales produites par CI (sur `origin/main`).
- Référentiel de 386 entrées, 378 premières évaluations, 122 exemples MIDI pédagogiques, corpus opéra et pop documentés (sur `origin/main`).
- Couche applicative neuve : modèle de contrat versionné, verrous, patches, observations, évaluations, propositions, budgets, artefacts ; IDs et erreurs ; persistance mémoire/SQLite avec idempotence ; 390 lignes de tests.
- Site pédagogique statique et constructeur de site (sur `origin/main`).

### Reste à faire ou à décider

| Domaine | Manque constaté |
|---|---|
| Transport API | `anamu.api.rest` n'existe pas ; aucun protocole, schéma ni versionnement n'est arrêté. |
| Raccordement moteur ↔ service | Aucun import entre `anamu` et `anamu-analysis` ; le contrat applicatif ne porte aucune donnée musicale. |
| Orchestrateur et graphe | Recherche compositionnelle, graphe de savoir et d'épendances, agents algorithmiques : documentés, non codés. |
| Chantiers C01–C07, C09 | Branches créées, contenu identique au document d'architecture. |
| Domaines D05–D13 | Non évalués dans le suivi, même quand des mécanismes existent. |
| Cohérence des documents de pilotage | Les restrictions de phase historiques doivent être harmonisées avec la décision du 14 décembre (travail en cours sur `origin/main`). |
| Unicité des documents de goal et de synthèse | Statuer sur `goal.md`/`GOAL.md` et `summary_of_existing_project.md`/`SUMMARY_OF_EXISTING_PROJECT.md` : fusionner, renommer ou maintenir les deux. |
| Synchronisation workspace ↔ GitHub | Décider si ce workspace reçoit l'arbre complet d'`origin/main`, ou s'il reste un atelier local alimenté par PR. |
| Stratégie de validation | Confirmer si l'autorisation de test distincte est maintenue, reportée ou levée pour la couche applicative. |

Aucun des manques ci-dessus n'est un constat de régression : ce sont des absences constatées dans le code et les documents consultés, pas des mesures de performance.