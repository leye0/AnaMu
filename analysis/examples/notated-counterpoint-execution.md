# Contrepoint écrit et réseau des notes retenues — BWV 846 (2 décembre 2026)

## Matière et contrat

MUTH-202, section « Quatre phases d'un retard Renaissance », MUTH-204,
« Retenir une note n'est pas la réattaquer », CP-311 Q2 : une verticale ne
suffit pas à établir un retard, une perfection, une combinaison contrapuntique
ou une fonction de contre-sujet. Le noyau réemploie pair_runs et
clausula_geometry de modal_counterpoint et spelled_interval de notation_relations.
Il suit les états de chaque paire, indépendamment des changements d'autres
parties, en conservant les identités, graphies, durées et lignes sources.
Une quarte juste contre la basse écrite est distinguée d'une quarte supérieure
ou de contexte mixte, laissées indécises; les accords-barrières contribuent
aux hauteurs de basse sans inventer leurs voix. Un changement de contexte
dans une quarte tenue demeure signalé par la durée relative à la basse.

Les épisodes regroupent les états dissonants consécutifs de la paire.
Préparation consonante, tenue de la même note, mouvement conjoint écrit,
partenaire immobile ou mobile, résolution et perfection suivante sont séparés.
Une résolution ascendante ou un partenaire mobile ne certifient pas le retard
strict. Les mouvements de passage, broderie et saut-résolution exigent un
partenaire stable dans le modèle limité; une appoggiature stylistique demande
aussi accent et direction. La graphie est la graphie encodée, les liaisons
fusionnées gardent les lignes sources. Une liaison présente dans un événement
ne prouve pas que la liaison elle-même traverse la frontière de dissonance.

Le réseau relie les rôles de dissonance résolue à un même patient, puis les
résolutions qui deviennent les patients suivants dans la même ligne.
Il ne compte pas plusieurs relations d'une note comme autant de notes.
Les indices d'entrées complètes et d'arrivées harmoniques sont ceux des
observations existantes; appartenance par ID et coexistence temporelle sont
distinctes. Les cas ambigus ou non résolus restent conservés. Aucune règle
de style, fonction formelle, hiérarchie ou correction globale n'est certifiée.

## Exécution musicale

Partition externe déjà référencée dans MUTH-304 et les rapports de fugues :
[wtc1f01.krn](https://github.com/humdrum-tools/bach-wtc-fugues/blob/master/kern/wtc1f01.krn).
Encodage non redistribué. Blob recalculé 3070752d4acc73f654f21e44ce11b4c9831e07b9.
Module Python exécuté et publié : f68da676f41bdeb284dfc3df36a109ffd4938bcc.
Exécution locale sur l'intégralité des 27 mesures, 51840 ticks, 732 attaques
monophoniques et deux notes d'un accord-barrière. Adaptateur local du lecteur
kern : horloges indépendantes, branches sic, liaisons et lignes sources;
comparaison locale équivalente aux axes chromatique/diatonique et extension
de tête de la référence explicite de 14 attaques de l'alto. On retrouve
22 entrées complètes et 38 amorces. Les neuf ticks d'arrivée sont repris
du rapport notated-arrival-context.md, non recalculés. Les primitives
pair_runs, clausula_geometry et spelled_interval ont été exécutées localement
avec leurs dépendances minimales recopiées. Le résultat JSON est sérialisé.
Le clone Git reste bloqué par DNS : ni CLI entière, ni compilation intégrale,
ni validation indépendante des catégories musicales n'ont été exécutées.

| Observation | Nombre |
| --- | ---: |
| Tranches temporelles | 397 |
| Suites contiguës de paires | 57 |
| États de paire | 1292 |
| Consonances écrites selon le modèle | 838 |
| Quartes contre basse | 76 |
| Quartes entre parties supérieures laissées indécises | 73 |
| Autres dissonances | 305 |
| Épisodes dissonants de paire | 326 |
| Épisodes comportant plusieurs états dissonants | 48 |
| Épisodes avec une entrée complète simultanée | 279 |
| Épisodes avec une note appartenant à une entrée complète | 204 |
| Trajectoires préparées, tenues, résolues conjointement | 95 |
| Parmi elles : partenaire immobile en hauteur / descendantes avec partenaire immobile | 49 / 7 |
| Parmi elles : patient avec liaison écrite dans son événement | 39 |
| Patients distincts dans ces 95 relations | 77 |
| Patients à partenaires multiples simultanés | 17 |
| Liens résolution vers patient suivant | 14 (6 même partenaire) |
| Passages / broderies / saut-résolution candidats | 58 / 39 / 6 |
| Rôles préparés-tenus sans résolution conjointe consonante établie | 149 |
| Arrivées parfaites contraires candidates | 22 (2 coïncident avec arrivée harmonique) |
| Perfection distincte candidate après résolution | 1 |

Les catégories de rôles peuvent coexister dans un épisode. Les 95 relations ne
sont pas 95 retards stricts; 46 ont un partenaire mobile à la résolution.
Les 149 rôles sans résolution établie ne sont ni des erreurs de Bach ni
149 suspensions non résolues. Les intervalles composés et les quartes
supérieures restent contextualisés plutôt que rabattus en verdict binaire.

### Cas musicaux localisés

- Mesure 6, ticks 10560–11040, basse/soprano : le même patient soprano
  spine:4:row:97 rencontre deux partenaires successifs dans la basse;
  quatorzième mineure puis onzième juste contre basse, résolution sur
  dixième majeure. La note et la dissonance ne se terminent pas à chaque
  changement vertical.
- Mesure 11, ticks 19440–19560, patient basse spine:1:row:184 :
  dissonances simultanées avec alto et soprano (épisodes 93,94, indices
  zéro). La même note de résolution spine:1:row:187 est liée aux deux
  relations; une seule note tenue, non deux patients.
- Mesure 16, ticks 29760–30000, basse/alto : préparation en treizième
  majeure, patient alto lié spine:3:row:272, résolution descendante de
  deux demi-tons vers treizième majeure avec partenaire mobile;
  perfection distincte candidate 30240–30480 par mouvements contraires
  −1,+2 vers double octave, cible la. Le profil n'est pas la clausula vera
  demi-ton montant/ton descendant. Cas baroque de géométrie compatible,
  nullement validation du modèle Renaissance.
- Arrivées parfaites aux ticks 16320 (ténor/alto) et 42720 (basse/ténor)
  coïncident avec deux des neuf arrivées harmoniques reprises. Les vingt
  autres ne sont pas automatiquement des cadences; les deux axes restent
  indépendants.

## Bilan et suite

Route écrite intégrée à score_entry_context sans modifier les entrées déjà
calculées ni le corpus; résumé dans le rapport JSON de score-entries.
L'analyse entière de BWV 846 n'est pas déclarée complète. Approfondir les
dissonances ornées, les contextes de quarte variable, la métrique et les
chaînes sur partitions historiques contrastées, et porter les associations
sujet/contre-sujet vers les réalisations notées. Aucun générateur de
composition, suite de tests ou changement de CI.
