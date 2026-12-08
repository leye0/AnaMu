# H30/H31 — Évaluation des réalisations et relations de tierces

## DOD et savoir mobilisé

H30 : la capacité attendue n'est pas de générer une œuvre mais d'évaluer une réalisation existante selon des intentions harmoniques déclarées, en réutilisant les relations de l'analyse et en conservant les alternatives. HR-112 (ii–V–I, dominantes secondaires), HR-212 (résolution détournée), HR-216 (chaîne et forme-harmonie), CM-212 (tonicisation ou région) et le vocabulaire de Beaudet déjà opérationnel dans H32–H35. Voir les rapports antérieurs [formules](harmonic-syntax-execution.md), [installation](tonal-installation-execution.md) et [chemins](harmonic-paths-execution.md).

H31 : CM-212 et les études [mineur et tierces](tonal-mode-relations-execution.md) ; distinguer la relation de triades du changement de centre, la classe commune de la note maintenue et la fondamentale de la basse. Les relations de tierces entre centres utilisent les mêmes classes triadiques canoniques, explicitement théoriques, et non des notes imaginées.

## Capacités livrées

`harmonic_intent.py` évalue un ensemble de contraintes explicites dans les coordonnées MIDI : type, portée d'attaques, prédicat musical et intention require/avoid. Les cinq familles sont les formules, ii associés, chaînes de dominantes, arrivées cadentielles et comparaisons d'installation. Les observations sont celles du moteur, sans nouveau jeu de règles ni optimisation esthétique. Une lecture de substitution doit être autorisée explicitement ; le statut substitution_only n'est pas une réalisation littérale. Une preuve contraire à une intention d'évitement est un conflit conditionnel ; l'absence de témoin ne certifie pas l'absence du phénomène. Les autres lectures sur la même portée restent accessibles avec l'indice de l'observation originale. Une entrée ou un mécanisme bloqué est distingué de l'absence de preuve. Le noyau est appelable en Python et dans le parcours existant, par exemple :

```sh
python -m anamu_analysis --repo . analyse docs/courses/berklee/HR-112/exemple.mid --midi-profile gm1 --harmonic-intent analysis/validation/intents/hr112.json --out analysis/.cache/h30
```

Le JSON de contraintes contient une liste `constraints` et `coordinate_system: midi_ticks`. La portée est définie exactement par les dates des ancrages de la relation, pas l'étendue totale de son rapport de contexte. Les spécifications ne contiennent aucune nouvelle musique. Le résultat est dans `harmonic_intent` du rapport JSON et le résumé des statuts. La composition peut ultérieurement appeler ce même évaluateur sur une proposition ; aucune recherche de solutions ni génération de production n'est ouverte.

H31 : `third_geometry` réemploie le classement des triades pour les centres candidats. `literal_third_relations` compare les tranches actives contiguës, y compris les renversements, conserve les identifiants et les déplacements de lignes singleton. Le raccord commun de réduction publie ces relations dans les parcours MIDI et partition ; `tonal_region_paths` ajoute la relation des centres aux comparaisons étayées d'arrivées. Les deux preuves restent séparées. Les classes communes ne sont ni la preuve d'une voix tenue ni une graphie.

## Exécutions musicales réelles

[Run 48076729244](https://github.com/leye0/AnaMu/actions/runs/48076729244), commit `7878365b7f1c1534941dbc5f6dfff509f1e74d91` : six CLI natives réussies, 1 858 attaques MIDI (HR-112, HR-212, HR-216, CM-212 court, Rameau 35, Händel La gloria sola).
[Run 48077309209](https://github.com/leye0/AnaMu/actions/runs/48077309209), commit `31a0f08b066d9e67b7c72a77bc5f029524a4568e` : quatre CLI natives réussies, 312 attaques (trois mêmes comparateurs, et CM-212 tonicisation/région). Sept fichiers musicaux distincts, 1 990 attaques distinctes ; résultats inspectés dans les journaux, aucun quota de validation ni modification CI.

### H30 : douze intentions sur quatre réalisations existantes

| Entrée et portée (ticks) | Intention | Résultat |
|---|---|---|
| HR-112 0–3840 | ii–V–I littéral, do majeur | supported |
| HR-112 0–3840 | ii associé et destination ordinaire | supported |
| HR-112 0–3840 | éviter la substitution tritonique | not_observed_not_proven_absent |
| HR-212 1920–5760 | IV–V–I littéral | supported |
| HR-212 1920–5760 | ii–V–I strict | substitution_only |
| HR-212 1920–5760 | ii–V–I, substitution autorisée | supported |
| HR-212 1920–5760 | éviter IV–V–I | avoidance_conflict |
| HR-212 26880–28800 | arrivée déceptive de V de do | supported |
| HR-212 26880–28800 | arrivée tonique majeure de do | not_demonstrated |
| HR-216 0–7680 | quatre dominantes vers do | supported |
| CM-212 5760–11520 | do→sol, retour à la référence | supported |
| CM-212 38400–44160 | do→sol, appuis répétés de la cible | supported |

Huit contraintes compatibles, une substitution seule, un conflit, une absence de démonstration et une absence d'observation sans preuve d'absence. Il s'agit de résultats selon les preuves candidates disponibles, non d'un taux de réussite sur la musique ni d'une notation de qualité. La même réalisation HR-212 est confrontée à des intentions concurrentes, sans modifier les notes. H30 satisfait le DOD pour le contrat d'évaluation explicite et intégré. Des contraintes spécialisées supplémentaires pourront être ajoutées sans réimplémenter les connaissances.

### H31 : témoins littéraux et limites

- CM-212 court : do majeur→la♭ majeur, changement tick 960, PPQ 480, une classe commune do mais aucun identifiant de note maintenue. Une médiante chromatique locale, pas une région confirmée.
- Händel, La gloria sola, PPQ 384 : si mineur→ré majeur/la à 5664, deux classes communes (ré, fa♯) et deux notes réellement maintenues ; la ligne restante descend de deux demi-tons. B♭ majeur/ré→sol majeur à 8256 et 69696, une classe commune ré, aucun événement maintenu ; trois déplacements de lignes (+5, +1, −3 demi-tons) distincts de la relation des collections. Les trois comparaisons impliquent un renversement.
- HR-112, HR-212, HR-216 et Rameau 35 ne donnent pas de relation littérale qualifiée dans ces parcours. CM-212 long : le modèle distingue bien les appuis répétés de la cible et le retour à la référence, sans qualifier le déplacement do–sol de relation de tierce.
- Aucune double médiante ni comparaison de centres par tierce positive dans ce lot. La voie écrite est raccordée au noyau commun mais non exercée dans ces deux runs MIDI ; ne pas annoncer sa validation native. H31 reste à 80 % : il manque une confrontation musicale positive ciblée de ces relations de régions et de la double médiante, pas une validation exhaustive de toutes les graphies ou écoles théoriques.

Les extensions au-delà du DOD (génération, classement esthétique, segmentation tonale définitive) ne bloquent pas H30. Aucun nouveau morceau, aucune suite de tests ni modification de CI. Les apports concurrents de rythme et de modalité sur main sont conservés ; les deux exécutions précèdent la synchronisation finale.
