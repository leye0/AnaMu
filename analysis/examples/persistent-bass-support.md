# Appuis graves persistants — quatre parcours musicaux

Exécution Python locale sur les MIDI originaux dont les empreintes Git ont été recalculées : MUTH-251 `diminue-ornement-ou-dominante.mid` `8f41d6c7c4aed04d3ac0dcbb8084ada742d68752` (64 attaques), CM-211 `six-quartes-trois-fonctions.mid` `903eba91fc5867c8d6389a128cdbb040e8fef521` (108), MUTH-151 `dominante-ou-demi-cadence.mid` `c30a11d2160a8393c2b3823a76a41abf38f87eef` (48), MTE-1110 `exemple.mid` `8e07e4ac0b1c09bfa857c202b2a53c4d63e6b137` (12). Module exécuté `bass_support_relations.py` `7d3a44cb0861bf19427c7701fcdf647ea36e773f`. Lecture mido, appariement sans ambiguïté et reconstruction locale des tranches, sans marqueurs. Le lecteur local reproduit le contrat des tranches, pas la CLI intégrale.

Douze fenêtres sont retournées :

| Étude | Ticks | Grave (MIDI) | Événements du grave | Mode de maintien |
|---|---|---:|---:|---|
| MUTH-251 A | 0–7680 | 48 | 4 | Réattaques |
| MUTH-251 A | 7680–11520 | 41 | 2 | Réattaques |
| MUTH-251 B | 17280–23040 | 48 | 3 | Réattaques |
| MUTH-251 B | 24960–28800 | 41 | 2 | Réattaques |
| CM-211 A | 11520–13440 | 43 | 2 | Réattaques |
| CM-211 C | 46080–49920 | 48 | 3 | Réattaques |
| MUTH-151 A | 0–6240 | 48 | 3 | Réattaques |
| MUTH-151 B | 9600–15840 | 48 | 3 | Réattaques |
| MTE-1110 | 0–960 | 62 | 1 | Un seul événement |
| MTE-1110 | 960–1920 | 65 | 1 | Un seul événement |
| MTE-1110 | 1920–2880 | 64 | 1 | Un seul événement |
| MTE-1110 | 2880–3840 | 62 | 1 | Un seul événement |

Dans MUTH-251 A, les collections supérieures passent de [4,7] à [3,6,9] puis reviennent à [4,7], avec un do grave réattaqué. Dans B, le do s'arrête avant le retour à la collection initiale, et la fenêtre ne comprend pas l'arrivée sur sol. Dans CM-211, le sol stable de A accompagne le six-quatre cadentiel puis sa dominante, tandis que le do stable de C accompagne la broderie de pédale; aucune fenêtre de grave constant n'est trouvée dans la variante de passage. Dans MTE-1110, chacune des quatre notes graves est un événement de 960 ticks sous deux attaques supérieures.

La relation conserve les événements et les collections, pas un verdict de fonction. En composition, elle permet de vérifier une intention de maintien de hauteur ou de tenue littérale sans imposer l'harmonie supérieure. Aucune simulation de sustain ou de perception, aucune suite de tests, modification CI ou génération de production.
