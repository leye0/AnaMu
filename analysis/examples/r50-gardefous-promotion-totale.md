# R50 — Garde-fous mesurables de promotion totale : porte unique

Porte rejouable en une commande bornée :
`timeout 600 python3 analysis/validation/r50_promotion_guard.py`
(contre-cas : `timeout 300 python3 analysis/validation/r50_promotion_guard.py --countercase`).
Elle rejoue les gardes r44/r46/r47/r48/r49/r50 sans desserrer aucun de
leurs critères (imports de leurs `check()` + 15 sous-processus bornés à
120 s) et verrouille les budgets publiés ; tout dépassement fait échouer
la porte avec sa mesure, jamais absorbé. Aucun réseau, aucun LLM,
temporaires sous `$TMPDIR` purgés, aucun artefact promu dans le dépôt.

## (a) Couverture 424 fermée

424/424 documents, 419/419 identités, **0 sans couverture nommée**,
78 `concept_atteste`, 346 `lacune_nommee` toutes précisées
individuellement (`detail_r50`, headings exacts relus dans les fiches),
8 familles restantes des familles. Garde importé :
`r50_couverture_guard.check` (non réécrit).

## (b) Promotion sur preuve uniquement

6 unités `promotion_r50` ; promus nets = [`rhythm.metric_clock_relation`]
(preuve r50 `clock_context` + inventaire prouvé) ; **0 concept prouvé sans
unité ni décision** (union des registres r49/r50-rythme/genres : 183) ;
**0 concept porté sans preuve** (186 portés, grandfather fermé de 5
nommés). Liste extension-r50 fermée : 15 rejugés promus sur preuve r50
dans de nouvelles unités, partitionnée en 2 nouveaux
(`notation.key_events`, `rhythm.notated_grid` — auparavant
`declare_seul` r49, hors catalogue après r50) et 13 relectures de
concepts déjà promus avant r50 (jamais des promotions nouvelles).
Gardes importés : `r49_vocabulary_guard`, `r50_vocabulary_guard`,
`r48_promotion_guard` (décisions historisées non réécrites).

## (c) Consommation corps entier par défaut

Plan étendu r50 relu par `r50_body_consumption_guard.check_plan_r50`
(délégation r49 conservée) ; toute zone `generic_unproven` nommée avec
motif au corps publié. Les 4 demandes du benchmark r50 sont rejouées en
sous-processus séquentiels (timeouts publiés 60/60/60/120 s) et
confrontées aux comptes publiés du planificateur corps entier :

| Pièce | Avant (figé r50) | Après (rejoué) | Part après |
|---|---:|---:|---:|
| benchmark32 | 11/32 | 4/32 | 0.125 |
| trio36 | 12/36 | 4/36 | 0.1111 |
| piece_moderne40 | 15/40 | 6/40 | 0.15 |
| sonate96 | 33/96 | 5/96 | 0.0521 |

La baisse vient uniquement des cycles gouvernés et retours vérifiés
(chaque demande repasse `check_plan_r50` vert) ; le renommage générique
reste rouge nommé (`R50_RENOMMAGE_GENERIQUE`, contre-cas 5).

## (d) Conversion MIDI réelle

Le MIDI publié de benchmark32 (sha256
`5dffcda4ce0e14035a0fd31bc9b603c8111ba412d9002fb1149429e6089e76e7`) est
converti par Timidity réel (`midi-reel-timidity`) : programmes GM
(violon 40, piano 0) et canal 9 relus au rapport de rendu et au MIDI,
`midi_entree.sha256` et `mix.sha256_entree_midi` == fichier publié, WAV
mix présent non nul. Moteur masqué (PATH vide) = échec nommé
`moteur_midi_absent:timidity+fluidsynth`, aucun WAV promu — vérifié
borné sur cette porte (exit 1).

## (e) Mécanisme percussions

Génération réelle violon/piano/drums exportée type 1 relue : piste
`drums_1` touches {38, 42, 44} canal 9 seul, aucun `program_change`
mélodique sur le canal 9, aucune partie mélodique allouée au canal 9
(allocation relue : violon/piano sans canal forcé, drums `canal=9`,
`drum_line=true`) ; `declared_part_without_line` conservé et nommé pour
une partie mélodique déclarée sans ligne, absent pour la batterie.

## Budgets verrouillés (temps/coût par étape)

Budgets r44/r46 publiés (`anamu.composition-time-budgets/2` : symbolique
par paliers 2/5/5/16 s, plan 10 s, critique 30 s) rejoués sur les
4 demandes : **0 dépassement** (ex. sonate96 symbolique ≈ 7,4 s ≤ 16 s).
Budgets r50 publiés : timeouts workers 60/60/60/120 s tenus, sommes des
`temps_etapes_secondes` des registres r50 (38,5 s et 1,5 s ≤ 300 s),
enveloppe totale de la porte 600 s (rejeu ≈ 21 s). Étapes sans budget
publié séparé (intent, exports, gardes unitaires) mesurées et publiées
sans imputation. Les benchmarks régénérants r44/r46 (qui réécrivent
leurs synthèses et dont le rejeu actuel est rouge en amont de r50 :
r44 `intent_plan_majeur_12_creneaux=false`, r46 échelle
`budgets_inchanges=false`, r46 longueur en erreur d'attribut sur le
format courant) ne sont pas rejoués par la porte : leurs **budgets
publiés** sont en revanche verrouillés ci-dessus, et leurs gardes
unitaires (r46 conversion, r47 plan/vocabulaire) sont rejoués verts.

## Contre-cas injectés (rouges nommés exigés)

`--countercase` rejoue d'abord la base verte, puis injecte en mémoire
huit contre-cas, chacun devant être rouge avec sa marque : heading
inventé (`HEADING_DETAIL_INTROUVABLE`), promotion sans preuve r50
(`PROMU_SANS_PREUVE_R50`), analogue promu par détecteur hors registre
(`ANALOGIE_DETECTEUR_PROMUE`), grandfather non rejugé
(`GRANDFATHER_NON_REJUGEE`), générique renommé
(`R50_RENOMMAGE_GENERIQUE`), canal 9 mélodique (`CANAL9_MELODIQUE`),
WAV sans sha MIDI concordant (`MIDI_SHA_DIVERGENT`), dépassement de
budget injecté (`BUDGET_DEPASSE` avec mesure). Code 0 ssi les huit sont
détectés nommément (patron des gardes r47–r50).
