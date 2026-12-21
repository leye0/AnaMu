# R49 — Campagne : pièce moderne complète via le vocabulaire étendu

Commande unique bornée `timeout 600 python3 analysis/validation/r49_campaign_moderne.py` (worker séquentiel, threads à 1, timeouts explicites, sorties sous `$TMPDIR` purgées sauf `--keep`) : `compose()` **sans vocabulary explicite** (défaut produit, registre étendu `/2` chargé par défaut), Intent structuré `no_llm=True` (aucun réseau), seed 42. Pièce flûte/guitare/piano, forme `through_composed`, 40 créneaux (palier prouvé r46 33-64), 4/4 à 112 BPM, figuration alternée par section. Conversion MIDI réelle chaîne r46 (Timidity + SoundFont GM, programmes GM écrits, mix = conversion du MIDI complet).

**Statut revendiqué : proposition en attente.** Aucune acceptation musicale ; l'écoute humaine des WAV livrés est la tâche suivante.

## Pièce générée

- Statut run `proposed`, wall 6.594 s ; slots 40, événements 530 (squelette 160, figurés 370), par partie `{'flute_1': 110, 'guitar_1': 320, 'piano_1': 100}`, par patron `{'arpege': 240, 'none': 10, 'passage': 60, 'plaque': 20, 'pulsation': 200}`, onsets distincts 200, partition des durées ok=True.
- Temps par étape vs budgets publiés (plan ≤10 s, symbolique palier 33-64 ≤5 s, critique ≤30 s, audio ≤20 s, conversion ≤20 s/conversion, réanalyse séparée non relancée `skip_reanalyse`) : `{"intent": {"status": "ok", "wall_seconds": 0.0, "budget_seconds": null, "within_budget": null}, "traits": {"status": "skipped", "wall_seconds": 0.004, "budget_seconds": null, "within_budget": null}, "plan": {"status": "ok", "wall_seconds": 0.084, "budget_seconds": 10.0, "within_budget": true}, "symbolic": {"status": "ok", "wall_seconds": 1.779, "budget_seconds": 5.0, "within_budget": true}, "reanalyse": {"status": "skipped", "wall_seconds": 0.0, "budget_seconds": null, "within_budget": null}, "facade": {"status": "skipped", "wall_seconds": 0.011, "budget_seconds": 60.0, "within_budget": true}, "critique": {"status": "ok", "wall_seconds": 0.136, "budget_seconds": 30.0, "within_budget": true}, "audio": {"status": "ok", "wall_seconds": 4.038, "budget_seconds": 20.0, "within_budget": true}, "review": {"status": "ok", "wall_seconds": 0.135, "budget_seconds": null, "within_budget": null}}` ; dépasseurs nommés : `[]`.
- MIDI relu : type 1, 3 pistes, programmes `{'flute_1': [73], 'guitar_1': [24], 'piano_1': [0]}`, sha256 `8ac2721ab29bde7627d1660ab6bcb6355c531613d17f21f778b97c6a8b72cd77`. Moteur `midi-reel-timidity`, SoundFont `/usr/share/sounds/sf2/FluidR3_GM.sf2` (sha256 `74594e8f4250680adf590507a306655a299935343583256f3b722c48a1bc1cb0`).
- Mix : sha256 d'entrée MIDI `8ac2721ab29bde7627d1660ab6bcb6355c531613d17f21f778b97c6a8b72cd77` == MIDI publié ; conversions : stem:flute_1=0.913 s (converti); stem:guitar_1=0.735 s (converti); stem:piano_1=0.825 s (converti); mix=1.213 s (converti).
- Stems convertis (vérifiés au run, hashes au JSON ; seuls MIDI + mix sont commités selon la liste de fichiers de la tâche) : `[('flute_1', 73, 'converti', '8797ce7ab0741f9a3ab50550eca549cc48660c6d68e06b131585a8e7ca9c408a'), ('guitar_1', 24, 'converti', 'de98dea8cd9d43dca1554f569c5d641def4fd141136fe3d16f206d9ae6c053dd'), ('piano_1', 0, 'converti', 'f3c281bb0eaffc44dd3651ee6466c3ab402035696399243459776bdc274ee4fc')]`.

## Part generic_unproven — avant/après vs benchmark figé

- Pièce moderne : **12/40** (0.3) après promotion (corps entier r49).
- Benchmark figé avant promotion (sonate96) : **85/96** (0.8854).
- Sonate96 après corps entier (publié par la tâche dépendance) : **33/96** (0.3438).
- Limite : demandes différentes, pas un contre-factuel même-pièce (benchmarks de demandes différentes (sonate96 figée vs pièce moderne 40 créneaux) : la part de la pièce n'est pas un contre-factuel même-pièce). Positions génériques de la pièce par section : `{'S1': [0, 3, 6], 'S2': [0, 3, 6], 'S3': [0, 3, 6], 'S4': [0, 3, 6]}`.

## Relecture section par section

| Section | Clé/rôle | Créneaux | Étiquettes == slots | Génériques | Cadence relue | Unités citées par position | Figuration | Événements/partie | Écarts concepts |
|---|---|---:|---|---:|---|---|---|---|---|
| S1 | `section-1`/sequence | 10 | True | `[0, 3, 6]` | `half` | `['cadence_schema_arrivee', 'grille_notation_metrique', 'r49_collections_hauteurs_regions', 'r49_metrique_hierarchie_groupement', 'r49_rythme_periodes_subdivisions', 'schema_predominant_dominante', 'sonorite_classes_hauteurs']` | `{'flute': 'arpege', 'guitar': 'pulsation', 'piano': 'plaque'}` | `{'flute_1': 40, 'guitar_1': 80, 'piano_1': 10}` | `[]` |
| S2 | `section-2`/sequence | 10 | True | `[0, 3, 6]` | `None` | `['cadence_schema_arrivee', 'grille_notation_metrique', 'r49_collections_hauteurs_regions', 'r49_metrique_hierarchie_groupement', 'r49_rythme_periodes_subdivisions', 'schema_predominant_dominante', 'sonorite_classes_hauteurs']` | `{'flute': 'passage', 'guitar': 'arpege', 'piano': 'pulsation'}` | `{'flute_1': 30, 'guitar_1': 80, 'piano_1': 40}` | `['harmony.cadential_arrival_shape']` |
| S3 | `section-3`/sequence | 10 | True | `[0, 3, 6]` | `None` | `['cadence_schema_arrivee', 'grille_notation_metrique', 'r49_collections_hauteurs_regions', 'r49_metrique_hierarchie_groupement', 'r49_rythme_periodes_subdivisions', 'schema_predominant_dominante', 'sonorite_classes_hauteurs']` | `{'flute': 'none', 'guitar': 'pulsation', 'piano': 'plaque'}` | `{'flute_1': 10, 'guitar_1': 80, 'piano_1': 10}` | `['harmony.cadential_arrival_shape']` |
| S4 | `section-4`/sequence | 10 | True | `[0, 3, 6]` | `authentic` | `['cadence_schema_arrivee', 'grille_notation_metrique', 'r49_collections_hauteurs_regions', 'r49_metrique_hierarchie_groupement', 'r49_rythme_periodes_subdivisions', 'schema_predominant_dominante', 'sonorite_classes_hauteurs']` | `{'flute': 'passage', 'guitar': 'arpege', 'piano': 'arpege'}` | `{'flute_1': 30, 'guitar_1': 80, 'piano_1': 40}` | `[]` |

## Écarts modernes nommés (annoncés, non instanciés)

- **noms_sections_chanson** : annoncé « intro/couplet/refrain/bridge » ; trouvé « section-1..4 / sequence (forme through_composed) » ; statut de preuve : hypothèse hyp_structures_chanson_actuelle (d_detecteur_nouveau_requis_gel_r43) : aucun concept_id de chanson dans les 236 concepts r49.
- **metriques_changeantes** : annoncé « métriques changeantes ou silences écrits » ; trouvé « métrique unique globale {'denominator': 4, 'numerator': 4, 'source': 'plan_default'} sur les 4 sections » ; statut de preuve : rhythm.metric_grouping_change prouvé (registre r49-concept-proofs) mais aucun changement écrit : le paramètre de métrique du plan est global.
- **silences_ecrits** : annoncé « silences comme événements » ; trouvé « aucun créneau vide ; aucune partie silencieuse sur un créneau entier au-delà de sa figuration (voir silences_mesures) » ; statut de preuve : motif.measured_block_returns prouvé mais non instancié : le générateur n'émet aucun repos.
- **role_soliste_nomme** : annoncé « rôles alternés/solo » ; trouvé « alternance de figuration par partie et par section (patterns publiés) ; aucun solo : toutes les parties jouent dans chaque section » ; statut de preuve : hypothèse hyp_roles_solo_nommes (d_detecteur_nouveau_requis_gel_r43) ; les alternances prouvées orchestration.* ne sont pas revendiquées comme solo.

## Contre-cas

- Moteur absent simulé (PATH vide) : statut `echec`, motif `moteur_midi_absent:timidity+fluidsynth`, aucun WAV = True. Moteur/SoundFont absents = échec explicite nommé, jamais de repli numpy promu.

## Contrôles

- OK `budgets_publies_v2` {"<=16_slots_seconds": 2.0, "17-32_slots_seconds": 5.0, "33-64_slots_seconds": 5.0, "65-120_slots_seconds": 16.0, "max_slots": 120, "slots": 40, "published_budget_seconds": 5.0, "benchmark_provenance": {"source": "analysis/examples/r46-benchmark-echelle.md", "machine": "Linux-6.17.0-35-generic-x86_6
- OK `piece_proposed_dans_budgets` status=proposed sym=ok budget={'budget_seconds': 5.0, 'budget_status': 'within_budget', 'slots': 40, 'step': 'symbolic', 'wall_seconds': 1.662, 'within_budget': True} critique=ok audio=ok err=None
- OK `vocabulaire_etendu_charge_par_defaut` status=loaded version=anamu.composition-vocabulary/2
- OK `corps_entier_r49_strict` errors=[]
- OK `programmes_gm_relus_midi` {'flute_1': (73, 0), 'guitar_1': (24, 1), 'piano_1': (0, 2)} vs {'flute_1': (73, 0), 'guitar_1': (24, 1), 'piano_1': (0, 2)}
- OK `programmes_gm_relus_rapport_rendu` {'flute_1': (73, 0), 'guitar_1': (24, 1), 'piano_1': (0, 2)} vs {'flute_1': (73, 0), 'guitar_1': (24, 1), 'piano_1': (0, 2)}
- OK `mix_sha_entree_identique` mix_entree=8ac2721ab29bde7627d1660ab6bcb6355c531613d17f21f778b97c6a8b72cd77 midi=8ac2721ab29bde7627d1660ab6bcb6355c531613d17f21f778b97c6a8b72cd77
- OK `conversions_dans_budget` [{"argv": ["/usr/bin/timidity", "-c", "/mnt/new-home/leon-linux/home/leon/projects/devagent/data/tmp/r49-campagne-piece-moderne/piece/stems/timidity-gm.cfg", "-Ow", "-o", "/mnt/new-home/leon-linux/home/leon/projects/devagent/data/tmp/r49-campagne-piece-moderne/piece/stems/.midi-montage/flute_1.wav",
- OK `stems_convertis` pistes=[('flute_1', 'converti'), ('guitar_1', 'converti'), ('piano_1', 'converti')]
- OK `relecture_sections_slots_concepts` match=[True, True, True, True] ecarts_nommes_cadence_sections_intermediaires=['S2', 'S3'] autres_ecarts=[] anomalies=[[], [], [], []]
- OK `densite_publiee` {"slots": 40, "total_events": 530, "events_by_part": {"flute_1": 110, "guitar_1": 320, "piano_1": 100}, "distinct_onsets": 200}
- OK `contre_moteur_absent_refus_nomme` echec motif=moteur_midi_absent:timidity+fluidsynth aucun_wav=True

## Limites restantes nommées

- Structure de chanson nommée non livrée : les sections générées sont `section-1..4`/`sequence` (équivalents génériques prouvés `form.*`), pas intro/couplet/refrain/bridge — lacune r49 nommée `d_detecteur_nouveau_requis_gel_r43`, jamais promue. La forme `rondo` (sections `refrain`) a échoué en sonde bornée (`generation_infeasible`).
- Métriques changeantes non instanciées : métrique globale unique du plan (4/4) ; silences écrits non générés (aucun repos) malgré les concepts prouvés voisins — écarts ci-dessus, mesurés par section au JSON.
- Rôle soliste nommé absent : alternance de figuration seulement, toutes les parties jouent dans chaque section ; aucun « solo » revendiqué.
- Idiomatisme flûte/guitare non prouvé au-delà de la figuration contrôlée et du timbre GM (programmes 73/24/0 relus) ; doigté de guitare non encodé MIDI.
- Réanalyse complète non relancée (étape séparée r43 ≤60 s) : relecture = critique de la réalisation + relecture indépendante du MIDI + contrôle strict du corps r49 sur le plan.
- Stems WAV vérifiés au run et hashés au JSON, non commités (liste de fichiers de la tâche : MIDI + mix seuls) ; ils sont régénérables par la commande unique.

Verdict campagne : OK

JSON machine joint : `campagne.json`. Artefacts : `piece-moderne.mid`, `piece-moderne-mix.wav` (copies uniques).
