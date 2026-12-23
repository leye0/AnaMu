# Mélodie et support harmonique réel — a07 puis a19

Le CLI décrivait séparément les accords et les intervalles mélodiques. Il
relie maintenant les attaques singleton d'une source aux collections
réellement actives d'une autre source : appartenance à chaque noyau nommé,
intervalles depuis sa fondamentale, mouvements locaux, métrique écrite et
événements qui soutiennent la lecture. Ce résultat alimente le JSON et la
section française « Lignes et accords réellement actifs ».

## Matière retrouvée face aux descriptions de Gemini

| Passage MIDI | Observation produite | Interprétation permise |
|---|---|---|
| a07, 129,231–129,692 s, puis retours | La4–Fa♯4–Ré4, piste 2 / canal 3, contre la source 1 / canal 1 | Arpégiation candidate de sons d'accord. La collection d'accompagnement admet Ré avec sixte et Si mineur septième ; les deux noms restent concurrents |
| a07, 132,923–133,384 s ; 140,308–140,769 s et retours | Sol♯4–La4–Sol♯4 sur Mi majeur | Broderie candidate : les extrémités appartiennent au noyau, La est hors de ce noyau, les deux mouvements sont conjoints et opposés |
| a07, 249,692–250,615 s et retours | Ré5–Do♯5–Si4 sur les lectures Ré avec sixte / Si mineur septième | Passage conjoint candidat, conservé sous les deux lectures sans compter deux occurrences |
| a07, dès 28,385 s, source 3 / canal 5 | Fa♯2–Mi2–Fa♯2 sur Fa♯ mineur | La même relation peut décrire une figure grave ; elle ne dépend pas de l'identification d'un chant |
| a19, 73,655–74,261 s et retours | Mi5–Ré5–Do♯5, source 1 / canal 1, sur La majeur de la source 5 / canal 5 | Descente conjointe avec note centrale hors noyau, distincte d'une arpégiation entièrement dans l'accord |

Canaux numérotés dès 1 dans cette table, dès 0 dans le JSON. Convention
Do4 = touche 60. Les cellules se chevauchent parfois ; ce ne sont pas des
phrases ni autant d'événements indépendants. Aucune de ces adresses n'est
automatiquement attribuée au chant. La description de Gemini constitue
une question à examiner, pas la source des notes ou des noms d'accords.

## Pourquoi les collections actives comptent

Un cycle d'attaques n'est pas une tenue d'accord jusqu'au changement
suivant. Sur a07, une autre adresse source ponctue le cycle avec des
accords courts, dont les touches sont déjà relâchées pendant une grande
partie de la ligne. Ce cycle est pertinent pour les retours mais ne donne
pas à lui seul le support harmonique de chaque attaque mélodique.

La lecture consomme donc les collections par source déjà émises par
`sonority_candidates` et regroupées dans `source_partitions`. Elle ne
prolonge pas les gates ni ne relance une analyse MIDI indépendante. Les
sources harmoniques et cibles sont distinctes. Chaque cellule requiert le
noyau complet à ses trois attaques ; une collection intermédiaire qui ne
conserve pas cette lecture interrompt la cellule. Les éventuelles lacunes
de touches entre collections sont exposées, avec un indicateur de support
continu. Les barrières polyphoniques ne sont jamais franchies, et les
gates inconnues ou repos dépassant les deux durées voisines arrêtent la
recherche locale selon l'opérateur de silence existant.

L'absence de noyau complet, par exemple une quinte sans tierce, ne permet
pas d'inventer la tierce. Les comparaisons nomment séparément sons du noyau
et sons hors noyau ; « hors noyau » ne signifie pas erreur ni ornement
certain. Une extension, une autre lecture d'accord ou le contexte de
phrase peuvent changer l'interprétation.

## Savoir commun et matière académique

- [HR-215, Q2](../../docs/courses/berklee/HR-215.md) : analyse note par note, préparation, conduite et résolution ; garder l'ambiguïté si les critères d'ornement manquent.
- [MUTH-150, Q3](../../docs/courses/mcgill/MUTH-150.md) : distinguer embellissement et changement d'harmonie, examiner approche, place métrique et sortie.

Les procédures détaillées sont des applications AnaMu fondées sur la
matière documentée ; elles ne remplacent pas les syllabi manquants. Les
seuils chromatiques d'un ou deux demi-tons ne reconstituent pas la graphie
diatonique. Ni retard préparé, ni appoggiature, ni fonction de phrase ne
sont certifiés par cette seule recherche de trois attaques.

La géométrie est celle de `reduction_relations.line_elaborations`, déjà
utilisée par le moteur. Les noyaux et qualités viennent de
`anamu.sonority.SPECS` via le lecteur de sonorités existant.
`section_relations.chord_relative_cell` combine ces relations pour une
réalisation fournie, en analyse ou pour évaluer un choix compositionnel.
Le relevé applique ainsi les mêmes notes La–Fa♯–Ré au contexte observé et
à un contexte Mi majeur déclaré pour comparaison : la qualification
d'arpégiation ne subsiste pas sous ce second noyau. Cette seconde
association est une évaluation déclarée, pas un événement prétendument
présent simultanément dans le MIDI.

Le module détaillé `melodic_harmony` conserve ses recherches de fonds
d'ensemble stables, extensions, gammes et trajectoires expressives. Ces
questions supplémentaires ne sont pas calculées pour produire ce nouveau
texte. Le consommateur local exploite les sonorités déjà demandées dans
le parcours rapide ; aucun budget musical n'est diminué.

## Exécution et examen des événements

Commandes `analyse-piece --midi-profile gm1` par défaut, MIDI originaux
a07 puis a19 séparément, avec les limites de production. Même configuration
de `TMPDIR`, `ANAMU_RUN_ROOT` et `PYTHONPATH` que les précédents
[parcours de lecture](regional-groove-execution.md), sorties sous
`analysis/.cache/melodic-context/`.

| MIDI | Processus borné | Pic mémoire | Comparaisons locales | Cellules distinctes |
|---|---:|---:|---:|---:|
| a07 | 6,6531 s | 178 917 376 octets | 214 | 86 |
| a19 | 8,5438 s | 201 187 328 octets | 507 | 47 |

Sur a07 : 48 arpégiations, 34 broderies et quatre passages candidats
distincts. Les 126 lectures brutes comprennent plusieurs noms pour une
même cellule : elles ne sont pas additionnées en autant d'occurrences.
Sur a19 : 16 arpégiations, douze broderies et 19 passages candidats.
Ces dénombrements concernent la portée de ce lecteur, sans attester
l'exhaustivité des ornements ou des phénomènes du morceau.

L'inspection de 1 525 / 1 622 références cibles vérifie l'appartenance et
la présence effective du noyau dans les notes maintenues de la source
indépendante. Pour toutes les cellules, les trois groupes d'attaques sont
réellement adjacents dans leur source ; les indicateurs de support continu
sont recoupés avec l'union des gates et les classes actives. Les comptes
de couverture concordent et le contenu musical précédent est conservé,
après exclusion des nouveaux champs et références. Les titres de sources
et la syntaxe des modules sont aussi contrôlés. Une erreur d'import du
rendu français, rencontrée pendant le développement, a été corrigée avant
ces exécutions finales. Aucune suite de tests créée ou exécutée.

[Relevé, cellules localisées, identités et empreintes](melodic-harmony-reading-execution.json).
