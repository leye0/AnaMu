# C26/C28 — Comparaison de réalisations sous intentions déclarées

## Contrat commun

Le module `counterpoint_intent.py` et la commande `anamu-analyze counterpoint-compare SPEC.json --out DOSSIER` évaluent des événements existants, sans générer de musique. La spécification désigne le chemin, le format `midi` (profil GM1 explicite) ou `kern`, la fenêtre de ticks, les deux lignes de cantus et de contrepoint, et facultativement les autres lignes du contexte. Une fenêtre qui coupe un événement, une adresse non monophonique, des gates MIDI ambiguës ou un dépassement de budget bloquent la réalisation, sans réparation. Les notes, identités, empreinte du fichier et graphies disponibles sont conservées.

Le profil explicite `first_species` ou `florid` réutilise C04–C07 et leurs contraintes C02 ; les contrôles individuels peuvent être désignés comme objectifs. Les autres objectifs : `terminal_bass` (classe littérale du grave au terme), `scope_closure` (fins communes des lignes actives sélectionnées), `modal_rotation` (collection, écarts et appuis terminaux, C12), `tonal_arrival` (formes candidates du noyau partagé), `proportional_prefix` (C17, rapport d'attaques et durées, exception terminale déclarable) et `motif` (fenêtre affine exacte ou réécriture bornée du domaine D03, éventuellement placée à la frontière terminale). La comparaison porte sur les mêmes événements et le même contexte déclaré, pas sur un mélange d'observations issues d'horloges ou de fenêtres différentes. Le contexte de texture peut modifier la preuve harmonique, sans changer le verdict du profil de paire.

Exemple de spécification (les coordonnées sont à adapter à une source réelle) :

```json
{
  "candidates": [
    {"id":"A","path":"source.mid","format":"midi","span_ticks":[0,7680],
     "cantus":"track:1:channel:3","mobile":"track:1:channel:1"}
  ],
  "intent":{
    "profile":"first_species",
    "profile_options":{"require_clausula":true},
    "goals":[{"id":"fin","kind":"style_rule","rule":"closing"},
             {"id":"grave","kind":"terminal_bass","pc":0}]
  }
}
```

Les statuts sont soutenu, conflit littéral et non démontré ; l'absence d'une forme candidate ou d'une correspondance motivique ne prouve pas son impossibilité. Une comparaison de préférence exige même cantus chromatique, même horloge relative en noires et même portée, même base intervallique, même graphie quand disponible. Les avantages opposés constituent un compromis ; sinon une preuve manquante rend la comparaison indéterminée. La dominance sur les objectifs choisis ne signifie pas conformité globale, qualité esthétique ou style historique. Les deux profils et les autres objectifs restent disponibles séparément. Aucun seuil appris sur un corpus.

## Exécution native examinée

[Run 48233767797](https://github.com/leye0/AnaMu/actions/runs/48233767797), job 148063724436, commit 623a750527667296b674293bd3a8e34bfaf62717, quatre exécutions CLI, dix réalisations de musique existante, comparaisons de sources épinglées (script `analysis/validation/c26_c28_native.py`). Le parcours musical général 48233767779 réussit aussi.

- MUTH-150, même basse/cantus expérimentale, trois projections des autres voix. Canal 1 : quatre consonances, fin parfaite compatible, mais clausula conjointe contredite ; canal 2 : quatre consonances, fin exigée contredite ; canal 0 : une dissonance et fin contredite. La projection 1 domine les deux autres sur les objectifs déclarés et 2 domine 0 ; aucun des trois profils globaux n'est satisfait. Ce n'est pas un jugement sur l'étude à quatre voix.
- Même source, même paire 3/1 : l'ajout des deux autres lignes fait apparaître deux arrivées harmoniques candidates, dont une vers do à la fin, contre aucune dans la projection seule. La clausula de paire reste contredite et la basse terminale do reste soutenue. Le contexte manquant n'est pas traité comme preuve d'un mauvais accord.
- Josquin, Agnus II (ticks 201600–297600), même superius pris comme référence, altus et bassus comparés avec les trois voix actives dans le contexte. Rapports 3:1 (23 rangs, durées exactes) et 3:2 (47 rangs, dernière durée 3840 au lieu de 1920) confirmés ; les deux exigences de rapport délibérément opposées créent un compromis, et non une préférence universelle. Les deux rotations dorienne sur ré et lydienne sur fa ont des appuis terminaux dans la même collection diatonique. Basse finale ré et fin commune soutenues ; motif exact de huit attaques retrouvé de chaque côté ; forme tonale terminale sur ré non démontrée. Les deux contraintes expérimentales de contrepoint fleuri sont en conflit, notamment un saut supérieur au seuil de sept demi-tons dans chaque projection. Le canon n'est pas un exercice d'espèces.
- BWV 846, projection explicite des trois spines monophoniques 1,2,4 (spine 3 avec accord-barrière omise). Référence des 14 premières attaques de la basse : trois transformations strictes et cinq réécritures au ténor, quatre strictes et une réécriture au soprano. Exemple ténor : 12 ancres sur 14, deux éditions de grille, rangs source 85–110 / réponse 204–233 ; exemple soprano : sept ancres, neuf éditions, source 85–110 / réponse 260–281. Les nombres ne certifient pas une identité thématique. La comparaison ténor/soprano reste indéterminée (profil ou arrivée), et deux comparaisons avec un autre cantus sont refusées comme référence différente.

Les rapports de C15, C19, C20 et C25 apportent les alternatives hiérarchiques, les permutations de dispositions, et le contraste écrit/MIDI ; le comparateur ne remplace pas ces preuves et refuse la dominance entre bases distinctes. C26/C28 sont opérationnels pour les réalisations soumises, critères explicites et preuves musicales partagées. L'appréciation esthétique, les styles exhaustifs, l'alignement perceptif et la recherche/génération automatique de réalisations restent hors périmètre. Aucune source musicale, suite de tests, CI existante ou génération de production modifiée.
