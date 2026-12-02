# Contrepoint modal : trajectoires et articulations — 2 décembre 2026

## Matière et portée
MUTH-202, Q3 et section « Quatre phases d'un retard Renaissance » ; MUTH-204,
Q3 et « Retenir une note n'est pas la réattaquer ». Les fiches distinguent
préparation, dissonance, résolution, perfection et articulations collectives,
et présentent les clausulae comme relations entre voix plutôt que V–I.
Le noyau utilise les conventions chromatiques existantes; le statut d'une
quarte entre parties supérieures, la graphie, le tactus, la finalis et le
style ne sont pas décidés. Une seule note peut produire plusieurs relations;
elles ne représentent pas plusieurs notes retardées indépendantes.

Les changements de tierce voix n'interrompent pas un état de paire si les
identités de notes restent identiques. Une lacune de couverture ou une
ambiguïté de source interrompt la trajectoire. La direction de résolution et
le mouvement de la partenaire sont conservés; une partenaire mobile ne
prouve pas un retard strict. La perfection distincte est recherchée dans
l'état suivant uniquement si la géométrie de clausule est compatible.
Les articulations réutilisent monophonic_source_lines; les lacunes sont des
durées key-up et non des respirations ou limites de phrases.

## Exécution locale réelle
Module Python exécuté, blob Git local 963d2073c05660608ae99c50655c80a44321cd83.
Six fichiers MIDI originaux récupérés par connecteur, empreintes blobs SHA-1
vérifiées, lecture mido et adaptateur key-down local conservant identités et
durées. Les deux primitives importées BASS_CONSONANT et step ont été
recopiées à l'identique. Ni CLI complète ni compilateur de concepts exécutés:
le clone Git est indisponible (résolution DNS). Aucune suite de tests, CI,
nouvel exemple ou morceau généré.

- OCOMP-250/retard-appoggiature.mid (e6955a21c7dee51582470efc1f41e172a250270f):
  15 attaques, 8 tranches. Deux relations du même patient MIDI 65 tenu
  (ticks 480–2400), contre basse 53→48 et intérieur 57→55. Préparation,
  dissonance et résolution aux ticks 480, 1920, 2400; intervalles 12→17→16
  et 8→10→9 demi-tons. Patient −1, partenaires immobiles à la résolution.
  Pas de quatrième phase attestée. L'appoggiature ne remplit pas la condition
  d'identité d'événement. Trois fins de lignes au tick 7680.
- MTE-1111/exemple.mid (d87bd83cd05c5b3963313d1174e1a3e80f6540ef):
  13 attaques, 9 tranches. 1200–2640, patient grave 62 maintenu contre
  71→72, résolution à 1920 vers 64 contre 71. Intervalles 9→10→7, patient
  +2, partenaire −1. Relation tenue et résolue, mais pas retard strict.
- MUTH-150/exemple.mid (10b92adfd8f3dbf41b134e7ac860c9526e2f4627):
  16 attaques, 4 tranches. Arrivée au tick 3840, deux parties
  69→67 et 53→55 : tierce composée 16→octave 12, cible sol,
  deux tons contraires et non demi-ton ascendant/ton descendant.
  Deux autres parties attaquent aussi. Géométrie compatible, pas clausula vera
  établie; aucune clôture globale déduite.
- MUTH-202/exemple.mid (1128eb97a814582c6f11a32a3bf3177fc32fad6f):
  16 attaques, 12 tranches. Aucun retard ou arrivée parfaite retenu.
  À 3840, la première ligne termine tandis que l'autre attaque encore.
  L'imitation modale du témoin ne démontre pas une cadence Renaissance.
- MUTH-204/exemple.mid (bc48d7b04d6e19dbc0094af6408958e29b864962):
  32 attaques, 35 tranches (silences inclus), aucune trajectoire retenue.
  19 frontières d'articulation, 16 avec autre ligne tenue et 3 avec toutes
  lignes éligibles inactives. Par exemple au tick 413 la première voix
  s'interrompt 67 ticks pendant une tenue de basse; aucune fin de phrase
  n'en découle. Les petites lacunes limitent la route de trajectoire continue.
- MTE-1110/exemple.mid (8e07e4ac0b1c09bfa857c202b2a53c4d63e6b137):
  12 attaques, 8 tranches, aucune trajectoire retenue; fin conjointe à 3840.

## Bilan
Trois relations de dissonance tenue, une arrivée parfaite géométrique et
24 frontières de touches sur les six études pédagogiques. Aucun parcours
positif complet à quatre phases, ni clausula vera historiquement attestée.
Ne pas assimiler la disponibilité de cette route à une validation sur une
œuvre Renaissance. Priorité suivante : partition Renaissance appropriée,
retards ornés, chaînes de suspensions, métrique contrapuntique et lectures
plagales. Le noyau est réutilisable pour évaluer des réalisations proposées
sans moteur de composition ni théorie parallèle.
