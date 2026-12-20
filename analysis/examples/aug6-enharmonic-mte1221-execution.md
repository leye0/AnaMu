# Lectures aug6 au cas MTE-1221 — même sonorité, deux destinations (H12)

## Périmètre, provenance, méthode

Exécution locale, en lecture seule, sur le worktree courant (base
`967641e4`). Script de parcours :
`analysis/validation/h12_aug6_enharmonic_mte1221.py` (sortie JSON relue
ci-dessous). Entrées non modifiées :

- `docs/courses/udem/MTE-1221/meme-touche-fa-diese-sol-bemol.mid` —
  64 notes, 480 ticks/noire, tranches simultanées `pitched_segments`
  (profil gm1), deux segments de huit tranches ;
- `docs/courses/udem/MTE-1221/partition-meme-touche-fa-diese-sol-bemol.musicxml`
  — témoin adjacent de la graphie écrite ;
- `analysis/examples/chromatic-context-execution.md` — preuve antérieure
  à recouper (lignes 16–17).

Méthode énoncée : les tranches documentées sont d'abord **retrouvées par
recalcul** — span et touches exacts. Le recoupement est positif pour les
deux (`prior_report_recomputed_match: true` dans la sortie JSON) :

| Segment | Tranche de l'accord | Touches recomputées | Classes |
| --- | --- | --- | --- |
| 1 | 7680–9600 ticks | 44, 51, 60, 66 | {0, 3, 6, 8} |
| 2 | 24960–26880 ticks | 44, 51, 60, 66 | {0, 3, 6, 8} |

Lignes sources de l'accord (identiques dans les deux segments) :
`track:1:channel:0` = 44 (pc 8), `track:2:channel:1` = 51 (pc 3),
`track:3:channel:2` = 60 (pc 0), `track:4:channel:3` = 66 (pc 6).
Toutes les tranches portent ces lignes (`lines` non `None`) : les
mouvements individuels sont donc calculables partout ci-dessous, sauf
pour les mouvements *attendus* de la lecture enharmonique, que le module
`aug6` ne fournit pas par ton (voir limites).

Tonalité candidate dérivée : parmi les 24 couples tonique/mode,
`aug6_pcs(Ger+6)` n'égale la collection observée {0, 3, 6, 8} que pour
**C majeur et C mineur** — mêmes classes, même graphie Ger+6
(La♭–Do–Mi♭–Fa♯), mais 6/4 différente : Sol–Do–Mi♮ (pcs {0, 4, 7}) en
majeur, Sol–Do–Mi♭ (pcs {0, 3, 7}) en mineur. Les deux restent exposées ;
le segment 1 tranche ce seul point aux classes (Mi♭ observé, Mi♮ absent).
C'est une tonalité candidate locale, pas une tonalité globale établie.

Lectures du module confrontées, côte à côte, dans les deux modes :

- **directe** : La♭→Sol, Fa♯→Sol (ouverture en octave), Do→Si, Mi♭→Ré ;
  cible V = G–B–D, pcs {2, 7, 11} ; risque de quintes parallèles signalé
  par le module pour Ger+6 dans les deux modes ;
- **via 6/4** : première jambe vers la 6/4, puis Do→Si et tierce→Ré ;
- **enharmonique** : La♭–Do–Mi♭–Sol♭ (respelling Fa♯→Sol♭), lecture
  V7/bII, cible bII = Ré♭–Fa–La♭, pcs {1, 5, 8}.

## Segment 1 — convergence vers sol, 6/4 cadentielle puis dominante

Tranche suivante (9600–11520) : touches 43, 60, 63, 67, pcs **{0, 3, 7}**
(G avec Do et Mi♭ : une sixte-quarte de tonique mineure). Tranche +2
(11520–13440) : touches 43, 59, 62, 67, pcs **{2, 7, 11}** (G–B–D, V).

| Lecture | Cible attendue (pcs) | Recoupement sur la tranche suivante | Verdict |
| --- | --- | --- | --- |
| Directe vers V | {2, 7, 11} | 1/3 ({7}) ; manquent {2, 11}, surnuméraires {0, 3} | partielle — pas de dominante immédiate |
| Via 6/4, C mineur | {0, 3, 7} | **3/3** | **exacte** |
| Via 6/4, C majeur | {0, 4, 7} | 2/3 ; manque {4} (Mi♮), surnuméraire {3} (Mi♭) | partielle |
| Enharmonique V7/bII | {1, 5, 8} | 0/3 ; manquent {1, 5, 8}, surnuméraires {0, 3, 7} | aucun recoupement |

Mouvements individuels, accord → 6/4 (par ligne `track:channel`) :

- extrêmes convergents vers Sol, concordants avec les deux lectures
  directes : basse 44→43 (−1 demi-ton, pc 8→7) et haut 66→67 (+1,
  pc 6→7) — la sixte augmentée s'ouvre bien en octave sur la classe 7 ;
- lignes médianes : `track:2` 51→60 (+9, pc 3→0) et `track:3` 60→63
  (+3, pc 0→3). Les classes {0, 3} sont toutes deux présentes dans la
  6/4 observée, mais **échangées entre les lignes** : ni le Do tenu
  attendu sur `track:3`, ni le Mi♭ tenu (C mineur) attendu sur
  `track:2` ne sont concordants ligne par ligne. La concordance 3/3 est
  donc une concordance de **collection**, pas de tenues individuelles.

Deuxième jambe, 6/4 → V : collection exacte 3/3 {2, 7, 11} ; depuis la
tranche 6/4, `track:2` Do 60→Si 59 (−1) et `track:3` Mi♭ 63→Ré 62 (−1)
sont concordants avec les rôles tonique→sensible et tierce→2 du module,
basse et haut tenus sur Sol (43→43, 67→67). Mais ces identités de ligne
à la 6/4 sont croisées par rapport à l'accord de départ (l'échange au
pas précédent) : en cumul accord→V, `track:2` fait Mi♭ 51→Si 59 (+8) et
`track:3` Do 60→Ré 62 (+2), discordants avec les mouvements directs par
rôle. La cible V de la lecture directe n'est donc atteinte qu'**en deux
pas via la 6/4**, jamais en un pas ; la lecture enharmonique reste à
0/3 sur les deux tranches.

## Segment 2 — arrivée Ré♭ majeure sans quinte observée

Tranche suivante (26880–28800) : touches 49, 53, 61, 65, pcs **{1, 5}**
(Ré♭–Fa, sans La♭).

| Lecture | Cible attendue (pcs) | Recoupement sur la tranche suivante | Verdict |
| --- | --- | --- | --- |
| Directe vers V | {2, 7, 11} | 0/3 ; manquent {2, 7, 11}, surnuméraires {1, 5} | aucun recoupement |
| Via 6/4 (mineur ou majeur) | {0, 3, 7} / {0, 4, 7} | 0/3 dans les deux modes | aucun recoupement |
| Enharmonique V7/bII respellée | {1, 5, 8} (Ré♭–Fa–La♭) | **2/3** ({1, 5}) ; manque {8} (La♭, quinte) ; aucun surnuméraire | sous-ensemble — cible incomplète observée |

Mouvements individuels observés, accord → tranche suivante (les quatre
atterrissent sur une classe de la cible bII, deux classes distinctes
seulement) : basse La♭ 44→Ré♭ 49 (+5, pc 8→1) ; `track:2` Mi♭ 51→Fa 53
(+2, 3→5) ; `track:3` Do 60→Ré♭ 61 (+1, 0→1) ; `track:4` pc 6→Fa 65
(−1, 6→5) — à la classe 6, la touche 66 partagée par Fa♯ (segment 1) et
Sol♭ (lecture enharmonique) recoit ici la résolution descendante d'une
septième respellée ; aucune ligne ne monte vers Sol. Les quatre
contrôles ligne par ligne des lectures directe et via 6/4 sont
discordants sur ce même pas (deltas +5, +2, +1, −1 contre −1/+1 attendus
aux extrêmes). Le module ne fournit **aucune table de mouvements par
ton** pour la lecture enharmonique : ces mouvements attendus sont
**inconnus** et le contrôle ci-dessus est une appartenance des classes
d'arrivée à la cible {1, 5, 8}, les mouvements observés étant listés
tels quels.

Observation secondaire, même segment `pitched_segments` (tranches
recomputées, hors arrivée immédiate) : la tranche +2 (28800–30720,
touches 44, 56, 60, 66, pcs {0, 6, 8}) reprend la sonorité sans Mi♭,
puis la tranche +3 (30720–32640, touches 49, 56, 61, 65) donne la
collection complète {1, 5, 8} de Ré♭ majeure. C'est l'arrivée
**complétée après reprise** ; elle ne change pas le constat sur
l'arrivée immédiate, Ré♭–Fa sans quinte (2/3, La♭ manquant).

## Orthographe : ce que le MIDI prouve, ce que la partition seule écrit

Le MIDI ne porte aucune graphie : la classe 6 y est indifféremment
Fa♯ ou Sol♭, et l'orthographe Ger+6 (La♭–Do–Mi♭–Fa♯) n'est **jamais
déduite du MIDI seul**. Elle est attestée uniquement par le MusicXML
adjacent, parsé par le script (mesures dont les classes égalent
exactement {0, 3, 6, 8}) :

- **mesure 5** : Fa♯4–Do4–Mi♭3–La♭2 — graphie Ger+6 écrite, celle de la
  première occurrence (segment 1) ;
- **mesure 14** : Sol♭4–Do4–Mi♭3–La♭2 — même sonorité **respellée**
  Sol♭, celle de la seconde occurrence (segment 2).

Ces deux graphies sont des preuves de partition, citées comme telles ;
le script les conserve dans la section `musicxml` de la sortie JSON,
séparée des collections MIDI. Les lectures du module (Ger+6 :
La♭–Do–Mi♭–Fa♯ ; enharmonique : La♭–Do–Mi♭–Sol♭, respelling
Fa♯→Sol♭, cible Ré♭–Fa–La♭) sont des lectures théoriques situées face à
ces témoins écrits, pas des déductions du MIDI.

## Limites reprises et portée

- Limites de `chromatic-context-execution.md` reprises telles quelles :
  pas de graphie déduite du MIDI, **aucune modulation certifiée** — « la
  lecture de septième est soutenue, sans déduire la graphie ni certifier
  une modulation » (segment 2) ; le calcul ne constitue ni audition ni
  validation musicologique indépendante.
- Les deux lectures restent exposées **côte à côte dans les deux
  segments**, sans trancher en silence : segment 1, la route via 6/4 en
  C mineur est la seule exacte aux classes (3/3 puis 3/3) et la directe
  n'atteint V qu'en cumul sur deux pas, avec échange des lignes
  médianes ; segment 2, seule la lecture enharmonique recoupe (2/3,
  quinte absente à l'arrivée immédiate). Une concordance de collection
  sur un pas ne prouve ni intention ni fonction : ce sont des lectures
  concurrentes confrontées à des collections et des lignes observées.
- Les lignes sont les correspondances `track:channel` du MIDI source,
  pas une attribution de voix universelle ; l'échange médian du
  segment 1 est rapporté tel quel. Les mouvements attendus par ton de
  la lecture enharmonique sont inconnus (non fournis par le module).
- Tonalité candidate locale C seulement, dérivée de la collection
  Ger+6 ; C majeur n'est écarté que sur la classe de la tierce de 6/4
  du segment 1 (Mi♭ observé contre Mi♮ attendu), pas comme tonalité
  globale.

## Validation exécutée

- `pip3 install -e ./analysis` (l'environnement n'a pas de binaire
  `python`, `python3`/`pip3` utilisés) : installation réussie ;
- `python3 analysis/validation/h12_aug6_enharmonic_mte1221.py` :
  sortie JSON (64 notes, recoupement des deux tranches documentées
  positif) relue et comparée au présent rapport, seuls fichiers
  ajoutés : le script et ce rapport ;
- lectures de référence du module :
  `PYTHONPATH=analysis python3 -m anamu.harmony.aug6_example` rend les
  graphies et routes citées (C majeur : Ger+6 La♭–Do–Mi♭–Fa♯, route 6/4
  Sol–Do–Mi) ; via `main(['--json'])`, la même sortie en JSON donne pour
  Ger+6 la cible directe {2, 7, 11}, la route 6/4 et la lecture
  V7/bII respellée Fa♯→Sol♭ vers Ré♭–Fa–La♭ {1, 5, 8}. Note d'exécution :
  invoqué en `-m … --json`, le `main()` historique ignore `sys.argv`
  (rendu texte) — écart constaté, module existant non modifié dans
  cette tâche.

Aucune suite de tests exécutée ni modifiée (consignes du dépôt) ;
aucun document d'entrée modifié ; aucun registre global mis à jour.
