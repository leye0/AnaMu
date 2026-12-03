# R07 — Paires flottantes, horloge, shuffle et demi-temps

3 décembre 2026. Prolonge [subdivision-alternatives-execution.md](subdivision-alternatives-execution.md), [R06](r06-rational-subdivision-execution.md) et [placement inter-couches](interlayer-timing-execution.md). Sources : [OPERC-160](../../docs/courses/berklee-online/OPERC-160.md), OP-3 et G6 (croches droites, shuffle et half-time) ; [OMPRD-386](../../docs/courses/berklee-online/OMPRD-386.md), apprentissage A et PR-1 (microtiming/quantification) ; [OCMUS-105](../../docs/courses/berklee-online/OCMUS-105.md), leçons 8–11 et changement de tempo ; [MUSP-240](../../docs/courses/mcgill/MUSP-240.md), divisions mixtes et horloge. Les comparateurs pédagogiques appartiennent à AnaMu, non aux exercices attribués des cours.

## Relations communes

`swing_relations.py` : `nominal_pairs` évalue deux dates distinctes avec origine explicite et borne suivante observée séparément ; réutilise le noyau R06 pour les grilles concurrentes. `pair_observation` compare trois dates consécutives réelles, sans fabriquer de borne, conserve les identités, rapport et fraction, résidu signé de période et toutes phases équidistantes de la grille. `pair_runs` conserve les deux parités d'enchaînement, interrompt sur un triplet hors borne, mesure les variations de ratio. La borne de proximité est déclarée (1/16 de la période, soit 30 ticks à PPQ480) ; elle sélectionne des candidats, non un seuil de swing ou de qualité. Les deux parités peuvent partager les mêmes attaques : elles ne sont ni indépendantes ni une identification de la battue. Le temps physique est mesuré avec `TempoClock` sur les segments exacts ; conflits d'horloge donnent null pour cette dimension. Le parent est une période nominale proposée (noire ou battue composée), jamais une pulsation inférée. Pas de franchissement d'un nouvel ancrage métrique pour les chaînes.

`accent_pattern` compare indépendamment les positions de caisse 2/4 et 3 et la séparation stricte des vélocités au sein d'une source GM1. `subdivision_backbeat_context` confronte les paires de charleston/ride, les commandes de caisse et de kick (sources conservées, y compris pistes différentes) et les durées des quatre noires. Les changements sont séparés sur ces axes. L'absence de profil GM1 interdit d'appeler une touche brute un instrument. Le rôle principal perceptif, l'appartenance à un kit physique et le style ne sont pas inférés.

`paired_phase_energy` compare la puissance du mix PCM dans des fenêtres égales de phases explicitement proposées, à partir de l'horloge et d'un décalage déclaré. Les fenêtres incomplètes excluent un maximum comparable. Ni estimation de synchronisation, ni isolation de charleston, ni sonie ou jugement d'écoute. Les opérateurs sont réutilisables pour évaluer une réalisation proposée. Les observations MIDI sont intégrées dans `rhythmic_context` avec le concept existant `rhythm.subdivision_alternatives`.

## Exécution native

[Run 47104834653](https://github.com/leye0/AnaMu/actions/runs/47104834653), job 144247752273, commit `e7e3c52dbf1c0dfd04d6de806d7ad708ca563edb`, succès : installation du paquet réel sur le checkout, Python 3.12, FFmpeg, `python analysis/validation/r07_native.py`. Blob de `swing_relations.py` : `06b2a90f7db3ffc54c197649587004681d5e7547`. Appels natifs à `read_midi`, `rhythmic_context`, `decode_audio` et au noyau acoustique ; aucun adaptateur, pas de tests ni de nouvelles entrées. Les journaux JSON ont été récupérés et examinés. Premier run [47104629121](https://github.com/leye0/AnaMu/actions/runs/47104629121) : sept parcours MIDI réussis mais échec audio par absence de ffprobe ; dépendance installée dans le workflow dédié. Run intermédiaire [47104747841](https://github.com/leye0/AnaMu/actions/runs/47104747841) réussi. Le workflow commun [47104834660](https://github.com/leye0/AnaMu/actions/runs/47104834660) échoue toujours sur `voices.written_suspension_units: ['score_counterpoint_context']` à la CLI générale. Aucun contrat transversal ni CI existante modifiés.

| Entrée | Attaques | Observations rythmiques natives | Paires nominales | Chaînes observées | Chaînes répétées sans ancrage exact | Chaînes à ratio variable | Contextes caisse/subdivision |
|---|---:|---:|---:|---:|---:|---:|---:|
| OPERC-160/swing-croches-trois-rapports.mid | 144 | 165 | 48 | 4 | 3 | 1 | 12 |
| OPERC-160/shuffle-droit-inegal-demi-temps.mid | 144 | 169 | 48 | 3 | 2 | 1 | 12 |
| OMPRD-386/quantization-groove-quatre-variables.mid | 192 | 215 | 64 | 2 | 1 | 2 | 16 |
| OMPRD-386/microtiming-snare-kick-tous-instruments.mid | 192 | 225 | 48 | 2 | 1 | 2 | 12 |
| OCMUS-105/meme-groove-tempo-variable.mid | 320 | 324 | 64 | 2 | 1 | 0 | 16 |
| OPERC-160/gmd-groove2-drummer7.mid | 254 | 53 | 1 | 30 | 29 | 29 | 0 |
| MUSP-240/accelerer-quoi.mid | 348 | 351 | 46 | 16 | 2 | 0 | 0 |
| Total | 1594 | 1502 | 319 | 59 | 39 | 35 | 68 |

Neuf contextes de paires. Les 1502 observations comprennent les autres mécanismes rythmiques du moteur ; les parités, chaînes et paires nominales se recouvrent. Les 39 chaînes répétées sans paire ancrée exactement comprennent les chaînes à période approximative, pas seulement les translations strictement constantes.

## Résultats musicaux

- OP-3 : 16 paires chacune de rapports 1:1, 2:1 et 3:2 ; 47 bornes suivantes réellement présentes. Pour 1:1, grilles exactes 2,4,6,8,10,12,14,16 (seule 2 entièrement occupée). Pour 2:1, 3,6,9,12,15,21, aucune complète. Pour 3:2, 5,10,15, aucune complète. 11:9 dans OMPRD-386 (16 paires, en plus de 48 droites) n'a aucune grille exacte ou à un demi-tick parmi les 14 examinées. Une grille compatible ne démontre ni triolet ni quintolet écrit.
- MUSP-240, couche 3/2, PPQ 2400 : les 34 paires nominales 2:1 coexistent avec la parité non ancrée 1:2. Triplet réel [1600,2400,4000], deux intervalles 800/1600, période exacte 2400, phase -800 par rapport à la noire suivante ; même relation [4000,4800,6400]. Le premier intervalle court n'est pas une erreur : autre origine de paire.
- Drummer7 : profil non déclaré, clé brute 42 ; pas de qualification instrumentale ni stylistique. 29 chaînes répétées sans ancrage exact et variables ; première paire [14,244,475], intervalles 230/231, période 461 (résidu -19). Suivante [475,695,927], 220/232, période 452 (-28), ratio 55/58. La proximité de la noire n'impose ni régularité ni swing. Une paire nominale isolée sur la clé brute 36 ne suffit pas à un motif de subdivision.
- OCMUS-105 : 64 paires nominales 1:1 malgré les changements de tempo de 104 à 120 BPM. Le triplet décalé [22800,23040,23280] est 1:1 en ticks (240/240), mais 576923/555556 en durée physique (288461,5/277778 µs) : le changement de tempo se produit à la date médiane. Les quatre durées de noire changent aux ticks 23040,24960,26880,28800 ; les commandes de kick, caisse et ratios nominaux restent stables. Pas de confusion entre accélération et partage inégal.
- G6, 112 BPM : 12 mesures. Bloc A : charleston 1:1, caisse exclusivement 2/4. À 7680 (m.5), charleston 2:1, caisse et kick inchangés. À 15360 (m.9), charleston 2:1 inchangé, appui 3 soutenu par séparation stricte de vélocité malgré une faible attaque au temps 2. Deux attaques de kick par mesure, commandes inchangées sur les deux transitions, noire 535714 µs partout. Le half-time ne divise pas l'horloge. Le contre-cas OMPRD-386 microtiming conserve les ratios droits lors du déplacement de la caisse au tick 7680, puis changements de caisse et kick à 15360 ; la caisse hors grille ne reçoit pas de verdict de half-time.

## Signal acoustique existant

`OPERC-160/shuffle-droit-inegal-demi-temps.mp3`, SHA256 `d388c228033f7016a65f29a81b88afd3db8892b1e004af224e470e89c16c4ca1`. FFmpeg 8.0.1-3ubuntu2, PCM stéréo 44100 Hz, 1 182 510 échantillons par canal, 26,8143 s. Pour chacune des trois sections de quatre mesures, comparer 16 fenêtres de 40 ms aux phases 1/2 et 2/3 de noire selon la carte MIDI, avec décalage déclaré -10/0/+10 ms. 288 fenêtres complètes (9 variantes × 2 phases × 16). Différence 10 log10(puissance moyenne phase 1/2 / puissance moyenne phase 2/3).

| Bloc | -10 ms | 0 ms | +10 ms | Maximum commun |
|---|---:|---:|---:|---|
| A | +10,59 dB | +12,44 dB | +11,35 dB | 1/2 |
| B | -11,58 dB | -12,16 dB | -9,42 dB | 2/3 |
| C | -14,12 dB | -14,70 dB | -11,83 dB | 2/3 |

La mesure acoustique confirme un contraste physique local du mix sous ces origines, stable dans les variantes évaluées. Elle ne prouve pas une écoute humaine, le timbre isolé du charleston, une synchronisation estimée, une préférence de swing, une notation stylistique ou l'identification de la tradition.

## Bilan

R07.a–d clos pour les relations opérationnelles documentées : paires, grilles alternatives, paires non ancrées et variations, horloge et backbeat/half-time indépendants. R07.e renforcé par le parcours audio intégral et la comparaison conditionnelle de phases, mais absence de preuve d'écoute humaine ou de notation stylistique explicite ; maintien ouvert. R27 porte la perception et les transitoires, R31 la notation et R32 la CLI globale. Aucun nouveau morceau, aucun test, aucune CI existante modifiée.
