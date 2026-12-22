# r51 — Synthèse d'écoute du panneau humain (delivery_only)

Livrable de la tâche `r51-validation-ecoute-genres`. Ce document prépare
l'écoute des cinq pièces r51 committées et **ne signe aucun verdict**.
L'acceptation est le `ListeningReview` humain enregistré ensuite dans
devagent, pièce par pièce : identifiable / non identifiable. Tout genre
jugé non identifiable reste non promu avec motif nommé ; rien n'est
accepté silencieusement. Aucun nouveau run musical n'a été exécuté.

## Relecture technique préalable (porte, pas écoute)

- `timeout 300 python3 analysis/validation/r51_contenu_guard.py` (sans
  `--verify-only`, option absente du script et rejetée) :
  `VERT porte contenu r51 : classique:promu/générique=0.0698,
  jazz-blues:promu/générique=0.0, moderne:promu/générique=0.1818,
  rock:promu/générique=0.25, samba:non_promu/générique=0.25 ;
  squelette max=0.7273 (seuil 0.8)` — exit 0. La porte relit MIDI/WAV
  committés : patterns obligatoires recalculés, batterie, squelette
  partagé 3 mesures, sha d'entrée Timidity = MIDI committé et sha de
  sortie = WAV committé, promotion par fragment exact + mesure + unité
  d'accueil. La samba y reste **non promue** (générique 0.25 au seuil
  mais écarts nommés ci-dessous).
- `timeout 300 python3 analysis/validation/r50_promotion_guard.py` :
  exit 0 (`VERT porte unique r50`, total 21.73 s, budget 600 s).

| Pièce | WAV committé | Durée relue | SHA-256 WAV (12 car.) |
|---|---|---|---|
| samba | `r51-samba/samba-mix.wav` | 40.00 s | `299acd5714dd` |
| jazz/blues | `r51-jazz-blues/jazz-blues-mix.wav` | 74.00 s | `608104705cb4` |
| rock | `r51-rock/rock-mix.wav` | 43.50 s | `045d81b4ef2d` |
| moderne | `r51-moderne-classique/moderne-mix.wav` | 81.50 s | `80763feaa8f9` |
| classique (Mozart) | `r51-moderne-classique/classique-mix.wav` | 98.00 s | `42a3e329bbde` |

Tous : 44100 Hz, stéréo, 16 bits. Programmes, canaux, touches et
signatures relus par la porte et les campagnes (voir § par pièce).

## Critères perceptuels et positions annoncées, par pièce

### 1. Samba — `r51-samba/` (tentative non promue d'emblée)

Forme déclarée `introduction / theme-a / variation-b / retour-a`,
120 bpm, 16 mesures piano, 40 s (≈8 s/section). À juger :

- Groove/clave identifiable aux sections annoncées : clave cinq-coups
  P-7 (jamais « clave traditionnelle »), 6/6 cycles à ±1 tick publiés.
- Montuno dissocié audible : 16/16 mesures piano au seuil publié.
- Percussions en rôles distincts : touches canal 9 [42, 70, 76]
  (charleston P-7, cinq-coups, maracas PR-5).
- Silence(s) perçu(s) : mesure 0 sans événement par section (publié).
- Densité conforme aux comptes publiés (generic 5/20).

Écarts déjà nommés, à confirmer ou infirmer à l'écoute (non promus) :
`surdo_tamborim_touches_non_nommees`, `teleco_teco_ticks_non_cites`,
`bossa_piano_positions_accords_non_cites`,
`clave_traditionnelle_authentifiee`, `forme_samba_authentique`,
`montuno_pitches_ticks_sources_absents`.

Verdict humain : ☐ identifiable ☐ non identifiable — motif : ______

### 2. Jazz/blues — `r51-jazz-blues/`

Trois chorus blues de 12 mesures (A/B/A), 36 mesures, 74 s (tempo non
publié au plan : positions en mesures/chorus, pas en secondes inventées).
À juger :

- Grille 12 mesures I7/IV7/V7 relue mesure par mesure (accords
  distincts I7, IV7, V7 ; aucune erreur grille plan/MIDI).
- Walking bass identifiable : 144 notes, couverture 1.00 des temps.
- Comping en contretemps : 72 onsets à 320 ticks, aucune attaque sur
  les temps publiés.
- Swing écrit identifiable : rapports two_to_one, médianes S1/S2/S3
  = 2/1 (71 paires). Le swing perçu n'est jamais inféré du MIDI.
- Section rythmique distinguée des lignes mélodiques (batterie
  présente au plan/mix ; rôles double_bass/piano/violin distincts
  aux stems hashés).

Verdict humain : ☐ identifiable ☐ non identifiable — motif : ______

### 3. Rock — `r51-rock/`

Forme chanson `intro / couplet / refrain / bridge / refrain`,
120 bpm, bornes ticks publiées par section (chacune 7680 ticks ≈ 8 s) :
S1 0–7680, S2 7680–15360, S3 15360–23040, S4 23040–30720, S5 30720–38400.
À juger :

- Riff et variations audibles : 60 occurrences, 20/20 mesures couvertes,
  patrons riff / augmentation / fragmentation / transposition nommés.
- Batterie complète (kick/snare/hat distincts) : touches [36, 38, 42, 46]
  canal 9, 4 patrons (intro/couplet/refrain/bridge).
- Basse pontée audible et liée au riff : 19 occurrences liées.
- Forme chanson retrouvée aux positions annoncées ci-dessus ;
  silence daté en intro (basse, mesure 0 de S1).

Verdict humain : ☐ identifiable ☐ non identifiable — motif : ______

### 4. Moderne — `r51-moderne-classique/moderne-mix.wav`

Forme chanson S1 intro / S2 couplet / S3 refrain / S4 bridge (silences :
drums/guitar/piano en `silence`, seule la flûte y figure) / S5 refrain,
40 slots, 81.5 s. À juger :

- Forme chanson retrouvée aux sections annoncées (tableau §moderne de
  la campagne r51-moderne-classique).
- Métriques changeantes fonctionnelles : signatures MIDI relues
  `(0, 4/4)`, `(23040 ticks, 3/4)`, `(30240 ticks, 4/4)` — le panneau
  vérifie que le changement est perçu comme métrique, pas comme rupture.
- Silences aux positions annoncées (notamment S4 bridge).
- Solo nommé : flûte seule au MIDI, 32 notes, span ticks 45600–60960
  (8 mesures) — audible comme solo aux positions annoncées.

Verdict humain : ☐ identifiable ☐ non identifiable — motif : ______

### 5. Classique / Mozart — `r51-moderne-classique/classique-mix.wav`

Forme sonate S1 exposition (16 slots) / S2 développement (16) /
S3 réexposition (16), 48 slots, 98 s, violon+piano. À juger :

- Exposition / développement / réexposition retrouvées à l'écoute.
- Thèmes et figuration violon/piano idiomatiques par instrument :
  exposition piano plaque / violon arpège ; développement piano
  pulsation / violon passage ; réexposition arpèges des deux.
- Cadences aux articulations annoncées : S1 demi-cadence (`half`,
  fin d'exposition en V relue au MIDI), S3 cadence authentique finale
  relue en I.

Verdict humain : ☐ identifiable ☐ non identifiable — motif : ______

## Règle de promotion après verdict

Un genre jugé non identifiable à l'écoute reste non promu, avec le motif
du verdict nommé dans le ListeningReview ; il n'est jamais accepté
silencieusement ni promu sur la seule porte technique. Symétriquement,
un verdict « identifiable » ne promeut que la pièce écoutée, pas le
genre en général. La samba part avec six écarts nommés (§1) : même un
verdict positif doit dire lesquels l'écoute confirme ou infirme.

## Fichiers soumis au panneau

Les quatre WAV (cinq pièces : moderne et classique partagent le dossier)
et les quatre `campagne.md` listés dans la spec de la tâche, présents et
relus ci-dessus. Reproduction de la porte : commandes §Relecture.
