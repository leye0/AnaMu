# r51 — Patterns rock nommés : riff écrit, batterie complète, basse pontée, structure chanson

Tâche `r51-patterns-rock` (chantier 51) : patrons de style **composés nommément** depuis la
matière du dépôt, sans recyclage de squelette. Périmètre : patrons et gabarit seulement ;
la pièce finale est la tâche `r51-piece-rock`, qui relit ces patrons publiés.

## Sources imposées (fragments cités, lecture seule)

- **MHIS-322** (`docs/courses/berklee/MHIS-322.md:13`) : transcrire la forme **couplet/refrain**
  et les entrées de **guitare/basse/batterie** ; ne pas classifier le genre sur un seul rythme.
- **MHIS-322** (`docs/courses/berklee/MHIS-322.md:35`) : fenêtre d’**introduction et de couplet**
  (motif repris par groupes contre la batterie) ; sections en 4/4 sans cette opposition.
- **MLAN-335** (`docs/courses/berklee/MLAN-335.md:13`) : relever **couplets, reprises,
  développements instrumentaux** et changements de mesure éventuels ; comparer rythme et
  harmonie à leurs fonctions formelles.
- **MLAN-335** (`docs/courses/berklee/MLAN-335.md:15`) : composer une pièce rock originale où un
  **motif de couplet est développé** dans une texture contrastante, transition vérifiable.
- **MLAN-233** (`docs/courses/berklee/MLAN-233.md:15`) : composer une **phrase rock originale**,
  essayer deux articulations et vérifier au son l'accentuation (MIDI_PROXY : bends/pauses non
  encodés par ces patrons, jamais promus).
- **OPERC-160** (`docs/courses/berklee-online/OPERC-160.md:28`) : grosse caisse aux temps 1 et 3,
  caisse claire accentuée aux temps 2 et 4, charleston en croches ; touches GM38/42/44/46 nommées.
- **OMPRD-386** (`docs/courses/berklee-online/OMPRD-386.md:26`) : batterie de deux mesures,
  kick sur 1 et 3, snare sur 2 et 4, charleston sur les croches ; timing et dynamique mesurés séparément.
- **OMPRD-386** (`docs/courses/berklee-online/OMPRD-386.md:32`) : la note de basse peut coïncider
  avec le kick, intervenir avant lui, ou tenir sous sa résonance ; séparer canal percussion,
  programme de basse et métrique, mesurer les coïncidences.
- Corpus pop étiqueté rock : témoin de formes en lecture seule (catalogue `corpus/pop/README.md`),
  aucune note reprise dans les patrons ci-dessous.

## Riff écrit (guitare) — cellule répétée, variations nommées

Cellule de base `riff` : 8 croches par mesure (créneau d'une mesure), degrés d'échelle
d'accords depuis la racine du créneau `cell_degrees = [0, 0, 2, 0, 0, 2, 3, 0]`
(racine, racine, quinte, racine…), hauteurs dans les classes du créneau (aucune note étrangère).
La même cellule est réécrite à l'identique d'une mesure à l'autre dans la section concernée ;
chaque occurrence est publiée (section, créneau, position exacte, hauteurs, degrés, racine).

- `riff` — reprise exacte de la cellule ci-dessus à chaque créneau.
- `riff_transposition` — même cellule transposée de deux degrés d'échelle d'accords :
  `[2, 2, 4, 2, 2, 4, 5, 2]`, nommée et distincte de la base.
- `riff_augmentation` — cellule portée en 4 noires (durées doublées) : `[0, 0, 2, 0]`.
- `riff_fragmentation` — fragment racine/quinte seul répété : `[0, 2, 0, 2, 0, 2]` en 6 attaques
  par mesure, distinct de la base par ses degrés, ses positions publiées et son nom.

> Statut d'évidence ligne 47 : la reprise exacte, la transposition directe et la réécriture
> ordonnée sont les transformations `motif.exact_recurrence`,
> `motif.direct_pitch_transposition` et `motif.ordered_rewriting` des unités prouvées du
> vocabulaire ; le riff rock est une composition originale sous ces transformations nommées,
> pas une transcription (MLAN-233 n'atteste aucune œuvre précise).

## Basse pontée liée au riff

Patron `basse_pontee` (partie basse déclarée, canal mélodique propre, jamais le canal 9) :
ostinato d'octaves en croches `[racine, racine+12]` répétées sur la mesure — pas une nappe tenue.
Les onsets sont exactement ceux des croches du riff de la même mesure (même subdivision du
créneau) et la racine est la racine du créneau : hauteurs et onsets publiés par occurrence,
coïncidence mesurée par le garde-fou, jamais supposée.

> Statut d'évidence ligne 61 : la relation basse/kick et les coïncidences d'attaques sont
> mesurées selon OMPRD-386 (l.32) ; la pulsation de couche est `rhythm.layer_pulse_relation`
> (unité prouvée `texture_couches_synchrones`).

## Batterie complète par touches distinctes (canal 9 GM)

Patrons distincts, relus sur le canal 9 à l'export type 1, touches nominales GM1
(`anamu.midi_programs.GM_PERCUSSION_KEYS`) :

- `rock_intro` : kick 36 au temps 1, snare 38 aux temps 2 et 4, charleston fermé 42 en croches,
  charleston ouvert 46 sur le « et » du temps 4.
- `rock_couplet` : kick 36 aux temps 1 et 3 plus le « et » du temps 4, snare 38 aux temps 2 et 4,
  42 en croches sauf ouverture 46 au « et » du temps 4.
- `rock_refrain` : kick 36 aux temps 1, 3 et au « et » du temps 2, snare 38 aux temps 2 et 4,
  46 ouvert aux temps 1 et 3 sous le kick, 42 sur les autres croches.
- `rock_bridge` : kick 36 aux temps 1, 3 et au « et » du temps 4, snare 38 aux temps 2 et 4
  plus une frappe fantôme 38 au « et » du temps 1, 42 en croches sauf 46 au temps 3.

Chaque patron contient **au moins kick 36 + snare 38 + hi-hat 42/46** : une seule touche répétée
n'est jamais un groove promu — le garde-fou `--countercase` injecte ce cas et exige le rouge nommé
`r51_batterie_une_seule_touche`.

> Statut d'évidence ligne 83 : dispositions d'attaques canal 9 et contraste de clés nominales
> (`percussion.attack_layout`, `percussion.nominal_key_contrast`) relus selon OPERC-160/OMPRD-386 ;
> le numéro GM nomme la touche, jamais un geste de pied ou de main.

## Structure chanson nommée (gabarit)

Forme `song` déclarée (jamais détectée) : `intro / couplet / refrain / bridge / refrain(final)`,
positions publiées au plan (section_id, clé, rôle, mesures). MHIS-322 atteste couplet/refrain
et les entrées guitare/basse/batterie (l.13) et la fenêtre intro+couplet (l.35) ; MLAN-335
atteste couplets, reprises et développements instrumentaux (l.13), le bridge comme
développement instrumental contrastant (l.15). Aucun rôle n'est promu section détectée.

> Statut d'évidence ligne 95 : retours indépendants de section
> (`form.independent_returns`, unité prouvée du vocabulaire)
> portent les positions ; les noms intro/couplet/refrain/bridge restent des clés déclarées du
> gabarit r51, jamais une détection.

## Garde-fou

`timeout 300 python3 analysis/validation/r51_rock_patterns_guard.py --countercase` rejoue le
chemin réel (Intent `song` -> plan -> génération -> export MIDI type 1 relu canal 9) et vérifie :
riff présent dans ≥ 80 % des mesures concernées avec occurrences/variations publiées aux
positions exactes ; batterie complète 36/38/42/46 en patrons distincts relus canal 9 ;
contre-cas une seule touche = rouge nommé ; basse pontée liée au riff (hauteurs/onsets publiés) ;
structure chanson retrouvée aux positions du plan. La pièce finale (r51-piece-rock) rejoue ces
patrons via `r51_piece_rock.py --verify-patterns`.
