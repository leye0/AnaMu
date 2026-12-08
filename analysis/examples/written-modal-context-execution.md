# C12 — Collections, finales, ambitus et inflexions écrites

## Matière et opérations

MUTH-202 Q2 (centre modal, finales et inflexions), [profils contrapuntiques](contrapuntal-profiles-execution.md), et [clausulae C11](modal-cadences-closure.md). Comparateur historique : [Towards a More Rigorous Methodology for the Analysis of the Pre-Tonal Repertory](https://symposium.music.org/19/articles/towards-a-more-rigorous-methodology-for-the-analysis-of-the-pre-tonal-repertory), notamment la division de l'octave en quinte et quarte. Les systèmes historiques à huit modes et à douze modes ne sont pas équivalents aux sept rotations diatoniques modernes.

written_modal_context enrichit les candidats du profil modal existant (collections minimisant les écarts d'attaques ou de durée). Les familles protus, deuterus, tritus, tetrardus, puis les familles éolienne et ionienne du système à douze sont des références conditionnelles, avec décalage chromatique explicite. Locrian n'est pas une famille admise dans ces systèmes. La comparaison est restreinte aux collections déjà sélectionnées par le profil; elle n'est pas une exploration exhaustive de tous les systèmes possibles. Aucun classement fusionnant arbitrairement les preuves.

Pour chaque finale candidate réellement épelée dans une fin de voix ou une clausula, comparer les placements d'octave autour de la hauteur enregistrée : ambitus idéal authentique de la finale à l'octave supérieure, ambitus plagal de la quarte inférieure à la quinte supérieure, en demi-tons et degrés écrits. Conserver les minima distincts pour les deux formes, par attaques ou durée hors ambitus, et les événements extérieurs. Ce ne sont pas des limites stylistiques absolues; un ambitus restreint peut satisfaire les deux, un ambitus étendu aucun. Les noms de voix, armures et clefs sont conservés littéralement par le lecteur kern, sans réinterpréter les hauteurs. Un ténor n'est sélectionné que si une seule voix éligible porte le nom explicite Tenor à l'entrée de la section. Pas de choix par rang de hauteur ou numéro de piste. Une section sans ténor actif garde son ambiguïté.

Les notes altérées par rapport à la hauteur naturelle de leur lettre, et les notes dont la lettre varie dans la section, sont localisées par identités et lignes source. La présence d'une altération naturelle/diésée/bémolisée, une variation de lettre, un écart à une collection candidate, et un rôle cadentiel sont quatre faits distincts. La note suivante et la continuité écrite du pas sont conservées. Ne pas appeler toute note altérée ficta : les armures, les interventions éditoriales et les pratiques non notées nécessitent des preuves supplémentaires. L'armure est conservée comme déclaration, pas encore utilisée pour distinguer systématiquement accidentel et inflexion de fond.

Les destinations des clausulae C11 sont associées aux notes réellement présentes dans la section; les autres mouvements contraires ne deviennent pas des cadences régulières. Compter les formules et les dates distinctes séparément, avec position relative au centre hypothétique; distinguer le mouvement de basse plagal de la finale supérieure. Les profils de section existants servent d'unique route, dans l'analyse écrite sans thème et dans score-entries. Un accord-barrière ou une note traversant une frontière exclut la ligne selon le contrat préexistant, pas d'inférence de parties manquantes.

## Exécution native vérifiée

[Run C12 47701599239](https://github.com/leye0/AnaMu/actions/runs/47701599239), job 146246661510, commit 74ca8f8e760e743cdaa23b7314a82777880a108d. [Parcours général 47701599235](https://github.com/leye0/AnaMu/actions/runs/47701599235), job 146246661419 : cinq rapports présents, codes 0. Même checkout, paquet natif installé, journaux examinés.

Douze partitions : les dix sources épinglées de C10, et deux Agnus Dei JRP supplémentaires au même commit 6f362fbd4af3fb91e158f186957bb83a50961e97 :
- [Mon seul plaisir](https://github.com/josquin-research-project/jrp-scores/blob/6f362fbd4af3fb91e158f186957bb83a50961e97/Jos/Jos0902e-Missa_Mon_seul_plaisir-Agnus.krn), blob b114a2557181b68ffdce490177f32fb30381be9c ; source partielle, uniquement ténor et basse conservés.
- [Pange lingua](https://github.com/josquin-research-project/jrp-scores/blob/6f362fbd4af3fb91e158f186957bb83a50961e97/Jos/Jos0403e-Missa_Pange_lingua-Agnus.krn), blob 055a6ee029cef613f14effa72a9bc333e007eb6b.

14 293 événements source; 14 094 éligibles aux profils de section (199 de la fugue de Bach exclus en raison d'un accord-barrière dans la ligne 3). 44 sections; 25 avec ténor explicitement nommé et éligible; 270 candidats de collection/centre/famille, avant distinction authentique/plagale. 5 122 événements signalés parce qu'altérés par rapport à la lettre naturelle ou appartenant à une lettre variable dans la section; 4 741 événements avec variantes de lettre attestées dans leur section, et 404 événements signalés ayant au moins un rôle de préparation clausulaire. Ces catégories se chevauchent : ce ne sont pas 5 122 ficta, ni 404 cadences indépendantes. Les projections de notation sont les mêmes que C10 quand requises; la source n'est jamais modifiée.

| Comparateur | Observation |
| --- | --- |
| Obrecht, Mille quingentis, prima pars 0–391680 | Finales mi40, mi52, si59, mi64 ; mi phrygien, 9 attaques hors collection, 5 d'entre elles avec rôle cadentiel ; 16 formules vers mi. Ténor explicitement spine:2 ; ambitus authentique et plagal autour de mi52 tous deux sans écarts. |
| Obrecht, secunda pars 391680–929280 | Mêmes finales, 10 attaques hors collection dont 7 approches clausulaires, 20 formules vers mi ; les deux ambitus du ténor restent compatibles. |
| Pange lingua, Agnus I | Mi52, mi52, si59, mi64 ; mi phrygien candidat, 5 attaques hors collection dont 4 approches cadentielles. Ténor : 6 attaques hors ambitus authentique, 36 hors ambitus plagal. |
| Pange lingua, Agnus II | Duo altus/superius, la57 et la69, trois formules vers la ; rotation éolienne candidate locale, 6 écarts à la collection dont 3 approches cadentielles. Aucun ténor éligible. |
| Pange lingua, Agnus III | Mi52, si59, mi52, mi64 ; mi phrygien candidat, 11 formules vers mi ; 6 attaques hors collection dont 5 approches cadentielles. Ténor : 3 écarts authentiques contre 60 plagaux. |
| Mon seul plaisir, Agnus I | Deux voix conservées, sol43 et sol55 ; sol mixolydien candidat, 2 attaques hors collection. Ténor autour de sol55 : 14 écarts / 15840 ticks pour authentique, 4 / 5760 pour plagal. Pas d'attribution de mode de la messe complète. |

Comparaison indépendante : [Drake, The contemporary perception of text-music relations in motets c.1500](https://www.academia.edu/165517980/The_contemporary_perception_of_text_music_relations_in_motets_c_1500) décrit l'adaptation du chant du Requiem au phrygien dans Mille quingentis; [CMME, Missa Pange lingua](https://cmme.org/database/pieces/116) décrit la modalité phrygienne de la messe. Les résultats locaux mi–la–mi dans les Agnus de Josquin ne supposent donc pas une modulation tonale moderne ni trois modes historiques établis. Les données de ténor d'Obrecht ne départagent pas l'authentique du plagal; le profil l'indique au lieu de fabriquer un choix.

### Inflexions localisées

- Obrecht, partie 4 ligne 42 : sol dièse, mouvement de demi-ton ascendant vers la ligne 44 à 17280 (cantizans); sol naturel également attesté dans la même ligne. Partie 1 ligne 233 : si bémol, demi-ton descendant vers la à 172800.
- Josquin, Pange lingua Agnus I, ténor ligne 132 : do dièse vers ré ligne 134 à 80640, rôle cantizans. Agnus II, altus ligne 237 (liaison jusqu'à 241) : si bémol, descente vers la à 161280. Agnus III, ténor ligne 777 : fa dièse vers sol ligne 779 à 551040.
- Ces notes sont des inflexions notées dans l'édition consultée et mises en relation avec leur fonction de conduite de voix. L'auteur d'une altération, son statut ficta ou une version alternative ne sont pas déduits.

## Suite

C12 à 80 % : comparaison historique opérationnelle des ambitus et finales et raccord aux clausulae, témoins historiques et contre-cas de portée. Restent la comparaison d'éditions pour ficta, l'interprétation des armures/clefs dans leur contexte historique, les critères plus fins des espèces d'octave et de quinte/quarte, les modèles concurrents de modalité polyphonique, la coordination D09. Les fins observées ne sont jamais automatiquement des finalis historiques. Aucun cours, corpus, suite de tests ni CI existante modifié; parcours musical dédié.


## Clôture C12 — espèces et armures

[Run 48076248412](https://github.com/leye0/AnaMu/actions/runs/48076248412), job 147511942789, commit 5306b1358d317c7739e7d38ae95bf960a5101d5d : moteur natif sur les douze partitions épinglées, 14 293 événements, 44 sections, tous les cas observés. Les déclarations d'armure sont comparées par ligne et position source, sans supposer une armure vide en absence de déclaration. Les degrés écrits sont comparés à la collection et à la finale épelée de chaque hypothèse. Les deux divisions d'octave (quinte puis quarte, ou quarte puis quinte) conservent les degrés manquants, inflexions et traversées conjointes contiguës ; l'ambitus seul n'établit pas une espèce effectivement parcourue.

Sur les 5 122 événements du relevé d'inflexions, 4 744 concordent avec l'armure et 378 s'en écartent. Dans Mille quingentis, première section, spine:1 ligne 30, fa naturel correspond à l'armure vide et participe à une formule tenorizans vers mi ; à la ligne 226, si bémol s'écarte de cette même armure, sans rôle clausulaire identifié. Ainsi la fonction cadentielle et l'écart d'armure ne sont pas assimilés. L'origine historique ou éditoriale reste inconnue.

Pour les hypothèses avec finale à une frontière et ténor déclaré, 97 placements (51 authentiques, 46 plagaux), 87 segments avec tous les degrés attestés et 77 traversées scalaires contiguës, comptés par hypothèse et non comme événements indépendants. Dans le Gloria de Da pacem, section 0–293760, hypothèse authentique sur do48 : quarte de profil 2–1–2, trois traversées dont une descendante (spine:2 lignes 151, 157, 160, 161). Dans le Sanctus de L'homme armé de Busnoys, section 0–213120, hypothèse authentique sur sol55 : quinte 2–1–2–2, parcours descendant (spine:2 lignes 167, 168, 175, 179, 188). Les placements concurrents, même non départagés, sont conservés.

C12 clôturé dans le périmètre des collections, finales, ambitus, divisions d'octave et inflexions écrites contextualisées. La classification historique unique, l'attribution ficta, les variantes éditoriales, les conventions d'école et la lecture de la totalité du répertoire ne sont pas établies. Ces extensions historiques D09 ne bloquent pas les capacités opérationnelles démontrées. Aucun test, CI documentaire ni corpus modifié.
