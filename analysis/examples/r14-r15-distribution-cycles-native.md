# R14–R15 — Redistribution des attaques et cycles concurrents

Parcours natif sur sept MIDI préexistants, 516 attaques, [run initial](https://github.com/leye0/AnaMu/actions/runs/47976889407) puis [run après correction](https://github.com/leye0/AnaMu/actions/runs/47976983512), checkout `8ea43412427755ca755966257403c262e382d7b4`. Les sept sorties ont été examinées. Fusion du code `f6507bbba2f5bef3664e47b334f6c2d8c7cb3d7f`. Le dernier ajustement du rendu Markdown n'est pas exécuté par ce parcours natif.

## Résultats

| Entrée existante | Attaques | Observations |
|---|---:|---|
| OCMUS-105/contre-rythme-3-contre-2-linearise.mid | 36 | 4 rapports 2:3, 4 réductions, une transition 5→4 attaques avec union conservée, coïncidence 0 supprimée |
| OCMUS-105/contre-rythme-3-2-trois-phases.mid | 60 | 12 rapports 2:3, disparition de coïncidence sans perte d'attaque |
| OCMUS-105/quatre-quarts-contre-cycle-trois-temps.mid | 68 | 5 redistributions, un cycle transmesure, 2 relations de périodes concurrentes |
| CM-343/deux-percussionnistes-hocket-vers-simultaneite.mid | 64 | 8→8 attaques à la transition; 0→4 dates partagées par mesure, 32→16 dates par bloc de quatre mesures |
| CM-343/deux-interpretes-ou-un-meme-motif.mid | 64 | 32→32 dates par bloc, 16 groupes réaffectés dans le noyau percussion existant |
| OMPRD-386/lineaire-versus-superpose.mid | 80 | aucun candidat dans le périmètre du détecteur ciblé |
| OPERC-160/shuffle-droit-inegal-demi-temps.mid | 144 | 2 redistributions, aucune relation de périodes concurrentes |

Le cas OCMUS-105 4/4 expose simultanément les périodes 1920 et 1440 ticks (rapport 4:3 non emboîté), puis 480 et 1440 ticks (rapport 1:3 emboîté). Le réalignement du premier couple est 5760 ticks et les rencontres observées 11520 et 17280. Le second a huit rencontres observées, chaque attaque de la couche lente étant aussi sur le flux de noire. Aucun deuxième système de barres n'est inféré. Un rapport non emboîté dans une seule mesure ne suffit plus pour déclarer un franchissement de barre.

## Clôture proportionnée

Les sources OCMUS-105 C-2, C-3, C-7 et CM-343 O1, ainsi que les preuves de contexte contrapuntique et contraintes déclarées déjà présentes dans R10 et percussion, soutiennent R14 : union, multiplicité, redistribution, distinction relais/simultanéité, affectation et contraintes conditionnelles sont opérationnelles. L'identité réelle d'un interprète et le sens stylistique du hocket ne sont pas déduits d'une piste. L'extension à d'autres configurations contrapuntiques et le rendu CLI intégral restent des sujets de convergence, pas une condition de preuve universelle.

R15 : cycles multiples et réalignement désormais démontrés. Reste à traiter les changements de période et les périodes fractionnaires relativement à la battue sur témoin approprié; la preuve de barres autonomes appartient à R31. R13 : rapports 2:3, phases, réductions et séparation entre géométrie et tactus démontrés dans le parcours antérieur; les dérives non isochrones et rapports simultanés supérieurs restent à démontrer. Les opérateurs partagés sont réutilisables pour évaluer des réalisations proposées; aucune composition produite.

Aucun nouveau morceau, aucune suite de tests, aucune CI existante modifiée.
