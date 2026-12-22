# Contrôle genre pop — couverture fermée et échantillon relu (chantier 57)

Source : `couverture.json` + `controle.json` (générés par `pop_genre_annotate.py --mode couverture`). Date : 2026-12-22.

## Couverture

- Total : 1331 (= 646 documentées + 685 inconnus motivés)
- Par méthode : assistant_llm_relu_humain=1058, regle_automatique=273
- Par confiance : 0.3=685, 0.4=2, 0.45=91, 0.5=178, 0.55=123, 0.6=20, 0.65=229, 0.75=3
- Vérifications indépendantes revendiquées : 0 (toute étiquette vérifiée exige une source indépendante citée dans sources.json + contrôle humain publié)

| genre | sous-genre | méthode | nombre |
|---|---|---|---|
| country | country_pop | assistant_llm_relu_humain | 20 |
| country | country_rock | regle_automatique | 5 |
| country | country_traditionnel | assistant_llm_relu_humain | 3 |
| dance_electronique | edm_festival | assistant_llm_relu_humain | 30 |
| inconnu_motive | None | assistant_llm_relu_humain | 685 |
| pop | pop_ballade | assistant_llm_relu_humain | 85 |
| pop | pop_folk | assistant_llm_relu_humain | 5 |
| pop | pop_rock | assistant_llm_relu_humain | 56 |
| pop | pop_rock | regle_automatique | 136 |
| rap_hiphop | rap_melodique | assistant_llm_relu_humain | 4 |
| rap_hiphop | rap_pop | assistant_llm_relu_humain | 5 |
| rap_hiphop | rap_rock | assistant_llm_relu_humain | 7 |
| rap_hiphop | trap | assistant_llm_relu_humain | 20 |
| rap_hiphop | trap | regle_automatique | 132 |
| rb_soul | rb_ballade | assistant_llm_relu_humain | 6 |
| rb_soul | rb_contemporain | assistant_llm_relu_humain | 11 |
| rock | rock_doux | assistant_llm_relu_humain | 6 |
| rock | rock_pop | assistant_llm_relu_humain | 115 |

Inconnus motivés par raison fermée :

- `catalogue_muet_criteres_non_observables` : 353
- `sources_imprecises_sans_criteres_observables` : 238
- `cas_limite_non_tranche_par_les_regles_v1` : 88
- `sources_contradictoires_sans_departage_humain` : 6

## Échantillon de contrôle

- Tirage déterministe : random.Random(20261222).sample(identites_triees, max(ceil(0.10*n),1)) par strate (genre, methode) triée, sans remise ; strates de taille ≤10 tirées en totalité ; complément rng.choice sur restants triés jusqu'à ≥130 (seed 20261222)
- Échantillon : 142 chansons (≥130, ≥10 % par strate genre×méthode, totalité des strates ≤10)
- Relecteur nommé indépendant : None (statut : en_attente_relecture_humaine_nommee)
- Taux d'accord global : None — verdicts humains consignés : 0 (null = aucun verdict nommé consigné ; jamais calculé depuis les propositions)

Par famille :

- country : 8/28 échantillonnées ; taux d'accord None
- dance_electronique : 3/30 échantillonnées ; taux d'accord None
- inconnu_motive : 69/685 échantillonnées ; taux d'accord None
- pop : 29/282 échantillonnées ; taux d'accord None
- rap_hiphop : 18/168 échantillonnées ; taux d'accord None
- rb_soul : 2/17 échantillonnées ; taux d'accord None
- rock : 13/121 échantillonnées ; taux d'accord None

Désaccords classés (échantillon, catégories fermées) :

- `erreur_annotateur` : 118
- `ambiguite_taxonomie` : 16
- `source_contradictoire` : 8

classement déterministe des désaccords préexistants (voir classer_desaccord) ; pas un verdict humain : quand un relecteur consignera, sa categorie_desaccord par témoin prévaudra et ce comptage sera republié.
