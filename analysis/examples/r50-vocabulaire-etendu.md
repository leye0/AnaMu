# r50 — Vocabulaire étendu aux concepts prouvés restants (rythme, percussion, genres)

Extension **additive** de `analysis/knowledge/composition_vocabulary.json`
(schéma `anamu.composition-vocabulary/2` conservé, aucun bump /3 : les unités
r50 portent `promotion_r50`, les anciennes lectures restent relues par les
gardes r47/r48/r49). Sources de preuve, relues telles quelles :
`r50-concept-proofs.json` (35 concepts rythme/percussion/notation, périmètre
fermé) et `r50-genre-proofs.json` (21 lignes genres/idiomatismes/hors-périmètre).
Règle héritée : **prouvé = détecteur DETECTORS v1 + témoin du dépôt + span
localisé** ; jamais de promotion par analogie de détecteur voisin.

## Ce qui est promu, et sur quelle preuve

| Unité r50 | Concepts | Preuve citée (détecteur, témoin, span) |
|---|---|---|
| `r50_rythme_swing_subdivisions_ticks` | `rhythm.subdivision_alternatives`, `rhythm.competing_pulse_levels`, `rhythm.metric_grouping_change`, `rhythm.encoded_grouping` | `rhythmic_context` v1 ; OPERC-160 swing + douze-pulsations + OCMUS-105 six-croches ; spans ticks 0–23040 / 0–2880 / 0–1440 (`r50-preuves-rythme-percussion.md:56-59`) |
| `r50_horloge_metrique_ticks` | `rhythm.metric_clock_relation` (**promotion nette r50**) | `clock_context` v1 ; OCMUS-105 six-croches ; tick 5760 (`:66`) |
| `r50_batterie_canal9_dispersion` | `percussion.attack_layout`, `source_reallocation`, `nominal_key_contrast`, `gate_contrast` | `percussion_context` v1 ; OCMUS-105 / OPERC-160 / OMPRD-386 canal 9 ; spans ticks cités (`:62-65`) |
| `r50_grille_notation_alignement_temoin` | `notation.key_events`, `rhythm.notated_grid`, `notation.written_concert_pitch`, `unpitched_part_layout`, `exact_score_midi_alignment` | `event_inventory` / `notated_timing` / `score_notation_context` v1 ; OPERC-160 (0–23040) + partition CM-343 (288/288) (`:60-69`) |
| `r50_jazz_guides_prouves` | `harmony.jazz_guide_arrivals` | `jazz_voicing_context` v1 ; HR-114 ; fond la7 stable 3840–5664 (`altered-dominant-execution.md:9`) |
| `r50_echanges_reciproques_alternance_prouvee` | `orchestration.reciprocal_exchange` | `formal_context` v1 ; MUTH-151 ; `adjacent-cell-sequences.md:11` |

Une seule promotion **nette** (concept qui quitte le catalogue) :
`rhythm.metric_clock_relation`, `declare_seul` en classe stricte r49 mais
**prouvé r50** (triplet complet). Les cinq autres unités sont des relectures
de concepts déjà portés, désormais ancrées sur leurs preuves r50 citées —
notamment les deux grandfather `notation.key_events` / `rhythm.notated_grid`,
rejugés et promus sur preuve r50 dans `r50_grille_notation_alignement_temoin`
(ils restent dans l'ensemble grandfather des gardes r49, jamais promus en
silence : `extension_r50.grandfather_rejuges`).

## Swing-texte : rapports de ticks publiés, swing perçu jamais promu

OPERC-160 (PPQ 480, 120 BPM, 144 notes canal 9) : couples de croches
**240/240 (1:1), 320/160 (2:1), 288/192 (3:2)** ticks.
`r50_rythme_swing_subdivisions_ticks` publie ces rapports comme géométrie
quantifiée des dates MIDI, avec l'incompatibilité prouvée portée dans l'unité :
le swing **perçu**, le groove entendu et le « laid-back » ne sont jamais inférés
du seul patron quantifié (limites CM-320/AR-340/PW-111 ; le détecteur émet
« no stylistic or perceptual swing identification »). Idem pour le shuffle et
les offsets quantifiés (micro-quantification lue en octets) : constats de
patron bornés, jamais promus comme microtiming perçu.

## Batterie canal 9 : patrons GM relus, gestes non inférés

`r50_batterie_canal9_dispersion` relit les patrons canal 9 des témoins r50
(flam gaps 0/24/48 ticks, charleston GM46/GM44, ghost notes GM38 vélocités
26/58/101, roulement GM38) comme **touches nominales et dispositions
d'attaques** relevées par `percussion_context` v1. Aucun concept
flam/ghost/charleston séparé n'est promu ; aucune inférence de geste de
pédale, de doigté ou de main au-delà des touches nominales.

## Genres prouvés — et tout le reste en décisions nommées

Prouvés (3 lignes du registre genres, triplet strict) :
`harmony.jazz_guide_arrivals` (HR-114), `orchestration.reciprocal_exchange`
(alternances génériques, jamais rôle solo nommé), `percussion.attack_layout`
(canal 9, déjà dans l'unité batterie ci-dessus). **0 promotion par analogie**
(registre r50-genres, confirmé par le garde ci-dessous).

Sans preuve, en décisions nommées (`extension_r50.decisions_*`) — jamais
promus, jamais passés sous silence :

- latin/samba/bossa : `piano.latin_cycle_hand_role_split`
  (`d_main_non_encodee_midi`), `lacune.samba_bossa_clave_montuno_mh252_ar111`
  (`d_detecteur_nouveau_requis_gel_r43`) ;
- jazz/blues au-delà des guides : `jazz.blues_comping_coordination`,
  `jazz.rhythm_section_entry_alignment`, `jazz.vocal_four_part_rhythm`,
  `jazz.aaba_form_development`, `jazz.extended_chords_ninth_to_thirteenth`,
  `jazz.orchestra_vertical_chord_arrangement_function` (tous
  `d_detecteur_nouveau_requis_gel_r43` ; `jazz.vocal_four_part_rhythm` aussi
  `d_audio_requis` au registre rythme) ;
- rock/funk : `lacune.rock_funk` (`c_sans_fondement_fragmentaire` — aucune
  attestation dans 220+16 concepts ni les fragments) ;
- formes chanson / solo : `lacune.formes_chanson_intro_couplet_refrain_bridge`,
  `lacune.role_solo_nomme` (`d_detecteur_nouveau_requis_gel_r43`) — les
  équivalents génériques `form.*` et les alternances prouvées ne prouvent pas
  ces rôles nommés ; les unités hypothèses
  `hyp_structures_chanson_actuelle` / `hyp_roles_solo_nommes` restent
  `hypothese_a_verifier` ;
- techniques par instrument : `guitar.idiomatic_voicings`
  (`d_doigte_non_encode_midi`), `piano.two_hand_keyboard_writing` et
  `piano.latin_cycle_hand_role_split` (`d_main_non_encodee_midi`),
  `voice.writing_tessitura_and_breath` (`d_contexte_vocal_requis`),
  `lacune.technique_violon` (`d_technique_non_encodee_midi`),
  `arranging.vocal_groove_relay_across_voices` (`d_audio_requis`) ;
- rythme sans preuve : `rhythm.accent_grouping` (`c_sans_preuve_aucun_detecteur`),
  `rhythm.microtiming` (`d_moderne_sans_observable_midi_detecteur_nouveau_requis_gel_r43`) ;
- hors périmètre MIDI actuel : `electroacoustic.fixed_vs_live_association`,
  `electroacoustic.sound_to_form_abstraction`
  (`d_hors_perimetre_midi_actuel`) — décision explicite, jamais silence ;
  les concepts spectral/audio restent au catalogue en décisions r49 reconduites.

## Les 68 hors-unités r49 et les 5 grandfather, rejugés

`extension_r50.rejuge_68_hors_unites_r49` (36 concepts d'union catalogue ∪
not_promues — le compteur historique 68 = 36+32 avec recouvrements — plus
`rhythm.metric_clock_relation`) : chacun reçoit soit la promotion nette r50
(`metric_clock_relation`), soit une décision reconduite nommément (sa
`decision_code` r49/r50, aucune preuve r50 nouvelle). Aucun n'est promu en
silence. Les 5 grandfather sont rejugés dans
`extension_r50.grandfather_rejuges` : `notation.key_events` et
`rhythm.notated_grid` promus sur preuve r50 citée ; les trois autres
(`motif.direct_pitch_transposition`, `memory.within_work_continuation`,
`memory.harmonic_expectation_interaction`) reconduits nommément sans
promotion r50.

## Hiérarchie et points de contact H×V

Niveau `temps_pulsion_groupement` prolongé par `r50_rythme_swing_subdivisions_ticks`
et `r50_horloge_metrique_ticks` (et `clock_context` ajouté aux opérateurs du
niveau) ; niveau `evenement_note` pour grille/alignement, `texture_couches`
pour batterie et échanges. Six relations prouvées r50 citées par
`evidence_ref` concordant avec la preuve du concept ; trois relations
`hypothese_a_verifier` explicites (swing perçu, latin/samba nommes, rock/funk
+ solo) — jamais sélectionnables comme prouvées. Quatre points de contact r50
(3 prouvés cités, 1 hypothèse marquée pour le swing perçu).

## Garde-fous

- `r50_vocabulary_guard.py` (nouveau) : rouge sur unité `promotion_r50` sans
  preuve r50 concordante, concept prouvé r50 hors unité sans décision nommée,
  analogue de détecteur promu par analogie (détecteur hors registre du
  concept), grandfather promu en silence, swing perçu promu, compteur divergent.
- `r49_vocabulary_guard.py` prolongé additivement (exception nommée
  `PROMUS_NET_R50`) et `r48_promotion_guard.py` prolongé additivement
  (fermeture `catalogue + promus r48 + r49 + r50_nets = 164`) : aucun contrôle
  affaibli, les contre-cas historiques restent détectés.
- `r47_vocabulary_guard.py` : inchangé, vert.

Validation : `timeout 300 python3 analysis/validation/r50_vocabulary_guard.py`,
`—countercase` des quatre gardes, puis r49/r47/r48.
