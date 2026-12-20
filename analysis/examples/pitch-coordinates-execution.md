# Noyau commun de hauteurs tempérées et intervalles orthographiés

## Périmètre et connaissances

Ce lot clôt le développement du noyau de coordonnées entières 12-TET et des intervalles dirigés entre notes explicitement orthographiées, sans prétendre clore toutes les représentations de hauteur. Sources pédagogiques : MTE-1221, « Même sonorité, deux destinations chromatiques » ; MUTH-251, « Septième diminuée et réinterprétation enharmonique » ; CM-342, « Parties extraites et transpositions de conducteur ».

La primitive partagée encode séparément touche enregistrée, position diatonique, altération, octave, distance dirigée en demi-tons et pas diatoniques, qualité et classe d'intervalle. Une graphie absente reste inconnue. La même relation s'applique en sens génératif pour retrouver une destination à partir des déplacements chromatique et diatonique signés. Ni fonction harmonique ni registre admissible pour un instrument ne sont déduits. Le lecteur MusicXML et la fonction existante de notation réutilisent ce noyau ; les champs précédents sont préservés, les distinctions supplémentaires sont additives.

## Exécution réelle ciblée

Les notes pitchées de huit partitions existantes ont été extraites via le connecteur GitHub par mesure (étapes, altérations, octaves). Le code Python de ce lot a été exécuté localement sur ces projections compactes : reconstruction des coordonnées des 724 notes et application des relations dirigées pour chaque paire de notes distinctes par occurrence au sein d'une même mesure. Les paires ne sont pas toutes simultanées et ne constituent pas une analyse contrapuntique. La reconstruction de la graphie de destination et la symétrie des qualités sous échange des extrémités ont été examinées. Ce contrôle de cohérence ne constitue pas une annotation musicologique indépendante de toutes les qualités.

| Partition existante | Notes | Paires dirigées | Reconstructions exactes |
|---|---:|---:|---:|
| CM-211 six-quartes trois fonctions | 108 | 420 | 420 |
| CM-212 tonicisation ou région en sol | 132 | 428 | 428 |
| HR-211 substitution deux notes guides | 64 | 192 | 192 |
| HR-211 une note change IV majeur mineur | 64 | 192 | 192 |
| HR-212 dominante résout, dévie ou glisse | 100 | 332 | 332 |
| MUTH-251 diminué ornement ou dominante | 64 | 192 | 192 |
| MUTH-251 septième diminuée quatre destinations | 128 | 384 | 384 |
| MTE-1221 même touche fa dièse sol bémol | 64 | 192 | 192 |
| Total | 724 | 2332 | 2332 |

724/724 coordonnées reconstruites ; 2332/2332 relations réversibles et qualités cohérentes sous échange ; 39 graphies enregistrées distinctes. Qualités observées : 922 justes, 708 majeures, 572 mineures, 86 augmentées, 44 diminuées.

Cas musicaux inspectés :
- MTE-1221 m.5 : Ab2–F#4, 22 demi-tons, treizième augmentée (sixte simple). m.14 : Ab2–Gb4, également 22 demi-tons, quatorzième mineure (septième simple). F#4 et Gb4 ont une même touche mais des graphies distinctes : seconde diminuée, distance chromatique nulle. Les deux interprétations ne sont pas interchangeables.
- MUTH-251 m.19 : Gb3–Bbb3, tierce mineure de trois demi-tons ; la double altération est conservée.
- HR-211 m.16 : Db3–Cb4, septième mineure de dix demi-tons.

Blobs MusicXML de référence dans l'ordre du tableau : 4fa8f23ae604769683c07c0c52571f8f680a2672, 08eb3c459db9561c7f920db2ec3c5fe67b3342eb, dc012c82175481be2d29aebfd0dd635c6993c556, c8291b6ad726da987331d1c2e1fb1486f2463494, 1b506e7c4b60befe3261e5496e4ad58b57c73e05, dbaac30251026685745394a6e1f95905198cafc2, acbc9655359aecdfd1e470c1f62e0e73e3ea8da3, 4f35db49cfa37d3c62e23a52f6a9c35d7d7fd094.

## Limites

Clonage direct bloqué par DNS ; parcours complet de lecture XML et CLI non exécuté dans cet environnement. Le code de la primitive a réellement tourné sur les projections des sources, pas sur des morceaux inventés. Les instruments transpositeurs, les graphies inconnues et les intervalles aux directions chromatique et diatonique opposées ne disposent pas de témoin positif dans ce relevé ; les microtons, la perception de hauteur, l'inférence d'orthographe depuis MIDI et les conventions non occidentales restent hors de ce périmètre. Aucun test automatisé ni changement de CI. Le statut sur main reste conditionné à la fusion et à la validation du parcours intégré.
