# R04 — Clôture du relief encodé et de la hiérarchie métrique conditionnelle

3 décembre 2026 UTC. Ce rapport complète [R03](r03-grouping-closure.md), les [transitions de groupements](grouping-transitions-execution.md), la [hiérarchie métrique](metric-hierarchy-execution.md) et les [contrastes agogiques](temporal-expression-execution.md). Il ne clôt pas la perception des accents ni l'hypermètre.

## Sources et mécanisme

[OCMUS-105](../../docs/courses/berklee-online/OCMUS-105.md), leçons 2–5, 8–9, apprentissage 3, C-1 et C-4/C-6 ; [CM-320](../../docs/courses/berklee/CM-320.md), Q1, exemple 5/8 et six croches/deux reliefs ; [OPERC-160](../../docs/courses/berklee-online/OPERC-160.md), 5/4 avec relief neutre et jeux composés ; [COND-217](../../docs/courses/berklee/COND-217.md), « Avant ou après la même attaque » ; [OMPRD-386](../../docs/courses/berklee-online/OMPRD-386.md), apprentissages A/B et distinction linéarité/superposition. Les témoins du dépôt sont des comparateurs pédagogiques AnaMu, pas des devoirs universitaires attribués.

Le noyau `accent_evidence.py` évalue chaque coupe d'une hiérarchie proposée sur une grille explicite. Quatre axes indépendants : présence d'attaque, multiplicité simultanée, vélocité, durée de touche en ticks. Pour chaque axe, séparation stricte des plages = soutien ou opposition ; plages chevauchantes = non discriminantes ; égalité uniforme = neutre ; données manquantes = insuffisant. Les cases sans attaque ne valent pas zéro de vélocité ou de durée. Une couche de percussion ou une association attaque/relâchement non fiable ne soutient pas une hypothèse de durée. Une attaque hors grille fait abstenir cette couche de la comparaison exacte, avec son identité conservée. Les preuves à chaque seuil de la hiérarchie sont conservées, sans score pondéré ni comparaison directe de vélocités entre instruments. Une coupe peut recevoir simultanément soutien et opposition de la même ou de différentes couches. Une lecture métrique conventionnelle et une lecture soutenue par les événements restent distinctes.

Le détecteur existant `rhythmic_context` réutilise les lectures métriques et groupements déjà calculés pour produire `multiaxis_accent_context`. Pas de registre parallèle ; concepts existants `rhythm.metric_hierarchy`, `rhythm.metric_grouping_change`, `rhythm.local_spacing_contrast`. Les mêmes opérateurs peuvent évaluer des réalisations proposées sans imposer des accents ni générer de musique. Le relief par densité est ici la multiplicité d'attaque dans une source, et non une mesure de texture ou de sonie globale.

## Parcours musical réellement exécuté

Douze MIDI existants récupérés via GitHub (deux fichiers déjà récupérés lors des passes antérieures et réutilisés si présents), octets reconstruits et empreintes SHA-1 Git vérifiées ; lecture mido locale des attaques, relâchements FIFO, signatures et fenêtres complètes, identification piste/événement. Le module exécuté en Python est identique au blob publié `202fcba115c7009aff53ac96d60f80e421a033e2`. Adaptateur local reprenant les grilles à la croche, partitions de 2/3, niveaux conventionnels et tiers de groupement, GM1 pour les témoins GM. Les primitives amont sont reproduites localement, pas exécutées depuis un checkout natif ; la CLI et le détecteur complet n'ont pas été exécutés, ni les marqueurs textuels utilisés. Sérialisation JSON stricte. Aucun nouveau MIDI, test ou workflow.

| Entrée (dossier de cours) | Blob Git | Attaques | Fenêtres | Lectures |
|---|---|---:|---:|---:|
| OCMUS-105/clic-muet-et-contretemps-pratique.mid | eb91409a4b1d4d40f38a0db6b939e17a776916ba | 236 | 16 | 96 |
| CM-320/exemple.mid | 8d539666a74c9ac815237fbcd824612dd2c9d00c | 14 | 5 | 10 |
| CM-211/exemple.mid | 76cc32ea5c5752bb5c10b7fde83cab9879f45f6f | 16 | 2 | 11 |
| CM-221/exemple.mid | 7c0df1958e99a1fc888e1013e26c273e2545057f | 14 | 3 | 14 |
| COND-217/exemple.mid | 905eb3e373089286491ef4ebae3c117cf12e077f | 30 | 4 | 14 |
| OPERC-160/cinq-quatre-deux-hierarchies-et-neutre.mid | aeb07ba50dea003cdafd598b97386ee9b99831dd | 60 | 12 | 92 |
| MUCO-242/exemple.mid | d5fc583485675ca0bf23499b830d9782dbc78ce3 | 46 | 5 | 29 |
| MUSP-240/exemple.mid | 9f6ecc5e8df552e78315b31fe83c86779bc7f661 | 34 | 4 | 20 |
| MUTH-251/meme-accord-deux-resolutions.mid | c717fd5dc4f2abe32dbfca02cda3c769b2ec6aba | 58 | 8 | 36 |
| OCMUS-105/contre-rythme-3-2-trois-phases.mid | 4c7a516e6734ab3d1c4dd1e03fa18eca470ec608 | 60 | 12 | 24 |
| COND-217/rubato-tempo-voix.mid | 766df8092b023c905393e32c450cac7314d53fdc | 54 | 9 | 18 |
| OCMUS-105/six-croches-6-8-vers-3-4.mid | 872925146d2b66d7ccafed4e9cec37ba69fc2e77 | 48 | 8 | 16 |
| Total | | 670 | 88 | 380 |

183 profils source/mesure ; 800 coupes de hiérarchie au niveau des contextes (394 soutenues, 376 non départagées, 24 mixtes, 6 opposées). Douze évaluations couche/lecture hors grille abstiennent. Comptages des observations de cette passe, pas de phénomènes indépendants ni d'attaques nouvelles distinctes.

## Lecture musicale des résultats

- Six croches : quatre mesures 6/8 puis quatre 3/4, seuil des groupes (0,3) puis (0,2,4). Les huit lectures conventionnelles reçoivent un soutien de vélocité (105 contre 45) à ce seuil. Multiplicité et occupation neutres ; le seuil de la barre seule ne reçoit pas de preuve différentielle. Les alternatives non soutenues ne sont pas supprimées.
- Cinq noires 5/4 : au tick 0, relief des positions 0/6 de la grille à la croche (98 contre 42) ; au tick 9600, déplacement à 0/4. Au tick 19200, la tierce lecture neutre ne soutient plus ces reliefs stricts ; l'occupation des noires reste identifiable. La hiérarchie de la barre n'est pas déduite de deux accents de même intensité. Ces résultats complètent la comparaison native des transitions précédente.
- CM-320, 5/8 : au tick 0, le découpage [0,3] est exactement soutenu par les attaques de la mélodie (canal 0). Le seuil isolant la barre est soutenu par la vélocité 98 contre 90 dans cette même couche et par l'occupation de la basse (canal 1). La lecture concurrente [0,2] reçoit aussi un soutien de vélocité au premier seuil : absence d'une occupation au deuxième appui proposé ne suffit donc pas à prouver un groupement.
- CM-221 : dans la première mesure, pour la lecture [0,2,5], la couche mélodique oppose les durées de touche (480 ticks aux positions hautes contre 960 à une position basse). Les vélocités sont neutres. Le motif conserve sa propre organisation temporelle ; ne pas interpréter cette opposition comme une faute métrique.
- MUCO-242 : mesure débutant au tick 5760, lecture à quatre noires, couche supérieure : 82 contre 66 de vélocité et 216 contre 168 ticks de tenue au seuil des groupes. Les deux axes convergent sans que la densité (une attaque aux positions occupées) explique le relief. À rapprocher de la transformation motivique, sans imposer une fonction formelle.
- MUTH-251 : mesure débutant au tick 1920, hiérarchie 4/4 à trois seuils, au seuil séparant les deux demi-mesures des autres temps, multiplicité 2–4 contre 1. La vélocité chevauche les plages ; l'appui est documenté par la distribution de notes simultanées, non un changement de dynamique. Il reste une lecture harmonique et contrapuntique distincte.
- Clic muet et contretemps : à la première mesure, lecture [0,2,5] conditionnelle, au seuil des groupes les vélocités du kick soutiennent, celles de la caisse claire s'opposent (97 contre 103). À la mesure débutant au tick 7680, le clic GM75 occupe exclusivement les contretemps (0 aux positions hautes, 1 aux basses), ce qui s'oppose à la coupe conventionnelle des noires ; le charleston soutient la même coupe par vélocité. Les 24 coupes mixtes de ce témoin restent explicites. L'absence du clic dans les dernières mesures n'est pas une preuve négative.
- Flux 3:2 : la lecture ternaire et la lecture binaire restent distinctes ; quatre coupes opposées lors du décalage. Les huit évaluations hors grille dans ce témoin et quatre dans COND-217 (exemple et rubato) conservent les exclusions. Les 376 coupes indéterminées ne sont pas promues en lectures perceptives.

## Clôture opérationnelle et limites

R04.a–e : relief strict, hiérarchie conventionnelle versus alternatives, déplacement/perte/conservation, quatre axes de soutien et opposition, contextes inter-couches et seuils métriques démontrés dans le périmètre des mesures complètes /4 et /8 représentables à la croche, avec les exemples et preuves antérieurs de R03. R04 est clos pour ce périmètre. Les durées physiques sous tempo changeant, l'espacement local/agogique et la densité à d'autres échelles restent R17/R19/R21/R24 ; fonctions harmoniques R28, hypermètre R22, notation fine R05/R06/R31, perception acoustique et battue R02.c/f et R27. Pas de pondération perceptive, identification de geste, réduction structurelle globale ni optimisation multi-contrainte ; R32 reste la validation CLI complète. Un palier de clôture dans ce périmètre n'est pas une mesure de la totalité de la théorie des accents.
