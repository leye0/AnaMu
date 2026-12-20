# Substitution, emprunt, pivot — parcours musical du 30 novembre 2026

Exécution Python locale du module `tonal_context.py`, blob Git `f5a350d92f5bbffbd5752e2e3ceb227f2e5c0939`, sur trois fichiers existants dont les blobs ont été vérifiés. Lecture mido; tranches de touches actives sans lecture des marqueurs d'accords.

- **HR-211**, `substitution-deux-notes-guides.mid`, blob `3f6bb3b1a5d7cc87f23f6c59ad34814762ce376e`, 64 attaques : 28800–30720, D♭7→C, basse -1, notes-guides communes avec G7 (classes 5,11), si/do♭→do et fa→mi dans les lignes correspondantes. La variante G7 ordinaire ne produit pas ce candidat.
- **HR-211**, `une-note-change-iv-majeur-mineur.mid`, blob `7405cb89eddbeda05c0d6949ac268de12a81110c`, 64 attaques : 26880–28800, fa mineur (degré 4 du mineur naturel parallèle; la♭ extérieur à do majeur) entre deux appuis G7→C. Aucun emprunt correspondant dans la variante avec fa majeur.
- **CM-212**, `tonicisation-ou-region-en-sol.mid`, blob `6303dfee2f152a3158213ff471cd490a168e9e7e`, 132 attaques : la variante qui développe sol fournit deux pivots compatibles avant le premier D7→G soutenu : 38400–40320 C (I/IV) puis 40320–42240 Am7 (vi7/ii7). La variante qui revient à do ne fournit pas de pivot associé à une région soutenue. Une première exécution répétait les pivots à chaque appui ultérieur en sol : le parcours a été réexécuté en dédupliquant par transition et référence.

Les trois résultats sont des candidats, non des attributions de style ou de tonalité définitive. Les degrés sont des correspondances de collections diatoniques exactes, sans graphie ou réduction. Aucun fichier source modifié. Le noyau exécuté correspond au code intégré, mais la CLI et la compilation intégrale des sources restent à exécuter dans un checkout complet.
