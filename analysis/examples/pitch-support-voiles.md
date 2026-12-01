# Appuis, axes et couches — Voiles et contre-exemples MIDI

Sources : MUTH-350, « Cas comparatif sur partition — collection, appui et axe dans *Voiles* », OCOMP-367 Q2 (collection et force des notes), CM-311 Q2 (polytonalité). Les propositions analytiques externes restent des comparateurs, pas des attributions au cours.

## Exécution

Reprise des 1 082 lignes de notes et 64 mesures de la projection DCML vérifiée dans [collection-regions-voiles.md](collection-regions-voiles.md), source inchangée. Exécution locale du parcours CLI reconstruit et vérifié par git hash-object :

```sh
python -m anamu_analysis.cli --repo /tmp/anamu score-collections /tmp/anamu/voiles-notes.tsv /tmp/anamu/voiles-measures.tsv --support-range 1:14 --support-range 5:14 --support-range 42:47 --support-range 48:64 --out /tmp/anamu/score-collections-run
```

Rapport JSON : 1 082 lignes, 955 attaques ordinaires, 64 mesures, 13 profils d'appui (plages contiguës de grille, régions candidates dédupliquées, et plages explicites), sept régions candidates pour chaque base/seuil. Modules exécutés : pitch_support.py d50ab3158f62fb60e213f38a10817b433418dca4, dcml_collections.py ae526b8da86ebc2e13dc2ce0deea898ee47aca87, cli.py bf4faf31bfc2fbd66da3e797faf50606f18e60d5 et knowledge.py inchangé 43a5f3a5ba7527bc6902de667a7b26aeba73d1db. La commande score-collections n'exécute pas la compilation de toutes les fiches.

## Voiles, m. 5–14

Une même collection par tons, mais des indices distincts par portée :

| Critère | Portée aiguë | Portée grave |
|---|---|---|
| Fréquence d'attaque | do (10) | si bémol (23) |
| Attaques de début de mesure | do, mi, la bémol (égalité) | si bémol (8) |
| Extrême grave des groupes d'attaques | do | si bémol |
| Extrême aigu des groupes d'attaques | la bémol | si bémol |
| Durée cumulée de notes | do (12,5 noires) | si bémol (15 noires) |
| Durée à l'extrême grave actif | do | si bémol (13,75 noires) |
| Durée à l'extrême aigu actif | mi | si bémol |

Les leaders des sept critères sont disjoints entre les portées ; celles-ci sont actives ensemble pendant 842 688 ticks, soit 12 noires, avec huit dates d'attaques communes. Elles partagent cinq classes observées : do, ré, mi, la bémol, si bémol. La lecture ne conclut pas à deux tonalités. Les indices pour do, mi et la bémol dans l'aigu et le si bémol grave rejoignent les distinctions de la fiche ; les portées ne remplacent pas des voix musicologiques.

L'aigu présente trois paramètres d'inversion également représentés : I0, I4 (axe passant par ré et la bémol en classes), I8, chacun à cinq dates d'attaque et avec deux types de paires de classes. I4 est soutenu par do–mi et fa dièse–si bémol ; il n'est pas le seul candidat. I0 par ré–si bémol et mi–la bémol ; I8 par do–la bémol et ré–fa dièse. Les axes préservent la collection et les milieux enregistrés multiples restent dans les observations. Aucun score pondéré d'axe saillant n'est inventé. Sur m. 1–14, ces trois axes sont présents à respectivement 10, 9 et 11 dates d'attaque de l'aigu. Ces seuls comptes ne réfutent ni ne confirment une analyse axiale plus fine de Brown ou de Susanni/Antokoletz.

M. 42–47 : la pentatonique est commune aux deux portées, mais le mi bémol domine les durées dans l'aigu et le si bémol dans le grave ; m. 48–64 : retour des tons entiers, do redevient le leader de durée dans l'aigu, si bémol conserve ce rôle dans le grave. Les changements de collection, d'appui et de couche ne sont donc pas des synonymes.

## Transfert

Exécution directe du noyau support_observations sur les six MIDI déjà vérifiés (lecture réelle des événements avec read_midi, sans génération de nouveaux morceaux). OCOMP-485 : dans les deux couches du témoin série/agrégat, toutes les douze classes sont à égalité en fréquence et en durée ; une métrique globale de prépondérance ne suffit pas à expliquer l'ordre. CP-350 : trois couches transposées ont des leaders d'attaque et de durée disjoints entre la couche canal 0 et chacune des deux autres. Leurs recouvrements actifs sont respectivement de 5 572 et 4 776 ticks ; pourtant le contexte documenté est l'imitation/transposition, pas deux centres tonals attestés. CM-311 : contraste de couches sur la région candidate m. 2–3 (670 ticks actifs communs, cinq dates communes), pas de preuve de polytonalité. Retours-decales : seule la voie d'attaque est utilisable, si bémol est l'extrême grave dominant dans les trois régions de collections et le registre aigu change. MUTH-350 et MTE-1403 : pas de contraste disjoint entre leaders de leurs couches sur la plage globale. Le nouveau branchement des détecteurs est intégré au moteur MIDI, mais l'exécution de la CLI MIDI et la compilation complète des connaissances restent non vérifiées localement.

Aucun test ajouté ou exécuté, aucun changement de CI, aucun corpus ni fichier pédagogique modifié. Pas de redistribution des données de partition externes.
