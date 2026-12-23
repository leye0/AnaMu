# AnaMu — volet indépendant de mise en commun et d'analyse

`anamu-analyze analyse-piece morceau.mid --midi-profile gm1` produit par
défaut `lecture.json` et `lecture.md`. Pour une entrée MIDI seule, ce parcours
demande les fournisseurs de la lecture actuelle, avec un statut explicite
pour les recherches non demandées. `--complete-analysis` exécute tous les
détecteurs avant cette même lecture ; `--format both` ou `--format json`
conserve les rapports de traits et l'analyse complète. Les modalités
supplémentaires, preuves complètes et expansions demandent aussi ce parcours
complet. L'API `engine.analyse` reste complète par défaut.
Voir la [comparaison musicale des deux portées](examples/reading-scope-execution.md).

L'accélérateur natif facultatif s'installe avec
`python -m pip install -e './analysis[performance]'` depuis la racine.
`--profile-detectors` mesure les temps et les comptes sans sérialiser les
preuves pour mesurer leur taille ; `--profile-detector-sizes` ajoute cette
mesure coûteuse. Voir les [mesures et vérifications musicales](examples/cli-performance-execution.md).

## Base récupérée — 20 décembre 2026

Le [bilan de reprise](recovery/README.md) décrit la consolidation des branches. Le moteur `anamu_analysis` conserve ses lecteurs, ses concepts et ses parcours. Les opérateurs récupérés sont dans `anamu`, le prototype alternatif est conservé dans le tag d’archive, hors du package actif. Les appels de `anamu_analysis.application_bridge` exposent les données réelles du moteur sous les contrats applicatifs récupérés.

Le suivi courant est [AVANCEMENT.md](../AVANCEMENT.md), les paliers historiques sont dans [progress/HISTORIQUE.md](progress/HISTORIQUE.md). Un seul fichier de suivi est présent à la racine ; aucun redémarrage ne doit assimiler « non chiffré » à « aucun existant ».


Ce volet commence la réunion de **tous les cours et connaissances disponibles** pour analyser un morceau. Il lit les sources existantes sans modifier les fiches, leur site, leurs exemples ou les corpus. Son code, ses contrats et ses rapports sont séparés sous `analysis/`.

## Orientation du chantier

Exploiter toute la matière académique disponible pour construire une intelligence musicale commune capable d'analyser, composer, critiquer, corriger et transformer. Voir les [consignes](AGENTS.md) et le [plan opérationnel](planning/PLAN_RAISONNEMENT_MUSICAL.md). La couverture se mesure par les apprentissages mobilisables et les analyses réalisées, sans quota de preuves ni de cas. Le noyau musical (représentations, relations, transformations, contraintes et critères d'évaluation) doit servir aux deux usages dès sa conception : l'analyse interprète une réalisation, la composition en propose et en évalue de nouvelles avec les mêmes connaissances. Les stratégies propres à chaque usage restent distinctes, sans duplication du savoir. La décision du 14 décembre 2026 ([goal.md](../goal.md)) ouvre le développement compositionnel incrémental et les réalisations originales nécessaires. Voir [architecture](../architecture.md) et [avancement](../AVANCEMENT.md).

Les [concepts](knowledge/concepts.json), [assertions musicales](knowledge/mentions/), [contributions aux concepts](knowledge/material-knowledge-maps/links.json) et [sources des connaissances acquises](knowledge/source-provenance.json) conservent les apprentissages déjà rapprochés, leurs distinctions et leurs preuves. Le [contrat de raisonnement](architecture/CONTRATS_PREUVES_ET_RAISONNEMENT.md) sépare observations, connaissances et conclusions.

Le [planificateur de preuves](planning/DEMONSTRATION_PLAN_PREUVES.md) dispose de 47 types de preuve. Le [registre de routes issues des assertions](planning/ROUTES_ISSUES_ASSERTIONS.md) fournit cinq opérations et onze tâches reliées à quinze assertions versionnées. Le [premier adaptateur d'observations réelles](planning/PREUVES_ENTREES_REELLES.md) a exécuté deux parcours Python sur les MIDI CM-211 et CM-343 (140 attaques au total), sans promouvoir les notes en fonctions ni gestes. Une compilation Python de parcours électroacoustique a également vérifié quatre assertions et laissé les deux tâches bloquées sans preuves audio. Ces parcours partiels ne certifient pas de capacité musicologique indépendante.

## Ce qui existe dans cette première version

| Niveau | Contenu | Portée |
|---|---|---|
| Sources universitaires | 424 documents pour 419 cours : 378 du registre, 41 complémentaires et cinq fiches supplémentaires de cours déjà présents; huit familles de choix explicites | Une fiche indexée n'est pas un cours maîtrisé |
| Connaissances documentaires | Sections des fiches, lots bruts et références transversales; données JSON des registres et manifestes | Texte et métadonnées préservés, sans conversion automatique en règles |
| Concepts communs | 25 premiers concepts avec définition, prérequis, sources localisées, modalités, distinctions et limites | 21 fiches reliées partiellement; la réconciliation complète reste à faire |
| Premier moteur | Six mécanismes génériques sur les événements MIDI | Observations et candidats structurels, pas analyse universitaire complète |
| Rapport | Observations localisées, sources, état de chaque concept et audit de chaque cours | Les connaissances non intégrées ou non implémentées restent visibles |

Le [relevé de couverture](knowledge/coverage.json) et le [tableau de tous les cours](knowledge/course-coverage.csv) sont des instantanés reproductibles. Les cours inconnus, partiels, non algorithmiques et complémentaires restent distingués. Les données structurées conservent notamment les cartes thématiques qui ne figurent pas intégralement dans les fiches.

**Exhaustivité de lecture ≠ exhaustivité d'analyse.** Le moteur ne prétend pas appliquer toutes les connaissances parce qu'il a lu tous les fichiers. Aucun cours n'est encore entièrement intégré sémantiquement. Une connaissance sans mécanisme approprié apparaît comme à intégrer ou à implémenter, sans résultat inventé.

## Architecture

1. **Inventaire sans perte** : partition des documents en fragments, arborescence des sections, lignes et empreintes de sources. Leur concaténation restitue tout le texte. Les métadonnées JSON sont conservées séparément comme sources.
2. **Rapprochement curaté** : les concepts réunissent explicitement plusieurs preuves de cours; leurs prérequis et distinctions forment un graphe vérifié. Une ressemblance de titre ou un mot-clé ne produit pas une équivalence.
3. **Lecture du morceau** : événements MIDI, identifiants de notes, ticks, canaux, commandes et avertissements; aucune voix musicale assignée automatiquement.
4. **Plan d'analyse complet sur les concepts rapprochés** : chacun reçoit un état, y compris les cas bloqués par les entrées, non implémentés ou sans observation correspondante. Les autres apprentissages restent à intégrer selon leur contenu musical.
5. **Observations et interprétations** : les propriétés encodées sont séparées des candidats et des fonctions musicales non établies. Les sources et événements permettant de revoir chaque observation sont conservés dans le JSON.

Les instructions opérationnelles de cinq documents de pilotage sont exclues des preuves musicales; leurs chemins et cette exclusion sont déclarés dans l'inventaire. Les fiches, 58 lots bruts, audits, pistes de sources, synthèses et 30 fichiers JSON de `docs/data/` sont pris en entrée. Le corpus d'œuvres n'est pas assimilé aux connaissances : un morceau choisi dans ce corpus est une entrée à analyser.

## Premier contrat d'observation

- Inventaire des attaques, relâchements, canaux et contrôleurs, avec événements sources.
- Ensembles de touches actives et lectures de triades/septièmes candidates. Les symétries augmentées ou diminuées conservent toutes les fondamentales compatibles.
- Récurrences de trois groupes d'attaques par piste/canal, exactes ou sous transposition constante avec le même rythme noté. Ce ne sont pas automatiquement des motifs ou des voix.
- Mètres et tempos explicitement encodés, avec conflits simultanés et absences signalés.
- Distributions de vélocités, distinctes du volume acoustique et de l'accent perçu.
- Contrôleurs de pédale, distincts du geste, de l'amortissement et de la résonance réelle.

Le profil MIDI est **inconnu par défaut**. `--midi-profile gm1` est une hypothèse déclarée par l'appelant; seul ce contrat permet ici d'exclure le canal 10 humain des sonorités de hauteurs. Il ne transforme pas les noms GM en instruments réels. Les durées sont celles des touches : sustain, résonance et commandes All Notes Off ne sont pas simulés. Les événements restent disponibles et les limites sont déclarées.

Le MIDI de type 2 et la division SMPTE sont arrêtés explicitement : une chronologie commune ou une résolution PPQ ne leur est pas inventée. Les notes non appariées, les empilements d'une même touche, les canaux partagés entre pistes et les SysEx sont signalés. Un résultat vide signifie absence d'observation sous le mécanisme limité, pas absence du phénomène musical.

## Relations harmoniques contextualisées

Le moteur examine les figures 6/4 sur des lignes sources monophoniques et des sonorités contiguës : résolution 4→3 et 6→5 sur basse stable, passage conjoint de basse entre deux positions d'une collection, ou broderies sur basse stable. Les relations chromatiques et mouvements de lignes sont définis dans `anamu_analysis/voice_leading.py`, indépendamment du MIDI, et pourront évaluer de nouvelles réalisations en composition. Le rapport localise les événements et conserve la lecture comme candidate; une piste/canal ne prouve pas une voix, une figure ne prouve pas une cadence. Source : CM-211, sections sur les trois 6/4 et la conduite des voix.

## Dominantes, tonicisations et continuations

Le noyau `anamu_analysis/tonal_relations.py` évalue les destinations réelles des dominantes candidates, les mouvements de sensible et de septième, les détournements vers vi et les déplacements parallèles de lignes. Une référence tonale provisoire est suivie par les arrivées de septièmes sur une triade en position fondamentale. Une nouvelle arrivée peut être suivie d'un retour ou de nouveaux appuis sur la cible : cela distingue des hypothèses de tonicisation et de région sans certifier une modulation. Les triades seules ne changent pas la référence; les limites de phrase ne sont pas déduites des silences. Les opérations indépendantes du MIDI sont réutilisables en composition. Voir [les exécutions CM-212 et HR-212](examples/tonal-continuations-execution.md).

## Lectures chromatiques concurrentes

Le noyau `chromatic_relations.py` conserve les quatre destinations de la septième diminuée, compare la sensible effectivement résolue et le voisinage chromatique à note commune, et distingue les directions de sixte allemande et de septième de dominante enharmonique. Les graphies restent inconnues en MIDI. Voir [les deux études exécutées](examples/chromatic-context-execution.md).

## Substitutions, emprunts et pivots

Le noyau `tonal_context.py` relie la conduite des notes-guides à la substitution tritonique, compare les degrés diatoniques de deux centres candidats et repère les couleurs du mineur parallèle entre deux appuis majeurs compatibles. Le pivot reste une hypothèse parmi d'autres. Les relations sont indépendantes du support et pourront évaluer des réalisations compositionnelles. Voir [les parcours HR-211 et CM-212](examples/tonal-context-execution.md).

## Conduite des lignes et dissonances

Le noyau `contrapuntal_relations.py` distingue les mouvements obliques, contraires, similaires et parallèles, ainsi que les croisements et classes parfaites répétées. La même note active est identifiée par son événement, non par sa hauteur seule : le retard préparé tenu et l'appoggiature attaquée sont comparés à partir de trois tranches et de la grille encodée. Il repère également deux attaques sur une note grave complète. Les relations ne constituent pas un jugement de conformité stylistique. Voir [les parcours OCOMP-250, MUTH-150 et MTE-1110](examples/contrapuntal-execution.md).

## Transformations entre lignes

Le noyau `melodic_relations.py` compare les suites d'attaques de deux lignes sources : transposition constante, inversion des intervalles, rapport temporel rationnel et conformité séparée des durées. Il distingue délai, recouvrement des fenêtres et recouvrement effectif des intervalles de touches. Les silences étendus peuvent borner la recherche, sans déclarer une phrase ou un sujet. Voir [les parcours OCOMP-250 et MUTH-304](examples/melodic-relations-execution.md).

## Arrivées cadentielles et articulation

Le noyau `cadential_relations.py` rapproche les critères de position fondamentale et de hauteur supérieure pour les configurations V–I, et distingue le mouvement V–vi compatible en majeur. Il conserve les relâchements de notes, les petits intervalles de silence et l'activité ultérieure sans prolonger artificiellement les touches. Une succession compatible n'établit ni la tonique ni la fonction de clôture. Voir [les parcours OLART-234, MUTH-150 et HR-212](examples/cadential-arrivals-execution.md).

## Groupements et placement rythmiques

Le noyau `rhythmic_relations.py` compare les partitions binaires/ternaires d'une mesure à la distribution exacte des attaques ou à des niveaux de vélocité séparés; il conserve les écarts signés à une grille choisie, y compris les alternatives en cas d'équidistance. L'adaptateur `rhythmic_observations.py` compare les couches sources aux croches de référence dans les mesures complètes des régions de signature déclarée. Les déclencheurs de percussion sont distingués par touche uniquement sous GM1. La battue, la perception et le groove ne sont pas déduits. Voir [les parcours CM-320, OCMUS-105 et OMPRD-386](examples/rhythmic-context-execution.md).

## Flux rythmiques et cycles concurrents

Les relations de `pulse_relations.py` comparent les profils circulaires réguliers, leurs rapports non emboîtés, leurs phases et leurs coïncidences; une réduction peut conserver l'union des dates tout en retirant une position d'un flux. Les suites d'intervalles égaux permettent aussi d'examiner une période concurrente aux barres, en distinguant retour de phase calculé et rencontres observées. `pulse_observations.py` utilise les mêmes profils sources que les groupements précédents. Aucun flux ne prouve une polymétrie ressentie. Voir [les trois études OCMUS-105 exécutées](examples/pulse-relations-execution.md).

## Horloges et changements de métrique

`tempo_relations.py` convertit les ticks en microsecondes rationnelles à partir de la carte de tempo et compare les durées nominales de noire, de mesure et de valeurs rythmiques. `tempo_observations.py` confronte ces relations aux intervalles d'attaque de couches sources dans les fenêtres voisines. Une égalité arithmétique ne fixe ni la battue entendue ni une modulation métrique choisie. Voir [l'étude CM-320 exécutée](examples/metric-clock-execution.md).

## Retours formels indépendants

Le noyau `formal_relations.py` compare des profils d'attaques de hauteurs, des collections, des positions rythmiques et la hauteur minimale à la première attaque. Les changements de ces axes sont séparés, et les retours de dessin sont comparés aux retours de collection. `formal_observations.py` construit les profils par mesure complète et piste/canal GM1. Les attaques ne nécessitent pas d'apparier les relâchements : des notes simultanées de même hauteur restent des événements distincts. Un retour exact de dessin n'est pas une preuve d'identité thématique ou de segmentation formelle. Voir [le parcours OCOMP-367](examples/independent-formal-returns-execution.md).

## Trajectoires de destinations cadentielles

Le noyau `cadential_trajectory.py` compare les destinations successives issues de `cadential_relations.py`, recherche le retour ultérieur à une destination précédente et vérifie la transposition commune éventuelle des deux sonorités observées. La poursuite ou l'arrêt de l'activité de hauteur reste explicite, sans établir la fonction formelle des arrivées locales. Voir [le parcours OLART-234](examples/cadential-trajectory-execution.md).

## Échanges de dessins entre couches sources

`relay_relations.py` compare les profils d'attaques pour reconnaître des échanges réciproques de deux parties et relever les parties actives qui restent inchangées. `relay_observations.py` réutilise les profils du moteur formel, relie les occurrences aux événements et compare séparément leurs vélocités et durées de touche. Le résultat ne détermine pas automatiquement quelle partie porte le thème ni la saillance instrumentale. Voir [le parcours OLART-234](examples/source-profile-exchange.md).

## Permutations d'appuis entre registres

`register_relations.py` réutilise les comparaisons affines du noyau mélodique pour reconnaître les permutations réciproques d'appuis graves et aigus par transposition d'octave. `register_observations.py` sélectionne uniquement les extrema uniques des attaques au début des mesures complètes, sans reconstruire une voix ni inférer une basse harmonique. Les durées sont évaluées séparément. Voir [le parcours OLART-234](examples/register-anchor-exchange.md).

## Retours avec attaques intercalaires

`figuration_relations.py` compare des profils d'attaques sur une grille explicite et l'inclusion des événements intercalaires. L'adaptateur `figuration_observations.py` réutilise les observations formelles et conserve les identifiants, les différences de vélocité et de durée. Le résultat ne déclare pas automatiquement les notes sur grille structurelles ni les notes intercalaires ornementales. Voir [le parcours OLART-234](examples/anchor-preserving-figuration.md).

## Continuations contrastées après une même entrée

`continuation_relations.py` compare les préfixes d'attaques de toutes les couches sources à leur première occurrence et conserve la première divergence effective, ou la limite de comparaison. `continuation_observations.py` utilise les débuts de mesures complètes déjà relevés, conserve les attaques jusqu'à la fin réelle de la région, et compare séparément les vélocités et durées de touche du matériau commun. Les identifiants d'événements sont conservés. Une entrée identique n'établit pas une fonction de réexposition. Voir [le parcours OLART-234](examples/contrasting-continuations.md).

## Réorganisation des blocs d'attaques

`order_relations.py` compare des passages de même longueur en établissant une bijection de profils de mesures sous transposition chromatique locale, puis fusionne les correspondances contiguës qui gardent la même transposition. `order_observations.py` conserve les couches, identifiants, durées et vélocités. L'ordre n'est pas utilisé pour résoudre arbitrairement les profils dupliqués. Voir [le parcours OLART-234](examples/reordered-attack-blocks.md).

## Contrastes indépendants et destinations

`contrast_relations.py` reconnaît quatre combinaisons effectivement observées de deux changements de profils mesure/couche disjoints. Il réutilise les relations tonales pour comparer une collection d'attaques distribuées de préparation et le premier groupe d'attaques de la dernière mesure; ces indices ne certifient pas une cadence. `contrast_observations.py` conserve les événements et compare les commandes des états répétés. Voir [le parcours OLART-234](examples/independent-profile-contrasts.md).

## Entrées déplacées sur un fond invariant

`placement_relations.py` compare les profils de commandes de deux réalisations : une couche doit se déplacer par translation exacte tandis que le fond reste invariant. `placement_observations.py` délimite les passages par les mesures avec activité de touches, y compris les tenues sans réattaque, puis compare les touches actives du fond aux deux dates. Voir [le parcours OLART-234](examples/displaced-layer-entry.md).

## Réductions locales et retours harmoniques emboîtés

`reduction_relations.py` réutilise les relations de conduite des voix, de six-quatre et de dominante. Il relie les notes intérieures à leurs appuis candidats tout en conservant les mouvements non classés et les lectures fonctionnelles concurrentes; il relève également les retours harmoniques contenant des relations locales. Aucun événement n'est supprimé, et les appuis ne sont pas déclarés structurels. Voir [les parcours MUTH-251 et CM-211](examples/local-reduction-context.md).

## Dominantes terminales et trajectoires supérieures

`terminal_directions.py` relève des triades terminales compatibles avec la dominante d'un appui antérieur, distingue inactivité de touches et fin de mesure, et compare les directions des attaques extrêmes. Deux parcours peuvent partager les mêmes touches terminales tout en arrivant par des directions opposées. Voir [le parcours MUTH-151](examples/terminal-dominant-directions.md).

## Appuis graves persistants

`bass_support_relations.py` suit une touche grave unique dans une même partition source, conserve les identités des événements et les collections supérieures successives. Il distingue un événement tenu des réattaques contiguës, sans assimiler la stabilité du grave à une fonction de pédale. Voir [les quatre parcours musicaux](examples/persistent-bass-support.md).

## Combinaisons de fonctions de phrase

`phrase_relations.py` compare la répétition, le retour complet et la séquence de fragments sous transposition chromatique ou diatonique, en utilisant les arrivées cadentielles du noyau existant. Les fenêtres métriques sont paramétrées (2+2+4 par défaut); les fonctions restent candidates, une dominante médiane ne certifiant pas une demi-cadence. Voir [le parcours MUTH-151](examples/phrase-role-combinations.md).

## Déplacements de cellules successives

`cell_sequences.py` réutilise la comparaison chromatique/diatonique de `phrase_relations.py` sur des cellules métriques adjacentes, distingue la direction des déplacements et relève les attaques intercalaires et sonorités initiales. Les références diatoniques proviennent des arrivées du noyau cadentiel; elles ne prouvent pas une tonalité globale. Voir [les parcours MUCO-242 et MUTH-151](examples/adjacent-cell-sequences.md).

## Couverture des entrées et chevauchements

`subject_relations.py` compare un modèle initial délimité par le repos aux reprises strictement transposées, et conserve les amorces séparément des entrées complètes. Les opérateurs existants de découpage et de recouvrement des touches sont réutilisés. La couverture ne certifie pas la fonction du sujet, ni une strette. Voir [le parcours MUTH-304](examples/reference-entry-coverage.md).

## Chaînes de fondamentales et déplacements parallèles

`harmonic_sequences.py` compare les chaînes de quintes descendantes des gabarits compatibles avec la position fondamentale aux déplacements parallèles des lignes aux frontières de groupes. Le noyau tonal relève les arrivées compatibles indépendamment de la régularité des chaînes. Voir [le parcours HR-212](examples/harmonic-root-motion-chains.md).

## Étendues de l'ouverture et continuations récurrentes

`opening_relations.py` compare les premières entrées à différentes étendues de l'ouverture, sans imposer une frontière de sujet au premier repos. Il compare les continuations après les entrées complètes successives et cherche leur parenté stricte à un fragment du modèle. Voir [les parcours CP-311 et MUTH-304](examples/opening-extent-alternatives.md).

## Entrées notées et variantes de graphie

Le parcours `score-entries` lit une partition Humdrum **kern à spines explicites (sous-ensemble documenté), sélectionne une référence indiquée par l'utilisateur et compare les entrées chromatiques, diatoniques et les têtes allongées. Les liaisons prolongent les événements, les accords interrompent la recherche monophonique et la lecture sic est préférée à l'ossia. Les identifiants de lignes sources sont conservés. Il ne s'agit pas d'une séparation automatique de voix, ni d'une analyse complète de partition.

Depuis `analysis/`, avec le fichier externe cité dans [le parcours BWV 846](examples/notated-entry-variants.md) :

```sh
python -m anamu_analysis score-entries /chemin/wtc1f01.krn --reference-spine spine:3 --reference-attacks 14
```

Ce parcours ne requiert pas de MIDI; le sous-programme `analyse` MIDI continue de traiter les fichiers supplémentaires comme des entrées non alignées/non interprétées. Le fichier externe de partition n'est pas ajouté au dépôt.

Le même parcours fournit maintenant une carte des premières entrées par voix, des intervalles sans entrée complète, des groupes de recouvrements effectifs et des amorces incluses ou non dans un énoncé complet. Voir [l'organisation de BWV 846](examples/notated-entry-architecture.md). Ces indices ne déterminent pas automatiquement la fonction formelle.

Le parcours compare également les sonorités écrites et les arrivées du noyau cadentiel à la position des entrées complètes. Les accords gardent leurs hauteurs sans séparation de voix. Voir [les arrivées et la poursuite des entrées](examples/notated-arrival-context.md).

Pour une réponse adaptée explicitement choisie et des positions d'attaque simultanées, par exemple BWV 847 :

```sh
python -m anamu_analysis score-entries /chemin/wtc1f02.krn --reference-spine spine:2 --reference-attacks 20 --response-reference spine:3@0 --grouped-attacks
```

Les deux options sont indépendantes; `--response-reference` est répétable et ses offsets sont des positions d'attaque à partir de zéro. Lorsque l'une des options est active, l'offset du sujet compte aussi les positions écrites, même si elles comportent un accord; le comportement précédent sans options est inchangé. Les patrons doivent être monophoniques et de même longueur. Voir [le transfert BWV 847](examples/notated-response-templates.md).

Pour les variantes locales aux extrémités, activer explicitement `--endpoint-variants` :

```sh
python -m anamu_analysis score-entries /chemin/wtc1f03.krn --reference-spine spine:3 --reference-attacks 17 --response-reference spine:2@0 --grouped-attacks --endpoint-variants
```

L'option exige un corps chromatique et une grille d'attaques conservés, et distingue broderie initiale, passage initial et octave terminale. Les ornements écrits supplémentaires sont conservés dans le recouvrement. Le lecteur accepte aussi une division terminale synchronisée de la dernière spine, sans liaison ouverte et sans données après sa réunion (hors barre de fin et terminaison). Les autres divisions indépendantes restent refusées. Voir [le parcours BWV 848](examples/notated-endpoint-variants.md).

Pour les reprises thématiques dont la tête ou les intervalles internes changent, activer `--thematic-variants` :

```sh
python -m anamu_analysis score-entries /chemin/wtc1f06.krn --reference-spine spine:3 --reference-attacks 12 --grouped-attacks --endpoint-variants --thematic-variants
```

Les offsets sont alors des positions d'attaque écrites. Cette option ajoute une observation indépendante des entrées complètes : inversion diatonique, tête longue (trois quarts par défaut) et réécriture à une seule jointure avec deux segments d'au moins cinq notes. Les résidus et les dates de divergence sont conservés; le modèle exact chromatique du noyau mélodique est réutilisé. Les accords interrompent cette nouvelle comparaison, même si le parcours des entrées ordinaires autorise leurs membres. Les départs déjà intégraux ne sont pas recomptés. Les relations sont rapprochées des entrées simultanées et des arrivées harmoniques de la plage effectivement reconnue. Le lecteur accepte aussi les parenthèses initiales de liaison de phrasé, sans les interpréter comme des prolongations de note. Voir [le parcours BWV 851](examples/notated-thematic-variants.md).

## Collections de hauteurs et organisation post-tonale

Le noyau `pitch_class_relations.py` sépare les ensembles des ordres : forme normale et première (convention de compactage vers la gauche), vecteur d'intervalles, symétries, T/I, relation Z, intersections et transformations ordonnées T/I/R/RI. Les familles par tons, pentatonique et octatonique sont comparées en inclusion ou égalité sans supposer un centre. Le même noyau sert aux observations de forme préexistantes. Deux détecteurs sont intégrés au parcours MIDI ordinaire : `pitch_collection_context` (attaques par mesure, avec partie de mesure terminale explicite) et `pitch_paired_context` (sonorités et fenêtres de douze attaques ordonnées). Les deux exigent le profil GM1 ; le second est bloqué si les appariements sont ambigus. Les résultats ne certifient ni segmentation musicale, ni fonction, ni technique sérielle globale. Voir [le parcours des études post-tonales](examples/posttonal-collections-execution.md).

Le même noyau compare les régions maximales de collections selon les attaques et, indépendamment, les durées cumulées (notes traversant une frontière incluses). Les seuils par fenêtre sont explicites ; les classes manquantes, les événements étrangers et les lectures concurrentes sont conservés. Le parcours MIDI mobilise les deux voies selon les contrats précédents. Pour les partitions encodées en tables DCML linéaires, un parcours distinct accepte les tables de notes et mesures et garde les segments liés sans les recompter comme attaques :

```sh
python -m anamu_analysis score-collections /chemin/notes.tsv /chemin/measures.tsv --max-outside 1/8
```

Voir [les 64 mesures de Voiles et le transfert aux exemples MIDI](examples/collection-regions-voiles.md). Ce lecteur n'infère ni durée acoustique, ni centres, ni forme, ni réalisation des ornements. Les sources externes ne sont pas redistribuées.

Les profils d'appui ajoutent, pour chaque plage de grille ou région candidate, les leaders séparés par fréquence, début de mesure, extrêmes des attaques, durée de note cumulée et temps aux extrêmes actifs. Les portées ou partitions sources restent distinctes ; le recouvrement temporel est explicite, sans conclure à la polytonalité. Les paires d'inversion aux attaques simultanées distinguent le paramètre modulo 12, les milieux enregistrés et les symétries de la collection. Aucun axe unique ni tonique n'est forcé. Pour ajouter une plage choisie à la comparaison sur partition, utiliser par exemple `--support-range 1:14 --support-range 5:14` (comptes de mesure DCML inclusifs). Voir [les appuis et axes de Voiles](examples/pitch-support-voiles.md).

## Voicings, accords-gammes et réallocation des couches

Le détecteur `jazz_voicing_context` compare la géométrie enregistrée, les coquilles avec omissions, extensions et collections compatibles, puis les arrivées candidates de dominante et les mouvements des notes-guides sur des couches monophoniques locales. Il réutilise le noyau des classes et les relations tonales. La réallocation exacte entre blocs voisins de 2 à 4 mesures conserve hauteur, dates, durée de touche et vélocité tout en comparant les affectations piste/canal. Profil GM1 et appariements non ambigus requis. Voir [les cinq études de voicings](examples/jazz-voicings-execution.md). Les lectures restent concurrentes et ne sont pas des étiquettes harmoniques certaines.

## Géométrie temporelle des textures orchestrales

`orchestral_texture_context` sépare couches actives, notes, touches distinctes et classes, avec distributions en ticks et silences. Il conserve les ambitus, durées aux extrêmes, coactivité, recouvrements, unissons et octaves par paire de couches, et les attaques de percussion séparées. Les changements d'inventaire aux frontières de grille et les suites d'attaques synchrones à intervalle constant sont distincts. Le profil GM1 et les appariements non ambigus sont exigés; pas de voix, nombre d'interprètes, masquage ou fonction formelle inférés. Voir [les études orchestrales](examples/texture-geometry-execution.md).

Le même détecteur rapproche les blocs glissants de quatre mesures dont un chemin d'attaques complet est conservé au registre ou à l'octave mais dont la couche ou le fond change. Les chemins sélectionnés (couche d'attaques monophonique ou extrêmes aigus non ambigus) ne sont pas des voix inférées. Le rapport sépare conservation des dates et classes, multiensembles, registre, durées et verticales actives (notes tenues incluses), sur l'ensemble et hors chemin choisi. Voir [les comparaisons de réorchestration](examples/reorchestration-material-execution.md).

## Frappes, réallocation et contraintes d'exécution déclarées

`percussion_context` sépare les dates de frappe, les touches GM1, l'affectation piste/canal, les vélocités, les durées de commande et les commandes CC64. Les comparaisons glissantes de blocs de quatre mesures complètes conservent les multiensembles; aucune résonance ni aucun exécutant ne sont déduits des commandes. Les attaques restent accessibles lorsque les relâchements sont ambigus. `performance_setup_context` exige une affectation explicite et évalue un budget d'actions et les délais entre groupes consécutifs monosurfaces selon les contraintes fournies. Le parcours MIDI général accepte `--performance-setup fichier.json`. Le parcours ciblé est :

```sh
python -m anamu_analysis percussion-study /chemin/etude.mid --midi-profile gm1 --setup /chemin/setup.json
```

La configuration optionnelle contient `assignments` (clés `track:1:channel:9`, valeurs `player` et `surface`), et `players` (identifiants, `max_actions` et éventuellement `min_transition_ticks` sous forme de dictionnaire surface de départ → surface d'arrivée → ticks). `surface: "gm_key"` distingue les numéros GM d'une couche de percussion, pas des dispositifs physiques. Les événements non assignés sont listés; aucun seuil par défaut n'est imposé. Voir [les études de percussion et de contraintes](examples/percussion-execution.md).

## Exécuter

Depuis le dossier `analysis/`, avec Python 3.11 ou plus récent :

```sh
python -m venv .venv
.venv/bin/python -m pip install -e .
.venv/bin/python -m anamu_analysis inventory --out .cache/inventory
.venv/bin/python -m anamu_analysis inspect berklee:CM-211
.venv/bin/python -m anamu_analysis analyse ../docs/courses/mcgill/MUTH-251/exemple.mid --midi-profile gm1 --out .cache/harmonie
```

`inventory` produit `knowledge.json.gz`, `coverage.json` et `courses.csv`. `analyse` produit `report.json` et `report.md`; le JSON comporte l'audit des 424 documents de cours et la provenance complète, le Markdown facilite la lecture des résultats.

Les sorties peuvent être écrites sous `analysis/` ou dans un dossier extérieur, pas dans les sources du reste du dépôt. Elles restent ignorées sous `.cache/`. La dépendance de lecture est `mido==1.3.3`; aucun appel à un modèle externe ni service payant n'est effectué.

Les options `--audio`, `--score`, `--lyrics`, `--context` enregistrent la présence et l'empreinte d'autres fichiers. Les adaptateurs audio et MusicXML couvrent les opérations restreintes décrites ci-dessous; les paroles et le contexte restent non interprétés. Fournir un fichier ne rend pas toutes les connaissances de sa modalité analysables.

## Étendre la connaissance et les mécanismes

Suivre les [consignes normatives](AGENTS.md) et le [plan opérationnel](planning/PLAN_RAISONNEMENT_MUSICAL.md). Lire des ensembles cohérents de fiches et synthèses ; en tirer les connaissances distinctes, procédures, interactions et variantes de contexte. Réutiliser les opérations existantes et intégrer les nouvelles au moteur, puis exécuter un parcours musical réel autorisé. Relier les résultats à des sources et événements pertinents, à partir des sources directes. Exposer les manques de données ou de capacités. Mesurer les capacités effectivement disponibles et les phénomènes interprétés, non des compteurs documentaires.

Les prochains développements sont les relations entre voix, sonorités, basses, harmonie et phrasé, ainsi que les adaptateurs partition, audio, paroles et contexte nécessaires aux autres domaines. Ne pas réduire la matière aux phénomènes faciles à coder en MIDI. Les connaissances doivent être mobilisables en composition dès que pertinent ; la génération incrémentale est autorisée par goal.md.

Les [rapports de démonstration](examples/) montrent la portée réelle de cette première version ; ils ne constituent pas une expertise indépendante.


### Notation MusicXML, graphies et comparaison événementielle

```bash
python -m anamu_analysis score-notation piece.musicxml --midi piece.mid --midi-profile gm1
python -m anamu_analysis analyse piece.mid --midi-profile gm1 --score piece.musicxml
```

Le premier parcours accepte aussi une partition seule. Le second intègre les observations de partition à l'analyse MIDI. Les coordonnées en ticks de partition restent séparées de celles du MIDI. Seul le MusicXML linéaire non compressé avec mesures explicites alignées est interprété ici. Les lectures concurrentes du noyau tonal sont enrichies par les graphies, les mouvements de voix explicites et les arrivées locales; l'identité des touches n'établit ni l'identité des fonctions ni une modulation. Les notes de percussion écrites conservent leurs positions graphiques, parties, instruments et éventuelles touches nominales séparément. Le rapprochement avec le MIDI est exact en fractions de noires, sans recalage ni appariement inventé des voix. Voir [exécutions sur quatre partitions](examples/notation-execution.md).

### Signal audio et mesures explicites

Installer l'extra `audio` (NumPy), ainsi que FFmpeg et FFprobe sur le système. Le parcours `audio-study` lit le premier flux audio, préserve fréquence d'échantillonnage et canaux et expose niveau RMS, pic et profils par seconde. Un JSON `--spec` peut déclarer des `windows` (identifiant `id`, intervalle `seconds`, `channel` optionnel, `bands_hz`, `nfft`, `fundamental_hz`, `search_hz`, `harmonics`), des `transitions` (identifiant, `search_seconds`, `reference_seconds`, `direction`, `window_ms`, `hop_ms`, `run`) et des paires `compare_windows`. Sans fenêtres déclarées, aucune tenue, fondamentale ou attaque isolée n'est inventée.

```sh
python -m anamu_analysis audio-study piece.mp3 --spec fenetres.json
python -m anamu_analysis analyse piece.mid --audio piece.mp3 --audio-spec fenetres.json
```

Les indices d'échantillons audio sont distincts des ticks MIDI; aucun alignement implicite. Les résultats numériques n'établissent ni sonie, ni fusion, ni masquage, ni geste. Voir [exécution de l'étude d'attaque](examples/audio-envelope-execution.md).

#### Comparer deux rendus et projeter une horloge MIDI déclarée

```sh
python -m anamu_analysis audio-study candidat.mp3 --reference temoin.mp3 --midi source.mid --midi-profile gm1 --spec comparaison.json
python -m anamu_analysis analyse source.mid --audio candidat.mp3 --audio-reference temoin.mp3 --audio-spec comparaison.json --midi-profile gm1
```

Les options MIDI et référence sont indépendantes. Dans le JSON, `paired_windows` contient des objets avec `id`, `candidate_seconds`, `reference_seconds`, canaux optionnels `candidate_channel` et `reference_channel`, `bands_hz` et `nfft`. Les fenêtres doivent avoir exactement le même nombre d'échantillons et les mêmes taux/canaux sélectionnés. Le résidu est la différence numérique, pas une piste d'instrument. L'option `residual_gain_target_mean_square` demande les gains non négatifs qui atteignent la puissance cible avec référence fixée et résidu numérique; aucun signal n'est rendu. La primitive commune `support_gain_candidates` accepte aussi deux pistes explicitement fournies, sans inférer leur identité.

`midi_clock` contient `audio_seconds_at_midi_tick_zero` (décalage déclaré, non estimé), `layers` optionnel (paires piste/canal base zéro), `channel` audio optionnel, `before_ms` et `after_ms`. La mesure reste celle du mix autour des commandes nominales. Le moteur ne déduit pas les attaques entendues ni la correspondance entre voix. Voir [exécution sur les deux rendus orchestraux](examples/audio-mix-clock-execution.md).

#### Énergie après la fin de commande MIDI

Dans la spécification audio, `gate_profiles` demande des profils sur des notes explicitement choisies par `note_id` (identifiant produit par le lecteur MIDI), avec `id`, `horizon_seconds_after_attack` et `reference_seconds_after_attack` (deux bornes relatives au début nominal de commande). Une projection `midi_clock` valide est nécessaire. Les paramètres facultatifs `thresholds_db` ([-25,-40] par défaut), `window_ms` (10), `hop_ms` (2), `run` (3) et `channel` contrôlent les observations. L'horizon effectif est limité à l'audio disponible et à la prochaine attaque dans le périmètre de projection. Les autres couches, si elles existent dans le mix, ne sont pas supprimées. Le rapport distingue énergie intégrée avant/après le relâchement nominal, fraction d'énergie observée après celui-ci et suite terminale de trames sous seuil relatif au maximum RMS de référence. Un seuil non atteint ou une fin de fenêtre ne donne pas une durée sonore inventée. Voir [les deux réalisations de caisse claire](examples/audio-release-persistence-execution.md).

#### Fréquences, accordage et interactions spectrales conditionnelles

```sh
python -m anamu_analysis spectral-study mesures.json
```

Le JSON contient `provenance`, `partials` (objets avec `id`, `frequency_hz`, `amplitude` linéaire relative et éventuellement `rank`), `fundamental_hz` et `reference_hz` facultatifs, `divisions` (12,24,36,72 par défaut), `second_partials` facultatif (même référence d'amplitude nécessaire pour comparer), `scan_offsets_cents` et `second_gain` facultatifs. Les données fournies ne sont pas un nouveau décodage. Dans `audio-study` ou `analyse`, une fenêtre ciblant des harmoniques peut aussi demander un objet `spectral_model` avec `min_relative_db` (−50 par défaut), `reference_hz`, `divisions`, `scan_offsets_cents` et `second_gain`. Les maxima en bord de recherche et les pics sous le seuil déclaré sont exclus et listés. Aucun seuil de perception, aucune source isolée supposée. Les écarts à une grille, les distances ERB et les interactions de rugosité sont des dimensions distinctes. Les sources mathématiques externes et le calcul sur le relevé existant sont documentés dans [l'étude spectrale](examples/spectral-grid-roughness-execution.md).

#### Voicings sous hypothèses spectrales explicites

```sh
python -m anamu_analysis spectral-voicing piece.mid --midi-profile gm1 --setup profils.json
python -m anamu_analysis analyse piece.mid --midi-profile gm1 --spectral-setup profils.json
```

`profiles` associe des identifiants à `fundamental_hz`, `partials` (même représentation que spectral-study, au plus 32 par profil) et `provenance`. `layers` optionnel restreint les paires piste/canal (base zéro), sinon toutes les couches pitchées sont prises. Chaque `scenarios` contient un `id` et `assignments` avec `track`, `channel`, `profile`, `gain` et `offset_cents` facultatifs. Les références `reference_a4_hz` (440 par défaut) et `near_erb_distance` (1 par défaut) sont des hypothèses explicites; le seuil ERB ne constitue pas un seuil de masquage. `spans` optionnel contient des objets `id` et `span_ticks` demi-ouverts, sinon la durée totale. Pas de conversion vélocité/gain ni de lookup programme GM. Les résultats sont les interactions entre notes (pas les contributions internes), séparant somme et moyenne pondérée. Les trames vides, à une seule note ou bloquées sont comptées. Aucun rendu. Voir [exécutions sur trois études](examples/spectral-voicing-execution.md) et [configuration jazz reproductible](examples/spectral-voicing-jazz.setup.json).

### Récurrence acoustique et relief métrique conditionnel

Dans une fenêtre de `--audio-spec`, fournir `rhythm` avec `periods_seconds` (périodes candidates), éventuellement `window_seconds`, `hop_seconds`, `flux_log_scale` et `min_overlap_fraction`. Le moteur conserve les trames complètes, les corrélations RMS et flux spectral positif, les décalages effectivement évalués et le support. Une option indépendante `subdivision` contient `origin_seconds` (dans le PCM décodé), `period_seconds`, `cycle_subdivisions`, `cycles` (défaut 1), `relative_window_seconds` et `hypotheses` (identifiants et `accent_phases` à base zéro). Les fenêtres de mesure ont même durée et les cycles doivent être complets. Aucun mètre, tactus, alignement ou verdict d'écoute n'est inféré. Voir [exécution OCMUS-105](examples/audio-pulse-execution.md).

Pour confronter la stabilité d'hypothèses identiques, `rhythm_sensitivity` au niveau de la spécification audio contient des objets `{id, windows:[...ids]}`. Les fenêtres doivent partager durée, fréquence d'échantillonnage, périodes, paramètres de trames, seuil de support et géométrie des hypothèses (origine et canal peuvent varier). Les plages mesurées et maxima communs sont descriptifs; une variante non mesurable laisse l'intersection indéterminée. Voir [les variantes effectivement exécutées](examples/audio-pulse-execution.md#sensibilité-et-parcours-cli).

### Proximité spectrale directionnelle des couches

Le paramètre facultatif `layer_exposure: {"pairs":[{"target":[1,0],"competitor":[2,1]},{"target":[2,1],"competitor":[1,0]}]}` dans `--spectral-setup` ou dans la spécification de `spectral-voicing` sélectionne des couples ordonnés piste/canal à base zéro. Le noyau réutilise les mêmes profils, gains, trames et `near_erb_distance` que l'interaction spectrale des notes. Il conserve séparément la proportion de masse de composantes cibles à proximité, un indice local borné tenant compte des amplitudes au carré, les dates de coattaque et les intervalles écrits. La synthèse pondère sur les ticks cibles mesurables, y compris les instants sans concurrent ; les ticks bloqués, non mesurables et sans cible restent séparés. Il ne s'agit ni d'un filtre auditif calibré ni d'une probabilité de masquage ou de fusion. Voir [les exécutions](examples/layer-exposure-execution.md).

Le même contrat accepte `layer_exposure.ensembles`, par exemple `[{"id":"ensemble","target":[2,1],"competitors":[[1,0],[3,2],[4,3],[5,4],[6,5]]}]`. Le moteur réunit les composantes concurrentes sur chaque trame, puis recalcule l'indice en retirant mathématiquement chaque couche une par une. Les baisses de couverture et d'indice ont exactement le même dénominateur de masse cible et de temps que le modèle complet. Elles ne sont pas additives, ne désignent pas automatiquement le premier plan et ne constituent pas une causalité acoustique. Le rapport conserve les dates de coactivité et les coattaques par couche. Voir [ensemble et redistribution](examples/layer-ensemble-execution.md).

### Trajectoire spectrale au cours des notes

Dans la même configuration, `layer_exposure.note_phase_bins` (entier 2–8) active les profils de notes sur les ensembles déclarés. Les gates sont divisés par plancher de ticks ; chaque phase conserve couverture, concurrence, ticks mesurés, coactivité et retraits marginaux avec les identifiants des notes concurrentes. Le rapport ne redistribue pas le score d'une cible polyphonique à chacune de ses notes. Les moyennes par phase ne comptent que les notes entièrement mesurables et contenues dans le span, à poids égal ; le support et les exclusions restent visibles. `layer_exposure.note_phase_compare_spans`, par exemple `[["A","B"],["A","A-return"]]`, compare uniquement des spans déclarés de même durée et de même matériau cible (date relative, durée de touche, hauteur, vélocité), sans traversée de frontière ni signature ambiguë. Les deltas restent appariés aux identifiants des notes. Aucun modèle d'enveloppe sonore ou verdict de saillance. Voir [les deux exécutions musicales](examples/note-phase-exposure-execution.md).

### Mémoire intra-œuvre et cibles harmoniques

Le détecteur `memory_context` exploite les attaques de l'ensemble pitché GM1 et des partitions monophoniques éligibles. Il recherche des contextes exacts de 2, 4, 8 groupes et des suites de 1 ou 3 groupes déjà observées ; la dernière attaque du témoin doit précéder le début du contexte courant. Les horizons récent (16 noires) et historique (128 témoins retenus au plus par requête) conservent les suites concurrentes et leurs preuves, sans probabilité perceptive. Les évaluations futures sont rétrospectives. Un périmètre au-delà de 4096 groupes est bloqué explicitement. Le rapprochement tonal réutilise les sonorités de `pitched_segments` et `dominant_relation` : une septième à forme dominante au point de requête indique une cible conditionnelle ; les sonorités historiques à l'attaque suivante sont des témoins et non des réalisations prédites. Pas d'inférence de voix, clé, cadence ni attente humaine. Voir [exécutions musicales](examples/memory-harmonic-execution.md).

### Rappel relationnel de continuations

`relational_memory_context` réutilise les transformations de `melodic_relations` sur les partitions monophoniques. Un index des intervalles signés et des proportions inter-attaques (canonisé sous inversion) retrouve uniquement des témoins dont la dernière attaque de continuation précède strictement le début du contexte courant. La même transformation est appliquée à la suite historique ; les projections impossibles sur la grille MIDI sont rejetées. Quatre périmètres emboîtés distinguent littéral/affine et même partition/toutes partitions. Les fenêtres de 4/8 attaques et suites de 1/3 restent bornées aux segments séparés par silence étendu. Au-delà des budgets de 4096 notes ou 128 témoins par requête, blocage explicite. Les suites réelles ne servent qu'à l'évaluation rétrospective ; les fins de segments sont censurées. Voir [exécution comparative](examples/relational-memory-execution.md).

### Confrontation contextuelle des continuations rappelées

Le détecteur relationnel relie les projections d'attaques de `relational_memory` aux relations de `contrapuntal_relations` et `tonal_relations`. Sous hypothèse explicite de fond écrit fixé, les autres partitions sont échantillonnées à chaque date projetée (gates demi-ouverts), la partie cible est remplacée à cet instant uniquement. Le noyau compare le contexte historique de chaque témoin, le contexte projeté et la réalisation réelle lorsqu'elle attaque à la même date. Les mouvements entre échantillons ne sont pas des transitions contrapuntiques nécessairement adjacentes. Les relations de dominante et mouvements de sensible/septième ne prouvent pas une cadence. Aucune durée future de cible, prévision des autres voix, notation synthétisée, fonction ou jugement de qualité. Les budgets bloquent explicitement l'analyse. Voir [exécution comparative](examples/contextual-continuation-execution.md).

### Trajectoires harmoniques enrichies : ii associé et chaînes de dominantes

`harmonic_paths.py` réutilise `chord_candidates` dans `jazz_voicings.py` pour relier les coattaques bass-root (trois classes au moins) : ii mineur7/demi-diminué, dominante ordinaire ou substituée, cible triadique/enrichie ou dominante suivante. Les notes maintenues, les sonorités actives et les groupes d'attaques intermédiaires restent distincts. Une dominante appliquée peut préparer le ii lui-même; les chaînes ordinaires maximales ne sont pas des suites de modulations. Le seuil de quatre noires borne une recherche, non une segmentation harmonique. Voir [exécution comparative](examples/harmonic-paths-execution.md).

### Diminués, arrivées enrichies et confirmations différées

`diminished_paths.py` réutilise `diminished_relations`, `chord_candidates` et les chemins de dominantes. Les quatre lectures de sensible restent ouvertes; arrivée renversée, noyau complet ou fondamentale-tierce sans quinte, mouvement des partitions singleton et arrivées ultérieures sont distingués. Une vue de coattaques à deux classes complète la vue de trois classes sans en changer les résultats. Le suivi s'arrête au premier écart dépassant quatre noires ou après 32 noires. Le retour ornemental exact des partitions et la résolution de sensible sont confrontés sans verdict de modulation. Voir [les exécutions](examples/diminished-paths-execution.md).

### Note mélodique et accord-gamme sur accompagnement indépendant

`melodic_harmony.py` compare chaque note d'une partition monophonique à l'activité écrite des autres partitions, stable en identités de notes sur l'intégralité de son gate. Le noyau de l'accord, son complément, ses extensions modélisées et les notes extérieures sont distingués. Les collections compatibles avec le fond sont confrontées aux notes cibles admissibles, avec leurs classes et les identifiants des notes hors collection. Les quatre lectures du diminué exact sont conservées. Une note sous la basse du fond peut changer la lecture globale; aucune ligne n'est automatiquement déclarée mélodique. Voir [les exécutions](examples/melodic-harmony-execution.md).

### Collections mineures et emprunts dans des fenêtres d'arrivées

`minor_context.py` partage la primitive `diatonic_roles_for_scale` de `tonal_context.py` et les collections de `jazz_voicings`. Des fenêtres de coattaques bornées par deux arrivées concordantes ou une forme initiale de tonique et une arrivée comparent quatre collections, en distinguant rôle tertiaire exact, septième avec seule quinte omise et classes étrangères. Une arrivée concurrente coupe la fenêtre; aucune modulation n'en est déduite. Les étiquettes contextuelles exigent concordance de la coattaque et des classes et basse actives. Voir [les exécutions](examples/minor-collection-context-execution.md).

### Altérations de dominante : graphies, voicing et note mélodique

`altered_dominant.py` compose les résultats de `harmonic_paths` et `melodic_harmony` sans redétecter les accords. Les classes 1, 3, 6 et 8 relatives à une dominante candidate gardent leurs hypothèses de graphie et la présence des degrés naturels. Les preuves de coattaque et d'extension mélodique sur fond stable restent distinctes; la destination de fondamentale et les endpoints de partitions singleton ne constituent pas une attribution de voix. La prochaine note mélodique doit être réellement la suivante dans la même fenêtre de fond. Voir [l'exécution](examples/altered-dominant-execution.md).

### Réharmonisation observée d'une ligne invariante

`reharmonization.py` réemploie les comparaisons de lignes de `melodic_relations` et les fonds stables et rôles de `melodic_harmony`. Il rapproche des occurrences non chevauchantes dans la même partition, à hauteurs, dates relatives et gates identiques. Les tranches de fond sont comparées sur toute la durée écrite de chaque note appariée, en séparant changements de collection ou de classe de basse, changements de registre seuls et présence/absence du fond. Un changement vertical n'est pas nécessairement un changement de fonction. Voir [exécution](examples/reharmonization-execution.md).

### Structures constantes et triades de couche

`layered_harmony.py` distingue les blocs de touches exactement co-gatées, leur géométrie enregistrée, le fond actif durant chaque gate et les lectures d'accord du total. Les déplacements à gabarit identique sont observés dans une même partition même sous un fond variable. Les triades co-gatées ne sont pas forcément supérieures en registre; une autre couche peut être interleavée. Deux triades à partitions disjointes et gates simultanés sont des candidats composites, jamais une preuve de bitonalité. Voir [exécution](examples/layered-harmony-execution.md).

### Contrastes de continuations pour une même dominante

`dominant_contrasts.py` combine les ancrages et relations tonales existants. Une même septième exacte ou coquille sans quinte peut être comparée à travers les occurrences de son ensemble de classes et de sa disposition enregistrée. Arrivée directe, nouvelle dominante cible, forme déceptive, translation uniforme, autre destination et censure sont distinctes. Les preuves locales de cible avant/après restent bornées au même segment; les mouvements de partitions singleton ne suffisent pas à établir une fonction. Voir [exécution](examples/dominant-contrast-execution.md).
