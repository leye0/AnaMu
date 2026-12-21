# Validation du CLI produit sur répertoire diversifié — synthèse

Tâche `r32-validation-repertoire-produit` (chantier 40). Exécution réelle,
sérialisée, du CLI dépôt `analyse-piece` (rapport par défaut = traits seuls)
sur pièces variées déjà au dépôt, sous l'enveloppe chantier 42/43 intégrée
au CLI (un run à la fois, jamais `--allow-parallel-heavy`, timeout enveloppe
60 s, refus avant lancement au-delà de 25 Mio / 60 s, RAM/CPU ≤ 50 %).
Script : `analysis/validation/r32_repertoire_produit.py` ; métriques et
limites par parcours : `parcours.json` (même dossier). Les rapports complets
(29 949 327 octets au total sous `$TMPDIR/r32-repertoire/`, WAV dérivé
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
en WAV lors d'exécutions antérieures le même jour ; moyenne ~20 %, scope
avec CPUQuota=50 % déjà en place) ; avec la limite, le pic mesuré du même
parcours est de 38,45 %. La limite ne modifie aucune valeur calculée ni
aucun plafond ; elle fait partie des conditions bornées du run, au même
titre que le scope. Les dépassements en environnement par défaut restent
des faits consignés : ils ne sont pas effacés par cette exécution bornée.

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

## Parcours exécutés (exécution séquentielle finale consignée dans parcours.json)

| Parcours | Entrée | Mur | `traits.json` | RAM pic | CPU pic intervalle | Timings module |
|---|---|---|---|---|---|---|
| opera-david-midi-seul | David et Jonathas, 56 171 o | **60,3 s — timeout enveloppe, exit 124** | aucun (arrêt propre, staging jeté) | 12,5065 % | 28,6975 % | non produits |
| opera-hippolyte-midi-seul | Hippolyte et Aricie, 48 404 o | 44,8 s | 16 528 248 o | 9,6011 % | 26,845 % | oui (41 détecteurs ; total profil ~11,4 s, `rhythmic_context` dominant) |
| jazz-grille-voicing-midi-seul | AR-201 `grille-voicing-jazz.mid` | 3,0 s | 663 019 o | 0,9067 % | 28,685 % | oui (41 détecteurs) |
| pedagogique-midi-score-audio | MUTH-251 : MIDI + MusicXML + WAV PCM dérivé du MP3 du cours | 3,3 s | 683 214 o | 1,6995 % | 38,45 % | oui (41 détecteurs) |
| pedagogique-exemple-leger | MUTH-151 `exemple.mid`, léger déclaré | 2,0 s | 481 716 o | n/a (léger) | n/a (léger) | non instrumenté |
| contre-cas-fichier-vide | MIDI 0 octet | 1,3 s | aucun | 0,6516 % | 30,5525 % | — |
| contre-cas-modalite-score-absente | `--score` absent | 0,4 s | aucun | — | — | — |
| contre-cas-profil-non-supporte | `--midi-profile gm2` | refus argparse immédiat | aucun | — | — | — |
| contre-cas-audio-invalide | MIDI passé comme `--audio` | 1,6 s | aucun | 0,8091 % | 26,89 % | — |

Faits relus dans les rapports produits : Hippolyte 9 429 traits/observations,
jazz 369, pédagogique multimodal 376 (midi `parsed`, score
`parsed`/`restricted_linear_musicxml`, audio `parsed`/`decoded_pcm_signal_observations`),
exemple léger 245 ; modalités non fournies consignées `not_provided` (jamais
interprétées par défaut) ; `complete_piece_analysis=false` partout dans cette
passe traits-seuls. Les métriques RAM/CPU des runs sans `resource-caps.json`
promu (timeout David, contre-cas) sont extraites du JSON consigné en
`stderr_tail` de `parcours.json`.

## Ce qui est démontré sur ces pièces

- Le CLI produit, en une passe sérialisée sous enveloppe, des rapports
  traits par défaut d'Hippolyte (44,8 s, 16,5 Mo), de la grille jazz AR-201
  et de la pièce pédagogique multimodale, tous ≤ 25 Mio, avec timings par
  module relus ; MIDI seul, MIDI+score et MIDI+audio fonctionnent sur ces
  entrées, les modalités absentes étant consignées, pas inventées.
- Les quatre contre-cas échouent explicitement (fichier vide, score absent
  `input_missing[score]`, profil `gm2` refusé au choix fermé
  unknown/gm1, audio invalide rejeté par le décodeur) sans rapport promu :
  aucun parcours en échec ne peut porter de revendication.
- Dans les conditions bornées consignées (threads BLAS limités à 1, voir
  ci-dessus) : RAM pic ≤ 50 % et CPU pic intervalle ≤ 50 % sur tous les runs
  lourds de cette exécution (max RAM 12,51 %, max CPU pic 38,45 %) ; aucun
  run parallèle non borné ; temporaires après runs dans le quota mesuré ;
  machine responsive pendant les runs (aucun gel observé).

## Ce qui n'est PAS démontré — échecs explicites, revendications inhibées

1. **Porte opéras du chantier 43 non tenue sur cette machine** : David est
   arrêté par l'enveloppe à ~60,1–60,5 s (exit 124, aucun rapport promu),
   reproduit six fois (parcours CLI et script budget canonique,
   60,1409 s en `time_ceiling_exceeded` à la dernière revérification). Ni temps ≤ 60 s
   ni rapport par défaut ≤ 25 Mio ne sont donc établis sur les *deux*
   opéras ici. La mesure antérieure du chantier 42 (David 56,89 s, commit
   e5cbd2ef) reste une mesure datée distincte, non rejouée comme succès
   présent. Tant que cette porte n'est pas re-tenue, le gel s'applique :
   aucun nouveau module détecteur ajouté (aucun ici) et aucun run lourd
   consommateur ne doit démarrer en se réclamant de cette porte.
2. **Environnement par défaut (sans limite de threads BLAS)** : le pic CPU
   intervalle du parcours multimodal a dépassé 50 % lors d'exécutions
   antérieures le même jour (52,665 % MP3 direct, 69,285 % WAV). La
   conformité CPU-pic ci-dessus vaut uniquement dans les conditions bornées
   consignées incluant la limite de threads ; aucune revendication pour
   l'invocation par défaut du CLI.
3. **Aucune généralisation au répertoire entier** : cinq pièces positives
   (deux opéras baroques, une grille jazz pédagogique, deux exemples de
   cours) et quatre contre-cas ne prouvent ni la couverture d'autres
   répertoires/styles, ni la qualité musicologique des traits, ni les
   modalités paroles/contexte (non exercées au-delà de `not_provided`),
   ni l'evidence complète sur David. Le run léger déclaré ne dit rien des
   pièces complètes lourdes.

## Limites consignées

- Traits par défaut seuls (`evidence_level='traits'`) ; evidence complète
  à la demande seulement (équivalence prouvée par les chantiers 42/43).
- Adaptateurs restreints : MusicXML linéaire restreint, audio PCM décodé
  ffmpeg ; tout le reste est consigné non interprété.
- Mesures de temps/RAM/CPU propres à cette machine, à ces conditions
  bornées et à ces exécutions : David est reproductiblement à ~60,2 s
  contre 56,89 s à la mesure antérieure ; la marge sur le plafond 60 s
  n'existe plus aujourd'hui.
