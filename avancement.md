# Avancement des chantiers

| # | Chantier | Statut | Avancement | Agent | Notes |
|---|----------|--------|------------|-------|-------|
| 01 | Implémentation principale | pending | 0% | — |  |
| 02 | Fonctions tonales, degrés et contexte de tonalité | En cours | 30% | agent 02 | Lot 1 : `src/anamu/tonal/` (hauteurs, modes, degrés) ; 18 tests neufs, 44 au total, verts. |

## Briefs

### 01 - Implémentation principale

Continuer le projet, qui est avancé. On veut couvrir les chantiers bien définis 

### 02 - Fonctions tonales, degrés et contexte de tonalité

Sujet hérité H02 (palier 60 %, voir `AVANCEMENT.md` historique) : fonctions tonales,
degrés et contexte de tonalité. Suite prioritaire du brief : **hiérarchiser plusieurs
centres et fonctions concurrents au fil d'une œuvre complète, sans chiffrage
prématuré**. Zone livrée : `src/anamu/tonal/` (module pur, sans DSP ni I/O, réutilisable
par l'analyse et la composition) + `tests/test_tonal_*.py`.

| Lot | Contenu | Statut |
|-----|---------|--------|
| 1 | `tonal.pitch` (graphie exacte, classes, enharmonie) + `tonal.degrees` (9 modes, échelles orthographiées, degrés, empilement diatonique) | done |
| 2 | `tonal.chords` (analyse de symboles d'accords) + `tonal.function` (chiffres romains, fonctions T/P/D, lectures concurrentes) | en cours |
| 3 | `tonal.context` (centres candidats, hiérarchie, régions, pivots au fil d'une œuvre) | à faire |
| 4 | API publique, exemple d'usage et clôture du chantier | à faire |

Note de cadrage : la branche s'appelle `chantier/02-savoir-graphe-et-raisonnement-co`
(libellé C02 de l'architecture) alors que le brief confié à l'agent 02 porte le titre
« Fonctions tonales, degrés et contexte de tonalité » (sujet H02). C'est le **brief**
qui est livré ici ; aucun autre chantier n'est traité.