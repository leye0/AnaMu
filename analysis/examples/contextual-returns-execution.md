# Retours harmoniques, fragments linéaires et axes de culmination

Le CLI complète sa lecture localisée avec les attaques harmoniques d'une
même partition source, leurs cycles exacts et leurs retours. Il conserve les
barrières inconnues et les lectures concurrentes ; il ne transforme pas des
notes successives en un accord simultané. Les fins de cycles sont des dates
de grille prédites, accompagnées des dernières attaques et relâchements réels.

## Matière académique mobilisée

Les Q1/Q2 de [MUCO-242](../../docs/courses/mcgill/MUCO-242.md) proposent de
croiser récurrences, harmonie, texture et registre, tout en séparant thème et
fonction formelle. La Q2 de [CM-103](../../docs/courses/berklee/CM-103.md)
demande de comparer les axes de densité, registre et dynamique plutôt que de
les confondre. L'application AnaMu de
[MHIS-322](../../docs/courses/berklee/MHIS-322.md) propose l'examen de la forme
couplet/refrain et des entrées instrumentales. Ces propositions des fiches
ne sont pas des syllabi détaillés attestés ; les critères opérationnels
implémentés ici sont explicitement des hypothèses AnaMu.

Le noyau commun réemploie `anamu.sonority` pour les accords et
`anamu.tonal.function.read_chord_all` pour les lectures conditionnelles.
La relation de cycles, les contours d'attaques et la comparaison des axes
acceptent aussi une réalisation proposée : aucune règle musicale distincte
n'est créée pour la composition. Cette livraison n'est pas un générateur.

## a19 : trois blocs apparentés

La piste 5 / canal 5 (canaux présentés dès 1) fournit trois blocs de huit
cycles **Sol majeur – Ré majeur – La majeur – Fa♯ mineur** :

- 70,927901–109,715741 s ;
- 148,503581–187,291421 s ;
- 236,988341–275,776181 s.

Le cycle dure huit noires écrites, avec un changement d'accord toutes les
deux noires. Les mêmes racines apparaissent aux mêmes dates dans les quintes
sans tierce de la piste 6 / canal 6. Des cellules linéaires identiques
réapparaissent aussi sur des partitions sources distinctes. Le CLI peut
ainsi proposer des sections récurrentes et une hypothèse de refrain, avec
les alternatives section instrumentale et couplet récurrent. Il ne certifie
pas le chant, la hiérarchie formelle ou les mesures de l'audio Gemini.

Gemini annonce G–D–A–Bm comme grille certaine des refrains. Les attaques
répétées de la piste 5 contiennent F♯–A–C♯ au quatrième accord : le moteur
retient ce Fa♯ mineur. Deux lectures entièrement diatoniques restent
possibles pour cette boucle : **IV–I–V–iii en Ré majeur** et
**♭VI–♭III–♭VII–v en Si mineur naturel**. La convention de chiffres du noyau
exprime les altérations par rapport à la référence majeure. La compatibilité
ne suffit pas à élire une tonique ou à démontrer une cadence.

La piste 3 / canal 3 n'est plus perdue comme matériau descriptif :
**417 attaques à hauteur unique en sept fragments**, séparées par
**36 attaques polyphoniques**. Aucun sommet d'accord n'est choisi comme voix,
et ces trajectoires d'attaques ne deviennent pas des phrases perceptives ni
des voix monophoniques tenues. Le lecteur strict des familles motiviques
conserve son propre contrat : il n'est pas prétendu qu'il récupère ces fragments.

Au dernier retour, la piste 2 / canal 2 monte son plafond de deux demi-tons,
mais comporte une attaque de moins que dans le premier bloc. La piste 3
ajoute deux attaques sans changer son plafond. Plusieurs autres couches
gardent densité et registre identiques. Après 275,776181 s, les nouvelles
attaques ne subsistent que sur la piste 3 / canal 3. Ce faisceau rend possible
une description de retour varié puis de fin dépouillée ; il ne justifie pas
un score global de volume ou l'affirmation automatique « climax maximal ».

## Portée et validation

Sur a07, le lecteur retrouve trois blocs de quatre cycles Ré–Mi aux mêmes
vitesses harmoniques (117,922959–147,461391 s,
191,769039–221,307471 s et 250,845903–280,384335 s), puis trois cycles plus
courts à 308,307384–319,384296 s. Le premier critère exigeait deux partitions
harmoniques synchronisées et ne proposait donc aucune fonction pour a07.
Ce défaut est corrigé avant livraison : **une seule couche harmonique
suffit si des cellules linéaires indépendantes reviennent et si les axes de
contexte changent**. Une deuxième couche harmonique devient un témoignage
supplémentaire, non une condition obligatoire.

Sur a07, trois cellules distinctes de la piste 2 / canal 3 reviennent entre
les deux premiers blocs ; la piste 3 / canal 5 présente aussi des cellules
communes entre le premier bloc et chacun des deux retours. Le dernier bloc
ne présente aucune cellule exacte commune sur la piste 2 : cette différence
est conservée. Sa borne grave y monte de neuf demi-tons sans déplacement de
la borne aiguë. L'hypothèse de refrain conserve les alternatives de section
instrumentale et de couplet ; aucune ligne n'est déclarée chantée.

La région suivant le troisième bloc s'arrête au prochain bloc harmonique,
à 308,307384 s. Elle n'est pas nommée automatiquement outro : le morceau
continue avec des cycles plus rapides. Ce contrôle évite de transformer
« dernière occurrence à cette vitesse » en « dernier retour du morceau ».

Les premières exécutions complètes, avant correction du critère sur a07 :

| Entrée, format lecture | Temps mural | Pic RAM, octets | JSON, octets |
|---|---:|---:|---:|
| a19 | 109,5178 s | 1 267 613 696 | 3 537 899 |
| a07 | 93,5301 s | 948 240 384 | 2 590 580 |

Les commandes complètes, coûts, empreintes et résultats complémentaires a07
sont consignés dans [le relevé JSON](contextual-returns-execution.json).
Après correction, a07 est réexécuté par le CLI complet au format JSON
historique : **128,5543 s, 1 142 157 312 octets de RAM et 24 499 130 octets
de JSON**, sous les limites de 2 Gio et 25 Mio. L'hypothèse de section est
présente avec une seule couche harmonique et la région suivante s'arrête
bien avant la fin du morceau. Sur a19, le lecteur contextuel corrigé et le rendu sont
réexécutés sur le MIDI réel, sans relancer les détecteurs inchangés ; la
distinction avec le parcours complet précédent est conservée dans le relevé.
Aucune suite de tests créée ou exécutée. Les deux œuvres sont analysées
successivement, sous superviseur, avec les limites de production existantes.

Le format lecture et le rapport historique exposent la même structure
`musical_reading.piece_context`. Les références de notes, les alternatives
tonales et les axes par source sont disponibles sans analyser Gemini comme
vérité terrain. Les comparaisons régionales portent sur les attaques
pitched, sans batterie, et non sur l'occupation acoustique ou le volume.
Les reprises transposées ou aux dates approximatives, les couplets,
pré-refrains et ponts complets, la fonction des notes étrangères et le
jugement expressif restent à approfondir. La couverture de tous les sujets
Gemini et de tous les cours n'est pas revendiquée.
