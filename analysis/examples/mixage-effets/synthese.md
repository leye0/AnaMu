# R32 — Mixage et effets simples : synthèse

- Mix neutre (3 stems moteur) : pic final 0.446838, RMS 0.111029, clipping False.
- Mix ajusté (gain −3 dB/pan −0,4/fondu flûte ; réverb alto ; +2 dB/pan +0,5 violoncelle) : pic 0.498333, RMS 0.108262 — avant/après mesurés : True.
- Clipping master +18 dB : détecté=True, échantillons > ±1 : 192748, pic rapporté 3.549363 (jamais masqué).
- Secours déclaré (headroom 1 dB) : pic 0.891251, réduction tracée : {'facteur': 0.251102, 'reduction_db': -12.003, 'plafond_pic': 0.891251, 'headroom_db_demande': 1.0, 'pic_avant_reduction': 3.549363}.
- Déterminisme (même graphe, relecture JSON) : True ; réglage modifié sans re-rendu : True.
- Pièce réelle libre.mid : 4 stems SATB mixés, pic 0.408592.
- Contrôles : {'stems_rendus': True, 'rendering_cretes_avant_ecretement_tracees': True, 'mix_neutre_mesure': True, 'avant_apres_mesures_differentes': True, 'gain_applique_mesure': True, 'effet_mesure_stade_present': True, 'graphe_serialise_relu': True, 'deterministe_meme_graphe': True, 'stems_inchanges_par_mixage': True, 'reglage_modifie_sans_rerendu': True, 'clipping_signale_non_masque': True, 'secours_pic_declare': True, 'libre_mid_mix_4_pistes': True, 'gain_hors_bornes_refuse': True, 'pan_hors_bornes_refuse': True, 'graphe_vide_refuse': True, 'fondu_trop_long_refuse': True, 'frequences_incoherentes_refusees': True}.

Limites : Comparaison avant/après par mesures (pic/RMS par étage) : aucune écoute humaine (r32-revision-humaine-sons distincte), aucun loudness (ni LUFS), aucun effet qualifié de réaliste : réverbération algorithmique bornée à délais fixes. Pièce moteur : 3 stems déclarés sr 22050 (bornes de validation) ; pièce réelle libre.mid : 32 notes, SATB déclaré, tempo absent (défaut 120 BPM du rendu amont). Le mix historique de render_document_stems (tanh + normalisation pic 0.9 déclarée) reste inchangé ; le mixage ajusté passe par anamu.mixdown sans régénérer les stems.

Aucune écoute humaine, aucun objectif de loudness ; le dépassement éventuel est mesuré et rapporté, jamais écrêté en cachette.