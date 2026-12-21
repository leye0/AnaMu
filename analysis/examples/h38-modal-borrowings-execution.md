# H38 — Candidats d’emprunt non fonctionnels dans les spans modaux jazz : preuve d’exécution

## Opération

`analysis/anamu_analysis/modal_bass_context.py` signale désormais, dans chaque span modal sur appui grave de `modal_bass_context`, les accords exacts de l’échange parallèle au centre grave (`modal_borrowing_candidates`, fonction `_frame_borrowing_candidates_for`) :

1. **Conditionnement** : rotations exactes au grave si elles existent, sinon rotations `best_by_both_observation_counts` (mêmes candidats, même seuil de cinq classes, aucun centre élu) — la collection conditionnée est celle de la rotation retenue.
2. **Échange parallèle** : majeur ↔ mineur naturel au **même centre pc que le grave** (rotation majeure-like ionien/lydian/mixolydien → mineur naturel ; rotation mineure-like dorien/phrygien/éolien/locrien → majeur), réutilisant les rôles diatoniques exacts historiques `diatonic_roles_for_scale` (triades et septièmes, aucune inversion, aucun nouveau type `Chord`).
3. **Étrangeté** : une trame du span n’est candidate que si ses classes de hauteurs ne sont pas toutes dans la collection conditionnée, tout en étant un accord exact de l’échelle source. Chaque candidat publie span de trame, identités de notes, rotation conditionnée, collection conditionnée, échelle source et centre source, rôles exacts et classes étrangères.
4. **Exclusion des variantes** : un accord aussi exact sous le mineur harmonique ou mélodique du même centre est expliqué par cette variante et n’est jamais publié comme emprunt (`variant_explanation=None` sur les candidats publiés).
5. **Support cadentiel** : lu uniquement sur la confrontation vérifiée `confront_bass_cadence` (finding `modal_bass_cadential_confrontation`) : forme stricte ou arête dominante `overlapping_span` partageant une identité de note avec la trame candidate. Une arrivée `at_span_end` ne soutient jamais un candidat. Sans support : `borrowing_colour_candidate_without_cadential_support` ; avec support : `borrowing_candidate_with_cadential_support_in_span`. Dans les deux cas `function=not_established_colours_candidate_only`, `modulation=not_established`, `center_established=False` : couleur candidate seulement, jamais fonction ni modulation établie.

Le détecteur `tonal_context` (`detectors.py`) émet le finding conjoint enrichi `modal_bass_cadential_confrontation` (les candidats y portent leur support) et un finding autonome `modal_bass_borrowing_candidates` (mêmes candidats, sans le joint), en conservant les findings séparés existants.

Script dédié : `analysis/validation/h38_modal_borrowings.py` (parcours natif borné, blobs Git revérifiés avant lecture, JSON examiné ; sorties sur stdout et `--jsonl-out` dans le répertoire tmp imposé). Ce n’est pas une suite de tests ; aucune suite n’a été créée ni exécutée. La preuve précédente `h38_cadence_confrontation.py` reste verte sur le même arbre modifié.

Classes de hauteurs : 0=do, 1=do♯, 2=ré, 3=mi♭, 4=mi, 5=fa, 6=fa♯, 7=sol, 8=la♭, 9=la, 10=si♭, 11=si.

## Résultats par témoin

### HR-214 — `docs/courses/berklee/HR-214/exemple.mid`

Blob `ba02e2c01adf996765433944420a868f5a756d28` vérifié, 64 attaques, PPQ 480. Span **[0, 15278]**, grave ré MIDI 38 (pc 2), ré dorien exacte et complète (base ionienne do, collection {0,2,4,5,7,9,11}), cadentiel strict 0, arêtes 0.

- **0 candidat d’emprunt** : toute trame du span est couverte par la collection dorienne conditionnée. Le span de référence du chantier 38 ne produit donc aucun faux candidat ; le finding autonome est publié avec `borrowing_candidate_count=0`.

### MTE-1316 — `docs/courses/udem/MTE-12042` voisin tonal, fichier `docs/courses/udem/MTE-1316/exemple.mid`

Blob `99da7bc2bc7a6dc1c507028d6c24d25989caf333` vérifié, 17 attaques, PPQ 480. Span **[0, 7680]**, grave do MIDI 36 (pc 0), aucune rotation exacte ; ionien sur do retenu (`best_by_both`, collection {0,2,4,5,7,9,11}), strict 0, arêtes 0.

- **1 candidat, sans support cadentiel** : Cm7 **[1920, 3840]**, classes {0,3,7,10}, notes `track:0:event:8,13,14,15,16` ; échelle source **mineur naturel en do**, rôle exact **degré 1** (septième mineure, intervalles [0,3,7,10]) ; classes étrangères à l’ionien conditionné : {3,10} ; `cadential_support_in_span=false`, `colour_label=borrowing_colour_candidate_without_cadential_support`, fonction non établie.

### CM-221 — `docs/courses/berklee/CM-221/trois-voix-une-descente.mid`, span [30720, 35938]

Blob `9aaa59dd4fd84bd6cc44d6dd23efcce342c3e07d` vérifié, 184 attaques, PPQ 480. Span **[30720, 35938]**, grave fa♯ MIDI 42 (pc 6), mixolydien sur fa♯ retenu (base ionienne si, collection {1,3,4,6,8,10,11}), strict 0, arêtes dominantes 8.

- **1 candidat, avec support cadentiel dans le span** : F♯m7 **[35280, 35438]**, classes {1,4,6,9}, notes `track:1:event:94`, `track:2:event:36`, `track:3:event:36`, `track:4:event:38` ; échelle source **mineur naturel en fa♯**, rôle exact **degré 1** (septième mineure) ; classe étrangère : {9} ; `cadential_support_in_span=true` via `dominant_edge_candidate_overlapping_span` (arêtes fa♯→si, septièmes, `overlapping_span` partageant les notes 36), `borrowing_candidate_with_cadential_support_in_span`. La fonction reste `not_established_colours_candidate_only` : le support cadentiel ne promeut ni fonction ni modulation.
- Les onze autres spans du fichier produisent 0 candidat (dont les spans mixolydiens exacts), ce qui borne le bruit : le candidat n’apparaît que là où l’accord exact étranger existe réellement.

### MTE-1221 — `docs/courses/udem/MTE-1221/meme-touche-fa-diese-sol-bemol.mid`, span [9600, 13440]

Blob `17700a57c7d95f4dfb825c63042113fa8970d928` vérifié, 64 attaques, PPQ 480. Span **[9600, 13440]**, grave sol MIDI 43 (pc 7), aucune rotation exacte (meilleures : ionien base 7, phrygien base 3, mixolydien base 0, éolien base 10), strict 0, arêtes 2.

- **Cm [9600, 11520] ({0,3,7}) : exclu comme variante, jamais emprunt.** Sous les rotations majeures-like retenues, il est exact en degré 4 du mineur naturel de sol — mais il est aussi exact en degré 4 du **mineur harmonique de sol** (variante du centre) : le module le retire donc des candidats sous ionien comme sous mixolydien. C’est le contre-cas exigé par le critère « expliqué par une variante du centre ».
- **G [11520, 13440] ({2,7,11}) : 2 candidats sans support**, un par rotation mineure-like retenue (éolien base 10, phrygien base 3) : échelle source **majeur en sol**, rôle exact **degré 1** (triade majeure), classe étrangère {11}, notes `track:1..4:event:17`. Support cadentiel : `false`. L’arête sol→do de cette trame est `at_span_end` (arrivée [13440, 15360]) et ne soutient donc jamais le candidat, conformément au contrat de confrontation.

## Comparaison sandwich (`tonal_context_relations`) — aucun double comptage

Le sandwich historique `parallel_minor_borrowing_candidate` exige deux arrivées de septième majeures autour de la trame (avant et après) vers la même tonique ; il ne demande ni appui grave ni span modal. Sur les six entrées mobilisées, lu sur les mêmes findings `tonal_context` :

| Entrée | Candidats modaux (spans grave) | Sandwich | Recouvrement de trames |
|---|---|---|---|
| HR-214 | 0 | 0 | — |
| MTE-1316 | 1 (Cm7 [1920,3840]) | 0 | — |
| CM-221 (12 spans) | 1 (F♯m7 [35280,35438]) | 0 | — |
| MTE-1221 | 2 (G [11520,13440] ×2 rotations) | 0 | — |
| HR-211 `une-note-change-iv-majeur-mineur.mid` | 0 (aucun span modal) | **1 : Fm [26880, 28800]**, degré 4 mineur naturel en do, hors {8}, indices [3,4,5,6,7] | disjoint |
| MTE-12042 `exemple.mid` | 0 | 0 | — |

Le témoin d’emprunt documenté du lot tonal **iv/Fm en do** (HR-211, une seule hauteur A→A♭ entre les deux phrases ; MTE-12042 C–Fm–G7–C au tick 9600, segments séparés sans span modal) reste lu par le sandwich là où il existe (HR-211 : exactement une fois) et n’est **jamais** aussi un candidat modal : ces fichiers ne produient aucun span `modal_bass_context`, donc aucun candidat modal ne peut les décompter une seconde fois. Réciproquement, aucun des quatre candidats modaux ci-dessus n’est une trame sandwich (intersection vide vérifiée fichier par fichier dans le JSON). Les deux mécanismes sont complémentaires : sand­wich = emprunt entre deux arrivées tonales ; modal = couleur d’échange parallèle dans un span d’appui grave, avec ou sans appui cadentiel.

## Limites

- Rotations conditionnelles au grave uniquement (exactes, sinon meilleures par comptes) ; même collection, autres centres possibles. Centre modal, centre tonal, fonction et modulation restent `not_established` partout, y compris sur le candidat CM-221 pourvu d’un support cadentiel.
- Seul l’échange parallèle majeur↔mineur naturel au centre grave est traité, avec les rôles exacts historiques ; les variantes harmonique/mélodique servent uniquement d’explication excluante, jamais de source d’emprunt.
- Le support cadentiel exige recouvrement du span **et** identité de note partagée avec la trame candidate ; une arête ou forme `at_span_end` ne soutient rien.
- Preuve bornée aux six entrées citées (blobs revérifiés) ; aucune généralisation au répertoire, aucun centre établi.
