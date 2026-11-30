# Dominantes et continuations — exécution musicale du 30 novembre 2026

Le module Python `tonal_relations.py` a été exécuté sur les fichiers MIDI existants, récupérés via GitHub et dont les empreintes de blobs Git ont été vérifiées. Lecture locale avec mido, tranches de touches actives et correspondance piste/canal monophonique. Le blob Git du module exécuté est `f99888075650a9aa9d9e760e38e0d439aebfa4eb`, identique au fichier intégré. Ce parcours ciblé n'est pas une exécution de la CLI intégrale ni une suite de tests.

Les deux fichiers et le module ci-dessus ont été reproduits à nouveau le 30 novembre : empreintes Git locales identiques aux blobs cités, exécution Python sur 132 et 100 attaques respectivement. Les relations candidates et leurs indices de continuation ont été observés directement dans la sortie de contextual_relations.

## CM-212 — tonicisation ou région en sol

Fichier : `docs/courses/berklee/CM-212/tonicisation-ou-region-en-sol.mid`, blob `6303dfee2f152a3158213ff471cd490a168e9e7e`. 132 attaques, deux segments séparés par un silence, 17 et 16 tranches.

| Passage | Relation calculée |
|---|---|
| ticks 9600–13440 (M6–7) | D7→G, référence do; fa♯→sol et do→si; premier appui ultérieur G7→C aux ticks 13440–15360; candidat de tonicisation avec retour |
| ticks 42240–46080 (M23–24) | Même D7→G, même référence et mêmes résolutions; appuis ultérieurs D7→G aux ticks 49920–53760 et 59520–63360; nouvelle région soutenue, pas modulation certifiée |

Une première version a attribué trop de poids à C→F : la succession de deux triades ne doit pas modifier seule la référence. Le parcours a été réexécuté avec ce correctif. La référence reste une heuristique, non une règle musicologique de modulation.

## HR-212 — résoudre, dévier ou déplacer

Fichier : `docs/courses/berklee/HR-212/dominante-resout-devie-ou-glisse.mid`, blob `592bfb038863ab39d81b03fa150dd163644c4dd2`. 100 attaques, trois segments, 8/9/8 tranches.

| Passage | Relation calculée |
|---|---|
| ticks 9600–13440 | G7→C sans quinte; arrivée compatible, si→do et fa→mi |
| ticks 26880–30720 | G7→Am; mêmes deux tendances, mais basse la et accord de do majeur absent; mouvement déceptif candidat |
| ticks 44160–49920 | G7→Ab7→Bb7; translation uniforme +1 puis +2 demi-tons, cible immédiate absente; structure constante candidate |

Les conclusions sont calculées à partir des hauteurs, non des marqueurs annotés. L'audition, la graphie et la phrase restent à interpréter. Les observations ne démontrent pas que les septièmes de la variante parallèle sont nécessairement non fonctionnelles.

La même relation musicale peut être évaluée sur des réalisations proposées en composition sans générateur ni règles dupliquées. Le moteur principal a été raccordé à ces opérations; le checkout complet n'est pas accessible dans cette session, donc la CLI intégrale n'a pas été exécutée.
