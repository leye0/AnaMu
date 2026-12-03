# C05 — Espèces subdivisées, accents et dissonances conditionnelles

## Matière et contrat

OCOMP-250, leçons 1–3 (rapports 1:1–4:1, notes étrangères, accentuation et cadence), MTE-1110 (deuxième espèce, cantus et mineur mélodique), CP-210 Q2–Q3 (dissonances et indépendance), MTE-1111 (contrepoint fleuri) et MUTH-202 (polyphonie modale, conventions historiques distinctes). Voir les fiches existantes et [profils rythmiques](polyphonic-roles-octave-exchange.md). Les exercices ci-dessous ne constituent pas des corrigés universitaires.

Le module subdivided_species réutilise rhythmic_roles, BASS_CONSONANT, written_interval, grid_position, step et les contraintes pair_motion de C02. Deux parties monophoniques sont choisies explicitement, sans inférer le cantus ni son registre. Les profils exigent la couverture complète de chaque note porteuse et vérifient l'égalité des durées, pas seulement le nombre d'attaques. Les silences, événements hors cantus, tenues aux frontières et couvertures manquantes restent visibles. Un retour 1:1 terminal est une exception paramétrable, non une reconnaissance de cadence.

Les indices de subdivisions faibles sont déclarés séparément de la métrique encodée (position de temps/mesure et fraction de temps). Pour une dissonance faible, la relation de passage exige deux mouvements conjoints de même sens et deux consonances encadrantes; en notation, la graphie intervient. La résolution peut franchir la frontière sur une coattaque contiguë avec le nouveau cantus, dont l'identité et la consonance sont conservées. Si la résolution manque, le statut reste indéterminé. Les appuis sont aussi évaluables par la géométrie et les contraintes de C02, à titre de projection structurelle et non de transitions adjacentes sans notes intermédiaires.

Le rapport écrit expose evaluate_written_subdivided_species, avec régions et origines de mesure; les signatures non représentables par grid_position restent inconnues. Ce chemin n'a pas été exécuté de bout en bout. Le noyau est réutilisable pour comparer des réalisations proposées; pas de génération. Le profil limité au passage conjoint n'impose pas de jugement historique sur les autres ornements (C08), la syncope (C06), ni le débit fleuri (C07).

## Exécution sur cinq MIDI existants

Python local, module publié et vérifié par empreinte blob 1f089ecd2fe1f3809a654b2c9ca649be198a7bd4; adaptateur mido et copies locales des corps de fonctions communs. Les empreintes des MIDI ont été vérifiées. Les lignes sont les canaux zéro-indexés des fichiers, les dates en ticks PPQ 480. Les contraintes de mouvement choisies pour les exécutions : éviter quintes/octaves exactes répétées et croisements stricts entre appuis. Ce choix est expérimental et explicite.

| Fichier (docs/courses) | Empreinte blob | Attaques du fichier | Paire / rapport déclaré | Résultat |
| --- | --- | ---: | --- | --- |
| udem/MTE-1110/exemple.mid | 8e07e4ac0b1c09bfa857c202b2a53c4d63e6b137 | 12 | 0/1, 2:1 | 4 appuis réguliers, 8 consonances, 3 quintes parallèles entre appuis ; non-conformité au profil de mouvement |
| udem/MTE-1111/exemple.mid | d87bd83cd05c5b3963313d1174e1a3e80f6540ef | 13 | 0/1, 3:1 | Débits 1/3/2/3 ; aucune subdivision régulière de trois notes, les deux appuis à trois attaques sont inégaux |
| berklee-online/OCOMP-250/retard-appoggiature.mid | e6955a21c7dee51582470efc1f41e172a250270f | 15 | 0/2, 2:1 | 2/1/2/2 attaques ; tenue sortante puis entrante sur la frontière 1920, aucune subdivision régulière |
| mcgill/MUTH-202/exemple.mid | 1128eb97a814582c6f11a32a3bf3177fc32fad6f | 16 | 0/1, 2:1 | 4 appuis incomplets suivis de 4 appuis 1:1 ; autres notes mobiles hors cantus |
| berklee/CP-210/exemple.mid | 55f54ca500c3b28ce9813bb41a83b3a24061d54b | 28 | 0/1, 2:1 | 16 profils incomplets à cause des articulations/absences ; indéterminé, pas une faute notée |

84 attaques de fichiers MIDI. MTE-1110, les deux moitiés de chaque cantus sont toutes deux sur un temps encodé 4/4, mais leurs indices relatifs diffèrent. Les classes de paire 7/9, 7/9, 7/8, 7/3 sont consonantes; les appuis successifs se déplacent par mouvements parallèles exacts de +3, -1, -2. Le choix de comparer les appuis révèle une limitation distincte du traitement des dissonances; aucune conclusion universelle sur les règles de deuxième espèce.

## Exécution sur sept fenêtres écrites existantes

Exploration des spines fixes, avec concordance des horloges aux barres et fusion des liaisons, puis transcriptions locales explicites des événements (pas de lecteur natif complet). Les références de cantus sont des sélections expérimentales et non des attributions historiques. La métrique encodée est 3/1 pour les deux Josquin, 2/1 pour Busnoys; les positions locales ont été calculées sur l'origine zéro, sans prétention à la reconstruction du tactus historique. Les fenêtres locales ne prouvent pas que les œuvres soient des exercices d'espèces.

- [Josquin, À l'heure](https://github.com/josquin-research-project/jrp-scores/blob/main/Jos/Jos2801-A_lheure.krn), blob 089bcf65cac1e23de27eae958ba1440dbd1ef3e1.
- [Josquin, L'homme armé](https://github.com/josquin-research-project/jrp-scores/blob/main/Jos/Jos2823-Lhomme_arme.krn), blob d52e308f4d0ea044f3d7b383ed2c70338cdab1d2.
- [Busnoys, Ja que li ne si attende](https://github.com/josquin-research-project/jrp-scores/blob/main/Bus/Bus3026-Ja_que_li_ne_si_attende.krn), blob 9ee9012be5a1351a14c8d886d0e89a375bbe0b93.

| Passage et parties (1-based) | Lignes source / ticks | Rapport | Intervalles signés mobile - cantus | Conclusion du profil |
| --- | --- | --- | --- | --- |
| À l'heure m.9, 4/2 | 87,88,90 / 46080–48000 | 3:1 | -3,-2,0 | Satisfait : passage ascendant +1,+2, à la deuxième subdivision |
| À l'heure m.5, 4/3 | 54–57 / 23040–24960 | 4:1 | -9,-10,-12,-14 | Deuxième subdivision : passage descendant -1,-2 ; dernière dissonance indéterminée (le cantus suivant est un silence). Si seule la quatrième subdivision est faible, la deuxième viole le profil |
| L'homme armé m.9, 1/3 | 57–60 / 46080–51840 | 4:1 | 7,4,7,9 | Satisfait, cantus inférieur |
| L'homme armé m.13, 2/1 | 77–80 / 69120–74880 | 4:1 | -12,-16,-19,-16 | Satisfait, cantus supérieur |
| L'homme armé m.14, 2/4 | 82–85 / 74880–80640 | 4:1 | 0,-3,-5,3 | Violé : quarte sur troisième subdivision requise consonante |
| L'homme armé m.3–4, 2/3 | 29,30,32,33 / 14400–20160 | 2:1 puis 2:1 | 4,5 / 9,4 | Satisfait : mi–fa–sol (+1,+2), fa dissonant contre do, résolution sur si bémol suivant (partie 2, ligne 32) |
| Busnoys m.37, 1/2 | 211–213 / 139200–142080 | 2:1 puis 1:1 | 12,11 / 7 | Satisfait si retour terminal 1:1 autorisé ; violé sinon. Fa–mi–ré (-1,-2), mi dissonant contre fa, résolution contre sol suivant (partie 1, ligne 213) |

35 attaques distinctes dans ces projections écrites, sans les autres voix. Pour 3:1 les slots faibles choisis sont 1,2; pour 4:1 ils sont 1,3, sauf la comparaison alternative explicite; pour 2:1 ils sont 1. Les indices commencent à zéro. Les fenêtres positives et négatives documentent l'interaction du rythme, du registre, de la métrique, de la graphie et de la conduite de voix, et la différence entre preuve et convention.

## Clôture et limites

C05 est couvert dans le périmètre des subdivisions égales 2:1, 3:1, 4:1, de l'accentuation explicite et du passage conjoint, avec rôles réversibles, frontières, coattaques structurelles et fin 1:1 optionnelle. Les cas de quatrième et cinquième espèces, ornements spécialisés, accents perceptifs et pratiques historiques relèvent de leurs chantiers distincts. La preuve est locale ou pédagogique, non un barème exhaustif de troisième espèce ni une correction de devoir entier. Le chemin écrit a été exécuté à partir de notes transcrites avec graphie, pas par CLI native. Aucun corpus, cours, test ou CI modifié. Le clone local reste indisponible.
