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
| Prototype `chantier/01-impl-mentation-principale` | Les sources et le travail d’identité/provenance du stash sont conservés dans le tag d’archive, hors du package actif. Les composants utiles seront extraits explicitement par C06, sans restaurer le pipeline parallèle. | Prototype alternatif : son analyse MIR, sa génération et ses modèles ne deviennent pas automatiquement les conventions communes du projet. |
| Opérations non committées et confrontation tonale | `anamu.application.operations`, `reference_ops` et `anamu.tonal.confrontation` récupérés avec provenance. | Les opérations de référence restent des démonstrateurs mécaniques, pas une intelligence musicale générale. |
| Pont d’intégration | `anamu_analysis.application_bridge` réutilise le lecteur et l’analyseur historiques pour alimenter les documents applicatifs, SQLite et les lectures de sonorités récupérées. | Aucune voix n’est inférée du canal ; durées inconnues exclues explicitement ; pas de réanalyse automatique d’un document modifié. |

Le [manifeste des sources](SOURCE_MANIFEST.json) identifie les fichiers, leurs empreintes d’origine, les commits et les worktrees de provenance. L’option `anamu-api` pointant sur un module inexistant n’a pas été reprise ; la façade réellement présente est Python.

Installation depuis la racine :

```bash
python -m pip install -e './analysis[audio]'
anamu-analyze --help
```

Les parcours du prototype ont été exécutés avant son archivage ; il n’est plus installé par défaut. Les corpus restent des entrées en lecture seule. Les sorties des parcours doivent aller dans une destination choisie ou `analysis/.cache/`, jamais écraser une entrée.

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

## Archives hors du parcours actif

Les anciens plans, patchs documentaires, recherches retirées, inventaires de récupération et prototype parallèle ne sont plus dans l’arbre courant ni dans le package installé. Ils restent dans le tag Git `archive/consolidation-20261220`, dans les historiques sources et dans les sauvegardes locales ; aucun travail n’est perdu.

Pour consulter un fichier archivé : `git show archive/consolidation-20261220:chemin/du/fichier`. Le chantier C06 vise une extraction ciblée du rendu utile ; il ne doit pas réinstaller l’ancien pipeline, son modèle Score, son MIR ou sa génération Markov.

Les opérations de démonstration sont dans `anamu.examples` et doivent être enregistrées explicitement pour un exemple. Les deux fabriques de registre de production sont vides par défaut : aucune opération factice n’est présentée comme une capacité réelle.

## Plan et reprise

Le [plan exécutable](../planning/WORK_PLAN.json) décrit la première itération, ses 20 tâches bornées, leurs dépendances entre chantiers et leurs critères. Le [suivi courant](../../AVANCEMENT.md) reflète leur exécution ; leur achèvement n’est pas celui de tout AnaMu.

« Recommencer la prise en charge » archive l’état précédent, vérifie main et charge ce plan relu, sans refaire une architecture générale ni un nouvel inventaire de l’existant. L’utilisateur décide du lancement ; aucun agent n’est lancé pendant la préparation.
