# C13 — Conduite tonale écrite : destinations, retards et lectures concurrentes

## Matière et périmètre

[CM-211 Q1/Q3](../../docs/courses/berklee/CM-211.md) : conduite des voix et fonctions candidates à l'échelle de la phrase, avec traitement des sensibles selon le style. [MUTH-251 et CM-211](local-reduction-context.md) et [notation](notation-execution.md) : graphies, destinations, broderies et arrivées harmoniques contrastées. Les opérations communes de `tonal_relations` et `chromatic_relations` fournissent les candidats de dominante et de septième diminuée ; `tonal_voice_paths` les rapporte aux identités écrites des notes et à leurs continuations. Pas de théorie concurrente pour la composition.

Pour chaque note susceptible de porter une sensible ou une septième de dominante, conserver l'ancrage, la graphie, la note contiguë précédente, la tenue dans l'ancrage, la destination écrite, le déplacement enregistré, les réattaques/intermédiaires et le contexte vertical à l'arrivée. Le prédécesseur contigu n'est pas par lui-même une préparation consonante. La septième de V vise le troisième degré majeur ou mineur ; la sensible vise la tonique candidate. Les lectures diminuées conservent les quatre destinations par classes de hauteurs, avec compatibilité de la graphie complète lorsqu'elle est disponible. Les autres dominantes candidates de destination sont explicites ; une verticale compatible avec la tonique peut aussi servir de dominante ailleurs.

La recherche est bornée par défaut à quatre attaques contiguës sur une même ligne explicitement identifiée (temps maximal optionnel) et s'arrête aux silences, chevauchements et accords-barrières. Distinguer le premier objectif écrit compatible, le retour ultérieur et les cibles enharmoniques non conformes. Un déplacement d'octave compatible n'est pas une résolution conjointe littérale. Les paires de guide-tons distinctes sont reliées lorsque leurs ancrages de même dominante se recouvrent et leurs premières destinations écrites coïncident. Le rapport de contrepoint écrit et score-entries partagent cette opération ; les preuves de la dissonance, de la préparation et des épisodes ornementaux C08–C10 restent consultables dans le même rapport par identités de note. Une destination ne suffit ni à inférer la tonalité globale ni à imposer une règle stylistique.

## Exécution musicale native

[Run 48077177210](https://github.com/leye0/AnaMu/actions/runs/48077177210), job 147515144037, commit d83b66aa6c306c49d27307516def2c808102bffe. Les quatre fugues existantes du Clavier bien tempéré I (BWV 846–849) proviennent du corpus humdrum-tools/bach-wtc-fugues au commit 5095752e0503c63663f28f4b8d21a5b6ea081a08 ; les blobs sont vérifiés par le parcours `analysis/validation/c13_native.py`. Pas de morceau fabriqué, pas de test ni de modification de CI existante. Le [parcours général sur main consolidée](https://github.com/leye0/AnaMu/actions/runs/48077287053), job 147515515226, commit d9a05402fabe26b421c9e763cc4b5ec1a83e0366, a également produit cinq rapports avec code 0. Ce dernier vérifie les routes générales, pas une seconde validation spécialisée de C13.

| Fugue | Événements source | Candidats | Premiers pas immédiats | Premiers pas différés | Paires de guide-tons |
| --- | ---: | ---: | ---: | ---: | ---: |
| BWV 846 | 733 | 118 | 50 | 20 | 15 |
| BWV 847 | 747 | 46 | 13 | 6 | 2 |
| BWV 848 | 1414 | 90 | 32 | 14 | 19 |
| BWV 849 | 1326 | 200 | 82 | 37 | 13 |
| Total | 4220 | 454 | 177 | 77 | 49 |

Sur 454 lectures, 345 de sensible et 109 de septième, dont 40 lectures de sensible diminuée (9 graphies complètes concordantes), 13 lectures partageant un patient avec un autre rôle ou ancrage. 158 lectures ont une tenue jusque dans l'ancrage. 182 n'ont aucune cible chromatique dans la fenêtre ; ce n'est pas un verdict de faute. Les chemins donnent 177 premiers pas immédiats, 77 premiers pas différés, 9 premiers déplacements de registre immédiats et 8 différés, 77 retours après une destination déjà atteinte et 2 cibles enharmoniques non conformes. Parmi les paires de guide-tons, 46 ont deux pas littéraux. Les 165 correspondances à une triade cible et 16 destinations compatibles avec vi en majeur comptent les chemins et alternatives, y compris les retours. Les compteurs ne sont pas des taux de conformité ni des événements indépendants.

## Résultats musicaux examinés

- BWV 846, tick 6240 : G7 sans quinte, si (spine:4 ligne 58) monte à do et fa (spine:3 ligne 57) descend à mi, lignes 59, mais destination la–do–mi et non do majeur. Les deux tendances se réalisent sans arrivée tonique attendue ; lecture de détournement compatible, sans verdict sur la tonalité. Le do ultérieur ligne 61 est un retour après la première destination, non une résolution différée supplémentaire.
- BWV 846, 8640–8880 : fa (spine:3 ligne 79) réattaqué ligne 84 puis mi ligne 85, tandis que si (spine:2 ligne 83) monte à do ligne 85. Collection do–mi–sol, do à la basse. Le chemin depuis fa79 diffère du pas immédiat depuis fa84 ; les deux ne sont pas deux septièmes indépendantes.
- BWV 846, 38880–39360 : fa dièse (spine:1 ligne 352) vers sol ligne 357, avec une attaque intermédiaire ligne 354 ; sol–si–ré présent à la destination. Un premier objectif différé est distingué d'un retour après résolution.
- BWV 846, 21960–22080 : [ré, fa, sol dièse, si] fournit quatre cibles chromatiques do, mi bémol, fa dièse, la. La graphie complète appuie sol dièse comme fondamentale diminuée ; spine:2 ligne 208 monte d'un demi-ton à la ligne 210 et la–do–mi est présent. La lecture ré→mi bémol (spine:1 ligne 208) n'a ni graphie complète compatible ni destination dans la fenêtre.
- BWV 847, tick 30720 : deux pas littéraux simultanés vers une collection de sol mineur (spine:3 ligne 240 et spine:2 ligne 241 vers lignes 243). Le noyau conserve le mode de destination séparément de l'identité du centre global.
- BWV 848, spine:3 lignes 179→182 : cible de dominante de la bémol, déplacement de -11 demi-tons et -6 degrés écrits, même classe de destination que la sensible ascendante mais pas un pas conjoint ; la bémol–do présent.
- BWV 849, spine:5 lignes 391→403 : deux demi-tons descendants mais deux degrés écrits, graphie incompatible avec la résolution conjointe de septième ; une cible écrite avait déjà été atteinte ligne 394. Ce retour enharmonique ne doit pas être promu en résolution différée.

## Clôture et limites

C13 est opérationnel et démontré dans le périmètre des tendances tonales de voix écrites explicites, de leurs destinations directes/différées/déplacées, des alternatives orthographiques et harmoniques et du raccordement des guide-tons. Le même opérateur évalue une réalisation proposée. Le profil conditionnel n'est pas un barème de toutes les écoles de contrepoint : transfert de résolution entre voix non identifiées, réductions à horizon libre, contexte de style historique et exceptions comme jugements prescriptifs restent des extensions. Aucun diagnostic de faute n'est inféré d'une absence de cible bornée.
