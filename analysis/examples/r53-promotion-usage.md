# r53 — Promotion par l'usage et clôture : fragment exact + mesure relue + unité, décisions nommées

Clôture documentaire du chantier 53 (22 décembre 2026). Cette page ne crée
aucune pièce et ne rejoue aucun run musical : elle confronte chaque pattern
instancié dans la pièce committée `analysis/examples/r53-piece-alternative/`
(MIDI type 1 `piece-alternative.mid`, sha `d5f4c0cc…`, `mix.wav` sha
`316a1fe8…` concordant) aux trois preuves exigées — fragment source exact
(chemin + heading), mesure relue dans la pièce committée (positions, hauteurs,
touches, silences publiés au run-report et revérifiés par la porte r53 depuis
les octets), unité de vocabulaire d'accueil — puis nomme une décision technique
précise pour chaque concept attesté non instanciable.

## Condition d'écoute — aucun verdict r53 enregistré, pièce non promue à l'écoute

La campagne r53 committée dit explicitement : « Écoute humaine : non consignée
ici (panneau devagent, tâche distincte) » (`campagne.md`, §Limites). Aucun
fichier de verdict/panneau r53 n'existe dans le dépôt à cette clôture : aucun
verdict « groove identifiable / basse gouvernante audible / rôles alternés
audibles / subtilités retrouvées / structure moderne reconnue » n'est
enregistré.

Conséquence obligatoire de la spec (« aucune promotion avant verdict »,
« sans jamais déclarer terminée une pièce non reconnue au panneau ») :

- **La pièce est « instanciée mesurée — promotion suspendue (verdict d'écoute
  absent) »**, jamais « composée/prouvée à l'écoute », jamais terminée au sens
  de l'acceptation G26. Le mot « promu » du run-report
  (`promotion: {promu: True, statut_piece: proposed}`) désigne ici uniquement
  le seuil machine (critique ok + gates vertes + mix sha = MIDI committé,
  porte r53 verte) ; il est **rabbaissé en « instancié mesuré — non promu à
  l'écoute »** tant que le panneau devagent n'a pas enregistré son verdict
  rattaché au sha du WAV committé. Silence ≠ approbation.
- Chaque ligne du §1 est donc classée « instancié mesuré — promotion suspendue »
  lorsque fragment, mesure et unité tiennent ; à défaut, décision nommée (§3).
  Aucune ligne n'est « prouvée à l'écoute ».
- Passe audio bornée (pas un verdict) : sur `mix.wav` committé (48,25 s,
  RMS 0,05931, tempo MIDI 120 BPM), enveloppe d'énergie 30 ms / pas 10 ms, les
  324 onsets MIDI distincts donnent une force moyenne 0,05888 contre 0,04766
  au contrôle décalé de +0,37 s (ratio 1,24) : les attaques publiées sont
  présentes dans le rendu, modestement au-dessus du contrôle en texture dense.
  Cela ne juge ni le groove perçu, ni la gouvernance audible de la basse, ni
  l'identifiabilité des rôles ou de la structure — seul le panneau humain le
  peut.

## 1. Patterns instanciés — fragment exact, mesure relue, unité d'accueil

Mesures relues : chiffres publiés au run-report committé
(`relecture`, `metrics_committed`) et revérifiés par
`analysis/validation/r53_contenu_guard.py` depuis les octets MIDI committés.
Unités : unités/concepts de vocabulaire cités au plan de la pièce committée
(`bass_gouvernante_r53.plan.sources`, `drum_patterns.r53_sources`,
`subtilites_ecrites_r53.plan.sources`, `voix_guitares_roles_r53.plan.sources`)
ou unités prouvées du registre (`analysis/knowledge/composition_vocabulary.json`).

### Basse gouvernante (composée en premier, publiée par mesure, 24/24 mesures concordantes)

| Pattern | Fragment exact (chemin — heading) | Mesure relue dans la pièce committée | Unité d'accueil |
|---|---|---|---|
| basse `pulse` racine-octave pontée (S1 intro, S6 outro) | `docs/courses/berklee-online/OLART-234.md` — « Le bourdon ne fixe pas l’harmonie — Brahms sur un thème de Haendel » | S1-1 pitches [40, 52, 40, 45] concordants, transition anticipation vers iv (racine 45) ; S6-4 [52, 52, 52, 52] fin de pièce ; 24/24 mesures concordant plan/MIDI (`basse_concordant_midi=True`) | `harmony.persistent_bass_support` (concept cité au plan `bass_gouvernante_r53`) |
| basse `walking` marche racine-tierce-quinte-approche (S2 couplet, S5 solo) | `docs/courses/berklee-online/OLART-234.md` — « Le bourdon ne fixe pas l’harmonie — Brahms sur un thème de Haendel » | S2-1 [40, 43, 47, 52] approche +3 vers III (racine 55) ; S2-2 [55, 50, 47, 47] approche +1 ; S5-1..S5-4 marches de 3 notes en 6/8, toutes concordantes | `r51_walking_bass_comping` (unité prouvée) + `style.walking_bass_ligne` |
| basse `ostinato_riff` racine-octave pontée (S3 refrain) | `docs/courses/berklee/CM-343.md` — « O1 — hocket-like : huit instants répartis contre quatre instants doublés » | S3-1 [48×8], S3-2 [45×8], S3-3 [40, 52 alternés ×8], S3-4 [54×8] ; changement confirmé racine suivante à chaque mesure | `r51_rock_riff_basse_pontee` (unité prouvée) + `style.riff_rock_basse_pontee` |
| basse `pedale` tenue réattaquée par temps (S4 bridge) | `docs/courses/berklee/HR-214.md` — « Apprentissage 2 — Centre modal ré dorien et pédale » | S4-1..S4-4 [40, 40, 40] sous i/iv/i/ii° (hauteur étrangère à l'accord courant assumée et nommée au plan) ; transition `pedale` publiée par mesure | `centre_modal_appui_grave` (unité prouvée) + `harmony.modal_bass_center` |

Registre écrit de la basse : [33, 55] publié au plan ; aucune mesure sans basse
(aucun silence de basse écrit dans cette pièce — le silence écrit relève de la
voix/guitares, §rôles). Ligne SATB renommée basse : échec nommé de la porte
(concordance par mesure exigée sur `double_bass_1` programme 43).

### Batterie complète canal 9 (11 touches GM distinctes, patterns par section publiés)

| Pattern | Fragment exact (chemin — heading) | Mesure relue dans la pièce committée | Unité d'accueil |
|---|---|---|---|
| kick 36 + snare backbeat 38 + crash 49 aux articulations | `docs/courses/berklee-online/OMPRD-386.md` — « Basse et grosse caisse » | kick tick 12 (S1, microtiming +12), backbeat tick 492/1452 (S1), crash tick 0 (S1) et 7680 (S2) ; 56 kick, 52 backbeats relus `relu_midi=True` ; kick présent dans 24/24 mesures (ratio 1,0 ≥ seuil 0,80) | `r52_backbeat_kit_rock_mesure` (unité prouvée) + `percussion.attack_layout` |
| ghost notes snare 38 (hiérarchie dynamique, jamais confondues avec le hi-hat) | `docs/courses/berklee-online/OPERC-160.md` — « Apprentissage A — ghost notes comme hiérarchie dynamique, pas nouveau coup de grosse caisse » | 28 `ghost_snare` touch 38 relues (ex. tick 8400 S2), distinctes des 52 backbeats accentués et des touches hi-hat 42/46 | `percussion.attack_layout` (concept des `r53_sources` batterie) |
| hi-hat fermé 42 / ouvert 46 en patterns distincts | `docs/courses/berklee-online/OPERC-160.md` — « Apprentissage A — ghost notes comme hiérarchie dynamique, pas nouveau coup de grosse caisse » | 160 fermés 42 (tick 0, 240, …) et 32 ouverts 46 (tick 1680, 3600, …) relus ; touche 42 jamais seule (11 touches au total) | `r52_backbeat_kit_rock_mesure` |
| fills de toms 41-50 aux transitions + ride 51 au bridge | `docs/courses/berklee-online/OMPRD-386.md` — « Apprentissage A — quantification n'est pas microtiming : quatre traitements distincts » | 20 `fill_toms_transition` relus (ex. S1 tick 6720/6960, dernière mesure avant S2) ; fill couplet→refrain touches [41, 42, 46, 47, 48, 50] `rupture_fill_relu_midi=True` ; ride 51 tick 23760 (S4) ; touches complètes [36, 38, 41, 42, 46, 47, 48, 49, 50, 51, 52] canal 9 | `r51_rock_batterie_complete` (unité prouvée) |

Patterns batterie par section publiés : S1 `rock_intro` (49 hits), S2
`rock_couplet` (65), S3 `rock_refrain` (65), S4 `rock_bridge` (69), S5
`rock_refrain` (65), S6 `rock_intro` (45). Microtiming écrit : layback +12
ticks sur kick (56) et backbeat (52), relu en ticks PPQ 480 — jamais un
microtiming perçu (D4).

### Voix + 2 guitares à rôles alternés, tacet vérifié, solo écrit

| Pattern | Fragment exact (chemin — heading) | Mesure relue dans la pièce committée | Unité d'accueil |
|---|---|---|---|
| voix lead chantable alignée (guide GM : syllabes 1-à-1, respirations écrites) | `docs/courses/berklee/CM-355.md` — « Q1 — Alignement syllabe, accent linguistique et accent musical » et « Q2 — Tessiture, passages difficiles et respiration d'une voix entraînée » | voix lead S1/S2/S4/S6, accompagnement S3, tacet S5 (0 événement relu) ; 36 respirations `notes_dans_fenetre=0` vérifiées sur la fenêtre exacte du plan ; tessiture relue par mesure au run-report | `vocal.text_alignment` + `voice.writing_tessitura_and_breath` (concepts du plan) |
| guitare rythmique : accompagnement, riff, power chords/étouffements écrits | `docs/courses/berklee/CM-225.md` — « Apprentissage 1 — Voicings idiomatiques à la guitare » et « Apprentissage 2 — Arpèges, superpositions et continuité musicale » | riff S3 [48, 60 alternés] etc. sur `guitar_1` canal distinct de `guitar_2` ; accompagnement S1/S2/S4/S6 ; tacet S5 (0 événement) ; recouvrement guitares 0/24 mesures identiques (ratio 0,0 < 0,80) | `guitar.idiomatic_voicings` + `motif.exact_recurrence` |
| guitare lead/texture + solo écrit 4 mesures (S5) | `docs/courses/berklee/CM-225.md` — « Q3 — Interaction de l'instrument et d'une autre voix : climax par complémentarité, pas doublure » ; `docs/courses/berklee/MHIS-322.md` — « La guitare ne donne pas toujours la barre » | S5 : guitare_lead seule (18 événements), voix et guitare rythmique tacet vérifiés par zéro événement relu, solo 4 mesures [S5-1..S5-4], transformations motif/répétition/fragmentation/augmentation publiées ; texture S2/S4/S6, tacet S1/S3 | `orchestration.reciprocal_exchange` + rôles écrits du plan (`roles_voix_guitares`) |
| alternance des rôles par section (porte voix/riff/solo publiée) | `docs/courses/berklee-online/OPIAN-300.md` — « Entendre deux couches dans une même guitare » | S1 porte voix, S3 porte riff guitare rythmique, S5 porte guitare solo ; densités par partie publiées par section (S5 : voix 0, g1 0, g2 18, basse 12, batterie 65) | `orchestration.reciprocal_exchange` |

Vélocités différenciées relues (min/médiane/max, écart-type > 0 partout) :
basse 84/93/106 (σ 6,8457), batterie 30/70/110 (σ 20,2064), guitare 1
70/81/88 (σ 5,0331), voix 83/91/95 (σ 3,6293), guitare 2 87/98/102 (σ 4,1552)
— le contre-modèle r52 (64 uniforme, σ 0) est rejeté par la porte.

### Subtilités écrites aux positions exactes

| Pattern | Fragment exact (chemin — heading) | Mesure relue dans la pièce committée | Unité d'accueil |
|---|---|---|---|
| notes étrangères contrôlées : passage, voisine, anticipation, échappée, appoggiature (5 types ≥ 3) | `docs/courses/berklee-online/OCOMP-250.md` — « Q1 — Préparation d'une dissonance : suivre la voix avant et après l'accord » | passage voix pitch 66 @tick 240 ; voisine guitare_lead 66 @tick 7920 ; anticipation voix 69 @tick 1200 ; échappée guitare_lead 78 @tick 8640 ; appoggiature voix 62 @tick 2400 — toutes `relu_midi=True` au tick/pitch publiés | `r49_contrepoint_ornements_frontieres` (unité prouvée) + `voices.ornament` |
| suspensions préparées→résolues par paires de voix (≥2) | `docs/courses/berklee-online/OCOMP-250.md` — « Retard et appoggiature sur une même dissonance » | suspension_1 : préparation pitch 81 (S4-2), dissonance 81 (S4-3, tenue), résolution 79 (-2) ; suspension_2 : 67 préparée (S4-3), dissonance 67 (S4-4), résolution 66 (-1) ; paire [guitare_lead, voix], `tenue_depuis_preparation=True` | `r49_suspensions_retards` (unité prouvée) + `voices.suspension` |
| silences écrits vérifiés par absence (fenêtre exacte du plan) | `docs/courses/berklee-online/OCOMP-250.md` — « Q1 — Préparation d'une dissonance : suivre la voix avant et après l'accord » | 36 silences voix vérifiés `notes_dans_fenetre=0` sur la fenêtre start/end du plan (respirations S1..S4 relues indépendamment par la porte) + tacets guitares/voix S5 ci-dessus | `r49_contrepoint_ornements_frontieres` |

### Forme chanson alternative et métriques changeantes

| Pattern | Fragment exact (chemin — heading) | Mesure relue dans la pièce committée | Unité d'accueil |
|---|---|---|---|
| structure intro/couplet/refrain/bridge/solo/outro + ruptures (fill, métrique) | `docs/courses/berklee/MHIS-322.md` — « Apprentissage attesté : History of Rock Music » | sections nommées [intro, couplet, refrain, bridge, solo, outro] ; rupture fill S2→S3 relue, ruptures métriques S3→S4/S4→S5/S5→S6 relues ; gabarit déclaré au plan (`structure_alternative`), jamais détecté promu | `r51_structure_chanson` (unité prouvée) + gabarit du plan |
| métriques changeantes 4/4 → 3/4 → 6/8 → 4/4 | `analysis/examples/r53-piece-alternative/campagne.md` — « Structure alternative publiée au plan » | signatures MIDI relues aux octets : S1-S3 4/4, S4 3/4 (tick 23040), S5 6/8 (tick 28800), S6 4/4 (tick 34560) ; densités par mesure 35,25 / 43,75 / 36,25 / 41,25 / 23,75 / 38,75 publiées | unité métrique du plan (`metriques_plan` relu) |

Commande unique chronométrée publiée : total 6,292 s (worker 6,132 s) ;
symbolique 1,104 s / budget 5 s, critique 0,18 s / 30 s, audio 4,128 s / 20 s,
conversions Timidity ≤ 1,233 s chacune / 20 s ; aucun dépassement nommé,
aucune relance manuelle. (Temps publié au run-report ; ce n'est pas une preuve
d'écoute.)

## 2. Mesures anti-recyclage publiées (porte r53, 20 suites r46-r52 comparées)

Source : `relecture.anti_recyclage` du run-report committé, revérifiée par la
porte r53 depuis les octets contre **20 suites publiées des pièces r46-r52**
(r46 : 3 plans `flat_chord_labels` ; r48 : 2 plans ; r49 : pièce moderne et
r50 : 2 genres en `chord_labels` concaténés ; r51/r52 : 12 suites de
run-reports), avec garde de complétude `SUITE_ANTERIEURE_MANQUANTE`.

- Suite de degrés de la pièce (24) : i, iv, i, V, i, III, VI, ii°, VI, iv, i,
  ii°, i, iv, i, ii°, i, III, VI, ii°, VI, ii°, V, i — concordante avec
  `harmonic_trajectory.flat_chord_labels` du plan committé.
- Partage max relu : **0,6786** avec r52 moderne-film-voix/pièce `film`
  (seuil dur 0,80 ; aucun `RECYCLAGE_SUITE`). Deuxième : 0,0909. Détail par
  pièce publié au run-report et recalculé par la porte (divergence publiée =
  rouge `PARTAGES_ANTI_RECYCLAGE_DIVERGENTS_PUBLIES`).
- `generic_unproven` : **0,0** du corps (0/24 slots, par section 0,0 partout ;
  seuil dur 0,25). Accords distincts : 6 (III, V, VI, i, ii°, iv).
- Événements par partie : basse 104, batterie 358, guitare 1 240, guitare 2 70,
  voix 104 ; 324 onsets distincts ; patterns distincts par instrument publiés
  (6 sections basse/batterie/g1/voix, 5 g2).
- Commande unique : voir §1 (6,292 s publiés, budgets r42-r46 non desserrés).

Ces mesures prouvent l'absence de recyclage de suite et de remplissage
générique dans la pièce committée ; elles ne prouvent pas l'identifiabilité à
l'écoute (D1).

## 3. Décisions nommées — concepts attestés non instanciables

| Décision | Concepts concernés | Motif technique précis |
|---|---|---|
| D1 `ecoute_humaine_absente_promotion_suspendue` | promotion à l'écoute de la pièce entière (groove identifiable, basse gouvernante audible, rôles alternés audibles, subtilités retrouvées, structure moderne reconnue) | Aucun verdict du panneau devagent n'est enregistré au dépôt pour cette pièce (campagne : « Écoute humaine : non consignée ici »). Fragment+mesure+unité sont nécessaires mais pas suffisantes : la promotion à l'écoute attend le jugement humain seul, rattaché au sha du WAV committé (`316a1fe8…`). Silence ≠ approbation ; la pièce n'est jamais déclarée terminée. |
| D2 `doigtes_cordes_slides_guitare_non_modelises_au_dela_du_gm_honnete` | doigtés, cordes, slides/glissandi, bends, vibrato, palm-mute réel, jouabilité physique des deux guitares | Le MIDI committé encode hauteurs, durées, vélocités et onsets (accords simultanés, durées courtes d'étouffement écrit relues par durée) ; aucun événement ne porte corde, doigté, pitch-bend émis ou timbre d'étouffement. Les articulations notées (`power_chord`, `etouffe`) sont publiées comme écrites ; leur réalisation sonore gestuelle est `non_supportee_limite` au run-report, jamais simulée. |
| D3 `voix_chantee_reelle_au_dela_de_la_ligne_guide` | voix chantée réelle, prosodie sonore, vibrato vocal, timbre vocal | La voix est une ligne chantable guide au programme GM 52 de la partie déclarée (syllabes 1-à-1, tessiture, respirations vérifiées) ; aucune synthèse vocale chantée n'est livrée (`limite_voix` du plan, articulation `synthese_vocale_chantee_reelle` en non-supportée). Jamais présentée comme réalisée. |
| D4 `microtiming_percu_non_infere_des_ticks_mesures` | swing/groove perçu, layback ressenti au-delà des ticks écrits | Seuls des décalages en ticks sont mesurables au MIDI committé (+12 ticks kick/backbeat, PPQ 480, publiés par coup). Le groove perçu est AUDIO_REQUIRED/CONTEXT_REQUIRED : la passe audio §0 (ratio 1,24) ne tient pas lieu de verdict. |
| D5 `spectral_electroacoustique_hors_perimetre_midi` | concepts spectraux/électroacoustiques, timbre réel au-delà du programme GM | Aucune représentation MIDI ne porte le spectre ni un traitement électroacoustique ; `timbre_reel_depend_du_synthetiseur` est publié en limite pour la batterie. Ces concepts ne sont ni instanciés ni promus par analogie avec un programme GM. |
| D6 `pedale_hauteur_etrangere_assumee_borne` | pédale de basse sous accord courant différent (S4) | Limite publiée au plan : « la pédale publiée peut porter une hauteur étrangère à l'accord courant, assumée et nommée » (40 sous i/iv/ii°). Instanciée comme pédale nommée, jamais relue comme fondation d'accord ; sa justification musicale à l'écoute reste au panneau (D1). |
| D7 `formes_declarees_jamais_detectees` | forme chanson alternative, gabarit de section, style « contemporain alternatif » comme propriété détectée | La structure est un gabarit déclaré au plan (`structure_alternative_r53`), relu aux signatures/ruptures du MIDI committé ; rien ne la détecte dans une œuvre tierce. Le gabarit classique (`song`) reste disponible hors de cette pièce. Seuls le gabarit et ses ruptures mesurées sont instanciés. |
| D8 `une_mesure_un_creneau_meter_at_slot_refuse` | mesure = créneau (bars_per_chord=1), métrique intra-mesure de la basse gouvernante | Contrainte publiée au plan de la basse : `meter_at_slot` refusé avec la basse gouvernante ; les changements de métrique sont inter-sections (signatures relues §1). Toute métrique intra-créneau de la basse est hors de l'instanciation committée. |

Couverture nommée : chaque pattern du périmètre r53 (basse gouvernante /
walking / ostinato, batterie complète par touches, voix + 2 guitares à rôles
alternés, suspensions/appoggiatures/anticipations écrites, forme chanson,
métriques, vélocités, microtimings écrits, silences, anti-recyclage, commande
unique) figure soit au §1 (instancié mesuré), soit au §3 (décision), soit aux
deux (guitares : hauteurs instanciées + D2 ; voix : ligne guide instanciée +
D3 ; microtiming : ticks instanciés + D4). Aucun concept attesté du périmètre
ne reste sans instanciation ni décision dans cette clôture.

## 4. Porte r53 — verte sur la pièce instanciée mesurée, rouge synthétique sans preuve

La porte contenu r53 (`timeout 900 python3 analysis/validation/r53_contenu_guard.py`,
mode `--countercase`) rejoue les artefacts committés de
`analysis/examples/r53-piece-alternative/` et exige les seuils §2-§6/§8 relus
au MIDI (basse gouvernante concordante par mesure, batterie ≥5 touches avec
kick ≥80 % et fills aux transitions, subtilités au tick exact, vélocités non
uniformes, anti-recyclage sur 20 suites, promotion machine seulement avec WAV
sha-vérifié) **plus**, depuis cette clôture, la preuve par ligne du §1 ci-dessus :
chaque ligne-pattern doit citer un fragment exact (chemin `.md` existant au
dépôt + heading « … » retrouvé dans le fichier cité), une mesure relue publiée
et une unité d'accueil non vide — sinon rouge nommé `PROMOTION_SANS_PREUVE`
par ligne fautive (fonction `promotion_usage_errors` relisant ce document à
chaque rejeu).

Contre-cas synthétique committé (`--countercase`, base réelle verte exigée) :
une ligne fantôme sans unité/fragment valide injectée en mémoire dans le
texte relu doit produire `PROMOTION_SANS_PREUVE`, aux côtés des rouges déjà
committés (basse absente/non gouvernante, batterie à une touche, kick/fill
manquants, vélocités uniformes, subtilité annoncée absente, promotion sans
WAV/sha, suite recyclée, générique excessif). Aucun seuil n'est desserré entre
mode normal et contre-cas. Résultat du rejeu de cette clôture : voir le bilan
de la tâche.

## Limites de cette clôture

- Aucune écoute humaine n'est revendiquée ni enregistrée ici ; la pièce n'est
  pas déclarée terminée ni composée à l'écoute (D1). La voie de promotion à
  l'écoute reste la signature humaine du panneau devagent sur le WAV committé.
- Les formes restent déclarées au plan, jamais détectées (D7) ; les statuts
  « promu » du run-report sont rabaissés ici en « instancié mesuré — non promu
  à l'écoute », sans desserrer aucun seuil de la porte r53.
- Aucune fusion, aucun push : clôture documentaire committée sur la branche
  de tâche ; compteurs globaux inchangés (l'orchestrateur actualise les
  registres).
