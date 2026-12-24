# Confrontation générations LLM (depuis culturel) vs aveugles Gemini — 49 pièces

Métriques déterministes du 24 décembre 2026
(`corpus/pop/tools/confronter_generations.py`, sortie
`corpus/pop/genre/confrontation-generations.json`).
Aucun appel LLM dans la confrontation.

- Pièces confrontées : 49/49 (sans génération : aucune)
- Rubriques communes (moy.) : 10.0/10
- Horodatages : rappel 0.963, précision 0.972 (tolérance ±15 s)
- Tempo : {'concordant': 32, 'equivalent_niveau_double_demi': 7, 'divergent': 10, 'absent': 0}
- Accords : rappel moyen 0.444
- Paroles : 14 pièces avec phrases horodatées, couverture lexicale moyenne 0.898
- Proxy invention : 21 pièces avec ≥1 terme d'instrument sans programme GM au paquet

| Pièce | Rubr. communes | Rappel ts | Tempo | Rappel accords | Paroles (phrases/couv.) | Flags invention |
|---|---:|---:|---|---:|---|---|
| a01 | 10/10 | 1.0 | divergent | 0.417 | 0/None | — |
| a02 | 10/10 | 1.0 | concordant | 0.077 | 0/None | synthe |
| a04 | 10/10 | 0.963 | concordant | 0.308 | 83/1.0 | synthe |
| a05 | 10/10 | 1.0 | concordant | 0.556 | 0/None | — |
| a06 | 10/10 | 1.0 | concordant | 0.333 | 0/None | synthe |
| a08 | 10/10 | 1.0 | concordant | 0.167 | 0/None | synthe |
| a09 | 10/10 | 1.0 | concordant | 0.1 | 0/None | synthe |
| a10 | 10/10 | 1.0 | divergent | 0.133 | 0/None | synthe |
| a11 | 10/10 | 0.821 | concordant | 0.45 | 0/None | — |
| a13 | 10/10 | 1.0 | concordant | 0.778 | 91/1.0 | — |
| a14 | 10/10 | 1.0 | equivalent_niveau_double_demi | 0.4 | 0/None | synthe |
| a15 | 10/10 | 1.0 | concordant | 0.643 | 0/None | — |
| a16 | 10/10 | 1.0 | equivalent_niveau_double_demi | 0.444 | 0/None | — |
| a18 | 10/10 | 1.0 | concordant | 0.5 | 0/None | — |
| a19 | 10/10 | 1.0 | divergent | 0.455 | 0/None | — |
| a20 | 10/10 | 1.0 | equivalent_niveau_double_demi | 0.429 | 0/None | synthe |
| a22 | 10/10 | 1.0 | concordant | 0.417 | 0/None | — |
| a23 | 10/10 | 1.0 | concordant | 0.5 | 0/None | — |
| a25 | 10/10 | 1.0 | divergent | 0.615 | 0/None | synthe |
| a26 | 10/10 | 1.0 | divergent | 0.105 | 0/None | synthe |
| a27 | 10/10 | 1.0 | divergent | 0.538 | 0/None | — |
| a28 | 10/10 | 1.0 | concordant | 0.556 | 0/None | — |
| a30 | 10/10 | 0.323 | concordant | 0.118 | 0/None | synthe |
| a31 | 10/10 | 1.0 | concordant | 0.292 | 0/None | — |
| a32 | 10/10 | 1.0 | concordant | 0.308 | 0/None | — |
| a33 | 10/10 | 1.0 | equivalent_niveau_double_demi | 0.5 | 0/None | — |
| a35 | 10/10 | 1.0 | divergent | 0.545 | 58/1.0 | — |
| a36 | 10/10 | 1.0 | concordant | 0.3 | 87/0.286 | — |
| a37 | 10/10 | 1.0 | concordant | 0.667 | 82/1.0 | — |
| a38 | 10/10 | 1.0 | divergent | 0.4 | 88/1.0 | synthe |
| a39 | 10/10 | 0.933 | concordant | 0.357 | 0/None | synthe |
| a40 | 10/10 | 1.0 | equivalent_niveau_double_demi | 0.5 | 0/None | synthe |
| a41 | 10/10 | 1.0 | concordant | 0.778 | 0/None | synthe |
| a42 | 10/10 | 1.0 | equivalent_niveau_double_demi | 0.438 | 0/None | — |
| a43 | 10/10 | 1.0 | concordant | 0.4 | 95/None | — |
| a44 | 10/10 | 1.0 | divergent | 0.125 | 7/1.0 | synthe |
| a45 | 10/10 | 0.97 | concordant | 0.375 | 0/None | — |
| a46 | 10/10 | 1.0 | concordant | 0.364 | 0/None | — |
| a47 | 10/10 | 0.917 | concordant | 0.6 | 0/None | — |
| a48 | 10/10 | 1.0 | concordant | 0.462 | 36/1.0 | — |
| a49 | 10/10 | 1.0 | concordant | 0.556 | 68/1.0 | — |
| a50 | 10/10 | 1.0 | concordant | 0.636 | 90/1.0 | — |
| a51 | 10/10 | 1.0 | divergent | 0.25 | 0/None | synthe |
| a52 | 10/10 | 1.0 | concordant | 0.875 | 0/None | synthe |
| a53 | 10/10 | 1.0 | concordant | 0.625 | 122/0.818 | — |
| a54 | 10/10 | 1.0 | equivalent_niveau_double_demi | 0.538 | 35/1.0 | synthe |
| a55 | 10/10 | 1.0 | concordant | 0.75 | 38/0.571 | synthe |
| a56 | 10/10 | 1.0 | concordant | 0.571 | 0/None | — |
| a57 | 10/10 | 0.278 | concordant | 0.5 | 0/None | synthe |

Limites : les métriques mesurent la présence de faits datés et de noms
d'accords, pas la justesse musicale des interprétations ; le proxy
d'invention est une liste de contrôle lexicale (synonymes français/GM
non couverts possibles). La relecture qualitative pièce par pièce
reste le complément de cette grille.
