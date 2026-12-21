# H36 — Rythme harmonique et parcours intégrés H28

## Périmètre et critères de clôture

Application du [DOD](../../DEFINITION_OF_DONE.md). HR-216 Q1/Q2 et HR-212 : comparer les durées de préparation, la destination, les changements de sonorité et le rapport forme-harmonie. Les profils de H34, les réductions H26 et les relations de dominante préexistantes fournissent les primitives. Les opérations essentielles sont : durée et position métrique d'une collection compatible, réattaque ou changement de basse sans changement de collection, changement de collection avec rapport de durées, trajectoire de dominante et distinction entre tranches littérales et projections, silence explicite et incertitude. La perception des accents ou la durée exacte d'une fonction structurelle sous des ornements complexes ne sont pas établies par ces seules mesures.

`harmonic_rhythm.py` réutilise les gabarits du moteur et les fenêtres de réduction H26. Les collections exactes adjacentes identiques sont regroupées, même si la basse enregistrée change ; les notes, tranches, lectures concurrentes et dates d'attaque restent disponibles. Les passages non interprétés et les silences ne sont pas remplis. La position est une fraction exacte de la mesure encodée, pas un accent perçu. Les relations de dominante adjacentes réutilisent `dominant_relation`. Une seconde passe utilise `linked_anchors`, `gap_between`, `rooted_dominant` et `tonic_shapes` : les queues de relâchement et silences courts sont explicités, aucune collection intermédiaire étayée n'est sautée. Une comparaison de réarticulation ne fusionne pas des périodes séparées par un silence. Une dominante peut mener à une autre dominante. Les durées concernent les collections réellement observées ou projetées, non une durée certaine de fonction. Le même profil peut évaluer une réalisation proposée en composition.

La capacité est intégrée à `tonal_continuation` et `score_notation_context` via la réduction commune ; le rapport complet conserve les preuves et le résumé les profils et les comptes par détecteur. Aucune modification de CI, aucune nouvelle musique, aucune suite de tests.

## Exécution native

[Premier run 47926030111](https://github.com/leye0/AnaMu/actions/runs/47926030111), commit `4c4bedda2f1b02d5c61ff73b67df238166806c39`, six CLI intégrales réussies. [Second run 47926498482](https://github.com/leye0/AnaMu/actions/runs/47926498482), commit `ba14f4009f2ecafa5123701a917716237c430451`, six CLI réussies après correction du cas d'articulation identifié dans HR-216. Journaux des deux runs examinés ; fichiers existants en lecture seule. Les six entrées ne sont pas douze œuvres différentes. Le résumé initial contient 14 855 observations de tous domaines, non indépendantes ; 2 036 attaques MIDI, la partition CM-211 est la même musique.

| Entrée | Attaques MIDI | Observations globales (premier run) | Collections littérales compatibles | Changements directs | Arrivées directes | Comparaisons articulées (second run) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| HR-216 | 45 | 232 | 9 | 0 | 0 | 8 |
| HR-212 | 100 | 1303 | 19 | 13 | 4 | 0 |
| Rameau 12 | 120 | 1031 | 11 | 3 | 0 | 0 |
| Rameau 35 | 360 | 3835 | 33 | 21 | 2 | 5 |
| Händel, La gloria sola | 1303 | 7052 | 134 | 57 | 8 | 0 |
| CM-211 | 108 | 1402 | 24 | 18 | 1 | 2 |

- HR-216 : 8 changements articulés, dont 6 comparaisons de dominante. E7→A7→D7→G7 aux ticks 1920,3840,5760, durée exacte de chacune des collections 1819/480 noires, silence de 72 ticks après queue de relâchement. Le premier run, limité aux changements directs, les manquait ; la correction réutilise la preuve des trajectoires existantes. Les 6 comparaisons incluent les cibles intermédiaires dominantes et les arrivées finales. 
- HR-212 : 13 changements sur début de mesure ; quatre arrivées candidates, dont G7→Am au tick 28800 avec durée 4→4 noires et lecture déceptive compatible. Ne pas transformer toute durée en fonction certaine.
- Rameau 35 : la collection sol mineur [2,7,10] persiste de 384 à 1536 (3 noires) avec deux dates de réattaque et deux changements de basse ; la réduction métrique retrouve la même durée, mais un changement de basse projeté. Arrivée en sol mineur au tick 6720, 1/2→1/2 noire, fraction 3/8 de la mesure ; puis au tick 7680, 2→85/96 noires, début de mesure. Deux autres comparaisons de dominante parmi les cinq changements articulés.
- Händel : 134 collections compatibles, 394 collections non résolues, 57 changements directs (7 débuts, 11 milieux de mesure, 39 autres), 8 arrivées. Par exemple G→Cm au tick 68352, durée 1/4→1/2 noire, milieu de mesure ; la réduction métrique ne confirme aucune arrivée contiguë sur cette entrée. 17 dates de réattaque internes sur 13 périodes compatibles ; 7 périodes avec changement de basse. L'air est analysé intégralement tel qu'encodé ; les deux items Rameau sont des passages complets de leurs entrées de catalogue, pas des opéras entiers.
- CM-211 : MIDI et MusicXML concordent sur les 24 collections, les 18 changements directs et l'arrivée G→C au tick 13440 (2→4 noires), ainsi que deux réarticulations de collections identiques séparées par 1920 ticks de silence, sans fausse prolongation. Les deux modalités ne sont pas des preuves indépendantes.

## Vérification ciblée sur main consolidé (2026-12-20)

Relance locale des six cas de `analysis/validation/requests/harmonie-h36-rythme.json`, entrées en lecture seule, sorties JSON sous le répertoire temporaire de l’hôte, commande `PYTHONPATH=analysis python3 -m anamu_analysis.cli analyse <entrée> --midi-profile gm1 [--score <partition CM-211>]` (code 0 pour les six cas). Champs comparés : `note_attacks`, `harmonic_rhythm_profiles[].literal.{run_counts.supported_collection,collection_changes,arrival_count,articulated_comparisons}` et, dans le rapport complet, `candidate_interpretations[].perceived_accent_or_function` / `basis` des arrivées.

| Entrée | Attaques | Collections littérales compatibles | Changements directs | Arrivées | Articulées | Résultat |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| HR-216 | 45 | 9 | 0 | 0 | 8 (dont 6 dominantes) | concordant |
| HR-212 | 100 | 19 | 13 | 4 | 0 | concordant |
| Rameau 12 | 120 | 11 | 3 | 0 | 0 | concordant |
| Rameau 35 | 360 | 33 | 21 | 2 | 5 | concordant |
| Händel, La gloria sola | 1303 | 134 | 57 | 8 | 0 | concordant |
| CM-211 | 108 | 24 | 18 | 1 | 2 | concordant, profils `midi_ticks` et `score_ticks` identiques |

- HR-216 : dominantes pc 4→9→2→7 (E7→A7→D7→G7) aux ticks 1920, 3840, 5760, 7680, durée 1819/480 noires, écart 72 ticks ; six comparaisons dominantes au total sur les deux cycles.
- CM-211 : arrivée G→C (racine dominante pc 7 → cible pc 0) au tick 13440, durées 2→4 noires, `basis=collection_duration_not_certified_function_duration` ; deux réarticulations de collection inchangée séparées par 1920 ticks de silence (`collection_changed=false`), sans fausse prolongation.
- Chaque profil conserve `perceived_accent_or_function=not_established` ; aucune durée de fonction certifiée ni accent perçu n’est affirmé.

Écart consigné, sans correction d’algorithme : le champ global `observations` diffère des totaux du premier run du tableau ci-dessus (HR-216 : 300 contre 232 ; HR-212 : 1454 contre 1303 ; Rameau 12 : 1203 contre 1031 ; Rameau 35 : 4250 contre 3835 ; Händel : 8328 contre 7052 ; CM-211 : 1598 contre 1402). Le moteur a gagné des détecteurs depuis ces runs ; les comptes H36 énumérés ci-dessus, qui font l’objet de la présente vérification, sont inchangés.

## Décisions DOD

H36 est clos à 100 % pour les capacités essentielles définies et exécutées sur les deux modalités. Extension possible des appuis sous textures plus complexes et des relations perceptives, sans rouvrir ce sujet pour une exigence non définie. H15 est clos à 100 % après réexamen des chaînes et des mouvements de fondamentales : les preuves des [formules](harmonic-syntax-execution.md), [chaînes](harmonic-root-motion-chains.md) et [grilles JHT](jazz-idioms-execution.md) couvrent déjà les chaînes longues, cibles et contre-cas ; le run présent apporte un parcours natif HR-216. L'inférence de voix et les inversions difficiles sont traitées par leurs domaines propres. H14 passe de 60 à 80 % sur preuves antérieures de demi-diminués et substitutions, sans reconfronter les mêmes grilles. H28 passe de 20 à 80 % : les parcours sur entrées entières et la diversité des preuves antérieures sont réels ; restent une synthèse harmonique globale et un parcours complet sur une tradition supplémentaire. Les observations restent conditionnelles, non une analyse académique définitive. 
