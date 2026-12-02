# Géométrie harmonique, triades augmentées et appui modal — 2 décembre 2026

## Matière et opération

CM-211, « Trois sixtes et quartes, trois fonctions » et atelier sonore du 18 novembre : le 6/4 est un chiffrage de basse, pas une fonction. MUTH-251, « Triade augmentée et division symétrique », distingue trois lectures et la continuation. HR-214, « Centre modal ré dorien et pédale », demande de comparer collection, basse, degrés caractéristiques et fin de phrase. Ces exemples sont des études AnaMu existantes, pas des devoirs institutionnels ou des œuvres transcrites.

- `harmonic_geometry.py` (blob `bd2da76ea062de5d6ddd23e589e875bba09c02e0`) complète le noyau partagé `six_four_relations` sans le réécrire : une lecture par famille avec preuve par lignes si disponible, sinon géométrie des classes et du grave. Le retour d'une collection n'atteste pas le retour individuel des voix. La lecture arpégiante repose seulement sur collection identique et changement de basse.
- La triade augmentée garde trois fondamentales compatibles, deux destinations triadiques parsimonieuses et deux destinations possibles de V augmenté par fondamentale. Les classes communes, ajoutées et retirées sont explicites. Une destination après une autre collection n'est pas une résolution directe.
- `modal_bass_context.py` (blob `e9e36850326e1e3c673fce0e361e4748cee23b13`) réutilise `persistent_bass_support`, les noms de rotations et la gamme diatonique communs. Il compare les sept modes conditionnés par le grave, les autres centres partageant la collection, attaques uniques et durées actives. Il rapproche les appuis séparés par des silences brefs, sans inventer de continuité. Quatre noires cumulées de support et cinq classes au moins, écart au plus un quart de noire entre segments adjacents de même hauteur/partition.

## Exécution musicale

Python/mido local sur quatre MIDI existants, SHA Git recalculés et conformes, 258 attaques et 120 tranches actives (14 segments). Les deux noyaux exécutés sont identiques à ceux publiés. L'adaptateur local reproduit la construction des tranches actives et lignes source; `voice_leading.py` (`580ca1443f70dc4dfc92dd2bed265fedbd14338a`) et `bass_support_relations.py` (`7d3a44cb0861bf19427c7701fcdf647ea36e773f`) copiés et vérifiés intégralement, extraits nécessaires des autres primitives reproduits. L'intégration dans les détecteurs natifs est effectuée dans le dépôt, mais la CLI complète et la compilation globale du référentiel ne sont pas exécutées (résolution DNS GitHub indisponible au terminal). Résultats JSON sérialisables. Aucune suite de tests ou CI modifiée.

| MIDI sous docs/courses/ | Blob vérifié | Attaques / tranches |
|---|---|---:|
| berklee/CM-211/six-quartes-trois-fonctions.mid | 903eba91fc5867c8d6389a128cdbb040e8fef521 | 108 / 27 |
| udem/MTE-1221/meme-touche-fa-diese-sol-bemol.mid | 17700a57c7d95f4dfb825c63042113fa8970d928 | 64 / 16 |
| mcgill/MUTH-251/exemple.mid | eeba8bf3a0337b88424b4014a722d202befcf760 | 22 / 5 |
| berklee/HR-214/exemple.mid | ba02e2c01adf996765433944420a868f5a756d28 | 64 / 72 |

### 6/4 : quatre figures, cinq lectures candidates

- CM-211 11520–12480 : basse sol3, quarte do4→si3 (alto), sixte mi4→ré4 (soprano); G puis C. Lecture cadentielle soutenue par lignes et collection.
- CM-211 29760–30720 : basse do3→ré3→mi3, deux mouvements de +2; les collections extérieures sont C majeur. Lecture de passage.
- CM-211 47040–48000 : basse do3, retour exact aux lignes antérieures; sol3→la3→sol3 et mi4→fa4→mi4. Lecture de pédale soutenue; une lecture cadentielle concurrente est explicitement plus faible.
- MTE-1221 9600–11520 : Ger+6, Cm/G puis G puis Cm. Quarte et sixte descendent dans ténor et alto, arrivée mineure compatible; preuve supplémentaire à [lectures chromatiques](chromatic-context-execution.md), non un nouveau témoin allemand.
- Projection des mêmes quatre figures sans correspondance de lignes : les mêmes familles géométriques sont retrouvées, sans preuves de mouvement individuel. Il ne s'agit pas d'un autre MIDI ni d'un témoin indépendant. Aucun 6/4 rapporté dans les deux autres fichiers; pas de témoin positif d'arpégiation.

### Triade augmentée

MUTH-251 0–1920 : {C,E,G♯}, fondamentales candidates 0,4,8; aucun successeur triadique immédiat. B°7 à 1920–3840, C majeur à 3840–5760. La lecture de fondamentale C reçoit une destination différée compatible avec abaissement de la quinte augmentée (classes 0,4 communes, 8 retirée, 7 ajoutée), sans mouvement individuel établi ni fonction affirmée. Toutes les autres destinations sont conservées comme possibles mais non observées dans cette fenêtre. Le fichier est vérifié, levant le manque de témoin pour la symétrie; la résolution directe et la diversité des destinations restent à confronter.

### Dorianité et ambiguïtés d'appui

HR-214 0–15278, huit événements de ré grave (MIDI 38), sept silences de 82 ticks, 14704 ticks de support observé. Sept classes {0,2,4,5,7,9,11}; ré dorien est l'unique rotation **conditionnée par ré comme centre** complète et sans classe étrangère. Deux attaques de si naturel et 3638 ticks actifs de cette classe excluent une compatibilité exacte avec ré éolien; l'ionien de do demeure une rotation de la même collection. Le grave répété ne suffit pas à établir le centre perceptif.

Deux contre-fenêtres CM-211 (11520–13440 sur sol, 46080–49920 sur do) ne contiennent que cinq classes et admettent ionien et mixolydien conditionnels; aucune rotation complète. MTE-1221 9600–13440 sur sol ne correspond exactement à aucune rotation diatonique, car le trajet de mineur harmonique contient notamment mi♭ et si. Ne pas transformer un appui cadentiel en centre modal. MUTH-251 n'atteint pas le seuil de support.

## Suite

La preuve par lignes, la géométrie et les relations de collections sont distinctes mais exploitables par la même intelligence pour évaluer ultérieurement une réalisation. Restent : graphies, arpégiation réelle, résolution directe de triades augmentées et plusieurs destinations, modalité sans appui grave, confrontation avec cadences et mélodie, et parcours intégré sur œuvres. Aucune génération de morceau.
