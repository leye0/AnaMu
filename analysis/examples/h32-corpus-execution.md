# H32 — Balayage natif du corpus pédagogique complet (unités, frontières, partitions candidates, gestes plagaux étendus)

## Matière et contrat

Balayage en lecture seule, via les détecteurs natifs uniquement, de **tous les MIDI présents sous
`docs/courses`** sur le checkout de cette branche : le noyau `functional_units` (unités fonctionnelles
candidates et candidates plagales, sur ancres ordinaires de coattaque ≥ 3 classes de hauteurs puis sur
ancres pont = ordinaires + arrivées cadentielles racine-tierce promues), les `boundary_relations`
(confrontations de frontières candidates), les partitions candidates U.S.H.
(`ush_candidate_partitions`, via le détecteur `jazz_voicing_context`) et les gestes plagaux étendus
(`surrounding_tonic` et paires isolées `isolated_preparation_tonic`).

Script : `analysis/validation/h32_corpus_sweep.py` — workflow lecture seule :
`.github/workflows/h32-corpus-execution.yml` (permissions `contents: read`, checkout sans credentials
persistés, timeout borné, artefact JSON). Commande locale :

```text
python analysis/validation/h32_corpus_sweep.py --output <hors-dépôt>/h32-corpus-report.json
```

Par fichier, le JSON consigne : empreinte Git blob SHA-1 recalculée sur les octets du checkout et taille,
attaques mélodiques (canal ≠ 9, gate > 0), ancres ordinaires, base d'ancres utilisée (`anchor_basis`,
compte ordinaire, compte promu), unités fonctionnelles et candidates plagales émises sur chaque base avec
spans en ticks, toniques, modes, terminaux/formes d'ancre et degrés de préparation, nombre de relations de
frontière et statut, nombre de partitions candidates U.S.H. et statut d'énumération, budgets bloqués nommés,
et statut nommé du fichier : `observed`, `budget_blocked` ou `echec_motive`. Aucune écriture dans
`docs/courses` ; le rapport JSON complet est écrit hors dépôt (tmp), le présent fichier en est la synthèse
relue.

Ce balayage n'est pas une suite de tests et ne prouve aucune vérité indépendante : chaque comptage est la
sortie des noyaux natifs sur la base d'ancres énoncée, avec leurs budgets (4096 ancres ; 512 unités /
4096 lignes de frontière ; bornes d'énumération U.S.H.) et horizons (12 arêtes d'ancres, 4 noires par écart
d'onsets). Les limites par fichier sont conservées dans le JSON (`zero_units_note`, `blocked_budgets`,
statuts de portée) et résumées ci-dessous par catégorie.

## Résultat du balayage (240 fichiers)

Exécution locale complète, code de sortie 0, `status: complete`, aucune défaillance nommée,
~37 s. **240 fichiers balayés, 240 `observed`, 0 `budget_blocked`, 0 `echec_motive`** — aucun budget natif
n'a été atteint sur ce corpus (max 94 ancres ordinaires par fichier, très loin des 4096 ; aucune troncature
`truncated_*` ni blocage `blocked_*` relevée dans les portées unités/frontières/U.S.H.).

| Agrégat (sortie native, base énoncée) | Valeur |
|---|---:|
| Fichiers MIDI sous `docs/courses` (`*.mid`/`*.midi`) | 240 |
| Attaques mélodiques totales | 18 471 |
| Ancres ordinaires totales | 1 889 |
| Unités fonctionnelles — base ordinaire | 191 |
| Unités fonctionnelles — base pont (détecteur) | 204 |
| Candidates plagales — ordinaire = pont | 28 (5 `surrounding_tonic` + 23 isolées) |
| Relations de frontière (base pont) | 609 |
| Partitions candidates U.S.H. (base pont) | 82 |
| Fichiers avec ≥ 1 unité (fonctionnelle ou plagale) | 66 |
| Fichiers observés sans unité candidate | 174 |

L'écart ordinaire → pont (+13 unités fonctionnelles) est localisé fichier par fichier dans le JSON
(`promoted_anchor_count`, comptes des deux bases) : il provient des 8 fichiers avec promotions
(`OLART-234/cadencer-sans-conclure.mid` 1→5, `CM-212/tonicisation-ou-region-en-sol.mid` 5→9,
`MUTH-251/septieme-diminuee-quatre-destinations.mid` 4→8,
`MTE-1221/meme-touche-fa-diese-sol-bemol.mid` 4→5, et 4 fichiers où le compte fonctionnel est inchangé
malgré 1–3 promotions : `le-cor-devance-lorchestre`, `HR-211/substitution-deux-notes-guides`,
`HR-212/dominante-resout-devie-ou-glisse`, `OLART-234/meme-retour-autre-destination`).
Les candidates plagales sont identiques sur les deux bases (28 = 28, mêmes spans) : les destinations
racine-tierce promues ne créent ni ne suppriment de paire plagale sur ce corpus.

### Les 174 fichiers observés sans unité candidate — limites conservées par fichier

Un zéro n'est jamais une absence de structure musicale. Le JSON porte pour chaque fichier un
`zero_units_note` nommé ; répartition relue :

- **49 fichiers sans attaque mélodique** (aucune note canal ≠ 9 à gate > 0 ; corpus de batterie/percussion
  et exercices de clic/tempo : `OMPRD-386/*`, `OPERC-160/*`, `OCMUS-105/*`, `CM-343/*`,
  `OCOMP-485/exemple.mid`…). Les noyaux à ancres de coattaque n'ont rien à observer.
- **55 fichiers avec attaques mais aucune ancre ordinaire** (aucune coattaque à ≥ 3 classes de hauteurs) :
  lignes monodiques, dyades ou motifs sans simultanéité tertiane complète.
- **70 fichiers avec ancres mais aucune unité candidate** satisfaisant les conditions du noyau sur ce
  balayage (dont `AR-111/avant-la-barre-apres-la-barre.mid` : 414 attaques / 94 ancres, 0 candidate ;
  `CM-371` : 448/64 ; `MTE-2316/sous-les-memes-notes` : 332/48). Le détail attaques/ancres par fichier —
  et les motifs ci-dessus — est dans le JSON ; aucun de ces zéros n'est présenté comme vérité sur l'œuvre.

## Rejeu natif des neuf fichiers historiques (lot fonctionnel)

Les neuf MIDI du lot historique (`analysis/examples/functional-units-execution.md`, 2 décembre 2026) sont
rejoués nativement dans ce balayage. **Les neuf blobs correspondent exactement à la table historique, les
attaques et les ancres ordinaires sont inchangées, et le total ordinaire actuel reproduit les 21 unités
historiques (21 = 21, 9/9 fichiers).** Les écarts de périmètre sont nommés, jamais absorbés :

| Fichier | Blob hist = actuel | Att. | Anc. ord. | Unités hist. | Ord. actuel | Pont actuel | Plag. | Front. | Part. U.S.H. | Motif d'écart nommé |
|---|:-:|--:|--:|--:|--:|--:|--:|--:|--:|---|
| `berklee/HR-114/exemple.mid` | ✓ | 46 | 7 | 2 | 2 | 2 | 0 | 1 | 1 | aucun écart de compte |
| `udem/MTE-12042/exemple.mid` | ✓ | 35 | 8 | 3 | 3 | 3 | 0 | 3 | 2 | aucun écart de compte |
| `berklee/CM-212/exemple.mid` | ✓ | 15 | 5 | 2 | 2 | 2 | 0 | 1 | 2 | aucun écart de compte |
| `mcgill/MUTH-151/exemple.mid` | ✓ | 26 | 6 | 2 | 2 | 2 | 0 | 1 | 2 | aucun écart de compte |
| `udem/MTE-12041/exemple.mid` | ✓ | 34 | 8 | 2 | 2 | 2 | 0 | 1 | 1 | aucun écart de compte |
| `berklee/HR-112/exemple.mid` | ✓ | 35 | 7 | 3 | 3 | 3 | 0 | 3 | 2 | aucun écart de compte |
| `udem/MTE-1220/exemple.mid` | ✓ | 17 | 4 | 1 | 1 | 1 | 0 | 0 | 1 | aucun écart de compte |
| `mcgill/MUTH-150/exemple.mid` | ✓ | 16 | 4 | 1 | 1 | 1 | 0 | 0 | 1 | aucun écart de compte |
| `berklee/HR-212/dominante-resout-devie-ou-glisse.mid` | ✓ (`592bfb03…`) | 100 | 23 | 5 | 5 | 5 | 0 | 10 | 1 | 1 ancre promue (pont) : le compte fonctionnel reste 5, mais le terminal de l'unité [5760, …] passe de `open_dominant` (ordinaire, fin 9600) à `tonic_arrival` (pont, fin 11520) — motif nommé `bridge_promotes_1_anchor(s)` |

Les colonnes frontières/partitions/plagales sont le **nouveau périmètre H32** : la table historique ne
comptait que les unités fonctionnelles sur ancres ordinaires ; elles ne sont jamais fusionnées dans le
total historique. Sur ces neuf fichiers, aucune candidate plagale n'est émise (ordinaire = pont = 0).

Le pont cadentiel historique est en outre reproduit par la machinerie propre du script h29 :
**24 → 33 unités** sur les dix MIDI du pont, recomputé dans ce balayage (`h29_units_before_after_reproduced:
[24, 33]`, aucune défaillance du pont).

### Cas nommés revérifiés nativement

- **MTE-12041 — absence du faux positif C→F.** Aucune unité en fa (tonic_pc 5) sur aucune des deux bases ;
  les deux unités restent en do majeur ([0, 5760] `tonic_arrival`, [7680, 13440] `open_dominant`). Le faux
  positif historique (« I–IV lu comme V–I de IV ») ne réapparaît pas.
- **MTE-12042 — A7 en slot VI.** Dans l'unité en do majeur [0, 7680], l'ancre A7 (rang 1, tick 1920, clés
  [45, 57, 61, 64, 67]) n'a **aucun degré observé en do majeur**, porte le **slot de substitution 6 (VI)**,
  et l'intervention `applied_dominant_substitution_candidate` (indices [1, 2], degré remplacé 6 →
  destination 2, dominante locale racine 9 / septième) est émise ; l'unité en ré mineur [1920, 3840]
  (A7–Dm) est préservée à côté. Les événements et la destination locale en ré restent conservés.
- **HR-212 — arrivée détournée.** L'unité en do majeur [23040, 28800], terminal `deceptive` : dominante
  principale rang 12 au tick 26880 (G7, racine 7, qualité septième) → destination rang 13 au tick 28800,
  racine 9 (A), degré 6 en do majeur — l'arrivée détournée G7→Am après tonique antérieure est présente sur
  la base pont, et le même span est aussi émis `deceptive` sur la base ordinaire (la différence de base
  nommée de ce fichier porte sur l'unité adjacente [5760, …], voir tableau ci-dessus).

## Candidates plagales isolées nouvellement couvertes (par fichier, avec ticks)

Les paires isolées `isolated_preparation_tonic` (IV/ii–I borné, tonique en basse, sans verdict cadentiel)
sont **distinctes des unités fonctionnelles** dans tous les comptes. Sur le corpus complet : **23 paires
isolées dans 12 fichiers** (identiques sur ancres ordinaires et pont), contre 0 paire isolée dans le lot
historique de neuf fichiers (périmètre d'alors : unités fonctionnelles seules). Les 4 paires validées par
le lot plagal H32 sont revérifiées à l'identique (spans assertés par le script) ; les **19 autres paires
sont des observations nouvellement couvertes par ce balayage**, rapportées comme candidates bornées, sans
aucun verdict de cadence, de frontière de phrase ou de clôture.

| Fichier | Paires isolées (ticks) | Tonique / mode | Degrés de préparation |
|---|---|---|---|
| `berklee-online/OLART-233/meme-basse-autre-fin.mid` | [20160, 21600] | 3 / majeur | [2] |
| `berklee-online/OLART-233/meme-depart-trois-suites.mid` | [2880, 3600] ; [20160, 20880] ; [37440, 38160] | 11 / mineur | [4] |
| `berklee-online/OLART-234/le-second-theme-revient-dabord.mid` | [18240, 20160] ; [29760, 31680] | 2 / majeur | [4] |
| `berklee-online/OLART-234/meme-retour-autre-destination.mid` | [11520, 12000] ; [21120, 21600] | 0 / majeur | [4] |
| `berklee/CM-320/six-croches-deux-reliefs.mid` | [8640, 10080] ; [28800, 30240] ; [48960, 50400] ; [69120, 70560] | 0 / majeur | [4] |
| `berklee/CM-373/exemple.mid` | [13440, 15360] | 0 / majeur | [2] |
| `berklee/ET-123/exemple.mid` | [7680, 9600] | 4 / majeur | [4] |
| `berklee/HR-212/exemple.mid` | [11520, 13440] | 2 / mineur | [4] |
| `berklee/PW-111/exemple.mid` | [0, 1920] ; [5760, 7680] | 7 / majeur ; 0 / majeur | [4] |
| `mcgill/MUCO-241/exemple.mid` | [0, 1920] | 7 / majeur | [4] |
| `mcgill/MUSP-240/accelerer-quoi.mid` | [33600, 40800] ; [84000, 91200] ; [134400, 141600] ; [184800, 192000] | 4 / mineur | [4] |
| `mcgill/MUSP-240/exemple.mid` | [0, 1920] | 7 / majeur | [4] |

À titre de contrôle du périmètre distinct : les 5 candidates plagales `surrounding_tonic`
(`OEART-116/exemple` [0, 3840] ; `OLART-234/meme-retour-autre-destination` [0, 2400] ;
`CM-211/six-quartes-trois-fonctions` [24960, 28800], [42240, 46080], [46080, 48000]) totalisent avec les
isolées les 28 candidates plagales du balayage — jamais comptées comme unités fonctionnelles (204 pont /
191 ordinaire) ni comme partitions.

Quatre fichiers n'émettent **que** des candidates plagales isolées (0 unité fonctionnelle) :
`CM-320/six-croches-deux-reliefs` (4 paires), `CM-373/exemple` (1), `PW-111/exemple` (2),
`MUSP-240/accelerer-quoi` (4). Ils sont `observed` avec unités plagales, pas des échecs.

## Unités, frontières et partitions par fichier (fichiers avec candidates)

66 fichiers émettent au moins une candidate (fonctionnelle ou plagale) sur la base pont. Le JSON porte le
détail complet par fichier (spans, toniques, modes, terminaux) ; le tableau ci-dessous en est la synthèse
relue (F = fonctionnelles pont, P = plagales pont, Fₒ = fonctionnelles ordinaires, B = relations de
frontière, U = partitions candidates U.S.H.) :

| Fichier | Att. | Anc. ord. | Prom. | Fₒ→F | P | B | U |
|---|--:|--:|--:|--:|--:|--:|--:|
| `berklee-online/OCOMP-367/exemple.mid` | 100 | 20 | 0 | 7→7 | 0 | 21 | 4 |
| `berklee-online/OEART-116/exemple.mid` | 36 | 8 | 0 | 1→1 | 1 | 1 | 1 |
| `berklee-online/OLART-233/exemple.mid` | 102 | 17 | 0 | 3→3 | 0 | 3 | 1 |
| `berklee-online/OLART-233/meme-basse-autre-fin.mid` | 118 | 19 | 0 | 3→3 | 1 | 6 | 1 |
| `berklee-online/OLART-233/meme-depart-autre-tonalite.mid` | 88 | 12 | 0 | 2→2 | 0 | 1 | 1 |
| `berklee-online/OLART-233/meme-depart-trois-suites.mid` | 338 | 65 | 0 | 8→8 | 3 | 55 | 1 |
| `berklee-online/OLART-233/une-arrivee-deux-fonctions.mid` | 67 | 10 | 0 | 4→4 | 0 | 6 | 1 |
| `berklee-online/OLART-234/cadencer-sans-conclure.mid` | 108 | 22 | 5 | 1→5 | 0 | 10 | 1 |
| `berklee-online/OLART-234/double-retour-chez-haydn.mid` | 179 | 36 | 0 | 7→7 | 0 | 21 | 1 |
| `berklee-online/OLART-234/la-meme-ligne-devient-la-basse.mid` | 94 | 16 | 0 | 1→1 | 0 | 0 | 1 |
| `berklee-online/OLART-234/la-tonique-avant-le-theme.mid` | 244 | 52 | 0 | 12→12 | 0 | 66 | 4 |
| `berklee-online/OLART-234/le-cor-devance-lorchestre.mid` | 62 | 11 | 2 | 2→2 | 0 | 1 | 1 |
| `berklee-online/OLART-234/le-second-theme-revient-dabord.mid` | 258 | 48 | 0 | 10→10 | 2 | 66 | 2 |
| `berklee-online/OLART-234/meme-retour-autre-destination.mid` | 117 | 21 | 3 | 6→6 | 3 | 36 | 4 |
| `berklee-online/OLART-234/un-motif-quatre-parcours.mid` | 400 | 56 | 0 | 8→8 | 0 | 28 | 1 |
| `berklee-online/OPERC-160/gmd-grille-1.mid` | 80 | 16 | 0 | 1→1 | 0 | 0 | 1 |
| `berklee-online/OPERC-160/gmd-grille-2.mid` | 80 | 16 | 0 | 1→1 | 0 | 0 | 1 |
| `berklee/CM-211/six-quartes-trois-fonctions.mid` | 108 | 27 | 0 | 4→4 | 3 | 21 | 1 |
| `berklee/CM-212/exemple.mid` | 15 | 5 | 0 | 2→2 | 0 | 1 | 2 |
| `berklee/CM-212/tonicisation-ou-region-en-sol.mid` | 132 | 29 | 4 | 5→9 | 0 | 36 | 2 |
| `berklee/CM-227/exemple.mid` | 17 | 4 | 0 | 1→1 | 0 | 0 | 1 |
| `berklee/CM-252/exemple.mid` | 18 | 4 | 0 | 1→1 | 0 | 0 | 1 |
| `berklee/CM-320/quatre-temps-deux-horloges.mid` | 234 | 21 | 0 | 6→6 | 0 | 15 | 1 |
| `berklee/CM-320/six-croches-deux-reliefs.mid` | 704 | 64 | 0 | 0→0 | 4 | 6 | 1 |
| `berklee/CM-373/exemple.mid` | 116 | 12 | 0 | 0→0 | 1 | 0 | 1 |
| `berklee/ET-111/exemple.mid` | 57 | 8 | 0 | 1→1 | 0 | 0 | 1 |
| `berklee/ET-123/exemple.mid` | 56 | 8 | 0 | 1→1 | 1 | 1 | 1 |
| `berklee/ET-232/exemple.mid` | 57 | 8 | 0 | 2→2 | 0 | 1 | 1 |
| `berklee/HR-112/exemple.mid` | 35 | 7 | 0 | 3→3 | 0 | 3 | 2 |
| `berklee/HR-114/exemple.mid` | 46 | 7 | 0 | 2→2 | 0 | 1 | 1 |
| `berklee/HR-211/exemple.mid` | 40 | 8 | 0 | 1→1 | 0 | 0 | 1 |
| `berklee/HR-211/substitution-deux-notes-guides.mid` | 64 | 14 | 1 | 3→3 | 0 | 3 | 1 |
| `berklee/HR-211/une-note-change-iv-majeur-mineur.mid` | 64 | 16 | 0 | 4→4 | 0 | 6 | 1 |
| `berklee/HR-212/dominante-resout-devie-ou-glisse.mid` | 100 | 23 | 1 | 5→5 | 0 | 10 | 1 |
| `berklee/HR-212/exemple.mid` | 56 | 8 | 0 | 1→1 | 1 | 1 | 1 |
| `berklee/HR-213/exemple.mid` | 30 | 6 | 0 | 1→1 | 0 | 0 | 1 |
| `berklee/HR-216/exemple.mid` | 45 | 9 | 0 | 2→2 | 0 | 1 | 1 |
| `berklee/ISKB-211/exemple.mid` | 36 | 8 | 0 | 2→2 | 0 | 1 | 1 |
| `berklee/PW-111/exemple.mid` | 64 | 8 | 0 | 0→0 | 2 | 1 | 1 |
| `mcgill/MUCO-241/exemple.mid` | 66 | 8 | 0 | 1→1 | 1 | 1 | 1 |
| `mcgill/MUCO-360/grandir-sans-courir.mid` | 579 | 40 | 0 | 10→10 | 0 | 45 | 1 |
| `mcgill/MUIN-283/exemple.mid` | 34 | 3 | 0 | 1→1 | 0 | 0 | 1 |
| `mcgill/MUSP-140/exemple.mid` | 20 | 4 | 0 | 1→1 | 0 | 0 | 1 |
| `mcgill/MUSP-171/exemple.mid` | 21 | 4 | 0 | 1→1 | 0 | 0 | 1 |
| `mcgill/MUSP-240/accelerer-quoi.mid` | 348 | 20 | 0 | 0→0 | 4 | 6 | 1 |
| `mcgill/MUSP-240/exemple.mid` | 34 | 4 | 0 | 1→1 | 1 | 1 | 1 |
| `mcgill/MUTH-150/exemple.mid` | 16 | 4 | 0 | 1→1 | 0 | 0 | 1 |
| `mcgill/MUTH-151/exemple.mid` | 26 | 6 | 0 | 2→2 | 0 | 1 | 2 |
| `mcgill/MUTH-151/sentence-periode-hybride.mid` | 148 | 27 | 0 | 5→5 | 0 | 10 | 1 |
| `mcgill/MUTH-251/diminue-ornement-ou-dominante.mid` | 64 | 16 | 0 | 2→2 | 0 | 1 | 1 |
| `mcgill/MUTH-251/exemple.mid` | 22 | 5 | 0 | 1→1 | 0 | 0 | 1 |
| `mcgill/MUTH-251/meme-accord-deux-resolutions.mid` | 58 | 12 | 0 | 3→3 | 0 | 3 | 1 |
| `mcgill/MUTH-251/septieme-diminuee-quatre-destinations.mid` | 128 | 26 | 4 | 4→8 | 0 | 28 | 1 |
| `mcgill/MUTH-539/exemple.mid` | 28 | 4 | 0 | 1→1 | 0 | 0 | 1 |
| `udem/MCT-3011/exemple.mid` | 69 | 8 | 0 | 1→1 | 0 | 0 | 1 |
| `udem/MCT-3012/exemple.mid` | 34 | 8 | 0 | 2→2 | 0 | 1 | 1 |
| `udem/MTE-12041/exemple.mid` | 34 | 8 | 0 | 2→2 | 0 | 1 | 1 |
| `udem/MTE-12042/exemple.mid` | 35 | 8 | 0 | 3→3 | 0 | 3 | 2 |
| `udem/MTE-1220/exemple.mid` | 17 | 4 | 0 | 1→1 | 0 | 0 | 1 |
| `udem/MTE-1221/exemple.mid` | 22 | 5 | 0 | 2→2 | 0 | 1 | 2 |
| `udem/MTE-1221/meme-touche-fa-diese-sol-bemol.mid` | 64 | 15 | 1 | 4→5 | 0 | 10 | 1 |
| `udem/MTE-2210/exemple.mid` | 18 | 4 | 0 | 1→1 | 0 | 0 | 1 |
| `udem/MTE-3114/exemple.mid` | 70 | 8 | 0 | 2→2 | 0 | 1 | 1 |
| `udem/MUE-1281/exemple.mid` | 32 | 8 | 0 | 1→1 | 0 | 0 | 1 |
| `udem/MUS-2328/la-note-deja-partie.mid` | 743 | 48 | 0 | 12→12 | 0 | 66 | 1 |
| `udem/MUS-3127X/exemple.mid` | 20 | 4 | 0 | 1→1 | 0 | 0 | 1 |

*(66 lignes : la table complète avec spans détaillés est dans le JSON du balayage ; les 174 autres fichiers
sont `observed` sans candidate, motifs nommés par fichier dans le JSON.)*

## Limites consignées

- Les comptages sont des sorties des noyaux natifs sur la base d'ancres énoncée (ordinaire ≥ 3 classes, ou
  pont = ordinaire + arrivées racine-tierce promues), avec budgets et horizons du noyau. Aucun comptage
  n'est une vérité indépendante sur le répertoire, et aucun taux de couverture n'est avancé.
- Un fichier `observed` à zéro candidate signifie qu'aucune candidate ne satisfait les conditions du noyau
  sur ce balayage ; le motif par fichier distingue absence d'attaque mélodique (49), absence d'ancre de
  coattaque (55) et ancres sans candidate (70). Ce n'est jamais une absence de structure musicale.
- Aucun budget n'a bloqué ce corpus (240/240 `observed`) ; le mécanisme `budget_blocked`/`echec_motive` du
  script reste actif et nommerait tout blocage ou échec de lecture sur une autre branche du corpus.
- Les candidates plagales — entourantes ou isolées — sont des candidates bornées préparation→tonique :
  aucune cadence, frontière de phrase ni clôture n'est établie pour aucune ; les paires isolées restent
  distinctes des unités fonctionnelles dans chaque total.
- Les relations de frontière sont une géométrie d'indices d'ancres entre lectures candidates du même
  balayage ; les partitions U.S.H. candidates sont des chaînes maximales compatibles. Ni les unes ni les
  autres n'établissent frontière de phrase, segmentation globale, centre tonal ou modulation ; les lectures
  concurrentes sont conservées sans fusion (`phrase_boundary`/`global_segmentation` restent
  `not_established`, vérifié par fichier par le script).
- Les empreintes sont les SHA-1 Git blob recalculées sur les octets de ce checkout ; elles vérifient les
  neuf blobs historiques et consignent l'état courant du corpus sans promouvoir le statut d'aucun fichier.
- Aucune suite de tests unitaires ; la preuve est l'exécution musicale relue ci-dessus (balayage complet +
  rejeu des neuf fichiers + reproduction 24→33 + cas nommés), dans le périmètre des 240 MIDI pédagogiques
  du dépôt. Le workflow GitHub Actions dédié rejoue le même balayage sur le checkout de la branche
  (artefact JSON), sans publication ni fusion.

