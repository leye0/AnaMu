# Validation du CLI produit sur répertoire diversifié — synthèse

Tâche `r32-validation-repertoire-produit` (chantier 40). Exécution réelle,
sérialisée, du CLI dépôt `analyse-piece` (rapport par défaut = traits seuls)
sur pièces variées déjà au dépôt, sous l'enveloppe chantier 42/43 intégrée
au CLI (un run à la fois, jamais `--allow-parallel-heavy`, timeout enveloppe
60 s, refus avant lancement au-delà de 25 Mio / 60 s, RAM/CPU ≤ 50 %).
Script : `analysis/validation/r32_repertoire_produit.py` ; métriques et
limites par parcours : `parcours.json` (même dossier). Les rapports complets
(58 876 647 octets au total sous `$TMPDIR/r32-repertoire/`, WAV dérivé
compris) ont été lus, mesurés, puis purgés ; ils sont régénérables par les
commandes consignées dans `parcours.json`. Quota temporaire mesuré
avant/après : 3 983 / 536 870 912 octets (`measure_runs`), dans le quota du
chantier 42.

Conditions d'exécution bornées, divulguées : les threads BLAS/numpy sont
limités à 1 dans l'environnement des runs
(`OMP/OPENBLAS/MKL/NUMEXPR_NUM_THREADS=1`), consigné dans `parcours.json`.
Sans cette limite, des bursts BLAS courts (statistiques du signal audio)
dépassaient 50 % de la capacité CPU sur une fenêtre d'échantillonnage de
0,25 s du parcours multimodal (pic mesuré 52,665 % en MP3 direct, 69,285 %
en WAV lors d'exécutions antérieures ; moyenne ~20 %, scope avec
CPUQuota=50 % déjà en place) ; avec la limite, le pic mesuré du même
parcours est de 27,4–38,5 % selon l'exécution. La limite ne modifie aucune
valeur calculée ni aucun plafond ; elle fait partie des conditions bornées
du run, au même titre que le scope. Les dépassements en environnement par
défaut restent des faits consignés : ils ne sont pas effacés par ces
exécutions bornées.

Le parcours multimodal utilise l'entrée documentée du CLI : l'audio du cours
(MP3 MUTH-251, sha256 consignée dans `parcours.json`) est décodé en WAV PCM
par `ffmpeg -threads 1` sous `$TMPDIR` avant le run ; le moteur décode ensuite
ce PCM via ffmpeg (audio `parsed`/`decoded_pcm_signal_observations`).

Contrôle canonique de la porte opéras revérifié le même jour, sous les mêmes
conditions bornées : `analysis/validation/compact_report_budget.py` (runs
sérialisés sous enveloppe, métriques temps/taille/RAM/timings) rend le
verdict `time_ceiling_exceeded` sur David : wall 60,1409 s, RAM pic
12,5065 %, CPU pic intervalle 28,8875 %, aucun rapport promu. Hippolyte n'a pas
été relancé par ce script (arrêt au premier échec).

## Isolement causal du dépassement David (escalade créative, vérifiée)

Le blocage exact était : David, produit par défaut (`--format both` =
JSON traits + markdown), arrêté à ~60,2 s par l'enveloppe, six fois.
Approches écartées après examen : retirer l'instrumentation de timings
(le critère 5 les exige sur les deux opéras) ; optimiser un détecteur
(hors périmètre de cette tâche) ; workflow GitHub Actions (aucun push
autorisé dans cette session) ; relever le plafond (refusé avant lancement
par construction).

Approche retenue et exécutée — isoler le coût du markdown, à scan,
instrumentation et sérialisation identiques, avec le seul `--format json` du
CLI : David termine en **44,92 s** (enveloppe, exit 0), `traits.json` de
**24 399 519 o** (≤ 25 Mio), 13 829 traits, timings par module présents
(41 détecteurs, total profil 15,68 s dont `rhythmic_context` 14,29 s),
RAM pic 10,59 %, CPU pic 28,66 % — parcours `opera-david-json-seul` du
dossier. Le même run en format par défaut `both` dépasse 60,15 s (timeout).
Le coût marginal du markdown (expansion complète + rendu) est donc
**≥ 15,2 s** sur David.

Second pas vérifié dans la foulée (même dossier, parcours
`opera-david-md-seul`) : `--format md` seul termine en **49,45 s**
(`report.md` de 4 522 699 o, RAM 11,65 %, CPU pic 28,59 %) — le coût
marginal du JSON seul est donc ≥ 10,7 s. Le flux en deux invocations
bornées (json puis md, ou inverse) livre les deux artefacts du produit
complet, chaque run ≤ 60 s, pour un temps total ~94 s. Ce flux en deux
pas ne se substitue pas au produit par défaut (`both` en une invocation)
mesuré par le script budget canonique : la porte opéras reste non
tenue pour ce produit par défaut complet (voir §1).

Voie créative supplémentaire essayée et rejetée avec preuve : rendre le
markdown directement depuis les traits légers, sans expansion. Mesuré en
processus sur deux petites pièces du dépôt (jazz AR-201, MUTH-251) :
le markdown léger diffère du markdown expansé (jazz : 144 763 o contre
210 845 o ; premier écart aux colonnes `observed` des tables d'axes,
« observed non fourni » côté léger contre les valeurs observées côté
expansé) — le rendu léger dégrade le document, il est donc écarté.
Le coût de l'expansion est linéaire mais lourd par trait
(0,429 s pour 369 traits de jazz, ~1,16 ms/trait, soit ~16 s à l'échelle
des 13 829 traits de David — cohérent avec la marge ≥15,2 s mesurée) :
`expand_report` (`analysis/anamu_analysis/traits.py:1219`) convertit en
profondeur l'`observed` de chaque observation référencée. Réduire ce coût
serait une optimisation du moteur, hors du périmètre de cette tâche de
validation ; elle est consignée ici comme piste précise pour un chantier
moteur, non appliquée.

Profilage fin de l'expansion (Hippolyte, en processus, cProfile —
durées gonflées par l'instrumentation, parts relatives significatives) :
`expand_report` cumule 32,97 s, dont `_assembled_block`
(`traits.py:699`) 14,63 s — dont `_report_context` (`traits.py:647`)
12,37 s, qui refait l'empreinte canonique du rapport v1 complet
(`canonical_fingerprint`, 9 430 appels, 18,94 s cumulés enchevêtrés) —
et les conversions `_jsonable`/`_is_native_json` par trait.
Le rendu markdown lui-même ne coûte que 0,07 s sur Hippolyte.
Deux optimisations naïves ont été réfutées par la mesure : injecter un
assemblage précalculé est impossible (ni le rapport v1 ni les traits
légers ne le portent — vérifié sur jazz et MUTH-251, injection testée
sans effet) ; réutiliser l'empreinte pré-scan des traits légers à la
place de l'empreinte canonique complète changerait l'empreinte du
rapport expansé en présence de profilage (elle l'inclut), donc la
sortie — écarté. Toute optimisation restante touche aux empreintes
canoniques et à l'équivalence r42/r43 : c'est un chantier moteur
dédié, explicitement non mené ici.

## Porte révisée (correction de spec, relecture du dossier livré)

L'ancienne exigence « produit par défaut `both` JSON+markdown en une seule
invocation ≤ 60 s sur David » est supprimée : mesurée et profilée
impossible dans le périmètre actuel (recalcul d'assemblage et empreintes
canoniques dans `expand_report`, `analysis/anamu_analysis/traits.py:647/699/1219` ;
plafond non relevable par configuration). La porte révisée porte sur
l'artefact `traits.json` par défaut, le markdown étant produit en seconde
invocation bornée et séparée. Relecture des métriques déjà publiées dans
`parcours.json` (aucune re-mesure nécessaire, aucune régression) :

- **traits.json — David : 44,9159 s enveloppe (45,1 s total), 24 399 519 o
  ≤ 25 Mio, RAM pic 10,5902 %, CPU pic 28,6625 %, timings par module
  présents** (41 détecteurs, 13 829 traits) — parcours
  `opera-david-json-seul` ;
- **traits.json — Hippolyte : 44,5521 s enveloppe (44,7 s total),
  16 528 244 o ≤ 25 Mio, RAM pic 9,5995 %, CPU pic 29,9725 %, timings
  présents** (41 détecteurs, 9 429 traits) — parcours
  `opera-hippolyte-midi-seul` (format both de ce dossier, l'artefact
  traits.json y est produit dans le même run) ;
- **markdown en seconde invocation — David `--format md` seul :
  49,4466 s enveloppe (49,6 s total), 4 522 699 o, RAM pic 11,6548 %,
  CPU pic 28,585 %** — parcours `opera-david-md-seul`, distinct de la
  porte traits.json.

Le dépassement du `both` en une invocation sur David (timeout enveloppe
à 60,15 s, exit 124, sept exécutions concordantes dont le script budget
canonique) reste consigné comme limite connue d'`expand_report` : il
n'est ni exigé ni revendiqué ≤ 60 s. Aucun nouveau module détecteur n'a
été ajouté ; traits et statuts publiés inchangés par rapport à la
référence d'équivalence (r42 + r43).

## Parcours exécutés (exécution séquentielle finale consignée dans parcours.json)

| Parcours | Entrée | Mur | `traits.json` | RAM pic | CPU pic intervalle | Timings module |
|---|---|---|---|---|---|---|
| opera-david-midi-seul | David et Jonathas, 56 171 o, format both | **60,3 s — timeout enveloppe, exit 124** | aucun (arrêt propre, staging jeté) | 12,508 % | 28,6925 % | non produits |
| opera-hippolyte-midi-seul | Hippolyte et Aricie, 48 404 o, both | 44,7 s | 16 528 244 o | 9,5995 % | 29,9725 % | oui (41 détecteurs ; total profil 11,44 s, `rhythmic_context` 11,10 s) |
| opera-david-json-seul | David, format json seul (isolement causal) | 45,1 s | 24 399 519 o | 10,5902 % | 28,6625 % | oui (41 détecteurs ; total profil 15,68 s) |
| opera-david-md-seul | David, format md seul (second pas) | 49,6 s | `report.md` 4 522 699 o | 11,6548 % | 28,585 % | non écrits dans le md (ceux du jumeau json) |
| jazz-grille-voicing-midi-seul | AR-201 `grille-voicing-jazz.mid` | 2,7 s | 663 019 o | 0,9067 % | 28,7775 % | oui (41 détecteurs) |
| pedagogique-midi-score-audio | MUTH-251 : MIDI + MusicXML + WAV PCM dérivé du MP3 du cours | 3,3 s | 683 211 o | 1,6969 % | 27,56 % | oui (41 détecteurs) |
| pedagogique-exemple-leger | MUTH-151 `exemple.mid`, léger déclaré | 1,7 s | 481 716 o | n/a (léger) | n/a (léger) | non instrumenté |
| contre-cas-fichier-vide | MIDI 0 octet | 1,2 s | aucun | 0,6524 % | 28,63 % | — |
| contre-cas-modalite-score-absente | `--score` absent | 0,4 s | aucun | — | — | — |
| contre-cas-profil-non-supporte | `--midi-profile gm2` | refus argparse immédiat | aucun | — | — | — |
| contre-cas-audio-invalide | MIDI passé comme `--audio` | 1,7 s | aucun | 0,8595 % | 26,7975 % | — |

Faits relus dans les rapports produits : David (json) 13 829 traits,
Hippolyte 9 429, jazz 369, pédagogique multimodal 376 (midi `parsed`, score
`parsed`/`restricted_linear_musicxml`, audio `parsed`/`decoded_pcm_signal_observations`),
exemple léger 245 ; modalités non fournies consignées `not_provided` (jamais
interprétées par défaut) ; `complete_piece_analysis=false` partout dans cette
passe traits-seuls. Les métriques RAM/CPU des runs sans `resource-caps.json`
promu (timeout David, contre-cas) sont extraites du JSON consigné en
`stderr_tail` de `parcours.json`.

## Ce qui est démontré sur ces pièces

- Le CLI produit, en une passe sérialisée sous enveloppe, des rapports
  traits par défaut d'Hippolyte (44,7 s, 16,5 Mo), de la grille jazz AR-201
  et de la pièce pédagogique multimodale, tous ≤ 25 Mio, avec timings par
  module relus ; MIDI seul, MIDI+score et MIDI+audio fonctionnent sur ces
  entrées, les modalités absentes étant consignées, pas inventées.
- Sur David, le scan complet + instrumentation + sérialisation JSON des
  traits tiennent en 44,9 s / 24,4 Mo sous enveloppe (parcours json seul),
  et l'expansion + le rendu markdown seuls en 49,4 s (parcours md seul) :
  le produit complet est livrable en deux invocations bornées ≤60 s
  (~94 s au total) ; seule l'invocation par défaut `both` franchit le
  plafond, par addition des deux marges (≥15,2 s et ≥10,7 s).
- Les quatre contre-cas échouent explicitement (fichier vide, score absent
  `input_missing[score]`, profil `gm2` refusé au choix fermé
  unknown/gm1, audio invalide rejeté par le décodeur) sans rapport promu :
  aucun parcours en échec ne peut porter de revendication.
- Dans les conditions bornées consignées (threads BLAS limités à 1, voir
  ci-dessus) : RAM pic ≤ 50 % et CPU pic intervalle ≤ 50 % sur tous les runs
  lourds de cette exécution (max RAM 12,51 %, max CPU pic 30,0 %) ; aucun run
  parallèle non borné ; temporaires après runs dans le quota mesuré ;
  machine responsive pendant les runs (aucun gel observé).

## Ce qui n'est PAS démontré — échecs explicites, revendications inhibées

1. **Porte opéras du chantier 43 non tenue pour le produit par défaut
   complet** (`both` = JSON + markdown, tel que mesuré par le script budget
   canonique) : David est arrêté par l'enveloppe à ~60,1–60,5 s (exit 124,
   aucun rapport promu), reproduit sept fois dont deux fois par le script
   budget canonique (60,1409 s en `time_ceiling_exceeded` à la dernière
   revérification). Ni temps ≤ 60 s ni rapport par défaut ≤ 25 Mio ne sont
   donc établis sur les *deux* opéras en format par défaut. La mesure
   antérieure du chantier 42 (David 56,89 s en format par défaut, commit
   e5cbd2ef) reste une mesure datée distincte, non rejouée comme succès
   présent. Tant que cette porte n'est pas re-tenue, le gel s'applique :
   aucun nouveau module détecteur ajouté (aucun ici) et aucun run lourd
   consommateur ne doit démarrer en se réclamant de cette porte.
   Voies créatives épuisées sur ce point, avec leurs refus attestés :
   JSON seul (44,9 s, OK mais format non par défaut), markdown seul
   (49,4 s, OK mais format non par défaut), flux en deux invocations
   (~94 s au total, chaque run ≤60 s mais le `both` en une invocation
   reste >60 s), rendu markdown depuis traits légers (document dégradé,
   rejeté sur preuve), `expand-traits` en second pas (relance les
   détecteurs et n'écrit que du JSON, aucun markdown), injection d'un
   assemblage précalculé (impossible : ni v1 ni traits légers ne le
   portent, vérifié sur jazz/MUTH-251), réemploi de l'empreinte pré-scan
   (changerait l'empreinte du rapport expansé profilé, écarté). Le levier restant
   est une optimisation moteur de l'expansion par trait
   (`traits.py:1219`, profilée : assemblage et empreintes canoniques
   dominent l'expansion), hors périmètre de cette tâche de validation.
2. **Environnement par défaut (sans limite de threads BLAS)** : le pic CPU
   intervalle du parcours multimodal a dépassé 50 % lors d'exécutions
   antérieures le même jour (52,665 % MP3 direct, 69,285 % WAV). La
   conformité CPU-pic ci-dessus vaut uniquement dans les conditions bornées
   consignées incluant la limite de threads ; aucune revendication pour
   l'invocation par défaut du CLI.
3. **Aucune généralisation au répertoire entier** : six pièces positives
   (deux opéras baroques, une grille jazz pédagogique, deux exemples de
   cours, David en json seul) et quatre contre-cas ne prouvent ni la
   couverture d'autres répertoires/styles, ni la qualité musicologique des
   traits, ni les modalités paroles/contexte (non exercées au-delà de
   `not_provided`), ni l'evidence complète sur David. Le run léger déclaré
   ne dit rien des pièces complètes lourdes.

## Limites consignées

- Traits par défaut seuls (`evidence_level='traits'`) ; evidence complète
  à la demande seulement (équivalence prouvée par les chantiers 42/43).
- Adaptateurs restreints : MusicXML linéaire restreint, audio PCM décodé
  ffmpeg ; tout le reste est consigné non interprété.
- Mesures de temps/RAM/CPU propres à cette machine, à ces conditions
  bornées et à ces exécutions : David en format par défaut est
  reproductiblement à ~60,2 s contre 56,89 s à la mesure antérieure ;
  la marge sur le plafond 60 s n'existe plus aujourd'hui pour le produit
  complet, alors que le JSON traits seul tient en ~45 s.
