# Confrontation traits AnaMu ↔ analyses exhaustives publiées — BWV 846 (prélude + fugue)

Grille élément publié → trait AnaMu correspondant, avec justification localisée
(ticks MIDI, PPQ 480, 4/4 = 1 920 ticks/mesure ; mesures lues depuis les barlines
de l'encodage épinglé). Statuts : **confirmé** (le trait contient le fait publié,
localisé) / **partiel** (le trait contient une partie du fait, sans le statut ou
la portée publiés) / **absent** (aucun trait ne contient le fait) /
**contradictoire** (le trait affirme le contraire du fait publié). Aucun quota :
la grille ne transforme pas le nombre de lignes en taux de réussite.
Données structurées et métriques d'enveloppe : [`confrontation-bwv846.json`](confrontation-bwv846.json),
produites par `analysis/validation/r32_confrontation.py` depuis les rapports réels.

Traits confrontés : rapport par défaut en niveau **traits seuls**
(`analyse-piece`, 732 traits prélude / 708 fugue) ; l'evidence complète n'a été
matérialisée à la demande que pour la fugue (paires de récurrence maximales,
`analyse` v1 sérialisé en observation des mêmes rapports).

## Prélude BWV 846 (R1) — 549 attaques écrites, fin tick 67 200 (35 mesures)

Faits d'entrée relus sur l'encodage : m. 1 classes {do,mi,sol} ; m. 2 {ré,fa,la,do}
(basse do) ; m. 3 {si,sol,ré,fa} (basse si, plus grave attaqué 59) ; m. 4 {do,mi,sol}.
Chaque mesure est conforme à l'accord publié.

| # | Élément publié (R1) | Trait AnaMu correspondant | Statut | Justification localisée |
|---|---|---|---|---|
| P1 | m. 1 : collection do–mi–sol (I), basse do | `midi_inventory` (whole_piece) + grilles rythmiques par mesure | **partiel** | Les traits contiennent les attaques (549, dont l'arpège m. 1 ticks 0–1 920 aux classes {0,4,7}) mais **aucun trait de collection harmonique ni de basse fonctionnelle** : le détecteur harmonique v1 répond `no_harmonic_evidence`, 0 date d'arrivée, sur la pièce entière. L'ensemble de notes est présent, l'étiquette « I » et la basse comme fondement ne le sont pas. |
| P2 | m. 2 : ii⁴₂ — même basse do qu'en m. 1, fonction préparatoire **distincte** d'une prolongation de I (§CM-211 : « une lecture limitée aux basses do–do–si–do manquerait le changement de fonction ») | aucun trait de fonction ; `source_partition_recurrence` (121 traits) repère l'arpège récurrent comme motif exact | **absent** (fonction) / le trait de récurrence est **partiel** sur la seule répétition du motif rythmique | Ticks 1 920–3 840 : les hauteurs changent ({0,2,5,9}) alors que la basse reste do — exactement le cas où l'étiquette fonctionnelle publiée distingue les deux mesures. Aucun trait ne porte « préparatoire » ni « prolongation » ; `not_established` des traits de récurrence exclut explicitement l'identité fonctionnelle. |
| P3 | m. 3 : V⁶₅ (sol–si–ré–fa), basse si ; m. 4 : retour à I, dominante renversée, flux continu — **pas** une cadence parfaite | aucun trait d'arrivée/cadence : `arrival_dates = 0`, `status = no_harmonic_evidence` | **absent** | Ticks 3 840–5 760 (m. 3–4) : la collection dominante→tonique est dans les notes mais aucun trait ne la nomme, ni comme cadence ni comme non-cadence. L'absence de trait n'est pas une contradiction (le moteur s'abstient explicitement, cf. limites du rapport) — mais le fait publié « retour sans cadence parfaite » n'est représenté nulle part. |
| P4 | Le prélude entier est un flux arpégé unique (35 mesures, une seule main) | traits rythmiques (`rhythmic_grid_profile`, `metric_displacement_context`, 105 chacun sur la pièce) | **confirmé** (au niveau rythmique seulement) | La grille quartole/double-croche régulière est bien portée par les traits rythmiques localisés par mesure ; c'est le seul niveau d'analyse publiée que le rapport par défaut couvre réellement sur cette pièce. |

## Fugue BWV 846 (R2) — sujet 14 notes, 22 entrées complètes, fragments en strette

Sujet de référence (spine alto, m. 1 temps 1½, tick 240) : hauteurs MIDI
[60, 62, 64, 65, 67, 65, 64, 69, 62, 67, 69, 67, 65, 64], attaques aux ticks
240…2 880 — conforme au sujet publié (do–ré–mi–fa–sol–fa–mi–la–ré–sol–la–sol–fa–mi).

| # | Élément publié (R2) | Trait AnaMu correspondant | Statut | Justification localisée |
|---|---|---|---|---|
| F1 | Le sujet complet (14 attaques) revient à l'identique, p. ex. alto m. 14/16, soprano m. 7 | `source_partition_maximal_recurrence` (4 traits, un par piste) : paire de 14 groupes, piste 3 (alto), référence ticks [240, 3 000] → réponse [25 200, 28 080] = **m. 14**, offset 0 ; paire piste 3 [15 600, 18 480] (m. 9) → [30 000, 32 880] (m. 16) | **confirmé** | La récurrence exacte à offset 0 sur 14 attaques est bien dans les traits (evidence complète à la demande), localisée aux mêmes mesures que le relevé publié. Le trait ne nomme pas « sujet » (`not_established` : motif/voix/fonction), donc confirmé comme récurrence de hauteurs+rythme, pas comme entrée fuguée. |
| F2 | **22 entrées complètes** (alto 7, ténor 7, soprano 4, basse 4), dont variantes diatoniques et réponse tonale | traits de récurrence : paires maximales **par piste source uniquement** (`allow_transposition=false`), paires de 14 groupes présentes sur chaque piste (piste 1 : [18 480,21 360]→[27 120,30 000] m. 10→15 ; piste 2 : [6 000,8 880]→[12 240,15 120] m. 4→7 ; piste 4 : 15 groupes [11 760,15 000]→[29 520,32 640]) | **partiel** | Les retours à l'identique intra-piste sont confirmés, mais : (a) les réponses transposées à la quinte (exposition, soprano/ténor en sol) traversent les pistes et ne peuvent pas apparaître dans une partition source unique sans transposition ; (b) les 7 variantes diatoniques complètes (m. 10 alto, m. 12 ténor, m. 17 ténor/basse, m. 19 ténor/alto, m. 21 ténor) exigent la comparaison diatonique que le détecteur n'effectue pas ; (c) `exact_recurrence` ne retient que des fenêtres de **3 groupes** — il ne peut pas énoncer « 14 » ni compter 22. Le total publié n'est donc ni confirmé ni infirmé : il est **hors de portée** des traits actuels. |
| F3 | Strette à m. 14 : le ténor reprend **10** attaques (un temps de retard) puis bifurque ; à m. 15 le soprano n'en donne que **7** | aucun trait d'entrée/fragment | **absent** | Les paires maximales intra-piste ne comparent pas deux voix simultanées et ne tronquent pas un modèle fourni a priori ; aucun trait ne porte « 10/14 puis divergence » ni « 7/14 ». L'amorce (head-match) et le point de divergence — cœurs du relevé publié — n'existent pas dans les traits confrontés. |
| F4 | m. 20 : basse mi–fa♯–sol, 3 attaques alignées puis la 4ᵉ un demi-temps trop tard ; parenté possible **sans** l'imposer | aucun trait | **absent** (abstention correcte, non contradictoire) | Le moteur ne produit aucun trait de ressemblance partielle inter-voix : il ne dit ni « parenté » ni « pas de parenté ». L'abstention est cohérente avec ses limites publiées, mais le fait publié (amorce de 3 notes non imposée comme sujet) est absent des traits. |
| F5 | Exposition : alto sujet en do, réponse réelle à la quinte en sol (soprano+ténor), basse en do | `ordered_layer_lag` (12 traits) + `partial_layer_correspondence` (125) au niveau rythmique des couches | **partiel** | Les décalages d'entrée entre couches (ticks 240 / 3 120 / 6 000 / 8 880) sont des faits rythmiques portés par les traits ; la **transposition de quinte** et les rôles sujet/réponse (qui répond à qui, en quelle tonalité) ne le sont pas. |

## Contradictoire ?

Aucun élément n'est classé **contradictoire** : là où le moteur ne sait pas
(fonctions harmoniques P1–P3, entrées fuguées F2–F4), il s'abstient explicitement
(`no_harmonic_evidence`, `not_established`, `complete_piece_analysis=false`)
plutôt qu'il n'affirme le contraire des analyses publiées. C'est un résultat en
soi : la confrontation ne relève aucune assertion AnaMu incompatible avec R1/R2,
mais une couverture partielle — rythmique et récurrences exactes intra-piste
confirmées, harmonie fonctionnelle et entrées fuguées absentes ou partielles.

## Ce que la grille ne prétend pas

Ni quota ni taux : les statuts ci-dessus décrivent la ressemblance élément par
élément. Les écarts alimentent [`lacunes.md`](lacunes.md) ; aucun palier
AVANCEMENT n'est relevé sur la seule confrontation.
