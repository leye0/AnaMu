# R49 — Campagne : pièce moderne complète via le vocabulaire étendu

Commande unique bornée `timeout 600 python3 analysis/validation/r49_campaign_moderne.py` (worker séquentiel, threads à 1, timeouts explicites, sorties sous `$TMPDIR` purgées sauf `--keep`) : `compose()` **sans vocabulary explicite** (défaut produit, registre étendu `/2` chargé par défaut), Intent structuré `no_llm=True` (aucun réseau), seed 42. Pièce flûte/guitare/piano, forme `rondo` (équivalent prouvé : refrain repris, épisodes contrastés), 40 créneaux (palier prouvé r46 33-64), métriques par section alternées 4/4↔3/4 écrites au MIDI, patrons `silence` écrits, section solo flûte nommée. Conversion MIDI réelle chaîne r46 (Timidity + SoundFont GM, programmes GM écrits, mix = conversion du MIDI complet).

**Statut revendiqué : proposition en attente.** Aucune acceptation musicale ; l'écoute humaine des WAV livrés est la tâche suivante.

## Pièce générée

- Statut run `proposed`, wall 6.045 s ; slots 40, événements 448 (squelette 128, figurés 320), par partie `{'flute_1': 112, 'guitar_1': 256, 'piano_1': 80}`, par patron `{'arpege': 224, 'passage': 48, 'plaque': 16, 'pulsation': 160}`, onsets distincts 168, partition des durées ok=True.
- Temps par étape vs budgets publiés (plan ≤10 s, symbolique palier 33-64 ≤5 s, critique ≤30 s, audio ≤20 s, conversion ≤20 s/conversion, réanalyse séparée non relancée `skip_reanalyse`) : `{"intent": {"status": "ok", "wall_seconds": 0.0, "budget_seconds": null, "within_budget": null}, "traits": {"status": "skipped", "wall_seconds": 0.004, "budget_seconds": null, "within_budget": null}, "plan": {"status": "ok", "wall_seconds": 0.103, "budget_seconds": 10.0, "within_budget": true}, "symbolic": {"status": "ok", "wall_seconds": 1.465, "budget_seconds": 5.0, "within_budget": true}, "reanalyse": {"status": "skipped", "wall_seconds": 0.0, "budget_seconds": null, "within_budget": null}, "facade": {"status": "skipped", "wall_seconds": 0.014, "budget_seconds": 60.0, "within_budget": true}, "critique": {"status": "ok", "wall_seconds": 0.16, "budget_seconds": 30.0, "within_budget": true}, "audio": {"status": "ok", "wall_seconds": 3.748, "budget_seconds": 20.0, "within_budget": true}, "review": {"status": "ok", "wall_seconds": 0.094, "budget_seconds": null, "within_budget": null}}` ; dépasseurs nommés : `[]`.
- MIDI relu : type 1, 3 pistes, programmes `{'flute_1': [73], 'guitar_1': [24], 'piano_1': [0]}`, sha256 `c8ffeeb631de9b01a0bb50870007cb587a6c25bc87598a6e34f6cd66a80ff827`. Moteur `midi-reel-timidity`, SoundFont `/usr/share/sounds/sf2/FluidR3_GM.sf2` (sha256 `74594e8f4250680adf590507a306655a299935343583256f3b722c48a1bc1cb0`).
- Mix : sha256 d'entrée MIDI `c8ffeeb631de9b01a0bb50870007cb587a6c25bc87598a6e34f6cd66a80ff827` == MIDI publié ; conversions : stem:flute_1=0.778 s (converti); stem:guitar_1=0.712 s (converti); stem:piano_1=0.768 s (converti); mix=1.203 s (converti).
- Stems convertis (vérifiés au run, hashes au JSON ; seuls MIDI + mix sont commités selon la liste de fichiers de la tâche) : `[('flute_1', 73, 'converti', 'f9d8d859b17427228f27cc1ba53816f0119157a55f03b8e45f5c3e8329a30303'), ('guitar_1', 24, 'converti', '9894a08ed9543b3dfa1e84510278864e9c87ab3c1da1f1995fea5dc6bf72df75'), ('piano_1', 0, 'converti', '50066421e0f1b1cc16cfb441fddc840920d70c7853c0a54943db691a44631886')]`.

## Part generic_unproven — avant/après vs benchmark figé

- Pièce moderne : **15/40** (0.375) après promotion (corps entier r49).
- Benchmark figé avant promotion (sonate96) : **85/96** (0.8854).
- Sonate96 après corps entier (publié par la tâche dépendance) : **33/96** (0.3438).
- Limite : demandes différentes, pas un contre-factuel même-pièce (benchmarks de demandes différentes (sonate96 figée vs pièce moderne 40 créneaux) : la part de la pièce n'est pas un contre-factuel même-pièce). Positions génériques de la pièce par section : `{'S1': [0, 3, 6], 'S2': [0, 3, 6], 'S3': [0, 3, 6], 'S4': [0, 3, 6], 'S5': [0, 3, 4]}`.

## Relecture section par section

| Section | Clé/rôle | Créneaux | Étiquettes == slots | Génériques | Cadence relue | Unités citées par position | Figuration | Événements/partie | Écarts concepts |
|---|---|---:|---|---:|---|---|---|---|---|
| S1 | `refrain`/refrain | 8 | True | `[0, 3, 6]` | `half` | `['cadence_schema_arrivee', 'grille_notation_metrique', 'r49_collections_hauteurs_regions', 'r49_metrique_hierarchie_groupement', 'r49_rythme_periodes_subdivisions', 'schema_predominant_dominante', 'sonorite_classes_hauteurs']` | `{'flute': 'arpege', 'guitar': 'pulsation', 'piano': 'plaque'}` | `{'flute_1': 32, 'guitar_1': 64, 'piano_1': 8}` | `[]` |
| S2 | `episode-1`/episode | 8 | True | `[0, 3, 6]` | `None` | `['cadence_schema_arrivee', 'grille_notation_metrique', 'r49_collections_hauteurs_regions', 'r49_metrique_hierarchie_groupement', 'r49_rythme_periodes_subdivisions', 'schema_predominant_dominante', 'sonorite_classes_hauteurs']` | `{'flute': 'passage', 'guitar': 'silence', 'piano': 'silence'}` | `{'flute_1': 24}` | `['harmony.cadential_arrival_shape']` |
| S3 | `refrain`/refrain | 8 | True | `[0, 3, 6]` | `None` | `['cadence_schema_arrivee', 'grille_notation_metrique', 'r49_collections_hauteurs_regions', 'r49_metrique_hierarchie_groupement', 'r49_rythme_periodes_subdivisions', 'schema_predominant_dominante', 'sonorite_classes_hauteurs']` | `{'flute': 'arpege', 'guitar': 'pulsation', 'piano': 'plaque'}` | `{'flute_1': 32, 'guitar_1': 64, 'piano_1': 8}` | `[]` |
| S4 | `episode-2`/episode | 8 | True | `[0, 3, 6]` | `None` | `['cadence_schema_arrivee', 'grille_notation_metrique', 'r49_collections_hauteurs_regions', 'r49_metrique_hierarchie_groupement', 'r49_rythme_periodes_subdivisions', 'schema_predominant_dominante', 'sonorite_classes_hauteurs']` | `{'flute': 'silence', 'guitar': 'arpege', 'piano': 'pulsation'}` | `{'guitar_1': 64, 'piano_1': 32}` | `['harmony.cadential_arrival_shape']` |
| S5 | `refrain`/refrain | 8 | True | `[0, 3, 4]` | `authentic` | `['cadence_schema_arrivee', 'grille_notation_metrique', 'r49_collections_hauteurs_regions', 'r49_metrique_hierarchie_groupement', 'r49_rythme_periodes_subdivisions', 'schema_predominant_dominante', 'sonorite_classes_hauteurs']` | `{'flute': 'passage', 'guitar': 'arpege', 'piano': 'arpege'}` | `{'flute_1': 24, 'guitar_1': 64, 'piano_1': 32}` | `[]` |

## Instanciation moderne — tables relues

- Sonde de forme : `{'form_tentative': 'rondo', 'statut': 'proposed', 'erreur': None, 'wall_seconds': 5.84, 'choix': 'rondo', 'motif_choix': 'sonde rondo proposed (correctif faisceau sections reprises commité) : forme rondo retenue'}`.
- Forme choisie : `rondo`.

### Équivalence structure chanson ↔ sections générées

| Annoncé | Section générée | Clé/rôle moteur | Équivalence | Retrouvé |
|---|---|---|---|---|
| refrain | S1 | `refrain`/refrain | identique (section nommée refrain du gabarit rondo) | True |
| couplet | S2 | `episode-1`/episode | équivalent prouvé : episode-1 (section contrastée du rondo, rôle episode) | True |
| refrain (retour) | S3 | `refrain`/refrain | identique : reprise exacte du refrain (reuse_of_section_key) | True |
| bridge | S4 | `episode-2`/episode | équivalent prouvé : episode-2 contrasté avant retour final du refrain | True |
| refrain final | S5 | `refrain`/refrain | identique : refrain final, tête commune avec S1 relue par position | True |
| intro (section dédiée) | None | `None`/None | non instanciée comme section dédiée : S1 refrain ouvre la pièce (reste nommé, jamais promu intro) | False |

### Métriques, silences, solo

- Métriques par section (plan) : `{'S1': {'denominator': 4, 'numerator': 4, 'source': 'plan_default'}, 'S2': {'denominator': 4, 'numerator': 3, 'source': 'llm_parameter'}, 'S3': {'denominator': 4, 'numerator': 4, 'source': 'llm_parameter'}, 'S4': {'denominator': 4, 'numerator': 3, 'source': 'llm_parameter'}, 'S5': {'denominator': 4, 'numerator': 4, 'source': 'llm_parameter'}}` ; signatures MIDI piste 0 : `[(0, 4, 4), (15360, 3, 4), (26880, 4, 4), (42240, 3, 4), (53760, 4, 4)]` (attendues `[(0, 4, 4), (15360, 3, 4), (26880, 4, 4), (42240, 3, 4), (53760, 4, 4)]`) ; concept `rhythm.metric_grouping_change (prouvé r49, unité r49_metrique_hierarchie_groupement citée au corps par position)`.
- Silences écrits : `32` lignes de repos (section/partie/voix/start/duration au JSON) ; concepts `['motif.measured_block_returns (prouvé r49)', 'rhythm.notated_grid (grille_notation_metrique)']`.
- Solo par section : `{'S2': 'flute_1'}` ; relais de patrons : `[{'pattern': 'arpege', 'usages': [{'section': 'S1', 'partie': 'flute'}, {'section': 'S3', 'partie': 'flute'}, {'section': 'S4', 'partie': 'guitar'}, {'section': 'S5', 'partie': 'guitar'}, {'section': 'S5', 'partie': 'piano'}], 'parties_distinctes': ['flute', 'guitar', 'piano']}, {'pattern': 'pulsation', 'usages': [{'section': 'S1', 'partie': 'guitar'}, {'section': 'S3', 'partie': 'guitar'}, {'section': 'S4', 'partie': 'piano'}], 'parties_distinctes': ['guitar', 'piano']}]`.

### Concepts modernes (id concret, instanciation, relecture, reste)

| Concept | Source | Instanciation | Relecture | Reste nommé |
|---|---|---|---|---|
| `jazz.aaba_form_development` | docs/courses/berklee/CM-371.md (couverture r49) | forme rondo : retours de refrain relus (S3==S1 étiquettes ; S5 tête commune) — voir structure_rows | structure_equivalence_relue ci-dessus | détecteur de développement AABA par comparaison de phrases absent : équivalence de forme prouvée, pas le concept détecté |
| `rhythm.metric_grouping_change` | registre r49 (concept prouvé a_prouve_localise) | meter_by_section 4/4↔3/4 à chaque frontière de section | signatures MIDI piste 0 [(0, 4, 4), (15360, 3, 4), (26880, 4, 4), (42240, 3, 4), (53760, 4, 4)] == attendues [(0, 4, 4), (15360, 3, 4), (26880, 4, 4), (42240, 3, 4), (53760, 4, 4)] | aucun changement intra-section (frontières de section seulement, publié) |
| `rhythm.notated_grid` | registre r49 (declare_seul / d_moderne_sans_span_localise_detecteur_declare) | repos écrits relevés sur la grille déclarée par section (rests datés en quarts exacts) | 32 lignes de repos publiées (section/partie/voix/start/duration) | le concept détecteur reste declare_seul au registre r49 ; l'instanciation génératrice est relue position par position |
| `motif.measured_block_returns` | registre r49 (prouvé a_prouve_localise) | blocs mesurés tacets (sections entières sans attaque pour les parties en silence) | {"S2": {"parts": {"guitar_1": {"instrument_key": "guitar", "slot_ids": ["S2-1", "S2-2", "S2-3", "S2-4", "S2-5", "S2-6", "S2-7", "S2-8"], "voices": ["alto", "tenor"]}, "piano_1": {"instrument_key": "piano", "slot_ids": ["S2-1", "S2-2", "S2-3", "S2-4", "S2-5", "S2-6", "S2-7", "S2-8"], "voices": ["bass | retour du bloc sonnant après silence relu par les événements des sections suivantes |
| `arranging.vocal_groove_relay_across_voices` | docs/courses/berklee-online/OCWPR-334.md (couverture r49) | relais de patron de figuration entre parties d'une section à l'autre (table relay ci-dessous) | [{"pattern": "arpege", "usages": [{"section": "S1", "partie": "flute"}, {"section": "S3", "partie": "flute"}, {"section": "S4", "partie": "guitar"}, {"section": "S5", "partie": "guitar"}, {"section": "S5", "partie": "piano"}], "parties_distinctes": ["flute", "guitar", "piano"]}, {"pattern": "pulsati | aucune partie vocale ni texte : relais de figuration entre instruments, pas de voix chantées (jamais promu vocal) |
| `guitar.idiomatic_voicings` | docs/courses/berklee/CM-225.md (couverture r49) | guitare en arpège (densité augmentée) sur le cycle harmonique inchangé I–ii–V des sections concernées | patterns_by_section guitar=arpege + étiquettes inchangées relues section par section | doigté, résonance et relâchement non encodés au MIDI (d_doigte_non_encode_midi) ; seul le patron arpège est instancié |
| `voice.writing_tessitura_and_breath` | docs/courses/berklee/CM-355.md (couverture r49) | ligne mélodique flûte (partie soprano) avec bloc de respiration écrit (flûte tacet sur sa section silencieuse) ; tessiture relue | flute_1 pitches min=71 max=86 ; repos flûte publiés au rests | aucune voix chantée ni texte : la respiration est instanciée comme repos de la ligne mélodique, pas comme écriture vocale |
| `electroacoustic.sound_to_form_abstraction` | docs/courses/mit/21M.361.md (couverture r49) | textures horizontale (passage/arpege mélodique) vs verticale (plaque) alternées par section | patterns_by_section relus par section (table de relecture) | association électronique fixée/live non instanciée (rendu fixe Timidity seul) ; electroacoustic.fixed_vs_live_association reste hors périmètre MIDI actuel |
| `piano.two_hand_keyboard_writing / piano.latin_cycle_hand_role_split` | docs/courses/berklee/CM-261.md et berklee-online/OPIAN-300.md (couverture r49) | non instanciée en deux mains : l'allocation déclarée donne au piano la ligne de basse seule (repli multi-lignes) ; patrons plaque/pulsation/arpege sur cette ligne | declared_parts piano_1 voices=[bass] (realisation.json) ; événements piano_1 relus par section | répartition des mains non encodée au MIDI (d_main_non_encodee_midi) : jamais promue piano à deux mains |
- Correctifs moteur de cette tâche : `["composition_generation._choose_soprano : hauteurs d'origine resynchronisées sur le chemin de faisceau élu (avant : chimera de chemins, rondo generation_infeasible S3-4 sur 7 seeds)", 'composition_plan : paramètre meter_by_section + patron de figuration silence (unités grille_notation_metrique + r49_familles_motif_variations), décision section_vocabulaire pour les sections reprises', 'composition_generation : créneaux datés par métrique de section, rests publiés, critique consciente des repos déclarés', 'adaptateurs.midi_file_bytes : changements de signature écrits aux ticks de frontière de section']`.

## Contre-cas

- Moteur absent simulé (PATH vide) : statut `echec`, motif `moteur_midi_absent:timidity+fluidsynth`, aucun WAV = True. Moteur/SoundFont absents = échec explicite nommé, jamais de repli numpy promu.

## Contrôles

- OK `budgets_publies_v2` {"<=16_slots_seconds": 2.0, "17-32_slots_seconds": 5.0, "33-64_slots_seconds": 5.0, "65-120_slots_seconds": 16.0, "max_slots": 120, "slots": 40, "published_budget_seconds": 5.0, "benchmark_provenance": {"source": "analysis/examples/r46-benchmark-echelle.md", "machine": "Linux-6.17.0-35-generic-x86_6
- OK `sonde_forme_rondo_ou_repli_nommes` {"form_tentative": "rondo", "statut": "proposed", "erreur": null, "wall_seconds": 5.84, "choix": "rondo", "motif_choix": "sonde rondo proposed (correctif faisceau sections reprises commité) : forme rondo retenue"}
- OK `piece_proposed_dans_budgets` status=proposed sym=ok budget={'budget_seconds': 5.0, 'budget_status': 'within_budget', 'slots': 40, 'step': 'symbolic', 'wall_seconds': 1.343, 'within_budget': True} critique=ok audio=ok err=None
- OK `vocabulaire_etendu_charge_par_defaut` status=loaded version=anamu.composition-vocabulary/2
- OK `corps_entier_r49_strict` errors=[]
- OK `programmes_gm_relus_midi` {'flute_1': (73, 0), 'guitar_1': (24, 1), 'piano_1': (0, 2)} vs {'flute_1': (73, 0), 'guitar_1': (24, 1), 'piano_1': (0, 2)}
- OK `programmes_gm_relus_rapport_rendu` {'flute_1': (73, 0), 'guitar_1': (24, 1), 'piano_1': (0, 2)} vs {'flute_1': (73, 0), 'guitar_1': (24, 1), 'piano_1': (0, 2)}
- OK `mix_sha_entree_identique` mix_entree=c8ffeeb631de9b01a0bb50870007cb587a6c25bc87598a6e34f6cd66a80ff827 midi=c8ffeeb631de9b01a0bb50870007cb587a6c25bc87598a6e34f6cd66a80ff827
- OK `conversions_dans_budget` [{"argv": ["/usr/bin/timidity", "-c", "/mnt/new-home/leon-linux/home/leon/projects/devagent/data/tmp/r49-campagne-piece-moderne/piece/stems/timidity-gm.cfg", "-Ow", "-o", "/mnt/new-home/leon-linux/home/leon/projects/devagent/data/tmp/r49-campagne-piece-moderne/piece/stems/.midi-montage/flute_1.wav",
- OK `stems_convertis` pistes=[('flute_1', 'converti'), ('guitar_1', 'converti'), ('piano_1', 'converti')]
- OK `relecture_sections_slots_concepts` match=[True, True, True, True, True] ecarts_nommes_cadence_sections_intermediaires=['S2', 'S4'] autres_ecarts=[] anomalies=[[], [], [], [], []]
- OK `densite_publiee` {"slots": 40, "total_events": 448, "events_by_part": {"flute_1": 112, "guitar_1": 256, "piano_1": 80}, "distinct_onsets": 168}
- OK `structure_equivalence_relue` [{"annonce_chanson": "refrain", "section_generee": "S1", "cle_moteur": "refrain", "role": "refrain", "equivalence": "identique (section nommée refrain du gabarit rondo)", "retrouve": true}, {"annonce_chanson": "couplet", "section_generee": "S2", "cle_moteur": "episode-1", "role": "episode", "equival
- OK `metriques_changeantes_relues_midi` attendu=[(0, 4, 4), (15360, 3, 4), (26880, 4, 4), (42240, 3, 4), (53760, 4, 4)] midi=[(0, 4, 4), (15360, 3, 4), (26880, 4, 4), (42240, 3, 4), (53760, 4, 4)] lignes=[{'section_id': 'S1', 'metrique_plan': [4, 4], 'numerators_slots': [4], 'tick_debut_section': 0}, {'section_id': 'S2', 'metrique_plan': 
- OK `silences_ecrits_et_solo_relus` solo_sections=[('S2', 'flute_1')] lignes=[{'section_id': 'S1', 'patterns_annonces': {'flute': 'arpege', 'guitar': 'pulsation', 'piano': 'plaque'}, 'events_by_part': {'flute_1': 32, 'guitar_1': 64, 'piano_1': 8}, 'repos': {'flute_1': {'slot_ids_en_repos': 0, 'evenements': 32}, 'guitar_1': {'slot_ids_
- OK `concepts_modernes_instancies_relus` 9 concepts publiés avec relecture (reste nommé par ligne)
- OK `contre_moteur_absent_refus_nomme` echec motif=moteur_midi_absent:timidity+fluidsynth aucun_wav=True

## Limites restantes nommées

- Pas de section intro dédiée : S1 (refrain) ouvre la pièce ; l'équivalence intro/couplet/refrain/bridge est publiée en table, jamais promue section de chanson détectée (`jazz.aaba_form_development` reste `d_detecteur_nouveau_requis_gel_r43` au registre r49).
- Métriques changeantes aux frontières de section seulement (aucun changement intra-section) ; silences écrits en blocs de section entière par partie (patron `silence`), pas de soupirs intra-créneau.
- Solo nommé instancié en S2 (flûte seule, autres parties tacet) ; le rôle soliste comme concept détecté reste hors registre (`hyp_roles_solo_nommes`), l'instanciation génératrice est relue.
- Idiomatisme guitare limité au patron arpège sur cycle inchangé ; doigté/résonance non encodés MIDI. Piano à deux mains non instancié (ligne de basse seule, `d_main_non_encodee_midi`). Aucune voix chantée ni texte (relais de figuration, pas promotion vocale).
- Réanalyse complète non relancée (étape séparée r43 ≤60 s) : relecture = critique de la réalisation + relecture indépendante du MIDI + contrôle strict du corps r49 sur le plan.
- Stems WAV vérifiés au run et hashés au JSON, non commités (liste de fichiers de la tâche : MIDI + mix seuls) ; ils sont régénérables par la commande unique.

Verdict campagne : OK

JSON machine joint : `campagne.json`. Artefacts : `piece-moderne.mid`, `piece-moderne-mix.wav` (copies uniques).
