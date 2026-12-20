# Continuité des accords liés et absence de preuve — BWV 847 et Voiles

## Périmètre, matière et décision

A03 consolide les durées écrites, repos, réattaques, segments et chaînes de prolongation dans les sources symboliques linéaires prises en charge. Les apprentissages MUTH-202/MUTH-204 (tenue versus réattaque) et CM-211 (conduite des voix) déjà mobilisés dans [les trois fins de fugues](kern-written-continuity-execution.md) sont confrontés à un accord lié réel ; OCOMP-367 et MUTH-350 ([Voiles](collection-regions-voiles.md)) exigent de distinguer présence d'une attaque et durée écrite, et de ne pas inventer les renseignements absents.

Le noyau commun distingue la continuité d'un segment littéral, la continuité d'une chaîne identifiée et la continuation dont l'identité reste indéterminée. Il expose la complétude de l'occupation des lignes en scope indépendamment de la présence de matière. Un tableau DCML de notes ne contient pas d'attestation de repos : toute plage non couverte reste unspecified. Les adresses observées ne prouvent pas la date d'introduction d'une voix. Les segments d'ornement ou de durée nulle restent exclus et identifiés. L'adaptateur de tables établit une liaison seulement si les marqueurs de départ/continuation se correspondent de façon unique aux deux côtés de la frontière dans la même adresse, même touche et même tpc. Il conserve les candidats d'autres adresses sans les attribuer. Les liaisons entre portées, divisi et identité de voix restent A04. Les contradictions entre observations de repos et matière de la même adresse sont conservées, jamais converties en silence certain ; aucune occurrence positive de cette contradiction n'a été rencontrée dans les sources pédagogiques valides examinées. Le garde-fou reste explicite mais non validé musicalement sur un tel cas.

Intégration additive : score-collections expose written_continuity via le lecteur DCML existant ; les calculs de collections et de support ne changent pas. Les rapports MusicXML et kern conservent leurs champs existants. Le noyau est commun aux trois sources, sans dépendance ni création de musique.

## Exécutions réelles

### Bach, BWV 847, mesures 27–31

Source [wtc1f02.krn](https://github.com/humdrum-tools/bach-wtc-fugues/blob/master/kern/wtc1f02.krn), déjà utilisée pour les entrées de fugue dans le dépôt. Corps source original lignes 400–457, 685 octets, FNV-1a 32 bits e2497b34 confirmé après transfert ; seul un en-tête de trois spines est ajouté. Pas de redistribution du fichier.

Lecture native read_kern puis kern_written_continuity : 108 segments pitchés, 8 repos, 103 attaques, 5 continuations, 51 tranches, 9600 ticks à PPQ 480. 240 ticks de repos collectif (m.28), 1200 avec repos local, 8160 avec matière sans repos explicite. À la seconde moitié de m.29 (tick local 4800), deux do à l'octave, touches 36 et 48, attaquent ensemble. Chacun conserve sa propre chaîne à travers m.30 (5760) et m.31 (7680), jusqu'au tick 9600. Dix noires de durée, deux attaques au total, quatre segments de continuation ; la basse ne réattaque pas quand le dessus change. L'ancien inventaire conserve un accord-barrière à deux attaques. Ceci décrit la continuité écrite, pas la durée acoustique ou une fonction harmonique certifiée.

### Debussy, Voiles, mesures 1–10

Source DCMLab/debussy_preludes, révision 1d3d5d2fad9bc80029bce10aa8af486efe983b7f, notes/l117-02_preludes_voiles.tsv (97f7a6e408d9f4c9e70743fffa85c8d104178a51), measures/l117-02_preludes_voiles.tsv (f76f1e02dbd07c03b3221f0f871c69fbf217d3e4). Les 82 lignes source 2–83 ont été transférées sous projection des colonnes nécessaires avec identifiants, sans modification des valeurs (2082 caractères ASCII, FNV-1a 93d372d1 identique). Les dix mesures sont contiguës de 0 à 20 noires. Projection exacte dans le format de sortie du lecteur DCML à PPQ 8 ; exécution directe de dcml_written_continuity, pas de réécriture du fichier de notes ni de validation complète de la CLI. Les notes/mesures externes ne sont pas redistribuées.

| Observation | Résultat |
|---|---:|
| Segments écrits / attaques | 82 / 66 |
| Continuations explicitement marquées | 16 |
| Chaînes résolues sous condition / non attribuées | 14 / 2 |
| Tranches | 45 |
| Temps sans aucune note attestée | 20 ticks, 2,5 noires |
| Temps avec matière attestée | 140 ticks, 17,5 noires |
| Temps dont les trois adresses observées sont couvertes | 12 ticks, 1,5 noire |
| Repos explicites attestés par la table | 0 |

Le début 0–1 noire n'est pas un repos collectif prouvé : aucune des trois adresses observées dans cet extrait n'a de note. M.1, deux notes E5/G#5 liées sont reconnues séparément. M.9→10, lignes 65/66 puis 68/69 : C3 et C4, départ en portée 1 voix 1 à 17,5 noires, continuation en portée 2 voix 1 à 18. Même graphie, durée contiguë, marqueurs compatibles, mais adresse différente. Le mécanisme expose les candidats de l'autre adresse sans inventer d'identité de voix. Les continuations ne sont pas recomptées comme attaques ; leur matière est attestée de 18 à 19, et le maintien de chaque segment à la frontière interne 18,5 est conservé même lorsque l'identité de chaîne n'est pas résolue. Les lignes 71–72 ouvrent des liaisons à la fin de l'extrait, dont la suite n'est pas revendiquée.

## Validation complémentaire et limites

Reprise native des trois extraits antérieurs de BWV 846, 848, 855 avec le noyau modifié : 68, 21, 42 tranches ; les états et durées collectives publiés sont conservés. Le JSON des cinq parcours a été sérialisé. Blobs des modules locaux exécutés et destinés à la publication : kern_io.py aad4249afc8b51270dc778b2018463306f1f6054 ; written_continuity.py 70893e7e7c2cf83e9da5313bab020077053d20c4 ; dcml_continuity.py 341a0ffe73628c9d2f5b11207c1413503c520fc3. Le clonage Git demeure bloqué par DNS. Le branchement score-collections est inspecté, pas exécuté de bout en bout ; A14 couvre ce travail.

Inventaire des onze MusicXML présents sur main 5924b001 : aucune liaison, forward, lacune d'occupation ni contradiction repos/matière détectés dans les adresses observées. L'absence de contre-exemple ne valide pas un garde-fou sur une entrée contradictoire. Les formats non linéaires, liaisons mixtes kern non prises en charge, ornements et identité trans-adresse ne sont pas couverts par A03. Aucun test automatisé, aucun changement de CI, aucun morceau créé ni corpus modifié.

A03 peut être clôturé dans le périmètre de la matière disponible et des sources linéaires valides : repos explicites, absence d'attestation, segment versus chaîne, liaisons monophoniques et accords uniformément liés, scission supportée, incertitude de liaison. Le cas défensif contradictoire reste non confronté à un témoin positif, documenté comme tel, sans prétention de validation de toute notation ou entrée malformée.
