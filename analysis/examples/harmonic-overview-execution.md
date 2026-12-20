# H28 — Synthèse harmonique à l'échelle de l'entrée entière

## Périmètre DOD

S'appuyer sur les connaissances déjà opérationnelles H26 (arrivées et partitions concurrentes), H32–H35 (unités, formules, régions) et H36 (durées et changements). Ne pas refaire leur théorie ni chercher une tonalité unique à tout prix. Une synthèse doit relier les preuves des différentes échelles, conserver les alternatives et laisser visibles les étendues sans preuve.

`harmonic_overview.py` construit une chronologie de dates d'arrivée candidates à partir des observations du moteur, puis relie les formules de terminaison tonique et les appuis régionaux par date exacte, cible et mode. Les formules non reliées restent dans le rapport ; aucune preuve n'est fabriquée. Les lectures déceptives et cibles concurrentes restent explicites. Les partitions H26, profils de rythme harmonique et comparaisons de régions restent accessibles par indice d'observation. Les étendues de navigation couvrent l'entrée, sans devenir des phrases ni des fonctions attribuées. Les dates d'attaque de destination et de fin d'appui sont différentes ; le champ ajouté à H26 préserve cette distinction. Les comparaisons régionales écrites réutilisent la même primitive que MIDI sur tranches concert. Les deux coordonnées ne sont jamais confondues. La synthèse est appelable en Python, intégrée à analyse et disponible dans `harmonic_overviews` du JSON ; aucune nouvelle musique ou CI.

## Exécutions

[Première passe 48228967260](https://github.com/leye0/AnaMu/actions/runs/48228967260), commit `9cc77f9f718ff634c481de32448397a66a5aec92` : échec sur quatre des six entrées par confusion entre date d'arrivée et date de coupe. [Deuxième passe 48229100557](https://github.com/leye0/AnaMu/actions/runs/48229100557), commit `57d4666e5edc33b2a73ebdb51c147092cf5a9baf` : sept CLI natives réussies, 2 732 attaques MIDI distinctes ; journaux examinés. Les résultats de la première passe ne sont pas comptés comme validation.

| Entrée | Attaques | Dates d'arrivée MIDI | Formules totales / reliées | Comparaisons régionales |
| --- | ---: | ---: | ---: | ---: |
| HR-112 | 35 | 0 | 4 / 0 | 0 |
| CM-212 | 132 | 12 | 21 / 21 | 3 |
| CM-211 | 108 | 5 | 12 / 12 | 0 |
| Händel, La gloria sola | 1303 | 16 | 0 / 0 | 7 |
| Rameau 35 | 360 | 2 | 2 / 0 | 1 |
| AR-331 | 146 | 0 | 0 / 0 | 0 |
| Vinci, Di rabbia, di sdegno | 648 | 0 | 0 / 0 | 0 |

CM-212 : au tick 11520, arrivée sol majeur et formule reliée, référence do au tick 5760, retour à do au tick 14400. La seconde comparaison do→sol à 44160 s'appuie sur trois dates de destination (44160, 51840, 61440) sans retour observé dans cette variante. Les 21 formules peuvent décrire des événements communs ; elles ne constituent pas 21 cadences indépendantes.

CM-211 : cinq dates dans les deux coordonnées MIDI et MusicXML (PPQ 480), mêmes premières et dernières dates 7680 et 47040 ; douze formules MIDI reliées. La voie écrite n'a pas de formule ni comparaison régionale qualifiée sur cette entrée. Les preuves ne sont pas indépendantes. Händel : seize dates et sept comparaisons, dont do mineur→sol mineur à 23808, puis sol mineur→sol majeur à 29952, sol majeur→fa majeur à 31488. Ce sont des comparaisons d'appuis, non des régions certifiées. Rameau : do majeur à 5376 puis sol mineur à 6720 ; deux formules sans rapprochement exact. Les trois entrées HR-112, AR-331 et Vinci ne donnent aucune date corroborée selon ces mécanismes, même si HR-112 produit quatre formules : ne pas déduire une absence de structure musicale. Les 35 dates et 11 comparaisons MIDI ne sont pas un taux de précision. Vinci est un autre compositeur et une aria italienne du même grand répertoire baroque, pas une tradition non baroque.

## Passe écrite non baroque — liens symbolique (jazz) et littéral (Joplin)

Cette passe lève la lacune nommée à 90 % : un parcours de synthèse positif sur œuvre écrite non baroque, avec lien symbolique ou littéral. Elle réutilise `harmonic_overview.py` inchangé et le patron h27 épinglé (`load` avec vérification de blob Git, `written_pass` retirant uniquement la navigation de lecture) ; aucun symbole n'est fabriqué, aucune reprise n'est développée, aucun MIDI n'est construit et les coordonnées `score_ticks` ne sont jamais converties en ticks MIDI.

Commit analysé pour la relecture de consignation : `1b2b8d51452a3b82fbd2e7d3d00494583f8dddb5` (branche de consignation issue de `main`, incluant les commits de dépendance fusionnés `52a39d49` — jazz à symboles — et `f298edeb` — Joplin littéral). Script `analysis/validation/h28_written_overview.py`, workflow dédié `.github/workflows/h28-written-overview.yml` (permissions en lecture seule, branche `task/9efeee43-13e4-407c-8481-e89131bdc657` après adaptation ; branche initiale `task/fe478895-d99a-442c-b402-997441f8f3e9`). Commande rejouée localement : `PYTHONPATH=analysis python analysis/validation/h28_written_overview.py` avec `RUNNER_TEMP` dirigé vers un dossier temporaire ; code de sortie 0, journaux et artefacts `execution.json` / `attestation.json` relus et non committés. Aucun run GitHub du workflow h28 n'a été observé au moment de la consignation (`gh run list --workflow h28-written-overview.yml` vide, aucun run h28 listé sur les branches des dépendances) : la tâche interdit le push, donc aucun déclenchement n'a été créé ici et aucun numéro de run h28 n'est inventé. Les seuls runs GitHub cités restent ceux de la passe MIDI ci-dessus (48228967260, 48229100557). La clôture ci-dessous repose sur le rejouage local épinglé, complet et relue ligne par ligne, pas sur un run GitHub h28.

Sources épinglées, téléchargées à l'exécution et vérifiées par blob, corpus jamais committé : 16 partitions jazz EWLD (`00sapo/OpenEWLD`, révision `ec03cbd809ca5296ee708591b970d0423dcbe31c`) et Joplin, *Maple Leaf Rag* (`cuthbertLab/music21`, révision `40e95ae567fe8b8e35317447dc74d5cdbb2fb83d`, blob `4318d052903e1144c678c77e7f5e05bd0578ffb2`, 579 tranches écrites, sans symboles déclarés). Modes de lecture : `native_original_xml` lorsque le lecteur natif accepte le fichier tel quel ; `linear_written_pass_no_repeat_expansion` sinon, avec les retraits de navigation déclarés par ligne (`repeat` / `ending` retirés, aucune expansion). Pour Joplin : repli linéaire, `repeat: 8` et `ending: 14` retirés, aucune expansion de reprise.

### Lien symbolique — jazz écrit (base `declared_symbol_formula`)

Un témoin jazz est positif seulement si la synthèse `score_ticks` est `conditional_overview` avec au moins une formule reliée par la base `declared_symbol_formula` de nom `ii_V_arrival` ou `I_vi_ii_V_I`. Quatre sources satisfont ce critère ; les formules sur une même date ne sont pas des cadences indépendantes.

| Source jazz écrite | Dates d'arrivée | Formules reliées / total | Noms reliés | Lecture |
| --- | ---: | ---: | --- | --- |
| honeysuckle-rose | 4 | 6 / 6 | `ii_V_arrival`, `I_vi_ii_V_I` | linéaire (`repeat: 1`, `ending: 4`) |
| fascinating-rhythm | 2 | 2 / 2 | `ii_V_arrival` | native |
| trouble-in-mind | 1 | 1 / 1 | `ii_V_arrival` | native |
| squeeze-me | 1 | 1 / 1 | `ii_V_arrival` | linéaire (`repeat: 2`, `ending: 4`) |

Total symbolique : 10 formules reliées sur 8 dates d'arrivée, toutes sur la base `declared_symbol_formula`. Six sources lisibles restent des abstentions explicites sans idiome positif (`executed_abstention_no_positive_idiom`, 0 formule reliée, aucune tonalité globale imposée) : west-end-blues, limehouse-blues, tin-roof-blues, see-see-rider, lady-be-good, black-and-blue. Six sources sont illisibles et abstiennent avec motif, sans réparation : sweet-georgia-brown, i-got-rhythm et dinah (`Invalid MusicXML MIDI declaration`) ; after-youve-gone, misbehavin et nobody-knows (XML mal formé). Ces abstentions ne prouvent ni présence ni absence de structure musicale.

### Lien littéral — Joplin écrit sans symboles (base régionale distincte)

Joplin n'a aucun symbole déclaré, donc aucune formule symbolique : le lien positif est littéral et régional, sur une base distincte jamais additionnée aux liens symboliques ni comptée comme vote indépendant. La synthèse `score_ticks` de Joplin donne 7 dates d'arrivée, 0 formule, 2 comparaisons régionales et 2 liens régionaux (`region_indices` non vides) dont le tick et le centre correspondent exactement à une entrée `destination_arrivals` : tick 506, centre pc5 mineur (référence pc8 majeur, continuation `single_target_then_reference_return`) ; tick 670, centre pc8 majeur (référence pc5 mineur, continuation `single_target_unresolved`). Les bases d'arrivée sont `hierarchy:literal_cadential_shape` (et `hierarchy:metric_projection` sur les dates non régionales) ; aucune tonalité globale n'est imposée — le candidat d'extrémité partagée pc8 majeur reste un candidat, assorti des limites du rapport.

### Relecture de la demande `harmonie-h28-synthese.json` (trois entrées sans arrivée)

La demande existante n'a pas été modifiée. Rejouée localement par le workflow commun (`REQUEST_NAME=harmonie-h28-synthese python analysis/validation/run.py`, même commit `1b2b8d51`), les sept cas terminent avec le code 0 et des rapports présents. Les compteurs MIDI confirment la première passe : HR-112 35 attaques, 0 date, 4 formules non reliées ; CM-212 132 attaques, 12 dates, 21/21 formules reliées, 3 comparaisons régionales (7 liens d'arrivée) ; CM-211 108 attaques, 5 dates dans les deux coordonnées MIDI et `score_ticks` (mêmes première/dernière dates 7680 et 47040, preuves non indépendantes), 12 formules MIDI reliées, voie écrite sans formule ni comparaison régionale qualifiée ; Händel 1303 attaques, 16 dates, 7 comparaisons (10 liens) ; Rameau 35, 360 attaques, 2 dates (5376 do majeur, 6720 sol mineur), 2 formules sans rapprochement exact, 1 comparaison. HR-112, AR-331 (146 attaques, 0/0/0) et Vinci, *Di rabbia, di sdegno* (648 attaques, 0/0/0) restent explicites comme entrées sans date d'arrivée corroborée selon ces mécanismes : il n'en est déduit aucune absence de structure musicale. Vinci demeure une aria italienne baroque, pas une tradition non baroque ; la tradition non baroque de clôture est établie par le jazz symbolique et le ragtime littéral ci-dessus, en coordonnées `score_ticks` séparées des dates MIDI.

Limites conservées dans chaque ligne : les portées d'arrivée sont de navigation et non une segmentation de phrases (`function = not_assigned`), les étendues sans preuve restent non assignées, les mêmes événements sources ne constituent pas une preuve indépendante, et les fenêtres blues éventuelles sont des squelettes candidats qui ne certifient aucun chorus. Aucune clé définitive n'est imposée.

## Clôture H28

H28 est clos dans son périmètre DOD : le mécanisme de synthèse multi-échelles est intégré, démontré sur les sept entrées MIDI natives, et un parcours positif sur œuvre écrite non baroque est désormais observé dans les journaux relus — lien symbolique jazz (`declared_symbol_formula`, 4 sources) et lien littéral Joplin (2 liens régionaux sur `destination_arrivals`), distincts et non confondus. La lacune nommée à 90 % est levée ; les limites ci-dessus et les trois abstentions HR-112, AR-331 et Vinci restent explicites. Limite de consignation nommée : aucun run GitHub h28 n'a été déclenché ni observé dans cette tâche (push interdit) ; la preuve citée est le rejouage local épinglé au commit `1b2b8d51` (sortie 0) adossé aux commits fusionnés `52a39d49` et `f298edeb`. H22 reste à 80 % selon PR #196 : aucune nouvelle preuve de couches autonomes dans cette itération, pas de promotion.
