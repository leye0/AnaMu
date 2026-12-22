# R53 — Pièce contemporaine alternative complète (commande unique chronométrée)

Commande unique bornée `timeout 900 python3 analysis/validation/r53_campaign_piece_alternative.py --timing-only` (mode complet sans flag + audio Timidity) : `compose()` Intent structuré `no_llm=True` (aucun réseau ; Intent LLM séparé si présent, hors budget symbolique), seed 53, un run lourd séquentiel (worker sous-processus, threads à 1, timeout 600 s), sorties sous `$TMPDIR` puis copies uniques committées. Budgets publiés inchangés (`anamu.composition-time-budgets/2`, r43/r44/r46) : plan ≤10 s, symbolique par paliers, critique ≤30 s, façade ≤60 s, audio ≤20 s, conversions ≤20 s/conversion ; tout dépassement est un échec nommé, jamais une relance manuelle.

**Statut : `blocked`** (échecs nommés : `[]`). Enveloppe : un worker à la fois, threads bornés à 1 (≤50 % RAM/CPU chantier 42/43 par construction séquentielle).

## Structure alternative publiée au plan

- Sections nommées : `['intro', 'couplet', 'refrain', 'bridge', 'solo', 'outro']` ; métriques plan `{'S1': [4, 4], 'S2': [4, 4], 'S3': [4, 4], 'S4': [3, 4], 'S5': [6, 8], 'S6': [4, 4]}`.
- Signatures MIDI par section (relues aux octets) : `{'S1': [4, 4], 'S2': [4, 4], 'S3': [4, 4], 'S4': [3, 4], 'S5': [6, 8], 'S6': [4, 4]}` ; changements : `[{'tick': 23040, 'meter': [3, 4]}, {'tick': 28800, 'meter': [6, 8]}, {'tick': 34560, 'meter': [4, 4]}]`.
- Ruptures publiées : `[{'from_section_id': 'S1', 'meter_changed': False, 'meter_from': {'denominator': 4, 'numerator': 4}, 'meter_to': {'denominator': 4, 'numerator': 4}, 'nom_from': 'intro', 'nom_to': 'couplet', 'position_in_section': 0, 'rupture_declaree': None, 'rupture_metrique': None, 'section_id': 'S2'}, {'from_section_id': 'S2', 'meter_changed': False, 'meter_from': {'denominator': 4, 'numerator': 4}, 'meter_to': {'denominator': 4, 'numerator': 4}, 'nom_from': 'couplet', 'nom_to': 'refrain', 'position_in_section': 0, 'rupture_declaree': 'fill', 'rupture_metrique': None, 'section_id': 'S3'}, {'from_section_id': 'S3', 'meter_changed': True, 'meter_from': {'denominator': 4, 'numerator': 4}, 'meter_to': {'deno` ; relues au MIDI : `[{'section_id': 'S2', 'from_section_id': 'S1', 'nom_from': 'intro', 'nom_to': 'couplet', 'rupture_declaree': None}, {'section_id': 'S3', 'from_section_id': 'S2', 'nom_from': 'couplet', 'nom_to': 'refrain', 'rupture_declaree': 'fill', 'fill_toms_derniere_mesure_precedente': [41, 42, 46, 47, 48, 50], 'rupture_fill_relu_midi': True}, {'section_id': 'S4', 'from_section_id': 'S3', 'nom_from': 'refrain', 'nom_to': 'bridge', 'rupture_declaree': 'metrique', 'rupture_metrique_relu_midi': True, 'signature_midi_tick': 23040, 'signature_midi': [3, 4]}, {'section_id': 'S5', 'from_section_id': 'S4', 'nom_from': 'bridge', 'nom_to': 'solo', 'rupture_declaree': 'metrique', 'rupture_metrique_relu_midi': True,`.
- Densités déclarées : `{'S1': 'sparse', 'S2': 'moderate', 'S3': 'dense', 'S4': 'sparse', 'S5': 'dense', 'S6': 'moderate'}` ; par section (recalculées depuis les octets) : `{'S1': {'bornes_ticks': [0, 7680], 'mesures': 4, 'note_on_total': 141, 'note_on_par_partie': {'double_bass_1': 16, 'drums_1': 49, 'guitar_1': 52, 'voice_soprano_1': 24}, 'densite_par_mesure': 35.25}, 'S2': {'bornes_ticks': [7680, 15360], 'mesures': 4, 'note_on_total': 157, 'note_on_par_partie': {'double_bass_1': 16, 'drums_1': 65, 'guitar_1': 52, 'voice_soprano_1': 24}, 'densite_par_mesure': 39.25}, 'S3': {'bornes_ticks': [15360, 23040], 'mesures': 4, 'note_on_total': 145, 'note_on_par_partie': {'double_bass_1': 32, 'drums_1': 65, 'guitar_1': 32, 'voice_soprano_1': 16}, 'densite_par_mesure': 36.25}, 'S4': {'bornes_ticks': [23040, 28800], 'mesures': 4, 'note_on_total': 149, 'note_on_par_partie': {'double_bass_1': 12, 'drums_1': 69, 'guitar_1': 52, 'voice_soprano_1': 16}, 'densite_par_mesure': 37.25}, 'S5': {'bornes_ticks': [28800, 34560], 'mesures': 4, 'note_on_total': 77, 'note_on_par_pa`.
- Vélocités par partie (min/médiane/max/écart-type relus) : `{'double_bass_1': {'min': 84, 'mediane': 93.0, 'max': 106, 'ecart_type': 6.8457, 'n': 104}, 'drums_1': {'min': 30, 'mediane': 70.0, 'max': 110, 'ecart_type': 20.2064, 'n': 358}, 'guitar_1': {'min': 70, 'mediane': 81.0, 'max': 88, 'ecart_type': 5.0331, 'n': 240}, 'voice_soprano_1': {'min': 83, 'mediane': 91.0, 'max': 95, 'ecart_type': 3.6293, 'n': 104}}`.

## Temps par étape vs budgets publiés (r43/r44/r46)

- Total bout-en-bout publié : `5.477 s` ; worker : `5.362 s`.
- Étapes : `{'intent': {'status': 'ok', 'wall_seconds': 0.001, 'budget_seconds': None, 'within_budget': None}, 'traits': {'status': 'skipped', 'wall_seconds': 0.008, 'budget_seconds': None, 'within_budget': None}, 'plan': {'status': 'ok', 'wall_seconds': 0.123, 'budget_seconds': 10.0, 'within_budget': True}, 'symbolic': {'status': 'ok', 'wall_seconds': 1.275, 'budget_seconds': 5.0, 'within_budget': True}, 'reanalyse': {'status': 'skipped', 'wall_seconds': 0.0, 'budget_seconds': None, 'within_budget': None}, 'facade': {'status': 'skipped', 'wall_seconds': 0.011, 'budget_seconds': 60.0, 'within_budget': True}, 'critique': {'status': 'blocked', 'wall_seconds': 0.168, 'budget_seconds': 30.0, 'within_budget': True}, 'audio': {'status': 'ok', 'wall_seconds': 3.294, 'budget_seconds': 20.0, 'within_budget': True}, 'review': {'status': 'skipped', 'wall_seconds': 0.0, 'budget_seconds': None, 'within_budget': None}}` ; dépasseurs nommés : `[]`.
- Conversions Timidity (≤20 s/conversion) : `[{'label': 'stem:double_bass_1', 'statut': 'converti', 'temps_mural_secondes': 0.464, 'budget_secondes': 20.0}, {'label': 'stem:drums_1', 'statut': 'converti', 'temps_mural_secondes': 0.48, 'budget_secondes': 20.0}, {'label': 'stem:guitar_1', 'statut': 'converti', 'temps_mural_secondes': 0.496, 'budget_secondes': 20.0}, {'label': 'stem:voice_soprano_1', 'statut': 'converti', 'temps_mural_secondes': 0.537, 'budget_secondes': 20.0}, {'label': 'mix', 'statut': 'converti', 'temps_mural_secondes': 0.`.

## Gates relues

- `{'sections_nommees_completes': True, 'metriques_plan_conformes': True, 'signatures_midi_par_section': True, 'changements_metrique_midi': True, 'ruptures_metrique_relu_midi': True, 'rupture_fill_relu_midi': True, 'densites_publiees_par_section': True, 'midi_type1': True, 'batterie_canal9_touches': True, 'velocites_non_uniformes': True}`.

## Contre-cas

- `{'detecte': True, 'erreurs_nommees': {'section_sans_nom': ["STRUCTURE_SECTION_MANQUANTE: 'solo' absente de ['intro', 'couplet', 'refrain', 'bridge', '', 'outro'] (intro/couplet/refrain/bridge/solo/outro exigés)", 'STRUCTURE_SECTION_SANS_NOM: S5'], 'section_exigee_absente': ["STRUCTURE_SECTION_MANQUANTE: 'solo' absente de ['intro', 'couplet', 'refrain', 'bridge', 'couplet', 'outro'] (intro/couplet/refrain/bridge/solo/outro exigés)"], 'rupture_metrique_fantome': ["STRUCTURE_RUPTURE_METRIQUE_FANTOME: S2 rupture 'metrique' annoncée sans changement de métrique"], 'structure_absente': ['STRUCTURE_ALTERNATIVE_ABSENTE: bloc structure_alternative_r53 inactif/absent (forme alternative jamais nommée au`.

## Contrôles

- OK `worker_ok` exit=0 wall=5.362 stderr= payload={'status': 'blocked', 'error': None, 'out_dir': '/mnt/new-home/leon-linux/home/leon/projects/devagent/data/tmp/r53-campagne-piece-alternative/piece', 'timing_only': False}
- OK `etapes_ok_dans_budgets` sym=ok/True crit=blocked depasseurs=[] err=None
- OK `critique_statut_publie_sans_promotion` critique=blocked (blocked = ecarts nommes au run-report, jamais promu proposed par cette campagne)
- OK `conversions_dans_budget_20s` depassees=[] n=5
- OK `gate_sections_nommees_completes` sections_nommees_completes=True
- OK `gate_metriques_plan_conformes` metriques_plan_conformes=True
- OK `gate_signatures_midi_par_section` signatures_midi_par_section=True
- OK `gate_changements_metrique_midi` changements_metrique_midi=True
- OK `gate_ruptures_metrique_relu_midi` ruptures_metrique_relu_midi=True
- OK `gate_rupture_fill_relu_midi` rupture_fill_relu_midi=True
- OK `gate_densites_publiees_par_section` densites_publiees_par_section=True
- OK `gate_midi_type1` midi_type1=True
- OK `gate_batterie_canal9_touches` batterie_canal9_touches=True
- OK `gate_velocites_non_uniformes` velocites_non_uniformes=True
- OK `contre_cas_rouges_nommes` {'detecte': True, 'erreurs_nommees': {'section_sans_nom': ["STRUCTURE_SECTION_MANQUANTE: 'solo' absente de ['intro', 'couplet', 'refrain', 'bridge', '', 'outro'] (intro/couplet/refrain/bridge/solo/outro exigés)", 'STRUCTURE_SECTION_SANS_NOM: S5'], 'section_exigee_absente': ["STRUCTURE_SECTION_MANQUANTE: 'solo' absente de ['intro', 'couplet', 'refrain', 'bridge', 'couplet', 'outro'] (intro/couplet/
- OK `midi_commite_sha_egale_generation` commite=sha256:cffc7c1341ef9509b4bc5a49b84b80b0afd70100d9eed9bb0af190d6ca565ed7 genere=sha256:cffc7c1341ef9509b4bc5a49b84b80b0afd70100d9eed9bb0af190d6ca565ed7
- OK `mix_sha_entree_egale_midi` mix_entree=cffc7c1341ef9509b4bc5a49b84b80b0afd70100d9eed9bb0af190d6ca565ed7 midi=cffc7c1341ef9509b4bc5a49b84b80b0afd70100d9eed9bb0af190d6ca565ed7

## Limites

- La forme alternative est un gabarit déclaré au plan (paramètre additif `structure_alternative`), jamais une forme détectée promue ; le gabarit classique (`song`) reste disponible hors de cette pièce.
- L'enveloppe ≤50 % RAM/CPU est garantie par construction (un worker séquentiel, threads à 1, plafonds publiés r42/r43) ; aucune mesure d'occupation instantanée n'est publiée au-delà des budgets temps.
- Écoute humaine : non consignée ici (panneau devagent, tâche distincte).

JSON machine joint : `run-report.json`.
