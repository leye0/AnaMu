# Confrontation des traits AnaMu à des analyses exhaustives publiées — BWV 846

Tâche `r32-confrontation-analyses-exhaustives` (chantier 40). Question : les traits
produits par `analyse-piece` (rapport par défaut, traits seuls) ressemblent-ils aux
éléments d'analyses exhaustives publiées sur des morceaux classiques ?

Ce dossier ne contient **aucune copie d'œuvre ni d'extrait d'analyse** au-delà de ce
que la licence/provenance permet : uniquement des références tracées (titre, auteur/
publication, locator, licence d'usage des extraits), une grille élément publié →
trait AnaMu (`confirmé` / `partiel` / `absent` / `contradictoire`, justification
localisée en ticks/mesures), et les métriques des runs bornés qui ont produit les traits.

Fichiers :

- `references.md` — corpus de références sourcées épinglées par blob Git / URL vérifiée.
- `confrontation-bwv846.md` — grille de confrontation sur **deux morceaux classiques
  documentés** (prélude et fugue du BWV 846), lecture des écarts contre les traits JSON.
- `confrontation-bwv846.json` — même grille en données structurées (machine-readable),
  produite par `validation/r32_confrontation.py` depuis les rapports réels.
- `lacunes.md` — liste explicite des lacunes alimentée par les écarts. Aucun palier
  AVANCEMENT n'est relevé sur la seule confrontation.
- `../r32-confrontation-execution.md` — compte rendu d'exécution réelle (commandes,
  enveloppe RAM/CPU ≤ 50 %, sérialisation, tailles, temporaires purgés).

Reproduction : `python3 analysis/validation/r32_confrontation.py` (voir l'en-tête du
script ; il ré-exécute les deux runs bornés sérialisés et réécrit les JSON/MD du dossier).
