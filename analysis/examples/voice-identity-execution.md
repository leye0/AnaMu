# C01 — Identité encodée, continuité et séparation conditionnelle

## Exécution musicale
[Run 48232923897](https://github.com/leye0/AnaMu/actions/runs/48232923897), commit `3e6c4b11d8d9bea95197c5c498999b06a6cbc3b8`, journal du job 148060930271 examiné. Trois MIDI existants et BWV 846 (blob kern `3070752d4acc73f654f21e44ce11b4c9831e07b9`). Les MIDI sont vérifiés contre le blob du checkout : le premier run avait détecté une empreinte mal transcrite pour CM-441 (correcte : `61e594bbda967a917299090650904703e1020fd0`). Aucune source modifiée.

| Source | Adresses mono / polyphoniques | Chevauchements | Résultat |
| --- | --- | ---: | --- |
| OCWPR-366 | 3 / 0 | 0 | Deux doublures à +12 demi-tons, 16 attaques chacune, relâchements identiques ; rupture au milieu |
| CM-441 | 4 / 2 | 82 | 29 notes : 5 chemins, 18 arêtes forcées et 16 possibles non forcées ; 13 notes : 4 chemins, 3 forcées et 16 non forcées |
| AR-201 | 5 / 1 | 36 | 12 notes : trois chemins, neuf arêtes forcées, optimum unique ; huit blocs d'accords séparés par des silences |
| BWV 846 | 3 / 1 | 1 | Deux portions de la spine 3 ont un chemin unique ; portion de 109 notes bloquée par budget ; fenêtre locale autour de l'accord final de neuf notes : deux chemins conditionnels |

Les 16 arêtes non forcées dans chaque exemple CM-441 ne forment pas nécessairement une solution simultanément réalisable. Le minimum de chemins est une propriété du graphe sous contraintes, non un nombre de voix musicales établi. Les ruptures de plus d'une noire délimitent les scopes ; les fenêtres locales de repli ne couvrent pas les parties bloquées. Les événements de liaison restent fusionnés par identité écrite ; un canal ou une spine ne devient jamais automatiquement une voix perceptive. Les gates MIDI incertaines bloquent l'interprétation. Aucun timbre, auditeur ou saillance acoustique n'est inféré.

## Intégration
`voice_identity.py` : graphe de succession sans chevauchement, affectation bipartite de cardinalité maximale, puis coût lexicographique (somme des mouvements et des silences), arêtes possibles/forcées par résolution contrainte. Graphe borné à 64 événements, 512 arêtes, une noire de silence et octave de mouvement. `score-counterpoint` et parcours d'entrées écrites exposent `written_voice_identity_candidates` ; moteur MIDI `orchestral_texture_context` expose `voice_identity_candidates`. Les relations de rôle et d'autonomie de C19/C23 demeurent séparées de la séparation implicite. C22 fournit la continuité de groupes et C25 les coordonnées écrites. Ces preuves couvrent le résultat opérationnel ; la reconstruction perceptive définitive exige d'autres informations.
