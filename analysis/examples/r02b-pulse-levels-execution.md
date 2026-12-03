# R02.b — Niveaux de pulsation concurrents à subdivision stable

3 décembre 2026 UTC (2 décembre à Montréal). Quatre MIDI pédagogiques existants, récupérés via GitHub et reconstruits localement à partir des octets, empreintes Git vérifiées avant lecture mido. 276 attaques, 56 profils couche-mesure et 548 niveaux (hypothèses de période/phase, y compris les grilles de phase zéro incomplètes). PPQ 480. Le noyau publié `pulse_levels.py` a été exécuté en Python (blob `4c9fc2c4485be69493d27064054df08cf02b7736`), sortie JSON stricte. Adaptateur local des fenêtres de mesures complètes et des attaques mido, mêmes identifiants track/event que le lecteur natif, profil GM1 explicitement choisi ; fonctions `observed_groupings` et `accent_grid_profiles` reprises du module `grouping_transitions.py` à `1d5a2c6`. Le lecteur natif intégral et la CLI n'ont pas été exécutés dans cette passe ; le [rapport R03](r03-grouping-closure.md) documente des exécutions natives antérieures de plusieurs de ces témoins. Aucun marqueur textuel utilisé. Ces 276 attaques appartiennent à des fichiers déjà étudiés, pas un accroissement du corpus.

## Quatre témoins

| Fichier | Blob Git | Attaques | Profils | Niveaux |
|---|---|---:|---:|---:|
| OCMUS-105/six-croches-6-8-vers-3-4.mid | 872925146d2b66d7ccafed4e9cec37ba69fc2e77 | 48 | 8 | 96 |
| OCMUS-105/neuf-huit-trois-hierarchies.mid | bffaa01474b79184620353e7d4b6d1e96718fa30 | 108 | 12 | 132 |
| OCMUS-105/contre-rythme-3-2-trois-phases.mid | 4c7a516e6734ab3d1c4dd1e03fa18eca470ec608 | 60 | 24 | 224 |
| OPERC-160/cinq-quatre-deux-hierarchies-et-neutre.mid | aeb07ba50dea003cdafd598b97386ee9b99831dd | 60 | 12 | 96 |

## Cinq transitions effectivement retrouvées

| Fichier / tick | Flux exact conservé (période, phase) | Niveau complet à tier strict avant → après | Durées des groupes soutenus (ticks) |
|---|---|---|---|
| Six / 5760 | (240,0) | (720,0) → (480,0) | 720+720 → 480+480+480 |
| Neuf / 8640 | (240,0) | (720,0) → aucun | 720+720+720 → 480+480+480+720 |
| Neuf / 17280 | (240,0) | aucun → aucun | 480+480+480+720 → 720+480+480+480 |
| Cinq / 9600 | (480,0) | aucun → aucun | 1440+960 → 960+1440 ; cinq noires toujours articulées |
| Cinq / 19200 | (480,0) | aucun → aucun | 960+1440 → aucune lecture différentielle ; cinq noires toujours articulées |

Dans le six, la période de surface 240 ticks reste articulée dans les deux blocs ; les grilles de 480 et 720 sont toutes deux occupables dans les deux blocs, mais seuls les tiers stricts séparent les appuis 720 puis 480. Au tempo MIDI constant 500000 µs/noire, les périodes valent respectivement 250, 750 et 500 ms. Le [contrôle acoustique antérieur](audio-pulse-execution.md) corrobore les deux reliefs sur des fragments de rendu, sans valider un tactus perçu.

Dans le neuf, la croche ne change jamais ; un groupement additif à durées inégales ne doit pas être remplacé par quatre battues également espacées. Dans le cinq, le flux des cinq noires reste exact, même avec des appuis de groupes inégaux puis une vélocité uniforme ; l'absence de tier différentiel ne signifie pas absence de mètre. Le mécanisme conserve séparément les appuis d'attaque et les lectures soutenues par des tiers.

Le témoin à deux flux ne déclenche aucune transition à surface stable : piste 1 / GM76, période 720 et phase 0 dans les douze mesures ; piste 2 / GM77, période 480, phases 0,240,120 par blocs de quatre. Les phases décalées sont retrouvées même lorsque la couche ne possède aucun groupement commençant à zéro. Le chiffrage 6/8 demeure encodé. Une grille incomplète à phase zéro n'est pas promue en grille complète, et une phase complète n'est pas une preuve de battue dominante. Le déphasage n'est pas un changement de période.

## Portée de clôture

Sources : [OCMUS-105](../../docs/courses/berklee-online/OCMUS-105.md), Apprentissage 1, C-1, C-3, C-6 ; [OPERC-160](../../docs/courses/berklee-online/OPERC-160.md), 5/4. Les apprentissages couverts par R02.b dans ce périmètre sont la distinction des niveaux de grille complets/incomplets, la séparation du flux et du relief, les durées égales/inégales des groupes, et les changements de lecture sur subdivision exacte invariante. Les phases multiples des flux complets sont conservées ; les phases incomplètes décalées, les grilles flottantes et le départage des couches appartiennent à R02.e/R02.d. La corroboration acoustique, la battue perçue/intériorisée et le choix d'un tactus restent dans R02.c/R02.f. La conversion physique relève de l'horloge existante, aucun tempo n'est estimé depuis les attaques. La matière disponible du sous-sujet est ainsi traitée dans le périmètre des mesures complètes /4 et /8 et des grilles entières explicitement choisies, pas dans tous les répertoires ni toute la perception métrique. Réemploi : évaluer une réalisation proposée pour conserver le même flux tout en changeant sa lecture et ses appuis, sans générateur de production. Aucun morceau, corpus, suite de tests ou CI modifié.
