# r51 — Patterns samba/bossa nommés depuis les sources imposées

Périmètre : patterns et gabarit de section seulement. Aucune pièce finale ici
(tâche `r51-piece-samba`). Aucun pattern inventé : toute touche/position non
citée dans un fragment ci-dessous est une **ligne non promue nommée**, jamais
promue par analogie. Canal 9 via la table unique `anamu.midi_programs`
(`GM_PERCUSSION_KEYS`), jamais de programme mélodique sur canal 9.

Échelle déclarée commune aux patrons batterie : PPQ 480, mesure 4/4 =
1920 ticks, slot de génération pris pour une mesure (`bars_per_chord=1` dans
les exemples). Les durées de gate publiées (1/8 de slot) sont une convention
moteur r50 ; seuls les **onsets/ticks** ci-dessous sont cités par les sources.

## Patrons promus (fragment + mesure relue)

| Patron (slug publié) | Source imposée : chemin + heading exact | Touches / canaux | Positions ticks publiées |
|---|---|---|---|
| `cinq_coups_3_2_p7` | `docs/courses/berklee-online/OMPRD-386.md` — « P-7 — cinq coups par deux mesures : 3+2 ou 2+3 ne nomme pas un genre » | GM76 hi wood block, canal 9 | cycle 2 mesures (3840 ticks) : mesure 1 `0, 720, 1440` ; mesure 2 `480, 1200` rel. (absolus `2400, 3120`) |
| `cinq_coups_2_3_p7` | même heading | GM76, canal 9 | mesure 1 `0, 960` ; mesure 2 `0, 720, 1440` rel. (absolus `1920, 2640, 3360`) |
| `p7_3_2_gm42_superpose` | même heading (les deux lignes y sont superposées : GM42 huit croches/mesure + GM76 cinq coups) | GM42 closed hi-hat + GM76, canal 9 | GM42 : `0,240,…,1680` par mesure ; GM76 : ticks 3-2 ci-dessus |
| `p7_2_3_gm42_superpose` | même heading | GM42 + GM76, canal 9 | GM42 idem ; GM76 : ticks 2-3 ci-dessus |
| `pr5_maracas_huit` | `docs/courses/berklee-online/OMPRD-386.md` — « Témoin PR-5 — changer la percussion sans changer les attaques ni la dynamique numérique » (bloc B : GM70 Maracas, huit attaques égales par mesure) | GM70 maracas, canal 9 | `0,240,480,720,960,1200,1440,1680` par mesure |
| `pr5_claves_huit` | même heading (bloc C : GM75 Claves) | GM75 claves, canal 9 | même grille huit attaques égales |
| `montuno_mg_ostinato_md_variation` | `docs/courses/berklee-online/OPIAN-300.md` — « Q1 — Une main peut soutenir le cycle pendant que l’autre transforme la phrase » | piano, lignes séparées (voir décision mains) | aucun tick/pitch source : rôles par ligne seulement (ci-dessous) |

Décision nommée sur la clave : la source P-7 interdit explicitement
d'appeler ces cinq coups « la clave traditionnelle 3-2 » ou « 2-3 ». Les
slugs publiés sont donc `cinq_coups_*_p7` (alias d'entrée `clave_3_2` /
`clave_2_3` acceptés, jamais republiés comme authentiques).

### Montuno dissocié : cellules distinctes par ligne

Fragment Q1 (OPIAN-300) : suivre l'ostinato de la main gauche pendant que
l'autre main transforme la phrase ; en création, conserver la main gauche
tandis que la droite varie. Traduction moteur, par ligne du piano :

| Ligne (proxy) | Cellule nommée | Comportement mesuré |
|---|---|---|
| `tenor`, `bass` | `pulsation` (ostinato MG) | même hauteur d'ancrage répétée dans le slot |
| `alto` | `arpege` (variation MD) | hauteurs variées des classes du slot |
| `soprano` | `none` (squelette séparé) | une attaque de squelette par slot |

**Décision précise `decision_mains_non_encodees_au_dela_des_lignes_separees`** :
les lignes séparées sont des proxys de rôles, pas des mains ni des doigts
encodés ; aucun doigté n'est produit (Q1 : `MIDI_PROXY` attaques,
`AUDIO_REQUIRED`/`CONTEXT_REQUIRED` pour geste et style).

## Rôles de percussion distincts par touche

Chaque touche garde son nom GM1 de la table unique `midi_programs`
(42 `closed_hi_hat`, 70 `maracas`, 75 `clave`, 76 `hi_wood_block`) et sa
grille propre ci-dessus. Une boucle d'une seule touche dans une section
visée est un **échec nommé** du garde-fou
(`analysis/validation/r51_samba_patterns_guard.py`), pas une variation.

Équivalents PR-5 : GM70/GM75/GM76 y sont des substitutions de timbre à
grille invariante. Ils ne sont **jamais rebaptisés** surdo/tamborim
(voir lignes non promues).

## Silences

Fragment : `docs/courses/berklee-online/OMPRD-386.md` — « Témoin PR-2 — une
arrivée fixe, trois préparations différentes » : frappes jusqu'au tick local
`7 080`, puis silence d'événements avant l'arrivée au tick `7 680`.
Mécanisme moteur : `silences_at_slot` (mesure entière sans événement, toutes
parties) ou patron `silence` (section tacet). Le garde-fou vérifie par
**absence d'événements** (génération + MIDI relu) dans la mesure visée.

## Gabarit de section (forme déclarée, non authentifiée)

Forme d'Intent `samba_intro_theme_variation_retour` :

| Section | Clé | Rôle | Clôture | Association type |
|---|---|---|---|---|
| S1 | `introduction` | introduction | open | `p7_3_2_gm42_superpose` |
| S2 | `theme-a` | theme | open | `p7_2_3_gm42_superpose` |
| S3 | `variation-b` | variation | middle | `pr5_maracas_huit` (variation de timbre PR-5) |
| S4 | `retour-a` | theme | final | `p7_3_2_gm42_superpose` |

Piano `montuno_mg_ostinato_md_variation` sur les quatre sections dans
l'exemple du garde-fou. Le retour A/B comme relation formelle est cité
(OPIAN-300, « Vérifier sur le retour de « Rosa morena ». » ; OCOMP-493,
« Une couleur ne se déduit pas d’un accord — Jobim », rappel A/B) ; le nom
« forme samba authentique » n'est cité par aucune source imposée : ligne
non promue, gabarit seulement.

## Lignes non promues nommées (jamais par analogie)

- `surdo_tamborim_touches_non_nommees_sources_imposees` — aucun des quatre
  fichiers imposés ne nomme surdo/tamborim ni leur touche GM.
- `teleco_teco_ticks_non_cites` — OPIAN-300 leçon 6 nomme le motif
  téléco-téco sans ticks ni touche.
- `bossa_piano_positions_accords_non_cites` — OPIAN-300, « Trier les
  indices avant de nommer le style » : rôles grave gauche / accords droite
  cités sans positions ticks ni hauteurs ; aucun patron bossa exact promu.
- `clave_traditionnelle_authentifiee` — nom interdit par P-7 pour ces
  cinq coups.
- `forme_samba_authentique` — template déclaré seulement.
- `montuno_pitches_ticks_sources_absents` — rôles par ligne seulement.

## Vérification

```
timeout 300 python3 analysis/validation/r51_samba_patterns_guard.py --countercase
```

Le garde-fou rejoue le chemin réel (Intent → plan → génération → export
MIDI type 1 relu), mesure : citations chemin+heading et ticks sources,
présence du cycle cinq coups (±1 tick) dans les sections visées, montuno
par ligne dans les mesures piano sonnantes, rôles distincts par touche,
silence total par section visée, canal 9 sans programme mélodique ; les
contre-cas (boucle une touche, clave inversée, patron inventé refusé,
absence de silence) doivent être détectés nommément.
