# H07.e/H07.g — Graves doublés, tenues, interruptions, arpégiation et lignes correspondantes sur témoins réels

Confrontation de `bass.analyze_bass`, `bass.arpeggio_segments` et
`bass.corresponding_lines` (plus `bass.corresponding_voice_lines`, voir
« Écarts réels et extensions ») aux événements et tranches réels des cinq
témoins MIDI livrés par l'ingestion (`witness_midi.inventory_witness` sur
les octets `git show origin/main:`, empreintes blob vérifiées) : 848
attaques, 273 tranches aux frontières onset+offset (253 aux attaques),
graphies `convention` partout — aucune graphie de source attribuée.
Les marques de six-quarte des segments suivent la sémantique retenue par
l'inventaire des figures : collection sonnante exacte jugée `sounding`
(`SliceRecord.judge` des témoins), compatibilité écrite `None` sous
graphie convention — jamais un fait de source. Aucune étiquette de
fonction n'est déduite ici de la trace de grave ni de l'arpégiation ;
la coexistence éventuelle avec une lecture cadentielle reste du ressort
de `classification-temoins`.

Références confrontées : `analysis/examples/six-four-closure-execution.md`
et `held-bass-arpeggio-six-four-execution.md` sur `origin/main` (cas
Rameau-35 13632–13824, Rameau-3 grave tenu à partir de 17664).

## Définitions appliquées et écart localisé de la trace

`analyze_bass` retient comme ligne de grave les événements au plus une
octave au-dessus de la **plus grave hauteur globale du témoin**
(`bass_events_from`, sémantique historique déclarée) : doublures =
plusieurs registres d'une même classe attaqués à la même date ; tenues =
événement franchissant au moins deux dates de tranches sans réattaque
de la même hauteur ; interruptions = silence de cette ligne retenue
entre deux événements consécutifs.

Cet écrêtement global est un écart réel sur deux témoins, localisé
chiffres à l'appui (dates en ticks, PPQ du témoin) :

| Témoin | PPQ | Min. globale (seuil +12) | Tranches dont le grave sonnant dépasse le seuil | Interruptions de la ligne retenue | Silences sonnants (tous événements) |
|---|---:|---:|---:|---:|---|
| CM-211 | 480 | 41 (53) | 0/27 | 2 | 2 (identiques) |
| MTE-1221 | 480 | 41 (53) | 0/16 | 1 | 1 (identique) |
| Rameau-12 | 384 | 50 (62) | 0/39 | 0 | 0 |
| Rameau-3 | 384 | 38 (50) | **55/124** | 10 | 4 |
| Rameau-35 | 384 | 43 (55) | **28/67** | 13 | 2 |

Sur Rameau-3 et Rameau-35, la hauteur globale minimale est une note rare
(D2 38 à 25344 ticks ; G2 43 à 14592) : les passages où le grave sonnant
monte au-dessus du seuil (par ex. D4 dès 0 tick sur Rameau-3, D4 à 13824
sur Rameau-35) sortent de la trace. Les interruptions de la ligne
retenue y mélangent donc de vrais silences du passage et des absences
d'écrêtement ; le rapport les distingue systématiquement ci-dessous des
silences sonnants (union de tous les événements). Sur les cinq témoins,
le calcul consécutif historique coïncide avec le calcul en union sur la
ligne retenue (mêmes nombres) : aucune fausse interruption par
recouvrement n'est déclenchée ici. La sémantique retenue n'est pas
modifiée (parcours existant inchangé) ; l'écart est documenté, pas
masqué.

## Doublures de registre

| Témoin | Date (tick) | Classe | Registres actifs à l'attaque |
|---|---:|---:|---|
| Rameau-12 | 1728 (fraction 9/2) | 2 (ré) | D3 (50), D4 (62) |
| Rameau-12 | 4224 (fraction 11) | 2 (ré) | D3 (50), D4 (62) |
| Rameau-12 | 6528 (fraction 17) | 2 (ré) | D3 (50), D4 (62) |
| Rameau-35 | 14592 (fraction 38) | 7 (sol) | G2 (43), G3 (55) |

Aucune doublure de registre sur CM-211, MTE-1221, Rameau-3. Ces dates
sont aussi celles des doublures sonnantes aux dates de tranches (aucune
doublure tenue+attaquée hors dates d'attaque sur les cinq témoins).
Les doublures **à l'unisson** (même hauteur, deux pistes — fréquentes
sur Rameau-12/35, voir tenues) ne sont pas des doublures de registre et
ne sont pas comptées comme telles ; elles restent visibles par les
identités d'événements ci-dessous.

## Tenues sur plusieurs tranches

| Témoin | Tenues (événements) | Spans distincts (hauteur, dates) | Détail |
|---|---:|---:|---|
| CM-211 | 0 | 0 | — |
| MTE-1221 | 0 | 0 | — |
| Rameau-12 | 15 | 9 | 6 spans portés à l'unisson par deux pistes, 3 par une seule |
| Rameau-3 | 16 | 16 | une piste (`t4:c4`) partout |
| Rameau-35 | 10 | 5 | chaque span porté à l'unisson par `t7:c7` et `t11:c12` |

`HeldSpan` porte désormais l'`event_id` de l'événement tenu : les spans
dupliqués à l'unisson sont distinguables (avant extension, deux lignes
`C#4 2688–2880` indiscernables sur Rameau-12). Spans distincts :

- **Rameau-12** (PPQ 384) : C♯4 2688–2880 (2 tr., `t3:c3`+`t7:c7`) ·
  B3 2880–3072 (2, ×2) · A3 3840–4224 (3, ×2) · A3 4992–5184 (2,
  `t5:c5` seul) · C♯4 4992–5184 (2, ×2) · B3 5184–5376 (2, ×2) ·
  D4 5952–6336 (2, `t3:c3` seul) · A3 6144–6528 (3, ×2) · C♯4 6336–6528
  (2, `t3:c3` seul).
- **Rameau-35** : G3 0–384 (3 tr., `t7:c7`+`t11:c12`) · G3 4416–4608
  (3, ×2) · G3 7680–8064 (3, ×2) · G3 12096–12288 (3, ×2) · D3
  14400–14592 (4, ×2).
- **Rameau-3** : C♯3 4992–5184 (2) · D3 5184–5376 (2) · F♯2 7680–8448
  (5) · G2 8448–9984 (3) · G♯2 9984–11520 (5) · A2 11520–12288 (3) ·
  C3 13056–14592 (5) · A♯2 15360–16128 (5) · G2 16896–17664 (3) ·
  **A2 17664–19200 (6)** · C♯3 22272–23616 (2) · A2 23808–25344 (3) ·
  D2 25344–26112 (2) · D3 34176–34944 (2) · C3 36864–37248 (2) · D3
  37248–38016 (4).

**Cas documenté reproduit — Rameau-3, grave tenu.** L'événement
`t4:c4:m45@17664` (A2, MIDI 45) court de 17664 à 19200 ticks, franchit
6 dates de tranches (17664, 18432, 18816, 19008, 19156, 19199) sans
réattaque : il est bien tenu au-delà de 19008 comme documenté dans le
rapport de clôture, et reste le grave sonnant jusqu'à sa fin à 19200
(où D3 50 prend le relais). Aucune réattaque du grave n'est observée
entre 17664 et 19200 ; les réattaques voisines (D5 à 18816) sont des
voix supérieures, hors ligne retenue.

## Interruptions de la ligne de grave

- **CM-211** : 15360→17280 et 32640→34560 (1920 ticks chacun) —
  identiques en ligne retenue et en silence sonnant.
- **MTE-1221** : 15360→17280 (1920 ticks), identique dans les deux
  lectures.
- **Rameau-12** : **aucune** — ni dans la ligne retenue (99 événements,
  seuil 62 couvrant tout le grave sonnant) ni en silence sonnant
  (continuité 0→6912 ticks). La ligne ne s'interrompt pas ; en
  particulier autour de 4608–4992 la basse sonne continûment
  (tranches 4608, 4800, 4992…). La « trajectoire interrompue » de
  Rameau-12 documentée à 4608–4992 est un fait de résolution, pas un
  silence de la ligne de grave : aucune fausse résolution de basse
  n'est produite, et la ligne reste continue — les deux faits sont
  distingués, pas confondus.
- **Rameau-3** : ligne retenue interrompue à 3839→3840 (1 tick),
  4608→4992, 6911→6912 (1 tick), 12288→13056, 19968→20352, 20736→22272,
  26112→32640, 33408→33792, 34944→36864, 38016→38784. Silences **sonnants** (tous événements) : 767→768
  (1 tick), 28992→29184, 33408→33600, 36672→36864. L'écart entre les
  deux listes est l'écrêtement global (55 tranches au-dessus du seuil) :
  p. ex. pendant 26112→32640 la texture sonne encore au-dessus du seuil —
  ce n'est pas un silence sonnant.
- **Rameau-35** : ligne retenue interrompue à 384→768, 1344→2304,
  2688→2880, 3072→3648, 4608→5376, 5760→5952, 8064→8448, 9024→9984,
  10368→10560, 10752→11328, 12288→13056, 13440→13632, **13824→14400**.
  Silences sonnants : 2688→2880 et 10368→10560 seulement. L'interruption
  13824→14400 est l'artefact d'écrêtement le plus net : le grave sonnant
  D4 (62) court de 13824 à 14400 (tranches 13824 et 14208) mais dépasse
  le seuil 55 de la trace — la trace seule déclarerait un silence là où
  le segment arpégiant ci-dessous sonne. Écart localisé, pas de silence
  affirmé.

## Arpégiation : deux segments sur cinq témoins

| Témoin | Segment | Basse (MIDI) | Dates (ticks / fractions) | Triade exacte | Marque 6/4 |
|---|---|---|---|---|---|
| CM-211 | 1 | E3 (52) → C3 (48) | 30720 (64) → 34560 (72) | do majeur {0,4,7} | aucune |
| Rameau-35 | 1 | G3 (55) → D4 (62) | 13632 (71/2) → 13824 (36) | sol mineur {2,7,10} | 13824 |
| MTE-1221, Rameau-12, Rameau-3 | 0 | — | — | — | — |

**Cas documenté reproduit — Rameau-35.** À 13632 la tranche porte
G3×2, D4, A♯4×2, G5×2 (collection {2,7,10}, grave sol3) ; à 13824,
D4×3, G4×2, A♯4×2 (même collection, grave ré4 = quinte de sol mineur,
figure exacte 6/4 sonnante marquée à 13824). Le segment
`arpeggio_segments` retrouve exactement 13632–13824, sol3 vers ré4,
même triade {2,7,10} — conforme au rapport de clôture.

**Segment isolé, contre-cas conservé — CM-211.** Le segment E3→C3
(30720→34560) relie deux tranches de collection {0,4,7} **séparées par
le silence 32640→34560** (`SliceRecord` ne porte pas de fin ; la
consécutivité est celle de la liste des tranches). Il ne porte aucune
marque 6/4 (E3 est la tierce, C3 la fondamentale) : aucune figure n'est
fabriquée, et le segment reste un contre-cas isolé — aucune ligne
correspondante ne lui est appariée (voir ci-dessous). Limitation
déclarée : sans fin de tranche portée par `SliceRecord`, un blanc entre
deux tranches consécutives de la liste ne rompt pas le segment ; sur
ce témoin l'artefact est visible et sans conséquence de figure.

## Correspondances de lignes

`corresponding_lines` (segments de grave de tranches, même triade —
fondamentale **et** qualité — et motif de classes **identique**) :
**0 paire sur les cinq témoins**, chaque témoin portant au plus un
segment. Aucune correspondance n'est fabriquée ; le segment isolé
CM-211 reste sans paire.

La ligne de grave d'une tranche ne retient qu'une hauteur par date :
les deux lignes parallèles documentées sur Rameau-35 sont invisibles à
ce seul niveau. `corresponding_voice_lines(events, records)` regroupe,
sur les dates d'un segment, les voix (`NoteEvent.voice` = piste:canal
d'ingestion, jamais une voix musicale certifiée) qui suivent le même
motif de classes (≥2 membres distincts, chacune au plus une octave
au-dessus du grave sonnant du moment) :

- **Rameau-35, 13632–13824 — 1 correspondance** : voix `t7:c7` et
  `t11:c12`, chacune G3 (55) → D4 (62), motif (7, 2),
  `same_register=True`, `octave_related=False` — deux lignes à
  l'unisson strict sur la même collection {2,7,10}, conformes aux deux
  lignes sources (7:7 et 11:12) du rapport de clôture. La troisième
  ligne grave `t5:c5` reste sur D4 (motif (2, 2), un seul membre
  distinct) : elle n'entre pas dans la correspondance, conformément à
  sa description documentée (ré4 maintenu et réattaqué).
- **CM-211** : segment isolé porté par une seule voix (`t1:c0`,
  E3→C3) — aucune ligne parallèle, aucun appariement fabriqué.
- MTE-1221, Rameau-12, Rameau-3 : aucun segment, donc aucune
  correspondance de voix sur segment.

La correspondance à l'octave reste acceptée et déclarée là où elle se
présente au niveau segments (`octave_related`, parcours
`lignes-correspondantes` inchangé : paire à l'octave, même motif) ;
sur les témoins réels elle n'est pas observée en paire de segments.
Aucune voix n'est certifiée à partir du seul registre ou de l'ordre des
pistes : seules des identités d'événements (`t7:c7:m55@13632` →
`t7:c7:m62@13824`, `t11:c12:m55@13632` → `t11:c12:m62@13824`) et des
motifs identiques sont affirmés.

## Écarts réels et extensions de `bass.py`

Un seul fichier de code touché (`analysis/anamu/sixfour/bass.py`),
chaque extension répondant à un écart observé sur les témoins :

1. **`corresponding_voice_lines` + `VoiceLineCorrespondence`** (nouveau) :
   sans lui, les deux lignes parallèles de Rameau-35 sont invisibles
   (0 correspondance alors que le cas documenté en compte deux).
2. **`corresponding_lines` resserré** : l'ancienne acceptation d'un
   motif **renversé** comme « même motif » et l'égalité de seule
   fondamentale (qualité ignorée) pouvaient déclarer correspondantes
   deux lignes de motifs différents — contraire à la définition
   (motifs identiques, à l'octave déclarée). Aucun témoin ne déclenchait
   ces branches ; le parcours existant est inchangé.
3. **Marques 6/4 des segments au jugement de la tranche**
   (`exact_six_four(r.slice, judge=r.judge)`) : alignement sur la
   sémantique sonnante retenue pour les témoins MIDI (sur graphie
   convention le résultat est inchangé ; à 13824 la marque est
   identique avant/après).
4. **`HeldSpan.event_id`** : les tenues portées à l'unisson par deux
   pistes (Rameau-12 : 15 événements / 9 spans ; Rameau-35 : 10 / 5)
   étaient indiscernables dans la trace sérialisée.

Non modifiés, écarts localisés ci-dessus : écrêtement global de la
ligne retenue (Rameau-3/35) et consécutivité de liste des segments
(CM-211). Hors périmètre respecté : textures non simultanées (H26),
aucune lecture de fonction déduite.

## Validation exécutée

- Exécution musicale réelle locale sur les cinq témoins (octets
  `origin/main`, SHA vérifiés) : 848 attaques, 273 tranches frontières ;
  résultats ci-dessus reproduits à l'identique avant/après extension
  pour `analyze_bass`/`arpeggio_segments` (segments, doublures, tenues,
  interruptions inchangés), plus la correspondance de voix Rameau-35.
- `PYTHONPATH=analysis python3 -m anamu.sixfour` : sortie **identique**
  avant/après modification (diff vide sur les 10 cas, y compris
  `ligne-de-basse` et `lignes-correspondantes`).
- `PYTHONPATH=analysis python3.12 -m pytest tests -q` : **226 passed**
  (suite existante complète du dépôt, avant et après ; aucune suite
  créée ni modifiée, aucun workflow CI).
