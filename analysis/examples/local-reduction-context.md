# Réductions locales et retours harmoniques — MUTH-251 et CM-211

Exécution Python locale sur les MIDI originaux `docs/courses/mcgill/MUTH-251/diminue-ornement-ou-dominante.mid` (998 octets, 64 attaques, blob Git recalculé `8f41d6c7c4aed04d3ac0dcbb8084ada742d68752`) et `docs/courses/berklee/CM-211/six-quartes-trois-fonctions.mid` (1464 octets, 108 attaques, blob `903eba91fc5867c8d6389a128cdbb040e8fef521`). Lecture mido, appariement des touches et reconstruction locale des tranches avec identifiants de piste/événement; aucun marqueur utilisé. Les modules exécutés correspondent aux blobs `reduction_relations.py` `d0540d5041630029e51284959e1536f1105e91d8`, `voice_leading.py` `580ca1443f70dc4dfc92dd2bed265fedbd14338a`, `tonal_relations.py` `f99888075650a9aa9d9e760e38e0d439aebfa4eb`. Le lecteur local reproduit le contrat des tranches; ni la CLI complète ni le détecteur intégral n'ont été exécutés.

## MUTH-251 : deux fonctions de la même sonorité

Dans A (0–15360), la relation locale 1920–7680 retrouve exactement les lignes extérieures : basse 48–48–48, ténor 55–54–55, alto 64–63–64, soprano 67–69–67. Les trois mouvements de broderie et la stabilité de hauteur de basse sont explicites; les réattaques ne sont pas des tenues. La relation locale est incluse dans le retour plus large à do majeur par G7 au tick 13440, avec trois appuis précédents aux ticks 0,1920,5760. La sensible monte et la septième descend dans les lignes encodées.

Dans B (17280–32640), la même sonorité diminuée mène à sol et aucune relation locale de retour n'est produite. Le parcours plus large retrouve néanmoins do majeur au tick 30720 par G7, avec les deux appuis précédents aux ticks 17280,19200. La différence locale n'impose pas une différence de destination globale. Le calcul ne confirme pas à lui seul une prolongation de tonique.

## CM-211 : passages, broderies et arrivée fonctionnelle

Six relations locales sont produites (deux par variante), dont trois descriptions partielles autour de C–Dm/F–C/G ou C–Dm/F–C. Les trois autres :

| Fenêtre (ticks) | Relation de lignes | Lecture fonctionnelle conservée |
|---|---|---|
| 11520–15360 | Alto 60–59–60, soprano 64–62–64 ; basse 43–43–48 non réductible par le modèle | Arrivée G→C compatible, dominante à conserver |
| 28800–32640 | Basse 48–50–52, alto 60–59–60, ténor stable, soprano 64–67–67 conservé | Six-quatre de passage compatible |
| 46080–49920 | Basse et alto stables, ténor 55–57–55, soprano 64–65–64, retour exact | Six-quatre de pédale compatible, autre lecture cadentielle affaiblie selon le noyau de six-quatre |

L'exécution directe du noyau de six-quatre sur les mêmes tranches confirme les trois contextes aux ticks 11520,29760,47040. Trois retours harmoniques G7→C de la première partie commune sont également relevés (0–9600,17280–26880,34560–44160). Les fenêtres locales ultérieures n'y sont pas incluses; le mécanisme ne franchit pas artificiellement ces frontières.

Les graphes de relations conservent tous les identifiants d'événements; ni les notes longues ni les basses ne deviennent automatiquement structurelles. La réduction schenkerienne complète, la notation et la hiérarchie perceptive restent à établir. La même comparaison permet d'évaluer une élaboration proposée sans perdre ses appuis ni effacer une arrivée fonctionnelle. Aucun test, changement CI ou générateur de production.
