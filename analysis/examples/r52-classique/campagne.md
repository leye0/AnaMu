# R52 — Sonate classique/Mozart à matière gouvernée

Commande unique bornée `timeout 900 python3 analysis/validation/r52_campaign_classique.py` (worker séquentiel, timeout explicite 300 s, threads à 1, sorties sous `$TMPDIR` purgées après copies uniques commitées) : `compose()` sans vocabulary explicite, Intent structuré `no_llm=True` (aucun réseau), seed 42, backend audio `midi` (Timidity réel). Relecture : `timeout 900 python3 analysis/validation/r52_campaign_classique.py --verify-only`.

**Aucune acceptation musicale revendiquée.** La pièce n'est `promue` que si plan r51+r52, MIDI type 1 aux signatures (régions/cadences, reprise du thème 1, subdivision violon), mix Timidity sha-vérifié et seuil `generic_unproven <= 25 %` du corps entier (hors queue de cadence citée) tiennent ensemble ; sinon elle est publiée en tentative non promue avec écart nommé au run-report. Routage par reconnaissance validée d'abord (`genre_r52=classique_personnel`, profil borné n=1 `style.profil_classique_opera` : absence de canal 9 + pulse mesurés seuls, aucun détecteur ne prouve un style classique) ; tout genre sans profil validé est refusé nommément « style non identifiable » (contre-cas pop ci-dessous).

## classique — promue

- Statut run `proposed`, wall 7.928 s ; slots 48, événements 608 (squelette 192, figurés 416), par partie `{'piano_1': 432, 'violin_1': 176}`, onsets distincts 224.
- Suite de degrés : `['I', 'IV', 'I', 'I', 'IV', 'I', 'I', 'IV', 'I', 'I', 'IV', 'I', 'I', 'IV', 'I', 'V', 'I', 'iii', 'vi', 'I', 'iii', 'vi', 'I', 'iii', 'vi', 'I', 'iii', 'vi', 'I', 'iii', 'V7/II', 'ii', 'vi', 'IV', 'I', 'vi', 'IV', 'I', 'vi', 'IV', 'I', 'vi', 'IV', 'I', 'vi', 'ii', 'V', 'I']` ; accords distincts (7) : `['I', 'IV', 'V', 'V7/II', 'ii', 'iii', 'vi']` (aucun corps bouclé I–ii : chaque section porte ses degrés propres).
- Generic_unproven corps hors queue citée : **1/43 (0.0233)** (seuil ≤ 0.25) ; brut 1/48 ; par section `{'S1': [[], '/', 15], 'S2': [[14], '/', 15], 'S3': [[], '/', 13]}` (le créneau générique du développement est la dominante secondaire de modulation, compté, jamais relabelé).
- Reprise thème 1 au MIDI (violon) : fraction des notes égales position pour position = **0.6875** sur 32 notes comparées (seuil publié 0.5) ; séquences thème1 `[67, 71, 74, 79, 67, 72, 76, 79, 67, 71, 74, 79, 67, 71, 74, 79, 67, 72, 76, 79, 67, 71, 74, 79, 67, 71, 74, 79, 67, 72, 76, 79]` vs reprise `[76, 79, 83, 88, 76, 79, 84, 88, 67, 71, 74, 79, 67, 71, 76, 79, 67, 72, 76, 79, 67, 71, 74, 79, 67, 71, 76, 79, 67, 72, 76, 79]`.
- Temps par étape vs budgets publiés : `{'intent': {'status': 'ok', 'wall_seconds': 0.0, 'budget_seconds': None, 'within_budget': None}, 'traits': {'status': 'skipped', 'wall_seconds': 0.053, 'budget_seconds': None, 'within_budget': None}, 'plan': {'status': 'ok', 'wall_seconds': 0.18, 'budget_seconds': 10.0, 'within_budget': True}, 'symbolic': {'status': 'ok', 'wall_seconds': 2.717, 'budget_seconds': 5.0, 'within_budget': True}, 'reanalyse': {'status': 'skipped', 'wall_seconds': 0.0, 'budget_seconds': None, 'within_budget': None}, 'facade': {'status': 'skipped', 'wall_seconds': 0.056, 'budget_seconds': 60.0, 'within_budget': True}, 'critique': {'status': 'ok', 'wall_seconds': 0.236, 'budget_seconds': 30.0, 'within_budget': True}, 'audio': {'status': 'ok', 'wall_seconds': 4.14, 'budget_seconds': 20.0, 'within_budget': True}, 'review': {'status': 'ok', 'wall_seconds': 0.111, 'budget_seconds': None, 'within_budget': None}}` ; dépasseurs nommés : `[]`.
- MIDI relu : type 1, 2 pistes, sha256 `76e3ca4e2fcddef1153f395cd1714869dcd1b734bfe5cc1c65a9759c37a689ff`, signatures piste 0 `[(0, 4, 4)]`, détail régions/cadences/subdivision `{'meters_midi': [(0, 4, 4)], 'exposition_fin': {'pos': 15, 'label': 'V', 'pcs_midi': [2, 6, 9], 'root_pc': 2}, 'finale': {'label': 'I', 'pcs_midi': [2, 7, 11]}, 'theme1_violin': [67, 71, 74, 79, 67, 72, 76, 79, 67, 71, 74, 79, 67, 71, 74, 79, 67, 72, 76, 79, 67, 71, 74, 79, 67, 71, 74, 79, 67, 72, 76, 79], 'reprise_violin': [76, 79, 83, 88, 76, 79, 84, 88, 67, 71, 74, 79, 67, 71, 76, 79, 67, 72, 76, 79, 67, 71, 74, 79, 67, 71, 76, 79, 67, 72, 76, 79], 'reprise_fraction_egale': 0.6875, 'reprise_notes_comparees': 32, 'violin_notes_par_creneau': {'S1': [4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4], 'S2': [3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3], 'S3': [4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4`.
- Rendu Timidity : backend `midi-reel`, moteur `midi-reel-timidity`, SoundFont sha256 `74594e8f4250680adf590507a306655a299935343583256f3b722c48a1bc1cb0` ; mix sha256 d'entrée `76e3ca4e2fcddef1153f395cd1714869dcd1b734bfe5cc1c65a9759c37a689ff` == MIDI publié ; WAV mix sha256 `d4d147aede481dc88bedaa44f151eaaaab061c340b20da7deef195003278ec95` ; stems hashés au run-report : `[('piano_1', 'converti'), ('violin_1', 'converti')]`.

| Section | Gabarit | Créneaux | Degrés distincts | Génériques (corps) | Cadence | Rotation | Objectif (contour/motif) | Figuration |
|---|---|---:|---|---|---|---|---|---|
| S1 | `exposition` | 16 | `['I', 'IV', 'V']` | `[]` /15 | `half` | `prolongation_tonique (prouvee)` | `arc/theme_1_arc_tonique (gouverne)` | `{'piano': 'plaque', 'violin': 'arpege'}` |
| S2 | `developpement` | 16 | `['I', 'V7/II', 'ii', 'iii', 'vi']` | `[14]` /15 | `None` | `descente_tierces (prouvee)` | `ascendant/motif_developpement_fragmentation (gouverne)` | `{'piano': 'pulsation', 'violin': 'passage'}` |
| S3 | `reexposition` | 16 | `['I', 'IV', 'V', 'ii', 'vi']` | `[]` /13 | `authentic` | `retour_sous_mediante (prouvee)` | `arc/theme_1_arc_tonique (gouverne)` | `{'piano': 'arpege', 'violin': 'arpege'}` |

- Transformations du développement citées par position (unité motif/transformation) : `[(0, True), (1, True), (2, True), (3, True), (4, True), (5, True), (6, True), (7, True), (8, True), (9, True), (10, True), (11, True), (12, True), (13, True), (14, True), (15, True)]` ; rôles écrits par section : `{'S1': {'piano': 'entree', 'violin': 'accompagnement'}, 'S2': {'piano': 'entree', 'violin': 'accompagnement'}, 'S3': {'piano': 'entree', 'violin': 'accompagnement'}}`.

## Contre-cas (aucun repli promu)

- Genre sans profil validé (`genre_r52='pop'`) : refusé = True, motif `PlanRejected: style non identifiable : genre_r52 : 'pop' sans profil validé r52 — « style non identifiable » : genres routables ['samba_bossa', 'jazz_blues', 'rock_funk', 'moderne_film_voix', 'classique_personnel'] seulement (pop sans témoin MIDI, sw`.
- Moteur MIDI absent (PATH vide) : statut `echec`, motif `moteur_midi_absent:timidity+fluidsynth`, aucun WAV = True.
- Palier dépassé : `{'status': 'refused_over_symbolic_limit', 'motif': 'symbolic_refused_over_limit: plan de 128 créneaux > 120 créneaux budgétés', 'slots': 128, 'max_slots': 120, 'refus_nommes': True}`.

## Contrôles

- OK `budgets_publies_v2` {"<=16_slots_seconds": 2.0, "17-32_slots_seconds": 5.0, "33-64_slots_seconds": 5.0, "65-120_slots_seconds": 16.0, "max_slots": 120, "slots": 48, "published_budget_seconds": 5.0, "benchmark_provenance": {"source": "analysis/examples/r46-benchmark-echelle.md", "machine": "Linux-6.17.0-35-generic-x86_6
- OK `proposed_dans_budgets` status=proposed sym=ok budget={'budget_seconds': 5.0, 'budget_status': 'within_budget', 'slots': 48, 'step': 'symbolic', 'wall_seconds': 2.588, 'within_budget': True} critique=ok audio=ok err=None stderr=
- OK `wav_commite_est_conversion_midi` midi={'sha256': '76e3ca4e2fcddef1153f395cd1714869dcd1b734bfe5cc1c65a9759c37a689ff', 'octets': 4691} wav={'sha256': 'd4d147aede481dc88bedaa44f151eaaaab061c340b20da7deef195003278ec95', 'octets': 17287324} xml={'sha256': 'ddeab470eef12a514ffbf944470d5c6cce534d4d3fd167f6e03d21bb69e75336', 'octets': 6532
- OK `contre_moteur_absent_refus_nomme` echec motif=moteur_midi_absent:timidity+fluidsynth aucun_wav=True
- OK `contre_palier_depasse_refus_nomme` {"status": "refused_over_symbolic_limit", "motif": "symbolic_refused_over_limit: plan de 128 créneaux > 120 créneaux budgétés", "slots": 128, "max_slots": 120, "refus_nommes": true}
- OK `contre_genre_sans_profil_refus_nomme` {"refuse": true, "motif": "PlanRejected: style non identifiable : genre_r52 : 'pop' sans profil validé r52 — « style non identifiable » : genres routables ['samba_bossa', 'jazz_blues', 'rock_funk', 'moderne_film_voix', 'classique_personnel'] seulement (pop sans témoin MIDI, swing perçu sans preuve e

## Limites restantes nommées

- Formes déclarées aux plans (`genre_body_template`), jamais détectées dans une œuvre ; aucun WAV de synthèse numpy présenté comme conversion MIDI : backend imposé `midi-reel`, sha256 d'entrée du mix = MIDI committé.
- Profil classique borné n=1 : le routage est une reconnaissance validée mesurée (absence canal 9 + pulse), pas une preuve de style classique (décision `profil_borne_style_stylistique_sans_preuve`).
- Reprise du thème 1 mesurée au MIDI (fraction de notes violon égales position pour position, seuil publié) : le générateur ne rejoue pas les deux premiers créneaux à l'identique d'octave — aucune identité d'octave revendiquée au-delà de la mesure publiée.
- Menuet, thème-variations et nocturne non promus nommément : seul le gabarit sonate est instancié sous gouvernance r52.
- Stems régénérables : seuls leurs hashes/statuts au run sont publiés au run-report ; les fichiers committés sont plan, MIDI, MusicXML et mix.

Conclusion : `PASS (échecs nommés : [])`. JSON machine : `run-report.json`.
