# R32 — Révision humaine des sons produits : synthèse

- Paquet moteur : 3 stems + mix (pic 0.442759, RMS 0.100905, clipping False), plan/Intent, écarts et mesures joints ; fiche `en_attente`, verdicts vides.
- Sans verdict humain (et avec `ecoute` seule) : adoption refusée (True / True) ; préparateur ou identité-agent signataire : refusés (True, True).
- Verdict négatif simulé (validation) : trace auditable (True), une révision bornée proposée (True), seconde refusée (True).
- Acceptation humaine complète simulée ⇒ adoption possible (True) ; fiche altérée refusée (True).
- Pièce réelle libre.mid : 4 stems + mix, fiche en_attente (True).
- Fiche livrée : `fiche-revision.json` du run moteur, statut `en_attente`, aucun verdict — en attente d'écoute humaine réelle.
- Contrôles : {'paquet_prepare_en_attente': True, 'paquet_contient_stems_mix_mesures_ecarts': True, 'sans_verdict_adoption_refusee': True, 'sans_verdict_acceptance_refusee': True, 'ecoute_seule_ne_suffit_pas': True, 'preparateur_ne_signe_pas': True, 'identite_agent_refusee': True, 'piece_hors_paquet_refusee': True, 'stem_absent_refuse_paquet': True, 'verdict_negatif_trace': True, 'revision_bornee_proposee_une_fois': True, 'revision_bornee_applicable_a_la_demande': True, 'seconde_revision_refusee': True, 'negatif_bloque_adoption': True, 'acceptation_humaine_complete_adopte': True, 'fiche_alteree_refusee': True, 'libre_mid_paquet_4_stems_en_attente': True, 'fiche_livree_en_attente_sans_verdict': True}.

Limites : Aucune écoute humaine réelle : l'agent prépare (stems+mix mesurés, plan, écarts) et la fiche livrée reste en_attente — le chantier n'est clos qu'après écoute + signature d'un humain distinct du préparateur. Le relecteur de validation est simulé pour exercer les blocages ; ce n'est pas une écoute et ne vaut pas acceptation. La révision bornée réutilise propose_revision (patch d'étiquettes) ; un verdict négatif sur l'équilibre sonore seul peut rester 'bloquée'/'none' — jamais d'application automatique ni de contournement des verrous Intent. Pièce moteur sr 22050 ; libre.mid SATB déclaré, tempo absent (120 BPM par défaut).

Aucune écoute humaine réelle n'est revendiquée par l'agent ; seul un humain distinct du préparateur peut signer la fiche livrée.