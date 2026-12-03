# Continuité interrompue et fragmentation — M10

## Savoir et portée

Les fiches [MUTH-151](../../docs/courses/mcgill/MUTH-151.md) (Q1, Q2, comparateur sentence/période/hybride) et [MUCO-242](../../docs/courses/mcgill/MUCO-242.md) (apprentissages 1–2, Q1–Q2) distinguent déplacement, économie des moyens, fragmentation et direction formelle. Leurs exemples MIDI sont des comparateurs AnaMu, pas des œuvres assignées par McGill. Le concept existant `motif.adjacent_cell_sequence` reste le point d'intégration.

- Un invariant de hauteurs relatives et de dates d'attaque peut revenir après du matériau contrastant. On retient au moins trois occurrences, au plus deux cellules intercalaires par lien, tous les appuis et cellules non appariées. Une interruption ne signifie pas que des notes manquent à la source. Le déplacement entre occurrences et le déplacement par cellule écoulée sont distingués (rapport rationnel exact).
- Une réduction de l'effectif d'attaques n'est pas seule une fragmentation : un préfixe ou suffixe propre d'une fenêtre précédente d'une ou deux mesures doit correspondre à une cellule cible, qui revient ensuite sous transformation (ou répétition). L'étendue du modèle et les lectures de frontières concurrentes restent disponibles. On ne déduit ni une réduction perceptive ni une accélération progressive générale.
- Les opérations réutilisent `pattern_relation`, les grilles et les références cadentielles du mécanisme existant. Elles peuvent vérifier une transformation proposée, sans produire de musique. L'intégration se fait dans `sequence_observations` et son fournisseur `formal_context`, sans registre ni nouveau détecteur.

## Exécution musicale locale, 2 décembre 2026

Trois MIDI du dépôt ont été récupérés en base64 et leurs empreintes Git recalculées : MUTH-151/sentence-periode-hybride.mid `66e784dee30a2c8fccaf8f9f77aa68d1af5c6b38` (148 attaques), MUCO-242/exemple.mid `d5fc583485675ca0bf23499b830d9782dbc78ce3` (46), MUTH-151/exemple.mid `01d28b82458c73425e26d8c29ee2522f8824df67` (26). Exécution Python des deux nouveaux noyaux avec mido, appariement des touches et sélection des pistes/canaux monophoniques; fonctions de comparaison et de parcours adjacents reproduites à partir des modules du dépôt. Grilles 480/240 ticks; référence de do majeur déclarée pour le premier MIDI, conformément aux arrivées déjà rapportées dans [adjacent-cell-sequences](adjacent-cell-sequences.md). Pas d'exécution de la CLI complète ni du nouveau bloc d'intégration natif dans cette passe.

| Entrée | Résultat des nouveaux noyaux |
|---|---|
| MUTH-151, phrase | 1 retour interrompu chromatique, le même sur l'axe diatonique; 1 fragmentation diatonique |
| MUCO-242 | 0 nouvelle lecture, les déplacements/densifications adjacents restent traités par le mécanisme antérieur |
| MUTH-151, harmonie | 0 nouvelle lecture |

Sur la ligne piste 1 canal 0, grille 240 ticks, les mesures 10, 11 et 14 (indices 9, 10, 13) ont les clés MIDI [76,74,72], [69,67,65], [76,74,72]. Les mesures 12 et 13 ne correspondent pas à cet invariant sur cette grille. Déplacements chromatiques -7/+7, soit -7 et 7/3 par mesure écoulée; diatoniques -4/+4, soit -4 et 4/3. La direction s'inverse : retour apparenté et non marche régulière. Le fournisseur intégré déduplique la seconde lecture lorsque l'axe chromatique suffit déjà.

Les mesures 3–4 (indices 2–3) comptent sept attaques sélectionnées. Leur préfixe de trois attaques est repris aux mesures 5–6 : [72,74,76] puis [74,76,77]. Déplacement diatonique +1, sans déplacement chromatique uniforme entre ces deux cellules. C'est la continuation fragmentée du comparateur pédagogique. Les deux dimensions, étendue du modèle et déplacement, sont distinctes. Le lien n'établit pas de lui-même la fonction de continuation dans une autre œuvre.

## Limites et suite

Les exemples sont pédagogiques existants, non une validation indépendante sur des œuvres de répertoire. Les paramètres bornent la recherche; ni les longues interruptions, ni les changements de segmentation libre, ni les fragmentations successives à plusieurs échelles ne sont clôturés. Pas d'inférence de fonction harmonique, cadence, perception, identité thématique ou causalité. Vérifier le parcours intégré et des séquences de répertoire indépendantes avant clôture de M10. Aucun test unitaire, d'intégration ou de régression créé/exécuté, aucune CI modifiée.
