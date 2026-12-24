# Première verticale L1 — trait `rythme.backbeat_caisse_claire` projeté en lecture rapide

Exécution locale du 23 décembre 2026, branche `agent/cli-l1-backbeat`.
profil GM1 déclaré, `--format lecture` (scope `reading`, ~9 s/pièce).
Aucune suite de test créée ou exécutée ; vérifications par parcours réels
et relecture des sorties.

## Ce qui est branché

`analyse-piece --format lecture` produit désormais, en plus du discours
interprétatif et des observations détaillées, un résultat du trait
déclaratif L1 `rythme.backbeat_caisse_claire` (définition en données
`analysis/knowledge/language/traits/rythme.backbeat_caisse_claire.json`,
v0.1.0), projeté des findings **déjà émis** par `rhythmic_context`
(`backbeat_placement_context` / `pulse_level_backbeat_context`) :

- `lecture.json` → `payload.l1_trait_results[0]` : document
  `resultat_trait` conforme au sous-schéma
  `analysis/knowledge/language/schema.json#/$defs/resultat_trait`
  (vérifié champ par champ : requis présents, champs hors schéma absents,
  `present`/`absent` toujours avec `valeur`+`effectifs`, `indetermine`
  toujours avec motif fermé, secondes toujours avec conversion nommée).
- `lecture.md` → section « Traits déclaratifs L1 » dans `<details>`,
  phrase L2 produite depuis le seul résultat.

Le projecteur (`analysis/anamu_analysis/l1_backbeat.py`) ne contient
aucune règle musicale nouvelle : il lit la définition du trait (seuil
0,5 sourcé `style.backbeat_rock`, touches 38/40, portée 4/4 complète,
GM1 requis), compte les mesures 4/4 complètes contenant une attaque de
caisse claire candidate (dénominateur propre au trait, recompté depuis
les notes déjà lues) et les mesures où le détecteur a produit un candidat
`backbeat_2_4` ou `half_time_3` (numérateur).

## Résultats mesurés

| Pièce | Statut | Ratio | Mesures avec backbeat / éligibles | Frappe GM38 médiane |
|---|---|---|---|---|
| a19 (GM1) | `present` | 0.9053 | 86 / 95 (105 mesures 4/4 explicites) | 2 |
| a19 (profil `unknown`) | `indetermine` | — | motif `profil_non_gm1` | — |

a19 : 86 spans de preuve publiés en ticks **et** en secondes
`backbeat_2_4`/`half_time_3` au niveau de la noire écrite — les appuis
(`pulse_level_backbeat_context`, hors portée de ce trait, qui vise les
temps 2 et 4 de la noire écrite) : le statut `absent` est donc une
conclusion **du trait**, pas une affirmation d'absence de backbeat perçu.
La phrase le dit (« présence non atteinte au seuil du trait »).

Phrase L2 produite sur a19 :

> Backbeat de caisse claire sur les temps 2 et 4 dans 86 mesures sur 95
> éligibles (ratio 0.9053 >= seuil 0.5 ; frappe GM38 médiane 2), spans
> ticks 24960-217920 (secondes 32.1-275.8 s par tempo écrit au fichier)
> — présence mesurée au seuil du trait (backbeat_placement_context /
> rhythmic_context, touches 38/40, canal 9 déclaré)

## Limites assumées

- Un seul trait branché sur les 24 définitions L1 ; les 15 traits dont
  le détecteur source est déjà en scope lecture restent à projeter
  (même patron), les 9 autres attendent leurs détecteurs ou une décision
  `hors_perimetre` nommée.
- Le couple `(backbeat_placement_context, rhythmic_context)` n'a toujours
  pas d'entrée dans l'inventaire fermé des 44 couples du lexique r59 :
  le gabarit reste « proposé », consigné dans la définition du trait.
- La projection est additive : si elle échoue, `l1_trait_results`
  contient un résultat `indetermine`/`autre_motif_nomme` et la lecture
  historique est inchangée.

## Rejouer

```bash
mkdir -p analysis/.cache/l1-bb/tmp analysis/.cache/l1-bb/lock
TMPDIR=$PWD/analysis/.cache/l1-bb/tmp .venv/bin/python -m anamu_analysis \
  analyse-piece corpus/pop/llm-analysis-blind50/a19.mid --midi-profile gm1 \
  --format lecture --heavy-lock-dir $PWD/analysis/.cache/l1-bb/lock \
  --out analysis/.cache/l1-bb/out/a19
```
