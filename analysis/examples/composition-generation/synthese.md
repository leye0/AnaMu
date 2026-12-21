# R32 — Réalisation symbolique : synthèse

Parcours réels bornés (voir `synthese.json`) :
- Libre (C majeur, seed 42) : proposed → adoption adopted ; critique ok ; réanalyse ok (1.177 s, RAM 0.6949 %, CPU 27.005 %).
- Verrouillée (D mineur) : v1 infeasible (conflits ['locked_pitch_not_in_chord']), adoption refusée ; patch [(2, 'ii°', 'V')] ; v2 proposed, critique ok, verbatim=True, adoptée=adopted ; réanalyse ok.
- Modal (F dorien) : proposed, critique ok, MusicXML produits=0 (graphie inconnue déclarée).
- Garde-fous : patch verrou durée = blocked ; plan conflicted refusé à la génération = True.
- Contrôles : {'libre_proposed_then_adopted': True, 'libre_reanalyse_ok': True, 'libre_exports_exact': True, 'verrouille_v1_infeasible': True, 'verrouille_patch_corrige': True, 'verrouille_verbatim': True, 'verrouille_adoptee_apres_critique_ok': True, 'garde_fou_verrou_duree': True, 'verrouille_reanalyse_ok': True, 'modal_genere': True, 'plan_conflicted_refuse': True}.

Limites : Cas libres/modal : plans génériques courts (4-8 créneaux), pas de recherche de traits en amont (étape plan déjà validée par r32_plan_composition). Mélodie verrouillée originale de validation (5 notes), pas un passage d'œuvre : la correction démontre le mécanisme patch→révision, pas la qualité d'une harmonisation réelle. MusicXML modal : 0 note écrite (graphie inconnue déclarée) ; MIDI modal écrit depuis les classes tonal.function. Réanalyses sur pièces générées minuscules : métriques d'enveloppe prouvées sur ces runs, pas extrapolées aux gros opéras (porte r42 déjà validée). Rapports traits complets purgés sous $TMPDIR/r32-realisation-symbolique après mesure (sauf --keep) ; seuls kinds/métriques sont déposés ici.
