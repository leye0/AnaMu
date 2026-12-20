# Consolidation des branches — 20 décembre 2026

Cette base reprend le vrai `main` d’AnaMu (`ea525266`) et son moteur existant. Elle récupère les travaux compatibles des branches, préserve leurs historiques et leurs différences utiles, et sépare les démonstrateurs de ce qui est effectivement intégré. Le but est de reprendre le développement depuis l’existant, sans recommencer le projet.

Le suivi courant est [AVANCEMENT.md](../../AVANCEMENT.md). Les acquis historiques D01–D13 sont dans [progress/HISTORIQUE.md](../progress/HISTORIQUE.md). Il n’existe plus deux fichiers de suivi racine dont les noms ne diffèrent que par la casse.

## Code intégré

| Source | Traitement dans la base consolidée | Limites |
|---|---|---|
| Moteur historique, 224 modules avant consolidation | Conservé sous `analysis/anamu_analysis/`, avec ses concepts, lecteurs, relations, CLI, corpus et exemples. | L’inventaire n’est pas la preuve d’une analyse musicale complète ni de la couverture de tous les cours. |
| A07 et A08 | Fusion de `agent/architecture-a08-microtonal`, incluant les deux branches A07. Attributs datés, transpositions, grilles locales, notation non mesurée, coordonnées microtonales, pitch bends et parcours intégrés. Le conflit du lecteur MusicXML a été résolu en conservant les dates de clefs de main. | Les parcours microtonaux sur projections ne prouvent pas une performance microtonale native. Le parcours audio direct initialement bloqué a également été exécuté sur le MP3 pédagogique existant, avec FFmpeg/FFprobe. |
| Agrégat `architecte/architecture`, 98 modules | Opérateurs purs, objets applicatifs et stockage récupérés sous `analysis/anamu/`, dans le package installable existant. Pas de remplacement du moteur historique. | Plusieurs représentations `Pitch`, `Key` et `Chord` restent distinctes ; faire converger les contrats sans supprimer leurs différences sémantiques. Aucun serveur HTTP complet. |
| H13, commit `590c36ca` | Notes-guides et résolutions récupérées dans `anamu.harmony.guides`. | Classes de hauteur et cibles déclarées ; pas de graphie ou de fonction tonale certifiée à partir des seules notes. |
| Prototype `chantier/01-impl-mentation-principale` | Les 42 modules sont conservés, ainsi que le travail d’identité/provenance retrouvé dans le stash sous `analysis/anamu_pipeline/`. Le namespace et la CLI `anamu-prototype` les isolent du moteur et des contrats récents. Les pyc ne sont pas repris. | Prototype alternatif : son analyse MIR, sa génération et ses modèles ne deviennent pas automatiquement les conventions communes du projet. |
| Opérations non committées et confrontation tonale | `anamu.application.operations`, `reference_ops` et `anamu.tonal.confrontation` récupérés avec provenance. | Les opérations de référence restent des démonstrateurs mécaniques, pas une intelligence musicale générale. |
| Pont d’intégration | `anamu_analysis.application_bridge` réutilise le lecteur et l’analyseur historiques pour alimenter les documents applicatifs, SQLite et les lectures de sonorités récupérées. | Aucune voix n’est inférée du canal ; durées inconnues exclues explicitement ; pas de réanalyse automatique d’un document modifié. |

Le [manifeste des sources](SOURCE_MANIFEST.json) identifie les fichiers, leurs empreintes d’origine, les commits et les worktrees de provenance. L’option `anamu-api` pointant sur un module inexistant n’a pas été reprise ; la façade réellement présente est Python.

Installation depuis la racine :

```bash
python -m pip install -e './analysis[audio]'
anamu-analyze --help
anamu-prototype --help
```

L’extra `prototype` ajoute les dépendances facultatives du pipeline alternatif. Ses parcours MIDI, synthèse simple et WAV ont été exécutés avec l’extra audio. Les corpus restent des entrées en lecture seule. Les sorties des parcours doivent aller dans une destination choisie ou `analysis/.cache/`, jamais écraser une entrée.

## Vérifications effectivement exécutées

Les traces détaillées sont dans [VALIDATION.json](VALIDATION.json). Les parcours historiques utilisent les requêtes musicales existantes, sans création ni exécution de suites de tests musicaux.

- **A08 : deux parcours réussis**, projection MusicXML/MIDI de MTE-1221 et étude de partiels de clarinette. Les coordonnées nominales, les reconstructions et les abstentions de pitch bend sont conservées dans les rapports.
- **A08 audio direct : un parcours réussi**, sur `MUS-3322X/attaque-courte-longue.mp3` : décodage effectif, sept partiels dans la fenêtre courte et dix dans la longue, rapports et écarts aux grilles conservés. Le blocage environnemental historique est levé ; aucune perception ni pratique culturelle microtonale n’est certifiée.
- **A07 : quatre parcours réussis**, groupements de portées, conteneurs de parties, contrôle natif MTE et projection non mesurée de percussion.
- **Parcours de référence : cinq réussites**, quatre confrontations percussion/partition et l’analyse complète du passage MTE-1221. « Analyse complète » désigne ici la commande historique, qui déclare elle-même ses limites ; ce n’est pas une certification musicologique complète de l’œuvre.
- **H26 : sept parcours réussis**, quatre fichiers d’opéra et trois passages pédagogiques ; la requête distincte oubliée sur la branche a été récupérée. Les interprétations et limites se trouvent dans les champs de rapport sélectionnés.
- **Parcours récents** : tonalité, préparation de dominante et harmonisation, collections diminuées, figures 6/4, mineur et sonorités exécutés. Les sorties JSON sont conservées ici ; ce sont des démonstrations bornées, pas des mesures de couverture générale.
- **Passage réel MTE-1221** : 64 notes lues par le moteur historique, 64 événements projetés et 64 relus depuis SQLite. L’analyse historique fournit 869 observations. Les lectures de sonorités utilisent les mêmes notes et intervalles temporels ; leurs résultats restent des candidats.
- **H13** : guides d’une dominante de sol vers do, chemins de classes de hauteur `11 → 0` et `5 → 4`. Cette géométrie ne prouve pas à elle seule une cadence dans une œuvre.
- **Prototype** : génération déterministe de 24 notes (graine 19, 8 temps, do majeur), MIDI réanalysé par le moteur historique et rendu WAV stéréo de 5,29 s à 44,1 kHz. Le fichier audio est produit ; sa qualité perceptive n’est pas certifiée.
- **Contrat C09 J1** : 5 vérifications et 4 contre-cas satisfaits sur le scénario existant. Les opérations y restent marquées placeholders ; le parcours ne clôt pas G01–G11.

Les modules récupérés ont été analysés syntaxiquement et importés sans erreur, puis réinspectés après les corrections d’intégration. Une importation réussie ne prouve pas la justesse de tous les algorithmes.

## Ce qui est conservé sans être réactivé

- Les anciens modules contrapuntiques, rythmiques et motiviques déjà intégrés ne sont pas remplacés par leurs versions de branches plus anciennes. La comparaison a retrouvé les contenus de code de 36 anciennes branches dans l’historique de main, et les raccordements de sept autres dans le code actuel. Les huit variantes de registre de concepts inspectées ne contiennent aucun ID absent du registre actuel.
- Les variantes de planning et d’architecture sont conservées en [patchs compressés](documentary-variants/README.md), avec leurs commits d’origine. Elles ne constituent pas de nouvelles consignes à suivre ni une invitation à recréer les neuf chantiers.
- Les anciens bilans récupérés sous [previous-deliveries/](previous-deliveries/) sont des archives datées. Leurs pourcentages, tests revendiqués et anciens chemins ne font pas foi pour le suivi courant.
- L’expérience PIAST du 8 novembre est conservée dans `retired-piast.patch.gz` et son historique. Elle concluait à ne pas promouvoir le modèle testé ; le volet émotion avait été retiré du périmètre. Elle n’est pas réintroduite comme dépendance du moteur.
- La modification non committée de `RevisionCommand` et `PatchOp` qui rendait mutables leurs structures gelées est préservée dans `preserved-model-change.patch.gz`, sans être appliquée. Les objets immuables et leurs sérialisations existantes sont conservés.
- Les suites de tests originales, les historiques des prototypes et les anciens fichiers de pilotage restent récupérables dans Git et dans la sauvegarde autonome faite avant nettoyage. Aucun corpus, cours ni support pédagogique n’a été remplacé par la consolidation.

Après le portage contrôlé, les références sources sont reliées à l’historique de main par une fusion de préservation utilisant l’arbre consolidé. Cette opération conserve tous leurs commits sans recopier en racine les anciens arbres ni rétablir leurs fichiers obsolètes. Elle ne doit pas être interprétée comme une validation automatique de tous les comportements présents dans ces anciens commits.

## Reprise du développement

Les neuf chantiers ont des apports existants et des compléments réels ; aucun n’est déclaré globalement terminé par le seul succès des exemples. Le suivi courant énumère les lacunes : convergence des représentations, raisonnement coopératif réellement musical, façade et transport applicatif, usages compositionnels intégrés, prosodie et orchestration, production sonore et empirique.

L’utilisateur peut employer « Recommencer la prise en charge » lorsque cette base est publiée et installée. La commande vérifie le checkout et l’historique de main, archive l’ancien état des agents/tâches, puis réimporte les statuts, les notes et les briefs courants. Elle ne supprime pas les worktrees historiques. Elle ne doit pas être confondue avec « Continuer », qui reprendrait les anciennes tâches.
