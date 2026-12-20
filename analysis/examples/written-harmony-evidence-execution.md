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

La première passe étaye les degrés de noyau et les notes-guides adjacentes sur les six comparateurs pédagogiques, pas sur un corpus de répertoire indépendant. Aucun de ces six MusicXML ne contient de symbole d'accord structuré ni de dominante avec les classes d'altération 1, 3, 6 ou 8 reconnues dans le contrat de voicing retenu. Aucun témoin positif de réorthographie sur deux attaques adjacentes de même touche n'est ressorti. Ces branches ne sont donc pas déclarées validées musicalement. Le suivi des tensions altérées écrites, la lecture des symboles, les racines absentes, les trajectoires différées, les autres familles chromatiques et la confrontation sur œuvres réelles restent prioritaires ; ne pas convertir les résultats de A06 sur la transposition instrumentale en preuve de cette itération. H27 passe au palier 60 % et demeure ouvert.
