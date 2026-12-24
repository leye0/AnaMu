# Grille des 50 analyses LLM aveugles — affirmations classées et capacités

Extraction reproductible du 23 décembre 2026 (`analysis/validation/grille_affirmations50.py`, sortie `corpus/pop/genre/grille-affirmations-50.json`).
Chaque bullet daté d’une analyse Gemini est classé en famille, puis
rattaché au concept de `concepts.json` qui le motive (cours cités) et
à la capacité du moteur pour ce concept : **scope lecture** (détecteur
en lecture rapide), **tronqué** (détecteur présent mais branche
désactivée en lecture), **complet seulement** (détecteur hors scope
lecture), **sans détecteur** (concept documenté seulement).
Aucun taux de réussite : c’est une cartographie de couverture.

- Fichiers : 49/50 · affirmations extraites : 2536
- Par capacité : complet_seulement 836, sans_detecteur 150, scope_lecture 1550
- Par famille : cadence_fonction 4, dynamique_texture_climax 151, harmonie_accords_progression 254, identification_tempo_metre 213, identification_tonalite_mode 91, melodie_contour_registre 305, orchestration_timbres 475, paroles_voix 41, rythme_groove_batterie 208, structure_sections 685, synthese_certitude 109

## identification_tempo_metre — 213 affirmations

- **rhythm.notated_grid** (Métrique et tempo encodés) — capacité scope_lecture, détecteurs ['notated_timing']
  - cours : docs/courses/berklee/CM-320.md § Apprentissage : Mètre impair 5/8, groupes 3+2 et polyrythmie linéaire
  - cours : docs/courses/berklee-online/OCMUS-105.md § Apprentissage 2 — le métronome ne doit pas être pris pour le premier temps de la musique

## identification_tonalite_mode — 91 affirmations

- **harmony.modal_bass_center** (Collections diatoniques et rotations modales sous appui grave récurrent) — capacité scope_lecture, détecteurs ['tonal_context']
  - cours : docs/courses/berklee/HR-214.md § Apprentissage 2 — Centre modal ré dorien et pédale
  - cours : docs/courses/berklee/HR-214.md § Q2 — Centre ré dorien : comparer collection et centre auditif
- **harmony.tonal_installation_evidence** (Installation tonale et charnières candidates entre régions) — capacité scope_lecture, détecteurs ['tonal_context']
  - cours : docs/raw-batches/2026-11-11-udem-beaudet-tonal-analysis-primary-model.md § 11 axes d'analyse réels et leurs pages
  - cours : docs/raw-batches/2026-11-11-udem-beaudet-tonal-analysis-primary-model.md § Contenu conceptuel effectivement expliqué
- **harmony.modulation** (Changement de centre et confirmation) — capacité scope_lecture, détecteurs ['tonal_continuation']
  - cours : docs/courses/mcgill/MUSP-240.md § Apprentissage 1 — Modulation vers une tonalité voisine avec accord appliqué
  - cours : docs/courses/udem/MTE-2316.md § Apprentissage 3 — Centres tonals et blocs d'accords
- **harmony.tonicization** (Tonicisation et dominante appliquée) — capacité scope_lecture, détecteurs ['tonal_continuation']
  - cours : docs/courses/udem/MTE-1221.md § Apprentissage attesté : Dominante secondaire et tonicisation
  - cours : docs/courses/mcgill/MUTH-151.md § Apprentissage 2 — Dominante secondaire V/V

## structure_sections — 685 affirmations

- **form.independent_returns** (Retours distincts de collection et de dessin d'attaques) — capacité complet_seulement, détecteurs ['formal_context']
  - cours : docs/courses/berklee-online/OCOMP-367.md § Témoin AnaMu — faire revenir la collection avant le motif
  - cours : docs/courses/berklee-online/OCOMP-367.md § Q3 — Forme mosaïque / moment : tester une autre fonction que préparation→résolution
- **motif.exact_recurrence** (Récurrence exacte d'événements) — capacité complet_seulement, détecteurs ['exact_recurrence', 'maximal_recurrence_context']
  - cours : docs/courses/berklee-online/OCOMP-485.md § Q1 — Processus répétitif : distinguer répétition stable et transformation avec règle
  - cours : docs/courses/berklee/CP-215.md § Apprentissage 2 — Comparer sujet et contre-sujet candidats
- **form.phrase_hierarchy** (Phrasé et niveaux de forme) — capacité sans_detecteur, détecteurs []
  - cours : docs/courses/mcgill/MUTH-251.md § Apprentissage 3 — Échelles de forme et hiérarchie harmonique
  - cours : docs/courses/berklee-online/OCOMP-367.md § Q3 — Forme mosaïque / moment : tester une autre fonction que préparation→résolution

## melodie_contour_registre — 305 affirmations

- **motif.autonomous_families** (Découverte sans modèle et hiérarchie d'étendues motiviques) — capacité scope_lecture, détecteurs ['motif_family_context']
  - cours : docs/courses/mcgill/MUCO-242.md § Q2 — Économie des moyens : matériau commun, fonctions contrastées
  - cours : docs/courses/mcgill/MUTH-304.md § Améliorer la récupération — chercher aussi à l'intérieur du sujet
- **motif.contour_families** (Familles de contours mélodiques vérifiées aux appuis) — capacité detecteur_tronque_en_lecture, détecteurs ['motif_family_context']
  - cours : docs/courses/mcgill/MUTH-304.md § Q1 — Réponse réelle ou tonale : comparer les relations du sujet, pas seulement son contour
  - cours : docs/courses/mcgill/MUCO-242.md § Q2 — Économie des moyens : matériau commun, fonctions contrastées
- **pitch.support_attacks** (Appuis de hauteur selon les attaques et le registre) — capacité complet_seulement, détecteurs ['pitch_collection_context']
  - cours : docs/courses/mcgill/MUTH-350.md § Cas comparatif sur partition — collection, appui et axe dans *Voiles* (13 novembre 2026)
  - cours : docs/courses/berklee-online/OCOMP-367.md § Q2 — Collection de hauteurs → mélodie : distinguer règle de génération et force des notes
- **orchestration.register** (Registre encodé et tessiture jouable) — capacité sans_detecteur, détecteurs []
  - cours : docs/courses/berklee/CM-231.md § Apprentissage : Tessitures instrumentales et phrasé noté

## harmonie_accords_progression — 254 affirmations

- **harmony.sonority** (Sonorité en classes de hauteurs) — capacité scope_lecture, détecteurs ['sonority_candidates']
  - cours : docs/courses/mcgill/MUTH-251.md § Q1 — Symétrie de l'accord et fonction dans la phrase : deux niveaux distincts
  - cours : docs/courses/berklee-online/OCOMP-367.md § Q1 — Une suite de sonorités n'implique pas une progression fonctionnelle
- **harmony.lowest_pitch** (Position grave observée et renversement candidat) — capacité scope_lecture, détecteurs ['sonority_candidates']
  - cours : docs/courses/berklee/CM-211.md § Q2 — Basse chiffrée : lire le rapport aux intervalles, pas le nom d'accord seul
- **harmony.root_motion_chain** (Chaînes de fondamentales et déplacements parallèles) — capacité scope_lecture, détecteurs ['tonal_continuation']
  - cours : docs/courses/mcgill/MUTH-151.md § Q2 — Séquence, chromatisme et modulation : quand un mouvement local prépare un nouveau centre
  - cours : docs/courses/berklee/HR-212.md § Q3 — Accords composites et structures constantes : diagnostiquer leurs ingrédients
- **form.harmonic_reduction_metric** (Réduction harmonique métrique sur événements MIDI) — capacité scope_lecture, détecteurs ['tonal_continuation']
  - cours : docs/courses/mcgill/MUTH-528.md § Q1 — Surface et niveaux de structure : ne pas confondre durée et importance
  - cours : docs/courses/mcgill/MUTH-528.md § Q2 — Cadence locale et prolongation globale : attentes à plusieurs échelles

## cadence_fonction — 4 affirmations

- **harmony.cadence** (Cadence et clôture de phrase) — capacité sans_detecteur, détecteurs []
  - cours : docs/courses/mcgill/MUTH-150.md § Apprentissage 2 — Septième de dominante et cadence
  - cours : docs/courses/berklee/CM-211.md § Q1 — Inférer une fonction harmonique à l'échelle de la phrase
- **harmony.function** (Fonction harmonique contextuelle) — capacité sans_detecteur, détecteurs []
  - cours : docs/courses/berklee/CM-211.md § Q1 — Inférer une fonction harmonique à l'échelle de la phrase
  - cours : docs/courses/mcgill/MUTH-251.md § Q1 — Symétrie de l'accord et fonction dans la phrase : deux niveaux distincts
- **harmony.cadential_arrival_shape** (Configuration d'arrivée et indices de clôture) — capacité scope_lecture, détecteurs ['cadential_context']
  - cours : docs/courses/mcgill/MUTH-150.md § Q2 — Force cadentielle : distinguer repos, demi-cadence et cadence authentique
  - cours : docs/courses/berklee-online/OLART-234.md § Cas et MIDI — résoudre le chant ne suffit pas à conclure (13 novembre 2026)
- **harmony.dominant_continuation** (Destination et continuation d'une dominante candidate) — capacité scope_lecture, détecteurs ['tonal_continuation']
  - cours : docs/courses/berklee/CM-212.md § Une dominante appliquée n'est pas encore un changement de tonalité — 17 novembre 2026
  - cours : docs/courses/berklee/HR-212.md § Tromper une résolution n'est pas abolir la fonction dominante — 17 novembre 2026

## rythme_groove_batterie — 208 affirmations

- **rhythm.subdivision_alternatives** (Subdivisions concurrentes et rapports de paires ancrées) — capacité scope_lecture, détecteurs ['rhythmic_context']
  - cours : docs/courses/berklee-online/OPERC-160.md § Témoin OP-3 — trois rapports de croches, sans imposer un « ratio de swing correct »
  - cours : docs/courses/berklee-online/OMPRD-386.md § Apprentissage A — quantification n'est pas microtiming : quatre traitements distincts
- **rhythm.interlayer_timing** (Placement relatif, déplacements différentiels et retours temporels) — capacité scope_lecture, détecteurs ['rhythmic_context']
  - cours : docs/courses/berklee-online/OMPRD-386.md § Apprentissage B — le groove comme rôles complémentaires de la section rythmique
  - cours : docs/courses/berklee-online/OMPRD-386.md § P-6 — retarder la caisse claire, puis revenir exactement au point de départ
- **rhythm.metric_hierarchy** (Hiérarchies métriques concurrentes et déplacements conditionnels) — capacité detecteur_tronque_en_lecture, détecteurs ['rhythmic_context']
  - cours : docs/courses/berklee-online/OCMUS-105.md § Leçons attestées, deux chemins parallèles : pulsation corporelle puis notation
  - cours : docs/courses/berklee-online/OCMUS-105.md § Contrôle C-1 — mêmes six croches, deux organisations du temps : 6/8 / 3/4
- **percussion.attack_layout** (Distribution temporelle des frappes de percussion) — capacité complet_seulement, détecteurs ['percussion_context']
  - cours : docs/courses/berklee/CM-343.md § O1 — hocket-like : huit instants répartis contre quatre instants doublés
  - cours : docs/courses/berklee/CM-343.md § Première pièce justificative : le clavier de percussion GM1 n'est pas un clavier de hauteurs
- **style.backbeat_rock** (Backbeat rock mesuré (caisse claire GM38 sur temps 2 et 4)) — capacité detecteur_tronque_en_lecture, détecteurs ['rhythmic_context']
  - cours : docs/courses/berklee-online/OPERC-160.md § Témoin OP-3 — trois rapports de croches, sans imposer un « ratio de swing correct »
  - cours : docs/courses/berklee-online/OMPRD-386.md § Apprentissage A — quantification n'est pas microtiming : quatre traitements distincts
- **style.swing_nominal_inegal** (Swing nominal inégal mesuré (ratio de paires ancrées ≥1,5)) — capacité detecteur_tronque_en_lecture, détecteurs ['rhythmic_context']
  - cours : docs/courses/berklee-online/OPERC-160.md § Témoin OP-3 — trois rapports de croches, sans imposer un « ratio de swing correct »
  - cours : docs/courses/berklee-online/OMPRD-386.md § Apprentissage A — quantification n'est pas microtiming : quatre traitements distincts

## orchestration_timbres — 475 affirmations

- **orchestration.local_roles** (Rôles locaux et orchestration) — capacité sans_detecteur, détecteurs []
  - cours : docs/courses/mcgill/MUCO-360.md § Apprentissage traité : Répartir un thème, ses harmonies et la basse par registres orchestraux
  - cours : docs/courses/berklee/CM-343.md § Apprentissage 1 — Distribuer des frappes dans une partie multi-percussion
- **sound.velocity** (Vélocité encodée et dynamique) — capacité scope_lecture, détecteurs ['velocity_commands']
  - cours : docs/courses/berklee-online/OPERC-160.md § Apprentissage A — ghost notes comme hiérarchie dynamique, pas nouveau coup de grosse caisse
  - cours : docs/courses/mcgill/MUCO-360.md § Q2 — Crescendo par nuances et par accumulation
- **sound.sustain** (Pédale, tenue et résonance) — capacité scope_lecture, détecteurs ['sustain_commands']
  - cours : docs/courses/berklee/CM-343.md § Apprentissage 2 — Distinguer l'écriture MIDI et la notation/jouabilité réelles
  - cours : docs/courses/udem/MUS-3322X.md § Apprentissage 1 — Résonances de l'instrument et de la voix

## dynamique_texture_climax — 151 affirmations

- **orchestration.active_texture_density** (Densité temporelle des couches, notes et classes de hauteurs) — capacité complet_seulement, détecteurs ['orchestral_texture_context']
  - cours : docs/courses/berklee/CM-441.md § Apprentissage 2 — Couches orchestrales et équilibre
  - cours : docs/courses/berklee/AR-331.md § Q1 — De la section réduite au tutti : qualifier la densité avec prudence

## paroles_voix — 41 affirmations

- **vocal.text_alignment** (Paroles et alignement vocal) — capacité sans_detecteur, détecteurs []
  - cours : docs/COURSE_ANALYSIS_TEMPLATE.md
  - cours : docs/courses/berklee/CM-343.md § Apprentissage 2 — Distinguer l'écriture MIDI et la notation/jouabilité réelles

## synthese_certitude — 109 affirmations

- (aucun concept : jugement/certitude, layer humain uniquement)

## Affirmations (échantillon relu : a19, structure + harmonie)

- [a19.md §structure] (structure_sections, capacité complet_seulement) **00:00 – 00:20 | Intro A (Atmosphérique)** : Bruitages de ressac/vent GM et flûte/bois synthétique solo exposant un motif mélancolique libre de pulsation marquée. Densité très faible.
  ↳ form.independent_returns — docs/courses/berklee-online/OCOMP-367.md § Témoin AnaMu — faire revenir la collection avant le motif
- [a19.md §structure] (structure_sections, capacité complet_seulement) **00:20 – 00:31 | Intro B (Synthétique)** : Entrée d'arpèges synthétiques rapides et kick sur les temps ; montée progressive et arrêt bref (break basse/batterie à 00:30).
  ↳ form.independent_returns — docs/courses/berklee-online/OCOMP-367.md § Témoin AnaMu — faire revenir la collection avant le motif
- [a19.md §structure] (structure_sections, capacité complet_seulement) **00:31 – 00:41 | Intro C / Thème instrumental** : Tutti rythmique (batterie rock/pop, basse, accords synthé) portant un thème de flûte/lead aigu. Densité forte.
  ↳ form.independent_returns — docs/courses/berklee-online/OCOMP-367.md § Témoin AnaMu — faire revenir la collection avant le motif
- [a19.md §structure] (structure_sections, capacité complet_seulement) **00:41 – 01:00 | Couplet 1** : Densité moyenne. Le chant MIDI est confié à un timbre d'anche grave/médium (type saxophone ténor/alto GM) sur basse syncopée, batterie stable et accords brefs de synthé
  ↳ form.independent_returns — docs/courses/berklee-online/OCOMP-367.md § Témoin AnaMu — faire revenir la collection avant le motif
- [a19.md §structure] (structure_sections, capacité complet_seulement) **01:00 – 01:10 | Pré-refrain 1** : Changement de texture : entrée de chœurs synthétiques ("Voice Oohs/Choir Aahs") et arpège cristallin ; mélodie plus tendue et répétitive menant à un break court (01
  ↳ form.independent_returns — docs/courses/berklee-online/OCOMP-367.md § Témoin AnaMu — faire revenir la collection avant le motif
- [a19.md §structure] (structure_sections, capacité complet_seulement) **01:10 – 01:49 | Refrain 1 (double)** : Explosion de densité (nappes larges, cymbales ouvertes/ride, basse active, contre-chants synthé aigus). Deux cycles complets de 8+8 mesures.
  ↳ form.independent_returns — docs/courses/berklee-online/OCOMP-367.md § Témoin AnaMu — faire revenir la collection avant le motif
- [a19.md §structure] (structure_sections, capacité complet_seulement) **01:49 – 01:58 | Post-refrain / Transition** : Chute brutale de densité ; motif de flûte synthétique sur pulsation allégée (rimshot/claps), relancé par un appel du lead saxophone (01:57).
  ↳ form.independent_returns — docs/courses/berklee-online/OCOMP-367.md § Témoin AnaMu — faire revenir la collection avant le motif
- [a19.md §structure] (structure_sections, capacité complet_seulement) **01:58 – 02:18 | Couplet 2** : Retour de l'arrangement et du registre médium du Couplet 1.
  ↳ form.independent_returns — docs/courses/berklee-online/OCOMP-367.md § Témoin AnaMu — faire revenir la collection avant le motif
- [a19.md §structure] (structure_sections, capacité complet_seulement) **02:18 – 02:27 | Pré-refrain 2** : Identique au Pré-refrain 1 dans sa montée et sa coupure finale (02:26–02:27).
  ↳ form.independent_returns — docs/courses/berklee-online/OCOMP-367.md § Témoin AnaMu — faire revenir la collection avant le motif
- [a19.md §structure] (structure_sections, capacité complet_seulement) **02:27 – 03:07 | Refrain 2 (double)** : Retour du plein tutti du refrain sur deux cycles complets.
  ↳ form.independent_returns — docs/courses/berklee-online/OCOMP-367.md § Témoin AnaMu — faire revenir la collection avant le motif
- [a19.md §structure] (structure_sections, capacité complet_seulement) **03:07 – 03:46 | Pont / Section contrastante multi-phases** :
  ↳ form.independent_returns — docs/courses/berklee-online/OCOMP-367.md § Témoin AnaMu — faire revenir la collection avant le motif
- [a19.md §structure] (structure_sections, capacité complet_seulement) *03:07–03:15* : Rupture sèche ; guitare nylon GM/clavecin synthétique et claquements de doigts/percussions légères.
  ↳ form.independent_returns — docs/courses/berklee-online/OCOMP-367.md § Témoin AnaMu — faire revenir la collection avant le motif

## Trous prioritaires (familles dominantes sans capacité lecture)

- structure_sections : 685 affirmations, capacités ['complet_seulement', 'sans_detecteur']
- orchestration_timbres : 475 affirmations, capacités ['sans_detecteur', 'scope_lecture']
- melodie_contour_registre : 305 affirmations, capacités ['complet_seulement', 'detecteur_tronque_en_lecture', 'sans_detecteur', 'scope_lecture']
- harmonie_accords_progression : 254 affirmations, capacités ['scope_lecture']
- identification_tempo_metre : 213 affirmations, capacités ['scope_lecture']
- rythme_groove_batterie : 208 affirmations, capacités ['complet_seulement', 'detecteur_tronque_en_lecture', 'scope_lecture']
- dynamique_texture_climax : 151 affirmations, capacités ['complet_seulement']
- synthese_certitude : 109 affirmations, capacités ['aucun concept']
- identification_tonalite_mode : 91 affirmations, capacités ['scope_lecture']
- paroles_voix : 41 affirmations, capacités ['sans_detecteur']
- cadence_fonction : 4 affirmations, capacités ['sans_detecteur', 'scope_lecture']
