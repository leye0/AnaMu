# A08 — Coordonnées microtonales, accordages et preuves

## Matière académique
- [CM-312](../../docs/courses/berklee/CM-312.md), apprentissage 2 et Q1 : distinguer altération écrite, hauteur MIDI, plage de Pitch Bend connue, fréquence réelle, intonation et glissando.
- [OCOMP-485](../../docs/courses/berklee-online/OCOMP-485.md), leçon 2 : accordages, tempéraments, série harmonique, notation microtonale. Le répertoire annoncé n'est pas disponible comme corpus de partitions de ce chantier.
- [ET-399, PSHR-270 et ENGB-401](../../docs/raw-batches/2026-11-11-berklee-five-ear-microtonal-courses.md) : quarts et sixièmes de ton, douzièmes conditionnels, 72 divisions, systèmes de maqâm. Ne pas réduire les pratiques du maqâm aux grilles égales.
- [MUS-3322X](../../docs/courses/udem/MUS-3322X.md) et [MTE-1404](../../docs/courses/udem/MTE-1404.md) : distinguer mesures des partiels, modèle spectral et décision d'écriture.

## Mécanismes
Le noyau `microtonal_pitch.py` conserve la coordonnée nominale en fraction exacte, l'orthographe diatonique et l'altération séparément. Une valeur fractionnaire n'a pas de clé MIDI entière. Les relations d'intervalle, transposition et reconstruction sont communes à l'analyse et à l'évaluation d'une réalisation proposée. Les projections EDO conservent les ex æquo et leurs écarts exacts en cents ; les rapports rationnels conservent le rapport exact et distinguent sa conversion numérique approximative en fréquence/cents. Une appartenance arithmétique ne constitue pas la preuve d'un tempérament.
Le chemin MusicXML explicite `score-notation --microtonal` préserve altérations et transpositions fractionnaires, sans les transmettre comme hauteurs entières aux détecteurs tonals. Les liens d'identité et de continuité restent ceux du lecteur. Le lecteur MIDI préserve les messages de roue signés ; `midi_pitch_bends.py` interprète les offsets seulement lorsque l'ordre de canal et la plage RPN 0,0 sont connus (ou centre explicitement encodé). Il conserve les abstentions et n'identifie ni la voix ni la fréquence réellement produite.
Le parcours `spectral-study` expose les candidats de grilles et cibles de rapports en préservant les observations fréquentielles. Le chemin audio direct partage ce noyau, mais sa validation reste bloquée par l'environnement.

## Exécutions et preuve
- [Run 48231418552](https://github.com/leye0/AnaMu/actions/runs/48231418552), commit `f2bf1b46508d059c27d79ba81d6e69fff7287c05` : 2/2 parcours réussis (partition MTE et partiels documentés).
- [Run 48231770414](https://github.com/leye0/AnaMu/actions/runs/48231770414), commit `fdbcfb40048909705ffd3dd1dd732a06f99e6f1c`, job 148057098162 : 2/3 parcours réussis ; journaux examinés. La projection de notation et la projection MIDI réussissent dans le même parcours.

| Entrée | Résultat effectivement observé |
| --- | --- |
| MTE-1221, partition native | 64 notes et 64 reconstructions d'intervalle exactes. |
| Projection d'écriture compensée | 64 hauteurs écrites fractionnaires, 0 hauteur de concert fractionnaire ; 68/68 événements conservés ; 64/64 reconstructions, 64/64 correspondances MIDI de date, hauteur entière et durée. Les 64 hauteurs écrites appartiennent à 24 et 72 divisions, aucune à 12 ni 36. |
| Projection MIDI compensée de la même musique | Clé +1 et roue -4096 avec plage explicitement déclarée de 2 demi-tons : 64/64 coordonnées nominales conditionnelles conservées. Quatre messages de roue. Retirer la déclaration de plage produit 64 abstentions, aucun offset inventé. |
| Table de dix partiels mesurés de clarinette, MUS-3322X | Les rapports harmoniques et candidats de grilles sont distincts. H5 (1099 Hz) : résidu -15,26 cents en 12 divisions, +1,41 en 72. H7 (1539 Hz) : -32,30 en 12, +17,70 en 24, +1,03 en 36 et 72. Le résidu du rapport idéal 7 est -1,12 cent. Fréquences documentées arrondies au Hz, pas nouvelle mesure. |
| MP3 pédagogique existant `attaque-courte-longue.mp3` | Exécution arrêtée avant décodage : le runner ne dispose pas de FFmpeg/FFprobe. Le clone local est également bloqué par DNS. Aucune preuve de décodage direct n'est revendiquée. |

Les projections temporaires n'ajoutent ni ne déplacent d'événement musical. Elles vérifient la préservation des hauteurs de concert ou des coordonnées nominales conditionnelles sous un changement de représentation, pas une interprétation microtonale réellement jouée. Une recherche bornée de 16 MIDI d'opéra n'a trouvé aucun message de roue : elle ne constitue pas un inventaire exhaustif du corpus. Le témoin fractionnaire positif est une projection contrôlée ; aucun témoin de partition native microtonale ou de performance microtonale documentée n'est revendiqué.
La requête audio directe est conservée séparément dans `analysis/validation/requests/architecture-a08-audio.json` pour une exécution dans un environnement disposant du décodeur. Le précédent run en échec reste lié ci-dessus. La requête principale conserve les deux parcours exécutables ; aucun workflow ni corpus n'est modifié.

**Clôture A08.a :** représentation fractionnaire et systèmes explicites de coordonnées, relations et projections opérationnelles. **A08.b :** 90 % ; branchements écrits, MIDI et mesures documentées vérifiés ; le dernier parcours direct sur signal reste à démontrer. Pas de certification de systèmes culturels, de perception ou de synthèse instrumentale.

## Reprise du parcours audio — 20 décembre 2026

Le blocage FFmpeg/FFprobe décrit dans les runs historiques ci-dessus est levé dans l’environnement de consolidation. La requête `architecture-a08-audio` a été exécutée sur le MP3 pédagogique existant `docs/courses/udem/MUS-3322X/attaque-courte-longue.mp3`, depuis la base consolidée `d552244c`. Le décodage réussit ; les fenêtres courte et longue exposent respectivement sept et dix partiels avec leurs fréquences, rapports harmoniques et écarts aux grilles 12/24/36/72. La fondamentale mesurée est proche de 219,829 Hz ; les mesures et empreintes sont dans [la trace de consolidation](../recovery/VALIDATION.json).

Cette exécution établit le fonctionnement du parcours direct sur ce support pédagogique. Elle ne prouve ni une pratique microtonale native, ni une interprétation culturelle, ni la validité perceptive d’un accordage. Les pourcentages et blocages précédents restent des observations historiques ; le [suivi courant](../../AVANCEMENT.md) décrit l’avancement consolidé sans les transformer en score global.
