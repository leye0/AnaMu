# H38 — Confrontation cadence/modalité sur appui grave : preuve d'exécution

## Opération vérifiée

Le module `analysis/anamu_analysis/modal_bass_context.py` joint, sur le même
span d'appui grave récurrent produit par `modal_bass_context`, les rotations
diatoniques conditionnées au grave et deux familles cadentielles
indépendantes : les formes strictes `cadential_arrivals` (inchangées) et les
arêtes adjacentes `dominant_relation`. La jonction est temporelle
(recouvrement du span, plus la seule trame d'arrivée commençant exactement à
la fin du span) et par identités de notes communes. Le détecteur
`tonal_context` (`detectors.py`) émet ce joint sous le finding
`modal_bass_cadential_confrontation`
(`harmony.modal_bass_center + harmony.cadential_arrival_shape`) en conservant
les findings séparés. Cette tâche n'ajoute pas de second mécanisme : elle
exécute le parcours natif borné et publie la preuve manquante, fenêtre par
fenêtre. Aucun écart au contrat observé n'a exigé de correction du module
modal ni des limites du détecteur.

Script dédié : `analysis/validation/h38_cadence_confrontation.py`
(exécution native locale, blobs Git revérifiés avant lecture, JSON examiné ;
sorties sur stdout et `--jsonl-out` dans le répertoire tmp imposé). Ce n'est
pas une suite de tests ; aucune suite n'a été créée ni exécutée.

## Résultats par fenêtre

Classes de hauteurs : 0=do, 1=do♯/ré♭, 2=ré, 3=mi♭, 4=mi, 5=fa, 6=fa♯,
7=sol, 8=la♭, 9=la, 10=si♭, 11=si. Une rotation est *exacte* quand aucune
classe observée n'est étrangère à sa collection ; *complète* quand les sept
classes de la collection sont observées.

### HR-214 — `docs/courses/berklee/HR-214/exemple.mid`

Blob `ba02e2c01adf996765433944420a868f5a756d28` vérifié, 64 attaques, PPQ 480.
Span modal **[0, 15278]**, grave ré MIDI 38 (pc 2), huit appuis séparés par
des silences de 82 ticks ([0,1838] … [13440,15278]). Classes observées
{0,2,4,5,7,9,11} (collection complète).

- Candidats modaux : **ré dorien** (base ionienne do, pc 0), seule rotation
  exacte *et* complète : 0 attaque étrangère, 0 tick étranger,
  `best_by_both_observation_counts=true`. Les six autres rotations de la
  même collection ont au moins une classe étrangère (ex. ré éolien exclu
  par si naturel, 2 attaques / 3638 ticks actifs publiés au rapport du
  2 décembre).
- Comptes cadentiels : **strict 0, arêtes dominantes 0**. Aucune position
  `overlapping_span` / `at_span_end`, aucune note commune à publier.
- Lectures : `center_and_modal_function=not_established`,
  `phrase_closure=not_established`,
  `readings_independent=concurrent_readings_neither_refutes_the_other`.
  L'absence de candidat cadentiel ne réfute pas la compatibilité dorienne
  conditionnelle au grave ré.

### CM-211 — `docs/courses/berklee/CM-211/six-quartes-trois-fonctions.mid`, fenêtre [11520, 13440]

Blob `903eba91fc5867c8d6389a128cdbb040e8fef521` vérifié, 108 attaques, PPQ 480.
Appui sol MIDI 43 (pc 7), support unique [11520, 13440]. Classes observées
{0,2,4,7,11} (cinq classes, incomplète).

- Candidats modaux : ionien sur sol (base 7) et mixolydien sur sol
  (base 0), tous deux exacts (0 étrangère) mais incomplets ; aucune
  rotation complète.
- Comptes : **strict 0, arêtes dominantes 1**.
- Arête dominante : position **`at_span_end`**, dominante sol (racine pc 7)
  → cible do (pc 0), triade, ancre [12480, 13440], arrivée [13440, 15360],
  4 notes communes (`track:1..4:event:19`). La trame d'arrivée commence
  exactement à la fin du span (13440) : l'arête est publiée comme
  `at_span_end` et le finding conserve `phrase_closure=not_established` —
  elle ne clôt pas le span modal.
- Centre : `not_established`. L'appui cadentiel sol→do (le G–C du 6/4
  cadentiel de CM-211) n'est pas promu en centre modal : ni l'arête ni le
  span ne désignent sol comme centre.

### CM-211 — même fichier, fenêtre [46080, 49920] (contre-fenêtre pédale)

Appui do MIDI 48 (pc 0), support unique [46080, 49920]. Classes observées
{0,4,5,7,9} (cinq classes, incomplète).

- Candidats modaux : ionien sur do (base 0) et mixolydien sur do (base 5),
  exacts mais incomplets ; aucune rotation complète.
- Comptes : **strict 1, arêtes dominantes 1**.
- Candidat strict : position **`overlapping_span`**, dominante do (pc 0) →
  tonique candidate fa (pc 5), triade, ancre [46080, 47040], arrivée
  [47040, 48000], 8 notes communes (`track:1..4:event:53` et `:55`),
  `phrase_closure=not_established` sur le candidat comme sur le finding.
- Arête dominante : même paire (pc 0 → cible 5), `overlapping_span`, mêmes
  spans et 8 notes communes. Elle reste une arête adjacente de tendance,
  pas une forme cadentielle, et ne promeut pas fa en centre modal :
  `center_and_modal_function=not_established`.

### MTE-1221 — `docs/courses/udem/MTE-1221/meme-touche-fa-diese-sol-bemol.mid`, fenêtre [9600, 13440]

Blob `17700a57c7d95f4dfb825c63042113fa8970d928` vérifié, 64 attaques, PPQ 480.
Appui sol MIDI 43 (pc 7), support unique [9600, 13440]. Classes observées
{0,2,3,7,11} (Ger+6 / Cm/G ; contient mi♭).

- Candidats modaux : **aucune rotation exacte** (`exact=[]`,
  `complete=[]`). Les meilleures rotations (ionien base 7, phrygien base 3,
  mixolydien base 0, éolien base 10) gardent chacune une classe étrangère :
  1 attaque / 1920 ticks (pc 3 pour ionien ε mixolydien, pc 11 pour
  phrygien ε éolien).
- Comptes : **strict 0, arêtes dominantes 2**.
  - `overlapping_span` : dominante la♭ (pc 8) → cible do♯/ré♭ (pc 1),
    septième, ancre [7680, 9600], arrivée [9600, 11520], 4 notes communes
    (`track:1..4:event:15`).
  - `at_span_end` : dominante sol (pc 7) → cible do (pc 0), triade, ancre
    [11520, 13440], arrivée [13440, 15360], 4 notes communes
    (`track:1..4:event:17`). Trame d'arrivée commençant à la fin du span :
    publiée `at_span_end`, jamais comptée comme clôture du span.
- Centre et clôture : `not_established`. L'incompatibilité modale exacte
  n'annule pas les lectures dominantes, et celles-ci ne fabriquent pas de
  centre modal.

## Indépendance des deux lectures

Chaque finding joint porte
`readings_independent=concurrent_readings_neither_refutes_the_other` et les
limites du détecteur déclarent : « absence of a cadential candidate does not
refute modal compatibility, and vice versa ». Les quatre fenêtres le
montrent dans les deux sens :

- HR-214 et CM-211 [11520, 13440] : compatibilité modale exacte sans
  candidat strict (HR-214 : 0/0 ; CM-211 : arête seule, au bord) — la
  compatibilité subsiste, le centre reste `not_established`.
- CM-211 [46080, 49920] : candidat strict et arête dominantes présents
  sans que le span devienne `fa` modal ni centre :
  `center_and_modal_function=not_established`.
- MTE-1221 : aucune rotation exacte alors que deux arêtes dominantes sont
  publiées ; ni l'une ni l'autre lecture ne réfute l'autre.

## Limites

- Rotations conditionnelles au grave uniquement ; même collection, autres
  centres possibles (les `equivalent_mode_centers` restent publiés dans le
  JSON). Centre modal, centre tonal, fonction et clôture de phrase restent
  `not_established`.
- Les formes strictes réutilisent `cadential_arrivals` inchangées ; les
  arêtes dominantes réutilisent `dominant_relation` adjacente et ne sont pas
  des formes cadentielles.
- Une arrivée commençant exactement à la fin du span est `at_span_end`,
  jamais une clôture du span ; les appuis intérieurs ne sont pas étendus.
- Preuve bornée aux quatre fenêtres citées des trois MIDI ; aucune
  généralisation au répertoire, aucun centre établi.
