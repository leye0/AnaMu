# R32 — Exécution réelle : confrontation sur BWV 846 sous enveloppe bornée

**21 décembre 2026 · script `analysis/validation/r32_confrontation.py`**
(ré-exécutable : il revérifie les blobs Git épinglés, réécrit les MIDI temporaires
et les rapports de run dans `$TMPDIR/r32-confrontation/`, puis régénère
`analysis/examples/traits-confrontation/confrontation-bwv846.json`).

## Entrées

- Prélude BWV 846 : `wtc1p01.krn` (humdrum-tools/bach-wtc), blob Git
  `2ce4e85e…` revérifié avant lecture ; 3 spines, fin tick 67 200, 549 attaques
  écrites (546 notes de spines + barrière d'accord finale éclatée en 3 touches
  au tick 65 280).
- Fugue BWV 846 : `wtc1f01.krn` (humdrum-tools/bach-wtc-fugues @ `5095752e…`),
  blob Git `3070752d…` revérifié ; 4 spines, fin tick 51 840, 734 attaques
  (732 notes + 2 touches de barrière).
- Conversion kern→MIDI temporaire : une piste par spine, tempo déclaré
  (500 000 µs/noire), aucun module détecteur ajouté.

## Runs — sérialisés, enveloppe ≤ 50 % RAM / ≤ 50 % CPU (chantier 42/43 intégré au CLI)

Chaque run est un `analyse-piece` (traits seuls, défaut léger) ou, à la demande
pour les traits confrontés, `--evidence full` (fugue) / `analyse` v1 (payload
localisé des paires de récurrence). Un seul run lourd à la fois, lancé par le
script séquentiellement ; mécanisme `systemd-run-scope`, appliqué par le noyau
(`kernel_enforced=true`). RAM totale détectée 8 249 626 624 o, 4 cœurs.

| Run | Temps mural (s) | RAM pic (% total) | CPU pic intervalle (% capacité) | CPU moy. (% cap.) | `traits.json` (o) |
|---|---:|---:|---:|---:|---:|
| prélude, traits seuls (732 traits) | 4,84 | 1,32 | 28,69 | 23,41 | 1 361 582 |
| fugue, traits seuls (708 traits) | 5,66 | 1,61 | 30,52 | 23,59 | 1 329 848 |
| fugue, evidence complète à la demande | 9,00 | 1,67 | 28,73 | 24,15 | 5 976 208 |
| fugue, `analyse` v1 (observations) | 7,62 | 1,77 | 28,58 | 23,96 | — (`report.json` 5 757 265) |
| prélude, `analyse` v1 (observations) | 6,22 | 1,56 | 28,67 | 23,79 | — (`report.json` 4 729 789) |

Tous les pics sont très loin des plafonds de 50 % ; aucun dépassement, donc aucun
arrêt propre à rapporter sur ces runs — le mécanisme d'arrêt (code nommé, staging
jeté, rien de promu) est celui du chantier 42 déjà validé sur les opéras et n'a
pas été re-déclenché ici. Aucun run lourd n'a été lancé en parallèle non borné.

## Budgets

- Rapport par défaut (traits seuls) : 1 361 582 o (prélude) et 1 329 848 o (fugue),
  ≤ 25 Mio (26 214 400 o) — tenu avec une marge large. Evidence complète fugue :
  5 976 208 o, également sous le plafond, bien qu'elle ne soit pas le produit par défaut.
- Temps mural ≤ 60 s : tenu sur les deux pièces (4,8–9,0 s selon le produit).
  **Portée** : ce sont deux pièces de 549/734 attaques, pas les deux plus gros
  opéras déjà validés au chantier 42 (David 56,89 s / Hippolyte 43,84 s en défaut
  léger, métriques publiées dans `compact-report-metrics.md`). La porte du défaut
  léger sur les opéras n'est pas re-prouvée ici ; elle reste celle du chantier 42,
  et aucun nouveau module détecteur n'a été ajouté par cette tâche (gel respecté).
- Temporaires après runs (dans le quota mesuré du chantier 42, espace imposé
  `$TMPDIR` = data/tmp) : staging des runs bornés **0 o** (promus puis purgés par
  le CLI), `anamu-runs` 3 983 o, dossier de travail r32 ~40 Mo (MIDI + rapports
  intermédiaires) — **purgé en fin de tâche** hors livrables ; seuls les rapports
  de confrontation du dossier `traits-confrontation/` sont livrés.

## Relecture des écarts contre les traits JSON

La grille (`confrontation-bwv846.md`) a été relue contre les `traits.json` réels
des deux runs par défaut et, pour la fugue, contre le payload des paires de
récurrence maximales du rapport v1 du même run sérialisé : sujet de 14 attaques
retrouvé en paires intra-piste à offset 0 (alto m. 1→14, m. 9→16 ; basses/ténor/
soprano analogues), fenêtres `exact_recurrence` limitées à 3 groupes, harmonie
fonctionnelle absente (`no_harmonic_evidence`, 0 arrivée sur les deux pièces).
Aucune contradiction relevée ; voir la grille pour le détail localisé.

## Limites de cette exécution

- K. 545/I non confronté : encodage kern refusé par le lecteur natif restreint
  (voir `traits-confrontation/references.md` R3 et lacune L5).
- Les deux pièces confrontées sont petites devant les opéras du chantier 42 :
  les métriques ci-dessus prouvent l'enveloppe et les budgets sur ce parcours,
  pas une nouvelle porte sur les opéras.
- Aucun nouveau jeu de tests unitaires (AGENTS.md) ; validation par exécution
  musicale réelle et relecture des sorties uniquement.
