> Archive du 19 décembre 2026, conservée pour provenance. Ce bilan décrit une ancienne branche ; le suivi courant est [AVANCEMENT.md](../../../AVANCEMENT.md) et l’état consolidé est décrit dans [la reprise](../README.md). Les anciens chemins et pourcentages ne définissent pas le travail restant.

# Mapping des sujets historiques vers les chantiers

> Document de pilotage du chantier **C09 — Intégration verticale et clôture**.
> Dérivé de [architecture.md](../architecture.md) (sections « Découpage recommandé en chantiers »,
> « Traçabilité des critères du goal », « Coordination, ordre de démarrage et jalons »).
> Ce tableau **relie** les identifiants historiques aux nouveaux propriétaires :
> il ne renomme aucun sujet D01–D13, ne réinitialise aucun acquis et ne recalcule
> aucun pourcentage. Les intitulés exacts des sujets D restent ceux de l'historique
> projet (fichier `AVANCEMENT.md` du dépôt amont) ; ici seules les zones détenues
> par architecture.md sont rappelées.

## 1. Sujets historiques D01–D13 → propriétaire principal

| Sujet historique | Zone rappelée (d'architecture.md) | Propriétaire principal | Contributions croisées |
| --- | --- | --- | --- |
| D01 | Harmonie (relations, évaluateurs, réalisations) | C03 — Harmonie et polyphonie | C02 (contrat d'opérations), C09 (parcours) |
| D02 | Contrepoint / conduite des voix | C03 — Harmonie et polyphonie | C02, C09 |
| D03 | Mélodie | C04 — Matériau, rythme et architecture musicale | C02, C09 |
| D04 | Motifs / développement | C04 | C02, C09 |
| D05 | Systèmes modaux, post-tonaux, cadres stylistiques | C04 | C02 (arbitrage), C09 (contre-cas) |
| D06 | Instrumentation / orchestration / texture | C05 — Arrangement, voix et interprétation | C06 (rendu), C09 |
| D07 | Acoustique, synthèse, production | C06 — Acoustique, synthèse et production | C05 (performance), C09 |
| D08 | Texte, prosodie, voix | C05 | C06 (rendu vocal), C09 |
| D09 | Rythme / métrique / temporalité | C04 | C02, C09 |
| D10 | Forme, hiérarchie, tension | C04 | C02, C09 |
| D11 | Interprétation et geste | C05 | C06, C09 |
| D12 (empirique) | Corpus, statistiques, découverte, mémoire | C07 — Empirique et mémoire | C02 (exploitation en décision), C09 (preuves) |
| D12 (transversal) | Contrats de preuve, invalidation, raisonnement | C02 — Savoir, graphe et raisonnement coopératif | C07, C08 |
| D13 | Modèles, coordonnées, conversions, IO | C01 — Modèle, représentation et IO | C02 (contrats), C08 (persistance), C09 |
| D01–D13 transversal | Adaptation du moteur historique, parcours de bout en bout, preuves communes, coordination de migration | **C09 — Intégration verticale et clôture** | tous |

Règles dérivées d'architecture.md :

- un sujet traversant plusieurs frontières a **un seul responsable de ligne historique** ;
  les autres chantiers référencent leurs contributions sans clôturer le sujet deux fois ;
- D12 est partagé C07 (observations de corpus) / C02 (exploitation en décision) ;
- D13 est partagé C01 (modèles et conversions) / C02 (contrats de raisonnement) ;
- C09 **ne duplique aucune implémentation de domaine** : il détient les parcours
  transversaux, la compatibilité historique et les preuves communes.

## 2. Critères du goal G01–G11 → propriétaire de preuve

| Critère | Propriétaire principal | Preuve attendue (résumé architecture.md) |
| --- | --- | --- |
| G01 | C02 + C03/C04 | Même relation analysée, proposée/transformée, évaluée. |
| G02 | C02 + C01/C04 | Analyse locale/globale, preuves, alternatives, limites, plusieurs domaines. |
| G03 | C02 + C03/C04 | Construction descendante, révision ascendante observée. |
| G04 | C08 + C01/C02 | Client indépendant, locks, variantes, adoption et révision. |
| G05 | C02 + domaines | Distinction strict / convention / transgression voulue. |
| G06 | C07 | Statistiques, découverte, mémoire réinstanciée, provenance, anti-copie. |
| G07 | C02 + **C09** | Échange entre agents, invalidation et conflit inter-domaines. |
| G08 | C03/C04/C05/C06 + **C09** | Couverture de chaque domaine et chaîne sonore/vocale réelle, limites. |
| G09 | C08 + **C09** | Contrat externe fin et composé, état, explications et restitution. |
| G10 | C02 + C08/C07/C06 | Fonctionnement autonome, versions / seed / paramètres. |
| G11 | **C09** + tous | Acquis préservés, preuve musicale réelle, limites, livraison et suivi. |

## 3. Jalons J1–J5 → contribution C09

| Jalon | Résultat démontrable | Rôle de C09 |
| --- | --- | --- |
| J1 | Import, intention, verrouillage, réalisation proposée/évaluée, adoption depuis client Python | Parcours vertical exécutable + preuve d'identités, verrouillages et horloges |
| J2 | Construction multiscalaire, alternatives et conflits visibles | Exercice des conflits de révision et des objections inter-domaines |
| J3 | Arrangement, texte/prosodie, interprétation, rendu audio | Chaîne symbolique → performance → rendu, avec limites déclarées |
| J4 | Intelligence empirique sur données autorisées | Liaison C07 sans revendiquer le corpus non disponible |
| J5 | Client externe, opérations composées, révisions persistantes, artefacts et preuves | Scénario intégrateur complet examiné et rapport de preuves |

## 4. Frontières à ne pas franchir

- C09 n'écrit **pas** de règles musicales : aucun évaluateur, aucune règle
  d'harmonie, de prosodie ou de synthèse dans `src/anamu/integration/`.
- C09 ne possède ni le contrat externe (C08) ni le catalogue d'opérations (C02) :
  il consomme leurs contrats publics.
- Les opérations de domaine arrivent par **enregistrement** dans le registre
  d'intégration (`anamu.integration.ports`), jamais par import privé d'un module
  d'un autre chantier.
- Toute capacité absente est déclarée comme **blocage ou limite** dans
  [avancement.md](../avancement.md) et dans le rapport de preuves, jamais comblée
  par un résultat simulé présenté comme réel.