# AnaMu — intelligence musicale pour l'analyse et la composition

## Base consolidée — 20 décembre 2026

Le moteur historique et les apports utiles des branches sont réunis dans cette base. Le [suivi courant](AVANCEMENT.md) décrit les neuf chantiers et leurs lacunes ; le [suivi historique](analysis/progress/HISTORIQUE.md) conserve les acquis par domaine. Le [bilan de reprise](analysis/recovery/README.md) donne les composants récupérés et les parcours réellement exécutés.

Installation : créer un environnement avec `python -m venv .venv`, puis installer avec `.venv/bin/python -m pip install -e "./analysis[audio]"`. La CLI principale reste `anamu-analyze`. Le prototype alternatif est conservé dans le tag `archive/consolidation-20261220` ; il n’est plus installé dans le produit actif. Les contrats applicatifs sont importables en Python ; aucun serveur HTTP complet n’est annoncé.


AnaMu rassemble les connaissances de programmes universitaires de composition pour développer des compétences d'analyse musicale et comprendre comment employer ces connaissances en composition. Les programmes et cours servent de sources; leurs crédits ne sont pas un parcours étudiant à reproduire.

## Contenu du projet

| Ensemble | Contenu | Accès |
|---|---|---|
| Cours et compétences | Fiches sourcées par établissement et code; procédures d'analyse, usages compositionnels et limites | [Fiches](docs/courses/) · [Gabarit](docs/COURSE_ANALYSIS_TEMPLATE.md) |
| Exemples pédagogiques | MIDI originaux, rendus audio et partitions liés aux apprentissages dans les dossiers des cours | [Registre par cours](docs/data/course-algorithmic-assessments.json) |
| Site web | Bibliothèque des fiches, lecteurs d'exemples et partitions | [Site](https://www.streamlev.com/AnaMu/) · [Construction et publication](site/README.md) |
| Corpus d'opéras | MIDI acquis, extractions vocales, paroles et provenance | [Corpus](corpus/opera/README.md) |
| Corpus pop / Billboard | Acquisition gratuite de MIDI et paroles; catalogue, vérifications et cible de 2 000 chansons complètes | [Corpus pop](corpus/pop/README.md) |

L'[état courant](docs/STATUS.md) distingue les premières évaluations, la couverture des sources, les exemples et les validations encore absentes. Il est la référence des compteurs du projet.

## Volet indépendant d’analyse

Le [volet `analysis/`](analysis/README.md) met en commun tous les cours et sources et commence un moteur d’analyse de morceau. Il distingue les documents indexés, les concepts réellement rapprochés et les mécanismes implémentés. Les cours, leur site et les corpus restent ses entrées en lecture seule.

## Travail courant

La priorité est le [moteur d'analyse](analysis/README.md) : transformer la totalité des apprentissages disponibles en capacités musicales mobilisables ensemble, les confronter aux œuvres et réutiliser simultanément cette même intelligence pour composer. Le [plan opérationnel](analysis/planning/PLAN_RAISONNEMENT_MUSICAL.md) organise des livraisons fonctionnelles, sans attendre de clôture documentaire globale. La décision du 14 décembre 2026 ([goal.md](goal.md)) ouvre le développement bidirectionnel incrémental ; [architecture.md](architecture.md) et [AVANCEMENT.md](AVANCEMENT.md) organisent la reprise par neuf chantiers.

Les fiches, exemples et corpus servent de matière et de cas de confrontation. Le travail pédagogique complémentaire suit les [procédures](docs/course-material-collection.md) et le [référentiel de compétences](docs/todo-university-coverage.md). Une fiche ou un exemple n'atteste ni un syllabus complet ni une capacité du moteur. Les lacunes restent explicites ; les recherches closes ne sont pas relancées sans preuve nouvelle.

## Repères

- [AGENTS.md](AGENTS.md) : consignes de reprise et limites de phase.
- [Objectifs](docs/OBJECTIVES.md) : finalité et organisation.
- [Index documentaire](docs/README.md) : registres, programmes et preuves conservées.
- [Connaissances communes](docs/knowledge-base.md) : architecture et synthèses musicales.

Le dépôt conserve le constructeur du site et des contrôles de cohérence documentaire. Leur réussite n'atteste ni la maîtrise des cours ni la justesse d'un analyseur. Les workflows existants et leur configuration sont décrits dans [la documentation du site](site/README.md).
