# R22 — Hypermètre et groupements supra-métriques : clôture

Sources : [OCOMP-485, Trois mesures ou quatre](../../docs/courses/berklee-online/OCOMP-485.md#trois-mesures-ou-quatre), notamment l'étude documentaire du Scherzo de la Neuvième de Beethoven et le comparateur pédagogique original ; [COND-217](../../docs/courses/berklee/COND-217.md), appuis et phase ; [récurrences supra-métriques](structural-rhythm-execution.md). Le comparateur OCOMP-485 n'est pas une transcription de Beethoven.

Exécutions [initiale](https://github.com/leye0/AnaMu/actions/runs/48228579350) et [finale](https://github.com/leye0/AnaMu/actions/runs/48228705760) réussies. Checkout final `a0a967804de66d9ea10f18829ce63feb26067f0d`, fusion `b1757a45ef9a020f32916d33ada719840e59fd0d`. Commandes : `python analysis/validation/r22_native.py`, puis `python -m anamu_analysis analyse docs/courses/berklee-online/OCOMP-485/trois-mesures-ou-quatre.mid --midi-profile gm1 --out /tmp/r22`. Sorties natives et extraits Markdown examinés. Six MIDI préexistants, 5161 attaques ; aucune modification des entrées.

| Entrée | Attaques | Récurrences de profil | Récurrences dynamiques | Intervalles irréguliers | Relations concurrentes | Contrastes entre sections |
|---|---:|---:|---:|---:|---:|---:|
| OCOMP-485/trois-mesures-ou-quatre.mid | 423 | 16 | 13 | 3 | 38 | 2 |
| OCOMP-485/exemple.mid | 144 | 0 | 0 | 0 | 0 | 0 |
| OMPRD-386/fills-meme-arrivee-trois-versions.mid | 294 | 0 | 0 | 0 | 0 | 0 |
| COND-217/rubato-tempo-voix.mid | 54 | 0 | 0 | 0 | 0 | 0 |
| mutopia-1651-DavidEtJonathas-3/score.mid | 2350 | 13 | 0 | 8 | 2 | 0 |
| mutopia-2227-main/score.mid | 1896 | 0 | 0 | 0 | 0 | 0 |
| Total | 5161 | 29 | 13 | 11 | 40 | 2 |

Ces observations peuvent se recouvrir, et ne correspondent pas à autant de phénomènes perceptifs indépendants.

## Interprétations démontrées

Les indices de mesure ci-dessous sont à base zéro, dans la région métrique étudiée.

- OCOMP-485 : le moteur conserve les récurrences indépendantes de deux, trois et quatre mesures. Sur la portion [25,37], le profil de la couche [3,2] à période 3 coexiste avec les attaques de la couche [2,1] soutenues dynamiquement à période 4. Deux rencontres aux indices 25 et 37 ; période commune théorique 12. Il ne s'agit pas d'une modulation de tempo ou d'une nouvelle signature. Onze relations 3/4, seize 2/4, trois 2/3 et huit déplacements entre phases de même période sont observés.
- Les deux groupements de quatre mesures aux phases 0 et 1 n'ont aucune rencontre. Une superposition de périodes égales peut donc rester décalée. Les sept récurrences à soutien dynamique strict sont des comparaisons de vecteurs de vélocités dans une même source, non des estimations de sonie : par exemple 60 contre 56 aux frontières alternées de la couche [1,0]. Six récurrences dynamiques supplémentaires ne satisfont pas le critère strict de renforcement.
- Pour la couche [3,2], les retours [0,4,8,12,16] puis [25,28,31,34,37] montrent deux régimes de période 4 puis 3, séparés par une mesure sans attaque (indice 20). Les phases locales passent de 0 à 1 dans leurs sections respectives. Le passage suivant conserve la période 3 mais change la phase locale de 1 à 2, avec interruption à l'indice 41. Les deux comparaisons sont distinctes d'une continuité de processus à travers les interruptions. Les suites [4,3,3,3,3] et [5,3,3,3,2] décrivent des intervalles isolés autour d'un noyau périodique, sans inventer une occurrence manquante ni qualifier l'intervalle isolé de nouveau groupement établi.
- Dans David et Jonathas (projection MIDI de la partition), les retours [1,4,7,9] ont des espacements [3,3,2] : le dernier intervalle ne démontre pas une nouvelle période de deux. Deux relations concurrentes 2/3 sont également trouvées ; pour les couches [3,3] et [1,1], une rencontre observée à l'indice 3 dans la région. Le résultat reste conditionnel au profil des attaques et ne constitue pas une annotation musicologique indépendante de l'œuvre.
- Les quatre autres entrées ne donnent aucun candidat supra-métrique selon ces critères. Les préparations répétées, le rubato, les rotations au niveau de la mesure et les changements internes de tempo ne sont donc pas automatiquement étiquetés hypermètre.

## Réemploi et clôture

`hypermeter.py` évalue des séries observées et leur recouvrement, le rapport de périodes, les classes de phase, la possibilité arithmétique et les rencontres effectives. Il distingue une suite de distances irrégulières d'une nouvelle période soutenue, et compare séparément des sections interrompues. Les vecteurs dynamiques de frontière ne peuvent renforcer un candidat que si les valeurs sont strictement supérieures à celles d'attaques comparables de la même source ; aucune équivalence acoustique n'est déduite. Les fonctions communes peuvent évaluer une future réalisation sous des contraintes de groupement et de réalignement, sans moteur de composition parallèle.

Le cours OCOMP-485 documente le contraste entre consigne de partition, geste de timbale, entrée des pupitres et transformation hypermétrique dans Beethoven, notamment les mesures 195–208 et 234–237. Aucun MIDI de cette œuvre n'a été identifié par la recherche ciblée de chemins du corpus ; le moteur n'a donc pas analysé cette partition précise. L'analyse symbolique opérationnelle est démontrée sur les comparateurs et la projection de David et Jonathas. Les frontières de phrase ne sont que des candidats d'interruption d'attaques et ne valent pas un découpage formel établi. L'hypermètre perçu et sa validation sur une interprétation sonore restent des questions d'écoute (R27), et les indications explicites de partition relèvent aussi de la représentation de notation R31. Aucun test d'écoute ni validation indépendante de la partition de Beethoven n'est revendiqué.

R22 est clos dans le périmètre symbolique opérationnel selon la Definition of Done : récurrences supra-métriques, périodes concurrentes, déplacements de phase, interruptions et changements de section, indices dynamiques et incertitude sur les accents perçus. Aucune CI existante ni corpus modifié.
