# La même ligne devient la basse — permutation d'appuis

Exécution Python locale sur `docs/courses/berklee-online/OLART-234/la-meme-ligne-devient-la-basse.mid`, blob Git vérifié `42e1d68190c190207efd08cd021e731f5e4af91e`. 94 attaques, 480 PPQ, 3/4, deux cycles de huit mesures séparés d'une mesure vide. Lecture mido, appariement sans ambiguïté, sans utiliser les marqueurs. Modules exécutés : `melodic_relations.py` (`00dd0e35bd61ec9d2bd28169dfb6b12569c0bf35`), `formal_relations.py` (`8b465771b6f23f9690e5183139491a676e118033`), `formal_observations.py` (`e5840db7f87091c689e56eaa0a6b83b0a32d4d25`), `register_relations.py` (`fde2ab9bacf72eb703d49b5b8f90bed1117e245e`) et `register_observations.py` (`0a14d1c532a5655beb2d28fa713243d3d65dedfd`).

Une permutation réciproque calculée, sur les passages 0–11520 et 12960–24480 ticks (mesures 1–8 et 10–17) :

| Appuis | Première occurrence | Seconde occurrence | Déplacement |
|---|---|---|---|
| Grave → aigu | 45, 43, 38, 46, 49, 50, 52, 50 | 81, 79, 74, 82, 85, 86, 88, 86 | +36 demi-tons |
| Aigu → grave | 74, 76, 77, 79, 81, 82, 81, 74 | 38, 40, 41, 43, 45, 46, 45, 38 | −36 demi-tons |

Les positions relatives et les durées de touche des huit appuis de chaque dessin sont égales. Aucun autre échange n'a été renvoyé dans cette portée. Les notes intercalées n'entrent pas dans cette comparaison; la partition de Brahms n'est pas le fichier MIDI analysé. Le résultat porte sur une sélection explicite d'attaques extrêmes, pas sur la séparation des voix ou la fonction de basse. Le même opérateur affine est réutilisable pour comparer deux réalisations en composition.

Exécution ciblée des modules, pas de CLI complète ni de suite de tests.
