# Note mélodique et accord-gamme : exécution sur cinq études

Base 7a427958d10fad23f2f2522e867296e8348aa571. Nouveau noyau melodic_harmony.py exécuté localement (blob 33c4c865c56f6f0bfcd41b120f9425d65cc73e90), avec adaptateurs locaux chord_candidates/QUALITIES/SCALES et diminished_relations du rapport précédent, pas les modules complets. Lecture mido FIFO, notes identifiées piste/événement. Filtrage des partitions monophoniques équivalent sur ces fichiers au contrat monophonic_source_lines. Aucun parcours analyse complet ni suite de tests ou génération. MIDI intégraux vérifiés par git hash-object; sorties JSON strictes totalisant 84524 octets.

| Fichier | Attaques du fichier | Notes cibles admissibles au départ | Notes couvertes | Fenêtres | Comparaisons note-lecture | Hypothèses de gamme non exhaustives |
|---|---:|---:|---:|---:|---:|---:|
| HR-215/exemple.mid | 46 | 22 | 14 | 6 | 32 | 0 |
| HR-114/exemple.mid | 46 | 23 | 15 | 7 | 15 | 8 |
| HR-213/exemple.mid | 30 | 6 | 6 | 6 | 6 | 0 |
| HR-112/exemple.mid | 35 | 7 | 0 | 0 | 0 | 0 |
| MUTH-251/diminue-ornement-ou-dominante.mid | 64 | 64 | 28 | 28 | 28 | 8 |

Chemins sous docs/courses/berklee ou docs/courses/mcgill. 221 attaques (des exemples déjà utilisés), 122 notes cibles, 63 couvertes, 47 fenêtres partition-fond, 81 comparaisons, 16 hypothèses de gamme qui ne couvrent pas toutes les notes admissibles. 23 abstentions pour changement du fond pendant le gate, 28 pour moins de trois classes au fond, 8 pour absence de lecture. Deux fenêtres à lectures multiples. Les comptes de gammes sont par lecture, pas des collections uniques ni des erreurs.

HR-215 : canal 2, ticks 1920–3744 et 7680–9504, fond [35,59,62,65,68]. Si-ré-fa (71,74,77) admissibles: appartiennent au noyau sous les quatre lectures diminuées; deux collections octatoniques par lecture, conservées avec classes effectives. Sur do maj7 à 3840–5664, mi-ré-do (76,74,72) : noyau, extension modélisée, noyau. Ionien et lydien couvrent les trois notes; aucun choix unique. La quatrième note n'est pas intégrée si son gate dépasse la fenêtre. Sur la seconde arrivée en do maj7 à 9600–11424, sol-mi-do: noyau. La note réelle, même si hors modèle, n'est pas une faute.

HR-114 : fond la7 [45,57,61,64,67] à 3840–5664; la-si bémol-la (69,70,69). Mixolydien, lydien dominant et octatonique demi-ton-ton couvrent le fond; seul octatonique demi-ton-ton couvre aussi ces trois notes admissibles parmi ces hypothèses. La classe relative 1 est une extension modélisée du dominant7 (b9 sous une graphie appropriée), pas une prescription de gamme. Sur ré mineur à 0–1824, la-sol-fa: sol est hors du modèle triadique mais cinq collections couvrent toutes les notes admissibles. Une note extérieure à la triade ne suffit pas à démontrer une dissonance à résoudre. A 7680–9504 sur si bémol majeur, si bémol-la-sol: la et sol hors noyau, ionien et lydien encore compatibles.

HR-112 : sept cibles monophoniques, mais toutes dépassent le gate de l'accompagnement; abstention volontaire. Ne pas rallonger artificiellement les accords. MUTH-251 : les partitions peuvent être successivement retirées du fond, sans présumer d'une mélodie. Le modèle indique explicitement la position de chaque cible par rapport à la basse du fond; une basse retirée peut modifier la lecture d'ensemble.

La stabilité est établie en notes écrites, non en résonance acoustique. Pas de choix automatique d'échelle, d'identification d'ornements, d'induction de genre ou de verdict esthétique; le vocabulaire de qualité et de collection reste limité. Les comptes ne constituent pas des mesures de généralisation. La même description des rôles sera disponible pour comparer une ligne candidate à un accompagnement, sans moteur de composition de production.
