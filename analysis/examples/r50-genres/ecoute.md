# R50 — Validation d'acceptation : écoute humaine du panneau des pièces de campagne

Rejeu **lecture seule** de la campagne r50-campagne-genres committée (commit local 9527a3e1 de la dépendance) : aucun nouveau run musical, aucun réseau, aucun WAV/numpy fabriqué. Chaque WAV relu est la conversion Timidity du MIDI committé (sha256 d'entrée du mix == MIDI publié).

**Statut : proposed, en attente de verdict humain par pièce (ListeningReview enregistré par le relecteur, jamais par la commande).** Tant que ce verdict n'est pas enregistré, aucun genre annoncé non confirmé à l'écoute n'est accepté ni promu ; les écarts sont nommés ci-dessous.

## Fichiers soumis à l'écoute (chemins spec relus)

| Fichier | Présent | sha256 | Octets | Durée WAV (s) |
|---|---|---|---:|---:|
| `analysis/examples/r50-genres/samba/samba-mix.wav` | False | `ABSENT` | None | — |
| `analysis/examples/r50-genres/jazz-blues/jazz-blues-mix.wav` | True | `3d47c8de3f627a1c` | 9330416 | 52.893265 |
| `analysis/examples/r50-genres/rock/rock-mix.wav` | False | `ABSENT` | None | — |
| `analysis/examples/r50-genres/piece-moderne/piece-moderne-r50-mix.wav` | True | `431e8bbe06da59b6` | 13960912 | 79.143243 |
| `analysis/examples/r50-genres/campagne.md` | True | `4e70bbe934040435` | 21355 | — |

## samba — genre NON promu, aucune pièce committée

- Motif r50 : lacune.samba_bossa_clave_montuno_mh252_ar111 = sans_preuve / d_detecteur_nouveau_requis_gel_r43 (aucun concept samba/bossa/clave/montuno dans concepts.json ni les 16 nouveaux r49 ; MHIS-252 lacune_nommee sans syllabus propre, AR-111 bossa en contre-cas d'ecoute hors programme) ; piano.latin_cycle_hand_role_split = sans_preuve / d_main_non_encodee_midi (OPIAN-300 clave/son/montuno/timba/samba/6-8 au programme, mains non encodees en MIDI). Aucun patron samba/clave/bossa dans le generateur (seuls backbeat/charleston/backbeat_charleston, batterie canal 9 au sens etroit). Renvoi campagne r50-campagne-genres : preuve nouvelle = detecteur nouveau gel r43, hors perimetre de cette campagne sans invention.
- Concepts non promus : `['lacune.samba_bossa_clave_montuno_mh252_ar111', 'piano.latin_cycle_hand_role_split']`. Aucun fichier WAV/MIDI aux chemins spec ; critères perceptuels du genre injugeables à l'écoute — écart nommé au verdict, genre non promu.

### Critères perceptuels nommés pour ce genre (verdict humain requis)

- Groove/clave samba-bossa identifiable aux sections annoncées (aucune pièce committée : critère injugeable, écart nommé, genre non promu). → verdict : `à juger à l'écoute` (non rempli par la commande).
- Batterie/percussion distinguée comme percussion latine (aucun patron samba/clave/bossa au générateur r50). → verdict : `à juger à l'écoute` (non rempli par la commande).
- Densité conforme aux comptes publiés (aucun compte : pièce absente). → verdict : `à juger à l'écoute` (non rempli par la commande).

## jazz-blues — pièce committée (24 slots, statut run `proposed`)

- Densité publiée à confronter à l'écoute : 537 événements (squelette 95, figurés 442), par partie `{'double_bass_1': 96, 'drums_1': 240, 'piano_1': 120, 'trumpet_1': 81}`, onsets distincts 214, patrons `{'arpege': 144, 'backbeat_charleston': 132, 'charleston': 108, 'passage': 33, 'plaque': 24, 'pulsation': 96}`.
- MIDI relu indépendamment : type 1, 4 pistes, tempo 112.0 bpm (set_tempo relu), programmes `[('double_bass_1', [{'canal': 0, 'programme': 43}]), ('drums_1', []), ('piano_1', [{'canal': 1, 'programme': 0}]), ('trumpet_1', [{'canal': 2, 'programme': 56}])]`.
- Batterie relue : canal [9], touches GM [38, 42, 44], note_on=240, programme batterie=[] (aucun ; canal 9 mélodique absent).
- Durées : MIDI 50.893 s au tempo relu ; WAV mix 52.893265 s ; écart WAV−MIDI 2.000435 s (queue de conversion publiée ~2 s). Signatures relues `[{'tick': 0, 'numerator': 4, 'denominator': 4}, {'tick': 7680, 'numerator': 6, 'denominator': 8}, {'tick': 22560, 'numerator': 4, 'denominator': 4}]` == attendues `[[0, 4, 4], [7680, 6, 8], [22560, 4, 4]]`.
- Rendu : moteur `midi-reel-timidity` (backend midi-reel), mix_sha256_entree_midi == MIDI publié (`c1ff72dd38922da853c8c95a5c0244432492b2b53ba184b4382ce7127b4c0d0a`) ; budgets : aucun dépasseur nommé (`[]`), timings `{'intent': 0.0, 'traits': 0.003, 'plan': 0.057, 'symbolic': 0.799, 'reanalyse': 0.0, 'facade': 0.01, 'critique': 0.116, 'audio': 2.952, 'review': 0.141}`.
- Generic_unproven : {'slots': 24, 'generic': 2, 'generic_share': 0.0833, 'par_section': {'S1': [0], 'S2': [0]}} ; rests publiés n=1 ; unités citées par position `['cadence_schema_arrivee', 'grille_notation_metrique', 'r49_collections_hauteurs_regions', 'r49_continuation_retour_contextuels', 'r49_metrique_hierarchie_groupement', 'r49_rythme_periodes_subdivisions', 'r50_echanges_reciproques_alternance_prouvee', 'r50_grille_notation_alignement_temoin', 'r50_horloge_metrique_ticks', 'r50_rythme_swing_subdivisions_ticks', 'schema_predominant_dominante', 'sonorite_classes_hauteurs']`.

### Positions annoncées (à écouter aux temps ci-dessous)

| Section | Temps (s, tempo relu) | Clé/rôle | Métrique | Figuration | Événements/partie | Cadence/slots génériques |
|---|---|---|---|---|---|---|
| S1 | 0.0–25.178558 | `A`/exposition | {'4': {'denominator': 8, 'numerator': 6, 'source': 'llm_parameter'}} ; silences=[{'bar_in_section': 2, 'part': 'trumpet', 'position': 2, 'section_id': 'S1', 'section_key': 'A', 'source': 'llm_parameter'}] ; rôles={'piano': 'accompagnement', 'trumpet': 'soliste'} | {'double_bass': 'arpege', 'drums': 'charleston', 'piano': 'plaque', 'trumpet': 'passage'} | {'trumpet_1': 33, 'piano_1': 24, 'double_bass_1': 48, 'drums_1': 108} | cad=half génériques=[0] |
| S2 | 25.178558–50.89283 | `B`/developpement | {'denominator': 4, 'numerator': 4, 'source': 'plan_default'} | {'double_bass': 'arpege', 'drums': 'backbeat_charleston', 'piano': 'pulsation', 'trumpet': 'arpege'} | {'trumpet_1': 48, 'piano_1': 96, 'double_bass_1': 48, 'drums_1': 132} | cad=authentic génériques=[0] |

- Silence trompette daté relu au MIDI : gap {'debut_tick': 3840, 'fin_tick': 5760, 'debut_s': 4.285712, 'fin_s': 6.428568, 'duree_noires': 4.0, 'gaps_ge_1_noire': 1} (publié : S1, bar_in_section=2, position=2). 6/8 intra-section à t=8.571 s (tick 7680, slot 4 S1). Batterie : S1 charleston (108 frappes, touches 42/44), S2 backbeat_charleston (132 frappes dont 24× GM38). Grille : chord_labels I/ii/V répétés — pas une grille blues 12 mesures prouvée.

### Critères perceptuels nommés pour ce genre (verdict humain requis)

- Grille blues/comping et rythme swing-texte identifiables (unités citées r50_rythme_swing_subdivisions_ticks, subdivisions/métrique/horloge ; grille blues 12 mesures et comping NON prouvés r50). → verdict : `à juger à l'écoute` (non rempli par la commande).
- Section rythmique dont batterie canal 9 (S1 charleston, S2 backbeat_charleston) distinguée des lignes mélodiques (trompette/piano/contrebasse). → verdict : `à juger à l'écoute` (non rempli par la commande).
- Métrique intra-section 6/8 audible à la position annoncée (S1 slot 4, tick 7680) et silence daté trompette (S1 bar 2 position 2). → verdict : `à juger à l'écoute` (non rempli par la commande).
- Densité conforme aux comptes publiés (24 slots, 537 événements) et rôles S1 (trompette soliste, piano accompagnement). → verdict : `à juger à l'écoute` (non rempli par la commande).

## rock — genre NON promu, aucune pièce committée

- Motif r50 : lacune.rock_funk = sans_preuve / c_sans_fondement_fragmentaire (recherche fermee : aucun concept_id rock/funk dans concepts.json (220), les 16 nouveaux r49, ni la couverture r50 ; aucun cours ne nomme rock/funk dans un heading d'apprentissage). lacune.formes_chanson_intro_couplet_refrain_bridge = sans_preuve / d_detecteur_nouveau_requis_gel_r43 : les formes chanson (intro/couplet/refrain/bridge) ne sont pas prouvees r50. Le patron batterie backbeat (GM38 temps 2/4, canal 9 prouve au sens etroit : percussion.attack_layout) ne prouve aucun groove rock/funk (promotion par analogie interdite). Aucune piece fabriquee.
- Concepts non promus : `['lacune.rock_funk', 'lacune.formes_chanson_intro_couplet_refrain_bridge']`. Aucun fichier WAV/MIDI aux chemins spec ; critères perceptuels du genre injugeables à l'écoute — écart nommé au verdict, genre non promu.

### Critères perceptuels nommés pour ce genre (verdict humain requis)

- Backbeat/batterie et forme annoncée audibles (aucune pièce committée : genre non promu, motif r50 ; le patron backbeat batterie seul ne prouve aucun groove rock). → verdict : `à juger à l'écoute` (non rempli par la commande).

## piece-moderne — pièce committée (40 slots, statut run `proposed`)

- Densité publiée à confronter à l'écoute : 696 événements (squelette 128, figurés 568), par partie `{'drums_1': 248, 'flute_1': 112, 'guitar_1': 256, 'piano_1': 80}`, onsets distincts 264, patrons `{'arpege': 224, 'backbeat': 16, 'backbeat_charleston': 88, 'charleston': 144, 'passage': 48, 'plaque': 16, 'pulsation': 160}`.
- MIDI relu indépendamment : type 1, 4 pistes, tempo 112.0 bpm (set_tempo relu), programmes `[('drums_1', []), ('flute_1', [{'canal': 0, 'programme': 73}]), ('guitar_1', [{'canal': 1, 'programme': 24}]), ('piano_1', [{'canal': 2, 'programme': 0}])]`.
- Batterie relue : canal [9], touches GM [38, 42, 44], note_on=248, programme batterie=[] (aucun ; canal 9 mélodique absent).
- Durées : MIDI 77.143 s au tempo relu ; WAV mix 79.143243 s ; écart WAV−MIDI 2.000427 s (queue de conversion publiée ~2 s). Signatures relues `[{'tick': 0, 'numerator': 4, 'denominator': 4}, {'tick': 15360, 'numerator': 3, 'denominator': 4}, {'tick': 26880, 'numerator': 4, 'denominator': 4}, {'tick': 42240, 'numerator': 3, 'denominator': 4}, {'tick': 53760, 'numerator': 4, 'denominator': 4}]` == attendues `[[0, 4, 4], [15360, 3, 4], [26880, 4, 4], [42240, 3, 4], [53760, 4, 4]]`.
- Rendu : moteur `midi-reel-timidity` (backend midi-reel), mix_sha256_entree_midi == MIDI publié (`ef99eb7f6effa8f69163ea6f727ad31d581d7889972883e3778cec5cfdcf8d1d`) ; budgets : aucun dépasseur nommé (`[]`), timings `{'intent': 0.0, 'traits': 0.003, 'plan': 0.118, 'symbolic': 1.493, 'reanalyse': 0.0, 'facade': 0.01, 'critique': 0.155, 'audio': 4.0, 'review': 0.12}`.
- Generic_unproven : {'slots': 40, 'generic': 6, 'generic_share': 0.15, 'par_section': {'S1': [0], 'S2': [0], 'S3': [0], 'S4': [0], 'S5': [0, 4]}} ; rests publiés n=32 ; unités citées par position `['cadence_schema_arrivee', 'grille_notation_metrique', 'r49_collections_hauteurs_regions', 'r49_continuation_retour_contextuels', 'r49_metrique_hierarchie_groupement', 'r49_rythme_periodes_subdivisions', 'schema_predominant_dominante', 'sonorite_classes_hauteurs']`.

### Positions annoncées (à écouter aux temps ci-dessous)

| Section | Temps (s, tempo relu) | Clé/rôle | Métrique | Figuration | Événements/partie | Cadence/slots génériques |
|---|---|---|---|---|---|---|
| S1 | 0.0–17.142848 | `refrain`/refrain | {'denominator': 4, 'numerator': 4, 'source': 'plan_default'} | {'drums': 'charleston', 'flute': 'arpege', 'guitar': 'pulsation', 'piano': 'plaque'} | {'flute_1': 32, 'guitar_1': 64, 'piano_1': 8, 'drums_1': 72} | cad=half génériques=[0] |
| S2 | 17.142848–29.999984 | `episode-1`/episode | {'denominator': 4, 'numerator': 3, 'source': 'llm_parameter'} | {'drums': 'silence', 'flute': 'passage', 'guitar': 'silence', 'piano': 'silence'} | {'flute_1': 24} | cad=None génériques=[0] |
| S3 | 29.999984–47.142832 | `refrain`/refrain | {'denominator': 4, 'numerator': 4, 'source': 'llm_parameter'} | {'drums': 'backbeat_charleston', 'flute': 'arpege', 'guitar': 'pulsation', 'piano': 'plaque'} | {'flute_1': 32, 'guitar_1': 64, 'piano_1': 8, 'drums_1': 88} | cad=None génériques=[0] |
| S4 | 47.142832–59.999968 | `episode-2`/episode | {'denominator': 4, 'numerator': 3, 'source': 'llm_parameter'} | {'drums': 'charleston', 'flute': 'silence', 'guitar': 'arpege', 'piano': 'pulsation'} | {'guitar_1': 64, 'piano_1': 32, 'drums_1': 72} | cad=None génériques=[0] |
| S5 | 59.999968–77.142816 | `refrain`/refrain | {'denominator': 4, 'numerator': 4, 'source': 'llm_parameter'} | {'drums': 'backbeat', 'flute': 'passage', 'guitar': 'arpege', 'piano': 'arpege'} | {'flute_1': 24, 'guitar_1': 64, 'piano_1': 32, 'drums_1': 16} | cad=authentic génériques=[0, 4] |

- Notes relues par section (MIDI indépendant) : `{'drums_1': {'S1': 72, 'S3': 88, 'S4': 72, 'S5': 16}, 'flute_1': {'S1': 32, 'S2': 24, 'S3': 32, 'S5': 24}, 'guitar_1': {'S1': 64, 'S3': 64, 'S4': 64, 'S5': 64}, 'piano_1': {'S1': 8, 'S3': 8, 'S4': 32, 'S5': 32}}` — S2 = flûte seule (24), S4 sans flûte (silence écrit) ; rests publiés n=32. Batterie : S1 charleston 72, S3 backbeat_charleston 88, S4 charleston 72, S5 backbeat 16 (GM38 seul), S2 silence.

### Critères perceptuels nommés pour ce genre (verdict humain requis)

- Structure rondo audible aux sections annoncées (refrain S1/S3/S5, épisodes S2/S4) avec métriques changeantes 4/4↔3/4 aux signatures annoncées. → verdict : `à juger à l'écoute` (non rempli par la commande).
- Silences écrits perceptibles (S2 : seule flûte ; S4 : flûte silencieuse) et solo flûte S2 aux positions annoncées. → verdict : `à juger à l'écoute` (non rempli par la commande).
- Batterie canal 9 par section (charleston S1/S4, backbeat_charleston S3, backbeat S5) distinguée des lignes mélodiques ; densité conforme aux comptes publiés (40 slots, 696 événements). → verdict : `à juger à l'écoute` (non rempli par la commande).

## Écarts nommés avant écoute (jamais acceptés silencieusement)

- samba : genre NON promu et pièce absente (aucun WAV/MIDI committé aux chemins spec) ; motif r50 : lacune.samba_bossa_clave_montuno_mh252_ar111 = sans_preuve / d_detecteur_nouveau_requis_gel_r43 (aucun concept samba/bossa/clave/montuno dans concepts.json ni les 16 nouveaux r49 ; MHIS-252 lacune_nommee sans syllabus propre, AR-111 bossa en contre-cas d'ecoute hors programme) ; piano.latin_cycle_ha… Concepts non promus : ['lacune.samba_bossa_clave_montuno_mh252_ar111', 'piano.latin_cycle_hand_role_split']. À nommer au verdict comme écart, jamais accepté silencieusement.
- jazz-blues : pièce promue au sens étroit uniquement — concepts annoncés NON prouvés/non promus : ['jazz.blues_comping_coordination', 'jazz.rhythm_section_entry_alignment', 'jazz.vocal_four_part_rhythm', 'jazz.aaba_form_development', 'jazz.extended_chords_ninth_to_thirteenth', 'jazz.orchestra_vertical_chord_arrangement_function']. Sens étroit : Pièce produite et promue UNIQUEMENT pour les unités prouvées citées par position et relues (harmony.jazz_guide_arrivals via r50_jazz_guides_prouves ; subdivisions/metrique/horloge grille r50 ; batterie canal 9 r50_batterie_canal9_dispersion ; alternance r50_ec…
- rock : genre NON promu et pièce absente (aucun WAV/MIDI committé aux chemins spec) ; motif r50 : lacune.rock_funk = sans_preuve / c_sans_fondement_fragmentaire (recherche fermee : aucun concept_id rock/funk dans concepts.json (220), les 16 nouveaux r49, ni la couverture r50 ; aucun cours ne nomme rock/funk dans un heading d'apprentissage). lacune.formes_chanson_intro_couplet_refrain_bridge = sa… Concepts non promus : ['lacune.rock_funk', 'lacune.formes_chanson_intro_couplet_refrain_bridge']. À nommer au verdict comme écart, jamais accepté silencieusement.
- piece-moderne : pièce promue au sens étroit uniquement — concepts annoncés NON prouvés/non promus : ['jazz.aaba_form_development', 'arranging.vocal_groove_relay_across_voices', 'guitar.idiomatic_voicings', 'piano.two_hand_keyboard_writing', 'voice.writing_tessitura_and_breath', 'lacune.formes_chanson_intro_couplet_refrain_bridge', 'lacune.role_solo_nomme']. Sens étroit : Pièce moderne complète promue au sens étroit prouvé (rondo déclaré, métriques par section, silences écrits, alternance de rôles générique prouvée). Concepts modernes sans preuve (AABA, relais vocal, doigté guitare, mains piano, tessiture vocale, electroacousti…
- jazz-blues écart-unité `harmony.jazz_guide_arrivals_non_instancie` : harmony.jazz_guide_arrivals (prouve a_prouve_localise, unite r50_jazz_guides_prouves) non cite par position dans cette demande : la piece est promue pour les unites relues ci-dessus, pas pour les guides d'arrivee
- jazz-blues écart-unité `batterie_citee_par_figuration` : ['evenement_attaque_duree', 'ligne_tons_etrangers', 'r49_percussion_dispositions', 'r50_batterie_canal9_dispersion', 'sonorite_classes_hauteurs', 'texture_couches_synchrones']
- jazz-blues S1 : slots generic_unproven [0] (à juger comme limites, pas comme succès).
- jazz-blues S2 : slots generic_unproven [0] (à juger comme limites, pas comme succès).
- piece-moderne écart-unité `unites_r50_corps_non_instanciees` : ['r50_rythme_swing_subdivisions_ticks', 'r50_grille_notation_alignement_temoin', 'r50_echanges_reciproques_alternance_prouvee']
- piece-moderne écart-unité `batterie_citee_par_figuration` : ['evenement_attaque_duree', 'grille_notation_metrique', 'ligne_tons_etrangers', 'r49_familles_motif_variations', 'r49_percussion_dispositions', 'r50_batterie_canal9_dispersion', 'sonorite_classes_hauteurs', 'texture_couches_synchrones']
- piece-moderne S1 : slots generic_unproven [0] (à juger comme limites, pas comme succès).
- piece-moderne S2 : slots generic_unproven [0] (à juger comme limites, pas comme succès).
- piece-moderne S3 : slots generic_unproven [0] (à juger comme limites, pas comme succès).
- piece-moderne S4 : slots generic_unproven [0] (à juger comme limites, pas comme succès).
- piece-moderne S5 : slots generic_unproven [0, 4] (à juger comme limites, pas comme succès).
- jazz-blues : les chord_labels relus (I/ii/V répétés, 12 par section) ne constituent pas une grille blues 12 mesures prouvée ; comping et alignement de section rythmique non promus (voir concepts_non_promus ci-dessus) — écart nommé.

## Contre-cas publiés par la campagne

- `moteur_absent` : {"status": "echec", "motif": "moteur_midi_absent:timidity+fluidsynth", "wall_seconds": 0.359, "exit_code": 0, "stderr_tail": "", "aucun_wav": true, "mix_statut": "echec"}
- `palier_depasse` : {"status": "refused_over_symbolic_limit", "motif": "symbolic_refused_over_limit: plan de 128 créneaux > 120 créneaux budgétés", "slots": 128, "max_slots": 120, "budget_symbolique": null, "refus_palier_nommes": true}
- `instrument_sans_programme` : {"refus_nommes": true, "ecarts": [], "pertes_programme": [{"champ": "programme", "raison": "partie 'refusee' : instrument 'instrument_inconnu_r50' sans programme GM declare dans la table unique anamu.midi_programs : refusee, aucun programme par defaut"}], "conflits": ["declared_part_without_line"]}

## Gabarit de verdict (vide — ListeningReview par pièce, à remplir par le relecteur uniquement)

- Relecteur : 
- Date d'écoute : 
- samba — fichiers écoutés (chemin + sha256 du tableau ci-dessus) : 
  verdict groove/identité par genre : `identifiable / non identifiable / partiel` : 
  verdict timbres dont batterie : 
  verdict structure/métriques/silences/solos aux positions annoncées : 
  verdict densité vs comptes publiés : 
  écarts nommés (concepts/genres annoncés non identifiables) : 
- jazz-blues — fichiers écoutés (chemin + sha256 du tableau ci-dessus) : 
  verdict groove/identité par genre : `identifiable / non identifiable / partiel` : 
  verdict timbres dont batterie : 
  verdict structure/métriques/silences/solos aux positions annoncées : 
  verdict densité vs comptes publiés : 
  écarts nommés (concepts/genres annoncés non identifiables) : 
- rock — fichiers écoutés (chemin + sha256 du tableau ci-dessus) : 
  verdict groove/identité par genre : `identifiable / non identifiable / partiel` : 
  verdict timbres dont batterie : 
  verdict structure/métriques/silences/solos aux positions annoncées : 
  verdict densité vs comptes publiés : 
  écarts nommés (concepts/genres annoncés non identifiables) : 
- piece-moderne — fichiers écoutés (chemin + sha256 du tableau ci-dessus) : 
  verdict groove/identité par genre : `identifiable / non identifiable / partiel` : 
  verdict timbres dont batterie : 
  verdict structure/métriques/silences/solos aux positions annoncées : 
  verdict densité vs comptes publiés : 
  écarts nommés (concepts/genres annoncés non identifiables) : 
- Verdict global : un genre annoncé non identifiable est nommé écart et reste non promu.

## Limites

- Le statut `proposed` de la campagne ne vaut pas acceptation musicale ; seul le verdict ListeningReview enregistré ensuite par le relecteur accepte.
- Samba et rock : aucune pièce n'existe à écouter ; ne pas présenter un patron backbeat/charleston comme groove samba ou rock (promotion par analogie interdite).
- `--verify-only` absent de `r50_campaign_genres.py` : la commande spec échoue en usage (code 2 constaté) ; ce rejeu lecture seule + `r50_promotion_guard.py` la remplacent.

Rejeu lecture seule : OK (32/32 confrontations conformes). Ce résultat technique ne vaut pas acceptation musicale.

JSON machine joint : `ecoute.json`.
