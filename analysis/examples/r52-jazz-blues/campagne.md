# R52 — Piece jazz/blues reconnue (AABA, grille 12, walking, comping, swing)

- Verdict : promue aux seuils du profil (grille, walking+approches, comping, swing ecrit, AABA/improvisation/retour, densites relus dans le MIDI committé).
- Commande : `timeout 600 python3 analysis/validation/r52_campaign_jazz_blues.py` (worker sequentiel, seed 52, `no_llm=True`, timeout 300 s, sorties $TMPDIR puis copies uniques).
- Statut compose() : `proposed` ; critique : `ok`.
- Routage reconnaissance : genre `jazz_blues` (profil_reconnu=True, concept `style.profil_jazz_blues`, unite `r52_swing_nominal_mesure`) ; grille blues12 declaree apres reconnaissance, jamais par defaut.
- Sources citées : docs/courses/berklee/CM-371.md, docs/courses/berklee/CM-373.md, docs/courses/berklee/CM-375.md, docs/courses/berklee/CM-320.md, docs/courses/berklee/AR-340.md, docs/courses/berklee/AR-228.md (+ OPERC-160 temoin swing).

## Grille et contenu relu dans le MIDI committé

- Suite de degres : I I I I IV IV I I V V I V I I I I IV IV I I V V I V I I I I IV IV I I V V I V I I I I IV IV I I V V I V.
- Accords distincts (3) : I7, IV7, V7.
- Erreurs grille plan/MIDI par mesure : [].
- generic_unproven par section : {'S1': [], 'S2': [], 'S3': [], 'S4': []} (total 0/48 = 0.00 du corps).
- Walking bass : 192 notes, couverture 1.00 des temps, erreurs [] ; approches publiees : 48 mesures (kind, pitch, ecart vers racine suivante relus contre le MIDI).
- Comping : 96 onsets distincts, 100 % hors temps, offsets [320] ticks, par section {'S1': 24, 'S2': 24, 'S3': 24, 'S4': 24}, erreurs [].
- Swing ecrit two_to_one : paires {'S1': 24, 'S2': 24, 'S3': 24, 'S4': 23}, medianes {'S1': '2/1', 'S2': '2/1', 'S3': '2/1', 'S4': '2/1'}, publie_coherent=True, erreurs [].
- Forme AABA : cles {'S1': 'A', 'S2': 'A2', 'S3': 'B', 'S4': 'A'}, roles jazz {'S1': 'theme', 'S2': 'improvisation_ecrite', 'S3': 'pont', 'S4': 'retour_theme'}, ok=True ; theme 8 mesures [70, 70, 70, 70, 69, 69, 67, 67] = retour 8 mesures [70, 70, 70, 70, 69, 69, 67, 67].
- Transformation improvisation (citee) : {'nom_transformation': ['evitement_hauteur_theme_par_position', 'variation_motivique_s2_objectif_conjoint_arc', 'geste_attaque_contretemps_objectif_s2', 'contour_global_conserve_tete_de_phrase'], 'octave_transpose': False, 'contour_conserve': False, 'hauteurs_theme_evites': True, 'distincte': True, 'theme': [70, 70, 70, 70, 69, 69, 67, 67], 'improvisation': [76, 76, 76, 76, 75, 75, 76, 76], 'deltas': [6, 6, 6, 6, 6, 6, 9, 9]}.
- Motif `motif.exact_recurrence` : theme [70, 70, 70, 70, 69, 69, 67, 67, 65, 65, 64, 62], improvisation [76, 76, 76, 76, 75, 75, 76, 76, 74, 74, 70, 65], pont [64, 64, 64, 64, 63, 63, 64, 64, 65, 65, 64, 65], retour [70, 70, 70, 70, 69, 69, 67, 67, 65, 65, 64, 62].
- Section rythmique (entrees/sorties nommees, densites relues) : {"S1": {"pattern_percussion_profil": "charleston", "pattern_attendu": "charleston", "roles_ecrits": {"double_bass": {"entree_position": 0, "partie": "double_bass", "role_ecrit": "entree", "sortie_position": 11, "tacet_positions": []}, "drums": {"entree_position": null, "partie": "drums", "role_ecrit": "accompagnement", "sortie_position": null, "tacet_positions": []}, "piano": {"entree_position": null, "partie": "piano", "role_ecrit": "accompagnement", "sortie_position": null, "tacet_positions": []}, "violin": {"entree_position": null, "partie": "violin", "role_ecrit": "accompagnement", "sortie_position": null, "tacet_positions": []}}, "notes_basse": 48, "onsets_comping": 24, "notes_batterie_canal9": 108, "touches_batterie": [42, 44], "densite_totale_notes_par_mesure": 18.0, "objectif_melodique_statut": "gouverne"}, "S2": {"pattern_percussion_profil": "backbeat_charleston", "pattern_attendu": "backbeat_charleston", "roles_ecrits": {"double_bass": {"entree_position": 0, "partie": "double_bass", "role_ecrit": "entree", "sortie_position": 11, "tacet_positions": []}, "drums": {"entree_position": null, "partie": "drums", "role_ecrit": "accompagnement", "sortie_position": null, "tacet_positions": []}, "piano": {"entree_position": null, "partie": "piano", "role_ecrit": "accompagnement", "sortie_position": null, "tacet_positions": []}, "violin": {"entree_position": null, "partie": "violin", "role_ecrit": "solo", "sortie_position": 11, "tacet_positions": []}}, "notes_basse": 48, "onsets_comping": 24, "notes_batterie_canal9": 108, "touches_batterie": [42, 44], "densite_totale_notes_par_mesure": 18.0, "objectif_melodique_statut": "gouverne"}, "S3": {"pattern_percussion_profil": "backbeat_charleston", "pattern_attendu": "backbeat_charleston", "roles_ecrits": {"double_bass": {"entree_position": 0, "partie": "double_bass", "role_ecrit": "entree", "sortie_position": 11, "tacet_positions": []}, "drums": {"entree_position": null, "partie": "drums", "role_ecrit": "accompagnement", "sortie_position": null, "tacet_positions": []}, "piano": {"entree_position": null, "partie": "piano", "role_ecrit": "accompagnement", "sortie_position": null, "tacet_positions": []}, "violin": {"entree_position": null, "partie": "violin", "role_ecrit": "accompagnement", "sortie_position": null, "tacet_positions": []}}, "notes_basse": 48, "onsets_comping": 24, "notes_batterie_canal9": 108, "touches_batterie": [42, 44], "densite_totale_notes_par_mesure": 18.0, "objectif_melodique_statut": "gouverne"}, "S4": {"pattern_percussion_profil": "charleston", "pattern_attendu": "charleston", "roles_ecrits": {"double_bass": {"entree_position": 0, "partie": "double_bass", "role_ecrit": "entree", "sortie_position": 11, "tacet_positions": []}, "drums": {"entree_position": null, "partie": "drums", "role_ecrit": "accompagnement", "sortie_position": null, "tacet_positions": []}, "piano": {"entree_position": null, "partie": "piano", "role_ecrit": "accompagnement", "sortie_position": null, "tacet_positions": []}, "violin": {"entree_position": null, "partie": "violin", "role_ecrit": "accompagnement", "sortie_position": null, "tacet_positions": []}}, "notes_basse": 48, "onsets_comping": 24, "notes_batterie_canal9": 108, "touches_batterie": [42, 44], "densite_totale_notes_par_mesure": 18.0, "objectif_melodique_statut": "gouverne"}}.
- Diversite : {'hauteurs_distinctes_par_piste': {'double_bass_1': 18, 'drums_1': 2, 'piano_1': 14, 'violin_1': 10}, 'notes_par_piste': {'double_bass_1': 192, 'drums_1': 432, 'piano_1': 192, 'violin_1': 48}, 'onsets_distincts_total': 288}.

## Rendu Timidity (sha-verifié)

- SHA-256 entree du mix = MIDI committé : `708cd71a36b62591ed2416ee9a48d5863b1e57734bf9a7e1af6ea83bcb6705e4` == `708cd71a36b62591ed2416ee9a48d5863b1e57734bf9a7e1af6ea83bcb6705e4`.
- SHA-256 sortie du mix = WAV committé : `8bd8e531a974ad686ee51837722aadd3171f2b63a01d66f633998845014c3524`.
- Stems hashes : {'double_bass_1': '9207b768d593704bcd373a2c61fc41ec03eea1e44bb00fb8c6134b5ba6052cc1', 'drums_1': '4f172307b7308949845fc367c363f10e3e2a74dd9378e89fe319ee375800bdae', 'piano_1': '0dabbfcfddbfd3087c38e785f4fa2d0121d733b1b944703a7682354ee7a4c6c3', 'violin_1': 'c683f7b53464266b33ee47a84f35329d1dbc03c47c736850c916611bd7fc4b1a'}.

## Temps par etape vs budgets publies

- `audio` : ok, 5.337 s (budget 20.0 s, within_budget=True).
- `critique` : ok, 0.193 s (budget 30.0 s, within_budget=True).
- `facade` : skipped, 0.01 s (budget 60.0 s, within_budget=True).
- `intent` : ok, 0.0 s (budget None s, within_budget=None).
- `plan` : ok, 0.113 s (budget 10.0 s, within_budget=True).
- `reanalyse` : skipped, 0.0 s (budget None s, within_budget=None).
- `review` : ok, 0.159 s (budget None s, within_budget=None).
- `symbolic` : ok, 0.618 s (budget 5.0 s, within_budget=True).
- `traits` : skipped, 0.007 s (budget None s, within_budget=None).

## Limites

- Swing percu jamais infere : seuls les rapports de ticks (320/160 a PPQ 480) relus dans le MIDI sont publies (CM-320).
- Aucune ecoute humaine revendiquee par cette commande ; le WAV est la conversion Timidity/SoundFont du MIDI committé (backend midi-reel).
- Le theme AABA de huit mesures est la tete du chorus blues12 (CM-371 : phrase standard de huit mesures) ; les mesures 9-12 achevent la grille.
- Entrees/sorties de section rythmique : roles_ecrits du plan (entree/sortie/tacet/solo par partie nommee) relus contre le MIDI produit ; aucune ligne d'approche AR-340/AR-228 inventee au-dela des approches walking publiees par le generateur.
- Correctif r52 de la critique (composition_generation.py) : les coups de batterie (voix drums, canal 9) du meme creneau sont exclus de l'union exacte de classes comping (leurs touches GM 38/42/44 ne portent aucune classe harmonique et polluaient la relecture des creneaux comping quand drums est present ; sans drums, le controle r51 reste identique et vert).
