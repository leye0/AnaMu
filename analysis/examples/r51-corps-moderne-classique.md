# R51 — Corps entier moderne et classique : forme chanson + solo écrit, sonate Mozart gouvernée par les unités prouvées

Garde-fou borné `analysis/validation/r51_body_genres_guard.py` (mode par défaut) : deux demandes sur le code produit (`composition_plan` paramètre `genre_body_template`, `composition_generation`), plans relus par position, MIDI générés puis relus indépendamment (mido). Gabarits déclarés au plan, jamais détectés ; samba/rock sans preuve r50, jamais promus par analogie (patron hors vocabulaire fermé refusé). Pièces finales : tâche suivante r51-piece-moderne-classique.

## Piece moderne — forme chanson, solo flute

- Plan exécutable, réalisation `proposed`, MIDI 5919 o (sha256 `15cb94d0e3670ffcc28bc11ab0f7b9492aa52abca9af697fd4321c7f954546c8`), signatures de temps MIDI `[(0, 4, 4), (23040, 3, 4), (30240, 4, 4)]`.
- Forme nommée par position : `['intro', 'couplet', 'refrain', 'bridge', 'refrain']`.
- generic_unproven corps entier hors queue de cadence citée : **6/33 (0.1818)** (seuil ≤ 0.25) ; total brut 6/40.

| Section | Nom gabarit | Créneaux | Génériques | Queue citée | Génériques corps (hors queue) | Slots corps |
|---|---:|---:|---:|---|---:|---:|
| `S1` | intro | 8 | 1 `[0]` | 1 `['V']` | 1 `[0]` | 7 |
| `S2` | couplet | 8 | 1 `[0]` | 1 `['ii']` | 1 `[0]` | 7 |
| `S3` | refrain | 8 | 1 `[0]` | 1 `['V']` | 1 `[0]` | 7 |
| `S4` | bridge | 8 | 1 `[0]` | 1 `['ii']` | 1 `[0]` | 7 |
| `S5` | refrain | 8 | 2 `[0, 4]` | 3 `['ii', 'V', 'I']` | 2 `[0, 4]` | 5 |

- Détail genre : `[{"section_id": "S1", "key": "refrain", "nom": "intro", "themes": [], "solo_ecrit": null, "meter_changes": [], "evaluation_cadence": "half", "labels": ["I", "ii", "V", "I", "ii", "V", "I", "V"]}, {"section_id": "S2", "key": "episode-1", "nom": "couplet", "themes": [], "solo_ecrit": null, "meter_changes": [{"position": 4, "numerator": 3, "denominator": 4, "scope": "intra_section"}], "evaluation_cadence": null, "labels": ["I", "ii", "V", "I", "ii", "V", "I", "ii"]}, {"section_id": "S3", "key": "refrain", "nom": "refrain", "themes": [{"nom": "refrain", "start": 0, "end": 8, "region": "tonique", "region_tonic_pc": 0, "end_label": "V"}], "solo_ecrit": null, "meter_changes": [], "evaluation_cadence": null, "labels": ["I", "ii", "V", "I", "ii", "V", "I", "V"]}, {"section_id": "S4", "key": "episode-2", "nom": "bridge", "themes": [], "solo_ecrit": {"partie": "flute", "start": 0, "end": 8, "mode": "silence_autres", "mesures": 8, "autres_parties": ["drums", "guitar", "piano"], "patterns_autres": {"drums": "silence", "guitar": "silence", "piano": "silence"}, "pattern_soliste": "arpege"}, "meter_changes": [], "evaluation_cadence": null, "labels": ["I", "ii", "V", "I", "ii", "V", "I", "ii"]}, {"section_id": "S5", "key": "refrain", "nom": "refrain", "themes": [], "solo_ecrit": null, "meter_changes": [], "evaluation_cadence": "authentic", "labels": ["I", "ii", "V", "I", "ii", "ii", "V", "I"]}]`

- Solo MIDI : `[{"section_id": "S4", "partie": "flute", "mode": "silence_autres", "start_position": 0, "end_position": 8, "mesures": 8, "span_quarters": [[95, 1], [127, 1]], "events_by_part_in_span": {"flute": 32}, "verified": true}]`

- Signatures relues : `{"meter_changes_plan": [{"section_id": "S2", "scope": "intra_section", "position": 4, "start_quarters": [48, 1], "numerator": 3, "denominator": 4}, {"section_id": "S3", "start_quarters": [63, 1], "numerator": 4, "denominator": 4}]}`

## Sonate classique — violon/piano, Mozart (forme sonate)

- Plan exécutable, réalisation `proposed`, MIDI 4691 o (sha256 `5ff9d04911b887271bda8a18fa593606e421ccee884d6663dff8b3ee7616c9af`), signatures de temps MIDI `[(0, 4, 4)]`.
- Forme nommée par position : `['exposition', 'developpement', 'reexposition']`.
- generic_unproven corps entier hors queue de cadence citée : **3/43 (0.0698)** (seuil ≤ 0.25) ; total brut 3/48.

| Section | Nom gabarit | Créneaux | Génériques | Queue citée | Génériques corps (hors queue) | Slots corps |
|---|---:|---:|---:|---|---:|---:|
| `S1` | exposition | 16 | 1 `[0]` | 1 `['V']` | 1 `[0]` | 15 |
| `S2` | developpement | 16 | 1 `[0]` | 1 `['ii']` | 1 `[0]` | 15 |
| `S3` | reexposition | 16 | 1 `[0]` | 3 `['ii', 'V', 'I']` | 1 `[0]` | 13 |

- Détail genre : `[{"section_id": "S1", "key": "exposition", "nom": "exposition", "themes": [{"nom": "theme_1", "start": 0, "end": 8, "region": "tonique", "region_tonic_pc": 7, "end_label": "ii"}, {"nom": "theme_2", "start": 8, "end": 16, "region": "dominante", "region_tonic_pc": 2, "end_label": "V"}], "solo_ecrit": null, "meter_changes": [], "evaluation_cadence": "half", "labels": ["I", "ii", "V", "I", "ii", "V", "I", "ii", "V", "I", "ii", "V", "I", "ii", "V", "V"]}, {"section_id": "S2", "key": "developpement", "nom": "developpement", "themes": [{"nom": "motif_developpement", "start": 0, "end": 16, "region": "developpement", "region_tonic_pc": null, "end_label": "ii"}], "solo_ecrit": null, "meter_changes": [], "evaluation_cadence": null, "labels": ["I", "ii", "V", "I", "ii", "V", "I", "ii", "V", "I", "ii", "V", "I", "ii", "V", "ii"]}, {"section_id": "S3", "key": "reexposition", "nom": "reexposition", "themes": [{"nom": "theme_1_reprise", "start": 0, "end": 8, "region": "tonique", "region_tonic_pc": 7, "end_label": "ii"}, {"nom": "theme_2_reprise", "start": 8, "end": 16, "region": "tonique", "region_tonic_pc": 7, "end_label": "I"}], "solo_ecrit": null, "meter_changes": [], "evaluation_cadence": "authentic", "labels": ["I", "ii", "V", "I", "ii", "V", "I", "ii", "V", "I", "ii", "V", "I", "ii", "V", "I"]}]`

- Signatures relues : `{"exposition_end_label": "V", "finale_cadence": "authentic"}`

## Limites

- Formes déclarées au plan (paramètre `genre_body_template`), jamais détectées dans une œuvre ; samba/rock sans preuve (extension_r50 du vocabulaire) : aucun patron ni pièce promus.
- Le taux hors queue exclut uniquement la queue de cadence citée par section (derniers créneaux gouvernés par `cadence_schema_arrivee`) ; tout le reste du corps compte, repli générique inclus.
- Aucune acceptation musicale revendiquée : écoute et pièces finales relèvent de la tâche suivante.
