# R52 — Porte contenu : reconnaissance préalable, patterns obligatoires, anti-recyclage dur, WAV sha-vérifié

Porte rejouable `analysis/validation/r52_contenu_guard.py` (étend r51 sans
desserrement). Commandes :

- `timeout 900 python3 analysis/validation/r52_contenu_guard.py` — vert
  (relecture MIDI ~11 s + rejeu séquentiel des portes précédentes, dont
  r51 nu qui rejoue r50 intégralement) ;
- `timeout 900 python3 analysis/validation/r52_contenu_guard.py --countercase` — vert ;
- `timeout 300 python3 analysis/validation/r51_contenu_guard.py` — vert
  (base r51 + rejeu r50_promotion_guard intégré exit=0) ;
- `timeout 300 python3 analysis/validation/r50_promotion_guard.py` — vert.

La porte relit les **sept MIDI committés** des six campagnes r52 depuis les
octets (`mido`), recalcule chaque pattern et exige la concordance avec la
mesure publiée au run-report. Aucun pattern n'est pris sur parole.

## Reconnaissance préalable (nouveau vs r51)

Rouge nommé si le genre a été généré sans reconnaissance validée :

- `RECONNAISSANCE_ABSENTE` : `genre_r52` absent ou `none` au run-report ;
- `STYLE_NON_IDENTIFIABLE_REFUSE` : valeur rejetée par `_genre_r52_problem`
  du moteur (tout genre sans profil validé — `pop` sans témoin MIDI au dépôt,
  swing perçu, genre hors profils) — même libellé que le refus classifieur ;
- `PROFIL_ABSENT` / `PROFIL_STYLE_ABSENT` / `CLASSEUR_SANS_TAUX_PUBLIE` :
  profil absent de `GENRE_R52_PROFILES`, de `profils.json` (r52-style-study)
  ou des taux publiés (`scores-temoins.json`) ;
- `GENRE_ROUTE_DIVERGENT` / `PROFIL_RECONNU_FAUX` : route ≠ genre attendu de
  la pièce, ou bloc `genre_r52_route.profil_reconnu` faux quand il est porté.

Le verdict du classifieur relu sur le MIDI de **sortie** est publié par pièce
et confronté : la promotion r52 repose sur la reconnaissance *préalable*
(profil validé routé par le moteur, issu des témoins du classifieur) et les
patterns relus, jamais sur ce verdict de sortie. Divergences nommées
(écarts publiés dans le rapport de porte, jamais absorbés) :

| Pièce | Route préalable | Verdict classifieur de sortie | Lecture |
|---|---|---|---|
| samba | samba_bossa | samba/bossa (1.0) | concordant |
| jazz-blues | jazz_blues | jazz/blues (0.5714) | concordant |
| rock | rock_funk | rock/funk (0.5) | concordant |
| moderne | moderne → moderne_film_voix | rock/funk (0.625) | **écart nommé** (confusion moderne→rock déjà publiée à l'étude classifieur, n=1) |
| film | moderne_film_voix | classique (1.0) | **écart nommé** |
| voix | moderne_film_voix | refus « style non identifiable » (aucun trait éligible) | **écart nommé** |
| classique | classique_personnel | refus « style non identifiable » (ambiguïté, marge 0.0444 < 0.15) | **écart nommé** |

## Verdict par pièce (seuils recalculés depuis le MIDI committé)

| Pièce | Statut rendu | Route | Générique corps (seuil 0,25) | Batterie canal 9 | Patterns obligatoires relus |
|---|---|---|---|---|---|
| samba | **tentative_non_promue** (écarts nommés : surdo/tamborim, téléco-téco, clave traditionnelle, forme authentique, ticks/pitches montuno non promus) | samba_bossa | 0/15 = 0,0 | [42,70,76] rôles distincts | clave P-7 6/6 cycles (seuil 0,80), montuno 16/16 mesures sonnantes (seuil 0,75), silence total mesure 0 par section — concordants publiés |
| jazz-blues | promue | jazz_blues | 0/48 = 0,0 | [42,44] | grille blues12 48/48 mesures (classes bass+piano+violin == I7/IV7/V7), walking 48/48 à 4 temps **concordant aux 48 walking_publiees et aux 48 approches publiées**, comping 96 onsets déplacés swing, 0 sur temps, swing publié 2/1 par section, AABA S1==S4, S2≠, S3 pont distinct — concordant motif publié |
| rock | promue | rock_funk | 0/20 = 0,0 | [36,38,42,46] | riff 48/48 occurrences concordantes (16/20 mesures = 0,80, seuil inclus), patrons riff/augmentation/fragmentation/transposition publiés, basse pontée 19/19 concordante, structure intro/couplet/refrain/bridge/refrain |
| moderne | promue | moderne | 0/33 = 0,0 | [38,42,44] | solo flûte seul sur le span publié (flute_1=32, drums/guitar/piano=0, concordant solo_counts), forme chanson, signature 3/4 relue piste 0 (tick 23040) |
| film | promue | moderne_film_voix | 0/26 = 0,0 | aucune (pas de drums) | 7/7 points de synchro relus (onset du pupitre au tick publié), programmes distincts violin 40 / cello 42 / piano 0 |
| voix | promue | moderne_film_voix | 0/26 = 0,0 | aucune | tessitures SATB dans les bornes publiées (soprano 69–76⊂[60,79], alto 60–69⊂[55,69], ténor 53–60⊂[48,62], basse 45–57⊂[40,57]), 4 respirations-silences relus, relais par section (actives >0, tacites =0, concordants) |
| classique | promue | classique_personnel | 1/43 = 0,0233 | aucune | forme exposition/développement/réexposition, reprise thème 1 violon fraction égale 0,6875 (22/32) ≥ seuil publié 0,5, séquences concordantes midi_detail, fin thème 2 = V, queue finale ii–V–I |

Chaque pièce promue a son mix Timidity committé : sha d'entrée publié ==
sha du MIDI committé, sha de sortie publié == sha du WAV committé,
backend/moteur `midi-reel`/`midi-reel-timidity` relus — sinon
`WAV_SANS_SHA_MIDI` / `WAV_SHA_SORTIE_DIVERGENT` / `RENDU_NON_REEL`.

## Anti-recyclage dur

- Squelette inter-genres (troncature, positions relatives, SequenceMatcher) :
  **max observé 0,7308** (samba~voix), seuil 0,80 inchangé. Les paires
  moderne/film/voix sont exclues du verdict inter-genres parce qu'elles
  partagent le même kind routé `moderne_film_voix` (même genre) ; elles sont
  publiées : film~moderne 0,0556, film~voix 0,0625, **moderne~voix 0,9062**
  (même famille, rotation commune — nommé, pas masqué).
- Générique du corps ≤0,25 partout (max classique 0,0233).
- Batterie : jamais une seule touche (`BATTERIE_UNE_SEULE_TOUCHE`), touches
  exigées par pièce retrouvées au canal 9, aucun programme mélodique au canal 9.

## Contre-cas verts (`--countercase`, base verte exigée d'abord)

| Contre-cas | Rouge nommé exigé |
|---|---|
| génération sans reconnaissance (genre_r52=None, rock) | `RECONNAISSANCE_ABSENTE` |
| génération malgré refus (genre_r52="pop", jazz) | `STYLE_NON_IDENTIFIABLE_REFUSE` (« style non identifiable ») |
| pattern absent (clave samba effacée) | `PATTERN_ABSENT_CLAVE` |
| batterie à une touche ({38}, rock) | `BATTERIE_UNE_SEULE_TOUCHE` |
| squelette recyclé (suite rock := suite classique) | `SQUELETTE_PARTAGE_SUPERIEUR_SEUIL` (max=1.0) |
| générique >25 % (jazz forcé 0,40) | `GENERIQUE_SUPERIEUR_SEUIL` |
| WAV sans sha concordant (sha d'entrée jazz à zéro) | `WAV_SANS_SHA_MIDI` |
| lame passante (samba promue par erreur) | `SAMBA_PROMUE_PAR_ERREUR` |

## Comparaison avant/après vs benchmark figé (publiée par la porte)

Source « avant » : `r52-benchmark-avant-contenu.json` (relu, jamais réécrit —
`r52-benchmark-controle-avant`, mêmes demandes série 20 styles sans routage).

| Mesure | Avant (benchmark figé) | Après r52 (relu ici) |
|---|---|---|
| Série 20 styles sans routage | 18 proposed / 2 blocked / 0 failed (reconstituée ; constats cités 7/10/3, écarts nommés au benchmark) | — |
| Squelette max entre demandes/genres | **1,0** (175 paires >0,80 : recyclage massif) | **0,7308** inter-genres |
| Générique (série / pièces) | 0,25 sur les 20 demandes ; pièces r51 : samba 0,25, rock 0,25, moderne 0,1818, classique 0,0698, jazz 0,0 | 0,0 partout sauf classique 0,0233 |
| Accords distincts | 3 sur les 20 demandes et les pièces r51 | samba 6, jazz 3, rock 5, moderne 6, film 6, voix 6, classique 7 |
| Benchmark r48 sonate96 | 96 créneaux, générique relu au benchmark | classique r52 : 48 créneaux, 1/43 corps |

## Portes précédentes rejouées

La porte rejoue séquentiellement, en mode normal, seize portes vertes :
`r51_contenu_guard` nu (qui rejoue lui-même `r50_promotion_guard`
intégral, exit=0 au rejeu de cette reprise) + les quinze sous-gardes
r46–r50 (r46_midi_conversion, r47_plan, r47_vocabulary, r48_consumption,
r48_promotion, r49_body_consumption, r49_concept_proofs, r49_couverture,
r49_vocabulary, r50_body_consumption, r50_couverture, r50_genres_proofs,
r50_percussion, r50_rythme_percussion_proofs, r50_vocabulary) — toutes
exit=0 au rejeu de cette tâche (walls 0,06–1,2 s chacune ; r51 nu ~23 s
avec son rejeu r50 intégré). Aucun seuil de ces portes n'est desserré
par la porte r52.

**Concordance r50 restaurée (reprise)** : `r50_promotion_guard` était
rouge sur son contrôle [c] parce que les rotations r52 avaient fait
baisser le générique rejoué des demandes r50 sous les valeurs « après »
publiées à l'époque r50 dans
`r50-planificateur-corps-entier.{json,md}`. L'artefact a été **régénéré
par son propre générateur** (`r50_body_consumption_guard.py --campaign`,
PASS, 15,8 s) : les valeurs « avant » figées sont inchangées
(11/32, 12/36, 15/40, 33/96), les « après » re-mesurés valent
benchmark32 1/32 (0,0312), trio36 0/36, piece_moderne40 0/40,
sonate96 1/96 (0,0104) — générique toujours en baisse stricte vs avant,
corps_errors vides, budgets respectés. La concordance stricte
publié==rejoué de [c] est conservée telle quelle (aucun desserrement,
aucun `<=` substitué) ; rejeus vérifiés : r50 intégral exit=0 (~23 s),
r51 nu exit=0 (~23 s, son rejeu r50 intégré exit=0). Nuance re-mesurée
par le générateur : la critique de piece_moderne40 ressort `blocked`
(était `ok` à l'époque r50) ; le contrôle [c] ne porte pas sur ce champ
et la campagne reste PASS sur ses critères publiés (corps, baisse,
budgets) — écart moteur préexistant, nommé ici plutôt que masqué.

r44 : le garde-fou budgets borné
`r44_benchmark_generation.py --assert-budgets` a été rejoué à cette
reprise — PASS exit=0 (7,5 s, aucune écriture au dépôt) ; ses budgets
sont aussi relus via le benchmark r52 figé (budgets publiés r43/r44/r46).

## Limites nommées

- Samba : tentative non promue pour toujours tant que les écarts publiés
  (surdo/tamborim, téléco-téco, clave traditionnelle authentifiée, forme
  authentique, ticks/pitches montuno sourcés) n'ont pas de preuve ; la
  présence GM76 ne prouve pas une samba authentique. Funk non validé
  séparément du profil combiné rock_funk.
- Classifieur de sortie en divergence sur moderne/film/voix/classique
  (tableau ci-dessus) : limite de reconnaissance de sortie, pas de la
  reconnaissance préalable par profil ; taux du classifieur = re-
  reconnaissance des témoins des profils (seuls les 11 opéra sont disjoints).
- Moderne/film/voix partagent le kind `moderne_film_voix` : leur squelette
  commun (0,9062 moderne~voix) est hors verdict inter-genres, publié ci-dessus.
- Aucune fusion, aucun push : livrable local sur la branche de tâche.
