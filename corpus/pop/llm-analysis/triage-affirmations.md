# Chantier 102-A — Triage des affirmations des analyses LLM de référence (§3.4.1)

Date : 2026-12-22. Base : `corpus/pop/llm-analysis/manifest.json` (21 items) et les cinq fichiers `.md` sources ci-dessous. Aucun MIDI tiers n'est reproduit dans le dépôt : les fichiers MIDI vivent dans le paquet privé `~/projects/anamu-data/pop/lot-01/items/<slug>/score.mid` (lecture seule, sha256 publiés).

Classes fermées : `soutenue_midi` (preuve calculée dans le MIDI), `audio_seulement` (propriété du rendu à l'écoute), `connaissance_externe` (référence à l'original ou au monde extérieur), `unverifiable_ou_fausse` (contredite par le MIDI lu, ou non calculée/absente/ambiguë dans ce triage, motif donné dans le JSON). La classe `soutenue_midi` n'est attribuée que sur calcul effectué (spans en ticks **et** secondes converties, effectifs, unités par piste/canal).

Règle de conversion tick→seconde : intégration par morceaux entre `set_tempo` écrits : `sec(tick) = Σ Δtick × tempo_µs / 10⁶ / ticks_par_noire`. Tous les fichiers ont un `set_tempo` au tick 0, donc le tempo par défaut (500000 µs/noire) n'est jamais utilisé. Vérification : la durée maximale convertie coïncide avec la durée mido à 0,01 s près pour les 5 fichiers.

## Table de sélection (déterministe, d'après manifest.json)

| Critère | slug | notes | pistes | midi_duration_s (manifest) |
|---|---|---:|---:|---:|
| (1) plus petit nombre de notes | `royals-73be9d82a599` | 347 | 11 | 121,41 |
| (2) plus grand nombre de notes | `pumpedupkicks-3bbc3682723f` | 4743 | 11 | 238,08 |
| (3) plus petit nombre de pistes | `blindinglights-d50b471f3feb` | 445 | 1 | 51,01 |
| (4) plus grand nombre de pistes | `sorry-30d5a5650e73` | 4707 | 18 | 201,19 |
| (5) médiane par nombre de notes (rang 11/21) | `starships-f1c141434c3e` | 1353 | 1 | 48,96 |

Doublons/ambiguïtés : pour (3), dix items ont 1 piste ; départage par le nombre de notes croissant → `blindinglights` (445) avant `badguy` (539). Pour (5), tri croissant (notes, slug) : rang 11 = `starships` (1353), encadré par `heathens` (1276) et `wakemeup` (1358). Aucun autre doublon de slug.

## MIDI localisés (les 5 présents)

| slug | chemin privé | sha256 | type | ticks/noire | notes (recalculées) | tempo écrit |
|---|---|---|---:|---:|---:|---|
| royals-73be9d82a599 | `~/projects/anamu-data/pop/lot-01/items/royals-73be9d82a599/score.mid` | `8a686431d265f0c3d57a57874571fb43c91afac1af319be254463f5f4e08f3fe` | 1 | 480 | 347 | 85,00 BPM (tick 0, 705882 µs) |
| pumpedupkicks-3bbc3682723f | `~/projects/anamu-data/pop/lot-01/items/pumpedupkicks-3bbc3682723f/score.mid` | `59a7b84eb526b04ca64b6adeb6d81746df773c2b7e8aab1488c943dc7c2cec44` | 1 | 256 | 4743 | 125,00 BPM (tick 0, 480000 µs) |
| blindinglights-d50b471f3feb | `~/projects/anamu-data/pop/lot-01/items/blindinglights-d50b471f3feb/score.mid` | `1c92810db063610a24c88716f1636b707f9f01d4c09f51aab5e2496250ad23bc` | 0 | 480 | 445 | 93,12 / 94,21 BPM alternés (6 set_tempo) |
| sorry-30d5a5650e73 | `~/projects/anamu-data/pop/lot-01/items/sorry-30d5a5650e73/score.mid` | `d2d047f1e5a0e2f7b76e3b18735e6e7c930249094d856ac180bd5815df110189` | 1 | 192 | 4707 | 100,00 BPM (ticks 0, 7, 11) |
| starships-f1c141434c3e | `~/projects/anamu-data/pop/lot-01/items/starships-f1c141434c3e/score.mid` | `478cab0942e730eb7ac624424bec6f8f386ff5797463b9f9086929d58689b26f` | 0 | 480 | 1353 | 125,00 BPM (tick 0, 480000 µs) |

Tous les effectifs de notes recalculés égalent ceux du manifest. Signatures : 4/4 écrit au tick 0 dans les 5 fichiers (key signatures : Eb pour pumpedupkicks, D à partir du tick 1920 pour starships, C sinon — traitées comme métadonnées, non comme preuves de tonalité).

Faits d'ancrage recalculés — première note / dernière fin de note / max du fichier : royals 2,824 s (tick 1920) / 31,022 s / 121,412 s ; pumpedupkicks 0,0 s / 238,080 s / 238,082 s ; blindinglights 2,823 s (tick 2103) / 51,004 s / 51,012 s ; sorry 2,400 s / 199,203 s / 201,194 s ; starships 2,160 s (tick 2160) / 48,956 s / 48,956 s. Ces bornes contredisent la plupart des datations d'entrée des analyses (§2/§3) : les analyses datent au tempo entendu (souvent faux : 128 BPM annoncé pour pumpedupkicks, ≈171 BPM pour blindinglights) et sans le silence initial de 2–3 s de plusieurs fichiers.

## Comptages (partition vérifiée : somme des classes = affirmations numérotées, par chanson et au total)

| chanson | total | soutenue_midi | audio_seulement | connaissance_externe | unverifiable_ou_fausse |
|---|---:|---:|---:|---:|---:|
| royals-73be9d82a599 | 50 | 7 | 10 | 6 | 27 |
| pumpedupkicks-3bbc3682723f | 46 | 11 | 6 | 4 | 25 |
| blindinglights-d50b471f3feb | 44 | 5 | 8 | 5 | 26 |
| sorry-30d5a5650e73 | 47 | 10 | 9 | 2 | 26 |
| starships-f1c141434c3e | 45 | 7 | 8 | 2 | 28 |
| **Total** | **232** | **40** | **41** | **19** | **132** |

Vérification par script : pour chaque chanson, `soutenue_midi + audio_seulement + connaissance_externe + unverifiable_ou_fausse = total`, et la somme des totaux = 232. Le détail numéroté (232 affirmations, avec section du `.md` d'origine et preuve/motif) est dans `triage-affirmations.json`.

## Exemples cités par classe

**soutenue_midi.** (a) SOR-01 : tempo de Sorry — trois `set_tempo` de 600000 µs/noire = 100,00 BPM, mesure 4/4 = 768 ticks = 2,4 s : le « cycle de 4 mesures = 9,6 s » annoncé est exact au tick. (b) ROY-24 : grille de Royals — basse (track 3) par mesure musicale dès le tick 1920 : D,D | C | G puis D,D | C | G (1920 ticks/mesure) : la boucle I–♭VII–IV est prouvée en basses (pas les fonctions). (c) PUM-24 : riff de basse de Pumped Up Kicks au couplet — F1,F1,F1,G1 ; Ab1,Ab1,Bb1,C2 ; Eb2,Eb2,Eb2,C2 ; Bb1,Bb1,Bb1,G1,Ab1 (ticks 18432–22528) : fondamentales + passages conformes à l'affirmation.

**audio_seulement.** (a) ROY-10 : la dominance « au premier plan » du saxophone et l'esthétique « karaoké saccadée » ne sont pas au MIDI (seul le programme 66 du canal 3 l'est). (b) BLI-27/BLI-32 : caisse « sans réverbération gated » et « absence de sidechain/panoramic étroit » sont des propriétés du mixage TiMidity.

**connaissance_externe.** (a) ROY-44 : « Connu par ailleurs : correspond au refrain “And we'll never be royals...” » — paroles citées de mémoire. (b) STA-43 : le programme pour « retrouver l'œuvre originale » (voix lead rapped, supersaws stéréo, structure complète avec couplets rap absents) est entièrement extérieur au fichier lu.

**unverifiable_ou_fausse.** (a) BLI-01 : tempo annoncé ≈171 BPM (85,5 en cut time) contredit par les six `set_tempo` écrits (93,12/94,21 BPM) ; les « 4 clics de décompte 00:00–00:02.8 » sont en réalité aux ticks 2103–3681 (2,823–4,941 s). (b) PUM-01 : tempo annoncé 128 BPM contredit par le `set_tempo` unique à 480000 µs = 125,00 BPM — ce seul fait décale toutes les datations de sections de l'analyse Pumped Up Kicks (ex. couplet réel tick 18432 = 34,56 s, pas 00:34 à 128 BPM). (c) ROY-18 : ambitus annoncé Si3–Do#5 pour la « piste vocale » alors que la piste mélodique réelle (track 5, 58 notes) court sur A3(57)–A4(69).

## Limites honnêtes

- Ce triage n'a **pas écouté** les rendus audio : les affirmations `audio_seulement` sont classées d'après leur nature (timbre, réverbération, compression, spatialisation, présence de voix), jamais vérifiées à l'oreille ni réfutées.
- Calculs MIDI effectivement bornés : tempos/signatures écrits avec spans, première/dernière note, max du fichier, effectifs et ambitus par piste/canal, programmes écrits par canal, histogrammes de classes de hauteurs, basses par mesure sur les pistes identifiées, entrées de couches (premier tick par piste/canal), densités de notes par grandes fenêtres, espacements de répétition du pitch de caisse (starships).
- Non calculés donc classés `unverifiable_ou_fausse` quand l'affirmation l'exige : swing/micro-timing, distribution des attaques par temps métrique (backbeat, four-on-the-floor, dembow 3+3+2), contours mélodiques et cellules note à note, identifications de triades et fonctions cadentielles par mesure, répétitions à l'identique, pitch-bends/glissandos, statistiques fines de vélocité par fenêtre. Plusieurs affirmations `unverifiable_ou_fausse` sont **compatibles** avec ce qui a été calculé (ex. pédale de Fa en intro de Blinding Lights) mais ne sont pas prouvées au niveau requis — la classe ne tranche pas qu'elles sont fausses à l'écoute, seulement non soutenues par les preuves calculées ici, ou contredites aux dates annoncées.
- Les centres tonals classés `soutenue_midi` reposent sur histogrammes de classes + basses par mesure, non sur une analyse d'accords complète : ils prouvent « centre et classes présents », pas chaque accord nommé.

## Conclusion : quelle part est MIDI-soutenable (cible L2) ?

Sur 232 affirmations de contenu exhaustivement numérotées : **40 (17 %) sont soutenables au MIDI avec preuve calculée**, 41 (18 %) relèvent du seul rendu audio, 19 (8 %) de la connaissance externe de l'original, et 132 (57 %) sont non vérifiées ou fausses aux dates/valeurs annoncées. Le gros du déficit n'est ni le timbre ni l'original : c'est la datation et la quantification. Les cinq analyses datent leurs sections au tempo entendu — faux pour pumpedupkicks (128 annoncés, 125 écrits) et blindinglights (≈171 annoncés, 93–94 écrits), et ignorant le silence initial de 2–3 s de royals/blindinglights/starships — si bien que la majorité des affirmations datées de §2/§3/§4 ne retrouvent pas leurs spans au MIDI même quand le phénomène décrit existe (entrées de couches, boucles de basse, hook Bb4–C5–Eb5–F5 de Sorry). Pour le langage L2, la cible réaliste est donc : émettre des affirmations datées en ticks convertis par la carte de tempo écrite du fichier, avec preuve par piste/canal — ce sont précisément les 40 affirmations `soutenue_midi` ci-dessus (tempos/métriques écrits, entrées et retraits de couches, basses/fondamentales, ambitus/amplitudes mesurés, densités par fenêtre) — et rendre les rubriques d'orchestration fine et de mixage comme limites audio nommées, plutôt que de les affirmer. Les 132 `unverifiable_ou_fausse` ne sont pas toutes fausses en nature : une fraction deviendrait `soutenue_midi` avec les calculs listés en limites (contours, triades par mesure, attaques par temps) ; mais en l'état, aucune affirmation de la prose de référence ne doit être reprise sans recalcul.
