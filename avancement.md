# Avancement des chantiers

> Plan du 14 décembre 2026 — développement musical bidirectionnel. Sources : [goal.md](goal.md), [architecture.md](architecture.md), [summary_of_existing_project.md](summary_of_existing_project.md), [DEFINITION_OF_DONE.md](DEFINITION_OF_DONE.md).

| # | Chantier | Statut | Avancement | Agent | Notes |
|---|----------|--------|------------|-------|-------|
| 01 | Modèle, représentation et IO | À faire | 0% | — | D13 ; contrats partagés, préservation des formats |
| 02 | Savoir, graphe et raisonnement coopératif | À faire | 0% | — | D12/D13 transversaux ; P0 et coordination |
| 03 | Harmonie et polyphonie | À faire | 0% | — | D01/D02 ; H30 et contrepoint existants |
| 04 | Matériau, rythme et architecture musicale | À faire | 0% | — | D03/D04/D05/D09/D10 ; motifs, forme et cadres |
| 05 | Arrangement, voix et interprétation | À faire | 0% | — | D06/D08/D11 ; performance et prosodie |
| 06 | Acoustique, synthèse et production | À faire | 0% | — | D07 ; signal et rendu sonore |
| 07 | Empirique et mémoire | À faire | 0% | — | D12 empirique ; corpus autorisés, Billboard sous réserve |
| 08 | API et service applicatif | À faire | 0% | — | Façade Python/REST, état et persistance |
| 09 | Intégration verticale et clôture | À faire | 0% | — | Compatibilité, parcours intégrés et preuves G01–G11 |

**Interprétation :** 0% initialise le nouveau périmètre C01–C09 et signifie qu'aucun lot de cette nouvelle planification n'a encore été déclaré ; ce n'est pas une estimation de la maturité existante. Le suivi historique [AVANCEMENT.md](AVANCEMENT.md) reste intact : conserver les IDs D01–D13 et sous-sujets, preuves et paliers acquis. Le premier lot de chaque agent établit le reste à faire sur pièces. Ne pas calculer une moyenne globale des anciens paliers. Le nom de chaque conversation doit être exactement `NN - Titre du chantier` ; remplacer — par un lien réel lorsqu'il est disponible. Aucun lien d'agent nouveau confirmé à l'initialisation.

**Attention aux chemins :** ce fichier en minuscules est le nouveau tableau synthétique demandé, distinct du fichier historique en majuscules. Les deux chemins Git sont sensibles à la casse ; un checkout sur un volume insensible à la casse peut entrer en collision. Ne pas écraser l'historique ; coordonner une migration de nom si nécessaire.

## Briefs

### 01 - Modèle, représentation et IO

**Périmètre :** `analysis/anamu_analysis/model/`, `adapters/` (cibles), `midi_io.py` et adaptateurs de partition existants, contrats de coordonnées et codecs. Propriétaire des types communs, pas du stockage applicatif.
**Lots :** (a) inventorier D13 et adapter les événements, identités, portées et horloges ; (b) livrer intentions, contraintes, locks, patchs, préconditions et effets indirects ; (c) aligner notation, performance, audio et texte, accordages et codecs versionnés ; (d) couvrir les imports/exports utiles avec rapports de pertes.
**Fin :** import réel, modification et restitution avec identités stables ; protection des champs et coordonnées distinctes vérifiée ; contre-cas de graphie/voix absentes et cadre non tonal ; formats historiques préservés. Contrats minimaux à publier d'abord pour C02–C08. G01/G02/G04/G09/G11.

### 02 - Savoir, graphe et raisonnement coopératif

**Périmètre :** `analysis/anamu_analysis/knowledge.py`, `analysis/knowledge/`, `graph/`, `operations/`, `reasoning/` (sous le package), contrat `analysis/architecture/CONTRATS_PREUVES_ET_RAISONNEMENT.md`. Propriétaire du registre commun et du raisonnement, pas des règles privées des domaines.
**Lots :** (a) adapter P0 et exposer un évaluateur existant comme opération ; (b) preuves ET/OU, objections, alternatives, dépendances et invalidation ; (c) agenda et recherche bornée sur patchs ; (d) coopération, arbitrage multiobjectif, convergence et révision ascendante.
**Fin :** mêmes relations mobilisées en analyse et proposition, lectures concurrentes révisées après nouvelle preuve, deux domaines coopèrent et une décision globale est révisée ; contraintes strictes, incertitude, échec de recherche et incompatibilité démontrée distingués, replay et budgets explicites. C01 minimal et opérateurs C03/C04 ; démarrage sur existant. G01–G05/G07/G10.

### 03 - Harmonie et polyphonie

**Périmètre :** `analysis/anamu_analysis/harmonic_intent.py`, `voice_leading.py`, `tonal_relations.py`, `tonal_context.py`, autres modules harmoniques/contrapuntiques et leurs exemples ; D01/D02 (H et C historiques).
**Lots :** (a) reprendre H30 et contrepoint déjà prouvés, inventorier lacunes non closes ; (b) proposer cadences, harmonisations, voicings et voix complémentaires via mêmes évaluateurs ; (c) réharmoniser, corriger et confronter contraintes de style, contrepoint et harmonie ; (d) approfondir savoir essentiel chromatique, jazz, polyphonique et tonal.
**Fin :** passage verrouillé, variantes originales évaluées par noyau partagé, substitution et intention littérale distinguées, conflits et corrections expliqués ; preuves musicales contextualisées pour savoirs essentiels hérités, sans rouvrir les sujets clos par défaut. Dépendances C01/C02 via adaptateurs ; H26 reste propriétaire de la réduction harmonique. G01–G05/G08.

### 04 - Matériau, rythme et architecture musicale

**Périmètre :** modules de motifs, mélodie, rythme, métrique (`pulse_relations.py`, `pulse_observations.py`), forme, réduction non harmonique, cadres modaux/post-tonaux et stylistiques sous `analysis/anamu_analysis/` ; D03/D04/D05/D09/D10.
**Lots :** (a) reprendre transformations et segmentation, inventorier domaines non évalués ; (b) développer motif, phrase, variations et rythmes exacts ; (c) plan de forme et tension multifactorielles, révision ascendante ; (d) cadres non tonals, expérimentaux et traditions documentées, sans imposer 12-TET ni tonalité.
**Fin :** développement ascendant/descendant, variation préservant invariants, révision du plan après observation locale, contre-cas hors tonalité ; connaissances essentielles cartographiées et opérationnelles, limites de style contextualisées. C01/C02 et C03 par contrat ; pas d'import privé croisé. G01–G03/G05/G08.

### 05 - Arrangement, voix et interprétation

**Périmètre :** modules instrumentation, orchestration, texture, paroles/phonétique/prosodie, dramaturgie et interprétation sous `analysis/anamu_analysis/` ; D06/D08/D11. Produit plan et performance, pas le DSP.
**Lots :** (a) audit ciblé des rôles, contraintes instrumentales et savoir vocal ; (b) redistribution/arrangement, équilibre symbolique et faisabilité ; (c) alignement texte-musique, prosodie et révision ; (d) articulation, nuance, rubato, souffle et performance versionnée.
**Fin :** mélodie verrouillée arrangée pour effectifs contrastés, conflit de registre explicité, parcours vocal avec changement de texte/rythme et révision, performance expressive reproductible ; limites de jouabilité et d'écoute distinctes du proxy MIDI. C01/C02 ; contrat de performance vers C06. G05/G07/G08.

### 06 - Acoustique, synthèse et production

**Périmètre :** `analysis/anamu_analysis/realization/` (cible), `audio_relations.py`, `spectral_voicing.py` et opérateurs de signal/rendu existants ; D07 et production.
**Lots :** (a) reprendre mesures audio, produire un rendu PCM hors temps réel reproductible ; (b) timbres, pistes, bus et synthèse/échantillons licenciés ; (c) effets, automation, spatialisation et mixage ; (d) mesurer défauts et proposer corrections réévaluées, documenter contraintes perceptives, ressources et licences.
**Fin :** artefacts sonores et stems réels depuis performance, chaîne versionnée, variantes comparées, défaut mesuré et correction examinée ; limites de voix synthétique et perception explicites. Entrées audio existantes utilisables immédiatement ; C01/C05 pour intégration symbolique. G08/G10.

### 07 - Empirique et mémoire

**Périmètre :** `analysis/anamu_analysis/empirical/` (cible), modules statistiques/mémoire existants, adaptateurs de manifestes et dérivés autorisés ; `corpus/opera/`, `corpus/pop/` en lecture seule. D12 empirique.
**Lots :** (a) inventaire de fichiers réellement accessibles, variantes groupées, droits et provenance ; (b) extraction versionnée via moteur, distributions conditionnelles ; (c) découverte confrontée sur œuvres distinctes ; (d) mémoire abstraite paramétrable, réinstanciation et contrôle de similarité ; (e) ingestion privée Billboard quand autorisée/disponible.
**Fin :** statistiques avec dénominateurs/limites, hypothèse examinée sur corpus distinct, solution abstraite retrouvée et transformée sans copie brute ; preuves sur œuvres accessibles. Si Billboard indisponible, marquer ce sous-lot bloqué et ne pas déclarer G06 intégralement satisfait. Démarrer sur sorties historiques ; C02 possède la décision, non la découverte. G06/G10.

### 08 - API et service applicatif

**Périmètre :** `analysis/anamu_analysis/application/`, `api/`, persistance et transport facultatif ; `analysis/pyproject.toml` en coordination C09 ; documentation OpenAPI et client de référence.
**Lots :** (a) façade Python sur fonctions présentes, découverte et exécution fine ; (b) projets/révisions immuables, adoption atomique, locks et concurrence optimiste ; (c) REST /v1 et erreurs versionnées, SQLite et artefacts ; (d) jobs bornés, annulation, résultats partiels, contrôles d'accès/ressources ; (e) exposition des verticales.
**Fin :** client externe indépendant importe, verrouille, demande variantes, adopte et révise, récupère preuves et artefacts ; conflit de version et annulation sans corruption ; API fine et composée, aucune dépendance obligatoire à UI/LLM. C01/C02 minimaux ; commencer avec adaptateurs mémoire. G04/G09/G10.

### 09 - Intégration verticale et clôture

**Périmètre :** `analysis/anamu_analysis/engine.py`, `detectors.py`, `cli.py` (coordination avec propriétaires), `analysis/validation/`, preuves transversales, documents normatifs et suivi. Ne possède pas les algorithmes musicaux des domaines.
**Lots :** (a) harmoniser les consignes/anciens plans avec goal.md, préserver D01–D13 et leurs preuves ; (b) première verticale harmonique J1 avec client Python, compatibilité CLI/rapport v1 ; (c) parcours multiscalaire, sonore/vocal et empirique au fur et à mesure ; (d) scénario intégrateur et confrontation aux critères G01–G11, limites et blocages explicites.
**Fin :** client externe, mélodie verrouillée, intentions, développement, arrangement, performance, audio, critique et révision avec invalidation et conflit explicites ; compléments vocal et empirique, résultats réellement examinés ; compatibilité historique et clôture de chaque lacune essentielle confirmées avec propriétaires. Pas de nouvelle suite de tests ni modification CI ; workflows musicaux dédiés seulement. G07/G08/G09/G11.

## Coordination et ordre de livraison

- C01/C02 publient les contrats minimaux au premier besoin ; C03–C07 démarrent immédiatement avec les primitives existantes et adaptateurs temporaires. C08 commence sur fonctions existantes ; C09 harmonise d'emblée les documents de phase et intègre les premières verticales. Aucun chantier ne doit attendre le 100% d'un autre.
- Les jalons J1 (harmonie/contrepoint et client), J2 (matériau et forme), J3 (arrangement, voix, interprétation et son), J4 (empirique), J5 (API et scénario complet) peuvent se chevaucher ; ils ne remplacent pas la couverture essentielle. Voir la matrice G01–G11 dans architecture.md.
- Les anciennes portes L01–L05 ne bloquent plus la composition selon goal.md ; C09 rend les anciennes consignes cohérentes avant les lots concernés. Aucune modification des autorisations de tests, CI documentaire ou déploiement. Les preuves musicales réelles et leur examen restent obligatoires.
- Chaque propriétaire édite sa zone, coordonne les changements de contrats communs, publie les lots utiles via GitHub sur main et actualise seulement sa ligne et son brief si nécessaire après relecture de main. Les chemins de sous-packages proposés sont des cibles, pas des fichiers déclarés présents.
- Paliers et statut : reprendre l'échelle de la définition de clôture ; indiquer capacités, preuve et lien PR/commit, reste et blocages. Pas de pourcentage artificiel, de quota de tests ni de clôture par simple documentation. Une limite locale ne bloque pas les autres travaux.
