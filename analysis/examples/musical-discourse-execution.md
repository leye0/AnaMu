# Passer du relevé à une lecture musicale

**Correction d'interprétation :** la phrase présentant le dernier refrain
comme une « présentation mélodique renouvelée » est retirée. Des différences
d'extrêmes de registre et de nombre de notes ne suffisent pas à établir ce
geste musical. Sur a19, la comparaison des attaques, hauteurs, durées et
vélocités alignées confirme la reprise à l'identique des deux sources
harmoniques, des deux parties de basse et de la batterie ; une ligne aiguë
varie localement, notamment vers 4:08 et 4:25. Le refrain reste le même.
Le récit conserve ces axes dans les détails mais ne les promeut plus, seuls,
en renouvellement mélodique. L'interprétation écartée et sa preuve manquante
sont explicites dans le JSON. Parcours a19 : 8,7944 s, données et texte
détaillé antérieurs conservés. [Comparaison sur le MIDI réel](refrain-variation-interpretation.json).

**Précision de lecture :** les gestes courts sont maintenant situés par leur
intervalle temporel, avec une occurrence au début de chaque refrain concerné.
Sur a19, Mi–Ré–Do♯ se retrouve notamment à 1:13,7–1:14,3,
2:31,2–2:31,8 et 3:59,7–4:00,3. Le récit emploie les mots usuels
refrain, pré-refrain, pont, break et outro, avec une forme proposée plutôt
qu'une certitude implicite. Sur a07, certaines frontières entre pré-refrain,
refrain et reprise instrumentale restent explicitement non départagées.
Le parcours CLI a19 réexécuté prend 8,6192 s ; données musicales et texte
détaillé sont conservés. Le nouvel exemple a07 est rendu depuis ses
observations réelles déjà conservées, sans nouvelle analyse du MIDI.
[Repères exacts et relevé de cette correction](musical-discourse-locations-execution.json).

La matière permettant cette étape était déjà présente dans les fiches. La
lecture courante s'en servait surtout pour calculer et décrire séparément
des phénomènes. Elle construit maintenant des arguments reliant matériau,
contexte et destination, et commence par cette interprétation. Le relevé
antérieur reste intégralement consultable dans les détails du même fichier.

## Méthodes effectivement mobilisées

| Fiche et passage | Apprentissage mobilisé | Application dans le texte |
|---|---|---|
| [AR-111, Q3](../../docs/courses/berklee/AR-111.md) | Examiner une transition avec ce qui précède et ce qui arrive après | Relier insistance, coupure partielle et reprise ; distinguer retrait temporaire et fin effective |
| [MUCO-242, Q2](../../docs/courses/mcgill/MUCO-242.md) | Comparer matériau commun, contexte et fonctions contrastées | Donner un rôle de repère aux retours ; examiner préparation, épisode contrastant et retour transformé |
| [CM-103, Q2](../../docs/courses/berklee/CM-103.md) | Confronter les variables et leurs divergences | Conserver les axes de registre et densité sans leur attribuer, seuls, un renouvellement mélodique ou un climax |
| [HR-215, Q2](../../docs/courses/berklee/HR-215.md) | Lire la note dans son accord et sa conduite | Expliquer le déploiement de l'accord et le mouvement autour d'un appui, au lieu d'énumérer seulement intervalles et occurrences |

Les sujets de cours et les protocoles AnaMu développés dans les fiches
restent distingués. Les notices institutionnelles n'attestent pas les
règles de rédaction ou le détail de l'algorithme. Aucun syllabus manquant
n'est reconstitué et aucune fonction classique de phrase n'est transférée
automatiquement à la pop.

## Ce qui change concrètement

Sur **a19**, le texte relie l'insistance sur Fa♯, son échappée vers l'aigu,
l'intervention plus tardive d'une autre ligne, les interruptions de plusieurs
couches et le retour d'un accompagnement plus fourni en grosse caisse.
Le retour répété de cet enchaînement soutient une lecture de préparation.
La nouveauté de parties dans l'épisode intermédiaire est examinée avec la
préparation familière qui suit et le retour connu auquel elle conduit :
cette destination donne une raison de discuter un pont. La fin dépouillée
est distinguée d'un retrait temporaire.

Sur **a07**, la lecture suit le retrait de batterie depuis environ 3:38
jusqu'à sa reprise vers 4:07, en traversant plusieurs passages d'activité.
Elle propose d'y lire une respiration par contraste d'accompagnement.
La–Fa♯–Ré et Sol♯–La–Sol♯ servent à expliquer deux gestes de ligne —
déploiement de sons d'accord et mouvement de voisinage. Les différences de
registre au retour restent observables dans les détails ; elles ne suffisent
pas à conclure que la présentation mélodique a été renouvelée.

Les bornes proviennent des observations MIDI déjà exposées. Les passages
d'activité suivent une grille de mesures ; ce ne sont pas des frontières
perceptives certifiées. Les gestes restent attribués à des sources
observées, sans élire une mélodie vocale. Les noms de notes du récit suivent
une convention d'affichage ; les variantes enharmoniques sont conservées
dans le relevé.

## Une interprétation vérifiable

`musical_discourse` consomme les relations déjà produites. Chaque paragraphe
conserve son texte, ses références d'observations, la méthode de fiche
mobilisée et une autre lecture possible. La nouvelle lecture ne nécessite
aucun nouveau détecteur ni nouvelle lecture de corpus.

Les liens de preuve d'a19 relient notamment la préparation à la comparaison
de percussion au retour. Ceux d'a07 conservent tous les passages traversés
durant le retrait, au lieu de ramener la respiration à la seule mesure où
des couches disparaissent. L'absence de coups de percussion après le
dernier retour est contrôlée avant de proposer une fin sur une ligne seule.

Les interprétations sont des propositions AnaMu fondées sur ces relations.
Elles ne sont ni des résultats d'écoute recueillis, ni des mesures d'émotion
ou d'intention. La rédaction est encore déterministe et limitée aux
configurations prises en charge : d'autres œuvres peuvent recevoir peu de
paragraphes, et ce travail ne clôt pas les sujets de Gemini. L'objectif
suivant reste d'étendre la profondeur et le choix des arguments, sans
remplacer une relation musicale manquante par une tournure littéraire.

## Parcours examinés

CLI réel, une œuvre à la fois, `analyse-piece --midi-profile gm1`, limites
de production conservées. Répertoires temporaires et sorties sous
`analysis/.cache/discourse/` via `TMPDIR` et `ANAMU_RUN_ROOT`.

| MIDI | Processus borné | Pic mémoire | Références d'observation résolues |
|---|---:|---:|---:|
| a19 | 8,7013 s | 201 916 416 octets | 19 |
| a07 | 6,4896 s | 169 668 608 octets | 34 |

Tous les champs musicaux antérieurs sont conservés ; le texte détaillé
antérieur est identique, octet pour octet, quand on l'extrait du nouveau
rendu. Les titres des méthodes sont vérifiés dans les fiches, les références
des paragraphes sont résolues et les sorties françaises relues dans leur
contexte. La syntaxe des deux modules est examinée. Aucune suite de tests
créée ou exécutée. Ces temps ne garantissent pas dix secondes sur tout le
corpus.

Lire les sorties courtes réellement produites : [a19](musical-discourse-a19.md)
et [a07](musical-discourse-a07.md). Le [relevé JSON](musical-discourse-execution.json)
conserve les paragraphes, leurs alternatives, les preuves et les empreintes.
