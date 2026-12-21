# H27 — Graphies écrites des dominantes et mouvements de notes-guides

## Périmètre et matière

Les fiches [MTE-1221](../../docs/courses/udem/MTE-1221.md) (Fa♯/Sol♭), [MUTH-251](../../docs/courses/mcgill/MUTH-251.md) (septième diminuée et destinations) et [HR-213](../../docs/courses/berklee/HR-213.md) (Q1, Q3) distinguent la classe chromatique, le degré effectivement orthographié et la fonction. Cette première extension de H27 est intégrée à la route générale `score_notation_context`. Elle complète, sans les remplacer, les candidats de [notation](notation-execution.md), de sixte allemande, de dominante, de substitution et de voicing. Le module `written_harmony_evidence.py` réutilise `spelled_interval`, `chord_candidates`, `alteration_description` et les candidats issus de `spelling_contexts`.

Pour une dominante à fondamentale observée (position fondamentale ou septième complète renversée), les différentes graphies réellement présentes de la fondamentale sont examinées. La paire (distance de degré modulo 7, distance chromatique modulo 12) permet de distinguer notamment quinte diminuée/quarte augmentée, quinte augmentée/sixte mineure, neuvième augmentée/tierce mineure et sixte augmentée/septième mineure. Le noyau fondamentale/tierce/septième reçoit un état compatible, contradictoire, inconnu ou non résolu. Une contradiction orthographique n'efface pas la lecture chromatique. Les notes d'altération gardent la description des possibilités chromatiques du noyau commun. Aucune fondamentale absente ni graphie MIDI n'est inventée.

Les candidats écrits préexistants de sensible diminuée, dominante septième, sixte allemande et substitution reçoivent des preuves de mouvement chromatique et diatonique séparées pour chaque note-guide. Le mouvement n'est calculé qu'entre deux tranches contiguës dans une adresse de ligne singleton aux deux dates. Les événements, chaînes liées, graphies de concert et écrites sont conservés. Une correspondance de touches n'est ni un appariement de voix ni une graphie : les groupes d'attaque MIDI existants sont référencés à partir de l'identifiant de l'attaque écrite, y compris pour une continuation liée. Le statut singleton/ambigu/absent et l'évidence de durée sont préservés. Le changement de graphie entre deux attaques contiguës de même touche est également détectable, mais ne certifie pas une réinterprétation fonctionnelle.

Les mêmes rôles écrits et relations d'intervalle pourront servir à évaluer une proposition de notation dans la composition future. Aucun choix de graphie ou de fonction unique ni génération n'est ajouté.

## Exécution musicale native

Le workflow musical autorisé [run 47197013413](https://github.com/leye0/AnaMu/actions/runs/47197013413), commit `b77c50ecc453f44dff1b0b85c7a66f50b895dc81`, a installé le package sur son checkout et exécuté six commandes `analyse` avec les MIDI et MusicXML pédagogiques existants. Les six codes de sortie sont 0, les rapports sont présents et toutes les attaques concordent exactement entre les modalités pour les six paires. Le [premier run 47196895968](https://github.com/leye0/AnaMu/actions/runs/47196895968) avait déjà réussi ; les observations ci-dessous proviennent du résumé du deuxième run, qui ajoute les exemples concrets de contradictions. Aucun test, morceau, changement de CI ou fichier de cours créé.

| Comparateur | Attaques MIDI/écrites concordantes | Lectures de dominante à fondamentale observée | Noyaux compatibles / contradictoires | Chemins de notes-guides | Preuves de notes-guides (conjoint écrit / autre graphie / autre mouvement) |
|---|---:|---:|---|---:|---|
| MTE-1221, Fa♯/Sol♭ | 64 | 5 | 4 / 1 | 5 | 10 / 0 / 0 |
| MUTH-251, quatre destinations | 128 | 8 | 8 / 0 | 12 | 20 / 0 / 0 |
| MUTH-251, diminué ornement/dominante | 64 | 2 | 2 / 0 | 3 | 5 / 0 / 0 |
| HR-211, substitution | 64 | 4 | 4 / 0 | 5 | 4 / 2 / 4 |
| HR-211, emprunt iv/IV | 64 | 4 | 4 / 0 | 4 | 8 / 0 / 0 |
| CM-211, six-quartes | 108 | 3 | 3 / 0 | 3 | 6 / 0 / 0 |
| **Total** | **492** | **26** | **25 / 1** | **32** | **53 / 2 / 4** |

59 preuves de notes-guides ont une attaque source dans un groupe singleton de la confrontation MIDI/partition. Il s'agit de lectures candidates sur des notes, pas de 59 événements indépendants ni d'une mesure de précision. Les 492 attaques ne sont comptées qu'une fois par paire.

### MTE-1221, mesure 5 : conflit de graphie dans le noyau

La lecture chromatique de La♭7 est conservée mais son noyau écrit est contredit par le Fa♯4 (touche 66), sixte augmentée relative à La♭2 (touche 44), plutôt que Sol♭4, septième mineure. La lecture de sixte allemande possède les deux mouvements conjoints attendus. La seconde occurrence de la verticale, orthographiée avec Sol♭, relève au contraire d'une lecture de dominante compatible avec sa graphie et sa destination. Ce ne sont pas deux accords différents au seul niveau des touches.

### HR-211, substitution : deux hypothèses sur le même mouvement

À l'indice de tranche 14, Do♭4 (59) monte vers Do4 (60). L'intervalle écrit est un unisson augmenté, non une seconde mineure. La même preuve chromatique apparaît pour le quatrième degré haussé dans la lecture concurrente de sixte allemande et pour la sensible chromatique de la dominante ordinaire de substitution. Les deux comptages d'autre graphie désignent donc un seul événement de mouvement évalué dans deux lectures. Le noyau écrit Ré♭7 reste compatible ; la lecture de sixte allemande n'a pas la même concordance orthographique. La substitution reste plausible malgré l'absence de mouvement conjoint diatonique de cette note dans la graphie de la source. Quatre autres mouvements ne satisfont pas les tendances chromatiques demandées par leurs hypothèses ; ils ne sont ni éliminés ni appelés fautes.

### MUTH-251 : diminution et contextes

Les quatre destinations donnent quatre chemins de sensible diminuée et huit chemins de dominante ; leurs vingt preuves de mouvements chromatiques et écrits concordent. Dans le comparateur ornement/dominante, le noyau garde seulement un chemin de sensible vers une destination effectivement reconnue, en plus de deux chemins de dominante. Une symétrie chromatique n'autorise pas à déclarer toutes les directions observées.

## Limites et suite H27

La première passe étaye les degrés de noyau et les notes-guides adjacentes sur les six comparateurs pédagogiques, pas sur un corpus de répertoire indépendant. Aucun de ces six MusicXML ne contient de symbole d'accord structuré ni de dominante avec les classes d'altération 1, 3, 6 ou 8 reconnues dans le contrat de voicing retenu. Aucun témoin positif de réorthographie sur deux attaques adjacentes de même touche n'est ressorti. Ces branches ne sont donc pas déclarées validées musicalement. Le suivi des tensions altérées écrites (extension ci-dessous, limitée à la classe 6), la lecture des symboles, les racines absentes, les trajectoires différées, les autres familles chromatiques et la confrontation sur œuvres réelles restent prioritaires ; ne pas convertir les résultats de A06 sur la transposition instrumentale en preuve de cette itération. H27 passe au palier 60 % et demeure ouvert.

## Extension — Quinte diminuée écrite (4,6) contre onzième augmentée (3,6)

`written_alteration_witnesses` réutilise `DOMINANT_DEGREES`, `root_relative_role` et `alteration_description` pour les classes relatives 1, 3, 6 et 8. Un témoin n'est émis que si la même tranche porte simultanément les coordonnées écrites exactes (0,0), (2,4) et (6,10) contre une graphie de racine réellement présente, sans contradiction ni graphie inconnue au noyau (`compatible_written_core`) ; la position de basse est enregistrée (`bass_is_root`) sans être exigée, et la fonction harmonique reste `not_established`. Pour la classe chromatique 6, `alteration_description` conserve les deux hypothèses (`flat_fifth`, `sharp_eleventh`), mais le rôle et les coordonnées écrits décident : (4,6) est `flat_fifth`, (3,6) est `sharp_eleventh`, jamais fusionnés. Un témoin est **complet** seulement si son mouvement de ligne contigu singleton existe (`next_contiguous_line_motion` non nul, règle inchangée) ; l'intervalle suivant écrit et de concert est alors rapporté, y compris l'unisson de continuation (0 demi-ton). Aucun voicing enrichi complet n'est revendiqué sans fondamentale, tierce et septième écrites compatibles simultanées : cette condition est constitutive de l'extraction, et le résumé l'expose (`complete_voicing_without_simultaneous_written_core: 0`).

Sur la route des symboles déclarés, `compare_symbol` expose désormais les coordonnées de noyau écrites effectivement présentes et `simultaneous_written_core_present` ; le résumé compte séparément les notes `flat_fifth` au statut `written_member` (membre écrit), avec ou sans noyau simultané. Les comptes de classe 6 y restent distincts par rôle.

### Source ajoutée

Les 26 sources initiales ne produisaient aucun témoin ♭5 complet (zéro classe 6 sur noyau compatible en route écrite, et aucun membre écrit ♭5 en route symboles). Une source publique épinglée a donc été ajoutée, comme prévu : **Chopin, Étude op. 10 n°4** (`scores_xml/Chopin_Etude_op_10_4.musicxml`, blob `36d936c14139130839cad17dffa68fd7942e16e8`, révision `e9aae6e57c3aca110d3e5f4eaeae6d4a307821ad`, dépôt `mac-marg-pianist/chopin_piano_score_dataset`, licence MIT, collection MuseScore). Elle ne contient aucun symbole déclaré (0 déclaration) : ses témoins relèvent uniquement de la route écrite. Sa recherche a aussi rencontré des tranches ♭5/#11 chez les op. 10 n°2 et n°10, non retenues ici car leur note ♭5 n'a pas de ligne suivante singleton (accord dans la même ligne) ou est exclue par ce même critère borné.

### Témoins ♭5 écrits complets (Chopin, op. 10 n°4)

| Span (ticks) | Racine écrite | Note ♭5 écrite (4,6) | Basse = racine | Intervalle suivant (écrit / concert) |
|---|---|---|---|---|
| [384, 385] | Do4 (60) | Sol♭3 (54) | non | Sol♭3 → La♭3 : seconde majeure écrite, +2 demi-tons |
| [408, 409] | La4 (69) | Mi♭4 (63) | non | Mi♭4 → Mi♭4 : unisson parfait, 0 demi-ton (continuation) |

Ce sont des tranches de texture pianistique chromatique, pas des étiquettes fonctionnelles : la lecture « dominante ♭5 » reste une sonorité sur noyau compatible, fonction non établie. Le premier témoin a sa ♭5 au plus grave de la tranche ; le second a la septième (Sol3) au plus grave. La route intégrée historique (`dominant_readings`, porte « basse racine ou V7 exact ») ne les admet pas et affiche donc 0 pour `flat_fifth@(4,6)` sur noyau compatible, tandis que `written_alteration_witnesses` les retient avec `bass_is_root=false` explicite. Pour la classe 6 en route intégrée, les comptes restent séparés (`written_pc6_compatible_core_role_counts` : `flat_fifth@(4,6)` et `sharp_eleventh@(3,6)`, zéros explicites par défaut).

### Contraste symbole / mélodie — *Fascinating Rhythm*

La source OpenEWLD déjà épinglée illustre la non-fusion sans témoin complet : sur le symbole déclaré Si♭7 avec degré 5 abaissé ([1028160, 1033200] en ticks de la source ; coordonnées déclarées (4,6)), la note mélodique Mi5 est un rôle `sharp_eleventh` (3,6) au statut `pitch_class_member_other_spelling` — la classe chromatique 6 déclarée est réalisée mélodiquement comme onzième augmentée, pas comme membre écrit ♭5. Une autre note, Fa4 sur Si9 ([937440, 967680]), est `flat_fifth` (4,6) mais `outside_declared_collection` (la quinte déclarée est naturelle). Comptes symboles de cette source : `flat_fifth@(4,6)=1`, `sharp_eleventh@(3,6)=1`, membres écrits ♭5 = 0. Un balayage des 502 fichiers OpenEWLD de la même révision (98 avec un bloc ♭5, dont 38 déclarations dominantes avec degré 5 altéré) n'a produit aucune mélodie `written_member` en (4,6) sous symbole dominant ♭5 parmi les fichiers lisibles ; ce résultat de recherche n'est pas promu en propriété du répertoire.

### Rapport par source (exécution locale du script h27)

Commande du workflow `h27-written-repertoire.yml` exécutée localement sur les sources épinglées (branche de tâche, sans push : le workflow n'a pas été déclenché pour cette itération et son filtre de branche vise `agent/harmonie-h27-symboles`). Le script termine sans erreur et conserve `execution.json` dans le répertoire temporaire du lanceur. « ♭5 écrits » = témoins `written_alteration_witnesses` en (4,6) ; « complets » = avec mouvement suivant. « #11 écrits » = témoins de noyau compatible en (3,6) sur la même route (les notes mélodiques #11 sous symbole, sans noyau simultané, apparaissent seulement dans les comptes symboles). Les zéros des sources en abstention signifient « aucun témoin établi », pas une absence prouvée.

| Source | État | ♭5 écrits (complets) | #11 écrits (complets) | Symbole : ♭5 membre écrit |
|---|---|---:|---:|---:|
| berlin | exécutée | 0 (0) | 0 (0) | 0 |
| foster | exécutée | 0 (0) | 0 (0) | 0 |
| bach66 | exécutée | 0 (0) | 0 (0) | 0 |
| mozart545 | exécutée | 0 (0) | 0 (0) | 0 |
| beethoven18-2 | abstention | 0 (0) | 0 (0) | — |
| mozart458-2 | exécutée | 0 (0) | 0 (0) | 0 |
| schubert-lindenbaum | abstention | 0 (0) | 0 (0) | — |
| schumann-dichterliebe2 | abstention | 0 (0) | 0 (0) | — |
| joplin-maple-leaf | exécutée | 0 (0) | 0 (0) | 0 |
| beach-prayer | abstention | 0 (0) | 0 (0) | — |
| sweet-georgia-brown | abstention | 0 (0) | 0 (0) | — |
| west-end-blues | exécutée | 0 (0) | 0 (0) | 0 |
| limehouse-blues | exécutée | 0 (0) | 0 (0) | 0 |
| honeysuckle-rose | exécutée | 0 (0) | 0 (0) | 0 |
| after-youve-gone | abstention | 0 (0) | 0 (0) | — |
| misbehavin | abstention | 0 (0) | 0 (0) | — |
| i-got-rhythm | abstention | 0 (0) | 0 (0) | — |
| tin-roof-blues | exécutée | 0 (0) | 0 (0) | 0 |
| see-see-rider | exécutée | 0 (0) | 0 (0) | 0 |
| trouble-in-mind | exécutée | 0 (0) | 0 (0) | 0 |
| lady-be-good | exécutée | 0 (0) | 0 (0) | 0 |
| dinah | abstention | 0 (0) | 0 (0) | — |
| squeeze-me | exécutée | 0 (0) | 0 (0) | 0 |
| nobody-knows | abstention | 0 (0) | 0 (0) | — |
| fascinating-rhythm | exécutée | 0 (0) | 0 (0) | 0 |
| black-and-blue | exécutée | 0 (0) | 0 (0) | 0 |
| chopin-etude-op10-4 | exécutée | **2 (2)** | 0 (0) | 0 |

Limites : les témoins de Chopin sont renversés et sans symbole déclaré ; la route symboles ne produit aucun ♭5 membre écrit simultané sur l'ensemble balayé ; les notes de classe 6 mélodiques isolées (#11 chez Berlin/Limehouse/Fascinating Rhythm) ne deviennent pas des témoins complets faute de noyau écrit simultané. Aucune fonction, aucune résolution de tension et aucune graphie élue au-delà du rôle écrit observé ne sont affirmées.

## Extension — Témoins positifs de réorthographies adjacentes

`written_harmonic_evidence` détectait déjà une réorthographie adjacente seulement entre deux tranches contiguës, sur une même ligne singleton aux deux dates, de même touche de concert (`enharmonic_same_pitch`), avec des attaques distinctes : même événement exclu (`u.id == v.id`), destination non-attaque exclue (`v.attack` faux, donc continuation liée), et — explicitement ajouté — même chaîne liée exclue. Une ligne à plusieurs notes aux deux dates reste `unavailable_line` : aucune voix n'est appariée à l'invention. La réinterprétation fonctionnelle reste `not_established` sur chaque ligne.

Le résumé écrit expose désormais, à côté du compte `adjacent_respelling_count`, un compte `adjacent_respelling_same_multiset_count` et jusqu'à cinq exemples bornés (`adjacent_respelling_examples`, même bloc sous `adjacent_respelling_summary`). Chaque exemple cite les indices de trames, la ligne, les identifiants de notes et d'attaques source/destination, les graphies écrites et de concert source/destination au format `[degré, altération, octave, touche]`, l'intervalle de concert complet, le statut du groupe MIDI de chaque attaque (`midi_coordinate_group` : `singleton`/`unavailable`/… avec ses attaquantes MIDI), l'indicateur `same_registered_multiset` enregistré, et `functional_reinterpretation: not_established`. Le résumé brut porte en outre `source_requirement: same_key_singleton_line_distinct_contiguous_attacks` et `non_singleton_line_status: unavailable_line`.

Cas synthétique de contrôle (rapport construit en mémoire, aucune lecture de partition) : Fa♯4 (touche 66, attaque `n0`, groupe `singleton`/`m0`) → Sol♭4 (touche 66, attaque `n1`, groupe `singleton`/`m1`), tranches 0→1 contiguës, même ligne, `same_registered_multiset: true`, intervalle de concert 0 demi-ton, 1 degré diatonique (`diminished`, `enharmonic_same_pitch: true`). Compteurs liées et réattaques du même événement : continuation liée → 0, réattaque du même événement → 0, destination non-singleton → 0, attaques distinctes non liées → 1. Ces contre-cas vérifient l'exclusion ; seul le cas positif est un témoin de détection, pas une preuve sur répertoire.

### Recherche de témoin positif : répertoire épinglé et comparateurs pédagogiques

Le script `h27_external_written.py` publie par source un bloc `adjacent_respelling` (`evidence_status`, `count`, `same_registered_multiset_count`, `examples`, `functional_reinterpretation: not_established`), avec zéro explicite `abstained_no_witness_established` là où la source n'a pas pu être lue. Exécution locale du script sur les 29 sources épinglées, branche de tâche `task/6faf208a-11fc-4090-bd47-62fd12b1f1b4`, sans push (le workflow `h27-written-repertoire.yml` vise des branches `agent/harmonie-h27-symboles` et deux tâches antérieures ; il n'a pas été déclenché pour cette itération — voir Validation ci-dessous) : **0 témoin adjacent sur les 18 sources exécutées, 11 en abstention avec zéro explicite, total 0**. Aucun exemple n'est donc produit sur le répertoire épinglé.

Comparateurs pédagogiques appariés MIDI/partition lus par la route historique `analyze` (MIDI `gm1` + MusicXML apparié, même opérateur que la CLI) :

| Comparateur | Réorthographies adjacentes |
|---|---:|
| MTE-1221, Fa♯/Sol♭ | 0 |
| MUTH-251, diminué ornement/dominante | 0 |
| MUTH-251, septième diminuée (quatre destinations) | 0 |
| HR-211, substitution | 0 |
| HR-211, emprunt iv/IV | 0 |
| CM-211, six-quartes | 0 |

Relecture MTE-1221 par la CLI existante (`analyse --midi-profile gm1 --score …` sur le couple `meme-touche-fa-diese-sol-bemol.mid` + partition appariée) : le finding `written_harmonic_evidence` rapporte `adjacent_respelling_count: 0`, `adjacent_respelling_same_multiset_count: 0`, `adjacent_respelling_examples: []`, avec `guide_source_midi_group_counts: {singleton_pair: 10}`. Le cas Fa♯/Sol♭ y reste ce qu'il est : deux lectures concurrentes (sixte allemande Fa♯ vs dominante La♭7 Sol♭) sur des tranches distinctes, un conflit de noyau écrit à la mesure 5 — **non** une réorthographie adjacente sur deux attaques contiguës de même touche. La CLI ne le promeut pas, et ce rapport ne le fait pas non plus.

Limites : aucun témoin positif réel (répertoire épinglé ni comparateurs pédagogiques) n'a été produit ; le seul positif observé est le cas synthétique de contrôle ci-dessus, qui prouve le format d'exposition et les exclusions, pas une occurrence dans une œuvre. Les lignes à plusieurs notes restent `unavailable_line` sans appariement de voix inventé, et la fonction reste `not_established`.

### Validation de cette extension

- CLI native `analyse` (profil `gm1`, MIDI + partition MTE-1221 appariés, sortie hors dépôt) : `adjacent_respelling_count: 0`, exemples `[]` — le cas Fa♯/Sol♭ n'est pas promu en réorthographie adjacente.
- Script `h27_external_written.py` exécuté localement (branche courante, `PYTHONPATH=analysis`, `RUNNER_TEMP` temporaire) : 29 sources lues, 18 exécutées / 11 abstentions, bloc `adjacent_respelling` présent partout avec zéro explicite en abstention, total adjacent 0 ; artefacts `execution.json` du lanceur examinés. Pas de suite de tests ajoutée (interdite par les consignes du dépôt) ; pas de workflow déclenché (la branche courante n'est pas dans le filtre du workflow `h27-written-repertoire.yml` et aucun push n'est autorisé par cette tâche).

## Extension — Candidates chromatiques non suivies : voisinage et lecture enharmonique

Deux candidates déjà produites par `chromatic_relations` n'entraient pas dans le suivi écrit, bien qu'elles aient des effets musicaux distincts :

- `common_tone_diminished_neighbor_candidate` (voisinage diminué à note commune) : produite par `diminished_relations` et déjà exposée dans `spelling_contexts`, mais le suivi écrit décrit l'arrivée d'une ligne vers la suivante uniquement pour la lecture de sensible (`diminished_leading_tone_reading`). Le pattern voisinage est un motif à trois tranches (retour exact des lignes) : il n'a pas de note-guide unique vers un cadre suivant.
- `enharmonic_dominant_seventh_reading` (dominante septième enharmonique) : produite par `augmented_sixth_relations` à partir des mêmes touches que la préparation de sixte allemande, mais `spelling_contexts` filtrait ce couple en ne gardant que la lecture germanique, puis ajoutait la même racine comme `dominant_seventh_candidate` ordinaire par `dominant_relation`. La coexistence des deux lectures sur les mêmes touches était donc perdue, et la lecture enharmonique n'avait aucun suivi de guides.

Cette extension réutilise les deux opérateurs sans nouvelle théorie chromatique. Dans `notation_relations.spelling_contexts` :

- chaque `enharmonic_dominant_seventh_reading` est conservée aux côtés de sa préparation germanique sur la même tranche, avec son propre `spelled_shape_compatible` vérifié contre la forme dominante écrite (`dominant7`/`dominant7_without_fifth`) réellement présente — séparément de la forme `german_sixth` de la lecture germanique. La racine correspondante n'est plus dupliquée comme `dominant_seventh_candidate` ordinaire à la même tranche.
- le voisinage reçoit un `spelled_shape_compatible` global (existence d'une forme `diminished7` écrite à la tranche), sans racine ancrée : c'est une compatibilité de collection, pas une fonction certifiée.

Dans `written_harmony_evidence.written_harmonic_evidence` :

- la lecture enharmonique entre dans `guide_paths` avec ses rôles propres (`enharmonic_leading_tone`, `enharmonic_seventh`), ses mouvements chromatiques attendus calculés exactement comme pour `dominant_seventh_candidate`, et ses statuts écrit/chromatique séparés. Elle n'est **pas** conditionnée à `arrival_modes` : la lecture enharmonique est suivie même lorsque sa propre cible n'est pas observée (`support: target_not_observed`), exactement comme la préparation germanique déjà suivie sans condition d'arrivée.
- le voisinage reçoit un bloc dédié `common_tone_diminished_neighbors` : pour chaque ligne stable et chaque ligne voisine, les deux jambes `prior -> current` et `current -> following` sont rapportées séparément sur l'axe écrit (`written_pitch`) et l'axe de concert (`concert_pitch`), uniquement entre tranches contiguës singleton. Une ligne absente, non-singleton ou à graphie inconnue est exposée explicitement (`unavailable_line` avec raison, ou `chromatic_spelling_unknown`) plutôt qu'appariée par classe de hauteur. `retained_across_all_three` (ligne stable) et `returns_to_prior_registered_pitch` (ligne voisine) sont calculés sur les touches enregistrées, pas sur les graphies.

Le résumé écrit expose en outre un bloc `german_enharmonic_coexistence` (une ligne par tranche où les deux lectures coexistent sur la même racine, avec leurs rôles de guides respectifs, leurs `spelled_shape_compatible` séparés, le support et les modes d'arrivée de la lecture enharmonique) et les comptes/exemples bornés du voisinage (`common_tone_diminished_neighbor_count`, statuts par jambe, exemples). Aucune équivalence enharmonique n'est convertie en graphie ni en fonction certifiée : `written_spelling_certified: false`, `harmonic_function: not_established`, `resolution_function: not_established` et `midi_spelling_inferred: false` restent partout. Une compatibilité de forme écrite observée n'est jamais promue en fonction : la lecture germanique peut être compatible en forme pendant que la lecture enharmonique ne l'est pas, et inversement (voir ci-dessous).

### Comparateurs pédagogiques appariés (CLI native `analyse`, profil `gm1`)

Commandes `analyse --midi-profile gm1 --score <partition>` sur les couples MIDI/partition appariés existants, sorties hors dépôt. Toutes les attaques concordent (`all_attacks_match: true`).

| Comparateur | Coexistence germanique/enharmonique | Voisinage à note commune |
|---|---|---|
| MTE-1221, Fa♯/Sol♭ | **1** — tranche 4 `[7680,9600]`, racine pc 8 partagée ; germanique compatible en forme (`german_sixth` vraie), enharmonique non compatible ; cible enharmonique pc 1 non observée | 0 |
| HR-211, substitution | **1** — tranche 14 `[28800,30720]`, racine pc 1 partagée ; germanique non compatible en forme, enharmonique compatible (`dominant7` vraie) ; cible enharmonique pc 6 non observée | 0 |
| MUTH-251, diminué ornement | 0 | **1** — tranche 2, évidence écrit complète (`complete_written_evidence`) : ligne stable tenue (unisson parfait écrit et concert, 0 demi-ton des deux côtés) ; voisines : seconde majeure aller/retour (±2 demi-tons, ±1 degré), unisson augmenté aller/retour (−1/+1 demi-ton, 0 degré), seconde mineure aller/retour (±1, ±1) |
| MUTH-251, quatre destinations | 0 | 0 |
| HR-211, emprunt iv/IV | 0 | 0 |

Relecture MUTH-251 (diminué ornement) par la CLI : `common_tone_diminished_neighbor_count: 1`, statuts de jambes `{stable_line:reported: 2, neighbor_line:reported: 6}`, sans ligne `unavailable_line` — les huit jambes sont rapportées en écrit et de concert, et chaque ligne voisine revient à sa touche d'avant. La tranche jumelle 10 du même comparateur (même collection diminuée, résolution de sensible observée) ne porte **pas** de candidate voisinage : le pattern de retour exact n'y est pas produit, et le suivi ne le fabrique pas.

Relecture HR-211 (substitution), tranche 14 : les deux lectures partagent les mêmes touches {49, 56, 59, 65} et la même racine pc 1. La lecture germanique (cible dominante pc 0, guides `lowered_sixth`/`raised_fourth`) n'est pas compatible en forme écrite, alors que la lecture enharmonique (`dominant7` sur Ré♭, guides `enharmonic_leading_tone`/`enharmonic_seventh`, cible pc 6 non observée) l'est. Les deux mouvements enharmoniques sont `other_motion` (aucune tendance chromatique) : l'équivalence enharmonique n'est ni une graphie certifiée ni une fonction — seule la forme écrite effectivement présente est comparée, séparément pour chaque lecture. Cas symétrique MTE-1221 tranche 4 : germanique compatible, enharmonique non, mêmes statuts `other_motion`.

### Répertoire épinglé (script `h27_external_written.py`)

Exécution locale du script sur les 29 sources épinglées (branche courante, `PYTHONPATH=analysis`, `RUNNER_TEMP` temporaire, sans push) : 18 sources exécutées, 11 en abstention. Les blocs `german_enharmonic_coexistence` et `common_tone_diminished_neighbor` sont présents partout, avec zéro explicite `abstained_no_witness_established` en abstention. **Total sur le répertoire épinglé : coexistence 0, voisinage 0** — aucune des 18 sources exécutées ne produit de préparation germanique avec lecture enharmonique associée ni de voisinage à note commune déjà produit par `chromatic_relations`. Ce zéro signifie « aucun témoin établi sur ces sources », pas une absence prouvée dans le répertoire ; les témoins positifs observés sont les comparateurs pédagogiques ci-dessus.

### Validation de cette extension

- CLI native `analyse` (profil `gm1`, MIDI + partition appariés, sortie hors dépôt) sur MUTH-251 (ornement et quatre destinations), HR-211 (substitution et emprunt) et MTE-1221 : sorties complétées avec code 0, `all_attacks_match: true` partout ; les lectures germanique et enharmonique coexistent sur les mêmes tranches à MTE-1221 f4 et HR-211 f14 avec des compatibilités de forme opposées ; le voisinage MUTH-251 f2 est exposé en jambes écrites et de concert complètes.
- Script `h27_external_written.py` exécuté localement : 29 sources, 18 exécutées / 11 abstentions, blocs de coexistence et de voisinage présents partout, totaux explicites 0/0 sur le répertoire épinglé ; artefacts `execution.json` du lanceur examinés. Le workflow `h27-written-repertoire.yml` n'a pas été déclenché pour cette itération (branche courante hors de son filtre, aucun push autorisé par cette tâche) ; son execution locale équivalente est celle ci-dessus. Pas de suite de tests ajoutée (interdite par les consignes du dépôt).

## Extension — Jonction du voisinage écrit à la comparaison ornementale sur frames de partition (chantier 37)

Le bloc existant `common_tone_diminished_neighbors` (non réécrit) est désormais relié, par `frame_index` exact et `span_ticks` égal au span de la tranche médiane (`frame_evidence[1].span`), aux lignes de `ornamental_harmony_context` calculées sur les frames de partition (`score_notation_context` / `written_chromatic_elaboration_comparison`). La jonction (`attach_neighbor_to_ornamental`) ne fabrique aucun candidat : une tranche médiane sans voisinage exact reçoit `written_neighbor_evidence: []` et `written_neighbor_join_status: no_exact_written_neighbor_at_middle_frame`. Le finding `written_harmonic_evidence` est émis dès que `common_tone_diminished_neighbors` est non vide, même sans dominant/rootless/guide/respelling. Les jambes exposées dans le résumé portent en plus `same_event`/`same_tie_chain` (déjà présents dans les lignes complètes), `written_spelling_certified: false` et `harmonic_function: not_established` restent partout ; `spelled_shape_compatible` reste celui du candidat de `notation_relations.spelling_contexts`.

Validation locale (CLI native `analyse --midi-profile gm1 --score …`, sorties hors dépôt sous le tmp imposé, code 0, `all_attacks_match: true`) :

- MUTH-251 diminué ornement, variante A (tranche 2, span `[3840,5760]`) : ligne conjointe `joined_exact_frame_index_and_span`, 8 jambes `reported` (2 stables, 6 voisines), intervalles écrit et concert présents, `same_event`/`same_tie_chain` par jambe, `retained_across_all_three: true` sur la ligne stable.
- Tranche jumelle B (tranche 10, résolution de sensible, `different_target`) : `written_neighbor_evidence: []`, aucun candidat voisinage fabriqué ; le seul voisinage du rapport reste la tranche 2.
- Témoins négatifs déjà documentés rejoués : MUTH-251 quatre destinations (0 voisinage, 0 ligne conjointe), MTE-1221 Fa♯/Sol♭ (0 voisinage, tranches 4/12 jointes avec évidence vide explicite), HR-211 substitution (0 voisinage, tranche 14 vide explicite) — le pattern n'est pas généré hors retour exact de lignes.
- Voisinage seul : prédicat d'émission évalué sur le rapport réel avec les autres blocs vidés (`common_tone_diminished_neighbors` non vide → émission vraie), et `score_notation_context` tronqué aux frames 0–3 émet `written_harmonic_evidence` + `written_chromatic_elaboration_comparison`.
