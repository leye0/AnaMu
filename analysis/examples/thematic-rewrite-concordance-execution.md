# M14 — concordance des variantes thématiques et des réécritures

Exécution musicale native : [Actions 48079637180](https://github.com/leye0/AnaMu/actions/runs/48079637180), commit 0f84224ee74b0927ab630f073322961a35240579. Cinq jobs réussis. Script `analysis/validation/m14_thematic_concordance.py`, trois fugues Humdrum intégrales, références et empreintes Git vérifiées comme dans [les variantes écrites](notated-thematic-variants.md). Les départs attendus n'entrent pas dans la recherche.

## Contrat

Pour chaque comparaison ordinale écrite (patron, voix, signe), indexer les réécritures combinées et segmentées des deux axes. Une concordance complète exige tous les couples d'identifiants de notes reconnus dans la comparaison ; un même départ sans aucun couple commun n'est qu'une alternative de même départ. Les couples partagés, manquants et supplémentaires, les frontières, le contexte de réduction et les indices des observations et relations restent accessibles. Aucun vote de méthodes ne devient une confirmation indépendante : les entrées utilisent les mêmes événements.

La fraction de tête est explicite sur le parcours natif, par défaut 3/4, sans modifier la définition d'une entrée intégrale. Les rapports bloqués restent signalés, sans traiter l'absence de concordance comme une réfutation. La limite du nombre de liens est explicite.

## Résultats

| Fugue | Fraction | Entrées intégrales | Départs variants | Comparaisons | Liens |
|---|---|---:|---:|---:|---:|
| BWV 851 | 3/4 | 9 | 8 | 8 | 342 |
| BWV 850 | 3/4 | 11 | 1 | 1 | 3 |
| BWV 850 | 8/13 | 11 | 24 | 24 | 76 |
| BWV 855 | 3/4 | 8 | 0 | 0 | 0 |
| BWV 855 | 1/2 | 8 | 1 | 2 | 4 |

Sur les 425 liens émis (dont trois du même départ de BWV 850 aux deux seuils), reconstruction des couples par produit cartésien des identifiants, vérification du patron, de la voix et du signe : aucun écart observé. Cette reconstruction vérifie les liens émis, pas l'exhaustivité indépendante de toutes les hypothèses musicales.

BWV 851 : 11 liens de totalité des couples reconnus, 318 partiels, 13 de même départ sans couple partagé. Les huit comparaisons disposent chacune d'au moins une réécriture retenant tous les couples reconnus. Tick 10320 : jointure 5+7, douze appuis écrits et frontières identiques, mais une autre hypothèse partage neuf couples et en ajoute trois au-delà de la tête. Tick 18960 : inversion 9/12, quatre alternatives conservent ces neuf couples. Tick 47760 : tête de dix, une arrivée écrite candidate dans l'étendue reconnue, réécriture écrite à deux appuis supplémentaires ; la fonction de cette tête n'est pas déduite. Les chevauchements d'autres entrées sont conservés.

BWV 850 : le départ m.20 (tick 36480) conserve les dix couples écrits, contre sept couples chromatiques dans une autre lecture. Abaisser la fraction à 8/13 fait apparaître 23 autres départs. En particulier, le départ trompeur m.11 (tick 19200) retient neuf couples, avec deux concordances totales sur les couples reconnus et deux partielles, et chevauche une entrée intégrale d'une autre voix. Ce contraste est important : la concordance structurale et le chevauchement ne suffisent pas à choisir une identité thématique.

BWV 855 : m.39 (tick 54720) ne passe pas à 3/4. À 1/2, les deux patrons fournissent treize couples chacun ; quatre liens combinés les conservent tous. Les deux recherches segmentées sur les modèles de 25 attaques sont bloquées par `relation_or_evidence_budget` aux deux seuils. Le résultat n'est donc pas une exploration complète de ces modèles ; la route combinée reste observée et les alternatives disponibles restent distinctes. La concordance ne tranche pas entre les deux patrons.

## Décision de clôture

M14.a–d : inversion et tête notées, jointures, variantes et résidus, relation explicite aux réécritures et au contexte, confrontation au départ trompeur et transfert sur trois fugues avec seuils contrôlés sont exécutés. Clôture du contrat descriptif, sans assimiler une tête ou une concordance à une reprise intégrale. Le discernement perceptif, la sélection de fonctions et la recherche autonome relèvent de M19/M21/M23 ; l'extension des budgets segmentés des modèles longs reste une limite documentée de M08. Aucun classement de faux départs en vérité universelle n'est revendiqué. Aucun test logiciel ni changement de CI existante.
