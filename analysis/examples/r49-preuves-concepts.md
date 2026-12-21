# r49 — Preuves des concepts modernes : 236 concepts classés

Registre machine : `analysis/knowledge/r49-concept-proofs.json` (`anamu.r49-concept-proofs/1`).
Garde-fou : `analysis/validation/r49_concept_proofs_guard.py`.
Ce registre **prolonge** `composition_promotion_decisions.json` (r48) sans le réécrire :
chaque entrée reprend la décision r48 quand elle existe (`decision_r48`) ; les décisions
r48 historisées restent inchangées. Classe de preuve ≠ promotion au vocabulaire :
un concept `prouve` ici n'est promu que selon la règle r48 (double preuve), inchangée.

## Périmètre et règle

- Périmètre fermé : les 220 concepts de `concepts.json` + les 16 concepts nouveaux
  attestés par la couverture r49 (`course-concepts-coverage.json`, fragments
  path+heading exacts) = **236**. Aucun concept ni cours inventé.
- `prouve` seulement si, cumulativement : détecteur déclaré dans `concepts.json`
  présent dans `DETECTORS` (41 entrées de `detectors.py`, vérifiées) à la version 1 ;
  une analyse de `analysis/examples/*.md` citant un témoin `.mid`/`.musicxml` existant
  dans le dépôt (`docs/courses`, `corpus`, `analysis/examples`) et un span numérique
  localisé (plage ticks/mesures/attaques) dans la même analyse, ligne citée.
- Sinon `declare_seul` (détecteur déclaré, pas de span localisé joint) ou `sans_preuve`
  (aucun détecteur). Recherche bornée : `evidence_refs` de l'inventaire r47, puis
  mentions `concept_id`/détecteur/nom exact dans `analysis/examples/*.md`.
- Concepts **modernes** (définition dans le registre) sans observable MIDI prouvé :
  décision `(d)` motivée, jamais de promotion, jamais de promotion par analogie de
  détecteur. Si la preuve exigerait un détecteur nouveau, elle est nommée comme telle
  (hors périmètre, gel r43).

## Comptes

| Classe | Nombre |
|---|---:|
| `prouve` (a, preuve localisée citée) | 180 |
| `declare_seul` (b, ou d moderne sans span) | 29 |
| `sans_preuve` (c, ou d moderne) | 27 |
| **Total** | **236** |
| Concepts sans classe nommée | **0** |

Modernes : 62, dont 22 prouvés localisés et 40 en décision (d).

**Divergence nommée avec r47.** L'inventaire r47 comptait, sur les 220 :
188 prouvés / 21 déclarés seuls / 11 sans preuve, avec une règle plus faible
(détecteur + mention d'exécution). La règle r49 ajoute témoin du dépôt + span
numérique dans la même analyse : 8 concepts r47-prouvés sans ces deux éléments
passent en `declare_seul` (`notation.key_events`, `rhythm.notated_grid`,
`sound.velocity`, `sound.sustain`, `rhythm.metric_clock_relation`,
`memory.within_work_continuation`, `memory.harmonic_expectation_interaction`,
`motif.direct_pitch_transposition`). Les 11 sans-preuve r47 le restent. Aucune
réécriture de l'inventaire : le statut r47 est conservé par entrée à titre de comparaison.

## Familles modernes de la spécification

| Famille visée | Concepts du périmètre | Classe r49 |
|---|---|---|
| Structures de sections (intro/couplet/refrain/bridge) | Aucun concept_id couplet/refrain/intro/pop dans les 220 ni les 16 nouveaux (les « bridges » existants sont des passerelles motiviques). Équivalents génériques `form.*` : 17 prouvés localisés sur témoins (p. ex. `form.harmonic_phrase_hierarchy`, `form.phrase_role_combination`), `form.phrase_hierarchy` et `form.adaptive_transition` sans preuve. | Lacune nommée `d_detecteur_nouveau_requis_gel_r43` pour les rôles nommés pop ; jamais promus |
| Métriques changeantes | `rhythm.metric_grouping_change` prouvé (`rhythmic_context v1`, témoin `corpus/opera/items/mutopia-1651-DavidEtJonathas-26/score.mid`, span `analysis/examples/compact-report-metrics.md:954`) ; `rhythm.notated_grid` déclaré seul (d) | Mixte, cité par entrée |
| Silences comme événements | `motif.measured_block_returns` prouvé (`motif_metric_context v1`, témoin OLART-234, span `anchor-preserving-figuration.md:9`) | Prouvé localisé |
| Rôles solistes / alternances d'instruments | `orchestration.reciprocal_exchange`, `orchestration.register_anchor_exchange`, `voices.entry_companion_association` prouvés localisés ; `orchestration.local_roles` sans preuve (d). Aucun concept « solo » nommé dans le périmètre | Alternances prouvées ; rôle soliste nommé = lacune (d) |
| Techniques/idiomatismes par instrument | Voir les 16 nouveaux ci-dessous (`guitar.idiomatic_voicings`, `piano.*`) | Tous en décision (d) |
| Formes actuelles / film / vocales | `vocal.text_alignment` sans preuve (d) ; `film.*`, `jazz.*`, `voice.*`, `arranging.*` nouveaux ci-dessous | Décisions (d) motivées |

## Les 16 concepts nouveaux (couverture r49) : tous en décision (d)

Attestés par fragments de cours exacts (vérifiés par le garde-fou), mais aucun des
41 détecteurs existants ne les émet et aucune preuve MIDI localisée témoin+span
n'est établie : classe `sans_preuve`, décision (d) propre à chacun. Extraits :

- `film.scoring_narrative_entry`, `film.spotting_sync_points` — `d_contexte_visuel_requis` (timeline visuelle absente du MIDI).
- `film.mockup_articulation_rehearing` — `d_audio_requis` (fait audio/perceptif).
- `electroacoustic.fixed_vs_live_association`, `electroacoustic.sound_to_form_abstraction` — `d_hors_perimetre_midi_actuel`.
- `piano.latin_cycle_hand_role_split`, `piano.two_hand_keyboard_writing` — `d_main_non_encodee_midi` (attribution de mains non encodée).
- `guitar.idiomatic_voicings` — `d_doigte_non_encode_midi` (doigté non encodé par les hauteurs).
- `voice.writing_tessitura_and_breath` — `d_contexte_vocal_requis` (respiration corporelle).
- `jazz.aaba_form_development`, `jazz.rhythm_section_entry_alignment`, `jazz.blues_comping_coordination`, `jazz.vocal_four_part_rhythm`, `arranging.vocal_groove_relay_across_voices`, `jazz.extended_chords_ninth_to_thirteenth`, `jazz.orchestra_vertical_chord_arrangement_function` — `d_detecteur_nouveau_requis_gel_r43` (notamment : `jazz_voicing_context` émet un concept voisin existant, pas celui-ci ; promotion par analogie refusée).

Le détail motivé de chaque décision est dans le champ `rationale` du registre.

## Registre audio/spectral

Les 16 concepts `audio.*` restent `declare_seul` en
décision (d) `d_moderne_sans_observable_midi_audio_hors_perimetre`, et les
3 `orchestration.*spectral*` en `declare_seul` (b) : détecteurs
déclarés, mais aucun span MIDI localisé joint dans la recherche bornée — cohérent
avec le hors-périmètre de promotion r48, sans rien réécrire.

## Temps et budgets

Classification mesurée (un seul run, séquentiel) : recherche et classification des
220 concepts 1,335 s ; des 16 nouveaux < 0,001 s ; garde-fou r49 ≈ 0,1 s
(enveloppe de tâche : 600 s). Aucun run de génération dans cette tâche : les
budgets r43/r44 de génération ne s'y appliquent pas et restent ceux publiés par le
benchmark r49 avant promotion (`analysis/examples/r49-benchmark-avant-promotion.md`,
`within_published_budgets_r44_r46 = true`, aucun dépassement). Aucun dépassement
nommé dans cette tâche ; les temps par étape sont dans `temps_etapes_secondes` du registre.

## Limites

- `prouve` atteste l'existence d'une observation localisée citée, pas une validité
  musicologique indépendante ni une promotion (règle r48 inchangée).
- La recherche est bornée aux analyses existantes ; un concept `declare_seul` peut
  être prouvable par une analyse future avec témoin+span — il faudra alors une
  entrée nouvelle, pas une réécriture silencieuse.
- Les témoins cités par nom court dans une analyse sont résolus par suffixe unique
  dans l'index des fichiers du dépôt ; le chemin résolu complet est stocké dans le registre.
