# Cellules successives, déplacements et densification

Exécution Python locale sur trois MIDI originaux (empreintes Git recalculées) : MUCO-242 `exemple.mid` `d5fc583485675ca0bf23499b830d9782dbc78ce3` (46 attaques), MUTH-151 `sentence-periode-hybride.mid` `66e784dee30a2c8fccaf8f9f77aa68d1af5c6b38` (148), MUTH-151 `exemple.mid` `01d28b82458c73425e26d8c29ee2522f8824df67` (26). Modules locaux exécutés et vérifiés : `cell_sequences.py` `e795361061dd59c11adf85c37641d7e8148f0465`, `phrase_relations.py` `a43bc3bf15fbd0363cca2c7fd6ff9ded0a029f96`, `cadential_relations.py` `7b8d4c01db93429fbed205b5ee855c97d55bae18`, `tonal_relations.py` `f99888075650a9aa9d9e760e38e0d439aebfa4eb`. Lecture mido, appariement des touches, reconstruction des tranches et des partitions monophoniques; pas de marqueurs interprétés ni de CLI intégrale.

## MUCO-242

Le profil des quatre attaques par temps de la piste 0, canal 0 reste reconnaissable dans six cellules adjacentes, avec déplacements chromatiques +2, −2, 0, +2, −2. Les touches sont alternativement 72/74/76/79 et 74/76/78/81. Le déplacement n'est pas une marche continue : deux inversions de direction et une répétition à même hauteur. Les trois premières mesures contiennent quatre attaques chacune, les trois suivantes huit (quatre sur les temps et quatre intercalaires). Sur la grille des demi-temps, les deux groupes de trois mesures apparaissent séparément, chacun avec déplacements +2 puis −2. La dernière mesure s'arrête au tick 11448, avant sa fin nominale 11520. La ligne secondaire ne fournit aucune relation répondant à cette portée; aucune modulation n'est inférée.

## MUTH-151

Quatre relations sur la grille des demi-temps sont produites dans le comparateur de phrase : deux déplacements chromatiques de −7 demi-tons (8640–10560 et 16320–18240) et deux déplacements diatoniques de +1 degré (3840–5760 et 19200–21120), do–ré–mi puis ré–mi–fa. Le même déplacement chromatique ne convient pas à ces deux derniers cas. La gamme candidate de do majeur est reliée aux trois arrivées de référence aux ticks 6720,14400,22080. Les appuis verticaux aux débuts des cellules sont conservés avec leurs événements. Ces couples restent des déplacements isolés à cette échelle, non des marches harmoniques attestées. Le MIDI harmonique `exemple.mid` ne produit aucun résultat de cellule monophonique répétée sous ce contrat.

Le mécanisme permet de comparer des choix de déplacement et de densification en composition sans imposer un parcours harmonique. Pas de génération de production, changement de CI ou suite de tests.
