# R52 — Classifieur de style borné : traits mesurés/contraires, refus nommé

Classifieur déterministe à règles explicites (aucun modèle opaque, aucun LLM), construit sur les profils mesurés de `r52-style-study/profils.json`. Seuils et règles ci-dessous sont publiés dans le script avant toute mesure de cette tâche.

## Seuils et règles publiés avant mesure

- refus nommé : **« style non identifiable »** si notes=0 (silence), notes < 20 (entrée trop courte), aucun genre éligible, meilleur score < 0.5, ou marge < 0.15 (ambiguïté).
- score(genre) = (poids validants − pénalités contraires) / max validants du genre, borné [0, 1].
- confidence = min(plafond, 0.5×score + 0.5×marge), non probabiliste ; plafond 0.49 si le profil du genre repose sur n≤1 témoin, sinon 0.85.
- détecteurs exclus, nommément : `orchestral_texture_context` (registre, recouvre tous les genres ; coût mesuré en amont 52,07 s sur 1400 notes contre 1,55 s pour `rhythmic_context`), `formal_context` (blocs 10–640 partout), `percussion_context` (la lecture canal 9 brute suffit).
- limite de réutilisation : seuils dérivés des distributions des profils publiés sur les mêmes témoins nommés — les taux ci-dessous sont une re-reconnaissance de ces témoins, pas une généralisation disjointe. Seuls les 11 témoins opéra sont disjoints (hors profils, évalués `classique`).
- `pop` n'est pas un verdict possible (aucun MIDI pop mesurable au dépôt, genre non vérifié : voir profils) ; le contre-cas « classique → pop » est vérifié contre le proxy défini `rock/funk` (+ `samba/bossa`).

### samba/bossa (max validants 6, profil n=1)
- +3 `S_clave76_present` : touche canal 9 GM76 présente (discriminant)
- +1 `S_touches_2_a_4` : 2 <= touches canal 9 distinctes <= 4
- +1 `S_swing_droit` : swing_ratio_nominal_mediane mesuré dans [0.9, 1.1]
- +1 `S_sans_backbeat` : backbeat non mesuré ou < 0.5
- −2 `S_swing_inegal_contraire` (contraire) : swing >= 1.5
- −2 `S_backbeat_rock_contraire` (contraire) : touche 38 et backbeat >= 0.5
- −2 `S_sans_canal9_contraire` (contraire) : aucune touche canal 9

### jazz/blues (max validants 7, profil n=7)
- +3 `J_swing_inegal` : swing_ratio_nominal_mediane >= 1.5 (discriminant)
- +1 `J_touches_riches` : touches canal 9 distinctes >= 5
- +1 `J_backbeat` : backbeat_presence >= 0.5
- +1 `J_pivot_tonal` : pivot_tonal_presence >= 1
- +1 `J_touches_presentes` : touches canal 9 distinctes >= 3
- −2 `J_clave_contraire` (contraire) : clave GM76 présente
- −1 `J_aucun_rythme_contraire` (contraire) : aucune touche canal 9 et swing non mesuré
- −1 `J_kit_rock_droit_contraire` (contraire) : kit exactement {36,38,42} avec swing dans [0.9, 1.1]

### rock/funk (max validants 8, profil n=6)
- +3 `R_backbeat` : backbeat_presence >= 0.5 (discriminant)
- +1 `R_swing_droit` : swing mesuré dans [0.9, 1.1]
- +2 `R_kick_snare_36_38` : touches 36 et 38 présentes au canal 9
- +1 `R_frappe_gm38` : backbeat_frappe_gm38_mediane >= 2
- +1 `R_touches_3_a_4` : 3 <= touches canal 9 distinctes <= 4
- −3 `R_swing_inegal_contraire` (contraire) : swing >= 1.5
- −2 `R_clave_contraire` (contraire) : clave GM76 présente
- −2 `R_sans_canal9_contraire` (contraire) : aucune touche canal 9
- −1 `R_horloge_contraire` (contraire) : horloge_changements >= 2

### moderne/film/voix (max validants 9, profil n=4)
- +3 `M_horloge` : horloge_changements >= 2 (discriminant)
- +1 `M_pulse` : pulse_relations >= 16
- +1 `M_pivot2` : pivot_tonal_presence >= 2
- +1 `M_sans_canal9` : aucune touche canal 9
- +1 `M_swing_droit` : swing mesuré dans [0.9, 1.1]
- +2 `M_pulse_et_pivot` : pulse >= 16 et pivot >= 2 (discriminant conjoint)
- −2 `M_backbeat_contraire` (contraire) : backbeat_presence >= 0.5
- −2 `M_clave_contraire` (contraire) : clave GM76 présente
- −1 `M_swing_inegal_contraire` (contraire) : swing >= 1.5

### classique (max validants 5, profil n=1)
- +2 `C_absence_canal9_backbeat` : aucune touche canal 9 et backbeat non mesuré ou < 0.5
- +2 `C_pulse` : pulse_relations >= 16 (discriminant positif)
- +1 `C_pivot` : pivot_tonal_presence >= 1
- −2 `C_canal9_contraire` (contraire) : au moins une touche canal 9
- −2 `C_backbeat_contraire` (contraire) : backbeat_presence >= 0.5
- −1 `C_swing_inegal_contraire` (contraire) : swing >= 1.5
- −2 `C_horloge_contraire` (contraire) : horloge_changements >= 2
- −2 `C_pivot2_contraire` (contraire) : pivot_tonal_presence >= 2

## Taux par genre (aucun taux global)

| genre attendu | n | reconnus | refusés | confondus | taux reconn. | taux refus | taux confusion |
|---|---|---|---|---|---|---|---|
| samba/bossa | 1 | 1 | 0 | 0 | 1 | 0 | 0 |
| jazz/blues | 7 | 4 | 3 | 0 | 0.5714 | 0.4286 | 0 |
| rock/funk | 6 | 6 | 0 | 0 | 1 | 0 | 0 |
| moderne/film/voix | 4 | 1 | 2 | 1 | 0.25 | 0.5 | 0.25 |
| classique | 12 | 6 | 4 | 2 | 0.5 | 0.3333 | 0.1667 |

## Confusions nommées, paire par paire

- **classique → moderne/film/voix** : n=2 — opera/mutopia-1651-DavidEtJonathas-1, opera/mutopia-2227-main
- **moderne/film/voix → rock/funk** : n=1 — r51-moderne-secondaire

## Par témoin : verdict, score borné, traits mesurés et contraires

### Attendu samba/bossa

- `r51-samba-non-promue` (geneere_r51_secondaire, 366 notes, canal9=[42, 70, 76]) → **samba/bossa**, confidence 0.49 (plafond 0.49)
  - scores bornés : samba/bossa=1, jazz/blues=0(non éligible), rock/funk=0(non éligible), moderne/film/voix=0(non éligible), classique=0(non éligible)
  - validant `S_clave76_present` : clave_presence_gm76 = 1 (+3)
  - validant `S_touches_2_a_4` : touches_canal9_distinctes = 3 (+1)
  - validant `S_swing_droit` : swing_ratio_nominal_mediane = 1 (+1)
  - validant `S_sans_backbeat` : backbeat_presence = non mesuré (+1)

### Attendu jazz/blues

- `OPERC-160/swing-croches-trois-rapports` (exemple_cours_annote, 144 notes, canal9=[36, 38, 51]) → **jazz/blues**, confidence 0.4643 (plafond 0.85)
  - scores bornés : samba/bossa=0(non éligible), jazz/blues=0.7143, rock/funk=0.5, moderne/film/voix=0(non éligible), classique=0(non éligible)
  - validant `J_swing_inegal` : swing_ratio_nominal_mediane = 1.5 (+3)
  - validant `J_backbeat` : backbeat_presence = 1 (+1)
  - validant `J_touches_presentes` : touches_canal9_distinctes = 3 (+1)

- `OPERC-160/shuffle-droit-inegal-demi-temps` (exemple_cours_annote, 144 notes, canal9=[36, 38, 42]) → **jazz/blues**, confidence 0.4643 (plafond 0.85)
  - scores bornés : samba/bossa=0(non éligible), jazz/blues=0.7143, rock/funk=0.5, moderne/film/voix=0(non éligible), classique=0(non éligible)
  - validant `J_swing_inegal` : swing_ratio_nominal_mediane = 2 (+3)
  - validant `J_backbeat` : backbeat_presence = 1 (+1)
  - validant `J_touches_presentes` : touches_canal9_distinctes = 3 (+1)

- `OPERC-160/gmd-groove2-drummer1` (exemple_cours_annote_externe_gmd, 324 notes, canal9=[22, 26, 36, 37, 38, 40, 42, 44, 52]) → **REFUS « style non identifiable »** — motif : aucun trait discriminant : aucun genre éligible (discriminant principal non mesuré pour les 5 genres)
  - scores bornés : samba/bossa=0.1667(non éligible), jazz/blues=0.2857(non éligible), rock/funk=0.25(non éligible), moderne/film/voix=0(non éligible), classique=0(non éligible)

- `OPERC-160/gmd-groove2-drummer5` (exemple_cours_annote_externe_gmd, 334 notes, canal9=[22, 26, 36, 37, 38, 40, 42, 44]) → **jazz/blues**, confidence 0.7143 (plafond 0.85)
  - scores bornés : samba/bossa=0(non éligible), jazz/blues=0.7143, rock/funk=0(non éligible), moderne/film/voix=0(non éligible), classique=0(non éligible)
  - validant `J_swing_inegal` : swing_ratio_nominal_mediane = 2.472 (+3)
  - validant `J_touches_riches` : touches_canal9_distinctes = 8 (+1)
  - validant `J_touches_presentes` : touches_canal9_distinctes = 8 (+1)

- `OPERC-160/gmd-groove2-drummer7` (exemple_cours_annote_externe_gmd, 254 notes, canal9=[36, 38, 42, 44, 46]) → **jazz/blues**, confidence 0.7143 (plafond 0.85)
  - scores bornés : samba/bossa=0(non éligible), jazz/blues=0.7143, rock/funk=0(non éligible), moderne/film/voix=0(non éligible), classique=0(non éligible)
  - validant `J_swing_inegal` : swing_ratio_nominal_mediane = 2.692 (+3)
  - validant `J_touches_riches` : touches_canal9_distinctes = 5 (+1)
  - validant `J_touches_presentes` : touches_canal9_distinctes = 5 (+1)

- `CM-371/exemple` (exemple_cours_annote, 448 notes, canal9=[]) → **REFUS « style non identifiable »** — motif : aucun trait discriminant : aucun genre éligible (discriminant principal non mesuré pour les 5 genres)
  - scores bornés : samba/bossa=0(non éligible), jazz/blues=0(non éligible), rock/funk=0(non éligible), moderne/film/voix=0.1111(non éligible), classique=0.6(non éligible)

- `r51-jazz-blues-secondaire` (geneere_r51_secondaire, 324 notes, canal9=[]) → **REFUS « style non identifiable »** — motif : aucun trait discriminant : aucun genre éligible (discriminant principal non mesuré pour les 5 genres)
  - scores bornés : samba/bossa=0(non éligible), jazz/blues=0(non éligible), rock/funk=0(non éligible), moderne/film/voix=0.1111(non éligible), classique=0.6(non éligible)

### Attendu rock/funk

- `OMPRD-386/quantization-groove-quatre-variables` (exemple_cours_annote, 192 notes, canal9=[36, 38, 42]) → **rock/funk**, confidence 0.85 (plafond 0.85)
  - scores bornés : samba/bossa=0(non éligible), jazz/blues=0.1429(non éligible), rock/funk=1, moderne/film/voix=0(non éligible), classique=0(non éligible)
  - validant `R_backbeat` : backbeat_presence = 0.75 (+3)
  - validant `R_swing_droit` : swing_ratio_nominal_mediane = 1 (+1)
  - validant `R_kick_snare_36_38` : touches_canal9_distinctes = 3 (+2) — touches=[36, 38, 42]
  - validant `R_frappe_gm38` : backbeat_frappe_gm38_mediane = 2 (+1)
  - validant `R_touches_3_a_4` : touches_canal9_distinctes = 3 (+1)

- `OMPRD-386/backbeat-deplacement-tension-retour` (exemple_cours_annote, 192 notes, canal9=[36, 38, 42]) → **rock/funk**, confidence 0.85 (plafond 0.85)
  - scores bornés : samba/bossa=0(non éligible), jazz/blues=0.1429(non éligible), rock/funk=1, moderne/film/voix=0(non éligible), classique=0(non éligible)
  - validant `R_backbeat` : backbeat_presence = 0.5 (+3)
  - validant `R_swing_droit` : swing_ratio_nominal_mediane = 1 (+1)
  - validant `R_kick_snare_36_38` : touches_canal9_distinctes = 3 (+2) — touches=[36, 38, 42]
  - validant `R_frappe_gm38` : backbeat_frappe_gm38_mediane = 2 (+1)
  - validant `R_touches_3_a_4` : touches_canal9_distinctes = 3 (+1)

- `OMPRD-386/basse-kick-alignement-anticipation-retard` (exemple_cours_annote, 168 notes, canal9=[36, 38, 42]) → **rock/funk**, confidence 0.85 (plafond 0.85)
  - scores bornés : samba/bossa=0(non éligible), jazz/blues=0.1429(non éligible), rock/funk=1, moderne/film/voix=0(non éligible), classique=0(non éligible)
  - validant `R_backbeat` : backbeat_presence = 1 (+3)
  - validant `R_swing_droit` : swing_ratio_nominal_mediane = 1 (+1)
  - validant `R_kick_snare_36_38` : touches_canal9_distinctes = 3 (+2) — touches=[36, 38, 42]
  - validant `R_frappe_gm38` : backbeat_frappe_gm38_mediane = 2 (+1)
  - validant `R_touches_3_a_4` : touches_canal9_distinctes = 3 (+1)

- `OPERC-160/ghost-notes-ab` (exemple_cours_annote, 112 notes, canal9=[36, 38, 42]) → **rock/funk**, confidence 0.85 (plafond 0.85)
  - scores bornés : samba/bossa=0(non éligible), jazz/blues=0.1429(non éligible), rock/funk=1, moderne/film/voix=0(non éligible), classique=0(non éligible)
  - validant `R_backbeat` : backbeat_presence = 1 (+3)
  - validant `R_swing_droit` : swing_ratio_nominal_mediane = 1 (+1)
  - validant `R_kick_snare_36_38` : touches_canal9_distinctes = 3 (+2) — touches=[36, 38, 42]
  - validant `R_frappe_gm38` : backbeat_frappe_gm38_mediane = 4 (+1)
  - validant `R_touches_3_a_4` : touches_canal9_distinctes = 3 (+1)

- `OPERC-160/deplacement-backbeat-ab` (exemple_cours_annote, 96 notes, canal9=[36, 38, 42]) → **rock/funk**, confidence 0.85 (plafond 0.85)
  - scores bornés : samba/bossa=0(non éligible), jazz/blues=0.1429(non éligible), rock/funk=1, moderne/film/voix=0(non éligible), classique=0(non éligible)
  - validant `R_backbeat` : backbeat_presence = 0.5 (+3)
  - validant `R_swing_droit` : swing_ratio_nominal_mediane = 1 (+1)
  - validant `R_kick_snare_36_38` : touches_canal9_distinctes = 3 (+2) — touches=[36, 38, 42]
  - validant `R_frappe_gm38` : backbeat_frappe_gm38_mediane = 2 (+1)
  - validant `R_touches_3_a_4` : touches_canal9_distinctes = 3 (+1)

- `r51-rock-secondaire` (geneere_r51_secondaire, 816 notes, canal9=[36, 38, 42, 46]) → **rock/funk**, confidence 0.4 (plafond 0.85)
  - scores bornés : samba/bossa=0.5(non éligible), jazz/blues=0.2857(non éligible), rock/funk=0.5, moderne/film/voix=0.2222(non éligible), classique=0.2
  - validant `R_swing_droit` : swing_ratio_nominal_mediane = 1 (+1)
  - validant `R_kick_snare_36_38` : touches_canal9_distinctes = 4 (+2) — touches=[36, 38, 42, 46]
  - validant `R_touches_3_a_4` : touches_canal9_distinctes = 4 (+1)

### Attendu moderne/film/voix

- `CM-320/quatre-temps-deux-horloges` (exemple_cours_annote, 234 notes, canal9=[]) → **moderne/film/voix**, confidence 0.5556 (plafond 0.85)
  - scores bornés : samba/bossa=0(non éligible), jazz/blues=0(non éligible), rock/funk=0(non éligible), moderne/film/voix=0.5556, classique=0(non éligible)
  - validant `M_horloge` : horloge_changements = 4 (+3)
  - validant `M_pivot2` : pivot_tonal_presence = 2 (+1)
  - validant `M_sans_canal9` : touches_canal9_distinctes = 0 (+1)

- `CM-320/six-croches-deux-reliefs` (exemple_cours_annote, 704 notes, canal9=[]) → **REFUS « style non identifiable »** — motif : ambiguïté : moderne/film/voix=0.6667 contre classique=0.6, marge 0.0667 < seuil 0.15
  - scores bornés : samba/bossa=0(non éligible), jazz/blues=0.1429(non éligible), rock/funk=0(non éligible), moderne/film/voix=0.6667, classique=0.6

- `CM-320/exemple` (exemple_cours_annote, 14 notes, canal9=[]) → **REFUS « style non identifiable »** — motif : entrée trop courte : 14 notes < seuil 20 publié avant mesure
  - scores bornés : samba/bossa=0.1667(non éligible), jazz/blues=0(non éligible), rock/funk=0(non éligible), moderne/film/voix=0(non éligible), classique=0(non éligible)

- `r51-moderne-secondaire` (geneere_r51_secondaire, 688 notes, canal9=[38, 42, 44]) → **rock/funk**, confidence 0.4584 (plafond 0.85)
  - scores bornés : samba/bossa=0(non éligible), jazz/blues=0.4286(non éligible), rock/funk=0.625, moderne/film/voix=0.3333, classique=0
  - validant `R_backbeat` : backbeat_presence = 1 (+3)
  - validant `R_swing_droit` : swing_ratio_nominal_mediane = 1 (+1)
  - validant `R_frappe_gm38` : backbeat_frappe_gm38_mediane = 2 (+1)
  - validant `R_touches_3_a_4` : touches_canal9_distinctes = 3 (+1)
  - contraire `R_horloge_contraire` : horloge_changements = 2 (−1)

### Attendu classique

- `r51-classique-secondaire` (geneere_r51_secondaire, 608 notes, canal9=[]) → **classique**, confidence 0.49 (plafond 0.49)
  - scores bornés : samba/bossa=0(non éligible), jazz/blues=0(non éligible), rock/funk=0(non éligible), moderne/film/voix=0.2222(non éligible), classique=1
  - validant `C_absence_canal9_backbeat` : touches_canal9_distinctes = 0 (+2) — backbeat_presence=None
  - validant `C_pulse` : pulse_relations = 16 (+2)
  - validant `C_pivot` : pivot_tonal_presence = 1 (+1)

- `opera/handel-giulio-baacoro` (contre_epreuve_opera_disjoint, 1439 notes, canal9=[]) → **classique**, confidence 0.3857 (plafond 0.49)
  - scores bornés : samba/bossa=0(non éligible), jazz/blues=0.4286, rock/funk=0(non éligible), moderne/film/voix=0.1111(non éligible), classique=0.6
  - validant `C_absence_canal9_backbeat` : touches_canal9_distinctes = 0 (+2) — backbeat_presence=None
  - validant `C_pulse` : pulse_relations = 130 (+2)
  - contraire `C_swing_inegal_contraire` : swing_ratio_nominal_mediane = 3 (−1)

- `opera/mutopia-1035-lesFetesDeRamire-10` (contre_epreuve_opera_disjoint, 109 notes, canal9=[]) → **REFUS « style non identifiable »** — motif : aucun trait discriminant suffisant : meilleur score éligible moderne/film/voix=0.4444 < seuil 0.5
  - scores bornés : samba/bossa=0(non éligible), jazz/blues=0(non éligible), rock/funk=0(non éligible), moderne/film/voix=0.4444, classique=0(non éligible)

- `opera/mutopia-1176-Voi_che_le_mie_vicende` (contre_epreuve_opera_disjoint, 2267 notes, canal9=[]) → **REFUS « style non identifiable »** — motif : aucun trait discriminant : aucun genre éligible (discriminant principal non mesuré pour les 5 genres)
  - scores bornés : samba/bossa=0(non éligible), jazz/blues=0(non éligible), rock/funk=0(non éligible), moderne/film/voix=0.1111(non éligible), classique=0.4(non éligible)

- `opera/mutopia-1651-DavidEtJonathas-1` (contre_epreuve_opera_disjoint, 1521 notes, canal9=[]) → **moderne/film/voix**, confidence 0.4667 (plafond 0.85)
  - scores bornés : samba/bossa=0(non éligible), jazz/blues=0(non éligible), rock/funk=0(non éligible), moderne/film/voix=0.6667, classique=0.4
  - validant `M_horloge` : horloge_changements = 2 (+3)
  - validant `M_pulse` : pulse_relations = 77 (+1)
  - validant `M_sans_canal9` : touches_canal9_distinctes = 0 (+1)
  - validant `M_swing_droit` : swing_ratio_nominal_mediane = 1 (+1)

- `opera/mutopia-1652-LWV61Phaeton-1` (contre_epreuve_opera_disjoint, 479 notes, canal9=[]) → **classique**, confidence 0.49 (plafond 0.49)
  - scores bornés : samba/bossa=0(non éligible), jazz/blues=0(non éligible), rock/funk=0(non éligible), moderne/film/voix=0.3333(non éligible), classique=0.8
  - validant `C_absence_canal9_backbeat` : touches_canal9_distinctes = 0 (+2) — backbeat_presence=None
  - validant `C_pulse` : pulse_relations = 36 (+2)

- `opera/mutopia-189-main` (contre_epreuve_opera_disjoint, 1323 notes, canal9=[]) → **classique**, confidence 0.49 (plafond 0.49)
  - scores bornés : samba/bossa=0(non éligible), jazz/blues=0(non éligible), rock/funk=0(non éligible), moderne/film/voix=0.3333(non éligible), classique=0.8
  - validant `C_absence_canal9_backbeat` : touches_canal9_distinctes = 0 (+2) — backbeat_presence=None
  - validant `C_pulse` : pulse_relations = 92 (+2)

- `opera/mutopia-2227-main` (contre_epreuve_opera_disjoint, 1896 notes, canal9=[]) → **moderne/film/voix**, confidence 0.4667 (plafond 0.85)
  - scores bornés : samba/bossa=0(non éligible), jazz/blues=0(non éligible), rock/funk=0(non éligible), moderne/film/voix=0.6667, classique=0.4
  - validant `M_horloge` : horloge_changements = 11 (+3)
  - validant `M_pulse` : pulse_relations = 32 (+1)
  - validant `M_sans_canal9` : touches_canal9_distinctes = 0 (+1)
  - validant `M_swing_droit` : swing_ratio_nominal_mediane = 1 (+1)

- `opera/mutopia-2243-WhatPowerArtThou` (contre_epreuve_opera_disjoint, 1400 notes, canal9=[]) → **REFUS « style non identifiable »** — motif : aucun trait discriminant : aucun genre éligible (discriminant principal non mesuré pour les 5 genres)
  - scores bornés : samba/bossa=0(non éligible), jazz/blues=0(non éligible), rock/funk=0(non éligible), moderne/film/voix=0.1111(non éligible), classique=0.4(non éligible)

- `opera/mutopia-2246-main` (contre_epreuve_opera_disjoint, 175 notes, canal9=[]) → **REFUS « style non identifiable »** — motif : aucun trait discriminant : aucun genre éligible (discriminant principal non mesuré pour les 5 genres)
  - scores bornés : samba/bossa=0(non éligible), jazz/blues=0(non éligible), rock/funk=0(non éligible), moderne/film/voix=0.1111(non éligible), classique=0.4(non éligible)

- `opera/mutopia-915-main` (contre_epreuve_opera_disjoint, 1093 notes, canal9=[]) → **classique**, confidence 0.49 (plafond 0.49)
  - scores bornés : samba/bossa=0(non éligible), jazz/blues=0(non éligible), rock/funk=0(non éligible), moderne/film/voix=0.3333(non éligible), classique=0.8
  - validant `C_absence_canal9_backbeat` : touches_canal9_distinctes = 0 (+2) — backbeat_presence=None
  - validant `C_pulse` : pulse_relations = 43 (+2)

- `opera/mutopia-960-main` (contre_epreuve_opera_disjoint, 2451 notes, canal9=[]) → **classique**, confidence 0.49 (plafond 0.49)
  - scores bornés : samba/bossa=0(non éligible), jazz/blues=0(non éligible), rock/funk=0(non éligible), moderne/film/voix=0.3333(non éligible), classique=0.8
  - validant `C_absence_canal9_backbeat` : touches_canal9_distinctes = 0 (+2) — backbeat_presence=None
  - validant `C_pulse` : pulse_relations = 139 (+2)

## Contre-cas (garde-fou rouge)

- classique non classé pop (proxy `rock/funk`/`samba/bossa`) : OK — témoins classiques classés pop-proxy : aucun
- `contre-cas/silence` (0 notes) refusé : OK — refus « style non identifiable », motif : silence : 0 note mesurée (aucun trait mesurable)
- `contre-cas/entree-courte` (3 notes) refusé : OK — refus « style non identifiable », motif : entrée trop courte : 3 notes < seuil 20 publié avant mesure

## Limites nommées

- samba/bossa et classique : profils n=1 (confidence plafonnée 0.49) ; la présence GM76 ne prouve pas une samba authentique (voir profils).
- jazz/blues : les témoins sans swing mesuré (forme AABA, groove sans paires inégales) sont refusés plutôt que devinés.
- moderne/film/voix : « voix chantée » et fonction film restent sans preuve mesurable (profils) ; le genre est reconnu à l'horloge/pulse/pivot.
- pop/OPIAN-300/MLAN-335 : aucun MIDI mesurable au dépôt, jamais instanciés.

Durée totale mesurée : 54.182 s. Scores détaillés par témoin : `scores-temoins.json`.
