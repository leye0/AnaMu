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
