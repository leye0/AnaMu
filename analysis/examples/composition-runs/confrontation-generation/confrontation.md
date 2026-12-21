# R32 — Confrontation génération (Intent ↔ traits réanalysés)

- Commit de base : `694e9adf5d19dbf1299fdafc94c754941265a3d9` ; généré le 2026-12-21T08:05:27.
- Classification (tous runs) : {"obtenu": 8, "absent": 2, "partiel": 2} — aucun taux de réussite inventé.
- Révision humaine distincte : chaque run reste `en_attente` (verdicts vides) ; conformité symbolique ≠ rendu accepté à l'écoute.
- Temporaires après runs : {"total_bytes": 3983, "evictable_bytes": 3983, "quota_bytes": 536870912}
- Problèmes d'enveloppe : aucun

## run-a (seed 42)
- Compose : proposed ; étapes : {"intent": "ok", "traits": "skipped", "plan": "ok", "symbolic": "ok", "reanalyse": "ok", "facade": "blocked", "critique": "ok", "audio": "ok", "review": "ok"}
- Réanalyse indépendante (traits seuls, bornée) : exit=0, mur=1.695 s, rapport=67314 o, RAM pic=0.6825 %, CPU pic=28.7775 %
- MIDI : 142 o, 16 notes, sha256 `405b9417561566687d0a1ad442dadd461fb946a7c85e24508c682c145d46a38c`
- Audio : mix pic=0.413361, rms=0.129931, clipping=True ; stems=4
- Révision humaine : statut=en_attente, verdicts={} (distinct de la conformité symbolique)

| Critère Intent | Classe | Preuves localisées (extrait) |
|---|---|---|
| cadence finale authentic (Intent.constraints/desired_motifs_traits) | **obtenu** | {"plan_evaluation_cadence_at_final": "authentic", "labels_final_pair": ["V", "I"], "slots": "S2-1@[16, 1]=V pitches=[67, 62, 59, 55]; S2-2@[24, 1]=I pitches=[67, 64, 55, 48]", "midi_notes_last_window_sample": [{"tick": 11520, "pitch": 48}, {"tick": 11520, "pitch": 55}, {"tick": 11520, "pitch": 64}, {"tick": 11520, "pitch": 67}], "midi_end_tick": 15360, "ticks_per_quarter": 480, "critique_obtained_ |
| tonalité C major | **obtenu** | {"final_root_pc": 0, "tonic_pc": 0, "final_slot": "S2-2", "final_label": "I", "final_pitches": [67, 64, 55, 48]} |
| duration.bars verrouillé | **obtenu** | {"locked_bars": 8, "realised_total_bars": "8", "midi_end_tick": 15360, "ticks_per_quarter": 480} |
| forme binary | **obtenu** | {"section_keys": ["A", "B"], "section_ids": ["S1", "S2"], "bars_per_section": [4, 4]} |
| trait désiré cadence_authentique | **absent** | {"reanalyse_kind_hits": [], "reanalyse_traits_by_kind": {"declared_timing": 1, "encoded_velocity_distribution": 1, "literal_sustain_commands": 1, "metric_displacement_context": 4, "midi_inventory": 1, "multiaxis_accent_context": 4, "multiscale_density_profile": 1, "performance_timing_profile": 1, "rational_subdivision_context": 4, "rhythmic_arrival_context": 3, "rhythmic_grid_profile": 4, "source_ |
| trait désiré reprise_du_theme | **partiel** | {"reanalyse_kind_hits": ["source_partition_recurrence_scope"], "soprano_pitches_by_section": {"S1": [67, 67], "S2": [67, 67]}, "trait_ids": ["trait:67d75ca4d8600e6f:000022:source_partition_recurrence_scope"]} |
| critère d'acceptation « forme binaire A-B avec reprise du theme » | **partiel** | {"critique_status": "ok", "blocking_kinds": []} |

## run-b (seed 3)
- Compose : proposed ; étapes : {"intent": "ok", "traits": "skipped", "plan": "ok", "symbolic": "ok", "reanalyse": "ok", "facade": "blocked", "critique": "ok", "audio": "ok", "review": "ok"}
- Réanalyse indépendante (traits seuls, bornée) : exit=0, mur=1.615 s, rapport=46975 o, RAM pic=0.6785 %, CPU pic=26.86 %
- MIDI : 88 o, 8 notes, sha256 `a731121b7a81c84ec1d35ebe74215c013bf9633e41559cdb242824d8c6552a42`
- Audio : mix pic=0.429993, rms=0.128002, clipping=True ; stems=4
- Révision humaine : statut=en_attente, verdicts={} (distinct de la conformité symbolique)

| Critère Intent | Classe | Preuves localisées (extrait) |
|---|---|---|
| cadence finale plagal (Intent.constraints/desired_motifs_traits) | **obtenu** | {"plan_evaluation_cadence_at_final": "plagal", "labels_final_pair": ["IV", "i"], "slots": "S1-1@[0, 1]=IV pitches=[65, 58, 50, 46]; S1-2@[8, 1]=i pitches=[65, 56, 48, 41]", "midi_notes_last_window_sample": [{"tick": 3840, "pitch": 41}, {"tick": 3840, "pitch": 48}, {"tick": 3840, "pitch": 56}, {"tick": 3840, "pitch": 65}], "midi_end_tick": 7680, "ticks_per_quarter": 480, "critique_obtained_chords_f |
| tonalité F dorian | **obtenu** | {"final_root_pc": 5, "tonic_pc": 5, "final_slot": "S1-2", "final_label": "i", "final_pitches": [65, 56, 48, 41]} |
| duration.bars verrouillé | **obtenu** | {"locked_bars": 4, "realised_total_bars": "4", "midi_end_tick": 7680, "ticks_per_quarter": 480} |
| forme free | **obtenu** | {"section_keys": ["A"], "section_ids": ["S1"], "bars_per_section": [4]} |
| trait désiré cadence_plagale | **absent** | {"reanalyse_kind_hits": [], "reanalyse_traits_by_kind": {"declared_timing": 1, "encoded_velocity_distribution": 1, "literal_sustain_commands": 1, "metric_displacement_context": 2, "midi_inventory": 1, "multiaxis_accent_context": 2, "multiscale_density_profile": 1, "performance_timing_profile": 1, "rational_subdivision_context": 2, "rhythmic_arrival_context": 1, "rhythmic_grid_profile": 2, "source_ |

## Écarts → backlog du chantier

- [run-a] trait désiré cadence_authentique — **absent** : aucun kind correspondant dans la réanalyse traits seuls (fait outil 1)
- [run-a] trait désiré reprise_du_theme — **partiel** : kind de récurrence présent en réanalyse, mais la reprise mélodique est vérifiée à part (hauteurs ci-jointes), jamais assimilée au kind
- [run-a] critère d'acceptation « forme binaire A-B avec reprise du theme » — **partiel** : critère textuel sans évaluateur dédié dans cette confrontation : renvoyé à la relecture humaine, jamais déclaré obtenu par le texte seul
- [run-b] trait désiré cadence_plagale — **absent** : aucun kind correspondant dans la réanalyse traits seuls (fait outil 1)

## Limites

- Critique produit : composition_product appelle critique_realisation(realisation, None) — le rapport de réanalyse bornée n'est jamais transmis, donc critique.trait_kinds=[] alors que reanalyse/traits.json existe ; la confrontation ci-dessus relit le rapport produit indépendamment plutôt que de promouvoir la critique.
- Façade harmonic intent : statut blocked conservé (« requires 1–64 constraints ») sur les deux runs ; jamais promu en succès.
- Traits désirés reprise_du_theme/cadence_* : la réanalyse traits seuls ne publie pas de kinds harmoniques/de cadence sur ces pièces générées (kinds rythmiques/inventaire seulement) ; classés absent/partiel factuellement, sans assimilation de vocabulaire.
- Petites pièces de démonstration déterministes sans LLM : ne prouvent ni la généralisation ni la qualité sonore à l'écoute.
