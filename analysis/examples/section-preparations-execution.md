# Préparations, trajectoires locales et coupures — a19 puis a07

Le CLI disposait des retours de matériau, mais il n'expliquait pas ce qui
les prépare. Cette livraison ajoute les contextes récurrents précédant un
retour, les profils linéaires par région et les coupures de touches par
source. Ils alimentent la lecture JSON et française, dans les parcours
rapide et complet, sans nouveau détecteur lourd.

## Ce que la confrontation avec Gemini apporte

| Sujet dans a19.md de Gemini | Matière maintenant produite par le CLI |
|---|---|
| Trois pré-refrains répétitifs avec entrées de couches | Contextes communs de quatre mesures à 61,231–70,928 s, 138,807–148,504 s et 227,291–236,988 s ; une autre source ne rejoint cette préparation que sur ses trois dernières mesures |
| Insistance mélodique puis montée finale | Piste 3 / canal 3 : 25 des 29 attaques singleton sont Fa♯3 ; la trajectoire condensée devient Fa♯3–Sol4–Fa♯4–Ré4, avec 25 répétitions, un mouvement de 1–2 demi-tons et deux sauts plus grands |
| Autres lignes et chœurs dans la préparation | Piste 2 / canal 2 : 26 attaques singleton, dont dix Fa♯5 ; piste 4 / canal 4 : neuf attaques, quatre Ré4. Les sources restent distinctes ; aucune n'est automatiquement identifiée comme chant |
| Coupure avant le refrain | Aux trois passages, les dernières touches de certaines couches sont relâchées environ deux noires avant le retour ; celles de la batterie, 1,515 noire avant. Une autre ligne continue : cela ne constitue pas un silence global de toute la séquence |
| Passage de pont contrastant avant la troisième préparation | Entre 187,291 et 227,291 s apparaissent pour la première fois les sources 10/9, 11/9 et 12/11 : respectivement 194, 182 et 21 attaques. Le JSON conserve les profils régionaux ; la position et les nouvelles couches soutiennent l'examen d'un pont, sans certifier ce nom |

Les canaux de cette table sont numérotés dès 1 ; ceux du JSON dès 0.
Les dates suivent le MIDI, sans alignement présumé avec le WAV envoyé à
Gemini. Les hauteurs et les fonctions de Gemini ne sont pas copiées : sa
description « Ré4–Mi4–Fa♯4 » n'est pas la trajectoire de la piste 3 dans ces
préparations. La piste 2 contient d'autres mouvements conjoints à un autre
registre ; l'identité de la mélodie entendue reste à établir.

Les intervalles sans aucune touche maintenue, batterie comprise, ne
dépassent ici que 0,0146 noire écrite dans ces préparations. Les coupures
par source sont donc utiles pour décrire l'arrangement sans inventer un
silence global. Les durées de touches de percussion, le sustain et la
réverbération ne constituent pas une mesure d'extinction acoustique.

## Relation et sources académiques

`section_relations.py` compare des réalisations fournies : profils de
trajectoires singleton, suffixe commun de contextes et complément d'une
union de touches maintenues. Les mêmes relations peuvent évaluer une
préparation proposée en composition. L'adaptation MIDI est intégrée dans
`piece_context.py` ; aucune règle de forme n'est dupliquée pour créer.

- [AR-111, Q3](../../docs/courses/berklee/AR-111.md) : interpréter une transition avec ce qui précède et ce qui suit ; séparer remplissage, préparation et fin.
- [MUCO-242, Q1 et Q2](../../docs/courses/mcgill/MUCO-242.md) : comparer matériau, contexte, registre et fonction de présentation ou préparation.
- [CM-103, Q2](../../docs/courses/berklee/CM-103.md) : distinguer densité, registre et dynamique au lieu d'additionner un score de tension.

Les procédures de ces fiches sont des propositions AnaMu. Leurs notices
institutionnelles n'attestent pas l'algorithme ni une règle universelle du
pré-refrain. Les syllabi détaillés manquants ne sont pas reconstitués.

La recherche compare exactement hauteurs, dates relatives, multiplicités
d'attaque et métriques, indépendamment des vélocités et des fins de touches.
Les attaques polyphoniques restent des barrières pour les trajectoires ;
aucune voix supérieure n'est sélectionnée. Elle examine au plus huit
mesures précédant les retours déjà étayés. Un suffixe atteignant cette
borne ne localise pas son début et n'est pas promu en préparation. Les
mesures et les dates d'attaque de destination restent séparées.

## Parcours réellement examinés

```sh
TMPDIR="$PWD/analysis/.cache/section-context/tmp" \
ANAMU_RUN_ROOT="$PWD/analysis/.cache/section-context/runs" \
PYTHONPATH=analysis python -m anamu_analysis.cli analyse-piece \
  /chemin/du/projet/corpus/pop/llm-analysis-blind50/a19.mid \
  --midi-profile gm1 --out analysis/.cache/section-context/final-a19
```

Même commande ensuite pour a07, une œuvre à la fois. Les temps du processus
borné sont **8,0077 s pour a19** et **6,1586 s pour a07** ; pics mémoire
191 045 632 et 162 492 416 octets. Ces temps ne garantissent pas dix secondes
sur tous les MIDI. L'appel direct de `piece_context` sur a19 a pris 0,159 s.

213 références de notes des suffixes d'a19 sont examinées dans le MIDI ;
dix comparaisons exactes entre occurrences et 36 intervalles sans touches
maintenues, globaux ou par source, sont vérifiés. Aucune intersection de
touche ne contredit les intervalles produits. Le contenu musical précédent
est conservé sur les deux œuvres, après exclusion des nouveaux champs,
de la nouvelle référence de cours et des métadonnées d'implémentation ou
de profilage. Les modules modifiés sont aussi analysés syntaxiquement.
Aucune suite de tests créée ou exécutée.

Sur a07, les sections récurrentes précédemment trouvées sont conservées,
mais aucun suffixe commun avec début localisable n'est produit par cette
recherche exacte. Cela ne nie pas l'existence de préparations : variations,
frontières hors mesures et relations moins littérales restent à traiter.
Cette livraison ne clôt ni la forme complète, ni les sujets audio,
prosodiques, harmoniques ou critiques de Gemini.

[Relevé localisé, empreintes et références de notes](section-preparations-execution.json).
