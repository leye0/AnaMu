# Validation du CLI produit sur répertoire diversifié — synthèse

Tâche `r32-validation-repertoire-produit` (chantier 40). Exécution réelle,
sérialisée, du CLI dépôt `analyse-piece` (rapport par défaut = traits seuls)
sur pièces variées déjà au dépôt, sous l'enveloppe chantier 42/43 intégrée
au CLI (un run à la fois, jamais `--allow-parallel-heavy`, timeout enveloppe
60 s, refus avant lancement au-delà de 25 Mio / 60 s, RAM/CPU ≤ 50 %).
Script : `analysis/validation/r32_repertoire_produit.py` ; métriques et
limites par parcours : `parcours.json` (même dossier). Les rapports complets
(22 011 210 octets au total sous `$TMPDIR/r32-repertoire/`) ont été lus,
mesurés, puis purgés ; ils sont régénérables par les commandes consignées
dans `parcours.json`. Quota temporaire mesuré avant/après :
3 983 / 536 870 912 octets (`measure_runs`), dans le quota du chantier 42.

## Parcours exécutés (une seule exécution séquentielle, aucune relance)

| Parcours | Entrée | Mur | `traits.json` | RAM pic | CPU pic intervalle | Timings module |
|---|---|---|---|---|---|---|
| opera-david-midi-seul | David et Jonathas, 56 171 o | **60,5 s — timeout enveloppe, exit 124** | aucun (arrêt propre, staging jeté) | 12,616 % | 28,69 % | non produits |
| opera-hippolyte-midi-seul | Hippolyte et Aricie, 48 404 o | 44,3 s | 16 528 245 o | 9,5984 % | 26,9975 % | oui (41 détecteurs ; total profil 11,34 s, `rhythmic_context` 10,99 s) |
| jazz-grille-voicing-midi-seul | AR-201 `grille-voicing-jazz.mid` | 2,8 s | 663 017 o | 0,913 % | 28,94 % | oui (41 détecteurs) |
| pedagogique-midi-score-audio | MUTH-251 : MIDI + MusicXML + MP3 (décodé ffmpeg par le moteur) | 5,0 s | 683 217 o | 2,8034 % | **52,665 %** | oui (41 détecteurs) |
| pedagogique-exemple-leger | MUTH-151 `exemple.mid`, léger déclaré | 2,0 s | 481 716 o | n/a (léger) | n/a (léger) | non instrumenté |
| contre-cas-fichier-vide | MIDI 0 octet | 1,3 s | aucun | 0,6533 % | 27,875 % | — |
| contre-cas-modalite-score-absente | `--score` absent | 0,4 s | aucun | — | — | — |
| contre-cas-profil-non-supporte | `--midi-profile gm2` | refus argparse immédiat | aucun | — | — | — |
| contre-cas-audio-invalide | MIDI passé comme `--audio` | 1,5 s | aucun | 0,818 % | 61,79 % (enfant en échec) | — |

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
  traits par défaut d'Hippolyte (44,3 s, 16,5 Mo), de la grille jazz AR-201
  et de la pièce pédagogique multimodale, tous ≤ 25 Mio, avec timings par
  module relus ; MIDI seul, MIDI+score et MIDI+audio fonctionnent sur ces
  entrées, les modalités absentes étant consignées, pas inventées.
- Les quatre contre-cas échouent explicitement (fichier vide, score absent
  `input_missing[score]`, profil `gm2` refusé au choix fermé
  unknown/gm1, audio invalide rejeté par le décodeur) sans rapport promu :
  aucun parcours en échec ne peut porter de revendication.
- RAM pic ≤ 50 % sur tous les runs lourds mesurés (max 12,6 %) ; aucun run
  parallèle non borné ; temporaires après runs dans le quota mesuré.

## Ce qui n'est PAS démontré — échecs explicites, revendications inhibées

1. **Porte opéras du chantier 43 non tenue dans cette exécution** : David
   est arrêté par l'enveloppe à 60,3 s (exit 124, aucun rapport promu),
   donc ni temps ≤ 60 s ni rapport par défaut ≤ 25 Mio ne sont établis sur
   les *deux* opéras ici. La validation antérieure du chantier 42
   (David 56,89 s) reste une mesure datée distincte, non rejouée comme
   succès présent. Tant que cette porte n'est pas re-tenue, le gel
   s'applique : aucun nouveau module détecteur ajouté (aucun ici) et aucun
   run lourd consommateur ne doit démarrer en se réclamant de cette porte.
2. **CPU pic intervalle mesuré > 50 % sur le parcours pédagogique
   multimodal (52,665 %, moyenne 16,1 %)**, et sur l'enfant du contre-cas
   audio invalide (61,79 %) : le critère « CPU ≤ 50 % en pic mesuré » n'est
   pas satisfait pour chaque run lourd de cette validation, même si
   l'enveloppe n'a pas déclenché de cap CPU (mécanisme scope systemd,
   arrêt sur moyenne). La revendication CPU-pic est inhibée pour ces runs.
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
- Mesures de temps/RAM/CPU propres à cette machine et à cette exécution
  unique (David à 60,3 s contre 56,89 s à la mesure antérieure) :
  la marge sur le plafond 60 s est mince et non garantie par run.
