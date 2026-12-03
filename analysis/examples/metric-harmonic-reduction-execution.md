# H26 — Réductions métriques, arpèges et retours à plusieurs échelles

## Connaissance et opération commune

[MUTH-528, Q1 et Q2](../../docs/courses/mcgill/MUTH-528.md) distingue les niveaux de surface et de structure, les interprétations concurrentes et les retours locaux/globaux. [CM-211, BWV 846, mesures 1–4](../../docs/courses/berklee/CM-211.md) compare l'arpège écrit et sa réduction I–ii4/2–V6/5–I. Ce travail ne reproduit pas une analyse schenkerienne complète.

Le noyau `harmonic_reduction.py` réemploie le profil des attaques de `formal_relations`, les gabarits de sonorités existants, `dominant_relation`, `six_four_geometry` et `figure_key`. Les tranches actives et identités restent la surface; aucune note n'est effacée et aucune voix n'est interpolée. Mesure déclarée, demi-mesure, quart de mesure forment trois niveaux candidats. Chaque fenêtre contient les dates et IDs des attaques, les notes actives (y compris les notes entrantes), les classes, les durées d'activité par classe, les silences, les graves enregistrés, et le nombre de tranches où la collection entière est réellement simultanée.

Une collection exacte devient un appui candidat si elle est verticalement invariante sans silence, ou si deux demi-fenêtres ont le même profil enregistré (au moins trois groupes), la même collection active et aucune interruption. Ces critères sont des choix de recherche, pas une loi de l'harmonie. Les autres fenêtres restent non résolues; une répétition littérale peut être reconnue sans lecture harmonique. Les gabarits symétriques et les alternatives sixte ajoutée/septième sont conservés. La partition métrique la plus grossière étayée est une proposition parmi les fenêtres emboîtées conservées, non une segmentation unique.

Les arêtes tonales réemploient les primitives existantes sur des **collections projetées**, sans fabriquer de voix. Le grave doit être le même registre dans toute la fenêtre. L'inventaire projeté des 6/4 reste distinct de celui des figures littérales. La recherche des retours à collection identique et des inclusions s'arrête devant les fenêtres non résolues et les gaps, avec horizon de douze fenêtres; l'inclusion ne prouve pas une hiérarchie structurelle.

En parallèle, un contexte de grave enregistré stable peut réunir fenêtres répétitives non classées et appuis classés. Les collections supérieures retirent uniquement la touche de basse enregistrée, pas toute sa classe. Les événements partagés et ceux couvrant chaque tranche sont distingués; une même hauteur ne prouve pas une tenue. Les retours sous ce grave conservent les fenêtres intérieures non résolues, sans leur inventer une fonction. Ces relations servent également à évaluer une future élaboration compositionnelle en fonction de ses appuis, sans moteur de génération.

Les routes existantes `tonal_continuation` (MIDI GM1 explicite) et `score_notation_context` (MusicXML) publient le même noyau, coordonnées et identités de source distinctes, avec deux concepts du registre commun adaptés à leurs entrées. Aucune duplication de la théorie des accords.

## Exécution réelle

Noyau Python exact, blob recalculé `5fce68f0265a333cf261721d1d9aabf72b2ac4b8`, exécuté sur cinq entrées existantes entières. Le comparateur Bach, [wtc1p01.krn](https://github.com/humdrum-tools/bach-wtc/blob/master/kern/wtc1p01.krn), édition Bach-Gesellschaft, encodage Walter Hewlett, blob Git vérifié `2ce4e85ed4ed262d82d9ab84ee02b8c8201654ae`, a été transféré sans perte; l'encodage tiers n'est pas redistribué. Adaptateur local strict pour les deux splits initiaux non étiquetés du fichier, horloges indépendantes, durées pointées, liaisons et accords groupés, IDs de rangée/jeton. Aucun ornement développé. Le lecteur kern natif ne prend pas en charge cette double division initiale; ne pas confondre cet adaptateur avec un nouveau lecteur publié. Les deux MIDI et deux MusicXML du lot H07, aux empreintes documentées dans [le rapport H07](six-four-closure-execution.md), ont été relus avec les lecteurs natifs dans le paquet local minimal. Reprise du sweep de tranches, du profil d'attaques et des gabarits existants, extraits pertinents de tonal_relations/harmonic_geometry et grille formal_observations (fonctions formelles sans effet sur la grille substituées localement). Sorties JSON sérialisées.

| Entrée | Attaques | Tranches | Mesures | Fenêtres | Appuis sélectionnés | Non résolues sélectionnées | Arrivées compatibles | Retours stricts | Contextes de grave stable |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Bach BWV 846 | 549 | 545 | 35 | 245 | 29 | 12 | 3 | 6 | 8 |
| Rameau 3 | 196 | 124 | 27 | 189 | 18 | 80 | 0 | 0 | 0 |
| Rameau 35 | 360 | 67 | 11 | 77 | 17 | 24 | 0 | 0 | 0 |
| CM-211 MusicXML | 108 | 27 | 26 | 182 | 24 | 20 | 1 | 9 | 2 |
| MTE-1221 MusicXML | 64 | 16 | 17 | 119 | 12 | 20 | 1 | 3 | 1 |
| Total | 1277 | 779 | 116 | 812 | 100 | 156 | 5 | 18 | 11 |

Les mesures incluent les mesures partielles et silences fournis. Les fenêtres emboîtées et les tranches ne sont pas des observations indépendantes. 9 figures 6/4 projetées (2+1+3+3+1); elles ne sont pas des figures nouvelles indépendantes de H07. Les deux Rameau servent de contre-cas: aucun appui de mesure entière promu, bien que certains quarts soient littéralement invariants. Aucun résultat d'arrivée de cette route ne nie les relations locales de H07. Pas de comparaison indépendante de toutes les fonctions ni écoute.

### Bach, prélude entier

PPQ 480; 35 mesures, 67200 ticks. 32 premières mesures avec profils de demi-mesures exactement répétés. Sur celles-ci, 28 donnent un gabarit exact; les mesures 23, 26, 28, 30 restent non résolues malgré la répétition. M.33 et 34 n'ont pas la répétition exigée et restent non résolues. M.35 donne une collection verticale invariante. 18 des 28 appuis répétés ne sont jamais entièrement simultanés dans une tranche.

- M.1–4: do majeur, ré mineur 7/do (fa majeur avec sixte également compatible comme collection), sol7/si, do majeur. M.2 et 3: **zéro** tranche contenant la collection complète; basse do, do, si, do. La primitive dominante retrouve V6/5→I à m.3–4, mouvement du grave +1, sans prétendre à une cadence parfaite ni à une résolution de voix. Le retour à do de m.1 à m.4 est enregistré avec cette arrivée intérieure.
- M.10–11: ré7→sol majeur; m.18–19: sol7→do majeur. Les retours m.6–10 (collection de ré7) et m.7–11 (sol majeur) sont inclus dans le retour à la collection de do majeur m.4–15, dont les graves extérieurs diffèrent. Les cinq autres retours et les chevauchements restent visibles; l'hypothèse n'établit pas un unique niveau tonal.
- M.24–31 (44160–59520): même sol grave MIDI 43, **16 événements de basse, aucun événement commun à l'ensemble du contexte**, donc réitération et non note unique tenue. Huit collections successives dont do/sol (m.25,29), une collection G–C–D–F non classée (m.26,30), sol7 (m.24,27,31), une collection de cinq classes (m.28). Le retrait de la touche grave en m.28 expose la septième diminuée C–E♭–F♯–A, toutes racines chromatiques conservées. Les 6/4 projetées m.25 et 29 ont chacune quatre tranches littérales; pas de fonction cadentielle forcée. Cinq retours sous grave stable: m.24–27, 25–29, 26–30, 27–31, 24–31. Le retour G7 m.24–31 garde explicitement m.26,28,30 non résolues. Ce lien n'est pas une succession de cadences, et le parcours fonctionnel strict ne traverse pas ces inconnues.

### Limites et suite

L'analyse des mesures 33–34 demande une segmentation non binaire, des appuis sans répétition et des ornements/suspensions sous basse; aucun élargissement forcé des gabarits. Les mouvements écrits de voix, le transfert de registre et l'échange de voix de MUTH-528 Q3, les hiérarchies alternatives jusqu'à la phrase/forme, la confrontation à d'autres œuvres contrastées et la CLI complète restent ouverts. Les notes dissonantes ne sont pas supprimées. Le terminal ne résout pas GitHub, donc exécution ciblée, pas la CLI globale, et l'adaptateur kern local n'est pas un support natif. Aucun nouveau morceau, test automatisé ni changement CI.
