# Même dominante, continuations contrastées

Exécution Python locale du nouveau noyau dominant_contrasts.py, blob 1fbc03864808e551ea2e728d9a21f1830e41a243. Base examinée 958a8e084da31e2af9237d377ab31bdade25c6f8 ; intégration sur main actualisé. Modules harmonic_paths.py (ea70f616ecb4034e3e7b306d47a1eb95ff266150), minor_context.py (944dd2ac8693532ba06831c018c5c12478c4d81d), tonal_relations.py (f99888075650a9aa9d9e760e38e0d439aebfa4eb) intégraux et vérifiés par git hash-object. Adaptateurs locaux des primitives jazz_voicings et tonal_context repris des rapports antérieurs, pas les modules entiers. Lecteur mido FIFO sur cinq MIDI intégraux vérifiés, notes piste/événement, JSON strict. Aucun parcours moteur complet, test de suite, CI ou génération.

| Entrée (docs/courses/berklee/) | Blob Git | Attaques | Ancrages | Arrivées | Dominante cible | Forme déceptive | Translation | Sans prochain ancrage |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| HR-212/dominante-resout-devie-ou-glisse.mid | 592bfb038863ab39d81b03fa150dd163644c4dd2 | 100 | 25 | 4 | 0 | 1 | 2 | 2 |
| HR-112/exemple.mid | d4f4ce1055ef66ef67c9257e08d7284de273464b | 35 | 7 | 3 | 0 | 0 | 0 | 0 |
| HR-114/exemple.mid | eeb3fdb800e61bf4d3512419db0eefe60c7a36b9 | 46 | 7 | 2 | 0 | 0 | 0 | 0 |
| HR-213/exemple.mid | 3d8f53e6a5205a34146cbeb06063894123bdc506 | 30 | 6 | 1 | 0 | 0 | 0 | 0 |
| HR-216/exemple.mid | 3355aaf3d7b24531202f8d05b1988cf91d254c84 | 45 | 9 | 2 | 4 | 0 | 0 | 0 |

256 attaques, 54 ancrages, 21 occurrences de dominante admissibles (12 arrivées, 4 nouvelles dominantes cibles, 1 forme déceptive, 2 translations, 2 sans prochaine observation dans l'horizon), un groupe de contraste exact. Comptes d'observations, non mesures de précision.

## HR-212 : le même sol7 et trois résultats

Les trois occurrences à 9600, 26880 et 44160 ont exactement les touches [43,50,59,65] et les mêmes quatre partitions singleton. À 11520, arrivée do majeur sans quinte [48,52,60,64], soutenue par sol7→do à 3840–5760 dans le même segment. Si monte à do, fa descend à mi. À 28800, la mineur [45,48,60,64], avec le même mouvement de sensible et septième, et une arrivée en do antérieure à 21120–23040 : forme déceptive majeure localement soutenue. À 46080, la bémol7 [44,51,60,66], translation uniforme +1, sans arrivée sur do; puis si bémol7 [46,53,62,68] par +2. Le si monte de nouveau d'un demi-ton au premier déplacement, mais le fa monte également, et l'ensemble change de fondamentale. Une montée de sensible seule n'établit pas la fonction. L'arrivée sol7→do à 38400–40320 appartient au même segment : ne pas déclarer la disparition de toute référence en do. Le sol7 terminal de la deuxième variante et le si bémol7 final restent sans prochaine observation dans l'horizon; ils ne sont pas des échecs. Les séparations entre variantes dépassent quatre noires; le soutien d'une variante ne se propage pas à l'autre. Pas de cadence ni de non-fonction certifiées.

HR-112 : les deux sol7→do maj7 sont des arrivées compatibles ; la7→ré m7 est aussi une destination enrichie. La lecture de voix est indisponible dans les partitions polyphoniques. HR-114 : deux la7→ré mineur. HR-213 : sol7→do maj7, mais la substitution altérée ré bémol7 avec classe relative 6 n'entre pas dans la source exacte de ce parcours (elle reste couverte par harmonic_paths et altered_dominant). HR-216 : quatre pas vers une dominante suivante et deux arrivées do maj7; le même déplacement de fondamentale par quarte ne devient pas une modulation systématique.

## Limites et suite

Coattaque de deux classes au moins, source de dominante exacte/sans quinte au grave, concordance des classes actives et de la classe de basse. Ancrages espacés au plus de quatre noires; les groupes intermédiaires et notes tenues peuvent empêcher une segmentation correcte. Preuves de référence avant/après à 32 noires au plus entre attaques sources dans le même segment. Les formes de destination déceptives sont des candidats, le mode étant soutenu séparément. Le déplacement uniforme exige les mêmes partitions singleton ; les mouvements d'ancrage ne prouvent pas l'adjacence de chaque note. Les collections incomplètes et altérées au-delà du contrat ne sont pas classées. Une seule famille positive de contraste sur ces études, pas de généralisation à l'harmonie non fonctionnelle.

Blues (H25) : le syllabus HR-112, le cours ISKB-211 et les notices McGill MUJZ 225/226 (docs/raw-batches/2026-11-11-mcgill-22-jazz-neighbor-courses.md) nomment le sujet. Le MIDI HR-112 est un ii–V–I ; ISKB-211 décrit une boucle I–IV–V–I puis des septièmes, pas une grille de blues. Aucun témoin positif de grille blues vérifié ici. Le catalogue pop n'établit pas l'accès aux MIDI privés ; ne pas utiliser un exemple inventé ou requalifier ces progressions en blues. H25 reste à 20 %.
