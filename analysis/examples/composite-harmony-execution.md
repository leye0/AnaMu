# H22 — Accords composites, triades de couche et enrichissements concurrents

## Savoir mobilisé et DOD

HR-214 Q3 (deux couches harmoniques, comparer accord composite et enrichissement), AR-201 Q3 (triade supérieure, fond et tensions), AR-331 (pupitres et dispositions), AR-340 (voicings à trois vents et section rythmique). Ces études sont celles déjà présentes dans le dépôt, pas des devoirs authentifiés des établissements. Le périmètre opérationnel complète le [parcours co-gaté](layered-harmony-execution.md) : des gates différents ne suffisent plus à exclure une superposition candidate. Une superposition de deux triades ne constitue pas une preuve de polytonalité.

## Opérations

`layered_harmony.py` conserve la voie co-gatée et ajoute `composite_harmony`, accessible en Python sur notes et partitions déclarées. La même fonction est appelée en MIDI (track/channel hors percussion GM1) et sur partition MusicXML (partie/portée et hauteurs concert). Les tranches half-open sont celles du balayage d'activité partagé. Pour au moins six notes actives, le moteur compare les bipartitions de groupes source (jusqu'à huit groupes) et les coupes strictes de registre, exigeant au moins trois classes dans chacun des deux composants. Une coupe de registre ne certifie pas la répartition de parties. Les groupes peuvent être réunis de plusieurs façons : les lectures ne sont pas indépendantes. Les triades majeures, mineures, augmentées et diminuées réutilisent le gabarit existant ; la géométrie permet aussi les renversements.

Chaque lecture conserve clés, classes, identifiants, groupes et relation de registre. Deux triades de classes différentes qui apportent chacune une classe propre sont distinctes ; les deux triades identiques représentent une doublure. Une triade contre une autre collection est une hypothèse séparée. Les lectures tertiaires du total sont celles de `chord_candidates` avec fondamentale présente ; l'enrichissement exige que l'un des composants fournisse la fondamentale et tous les intervalles du shell, et que les classes ajoutées exclusivement par l'autre soient des extensions du modèle. Le troisième passage vérifie que la quinte constitutive d'un shell (p. ex. demi-diminué) n'est pas arbitrairement omise. L'absence de lecture du modèle actuel ne démontre pas qu'aucune lecture unifiée ne soit possible.

Les continuations candidates comparent la même bipartition source sur tranches contiguës quand l'une conserve ses classes et l'autre change. Une autre voie accepte un intervalle intermédiaire d'au plus une noire uniquement si TOUS les identifiants de notes du composant stable sont les mêmes aux deux extrémités ; elle ne reconstruit ni les notes ni la continuité du composant mobile. L'autonomie fonctionnelle reste non établie. Les budgets (4 096 notes, 8 groupes par tranche, 40 000 comparaisons) donnent des abstentions explicites ; les coupes de registre restent possibles lorsque les groupes dépassent leur budget.

Le détecteur `jazz_voicing_context` et le parcours `score_notation_context` exposent `composite_harmony_profile` ; les candidats complets restent dans les observations, les comptes et témoins dans le résumé. Les résultats peuvent servir à évaluer une réalisation proposée ; pas de génération.

## Exécutions natives

- [48226127688](https://github.com/leye0/AnaMu/actions/runs/48226127688), commit `3fd27bb4769102bb46b6b4e103569ed0d58a985c` : sept entrées, 1 973 attaques MIDI ; toutes réussies. AR-201 donne 32 lectures triade/fond et neuf enrichissements. HR-214, MTE-2316, MUTH-350, CM-221, Händel et CM-211 ne remplissent pas le nouveau seuil de six notes actives. CM-211 exécute aussi le chemin MusicXML (sans lecture qualifiée), sans prétendre que MIDI et partition sont preuves indépendantes.
- [48226647319](https://github.com/leye0/AnaMu/actions/runs/48226647319), commit `7f45c56708a6e8ed0cb8f8ef081c4497ba0acbc3` : quatre entrées, toutes réussies. AR-331, AR-340 et CM-371 sélectionnés par présélection de leurs événements MIDI ; AR-201 réexaminé pour obtenir un témoin concret d'enrichissement.
- [48226894978](https://github.com/leye0/AnaMu/actions/runs/48226894978), commit `c4d0f77fbae99c4dff18a1e7badb84e45783f13b` : trois entrées, toutes réussies. Les comptes AR-331, AR-340 et AR-201 restent inchangés après correction du shell et prise en compte des tenues à travers articulation courte. Aucun témoin de continuation asymétrique qualifié.

14 exécutions, 10 fichiers MIDI distincts, 2 719 attaques distinctes ; résultats natifs lus dans les journaux. Les comptes ci-dessous sont des alternatives par tranche et partition, pas des nombres d'accords ou un taux de reconnaissance.

| Entrée | Attaques | Triade/fond par source | Deux triades par source | Doublures par source | Deux triades par registre | Enrichissements |
|---|---:|---:|---:|---:|---:|---:|
| AR-331 | 146 | 55 | 17 | 8 | 1 | 10 |
| AR-340 | 152 | 37 | 0 | 0 | 9 | 45 |
| CM-371 | 448 | 0 | 0 | 0 | 8 | 7 |
| AR-201 | 136 | 32 | 0 | 0 | 0 | 9 |
| Total | 882 | 124 | 17 | 8 | 18 | 71 |

### Témoins musicaux

- AR-331, ticks 7680–7882 : trois vents [65,74,81] (ré mineur/fa) ; piano et basse [48,60,64,67] (do majeur). Les classes disjointes de ces deux triades sont présentes simultanément, avec groupes source disjoints. Le total admet aussi des lectures de do majeur 6 enrichi (extensions 2 et 5) et ré mineur 7 enrichi (extensions 2 et 5). À 9120–9322, deux groupes donnent chacun les classes [0,4,7], doublure de do majeur et non deux triades différentes.
- AR-340, 1920–2304 : registre inférieur [43,55,59,62], sol majeur, supérieur [65,65,69,74], ré mineur/fa ; la coupure partage le canal 3, donc ne prouve pas deux groupes source indépendants. Sol7 avec neuvième est notamment une lecture unifiée compatible, les autres lectures sont conservées. À 480–864, [62,65,69,72,74] fournit le noyau de ré mineur 7 ; l'autre composant [38,65,71] ajoute si (treizième) et contient la triade diminuée de si/ré. Il s'agit d'un enrichissement possible, pas nécessairement d'un accord autonome.
- CM-371, 4320–4560 : ré mineur/la [45,62,65] contre la mineur [69,72,76], coupure de registre partageant le canal du piano. Le total accepte plusieurs lectures unifiées, dont ré mineur 7 avec neuvième.
- AR-201, 2400–2545 : mi mineur/sol des cuivres contre le fond [47,53,59,64], lecture unifiée sol7 avec treizième, quinte omise. À 7200–7345, la mineur/do [48,57,60,64] apporte la fondamentale et le shell de do6 ; le second composant [52,57,62,69] ajoute ré, neuf, lecture do6 enrichie.

## Décision DOD

H22 passe de 40 à 80 %. La superposition de triades distinctes, la doublure, le rôle du registre et les alternatives d'enrichissement sont désormais réellement démontrés. Les 35 lectures de deux triades différentes (17 source, 18 registre, recouvrements possibles) ont toutes une lecture unifiée dans le modèle actuel. Aucune continuation asymétrique qualifiée, même après extension à une courte articulation, n'a été observée ; aucune polytonalité certifiée. La voie MusicXML a un contre-cas natif mais pas de témoin positif. Pour clôturer, un passage déjà existant où les deux couches possèdent un traitement autonome ou une superposition hors modèle tertiaire courant serait proportionné ; ne pas exiger la résolution de toutes les ambiguïtés perceptives.

Aucune nouvelle musique, aucune suite de tests, aucun changement de CI. Les modifications concurrentes de rythme et de contrepoint sont préservées à la synchronisation. Les exécutions précèdent cette synchronisation finale.
