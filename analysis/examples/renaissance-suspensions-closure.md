# C09 — Clôture opérationnelle et exécution native

## Mécanismes et portée

Le profil à quatre phases (préparation, dissonance tenue, résolution, perfection distincte) conserve deux unités égales entre le début de la dissonance et la perfection. Le module suspension_paths.py élargit la géométrie de la cible : détours inférieurs par tierce, broderies supérieures et inférieures, réattaques de cible, boucles bornées avant ou pendant la résolution. Les pas écrits et la direction du mouvement chromatique doivent concorder. Un agent peut être réarticulé ou mobile conjointement (au plus quatre événements), sans rupture de continuité. Le patient et l'agent doivent être consonants au milieu structurel et immédiatement avant la perfection; la clausula contraire est vérifiée sur les dernières notes réellement entendues. Les quintes d'appui restent subordonnées à une perfection primaire d'un autre patient. Aucun changement de voix agent n'est inféré.

Les rencontres effectives restent distinctes des quatre phases structurelles candidates. Les quartes contextuelles sont subdivisées aux changements des autres voix et classées selon la basse réelle. Une résolution structurelle peut contenir une nouvelle rencontre dissonante, sans que l'analyse ne la masque. Les limites de longueur des chemins sont des choix computationnels explicites, non des lois historiques. Les opérations de broderie et de clausula réutilisent les primitives communes; les candidats peuvent servir ultérieurement à évaluer des réalisations.

Le [profil métrique précédent](renaissance-groupings-execution.md) confronte groupements binaires et ternaires, perfections sur grille fixe et regroupements sur deux barres. La mensuration historique, l'accent perçu et le tactus effectif ne sont pas déduits du seul mètre encodé. Voir MUTH-202 et Alexander Morgan, [Renaissance Ternary Suspensions in Theory and Practice](https://theory.esm.rochester.edu/integral/33-2019/morgan/), Intégral 33 (2019).

## Exécution native vérifiée après intégration

[Run C09 47260889023](https://github.com/leye0/AnaMu/actions/runs/47260889023), job 144799759491, commit 5027cc64ffcf23326ba86ece64d0ddd75cc99ccf. Checkout contenant les 55 commits concurrents de main fd497c0410fbcc2c67954f0a06c1d27fc02b966d. Installation du paquet réel, puis python analysis/validation/c09_native.py. Journaux récupérés et examinés. Les neuf partitions JRP sont téléchargées en espace temporaire au commit 6f362fbd4af3fb91e158f186957bb83a50961e97 et leurs blobs vérifiés. Les cinq premières sont lues directement; pour trois fichiers avec spines texte, projection des seules colonnes kern sans changement des numéros de ligne; pour L'homme armé super voces, omission d'une barre anonyme à visibilité mixte non acceptée par le lecteur. Aucune modification du corpus. Les quatre projections utilisent le même lecteur et le même moteur natifs, mais ne valident pas la lecture intégrale de toutes les informations originales.

| Partition | Événements | Profils | Particularités |
| --- | ---: | ---: | --- |
| Obrecht, Mille quingentis | 1808 | 40 | 2 broderies inférieures |
| Da pacem, Gloria | 1285 | 23 | 3 broderies inférieures |
| De beata virgine, Sanctus | 1482 | 19 | 1 broderie inférieure |
| Busnoys, L'homme armé, Sanctus | 1416 | 16 | agents stables |
| Ave maris stella, Sanctus | 1264 | 9 | 1 agent mobile, 1 broderie inférieure |
| Pange lingua, Sanctus (projection) | 1332 | 19 | 1 détour par tierce |
| Sine nomine, Sanctus (projection) | 990 | 20 | 7 détours par tierce, 1 broderie inférieure |
| L'homme armé super voces, Sanctus (projection) | 1436 | 17 | 2 broderies supérieures dans un profil, 1 agent mobile |
| Hercules dux Ferrarie, Sanctus (projection) | 979 | 4 | agents stables; le long détour repéré exploratoirement n'est pas admis |
| Total | 11992 | 167 | 8 détours par tierce, 2 agents mobiles |

Les 167 relations ne sont ni un décompte indépendant de cadences ni une vérité musicologique exhaustive. Cas examinés dans les journaux :
- Pange lingua, parties 2/4, lignes 777–782 : préparation à l'octave, 7m puis 5 diminuée (574080–576000), 6m puis octave à 577920. Le détour la–fa–sol ne supprime pas la quinte diminuée.
- Sine nomine, parties 1/3, lignes 421–426 : 8J, 7m, détour par quinte juste, résolution 6m puis 8J à 303360. Sept occurrences de cette famille.
- Ave maris stella, parties 3/1, lignes 942–946 : agent si bémol–la–si bémol, 2m–1J–3m–1J, résolution structurelle à 585600, perfection à 586560. Le premier unisson intervient dans la phase structurelle de dissonance, et ne devient pas la perfection finale.
- L'homme armé super voces, parties 2/5, lignes 113–121 : deux excursions supérieures, l'une avant et l'autre après le milieu structurel 56640. Les rencontres réelles alternent 7m et 6M jusqu'à la perfection à 57600. Parties 3/7 lignes 670–675 : deuxième agent mobile, mouvements -2,+2, perfection à 369600.
- Hercules, lignes 756–766 : le chemin mélodique complexe repéré précédemment ne revient pas à la cible uniquement par boucles conjointes; il demeure hors du modèle. Ne pas l'annoncer comme reconnu.

Dans la dernière région ternaire de Da pacem, le profil natif antérieur avait cinq dates distinctes de perfection (420480, 437760, 460800, 483840, 512640); la grille ternaire les aligne toutes, contrairement aux deux phases binaires. Obrecht, signature proportionnelle 3/3%2 : huit dates distinctes alignées sur grille ternaire, aucune des deux phases binaires ne les aligne toutes. Ces comparaisons n'établissent pas une interprétation historique unique.

Le [parcours général 47260888993](https://github.com/leye0/AnaMu/actions/runs/47260888993), job 144799759480, même commit, a produit les cinq rapports demandés avec exit_code 0, y compris mte-1221-full-analysis. Le défaut de registre voices.written_suspension_units observé avant intégration est corrigé dans main. Ce parcours n'est pas une preuve de couverture générale de D02.

C09 est clôturé dans le périmètre des retards à quatre phases, géométries ornées bornées, agent conjoint mobile et comparaisons métriques conditionnelles. Les trajectoires plus libres, le tactus historique et les changements d'identité de l'agent restent différés; C10 traitera les chaînes sans perfection distincte à chaque lien. Aucun cours, corpus, suite de tests ou CI existante modifié. Un workflow dédié d'exécution musicale a été ajouté conformément à analysis/AGENTS.md.
