# Témoins aug6 italienne/française — recherche H12 dans le répertoire réel

## Périmètre et provenance

Branche `task/17003156-30f1-423d-8404-15cf25fcee2a`, commit d'exécution
`a66bf55423019492ed25c1e30ddfa7c3793f2778`. Script
`analysis/validation/h12_aug6_witness_search.py` : balayage lecture seule des
MIDI présents à ce commit — `corpus/opera/items/*/score.mid` (439) et
`docs/courses/**/*.mid` (240), soit **679 fichiers**. Commande :
`pip install -e ./analysis` puis `python analysis/validation/h12_aug6_witness_search.py`
(sortie JSON relue ci-dessous). Workflow dédié lecture seule
`.github/workflows/h12-aug6-witnesses.yml` (artefact JSON).

Tranches simultanées : `pitched_segments` (profil gm1 explicite, comme le
moteur historique) — intervalles de touches actives ; lignes
`track:channel` non ambiguës ou inconnues (`None`). **152 919 tranches** et
**372 070 notes** examinées ; **zéro fichier illisible** (la liste des
fichiers lus et la liste vide des illisibles sont dans la sortie JSON,
section `files_read`/`files_unreadable`).

Candidats : collections exactes relatives à un tonique candidat `t` —
It {t, t+6, t+8}, Fr {t, t+2, t+6, t+8} — mêmes définitions que
`preparation_shapes` (`predominant_relations`). **1 336 collections
exactes** (1 280 It, 56 Fr ; basse sur b6 pour 928, lignes connues pour
1 176). Chaque candidat est recoupé avec `aug6_pcs`/`compare_variants` du
module `anamu.harmony.aug6` (chantier 12).

## Témoin positif — 1 (française, directe)

| Champ | Valeur |
| --- | --- |
| Fichier | `corpus/opera/items/mutopia-252-main/score.mid` |
| Span | **6720–6912 ticks** (segment 2, tranche 35) |
| Touches / pcs | [63, 67, 69, 73, 85] / {1, 3, 7, 9} ; basse pc 3 |
| Tonique candidat | **G (pc 7)** — classes {t+2, t+6, t+8, t} = Fr |
| Variante | **Fr+6**, route **directe** |
| Dominante suivante | tranche 36, span 6912–7104, racine pc 2 (D), triade, en position de racine |
| Basse b6 | oui : plus petite touche 63, pc 3 = t+8 |
| Lignes b6 ↓ | `['track:7:channel:6']` (−1 demi-ton) |
| Lignes #4 ↑ | `['track:1:channel:0', 'track:4:channel:3', 'track:9:channel:8']` (+1) |
| Appuis toniques | précédents [] / subséquents [] (aucun) |
| `line_motion_semitones` | t1/c0 +1, t4/c3 +1, t5/c4 −1, t6/c5 0, t7/c6 −1, t9/c8 +1 |

Recoupement aug6 : `aug6_pcs` en G majeur et G mineur égalent {1, 3, 7, 9}
par construction (les deux modes candidats sont conservés côte à côte) ;
graphie Fr+6 en G majeur : A–C–D–F (tons communs A–C–F) ; résolution
directe de `compare_variants` : b6→5, #4→5, 1→7, 2→2 (sans quintes
parallèles) ; lecture enharmonique concurrente : V7♭5/V (dom7♭5), cible V,
non déceptive.

Lectures concurrentes conservées côte à côte dans le même segment
(tranche 29, span 5568–5760) : une collection italienne basse sur b6 dans le
même centre candidat G — sans dominante suivante compatible, donc
quasi-candidat (ci-dessous), jamais promue. Sept préparations diatoniques
du même segment sont aussi listées dans la sortie JSON
(`competing_readings`).

## Quasi-candidats rejetés — 1 335

Une seule raison constatée à cette exécution : `sans_dominante_suivante` —
collection exacte sans succession dominante directe ou via 6/4 compatible
(`predominant_relations`). Aucun cas `collection_sans_basse_b6` ni
`recoupement_aug6_echec`, et aucun cas `ligne_inconnue` parmi les témoins
(Le champ `ligne_inconnue` reste prévu par le script pour tout témoin dont
les lignes sont `None` ; ici le seul témoin a des lignes connues.) Les
quasi-candidats sont énumérés un à un dans la sortie JSON
(`quasi_candidates`) avec fichier, span, tonique candidat, famille et
basse ; ils ne sont jamais promus en témoins.

## Portée et limites

- Tranches de touches actives seulement ; pas de réduction, pas de voix
  inférée, pas de reconstruction de ligne au-delà des correspondances
  `track:channel` non ambiguës, et canal 9 exclu (profil gm1).
- Le témoin ci-dessus est une **collection compatible + succession
  dominante observée dans le MIDI**, pas une orthographe ni une fonction
  certifiées : le fichier MIDI ne porte aucune graphie, et l'orthographe
  Fr+6 (A–C–D–F) est la lecture la plus structurée de `compare_variants`
  dans le centre candidat, pas une preuve notée. Aucune tonicité globale
  n'est affirmée : G est un centre candidat local relatif à la dominante D
  suivante, sans appui tonique adjacent.
- Un seul témoin (français, directe) sur 679 fichiers examinés ; aucune
  extrapolation au répertoire entier. L'absence de témoin italien (1 280
  collections exactes rejetées pour absence de dominante) ne prouve pas
  qu'il n'existe pas d'italienne ailleurs dans le répertoire non examiné.
- `git status` ne montre aucune modification sous `corpus/` ni
  `docs/courses/` : seuls le script, ce rapport et le workflow dédié sont
  ajoutés.
