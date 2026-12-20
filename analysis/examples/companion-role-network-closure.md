# M17 — Contre-sujets candidats, transfert de rôles et dialogue motivique

## Savoir et contrat

Sources : [MUTH-304](../../docs/courses/mcgill/MUTH-304.md), Q2, cas annoté BWV 847 (sujet à l'alto, réponse au soprano et contre-sujet à l'alto, puis entrée grave et contre-sujet au soprano), cas BWV 846 des amorces en strette ; [CP-311](../../docs/courses/berklee/CP-311.md), Q2 et imitation rapprochée. Les témoins MIDI sont des études AnaMu existantes, non des devoirs authentifiés. Les preuves de base sont [associations écrites](notated-companion-associations-execution.md), [étendues d'ouverture](opening-extent-alternatives.md), [réponses imitatives](imitative-answers-closure.md) et [fragments](native-fragment-axes-closure.md).

Le réseau réutilise les entrées sélectionnées, les associations de compagnons et le contexte contrapuntique D02 ; il ne redétecte pas un sujet ni ne transforme un fragment en entrée entière. Une occurrence de compagnon est identifiée par l'entrée accompagnée, sa ligne et ses notes. Les liens retiennent :
- transfert de la ligne du sujet, du compagnon, et échange réciproque des affectations, indépendamment de la position verticale ;
- récurrence exacte chromatique ou écrite, couverture par fragments du sujet, appartenance à une autre entrée complète et dernière entrée complète antérieure dans la ligne du compagnon (la distance reste explicite, sans causalité implicite) ;
- disposition verticale et échanges locaux à l'octave, dixième ou douzième fournis par le noyau commun, avec changements de familles d'intervalles ;
- épisodes dissonants D02 liés par identifiants exacts des deux notes et recouvrement temporel, accessibles depuis le rapport d'origine ; aucune requalification automatique de la dissonance ni validation globale de contrepoint renversable ;
- superpositions de portées et de touches des entrées distinctes, y compris partielles, et échanges de noyaux de fragments dans des voix différentes. Le délai, la proportion et le signe de transformation restent accessibles. Le chevauchement réel ne suffit pas à certifier une strette ; un échange distant n'est pas automatiquement un dialogue.

La route MIDI existante partage l'évaluation des transferts de rôles. Ses accompagnements gardent la relation de dérivation, le recouvrement et les comparaisons de disposition existantes. La route de partition ajoute un réseau référencé aux observations sources. Le budget de liens et le statut des recherches sources restent visibles. L'absence de fragment exact n'est pas une preuve d'indépendance thématique.

## Exécution native

[Run 48228721757](https://github.com/leye0/AnaMu/actions/runs/48228721757), checkout 7c11b7ed4b8543be207bd3d8fb1e727c576e71d9, quatre jobs réussis. Commande `python analysis/validation/m17_companion_roles.py` avec paramètres midi, 846, 847, 851. Trois fugues intégrales Humdrum à la révision 5095752e0503c63663f28f4b8d21a5b6ea081a08, blobs contrôlés, trois MIDI pédagogiques existants. Les références et longueurs sont fournies comme dans les preuves M13–M15 ; aucun départ attendu utilisé dans la recherche.

| Fugue | Entrées complètes | Occurrences de compagnons | Associations | Transferts du compagnon | Échanges réciproques | Renversements stricts de registre | Liens de dialogue |
|---|---:|---:|---:|---:|---:|---:|---:|
| BWV 846 | 22 | 277 | 248 | 174 | 23 | 111 | 83 |
| BWV 847 | 8 | 73 | 87 | 61 | 18 | 52 | 19 |
| BWV 851 | 9 | 46 | 42 | 23 | 5 | 18 | 117 |
| Total | 39 | 396 | 377 | 258 | 46 | 181 | 219 |

Les 377 liens d'association et 219 liens de dialogue ont été reconstruits, y compris les intersections de touches par balayage des frontières et les 1 161 usages d'épisodes D02 (620+364+177), sans divergence observée. Les usages ne sont pas autant d'épisodes uniques. Parmi les dialogues, 132 ont un recouvrement effectif (79+19+34), les autres relient des noyaux sans recouvrement. Les recherches sources de compagnons et de fragments se déclarent complètes sous leurs contrats.

### Témoins contrastés

- BWV 847 : aux entrées 4080 puis 27120, un compagnon de onze attaques [75,74,72,70,69,70,72,66,67,69,66] passe de l'alto au soprano avec échange réciproque des rôles, même hauteur absolue du compagnon, et échange écrit à l'octave. Un changement de famille d'intervalle et cinq épisodes D02 de chaque côté sont conservés. L'entrée suivante à 36720 donne une autre réalisation de onze attaques transposée de -7 demi-tons ; le réseau conserve les deux liens distincts. Le passage 11760–15360 au soprano accompagnant la basse et son correspondant 19440–23040 à la basse accompagnant le soprano partagent 18 attaques sur l'axe écrit, avec deux changements de famille. C'est une preuve étendue de redistribution, pas une qualification automatique d'échange exact à l'octave. Deux échanges locaux écrits à l'octave et un à la dixième sont observés.
- BWV 846 : 104 échanges de registre non qualifiés, cinq échanges diatoniques à l'octave avec variations chromatiques et deux locaux à la douzième. Un échange réciproque de dix attaques aux entrées 30960 et 45360 est entièrement compatible avec des fragments du sujet ; deux changements de famille et quatre usages d'épisodes D02 subsistent. 65 occurrences n'ont pas de fragment exact retrouvé, sans conclure à autant de contre-sujets indépendants. Un chevauchement entre entrée complète et amorce aux indices 8/11 dure 840 ticks en touches réelles. Les liens entre fragments des voix 2 et 4 à 2400 ticks de distance ne se chevauchent pas.
- BWV 851 : aux entrées 7440 et 17520, huit attaques du compagnon se retrouvent à -17 demi-tons, avec échange réciproque des voix et renversement de registre, quatre changements de famille et cinq usages d'épisodes D02 ; le compagnon est partiellement compatible avec les fragments du sujet. 89 liens de noyaux de fragments entre voix, dont les liens éloignés ne sont pas des superpositions.
- MIDI CP-311 : 11 associations, toutes couvertes par des fragments du sujet ; huit transferts de compagnon et aucun échange réciproque. Sous le modèle de huit attaques, trois continuations et trois rapprochements récurrents dérivés du sujet ; sous celui de douze, aucune continuation répondant au contrat.
- MIDI MUTH-304/exemple.mid : une continuation, aucune récurrence ni association ; contre-cas de la continuation unique. Sujet-complet-ou-amorce.mid : quatre associations de disposition commune, toutes couvertes par des fragments du sujet. Les 15 associations MIDI ont été parcourues sans divergence de classification des échanges.

## Clôture

M17.a–d sont clos conformément à DEFINITION_OF_DONE : récurrence distincte de simple activité ou continuation unique, compagnons dérivés ou non expliqués, transfert et échange de voix, renversements de registre et contexte des dissonances, chevauchements effectifs et échanges de fragments. Les capacités utilisent les relations partagées et restent réutilisables pour évaluer une réalisation proposée. L'identité obligatoire d'un contre-sujet, le contrepoint double complet selon un style, la fonction formelle et perceptive sont des interprétations qui ne sont pas certifiées par ce réseau ; C20/C21 et M19 restent distincts. Aucun corpus, composition de production, suite de tests ni CI existante modifié.
