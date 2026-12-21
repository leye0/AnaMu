# R49 — Synthèse d'écoute à juger (sans verdict)

Fichiers à écouter : `piece-moderne-mix.wav` (79,14 s, stéréo 44,1 kHz) et
`campagne.md` (table d'instanciation et relectures). MIDI relu en lecture seule
pour cette synthèse : `piece-moderne.mid` sha256
`c8ffeeb631de9b01a0bb50870007cb587a6c25bc87598a6e34f6cd66a80ff827`, programmes GM
flûte 73 / guitare 24 / piano 0, tempo 112 bpm (535714 µs), 69120 ticks,
448 notes (flûte 112, guitare 256, piano 80). Durée MIDI 77,14 s ; le WAV
ajoute ~2 s de queue de conversion Timidity.

Ce document nomme les critères perceptuels et les écarts déjà publiés dans
`campagne.md`. **Il ne contient aucun verdict d'écoute** : l'acceptation exige
le `ListeningReview` enregistré ensuite par le relecteur humain.

## Critères perceptuels à juger, par position annoncée

| Plage MIDI | Section annoncée | Métrique | À écouter / juger |
|---|---|---|---|
| 0,00–17,14 s | S1 refrain (ouvre la pièce) | 4/4 | structure d'ouverture ; flûte arpège, guitare pulsation, piano plaque ; timbres GM 73/24/0 |
| 17,14–30,00 s | S2 episode-1 (« couplet » équivalent) | 3/4 | changement de métrique perceptible à 17,14 s ; solo flûte seul (guitare et piano en silence écrit) |
| 30,00–47,14 s | S3 refrain (reprise) | 4/4 | retour du refrain annoncé ; métrique revenue à 4/4 à 30,00 s ; même figuration qu'S1 |
| 47,14–60,00 s | S4 episode-2 (« bridge » équivalent) | 3/4 | contraste d'épisode ; flûte tacet, guitare arpège, piano pulsation ; métrique 3/4 à 47,14 s |
| 60,00–77,14 s | S5 refrain final | 4/4 | retour final annoncé ; métrique 4/4 à 60,00 s ; cadence finale `authentic` relue au plan |

Densité publiée à confronter à l'écoute : 40 créneaux, 168 onsets distincts,
événements par section S1 104 / S2 24 / S3 104 / S4 96 / S5 120.

## Concepts annoncés : identifiabilité à trancher par le relecteur

Écarts déjà nommés dans `campagne.md`, à confirmer ou infirmer à l'écoute —
aucun n'est maquillé en réussite perceptuelle par cette synthèse :

- **Intro dédiée absente** : S1 refrain ouvre la pièce ; aucun équivalent
  « intro » instancié comme section.
- **`jazz.aaba_form_development`** : équivalence de forme rondo prouvée au
  plan, mais détecteur de développement AABA par comparaison de phrases absent.
- **`electroacoustic.sound_to_form_abstraction`** : seul le rendu fixe Timidity
  est instancié ; association électronique fixée/live non instanciée.
- **`guitar.idiomatic_voicings`** : seul le patron arpège est instancié ;
  doigté, résonance et relâchement non encodés au MIDI.
- **`piano.two_hand_keyboard_writing` / `piano.latin_cycle_hand_role_split`** :
  non instanciés en deux mains (piano limité à la ligne de basse déclarée).
- **`arranging.vocal_groove_relay_across_voices` / `voice.writing_tessitura_and_breath`** :
  aucune voix chantée ni texte ; relais de figuration et repos de ligne
  mélodique, jamais promus écriture vocale.
- **`rhythm.notated_grid`** : instanciation relue (32 lignes de repos), mais le
  concept détecteur reste `declare_seul` au registre r49.
- **Cadences d'épisodes** : écarts nommés `harmony.cadential_arrival_shape`
  en S2 et S4 lors de la relecture section par section.

## Verdict

Non enregistré — en attente du relecteur humain. Tout concept annoncé que
l'écoute ne rend pas identifiable doit être nommé comme écart au verdict
`ListeningReview`, jamais accepté silencieusement.
