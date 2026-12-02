# AnaMu — Avancement par domaine

Tableau de bord commun des agents pour la phase d'intelligence musicale opérationnelle (analyse d'abord, composition de production fermée). Ce fichier de pilotage n'est pas un nouveau registre de connaissances ni un audit des cours. Les sources, concepts, preuves et contrats restent dans leurs fichiers de référence : [consignes](analysis/AGENTS.md), [registre](analysis/knowledge/concepts.json), [référentiel universitaire](docs/university-curriculum.md) et [rapports musicaux](analysis/examples/).

## Échelle commune

Chaque pourcentage est un **palier de maturité du sujet**, non une mesure statistique de couverture de la matière académique. Un sujet peut couvrir plusieurs apprentissages et mécanismes. Ne pas calculer une moyenne globale à partir de ces paliers.

| Palier | Sens |
|---:|---|
| — | Non évalué : aucune conclusion sur l'avancement. |
| 0 % | Lacune identifiée, aucun travail opérationnel recensé. |
| 20 % | Matière pertinente identifiée, travail opérationnel restant. |
| 40 % | Mécanisme partiel ou intégré, mais preuve musicale pertinente manquante ou insuffisante pour le sujet entier. |
| 60 % | Mécanisme intégré à main, exécution musicale ciblée documentée, limites explicites. Adaptateur local admis si déclaré. |
| 80 % | Parcours intégré vérifié sur des exemples contrastés, interprétations et interactions musicales réellement exploitables dans un périmètre défini. |
| 100 % | Périmètre du sujet défini et matière disponible couverte avec preuves proportionnées et limites documentées ; pas une prétention à maîtriser toute la musique. |

## Convention multi-agents

- Chaque agent modifie uniquement les lignes de son domaine, entre les marqueurs HTML BEGIN/END correspondants. Les identifiants D01 à D12 et les titres sont stables. Les sections non remplies sont réservées aux agents responsables.
- Une ligne par sujet, identifiant local stable (par exemple H01). Ajouter des lignes dans son propre bloc ; ne pas reformater ni trier le document entier. Les tables restent indépendantes, sans alignement des colonnes à coups d'espaces.
- Inscrire le palier atteint sur main, une preuve courte (lien vers un rapport ou un commit), puis la prochaine avancée concrète. Un travail uniquement sur branche/PR peut être signalé dans la dernière colonne mais ne relève pas le palier publié.
- Mettre à jour sa section à partir de la dernière version de main. Commits petits et fréquents ; résoudre un conflit en conservant toutes les sections des autres agents. Ne jamais remplacer le fichier par une ancienne copie ni forcer une mise à jour de main.
- Si deux agents interviennent dans le même domaine, se répartir les identifiants de sujets et modifier des lignes distinctes ; vérifier les lignes concurrentes avant publication. N'attribuer ni palier ni tâche détaillée aux domaines d'autrui.
- Le suivi ne remplace pas l'analyse musicale réelle ; il doit rester léger et être actualisé avec les livraisons. Pas de quota de preuves, pas de nouveau formulaire obligatoire.

## D01 — Harmonie tonale, chromatique et jazz

<!-- BEGIN D01 -->
Responsabilité : agent harmonie. Évaluation initiale : 2 décembre 2026, état de main `632a866`. Paliers conservateurs : les rapports attestent principalement des exécutions locales ciblées, pas une validation intégrale de la CLI ou de l'ensemble du répertoire. Les PR concurrentes non fusionnées ne sont pas créditées. Mise à jour D01 le 2 décembre 2026 : suivi des quatre itérations de la PR #41 (tête `c4a5771`, non fusionnée) dans la colonne Suite prioritaire uniquement ; les nouveaux sujets H31–H39 sont des chantiers à approfondir. Les paliers restent ceux des acquis disponibles sur main, sans moyenne globale.

| ID | Sujet à approfondir | Avancement | Acquis / preuve | Suite prioritaire |
|---|---|---:|---|---|
| H01 | Sonorités, fondamentales, renversements et accords incomplets | 60 % | [Voicings jazz](analysis/examples/jazz-voicings-execution.md), coquilles et basse observée | Unifier lectures d'accord, basse indépendante et notes étrangères ; vérifier les arpèges et accords sans fondamentale. |
| H02 | Fonctions tonales, degrés et contexte de tonalité | 60 % | [Contexte tonal](analysis/examples/tonal-context-execution.md) | Hiérarchiser plusieurs centres et fonctions concurrents au fil d'une œuvre complète, sans chiffrage prématuré. |
| H03 | Prédominantes, ii/IV, napolitaine, préparation de V | 40 % | Préparations associées déjà présentes dans [chemins harmoniques](analysis/examples/harmonic-paths-execution.md) | Coordonner les développements de la PR #41 ; généraliser aux renversements et prédominantes chromatiques. [PR #41](https://github.com/leye0/AnaMu/pull/41) : [ii/IV, N6 et préparations](https://github.com/leye0/AnaMu/blob/c4a577149acf080f91c4915e4728926fc5da144e/analysis/examples/predominant-paths-execution.md), 112 attaques ; N6 observée, route via 6/4 et variantes non validées positivement. |
| H04 | Cadences, demi-cadences, arrivées évitées et clôture | 60 % | [Continuations tonales](analysis/examples/tonal-continuations-execution.md), [dominantes terminales](analysis/examples/terminal-dominant-directions.md) | Confronter destination, résolution de voix, métrique et frontières de phrase ; inclure cadences plagal/évitée. [PR #41](https://github.com/leye0/AnaMu/pull/41) : [arrivées détournées](https://github.com/leye0/AnaMu/blob/c4a577149acf080f91c4915e4728926fc5da144e/analysis/examples/dominant-paths-execution.md) et [unités ouvertes](https://github.com/leye0/AnaMu/blob/c4a577149acf080f91c4915e4728926fc5da144e/analysis/examples/functional-units-execution.md); V–vi observé, V–VI en mineur à valider, clôture non établie. |
| H05 | Dominantes secondaires, tonicisation et cibles locales | 60 % | [Continuations tonales](analysis/examples/tonal-continuations-execution.md) | Départager tonicisation, prolongation et changement de centre dans des passages moins segmentés. [PR #41](https://github.com/leye0/AnaMu/pull/41) : [A7–Dm emboîté dans un retour en do](https://github.com/leye0/AnaMu/blob/c4a577149acf080f91c4915e4728926fc5da144e/analysis/examples/functional-units-execution.md); distinguer portée locale et unité englobante. |
| H06 | Modulation, pivots et confirmations multi-échelles | 60 % | [Contexte tonal](analysis/examples/tonal-context-execution.md), [continuations](analysis/examples/tonal-continuations-execution.md) | Étudier plusieurs modulations dans une œuvre, pivots chromatiques et confirmation retardée. |
| H07 | Sixte et quarte cadentielle, de passage et de pédale | 40 % | Concept intégré `harmony.six_four_context` ; [lectures chromatiques](analysis/examples/chromatic-context-execution.md) | Comparer les fonctions de 6/4 sur des exemples contrastés avec indices de voix, basse et durée. |
| H08 | Mineur naturel, harmonique, mélodique et inflexions de degrés | 60 % | [Collections mineures](analysis/examples/minor-collection-context-execution.md) : VI diatonique, sensible haussée | Suivre les degrés 6 et 7 variables dans les lignes ascendantes et descendantes ; trouver témoins du VI haussé. [PR #41](https://github.com/leye0/AnaMu/pull/41) : [voie contextuelle complémentaire](https://github.com/leye0/AnaMu/blob/c4a577149acf080f91c4915e4728926fc5da144e/analysis/examples/tonal-mode-relations-execution.md) conservant les arrivées concurrentes ; sixte haussée distinctive encore non validée. |
| H09 | Emprunts modaux et échange majeur/mineur | 60 % | [Contexte tonal](analysis/examples/tonal-context-execution.md), [collections mineures](analysis/examples/minor-collection-context-execution.md) : IV/iv | Élargir à ♭II, ♭III, ♭VI, ♭VII, iv6 ; distinguer emprunt, appliquée et modulation. [PR #41](https://github.com/leye0/AnaMu/pull/41) : [fenêtres avec appuis concurrents](https://github.com/leye0/AnaMu/blob/c4a577149acf080f91c4915e4728926fc5da144e/analysis/examples/tonal-mode-relations-execution.md), A♭ en do majeur et Fm en contexte de retour. |
| H10 | Septièmes diminuées, symétrie, note commune et réinterprétation | 60 % | [Diminués](analysis/examples/diminished-paths-execution.md) : quatre lectures, arrivées enrichies et confirmations | Suivre les résolutions différées vers V, graphies réelles et fonctions de passage. |
| H11 | Triades augmentées, ambiguïté de fondamentale et destinations | 40 % | Concept intégré `harmony.augmented_symmetry` ; témoin non vérifiable signalé dans [altérations](analysis/examples/altered-dominant-execution.md) | Récupérer un MIDI vérifié ou une partition ; examiner trois lectures, continuité et résolutions. |
| H12 | Sixtes augmentées italienne, française, allemande ; équivalences enharmoniques | 60 % | [Lectures chromatiques](analysis/examples/chromatic-context-execution.md) : allemande vs dominante ; couverture des autres variantes incomplète | Coordonner la PR #41 ; approfondir chacune des variantes et leurs résolutions en partition. [PR #41](https://github.com/leye0/AnaMu/pull/41) : collections italienne/française implémentées, sans témoin positif ; allemande conservée dans le mécanisme existant. |
| H13 | Substitutions tritoniques et notes-guides | 60 % | [Contexte tonal](analysis/examples/tonal-context-execution.md), [chemins harmoniques](analysis/examples/harmonic-paths-execution.md) | Étendre aux accords sans fondamentale, graphies et résolutions concurrentes sans confusion avec +6. |
| H14 | ii–V–I majeurs/mineurs, ii associés et préparations imbriquées | 60 % | [Chemins harmoniques](analysis/examples/harmonic-paths-execution.md) | Confirmer davantage de ii demi-diminués, ii triadiques, résolutions détournées et ii associés sans I immédiat. [PR #41](https://github.com/leye0/AnaMu/pull/41) : [ii–V–I et ii–subV–I](https://github.com/leye0/AnaMu/blob/c4a577149acf080f91c4915e4728926fc5da144e/analysis/examples/dominant-paths-execution.md) sur HR-213, preuves par notes actives. |
| H15 | Chaînes de dominantes et mouvements de fondamentales | 60 % | [Chaînes](analysis/examples/harmonic-root-motion-chains.md), [chemins](analysis/examples/harmonic-paths-execution.md) | Comparer chaînes longues, cycles interrompus, inversions et arrivée terminale réelle. [PR #41](https://github.com/leye0/AnaMu/pull/41) : [chaînes et contre-cas](https://github.com/leye0/AnaMu/blob/c4a577149acf080f91c4915e4728926fc5da144e/analysis/examples/dominant-paths-execution.md); HR-216 provisoire (empreinte incohérente), autres exemples vérifiés. |
| H16 | Accords-gammes, coquilles, extensions et tensions disponibles | 60 % | [Voicings jazz](analysis/examples/jazz-voicings-execution.md), [mélodie et accord-gamme](analysis/examples/melodic-harmony-execution.md) | Distinguer couverture d'une collection, disponibilité stylistique et contexte d'accent/résolution ; élargir les modèles attestés. |
| H17 | Dominantes altérées, ♭9/♯9/♯11/♭13 et trajectoires de tension | 60 % | [Altérations](analysis/examples/altered-dominant-execution.md) : ♭9 mélodique et ♯11 de voicing | Trouver témoins ♯9 et ♯5/♭13 ; suivre plusieurs altérations simultanées et leurs destinations. |
| H18 | Notes mélodiques, notes étrangères et tensions contre un fond stable | 60 % | [Mélodie et accord-gamme](analysis/examples/melodic-harmony-execution.md) | Gérer accompagnement variable pendant le gate ; relier aux retards, passages, accents et résolutions du contrepoint. |
| H19 | Voicings enregistrés, omissions, doublures et redistribution | 60 % | [Voicings jazz](analysis/examples/jazz-voicings-execution.md) | Comparer disposition, fonction, conduite et tessiture avec les agents orchestration et contrepoint. |
| H20 | Réharmonisation d'une ligne invariante | 60 % | [Réharmonisation](analysis/examples/reharmonization-execution.md) : mêmes notes sous quatre harmonies | Comparer phrases entières, transpositions, revoicings et basses alternatives ; conserver les hypothèses de rôle. |
| H21 | Structures constantes, quartes, secondes et parallélisme | 60 % | [Structures de couche](analysis/examples/layered-harmony-execution.md) : dix déplacements quartaux | Élargir aux structures hybrides, clusters et parallélismes à fond variable ; séparer couleur et fonction. |
| H22 | Triades supérieures, accords composites et polyaccords | 40 % | [Structures de couche](analysis/examples/layered-harmony-execution.md) : quatre triades enchâssées, aucun témoin indépendant positif | Trouver deux couches triadiques réellement distinctes ; tester superposition stricte, enrichissement et autonomie fonctionnelle. |
| H23 | Pédales, ostinatos et mobilité harmonique au-dessus d'un appui | 60 % | [Appui grave](analysis/examples/persistent-bass-support.md), [structures de couche](analysis/examples/layered-harmony-execution.md) | Distinguer réattaques, appui tenu, pédales intérieures et changements fonctionnels au-dessus. |
| H24 | Dominantes non fonctionnelles et harmonie de couleur | 40 % | [Chaînes harmoniques](analysis/examples/harmonic-root-motion-chains.md) : parallélisme, absence d'arrivée immédiate | Comparer dominante déceptive, chaîne fonctionnelle, déplacement constant et absence de cible étayée. |
| H25 | Blues, harmonie de jazz non cadentielle et tournures idiomatiques | 20 % | Matière annoncée dans [HR-112](docs/courses/berklee/HR-112.md) ; mécanismes spécifiques non recensés | **Prochain lot** : identifier corpus et grille, fonctions I7/IV7/V7, blues mineur, substitutions et blue notes sans imposer la théorie classique. |
| H26 | Prolongation harmonique, hiérarchie et réduction | 20 % | Matière de [MUTH-251](docs/courses/mcgill/MUTH-251.md), primitives locales disponibles | Relier tensions, appuis, accords de passage et retours à plusieurs niveaux ; coordonner avec D05. [PR #41](https://github.com/leye0/AnaMu/pull/41) : [premiers parcours fonctionnels bornés](https://github.com/leye0/AnaMu/blob/c4a577149acf080f91c4915e4728926fc5da144e/analysis/examples/functional-units-execution.md) ; approfondir le découpage et la hiérarchie plutôt qu'une réduction automatique. |
| H27 | Ambiguïtés de graphie, symboles et confrontation MIDI/partition | 40 % | Concepts `harmony.notated_enharmonic_context`, `harmony.notated_guide_resolution` intégrés | Étendre les preuves de graphie à l'ensemble des trajectoires enrichies et chromatiques ; ne pas inventer de notation. |
| H28 | Analyse harmonique sur œuvres complètes et répertoire diversifié | 20 % | Rapports existants majoritairement ciblés sur des études pédagogiques | Exécuter le parcours intégré sur œuvres complètes disponibles, examiner faux positifs, abstentions et révisions contextuelles. |
| H29 | Convergence harmonique avec motifs, forme, rythme, contrepoint et mémoire | 60 % | [Mémoire harmonique](analysis/examples/memory-harmonic-execution.md), [réharmonisation](analysis/examples/reharmonization-execution.md) | Rendre les preuves complémentaires et conflits entre mécanismes explicites, sans score arbitraire ni duplication. [PR #41](https://github.com/leye0/AnaMu/pull/41) : concepts mineur et dominantes partagés entre voies concurrentes ; garder leurs contrats et ne pas compter deux fois les mêmes événements. |
| H30 | Réemploi de l'intelligence harmonique pour évaluer des réalisations | 40 % | Noyaux de relations réutilisables, dont [réharmonisation](analysis/examples/reharmonization-execution.md) | Exposer les conditions, alternatives et conséquences des relations communes ; pas de générateur de production sans autorisation. [PR #41](https://github.com/leye0/AnaMu/pull/41) : relations communes de degrés, médiantes, préparations et slots structurels réutilisables ; pas de génération. |
| H31 | Médiantes chromatiques, relations de tierces et régions éloignées | 20 % | [CM-212](docs/courses/berklee/CM-212.md) ; [modèle Beaudet](docs/raw-batches/2026-11-11-udem-beaudet-tonal-analysis-primary-model.md) | [PR #41](https://github.com/leye0/AnaMu/pull/41) : [C–A♭ et Dm–B♭](https://github.com/leye0/AnaMu/blob/c4a577149acf080f91c4915e4728926fc5da144e/analysis/examples/tonal-mode-relations-execution.md) distingués ; confronter doubles médiantes, renversements, relations entre régions et confirmation réelle. |
| H32 | Unités structurelles harmoniques (U.S.H.) et frontières fonctionnelles | 20 % | [Modèle Beaudet](docs/raw-batches/2026-11-11-udem-beaudet-tonal-analysis-primary-model.md), [MTE-12041](docs/courses/udem/MTE-12041.md) | [PR #41](https://github.com/leye0/AnaMu/pull/41) : [21 unités candidates sur neuf MIDI vérifiés](https://github.com/leye0/AnaMu/blob/c4a577149acf080f91c4915e4728926fc5da144e/analysis/examples/functional-units-execution.md); approfondir règles de découpage, gestes plagaux, unités ouvertes et imbrication ; confronter au prélude BWV 846 lorsque l'entrée sera disponible. |
| H33 | Substitution, interpolation, déviation et réduction du cycle fonctionnel | 20 % | [Modèle Beaudet](docs/raw-batches/2026-11-11-udem-beaudet-tonal-analysis-primary-model.md) : cycle et interventions | [PR #41](https://github.com/leye0/AnaMu/pull/41) : [slots VI/II, saut vers V et résolution détournée](https://github.com/leye0/AnaMu/blob/c4a577149acf080f91c4915e4728926fc5da144e/analysis/examples/functional-units-execution.md); vérifier les interpolations positives, fonctions pléonastiques, typologie des déviations et alternatives de réduction. |
| H34 | Constantes, formules harmoniques, marches et leurs transformations | 20 % | [Modèle Beaudet](docs/raw-batches/2026-11-11-udem-beaudet-tonal-analysis-primary-model.md) : catalogue de vingt motifs ; [chaînes](analysis/examples/harmonic-root-motion-chains.md) comme primitive | Extraire les familles réellement attestées, reconnaître formules et combinaisons indépendamment du registre ; comparer marches diatoniques/chromatiques, transpositions, mutations de fonctions et variantes de durée. Coordonner avec D03. |
| H35 | Installation et pivotement tonal : imbrication, jonction, juxtaposition | 20 % | [Modèle Beaudet](docs/raw-batches/2026-11-11-udem-beaudet-tonal-analysis-primary-model.md), [CM-227](docs/courses/berklee/CM-227.md) | Construire des lectures régionales concurrentes à partir des appuis, pivots, limites de sections et confirmations ; distinguer changement soudain et progressif, retour et installation. Complément de H06, sans déduire une modulation de la seule charnière. |
| H36 | Rythme harmonique, durée des fonctions et accentuation métrique | 20 % | [MTE-12041](docs/courses/udem/MTE-12041.md) ; [CM-212](docs/courses/berklee/CM-212.md) : clôture et sommet | Distinguer réattaque, prolongation et changement de fonction ; confronter durée de tension, rythme métrique et frontières de phrase. Coordonner avec D04/D05. |
| H37 | Accords chromatiques de note commune et fonction ornementale | 20 % | [MTE-12042](docs/courses/udem/MTE-12042.md), [MUTH-251](docs/courses/mcgill/MUTH-251.md) : réinterprétation et ornement | Comparer diminués de note commune, sonorités de passage ou broderie, sixte/quinte et chromatisme linéaire ; distinguer ornement fonctionnel et nouvelle fondamentale. Réutiliser H07/H10 et les preuves contrapuntiques. |
| H38 | Harmonie modale de jazz, centres modaux et emprunts non fonctionnels | 20 % | [HR-214](docs/courses/berklee/HR-214.md), [HR-216](docs/courses/berklee/HR-216.md) : pédales, modalité, structures constantes | Confronter ré dorien, autres modes et leurs appuis ; distinguer couleur, centre persistant, cadence modale et tonique fonctionnelle. Coordonner avec D09 ; ne pas imposer V–I. |
| H39 | Tournures harmoniques de jazz, turnarounds et réharmonisations idiomatiques | 20 % | [HR-112](docs/courses/berklee/HR-112.md), [HR-211](docs/courses/berklee/HR-211.md) : ii associés et substitutions | Identifier les formules de retour attestées, substitutions de turnaround, dominantes de passage et alternances de destinations dans des grilles existantes ; distinguer transformations locales et identité de la grille (H14/H20/H25). |

<!-- END D01 -->


## D02 — Contrepoint, polyphonie et conduite des voix

<!-- BEGIN D02 -->
Responsabilité : agent contrepoint et polyphonie. Évaluation initiale : 2 décembre 2026, état de main `801c651`. Les paliers sont ceux des acquis intégrés à main, non une estimation du pourcentage total de matière maîtrisée. Les trois itérations de la [PR #44](https://github.com/leye0/AnaMu/pull/44), encore non fusionnée, sont signalées dans les suites sans relever les paliers. Les parcours ciblés locaux sont distingués de la validation de la CLI entière.

| ID | Sujet à approfondir | Avancement | Acquis / preuve | Suite prioritaire |
|---|---|---:|---|---|
| C01 | Identité, continuité et autonomie des voix ; doublures et séparation des parties | 40 % | [Conduite contrapuntique](analysis/examples/contrapuntal-execution.md) : partitions sources explicites, mouvements observables | Distinguer lignes réelles, doublures, voix implicites, croisements et ambiguïtés de partition ; ne pas assimiler canal MIDI et voix musicale. |
| C02 | Mouvement parallèle, similaire, contraire et oblique ; croisements et intervalles parfaits | 60 % | [Conduite contrapuntique](analysis/examples/contrapuntal-execution.md) : mouvements simultanés, réattaques et tenues distinctes | Contraster unissons, quintes et octaves parallèles, mouvements directs vers consonances parfaites, chevauchements et croisements ; contextualiser par style et graphie. |
| C03 | Consonance et dissonance entre deux et plusieurs parties | 40 % | [Conduite contrapuntique](analysis/examples/contrapuntal-execution.md) : convention chromatique relative à la basse | Comparer quartes entre parties supérieures, dissonances composées, basse réelle et contexte de texture ; expliciter conventions historiques. |
| C04 | Première espèce, cantus firmus et contrepoint note contre note | 20 % | Matière de [CP-210](docs/courses/berklee/CP-210.md) et [MTE-1110](docs/courses/udem/MTE-1110.md) ; primitives de mouvement | Examiner conduite mélodique, consonances, ambitus, indépendance et clôtures avec cantus explicitement fourni, sans imposer les règles d'une espèce à une œuvre libre. |
| C05 | Deuxième et troisième espèces : rapports 2:1, 3:1, 4:1 et accentuation | 60 % | [Conduite contrapuntique](analysis/examples/contrapuntal-execution.md) : quatre appuis 2:1 complets ; autres rapports non validés sur main | PR #44 : profils d'attaques généralisés, tenues aux frontières et subdivisions exactes ; valider les autres rapports, rôles inversés et métrique. |
| C06 | Quatrième espèce, syncope et retards préparés | 60 % | [Conduite contrapuntique](analysis/examples/contrapuntal-execution.md) : retard 4–3 distingué de l'appoggiature | PR #44 : trajectoires patient/agent par paire ; élargir aux retards de la voix grave, résolutions ascendantes, 7–6, 9–8 et changements simultanés de partenaires. |
| C07 | Cinquième espèce, contrepoint fleuri et combinaison de débits | 20 % | Matière et exemple de [MTE-1111](docs/courses/udem/MTE-1111.md) ; primitives 2:1 | PR #44 : profils rythmiques polyphoniques ; relier débits mixtes, passages, ornements, syncope et accents dans une même trajectoire. |
| C08 | Notes de passage, broderies, appoggiatures, échappées, anticipations et changements de rôle | 40 % | [Conduite contrapuntique](analysis/examples/contrapuntal-execution.md) : appoggiature attestée, passage et broderie candidats ; [réductions locales](analysis/examples/local-reduction-context.md) | Valider les variantes contrastées, ornements successifs, notes préparées mais réattaquées et appuis métriques ; distinguer ornement mélodique et lecture harmonique. |
| C09 | Retards Renaissance à quatre phases, perfection distincte et tactus | 20 % | [MUTH-202](docs/courses/mcgill/MUTH-202.md), section sur les quatre phases ; preuve musicale insuffisante sur main | PR #44 : mécanisme de perfection distincte implémenté, aucun positif complet ; exécuter une partition Renaissance attestée, examiner durées et regroupements binaires/ternaires. |
| C10 | Chaînes de suspensions, retards doubles, résolutions différées et ornées | 20 % | Matière [MUTH-202](docs/courses/mcgill/MUTH-202.md) et [MUTH-204](docs/courses/mcgill/MUTH-204.md) ; retard simple sur main | Relier préparations, dissonances et résolutions à travers plusieurs états ; distinguer plusieurs relations d'une seule note et plusieurs patients. |
| C11 | Clausulae, cantizans/tenorizans, arrivées parfaites et cadences modales/plagales | 20 % | Matière de [MUTH-202](docs/courses/mcgill/MUTH-202.md) ; mouvements contraires disponibles | PR #44 : géométrie de contraction/expansion, un cas pédagogique compatible ; valider graphie, inflexions, bassizans, finales et articulation sur partitions historiques. |
| C12 | Conduite modale Renaissance, finales, ambitus et inflexions | 20 % | [MUTH-202](docs/courses/mcgill/MUTH-202.md) : matière et imitation dorienne originale | Relier collections, finales locales, degrés inflechis, cadences et hiérarchie des voix sans réduire le mode à une gamme ni à V–I ; coordonner D09. |
| C13 | Conduite tonale des voix, sensible, septième, mouvements obligés et résolution concurrente | 60 % | [Réductions locales](analysis/examples/local-reduction-context.md), [notation](analysis/examples/notation-execution.md) : destinations contrastées, graphies et résolutions | Combiner degrés, préparation/résolution, changements de registre, résolution différée et contexte harmonique ambigu avec D01. |
| C14 | Pédales, ostinatos, basses structurantes et voix intérieures mobiles | 60 % | [Appui grave](analysis/examples/persistent-bass-support.md), [réductions locales](analysis/examples/local-reduction-context.md) | Étendre aux appuis dans les parties intérieures ou supérieures et comparer stabilité d'une hauteur, réattaque, fonction de pédale et hiérarchie réelle. |
| C15 | Réduction linéaire, notes structurelles et prolongation contrapuntique | 60 % | [Réductions locales](analysis/examples/local-reduction-context.md) : broderies, passages, appuis et retours imbriqués | Composer les relations à plusieurs échelles sans effacer les événements ; relier à la forme et aux hypothèses harmoniques avec D05. |
| C16 | Imitation à deux, trois et quatre voix ; réponse réelle et réponse tonale | 60 % | [Étendues d'ouverture](analysis/examples/opening-extent-alternatives.md), [variantes notées](analysis/examples/notated-entry-variants.md) : entrées strictes et variantes | Confronter variantes de réponse, indépendance des lignes et contexte de dissonance ; ne pas dupliquer les comparateurs thématiques de D03. |
| C17 | Canon, imitation à intervalles et délais variables, mensuration et imitation contraire | 40 % | [MUTH-202](docs/courses/mcgill/MUTH-202.md), [CP-311](docs/courses/berklee/CP-311.md) ; relations affines existantes | Vérifier des canons continus et transformations de vitesse superposées, écarts de phase et contraintes de coexistence ; distinguer imitation locale et canon complet. |
| C18 | Inventions et sinfonias : dialogue, relais, alternance des rôles et fragments | 40 % | [CP-215](docs/courses/berklee/CP-215.md), [filiation notée](analysis/examples/notated-fragment-lineage-execution.md) | Exécuter des inventions sur partition ; relier fragments, contrechants, reprises, séquences et changements de rôle contrapuntique. |
| C19 | Contresujet, contrechant libre, accompagnement dérivé et récurrence des associations | 60 % | [Étendues d'ouverture](analysis/examples/opening-extent-alternatives.md) : continuations répétées dérivées du sujet, sans contre-sujet indépendant attesté | PR #44 : comparaison de 15 associations candidates sur quatre études ; rechercher un vrai contre-sujet indépendant en partition et vérifier ses retours, y compris variantes ornées. |
| C20 | Contrepoint double/renversable à l'octave, à la dixième et à la douzième | 20 % | Matière de [MUTH-304](docs/courses/mcgill/MUTH-304.md) et [CP-311](docs/courses/berklee/CP-311.md) ; pas de preuve de réalisation renversable sur main | PR #44 : projection à l'octave et comparaison des dispositions observées ; obtenir des échanges effectifs positifs et examiner dissonances, résolutions, parties supplémentaires, dixième/douzième. |
| C21 | Fugue : exposition, réentrées, épisodes, strettes et densification | 60 % | [Architecture des entrées](analysis/examples/notated-entry-architecture.md), [arrivées notées](analysis/examples/notated-arrival-context.md) : recouvrements et espaces sans sujet | Relier entrées aux contrechants et aux fermetures ; distinguer strette de densité et épisode d'absence de sujet ; coordonner D03 et D05. |
| C22 | Articulation polyphonique, fins décalées et continuité entre phrases | 20 % | Matière de [MUTH-202](docs/courses/mcgill/MUTH-202.md) et [MUTH-204](docs/courses/mcgill/MUTH-204.md) ; indices d'arrivées notées | PR #44 : frontières de touches indépendantes ; confronter relâchements, liaisons, respirations, réentrées et fins collectives sans confondre silence MIDI et phrasé. |
| C23 | Texture polyphonique, densité, registre, indépendance rythmique et saillance | 40 % | [Architecture des entrées](analysis/examples/notated-entry-architecture.md), [CP-215](docs/courses/berklee/CP-215.md) : coexistence et équilibre comme axes distincts | Relier activité, registre, doublures et trajectoires à la perception des lignes avec D06–D08 ; distinguer densité et tension. |
| C24 | Contrepoint post-tonal, stratification, asynchronie et micropolyphonie | 20 % | [CP-350](docs/courses/berklee/CP-350.md) : transformations post-tonales, Lutosławski et Ligeti | Examiner autonomie rythmique, collisions, invariants et agrégats émergents ; éviter d'imposer consonance tonale et indépendance perceptive à des textures fusionnées. |
| C25 | Graphie, liaisons, voix notées, accords-barrières et correspondance partition/MIDI | 60 % | [Notation](analysis/examples/notation-execution.md), [variantes notées](analysis/examples/notated-entry-variants.md) : graphies et attaques liées | **Prochain lot** : porter associations et trajectoires de dissonance vers les spines notées, conserver voix et preuves source ; exploiter la filiation de D03 sans supposer l'alignement MIDI. |
| C26 | Comparaison de réalisations contrapuntiques et arbitrage entre hypothèses | 40 % | [Conduite contrapuntique](analysis/examples/contrapuntal-execution.md), [réductions locales](analysis/examples/local-reduction-context.md) : noyaux réutilisables | Comparer conséquences de dispositions, ornements, appuis et résolutions concurrentes ; distinguer observation, candidat et préférence stylistique sans notation arbitraire. |
| C27 | Parcours intégral sur œuvres historiques et contemporaines, faux positifs et abstentions | 40 % | [Variantes notées](analysis/examples/notated-entry-variants.md), [arrivées notées](analysis/examples/notated-arrival-context.md) : parcours thématique de fugue, pas analyse contrapuntique entière | Étendre aux partitions authentiques Renaissance, inventions, fugues et polyphonies modernes ; vérifier l'intégration de bout en bout et les contre-exemples. |
| C28 | Intelligence commune analyse/composition : contraintes, alternatives et interactions globales | 40 % | [Réductions locales](analysis/examples/local-reduction-context.md) et [conduite contrapuntique](analysis/examples/contrapuntal-execution.md) : relations réutilisables | Relier intentions et contraintes de voix, motifs, rythme, harmonie et forme ; évaluer des réalisations proposées par les mêmes mécanismes, sans génération de production. |

<!-- END D02 -->


## D03 — Motifs, développement thématique et transformations

<!-- BEGIN D03 -->
Responsabilité : agent motifs et transformations. Évaluation initiale : 2 décembre 2026, état de main `4c3816c`. Les paliers décrivent le périmètre opérationnel de chaque sujet, non la couverture de tous les cours. Les PR #43, #46 et #48 sont fusionnées. Exécutions locales ciblées et adaptateurs déclarés dans les rapports ; les parcours intégrés antérieurs sont distingués des nouveaux noyaux. Les sujets transversaux ci-dessous ne concernent que leur dimension motivique.

| ID | Sujet à approfondir | Avancement | Acquis / preuve | Suite prioritaire |
|---|---|---:|---|---|
| M01 | Récurrence exacte, signatures d'intervalles et invariants d'attaque | 60 % | `motif.exact_recurrence` ; [transformations entre lignes](analysis/examples/melodic-relations-execution.md) | Comparer récurrences intra-voix et inter-voix à plusieurs longueurs ; distinguer matériau commun et coïncidence. |
| M02 | Transposition chromatique et diatonique, conservation du dessin | 60 % | [Cellules successives](analysis/examples/adjacent-cell-sequences.md), [entrées notées](analysis/examples/notated-entry-variants.md) | Départager transposition générique, exacte et changement modal avec graphie et contexte. |
| M03 | Inversion mélodique chromatique et diatonique | 60 % | [Transformations](analysis/examples/melodic-relations-execution.md), [BWV 851](analysis/examples/notated-thematic-variants.md) | Comparer les inversions complètes et partielles sous changement rythmique ; traiter pivots et résidus chromatiques. |
| M04 | Augmentation, diminution, variation des proportions et articulation | 60 % | [Variantes de tête](analysis/examples/motif-development-execution.md) : facteur 1/2 et 2 ; dates et gates séparés | Valider augmentations/diminutions de thèmes complets et rythmes non uniformes sur partitions contrastées. |
| M05 | Rétrograde, rétrograde-inversion et permutations ordonnées | 40 % | [Collections post-tonales](analysis/examples/posttonal-collections-execution.md) : T/I/R/RI ordonnés disponibles | Étendre aux mélodies avec rythme, durées, ordre partiel et transformations combinées ; coordonner D09. |
| M06 | Extension, troncature, divergence de continuation et têtes conservées | 60 % | [Variantes de tête](analysis/examples/motif-development-execution.md), [alignements](analysis/examples/motif-internal-alignment-execution.md) | Dépasser les fenêtres de mesure ; comparer les limites concurrentes et leurs fonctions. |
| M07 | Insertions, omissions et densification interne | 60 % | [Alignements internes](analysis/examples/motif-internal-alignment-execution.md) : MUCO-242 et CM-221, appuis concurrents | Généraliser hors mesure et à la polyphonie explicitement notée ; distinguer appuis, ornements et nouveaux fragments. |
| M08 | Substitution, déplacement d'octave, réécriture à plusieurs jointures | 40 % | [Extrémités BWV 848](analysis/examples/notated-endpoint-variants.md), [jointure BWV 851](analysis/examples/notated-thematic-variants.md) ; substitutions générales encore candidates | Trouver des témoins positifs de substitutions internes, puis comparer plusieurs jointures avec insertions et changements de rythme. |
| M09 | Figuration, broderies, passages et réduction motivique | 60 % | [Figuration sur appuis](analysis/examples/anchor-preserving-figuration.md), [variantes notées](analysis/examples/notated-endpoint-variants.md) | Inférer plusieurs charpentes possibles avec accents, résolutions et contexte de voix ; coordonner D02/D05. |
| M10 | Séquences mélodiques, déplacements de cellules et fragmentation progressive | 80 % | [Cellules successives](analysis/examples/adjacent-cell-sequences.md) : parcours natif, témoins contrastés et interaction cadentielle | Suivre séquences longues, interruptions, changement de taille et de modèle ; distinguer répétition et développement. |
| M11 | Ostinato, rotation cyclique, déphasage et processus graduels | 60 % | [Processus cycliques](analysis/examples/motif-development-execution.md) : OCOMP-485, sept pas et retour ; ambiguïtés de phase conservées | Étendre aux cycles non métriques, déphasage continu, superpositions et transformations de hauteur ; coordonner D04. |
| M12 | Délimitation du sujet, amorces, retours entiers et alternatives d'étendue | 60 % | [Couverture](analysis/examples/reference-entry-coverage.md), [étendues d'ouverture](analysis/examples/opening-extent-alternatives.md) | Comparer modèles partagés par plusieurs voix, anacrouses et fins traversant mesures et silences. |
| M13 | Imitation, réponse réelle ou adaptée et entrées avec notes simultanées | 80 % | [BWV 846–847](analysis/examples/notated-response-templates.md), [BWV 848](analysis/examples/notated-endpoint-variants.md) : 42/42 entrées des trois relevés avec patrons explicites et variantes | Généraliser au-delà de Bach et des réponses explicitement fournies ; confronter adaptation et fonction tonale. |
| M14 | Variantes thématiques notées : inversion, tête longue et jointure interne | 60 % | [BWV 851](analysis/examples/notated-thematic-variants.md), [MUTH-304](docs/courses/mcgill/MUTH-304.md) | Transférer le parcours intégré à BWV 850/855/857 ; préserver faux départs, fragments et résidus diatoniques. |
| M15 | Fragmentation interne, tête, queue, réemploi partiel et citations | 60 % | [Fragments BWV 846/855](analysis/examples/notated-fragment-lineage-execution.md) : cinq départs sur deux fugues, adaptateur local | **Prochain lot** : confronter le parcours natif complet ; ajouter fragments diatoniques et réécritures temporelles. |
| M16 | Filiation descriptive et composition de transformations entre fragments | 60 % | [Noyaux partagés](analysis/examples/notated-fragment-lineage-execution.md) : deux liens entre occurrences, alternatives d'étendue | Relier des familles sur plusieurs générations de variantes ; éviter les liens artificiels transitifs et la causalité non établie. |
| M17 | Contre-sujet, continuation récurrente, imitation rapprochée et transfert de voix | 60 % | [Étendues d'ouverture](analysis/examples/opening-extent-alternatives.md), [fragments](analysis/examples/notated-fragment-lineage-execution.md) | Vérifier récurrence du contre-sujet, inversion de placement, dialogue motivique et chevauchements effectifs avec D02. |
| M18 | Motif et contexte harmonique : réharmonisation, appuis, tensions et destinations | 60 % | [Alignements et contexte vertical](analysis/examples/motif-internal-alignment-execution.md), [fragments et arrivées](analysis/examples/notated-fragment-lineage-execution.md) | Comparer le rôle des appuis sous plusieurs harmonies, basse variable et cadences à deux voix avec D01/D02. |
| M19 | Motifs et fonctions formelles : présentation, continuation, développement, retour | 60 % | [Sentence/période/hybride](analysis/examples/phrase-role-combinations.md), [filiation dans les fugues](analysis/examples/notated-fragment-lineage-execution.md) | Relier changements d'étendue, densité et arrivées à des fonctions concurrentes ; coordonner D05. |
| M20 | Redistribution instrumentale, registre, texture et identité motivique | 40 % | [Transformations entre lignes](analysis/examples/melodic-relations-execution.md), matière de [OLART-234](docs/courses/berklee-online/OLART-234.md) | Comparer passages entre pupitres, partage d'un motif et continuité au travers des changements de timbre avec D06. |
| M21 | Découverte autonome des motifs et segmentation sans référence fournie | 40 % | Récurrences et fenêtres affines opérationnelles ; [étendues d'ouverture](analysis/examples/opening-extent-alternatives.md), sans modèle libre général | **Prochain lot** : indexer les motifs candidats indépendamment des mesures, identifier étendues imbriquées et comparer leur spécificité. |
| M22 | Familles motiviques, hiérarchie multi-échelle et économie des moyens | 40 % | [Filiation fragmentaire](analysis/examples/notated-fragment-lineage-execution.md), noyaux communs mais hiérarchie non inférée | Construire un réseau d'invariants, variantes et fragments ; distinguer récurrences banales, parentés et noyaux dominants. |
| M23 | Contour, similarité graduée, spécificité et identité perçue | 20 % | Matière de [MUCO-242](docs/courses/mcgill/MUCO-242.md) et [CM-221](docs/courses/berklee/CM-221.md) ; relations exactes disponibles, identité perceptive non établie | Comparer contours, intervalles, accents, rythmes et contexte sur cas positifs/négatifs sans seuil universel ; coordonner D07. |
| M24 | Développement non tonal, modal, sériel et cellules par classes de hauteurs | 40 % | [Collections et ordre](analysis/examples/posttonal-collections-execution.md) ; familles de motifs sur une œuvre non établies | Suivre transformations partielles, invariants, permutations, changements de registre et segmentation libre avec D09. |
| M25 | Variation thématique de grande forme et variations sur charpente non mélodique | 20 % | Matière de [OLART-234](docs/courses/berklee-online/OLART-234.md) : Goldberg, Diabelli, Haendel | Comparer plusieurs variations entières avec invariants alternatifs de mélodie, rythme et fonctions ; coordonner D05/D01. |
| M26 | Mémoire motivique, rappel relationnel et continuations concurrentes | 60 % | [Rappel relationnel](analysis/examples/relational-memory-execution.md), [continuations contextualisées](analysis/examples/contextual-continuation-execution.md) | Relier rappels par fragments et variantes internes sans fuite d'information future ; coordonner D12. |
| M27 | Articulation, accent, geste et variation expressive comme indices motiviques | 40 % | Gates et dates distincts dans [transformations](analysis/examples/melodic-relations-execution.md) et [alignements](analysis/examples/motif-internal-alignment-execution.md) | Étudier accents, vélocité, ornementation et déformation interprétative sans confondre notation et acoustique ; coordonner D04/D08. |
| M28 | Validation sur œuvres entières et diversité des répertoires | 40 % | Parcours notés sur fugues de Bach, études pédagogiques et [cas externes MUTH-304](docs/courses/mcgill/MUTH-304.md) | Élargir aux formes non imitatives et à d'autres styles ; comparer relevés annotés, faux positifs, abstentions et sensibilité. |
| M29 | Réutilisation du savoir motivique pour évaluer des réalisations musicales | 40 % | Noyaux réutilisables dans [variantes](analysis/examples/motif-development-execution.md), [alignements](analysis/examples/motif-internal-alignment-execution.md) et [filiation](analysis/examples/notated-fragment-lineage-execution.md) | Définir contraintes, alternatives et conséquences musicales d'une transformation proposée ; aucune génération de production. |

<!-- END D03 -->


## D04 — Rythme, métrique, pulsation et temporalité

<!-- BEGIN D04 -->
_À compléter par l'agent responsable. Avancement : non évalué._

<!-- END D04 -->


## D05 — Forme, hiérarchie structurelle et réduction

<!-- BEGIN D05 -->
_À compléter par l'agent responsable. Avancement : non évalué._

<!-- END D05 -->


## D06 — Orchestration, instrumentation et texture

<!-- BEGIN D06 -->
_À compléter par l'agent responsable. Avancement : non évalué._

<!-- END D06 -->


## D07 — Acoustique, psychoacoustique et perception

<!-- BEGIN D07 -->
_À compléter par l'agent responsable. Avancement : non évalué._

<!-- END D07 -->


## D08 — Interprétation, expressivité, articulation et geste

<!-- BEGIN D08 -->
_À compléter par l'agent responsable. Avancement : non évalué._

<!-- END D08 -->


## D09 — Musique post-tonale, modale et contemporaine

<!-- BEGIN D09 -->
_À compléter par l'agent responsable. Avancement : non évalué._

<!-- END D09 -->


## D10 — Histoire, styles, cultures et traditions musicales

<!-- BEGIN D10 -->
_À compléter par l'agent responsable. Avancement : non évalué._

<!-- END D10 -->


## D11 — Voix, texte, prosodie et dramaturgie musicale

<!-- BEGIN D11 -->
_À compléter par l'agent responsable. Avancement : non évalué._

<!-- END D11 -->


## D12 — Mémoire, attentes et raisonnement musical transversal

<!-- BEGIN D12 -->
_À compléter par l'agent responsable. Avancement : non évalué._

<!-- END D12 -->
