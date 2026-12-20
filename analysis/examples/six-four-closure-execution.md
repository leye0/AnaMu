# H07 — clôture du périmètre triadique exact : témoins et notation

## Périmètre et connaissances

CM-211, Q2 (basse chiffrée), Q3 (conduite des voix) et « Trois sixtes et quartes, trois fonctions » distinguent quatre lectures candidates : cadence, passage, pédale et arpégiation. Le périmètre H07 est celui des figures triadiques exactes sur tranches actives, majeur/mineur, avec relations locales et graphies écrites lorsqu'elles existent. Les réductions de textures sans figure simultanée, la résolution ornée qui exige une réduction contrapuntique et la clôture formelle globale ne sont pas équivalentes à ce périmètre. Elles restent à traiter dans H18/H26/H28/H29. Le rapport précédent reste une preuve de l'étape antérieure, notamment du cas interrompu, non une autre occurrence indépendante.

Le noyau existant garde les lectures concurrentes et les événements. La géométrie arpégiante ajoute le déplacement réel du grave, les lignes correspondantes, les hauteurs invariantes et les identités d'événements sans déduire une fonction unique. La route `notated_six_four.py` réemploie l'inventaire, les trajectoires et la géométrie MIDI sur les lignes écrites MusicXML ; elle ajoute les intervalles orthographiés au-dessus de chaque grave possible, les mouvements écrits et de concert, et les identités de liaisons. Une graphie contradictoire ne supprime pas la lecture chromatique. `notation_relations.analyze_score_notation` et le détecteur existant `score_notation_context` exposent ces résultats sous le concept distinct `harmony.notated_six_four_context`, avec coordonnées de partition et entrée score. Aucune deuxième théorie harmonique.

## Recherche et exécution musicale

Criblage des 18 premières entrées Rameau du catalogue (ordre du catalogue), par lecture des octets MIDI via le connecteur, sans écrire dans le corpus. Deux nouveaux témoins : item 3 (196 attaques, 124 tranches, SHA Git `68176d401a78778d4d5feb56c0b4a0787f4dc41c`) et item 35 (360 attaques, 67 tranches, SHA Git `b47ef87a3e0ea57a9522f5d30b366831afdc7d82`). Les deux SHA Git ont été recalculés sur les octets. Le criblage n'est pas l'exécution Python intégrale du moteur.

Exécution Python effective de l'inventaire enrichi, de la trajectoire et de la géométrie sur les tranches issues de cinq MIDI : les trois entrées complètes du rapport précédent (82 tranches, 292 attaques) et toutes les fenêtres des figures exactes des deux nouveaux témoins (24 et 43 tranches respectivement, sur 124 et 67). Au total 149 tranches exécutées, 15 figures groupées, 10 lectures, 7 figures sans lecture et 7 trajectoires abouties (6 simultanées, 1 décalée). Le lot de cinq fichiers contient 848 attaques, mais les 273 tranches complètes n'ont pas toutes été exécutées en Python. Les trois entrées réutilisées ne sont pas de nouveaux témoins.

| Entrée | Tranches exécutées | Figures | Lectures | Résolutions |
|---|---:|---:|---:|---:|
| CM-211 | 27 | 3 | 4 | 2 |
| MTE-1221 | 16 | 1 | 1 | 1 |
| Rameau 12 | 39 | 4 | 2 | 2 |
| Rameau 3 | 24 | 2 | 1 | 1 décalée |
| Rameau 35 | 43 | 5 | 2 | 1 |

Les quatre modules exacts vérifiés localement : inventaire `81f71ddf33d9aacc8549ea095c9b3f91eb437adc`, trajectoire `1a49f91b15b6a602f1798f3b51f529167d8e3d06`, route écrite `46db27e7b96b2c7d581d78dced4e8a7bcffa90ea`, coordonnées `be2583e5cfd6c8c03f5f7cf5e8793839ed6a39dd`. Module voice_leading exact `580ca1443f70dc4dfc92dd2bed265fedbd14338a` ; corps des deux fonctions six_four_geometry/six_four_evidence et des deux primitives tonales pertinents recopiés dans un paquet local minimal. Les sorties complètes sont sérialisées en JSON. Adaptateurs locaux : les tranches MIDI des deux nouveaux témoins ont été transférées avec dates, hauteurs, lignes et identités d'événements ; les trois anciens jeux réutilisent leurs tranches et identités locales. Les fenêtres sont séparées aux discontinuités. Le terminal ne résout pas github.com. Ni CLI intégrale ni lecture MusicXML native complète exécutée, pas de CI, pas de suite de tests ni de nouveau morceau.

### Résolution décalée — Les Fêtes de Ramire, item 3

PPQ 384 ; la grave (MIDI 45) tenu de 17664 au-delà de 19008, ré5 et fa5 au-dessus. Fa5→mi5 à 18432 (ligne 2:2) ; ré5 maintenu puis réattaqué à 18816, descend vers do♯5 à 19008 (ligne 1:1). L'écart de 576 ticks est de 1,5 noire. Le noyau produit `timing=staggered`, cible [0,4,7] sur la et les deux dates distinctes. Le ré5 réattaqué ne devient pas une liaison. À 19200, ré au grave et ré aux deux lignes supérieures : arrivée sur la classe cible sans tierce ni quinte, donc pas de mode établi par ce seul accord. Le mouvement V→ré est plausible, non une certification de cadence formelle. La seconde figure de l'item, 37056–37248, demeure non classée. Le cas interrompu de l'item 12 (4608–4992) reste non résolu : aucun assouplissement artificiel pour obtenir un positif.

### Arpégiation et convergence — item 35

13632–13824 : sol mineur, grave sol3 (55), classes {2,7,10}. À 13824, deux lignes sources (7:7 et 11:12) montent de sol3 à ré4 (62) ; même collection, désormais sol mineur/ré. La ligne 5:5 reste sur ré4 mais est réattaquée ; aucun événement identique n'est partagé entre ces deux tranches. Le noyau donne une lecture arpégiante avec déplacement +7 et deux lignes graves correspondantes. À 14208, les deux lignes de quarte et les deux de sixte descendent vers tierce et quinte de ré majeur, et les deux graves de ré restent. Il conserve aussi une lecture cadentielle compatible avec la résolution. Ce passage montre qu'arpégiation de l'harmonie précédente et préparation de la dominante suivante ne s'excluent pas ; ne pas choisir une seule étiquette. Retour de sol mineur à 14592, mais la hiérarchie formelle n'est pas certifiée.

### Confrontation écrite

Les deux MusicXML pédagogiques existants (`4fa8f23ae604769683c07c0c52571f8f680a2672` et `4f35db49cfa37d3c62e23a52f6a9c35d7d7fd094`) sont lus par un adaptateur local de leurs notes, voix/staff, durées, curseurs et graphies, sans texte de fonction. Pas de liaison, accord simultané dans une même voix ou transposition encodée dans ces deux fichiers. Les 108 + 64 tuples attaque/durée/hauteur concordent exactement avec les tuples MIDI réutilisés. Exécution du module écrit exact sur les 43 tranches des deux partitions : quatre figures, toutes compatibles avec la graphie écrite, trois résolutions (dont retour de pédale), six mouvements de voix descendants écrits d'un degré. La figure de passage CM-211 n'est pas forcée vers une résolution à basse constante. Les quatre figures recouvrent les témoins MIDI, et ne s'ajoutent pas au total de quinze. Le témoin de Rameau n'a pas de partition MusicXML vérifiée ici : aucune graphie ne lui est attribuée comme fait de source.

## Clôture

Les quatre lectures locales du 6/4 exact, les formes majeure/mineure, l'identité du grave, les réattaques, les résolutions simultanées/décalées et interrompues, les graphies explicites et les interprétations concurrentes disposent maintenant de preuves proportionnées dans le périmètre défini. Clôture proposée du noyau H07 à 100 % pour ce périmètre seulement. Restent explicitement hors de ce périmètre : réduction d'arpèges non simultanés, excursions résolutives ornées, graphies non disponibles, hiérarchie et clôture formelle, exécution de la CLI complète et confrontation à l'écoute. Les sujets transversaux H18/H26/H28/H29 restent ouverts et ne reçoivent aucun palier supplémentaire par cette clôture. Aucune prétention à l'analyse complète des œuvres ni à une certification de l'intention.


## Complément : parcours ciblé à partir des fichiers musicaux intégraux

Les deux nouveaux MIDI originaux ont ensuite été transférés sans perte depuis GitHub et leurs empreintes Git recalculées : Rameau 3 `68176d401a78778d4d5feb56c0b4a0787f4dc41c`, Rameau 35 `b47ef87a3e0ea57a9522f5d30b366831afdc7d82`. Le lecteur natif `midi_io.py` (`7aa93f64995d5b80156998184184f7957531df99`) est exécuté sur les fichiers intégraux, avec profil explicite GM1 ; aucune alerte du lecteur. Les corps de contextual_six_four, pitched_segments, sonority_candidates, finding et les gabarits du détecteur sont repris dans le paquet local minimal. Le module formal_observations (`35964e794efd2f427e5115df4c6aa228b025523f`) est exécuté pour la grille ; les deux fonctions de profil formel sans effet sur H07 sont substituées localement. Les autres modules et extraits harmoniques sont ceux vérifiés précédemment. La primitive de hachage du lecteur est reproduite localement. Sans profil explicite, le détecteur retourne zéro observation dans les deux cas.

| Entrée intégrale | Attaques | Tranches | Figures | Lectures candidates | Résolutions compatibles |
|---|---:|---:|---:|---:|---:|
| Rameau 3 | 196 | 124 | 2 | 1 | 1 décalée |
| Rameau 35 | 360 | 67 | 5 | 2 | 1 simultanée |
| Total | 556 | 191 | 7 | 3 | 2 |

Les 124 tranches supplémentaires par rapport aux fenêtres de ces deux fichiers ne produisent aucune figure supplémentaire. Les cinq figures non classées restent non classées ; les deux traces interrompues par changement de grave dans Rameau 35 restent ouvertes, sans fausse résolution. Les dates, lignes, identités et alternatives citées plus haut sont reproduites. Ces exécutions remplacent les fenêtres de ces deux témoins dans le bilan : 273 tranches MIDI distinctes parcourues dans les cinq entrées (191 par le parcours ciblé depuis le lecteur natif, 82 précédemment par adaptateur), 15 figures et 7 résolutions compatibles au total, dont une décalée. Aucun double comptage des témoins.

Les deux MusicXML intégraux, aux empreintes originales déjà indiquées, sont également lus par read_musicxml du module natif actualisé sur main (`50909f9a771b39ab13d8a8cf4c565312a45a8794`, incluant les apports concurrents de l'agent architecture). Le corps de score_frames est repris pour les événements, lignes et tranches, à l'exception de spelled_shapes qui n'est pas utilisé par H07 ; le module notated_six_four exact est exécuté. Les sorties JSON sont sérialisées.

| Partition intégrale | Notes | Tranches | Figures | Graphies compatibles | Résolutions compatibles |
|---|---:|---:|---:|---:|---:|
| CM-211 | 108 | 27 | 3 | 3 | 2 |
| MTE-1221 | 64 | 16 | 1 | 1 | 1 |
| Total | 172 | 43 | 4 | 4 | 3 |

Les six mouvements conjoints écrits des trois résolutions sont confirmés. CM-211 conserve le concurrent de pédale et la figure de passage ; MTE-1221 distingue la sixte mineure écrite. Les coordonnées métriques de la partition sont conservées. Cette passe renforce les preuves H07, sans certifier l'intégration globale : les lecteurs natifs et les mécanismes ciblés ont été exécutés, mais pas la CLI complète, ni tous les détecteurs ni l'écoute. Le clonage Git reste impossible depuis le terminal (DNS) ; les entrées, modules et commits ont été obtenus via le connecteur. Aucun test automatisé, changement CI ou nouveau morceau. Les extensions H18/H26/H28/H29 demeurent ouvertes.
