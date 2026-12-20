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

H28 à 90 % : le mécanisme de synthèse est intégré et démontré sur les comparateurs. La dernière lacune est un parcours de synthèse positif sur une œuvre écrite non baroque, et non une validation exhaustive. H22 déjà à 80 % selon PR #196 : aucune nouvelle preuve de couches autonomes dans cette itération, pas de promotion. Les contributions concurrentes sont conservées ; les deux exécutions précèdent la synchronisation finale.
