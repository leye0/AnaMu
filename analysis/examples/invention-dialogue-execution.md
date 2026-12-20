# C18 — Dialogue model-relative, fragments, séquences et rôles
## Exécution musicale
[Run 48234382359](https://github.com/leye0/AnaMu/actions/runs/48234382359), commit `208f1c480be7709f43b1e84398818a7139d29019`, job 148065738179 inspecté. Quatre partitions intégrales du [corpus Humdrum épinglé](https://github.com/humdrum-tools/inventions/tree/93183f6fdb9ab7aa1fa601e3aa200b40763469cf/kern), téléchargement temporaire avec vérification des blobs. Modèles explicites: BWV 772, 7 attaques du dessus; BWV 779, 5 attaques du dessus; BWV 787, 7 attaques du dessus; BWV 794, 6 attaques de la voix centrale. Ce sont des fenêtres d'analyse, pas des découpages thématiques exclusifs.

| Œuvre | Attaques | Sites distincts | Relais sans coactivité | Transferts coactifs | Réciprocités de compagnon | Séquences liées |
|---|---:|---:|---:|---:|---:|---:|
| BWV 772 | 453 | 204 | 9 | 66 | 0 | 227 |
| BWV 779 | 595 | 52 | 23 | 2 | 1 | 99 |
| BWV 787 | 563 | 295 | 12 | 144 | 0 | 310 |
| BWV 794 | 563 | 93 | 27 | 40 | 5 | 54 |

Les deux axes de fragments et les deux recherches de séquences ont terminé pour chaque pièce; aucun site groupé exclu. BWV 772: les sites 0 et 1 réalisent les sept attaques du modèle dans les deux voix, avec 120 ticks entre les extents; une séquence de trois attaques descend de cinq demi-tons aux ticks 4320–5760. BWV 779: sites 22/23, retour du modèle complet avec permutation de rôle et témoins de compagnons récurrents des deux côtés, séparation de 240 ticks. BWV 787: sites 82/89, relais contigu d'un noyau de trois attaques entre grave et dessus, associé à l'arrivée candidate 2; 8 transferts liés à des arrivées. BWV 794: sites 29/30, motif de six attaques et compagnon récurrent dans les deux directions, 600 ticks de coactivité; 5 transferts liés à des arrivées. 690 liens de chemins avec cellules motiviques au total, chaque chemin pouvant être compté selon les deux axes. Les sites de 3 attaques sont des hypothèses concurrentes et peuvent se recouvrir.

## Contrat et intégration
`notated_dialogue.py`, observation `notated_motif_dialogue` dans `score-entries --thematic-variants`. Réemploi des entrées, du comparateur affine de fragments, des chemins de séquences, du réseau de compagnons et des arrivées. Identités exactes de notes, même noyau de référence d'au moins trois rangs, groupes consécutifs de débuts distincts; distinction des relais, chevauchements et activité effective. Une réciprocité indique des compagnons attestés dans les deux dispositions, non nécessairement le même contre-sujet. Les liens d'arrivée sont des positions et non des fonctions d'épisode démontrées. Les recherches bornées exposent leur statut. La délimitation autonome des thèmes et l'interprétation causale/esthétique ne sont pas établies. Aucune source musicale modifiée ni génération.
