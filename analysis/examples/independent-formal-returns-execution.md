# Retours décalés — OCOMP-367

Exécution Python locale du 30 novembre 2026 sur le MIDI original `docs/courses/berklee-online/OCOMP-367/retours-decales.mid` (blob Git vérifié `0e9758a70a7515d9b6da0010cb777ef633db0555`). Lecture mido des attaques et signatures sans interpréter les marqueurs, 120 attaques, 480 PPQ, douze mesures de 2/4. Le module `formal_relations.py` (blob `8b465771b6f23f9690e5183139491a676e118033`) et son adaptateur `formal_observations.py` (blob `e5840db7f87091c689e56eaa0a6b83b0a32d4d25`) ont été exécutés directement sur les événements.

| Mesures | Collection exacte des classes attaquées |
|---|---|
| 1–4 | 0,2,4,6,8,10 : gamme par tons |
| 5–6 | 1,3,6,8,10 : collection pentatonique |
| 7–12 | 0,2,4,6,8,10 : retour de la gamme par tons |

Deux retours calculés et conservés :

- M7, tick 5760 : la collection et le dessin d'attaques de M3 reviennent ensemble.
- M9, tick 7680 : le dessin d'attaques de M1 revient deux mesures après la collection, sans nouvelle frontière de collection.

Les quatre positions d'attaque 0/240/480/720 et la hauteur minimale MIDI 46 à la première attaque sont invariantes sur les douze mesures. Le résultat distingue donc deux retours exacts, sans attribuer une importance thématique automatique à l'un d'eux. Les profils comprennent les multiplicités de hauteurs simultanées, y compris les doubles attaques de même touche; aucune durée ambiguë ni voix n'est inventée. L'écoute, le rôle du motif, la hiérarchie de forme et la généralisation restent à examiner. Cette exécution ciblée ne constitue pas un parcours intégral de la CLI. La comparaison de profils pourra aussi servir à évaluer une réalisation compositionnelle où deux retours sont intentionnellement décalés.
