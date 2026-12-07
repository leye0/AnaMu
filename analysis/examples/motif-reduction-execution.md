# M09 — Charpentes concurrentes, géométrie et contexte réel

Noyau `motif_reduction.py`, blob exécuté `d2ff47c1cc2e4e59f39194c5e9604006429cd6ce`. Complète la [figuration à appuis conservés](anchor-preserving-figuration.md) et les [variantes écrites BWV 848](notated-endpoint-variants.md). MUTH-528 (surface et niveaux de structure), MUTH-150 (embellissement local), MUTH-251 (diminuer pour orner ou préparer), MUTH-304 (réécritures aux extrémités du sujet). Réutilisation des primitives de D02 `step`, `stepwise_ornament_role`, `BASS_CONSONANT` et `grid_position`.

## Contrat

Chaque attaque est un nœud ordonné, toutes les arêtes adjacentes sont implicites : elles gardent intégralement la surface. Une arête i→j, j>i+1, peut ignorer les attaques intérieures seulement si tout le parcours original explique une broderie d'un pas qui revient exactement à la hauteur initiale, un passage monotone de pas chromatiques de 1–2 demi-tons, ou une suite de réattaques de même hauteur. Maximum quatre attaques intérieures par défaut. L'axe écrit exige de plus un pas générique signé de même orientation (ou répétition écrite pour une réattaque). Aucun saut de réduction ne traverse un silence de plus du quart de son IOI local par défaut. Les silences demeurent dans la surface, pas de lien inventé entre runs.

Tous les chemins du premier au dernier nœud représentent les charpentes possibles dans ce contrat. Le nombre de chemins est exact, stocké comme chaîne décimale. L'ensemble des nœuds appartenant à tous les chemins se calcule par produit des nombres de chemins entrants et sortants ; ce ne sont pas des appuis structurels musicologiquement obligatoires. Longueur minimale et maximale indépendantes de la pertinence musicale ; le chemin sans réduction est toujours possible. Aucune note supprimée du document source. Pas de réduction récursive, de restitution de notes non jouées ni d'inférence de dates dans la charpente réduite. La structure du graphe permet une énumération ultérieure sans matérialiser des millions de chemins.

Chaque nœud porte dates, gate, hauteur, graphie, grille métrique encodée (mesure/temps/subdivision), autres événements actifs et intervalles signés sur toute la durée de la note ; le contexte d'une note seule est distinct d'une dissonance. La consonance selon le modèle conventionnel D02 est évaluée seulement strictement au-dessus de la basse effective ; pas de classement de l'unisson comme dissonance, ni de fonction harmonique déduite. Le rang métrique est une observation (2 début de mesure, 1 temps, 0 subdivision) et non un filtre d'ornement. Les épisodes contrapuntiques fournis sont rattachés par ID du patient, et les accords avec une arête par IDs exacts de préparation/résolution et rôle. Absence d'un épisode ≠ réfutation. Les indices sont ceux de la liste d'épisodes fournie. Le parcours MIDI reconstruit les multiplicités de hauteurs depuis les IDs actifs, car la sonorité commune déduplique les hauteurs. La route de partition autonome utilise les verticales écrites ; la route de partition avec sujet transmet aussi les épisodes D02 sur l'axe écrit. Les compteurs existants d'entrées ne sont pas modifiés.

## Exécutions locales

BWV 848, [Humdrum](https://github.com/humdrum-tools/bach-wtc-fugues/blob/master/kern/wtc1f03.krn), blob retourné `fc22a8a33080e381d1630f48778b61f9ce60df28` : cinq extraits avec les trois lignes (134 attaques au total), horloges vérifiées aux barres, réciproques et liaisons extraites indépendamment ; arrêt à m.54 avant changement de spines ; blob brut non recalculé. Extraits choisis selon MUTH-304, pas recherche aveugle des entrées. PPQ480, 4/4. Frames locales à partir des attaques transférées. Deux MIDI préexistants mido, blobs recalculés : MUCO-242 `d5fc583485675ca0bf23499b830d9782dbc78ce3` 46 attaques et CM-221 `7c0df1958e99a1fc888e1013e26c273e2545057f` 14 attaques, lignes par canal, sans découpage des silences étendus dans l'adaptateur. Basse entière BWV 851 (225 attaques, empreinte du transfert FNV-1a `1d7d8931`, source `573e2113a30397d17acc760ec4b8b8ed22705d6e`) ; les deux autres voix sont exclues comme lors de l'itération précédente, contexte polyphonique non validé pour BWV 851. Les trois fonctions métrique/géométrie réutilisées ont été transcrites à l'identique du code du dépôt, pas leurs modules complets. Total 419 attaques distinctes (134+46+14+225).

| Entrée | Axe | Broderies | Passages simples | Chaînes conjointes | Arêtes |
|---|---|---:|---:|---:|---:|
| BWV 848 extraits | Chromatique | 24 | 46 | 20 | 90 |
| BWV 848 extraits | Écrit | 24 | 46 | 20 | 90 |
| MUCO-242 | Chromatique | 0 | 3 | 0 | 3 |
| CM-221 | Chromatique | 0 | 3 | 0 | 3 |
| BWV 851 basse | Chromatique | 29 | 63 | 27 | 119 |
| BWV 851 basse | Écrit | 29 | 62 | 27 | 118 |
| Total | | 106 | 223 | 94 | 423 |

Vérification indépendante de l'ensemble des arêtes par énumération des couples de bornes et géométrie indépendante, nombres de chemins par prédécesseurs et contre-factuel de suppression de chaque nœud, longueurs minimales par DP distincte, intersection exacte des tranches et gates : aucune divergence. 423 arêtes (les deux axes se recouvrent). Sur BWV 851 chromatique : 7 572 859 244 340 691 599 360 000 chemins, minimum 153 notes, 133 communes à tous ; écrit : 3 786 429 622 170 345 799 680 000 chemins, minimum 154 notes et 134 communes. Ces nombres dénombrent des réductions locales combinables, pas des lectures musicales équivalentes. Une arête de passage chromatique n'est pas admissible sur la graphie écrite.

## Confrontation annotée

Les quatre départs d'ornements de MUTH-304 ont une arête exacte dans les deux axes, avec la note intérieure annotée :

| Voix et début | Notes MIDI | Rôle | Contexte au milieu |
|---|---|---|---|
| Soprano 18000, m.10 | 77–78–77 | Broderie | Dissonant au-dessus de la basse (classe 10) ; retour consonant |
| Soprano 45840, m.24 | 73–75–77 | Passage | Consonant au-dessus de la basse (classe 8), comme les deux appuis |
| Alto 83280, m.44 | 61–63–65 | Passage | Dissonant au-dessus de la basse (classe 2), puis consonant |
| Soprano 97680, m.51 | 70–71–70 | Broderie | Dissonant au-dessus de la basse (classe 10), puis consonant |

Les deux passages ré♯ ont la même géométrie mais un autre contexte vertical. Aucun des quatre ornements n'est strictement plus faible que les deux appuis sur la grille encodée (rangs 0,0,1 ou 0,0,2) : imposer cette condition aurait éliminé les quatre. La variante terminale d'octave (alto 49680, m.26, début de l'entrée) ne reçoit pas de réduction erronée sur les trois premières positions à 49680–49920, qui ne constituent pas le motif de broderie ou de passage annoté ; d'autres arêtes locales existent dans cet extrait. Cette observation n'est pas une validation globale de la variante d'octave.

## Portée et suite

M09 à 90 %, estimation qualitative de chantier, pas précision. Les quatre correspondances annotées portent sur des géométries locales, pas les frontières de toutes les réécritures M07/M08, qui restent à 98 %. Les chemins ne sont pas hiérarchisés par fonction harmonique ni comparés entre occurrences ; le graphe n'infère aucune note sous-entendue. Raccord aux épisodes D02 et parcours d'entrée confirmés par l'exécution native ci-dessous ; parcours autonome score_motif_context et MIDI non exécutés intégralement. Aucun changement de corpus ou de CI existante ; aucune suite de tests ni composition. Suite : comparer les charpentes de deux occurrences par les opérateurs M07/M08 et relier les niveaux de réduction au contexte tonal et métrique plutôt qu'à une suppression automatique.

## Exécution native sur la fugue intégrale

[GitHub Actions, run 47702000222](https://github.com/leye0/AnaMu/actions/runs/47702000222), succès ; job 146247916721, checkout `d69915810ea2e6a54fb5cc16b8ee5537d408af93`. Installation déclarée `python -m pip install -e ./analysis`, puis `python analysis/validation/m09_reduction_native.py`. Source BWV 848 révision `5095752e0503c63663f28f4b8d21a5b6ea081a08`, blob recalculé `fc22a8a33080e381d1630f48778b61f9ce60df28`. Lecture native sans projection ni coupure, 55 mesures, fin à 105600 ticks, 1410 attaques retenues dans les runs. Le noyau direct et le véritable `score_entry_context` avec modèles du sujet et de la réponse (17 attaques, spine:3@0 et spine:2@0) produisent les mêmes résultats de réduction sur chaque axe : 726 arêtes (169 broderies, 355 passages simples, 202 chaînes de passages). Trois graphes ; la quatrième ligne terminale ne contient pas de réduction candidate.

Sur l'axe écrit, 150 arêtes concordent avec au moins un épisode contrapuntique D02 par rôle et IDs exacts (63 basse, 37 alto, 50 soprano). Les quatre ornements annotés sont retrouvés sur les deux axes et dans les deux parcours. Aux ticks 18000 et 97680, deux épisodes D02 confirment chaque broderie ; au tick 83280 un épisode confirme le passage ; au tick 45840 aucune dissonance D02 ne confirme le passage consonant. Ce contraste indépendant étaye la séparation de la géométrie mélodique et de la dissonance effective. Ces nombres natifs ne s'ajoutent pas aux 423 arêtes du contrôle indépendant local, car les extraits se recouvrent. Le noyau publié est identique au blob exécuté. Aucun résultat natif MIDI ni couverture intégrale des autres mécanismes motiviques n'est affirmé.
