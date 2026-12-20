# C03 — Consonance et dissonance contextuelles

## Contrat opérationnel
Le noyau `vertical_consonance.py` distingue intervalle chromatique, qualité écrite et contexte de basse; il conserve les événements, les phases contiguës et les changements de basse. Trois profils déclarés sont comparés, sans prétendre qu'un verdict est universel ou historiquement obligatoire :
- relatif à la basse : consonances parfaites/imparfaites; quarte contre basse dissonante; quarte supérieure soutenue si les deux intervalles avec la basse sont consonants, sinon non résolue;
- paire stricte : la quarte est dissonante, même entre voix supérieures, à titre de comparaison pédagogique;
- descriptif : vecteur de classes intervalliques, sans jugement consonance/dissonance (utile notamment pour les répertoires post-tonaux).

Les accords incomplets ne sont pas promus en voix certaines. Une rencontre continue conserve ses identités même si sa fonction change. Le noyau est exposé dans les parcours écrits de contrepoint et le détecteur MIDI. Les références pédagogiques incluent MUTH-202 et CP-350; aucune attribution stylistique n'est inférée du seul profil.

## Exécution réelle
[Run 48226994688](https://github.com/leye0/AnaMu/actions/runs/48226994688), job 148041083540, commit `fad110bab1875f6b3b74301f5fcae48efc1d2fcd`, terminé avec succès. Le parcours dédié `analysis/validation/c03_native.py` utilise les sources écrites épinglées du corpus et l'exemple MIDI CP-350 préexistant.

| Source | Événements | Trames | États de paire | Quartes soutenues / non résolues |
|---|---:|---:|---:|---:|
| Obrecht, Mille quingentis/Requiem | 1808 | 977 | 3705 | 185 / 53 |
| Josquin, Da pacem, Gloria | 1285 | 590 | 2769 | 178 / 42 |
| Josquin, De beata virgine, Sanctus | 1482 | 726 | 3679 | 132 / 59 |
| Bach BWV 846 | 733 | 381 | 1651 | 40 / 50 |
| Bach BWV 849 | 1326 | 705 | 3813 | 142 / 110 |
| CP-350, exemple MIDI pédagogique | 48 | 16 | 40 | 0 / 0 |
| Total | 6682 | 3395 | 15657 | 677 / 314 |

Le profil relatif à la basse produit 12003 consonances et 2663 dissonances, outre les 991 quartes supérieures soutenues ou non résolues. Le profil strict compte 3654 dissonances. 1257 rencontres de quarte, dont 6 avec changement de contexte de basse et 46 avec changement de statut. 83 différences entre catégories écrites et chromatiques; une trame indéterminée sur obstacle d'accord. Le profil descriptif ne prononce aucun verdict.

## Témoins musicaux inspectés
- Josquin, Da pacem, 122880–125760 : sol55–do60 (spine 2 ligne 190, spine 3 ligne 192). Au-dessus de do48, la quarte est soutenue pendant 1920 ticks. Lorsque la basse se retire, sol55 devient la note la plus grave : la même rencontre devient dissonante pendant 960 ticks.
- Obrecht, 71040–74880 : la57–ré62 au-dessus de ré50 puis mi52 puis fa53. La quarte reste supérieure mais son statut évolue (3360 ticks soutenus, 480 non résolus). C'est un changement de contexte harmonique, non une nouvelle attaque de la paire.
- Obrecht, 9600–11520, fa53–la57–ré62 : tierce et sixte avec la basse, quarte supérieure soutenue; le profil strict la rejette. À 3360–3840, mi52–do60–fa65 : fa contre mi forme une neuvième mineure; la quarte supérieure est non résolue.
- Bach BWV 846, 21840–21960, sol dièse56–fa65 : septième diminuée écrite contre sixte majeure chromatique; les deux catégories ne sont pas confondues.
- CP-350, 1920–2318, ré62–sol67–la69 : vecteur de classes [0,1,0,0,2,0]; le profil descriptif ne transforme pas ce matériau en faute de contrepoint. Le fichier est un exemple pédagogique, pas une œuvre de Ligeti.

Les nombres sont des états observés et non des événements musicaux statistiquement indépendants. Les conventions historiques particulières, la consonance psychoacoustique et la stylistique post-tonale spécifique restent des extensions distinctes. C03 est clos pour les profils explicitement déclarés, les rencontres écrites/chromatiques et le contexte de basse mobile; aucune généralisation à toutes les écoles n'est prétendue.
