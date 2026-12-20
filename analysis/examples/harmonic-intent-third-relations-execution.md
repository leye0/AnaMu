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
- **Clôture H31 — témoins positifs formalisés (20 décembre 2026).** Trois exécutions versionnées remplacent l'affirmation antérieure « aucune double médiante ni comparaison de centres par tierce positive » et « voie écrite non exercée », périmée :
  - **Double médiante littérale** (commit `07bec51f`, [h31-double-mediant-execution.md](h31-double-mediant-execution.md)) : Händel, *Rinaldo* (mutopia-1308, PPQ 384), Am→F♯ majeur sur 63360–64128, `double_chromatic_mediant_compatible`, `common_pitch_classes=[]`, `retained_note_ids=[]` ; exactement 1 tel candidat sur la pièce. `region_change=not_established` : relation littérale seule, pas de région établie.
  - **Centres éloignés par tierce avec appuis** (commit `be7b98e1`, [h31-third-centers-execution.md](h31-third-centers-execution.md)) : OLART-234 C↔A, `chromatic_mediant_compatible` (classe commune [4]), arrivées V7–I groupées des deux côtés, 4 contraintes d'intention `supported` (spec `olart234-third-centers.json`, kind existant `tonal_installation`). Comparaison d'installation seulement : `installation_degree_and_modulation=not_established`, aucune frontière formelle ni région certifiée.
  - **Centres écrits exposés** (commit `733914ea`, [h31-written-third-summary-execution.md](h31-written-third-summary-execution.md)) : `summary.third_related_centers` liste désormais comparaisons MIDI et écrites taguées par `coordinate_system` (`relation` = géométrie ou `null` explicite), et les `regions` des deux overviews portent `third_related_centers`. La voie écrite est donc exercée (CM-212 : 3 écrites + 3 MIDI, toutes do↔sol `relation=null`, et relations littérales écrites `two_common_tones` ×3 sur CM-212) mais aucun centre écrit par tierce non nul n'existe dans le lot `docs/courses` (11 partitions parcourues : CM-212 et MTE-1221 seules avec comparaisons, géométrie nulle ; 9 sans aucune) — à démontrer sur partition tierce réelle hors lot pédagogique, sans bloquer le palier défini ci-dessous.
- **Palier H31 : 100 % dans le périmètre de la suite de clôture** — témoins positifs de double médiante littérale et de centres éloignés par tierce avec appuis de région, sans classification de toutes les modulations. Limites restantes explicites, qui remplacent la suite prioritaire devenue caduque : `region_change/modulation=not_established` sur les témoins régionaux, aucune région ni tonalité globale certifiée, aucune graphie ni voix déduites des classes communes (classes = collections théoriques canoniques, pas événements tenus). Aucune validation exhaustive de toutes les graphies, écoles théoriques ou modulations n'est exigée ni annoncée.

Les extensions au-delà du DOD (génération, classement esthétique, segmentation tonale définitive) ne bloquent pas H30. Aucun nouveau morceau, aucune suite de tests ni modification de CI. Les apports concurrents de rythme et de modalité sur main sont conservés ; les deux exécutions précèdent la synchronisation finale.

## Continuations de dominante comme intention harmonique — chantier 24

Extension de `harmonic_intent.py` réutilisant les occurrences `dominant_context_occurrence` du détecteur `jazz_voicing_context` (chantier 24, statuts d'évidence de c24-evidence-status) sans nouvelle règle de dominante, génération, classement esthétique ni élection de fonction. Le nouveau kind d'intention `dominant_continuation` expose `root_pc`, `target_pc`, `outcome`, `evidence_status` (plat) et `functional_evidence_status` (structuré, recopié tel quel dans le témoin) ; le statut structuré peut être nommé par sa chaîne `evidence_status` ou par un sous-objet de ses champs (`segment`, `target_pc`, `is_abstention`, `abstention_reason`, `excluded_from_contrast_outcome_counts`, supports antérieur/postérieur, `deceptive_mode_support`, issue différée, `substitute_target_modes`, `basis`). Les valeurs admises sont bornées aux vocabulaires du détecteur : neuf issues immédiates (`target_arrival`, `tritone_substitute_arrival_candidate`, `target_dominant_continuation`, `deceptive_shape_candidate`, `parallel_dominant_shape`, `other_observed_destination`, `no_next_anchor_within_horizon`, `confounded_next_anchor`, `out_of_contract`) et cinq statuts d'évidence (`supported_by_direct_reference_arrival_in_segment`, `deceptive_with_supported_mode`, `observed_continuation_without_segment_target_support`, `not_observable_within_horizon_abstention`, `abstention_out_of_contract_not_classified`) ; `root_pc`/`target_pc` restent des classes 0–11. La portée exigée est la portée du détecteur [attaque de la dominante, attaque de l'ancrage suivant] : une occurrence sans ancrage suivant garde sa portée dégénérée et ne correspond à aucune portée d'intention valide. Le scope `dominant_contrast_scope` non observé bloque le kind comme les autres scopes ; un profil non `gm1` ou un détecteur bloqué donne `blocked_input_or_detector`. L'absence de témoin sur la portée exacte reste `not_demonstrated`, jamais une impossibilité musicale ; les limites du rapport (`exact scoped candidate evidence only; absence is not musical impossibility`, `no certified function, key, style, or aesthetic score`) sont inchangées et le témoin conserve `function_status=not_established`, `tonal_function_established=false`.

Le pont `application_bridge.harmonic_evidence` n'ajoute au faisceau que `dominant_context_occurrence` (consommée) et `dominant_contrast_scope` (consultée pour le blocage) ; les lignes restent les lignes du moteur historique, copiées en profondeur, aucune observation n'est fabriquée.

Exécutions du moteur natif du dépôt, en lecture seule, depuis `analysis/` :

```sh
python3 -m anamu_analysis analyse ../docs/courses/berklee/HR-212/dominante-resout-devie-ou-glisse.mid --midi-profile gm1 --harmonic-intent ../analysis/validation/intents/hr212-dominant-continuation.json --out /tmp/opencode/h30/hr212-dominant-gm1
python3 -m anamu_analysis analyse ../docs/courses/berklee/HR-212/dominante-resout-devie-ou-glisse.mid --midi-profile unknown --harmonic-intent ../analysis/validation/intents/hr212-dominant-continuation.json --out /tmp/opencode/h30/hr212-dominant-unknown
python3 ../analysis/validation/h30_dominant_phrase_intents.py
```

La spec versionnée [`analysis/validation/intents/hr212-dominant-continuation.json`](../validation/intents/hr212-dominant-continuation.json) porte quatre contraintes `dominant_continuation` en ticks MIDI (remplace le fichier temporaire hors dépôt de la première exécution) ; le script de parcours versionné rejoue l'ensemble et relit les rapports (voir la section chantier 30 ci-dessous) : `require-target-arrival` sur 9600–11520 avec fondamentale exacte 7, cible 0, issue `target_arrival` et statut soutenu ; la même exigence décalée sur 10080–12000 (`require-target-arrival-shifted`, sans le statut) ; `avoid-target-arrival` sur 9600–11520 (fondamentale 7, `target_arrival`) ; `require-functional-evidence` sur 9600–11520 via le nom structuré. Entrée HR-212 (`dominante-resout-devie-ou-glisse.mid`, blob `592bfb038863ab39d81b03fa150dd163644c4dd2`, 100 attaques, PPQ 480, fin 49920). Relecture du rapport `harmonic_intent` dans le JSON produit :

| Parcours | Contrainte | Statut | Témoin |
|---|---|---|---|
| gm1 | require 9600–11520, racine 7, cible 0, `target_arrival`, soutenu | supported | observation 293 (`dominant_context_occurrence`, 9600–11520), lecture racine 7/cible 0/`target_arrival`/`supported_by_direct_reference_arrival_in_segment`, `basis=direct_target_arrival_observed_for_this_occurrence`, segment 0, non-abstention |
| gm1 | require structuré 9600–11520, racine 7 | supported | même observation 293 |
| gm1 | require décalé 10080–12000, racine 7, `target_arrival` | not_demonstrated | aucun témoin, aucune autre lecture sur cette portée |
| gm1 | avoid 9600–11520, racine 7, `target_arrival` | avoidance_conflict | observation 293 |
| unknown (non gm1) | les quatre contraintes ci-dessus | blocked_input_or_detector | aucun témoin |

Compteurs gm1 : 2 `supported`, 1 `avoidance_conflict`, 1 `not_demonstrated` ; profil `unknown` : 4 `blocked_input_or_detector`. Vérifications directes complémentaires sur la même entrée : le faisceau du pont contient les kinds consommés présents dans ce rapport (`associated_ii_path`, `cadential_shape`, `composite_harmony_profile`, `dominant_context_occurrence`, `dominant_contrast_scope`, `harmonic_formula_candidate`, `harmonic_path_scope`, `harmonic_syntax_scope`, `layered_harmony_scope`, `persistent_interior_support`), les 9 occurrences de dominante du faisceau sont identiques ligne à ligne à celles du rapport source, et l'évaluation sur le faisceau (occurrence sol7 de 9600–11520 à l'indice 26 du faisceau) reproduit les mêmes quatre statuts ; un scope `dominant_contrast_scope` forcé non observé sur une copie donne 4 `blocked_input_or_detector` ; une issue, un statut d'évidence ou un statut fonctionnel hors vocabulaire, une classe hors 0–11 ou un champ hors contrat sont rejetés. Les six intentions historiques de `validation/intents/hr212.json` relues sur la même entrée gardent leurs statuts antérieurs (3 `supported`, 1 `substitution_only`, 1 `avoidance_conflict`, 1 `not_demonstrated`). Aucune suite de tests unitaires, aucune modification de la CI documentaire.

## Preuves versionnées et rejouables — chantier 30 (`dominant_continuation`, `phrase_hierarchy`)

Route `midi_ticks` uniquement, aucun changement de l'évaluateur. Les deux specs versionnées sont les seules entrées rédigées ; le script [`analysis/validation/h30_dominant_phrase_intents.py`](../validation/h30_dominant_phrase_intents.py) exécute la CLI `analyse --harmonic-intent` (gm1, puis unknown en contrôle de blocage) sur HR-212, MUTH-151 et CM-211 et relit statuts, témoins (`observation_index`, kind de l'observation du rapport) et limites dans les JSON produits (depuis la racine du dépôt) :

```sh
python analysis/validation/h30_dominant_phrase_intents.py
```

La spec [`analysis/validation/intents/h26-phrase-hierarchy.json`](../validation/intents/h26-phrase-hierarchy.json) réunit les contraintes des deux entrées de phrase (préfixes `muth151-`/`cm211-`) ; leurs portées d'alternatives différant (0–23040 et 0–49920 ticks) et une portée hors `end_tick` étant rejetée, le script en dérive mécaniquement les deux sous-specs dans son répertoire de sortie temporaire. Aucun fichier d'intention sous `/tmp` n'est nécessaire pour reproduire les tables.

| Parcours | Intention | Statut observé | Témoin / conservation |
|---|---|---|---|
| HR-212 gm1 | `require-target-arrival` 9600–11520, racine 7/cible 0/`target_arrival`/soutenu | supported | observation 293 `dominant_context_occurrence`, `basis=direct_target_arrival_observed_for_this_occurrence`, segment 0 |
| HR-212 gm1 | `require-functional-evidence` (même portée, statut structuré nommé) | supported | même observation 293 |
| HR-212 gm1 | `require-target-arrival-shifted` 10080–12000 | not_demonstrated | aucun témoin, aucune autre lecture sur cette portée |
| HR-212 gm1 | `avoid-target-arrival` 9600–11520 | avoidance_conflict | observation 293 |
| HR-212 unknown | les quatre contraintes dominant ci-dessus | blocked_input_or_detector (4) | aucun témoin |
| MUTH-151 gm1 | `muth151-local-arrival-partition` 0–23040, 7 unités, coupes 7680/9840/11760/15360/17520/19440 | supported | observation 582 `harmonic_phrase_hierarchy`, alternative `hierarchy:0` ; concurrente non emboîtée `hierarchy:4` (`formal_role_unit_partition`, 9 unités) conservée en `other_readings` et dans `nonnested_with_alternative_ids` |
| MUTH-151 gm1 | `muth151-formal-role-units` et `muth151-shared-reference-partition` | supported | lectures concurrentes soutenues sous leurs propres intentions, aucune élection |
| MUTH-151 gm1 | `muth151-absent-span` 0–1920 | not_demonstrated | portée exacte sans alternative ; jamais une preuve d'absence de phrase |
| CM-211 gm1 | `cm211-shared-reference-partition` 0–49920, coupes traversées par retour 9600/26880/44160, 2 retours à cible différente | supported | observation 481 `harmonic_phrase_hierarchy` ; `cm211-local-arrival-partition` (6 unités) également soutenue |
| CM-211 gm1 | `cm211-absent-span` 0–9600 | not_demonstrated | portée exacte sans alternative |
| MUTH-151 unknown | les quatre contraintes phrase MUTH-151 | blocked_input_or_detector (4) | détecteur non exécuté en profil non gm1 ; jamais lu comme absence de phrase |

`selection` vaut `not_established` sur tous les témoins et lectures concurrentes des deux parcours phrase gm1. Les six intentions historiques de [`analysis/validation/intents/hr212.json`](../validation/intents/hr212.json) relues par le même script sur HR-212 gm1 conservent leurs statuts antérieurs (3 `supported`, 1 `substitution_only`, 1 `avoidance_conflict`, 1 `not_demonstrated`). Limites inchangées dans chaque rapport : `exact scoped candidate evidence only; absence is not musical impossibility` et `no certified function, key, style, or aesthetic score`. Aucune suite de tests créée ; le script n'est pas une suite de tests et son statut global n'est `complete` que si chaque fait attendu est observé.

## Route écrite `score_ticks` exercée positivement — chantier 30

Après l'alignement du port `harmony.evaluate_harmonic_intent` sur `coordinate_system` du rapport (commit `af630401`, validation `h30_score_ticks_port.py`), la route écrite est exercée en positif sur la partition MusicXML existante de CM-211 (`partition-six-quartes-trois-fonctions.musicxml`, fin de partition 49920 ticks, PPQ score 480), déjà utilisée par les parcours H26 en lecture `score_notation_context`. La spec versionnée [`analysis/validation/intents/h26-score-ticks.json`](../validation/intents/h26-score-ticks.json) porte les trois kinds admis en `score_ticks` ; le script versionné [`analysis/validation/h30_score_ticks_intents.py`](../validation/h30_score_ticks_intents.py) exécute la CLI `analyse --midi-profile gm1 --score <MusicXML> --harmonic-intent <spec>` (le moteur borne les spans par la fin du score), puis le même parcours via le port aligné, et relit statuts, témoins (`observation_index`, kind/détecteur/`coordinate_system` de l'observation citée) et limites dans les rapports produits (depuis la racine du dépôt) :

```sh
python analysis/validation/h30_score_ticks_intents.py
```

| Contrainte `score_ticks` | Statut observé | Témoin / limite |
|---|---|---|
| `cm211-score-fin0-literal` (`metric_reduction`, 0–1920, littéral niveau 0, classes 0/4/7) | supported | observation 64 `metric_harmonic_reduction`, détecteur `score_notation_context`, `coordinate_system=score_ticks`, span exact 0–1920 |
| `cm211-score-fin0-avoid-literal` (même portée, `avoid`) | avoidance_conflict | même témoin écrit ; conflit conditionnel, non réfutation |
| `cm211-score-shared-reference-partition` (`phrase_hierarchy`, 0–49920, 5 unités, coupes 9600/15360/26880/44160) | supported | observation 67 `harmonic_phrase_hierarchy`, alternative `hierarchy:2`, 3 lectures concurrentes conservées, `selection=not_established` |
| `cm211-score-local-arrival-partition` (`phrase_hierarchy`, 0–49920, 6 unités) | supported | observation 67, alternative `hierarchy:0` (`local_arrival_partition` + `metric_aligned_arrival_partition`) |
| `cm211-score-composite-require` (`composite_layer`, `source_partition`/`distinct_triads`, 0–1920) | not_demonstrated | le détecteur écrit n'émet aucune relation composite sur CM-211 (seuil ≥ 6 notes actives non atteint, 0 candidat, statut `observed`) : abstention explicite, jamais un témoin de la route MIDI |
| `cm211-score-absent-metric` / `cm211-score-absent-phrase` (spans sans ligne au span exact) | not_demonstrated | aucun témoin ; l'absence n'est pas une impossibilité musicale |

Compteurs du rapport moteur : 3 `supported`, 1 `avoidance_conflict`, 3 `not_demonstrated` ; limites inchangées. Le même parcours via le port aligné produit exactement les mêmes statuts par contrainte, avec une provenance `coordinate_system=score_ticks` et des spans projetés étiquetés `score_ticks` (le run du port est `PARTIAL` dès qu'une contrainte est `not_demonstrated`, sans convertir ni apparier entre systèmes). Contre-cas relus dans la même sortie : un kind non admis (`formula`) est rejeté explicitement (« harmonic intent kind is not admitted on the score_ticks route », run du port `BLOCKED`, zéro évaluation) ; en présence des lignes MIDI et écrites de la même pièce dans une même exécution, seul le témoin `score_notation_context`/`score_ticks` apparie le span écrit, et une ligne écrite présentée à une contrainte `midi_ticks` ne produit aucun témoin ; un détecteur bloqué ou absent, ou un finding de phrase absent du faisceau, donne `blocked_input_or_detector`, jamais une réfutation. Aucune modification des détecteurs ni de l'évaluateur ; aucune suite de tests créée.
