# C17 — Canon, proportions et entrées internes

Exécution native [48228886930](https://github.com/leye0/AnaMu/actions/runs/48228886930), commit `4ef1d0d0ade4e3e3f7c4cafef6e3096ccee8e42e`; exécution musicale générale [48228886926](https://github.com/leye0/AnaMu/actions/runs/48228886926), réussies. Les résultats JSON du job musical ont été examinés.

## Résultats observés

Deux partitions de Josquin, six sections, 2 197 attaques éligibles : 65 fenêtres affines coactives (axes chromatique et écrit pouvant décrire la même relation), dont 58 différées, six proportionnelles et une simultanée à taux égal, contre-cas qui ne suffit pas à attester un canon. 55 fenêtres commencent à l'intérieur d'une ligne, cinq comportent des variations chromatiques sous relation diatonique et 55 rencontrent des épisodes dissonants écrits. 30 relations successives non coactives restent séparées.

- **L'homme armé super voces musicales, Agnus II** : trois paires de 23, 47 et 23 rangs, rapports 2/1, 3/2 et 3/1; triple corroboré 1:3/2:3 sur 23 rangs. La fin du bassus dure 3840 ticks au lieu de 1920 attendus; exception terminale explicitement conservée. Les paires donnent 26, 59 et 25 rencontres réelles, respectivement 3, 10 et 2 épisodes dissonants; les rangs mélodiques ne sont pas assimilés aux notes simultanées. Tenor vide.
- **Agnus I** : imitation interne à l'octave, 14 attaques, délai 11520 ticks, 2880 ticks coactifs; la fenêtre simultanée de 13 attaques à la dixième reste un contre-cas.
- **Agnus III** : imitation écrite de 12 attaques, délai 5760, déplacements chromatiques -8/-9; 6 épisodes dissonants. Une autre relation interne de 17 attaques a un délai de 3840. Une fenêtre de huit rangs entre bassus et tenor satisfait la suppression d'un silence de 960 ticks et les sept premières durées proportionnelles; la dernière diverge. Deux résultats d'axes pour cette même fenêtre, non deux canons. L'annotation de canon verbal de la ligne 485 est retenue mais cette fenêtre ne prouve pas la reconstruction du superius historique.
- **Ad fugam, Kyrie** : 24 rangs à la quinte inférieure, délai 5760, 27840 ticks coactifs; le Christe possède une fenêtre interne de neuf rangs, délai 11520. Kyrie II : 53 rangs diatoniques contre 31 strictement chromatiques, déplacements -7/-6, 68160 ticks coactifs et cinq épisodes dissonants. L'indication de quinte inférieure est documentée dans la source.
- **OCOMP-250 exemple MIDI existant**, 48 attaques : trois fenêtres coactives de huit attaques, deux directes et une inversion, délai 1920, quatre rencontres réelles chacune, 1630 ticks coactifs. Six fenêtres successives écartées. La graphie et les épisodes de dissonance écrits ne sont pas disponibles pour ce MIDI; leur absence ne constitue pas une preuve de consonance.

## Portée

Le moteur distingue taux, délais, rangs, coactivité, variantes diatoniques, compression des silences et exception de durée terminale. Les déclarations mensurales (O/C, point, barre, chiffres et rscale) et annotations verbales sont conservées dans les sections. Aucun facteur éditorial n'est appliqué une seconde fois. Le signe composite O2 reste non interprété et aucune proportion historique absolue n'est déduite automatiquement des signes. Les fenêtres ne certifient ni un sujet unique ni une attribution historique; l'analyse des réécritures rythmiques arbitraires et la reconstruction de voix absentes restent hors du périmètre de clôture.

Les résultats sont exposés dans les parcours écrits existants de contrepoint et d'entrées; l'exemple MIDI passe par le lecteur et le comparateur affine commun. Sources inchangées, aucune composition et aucune suite de tests.
