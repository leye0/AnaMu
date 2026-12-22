# R51 — Porte unique contenu et anti-recyclage

Garde-fou `analysis/validation/r51_contenu_guard.py` (commandes : `timeout 600 python3 analysis/validation/r51_contenu_guard.py --countercase` ; rejeu r50 : `timeout 300 python3 analysis/validation/r50_promotion_guard.py`). La porte relit les MIDI/WAV/run-reports committés des cinq pièces r51 depuis les octets (mido), recalcule chaque pattern obligatoire, la batterie, le squelette, le générique et les sha, puis compare au benchmark figé « avant » (`r51-benchmark-avant-contenu.json`, rejeu lecture seule r48/r50). Aucun pattern n'est cru sur parole : la mesure publiée doit concorder avec la relecture, sinon rouge nommé.

Seuils verrouillés (ceux des campagnes r51 committées, jamais desserrés) : clave ≥ 0,80 des cycles, montuno ≥ 0,75 des mesures sonnantes, riff ≥ 0,80 des mesures, `generic_unproven` ≤ 0,25 du corps, squelette partagé ≤ 0,80 entre genres différents, swing écrit : paires 320/160 relues ≥ 60 (médianes publiées 2/1 par section).

## Mesures par pièce (relecture MIDI committé)

| Pièce | Statut porte | Pattern obligatoire relu | Batterie canal 9 | Générique corps | Suite de degrés (accords) |
|---|---|---|---|---|---|
| samba/bossa | **tentative_non_promue** (écarts nommés, jamais promue) | clave P-7 touche 76 : 6/6 cycles (1,0 ≥ 0,80) ; montuno dissocié : 16/16 mesures sonnantes (1,0 ≥ 0,75) ; silence mesure 0 par section S1–S4 | touches [42, 70, 76] rôles distincts, aucun programme mélodique canal 9 | 5/20 = 0,25 (au seuil, non promue pour les écarts de forme/clave authentique) | I-ii-V… (I, V, ii) |
| jazz/blues | promue | grille blues 12 en dominantes septièmes : 36/36 mesures à classes exactes C7/F7/G7 ; walking : 144 notes, 36/36 mesures à 4 temps ; comping : 72 onsets distincts déplacés (+320 swing), 0 attaque sur pulsation ; swing écrit two_to_one médianes S1/S2/S3 = 2/1 (24/24/23 paires publiées ; 72 paires 320/160 relues localement) ; motif S1==S3!=S2 exact | pas de piste batterie (kit absent publiée) | 0/36 = 0,0 | I7/IV7/V7 par mesure (suite_degrees I/IV/V, 36) |
| rock | promue | riff : 20/20 mesures couvertes (1,0 ≥ 0,80), 60 occurrences mono-piste publiées, 12 cellules distinctes relues (riff/transposition/augmentation/fragmentation nommés) ; basse pontée : 19/19 mesures sonnantes (8 onsets, {racine, +12}) | touches [36, 38, 42, 46] (kick/snare/hi-hat fermé+ouvert), canal 9, 4 patrons | 5/20 = 0,25 (au seuil publié) | I-IV-v (mixolydien E) |
| moderne | promue | forme chanson publiée [intro, couplet, refrain, bridge, refrain] ; solo flûte S4 seul : span [95,127) quarts = flûte 32 événements, autres parties 0 ; signature 3/4 intra-section relue au tick 23040 (retour 4/4 à 30240) | touches [38, 42, 44], canal 9 | corps hors queue : 6/33 = 0,1818 (brut 6/40) | I-ii-V |
| classique (Mozart) | promue | forme sonate [exposition, développement, réexposition] ; thème 1 violon exposition == réexposition exact (32 notes) ; queue finale ii-V-I publiée, classes mesure 15 = [2,6,9] (fin thème 2 en V), mesure 47 = [2,7,11] | aucune batterie (violon/piano seul) | corps hors queue : 3/43 = 0,0698 (brut 3/48) | I-ii-V |

WAV sha-vérifié par pièce : sha d'entrée du mix publié == sha256 du MIDI committé et sha de sortie == WAV committé pour les cinq pièces (samba `ad0c10a2…`→`299acd57…`, jazz `6f8521dc…`→`60810470…`, rock `598fe520…`→`045d81b4…`, moderne `15cb94d0…`→`80763fea…`, classique `09d01f23…`→`42a3e329…`), backend `midi-reel-timidity` partout. Une seule touche batterie, un WAV sans sha concordant, ou un pattern absent rougissent nommément (voir contre-cas).

## Anti-recyclage : squelette entre genres différents

Le squelette est la suite de degrés publiée par pièce (run-report). Trois mesures par paire de genres différents : troncature (positions identiques à longueur min), positions relatives (rééchantillonnage à la longueur relative complète), et ratio de séquence (difflib). Seuil : max des trois ≤ 0,80.

| Paire | Troncature | Positions relatives | Séquence | Max |
|---|---:|---:|---:|---:|
| classique ~ moderne | 0,5000 | 0,2292 | 0,7273 | **0,7273** |
| moderne ~ samba | 0,4500 | 0,4000 | 0,6000 | 0,6000 |
| samba ~ jazz | 0,3500 | 0,3333 | 0,4286 | 0,4286 |
| jazz ~ moderne | 0,3056 | 0,3333 | 0,4400 | 0,4400 |
| classique ~ samba | 0,3500 | 0,4000 | 0,3530 | 0,4000 |
| autres paires (rock~*, jazz~rock/classique) | ≤ 0,3500 | ≤ 0,3333 | ≤ 0,4050 | ≤ 0,4050 |

Maximum observé 0,7273 (classique~moderne, porté par le ratio de séquence sur l'alphabet commun I/ii/V à trois symboles) — sous le seuil 0,80. Aucun genre différent ne partage son squelette au-delà du seuil ; la similarité résiduelle est celle d'un vocabulaire à trois degrés, pas d'une copie (les suites longues divergent en positions relatives : 0,2292 classique~moderne).

## Comparaison avant/après vs benchmark r48 (même demande)

Benchmark « avant » figé (`r51-benchmark-avant-contenu.json`) : sonate 96 r48, même demande violon/piano, 85/96 génériques (part 0,8854), accords [I, V, V7/II, ii]. Après contenu r51, la pièce classique committée (sonate Mozart gouvernée, 48 créneaux) : générique brut 3/48, corps hors queue 3/43 = **0,0698**, accords [I, V, ii]. La baisse n'est pas un renommage : elle vient des retours gouvernés vérifiés (thème 1 exact à la réexposition, queue ii-V-I citée) — et la porte r50 rejette toujours le renommage de générique en retour gouverné (contre-cas r50_body conservé, rejeu vert). Les autres pièces r50 du benchmark avant (jazz 2/24 = 0,0833, moderne 6/40 = 0,15) sont remplacées par les pièces r51 promues aux patterns obligatoires ci-dessus, avec génériques 0,0 (jazz) et 0,1818 corps (moderne) — toutes ≤ 0,25.

Temps réels de la porte : relecture complète ~0,2 s (budget externe 600 s) ; rejeu r50 20,8 s vert (15 gardes rejouées, 0 dépassement publié). Aucun dépassement nommé.

## Contre-cas injectés (rouge nommé exigé)

`--countercase` rejoue la base verte puis injecte sept contre-cas en mémoire ; chacun doit rougir par sa marque :

- `pattern_absent` → `PATTERN_ABSENT_CLAVE` (clave forcée 0/6)
- `touche_unique` → `BATTERIE_UNE_SEULE_TOUCHE` (batterie rock réduite à [38])
- `squelette_superieur_80` → `SQUELETTE_PARTAGE_SUPERIEUR_SEUIL` (suite rock = suite classique)
- `generique_superieur_25` → `GENERIQUE_SUPERIEUR_SEUIL` (jazz promu forcé à 0,40)
- `wav_sans_sha` → `WAV_SANS_SHA_MIDI` (sha d'entrée du mix jazz corrompu)
- `promotion_sans_preuve_usage` → `PROMOTION_SANS_FRAGMENT` (registre de l'unité batterie inventé)
- `lame_passante_tentative_promue` → `SAMBA_PROMUE_PAR_ERREUR` (tentative samba promue par la porte)

## Décisions nommées — concepts non instanciables (jamais silence)

La porte vérifie contre le vocabulaire committé que chaque concept ci-dessous porte une décision technique nommée ; un concept sans décision retrouvée rougit `DECISION_CONCEPT_ABSENTE`. Aucune promotion par analogie n'est tolérée.

| Concept | Décision | Motif technique précis |
|---|---|---|
| `piano.two_hand_keyboard_writing` | `d_main_non_encodee_midi` | Le MIDI encode hauteurs/durées par canal/piste, jamais l'attribution des mains ni l'ergonomie ; les lignes tenor/bass/alto/soprano du montuno sont des proxys de rôles, pas des mains (OPIAN-300 Q1 ; CM-261). |
| `piano.latin_cycle_hand_role_split` | `d_main_non_encodee_midi` | Même absence d'encodage : les cellules par ligne (pulsation/arpege) prouvent des rôles dissociés, pas une répartition droite/gauche jouable (OPIAN-300 Q1/Q2). |
| `guitar.idiomatic_voicings` | `d_doigte_non_encode_midi` | Le MIDI encode les hauteurs résultantes, jamais corde/case/doigté ; plusieurs doigtés donnent les mêmes hauteurs, donc aucun doigté ne se relit dans le fichier (CM-225, limite propre du cours). |
| `electroacoustic.fixed_vs_live_association` | `d_hors_perimetre_midi_actuel` | Dispositif audio, association fixe/live : observable audio, aucun événement MIDI ne le porte ; métriques spectrales jamais inférées du MIDI quantifié (CM-357). |
| `electroacoustic.sound_to_form_abstraction` | `d_hors_perimetre_midi_actuel` | Matière audio/spectrale (abstraction son→forme) : hors observable MIDI actuel, décision (d) publiée, jamais silence (21M-361). |
| `orchestration.conditional_spectral_voicing` | `declare_seul_hors_langage_midi_symbolique` | Voicing spectral = distribution spectrale audio : unité `hyp_voicing_spectral` au statut hypothèse, preuves vides ; aucun spectre ne se relit dans les octets MIDI. |
| `audio.spectral_distribution` | `declare_seul_hors_langage_midi_symbolique` | Distribution spectrale audio, hors langage MIDI symbolique prouvé ; reste au catalogue en décisions r49/r50 reconduites. |

Limites honnêtes : la samba reste une tentative non promue (clave traditionnelle, forme authentique, surdo/tamborim et téléco-téco non promus — écarts nommés du run-report) ; le swing porté est le swing écrit en ticks, jamais le swing perçu ; les formes chanson/sonate sont déclarées au plan et relues par position, jamais détectées dans une œuvre ; la batterie jazz-blues est absente du kit publié (walking/comping/swing portés par basse/piano/violon), ce que la porte publie au lieu de l'inventer.
