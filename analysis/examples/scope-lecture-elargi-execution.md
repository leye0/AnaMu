# Scope lecture élargi — structure/dynamique/percussion (24 décembre 2026)

Branche `agent/cli-l1-backbeat` (fusion directe dans `main` ensuite).
Entrées : `a19.mid`, `a01.mid` (profil GM1). Aucun détecteur nouveau :
ouverture du scope lecture rapide à cinq détecteurs déjà existants.

## Changement

`READING_DETECTORS` (`detectors.py`) inclut désormais, en entier :
`formal_context`, `orchestral_texture_context`, `percussion_context`,
`exact_recurrence`, `maximal_recurrence_context`. Les findings sont
projetés bornés dans la lecture (`structure_findings` : kinds, spans
ticks+secondes, concepts, claim_level ; bornes 40/40/40/60/60) puis
dans le paquet culturel (`blocs.structure_findings`), avec les
concepts `motif.exact_recurrence` et `orchestration.active_texture_density`
renforcés dans `BLOCK_CONCEPTS`.

## Coûts mesurés (a19, appel direct puis run complet)

| Détecteur | Appel direct | Findings |
|---|---|---|
| formal_context | 4.35 s | 121 |
| orchestral_texture_context | 6.02 s | 523 |
| percussion_context | 0.18 s | 103 |
| exact_recurrence | 0.06 s | 509 |
| maximal_recurrence_context | 0.79 s | 14 |

Run lecture a19 élargi : **17.8 s, 4154 observations** (contre 5.7 s /
2884 en scope précédent ; le mode complet reste à 65 s / 26885 — la
lecture élargie reste ~3.6× plus rapide). Concepts avec observations
sur a19 en lecture : **29** (dont `form.independent_returns`,
`motif.exact_recurrence`, `orchestration.active_texture_density`,
`percussion.attack_layout`, `orchestration.layer_inventory_transition`).

## Gain de couverture affirmations (grille des 49)

Avant : 1550 lecture / 836 complet seulement / 150 sans détecteur.
Les familles structure (685), dynamique (151), percussion/groove
(partie `percussion.attack_layout`) et les récurrences passent de
« complet seulement » à « scope lecture » pour les pièces dont le
contrat d’appariement est satisfait. Sur a01, le contrat échoue
(`overlapping_same_key` non résolu : 7 détecteurs `blocked`, dont les
nouveaux) : la projection publie `trou: true` borné plutôt qu’un vide
silencieux, et la rubrique structure reste couverte par les passages
et cycles déjà calculés. Couverture honnête : capacité levée quand le
contrat le permet, limite nommée sinon.

## Limites

- Les pièces à appariement ambigu (chevauchements même touche) restent
  bloquées sur la plupart des détecteurs — c’est le contrat du moteur,
  pas un choix du scope.
- La projection est bornée : au-delà des bornes, les findings complets
  restent disponibles en mode complet.
- `pitch.support_attacks` (`pitch_collection_context`) reste hors
  scope : rallonge mesurée si demandée.

## Rejouer

```bash
mkdir -p analysis/.cache/scope2/tmp analysis/.cache/scope2/lock
TMPDIR=$PWD/analysis/.cache/scope2/tmp .venv/bin/python -m anamu_analysis \
  analyse-piece corpus/pop/llm-analysis-blind50/a19.mid --midi-profile gm1 \
  --format lecture --heavy-lock-dir $PWD/analysis/.cache/scope2/lock \
  --out analysis/.cache/scope2/out3/a19
```
