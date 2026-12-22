# Chantiers 101/102 — état courant et suite

Mis à jour le 22 décembre 2026. Ce document remplace la spécification initiale du
matin (plan MusicBrainz + langage, 655 lignes, conservée dans l'historique git
aux commits `c6a53469`/`3115f147`). Il ne contient plus de plan d'exécution pour
ce qui est fait : seulement **où se trouvent les livrables**, ce qui est
**abandonné**, les **invariants toujours valides** et **ce qui reste à faire**.
Le suivi vivant est dans [`avancement.md`](avancement.md), tenu à chaque vague ;
en cas de divergence, c'est lui qui fait foi sur l'avancement récent.

## 1. Ce qui existe maintenant (pointeurs)

### Banque de 1000 MIDI complets

- Fichiers (privés, hors dépôt) : `~/projects/anamu-data/pop/banque-1000/midi/`
  (1000 fichiers) et `lyrics/` associés. Manifeste des métadonnées committé :
  [`corpus/pop/genre/banque-1000-manifest.json`](corpus/pop/genre/banque-1000-manifest.json).
- Composition actuelle : **368 complets du catalogue + 632 candidats du pool**
  du zip (manifeste v2, `purges_version: 171`). Les 171 titres-version
  (démo/live/take/acoustic/instrumental/remix/suffixes `.1`/`.2`) initialement
  présents ont été purgés puis recomplétés par déduplication sur titre de base ;
  chaque candidat du pool a été vérifié un par un (durée + couverture paroles).
- Zip source conservé : `~/projects/anamu-data/pop/Lyrics-MIDI-Dataset-CC-BY-NC-SA.zip`
  (7,28 Gio, 803 939 membres). Catalogue extrait à côté :
  `~/projects/anamu-data/pop/catalogue-1331/` (1292/1331 MIDI du catalogue,
  39 introuvables dans le zip — voir §4).
- Scripts reproductibles : `.tmp-vague3/banque_purge_backfill.py`,
  `banque_finish.py`, `peek_durees.py`, `peek_v2.py`, `peek_features.py`
  (temporaires de session, non committés — les méthodes sont décrites dans
  `avancement.md` ; les sorties committées sont les JSON ci-dessous).

### Durées et complétude

- [`corpus/pop/genre/durees-midi-peek.json`](corpus/pop/genre/durees-midi-peek.json) :
  durée MIDI de 1292 fichiers par peek rapide (balayage deltas+tempos).
- [`corpus/pop/genre/classification-completude.json`](corpus/pop/genre/classification-completude.json) :
  classe interne par chanson (complet/tronqué/douteux) par durée + couverture
  des paroles intégrées au MIDI. Règle calibrée sur 125 étiquettes de durées
  externes (115 justes, 5 douteux, 5 faux) : complet si couverture ≥0,6 ou
  durée ≥150 s ; tronqué si couverture ≤0,4 ou durée <90 s.

### Genres/sous-genres des 1331 chansons pop (connaissance du modèle)

- État final : [`corpus/pop/genre/annotations-connaissance-v3.json`](corpus/pop/genre/annotations-connaissance-v3.json)
  — **1285/1331 résolues** (360 premier coup + 880 recherche R2 + 45 R3) ;
  les 46 restantes sont taguées `pop` par décision du propriétaire (§4.1),
  soit 1331/1331 avec un genre nommé, dont 46 par défaut non vérifié.
- Restes nommés : [`corpus/pop/genre/restes-apres-r3.json`](corpus/pop/genre/restes-apres-r3.json)
  (état avant le tag pop du §4.1 ; chaque item y dit ce qui aurait tranché).
- Échantillon de contrôle humain préparé (30 chansons, verdicts à consigner) :
  [`corpus/pop/genre/echantillon-controle-connaissance.json`](corpus/pop/genre/echantillon-controle-connaissance.json).
- Provenance complète : tranches v1 + R2 + R3 dans `corpus/pop/genre/connaissance/`,
  consolidation rejouable par `corpus/pop/tools/consolider_connaissance.py`,
  `consolider_r2.py`, `consolider_r3.py` (les fichiers v1/v2 consolidés sont
  des intermédiaires de rejeu, seul v3 fait foi).
- Confrontation r57 et file de recherche historique : `connaissance-rapport.md`,
  `connaissance-r2-rapport.md`, `connaissance-r3-rapport.md`, `file-recherche.json`
  (état R1, supersédé par les rapports R2/R3 pour les comptes courants).

### 50 analyses LLM aveugles

- Analyses brutes du modèle : `corpus/pop/llm-analysis-blind50/a01.md` … `a50.md`
  (+ sidecars `.json` sans titre/artiste : empreinte du MIDI, modèle, usage).
- Clé de correspondance de notre côté : [`corpus/pop/llm-analysis-blind50/MANIFESTE.md`](corpus/pop/llm-analysis-blind50/MANIFESTE.md)
  (code → titre, artiste, album quand sourcé, durée de banque, source).
- Runner : `corpus/pop/tools/llm_analyse_aveugle_par.py` (parallèle, reprise
  idempotente) et `llm_analyse_aveugle.py` (séquentiel, remplacé par le premier
  pour les gros batches). Prompts **sans titre, sans artiste, sans métadonnées** —
  c'est la règle, pas une option.
- Toutes portent sur des MIDI complets de la banque. Aucune analyse du dépôt ne
  porte sur un extrait tronqué.

### Langage 102 (phase A entamée)

- Schéma v0 + spécification : `analysis/knowledge/language/schema.json`,
  `README.md`, `exemples/` (primitive tempo, trait backbeat, résultat).
- **24 définitions de traits L1** en données : `analysis/knowledge/language/traits/`
  (+ `SELECTION.md` : familles, écarts, validation 24/24 contre le schéma).
- Registre de concepts source : `analysis/knowledge/concepts.json` (238 concepts).
- **Non encore fait** : aucun consommateur des traits dans le moteur, aucune
  génération d'analyse humaine depuis les traits (voir §4).

## 2. Abandonné ou supprimé — ne plus citer

- **MusicBrainz** : abandonné le 22 décembre (pilote lot100 trop lent sous
  throttling, et décision explicite du propriétaire). Le cache privé de réponses
  (`~/projects/anamu-data/pop/cache/musicbrainz/`, 124 réponses) est sans emploi ;
  les requêtes normalisées générées ont été supprimées du dépôt (script de
  régénération conservé : `corpus/pop/tools/normalisation_musicbrainz.py`).
  Ne plus lancer d'appels MusicBrainz pour ce projet sans nouvelle décision.
- **Anciennes analyses LLM** (`corpus/pop/llm-analysis/`) : dumpées parce que
  faites sur des extraits tronqués du dataset (médiane MIDI ~51 s ; ex. Bad Guy
  51 s sur 194 s). Elles restent lisibles dans l'historique git avant le commit
  `66bc381e` — à titre d'archive seulement, leurs conclusions de forme sont
  invalides. Le triage/calculs qui les accompagnaient sont dans le même dump.
- **Batch Wikipédia des vraies durées (R4)** : arrêté à 728 correspondances.
  Ces étiquettes ont servi à calibrer le classifieur interne (§1) ; le fichier
  brut est un temporaire de session (`.tmp-vague3/durees1331_wiki.json`), pas
  une donnée du dépôt. Ne plus relancer d'appel externe par chanson pour les
  durées : le peek interne suffit à la sélection, la calibration est faite.
- **Métriques de pilotage obsolètes** (à ne plus citer comme mesures courantes) :
  taux du pilote MusicBrainz (90/100, erreurs 503), quotas de précision de la
  génération L2 de la spécification initiale, comptes R1 seuls (A360/B928/C43
  sans les transitions R2/R3), durées de batchs LLM. Les seuls comptes courants
  sont ceux du §1 et d'`avancement.md`.

## 3. Invariants toujours valides

- **Aveugle pour le modèle, annoté pour nous** : les prompts LLM ne contiennent
  jamais titre, artiste ni métadonnées identifiantes ; la correspondance code →
  morceau est tenue de notre côté (manifeste) après génération.
- **Analyses seulement sur des MIDI complets** de la banque ; jamais sur un
  extrait. Un fichier dont la complétude n'est pas établie (douteux du
  classifieur, ou absent de la banque) n'entre pas dans un batch d'analyse.
- **Aucun fichier tiers dans le dépôt** : pas de MIDI/audio/paroles de chansons
  committés ; seuls les manifestes de métadonnées et les analyses textuelles
  entrent dans le dépôt.
- **Jamais `/tmp`** : temporaires dans le projet (`.tmp-vague3/` en session),
  purgés en fin de tâche quand ils ne servent plus de checkpoint.
- **Progrès visible** : pas de longues commandes silencieuses. Tout travail long
  tourne en arrière-plan détaché avec journal horodaté consultable
  (`.tmp-vague3/*.log`), compteurs affichés, checkpoints par unité.
- **Parallélisme réel** : les batchs partent en workers concurrents (pas de
  séquentiel déguisé), avec plafond explicite affiché.
- **Aucun identifiant personnel dans les requêtes réseau** : User-Agent générique
  au nom du projet uniquement.
- **Rien n'est promu sans relecture humaine** : annotations et analyses portent
  `verification_independante=false` tant que les verdicts humains ne sont pas
  consignés (échantillon §4).
- Budgets machine inchangés (un run lourd à la fois pour le moteur d'analyse ;
  les peeks et appels API parallèles sont bornés par leurs compteurs).

## 4. Ce qui reste à faire

1. **Genres : tranché par décision, contrôle en attente.** Les 46 restes après
   R3 sont tagués `pop/pop_principale` par défaut (décision du propriétaire,
   22 décembre) : `corpus/pop/genre/tag-pop-46.json`, alternatives R3 conservées
   pour provenance, aucune écoute faite. Reste optionnel : consigner les
   verdicts humains sur l'échantillon de 30
   (`echantillon-controle-connaissance.json`, cases `verdict_humain` vides) pour
   mesurer la qualité des 1285 annotations résolues avant toute promotion.
2. **Génération L2 depuis les 24 traits** (suite de la phase A du 102) :
   brancher les définitions de `language/traits/` au moteur, produire des
   analyses humaines depuis les traits seuls, et les confronter aux 50 analyses
   aveugles (référence propre, faites sur MIDI complets sans fuite de titre).
   Le triage d'affirmations utilisé en vague 1 (sur les anciennes analyses
   dumpées, historique git) est réutilisable comme protocole.
3. **Contrôle qualité de la banque** (optionnel mais recommandé avant usage
   comme référence) : échantillon des entrées « pool » de la banque (632,
   dont 171 de recomplétion post-purge) confronté à de
   vraies durées externes pour mesurer le taux réel de complets (le classifieur
   interne vise ~95 % de précision d'après sa calibration).
4. **39 identités du catalogue absentes du zip** (aucune taille+empreinte
   correspondante dans le répertoire central) : accepter le trou ou retrouver
   leurs fichiers sous d'autres noms — sans urgence, elles sont hors banque.
5. **Promotion éventuelle** des annotations genre en annotations signées après
   le contrôle humain du point 1 (chantier 57, étape verdicts).

## 5. Données locales privées (hors dépôt, inventaire)

- `~/projects/anamu-data/pop/Lyrics-MIDI-Dataset-CC-BY-NC-SA.zip` — zip source
  conservé (7,28 Gio), d'où tout est re-extractible.
- `~/projects/anamu-data/pop/catalogue-1331/` — 1292 MIDI + paroles du catalogue.
- `~/projects/anamu-data/pop/banque-1000/` — la banque de 1000 (50 Mio).
- `~/projects/anamu-data/pop/lot-01/` — lot de 100 matérialisé antérieurement.
- `~/projects/anamu-data/pop/cache/` — intervalles Range du source (40 Mio) et
  cache MusicBrainz abandonné (25 Mio, supprimable sans perte pour le projet).
