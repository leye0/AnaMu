# r50 — Preuves rythme/percussion sur témoins MIDI du dépôt (chantier 50)

Registre machine : `analysis/knowledge/r50-concept-proofs.json` (`anamu.r50-concept-proofs/1`).
Garde-fou : `analysis/validation/r50_rythme_percussion_proofs_guard.py` (miroir borné de
`r49_concept_proofs_guard.py`, inchangé). Ce registre **prolonge** `r49-concept-proofs.json`
sans le réécrire : chaque entrée reprend fragments, détecteurs déclarés et décision r48 de
sa source ; les classes r49 sont conservées ou **promues seulement** sur triplet nouveau
(détecteur versionné émettant réellement le concept sur le témoin cité, conforme à la règle
r49, jamais par analogie). Aucune promotion par analogie ; aucun détecteur modifié
(gel r43 : porte 42/43 tenue, registre `DETECTORS` toujours à 41 entrées version 1).

## Périmètre fermé (35 concepts)

Les 21 concepts `rhythm.*`, les 4 `percussion.*` et les 5 `notation.*` de `concepts.json`
(220), plus les concepts attestés par la couverture r50 portant sur le rythme, la
percussion ou la section rythmique : `jazz.rhythm_section_entry_alignment`,
`jazz.vocal_four_part_rhythm`, `jazz.blues_comping_coordination`,
`arranging.vocal_groove_relay_across_voices`, `piano.latin_cycle_hand_role_split`.
Total : **35 concepts (30 de concepts.json + 5 nouveaux rythmiques), 0 sans classe**. La couverture r50 (`course-concepts-coverage.json`
schéma v2) n'ajoute aucun concept nouveau : ces 5 concepts sont les nouveaux r49,
repris ici car leur matière est rythmique/percussive ; ils restent en décision (d).

## Règle de preuve appliquée (héritée de r49, triplet exigé)

`prouve` seulement si, cumulativement : (1) détecteur déclaré dans `concepts.json` (ou,
pour les 5 nouveaux, absent — donc jamais `prouve`) présent dans `DETECTORS` (41) à la
version 1 et **émission réelle vérifiée** sur le témoin cité ; (2) témoin `.mid`/`.musicxml`
existant dans le dépôt sous `docs/courses` ; (3) span ticks numérique localisé dans la même
analyse, ligne citée. Sinon `declare_seul` (détecteur déclaré, pas de span joint) ou
`sans_preuve` (aucun détecteur), avec décision (d) motivée pour tout reste
audio/spectral/électroacoustique ou jugement perceptif/culturel.

## Swing OPERC-160 : rapports exacts mesurés, swing perçu jamais promu

Témoin `docs/courses/berklee-online/OPERC-160/swing-croches-trois-rapports.mid`,
vérifié par lecture directe des octets MIDI (PPQ 480, 4/4, tempo 500000 µs/noire = 120 BPM
constant, canal 9 uniquement) :

- SWING-TOTAL: 144 notes au total, canal 9, GM36=24, GM38=24, GM51=96.
- SWING-S1: section 1, ticks 0–7680, ride GM51 couples 240/240 ticks, ratio 1:1.
- SWING-S2: section 2, ticks 7680–15360, ride GM51 couples 320/160 ticks, ratio 2:1.
- SWING-S3: section 3, ticks 15360–23040, ride GM51 couples 288/192 ticks, ratio 3:2.
- SWING-INV: GM36 aux ticks 0,960,... et GM38 aux ticks 480,1440,... inchangés.

Limite conservée (fiches CM-320, AR-340, PW-111) : ces rapports sont des géométries de
dates MIDI quantifiées. Le swing **perçu**, le groove entendu et le « laid-back » ne sont
**jamais** inférés du seul patron quantifié (« le swing réel ne se déduit pas d'un patron
exactement métrique », AR-340 ; Friberg & Sundström 2002 via CM-320 : 2:1 n'est pas une
prescription permanente). Le détecteur `rhythmic_context` émet bien
`rhythm.subdivision_alternatives` (kinds `unequal_pair_context`, `rational_subdivision_context`,
`subdivision_backbeat_context`) sur ce témoin, avec ses propres limites « no stylistic or
perceptual swing identification » — la preuve porte sur les rapports de ticks, pas sur le feel.

## Triplet par concept prouvé ou promu (témoins du dépôt, spans ticks)

- P-SUBDIV: rhythm.subdivision_alternatives — rhythmic_context v1, unequal_pair_context, span ticks 0–23040 sur OPERC-160 swing (voir SWING-*).
- P-COMPETE: rhythm.competing_pulse_levels — rhythmic_context v1, rhythmic_grid_profile, span ticks 0–1920 sur OPERC-160 swing.
- P-GROUPCHANGE: rhythm.metric_grouping_change — rhythmic_context v1, rhythmic_grid_profile, span ticks 0–2880 sur OPERC-160 douze-pulsations-12-8-vers-6-4.mid.
- P-ENCODED: rhythm.encoded_grouping — rhythmic_context v1, rhythmic_grid_profile, span ticks 0–1440 sur OCMUS-105 six-croches-6-8-vers-3-4.mid.
- P-NOTGRID: rhythm.notated_grid — notated_timing v1, declared_timing, span ticks 0–23040 sur OPERC-160 swing (PPQ 480, 4/4 et tempo déclarés).
- P-KICKEVENTS: notation.key_events — event_inventory v1, midi_inventory, span ticks 0–23040 sur OPERC-160 swing (144 key events canal 9).
- P-ATTACKLAYOUT: percussion.attack_layout — percussion_context v1, percussion_attack_layout, span ticks 0–1920 sur OCMUS-105 contre-rythme-3-contre-2-linearise.mid.
- P-REALLOC: percussion.source_reallocation — percussion_context v1, percussion_block_contrast, span ticks 0–15360 sur OPERC-160 roulement-simple-et-double-doigte.mid (128 notes GM38 canal 9).
- P-NOMINAL: percussion.nominal_key_contrast — percussion_context v1, percussion_block_contrast, span ticks 0–15360 sur OMPRD-386 percussion-timbres-grille-invariante.mid.
- P-GATE: percussion.gate_contrast — percussion_context v1, percussion_block_contrast, span ticks 0–15360 sur OMPRD-386 charleston-gate-fermeture-et-controles-isoles.mid.
- P-CLOCK: rhythm.metric_clock_relation — clock_context v1, metric_clock_change, tick 5760 sur OCMUS-105 six-croches-6-8-vers-3-4.mid.
- P-SCOREINV: notation.written_concert_pitch — score_notation_context v1, written_score_inventory, partition CM-343 peaux : 16 mesures, 288 attaques écrites, PPQ 480.
- P-UNPITCHED: notation.unpitched_part_layout — score_notation_context v1, notated_percussion_layout, span ticks 0–1920 (18 attaques/mesure), partition CM-343 peaux trois interprètes.
- P-EXACTALIGN: notation.exact_score_midi_alignment — score_notation_context v1, exact_score_midi_comparison apparié : 288/288 attaques concordantes, all_attacks_match vrai.
- P-FLAM: percussion.attack_layout sur OPERC-160 flam — gaps 0/24/48 ticks lus en octets (80 notes GM38) ; aucun concept flam séparé n'est promu.
- P-GHOST: ghost notes OPERC-160 — GM38 vélocités 26/58/101, contraste faible/moyen vs backbeat 101, lu en octets ; portée limitée au patron de vélocités.
- P-CHARLESTON: charleston/pédale OPERC-160 — GM46 (12) et GM44 (12) sur canal 9, backbeat GM38 inchangé ; pas d'inférence de geste de pédale au-delà des touches nominales.
- P-SHUFFLE: shuffle OPERC-160 — motif inégal demi-temps lu sur shuffle-droit-inegal-demi-temps.mid (144 notes canal 9) ; pas de swing perçu promu.
- P-QUANT: OMPRD-386 quantization-groove — 192 notes canal 9 ; bloc 3 charleston décalé +24 ticks (264), bloc 4 caisse décalée +14 ticks, vélocités invariantes par bloc.
- P-MICROQUANT: OMPRD-386 microtiming — blocs +16 ticks caisse seule, grosse caisse seule, toutes couches ; offsets lus en octets, voir décision (d) microtiming ci-dessous.

Les autres concepts `rhythm.*` déjà `prouve` en r49 (`metric_hierarchy`,
`contextual_pulse_evidence`, `interlayer_timing`, `performance_timing_profile`,
`preparation_contrast`, `measure_period_recurrence`, `local_spacing_contrast`,
`attack_rate_contrast`, `reference_projection`, `two_measure_timeline`, `grid_residual`,
`layer_pulse_relation`, `cross_boundary_cycle`) et `notation.grouped_attack_positions`
conservent leur classe et leur triplet r49, inchangés : leurs détecteurs émettent toujours
ces concepts sur les témoins r49, et les témoins OPERC/OMPRD/OCMUS ci-dessus les émettent
aussi (vérifié par exécution du moteur, profil gm1). Aucune réécriture silencieuse.

## Décisions (d) — restes audio/spectral/électroacoustique ou non prouvables en MIDI

- D-ACCENT: rhythm.accent_grouping sans_preuve — aucun détecteur au registre ne l'émet ; les accents perçus exigent audio/contexte (limite CM-320). Décision d_code_inventaire.
- D-MICRO: rhythm.microtiming sans_preuve — le motif quantifié (P-MICROQUANT) est prouvé comme géométrie, mais le microtiming perçu/P-center est AUDIO_REQUIRED ; aucun détecteur ne l'émet (gel r43).
- D-JAZZSEC: jazz.rhythm_section_entry_alignment sans_preuve (d) — l'alignement de section et le groove entendu (AR-340) ne sont pas émis par un détecteur ; patron quantifié ≠ swing exécuté.
- D-JAZZVOC: jazz.vocal_four_part_rhythm sans_preuve (d) — intonation/diction/équilibre vocaux hors observable MIDI ; aucun détecteur.
- D-BLUES: jazz.blues_comping_coordination sans_preuve (d) — coordination improvisée en petit ensemble non émissible ; promotion par analogie refusée.
- D-RELAY: arranging.vocal_groove_relay_across_voices sans_preuve (d) — relais de groove perçu entre voix : AUDIO_REQUIRED, aucun émetteur.
- D-PIANO: piano.latin_cycle_hand_role_split sans_preuve (d) — attribution des mains non encodée en MIDI.

## Comptes fermés

| Classe | Nombre |
|---|---:|
| prouve | 28 |
| declare_seul | 0 |
| sans_preuve | 7 |
| **Total** | **35** |

Modernes du périmètre : 8, dont 2 prouvés (`rhythm.notated_grid` et `notation.key_events`, promus sur triplet
nouveau) et 6 en décision (d) ; `rhythm.accent_grouping` (décision c_, moderne=false en r49) ferme le périmètre. Concepts sans classe : **0**. Promotions r50 nommées,
par rapport à r49 : `rhythm.notated_grid`, `notation.key_events`,
`rhythm.metric_clock_relation` (declare_seul → prouve, triplet nouveau sur témoins du
dépôt) ; `notation.unpitched_part_layout`, `notation.written_concert_pitch`,
`notation.exact_score_midi_alignment` (prouve r49, triplet renforcé sur partition CM-343) ;
`percussion.*` (prouve r49, triplet ré-ancré sur témoins OPERC/OMPRD/OCMUS du dépôt,
jamais écrits jusqu'ici par le seul générateur d'analyses r49).

## Temps de classification (enveloppe)

Classification bornée : lecture des registres r49/couverture, exécution du moteur sur
9 témoins MIDI/partition du dépôt (profil gm1) et mesure directe des octets du témoin
swing. Temps publiés dans le registre (`temps_etapes_secondes`) ; enveloppe de la tâche :
garde-fou r50 timeout 300 s, garde-fou r49 timeout 120 s. Aucun budget de génération
r43/r44 ne s'applique (aucun run de génération dans cette tâche).
