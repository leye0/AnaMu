# C11 — Clausulae, bassizans et frontières plagales

## Matière et mécanisme

MUTH-202 (« La fin modale ne se réduit pas à V–I »), et Megan Kaes Long, [Reassessing the Plagal Cadence in Byrd and Morley](https://www.mtosmt.org/issues/mto.22.28.3/mto.22.28.3.long.php), Music Theory Online 28/3 (2022), §2.1–2.4, §4.2–4.5. La clausula régulière combine demi-ton ascendant et ton descendant, tandis que la clausula in mi inverse ces grandeurs. La basse peut conduire vers la cible commune ou, dans la formule mi, vers une quinte en dessous. Une descente de quarte de la basse peut participer à une clôture sans ces deux clausulae; la frontière et les voix maintenues restent nécessaires à l'interprétation.

modal_cadences.py réemploie les arrivées parfaites écrites et la vérification du pas écrit de C09. Il distingue les rôles ascendant/descendant candidats, les deux formules et les autres pas contraires. Le bassizans est une troisième ligne réellement la plus grave avant et après l'arrivée, contiguë, avec saut écrit de quarte ou quinte dans le sens approprié et destination compatible. La quinte de soutien n'est pas une seconde clausula. Les relations de basse plagale sans clausula mi associée sont conservées, y compris les cas où une autre clausula mi existe mais vise une destination incompatible.

Le contexte conserve les identités et mouvements des autres lignes, leurs tenues, les notes soutenant la cible, leurs relâchements et reprises. La frontière de section écrite exige que les notes d'arrivée se prolongent jusqu'à la frontière sans autre attaque intermédiaire; une arrivée terminale exige l'absence de toute attaque ultérieure. Une arrivée terminale peut aussi être une fin de section: ne pas additionner les deux. Le code compare la destination de basse à la dernière basse sonore (pas à une finalis supposée), et donne la distance temporelle de la précédente clausula régulière vers la même cible sans certifier un supplementum. La présence d'un saut plagal en cours de phrase n'est pas une cadence établie. Aucun mode, texte, ficta ou fonction historique n'est inventé. Les mêmes opérations sont réutilisables pour évaluer des réalisations.

## Exécution réelle

[Run C11 47351011705](https://github.com/leye0/AnaMu/actions/runs/47351011705), commit 17d77b89cea246474389e7ec919b34843669c0fc, job 145103132976. Dix partitions épinglées et empreintes vérifiées, identiques à [C10](suspension-chains-closure.md), dont quatre projections de notation explicites. Le parcours général [47350929833](https://github.com/leye0/AnaMu/actions/runs/47350929833) sur le checkout consolidé d62766f a également produit les cinq rapports demandés, code 0. Le dernier ajustement de C11 a été exécuté par le parcours dédié; le parcours général n'a pas été relancé après cet ajustement.

| Source | Dates | Régulières | In mi | Autres | Bassizans régulier / mi | Basse plagale | Fin de section |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Obrecht, Mille quingentis | 175 | 37 | 49 | 30 | 5 / 7 | 32 | 2 |
| Da pacem | 129 | 39 | 32 | 27 | 5 / 1 | 13 | 0 |
| De beata virgine | 136 | 40 | 18 | 46 | 9 / 1 | 25 | 4 |
| Busnoys, L'homme armé | 107 | 23 | 16 | 37 | 1 / 1 | 15 | 0 |
| Ave maris stella | 87 | 22 | 18 | 12 | 1 / 0 | 9 | 0 |
| Pange lingua (projection) | 116 | 22 | 8 | 26 | 1 / 1 | 27 | 1 |
| Sine nomine (projection) | 91 | 14 | 24 | 35 | 2 / 0 | 10 | 0 |
| L'homme armé super voces (projection) | 130 | 25 | 10 | 33 | 1 / 0 | 35 | 1 |
| Hercules (projection) | 88 | 10 | 21 | 19 | 0 / 2 | 15 | 2 |
| Bach BWV 846 | 53 | 9 | 7 | 6 | 1 / 0 | 4 | 0 |
| Total | 1112 | 241 | 203 | 271 | 26 / 13 | 185 | 10 |

12725 événements source; 715 formules de paire, dont 444 formules régulières ou mi; 39 associations bassizans, 185 mouvements de basse plagale (13 associés à mi, 172 sans association locale), dont 10 à frontière de section, incluant deux terminaux. Les 1112 dates sont l'union des dates de formules et sauts de basse pertinents; les catégories ne s'additionnent pas en nombre de cadences. 

## Témoins localisés

- Obrecht, 17280, lignes 35, 41–44 : parties 4 et 3 (+1, −2) vers la à l'octave; basse −7 vers la. Une voix s'interrompt ensuite, les autres poursuivent : la géométrie régulière n'est pas une fin globale.
- Obrecht, 92160, lignes 122, 129, 131, 135 : parties 3 et 2 (+2, −1) vers mi à l'octave, basse −5 vers la. Les deux destinations sont distinctes; ne pas renommer automatiquement cette relation IV–I.
- Obrecht, 385920, lignes 504–508 : basse −5 vers mi, deux mi maintenus en parties 2/4, relâchement commun 391680 à une section encodée. Pas de paire mi locale. Au tick 925440, lignes 1219, 1229–1231, même géométrie et deux mi maintenus jusqu'au terme 929280, sans reprise ultérieure. Candidat plagal terminal.
- De beata virgine, 368640, lignes 510, 531–533 : basse −5 vers do, do maintenus en parties 2/5, relâchements à la frontière 372480, clausula régulière précédente vers do à 353280. La dernière basse sonore de la partition est sol : la destination locale ne suffit pas à fixer le mode.
- De beata virgine, 568320, lignes 680, 693–696 : basse −5 vers do, paire mi vers mi, sans relation bassizans mi compatible. La formule supérieure et la destination plagale restent distinctes.
- Pange lingua, 629760, lignes 818, 823–826 : basse +7 vers mi, mi maintenu et autre mi attaqué, frontière 635520. La destination diffère de la dernière basse sonore ré.
- BWV 846, 16320, lignes 148–155 : +1/−2 vers do, basse +5 vers do, sans clôture de l'ensemble des voix. Géométrie compatible dans le répertoire baroque, non attribution historique.

## Suite

C11 progresse à 80 %. Il reste à confronter la fonction plagale aux exemples précis de Byrd/Morley, distinguer les suppléments postcadentiels des simples répétitions de cible, approfondir les relations de quinte de soutien avec C09 et lier les destinations locales à l'analyse modale de C12. Les frontières textuelles et l'interprétation historique de la finalis ne sont pas établies. Aucun corpus, cours, CI existante ni suite de tests modifié; parcours musical dédié autorisé.
