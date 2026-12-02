# Unités fonctionnelles candidates — 2 décembre 2026

## Matière et contrat

Les fiches MTE-12041/12042 et le relevé `docs/raw-batches/2026-11-11-udem-beaudet-tonal-analysis-primary-model.md` relient le cours à la méthode de Luce Beaudet. Lecture directe des pages [structure](https://bw.musique.umontreal.ca/nm/structure.htm), [USH](https://bw.musique.umontreal.ca/nm/ush.htm), [substitution](https://bw.musique.umontreal.ca/nm/substitution.htm), [interpolation](https://bw.musique.umontreal.ca/nm/interpolation.htm), [déviation](https://bw.musique.umontreal.ca/nm/deviation.htm) et [règles de découpage](https://bw.musique.umontreal.ca/nm/regle.htm). Le cycle de degrés et la distinction entre unité harmonique et phrase guident une première opération, non une reproduction complète de la théorie. Les substitutions et interpolations doivent être confrontées avant de retenir une lecture de saut; une formule récurrente et une unité ne sont pas synonymes.

Le noyau `functional_units.py`, blob recalculé et publié `49ab671f8ec9f9442ae6c3e8339f0f27a2753ff5`, réutilise les degrés, les collections, les arrivées et les préparations existants. Il conserve les degrés observés, les slots structurels alternatifs, les autres arrivées locales, les frontières candidates et les identifiants de notes; aucune note n'est supprimée par une réduction. Une arrivée de septième, une arrivée triadique contextualisée et une arrivée triadique chromatique dans une fenêtre étayée ont des niveaux de preuve distincts. Les coattaques et les classes/basses actives doivent concorder. Les limites de douze arêtes et quatre noires d'écart sont des horizons de recherche, non des mesures perceptives.

## Exécution sur les fichiers existants

Python/mido local, 324 attaques, 72 ancrages, 21 unités candidates, sérialisées en JSON. Les neuf blobs Git ont été recalculés et correspondent tous au dépôt. Le terminal ne peut toujours pas résoudre GitHub; pour l'exécution isolée, les extraits nécessaires des primitives existantes et la construction des ancrages ont été reproduits localement (sans enrichissement jazz). Noyau identique au fichier publié; CLI intégrale et compilation du référentiel non exécutées. Aucune suite de tests ni nouveau morceau.

| MIDI sous docs/courses/ | SHA vérifié | Attaques / ancrages / unités |
|---|---|---:|
| berklee/HR-114/exemple.mid | eeb3fdb800e61bf4d3512419db0eefe60c7a36b9 | 46 / 7 / 2 |
| udem/MTE-12042/exemple.mid | d9cfd98c3c532c0c672595f4e83b04bab724ce50 | 35 / 8 / 3 |
| berklee/CM-212/exemple.mid | b2101b340652b80c0295bfd536bc4f6dc66af07a | 15 / 5 / 2 |
| mcgill/MUTH-151/exemple.mid | 01d28b82458c73425e26d8c29ee2522f8824df67 | 26 / 6 / 2 |
| udem/MTE-12041/exemple.mid | 9d14c4030e03a5fbefa674efa85fa1491ff85845 | 34 / 8 / 2 |
| berklee/HR-112/exemple.mid | d4f4ce1055ef66ef67c9257e08d7284de273464b | 35 / 7 / 3 |
| udem/MTE-1220/exemple.mid | 01f38833456eb6364afbcf3d908c15592f76f586 | 17 / 4 / 1 |
| mcgill/MUTH-150/exemple.mid | 10b92adfd8f3dbf41b134e7ac860c9526e2f4627 | 16 / 4 / 1 |
| berklee/HR-212/dominante-resout-devie-ou-glisse.mid | 592bfb038863ab39d81b03fa150dd163644c4dd2 | 100 / 23 / 5 |

- MTE-12041 : 0–5760, I–IV–V7–I (IV pour II compatible, pas un saut arbitraire). 7680–13440 : I–vi–ii–V7, fin ouverte. Aucune unité en fa dans la première progression après correction du faux positif C→F.
- MTE-12042 : A7–Dm 1920–3840 est inclus dans C–A7–Dm–G7–C 0–7680, A7 pouvant occuper le slot VI; les événements et la destination locale en ré sont conservés. Puis C–Fm–G7–C 7680–13440, IV mineur emprunté compatible, sans nouvelle unité en fa.
- HR-114 : Dm–Gm–A7–Dm 0–5760, et Dm–B♭–A7–Dm 5760–11520. IV pour II dans le premier; dans le second, le saut VI→V est une lecture candidate, non le seul choix analytique.
- CM-212 : C–A♭–D–G–C 0–3840; arrivée triadique locale D–G dans une fenêtre en do étayée, A♭ peut soutenir une lecture napolitaine locale de sol ou un emprunt VI de do. D majeur peut occuper le slot II. Le noyau conserve l'alternative locale et ne décide pas d'une modulation.
- MUTH-151 : Cm–D♭/F–G7–Cm 0–5760, préparation napolitaine; D7–G ensuite, autre arrivée candidate en sol avec chevauchement de contexte. Le chemin local ne prouve pas une région indépendante.
- HR-112 : deux parcours vers C, dont le second 3840–11520 contient A7–Dm7. L'autre unité candidate de ré commence à 0, trop large pour être une segmentation certaine; elle conserve l'arrivée en do à l'intérieur. Ce chevauchement doit être départagé avec la forme.
- MTE-1220 et MUTH-150 : chacun une unité I–IV–V–I, aucun faux positif en fa.
- HR-212 comparatif : 23040–28800, arrivée détournée G7→Am avec tonique antérieure; 5760–9600, dominante ouverte au seuil de recherche (pas demi-cadence établie). Trois autres unités avec retour en do. G7–A♭7–B♭7 dans le dernier bloc n'est pas classé comme une suite d'unités tonales.

## Limites et suites

Une première version acceptait trop facilement les triades comme dominantes secondaires : le I–IV était lu comme V–I de IV. La restriction de contexte et l'exclusion des dominantes appliquées triadiques diatoniques ont supprimé ces faux positifs dans les exemples indiqués, au prix d'une couverture moindre. Les cas plagal et interpolations positives restent à valider, de même que les sauts sémantiques, enharmoniques et chromatiques, les fonctions pléonastiques plus complexes et les marches comportant plusieurs V. Aucune frontière de phrase, fonction unique, modulation, ni segmentation exhaustive n'est établie. Le prélude BWV 846 cité dans la source théorique n'a pas été analysé ici : pas de MIDI correspondant identifié dans le dépôt. Les relations de cycle et de slots pourront évaluer une future réalisation compositionnelle sans réimplémenter la théorie.
