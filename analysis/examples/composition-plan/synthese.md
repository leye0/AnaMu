# R32 — Plan compositionnel : synthèse

Parcours réels bornés (voir `synthese.json`). Relecture :
- `plan-reprise-recurrence` : plan proposed (executable=True), 3 sections, traits=3, cadences finales évaluées=[('S3', 'authentic')], conflits=[].
- `plan-variation-sequence-modulation` : plan proposed (executable=True), 2 sections, traits=1, cadences finales évaluées=[('S1', 'half'), ('S2', 'authentic')], conflits=[].
- `plan-distant-modal` : plan proposed (executable=True), 3 sections, traits=0, cadences finales évaluées=[('S1', 'none'), ('S2', 'none'), ('S3', 'imperfect_authentic')], conflits=[].
- Contre-cas `verrou_cadence_authentique_vs_stricte_plagale` : conflicted executable=False conflits=['locked_vs_strict_cadence'].
- Contre-cas `accord_interdit_requis_par_cadence` : conflicted executable=False conflits=['strict_forbidden_chord', 'strict_forbidden_chord'].
- Contre-cas `parametre_contre_verrou_duree` : conflicted executable=False conflits=['locked_override_attempt'].
- Contre-cas `traceabilite_rompue` : rejected executable=None conflits=[].
- Harmonisation opéra (plan générique) : infeasible, proposals=0.
- Harmonisation opéra (contrôle progression connue ('I', 'I', 'I', 'V', 'IV') en Bb) : proposed, feasible=True, proposals=2.
- Plan modal : harmonisation documentaire not_applicable_modal.

Limites : Pièces pédagogiques courtes et passage d'opéra : la validation prouve le parcours plan/évaluateurs sur entrées réelles, pas une qualité compositionnelle générale. Les étiquettes génériques du plan ne sont pas alignées sur une mélodie verrouillée existante : l'infeasible rapporté est le comportement attendu de l'opérateur, et le contrôle feasible utilise la progression connue de la verticale C09. Mode modal : harmonisation documentaire SATB non applicable (opérateur harmony majeure/mineure) ; trajectoire relue par tonal.journey + classify_cadence. Rapports complets purgés sous $TMPDIR/r32-plan-composition après mesure (sauf --keep) ; seuls IDs/empreintes/métriques sont déposés ici.
