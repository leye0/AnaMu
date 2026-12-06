# R12 — Backbeat, déplacement d'appui et retour de placement

6 décembre 2026. Prolonge [placement relatif](interlayer-timing-execution.md), [R07](r07-swing-backbeat-native.md), [R11](r11-layer-translation-native.md). Sources : [OPERC-160](../../docs/courses/berklee-online/OPERC-160.md), apprentissages A (ghost notes) et B (half-time shuffle), témoins OP-1, OP-5, G5, G6, paradiddle et fermeture autour du backbeat ; [OMPRD-386](../../docs/courses/berklee-online/OMPRD-386.md), backbeat déplacement et retour, quantification et microtiming. Les témoins sont les exemples existants documentés, pas des extraits de cours payants.

## Opérations

`backbeat_relations.py` : `backbeat_candidates` conserve les dates et identifiants d'attaques d'une source GM1 caisse claire (38 ou 40) en mesure complète 4/4 explicite. Une paire de dates exactement espacées de deux noires, ou le singleton sur 3, est retenue uniquement si ses positions sont exclusives ou si toutes ses vélocités dominent strictement celles des autres dates de la même source. Pas de seuil de ghost note absolu, de comparaison inter-instruments ni de dB estimés. Appuis 2/4, inversion 1/3, autre paire déplacée et demi-temps 3 ; conserver tous les candidats admissibles ou abstention. La translation cyclique modulo deux noires et ses représentants signés voisins sont distincts de la différence ordinale des positions dans la mesure. L'inversion n'établit pas une direction unique de déplacement ou de métrique perçue. Les écarts +16/+14 ticks sont conservés, pas arrondis.

`backbeat_contexts` utilise les paires nominales de R07 pour les sources de cymbale complètes, la carte d'horloge de R09, et les inventaires de commandes de kick et des autres couches. Les axes sont indépendants : géométrie des dates et multiplicités de caisse, disposition date/vélocité, vélocités dominantes et autres (multiensembles), rapport de subdivision par source, contexte des autres commandes (date/touche/vélocité), durée des quatre noires. Un changement de disposition date/vélocité peut être dû uniquement aux dates ; les multiensembles des vélocités restent comparés séparément. En absence de quatre paires ancrées dans une source de cymbale, pas de conclusion d'égalité/différence de subdivision si aucune source comparable ; la perte d'ancrage n'est pas un changement de ratio démontré. Les comparaisons restent au niveau des commandes, pas des résonances, gates, gestes ou timbres acoustiques.

Références : précédente, initiale du segment (lors du changement de géométrie dominante), dernière occurrence de cette géométrie avant un changement, dernière occurrence de la disposition date/vélocité de caisse avant modification. Un retour de géométrie n'implique pas un retour des autres couches. L'absence de caisse, une mesure incomplète ou un nouvel ancrage de signature réinitialise les références appropriées. Le mapping GM1 doit être déclaré ; pas d'instrument supposé sur GMD. Intégré à `rhythmic_context` et aux concepts existants `rhythm.interlayer_timing`, `rhythm.subdivision_alternatives`. L'évaluateur est réutilisable pour contrôler une réalisation proposée, sans génération de musique.

## Exécution musicale

[Run natif 47699367921](https://github.com/leye0/AnaMu/actions/runs/47699367921), job 146239642825, commit `d3fed94f32f1103dd80cc8fbcfd65e19a29ee05b`, succès. Checkout réel, Python 3.12, paquet natif, `read_midi` et `rhythmic_context` via `analysis/validation/r12_native.py`, journaux JSON examinés. Blob backbeat_relations.py `06fce841a6cad90af6ec2c4d9ce474d909b30951`. Premier run [47699268329](https://github.com/leye0/AnaMu/actions/runs/47699268329) réussi sur onze MIDI. CLI intégrale [47699272261](https://github.com/leye0/AnaMu/actions/runs/47699272261), job 146239328878, commit `88d88509064b83bcf2ffe5d78b72e135d74f1df1`, quatre analyses, toutes code zéro : retour 192 attaques/378 observations, inversion 96/206, shuffle 144/283, ghost notes 168/267 (600 attaques et 1134 observations tous domaines). Aucun morceau nouveau, suite de tests ou modification des workflows existants.

| MIDI | Attaques | Contextes R12 |
|---|---:|---:|
| OMPRD-386/backbeat-deplacement-tension-retour | 192 | 16 |
| OPERC-160/deplacement-backbeat-ab | 96 | 8 |
| OPERC-160/shuffle-droit-inegal-demi-temps | 144 | 12 |
| OPERC-160/ghost-notes-ab | 112 | 8 |
| OPERC-160/ghost-note-contraste-faible-moyen-backbeat | 168 | 12 |
| OPERC-160/charleston-pedale-avant-avec-apres-backbeat | 72 | 12 |
| OMPRD-386/microtiming-snare-kick-tous-instruments | 192 | 16 |
| OMPRD-386/microtiming-avec-basse-fixe | 256 | 16 |
| OMPRD-386/quantization-groove-quatre-variables | 192 | 16 |
| OCMUS-105/meme-groove-tempo-variable | 320 | 16 |
| OPERC-160/gmd-groove2-drummer7 (mapping inconnu) | 254 | 0 |
| OMPRD-386/lineaire-versus-superpose | 80 | 8 |
| OPERC-160/paradiddle-orchestration-mains | 144 | 8 |
| Total | 2222 | 148 |

3329 observations du détecteur rythmique tous mécanismes. 144 candidats positifs (108 backbeat 2/4, 28 autres paires déplacées, 4 inversions 1/3, 4 demi-temps) : 120 par positions exclusives, 24 par contraste strict ; 4 contextes sans candidat, aucun contexte à candidats multiples sur ces témoins. 136 comparaisons précédentes, 13 initiales, 5 retours de géométrie dominante et 6 retours de commandes de caisse (ces catégories peuvent partager une même occurrence). Les 136 comparaisons précédentes comprennent 14 changements de géométrie des attaques de caisse, 17 de disposition date/vélocité, 3 de rapport de subdivision (parmi les cas comparables), 3 de commandes de kick, 27 des autres couches et 4 de durées de noire. Les comptages ne constituent pas des jugements d'écoute.

## Interprétations

- OMPRD-386 déplacement : phases locales [480,1440], [720,1680], [600,1560], [480,1440], PPQ480. Débuts 0/7680/15360/23040. Face à la référence initiale, +240, +120, 0 ticks, soit +250, +125, 0 ms à 120 BPM. Les vélocités dominantes 100/101, le kick, les quatre paires 1:1 et les autres commandes restent inchangés. Le retour est référencé à [5760,7680), dernière mesure du bloc A. Pas de tension ou résolution ressentie inférée.
- OP-5 : quatre mesures 2/4 puis quatre 1/3, [480,1440] vers [0,960] ; différence ordinale -480/-480, classe cyclique ±480. Kick, vélocités 104/104, paires 1:1 et horloge inchangés. L'inversion est une lecture de phase d'appui, pas une preuve de changement de mètre.
- G6 : au tick 7680, paires 1:1 vers 2:1, caisse 2/4 et kick conservés. À 15360, même ratio 2:1, appui dominant au tick local 960 (109), autre frappe au tick 480 (34), demi-temps 3 ; le kick ne change pas. Pas de jugement de feel shuffle.
- OP-1 : ajout de quatre frappes de caisse par mesure (26,34,31,29) à partir de 7680. Dominantes 105/106 sur 2/4 et rapport 1:1 préservés, géométrie totale et densité changées. G5 : 26/26 → 58/58 → 26/26 pour les autres frappes, appuis 101/101 inchangés, retour de commandes de caisse à 15360 sans déplacement d'appui. Le changement de dynamique n'est donc pas un déplacement.
- Microtiming kit seul et basse fixe : [496,1456] au bloc B (+16 ticks), retour [480,1440] au bloc C à 15360 avec kick modifié, retour de [496,1456] au bloc D à 23040 avec kick et contexte différents ; ces quatre retours avec contexte modifié distinguent retour d'appuis/commandes de caisse d'un retour intégral du groove. Les paires de cymbale ne sont plus ancrées au bloc D, donc comparaison de ratio indéterminée à cette transition, pas de ratio inventé.
- Quantification : rapport 11:9 au bloc C, puis 1:1 et caisse +14 ticks au bloc D. Charleston pédale : même 2/4, autres couches changées sans paires complètes. Horloge variable : 4 transitions de durée de noire, 2/4 et kick invariants. Linéarisation : même 2/4, vélocités 105/106 vers 107/107, kick et autres commandes modifiés.
- Paradiddle : premier bloc, huit frappes aux ticks 120,360,600,840,1080,1320,1560,1800 toutes à 34 ; pas de paire dominante (quatre abstentions). Deuxième bloc, 480 et 1440 à 105, six autres à 34 : quatre lectures 2/4 par contraste strict. GMD : 254 attaques lues sans attribution instrumentale, aucun contexte GM1 déduit.

## Bilan

R12.a–e clos pour le périmètre opérationnel explicite : déplacements, retour, inversion, demi-temps/ratio indépendant, retour avec contexte modifié et dissociation des axes dynamiques. 100 % de ce chantier symbolique documenté. Pas de preuve de mètre perçu, style, P-center, tension, intention ou faisabilité gestuelle, ni de généralisation aux prises à mapping inconnu, mesures partielles, appuis irréguliers ou autres signatures ; ces entrées sont hors de ce périmètre et doivent garder leurs limites. Les travaux acoustiques/perceptifs transversaux restent R27/R31/R32.
