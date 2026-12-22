# R52 — Sonde moteur : routage, rôles écrits, objectifs, harmonie

Durée mesurée : 3.18 s. Run compose() borné (skip_reanalyse explicite, $TMPDIR), seed 52.

## Routage par reconnaissance validée

- genre routé : `rock_funk` (concept `style.profil_rock_funk`, unité prouvée `r52_backbeat_kit_rock_mesure`) ; patrons par section {'S1': 'rock_intro', 'S2': 'rock_couplet', 'S3': 'rock_refrain', 'S4': 'rock_bridge', 'S5': 'rock_refrain'}
- touches canal 9 relues au MIDI : [36, 38, 42, 46] ; signatures de temps : [[0, 4, 4], [7680, 3, 4], [13440, 4, 4], [17280, 6, 8], [20640, 4, 4]]

## Objectifs mélodiques et harmonie

- objectifs par section : {'S1': 'generique', 'S2': 'generique', 'S3': 'gouverne', 'S4': 'generique', 'S5': 'generique'} (sections sans objectif nommées génériques au plan et au run-report)
- rotations harmoniques : [{'section_id': 'S1', 'nom': 'prolongation_tonique', 'statut': 'prouvee'}, {'section_id': 'S2', 'nom': 'descente_tierces', 'statut': 'prouvee'}, {'section_id': 'S3', 'nom': 'retour_sous_mediante', 'statut': 'prouvee'}, {'section_id': 'S4', 'nom': 'prolongation_tonique', 'statut': 'prouvee'}, {'section_id': 'S5', 'nom': 'descente_tierces', 'statut': 'prouvee'}] (unités prouvées citées par position ; cycle I–pred–V bouclé absent du défaut)
- repli générique compté : generic_unproven_total=0, generic_fallback_slots=0 (motif publié par emplacement)

## Contre-cas

```json
{
 "contre_cas": {
  "pop": {
   "status": "failed",
   "error": "plan_rejected: style non identifiable : genre_r52 : 'pop' sans profil validé r52 — « style non identifiable » : genres routables ['samba_bossa', 'jazz_blues', 'rock_funk', 'moderne_film_voix', 'classique_personnel'] seul",
   "refuse": true
  },
  "objectif_invalide": {
   "refuse": true,
   "motif": "objectif mélodique invalide : melodic_objectives.S1.contour : 'invente' hors contours nommés ['ascendant', 'descendant', 'arc', 'conjoint', 'repetitif', 'sautant', 'ondulant']"
  },
  "repli": {
   "generic_total": 4,
   "fallback_slots": 4,
   "executable": true
  }
 },
 "erreurs": []
}
```
