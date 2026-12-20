# Repères absents et timelines de deux mesures — deux exécutions ciblées

2 décembre 2026. Deux MIDI existants, octets décodés via le connecteur et SHA-1 Git recalculés ; extraction SMF des attaques, signatures et tempos, sans exploiter les marqueurs ni les noms de piste. Transfert compact sans perte des attaques (piste, canal, date, touche, vélocité, ordre dans la mesure), vérifié par SHA-1 des flux en Python. Exécution des fonctions `layer_profiles`, `reference_changes`, `reference_gaps` et `two_measure_timelines` de `pulse_projection.py` (blob `adbad2d17eb8ec6ed229586b460a9e813a5f55f5`) sur les mesures complètes reconstruites à partir des signatures. Les identifiants locaux ne sont pas ceux de la CLI ; le checkout intégral et le parcours natif de bout en bout restent non vérifiés.

## OCMUS-105 — clic muet et contretemps

Fichier `docs/courses/berklee-online/OCMUS-105/clic-muet-et-contretemps-pratique.mid`, blob `eb91409a4b1d4d40f38a0db6b939e17a776916ba`, flux `7cd76b9945944c285183e698686a4e760c627b43`. 236 attaques, 16 mesures 4/4, PPQ 480, tempo 571429 µs/noire. Deux changements de profil sont retrouvés sur piste 2/canal 9 tandis que la piste 1/canal 9 reste identique (12 attaques par mesure) :

| Mesures | Dates relatives du repère (ticks) | Interprétation conditionnelle |
|---|---|---|
| 1–4 | 0,480,960,1440 | Noires sur les temps |
| 5–8 | 240,720,1200,1680 | Translation uniforme +240 ticks |
| 9–12 | 0,960 | Profil raréfié, pas de translation uniforme |
| 13 | 0,480,960,1440 | Dernier profil observé avant l'absence |
| 14–16 | aucune | 12 événements projetés, aucun observé |

La projection sur [24960,30720) s'appuie sur cinq mesures antérieures portant le profil de noires (1–4,13), et non sur un clic futur. La couche indépendante demeure identique pendant les trois mesures (36 attaques observées). Le fichier s'arrête sans retour du repère ; le champ de retour est indéterminé. Le modèle ne prétend pas que quelqu'un a maintenu une pulsation intérieure ou que le silence de la couche est un silence acoustique.

## OMPRD-386 — cinq accents, deux mesures

Fichier `docs/courses/berklee-online/OMPRD-386/cinq-accents-3-2-vers-2-3-sans-style.mid`, blob `939d82f89187f7cf76080e1ea400dc3c62bd958b`, flux `d8e008d118629202b72afee3836a385b26071942`. 168 attaques, 16 mesures 4/4, PPQ 480, tempo 517241 µs/noire. Quatre séries trouvées sur piste 2/canal 9 avec piste 1/canal 9 invariante :

| Origines de paires (mesures) | Dates relatives par mesure (ticks) | Comptes |
|---|---|---|
| 1,3,5,7 | [0,720,1440] ; [480,1200] | 3+2 |
| 2,4,6 | [480,1200] ; [0,720,1440] | 2+3 |
| 9,11,13,15 | [0,960] ; [0,720,1440] | 2+3 |
| 10,12,14 | [0,720,1440] ; [0,960] | 3+2 |

Les origines décalées ne constituent pas deux sections supplémentaires ; elles révèlent l'ambiguïté d'une lecture de paire. Les deux profils de deux coups diffèrent (480/1200 et 0/960), donc le second bloc n'est pas simplement le premier avec une autre origine de paire. Le compte 3+2/2+3 ne suffit ni pour établir une clave traditionnelle ni pour nommer un genre. Aucun candidat de lacune dans ce témoin.

## Sources et réemploi

[OCMUS-105](../../docs/courses/berklee-online/OCMUS-105.md), C-5 (usages avancés du métronome ; témoin original, non exercice universitaire attribué) ; [OMPRD-386](../../docs/courses/berklee-online/OMPRD-386.md), P-7, avec Biamonte et Tabak comme comparateurs contextuels cités dans la fiche. Les mêmes opérateurs peuvent vérifier un scénario de disparition d'un repère ou une paire de mesures proposée, avec la distinction essentielle entre dates projetées et dates réellement écrites. Il reste à traiter retour après absence, erreurs de phase dans des performances humaines, repères flottants, périodes non binaires et contextes idiomatiques attestés. Aucun nouveau corpus, morceau, test ou changement de CI.
