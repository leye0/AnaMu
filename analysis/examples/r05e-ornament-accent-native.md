# R05.e — Relation entre dissonance, appui et résolution : exécution native

3 décembre 2026. Complète [R05](r05-metric-displacement-execution.md) et [R04](r04-accent-evidence-closure.md). Sources : [OCOMP-250](../../docs/courses/berklee-online/OCOMP-250.md), « Retard et appoggiature sur une même dissonance », et [OCMUS-105](../../docs/courses/berklee-online/OCMUS-105.md), leçons 3–4, 10–11. Le cours OCOMP-250 distingue explicitement préparation, attaque, résolution, et demande de ne pas déduire une perception des deux exemples. Les notes de passage sont confrontées au MIDI existant de CM-221.

## Opération intégrée

`ornament_metric_context` ajoute `accent_evidence` aux candidats existants : attaques des tranches de préparation/dissonance/résolution, identité et maintien du patient, vélocités, durées de tranches et temps avant apparition de la dissonance. Les rangs de la dissonance et de sa résolution sont comparés exclusivement sous une même hiérarchie explicitement disponible, dans la même région de signature déclarée. Les lectures alternatives restent distinctes ; aucun score composite ni jugement de sonie. Le statut d'accent effectivement perçu est explicitement inconnu en l'absence de preuve d'écoute. Ces relations permettent aussi d'évaluer une réalisation proposée, sans génération ni prescription d'un accent.

## Parcours réellement exécutés

Le workflow commun [run 47095272590](https://github.com/leye0/AnaMu/actions/runs/47095272590), commit `44b038941180954caa001e4504017cefd46b28dd`, a cloné le dépôt et installé le paquet. Les deux commandes `analyse` ont échoué (code 2, aucun rapport) sur le contrat préexistant `voices.written_suspension_units: ['score_counterpoint_context']`. Aucune modification de ce contrat d'un autre domaine.

Le [run natif 47095437103](https://github.com/leye0/AnaMu/actions/runs/47095437103), commit `4a9353978297f7585ff8cc4a0b4727aeec14b65a`, job 144215032504, a réussi sur le véritable checkout, Python 3.12 et dépendances du paquet, avec `python analysis/validation/r05e_native.py`. Le script appelle directement `read_midi` puis le détecteur complet `rhythmic_context`, sans adaptateur ni reconstitution de données, GM1 déclaré. Le module analysé a le blob Git `62a1cf1b78473dd798de05af93978a025732dabc`. Les journaux JSON ont été récupérés et examinés ; aucun test, nouveau morceau, corpus modifié ou CI documentaire modifiée. Ce parcours n'est pas une exécution réussie de la CLI générale.

| Entrée | Attaques | Observations rythmiques | Candidats d'ornements | Avertissements MIDI |
|---|---:|---:|---:|---:|
| OCOMP-250/retard-appoggiature.mid | 15 | 37 | 2 | 0 |
| CM-221/exemple.mid | 14 | 24 | 2 | 0 |
| Total | 29 | 61 | 4 | 0 |

| Candidat | Dissonance → résolution (ticks) | Attaques à la dissonance | Patient déjà tenu | Vélocités patient/résolution | Durée tranches (ticks) | Rang conventionnel |
|---|---|---:|---|---|---|---|
| Retard préparé | 1920 → 2400 | 2 | oui, 1440 ticks depuis son attaque | 76/76 | 480/1440 | 4 → 2 |
| Appoggiature | 5760 → 6240 | 3 | non | 76/76 | 480/1440 | 4 → 2 |
| Passage 1 | 480 → 960 | 1 | non | 80/80 | 480/960 | 2 → 3 |
| Passage 2 | 4320 → 4800 | 1 | non | 80/80 | 480/960 | 2 → 3 |

Le retard et l'appoggiature ont les mêmes hauteurs actives [48,55,65] à la dissonance puis [48,55,64] à la résolution. La première situation change de contexte sans nouvelle attaque du patient (seules basse et partie intérieure attaquent) ; la seconde en ajoute une. L'intervalle bass-relatif est 5 → 4 demi-tons (4–3). La vélocité du patient et de sa résolution est identique dans les deux cas : aucun renfort dynamique commandé ne distingue le patient à l'appui. Le retard donne quatre comparaisons de rang et l'appoggiature cinq, toutes « resolution_weaker ». Chaque note de passage donne cinq comparaisons : trois égales, une résolution plus faible, une plus forte (la conventionnelle). Elles montrent pourquoi l'appui d'une dissonance dépend de la lecture. Les 19 comparaisons sont des interprétations conditionnelles, pas des observations indépendantes.

## Bilan

La relation opérationnelle attaque–dissonance–résolution, la comparaison de rang et l'abstention explicite sont intégrées et exécutées nativement. L'analyse complète reste bloquée par le contrat transversal indiqué ci-dessus. Aucune des entrées ne contient de réponses d'auditeurs ; les rangs, vélocités et durées ne mesurent pas l'accent entendu. La preuve perceptive reste ouverte dans R05.e, R27 et la fonction tonale globale dans R28 ; pas de promotion à 100 % de R05.e ni de R05 par changement de périmètre. Le parcours natif apporte une preuve nouvelle au chantier d'exécution R32, sans le déclarer terminé.
