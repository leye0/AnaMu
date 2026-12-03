# H07 — inventaire et confrontation des sixtes-et-quartes

## Périmètre et méthode

CM-211, « Trois sixtes et quartes, trois fonctions — 17 novembre 2026 », distingue chiffrage, cadence, passage, pédale et mentionne aussi l'arpégiation. Les études pédagogiques originales CM-211 et MTE-1221 permettent de contrôler les graphies et positions écrites; le corpus Rameau apporte un contre-cas indépendant de ces études. Il ne s'agit pas d'exercices attestés des campus.

Le module `six_four_inventory.py`, blob vérifié `a0e0419581355527071beeccbf0f9b5c182df7b4`, inventorie toutes les collections triadiques exactes {0,5,8}/{0,5,9} relativement au grave. Il regroupe uniquement des tranches contiguës de même basse enregistrée et collection, garde chaque identifiant, et applique les relations existantes sur les tranches originales. Une figure sans fonction soutenue reste une observation sans candidat; le regroupement ne présume ni tenue, ni réduction, ni voix. La position sur la grille explicite de mesure (réutilisation de formal_observations) est distincte de l'accent entendu. Le résultat distingue preuve par lignes et géométrie seule.

## Exécution réelle ciblée

Python/mido sur cinq MIDI existants, 338 attaques, 95 tranches de touches actives. SHA Git des cinq entrées recalculés et conformes. Le nouveau noyau exécuté est identique au blob publié. Corps des fonctions du détecteur, sonority_candidates, pitched_segments, six_four_evidence, six_four_relations, formal_observations et primitives pertinentes reproduits localement; adaptateur MIDI et auxiliaires de profils formels non utilisés par le résultat métrique simplifiés. Le nouveau corps contextual_six_four est également exécuté et ses sorties JSON sérialisées. Ce n'est pas un lancement de la CLI ou une validation globale du moteur : le terminal ne résout pas GitHub. Aucun test automatisé, CI ou morceau nouveau.

| Entrée | Blob Git | Attaques/tranches | Figures / lectures |
|---|---|---:|---:|
| docs/courses/berklee/CM-211/six-quartes-trois-fonctions.mid | 903eba91fc5867c8d6389a128cdbb040e8fef521 | 108/27 | 3/4 |
| docs/courses/udem/MTE-1221/meme-touche-fa-diese-sol-bemol.mid | 17700a57c7d95f4dfb825c63042113fa8970d928 | 64/16 | 1/1 |
| docs/courses/berklee/CM-211/exemple.mid | 76cc32ea5c5752bb5c10b7fde83cab9879f45f6f | 16/7 | 0/0 |
| docs/courses/berklee/HR-213/exemple.mid | 3d8f53e6a5205a34146cbeb06063894123bdc506 | 30/6 | 0/0 |
| corpus/opera/items/mutopia-1035-lesFetesDeRamire-12/score.mid | f2e1ecd1b2af828c370d0605599b43c764daa9f6 | 120/39 | 4/2 |

### Contrôle de partition indépendant

Les MusicXML CM-211 (`4fa8f23ae604769683c07c0c52571f8f680a2672`) et MTE-1221 (`4f35db49cfa37d3c62e23a52f6a9c35d7d7fd094`) ont été lus à leur ref Git, en prenant les notes, durées, voix, changements de curseur backup/forward, sans lire les indications textuelles de fonction. Les SHA-1 des listes canoniques de tuples (attaque, durée, hauteur MIDI), triées avec multiplicité, concordent avec ceux calculés séparément sur les MIDI : CM-211 108 événements, `e8ec67dc8892bec0930002ab635a1790b7ae0ca7`; MTE-1221 64 événements, `24d8461da26a31d85f3a022351bf4858a4ade849`. Concordance de hauteur et temporalité, pas preuve d'identité des voix entre formats; graphies et voix ci-dessous lues dans le XML. La comparaison de partition est externe au détecteur natif MIDI.

| Figure (ticks) | Partition | Évidence |
|---|---|---|
| CM-211 11520–12480 | m.7 temps 1, 4/4 | G2/G3, C4→B3 et E4→D4 ; C majeur suivant m.8 |
| CM-211 29760–30720 | m.16 temps 3 | basse C3→D3→E3 ; collection de C aux extrémités, G/D au milieu |
| CM-211 47040–48000 | m.25 temps 3 | C3 stable, G3→A3→G3, E4→F4→E4 ; C majeur revient. Lecture cadentielle concurrente explicitement affaiblie |
| MTE-1221 9600–11520 | m.6 temps 1 | Ger+6 écrit A♭2/E♭3/C4/F♯4 ; Cm/G puis G, C4→B3 et E♭4→D4, Cm final. Basse G2 réattaquée |

### Répertoire : Rameau, Les Fêtes de Ramire, item 12

Six tranches de 6/4 correspondent à quatre figures, non à six changements harmoniques. 3/8, PPQ 384. Les fenêtres 0–384 et 4608–4992 regroupent deux tranches chacune, sans identifiant de note commun aux deux. Elles ne sont donc pas des notes tenues.

| Figure | Place dans la mesure | Résultat |
|---|---|---|
| 0–384 | premier temps, dernière tranche au deuxième | D/A vers A à 384 : 4→3 et 6→5 sur lignes, sans arrivée tonique confirmée |
| 1536–1728 | troisième temps | A/E, aucune fonction locale dans le modèle, figure conservée |
| 4608–4992 | premier temps | D/A réattaqué, résolution non simultanée hors modèle, figure conservée |
| 6144–6336 | troisième temps | D/A vers A, géométrie seulement, pas de preuve par lignes |

Le même chiffrage apparaît à plusieurs places métriques; une position forte ne constitue pas à elle seule une fonction cadentielle. Le détecteur n'affirme pas l'accent perçu. Total : huit figures, six avec au moins une lecture candidate, deux non classées, sept lectures candidates (deux dans la même figure de pédale). Les trois fonctions ciblées sont vérifiées sur des comparateurs contrastés, en majeur et mineur, avec preuve écrite, contre-cas et réattaques de répertoire. L'arpégiation exacte à changement de basse est implémentée mais sans témoin positif trouvé; l'arpégiation non simultanée, les résolutions décalées, les graphies dans le parcours natif et la CLI complète restent à traiter. Le périmètre n'est pas déclaré complet à 100 %. Les opérations sont réutilisables pour évaluer une réalisation proposée.
