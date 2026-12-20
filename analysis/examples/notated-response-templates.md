# Patrons de réponse et positions simultanées — BWV 847

Exécution Python du parcours complet `analyse_score_entries` sur les partitions externes vérifiées [BWV 847](https://github.com/humdrum-tools/bach-wtc-fugues/blob/master/kern/wtc1f02.krn), blob Git `4d273662cf70443b94392e69cc95c5d731e1e507`, et [BWV 846](https://github.com/humdrum-tools/bach-wtc-fugues/blob/master/kern/wtc1f01.krn), blob `3070752d4acc73f654f21e44ce11b4c9831e07b9`. Les encodages externes ne sont pas redistribués. Modules exécutés : `kern_io.py` `b45ee1567a8e56b2ae92cf298165c7bcff312c65`, `notated_entry_relations.py` `434d836f0c179a98f81d68e12cd746ef33aba4b6`, `grouped_entry_relations.py` `cde4b88602caebb105f94ce7e079f3adbaa10f3e`, `score_entries.py` `7a9c329c602d177c4e5e286424dd500640cd7390`. Les six rapports ont été sérialisés en JSON. CLI globale et compilation des connaissances non exécutées.

BWV 847 : 31 mesures, 59520 ticks, 740 attaques isolées et 14 notes attaquées dans sept groupes simultanés (754 attaques, 747 positions). La pédale d'octaves do 36/48, de 54720 à 59520, est un groupe lié sur trois lignes sources, non trois attaques. Les références fournies sont les 20 premières positions de l'alto (spine:2), et, quand activée, celles du soprano (spine:3). Les départs attendus ne sont pas fournis à la recherche.

| Configuration | Entrées complètes | Préfixes seuls | Fenêtres complètes |
|---|---:|---:|---:|
| Sujet seul, accords barrières | 5 | 60 | 668 |
| Sujet seul, accords groupés | 6 | 59 | 690 |
| Deux patrons, accords barrières | 7 | 58 | 668 |
| Deux patrons, accords groupés | 8 | 57 | 690 |

Les huit positions correspondent à MUTH-304 : ticks 240,4080,11760,19440,27120,36720,49200,54960. Les deux entrées de réponse (m. 3 et 15) ne satisfont pas le patron entier du sujet. À m. 30, la neuvième position du dernier sujet sélectionne le ré5 (74) parmi ré5 et si4 (71), sans effacer le si. Le mi naturel final est compatible avec la graphie diatonique. Les fenêtres diffèrent du comptage documentaire de 697 parce que les liaisons simultanées sont prolongées et les positions groupées plutôt que traitées comme attaques indépendantes. Aucun jugement automatique sur la fonction de la réponse ou la tierce picarde.

La première succession des trois parties couvre 240–15480, et le raccord de 7920 à 11760 sans sujet complet comporte deux parties actives et quatre préfixes non inclus dans un sujet complet. Il n'est pas classé automatiquement comme épisode externe à l'exposition. La couverture des entrées complètes est 31320 ticks sur 59520; aucun groupe de recouvrement retardé entre deux sujets complets. Deux arrivées du noyau harmonique, vers sol au tick 30720 et do au tick 40320, restent des gabarits locaux.

BWV 846 conserve ses 22 entrées, 38 amorces, cinq groupes de chevauchement et neuf arrivées, avec 680 fenêtres en mode barrière et 681 en mode groupé. Les références initiales restent explicitement fournies. Les 57 préfixes de BWV 847 sont des candidats, pas des fragments musicologiquement confirmés. Aucune suite de tests ni modification CI ou composition de production.
