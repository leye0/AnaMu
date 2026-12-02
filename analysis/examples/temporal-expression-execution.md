# Espacement, tenue et débit — deux parcours à paramètres indépendants

2 décembre 2026. Deux MIDI pédagogiques existants, octets récupérés via GitHub, SHA-1 Git vérifié côté connecteur, lecture SMF des attaques, relâchements, tempos et signatures, puis transfert compact des événements par mesure et vérification SHA-1 de ces flux en Python. Aucun appariement ambigu dans ces deux extractions ; les identifiants locaux ne sont pas les identifiants natifs du moteur. Le nouveau module `temporal_expression.py` a été exécuté en Python (blob `6975b8f30c782d4dfc9494fcc4e0af04d072c0b8`), avec des reprises locales équivalentes des primitives de grille, horloge et séquences ; l'intégralité du checkout et la CLI ne sont pas vérifiées. Les marqueurs de variantes et les noms de pistes ne participent pas aux calculs.

## COND-217 — Avant ou après la même attaque

Fichier `docs/courses/berklee/COND-217/avant-apres-la-meme-attaque.mid`, blob `72a8f45e58ec32246cea24bc3cf5ac7097dd1e52`, flux `7ee9c2a3e83bf6d5cdd6f131f4ccdbd92673de88`. 295 attaques, 30 mesures 4/4, PPQ 480, 500000 µs/noire. Trois groupes de contrastes de triplets locaux au total. Le groupe piste 1/canal 0, hauteurs [72,74,72] et phase 0, retrouve exactement les cinq occurrences recherchées, avec une seule des quatre variables changée pour chacune des quatre variantes :

| Cible (s) | IOI avant (ms) | IOI après (ms) | Gate cible (ms) | Vélocité | Temps après relâchement (ms) |
|---:|---:|---:|---:|---:|---:|
| 4 | 250 | 500 | 339,583 | 68 | 160,417 |
| 16 | 375 | 500 | 339,583 | 68 | 160,417 |
| 28 | 250 | 625 | 339,583 | 68 | 285,417 |
| 40 | 250 | 500 | 469,792 | 68 | 30,208 |
| 52 | 250 | 500 | 339,583 | 95 | 160,417 |

Les valeurs de la fiche de cours (340/470 ms) sont des arrondis ; les ticks 326/451 donnent les valeurs exactes au PPQ déclaré. L'attaque cible reste au premier temps. Le contraste d'espacement après la cible et le contraste de gate ont des conséquences opposées sur le temps sans touche active de cette ligne. Ni le silence acoustique ni l'accent perçu ne sont mesurés. La correspondance de triplet ne prouve pas l'invariance du reste de l'arrangement.

## MUSP-240 — Accélérer quoi ?

Fichier `docs/courses/mcgill/MUSP-240/accelerer-quoi.mid`, blob `d3a5b9796cde9759eabfeacbb3e1594412ee284b`, flux `0c4e40e23bc7186ef6c36a6e7860495e0c814b3e`. 348 attaques, 28 mesures 3/4, PPQ 2400. Quatre fenêtres actives de six mesures séparées par une mesure sans attaque. Horloge de 909090 µs/noire dans A/B, 454545 dans C/D. Les six comparaisons de fenêtres sont produites ; 28 groupes supplémentaires de contrastes de triplets sont des correspondances locales, non une preuve de variation expressive.

| Fenêtre | Durée active (s) | Dates distinctes piano / grave / harpe | Attaques harpe |
|---|---:|---:|---:|
| A | 16,36362 | 21 / 12 / 35 | 37 |
| B | 16,36362 | 21 / 12 / 69 | 71 |
| C | 8,18181 | 21 / 12 / 35 | 37 |
| D | 8,18181 | 21 / 12 / 69 | 71 |

A→B : horloge inchangée, harpe à 69/35 du débit initial (cadence terminale simultanée conservée), autres couches invariantes en dates. A→C : dates relatives en ticks et nombre de dates conservés pour les trois couches, débit physique exactement doublé. B→C : 35 dates initiales de harpe coïncident exactement en temps écoulé, incluant la date où C arrive à sa cadence ; la fiche distingue les 34 dates de figuration avant cette arrivée. Les événements simultanés et hauteurs de la cadence ne sont pas assimilés. Le débit physique global de harpe est 70/69 fois celui de B, alors que les deux autres couches doublent. Une mesure de vitesse fondée seulement sur la harpe peut donc être ambiguë : le cadre temporel et les rapports entre couches sont décisifs.

## Réemploi et limites

[COND-217](../../docs/courses/berklee/COND-217.md), « Avant ou après la même attaque » (Dodson et Sloboda cités dans la fiche) et apprentissage 1 ; [MUSP-240](../../docs/courses/mcgill/MUSP-240.md), « Accélérer quoi ? Quatre écoutes avec la même phrase ». Ces opérateurs permettent de comparer des réalisations projetées avec une note cible ou un cadre métrique à préserver, sans prescrire un accent ou une battue. Restent à traiter les contrastes sous changement de tempo au sein d'un triplet, l'espacement dans les voix polyphoniques, les passages continus sans mesure de respiration, les courbes de rubato et les indices audio/perceptifs. Aucun corpus ni workflow CI modifié, aucun nouveau morceau ni suite de tests.
