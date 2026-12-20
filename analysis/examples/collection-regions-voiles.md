# Régions de collections — Voiles (Debussy), 64 mesures

## Source et exécution

Cas intégrateur : OCOMP-367, « Cas intégrateur — les 64 mesures de Voiles (14 novembre 2026) », et MUTH-350, cas comparatif sur partition. Source indépendante pour les événements écrits : [DCMLab/debussy_preludes, révision 1d3d5d2f](https://github.com/DCMLab/debussy_preludes/tree/1d3d5d2fad9bc80029bce10aa8af486efe983b7f), Laneve et al. (2023), DOI 10.1057/s41599-023-01796-7, tables annoncées sous CC BY-NC-SA 4.0. Les données de partition ne sont pas redistribuées.

Tables source : notes/l117-02_preludes_voiles.tsv (blob Git 97f7a6e408d9f4c9e70743fffa85c8d104178a51) et measures/l117-02_preludes_voiles.tsv (blob f76f1e02dbd07c03b3221f0f871c69fbf217d3e4). Récupération via connecteur GitHub ; transfert local de la projection des seules colonnes requises par l'adaptateur, sans modification des valeurs ou de l'ordre. Le checksum FNV-1a 32 bits des lignes de notes projetées (sans en-tête) est 0db55ecf, égal sur les deux environnements. Les 64 lignes de mesures ont été vérifiées contre leur projection (identifiants, dates, durée et navigation linéaire). Les SHA-256 des fichiers locaux projetés sont 2da326235baf70df542c8196097f7e142f1dcc00ebcf6ab329f99ab8838351f1 et a547eba7df927ac75bed6b98e5326429c47d15ced5fbffb601dae1016cdecb40 : ce ne sont pas les empreintes des fichiers complets externes.

Exécution Python réelle de analyze_dcml_collections sur ces projections : 1 082 lignes de notes, 955 attaques ordinaires, 28 lignes d'ornements dont 10 attaques, grille rationnelle exacte à 70 224 ticks/noire. Les 18 autres lignes d'ornements marquées comme continuations ne sont pas comptées comme attaques. Les événements liés ordinaires ne sont pas réattaqués. Le rapport JSON local contient les lignes source et leurs identifiants. Les deux modules exécutés ont été vérifiés par git hash-object avant publication. Le branchement CLI et les observations MIDI globales sont intégrés, mais la CLI et la compilation complète n'ont pas été exécutées dans cette session.

## Résultats, sans segmentation formelle forcée

| Base et seuil par mesure | Collection par tons (classes 0,2,4,6,8,10) avant le contraste | Pentatonique (1,3,6,8,10) | Retour par tons |
|---|---|---|---|
| Attaques, 0 ou 1/8 | m. 1–30 et 32–41 | 42–47 | 47–63 |
| Durée cumulée, 0 | m. 1–30 et 32–41 | 42–47 | 48–64 |
| Durée cumulée, 1/8 | m. 1–41 | 42–48 | 48–64 |

M. 31 : 20 attaques ordinaires, dont quatre hors de la collection par tons (G5 et Db6, deux fois chacun, lignes 395, 399, 405, 409). Elles représentent 20 % des attaques, mais seulement 26 334 / 368 676 ticks de durée de note cumulée, soit 1/14 ≈ 7,14 % ; à l'échelle m. 1–41, 26 334 / 21 593 880 ≈ 0,122 %. Le seuil 1/8 ne les efface pas et ne les qualifie pas d'ornements. Il explique pourquoi une lecture de région continue est compatible avec ces notes alors qu'une lecture stricte échoue.

M. 47 : deux attaques sur la classe 10, tandis que les segments écrits incluent 3, 6 et 10. Le retour strict par tons sur les attaques peut donc commencer ici, mais pas sur les durées. M. 48 : 27 132 / 228 228 ticks (≈11,89 %) étrangers à la pentatonique ; la compatibilité souple pentatonique persiste jusqu'à cette mesure, qui appartient aussi à la région par tons. M. 64 : aucune attaque, mais C4 et E4 liés, lignes 1082–1083, chacun durant deux noires. La région finale par tons sur la durée inclut correctement cette dernière mesure.

Les quatre parcours émettent chacun sept régions candidates, dont des collections diatoniques contenant la pentatonique sans couvrir tous leurs degrés. Avec les durées et le seuil 1/8, une hypothèse octatonique partielle existe aussi aux m. 45–48 ; ces hypothèses restent explicites, pas converties en tonalités. L'écart entre les deux bases d'observation évite une délimitation arbitraire. Pas de conclusion automatique sur le si bémol d'appui, l'axe perceptif ou le retour motivique à m. 58 : ils nécessitent d'autres indices.

## Transfert MIDI et limite du contrat

Le même calcul des fenêtres et régions a été exécuté via read_midi sur les six études MIDI de [posttonal-collections-execution.md](posttonal-collections-execution.md). Pour retours-decales, les appariements ambigus interdisent la voie des durées ; les attaques retrouvent tons entiers m. 1–4, pentatonique m. 5–6 et tons entiers m. 7–12, aux deux seuils. MTE-1403 donne deux lectures diatoniques concurrentes, sur les attaques comme les durées. MUTH-350, CP-350 et serie-ou-agregat ne donnent pas de région répondant à ces critères ; CM-311 donne une région candidate seulement selon les attaques avec 1/8. Il n'est pas nécessaire de leur imposer une collection dominante. Aucune suite de tests, aucun changement de CI ni génération de composition n'a été effectué.
