# H25/H39 — Grilles blues et formules de retour jazz

## Matière et mécanisme commun

Les fiches HR-112 (dominantes secondaires, ii associés, résolution, blues), ISKB-211 (accompagnement et forme blues), HR-211 Q1/Q3 (substitution et accord-gamme), HR-213 Q2 (ii associé et destination), et le lot McGill MUJZ 225/226 (structure harmonique, expression et histoire du blues) fondent la portée. Les notices attestent les familles ; les critères opérationnels sont une formalisation AnaMu bornée, pas un syllabus détaillé. Les MIDI pédagogiques HR-112 et ISKB-211 illustrent des progressions tonales, pas un chorus de blues attesté.

Le module `jazz_idioms.py` reçoit les déclarations décodées par H27, leurs intervalles de validité et la grille de mesures explicite. Il conserve les coordonnées écrites, basses déclarées et identifiants de symboles ; les répétitions identiques peuvent être regroupées sans perdre leurs sources. Les déclarations concurrentes, non interprétées ou non contiguës interrompent un chemin. Les qualités majeure, mineure et de dominante proviennent des degrés effectivement décodés, pas du nom du genre. Le noyau n'exige pas qu'une septième de dominante conduise à une tonique par quinte : I7/IV7 peuvent être des appuis de blues.

- Une fenêtre candidate de douze mesures consécutives et complètes exige les appuis I aux positions 1, 7, 11, IV à 5 et V ou ii à 9. Elle distingue le IV précoce, la prolongation du IV et du I, et la terminaison sur V7. Les alignements chevauchants sont conservés ; une récurrence à exactement douze mesures fournit une preuve de phase supplémentaire. Pas d'élection automatique du chorus ni de reconnaissance universelle du blues.
- Les formes ii–V–I et ii–subV–I sont des arrivées candidates. Un turnaround exige une préparation supplémentaire : I ou iii, vi ou VI7 (ou bIII7), ii, V ou subV, I. Les symboles, qualités et racines restent explicites ; ni substitution historiquement intentionnelle ni fonction définitive ne sont inférées.
- Les classes b3/b5/b7 relatives au centre candidat sont localisées dans les tranches de la mélodie et reliées au symbole réellement actif. Elles peuvent être chordales ou non ; aucune intonation expressive ni blue note perçue n'est établie. Les observations réapparaissant dans des fenêtres concurrentes ne sont pas des attaques indépendantes.
- Intégration additive au détecteur `score_notation_context` sous `declared_jazz_idioms`, avec les concepts existants `harmony.written_symbol_context`, `harmony.formula_variants`, `harmony.jazz_guide_arrivals`. Le noyau de relations peut aussi comparer des plans harmoniques proposés sans générer de musique.

## Exécutions réelles

[Premier run 47261326383](https://github.com/leye0/AnaMu/actions/runs/47261326383), commit `ab21b598613133f47caec742ec930191fd83ea93`, et [second run 47261434615](https://github.com/leye0/AnaMu/actions/runs/47261434615), commit `3dd1e1d97b7fd216187fc6c1977cf68c2ab50f05`, réussis ; journaux musicaux lus. Le script existant H27 récupère les mêmes partitions publiques épinglées et vérifie les empreintes Git. Aucune acquisition supplémentaire, aucune source ajoutée au dépôt. Voir [provenance et modalités](harmony-symbols-repertoire-execution.md). Sept sources acceptées (2 200 attaques), dix abstentions inchangées ; cinq sources avec symboles. Les trois témoins positifs passent aussi le détecteur intégré. Joplin (sans symboles) passe le noyau ciblé, non le détecteur global.

| Source | Fenêtres blues | Arrivées ii–V–I | Turnarounds |
|---|---:|---:|---:|
| West End Blues (King Oliver) | 5 | 0 | 0 |
| Honeysuckle Rose (Fats Waller) | 0 | 4 | 2 |
| Jeanie with the Light Brown Hair (Stephen Foster) | 0 | 1 | 0 |
| Alexander's Ragtime Band | 0 | 0 | 0 |
| Limehouse Blues | 0 | 0 | 0 |
| BWV 66.6 et Maple Leaf Rag (sans symboles) | 0 | 0 | 0 |

### West End Blues

Centre candidat mi bémol. Indices de mesure natifs 2–13 (ticks 40320–524160) puis 14–25 (524160–1008000) : les deux fenêtres sont adjacentes à douze mesures, commencent leurs mesures 5/7/9/11 sur les appuis attendus, prolongent IV et I respectivement aux mesures 6 et 8 et finissent sur V7. La seconde présente IV7 dès la mesure 2. Première grille : Eb, Eb, Eb, Eb7, Ab7, Ab7, Eb, Eb, Bb7, Bb7, Eb, Eb/Bb7. Les qualités dominantes dans la première fenêtre se répartissent en 1 I7, 2 IV7, 3 V7 par position de mesure (pas six événements indépendants). La seconde a 1 I7, 3 IV7 et 3 V7. Les alternatives débutant aux indices 3, 24 et 25 restent visibles : 3 et 25 perdent les prolongations attendues aux mesures 6/8 ; 24 conserve les appuis mais chevauche le début 14 et n'a pas de pair à douze mesures. Deux fenêtres adjacentes étayées ne suffisent pas à certifier toutes les frontières de chorus. La première fenêtre relève quatre occurrences note/symbole de b3 et trois de b7 ; la seconde cinq de b3 ; aucune b5 dans ces fenêtres. Ce sont des classes écrites, non des jugements sur l'intonation blues.

### Honeysuckle Rose et contre-cas

En fa, ticks 161280–282240 et 887040–1008000 : F–Dm–Gm–C7–F, deux formules I–vi–ii–V–I. Quatre arrivées ii–V–I, dont deux incluses dans les turnarounds : les preuves ne sont pas indépendantes. Le parcours écrit linéaire sans développement des reprises est celui de H27. Foster, ticks 184–200 : Dm–G7–C en do, une arrivée sans le contexte de départ et de vi exigé pour un turnaround. Limehouse Blues ne satisfait pas le squelette malgré son titre ; l'absence de candidat n'est pas un verdict de genre. Les sources sans symboles ne prouvent pas l'absence de ces structures.

## Limites et suite

H25 et H39 atteignent le palier 60 % après intégration et exécution ciblée. Les variantes de blues mineur, de jazz blues avec ii à la mesure 9, les VI7/bIII7 et subV dans les turnarounds sont des branches opérationnelles non encore attestées ici. Il reste à trouver des grilles contrastées, à relier la forme aux frontières et à la mélodie, à confronter les symboles aux voicings réellement joués et à relier cette route écrite à la route MIDI existante. Les formes non douze mesures, l'harmonie de blues hors grille, l'histoire et la perception ne sont pas couvertes. Aucune suite de tests, aucun changement de CI et aucune composition produite.


## Extension — Variantes de grilles et chaînes de dominantes (4 décembre 2026)

Les mêmes connaissances de HR-112, HR-211 Q1/Q3, HR-213 Q2 et MUJZ 225/226 sont approfondies : le noyau sépare désormais les préparations mineures, demi-diminuées et diminuées d'après leurs degrés effectivement déclarés. La neuvième mesure d'une grille candidate peut être V, ii, subV ou bVI–V dans une famille mineure ; plusieurs routes compatibles sont conservées. L'opérateur compare deux fenêtres de douze mesures contiguës par positions homologues, racines relatives, qualités, degrés et proportions temporelles. Le maintien des racines n'implique donc pas une identité de rythme harmonique. Les chaînes de deux dominantes successives distinguent les mouvements de quarte ascendante et de demi-ton descendant compatibles avec la substitution tritonique. Le mouvement de racine ne certifie ni la substitution intentionnelle ni la résolution des voix ; les classes de notes-guides de chaque relation locale restent accessibles.

[Run 47350373326](https://github.com/leye0/AnaMu/actions/runs/47350373326), commit `1b5ba0be6ebff7afcf64cdfa736127f30681331f`, réussi, journaux examinés. Neuf partitions supplémentaires du même corpus OpenEWLD, révision `ec03cbd809ca5296ee708591b970d0423dcbe31c`, avec empreintes Git blob explicites dans le script existant. Sept nouvelles sources sont acceptées et deux refusées (Dinah : déclaration MIDI invalide ; Nobody Knows You When You're Down and Out : XML invalide). Aucune modification ni réparation silencieuse du corpus ; aucune source ajoutée au dépôt. Total : 26 sources examinées, 14 exécutées, 12 abstentions, 2 924 attaques. Le détecteur intégré est exécuté sur toutes les sources acceptées de moins de 501 tranches ; Joplin reste un parcours ciblé. Le workflow commun a aussi réussi ([47350373177](https://github.com/leye0/AnaMu/actions/runs/47350373177)), mais ses résultats ne sont pas utilisés comme preuves de ces mécanismes.

| Source ajoutée acceptée | Attaques | Destinations de dominante | Chaînes | ii–V–I |
|---|---:|---:|---:|---:|
| Tin Roof Blues | 138 | 9 | 2 | 0 |
| See See Rider | 85 | 7 | 1 | 0 |
| Trouble in Mind | 53 | 7 | 2 | 1 |
| Oh, Lady Be Good! | 67 | 6 | 0 | 0 |
| Squeeze Me | 136 | 28 | 13 | 1 |
| Fascinating Rhythm | 147 | 8 | 2 | 2 |
| Black and Blue | 98 | 8 | 2 | 0 |

Totaux sur les quatorze sources : 101 relations de destination, 22 chaînes candidates, 9 ii–V–I, 2 turnarounds, 5 fenêtres de blues, 1 comparaison de grilles. Ces observations se recouvrent ; elles ne sont pas des événements indépendants.

### Deux réalisations contiguës de West End Blues

Indices natifs de mesures 2–13 et 14–25, même centre mi bémol, dix profils de mesures inchangés sur douze. Mesure 2 : Eb majeur sur toute la mesure devient Ab7 sur toute la mesure (quick IV). Mesure 12 : Eb puis Bb7 dans les deux cas, mais la frontière passe de 1/2 à 5/8 de la mesure ; la dominante occupe donc 3/8 au lieu de 1/2. Le noyau distingue la transformation de racine et qualité de la transformation du rythme harmonique. Les cinq fenêtres et leurs alternatives de phase restent présentes. Aucun autre blues à douze mesures répondant au contrat strict ne ressort des nouvelles sources ; le titre Tin Roof Blues ne suffit pas.

### Chaînes chromatiques dans le jazz

- Fascinating Rhythm, ticks 1028160–1088640 : Bb7–A7–Dm, mouvement chromatique descendant puis quarte ascendante, compatible avec subV de A suivi de V de ré mineur. La chaîne G7–C7–F (1189440–1290240) sert de contraste ordinaire.
- Black and Blue, ticks 544320–645120 : Ab7–G7–C ; ticks 917280–1008000 : F7–E7–Am. Les deux mouvements initiaux sont compatibles avec une substitution tritonique vers la dominante suivante ; la destination finale est majeure puis mineure. Pas de preuve de résolution des guides individuels.
- Squeeze Me : treize chaînes candidates ; notamment G7–C7–F, ticks 40320–120960 et 120960–181440. See See Rider et Trouble in Mind : D7–G7–C, avec deux occurrences dans le second morceau. Tin Roof Blues : C7–F7–Bb7 aux ticks 806400–927360 et 1290240–1411200. La destination peut elle-même rester de qualité dominante : ne pas imposer une fermeture sur tonique majeure.

### Limites

Les branches blues mineur, ii demi-diminué et neuvième mesure par bVI ou subV, ainsi que les turnarounds VI7/bIII7/subV, n'ont pas de nouveau témoin positif explicitement vérifié dans les résumés. Les exemples de chaînes chromatiques ne certifient pas une réharmonisation de turnaround. Les identités de composition et de chorus ne sont pas déduites des comparaisons ; l'intonation des blue notes et les voicings sonores restent inconnus. H25 et H39 demeurent à 60 % malgré la progression opérationnelle. La prochaine étape est de confronter les variantes mineures et les réharmonisations à des grilles annotées plus diversifiées, puis de relier les déclarations aux réalisations MIDI et à la forme. Aucun changement de CI, nouveau morceau ou suite de tests.
