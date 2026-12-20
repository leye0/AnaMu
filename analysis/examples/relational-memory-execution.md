# Rappel relationnel : quatre études existantes

Départ : 6254a198a93d5643173415c1008cbd89c753e0b6. Exécution Python du nouveau module relational_memory.py (blob 452c3052489e27a154424dc838a18145699c1999) et du module existant melodic_relations.py intégral (blob 00dd0e35bd61ec9d2bd28169dfb6b12569c0bf35). Entrées MIDI complètes, récupérées par le connecteur et vérifiées par git hash-object :

| Entrée | Blob Git | Attaques |
|---|---|---:|
| docs/courses/berklee-online/OCOMP-250/exemple.mid | 82fe0ad301e5d1a49cc4a3612e8971419e8ed39c | 48 |
| docs/courses/mcgill/MUTH-304/sujet-complet-ou-amorce.mid | 3b4ae2be764a5a3d0fc360dc18636e7481fc9ddd | 45 |
| docs/courses/berklee/CP-311/exemple.mid | ee84a47a5496a84d53dee6a844a0a54a215e3997 | 44 |
| docs/courses/mcgill/MUCO-242/exemple.mid | d5fc583485675ca0bf23499b830d9782dbc78ce3 | 46 |

Total 183 attaques, toutes dans les partitions monophoniques admissibles ; 480 ticks/noire pour chaque fichier. Lecture locale par mido, FIFO piste/canal/clé, identifiants piste/événement, filtre monophonique équivalent à monophonic_source_lines. Aucun appariement restant. Le lecteur midi_io et le pipeline analyse intégral n'ont pas été exécutés (clonage direct indisponible, transfert manuel vérifié par empreintes). Les deux noyaux ont réellement tourné ; JSON strict de 134433, 132996, 61748 et 94435 octets. Le raccord publié appelle le vrai monophonic_source_lines existant. Aucun test unitaire/intégration, CI ni génération.

## Contrat et comparaison

Un index de signatures canoniques sous inversion et mise à l'échelle temporelle fournit les témoins, filtrés par date de dernière attaque historique de la suite strictement antérieure au début du contexte interrogé. compare_realizations vérifie la transformation exacte sur le contexte seulement, en distinguant les gates. Le même signe, décalage et rapport rationnel projettent les attaques de la suite historique dans le contexte courant ; pas de sélection par la suite observée. Les contextes constants sont exclus, les silences étendus coupent les segments. Une suite incomplète est censurée, pas considérée fausse. Aucun changement de tempo en secondes n'est inféré. Les périmètres sur une même population sont littéral même partition (L), littéral toutes partitions (LT), affine même partition (A), affine toutes partitions (AT). La variante littérale est le cas identitaire de ce module, non l'intégralité du détecteur memory_context. Fréquences et preuves conservées, pas de probabilité ni de score perceptif. Blocage explicite par budget, aucun blocage dans ces exécutions. Le noyau accepte les rapports non unitaires mais aucun témoin non unitaire n'a été rencontré sur les quatre études : l'augmentation/diminution n'est donc pas démontrée musicalement ici.

## Résultats sur les contextes de quatre attaques

N = requêtes évaluables ; chiffres suivants = nombre de requêtes avec la suite réelle parmi les candidats (pas une décision de choix unique).

| Étude | Suite | N | L | LT | A | AT |
|---|---:|---:|---:|---:|---:|---:|
| OCOMP-250 | 1 | 24 | 12 | 12 | 16 | 16 |
| OCOMP-250 | 3 | 12 | 6 | 6 | 8 | 8 |
| MUTH-304 | 1 | 21 | 13 | 13 | 13 | 16 |
| MUTH-304 | 3 | 10 | 6 | 6 | 6 | 6 |
| CP-311 | 1 | 28 | 0 | 0 | 0 | 12 |
| CP-311 | 3 | 20 | 0 | 0 | 0 | 8 |
| MUCO-242 | 1 | 38 | 4 | 4 | 8 | 8 |
| MUCO-242 | 3 | 34 | 2 | 2 | 4 | 4 |

Suite 1 : L 29/111, AT 52/111 ; AT soutient 54 requêtes évaluables, dont 52 retrouvent la suite (toutes uniques parmi les candidats). Suite 3 : L 14/76, AT 26/76 ; AT soutient 30 requêtes évaluables, dont 26 exactes et uniques. Les contextes de huit attaques ne trouvent aucune continuation historique complète admissible pour ces études : 42 requêtes évaluables pour suite 1 et 32 pour suite 3, zéro support. Ne pas assimiler l'abstention à une erreur. Les chiffres ne sont pas un benchmark de généralisation ; les miniatures pédagogiques ont des récurrences contrôlées.

## Preuves ponctuelles

OCOMP-250 : le contexte de flûte [72,69,67,72] à [0,480,960,1440] devient [60,63,65,60] à [9600,10080,10560,11040] dans la clarinette. Signe -1, offset 132, échelle 1. La suite projetée de trois attaques relatives [(480,57),(960,60),(1440,58)] est exactement jouée. Un seul candidat distinct ; plusieurs témoins peuvent corroborer une suite. Le premier contexte et sa suite sont strictement antérieurs au second. Comptage : 16 témoins en mouvement contraire pour contexte 4/suite 1, 8 pour suite 3 (chaque paire requête-témoin compte, non 16 motifs uniques).

MUTH-304 : contexte du premier canal [60,64,67,64] aux ticks [0,240,480,720], réponse [72,76,79,76] aux ticks [1440,1680,1920,2160]. Transposition +12 ; continuation relative [(240,74)] retrouvée. La réponse tronquée ne fournit pas forcément une suite de trois attaques dans le segment ; l'extension à trois n'ajoute aucun résultat exact au rappel littéral. Les censures ne démontrent pas une phrase achevée ou inachevée perceptivement.

CP-311 : contexte [60,62,64,67] à [0,480,960,1440] dans canal 0, retour [48,50,52,55] à [3840,4320,4800,5280] dans canal 2. Transposition -12 ; suite relative [(480,53),(960,52),(1440,50)] exactement retrouvée. Aucun soutien littéral ou affine intra-partition sur les requêtes évaluables ; le gain dépend conjointement de la transformation et du transfert entre partitions.

MUCO-242 : [72,72,74,72] aux ticks [5760,6000,6240,6480] devient [74,74,76,74] aux ticks [7680,7920,8160,8400]. Transposition +2 ; suite de trois attaques [(240,78),(480,78),(720,81)] confirmée. À la fin du segment, [76,76,79,77] à [10560,10800,11040,11280] soutient deux projections [(240,70)] et [(240,74)], un témoin chacune ; suite réelle censurée. Pour suite 3, à [10080,10320,10560,10800], contexte [74,72,76,76] : deux suites [(240,79),(480,77),(720,70)] et [(240,79),(480,77),(720,74)], également censurées. Au total une requête ambiguë pour suite 1, trois pour suite 3 dans ce fichier, toutes censurées (les compteurs d'ambiguïté incluent les censures). Même un rappel exact du contexte ne garantit donc pas l'unicité de la suite.

## Limites et suite

Les transformations exactes ne sont ni des thèmes ni des réponses tonales à intervalles ajustés. Le rappel ne projette pas les gates, l'harmonie ou le timbre ; il ne choisit pas une suite pour composer. Les attentes harmoniques restent séparées, en attendant une interaction qui respecte les voix concurrentes et les notes tenues. Les mécanismes de fragmentation et d'ornementation exigent des alignements partiels justifiés, non un seuil de similarité arbitraire. Démonstration du facteur temporel non unitaire encore à obtenir sur un exemple réellement admissible.
