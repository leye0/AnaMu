# Placement relatif, déplacements et retours — trois parcours MIDI

2 décembre 2026. Mido/Python : lecture des octets de trois fichiers existants, empreintes de blobs vérifiées, signatures et PPQ lus; adaptation ciblée des attaques vers les profils de mesure existants, puis exécution de `interlayer_observations` (blob local `8f8bceb11017544f1eb8c8f65a3e2fd8756d0d9a`). Aucun marqueur textuel utilisé. 552 attaques, 44 mesures, toutes en 4/4 à PPQ 480. Le parcours local n'est pas une exécution CLI de bout en bout.

## Basse / grosse caisse

`docs/courses/berklee-online/OMPRD-386/basse-kick-alignement-anticipation-retard.mid`, blob `374e0efeff1b6571dd17320e49117cee98abc97d`. 168 attaques, 12 mesures, 120 BPM. Couches kick [1,9,36], basse [2,0,-1]. Pour chaque mesure, écarts ordonnés basse moins kick :

| Mesures | Première attaque | Deuxième attaque |
|---|---:|---:|
| 1–4 | 0 | 0 |
| 5–8 | 0 | -120 |
| 9–12 | 0 | +60 |

Deux changements adjacents non uniformes (seule la seconde date de basse change : -120 puis +180 ticks); relativement à la mesure initiale, +60 à la mesure 9. Les dates de batterie restent fixes. La proximité de ces correspondances et la stabilité du reste appuient leur lecture musicale, sans démontrer une intention.

## Translation commune / différentielle du kit

`docs/courses/berklee-online/OMPRD-386/microtiming-snare-kick-tous-instruments.mid`, blob `363a82b1768949c3f8d532b4dcb5c62e72ea50bd`. 192 attaques, 16 mesures, tempo MIDI 571429 µs/noire (~105 BPM). Comparaison à la première mesure :

| Bloc | Charleston | Caisse | Kick | Relations internes |
|---|---:|---:|---:|---|
| 1–4 | 0 | 0 | 0 | référence |
| 5–8 | 0 | +16 | 0 | changées |
| 9–12 | 0 | 0 | +16 | changées |
| 13–16 | +16 | +16 | +16 | conservées |

Le dernier bloc est reconnu comme translation commune (environ 19,05 ms), même si la transition depuis le bloc précédent est différentielle. La référence est la mesure encodée, non un clic enregistré. Cette différence entre référence locale et mémoire de départ est fondamentale.

## Retour de backbeat

`docs/courses/berklee-online/OMPRD-386/backbeat-deplacement-tension-retour.mid`, blob `7da062ee70e9ff53a2b9de29f30e6a000180a450`. 192 attaques, 16 mesures, 120 BPM. Kick et charleston fixes; déplacements successifs de caisse +240, -120, -120 ticks. À la mesure 9, comparaison à l'origine +120 ticks. À la mesure 13, retour exact au profil de la mesure 4 (dernière occurrence avant les déplacements). Ni la tension, ni la résolution ressentie ne sont démontrées.

## Réemploi et limites

Les opérateurs `ordinal_offsets`, `compare_timing` et `timing_state` peuvent évaluer une réalisation proposée sans réimplémentation de théorie. Les rapprochements sont conditionnels à l'ordre et au nombre de dates; ils ne constituent pas une attribution de voix ou d'intention. Les retours ne concernent que les dates et multiplicités. Les prises humaines à mapping Roland spécifique, les changements de densité et les correspondances ambiguës ne sont pas validés ici. Aucun corpus, test ou CI modifié.

Sources : [OMPRD-386](../../docs/courses/berklee-online/OMPRD-386.md), blob `7bf36a18b33f31a7ce50ba2c037e1234fa1c671f`, apprentissage B, PR-4, P-6 et section sur le retard commun du kit. [OPERC-160](../../docs/courses/berklee-online/OPERC-160.md), blob `d8f61cdfe5d9432cd1bce15d06d353c7f30e336f`, OP-5 et contexte de backbeat.
