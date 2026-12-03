# H07 — trajectoires de résolution et basses doublées, 2 décembre 2026

## Matière et portée

[CM-211, Trois sixtes et quartes, trois fonctions](../../docs/courses/berklee/CM-211.md#trois-sixtes-et-quartes-trois-fonctions--17-novembre-2026) et [Q3, conduite des voix](../../docs/courses/berklee/CM-211.md) demandent de distinguer le chiffrage, le mouvement 4→3/6→5, la basse et la fonction. Le [rapport H07 précédent](six-four-inventory-execution.md) identifiait deux lacunes concrètes chez Rameau : basse doublée et résolution non simultanée supposée. L'analyse des événements révèle qu'il s'agit en réalité de deux problèmes distincts.

Le noyau commun `six_four_resolution.py` (blob `1a49f91b15b6a602f1798f3b51f529167d8e3d06`) suit les lignes sources explicites depuis la dernière tranche littérale de la figure. Au moins une ligne grave d'origine doit rester à la même hauteur enregistrée; plusieurs lignes graves sont possibles. Les identités d'événement séparent tenue et réattaque. Chaque quarte/sixte garde une histoire datée : maintien, descente attendue, autre départ. Une arrivée simultanée ou décalée est compatible si les lignes ont rejoint leurs cibles sans excursion préalable et y restent jusqu'à la collection d'arrivée exacte. Le parcours ne franchit ni silence, ni changement de grave, ni disparition des lignes requises, et s'arrête à huit tranches suivantes au maximum (borne de recherche, non règle de style).

L'inventaire existant expose cette trajectoire et étend son évidence à toutes les tranches utilisées. Il enrichit une lecture cadentielle existante sans la dupliquer, ou émet une lecture conditionnelle si aucune lecture adjacente n'existe et que la trajectoire aboutit. Il conserve les autres lectures, notamment la broderie de pédale. Une résolution intervallique est une relation réutilisable pour évaluer une réalisation proposée; elle n'établit pas de cadence ni d'intention.

## Exécution musicale effective

Trois MIDI existants, 292 attaques, 82 tranches actives, huit figures. Les blobs de ces trois entrées et de deux contre-comparateurs supplémentaires ont été décodés et leurs SHA Git recalculés dans l'adaptateur JavaScript. Le MIDI a été parcouru avec appariement des attaques/relâchements par piste, canal et touche, puis les tranches réelles ont été transférées sous forme compacte avec identités d'événement au terminal Python. Le module Python exact, SHA Git identique au blob publié, a été exécuté sur les 82 tranches des trois entrées positives; sorties sérialisées en JSON. Les deux autres entrées (46 attaques, 13 tranches) ont été décodées, sans figure exacte, et n'ont pas été exécutées dans Python. Il ne s'agit pas d'une exécution de la CLI, ni de l'inventaire intégré complet. Aucun morceau créé, aucune suite de tests.

| Entrée | SHA Git | Attaques / tranches | Figures | Résolutions compatibles |
|---|---|---:|---:|---:|
| CM-211, six-quartes-trois-fonctions.mid | 903eba91fc5867c8d6389a128cdbb040e8fef521 | 108/27 | 3 | 2 |
| MTE-1221, meme-touche-fa-diese-sol-bemol.mid | 17700a57c7d95f4dfb825c63042113fa8970d928 | 64/16 | 1 | 1 |
| Rameau, Les Fêtes de Ramire, item 12, score.mid | f2e1ecd1b2af828c370d0605599b43c764daa9f6 | 120/39 | 4 | 2 |

### Examen des huit figures

| Figure (ticks) | Événements et résultat |
|---|---|
| CM-211 11520–12480 | sol grave réattaqué, do→si et mi→ré à 12480. Résolution simultanée compatible. |
| CM-211 29760–30720 | ré→mi au grave; pas de trajectoire à basse constante. La lecture de passage existante demeure. |
| CM-211 47040–48000 | do réattaqué, fa→mi et la→sol à 48000. Même géométrie de résolution, mais retour de voisinage attesté par la variante C; ne pas conclure à une dominante. |
| MTE-1221 9600–11520 | sol grave réattaqué, do→si et mi♭→ré à 11520; résolution simultanée après Ger+6, contexte mineur. |
| Rameau 0–384 | la grave réattaqué à 384, fa♯→mi et ré→do♯ (deux lignes). Résolution simultanée. |
| Rameau 1536–1728 | grave change; abstention pour la route à basse constante. |
| Rameau 4608–4992 | la réattaqué à 4992 puis tenu jusqu'à 5184. Deux ré descendent vers do♯ à 4992. Fa♯ monte vers sol puis revient vers fa♯ à 5088; la basse change à 5184, avant une éventuelle sixte→quinte. **Trajectoire interrompue**, non résolution décalée confirmée. |
| Rameau 6144–6336 | deux lignes graves sur la (pistes 5 et 7), mêmes événements avant/après 6336; fa♯→mi et ré→do♯ à 6336. **Résolution simultanée soutenue par des lignes**, même avec grave doublé; la continuation de la phrase ne certifie pas une cadence. |

Cinq destinations compatibles, toutes simultanées; une trajectoire partielle documentée; deux abstentions à basse mobile. La nouvelle preuve de 6336 n'est pas une occurrence indépendante du candidat géométrique déjà observé. Les sous-périmètres descriptifs de basse doublée/identités et de résolution simultanée locale disposent maintenant de témoins contrastés et de contre-cas. Aucun témoin positif de résolution décalée stricte ni d'arpégiation exacte dans ce lot. L'excursion de Rameau ne doit pas être promue pour compenser cette absence. La graphie native et la validation du parcours complet restent ouvertes; H07 conserve son palier 80 %. Le terminal ne résout pas GitHub; les entrées ont été obtenues par le connecteur.
