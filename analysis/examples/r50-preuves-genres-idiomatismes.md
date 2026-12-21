# r50 — Preuves des genres et idiomatismes modernes

Registre : `analysis/knowledge/r50-genre-proofs.json` (21 lignes, extension bornée de
r49 + r50-rythme, lus seuls). Gel r43 tenu : 41 détecteurs v1, aucun ajouté.
Règle héritée : **prouvé = détecteur des 41 v1 + émission réelle sur témoin du dépôt +
span numérique localisé**. Aucune promotion par analogie ; aucun concept/cours inventé
(fragment cité avec heading vérifiable).

## Table par genre/idiome

| Famille | Ligne | Classe | Décision / preuve (témoin + span) |
|---|---|---|---|
| latin/samba/bossa | `piano.latin_cycle_hand_role_split` (OPIAN-300 Q1/Q2) | sans_preuve | `d_main_non_encodee_midi` — mains non encodées, Q1 MIDI_PROXY/AUDIO requis, Q2 aucun MIDI |
| latin/samba/bossa | clave/son/montuno/timba/samba/6-8, bossa (MHIS-252 `lacune_nommee`, AR-111 contre-cas) | sans_preuve | `d_detecteur_nouveau_requis_gel_r43` — aucun concept samba/bossa/clave/montuno dans 220+16 |
| jazz/blues | `harmony.jazz_guide_arrivals` | **prouvé** | `jazz_voicing_context` v1, `docs/courses/berklee/HR-114/exemple.mid`, span `altered-dominant-execution.md:9` (fond la7 [45,57,61,64,67] 3840–5664) |
| jazz/blues | `jazz.blues_comping_coordination` (MUEN-592) | sans_preuve | `d_detecteur_nouveau_requis_gel_r43` — grille blues/comping jamais émise |
| jazz/blues | `jazz.rhythm_section_entry_alignment` (AR-340) | sans_preuve | `d_detecteur_nouveau_requis_gel_r43` — alignement de section jamais nommé |
| jazz/blues | `jazz.vocal_four_part_rhythm` (MUEN-563) | sans_preuve | `d_detecteur_nouveau_requis_gel_r43` — coordination vocale jamais émise |
| jazz/blues | `jazz.aaba_form_development` (CM-371) | sans_preuve | `d_detecteur_nouveau_requis_gel_r43` — label AABA jamais émis par form.* |
| jazz/blues | `jazz.extended_chords_ninth_to_thirteenth` (MTE-1315) | sans_preuve | `d_detecteur_nouveau_requis_gel_r43` — extensions 9–13/cycle ii–V–I jamais nommés |
| jazz/blues | `jazz.orchestra_vertical_chord_arrangement_function` (21M-342) | sans_preuve | `d_detecteur_nouveau_requis_gel_r43` — fonctions d'arrangement jamais distinguées |
| rock/funk | rock/funk (r50-couverture) | sans_preuve | `c_sans_fondement_fragmentaire` — **aucune attestation** rock/funk dans 220+16 ni headings couverture ; renvoi campagne |
| formes chanson | intro/couplet/refrain/bridge | sans_preuve | `d_detecteur_nouveau_requis_gel_r43` — lacune r49 nommée ; `form.*` générique ≠ rôles de chanson |
| chanson/solo | rôle solo nommé | sans_preuve | `d_detecteur_nouveau_requis_gel_r43` — aucun concept solo dans 220+16 |
| chanson/solo | `orchestration.reciprocal_exchange` (alternances génériques) | **prouvé** (sens étroit) | `formal_context` v1, `docs/courses/mcgill/MUTH-151/sentence-periode-hybride.mid`, span `adjacent-cell-sequences.md:11` — échange de rôles, jamais label solo |
| guitare | `guitar.idiomatic_voicings` (CM-225) | sans_preuve | `d_doigte_non_encode_midi` — hauteurs encodées, pas cordes/doigtés (propre limite du cours) |
| piano | `piano.two_hand_keyboard_writing` (CM-261) | sans_preuve | `d_main_non_encodee_midi` — canaux ≠ mains, ergonomie non encodée |
| batterie | `percussion.attack_layout` (canal 9) | **prouvé** (sens étroit) | `percussion_context` v1, `docs/courses/berklee-online/OCMUS-105/contre-rythme-3-contre-2-linearise.mid`, span `r50-preuves-rythme-percussion.md:62` — layout, jamais groove de genre |
| voix | `voice.writing_tessitura_and_breath` (CM-355) | sans_preuve | `d_contexte_vocal_requis` — respiration/exécution hors MIDI seul |
| violon | techniques de cordes frottées (CM-341, MUI-1303A) | sans_preuve | `d_technique_non_encodee_midi` — GM ≠ archet/doigté/double corde ; aucun concept violon 220+16 |
| voix/groove | `arranging.vocal_groove_relay_across_voices` (OCWPR-334) | sans_preuve | `d_detecteur_nouveau_requis_gel_r43` — relais vocal du groove jamais nommé |
| spectral/électro | `electroacoustic.fixed_vs_live_association` (CM-357) | hors_périmètre | `d_hors_perimetre_midi_actuel` — dispositif audio, hors observable MIDI |
| spectral/électro | `electroacoustic.sound_to_form_abstraction` (21M-361) | hors_périmètre | `d_hors_perimetre_midi_actuel` — matière audio/spectrale |

Comptes fermés : 21 lignes = 3 prouvées + 16 sans_preuve + 2 hors_périmètre, 0 sans classe,
**0 promotion par analogie**, 0 concept inventé (`lacune.*` = lignes nommées, pas des concepts).

## Ce qui n'est jamais promu

- `jazz_guide_arrivals` ne prouve ni blues, ni comping, ni section rythmique.
- `percussion.attack_layout` (canal 9) ne prouve aucun groove rock/funk/jazz.
- Les alternances génériques ne nomment ni solo, ni couplet/refrain.
- AR-111 (bossa/capverdien, *Song for My Father*) est un contre-cas d'écoute en ressource
  parallèle, pas une attestation de genre ; MHIS-252 reste `lacune_nommee` sans syllabus propre.
- Rock/funk : aucune pièce correspondante → renvoi explicite à **r50-campagne-genres**
  (aucun genre promu sans pièce).

## Garde-fou

`analysis/validation/r50_genres_proofs_guard.py` : vert seulement si comptes fermés,
chaque prouvé cite détecteur 41 v1 + témoin existant du dépôt + span ligne valide,
chaque ligne a ≥1 fragment (heading vérifié), lacunes chanson/solo/rock nommées,
0 promotion par analogie. `--countercase` injecte 3 rouges nommés (span invalide,
témoin hors dépôt, analogie inventée).
