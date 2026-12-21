# Références publiées confrontées — analyses exhaustives BWV 846

Chaque référence est tracée : titre, auteur/publication, locator épinglé ou URL
vérifiée le 21 décembre 2026, et licence d'usage des extraits. **Aucun extrait
copié** : la grille ([`confrontation-bwv846.md`](confrontation-bwv846.md)) ne cite
que des faits localisés (mesures, nombres d'attaques, hauteurs) reformulés, jamais
de partition ni de texte d'analyse reproduit.

## Encodages musicaux épinglés (entrées des runs, non redistribués)

| Œuvre | Encodage | Blob Git vérifié | Provenance / licence d'usage |
|---|---|---|---|
| Bach, Prélude en do majeur BWV 846 (WTC I) | `wtc1p01.krn`, humdrum-tools/bach-wtc | `2ce4e85ed4ed262d82d9ab84ee02b8c8201654ae` (revérifié par empreinte avant lecture) | Encodage de David Huron / CCARH d'après l'édition Bach-Gesellschaft (en-tête `!!!YEC` du fichier). Œuvre du domaine public ; l'encodage est lu en entrée temporaire seulement, jamais écrit dans le dépôt. |
| Bach, Fugue en do majeur BWV 846 (WTC I) | `wtc1f01.krn`, humdrum-tools/bach-wtc-fugues, commit `5095752e…` | `3070752d4acc73f654f21e44ce11b4c9831e07b9` (revérifié) | Même provenance CCARH/Huron ; lecture temporaire seulement. |

## Analyses publiées confrontées

### R1 — Prélude BWV 846, m. 1–4 : lecture harmonique locale

- **Titre / auteur** : relevé harmonique m. 1–4 du prélude BWV 846 consigné dans la
  fiche de cours CM-211 (Berklee), section « Cas vérifié sur partition — Bach,
  prélude BWV 846, m. 1–4 (13 novembre 2026) », s'appuyant sur le relevé de
  José Rodríguez Alvira (« II, V, I variations in Bach's Prelude BWV 846 »).
- **Locator** : `docs/courses/berklee/CM-211.md` (section m. 1–4) ;
  https://www.teoria.com/en/articles/2017/BWV846/ (HTTP 200 vérifié le 21 déc. 2026).
- **Faits publiés confrontés** : m. 1 = I (do–mi–sol) ; m. 2 = ii⁴₂ (ré–fa–la–do,
  basse do maintenue, fonction préparatoire distincte de la prolongation de I) ;
  m. 3 = V⁶₅ (sol–si–ré–fa, basse si) ; m. 4 = retour à I ; la dominante renversée
  et le flux arpégé continuent — ce retour ne suffit pas à nommer une cadence
  parfaite.
- **Licence d'usage des extraits** : aucun extrait reproduit ; seuls les faits
  harmoniques ci-dessus (accords par mesure) sont confrontés, sous forme reformulée.

### R2 — Fugue BWV 846 : sujet de 14 notes, 22 entrées complètes, fragments

- **Titre / auteur** : José Rodríguez Alvira, « Analysis of Bach's Fugue BWV 846
  in C major (WTC I) » (partition et analyses annotées, teoria.com).
- **Locator** : https://www.teoria.com/en/articles/BWV846/index.php (HTTP 200 vérifié) ;
  synthèse et recomptage dans `docs/courses/mcgill/MUTH-304.md` (sections
  « Cas sur relevé annoté » et « Cas intégrateur », 27 mesures).
- **Faits publiés confrontés** : sujet de référence = 14 notes (alto à m. 1,
  temps 1½ : do–ré–mi–fa–sol–fa–mi–la–ré–sol–la–sol–fa–mi) ; **22 entrées complètes**
  aux mêmes départs dans le relevé (répartition alto 7, ténor 7, soprano 4, basse 4) ;
  à m. 14 le ténor reprend **10** attaques puis bifurque (strette) ; à m. 15 le
  soprano n'en donne que **7** ; à m. 20 la basse donne 3 attaques alignées
  (mi–fa♯–sol) puis la 4ᵉ arrive un demi-temps trop tard — parenté possible
  signalée sans être imposée ; réponses réelles à la quinte (soprano/ténor en sol
  à l'exposition) et variantes diatoniques complètes (7 entrées ajoutées par la
  règle diatonique + tête allongée sur les 15 transpositions chromatiques strictes).
- **Licence d'usage des extraits** : aucun extrait reproduit ; la grille confronte
  uniquement les faits localisés (départs, comptes d'attaques, transpositions)
  reformulés en ticks/mesures du rapport AnaMu.

### R3 — Repère négatif consigné (non confronté faute d'entrée lisible)

- **K. 545, I (Mozart)** : analyse de forme sonate (SFCM, « Sonata Form
  Recapitulation » ; Margaret Gerber) et encodage kern `sonata15-1.krn`
  (craigsapp/mozart-piano-sonatas, commit `0f1f49d9…`) déjà utilisés par la fiche
  `docs/courses/berklee-online/OLART-234.md`. Le lecteur kern natif refuse cet
  encodage (spine `**dynam` tiers + ornamentation `q` non expandue par le lecteur
  restreint). Aucun run AnaMu n'a donc été lancé sur K. 545 dans cette tâche :
  la confrontation porte sur les **deux morceaux classiques documentés R1+R2**
  (prélude et fugue BWV 846), ce qui satisfait l'exigence « au moins deux morceaux ».
  Voir lacune L5.
- **Locators** : https://sfcm.edu/sites/default/files/sfcm-theory/analysis_lectures/19_sonata_form_recap/sonata_form_recapitulation.pdf (HTTP 200 vérifié) ;
  https://macromusic.dcs.wisc.edu/journal/volume1/Gerber.html (HTTP 200 vérifié).

## Licence générale appliquée dans ce dossier

Extraits limités à des faits musicaux localisés reformulés (mesures, comptes,
hauteurs) : aucune partition, aucune prose d'analyse publiée n'est copiée. Les
encodages kern sont des entrées temporaires épinglées, purgées avec les autres
temporaires après les runs (voir `../r32-confrontation-execution.md`).
