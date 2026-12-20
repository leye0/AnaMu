# Josquin : canon de mensuration, proportions écrites et finales

## Source et périmètre

[MUTH-202, cas de mensuration](../../docs/courses/mcgill/MUTH-202.md) cite le deuxième Agnus Dei de la Missa L'homme armé super voces musicales. Le témoin est l'encodage [Jos0603e du Josquin Research Project](https://github.com/josquin-research-project/jrp-scores/blob/main/Jos/Jos0603e-Missa_Lhomme_arme_super_voces_musicales-Agnus.krn), New Josquin Edition 6.3, Jesse Rodin et Victoria Chang, édition électronique 2011–2013, blob Git renvoyé fb3fec13bbe9a797aced92863412eef79d97b70e. L'indication canon 3-ex-1 figure à la ligne 342 ; elle n'est pas utilisée pour décider les correspondances. Aucun encodage tiers redistribué.

Audit des durées sur le fichier entier par le connecteur : quatre horloges terminent à 773760 ticks, aucune divergence temporelle aux barres, 140 différences de graphie de barres avec même numéro. Sections II et III aux ticks 201600 et 297600. Les valeurs rythmiques sont les durées réalisées de cet encodage, les rscale sont des indications de présentation non remultipliées. La lecture de la mensuration originelle reste distincte.

## Opération

Comparer les rangs à partir des premières attaques des parties dans chaque section explicitement marquée. Réutiliser affine_parameters, matches_note, interval_signature et key_interval_overlap. Le rapport rationnel initial détermine l'orientation plus rapide/plus lente; la plus longue suite d'attaques et hauteurs correspondantes est retenue, avec transposition directe ou inversion. Toute déviation de durée, y compris la dernière note d'une voix, est localisée. Le caractère terminal est distinct d'une déviation intérieure. Les queues et le temps effectivement coactif des événements correspondants restent visibles. Un groupe de trois parties exige des relations couvrant chaque séquence plus courte, des durées intérieures compatibles et une composition cohérente de tous les paramètres affines entre paires. Cette règle ne conclut pas que toutes les queues suivent le même modèle, ni que tout le canon a été retrouvé. Limites : préfixes uniquement, trois voix par groupe corroboré, 32 lignes/4096 attaques par section, pas de variantes mélodiques ni lecture des signes de mensuration.

Réutiliser modal_endpoint_profile à partir des événements écrits, par section. Retenir toutes les rotations des collections diatoniques de perte minimale par attaques ou durée. Fins, interruptions et ambitus des lignes distincts. Les lignes silencieuses ne sont pas les lignes exclues pour accords, chevauchements ou franchissement d'une limite. La route score-counterpoint expose les deux familles dans le même profil. Le lecteur accepte les barres synchrones au même numéro avec marque de dissimulation et conserve les étiquettes, les préfixes y de notes masquées et les commentaires explicites de section à date synchrone. Aucune hypothèse de segmentation de phrase automatique.

## Exécution réelle ciblée

Lignes 333–476 de Jos0603e, Agnus Dei II complet, mesures 36–60 et barre 61, FNV-1a 32 bits 4e4cbbbe (2040 octets ASCII, vérifié). Adaptateur local de quatre spines, liaisons et graphies, utilisant le module kern_rhythm. Horloges relatives à la section, toutes à 96000 ticks à la fin, PPQ 480. 138 attaques après fusion des liaisons; spine:1 Bassus 47, spine:2 Tenor silencieux, spine:3 Altus 23, spine:4 Superius 68. Module mensuration_relations.py exécuté localement et publié à l'identique, blob 13c3a2ed2037925b99a3521068ebbd4a83eefaa5; primitives réutilisées localement, sortie JSON sérialisée. Pas de CLI intégrale ni compilation du registre; le lecteur modifié et la route d'intégration ne sont pas exécutés de bout en bout dans cette passe.

| Source plus rapide → réponse | Rapport durée | Déplacement | Rangs appariés | Durées divergentes | Coactivité des rangs appariés |
| --- | --- | --- | --- | --- | --- | --- |
| Bassus → Altus | 2:1 | +7 demi-tons | 23/23 | 0 | 46080 ticks |
| Superius → Bassus | 3:2 | -12 demi-tons | 47/47 | 1 terminale | 55040 ticks |
| Superius → Altus | 3:1 | -5 demi-tons | 23/23 | 0 | 30720 ticks |

Un seul triple corroboré (superius, bassus, altus) : rapport 1 : 3/2 : 3, déplacement 0/-12/-5 demi-tons, 23 rangs communs à trois. Equivalent entier 2:3:6, **pas** 1:2:3. Les trois paires sont des transpositions directes. Le bassus termine sur D, ligne 473; son correspondant superius de rang 46 (zéro-indexé), ligne 427, dure 1280 ticks. La durée attendue du bassus est 1920 ticks; il tient effectivement 3840 ticks, depuis 92160 jusqu'à 96000. Les attaques non appariées plus loin dans le superius et le bassus ne sont pas assimilées à des erreurs. L'altus respecte les 23 durées appariées. Le résultat concerne cette réalisation éditée; la fiche MUTH-202 cite un autre comparateur à rapports 1:2:3, qu'il ne convient ni de corriger sans examiner cette édition ni d'imposer au présent témoin.

Les sept classes diatoniques C D E F G A B sont présentes, zéro attaque hors de la meilleure collection (base C). Les trois parties actives finissent au même tick, bassus et altus sur D (D3 et D4) et superius sur F4. Les deux fins D soutiennent la rotation dorienne; la fin F soutient une rotation lydienne concurrente, sans prouver un changement de mode ou une finale historique. Le tenor n'a aucune attaque. Les autres rotations restent candidates sans appui terminal. Cette lecture relie explicitement le canon, la divergence de longueur mélodique et la clôture simultanée, sans déduire une fonction harmonique tonale.

## Suite

Étudier d'autres canons documentés et d'autres sections du même cycle, les proportions avec décalage d'entrée, les transformations internes et la relation aux clausulae, notamment finales modales historiquement attestées. Définir un cantus explicite pour l'étude d'espèces. Aucun corpus, test/CI ni génération modifiés.
