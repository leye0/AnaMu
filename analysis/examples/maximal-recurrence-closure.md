# M01 — clôture des récurrences exactes et invariants d'attaque

## Périmètre clôturé

La question de M01 est désormais couverte à toutes les longueurs admissibles : quelles fenêtres contiguës de groupes d'attaques dans une partition source MIDI (piste/canal) sont identiques par leurs hauteurs et leurs dates relatives, littéralement ou sous translation constante de hauteur ? Les notes simultanées, les multiplicités et les silences intercalaires restent inclus. L'égalité des durées des touches est un invariant indépendant. Le profil GM1 déclaré permet la translation sur les canaux mélodiques; le canal 9 et le profil inconnu sont comparés littéralement. L'analyse est celle des événements encodés, non celle de l'acoustique.

Les récurrences maximales encodent **toutes** les sous-fenêtres égales du périmètre, pas seulement un motif le plus long. Le noyau calcule, pour chaque paire de départs, la longueur du suffixe commun en comparant les multiensembles de hauteurs, les écarts d'attaque et, séparément, les durées de touches. Une paire n'est émise que si elle ne peut pas être prolongée à gauche; la récurrence est prolongée à droite jusqu'au premier désaccord. Toute sous-fenêtre exacte appartient donc à une paire maximale : on la prolonge vers la gauche puis vers la droite avec la même translation de hauteur et le même décalage temporel. Les bases attaques et attaques+durées ont chacune leurs propres paires maximales. La disjonction des événements, la longueur maximale d'une sous-fenêtre disjointe et les nombres de fenêtres partageant seulement le rythme (sans hauteur ni multiplicité) sont explicites.

Bornes configurables du noyau : au moins trois groupes par défaut, deux millions de paires de départs et vingt mille paires maximales **par partition**. Une partition dépassant une borne est bloquée sans résultat tronqué; les autres restent accessibles. Aucun plafond de longueur n'est imposé. Les anciens relevés à trois groupes restent disponibles pour compatibilité. Le détecteur `maximal_recurrence_context` est inscrit au registre et au concept existant `motif.exact_recurrence`, sans créer de concept redondant.

Ne relèvent pas de cette clôture : choix d'une segmentation perceptive, importance d'un motif, changement d'échelle temporelle, inversion, variantes approximatives, instrumentation et rôle harmonique/formel; ces dimensions ont leurs propres sujets D03. Le regroupement piste/canal ne présuppose pas une voix. Les contrôleurs, la pédale, les durées acoustiques et les tempi ne sont pas des invariants de ce mécanisme.

## Exécution musicale

Sources individuelles directement accessibles et vérifiées par empreinte Git :

- [Chopin, Prélude op. 28 n° 7](https://github.com/zz85/midiviz/blob/87950b0859a151cf76a654b1e2c25541d510ab93/midis/chpn-p7.mid), réalisation MIDI de Bernd Krueger (crédits inscrits au fichier), blob `cad3fcacb6ee3955014034867dc7fe40b5371ecf`.
- [The Weeknd, Blinding Lights, transcription mélodique BiMMuDa](https://github.com/madelinehamilton/BiMMuDa/blob/d9b2222f723432ab1b6474cf059d9c9c1e1f73fe/bimmuda_dataset/2020/1/2020_01_full.mid), blob `42482d06c9fcb5725645603fc7ba9828820486ac`.
- [Shaboozey, A Bar Song (Tipsy), transcription mélodique BiMMuDa](https://github.com/madelinehamilton/BiMMuDa/blob/d9b2222f723432ab1b6474cf059d9c9c1e1f73fe/bimmuda_dataset/2024/2/2024_02_full.mid), blob `9d224f1d705daa2d67873efd175e2e77bacd8b96`.
- [OCOMP-485, Seven-slot rotation study](../../docs/courses/berklee-online/OCOMP-485/exemple.mid), blob `3bc14a95fc7103f59aeabdbbd6d437f3cde5306a`.

Aucun MIDI tiers n'est recopié dans le dépôt. Les deux mélodies BiMMuDa ne sont pas des arrangements multipistes. Chopin est une réalisation MIDI, pas une affirmation sur toutes les éditions de la partition.

Lecture des quatre fichiers avec le module natif `midi_io.py` (blob `7aa93f64995d5b80156998184184f7957531df99`) et le noyau `exact_recurrence.py` (blob `b389dabbdde48c1b6bdf725927a952f2a9e74ee1`). Le parcours ciblé exécute aussi les fonctions `finding` et `maximal_recurrence_context` extraites du détecteur intégré (1 416 caractères concaténés, FNV-1a 4225152723, identiques au dépôt; SHA-256 local `4b870c239f5e233aca06a1e4cfab273902a8c71c3907162d5a4e64fc06246f59`). Le seul adaptateur du lecteur est la fonction SHA-256 utilitaire; le compilateur global de connaissances et la CLI intégrale ne sont pas exécutés. Six observations sérialisées en JSON strict. Les avertissements de canaux partagés (Chopin et percussion) ne sont pas des erreurs d'appariement; aucune fusion de pistes.

| Entrée | Notes | Groupes | Paires de départs | Paires maximales attaques | Paires maximales attaques+durées |
|---|---:|---:|---:|---:|---:|
| Chopin | 167 | 81 | 1 672 | 4 | 4 |
| The Weeknd | 296 | 296 | 43 660 | 202 | 159 |
| Shaboozey | 504 | 504 | 126 756 | 5 895 | 4 787 |
| OCOMP-485 | 144 | 144 | 5 112 | 194 | 194 |
| Total | 1 111 | 1 025 | 177 200 | 6 295 | 5 144 |

**Confrontation indépendante.** Pour chacune des six partitions sources, une énumération directe des départs et prolongements, comparant les multiensembles de notes avec décalages explicites plutôt que les suffixes dynamiques, produit exactement les mêmes 11 439 paires maximales : zéro absente et zéro supplémentaire. Les 830 couples départ/longueur distincts utilisés pour les contrastes rythmiques ont également été recomptés directement, sans écart. Ce relevé porte sur ces œuvres et les invariants déclarés, non sur un taux de détection perceptive. Il n'est pas une nouvelle suite de tests.

## Témoins interprétables

- **Chopin :** piste 1, groupes 2–8 et 26–32 (index zéro), retour littéral de sept groupes comprenant des accords. Les six premiers conservent les durées; les deux dernières notes du septième groupe ont des durées de 120 et 1 080 ticks selon la réalisation (PPQ 480). Le noyau trouve donc sept groupes d'attaques mais six avec durées identiques. Un déplacement de trois groupes à −7 demi-tons (ticks 4 800–6 700 et 7 680–9 580) conserve également les durées. Piste 2 : quatre groupes à −5 demi-tons, durées conservées. Les sept groupes du retour littéral ne sont pas à confondre avec les sept fenêtres partageant son rythme.
- **The Weeknd :** 98 attaques consécutives identiques (ticks 52 800–112 067 puis 129 600–188 867), malgré les silences internes; deux fenêtres seulement partagent ces dates relatives. Le résultat retrouve le matériau du retour de 32 mesures du rapport précédent sans imposer la grille métrique. Un autre retour de 27 attaques conserve les dates et les hauteurs mais non toutes les durées.
- **Shaboozey :** 117 attaques consécutives littérales avec durées (ticks 24 000–47 027 puis 54 720–77 747), également deux fenêtres rythmiques. Un retour transposé de sept attaques à +2 demi-tons possède 70 fenêtres partageant le rythme; le rythme seul serait peu discriminant. Les 10 682 paires maximales de la transcription ne sont donc pas 10 682 thèmes.
- **OCOMP-485 :** piste fixe, paire maximale de 69 attaques chevauchantes avec déplacement de trois groupes; cette paire ne prouve pas deux réalisations indépendantes de 69 attaques. La plus longue paire disjointe sur cette piste comprend 36 attaques. Piste mobile : 18 attaques chevauchantes, neuf pour la plus longue paire disjointe. Aucun déplacement chromatique n'est attribué à la percussion.

Deux décisions de portée ont été confrontées au fichier réel de Shaboozey : en profil inconnu, 4 492 paires littérales (aucune transposition); avec une borne de 1 000 paires de départs, la partition est explicitement bloquée avant calcul, et avec une borne d'une paire maximale elle est bloquée sans publication d'un préfixe trompeur.

## Clôture et suite

M01 atteint 100 % pour la recherche des récurrences exactes encodées dans le périmètre déclaré, en complément des familles affines, retours métriques et partitions notées déjà documentés. La preuve repose sur la propriété de couverture des paires maximales, les comparaisons directes sur les quatre entrées et les cas musicaux contrastés. La CLI globale reste une vérification transversale, pas une capacité annoncée comme exécutée ici. Les résultats sont réutilisables en composition pour vérifier si deux réalisations satisfont les mêmes invariants, sans générer de morceau. Prochaine étape : terminer M02, puis M10 et M16, sans rouvrir M01 sauf régression avérée.
