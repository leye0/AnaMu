# Contraintes contextuelles de mouvement (C02.i)

CP-210, apprentissage 2 et Q3 : une géométrie de mouvement et une convention stylistique sont distinctes. Les critères détaillés du cours ne sont pas publiés. Le module motion_context.py ajoute une évaluation sur deux échelles : transition locale et trajectoire encadrée d'unisson. Il distingue explicitement arrivée similaire à l'unisson, départ similaire vers classe parfaite, arrivée directe avec saut du dessus et croisement par plateau d'unisson. Une approche écrite autre que saut ou pas conjoint reste indéterminée. La sélection est déclarée par l'appelant, jamais attribuée au compositeur. Une absence de trajectoire éligible n'est pas une conformité. Les IDs et dates des preuves d'entrée sont conservés; pas d'addition de fautes entre échelles. evaluate_written_pair_context expose cette évaluation sur le rapport existant, pour une paire choisie.

## Exécution effective du nouveau noyau

Python, module motion_context.py exécuté localement, blob Git a8d8af4f9dbe7f182ac8070dc414bcbfc02f398c. Entrées transcrites à partir des observations musicales existantes de [pair-motion-perfects-execution.md](pair-motion-perfects-execution.md), non recalculées par le lecteur natif; les identifiants de l'exécution locale sont des alias de transcription, pas des IDs natifs de partition. Trois cas réels, aucun morceau nouveau, aucune suite de tests.

| Passage | Contrainte choisie | Résultat |
| --- | --- | --- |
| A l'heure, parties 1/3, ticks 190080–191040, écarts -4 puis +7 | éviter le croisement par unisson | 1 contraire à la contrainte |
| Même passage, tick 190080, arrivée similaire écrite | éviter l'arrivée similaire à l'unisson | 1 contraire à la contrainte |
| Absalon fili mi, parties 1/2, ticks 156960–157440, retour à l'écart +2 | éviter le croisement par unisson | 1 satisfaction locale; aucune transition fournie, les autres contraintes sont sans preuve éligible |
| Agnus de Missa Mon seul plaisir, tick 62400, (50,62) → (48,55) | éviter une arrivée directe parfaite par saut supérieur | 1 contraire à la contrainte; saut du dessus de 7 demi-tons; aucune trajectoire d'unisson fournie |

Le cas A l'heure peut soutenir simultanément deux observations distinctes sans être compté comme deux fautes. Le cas Absalon distingue rencontre et véritable échange d'ordre. Le jugement musical global reste non établi.

Une exploration supplémentaire des partitions JRP déjà référencées (A l'heure, Agnus, Absalon, Ja que li ne si attende, Mille quingentis et L'homme armé) avec horloges indépendantes et barres synchrones n'a trouvé aucun exemple positif des deux cas rares (changement de classe parfaite composée et départ similaire d'unisson vers parfait); exploration auxiliaire JS, non lecture native, aucune estimation de rappel. Des lectures WTC exploratoires aux horloges non concordantes ont été écartées.

Le connecteur GitHub permet la publication mais le clone local échoue (DNS). Le parcours CLI, les nouveaux appels via score_counterpoint_report et le registre complet n'ont pas été exécutés. C02.e/g/i restent ouverts : les nouveaux critères n'établissent pas les conventions historiques ni les témoins rares manquants. Aucun changement de corpus, de CI ou de génération de production.
