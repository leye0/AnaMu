# H26.f — Six-quarte entièrement non simultanée sur un grave tenu

## Opération et connaissance commune

Le complément `held_bass_arpeggio_projections` dans `reduction_context.py` réemploie `figure_key` de H07 pour reconnaître une géométrie exacte à partir d'une succession de notes au-dessus d'un seul événement grave effectivement continu. Le cours CM-211 distingue rapport vertical, disposition et fonction contextuelle; son comparateur BWV 846 illustre les accords arpégés. MUTH-528 Q1/Q2 distingue élaboration de surface et appui. La nouvelle opération n'érige pas l'union d'une fenêtre arbitraire en accord : elle requiert un événement grave identifié, continu, toujours la touche la plus basse sur toute sa durée observée, borné à une mesure déclarée, et au moins trois attaques supérieures successives monophoniques. Le profil supérieur enregistré (durée du grave, positions et hauteurs absolues des attaques) doit se retrouver sur un autre appui temporellement distinct. Chaque tranche, note et événement témoin est conservé; aucune voix structurelle inférée. Les collections des appuis pairs peuvent différer à cause du grave. L'absence totale d'une tranche littérale de 6/4 est explicite. Une géométrie candidate n'établit pas une fonction cadentielle, de pédale, de passage ou arpégiante. Ce parcours parallèle ne change ni les fenêtres métriques ni leur partition sélectionnée; il complète les lectures de [H26.d/f](harmonic-return-network-execution.md).

Le noyau est publié par les deux routes existantes MIDI GM1 et MusicXML, sans nouveau détecteur ou registre parallèle. Les preuves restent réutilisables pour évaluer une élaboration proposée en composition.

## Témoin nouveau : prélude BWV 999 entier

Source publique, [Mutopia, arrangement pour guitare en ré mineur, Jakob Bagterp](https://github.com/MutopiaProject/MutopiaProject/blob/2144afd6f52d56c5b6995b8b589ef1268b3139f0/ftp/BachJS/BWV999/Bach_Prelude_BWV999/Bach_Prelude_BWV999.ly), blob Git signalé par le connecteur `018fd9a76b5d2920ad232ee7d00d4229ed90f964`. La source tierce n'est ni modifiée ni exécutée. Les deux flux musicaux `melody` et `bass` complets ont été transférés en texte normalisé (espaces, commentaires et commandes globales écartés) et vérifiés par empreinte FNV-1a 32 bits des flux ASCII : `2994dd94` et `cd3b0943`, 1300 et 602 caractères. L'empreinte Git du fichier entier n'a pas été recalculée localement. Adaptateur local de lecture littérale des hauteurs relatives, graphies allemandes b/h, durées héritées, silences et accords finaux; aucun développement de fermata, aucune interprétation acoustique des cordes ni exécution de LilyPond. Identités de mesure, voix, jeton et note; PPQ 480, 3/4, 43 mesures, 61 920 ticks, 509 attaques, 505 tranches, 301 fenêtres métriques. Les deux flux aboutissent à la même fin, chaque mesure a la durée attendue.

Exécution Python des modules exacts (blobs Git recalculés et identiques à ceux publiés) : `reduction_context.py` `0ca8e9f17507fdf1a6357bf29c40ba8a5e03add5` et `harmonic_reduction.py` `ffd2f3a6f495517b7eb41f5f5f60af92ff7b1dee`. Six projections non simultanées positives; aucune 6/4 métrique sélectionnée sur cette entrée. Chaque projection repose sur quatre tranches de 120 ticks : grave seul puis grave + une note supérieure, jamais plus de deux notes. L'événement grave de 480 ticks reste le même dans les quatre tranches. Les trois attaques supérieures sont aux offsets 120, 240, 360.

| Mesure | Span ticks | Grave / notes supérieures MIDI | Collection candidate | Appuis pairs (mesures) | Figures littérales |
|---:|---|---|---|---|---:|
| 3 | 2880–3360 | 50 / 62,67,70 | sol mineur/ré | 4 | 0 |
| 4 | 4320–4800 | 50 / 62,67,70 | sol mineur/ré | 3 | 0 |
| 10 | 12960–13440 | 45 / 57,62,65 | ré mineur/la | 7,8,9,39 | 0 |
| 19 | 25920–26400 | 40 / 60,64,69 | la mineur/mi | 15 | 0 |
| 30 | 41760–42240 | 40 / 57,60,64 | la mineur/mi | 14 | 0 |
| 39 | 54720–55200 | 45 / 57,62,65 | ré mineur/la | 7,8,9,10 | 0 |

M.7–10 : la succession supérieure la–ré–fa est identique dans les quatre appuis mais la basse ré–do–si bémol–la change les collections accumulées. Le premier appui est ré mineur en position fondamentale; les deux suivants ajoutent une quatrième classe; le dernier est ré mineur en deuxième renversement. La répétition du profil ne suffit donc pas à propager mécaniquement une même lecture sur les quatre appuis. M.10 et m.39 donnent le même profil enregistré et la même basse; m.19 et m.30 donnent une même collection renversée avec des ordres différents. Les appuis pairs ne sont pas déclarés contigus, ni une résolution de voix inférée entre leurs notes.

## Réexécution des cinq témoins précédents

Les cinq entrées de [H26.d/f](harmonic-return-network-execution.md) sont réexécutées avec les mêmes modules actualisés : BWV 846, deux MIDI Rameau, deux MusicXML pédagogiques. 1 277 attaques, 779 tranches, 812 fenêtres, 28 nœuds de retours, profondeur maximale 4, dix 6/4 métriques, 16 liens littéraux, cinq résolutions littérales liées et deux trajectoires décalées projetées, tous inchangés. Le complément grave tenu ne produit aucune projection supplémentaire sur ces cinq entrées. Les six entrées distinctes totalisent 1 786 attaques, 1 284 tranches, 1 113 fenêtres métriques; dix projections métriques et six projections nouvelles par événement grave. Les 16 projections ne constituent pas un décompte de figures littérales nouvelles. Les sorties JSON ont été sérialisées. L'adaptateur BWV 999 n'est pas un lecteur LilyPond natif publié; le terminal ne résout pas GitHub et la CLI globale n'a pas été exécutée. Aucun test automatisé ni changement CI, aucun morceau créé.

## Clôture des sous-périmètres

H26.d : réseau de retours borné à 24 appuis, chevauchements, inclusion directe, arrivée locale et retour sous grave stable, quatre niveaux constatés; clos pour ces relations candidates, non pour une hiérarchie structurelle définitive. H26.f : projections exactes métriques et sur événement grave, coexistence de géométries et traces littérales H07, trajectoires de classes décalées et six témoins entièrement non simultanés; clos pour ces relations. Les excursions ornées irrégulières, appuis sans récurrence, transferts de registre et évaluation des hiérarchies de phrase restent H26.g/h/i et H18/H28/H29. Aucune généralisation à toutes les textures ni certification des fonctions.
