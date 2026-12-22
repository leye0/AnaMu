# R51 — Pièce rock bout en bout (riff varié, batterie complète, basse pontée, chanson)

Commande unique bornée `timeout 600 python3 analysis/validation/r51_campaign_rock.py` : `compose()` **sans vocabulary explicite** (défaut étendu), Intent structuré `no_llm=True` (aucun réseau), seed 51, un run lourd séquentiel, timeouts explicites (300 s génération), sorties sous `$TMPDIR` purgées après copies uniques commitées. Patterns r51 publiés (`r51-patterns-rock.md`, garde-fou `r51_rock_patterns_guard.py`).

**Promotion : PROMUE aux seuils relus** (motifs nommés : `[]`). En dessous des seuils, la pièce est publiée en tentative non promue avec écart nommé — jamais un backbeat renommé promu rock.

## Pièce

- Statut run `proposed`, wall worker `3.355 s`, commande `timeout 600 python3 analysis/validation/r51_campaign_rock.py`.
- Structure chanson (gabarit `song` déclaré, jamais détecté) : clés `['intro', 'couplet', 'refrain', 'bridge', 'refrain']`, gabarit `{'gabarit': 'song', 'forme_chanson_prouvee_r51': True, 'jamais_promu_section_detectee': True, 'unite_r51': 'r51_structure_chanson', 'positions_sections': ['intro', 'couplet', 'refrain', 'bridge', 'refrain']}`.
- Suite complète des degrés : `['I', 'IV', 'v', 'v', 'I', 'IV', 'v', 'IV', 'I', 'IV', 'v', 'IV', 'I', 'IV', 'v', 'IV', 'I', 'IV', 'v', 'I']` ; accords distincts **3** `['I', 'IV', 'v']`.
- Generic_unproven : **5/20** (0.25) ; par section `{'S1': [0], 'S2': [0], 'S3': [0], 'S4': [0], 'S5': [0]}`.
- Diversité figuration par instrument : `{'double_bass': ['basse_pontee'], 'drums': ['rock_bridge', 'rock_couplet', 'rock_intro', 'rock_refrain'], 'guitar': ['riff', 'riff_augmentation', 'riff_fragmentation', 'riff_transposition']}`.
- Silences datés par section : `{'S1': [{'bar_in_section': 0, 'part': 'double_bass', 'position': 0, 'section_id': 'S1', 'section_key': 'intro', 'source': 'llm_parameter'}], 'S2': [], 'S3': [], 'S4': [], 'S5': []}` ; rests relus : `1`.
- Densités par section (note_on MIDI relu / mesure) : `{'S1': {'bornes_ticks': [0, 7680], 'duree_quartes': [16, 1], 'note_on_total': 164, 'note_on_par_partie': {'double_bass_1': 24, 'drums_1': 44, 'guitar_1': 96}, 'densite_note_on_par_mesure': 41.0}, 'S2': {'bornes_ticks': [7680, 15360], 'duree_quartes': [16, 1], 'note_on_total': 180, 'note_on_par_partie': {'double_bass_1': 32, 'drums_1': 52, 'guitar_1': 96}, 'densite_note_on_par_mesure': 45.0}, 'S3': {'bornes_ticks': [15360, 23040], 'duree_quartes': [16, 1], 'note_on_total': 180, 'note_on_par_partie': {'double_bass_1': 32, 'drums_1': 52, 'guitar_1': 96}, 'densite_note_on_par_mesure': 45.0}, 'S4': {'bornes_ticks': [23040, 30720], 'duree_quartes': [16, 1], 'note_on_total': 160, 'note_on_par_partie': {'double_bass_1': 32, 'drums_1': 56, 'guitar_1': 72}, 'densite_note_on_par_mesure': 40.0}, 'S5': {'bornes_ticks': [30720, 38400], 'duree_quartes': [16, 1], 'note_on_total': 132, 'note_on_par_parti`.
- Temps par étape vs budgets publiés : `{'intent': {'status': 'ok', 'wall_seconds': 0.0, 'budget_seconds': None, 'within_budget': None}, 'traits': {'status': 'skipped', 'wall_seconds': 0.005, 'budget_seconds': None, 'within_budget': None}, 'plan': {'status': 'ok', 'wall_seconds': 0.172, 'budget_seconds': 10.0, 'within_budget': True}, 'symbolic': {'status': 'ok', 'wall_seconds': 0.284, 'budget_seconds': 5.0, 'within_budget': True}, 'reanalyse': {'status': 'skipped', 'wall_seconds': 0.0, 'budget_seconds': None, 'within_budget': None}, 'facade': {'status': 'skipped', 'wall_seconds': 0.012, 'budget_seconds': 60.0, 'within_budget': True}, 'critique': {'status': 'ok', 'wall_seconds': 0.1, 'budget_seconds': 30.0, 'within_budget': True}, 'audio': {'status': 'ok', 'wall_seconds': 2.269, 'budget_seconds': 20.0, 'within_budget': True}, 'review': {'status': 'ok', 'wall_seconds': 0.108, 'budget_seconds': None, 'within_budget': None}}` ; dépasseurs nommés : `[]`.

## Seuils relus dans le MIDI committé (type 1)

- Riff : `{'occurrences_guitare': 60, 'patrons': ['riff', 'riff_augmentation', 'riff_fragmentation', 'riff_transposition'], 'cellule_base': [[0, 0, 2, 0, 0, 2, 3, 0]], 'positions_exactes': True, 'ratio_mesures_couvertes': 1.0}` ; ratio mesures couvertes vs seuil 0.80 : `{'valeur': 1.0, 'seuil': 0.8, 'atteint': True, 'mesures_concernees': 20, 'mesures_couvertes': 20}`.
- Batterie (canal 9) : `{'patrons_publies': ['rock_bridge', 'rock_couplet', 'rock_intro', 'rock_refrain'], 'signatures_hits_distinctes': 5, 'erreurs_publiees': [], 'touches_publiees': [36, 38, 42, 46], 'canal_publie': 9, 'touches_relues_midi': [36, 38, 42, 46], 'canaux_relus_midi': [9], 'programmes_melodiques_midi': []}`.
- Basse pontée : `{'occurrences': 19, 'liee_au_riff': True, 'detail_ecarts': '', 'present_publie': True}`.
- MIDI relu : `{'type': 1, 'nb_pistes': 3, 'ticks_per_beat': 480, 'sha256': '598fe5204ca5325c729dae9aaf7e995fca04201ad0b2b597ed5e8afdf5fb8595', 'octets': 6382}` ; pistes `[{'nom': 'double_bass_1', 'programmes': [{'canal': 0, 'programme': 43}], 'note_on': 152, 'touches': [40, 45, 47, 52, 57, 59], 'canaux': [0]}, {'nom': 'drums_1', 'programmes': [], 'note_on': 256, 'touches': [36, 38, 42, 46], 'canaux': [9]}, {'nom': 'guitar_1', 'programmes': [{'canal': 1, 'programme': 24}], 'note_on': 408, 'touches': [40, 45, 47, 52, 54, 56, 57, 59, 61, 62, 64, 66, 68, 69, 71, 73, 74, 76, 78, 80, 83], 'canaux': [1]}]`.
- Gates : `{'structure_chanson_song': True, 'riff_positions_exactes': True, 'riff_cellule_base': True, 'riff_variations_nommes': True, 'batterie_publiee_complete': True, 'batterie_midi_canal9': True, 'basse_pontee_liee': True, 'programmes_gm': True, 'silence_intro_date': True, 'midi_type1': True, 'mix_sha_entree_egale_midi': True, 'backend_midi_reel': True}`.

## Rendu Timidity (sha-vérifié)

- Backend `midi-reel`, moteur `midi-reel-timidity` ; mix sha256 d'entrée `598fe5204ca5325c729dae9aaf7e995fca04201ad0b2b597ed5e8afdf5fb8595` == MIDI committé `598fe5204ca5325c729dae9aaf7e995fca04201ad0b2b597ed5e8afdf5fb8595` (gate `mix_sha_entree_egale_midi` = True).
- Conversions : `[{'label': 'stem:double_bass_1', 'statut': 'converti', 'temps_mural_secondes': 0.409, 'budget_secondes': 20.0, 'duree_wav_secondes': 40.000454, 'ecart_duree_secondes': 0.000454}, {'label': 'stem:drums_1', 'statut': 'converti', 'temps_mural_secondes': 0.408, 'budget_secondes': 20.0, 'duree_wav_secondes': 43.500454, 'ecart_duree_secondes': 3.500454}, {'label': 'stem:guitar_1', 'statut': 'converti', 'temps_mural_secondes': 0.477, 'budget_secondes': 20.0, 'duree_wav_secondes': 42.000454, 'ecart_dure`.
- Stems hashés au run-report (régénérables, non committés) : `[('double_bass_1', '7f245fc2697e1c44123b6bf86d2234fd8494632a25ef648a3eb67f6699aef27f', 'converti'), ('drums_1', '6aad6f581bf86d3e6915568fa328310538a41610ef9ff749ae8403f8ae0e48c3', 'converti'), ('guitar_1', '9268271b85446d46c92788c3e3a346b083a54af911bb867d25fc2f71661d95b6', 'converti')]`.

## Contre-cas

- `{'patron_injecte_touches': [38], 'erreurs_nommees': ['r51_batterie_une_seule_touche:SX:touches=[38]'], 'detecte': True}` — un patron à une seule touche produit le rouge nommé, jamais un groove promu.

## Contrôles

- OK `worker_ok` exit=0 wall=3.355 stderr=
- OK `sym_crit_audio_ok_dans_budgets` sym=ok/{'budget_seconds': 5.0, 'budget_status': 'within_budget', 'slots': 20, 'step': 'symbolic', 'wall_seconds': 0.185, 'within_budget': True} crit=ok audio=ok/midi-reel err=None
- OK `contre_cas_une_seule_touche` {'patron_injecte_touches': [38], 'erreurs_nommees': ['r51_batterie_une_seule_touche:SX:touches=[38]'], 'detecte': True}
- OK `midi_commite_sha_egale_generation` commite=598fe5204ca5325c729dae9aaf7e995fca04201ad0b2b597ed5e8afdf5fb8595 genere=598fe5204ca5325c729dae9aaf7e995fca04201ad0b2b597ed5e8afdf5fb8595
- OK `wav_mix_sha_egale_rendu` publie={'sha256': '045d81b4ef2d53d4edbfa31b6ef21a9f4da1631f47f55f57e9e764388ea8c0b1', 'octets': 7673524} rendu=045d81b4ef2d53d4edbfa31b6ef21a9f4da1631f47f55f57e9e764388ea8c0b1
- OK `gate_structure_chanson_song` promu=True motifs=[]
- OK `gate_riff_positions_exactes` promu=True motifs=[]
- OK `gate_riff_cellule_base` promu=True motifs=[]
- OK `gate_riff_variations_nommes` promu=True motifs=[]
- OK `gate_batterie_publiee_complete` promu=True motifs=[]
- OK `gate_batterie_midi_canal9` promu=True motifs=[]
- OK `gate_basse_pontee_liee` promu=True motifs=[]
- OK `gate_programmes_gm` promu=True motifs=[]
- OK `gate_silence_intro_date` promu=True motifs=[]
- OK `gate_midi_type1` promu=True motifs=[]
- OK `gate_mix_sha_entree_egale_midi` promu=True motifs=[]
- OK `gate_backend_midi_reel` promu=True motifs=[]
- OK `riff_seuil_80` {'valeur': 1.0, 'seuil': 0.8, 'atteint': True, 'mesures_concernees': 20, 'mesures_couvertes': 20} promu=True
- OK `conversions_dans_budget` [{'label': 'stem:double_bass_1', 'statut': 'converti', 'temps_mural_secondes': 0.409, 'budget_secondes': 20.0, 'duree_wav_secondes': 40.000454, 'ecart_duree_secondes': 0.000454}, {'label': 'stem:drums_1', 'statut': 'converti', 'temps_mural_secondes': 0.408, 'budget_secondes': 20.0, 'duree_wav_secondes': 43.500454, 'ecart_duree_secondes': 3.500454}, {'label': 'stem:guitar_1', 'statut': 'converti', 
- OK `stems_convertis_hashes` [('double_bass_1', 'converti'), ('drums_1', 'converti'), ('guitar_1', 'converti')]

## Limites

- Le riff, la batterie et la basse sont des patrons composés nommés r51, pas une transcription d'œuvre rock ; bends/pauses/accentuation perçue (MLAN-233 l.15) ne sont pas encodés par ces patrons et ne sont jamais promus.
- Mode mixolydien (E) : évaluation modale `tonal.modal` (pas de relecture SATB harmony.major_minor) — chemin produit réel pour un riff+basse en octaves ; en majeur/mineur la même demande est bloquée par la critique `skeleton_voice_leading_mismatch` (parallèles d'octaves riff/basse), sondes bornées avant cette campagne.
- Le numéro GM nomme la touche batterie, jamais un geste de pied ou de main.
- Aucun WAV de synthèse numpy présenté comme conversion MIDI : backend imposé `midi` (Timidity réel), sha256 d'entrée du mix publié.

Conclusion : promotion=`True`, échecs nommés `[]`. JSON machine joint : `run-report.json`.
