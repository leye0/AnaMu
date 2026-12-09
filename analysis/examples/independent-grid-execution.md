# A07.c — Grilles métriques locales indépendantes

## Capacité et matière
La lecture de MusicXML distingue désormais les conteneurs de mesures de chaque partie, les signatures datées propres aux portées et les coordonnées temporelles communes. Le chemin explicite `score-notation --independent-grids` utilise le vrai lecteur avec `allow_independent_grids=True`; le chemin historique conserve son contrat de grille commune. Si les grilles divergent, `measures` est vide et `part_measures` conserve les adresses locales; aucun numéro de mesure global n'est inventé. Une déclaration de partie réinitialise les surcharges antérieures; une déclaration de portée à la même date reste prioritaire. Les régions résultantes sont explicites, sans déduction de la battue.

Sources: [OCMUS-105, apprentissages 1 et 3 et leçons 5–7, 11–12](../../docs/courses/berklee-online/OCMUS-105.md), [CM-320, Q1–Q3](../../docs/courses/berklee/CM-320.md). Les groupes et frontières relèvent de l'écriture; la battue ressentie, les accents et les intentions stylistiques demandent des preuves supplémentaires. Les objets locaux sont disponibles pour les futurs raisonnements métriques ou la composition; les consommateurs qui supposent des mesures globales ne sont pas appelés sur ce chemin.

## Exécution musicale examinée
[Run 48228706912](https://github.com/leye0/AnaMu/actions/runs/48228706912), commit `20e64828756c2b048f3c364630b4a9d09e876e37`, [requête](../validation/requests/architecture-a07-independent-grids.json), trois cas réussis; résultats relevés dans le journal du job 148046797809.

| Parcours | Observations |
| --- | --- |
| MTE-1221, projection de signatures locales sur la réduction de piano existante | 17 conteneurs sur 68 noires; portée 1 en 3+1/4, portée 2 en 2+2/4, héritage sur les 17 conteneurs. 68/68 événements conservés (64 attaques); 64/64 attaques et durées MIDI concordantes. Pas de signature globale inventée. |
| CM-343, projection de barres de partie sur la partition de percussions existante | 16/16/16 conteneurs deviennent 15/16/16; P1 est en 8/4 pour le premier conteneur, P2 et P3 restent en 4/4. À la noire 4, seule P2/P3 ont une frontière. Les trois parties se terminent à la noire 64. 320/320 événements, dont 288 attaques, conservés. |
| MTE-1221, parcours historique natif sans projection | 64 paires singleton exactes, 64 durées égales, aucun orphelin, aucune ambiguïté de coordonnées. |

Les projections temporaires modifient les déclarations et, pour CM-343, une frontière de conteneur; aucun événement musical n'est créé ou déplacé. La comparaison est un multiensemble (partie, portée, voix, genre, dates rationnelles, hauteurs, instrument, attaque, liaisons); elle ne prétend pas établir la stabilité des identifiants lors d'un rebarage (A02). Aucun témoin natif de polymétrie indépendante n'est revendiqué. Aucune modification du corpus ni de la CI.

## Limites et clôture
La capacité de distinguer les grilles de parties et les signatures de portées est opérationnelle sur ces projections. La notation sans mesure, les barres internes propres à une seule portée, les interactions complexes entre changements de divisions et backups, et l'interprétation des accents ne sont pas certifiées. L'absence de grille globale ne doit pas être consommée comme l'absence de mesures locales. A07.c ne reçoit pas automatiquement le statut 100 % : le périmètre restant doit être distingué des améliorations marginales lors de l'intégration avec la PR #198.

## Clôture A07.c — intégration et notation non mesurée

Le lecteur distingue maintenant la déclaration explicite `senza-misura` de l'absence de déclaration : signature nulle, durée déterminée par les événements écrits, aucune longueur de mesure nominale. Le rétablissement d'une signature mesurée reprend à la position déclarée. Une barre MusicXML explicite est conservée avec sa partie, sa position left/middle/right, son style et le XML source ; aucune portée d'application supplémentaire n'est inventée. Les adresses métriques de chaque événement indiquent sa partie/portée, son conteneur, le décalage rationnel et le statut de sa région. La route indépendante partage les trames de hauteurs, les relations de graphie et les alignements MIDI du moteur ; les consommateurs exigeant une grille globale restent séparés.

[Run 48230658598](https://github.com/leye0/AnaMu/actions/runs/48230658598), commit `7b6081fc426778f037da2d89abea83002be70901`, job 148053347094 : quatre parcours réellement exécutés sur le dépôt synchronisé avec main c309cc9. Journaux examinés :

| Parcours | Résultat |
| --- | --- |
| MTE-1221, deux groupements par portée | 68/68 événements préservés, 68 adresses métriques déclarées, 64/64 attaques et durées MIDI. |
| CM-343, conteneurs de parties désalignés | 320/320 événements préservés ; 320 adresses déclarées, frontière locale à la noire 4 ; fin commune à 64. |
| MTE-1221, notation native | 64 paires exactes, 64 durées égales, aucun orphelin. |
| OMPRD-386, projection sans mesure du premier conteneur | 419/419 événements préservés (416 attaques), 14 événements sans mètre déclaré et 405 mesurés ; barre interne pointillée à la noire 2, retour en 4/4, étendue totale 128 noires. |

L'absence de mètre est un choix de représentation dans cette projection et non une découverte sur l'œuvre originale. Les projections n'ajoutent aucun événement musical. Les deux premières preuves réitèrent les cas précédents sur la branche intégrée ; le dernier démontre la distinction entre conteneur écrit, barre explicite et métrique.

**Clôture 100 % du périmètre A07.c** : les attributs datés, divisions compatibles, métriques additives et locales, barres explicites et régions non mesurées sont utilisables par le moteur et démontrés. Les écritures sans coordonnées temporelles, les barres de portée sans encodage explicite, les déplacements de curseur incompatibles avec les divisions, la perception de la battue et l'intégration de tous les consommateurs ne sont pas revendiqués. A14 porte le parcours intégré général ; aucune obligation de certifier toutes les variantes de MusicXML pour fermer la capacité de représentation décrite. Les études existantes restent en lecture seule. Aucun changement de CI, ni test unitaire, ni composition.
