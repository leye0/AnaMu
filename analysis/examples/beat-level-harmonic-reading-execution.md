# Niveaux de pulsation et réduction exposée — a07/a19

Suite de la lecture intégrée, exécutée le 22 décembre 2026 uniquement sur
les MIDI complets a07 et a19. Même commande `analyse-piece --midi-profile gm1
--format lecture --progress --profile-detectors`, mêmes plafonds de production
et un seul run lourd à la fois. Aucun autre MIDI et aucune suite de tests.

## Une connaissance académique auparavant mal mobilisée

[CM-103, Q1](../../docs/courses/berklee/CM-103.md) distingue métrique notée,
périodicité des attaques et pulsation perçue. Le CLI cherchait le backbeat
sur la seule noire écrite. La même relation `backbeat_candidates` est
désormais évaluée sur une demi-noire, une noire et deux noires écrites,
dans des fenêtres de quatre temps candidats. Les quatre temps occupent
respectivement une demi-mesure, une mesure ou deux mesures écrites complètes
de 4/4. Les déclarations MIDI restent intactes.

Le soutien exige les positions exclusives de la caisse claire ou la
séparation stricte de ses propres commandes de vélocité, comme le mécanisme
existant. Pas de seuil de vélocité ajouté, de classement de genres ou de
tempo perçu choisi. Chaque hypothèse conserve les événements, la géométrie,
la conversion de temps et ses alternatives. Les compteurs ci-dessous portent
sur des fenêtres d'une même source de caisse claire, pas sur des mesures
perceptives ou des votes indépendants.

- **a07 :** 125 fenêtres-source sur 137 soutiennent les temps 2 et 4 au
  niveau d'une demi-noire écrite, soit environ **130 BPM**, alors que la noire
  écrite vaut environ 65 BPM. Exemples : 25,8–27,7 s, 27,7–29,5 s et
  29,5–31,4 s. Aucun soutien 2/4 aux niveaux d'une noire ou de deux noires.
  Le backbeat pop décrit par Gemini devient donc descriptible par le CLI.
- **a19 :** soutien dans 86 fenêtres-source sur 95 au niveau de la noire,
  soit environ **99 BPM** ; aucun soutien aux deux niveaux voisins. Le
  mécanisme ne double donc pas systématiquement le tempo. Les 122 BPM de
  Gemini ne sont pas établis par ces géométries symboliques.

## Harmonie : exposer ce qui existe, puis constater le manque

La lecture rend maintenant les fenêtres soutenues de la réduction métrique
existante, leurs collections nommées, leurs notes sources et les fenêtres
non départagées. Une collection accumulée reste distincte d'un accord
simultané. Les arrivées candidates de l'aperçu harmonique existant sont
également transportées, sans nouvelle inférence de tonalité.

- a07 : **27 fenêtres soutenues, 306 non départagées** ; aucune arrivée
  tonale candidate dans cet aperçu.
- a19 : **14 fenêtres soutenues, 483 non départagées** ; aucune arrivée
  tonale candidate dans cet aperçu.

Ces limites montrent un manque musical à traiter : les noms stricts de
collections ne reconstruisent pas encore un noyau harmonique accompagné
d'autres notes. Sur a07, l'inspection du passage de guitare au tick 13440
trouve fa♯–la–do♯ avec un si supplémentaire ; le noyau mineur est bien présent,
mais l'égalité stricte à une triade rejette l'ensemble. Au tick 18720,
mi–sol♯–si est présent avec fa♯ et la. Les opérateurs récupérés de
`anamu.sonority` savent déjà exposer noyau, complétude et notes non couvertes :
la suite doit les mobiliser sans baptiser automatiquement ces autres notes
« ornements » ni forcer la progression proposée par Gemini.

## Coût et optimisation exacte

| Entrée | Temps mural | Pic RAM, octets | Lecture JSON, octets |
|---|---:|---:|---:|
| a07 | 89,8965 s | 941 383 680 | 1 796 311 |
| a19 | 109,4858 s | 1 239 998 464 | 2 653 396 |

Les deux parcours complets réussissent sous le superviseur local, sans
enforcement noyau déclaré. L'ordre des dates est maintenant comparé via un
cache borné de petites géométries relatives ; les preuves reçoivent toujours
les dates et identifiants propres au passage. Les grilles plus denses gardent
le calcul initial et son plafond de cellules ; les structures mutables du
cache ne sont pas exposées.

Sur la mesure réelle d'a07 `[26880,30720[`, guitare piste 1/canal 0 et caisse
claire piste 4/canal 9/touche 38, les résultats complets avant/après sont
identiques : ancien calcul 0,000357 s, cache froid 0,000331 s, cache chaud
0,0000245 s. Ce gain local ne devient pas une annonce d'accélération globale :
les temps de CLI ci-dessus restent voisins de la livraison précédente.

Relevé : [beat-level-harmonic-reading-execution.json](beat-level-harmonic-reading-execution.json).
