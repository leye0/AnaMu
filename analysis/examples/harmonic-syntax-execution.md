# Formules et marches — 2 décembre 2026

## Matière et opération

Lecture directe de Luce Beaudet : [définition de la formule](https://bw.musique.umontreal.ca/nm/2categorie.htm), [catalogue](https://bw.musique.umontreal.ca/nm/catalogue.htm), [instructions](https://bw.musique.umontreal.ca/nm/instruction.htm), [définition de la marche](https://bw.musique.umontreal.ca/nm/marche.htm), [classification](https://bw.musique.umontreal.ca/nm/classification-marche.htm). Les formules peuvent varier et la marche concerne la reproduction immédiate d'un modèle plurifonctionnel. La basse est un indice, non une fonction suffisante. Les schémas du catalogue sont graphiques : les neuf gabarits du noyau sont une première sélection générique de syntaxe tonale, **pas les vingt motifs numérotés de Beaudet** ni une reproduction des douze types de marche.

`harmonic_syntax.py` (blob Git local et publié `56f20feb259dce350221e87948cf5d5aaac4e03b`) consomme les mêmes ancrages que `harmonic_paths` et les unités de `functional_units`. Les suffixes compatibles distinguent degré observé, slot de substitution et destination non jouée. Les récurrences comparent le profil des dates, la basse et les collections par rapport à leur tonique candidate. Le modèle de marche compare deux à six sonorités coattaquées, avec transposition chromatique exacte, dates relatives et basse enregistrée. La condition sur les seules quintes réduit les confusions avec une chaîne ordinaire; elle ne suffit pas à établir un type de marche. Le noyau reste utilisable sur des réalisations proposées en composition.

## Exécution locale

Python/mido sur onze fichiers pédagogiques existants, 477 attaques, 103 ancrages, 24 unités candidates, 59 lectures de formules, 14 rapprochements et une marche candidate. SHA recalculés tous conformes. Les neuf premières entrées reprennent les fichiers et SHA de [functional-units-execution.md](functional-units-execution.md); elles ne constituent donc pas neuf nouveaux témoins indépendants. Les deux ajouts :

- `docs/courses/berklee-online/OLART-234/cadencer-sans-conclure.mid`, SHA `87448c2edcdd58508b2e5c509a8155a259decf68`.
- `docs/courses/berklee/HR-216/exemple.mid`, SHA `3355aaf3d7b24531202f8d05b1988cf91d254c84`, 416 octets. La copie de ce tour est conforme, contrairement à celle signalée provisoire dans dominant-paths-execution.md; la chaîne de dominantes est ainsi observée sur une entrée vérifiée.

| Fichier | Attaques | Ancrages | Formules | Rapprochements | Marches |
|---|---:|---:|---:|---:|---:|
| HR-114 | 46 | 7 | 5 | 0 | 0 |
| MTE-12042 | 35 | 8 | 7 | 1 | 0 |
| CM-212 | 15 | 5 | 3 | 0 | 0 |
| MUTH-151 | 26 | 6 | 4 | 0 | 0 |
| MTE-12041 | 34 | 8 | 6 | 0 | 0 |
| HR-112 | 35 | 7 | 4 | 1 | 0 |
| MTE-1220 | 17 | 4 | 4 | 0 | 0 |
| MUTH-150 | 16 | 4 | 4 | 0 | 0 |
| HR-212 comparatif | 100 | 23 | 15 | 11 | 0 |
| OLART-234 | 108 | 22 | 2 | 0 | 0 |
| HR-216 | 45 | 9 | 5 | 1 | 1 |

Les neuf gabarits ont au moins une lecture compatible dans le lot, parfois par substitution et non littéralement. Les comptes sont des lectures, pas des occurrences indépendantes ni une mesure de couverture.

- MTE-12042 : Dm–G7–C (3840–7680) et Fm–G7–C (9600–13440) partagent la charpente II–V–I avec substitution de IV au II pour la seconde, sans effacer le fa mineur. C–A7–Dm–G7–C (0–7680) conserve la destination locale en ré et le slot VI de A7.
- HR-112 : deux Dm7–G7–Cmaj7, 0–3840 et 7680–11520, mêmes collections relatives. Le second appartient à un trajet contenant A7.
- HR-212 : I–IV–V–I de 0–5760 et 17280–23040; la lecture I–II–V–I par substitution peut aussi être rapprochée de I–II–V ouvert (5760–9600) et I–II–V–vi (23040–28800). Les destinations ouverte et détournée sont distinguées; aucune arrivée fictive sur I. La fin en dominantes parallèles G7–A♭7–B♭7 n'est pas une marche candidate de plusieurs sonorités.
- HR-216 : E7–A7 (0,1920) puis D7–G7 (3840,5760) reproduisent le modèle à −2 demi-tons de basse (classe 10), mêmes profils d'attaques [0,1920], mêmes collections relatives; Cmaj7 suit à 7680. Lecture simultanée de chaîne de dominantes. La deuxième phrase Fmaj7–D7–G7–Cmaj7 ne devient pas un ii littéral : II est un slot de D7.
- OLART-234 : le moteur coattack ne retient que le parcours ouvert final 17760–18720, alors que le rapport cadential-trajectory-execution.md documente cinq arrivées par tranches actives. C'est une lacune de l'adaptateur coattack (arrivées avec deux classes, notes tenues), pas absence de ces cadences. Priorité : confronter les deux bases d'observation, plutôt que relâcher le seuil global.

Le terminal ne résout toujours pas GitHub. Exécution isolée avec primitives nécessaires et construction des ancrages reproduites localement (sans enrichissement jazz) comme pour les unités fonctionnelles; sérialisation JSON réussie. Pas de CLI intégrale ni suite de tests. Pas de nouveau morceau. Les formules graphiques du catalogue, marches diatoniques et leur structure tripartite, interpolation avec saut explicite, basses caractéristiques à plusieurs niveaux et corpus d'œuvres complètes restent ouverts.
