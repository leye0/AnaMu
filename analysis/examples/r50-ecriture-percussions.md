# r50 — Écriture des percussions/batterie au canal 9 GM

Mécanisme livré par la tâche `r50-ecriture-percussions-canal9` (chantier 50) :
fin du refus systématique des parties batterie déclarées. Avant r50,
`gm_program_for("drums")` valait `None`, le canal 9 n'était alloué à personne,
`declared_part_without_line` refusait toute partie `drums`/`percussion`/
`timpani` dans `composition_generation` et `adaptateurs.midi_file_bytes`
refusait la clé percussion à l'export. Désormais :

- `anamu/midi_programs.py` alloue le canal 9 (0-based) aux clés
  `percussion`/`timpani`/`drums`, sans programme mélodique, et publie la
  table unique des touches nominales GM1 (`GM_PERCUSSION_KEYS`, numéros
  35–81). Aucune touche n'est inférée d'une hauteur mélodique : un numéro
  hors GM1 déclaré n'est jamais écrit.
- `anamu/integration/adaptateurs.py` (`_resolve_declared_parts`,
  `export_midi_notes`, `midi_file_bytes`) écrit la piste percussion en
  type 1 : nom de piste déclaré, **aucun `program_change` mélodique** sur
  le canal 9, touches-événements sur le canal 9. Une touche déclarée ou
  portée hors GM1 est perdue nommément (`touche_gm1`), jamais convertie
  en note mélodique. Une partie mélodique déclarée sur le canal 9 est
  refusée nommément ; le canal 9 n'est jamais alloué à une partie
  mélodique.
- `anamu/composition_generation.py` (`declared_part_allocation`) alloue
  une ligne batterie (`drum_line`, canal 9) aux parties déclarées
  percussion au lieu du conflit `declared_part_without_line` — qui reste
  le refus correct pour une clé mélodique inconnue sans ligne. La
  génération publie par section les patrons de batterie
  (`drum_patterns` : `canal`, `touches_gm1`, `pattern`, `slot_ids`,
  `hits` avec touches et fractions exactes) et les touches GM1 de la
  partie (`declared_parts[].drum_touches`).
- `anamu/composition_plan.py` + `composition_vocabulary.json` : patrons
  `backbeat` (GM38 temps 2 et 4), `charleston` (GM42 chaque croche +
  pédale GM44 au temps 1) et `backbeat_charleston` (superposition,
  défaut d'une partie percussion déclarée), gouvernés par les unités
  prouvées r50 `r50_batterie_canal9_dispersion` et
  `r49_percussion_dispositions` (`percussion_context` v1, témoins
  OPERC-160/OMPRD-386/OCMUS-105 de `analysis/examples/
  r50-preuves-rythme-percussion.md`). Aucun swing perçu n'est promu : les
  rapports restent ceux de la grille déclarée.
- `anamu/composition_intent.py` : la clé `drums` rejoint le vocabulaire
  `INSTRUMENTS` (aux côtés de `percussion`/`timpani` déjà présents), pour
  qu'une instrumentation déclarée avec batterie passe l'Intent réel.

## Parcours réel (rejeu par le garde-fou)

Demande réelle via `build_structured_intent` (instrumentation
`[violin, piano, drums]`) → `build_composition_plan` →
`generate_realisation` → `Realisation.export_midi` → relecture `mido` et
conversion Timidity réelle (`render_midi_stems`) :

- MIDI **type 1 relu**, 3 pistes nommées (`drums_1`, `piano_1`,
  `violin_1`) ;
- piste batterie : aucun `program_change`, 44 note-on sur le **canal 9**,
  touches **38/42/44** (38 = caisse backbeat, 42 = charleston fermé,
  44 = pédale) sur les sections S1/S2 chacune au patron
  `backbeat_charleston` publié ;
- parties mélodiques inchangées : violon **40** (canal 1 alloué après le
  canal 9 réservé), piano **0** (canal 0), relus dans le MIDI ;
- zéro `declared_part_without_line` pour la partie batterie ;
- conversion Timidity réelle au run : stem `drums_1` converti (44
  note-on relus au rapport de rendu, `programme_gm: null` — aucun
  programme mélodique —, WAV non nul) ; moteur absent = échec nommé
  `moteur_midi_absent:...` sans WAV promu (garde r46).

## Contre-cas (tous nommés, jamais silencieux)

- Clé mélodique inconnue sans programme (`instrument_inconnu_r50`) :
  refus `programme` inchangé à l'export, `declared_part_without_line`
  conservé à l'allocation.
- Touche hors GM1 déclarée (partie : `999`, nom inconnu ; événement :
  pitch 10 sur une partie drums) : perte `touche_gm1` nommée,
  événement perdu, aucune conversion mélodique.
- Partie mélodique déclarée explicitement sur le canal 9 : refus
  `canal` nommé (« canal 9 percussion réservé aux clés percussion »).
- Canal 9 mélodique injecté dans un MIDI (programme 40 sur canal 9) :
  détecté rouge par relecture du garde-fou.
- Programme mélodique déclaré sur une clé percussion : déclaré ignoré,
  aucun `program_change` mélodique écrit sur le canal 9.

## Validation

```
timeout 300 python3 analysis/validation/r50_percussion_guard.py   # 5/5 PASS
timeout 120 python3 analysis/validation/r46_midi_conversion_guard.py # 5/5 PASS (cas percussion renvoyé à r50, attendu obsolète)
timeout 300 python3 analysis/validation/r50_vocabulary_guard.py    # VERT
timeout 300 python3 analysis/validation/r47_plan_guard.py          # VERT (rejeu publié inchangé)
```

Le cas r46 `instrument_sans_programme` ne re-vérifie plus la clé
`percussion` comme refus (elle est allouée canal 9 depuis r50) ; la clé
mélodique inconnue y reste refusée nommément, et la percussion est
entièrement gardée par `r50_percussion_guard`.

Limites conservées : les touches sont des clés nominales GM1 lues/écrites
comme telles, jamais des gestes joués ; aucun concept flam/ghost/backbeat
séparé n'est promu au-delà des touches nominales citées ; le swing perçu,
le groove et le laid-back restent non promus (cf. preuves r50).
