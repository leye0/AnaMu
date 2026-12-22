# R51 — Benchmark figé avant contenu

Rejeu borné **lecture seule** (`analysis/validation/r51_benchmark_before.py`, commande unique `timeout 300 python3 analysis/validation/r51_benchmark_before.py`) : plans/MIDI commités r48 (sonate 96, même demande) et r50 (jazz-blues 24, pièce moderne 40) relus, cellules rythmiques recalculées depuis les MIDI, sondes pures sur le code produit (patrons fermés, coups batterie), témoin swing OPERC-160 relu. **Aucun nouveau run musical, aucun code produit modifié.**

- Temps réels par étape de ce rejeu (s) : `{'lecture_jsons_committes': 0.009, 'relecture_midi_committes_et_cellules': 0.132, 'relecture_temoin_swing_operc160': 0.003, 'sondes_pures_code_produit': 0.188, 'relecture_budgets_publies': 0.002, 'presence_dossiers_genres': 0.0, 'assemblage_pieces_commitees': 0.0}` (total 0.336 s ; aucun budget publié séparé pour une relecture — mesuré, non imputé au budget symbolique).
- Budgets publiés r44/r46 (`anamu.composition-time-budgets/2`) : symbolique ≤2,0 s (≤16) / ≤5,0 s (17-32) / ≤5,0 s (33-64) / ≤16,0 s (65-120) ; plan ≤10 s ; critique ≤30 s ; façade ≤60 s ; réanalyse ≤60 s ; audio ≤20 s.
- Dépasseurs nommés (temps commités vs budgets) : `[]` (liste vide = aucun dépassement mesuré ; le timeout historique majeur-libre r44 >240 s est une référence figée d'ancien code, hors périmètre de ce rejeu).

## Sonate violon-piano r48 — même demande, 96 créneaux (plan+MIDI commités)

- Source : `analysis/examples/r48-via-vocabulaire/sonate-violon-piano-plan.json + sonate-violon-piano.mid ; timings commités campagne r48-via-vocabulaire` ; créneaux 96 ; accords distincts **4** (`['I', 'V', 'V7/II', 'ii']`) ; generic_unproven **85/96** (part 0.8854), positions globales `[0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 32, 33, 34, 35, 36, 37, 38, 39, 40, 41, 42, 43, 44, 45, 46, 47, 48, 49, 50, 51, 52, 53, 54, 55, 56, 57, 58, 59, 60, 64, 65, 66, 67, 68, 69, 70, 71, 72, 73, 74, 75, 76, 77, 78, 79, 80, 81, 82, 83, 84, 85, 86, 87, 88, 89, 90]`.
- Suite complète des degrés : `['I', 'ii', 'I', 'ii', 'I', 'ii', 'I', 'ii', 'I', 'ii', 'I', 'ii', 'I', 'ii', 'I', 'ii', 'I', 'ii', 'I', 'ii', 'I', 'ii', 'I', 'ii', 'I', 'ii', 'I', 'ii', 'I', 'ii', 'V', 'V', 'I', 'ii', 'I', 'ii', 'I', 'ii', 'I', 'ii', 'I', 'ii', 'I', 'ii', 'I', 'ii', 'I', 'ii', 'I', 'ii', 'I', 'ii', 'I', 'ii', 'I', 'ii', 'I', 'ii', 'I', 'ii', 'I', 'ii', 'V7/II', 'ii', 'I', 'ii', 'I', 'ii', 'I', 'ii', 'I', 'ii', 'I', 'ii', 'I', 'ii', 'I', 'ii', 'I', 'ii', 'I', 'ii', 'I', 'ii', 'I', 'ii', 'I', 'ii', 'I', 'ii', 'I', 'ii', 'V', 'ii', 'V', 'I']`

| Section | Créneaux | Génériques | Part | Positions (section) | Suite |
|---|---:|---:|---:|---|---|
| `S1` | 32 | 29 | 0.9062 | `[0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28]` | `['I', 'ii', 'I', 'ii', 'I', 'ii', 'I', 'ii', 'I', 'ii', 'I', 'ii', 'I', 'ii', 'I', 'ii', 'I', 'ii', 'I', 'ii', 'I', 'ii', 'I', 'ii', 'I', 'ii', 'I', 'ii', 'I', 'ii', 'V', 'V']` |
| `S2` | 32 | 29 | 0.9062 | `[0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28]` | `['I', 'ii', 'I', 'ii', 'I', 'ii', 'I', 'ii', 'I', 'ii', 'I', 'ii', 'I', 'ii', 'I', 'ii', 'I', 'ii', 'I', 'ii', 'I', 'ii', 'I', 'ii', 'I', 'ii', 'I', 'ii', 'I', 'ii', 'V7/II', 'ii']` |
| `S3` | 32 | 27 | 0.8438 | `[0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26]` | `['I', 'ii', 'I', 'ii', 'I', 'ii', 'I', 'ii', 'I', 'ii', 'I', 'ii', 'I', 'ii', 'I', 'ii', 'I', 'ii', 'I', 'ii', 'I', 'ii', 'I', 'ii', 'I', 'ii', 'I', 'ii', 'V', 'ii', 'V', 'I']` |

- Diversité des patterns par instrument (plan commité) : `{'piano': ['arpege', 'plaque', 'pulsation'], 'violin': ['arpege', 'passage']}` ; cellules rythmiques distinctes recalculées depuis le MIDI relu (par partie) :
  - `piano_1` : 2 cellules distinctes sur 96 mesures avec notes (864 note_on, canaux [0])
  - `violin_1` : 2 cellules distinctes sur 96 mesures avec notes (352 note_on, canaux [1])
- MIDI relu : 9299 o, sha256 `a0b09baeafbe81fffb5583098b17899dc076e2fd500de654ac8b289b391513ef`, pistes/nom/canaux/touches `[('piano_1', [0], [45, 50, 52, 54, 55, 56, 57, 59, 60, 62, 64, 66, 67, 69, 71, 72, 74, 76, 79]), ('violin_1', [1], [69, 71, 72, 74, 76, 78, 79, 81, 83, 84])]`.
- Temps commités (s) : `{'intent': 0.0, 'traits': 0.004, 'plan': 0.12, 'symbolic': 8.437, 'reanalyse': 0.0, 'facade': 0.01, 'critique': 0.169, 'audio': 7.582, 'review': 0.191}` ; dépasseurs nommés : `[]`.

## Sonate 96 rejouée par le benchmark r50 (même demande, filler r50)

- Source : `analysis/examples/r50-benchmark-avant-promotion-totale.json (demands.sonate96, rejeu borné r50, aucun nouveau run ici)` ; créneaux 96 ; accords distincts **4** (`['I', 'V', 'V7/II', 'ii']`) ; generic_unproven **33/96** (part 0.3438), positions globales `[0, 3, 6, 9, 12, 15, 18, 21, 24, 27, 30, 32, 35, 38, 41, 44, 47, 50, 53, 56, 59, 62, 64, 67, 70, 73, 76, 79, 82, 85, 88, 91, 92]`.
- Suite complète des degrés : `['I', 'ii', 'V', 'I', 'ii', 'V', 'I', 'ii', 'V', 'I', 'ii', 'V', 'I', 'ii', 'V', 'I', 'ii', 'V', 'I', 'ii', 'V', 'I', 'ii', 'V', 'I', 'ii', 'V', 'I', 'ii', 'V', 'I', 'V', 'I', 'ii', 'V', 'I', 'ii', 'V', 'I', 'ii', 'V', 'I', 'ii', 'V', 'I', 'ii', 'V', 'I', 'ii', 'V', 'I', 'ii', 'V', 'I', 'ii', 'V', 'I', 'ii', 'V', 'I', 'ii', 'V', 'V7/II', 'ii', 'I', 'ii', 'V', 'I', 'ii', 'V', 'I', 'ii', 'V', 'I', 'ii', 'V', 'I', 'ii', 'V', 'I', 'ii', 'V', 'I', 'ii', 'V', 'I', 'ii', 'V', 'I', 'ii', 'V', 'I', 'ii', 'ii', 'V', 'I']`

| Section | Créneaux | Génériques | Part | Positions (section) | Suite |
|---|---:|---:|---:|---|---|
| `S1` | 32 | 11 | 0.3438 | `[0, 3, 6, 9, 12, 15, 18, 21, 24, 27, 30]` | `['I', 'ii', 'V', 'I', 'ii', 'V', 'I', 'ii', 'V', 'I', 'ii', 'V', 'I', 'ii', 'V', 'I', 'ii', 'V', 'I', 'ii', 'V', 'I', 'ii', 'V', 'I', 'ii', 'V', 'I', 'ii', 'V', 'I', 'V']` |
| `S2` | 32 | 11 | 0.3438 | `[0, 3, 6, 9, 12, 15, 18, 21, 24, 27, 30]` | `['I', 'ii', 'V', 'I', 'ii', 'V', 'I', 'ii', 'V', 'I', 'ii', 'V', 'I', 'ii', 'V', 'I', 'ii', 'V', 'I', 'ii', 'V', 'I', 'ii', 'V', 'I', 'ii', 'V', 'I', 'ii', 'V', 'V7/II', 'ii']` |
| `S3` | 32 | 11 | 0.3438 | `[0, 3, 6, 9, 12, 15, 18, 21, 24, 27, 28]` | `['I', 'ii', 'V', 'I', 'ii', 'V', 'I', 'ii', 'V', 'I', 'ii', 'V', 'I', 'ii', 'V', 'I', 'ii', 'V', 'I', 'ii', 'V', 'I', 'ii', 'V', 'I', 'ii', 'V', 'I', 'ii', 'ii', 'V', 'I']` |

- Diversité des patterns par instrument (plan commité) : `{}` ; cellules rythmiques distinctes recalculées depuis le MIDI relu (par partie) :
  - (MIDI non relu ici : voir note de la pièce)
- Temps commités (s) : `{'intent_seconds': 0.0, 'plan_seconds': 0.105, 'symbolic_seconds': 7.336, 'critique_seconds': 0.205, 'exports_seconds': 0.075}` ; dépasseurs nommés : `[]`.

## Pièce r50 committée — jazz-blues

- Source : `analysis/examples/r50-genres/campagne.json (pieces.jazz-blues)` ; créneaux 24 ; accords distincts **3** (`['I', 'V', 'ii']`) ; generic_unproven **2/24** (part 0.0833), positions globales `[0, 12]`.
- Suite complète des degrés : `['I', 'ii', 'V', 'I', 'ii', 'V', 'I', 'ii', 'V', 'I', 'ii', 'V', 'I', 'ii', 'V', 'I', 'ii', 'V', 'I', 'ii', 'V', 'ii', 'V', 'I']`

| Section | Créneaux | Génériques | Part | Positions (section) | Suite |
|---|---:|---:|---:|---|---|
| `S1` | 12 | 1 | 0.0833 | `[0]` | `['I', 'ii', 'V', 'I', 'ii', 'V', 'I', 'ii', 'V', 'I', 'ii', 'V']` |
| `S2` | 12 | 1 | 0.0833 | `[0]` | `['I', 'ii', 'V', 'I', 'ii', 'V', 'I', 'ii', 'V', 'ii', 'V', 'I']` |

- Diversité des patterns par instrument (plan commité) : `{'double_bass': ['arpege'], 'drums': ['backbeat_charleston', 'charleston'], 'piano': ['plaque', 'pulsation'], 'trumpet': ['arpege', 'passage']}` ; cellules rythmiques distinctes recalculées depuis le MIDI relu (par partie) :
  - `double_bass_1` : 2 cellules distinctes sur 24 mesures avec notes (96 note_on, canaux [0])
  - `drums_1` : 3 cellules distinctes sur 24 mesures avec notes (240 note_on, canaux [9])
  - `piano_1` : 3 cellules distinctes sur 24 mesures avec notes (120 note_on, canaux [1])
  - `trumpet_1` : 3 cellules distinctes sur 23 mesures avec notes (81 note_on, canaux [2])
- MIDI relu : 4757 o, sha256 `c1ff72dd38922da853c8c95a5c0244432492b2b53ba184b4382ce7127b4c0d0a`, pistes/nom/canaux/touches `[('double_bass_1', [0], [43, 47, 48, 50, 52, 53, 55, 57, 59, 60, 62, 67]), ('drums_1', [9], [38, 42, 44]), ('piano_1', [1], [48, 50, 52, 53, 55, 57, 59, 62, 64]), ('trumpet_1', [2], [64, 65, 67, 69, 71, 72, 74, 76, 77, 79, 81])]`.
- Temps commités (s) : `{'intent': 0.0, 'traits': 0.003, 'plan': 0.057, 'symbolic': 0.799, 'reanalyse': 0.0, 'facade': 0.01, 'critique': 0.116, 'audio': 2.952, 'review': 0.141}` ; dépasseurs nommés : `[]`.

## Pièce r50 committée — piece-moderne

- Source : `analysis/examples/r50-genres/campagne.json (pieces.piece-moderne)` ; créneaux 40 ; accords distincts **3** (`['I', 'V', 'ii']`) ; generic_unproven **6/40** (part 0.15), positions globales `[0, 8, 16, 24, 32, 36]`.
- Suite complète des degrés : `['I', 'ii', 'V', 'I', 'ii', 'V', 'I', 'V', 'I', 'ii', 'V', 'I', 'ii', 'V', 'I', 'ii', 'I', 'ii', 'V', 'I', 'ii', 'V', 'I', 'V', 'I', 'ii', 'V', 'I', 'ii', 'V', 'I', 'ii', 'I', 'ii', 'V', 'I', 'ii', 'ii', 'V', 'I']`

| Section | Créneaux | Génériques | Part | Positions (section) | Suite |
|---|---:|---:|---:|---|---|
| `S1` | 8 | 1 | 0.125 | `[0]` | `['I', 'ii', 'V', 'I', 'ii', 'V', 'I', 'V']` |
| `S2` | 8 | 1 | 0.125 | `[0]` | `['I', 'ii', 'V', 'I', 'ii', 'V', 'I', 'ii']` |
| `S3` | 8 | 1 | 0.125 | `[0]` | `['I', 'ii', 'V', 'I', 'ii', 'V', 'I', 'V']` |
| `S4` | 8 | 1 | 0.125 | `[0]` | `['I', 'ii', 'V', 'I', 'ii', 'V', 'I', 'ii']` |
| `S5` | 8 | 2 | 0.25 | `[0, 4]` | `['I', 'ii', 'V', 'I', 'ii', 'ii', 'V', 'I']` |

- Diversité des patterns par instrument (plan commité) : `{'drums': ['backbeat', 'backbeat_charleston', 'charleston', 'silence'], 'flute': ['arpege', 'passage', 'silence'], 'guitar': ['arpege', 'pulsation', 'silence'], 'piano': ['arpege', 'plaque', 'pulsation', 'silence']}` ; cellules rythmiques distinctes recalculées depuis le MIDI relu (par partie) :
  - `drums_1` : 4 cellules distinctes sur 32 mesures avec notes (248 note_on, canaux [9])
  - `flute_1` : 3 cellules distinctes sur 32 mesures avec notes (112 note_on, canaux [0])
  - `guitar_1` : 2 cellules distinctes sur 32 mesures avec notes (256 note_on, canaux [1])
  - `piano_1` : 3 cellules distinctes sur 32 mesures avec notes (80 note_on, canaux [2])
- MIDI relu : 6084 o, sha256 `ef99eb7f6effa8f69163ea6f727ad31d581d7889972883e3778cec5cfdcf8d1d`, pistes/nom/canaux/touches `[('drums_1', [9], [38, 42, 44]), ('flute_1', [0], [71, 72, 74, 76, 78, 79, 81, 83, 84, 86]), ('guitar_1', [1], [57, 59, 60, 62, 64, 66, 67, 69, 71, 72, 74, 76, 78, 79]), ('piano_1', [2], [50, 54, 55, 57, 59, 60, 62, 64, 67, 69])]`.
- Temps commités (s) : `{'intent': 0.0, 'traits': 0.003, 'plan': 0.118, 'symbolic': 1.493, 'reanalyse': 0.0, 'facade': 0.01, 'critique': 0.155, 'audio': 4.0, 'review': 0.12}` ; dépasseurs nommés : `[]`.

## Swing OPERC-160 relu (ratios publiés, swing perçu jamais promu)

Témoin `docs/courses/berklee-online/OPERC-160/swing-croches-trois-rapports.mid` (144 notes) :
- `S1_0_7680` : couple dominant ride GM51 [240, 240] ticks (publié r50 [240, 240], conforme=True)
- `S2_7680_15360` : couple dominant ride GM51 [320, 160] ticks (publié r50 [320, 160], conforme=True)
- `S3_15360_23040` : couple dominant ride GM51 [288, 192] ticks (publié r50 [288, 192], conforme=True)

Limite : rapports de ticks publiés seulement ; le swing perçu, le groove et le laid-back ne sont jamais inférés du MIDI quantifié (r50)

## Sondes code produit et absences samba/rock

- Patrons fermés : mélodique `['none', 'arpege', 'passage', 'silence']`, piano `['none', 'plaque', 'arpege', 'pulsation', 'silence']`, percussion `['silence', 'backbeat', 'charleston', 'backbeat_charleston']`.
- Coups batterie du générateur par pattern : `{'silence': {'coups_par_mesure': 0, 'touches_gm1': [], 'departs_fractions': []}, 'backbeat': {'coups_par_mesure': 2, 'touches_gm1': [38], 'departs_fractions': ['1', '3']}, 'charleston': {'coups_par_mesure': 9, 'touches_gm1': [42, 44], 'departs_fractions': ['0', '1', '1/2', '2', '3', '3/2', '5/2', '7/2']}, 'backbeat_charleston': {'coups_par_mesure': 11, 'touches_gm1': [38, 42, 44], 'departs_fractions': ['0', '1', '1/2', '2', '3', '3/2', '5/2', '7/2']}}` ; touches union = `[38, 42, 44]`.
- `canonical_figuration_pattern` sur les genres absents : `{'samba': None, 'rock': None, 'clave': None, 'bossa': None, 'montuno': None, 'funk': None, 'shuffle': None, 'swing': None}` (None = aucun patron nommé).

- **samba** : dossier présent=False, promu r50=False, pièce promue=False, concepts non promus `['lacune.samba_bossa_clave_montuno_mh252_ar111', 'piano.latin_cycle_hand_role_split']`. Motif r50 commité : lacune.samba_bossa_clave_montuno_mh252_ar111 = sans_preuve / d_detecteur_nouveau_requis_gel_r43 (aucun concept samba/bossa/clave/montuno dans concepts.json ni les 16 nouveaux r49 ; MHIS-252 lacune_nommee sans syllabus propre, AR-111 bossa en contre-cas d'ecoute hors programme) ; piano.latin_cycle_hand_role_split = sans_preuve / d_main_non_encodee_midi (OPIAN-300 clave/son/montuno/timba/samba/6-8 au programme, mains non encodees en MIDI). Aucun patron samba/clave/bossa dans le generateur (seuls backbeat/charleston/backbeat_charleston, batterie canal 9 au sens etroit). Renvoi campagne r50-campagne-genres : preuve nouvelle = detecteur nouveau gel r43, hors perimetre de cette campagne sans invention.
- **rock** : dossier présent=False, promu r50=False, pièce promue=False, concepts non promus `['lacune.rock_funk', 'lacune.formes_chanson_intro_couplet_refrain_bridge']`. Motif r50 commité : lacune.rock_funk = sans_preuve / c_sans_fondement_fragmentaire (recherche fermee : aucun concept_id rock/funk dans concepts.json (220), les 16 nouveaux r49, ni la couverture r50 ; aucun cours ne nomme rock/funk dans un heading d'apprentissage). lacune.formes_chanson_intro_couplet_refrain_bridge = sans_preuve / d_detecteur_nouveau_requis_gel_r43 : les formes chanson (intro/couplet/refrain/bridge) ne sont pas prouvees r50. Le patron batterie backbeat (GM38 temps 2/4, canal 9 prouve au sens etroit : percussion.attack_layout) ne prouve aucun groove rock/funk (promotion par analogie interdite). Aucune piece fabriquee.

## Limites explicites

- Ce benchmark fige l'état commité avant le contenu stylistique du chantier 51 (samba, jazz/blues, rock, pièce moderne, sonate classique/Mozart) : les suites I-ii-V et les taux ci-dessus sont la référence « avant », sans inférence.
- Les cellules rythmiques r51 ignorent la hauteur (sauf touche batterie) : deux mesures de même grille mais de hauteurs différentes comptent pour une cellule. Les noms de patterns du plan commité sont publiés en regard.
- Aucune acceptation musicale revendiquée.

Contrôles : `{'suites_degrees_publiees_par_piece': True, 'accords_distincts_recalcules': True, 'generic_par_section_publie': True, 'sonate96_slots': True, 'jazz_24_moderne_40': True, 'batterie_canal9_touches_38_42_44': True, 'sonate_sans_batterie': True, 'patterns_percussion_fermes': True, 'touches_generateur_38_42_44': True, 'samba_rock_absents': True, 'swing_ratios_relus_conformes': True, 'cellules_rythmiques_recalculees': True, 'temps_par_etape_publies': True, 'depasseurs_nommes_avec_mesure': True}`. JSON machine joint : `r51-benchmark-avant-contenu.json`.
