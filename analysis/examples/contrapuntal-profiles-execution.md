# Profils contrapuntiques : espèces, centres modaux et enveloppe polyphonique

## Matière et opération

CP-210 (Q3), OCOMP-250 (progression pédagogique), MUTH-202 (Q2),
CP-350 (Q3 et étude de Ligeti) : distinguer mouvement individuel, alignement,
rencontres, collection, centre possible et transformation de la texture.
Les opérations réutilisent line_pairs, clausula_geometry, BASS_CONSONANT,
pitch_classes et la collection majeure de tonal_context. Il ne s'agit pas
de trois nouveaux jeux de théorie indépendants.

- Une suite maximale de coattaques 1:1 garde les fins inégales, les silences
  et les intervalles signés. Les coattaques successives ne franchissent pas
  une attaque intermédiaire de l'une des lignes. La convention chromatique
  de paire ne certifie ni première espèce ni faute, faute de cantus déclaré,
  graphie et style. Les ambitus et les mouvements sont disponibles pour
  comparer d'autres réalisations.
- Toutes les rotations des collections diatoniques les mieux ajustées par
  attaques OU durée restent candidates; les notes hors collection sont
  localisées. Les fins de lignes et interruptions, approches conjointes,
  ambitus et durées sont séparés. Les rotations modernes ne reproduisent
  pas la classification historique authentique/plagale. Une interruption
  MIDI n'est pas une césure, ni une fin de ligne une finalis attestée.
- Aux dates d'attaque, les notes tenues et réattaquées sont distinguées.
  L'enveloppe de registre, les classes actives et les adjacences chromatiques
  sont suivies, avec les silences totaux entre échantillons. Un changement
  d'effectif ou de propriétaire de l'extrême n'est pas une convergence de
  deux lignes stables. La translation exacte de toutes les lignes est
  distinguée d'une enveloppe de largeur constante malgré les mouvements
  internes. Les cas monodiques et extrêmes non uniques restent indéterminés.
  Les sorties ne déclarent ni micropolyphonie ni liberté temporelle ni
  perception.

Le raccord utilise les lignes monophoniques explicites du moteur, indique
les lignes exclues, et bloque au-delà de 32 lignes ou 4096 notes éligibles.
Il ne remplace pas la mesure continue de densité de texture_relations.

## Exécution musicale

Les cinq MIDI préexistants ont été récupérés par le connecteur, décodés avec
mido, empreintes Git vérifiées, sans lecture des textes/ marqueurs du fichier.
Adaptateur local de lignes track/channel avec événements, dates d'attaque et
de relâchement, primitives minimales reprises des modules communs. Le module
exécuté et publié cp_profiles.py a pour blob
d29ef626320b56025742d9bed43f1c9abe5db10f. Les résultats JSON ont été sérialisés.
La CLI et le compilateur complets n'ont pas été exécutés; aucun test ni CI.

| MIDI (dans docs/courses) | Blob Git | Attaques | Séries 1:1 (min. 3) | Meilleure perte de collection (attaques) | Voix actives max. aux attaques |
| --- | --- | ---: | ---: | ---: | ---: |
| berklee/CP-210/exemple.mid | 55f54ca500c3b28ce9813bb41a83b3a24061d54b | 28 | 1 | 0 | 2 |
| berklee/CP-350/exemple.mid | 44963f3d1cfd84cec99b393028b1d1c67383dda8 | 48 | 3 | 16 | 3 |
| mcgill/MUTH-202/exemple.mid | 1128eb97a814582c6f11a32a3bf3177fc32fad6f | 16 | 1 | 0 | 2 |
| udem/MTE-1110/exemple.mid | 8e07e4ac0b1c09bfa857c202b2a53c4d63e6b137 | 12 | 0 | 0 | 2 |
| udem/MTE-1111/exemple.mid | d87bd83cd05c5b3963313d1174e1a3e80f6540ef | 13 | 0 | 0 | 2 |

117 attaques sur cinq fichiers, cinq séries candidates (comparaisons par
paire, non cinq exercices de première espèce). CP-210, ticks 1920–7603 :
12 coattaques, aucune fin strictement synchrone (5 ticks de différence),
11 mouvements contraires, 5 consonances dans la convention chromatique,
croisement local et ni début ni fin parfaits. Le passage imitatif 1:1
n'est donc pas à déclarer conforme à une première espèce. MUTH-202,
ticks 1920–3840 : 4 coattaques et 4 fins synchrones, 2 consonances
relatives, intervalles signés -21, -17, -12, -5. MTE-1110, étude à
deuxième espèce, et MTE-1111, débit fleuri, ne sont pas promues à des
séries 1:1. Il manque un véritable cantus firmus et une étude complète
explicitement désignée de première espèce.

MUTH-202 : classes ré, mi, fa, la, si (2,4,5,9,11). Une seule collection
diatonique compatible sans perte (base do); les sept rotations subsistent.
Les deux lignes débutent et finissent sur ré, ambitus 62–71 et 50–59,
fins aux ticks 3840 et 5760, approches descendantes de trois demi-tons
(non conjointes). Le centre ré dorien reçoit les deux fins, les autres
rotations aucune. C'est un résultat sur une étude modale pédagogique,
pas une preuve de Renaissance, de cadence clausulaire ou de ficta.
Le témoin CP-210 a la même collection de référence sans perte mais ses
fins soutiennent deux rotations différentes (do et mi). MTE-1110 :
fins ré et fa. MTE-1111 : fins do et mi. CP-350 emploie les douze
classes chromatiques; même la meilleure collection diatonique laisse
16 attaques et 6368 ticks de notes hors collection, sur 48 attaques
et 19104 ticks de notes. Aucune sélection modale automatique.

CP-350 : 20 dates d'attaque; effectif échantillonné 1→2→3→2→1,
entrées aux ticks 960 et 1920, sorties constatées aux échantillons
7680 et 8640. Les 12 coattaques des voix 0 et 2 restent à cinq demi-tons
d'écart, mais les autres paires changent (0/1 : 1,4,7,4 répétés).
De 960 à 1440, divergence des deux extrêmes stables (-2,+1)
et élargissement de 1 à 4 demi-tons. De 2400 à 2880, trois voix,
les extrêmes avancent de +3, l'intérieur demeure; ambitus constant
de 5, non translation de tout l'agrégat. De 2880 à 3360, extrêmes -2,
intérieur +1, toujours 5 demi-tons. Six transitions à largeur constante
et mouvements différents, quatre changements d'effectif. Les 82 ticks
de silence commun entre attaques rappellent que ce sont des trajectoires
échantillonnées de réalisations, pas une fusion sonore continue.
Le modèle ne prouve ni Ligeti ni Lutosławski : aucun score authentique
de ces œuvres ni audio n'est utilisé. À MUTH-202, les extrêmes convergent
de 21 à 17, 12 puis 5 demi-tons en trois mouvements contraires sans
silence total, avant sortie de la première voix. À MTE-1110, les variations
d'ambitus proviennent d'autres mouvements; quatre compressions et trois
expansions, aucune convergence opposée.

## Limites et réemploi

Ces relations sont des critères communs pour comparer une réalisation,
un cantus fourni ultérieurement, une collection avec centre explicite
ou une transformation de texture. Les résultats ne certifient pas le
style ni la qualité compositionnelle. Prochain lot : cantus désigné,
partition historique avec finales et ambitus, corpus moderne contrasté
et indépendance temporelle explicite. Aucun corpus modifié, aucune
génération de production.
