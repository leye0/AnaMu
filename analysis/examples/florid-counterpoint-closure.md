# C07 — Clôture opérationnelle du contrepoint fleuri

## Convergence des connaissances

Suite du [premier profil mixte](florid-counterpoint-execution.md), mêmes sources : MTE-1111, OCOMP-250 leçons 1–3, CP-210 et MUTH-202. Le nouveau module florid_support.py généralise les passages et broderies aux deux registres. La géométrie stepwise_ornament_role est extraite de l'opérateur existant ornament_relations (comportement de ce dernier conservé). Trois rencontres contiguës, trois événements mobiles distincts, consonance–dissonance–consonance dans la base sélectionnée, partenaire stable en hauteur et, en écrit, en graphie. Pas de conclusion sur une intention historique. Les passages sur changement d'appui déjà reconnus par C05 restent distincts.

Les profils C05 incomplets ne masquent plus les rencontres : intersection exacte des durées sonores, intervalles et IDs de source conservés, lacunes explicites. Pas de pont de conduite ou d'ornement à travers un silence. Une rencontre expliquée localement ne rend pas l'appui entier conforme si sa couverture est incomplète. Les silences MIDI sont des durées key-up, pas automatiquement des silences notés.

Les contraintes C02 sont réutilisées sur deux échelles explicitement séparées : transitions adjacentes réellement sonores et projections entre coattaques consécutives du cantus (sans tenue aux frontières ni lacune dans les deux appuis). Une projection ignorée reste indéterminée, non satisfaite. Les trajectoires par unisson ne sont évaluées que sur les suites contiguës réelles. C04 fournit les contrôles de mélodie sur la séquence d'attaques du contrepoint (ambitus, saut, récupération) indépendamment de la grille 1:1; les autres verdicts de première espèce ne sont pas importés. Ces contrôles d'attaque ne supposent pas de legato. Une fin parfaite commune peut être demandée, sans en déduire une cadence formelle. L'absence de contrainte déclarée ne signifie pas que tout style est satisfait. Le rapport existant evaluate_written_florid_counterpoint relaie les paramètres supplémentaires.

## Exécutions musicales ciblées

Les modules florid_counterpoint.py (blob e651e1152f0a1e97666625ae1ac0f2e6a46c383d) et florid_support.py (blob 2b0f00dfca43707b8c9f50e1b15cce79c51755c3) ont été exécutés localement et leurs empreintes concordent avec les fichiers publiés. Les dépendances C05, C06, C04 proviennent des copies locales des livraisons précédentes; primitives communes recopiées (dont la fonction stepwise_ornament_role et unison_path_relations), pas le paquet intégral. Le clone réseau reste bloqué par DNS. Pas de suite de tests ni CI exécutée.

Les quatre MIDI et deux fenêtres d'Obrecht du premier rapport sont réexécutés. Les profils sans nouvelles contraintes gardent les résultats documentés. S'ajoutent CP-210 et deux fenêtres d'Obrecht à cantus supérieur. Au total : cinq fichiers MIDI (84 attaques) et quatre fenêtres écrites (33 attaques projetées), soit 117 attaques de fichiers/projections, sans compter les répétitions d'évaluation.

### Ornements sous cantus supérieur

[Obrecht, Mille quingentis](https://github.com/josquin-research-project/jrp-scores/blob/main/Obr/Obr2018-Mille_quingentis__Requiem.krn), blob 3aaa63b9544f0adbe9eb04b8f48636fba765d0c8. Audit des horloges et notes via connecteur puis transcription des événements et graphies dans l'adaptateur local; PPQ 480, signatures uniformes dans les fenêtres. Cantus expérimental partie 2, mobile partie 1. Pas de réécriture de partition.

| Fenêtre | Lignes source | Intervalles signés successifs | Résultat |
| --- | --- | --- | --- |
| m.22, 120960–126720 | 169,171,172,174,175 | -7,-5,-3,-2,-7 | Passage inférieur do–ré–mi (+2,+2) à 122400, identifié. La rencontre à 123840 reste indéterminée : fa–do n'est pas une résolution conjointe. |
| m.128, 618240–622080 | 814,815,817 | -3,-1,-3 | Broderie inférieure ré–mi–ré (+2,-2) à 619200. Profil satisfait, subdivision irrégulière. |

Le choix du cantus supérieur ne transforme pas l'analyse en évaluation d'un exercice historique. Les deux témoins montrent l'indépendance du registre, la conservation des intervalles signés et une alternative non expliquée.

### Couverture et conduite des voix

CP-210/exemple.mid, blob 55f54ca500c3b28ce9813bb41a83b3a24061d54b, 28 attaques, canaux 0/1 : 16 appuis incomplets, dont les quatre premiers sans voix mobile. Les douze suivants gardent chacun une rencontre et une lacune terminale de 5 ticks. 5 consonances et 7 dissonances indéterminées, auparavant toutes masquées. Aucune transition adjacente ni projection structurelle ne traverse les lacunes; 15 frontières projetées non évaluables. Les gaps sont des articulations encodées, non des fautes stylistiques.

MTE-1110 (blob 8e07e4ac0b1c09bfa857c202b2a53c4d63e6b137) : 7 transitions adjacentes, aucune quinte parallèle exacte à cette échelle. En projetant les quatre coattaques, 3 quintes parallèles exactes aux ticks 960,1920,2880; le résultat de phrase viole le profil déclaré, malgré huit consonances. MTE-1111 (blob d87bd83cd05c5b3963313d1174e1a3e80f6540ef) : 8 transitions adjacentes, 3 projections; une quinte exacte adjacente à 960 et trois projetées à 960,1920,2880. Les mêmes événements peuvent apparaître dans les deux échelles : ne pas additionner ces comptes comme fautes indépendantes. MUTH-202 : quatre appuis sans paire, quatre 1:1; 3 transitions adjacentes, 3 projections et 4 frontières projetées non évaluables. Aucun mouvement fautif parmi les preuves du profil choisi, résultat indéterminé.

Obrecht m.77–79, parties 1/3, lignes 556–566 : la même fenêtre mixte déjà exécutée satisfait le profil avec contrôles adjacents de quintes/octaves exactes, croisements et traversées d'unisson, ambitus maximal 12 demi-tons, saut maximal 7 et terminaison parfaite commune. Huit transitions adjacentes, huit contrôles mélodiques satisfaits (un ambitus, sept sauts), fin à l'octave sur la ligne 566, relâchement commun à 433920. Aucun contrôle projeté imposé ici, les syncopes rendant plusieurs frontières non éligibles. La fenêtre n'est pas un exercice universitaire entier attesté et ne prouve pas un style historique. Les seuils et interdictions sont des choix d'exécution, non des prescriptions universelles.

## Clôture

C07 couvre opérationnellement les débits mixtes, la continuité et les lacunes, les retards, passages et broderies dans les deux registres, l'accentuation déclarée, les contraintes mélodiques et de mouvement choisies et la fin parfaite. Les autres ornements relèvent de C08. L'exercice de cinquième espèce entier attesté, les barèmes historiques, l'intégration des voix implicites et l'exécution CLI native restent des extensions. Aucun corpus, cours, test, CI ou générateur modifié.
