# R02.e — Trajectoires de phase conditionnelles et fluctuations humaines

3 décembre 2026 UTC. Sources : [OCMUS-105](../../docs/courses/berklee-online/OCMUS-105.md), apprentissages 1–2, C-3, leçons 1–4 et 9 ; [OPERC-160](../../docs/courses/berklee-online/OPERC-160.md), « Trois batteurs, le même motif à 105 BPM ». Les études AnaMu ne sont pas des devoirs universitaires ; la prise humaine provient de Groove MIDI Dataset v1.0.0 (Google Magenta, CC BY 4.0). Voir [R02.a/d](r02-contextual-pulse-execution.md) et [placement humain](performance-timing-execution.md).

## Mécanisme commun

Une grille de période et origine explicites affecte chaque attaque à une case la plus proche, sans changer les dates ni perdre les alternatives. Le résidu signé est une relation à la grille choisie, pas une erreur. Sur une phase répétée du cycle, les suites d'occurrences consécutives distinguent :
- résidu constant ;
- paliers exacts adjacents et déplacements discrets entre eux ;
- variation affine exacte, variation monotone ou alternance de signes ;
- segments strictement directionnels internes à une suite fluctuante.

Trois observations consécutives au minimum pour décrire une trajectoire ; deux résidus égaux suffisent pour un palier interne. Un manque, une égalité de distance ou une occupation multiple interrompt la trajectoire ; les identifiants sont conservés. Aucune interpolation ni déroulement automatique modulo la période. Une variation affine décrit un écart de période conditionnel à la correspondance ; elle ne démontre pas une intention, une dérive continue entre frappes ou la battue perçue. La même relation permet ultérieurement d'évaluer une réalisation proposée avec une grille de référence, sans imposer un placement.

`phase_trajectories.py` est appelé depuis `timing_profile` dans `performance_timing.py`. Le détecteur déjà intégré `performance_timing_profile` reçoit le nouveau champ, dans les profils agrégés et par touche brute. Les sorties sont des preuves géométriques conditionnelles ; pas de nouveau registre ou concept parallèle. La voie automatique existante reste limitée aux signatures /4 et aux références de double-croche ; le noyau accepte toute grille rationnelle explicite et un cycle de taille 1 ou davantage. Les couches et phases sont des choix de comparaison, pas des voix ou intentions inférées.

## Exécution musicale ciblée

Deux MIDI existants, octets récupérés par GitHub, reconstruits localement et blobs SHA-1 Git vérifiés avant lecture mido. Le module Python exécuté est identique au blob publié `c3477e763c6a85d5d2d0c8f415b46e0aad0db141`. Fonction `timing_profile` recopiée avec son ajout publié et primitive `nearest_grid` reprise du moteur ; adaptateur local mido pour attaques (indices piste/événement conformes au lecteur natif). Le détecteur complet, le lecteur natif et la CLI ne sont pas exécutés. Aucune nouvelle musique ni suite de tests.

| Entrée | Blob vérifié | Attaques relues |
|---|---|---:|
| OCMUS-105/contre-rythme-3-2-trois-phases.mid | 4c7a516e6734ab3d1c4dd1e03fa18eca470ec608 | 60 |
| OPERC-160/gmd-groove2-drummer7.mid | 1c5b9437e3b4c159d533922f4d882da21db104d2 | 254 |

**3:2, période constante mais phase mobile.** GM76, période 720 ticks, origine 0 : 24 résidus nuls, un flux constant. GM77, période 480, origine 120 : 36 observations consécutives, trois paliers de douze résidus chacun (-120, +120, 0). Les deux transitions sont +240 puis -120 ticks, aucune tendance directionnelle de trois observations. Ce n'est pas une accélération ni une dérive graduelle. En prenant l'origine 0 au lieu de 120, les douze frappes du palier intermédiaire sont équidistantes entre deux cases : treize cases exclues (dont une également occupée à la frontière), deux trajectoires constantes de 12 et 11 attaques. Le changement de référence change les preuves accessibles, sans changer la musique. Les deux lectures sont conditionnelles ; l'origine 120 a été choisie après examen du témoin pour montrer la comparaison des alternatives, elle n'est pas une estimation automatique du tactus.

**Prise humaine 7.** PPQ 480, 4/4, référence double-croche 120 ticks, cycle 16 cases, origine 0 ; cinq touches brutes (36, 38, 42, 44, 46), aucune interprétation GM du TD-11. Seize trajectoires de trois occurrences ou plus, toutes fluctuantes ; une case exclue pour occupation multiple. Sept suites courtes sans classification. Soixante segments strictement directionnels internes, dont quatre affines exacts sur leurs propres bornes. Par exemple touche 36, phase 7, cases 167 à 231 : résidus +15,+9,+5,0,-24 ticks (variation -39), immédiatement suivis d'un résidu +16. Une lecture limitée à cinq occurrences pourrait suggérer un rapprochement/avance progressifs ; le contexte complet invalide une dérive monotone globale. Touche 42, phase 6, cases 118 à 182 : -10,-6,-5,+1,+4, variation +14. Les phases de caisse 38 (4 et 12) comportent chacune 16 observations mais leurs trajectoires sont différentes et fluctuantes. Ne pas agréger ces mouvements comme une variation du tempo de tout le batteur, ni attribuer d'intention.

## Portée et suite

314 attaques relues, deux témoins déjà connus, pas de nouvelles attaques distinctes dans le cumul du domaine. La confrontation couvre paliers, déplacements, équidistance, occupation multiple, fluctuations et segments de variation sur une prise réelle. Les paliers alternatifs encodés de R02.a/d restent le complément de cette lecture. R02.e reste à 80 % : la trajectoire conditionnelle est opérationnelle, mais aucun témoin contrôlé de dérive continue n'a été identifié/exécuté ; il reste à confronter les phases partielles décalées et à traiter les glissements ambigus de période entière avec un repère indépendant. R09 reçoit une preuve de trajectoires locales sans prétention à une validation générale. R02.c/f (corroboration acoustique et battue intérieure) et R32 (CLI intégrale) restent ouverts. Pas d'écoute, de déduction de geste, de phase perceptive ou de preuve causale.
