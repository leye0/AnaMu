# r52 — Panneau de validation d'écoute humaine (delivery_only)

Livraison unique : ce panneau soumet les WAV **committés** des pièces r52 au
panneau humain. L'agent n'écoute pas pour valider et ne signe **aucun verdict** :
toutes les cases ci-dessous restent vides jusqu'au verdict explicite enregistré
dans devagent (identifiable / non identifiable par pièce). Le silence ne vaut
jamais approbation. Aucun genre jugé non identifiable n'est promu ; le motif
nommé sera consigné au bilan de clôture suivant.

Aucun nouveau run musical : les WAV sont les mixes committés (Timidity réel,
sha d'entrée = MIDI committé, vérifié par la porte r52). Validation jouée :
`timeout 300 python3 analysis/validation/r52_contenu_guard.py` → VERT
(porte contenu r52 + rejeu r51 nu + 15 sous-gardes r46–r50, 16 portes vertes,
wall total 39,625 s au rejeu consigné). Écarts du classifieur de sortie déjà
nommés à la porte r52 (classique ambigu 0,6/0,5556 marge 0,0444 ; film→classique ;
moderne→rock/funk ; voix non identifiable) : promotion machine sur profil
préalable + patterns relus, **pas** sur ces verdicts — c'est précisément
l'écoute humaine qui doit trancher ci-dessous.

## Pièces, hashes et durées publiés

| Pièce | WAV committé | Durée | sha256 WAV | sha256 MIDI d'entrée |
|---|---|---:|---|---|
| samba (tentative non promue) | `r52-samba/samba-mix.wav` | 40,0 s | `a11b07d08db24f546029e429f3826e48942802f2f9b7f2f625cab4999fdb9e3f` | `2ef7b210519bd7bf48a6be6b0a9d6bc1fa848ae10a1da8caa07d17d0c2788b86` |
| jazz-blues | `r52-jazz-blues/jazz-blues-mix.wav` | 98,0 s | `8bd8e531a974ad686ee51837722aadd3171f2b63a01d66f633998845014c3524` | `708cd71a36b62591ed2416ee9a48d5863b1e57734bf9a7e1af6ea83bcb6705e4` |
| rock | `r52-rock/rock-mix.wav` | 43,5 s | `8d70e78916e7188a99eb12ec761a03c7724044664d97f7d8cd616c5c993b109a` | `a0e865b22d78431e67371001fc50161e0600add7269297534d3030e264646bcb` |
| moderne | `r52-moderne-film-voix/moderne-mix.wav` | 81,5 s | `77112c23bebaccc044489517b08e8ed5bf6da086c392cc564225206f2c17ee9a` | `436df0f986f80d20689a197eefea5d3e80f7fbbbd31877d04da1c597b2e943a8` |
| film | `r52-moderne-film-voix/film-mix.wav` | 66,0 s | `2c420d30e6a7bdb99988f361232d6b9763f85e22290e7924ea45a42222e79bd7` | `eb4693ec8ead2bf3f1d3f499f7a83cfed6904f5ef7f4958b8fb2926dd203ab6c` |
| voix | `r52-moderne-film-voix/voix-mix.wav` | 67,0 s | `a5ed8363acc71a4a190f80022833359a447142e1bb6c37d04dc297622799204a` | `397c848c13cc1a5aa38f810d3bd03c7c0e180b14afbd5a8c54e3f0dae2231826` |
| classique | `r52-classique/classique-mix.wav` | 98,0 s | `d4d147aede481dc88bedaa44f151eaaaab061c340b20da7deef195003278ec95` | `76e3ca4e2fcddef1153f395cd1714869dcd1b734bfe5cc1c65a9759c37a689ff` |

## Critères perceptuels nommés par genre et par section annoncée

### Samba / bossa (`samba-mix.wav`, 40,0 s) — tentative non promue, jamais présentée comme samba authentique
- Groove : clave P-7 (cinq coups / 2 mesures, 3+2 ou 2+3) identifiable aux sections annoncées — S1/S4 `p7_3_2_gm42_superpose`, S2 `p7_2_3_gm42_superpose`, S3 maracas `pr5_maracas_huit` ; montuno dissocié identifiable (16/16 mesures piano).
- Couches : rôles percussifs distincts par touche canal 9 — 42 charleston P-7, 76 cinq coups, 70 maracas (surdo/tamborim non promus, nommés).
- Structure : forme déclarée intro/thème/variation/retour (A/B) retrouvée à l'écoute ; degrés I IV I I V I iii vi I V vi IV I vi ii I IV ii V I.
- Densité publiée : `generic_unproven` 0/20, corps hors intro 0/15.
- [ ] Verdict humain — identifiable / non identifiable : ______ (motif si non identifiable : ______)

### Jazz / blues (`jazz-blues-mix.wav`, 98,0 s)
- Groove : grille blues 12 mesures (I7/IV7/V7) identifiable ; walking bass audible (192 notes, couverture 1,00, approches publiées sur 48 mesures) ; comping hors temps identifiable (96 onsets, offset 320 ticks, 24 par section) ; swing écrit 2:1 identifiable (médiane 2/1 dans S1–S4).
- Couches : section rythmique distinguée — basse (walking), piano (comping), batterie charleston, violon thème/improvisation.
- Structure : AABA retrouvée — S1 thème, S2 improvisation écrite (hauteurs du thème évitées, contour conservé), S3 pont, S4 retour du thème (8 mesures identiques relues).
- Densité publiée : `generic_unproven` 0/48 du corps ; degrés répétés 4× la grille sur 48 mesures.
- [ ] Verdict humain — identifiable / non identifiable : ______ (motif si non identifiable : ______)

### Rock / funk (`rock-mix.wav`, 43,5 s)
- Groove : riff guitare identifiable et varié (riff, transposition, fragmentation, augmentation ; arpège en soutien) ; batterie complète identifiable par section — S1 `rock_intro`, S2 `rock_couplet`, S3/S5 `rock_refrain`, S4 `rock_bridge` ; basse pontée audible.
- Couches : guitare / basse / batterie distinctes (densités publiées par partie ci-dessous).
- Structure chanson retrouvée : intro → couplet → refrain → bridge → refrain (gabarit `song` déclaré).
- Densité publiée (note_on/mesure, 16 mesures/section) : S1 41,0 (guitare 96, batterie 44, basse 24), S2 33,0 (48/52/32), S3 45,0 (96/52/32), S4 34,0 (48/56/32), S5 39,0 (72/52/32) ; `generic_unproven` 0/20.
- [ ] Verdict humain — identifiable / non identifiable : ______ (motif si non identifiable : ______)

### Moderne (`moderne-mix.wav`, 81,5 s)
- Solo : flûte solo isolée identifiable sur 8 mesures (32 notes, ticks 45600–60960), les autres parties tacet/relais pendant le solo.
- Métriques : changements 4/4 → 3/4 (tick 23040) → 4/4 (tick 30240) perçus aux points nommés.
- Couches : flûte / guitare / piano / batterie distincts ; patterns publiés arpège, backbeat, charleston, pulsation, plaque, passage.
- Structure : chanson intro/couplet/refrain/bridge/refrain (40 slots) retrouvée.
- Densité publiée : 688 événements (squelette 136, figurés 552), par partie drums 248, flute 152, guitar 256, piano 32 ; onsets distincts 272.
- [ ] Verdict humain — identifiable / non identifiable : ______ (motif si non identifiable : ______)

### Film (`film-mix.wav`, 66,0 s)
- Synchro perçue aux points nommés : entrée cue (S1, tick 0, violon), entrée du pupitre grave (S1, tick 0, violoncelle), poursuite (S2 slot 3, tick 19200 / 40 quartiers, violon), révélation (S3, violon).
- Pupitres distincts audibles : violon / violoncelle / piano (viola non instanciée — limite nommée au run-report).
- Structure : 4 sections / 32 slots ; densité publiée 440 événements (squelette 128, figurés 312), onsets distincts 176.
- [ ] Verdict humain — identifiable / non identifiable : ______ (motif si non identifiable : ______)

### Voix (`voix-mix.wav`, 67,0 s)
- Tessitures audibles et distinctes : soprano barycentre 69–76 (bornes 60–79), alto 60–69 (55–69), ténor 53–60 (48–62), basse 45–57 (40–57) — toutes relues dans les bornes publiées.
- Respirations : silences vérifiés aux spans nommés (ex. soprano S1 slot 4, ticks 7680–9600 ; alto S2 slot 5).
- Relais : enchaînements entre pupitres vocaux identifiables aux sections annoncées.
- Densité publiée : 100 événements, 32 slots, 4 parties vocales (soprano 23, alto 23, ténor 23, basse 31).
- [ ] Verdict humain — identifiable / non identifiable : ______ (motif si non identifiable : ______)

### Classique (`classique-mix.wav`, 98,0 s)
- Forme sonate : exposition / développement / réexposition (S1/S2/S3) retrouvées à l'écoute ; thème 1 reconnaissable à sa réexposition (reprise violon relue 0,6875 position pour position sur 32 notes, seuil publié 0,5).
- Thèmes et cadences : thèmes distincts par région, cadences audibles aux points publiés (queue de cadence citée hors corps `generic_unproven`).
- Densité conforme aux comptes publiés : 608 événements / 48 slots (squelette 192, figurés 416), piano 432 / violon 176, onsets distincts 224 ; `generic_unproven` corps hors queue citée 1/43 (0,0233, seuil ≤ 0,25).
- [ ] Verdict humain — identifiable / non identifiable : ______ (motif si non identifiable : ______)

## Conséquences du verdict

- Genre jugé **non identifiable** : non promu, motif nommé consigné au bilan de
  clôture suivant — jamais promu par analogie ni par le seul seuil machine.
- Genre jugé **identifiable** : verdict explicite enregistré dans devagent avec
  les sections effectivement entendues ; le silence ne vaut pas approbation.
