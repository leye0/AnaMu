# r52 — Promotion par l'usage et clôture : fragment + mesure + unité, décisions nommées

Clôture documentaire du chantier 52 (21 décembre 2026). Cette page ne crée
aucune pièce et ne rejoue aucun run musical : elle confronte, pièce par
pièce, les patterns instanciés dans les pièces commitées aux trois preuves
exigées par la spec — fragment source exact (chemin + heading), mesure
relue dans la pièce committée, unité de vocabulaire d'accueil — puis nomme
une décision technique précise pour chaque concept attesté non
instanciable.

## Condition d'écoute — aucun verdict enregistré, aucun genre promu à l'écoute

La dépendance de cette tâche est le panneau d'écoute humaine r52
(`analysis/examples/r52-validation-ecoute-genres.md`, commit `9da11eda`) :
sept WAV committés sha-vérifiés, critères perceptuels nommés par
genre/section/point, et **cases de verdict vides pour les sept pièces**
(samba, jazz-blues, rock, moderne, film, voix, classique). Le panneau dit
explicitement : « L'agent n'écoute pas pour valider et ne signe aucun
verdict […] Le silence ne vaut jamais approbation. »

Conséquence obligatoire de la spec (« aucune promotion avant verdict »,
« jamais déclarer un genre non écouté comme composé ») :

- **Aucun genre du périmètre r52 n'est « composé/prouvé à l'écoute » à
  cette clôture.** Les six pièces jazz-blues, rock, moderne, film, voix,
  classique sont *instanciées et mesurées* (porte r52 verte, voir §4) ;
  leur promotion au sens de l'usage musical reste **suspendue** au verdict
  humain identifiable/non identifiable par pièce. Le mot « promue » des
  run-reports r52 est ici **rabbaissé en « instancié mesuré — non promu »** :
  il désigne le seuil machine (profil préalable + patterns relus + WAV
  sha-vérifié), jamais une promotion au sens de la spec ni un verdict
  d'écoute. Avant tout verdict humain enregistré, aucun genre n'est promu.
- La samba reste **tentative non promue** machine (écarts nommés), en plus
  de la suspension d'écoute qui frappe toutes les pièces.
- Les divergences du classifieur de sortie déjà publiées à la porte r52
  (moderne→rock/funk, film→classique, voix et classique refusés pour
  ambiguïté) ne sont pas résorbées ici : elles sont précisément ce que
  l'écoute humaine doit trancher.

Chaque ligne du tableau ci-dessous est donc classée
**« instancié mesuré — promotion suspendue (verdict d'écoute absent) »**
lorsque fragment, mesure et unité tiennent, ou **décision nommée** (§3)
lorsqu'un des trois maillons manque par motif technique précis. Aucune
ligne n'est « promue à l'écoute ».

## 1. Patterns instanciés — fragment exact, mesure relue, unité d'accueil

Mesures relues : chiffres publiés aux campagnes r52 committées et recalculés
par la porte `analysis/validation/r52_contenu_guard.py` depuis les octets
MIDI committés (positions/touches/hauteurs/silences). Unités : unités de
vocabulaire citées au routage/plan de la campagne (`unite_prouvee`,
`concept_id`) ou, à défaut, l'unité porteuse du pattern au registre.

### Samba/bossa — tentative non promue (`r52-samba/samba-mix.wav`, 40,0 s)

| Pattern | Fragment exact (chemin — heading) | Mesure relue dans la pièce | Unité d'accueil |
|---|---|---|---|
| `p7_3_2_gm42_superpose` | `docs/courses/berklee-online/OMPRD-386.md` — « P-7 — cinq coups par deux mesures : 3+2 ou 2+3 ne nomme pas un genre » (ticks publiés [0, 720, 1440, 2400, 3120], touches GM [42, 76]) | cycles S1/S4 aux positions publiées ±1 tick ; touche 76 présente, touche 42 présente ; clave 6/6 cycles (ratio 1,0 ≥ seuil 0,80) ; silence total mesure 0 par section | `r52_backbeat_kit_rock_mesure` (unité routée `style.samba_bossa_profil`, statut `declare_borne_n1`) |
| `p7_2_3_gm42_superpose` | `docs/courses/berklee-online/OMPRD-386.md` — « P-7 — cinq coups par deux mesures : 3+2 ou 2+3 ne nomme pas un genre » (ticks [0, 960, 1920, 2640, 3360]) | cycles S2 concordants ; inclus au 6/6 ci-dessus | `r52_backbeat_kit_rock_mesure` |
| `pr5_maracas_huit` | `docs/courses/berklee-online/OMPRD-386.md` — « Témoin PR-5 — changer la percussion sans changer les attaques ni la dynamique numérique » (GM70, huit attaques/mesure) | S3 maracas touche 70 ; rôles distincts par touche canal 9 [42, 70, 76] relus ; `generic_unproven` corps 0/15 | `r52_backbeat_kit_rock_mesure` |
| `montuno_mg_ostinato_md_variation` (rôles seulement) | `docs/courses/berklee-online/OPIAN-300.md` — « Q1 — Une main peut soutenir le cycle pendant que l’autre transforme la phrase » | dissociation par lignes : 16/16 mesures piano sonnantes (ratio 1,0 ≥ 0,75) ; **aucun tick/pitch source** au fragment → rôles promus nulle part, voir décision D1/D3 | rôle piano par section (pas d'unité de pitches) |

Degrés publiés : suite 20 degrés, 6 accords distincts ; squelette inter-genres
max 0,7308 (voir §2). Statut pièce : `tentative_non_promue` (écarts nommés au
run-report), jamais présentée comme samba authentique.

### Jazz/blues (`r52-jazz-blues/jazz-blues-mix.wav`, 98,0 s)

| Pattern | Fragment exact | Mesure relue | Unité d'accueil |
|---|---|---|---|
| grille blues12 (I7/IV7/V7 ×4) | `docs/courses/berklee/CM-373.md` — « Apprentissage 1 — Forme épisodique à trois sections contrastées » (12 mesures 4/4, trois plages) ; schéma de grille témoin `analysis/examples/jazz-idioms-execution.md` | classes bass+piano+violin == grille publiée sur 48/48 mesures ; degrés répétés 4× sur 48 mesures | `style.profil_jazz_blues` (routage avant génération) |
| walking bass + approches | `docs/courses/berklee/AR-340.md` — « Q2 — Ligne d'approche : vérifier sa cible et son placement » | 192 notes ; 48/48 mesures à 4 temps (offsets [0,480,960,1440]) ; pitches relus == `walking_publiees` et 48 approches concordantes | `r52_swing_nominal_mesure` |
| comping hors temps + swing écrit 2:1 | `docs/courses/berklee/CM-320.md` — « Groove, backbeat et microtiming — trois axes que la métrique ne résume pas » (§B : rapports 240/240, 320/160, 288/192 à PPQ 480) | 96 onsets piano déplacés (offset 320 ticks, 24/section), 0 attaque sur pulsation ; médianes publiées 2/1 dans S1–S4 ; swing **écrit** seul, jamais perçu (D4) | `r52_swing_nominal_mesure` |
| forme AABA / thème-improvisation-retour | `docs/courses/berklee/CM-371.md` — « Apprentissage 1 — Reconnaître et développer une forme standard AABA » | S1==S4 (hauteurs violon 12/12 position pour position), S2 improvisation écrite à hauteurs du thème évitées, S3 pont distinct ; motif relu concordant au publié | `motif.exact_recurrence` |

`generic_unproven` corps 0/48. Batterie touches [42, 44] canal 9.

### Rock/funk (`r52-rock/rock-mix.wav`, 43,5 s)

| Pattern | Fragment exact | Mesure relue | Unité d'accueil |
|---|---|---|---|
| riff varié + arpège guitare | `docs/courses/berklee/CM-225.md` — « Apprentissage 1 — Voicings idiomatiques à la guitare » et « Apprentissage 2 — Arpèges, superpositions et continuité musicale » (hauteurs/durées ; cordes et doigtés non encodés, D5) | 48/48 occurrences concordantes au MIDI ; 16/20 mesures couvertes (0,80, seuil inclus) ; patrons `riff`, `riff_augmentation`, `riff_fragmentation`, `riff_transposition` (+ `arpege` S4, durées 480 ticks relues) | `motif.exact_recurrence`, `motif.direct_pitch_transposition` (citations du plan) |
| batterie complète par section | `docs/courses/berklee/MLAN-335.md` — « Apprentissage — Analysis of Progressive Rock Music » ; `docs/courses/berklee/MHIS-322.md` — « Apprentissage attesté : History of Rock Music » | touches [36, 38, 42, 46] canal 9 relues ; patrons S1 `rock_intro`, S2 `rock_couplet`, S3/S5 `rock_refrain`, S4 `rock_bridge` | `r52_backbeat_kit_rock_mesure` (unité routée `style.profil_rock_funk`) |
| basse pontée liée au riff | `docs/courses/berklee-online/OMPRD-386.md` — « Apprentissage B — le groove comme rôles complémentaires de la section rythmique » | 19/19 mesures : 8 onsets/mesure, 2 hauteurs {r, r+12} ; occurrences publiées concordantes | `motif.exact_recurrence` |
| structure chanson | `docs/courses/berklee/MHIS-322.md` — « Apprentissage attesté : History of Rock Music » (couplet/refrain) | gabarit déclaré relu ['intro','couplet','refrain','bridge','refrain'] ; densités publiées S1 41,0 / S2 33,0 / S3 45,0 / S4 34,0 / S5 39,0 note_on/mesure ; `generic_unproven` 0/20 | `r51_structure_chanson` |

Funk pur : non validé séparément (D6). Les bends/pauses/accentuation perçue
(`docs/courses/berklee/MLAN-233.md` — « Apprentissage attesté : Classic Rock
Guitar Players ») ne sont pas encodés par ces patrons (D5).

### Moderne (`r52-moderne-film-voix/moderne-mix.wav`, 81,5 s)

| Pattern | Fragment exact | Mesure relue | Unité d'accueil |
|---|---|---|---|
| solo flûte isolé (8 mesures) | `analysis/examples/r51-corps-moderne-classique.md` — « Piece moderne — forme chanson, solo flute » (mécanisme propre r51/r52, formes déclarées jamais détectées) | span ticks [45600, 60960] : flute_1 = 32 événements, drums/guitar/piano = 0, concordant `solo_counts` publié | rôle écrit solo du plan (unité de section) |
| changements métriques 4/4→3/4→4/4 | `analysis/examples/r51-corps-moderne-classique.md` — « Piece moderne — forme chanson, solo flute » (signatures relues piste 0) | signatures [(0,4,4), (23040,3,4), (30240,4,4)] relues au MIDI committé | unité métrique du plan |
| forme chanson + figuration propre | `analysis/examples/r51-corps-moderne-classique.md` — « Piece moderne — forme chanson, solo flute » | intro/couplet/refrain/bridge/refrain (40 slots) ; 688 événements, 272 onsets distincts ; `generic_unproven` corps 0/33 | `r51_structure_chanson` |

### Film (`r52-moderne-film-voix/film-mix.wav`, 66,0 s)

| Pattern | Fragment exact | Mesure relue | Unité d'accueil |
|---|---|---|---|
| points de synchro nommés | `analysis/examples/r52-moderne-film-voix/campagne.md` — « `film` — promue » et « Limites restantes nommées » (mécanisme propre, aucune promotion par analogie) | 7/7 points relus : onset du pupitre au tick publié (entrée cue tick 0 violon, entrée pupitre grave tick 0 violoncelle, poursuite tick 19200, révélation tick 30720, etc.) ; programmes distincts [0, 40, 42] | rôles écrits par pupitre du plan |
| pupitres distincts | `analysis/examples/r52-moderne-film-voix/campagne.md` — « `film` — promue » | violon/celloncelle/piano relus ; **viola non instanciée** (conflit d'allocation primaire nommé, D9) | rôles écrits par pupitre du plan |

Aucune image/piste film : la synchro est une position de tick dans la pièce,
pas un spotting sur image (D9).

### Voix (`r52-moderne-film-voix/voix-mix.wav`, 67,0 s)

| Pattern | Fragment exact | Mesure relue | Unité d'accueil |
|---|---|---|---|
| tessitures SATB bornées | `analysis/examples/r52-moderne-film-voix/campagne.md` — « `voix` — promue » et « Limites restantes nommées » | soprano 69–76 ⊂ [60,79], alto 60–69 ⊂ [55,69], ténor 53–60 ⊂ [48,62], basse 45–57 ⊂ [40,57] — toutes relues dans les bornes publiées (100 événements, 32 slots) | unités de tessiture du plan (`tessitures_publiees`) |
| respirations (silences datés) | `analysis/examples/r52-moderne-film-voix/campagne.md` — « `voix` — promue » | 4/4 silences relus aux spans nommés (ex. soprano S1 slot 4, ticks 7680–9600 ; alto S2 slot 5) | unités de tessiture du plan (`tessitures_publiees`) |
| relais entre pupitres | `analysis/examples/r52-moderne-film-voix/campagne.md` — « `voix` — promue » | actives >0 et tacites =0 par section, concordants au publié | unités de tessiture du plan (`tessitures_publiees`) |

Voix chantée / prosodie / texte : non prouvées (D8).

### Classique/Mozart (`r52-classique/classique-mix.wav`, 98,0 s)

| Pattern | Fragment exact | Mesure relue | Unité d'accueil |
|---|---|---|---|
| forme sonate déclarée | `analysis/examples/r51-corps-moderne-classique.md` — « Sonate classique — violon/piano, Mozart (forme sonate) » | gabarit relu ['exposition','developpement','reexposition'] (déclaré, jamais détecté, D10) ; 608 événements / 48 slots | unités de section du plan (gabarit sonate) |
| reprise thème 1 (violon) | `analysis/examples/r51-corps-moderne-classique.md` — « Sonate classique — violon/piano, Mozart (forme sonate) » | fraction égale position pour position 0,6875 (22/32) ≥ seuil publié 0,5 ; séquences concordantes `midi_detail` | `motif.exact_recurrence` |
| régimes/cadences nommés | `analysis/examples/r51-corps-moderne-classique.md` — « Sonate classique — violon/piano, Mozart (forme sonate) » | fin thème 2 = V (label[15]), queue finale ii–V–I ; `generic_unproven` corps 1/43 = 0,0233 (créneau développement compté, jamais relabelé) | `cadence_schema_arrivee` |

Menuet, thème-variations, nocturne : non promus nommément (D10).

## 2. Mesures anti-recyclage publiées (porte r52, avant/après)

Source : `analysis/examples/r52-gardefous-anti-recyclage.md` (porte relue au
§4). Avant (benchmark figé r52, mêmes demandes sans routage) : squelette max
entre genres **1,0** (recyclage massif), `generic_unproven` 0,25 partout,
3 accords distincts. Après (pièces r52 relues depuis le MIDI committé) :
squelette max inter-genres **0,7308** (seuil dur 0,80), générique 0,0 partout
sauf classique 0,0233 (seuil dur 0,25), accords distincts 6/3/5/6/6/6/7
(samba/jazz-blues/rock/moderne/film/voix/classique). La paire même-kind
moderne~voix (0,9062, kind partagé `moderne_film_voix`) reste publiée hors
verdict inter-genres, jamais masquée. Ces mesures prouvent l'absence de
recyclage de squelette entre les pièces committées ; elles ne prouvent pas
l'identifiabilité à l'écoute (D12).

## 3. Décisions nommées — concepts attestés non instanciables

| Décision | Concepts concernés | Motif technique précis |
|---|---|---|
| D1 `mains_non_encodees_au_dela_des_pistes_separees` | montuno « main gauche/ main droite » (OPIAN-300 Q1), doigtés de piano en général | Le fragment ne publie ni ticks ni pitches par main ; le MIDI committé ne porte que des pistes séparées (piano_1), sans attribution de main. Seuls les rôles dissociés par ligne sont instanciés ; toute promotion « par main » est refusée faute d'encodage. |
| D2 `clave_traditionnelle_ticks_absents_des_fragments` | clave traditionnelle samba/bossa authentifiée | Les fragments imposés ne donnent que le cycle publié P-7 (« 3+2 ou 2+3 ne nomme pas un genre ») à touches GM [42,76]. Aucun tick de clave traditionnelle n'est attesté dans les sources du périmètre : le cycle P-7 est nommé P-7, jamais « clave traditionnelle ». |
| D3 `surdo_tamborim_teleco_teco_sources_absentes` | surdo, tamborim, téléco-téco, pitches/ticks de montuno sourcés, forme samba authentique | Aucune touche ni aucun tick sourcé dans les fragments imposés (écarts nommés de la tentative samba). Présence GM76/GM70 ≠ preuve de ces rôles. |
| D4 `swing_percu_non_infere` | swing ressenti, microtiming perçu | Seuls des rapports de ticks écrits sont mesurables au MIDI (320/160 à PPQ 480, CM-320 §B) ; le swing perçu est AUDIO_REQUIRED/CONTEXT_REQUIRED. La pièce jazz publie le swing **écrit** 2:1, jamais un swing perçu. |
| D5 `doigtes_cordes_geste_guitare_non_modelises` | doigtés, cordes, étouffement, résonance, bends/pauses, accentuation perçue, « power chord » plaqué | CM-225 borne lui-même : le MIDI encode les hauteurs, « pas les cordes, doigtés, capodastre ni résonances réelles » ; l'accord simultané racine+quinte et l'étouffement gestuel sont absents du MIDI relu. MLAN-233 (bends, pauses) documente des gestes non encodés par les patrons riff. |
| D6 `funk_pur_non_valide_separement` | funk comme genre propre | Le profil r52 est unique et combiné (`rock_funk`) ; aucune pièce ni étiquette « funk pur » n'existe dans le périmètre. La pièce rock est publiée comme rock routé par ce profil ; « funk » n'est pas promu séparément. |
| D7 `spectral_electroacoustique_hors_perimetre_midi` | concepts spectraux/électroacoustiques, timbre réel au-delà du programme GM | Aucune représentation MIDI ne porte le spectre ni le traitement électroacoustique ; ces concepts relèvent de preuves audio/absentes du périmètre des pièces committées. Ils ne sont ni instanciés ni promus par analogie avec un programme GM. |
| D8 `voix_chantee_prosodie_non_prouvees` | voix chantée, alignement texte/prosodie, timbre vocal réel | La pièce voix instancie tessitures, respirations et relais mesurés au MIDI ; aucun texte, aucune prosodie chantée ni aucune voix réelle n'est encodée (programmes GM de pupitres seulement). |
| D9 `film_sans_image_viola_non_instanciee` | spotting sur image, pupitre viola | Aucune piste image n'accompagne la pièce : les points de synchro sont des ticks nommés dans le MIDI, pas des repères d'image. La viola est absente (conflit d'allocation primaire nommé au run) ; le pupitre n'est pas promu. |
| D10 `classique_style_non_prouve_formes_declarees` | style classique/Mozart comme propriété détectée ; menuet, thème-variations, nocturne | Le profil classique est borné n=1 (absence de canal 9 + pulse mesurés seuls) : il route, il ne prouve pas un style. La forme sonate est déclarée au plan, jamais détectée dans une œuvre ; seuls son gabarit et sa reprise mesurée sont instanciés. |
| D11 `moderne_film_voix_sans_promotion_par_analogie` | « style » moderne/film/voix comme bloc unique | Les trois spécialisations partagent le kind `moderne_film_voix` et des mécanismes propres relus (solo, synchro, tessitures) ; le classifieur de sortie diverge (moderne→rock/funk, film→classique, voix refusé). Aucun mécanisme ne prouve le style des deux autres spécialisations. |
| D12 `ecoute_humaine_absente_promotion_suspendue` | promotion d'usage de tous les patterns et genres ci-dessus | Aucun verdict identifiable/non identifiable n'est enregistré au panneau r52 (cases vides, §0). Fragment+mesure+unité sont nécessaires mais pas suffisantes : la promotion de genre à l'écoute attend le jugement humain seul. Silence ≠ approbation. |

Couverture nommée : chaque genre du périmètre r52 (samba/bossa, jazz/blues,
rock/funk, moderne, film, voix, classique) figure soit au §1 (patterns
instanciés mesurés), soit au §3 (décision), soit aux deux (samba : patterns
P-7 instanciés + D1/D3 ; rock : riff instancié + D5/D6). Aucun concept
attesté du périmètre ne reste sans instanciation ni décision dans cette
clôture.

## 4. Porte r52 — verte sur les pièces mesurées, rouge sur promotion sans preuve

La porte contenu r52
(`timeout 900 python3 analysis/validation/r52_contenu_guard.py`, mode
`--countercase`) rejoue les sept MIDI committés et leurs WAV sha-vérifiés et
exige, pour toute pièce qu'elle tient pour instanciée mesurée (non promue) :
reconnaissance préalable par profil validé, patterns obligatoires relus aux
seuils publiés concordants avec les mesures publiées, batterie multi-touches
au canal 9 quand la pièce en a une, squelette inter-genres ≤ 0,80,
`generic_unproven` ≤ 0,25 du corps. Résultat du rejeu de cette clôture :
voir le bilan de la tâche (porte verte sur les six pièces instanciées
mesurées — non promues — + samba tentative non promue ; contre-cas rouges
nommés, dont `PATTERN_ABSENT_CLAVE`, `SAMBA_PROMUE_PAR_ERREUR` et
`PROMOTION_SANS_PREUVE`).

Rouge « promotion sans preuve » intégré à la porte : une ligne du §1 exige
fragment exact (chemin `.md` au dépôt + heading « … » retrouvé dans le
fichier cité) + mesure relue publiée + unité d'accueil non vide. La porte
r52 relit ce document à chaque rejeu (`promotion_usage_errors`, marqueur
`PROMOTION_SANS_PREUVE` par ligne fautive) et le contre-cas committé
`promotion_sans_preuve` injecte en mémoire une ligne synthétique sans
unité (fragment fantôme) et exige le rouge nommé — mécanisme rejouable
depuis le commit, plus aucun script temporaire.

## 5. Escalade créative — blocage exact, trois approches, passe audio bornée

**Blocage exact.** La spec exige « après verdicts d'écoute enregistrés »
et « aucune promotion avant verdict », or le panneau
`r52-validation-ecoute-genres.md` (commit `9da11eda`, inchangé depuis)
porte 7 cases vides aux lignes 39, 46, 53, 61, 67, 74, 80. La promotion
« composé/prouvé à l'écoute » est donc impossible à prononcer par
l'agent, quelle que soit la qualité des mesures MIDI.

**Trois approches énumérées.**
1. *Signer le verdict soi-même* après analyse spectrale des WAV —
   rejetée : le panneau l'interdit (« l'agent n'écoute pas pour
   valider ») et ce serait inventer une preuve humaine.
2. *Rejouer indéfiniment les mêmes portes* en répétant le bilan partiel —
   rejetée : aucun progrès, quatre reprises identiques.
3. *Choisie, corrigée au retour de revue* : (a) statut unique sans
   promotion avant verdict — chaque genre est **instancié mesuré, non
   promu**, et la preuve à l'écoute reste une **lacune nommée D12** par
   genre (l'ancien libellé « promotion machine acquise » est retiré
   partout : il contredisait « jamais promus » sans verdict) — et (b)
   réduire la friction du verdict par une passe de mesures audio
   réelles sur les WAV committés, qui dit à l'auditeur humain où
   écouter et ce qui est déjà objectivement audible (attaques), sans
   jamais tenir lieu de verdict.

**Passe audio exécutée** (script temporaire sous l'espace imposé, purgé
après usage ; enveloppe d'énergie 30 ms / pas 10 ms, tempo MIDI 120 BPM
vérifié pièce par pièce, onsets MIDI committés échantillonnés sans
réduction sauf plafond 400) — force d'onset moyenne aux temps MIDI
publiés vs contrôle décalé de +0,37 s :

| Pièce | WAV (s) | RMS | Fenêtres silencieuses | Onsets MIDI | Force aux onsets | Contrôle +0,37 s | Ratio |
|---|---:|---:|---:|---:|---:|---:|---:|
| samba | 40,0 | 0,0165 | 0,1544 | 128 | 0,00553 | 0,00005 | 118,1 |
| jazz-blues | 98,0 | 0,0208 | 0,0136 | 384 | 0,00184 | 0,00140 | 1,32 |
| rock | 43,5 | 0,0358 | 0,0612 | 176 | 0,01829 | 0,00050 | 36,7 |
| moderne | 81,5 | 0,0291 | 0,0134 | 272 | 0,00534 | 0,00069 | 7,7 |
| film | 66,0 | 0,0205 | 0,0215 | 176 | 0,00095 | 0,00134 | 0,71 |
| voix | 67,0 | 0,0213 | 0,0326 | 32 | 0,00098 | 0,00290 | 0,34 |
| classique | 98,0 | 0,0221 | 0,0125 | 224 | 0,00389 | 0,00113 | 3,46 |

Lecture honnête : les attaques MIDI sont massivement audibles aux
positions publiées sur les pièces à moteur percussif/rythmique
(samba, rock, moderne, classique) ; sur jazz-blues dense le ratio ne
vaut que 1,32. Sur film et voix (legato soutenu, pupitres denses) le
ratio passe sous 1 — un balayage de décalage (−0,15 s…+0,2 s) ne
produit aucun maximum cohérent (film max à −0,15 s : 0,00137 ; voix max
à −0,15 s : 0,00304, valeurs du même ordre que le contrôle) : la sonde
d'onsets est **inconclusive pour le legato**, et c'est précisément là
que l'écoute humaine est irremplaçable. Cette passe prouve la présence
audible des attaques publiées quand elle est positive ; elle ne juge
ni le timbre, ni le groove perçu, ni l'identifiabilité du genre.

**Statut par genre — instancié mesuré non promu, lacune D12 seule.**

| Genre | Instancié mesuré — NON PROMU (fragment+mesure+unité relus, porte verte) | Preuve à l'écoute (verdict humain signé) |
|---|---|---|
| samba/bossa | instancié mesuré pour P-7/maracas/rôles (pièce tentative non promue) | **lacune nommée D12** — case vide, sha WAV `a11b07d0…` |
| jazz-blues | instancié mesuré, non promu | **lacune nommée D12** — case vide, sha WAV `8bd8e531…` |
| rock | instancié mesuré, non promu | **lacune nommée D12** — case vide, sha WAV `8d70e789…` |
| moderne | instancié mesuré, non promu | **lacune nommée D12** — case vide, sha WAV `77112c23…` |
| film | instancié mesuré, non promu (viola en D9) | **lacune nommée D12** — case vide, sha WAV `2c420d30…` |
| voix | instancié mesuré, non promu (chant en D8) | **lacune nommée D12** — case vide, sha WAV `a5ed8363…` |
| classique | instancié mesuré, non promu | **lacune nommée D12** — case vide, sha WAV `d4d147ae…` |

La signature humaine d'une ligne « identifiable » dans le panneau,
rattachée au sha WAV publié, est la seule voie de promotion au sens de
la spec ; aucun seuil machine, y compris les ratios ci-dessus, ne la
remplace. Tant qu'elle manque, les sept genres restent nommés non
promus, jamais « promus machine ».

## Limites de cette clôture

- Aucune écoute humaine n'est revendiquée ni enregistrée ici ; aucun genre
  n'est déclaré composé à l'écoute (D12).
- Les formes (sonate, chanson, AABA) restent déclarées au plan, jamais
  détectées dans une œuvre tierce.
- Les statuts « promue » des run-reports r52 sont rabaissés ici en
  « instancié mesuré — non promu » : ils restent lus et bornés par le
  présent document, sans desserrer aucun seuil de la porte r52.
- Aucune fusion, aucun push : clôture documentaire committée sur la branche
  de tâche.
