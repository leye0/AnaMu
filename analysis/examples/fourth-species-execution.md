# C06 — Quatrième espèce et syncopes sur cantus déclaré

## Matière et contrat

OCOMP-250 leçons 2–3, « Retard et appoggiature sur une même dissonance » et « Même quarte dissonante, autre cause »; MTE-1111 axe 2 (préparation, tenue, résolution, contre-exemples); MUTH-204 (retention versus réattaque) et MUTH-202 (conventions historiques distinctes). Voir [contrepoint écrit](notated-counterpoint-execution.md) et [retards Renaissance](renaissance-suspensions-execution.md). Les cours ne fournissent pas ici un barème exhaustif de quatrième espèce.

Le module fourth_species applique un profil déclaré à deux lignes monophoniques et à chaque frontière contiguë du cantus désigné. Il réutilise BASS_CONSONANT, written_interval, step et grid_position. Il distingue l'identité de la note tenue, sa graphie de liaison éventuelle, la préparation, la rencontre, la résolution et les identités et hauteurs du partenaire. Une réattaque ne remplace pas une tenue, même à hauteur égale. Les intervalles restent relatifs à la paire (une quarte y est dissonante); pas de verdict sur la texture entière.

Le profil strict requiert une préparation consonante, une syncope à mi-durée de chaque note porteuse, une résolution conjointe descendante consonante pour les dissonances, la couverture jusqu'à la frontière suivante et un partenaire identique à la résolution. Les syncopes consonantes peuvent être autorisées sans imposer de descente conjointe. Un profil relâché permet un partenaire mobile exactement à la résolution, mais n'ignore pas les changements intermédiaires ou les lacunes. Un accent sur battue ou barre encodée peut être exigé indépendamment du rythme contrapuntique relatif. Une résolution absente reste indéterminée; une frontière sans tenue viole le profil, sauf coattaque terminale parfaite explicitement autorisée avec préparation consonante. La chaîne de syncopes est fondée sur l'identité de la note de résolution devenue patient suivant, non sur la ressemblance de deux hauteurs.

Le raccord evaluate_written_fourth_species réutilise les origines métriques de C05 et associe les continuations littérales des liaisons aux événements fusionnés via les IDs de chaîne. Aucune inférence automatique de cantus, de tactus historique, de genre ou de conformité esthétique. Les relations peuvent être utilisées en analyse et pour comparer ultérieurement des réalisations proposées. Le rapport natif complet n'a pas été exécuté.

## Exécution MIDI

Python local, module exact publié, blob 770f3c9aca2cd34d3d830ff94e3cc1ac922d84a6. Adaptateur mido et copies locales des primitives communes (written_interval, grid_position, step, BASS_CONSONANT). Les empreintes Git de quatre fichiers préexistants ont été vérifiées, 56 attaques de fichiers. Les lignes désignent les canaux zéro-indexés, PPQ 480.

| Fichier | Blob Git | Attaques | Paire | Résultat |
| --- | --- | ---: | --- | --- |
| OCOMP-250/retard-appoggiature.mid | e6955a21c7dee51582470efc1f41e172a250270f | 15 | 0/2 | retard à 1920, nouvelle attaque dissonante à 5760, nouvelle attaque consonante à 3840 |
| MTE-1110/exemple.mid | 8e07e4ac0b1c09bfa857c202b2a53c4d63e6b137 | 12 | 0/1 | 3 frontières sans tenue |
| MTE-1111/exemple.mid | d87bd83cd05c5b3963313d1174e1a3e80f6540ef | 13 | 0/1 | 3 frontières sans tenue |
| MUTH-202/exemple.mid | 1128eb97a814582c6f11a32a3bf3177fc32fad6f | 16 | 0/1 | 7 frontières sans tenue |

OCOMP-250: préparation à l'octave, rencontre à 17 demi-tons (quarte composée), résolution à 16 demi-tons (tierce composée), mouvement -1, même note du cantus. La rencontre dissonante dure 1920–2400, sur appui métrique encodé 4/4. Le profil relâché sur la durée accepte ce retard local; le profil strict à mi-durée le rejette. A 5760 la même distance verticale 17 est produite par une nouvelle attaque et n'est pas reconnue comme retard. Le fichier entier n'est pas un exercice de quatrième espèce. Les trois autres MIDI fournissent des contrastes de débits, pas des erreurs musicales.

## Exécution écrite

Exploration des sources JRP déjà référencées, horloges indépendantes concordantes aux barres, fusion des liaisons; transcriptions locales explicites des événements avec graphies et lignes source, PPQ 480. Pas de lecteur natif intégral. Cantus choisi expérimentalement pour chaque paire, pas attribution historique. Les six fenêtres couvrent 30 attaques projetées (la fenêtre m.88 est incluse dans m.88–89 et non recomptée). L'évaluation porte sur les frontières contenues, pas sur toutes les notes du morceau.

- [Obrecht, Mille quingentis](https://github.com/josquin-research-project/jrp-scores/blob/main/Obr/Obr2018-Mille_quingentis__Requiem.krn), blob 3aaa63b9544f0adbe9eb04b8f48636fba765d0c8.
- [Josquin, À l'heure](https://github.com/josquin-research-project/jrp-scores/blob/main/Jos/Jos2801-A_lheure.krn), blob 089bcf65cac1e23de27eae958ba1440dbd1ef3e1.
- [Busnoys, Ja que li ne si attende](https://github.com/josquin-research-project/jrp-scores/blob/main/Bus/Bus3026-Ja_que_li_ne_si_attende.krn), blob 9ee9012be5a1351a14c8d886d0e89a375bbe0b93.

| Passage, parties (1-based) | Lignes et frontières | Résultat |
| --- | --- | --- |
| Obrecht m.88–89, 1/3 | 613–618, 466560 et 468480 | 7,10,9 demi-tons signés; retard supérieur 7m–6M, descente -1; préparation et dissonance chacune 960 ticks. Profil strict satisfait, puis coattaque terminale à l'octave, relâchements communs à 472320, si exception déclarée. |
| Obrecht m.46, 2/1 | 345–348, 263040 | -3,-1,-3 demi-tons; retard inférieur 2m–3m, descente -2, demi-durées 960. Profil strict satisfait. |
| Obrecht m.56, 1/2 | 419–423, 320160 | 12,10,7; descente -2 tandis que le cantus monte de 1 à la résolution 320640. Retard local accepté avec partenaire mobile et durée libre, rejeté si partenaire identique exigé. La coattaque suivante n'est pas une tenue, donc fenêtre entière non conforme. |
| Obrecht m.105, 1/2 | 698–701,703, 531840 | 8,6,8; résolution ascendante +2, partenaire stable, rejetée par le profil descendant strict, sans jugement historique. |
| Josquin m.7–8, 1/2 | 73,75,76,79, 38400 | 9,7,3; syncope consonante, partenaire mobile. Acceptée localement avec durée libre. Coattaque suivante sans tenue; fenêtre entière non conforme. |
| Busnoys m.5–6, 1/2 | 42–50, 19200 et 21120 | 9,7,4 puis 4,7,12; deux syncopes consonantes strictes à mi-durée. Chaîne réelle via spine:2:row:46. La liaison littérale 43→45 traverse 19200; à 21120 la note de ligne 46 est tenue sans nouvelle liaison. Métadonnées de continuation vérifiées localement; la distinction True/False est conservée. |

Les cas m.88 et m.46 satisfont le critère de battue encodée, mais pas celui de barre. Ce n'est pas une déduction du tactus. La m.56 montre la distinction entre un partenaire qui change d'identité et un partenaire qui change réellement de hauteur. La m.105 conserve une relation tenue/résolue qui ne satisfait pas le sens de résolution déclaré. Le cas Busnoys prouve une chaîne de syncopes consonantes, non une chaîne de dissonances résolues. Le profil C09 à quatre phases et perfection distincte demeure indépendant : pas de transfert de conclusions historiques.

## Clôture et limites

C06 couvre le profil de frontière à cantus explicite, les syncopes consonantes et dissonantes, les retards descendants stricts supérieurs et inférieurs, les partenaires mobiles sous convention relâchée, la métrique déclarée, les chaînes et l'exception terminale. La validation repose sur des passages et des études préexistantes, et non un exercice universitaire entier attesté de quatrième espèce. Ce mécanisme n'évalue pas toutes les rencontres éloignées des frontières ni tous les ornements, et ne certifie pas la qualité globale de la phrase. Les règles historiques, la quatrième espèce complète sur un exercice attesté, la généralisation aux chaînes dissonantes et l'exécution intégrale de la CLI demeurent des extensions. Aucun corpus, cours, test logiciel ou CI modifié. Le clone local reste indisponible.
