# H38 — Autres modes jazzisés complets conditionnés au grave — exécution

Chantier 38, Harmonie modale de jazz, centres modaux et emprunts non
fonctionnels. L'exécution du 2 décembre 2026
([Géométries et modalité](harmonic-geometry-modal-execution.md)) n'avait
qu'un seul témoin positif : HR-214, ré dorien complet conditionné par la
basse ré (MIDI 38), si naturel excluant une compatibilité exacte avec
ré éolien, sans établir le centre perceptif. Cette livraison confronte,
sur le stock MIDI réel du dépôt, des collections complètes compatibles
avec d'autres rotations modales que ré dorien, en réutilisant le
mécanisme existant conditionné au grave — sans nouveau détecteur et
sans élire de centre.

## Matière et opération

- Script dédié : `analysis/validation/h38_other_modes.py` (ce n'est pas
  une suite de tests). Il appelle uniquement le mécanisme existant
  `anamu_analysis/modal_bass_context.py` (`bass_support_groups`,
  `modal_bass_context`, `compare_bass_modes`), les primitives partagées
  `persistent_bass_support`, `MODE_NAMES`/`SCALES` et les segments
  `detectors.pitched_segments`, sous le profil explicite `gm1` (canal 9
  exclu des sonorités), comme l'intégration native de `tonal_context`.
- Stock balayé (borné, déclaré, au commit examiné) : les 11 MIDI de
  cours jazz `docs/courses/berklee/HR-*/*.mid` (HR-112, HR-114,
  HR-211×3, HR-212×2, HR-213, HR-214, HR-215, HR-216) et, présents
  localement, les 439 témoins corpus déjà acquis
  `corpus/opera/items/*/score.mid`. Les 439 `vocal.mid` monodiques sont
  hors périmètre déclaré (aucun appui grave polyphonique), pas des
  absences. Total balayé : 450 fichiers, lecture seule.
- Pour chaque fichier, le rapport JSON donne le nombre de groupes
  d'appui grave retenus/abstenus (retenus par `compare_bass_modes` :
  support cumulé ≥ 4 noires et ≥ 5 classes ; abstenus = groupes
  `bass_support_groups` rendus `None`) et, par rotation complète
  observée (`complete_collection_observed` : les 7 classes de la
  collection exactement présentes, aucune classe extérieure), les
  classes extérieures avec attaques uniques et durées actives écrêtées
  (par construction vides à 0 pour une rotation complète ; les
  fenêtres incomplètes ou incompatibles ne sont jamais promues mode).
  Chaque rotation complète est localisée : fichier, span en ticks,
  basse (MIDI et pc), collection, degrés observés, classes manquantes,
  et les 7 centres équivalents de la même collection.
- Aucune sortie n'établit `centre_and_modal_function` : le script
  vérifie sur chaque ligne retenue
  `center_and_modal_function == 'not_established'` et échoue nommément
  sinon. Les centres équivalents de la même collection restent listés
  (7 rotations ionien…locrien par rotation complète).

## Exécution musicale

Parcours natif borné du script dédié, en lecture seule sur les entrées
réelles :

```
python analysis/validation/h38_other_modes.py \
  --output /mnt/new-home/leon-linux/home/leon/projects/devagent/data/tmp/h38/h38-report.json
```

Sortie : 453 lignes JSON strictes sérialisables (450 fichiers + inventaire
+ contrôles HR-214 + résumé), statut global `complete`, code de retour 0.
Rapport complet conservé hors dépôt :
`…/tmp/h38/h38-report.json` (450 entrées, 0 erreur de lecture).
Aucune suite de tests créée ni exécutée ; aucun workflow nécessaire
(l'exécution locale native a réussi sur les vraies entrées).

Totaux du balayage : 770 groupes retenus, 15 646 abstenus, 92 rotations
complètes observées.

| rotation complète (conditionnée au grave) | occurrences |
|---|---:|
| ionian | 23 |
| dorian | 7 |
| phrygian | 5 |
| lydian | 10 |
| mixolydian | 38 |
| aeolian | 1 |
| locrian | 8 |

Aucun mode n'est absent du stock balayé (`absent_modes_in_swept_stock`
est vide) ; cette constatation est limitée au stock balayé au commit
examiné et n'infère aucune absence musicale générale.

### Cours jazz HR-* : seul HR-214 produit une rotation complète

| MIDI sous `docs/courses/berklee/` | blob Git | groupes retenus/abstenus | rotations complètes |
|---|---|---:|---|
| HR-112/exemple.mid | `d4f4ce1055ef…` | 0 / 0 | aucune |
| HR-114/exemple.mid | `eeb3fdb800e6…` | 0 / 4 | aucune |
| HR-211/exemple.mid | `e8e4e0d4770f…` | 0 / 0 | aucune |
| HR-211/substitution-deux-notes-guides.mid | `3f6bb3b1a5d7…` | 0 / 0 | aucune |
| HR-211/une-note-change-iv-majeur-mineur.mid | `7405cb89eddb…` | 0 / 0 | aucune |
| HR-212/dominante-resout-devie-ou-glisse.mid | `592bfb038863…` | 0 / 0 | aucune |
| HR-212/exemple.mid | `2643d211fa70…` | 0 / 4 | aucune |
| HR-213/exemple.mid | `3d8f53e6a520…` | 0 / 0 | aucune |
| HR-214/exemple.mid | `ba02e2c01adf…` | 1 / 0 | **dorian** |
| HR-215/exemple.mid | `e7228ce4e0f1…` | 0 / 1 | aucune |
| HR-216/exemple.mid | `3355aaf3d7b2…` | 0 / 0 | aucune |

HR-214 reproduit le témoin historique à l'identique (contrôles nommés
du script, tous vrais) : span [0, 15278], basse MIDI 38 (pc 2), 14 704
ticks de support en 8 appuis séparés par 7 silences de 82 ticks,
collection {0,2,4,5,7,9,11}, dorien unique rotation complète
conditionnée au grave, degrés observés [0,2,3,5,7,9,10], aucune classe
extérieure/manquant ; 2 attaques et 3 638 ticks actifs de si naturel (pc 11) excluent
une compatibilité exacte avec ré éolien (qui attendrait pc 10). Les 7
centres équivalents de la même collection sont listés ; le grave répété
n'établit pas le centre perceptif.

Dans le stock de cours jazz balayé, aucun mode autre que dorien
n'atteint une collection complète conditionnée au grave : les 10 autres
fichiers HR-* sont déclarés sans rotation complète (0 retenu, ou
groupes abstenus sous les seuils du détecteur existant). C'est une
absence dans le stock balayé, pas une absence musicale.

### Corpus déjà acquis : rotations non doriennes localisées

Sur les 439 `score.mid` d'opéra déjà acquis localement, 47 fichiers
portent au moins une rotation complète ; 46 portent une rotation autre
que dorien (85 occurrences non doriennes : mixolydien 38, ionien 23,
lydien 10, locrien 8, phrygien 5, éolien 1). Chaque occurrence est
localisée dans le rapport JSON (fichier, span en ticks, basse,
collection, classes extérieures à 0 attaque/0 tick). Premiers témoins
par mode (span en ticks, basse MIDI, collection) :

- **ionian** — `handel-giulio-bhdrecit/score.mid` [0, 4608], basse 51,
  {0,2,3,5,7,8,10} ; `handel-giulio-biarecit/score.mid` [0, 6144],
  basse 43, {0,2,4,6,7,9,11}.
- **phrygian** — `mutopia-1363-HippolyteEtAricie-55/score.mid`
  [3072, 4608] et [9216, 10752], basse 35, {0,2,4,6,7,9,11} ;
  `mutopia-1651-DavidEtJonathas-30/score.mid` [99456, 101760], basse 57,
  {0,2,4,5,7,9,10}.
- **lydian** — `handel-giulio-bibcesare/score.mid` [29184, 30720],
  basse 46, {0,2,4,5,7,9,10} ; `mutopia-1035-lesFetesDeRamire-28/score.mid`
  [25920, 27456], basse 48, {0,2,4,6,7,9,11}.
- **mixolydian** — `handel-giulio-bddsesto/score.mid` [53952, 56256],
  basse 46, {0,2,3,5,7,8,10} ; `handel-giulio-bearecit/score.mid`
  [48384, 52224], basse 43, {0,2,4,5,7,9,11}.
- **aeolian** — `mutopia-935-lwv71-95/score.mid` [0, 1536], basse 43,
  {0,2,3,5,7,9,10} (unique occurrence éolienne complète du stock).
- **locrian** — `handel-giulio-bacrecit/score.mid` [4608, 8448],
  basse 44, {1,2,4,6,8,9,11} ; `handel-giulio-dfarecit/score.mid`
  [0, 2304], basse 45, {0,2,3,5,7,9,10}.

Le dorien y est aussi présent hors HR-214 (6 occurrences corpus, dont
`mutopia-1652-LWV61Phaeton-20/score.mid` [122880, 124416], basse 50,
collection de do majeur {0,2,4,5,7,9,11}).

Ces témoins d'opéra ne sont pas des témoins de jazz : ils montrent que
le mécanisme conditionné au grave discrimine les rotations complètes
sur des collections réelles variées, sans jamais élire le centre — pour
la même collection, les 7 centres équivalents restent listés et
`center_and_modal_function` demeure `not_established`. Aucun mode
n'est promu depuis une collection incomplète, et aucune fonction,
cadence, pédale historique ou style n'est établie.

## Limites

- Rotation complète = collection diatonique de 7 classes exactement
  observée dans la fenêtre d'appui grave ; une fenêtre incomplète ou
  avec classe extérieure n'est jamais promue mode.
- Compatibilité conditionnée à la basse comme centre candidat ; aucun
  centre perceptif ni fonction modale n'est établi, pour aucune
  rotation, y compris dorienne.
- Appui grave = plus petite touche du partition source (track/canal),
  pas une voix de basse inférée ; jointures et seuils inchangés du
  détecteur existant (silences brefs ≤ 1/4 de noire entre segments
  adjacents de même hauteur/partition, ≥ 4 noires cumulées, ≥ 5
  classes) ; les 15 646 groupes abstenus sont comptés, pas masqués.
- Attaques uniques et durées actives écrêtées à la fenêtre ; aucune
  résonance à travers les silences ; orthographe, fonction harmonique,
  cadence et style non établis.
- Corpus limité aux `score.mid` déjà acquis localement ; `vocal.mid`,
  `unpacked/*` et tout MIDI absent du commit examiné sont hors
  périmètre déclaré, pas des absences. Les registres globaux
  d'avancement ne sont pas modifiés par cette livraison.

## Suite

Restent ouverts, sans les confondre avec ce balayage : modalités sans
appui grave, confrontation cadence/mélodie sur les mêmes fenêtres,
emprunts non fonctionnels explicites (degrés caractéristiques hors
collection, déjà exposés par `outside_pitch_classes` avec attaques et
durées actives dans les candidats du détecteur), et coordination D09.
Aucune génération de morceau.
