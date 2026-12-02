# Rapports polyphoniques et échange à l'octave — 2 décembre 2026

## Matière et mécanisme

MTE-1110 (contrepoint renversable et deuxième espèce), MTE-1111 (débits fleuris et
superposition de parties), OCOMP-250 (leçons 1–3 et 7) : les fiches distinguent
rapports de durée, dissonances, échange de parties et inversion mélodique.
MUTH-202 rappelle les limites de transfert stylistique et l'indépendance de
la cadence modale. Les examens UdeM attestent un niveau, non un barème complet.

Le noyau polyphonic_relations.py reprend BASS_CONSONANT et line_pairs du noyau
contrapuntal_relations. Les profils relatifs comptent les nouvelles attaques
dans une note porteuse complète, peu importe son registre; une troisième ligne
peut coexister, mais l'évaluation reste par paire. Une tenue franchissant une
frontière n'est pas une attaque. L'égalité de subdivision exige également
les relâchements alignés. L'échange abaisse le dessus de 12 demi-tons sur une
fenêtre contiguë où l'ordre des deux voix est strictement échangé; l'intervalle
nouveau vaut 12 moins l'écart original. Les mouvements sont recalculés à
l'aide du noyau commun. Il s'agit d'un modèle conditionnel, pas d'une
composition générée ni d'une inversion attestée dans l'œuvre.

## Parcours réellement exécuté

Exécution Python locale du module et des primitives communes recopiées,
lecture mido des quatre fichiers Git en base64 et vérification de leur
empreinte blob SHA-1. Adaptateur local minimal de tranches key-down (une
note par piste/canal), sans lecture des réponses textuelles. Ni CLI complète
ni compilation des connaissances exécutées: le clone Git n'est pas accessible
depuis le réseau du conteneur. Aucun test logiciel ou CI créé/exécuté.

- MTE-1110/exemple.mid, blob 8e07e4ac0b1c09bfa857c202b2a53c4d63e6b137 :
  12 attaques, 8 tranches. Sur les quatre notes graves de 960 ticks, deux
  attaques en moitiés égales. Classes successives 7/9, 7/9, 7/8, 7/3.
  L'échange conditionnel couvrant 0–3840 transforme les quatre quintes
  (ticks 0, 960, 1920, 2880) en quartes, les autres intervalles restant
  consonants selon la convention de paire. Le passage n'est donc pas
  automatiquement compatible après échange, malgré sa régularité 2:1.
- MTE-1111/exemple.mid, blob d87bd83cd05c5b3963313d1174e1a3e80f6540ef :
  13 attaques, 9 tranches. Sur les quatre appuis de 960 ticks : 1, 3, 2, 3
  attaques; seule la première subdivision est égale. Quatre tranches
  perdent la consonance (ticks 0, 960, 1920, 2880), deux la gagnent
  (2640, 3120 : quarte vers quinte). La variété des débits ne suffit
  donc pas à certifier une espèce ou une conformité de style fleuri.
- MUTH-202/exemple.mid, blob 1128eb97a814582c6f11a32a3bf3177fc32fad6f :
  16 attaques, 12 tranches. Quatre appuis successifs du dessus ont une
  attaque simultanée de l'autre ligne (1920–3840); écart signé -21,
  -17, -12, -5. Seul 3360–3840 permet l'échange strict à l'octave :
  la quarte devient quinte. Ni imitation intentionnelle ni style Renaissance
  n'en découlent. Les écarts composés et l'octave sont hors contrat.
- OCOMP-250/retard-appoggiature.mid, blob e6955a21c7dee51582470efc1f41e172a250270f :
  15 attaques, 8 tranches. Trois lignes sources, 30 profils orientés.
  Sur la basse 0–1920, deux attaques du dessus avec dernière tenue
  au-delà de la frontière; sur 1920–3840, le dessus entre déjà tenu
  puis effectue une seule nouvelle attaque. La voix intérieure a un
  rapport 1:1 sur ces deux appuis. Quatre fenêtres d'échange de paires,
  dont la basse/intérieur 0–7680 avec quatre tranches de perte (dont
  certaines répètent la même rencontre prolongée). Cette projection
  ne garantit pas la consonance avec la troisième voix.

## Portée

Les rapports locaux 1:1, 2:1 et 3:1 sont confrontés ici; un rapport 4:1
est calculable mais non démontré dans ces parcours. Les relations et
les preuves sont intégrées à contrapuntal_context et au rendu du rapport,
mais le parcours de bout en bout n'a pas été exécuté. Le noyau est utilisable
pour examiner une autre disposition sans écrire une seconde théorie.

À poursuivre : traitement des silences et voix implicites, espèces en
contexte métrique, quatre phases du retard Renaissance et clausulae, échange
réel de sujet/contresujet attesté en partition, disposition des trois voix
après échange, autres intervalles de renversement. Aucun pourcentage global.
