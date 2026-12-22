# Triage des affirmations LLM — supplément calculs MIDI (chantier 102, phase A, vague 2)

**Date :** 2026-12-22 · **Branche :** `vague2/102-triage-calculs` · **Base :** `origin/main` 35027667
**Source :** `triage-affirmations.md/.json` (vague 1, inchangée, historique)
**Ce document :** `triage-calculs.md` + `triage-calculs.json` (machine)

## Objet

Le triage vague 1 a classé 132 affirmations en `unverifiable_ou_fausse`, dont une partie
avec le motif explicite « non calculé » (limites nommées : swing/micro-timing, attaques par
temps métrique, contours/cellules note à note, triades/cadences par mesure, répétitions à
l'identique, pitch-bends, vélocités fines ; cf. `limites_globales` du triage v1 et
`new_chantiers.md` §3.4).

Ce supplément **calcule réellement** ces propriétés sur les mêmes 5 chansons, en lecture
seule des MIDI tiers (`~/projects/anamu-data/pop/lot-01/items/<slug>/score.mid`, jamais
copiés dans le worktree), avec Python standard + `mido` (vérifié présent), un seul processus
séquentiel, aucun run du moteur `analyse-piece`, aucun réseau. Chaque affirmation
`unverifiable_ou_fausse` v1 reçoit **exactement une** reclassification v2 :

- `soutenue_midi_avec_calcul` — les calculs ci-dessous soutiennent le phénomène (avec valeurs) ;
- `fausse_confirmee` — les calculs contredisent l'affirmation (preuve chiffrée) ;
- `reste_inverifiable` — les calculs restent insuffisants (motif précis nommé).

Les affirmations des trois autres classes v1 ne sont pas reclassées.

**Partition (vérifiée par script) : 132 = 14 soutenues + 66 fausses confirmées +
52 restantes invérifiables.**

| Chanson | n v1 | Soutenues | Fausses confirmées | Restent invérifiables |
|---|---|---|---|---|
| royals-73be9d82a599 | 27 | 2 | 17 | 8 |
| pumpedupkicks-3bbc3682723f | 25 | 6 | 11 | 8 |
| blindinglights-d50b471f3feb | 26 | 0 | 17 | 9 |
| sorry-30d5a5650e73 | 26 | 6 | 9 | 11 |
| starships-f1c141434c3e | 28 | 0 | 12 | 16 |
| **Total** | **132** | **14** | **66** | **52** |

## Méthode et définitions (publiées avant lecture des résultats)

Toutes les secondes sont produites par la **carte de tempo écrite au fichier**
(`set_tempo` cumulée, divisée par `ticks_per_beat`) ; tous les spans sont donnés en ticks
et en secondes. Les mesures sont les fenêtres issues des signatures écrites (ici 4/4
partout, au tick 0). Aucune voix n'est identifiée : seules les **pistes/canaux déclarés**
au fichier (nom de piste, programme GM écrit) sont utilisés.

1. **Attaques par position métrique** (par piste déclarée, depuis signatures + `tpb`) :
   `on_beat` si `onset % tpb == 0` ; `odd_8th` si `onset % tpb == tpb/2` ;
   `offbeat_16th` si sur la grille des 16<sup>e</sup> hors temps et hors croche impaire ;
   `off_grid` sinon. `downbeat` = onset au début de mesure. **Syncope opérationnelle**
   (définition écrite, pas interprétation) : onset `odd_8th`/`offbeat_16th` avec
   durée `< tpb`.
2. **Contours mélodiques** (par piste déclarée) : intervalles successifs entre notes
   triées par `(start, pitch)` — % unisson, % pas de 1–2 demi-tons, % sauts > 2 demi-tons,
   |intervalle| moyen, ambitus. Flag de polyphonie = nombre maximal de notes simultanées
   sur la piste (si > 1, le « contour » mélange des voix : publié comme tel, jamais
   présenté comme une ligne).
3. **Classes de hauteur par mesure** : ensembles `pitch % 12` par fenêtre-mesure, sur
   l'ensemble des pistes et, si la règle est non ambiguë (nom contenant « bass », ou
   programme GM 32–39 sur une piste à ≤ 2 canaux), sur la piste de basse candidate.
   Répétition de grille = égalité stricte d'ensemble à lag 1/2/4/8 mesures. Nommage
   triadique : **non calculé** dans ce lot (les ensembles sont publiés, pas de labels
   d'accords).
4. **Répétitions exactes** : n-grammes `(hauteur, durée en ticks)` répétés à l'identique
   (longueur ≥ 4 notes ; compteurs len4/6/8, spans publiés pour len4, ≤ 6 exemples/piste).
   Transpositions comptées séparément : motif d'intervalles+d​urées apparaissant à
   ≥ 2 hauteurs de départ distinctes.
5. **Vélocités par piste** : min/médiane/max/moyenne/écart-type (+ distribution si ≤ 8
   valeurs distinctes).
6. **Pitch-bends et contrôleurs** : effectifs par piste/canal, min/max des valeurs
   `pitchwheel` ; effectifs des `control_change` par `(canal, contrôleur)`.
7. **Micro-timing** : écart signé en ticks de chaque onset au point de grille des
   16<sup>e</sup> le plus proche (médiane signée, médiane absolue, IQR, % exactement 0),
   par piste et par classe de position. **Mesure d'écart écrit uniquement — aucun
   « swing perçu » n'est inféré.**

Le JSON livrable contient, par chanson, ces calculs bruts bornés (pas de listes complètes
de notes) et les reclassifications par `id` reprenant les identifiants du triage v1, avec
le motif v1 conservé pour audit.

## Résultats par chanson

### Royals — royals-73be9d82a599 (347 notes, 11 pistes, tpb 480, 85 BPM écrits, 11 mesures depuis 0)

- **Cadre** : première note tick 1920 = 2,824 s ; dernière fin tick 21095 = 31,022 s.
  Toute l'échelle « 00:00… » de l'analyse LLM est décalée d'environ +2,8 s (constat v1
  confirmé et chiffré ici).
- **Attaques/contours** : Vocal Guide (tr5, 58 notes, 57–69) : syncope opérationnelle
  **34/58 = 58,6 %**, contour unisson 49,1 % / pas 28,1 % / sauts 22,8 %. Drums (tr9) :
  syncope op. 70,2 % ; pitch 35 réparti sur les 4 temps.
- **Basse** (tr3 « Fingered Bass », prog 33) : dominantes par mesure = classe 2 (Ré)
  majoritaire, retours classe 0 (Do) et 7 (Sol) — séquence par mesure `[–,2,2,0,7,2,2,0,7,2,–]`,
  répétition lag-4 des classes de basse 80 % (4/5).
- **Répétitions** : **0** motif exact len ≥ 4 sur toutes les pistes mélodiques/harmoniques
  (tr5 = 0) ; seuls les drums tr9 en ont (29 motifs len4 — cellules de batterie répétées).
- **Vélocités** : tr5 médiane 106 [71–116], tr9 médiane 96,5 [67–116], tr10 (Chords)
  toutes à 1 (vélocité nominale, non expressive).
- **Bends** : tr5 canal 3 = **96 pitch-bends** (min −8192, max 0) ; 0 partout ailleurs.
  CC1 modwheel = 88 sur tr5.

### Pumped Up the Kicks — pumpedupkicks-3bbc3682723f (4 743 notes, 11 pistes, tpb 256, 125 BPM)

- **Cadre** : tempo écrit unique 480000 µs/noire = **125,00 BPM** (pas 128) ; durée
  238,08 s ; 125 mesures depuis 0.
- **Attaques/contours** : Vocal (tr6, 221 notes) syncope op. 38,9 %, contour
  unisson 52,3 % / pas 28,2 % ; Be-ep (tr3) 42,9 % ; riff tr1 6,7 % mais 70 % `off_grid`.
- **Grille** : classes par mesure — ensemble dominant `[0,3,5,7,8,10]` ×38 ;
  répétition lag-4 des ensembles **58,3 %** (70/120), basse lag-4 **81 %** (81/100) avec
  dominantes de basse cyclant `5,8,3,10` (Fa, La♭, Mi♭, Si♭ en classes) — soutien fort
  d'une grille de 4 mesures, **sans** que le nommage triadique soit calculé ici.
- **Répétitions** : massives et partou­tées (len4 : tr5 Chorus 75 motifs, tr9 Drums 69,
  tr8 56, tr6 55…) ; transpositions multi-hauteurs présentes (tr5 : 35 motifs).
- **Vélocités** : bimodales {70, 120} sur tr2, tr6, tr9, tr10 (médiane 120) — uniformité
  extrême mesurée.
- **Micro-timing** : tr3/tr4/tr5/tr6 = **100 % exactement sur grille** (médiane 0) ;
  tr1/tr2 médiane +3 ticks (29–30 % à 0) ; tr9 médiane 0, 65,3 % à 0.
- **Bends/CC** : 0 pitch-bend sur toutes les pistes ; CC quasi nuls (5/piste).

### Blinding Lights — blindinglights-d50b471f3feb (445 notes, **1 piste physique**, 13 canaux, tpb 480)

- **Cadre** : tempos écrits alternants 93,12 / 94,21 BPM (6 événements) ; première note
  tick 2103 = 2,823 s ; durée 51,004 s ; 20 mesures. **La piste unique mélange 13 canaux**
  (max simultané = 15) : aucun calcul « par piste » ne peut y isoler une ligne sans
  ambiguïté — c'est la limite structurante de cette chanson (bass candidate = aucune).
- **Micro-timing** : médiane absolue **30 ticks**, IQR [−31, +29], seulement **0,9 %**
  d'onsets exactement sur la grille des 16<sup>e</sup> — le fichier n'est pas quantifié
  sur la grille 4/4 au tick 0 (phase décalée), ce qui contredit frontalement
  « quantification rigide » (BLI-25, BLI-40).
- **Grille** : ensembles par mesure, répétition lag-4 = **0/15** ; plus hauts ensembles
  `[0,2,3,5,7,10]` ×3 seulement. Aucun soutien à une boucle de 8 mesures à 11,2 s.
- **Répétitions** : 1 seul motif exact len4 sur toute la piste mélangée.
- **Bends** : canal 13 = 98 bends (−8192…8191) ; 1 bend nul résiduel sur 12 autres canaux.

### Sorry — sorry-30d5a5650e73 (4 707 notes, 18 pistes, tpb 192, 100 BPM)

- **Cadre** : 3 `set_tempo` identiques à 100 BPM ; durée 199,203 s ; 84 mesures.
  Nombreuses onsets à +1 tick de la grille (export) : `off_grid` massif mais médiane
  d'écart absolu = 1 tick — publié tel quel.
- **Attaques/contours** : Track 5 (prog 65, « saxophone » des annotations v1) : 424 notes,
  syncope op. **61,3 %**, contour unisson 34,0 % / pas 36,2 % / sauts 29,8 %,
  100 % sur grille. Drums Track 10 (canal 9) : pitch 32 en motif
  `pos16 3,6,11,14` répété 48×/temps — pattern de subdivision publié, mais la date
  « entrée à 00:28 » est fausse (canal présent dès 3,747 s).
- **Basse** (tr4, prog 38) : hauteurs {29,32,34,36} seulement, **pitch 34 dominant
  170/378** ; aucune classe Mi♭ (3) — évitement d'Eb en basse mesuré. Répétition lag-2
  des classes de basse 42,2 %, lag-4 51,7 %.
- **Vélocités** : Track 5 = {104, 105} sur 424 notes (σ = 0,5) — uniformité extrême ;
  Track 6 = 90 constant.
- **Bends** : canal 0 (tr3) = **301 bends**, canal 13 (tr15) = **498 bends** ; CC11 massifs
  sur tr13 (1081) et tr14 (481).

### Starships — starships-f1c141434c3e (1 353 notes, **1 piste physique**, 16 canaux, tpb 480, 125 BPM)

- **Cadre** : première note tick 2160 = 2,16 s ; durée 48,956 s ; 26 mesures. Ici aussi
  **piste unique multicanaux** (max simultané 14) : pas de lignes isolables sans règle
  d'attribution, bass candidate = aucune.
- **Drums (canal 9)** : pitch 35 sur `pos16 0,4,8,12` (8× chacun, four-on-the-floor
  mesuré), pitch 40 distribué — l'espacement du pitch 40 change bien au fil de B2
  (≈480 → 240 → 120 ticks entre ticks 33598–46919), mais aux **dates réelles** décalées,
  pas aux dates annoncées.
- **Grille** : ensembles par mesure, lag-4 = 47,6 % (10/21), ensemble dominant
  `[2,4,6,7,11]` ×7 ; `lowest_pc` par mesure presque constant 7 (Sol). Nommage
  `I–V–vi–IV` non calculé.
- **Répétitions** : 7 motifs len4 seulement sur la piste mélangée (aucun len6/8).
- **Micro-timing** : médiane abs 1 tick, 35,1 % à 0 — grille proche mais non exacte.
- **Bends** : canal 3 = 31 bends (−8192…0).

## Tableau de reclassification

Le détail par affirmation (texte, motif v1, preuve v2) est dans `triage-calculs.json`
(champ `reclassifications`, par chanson). Synthèse des soutenues (14) :

| id | phénomène soutenu (calcul) |
|---|---|
| ROY-19 | pitch-bends descendants présents (tr5 : 96 bends, −8192…0) + séquence La4→Fa#4 en ticks |
| ROY-31 | syncopes de la mélodie tr5 : 58,6 % opérationnelles |
| PUM-18 | contour Vocal tr6 syncopé, peu de sauts (uni 52 %, pas 28 %) |
| PUM-26 | distribution des pitches de batterie par position métrique (publiée) |
| PUM-27 | syncopes Vocal/riff contrastant avec la carrure batterie (opérationnel) |
| PUM-34 | vélocités bimodales {70,120} sur tr2/tr6/tr9/tr10 |
| PUM-36 | ~31 cycles de 4 mesures : 124 mesures, basse lag-4 81 %, répétitions exactes massives |
| PUM-42 | quantification 100 % sur grille (tr3–tr6) + vélocités fixes {70,120} |
| SOR-02 | subdivision syncopée en doubles-croches (tr6 61,3 %, drums 28,7 %) — hors le nom culturel |
| SOR-19 | contour « recto-tono syncopé » tr6 aux couplets réels (uni+pas = 70 %, syncope 61,3 %) |
| SOR-22 | grille de dominantes de basse par mesure compatible (pitch 34 dominant, périodes lag2/lag4) — nommage triadique hors calcul |
| SOR-31 | pitch-bends massifs (301 + 498) et grappes répétées du hook tr3 |
| SOR-34 | vélocités tr6 {104,105} sur 424 notes (σ 0,5) |
| SOR-40 | Eb absent des hauteurs de basse tr4 (dominante pitch 34) |

Les 66 `fausse_confirmee` sont dominées par trois motifs déjà présents en v1 et ici
**confirmés par calcul indépendant** : dates/échelles fausses (décalages de tempo
+2,8 s, 128 vs 125 BPM, 171 vs 93 BPM…), ambitus/bornes de tessiture contredits par les
min/max publiés, et entrées/silences de couches contredits par les premiers ticks
publiés. Les 52 `reste_inverifiable` le restent pour des motifs précis et nommés
(positions ci-dessous), pas par absence de calcul.

## Limites restantes (nommées)

1. **Aucun nommage de triades ni de fonctions cadentielles** n'est calculé dans ce lot :
   les classes de hauteur par mesure sont publiées, pas de labels `Fm`, `V–i`, `IV→I`…
   Toutes les affirmations harmoniques nommées restent donc `reste_inverifiable`, même
   quand la grille sous-jacente est périodiquement établie (PUM-23, SOR-22 partiellement
   soutenue sur les dominantes seulement, STA-19, BLI-20/22, STA-20/22, SOR-24/46).
2. **Pistes physiques uniques multicanaux** (Blinding Lights, Starships) : 0 ligne
   mélodique isolable proprement ; contours, cellules, « contre-chants » et rôles de
   batterie y restent `reste_inverifiable` faute de règle d'attribution canal→ligne
   (BLI-15/16/17/21/23, STA-14/16/17/18/23/37). Ce n'est pas un défaut du lot : le fichier
   ne contient pas l'information d'une voix.
3. **Densités/registres par fenêtre fine non publiés** dans ce lot borné (pas de tranches
   de 3 s ni de maxima densité×registre par mesure) : les affirmations de « tension
   croissante », « climax au palier », « épaississement à 00:16–00:20 » restent
   `reste_inverifiable` sauf contre-preuve v1 conservée (ROY-13/26/40, PUM-13/37,
   BLI-33/35, SOR-09/12/37, STA-33).
4. **Timbre, réverbération, groove perçu, intention** : jamais calculés — un programme
   GM écrit ou un nom de piste déclaré ne prouvent pas un timbre entendu. Bout des
   affirmations « saxophone/flûte sèche/claquante » : le phénomène MIDI sous-jacent
   (densité, bends, grille) peut être soutenu, l'identification instrumentale ne l'est
   jamais par ce calcul.
5. **Micro-timing ≠ swing perçu** : un écart à la grille est une mesure d'écriture ;
   la perception du swing exige l'audio et n'est inférée à aucun endroit ici
   (ROY-05, PUM-03 restent `reste_inverifiable` sur le ressenti, quand bien même
   l'écart écrit est mesuré).
6. **Causes** (export tronqué, parasite, fusion TiMidity…) : non démontrables par la
   lecture des notes (ROY-46/50, STA-45).

## Ce que le langage L2 pourra / ne pourra pas affirmer à partir de ces calculs

**Pourra** (traits L1 directement alimentés, avec spans/unités/effectifs) :

- attaques par position métrique et syncopes opérationnelles par piste déclarée,
  avec la définition publiée (ROY-31, PUM-18/26/27, SOR-02/19 sont le gabarit) ;
- contours statistiques par piste déclarée (unisson/pas/sauts, ambitus min/max) —
  jamais « la voix fait… » sans ligne isolée ;
- classes de hauteur par mesure, dominantes de basse par mesure, périodicité de grille
  mesurée (lag-4 à 81 % sur la basse Pumped Up the Kicks) — **sans nommer d'accords** ;
- motifs répétés à l'identique (hauteur+durée, len ≥ 4) avec spans, transpositions
  comptées séparément ;
- vélocités par piste : uniformité/fixité mesurées (PUM-34/42, SOR-34), jamais
  « expressivité » ;
- présence/effectifs de pitch-bends et de CC par canal déclaré (ROY-19, SOR-31) ;
- écarts de micro-timing écrits (médiane, dispersion, % sur grille) — formulés comme
  écarts, jamais comme swing/groove perçus ;
- entrées/présences de couches par premier tick publié, durées et mesures réelles
  (les 66 `fausse_confirmee` sont le négatif exact de ce que L2 ne doit plus jamais écrire).

**Ne pourra pas** :

- nommer une triade, une cadence ou une fonction tonale par mesure (limite 1) ;
- attribuer une ligne « voix/mélodie/contre-chant » sur une piste physique multicanaux
  (limite 2) — il faudra soit une règle d'attribution publiée et validée, soit s'abstenir ;
- affirmer un climax, une tension ou un palier dynamique sans le trait de densité fine
  correspondant (limite 3) ;
- identifier un timbre, une réverbération, une sécheresse de mix, une intention
  (limite 4) ;
- convertir un écart de micro-timing en « swing ressenti » (limite 5).

En vocabulaire du chantier 102 (§3.4) : les 14 `soutenue_midi_avec_calcul` sont des
candidats directs pour la précision du pilote (traits L1 à seuil publié) ; les 52
`reste_inverifiable` se répartissent entre trois patiences explicites — trait manquant
(1, 3 : à encoder en phase A/B avec seuil publié), information absente du fichier
(2 : rester limite nommée), propriété audio/culturelle (4, 5, 6 : limite nommée
permanente). Aucun de ces trois cas ne doit être « résolu » en abaissant le seuil de
preuve en silence.

## Reproductibilité

- Script (non committé, purgé) : `.tmp-vague2/calc.py` — `mido`, lecture seule,
  `~/projects/anamu-data/pop/lot-01/items/<slug>/score.mid`, un processus séquentiel,
  sortie intermédiaire `.tmp-vague2/calculs-raw.json` (purgée après assemblage).
- Partition vérifiée par script d'assemblage : 132 ids v1 `unverifiable_ou_fausse`,
  132 reclassifications, aucun doublon, aucun id étranger ; totaux 14/66/52.
- Fichiers v1 `triage-affirmations.md/.json` non modifiés ; aucun MIDI copié dans le
  worktree ; aucun appel moteur/réseau/LLM ; aucune suite de tests créée.
