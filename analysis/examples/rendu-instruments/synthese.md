# R32 — Rendu par instrument/piste : synthèse

- Moteur (3 parties déclarées, seed 7) : True, stems non silencieux : True, alignés : True.
- Reproductibilité : même seed ⇒ mêmes SHA : True ; seed différente ⇒ autres SHA : True.
- Pièce réelle libre.mid (32 notes) : 4 stems SATB = True.
- Échecs explicites nommés : partie vide, événement absent, durée inconnue, hors-plan listé, mix refusé sans piste.
- Contrôles : {'moteur_3_stems_rendus': True, 'moteur_profils_distincts': True, 'moteur_stems_non_silencieux': True, 'moteur_frames_alignes': True, 'moteur_meta_presentes': True, 'reproductible_meme_graine': True, 'graine_effective': True, 'graine_serialisee_par_piste': True, 'libre_mid_4_stems': True, 'libre_mid_sans_silence': True, 'echec_partie_vide_nommee': True, 'echec_evenement_absent_nomme': True, 'duree_inconnue_refusee_dans_stem': True, 'hors_plan_liste': True, 'partie_vocale_non_presentee_comme_voix': True, 'staccato_compte': True, 'mix_refuse_sans_piste': True, 'aucun_plan_sans_affectation': True}.

Limites : Mesures descriptives (pic, RMS fenêtre, en-têtes) : aucune écoute humaine dans cette validation (r32-revision-humaine-sons), aucune jouabilité ni interprétation vocale revendiquée. Pièce moteur : réalisation courte déjà validée (8 créneaux SATB) ; pièce réelle libre.mid : 32 notes, 1 piste source, aucun tempo écrit (120 BPM par défaut déclaré), réaffectation SATB de validation explicite. Profils de timbre = formes d'onde + ADSR par famille déclarée, pas des instruments réels (voir choix r32-choix-rendu-sonore).

Aucune écoute humaine, aucune jouabilité humaine et aucune interprétation vocale ne sont revendiquées par ce rendu (voir r32-revision-humaine-sons).