# Avancement — chantiers 101/102 (fichier vivant, tenu par l'orchestrateur)

Mis à jour : 23 décembre 2026 (R3 terminée, 1285/1331 résolues — reste la relecture humaine).

## Décisions

- **MusicBrainz abandonné** (22 déc.) : pilote lot100 trop lent (14 min 28 s pour 90/100 chansons à cause des 503 en cascade sur les retries). Ne pas relancer. La recherche graduée passe par les sources internes du dépôt + réexamen de connaissance.
- Pas de promotion sans preuve : toutes les annotations « connaissance » sont `verification_independante=false`, non signées humainement.
- **Artefacts ad hoc supprimés** (22 déc., sortie de session moteur) : `calculer_traits50.py`, `generer_texte_traits.py`, `confrontation_traits_aveugles.py` et leurs sorties (`traits-calcules-50.json`, `analyses-depuis-traits/`) — calcul direct hors moteur, remplacé par la voie traits→moteur des chantiers §3.3 de `new_chantiers.md`. Historique git conservé.

## Fait et mergé sur `main`

- **Lecture interprétative du CLI** : les méthodes des fiches AR-111, MUCO-242, CM-103 et HR-215 organisent désormais un récit reliant matériau, préparation, contraste, retour et fin. Chaque paragraphe conserve preuves et interprétations alternatives dans le JSON. Le relevé détaillé reste intégralement consultable ; a19 8,70 s / a07 6,49 s. Première rédaction contextuelle, encore partielle face à Gemini. [Lectures et limites](analysis/examples/musical-discourse-execution.md).

- **Lecture musicale — lignes et accords actifs** : appartenance aux noyaux, arpégiations, broderies et passages conjoints candidats reliés aux collections actives d'une source indépendante. Relations et noyaux existants réutilisés ; pas de prolongation fictive des cycles ni de multiplication des occurrences par les noms concurrents. a07 6,65 s / a19 8,54 s, contenu antérieur conservé. [Preuve et limites](analysis/examples/melodic-harmony-reading-execution.md).

- **Lecture musicale — percussion par région** : nomenclature GM commune à l'export réutilisée pour décrire les surfaces, espacements, vélocités et changements d'accompagnement. Sur a19, densification de grosse caisse et arrivée de splash aux retours, nouvelles percussions dans la région intermédiaire ; distinction entre commandes observées et timbres décrits par Gemini. a19 8,35 s / a07 6,63 s. [Preuve et limites](analysis/examples/regional-groove-execution.md).

- **Lecture musicale — préparations et contrastes** : suffixes communs avant les retours, trajectoires locales et interruptions de touches par source intégrés au CLI. Sur a19 : trois préparations de quatre mesures, insistance Fa♯3 puis changement de registre, nouvelles couches avant la troisième préparation. Les coupures d'accompagnement sont distinguées du silence global ; les fonctions formelles restent des hypothèses. a19 8,01 s et a07 6,16 s, contenu musical antérieur conservé. [Preuve et limites](analysis/examples/section-preparations-execution.md).

- **Figeage** `c6a53469` + `new_chantiers.md` détaillé (655 lignes) `3115f147`, mergés `ecc02b2f`.
- **Vague 1** : 101.1 requêtes MusicBrainz normalisées (1331 lignes, rejeu identique) #1265 ; triage LLM 5 chansons/232 affirmations (40 soutenues MIDI, 41 audio-only, 19 connaissance externe, 132 invérifiables) #1266 ; schéma v0 du langage L0/L1/L2 #1267.
- **Vague 2 (102)** : 24 traits L1 définis et validés contre le schéma (24/24) #1275 ; calculs MIDI sur les 132 invérifiables du triage → 14 soutenues, **66 fausses confirmées**, 52 restantes #1276.
- **101 connaissance — les 1 331 chansons classées par le modèle** (tranches 1–6 mergées #1268–#1273, consolidation #1274) :
  - A premier coup : **360** · B hésitant : **928** · C recherche : **43** (partition fermée vérifiée contre le catalogue).
  - Confrontation r57 (Tier 2, dans `corpus/pop/genre/connaissance-rapport.md`) : sur les A, 49 accords genre+sous-genre, 189 cas où r57 était inconnu, 57 désaccords de famille, 65 désaccords de sous-genre.
  - File de recherche : 971 items B/C dans `corpus/pop/genre/file-recherche.json` (lot100 d'abord : 68 items).
- **Vague 2 (lot100)** : 100 chansons éditées en genre/sous-genre de connaissance (analyse en conversation, à consigner comme couche si utile).

## En cours — vague 3 : recherche graduée R2 sur les B/C

Pour chaque tranche, réexamen ciblé des seules chansons B/C avec, dans l'ordre : détail r57 par chanson (`couverture.json` : sources précises, désaccords conservés ; `sources.json` : suggestions d'inventaire MIDI, étiquettes source), métadonnées catalogue, projections v2 du lot100 quand la chanson y est, analyses LLM des 21 chansons de référence quand applicable, puis connaissance approfondie (discographie de l'artiste, album, époque, featuring). Sortie par chanson : résolu (genre+sous-genre, preuves citées) ou reste hésitant/inconnu avec motif — jamais de remplissage.

- [x] R2 tranche 1 (B/C = 172) — **160 résolues**, 12 hésitantes, 0 inconnue (#1277)
- [x] R2 tranche 2 (B/C = 149) — **134 résolues**, 13 hésitantes, 2 inconnues (#1278)
- [x] R2 tranche 3 (B/C = 152) — **123 résolues**, 28 hésitantes, 1 inconnue (#1279)
- [x] R2 tranches 4–6 (122 + 169 + 207 B/C) — **116 + 155 + 192 résolues** (#1280–#1282)
- [x] Consolidation R2 (#1283) : **1240/1331 résolues** (A 360 + R2 880), 79 hésitantes, 12 inconnues — détail dans `corpus/pop/genre/restes-apres-r2.json`
- [x] R3 sur les 91 restes — **45 résolues de plus** (dossiers focalisés, MIDI calculés pour 8/91 présents dans le lot privé) (#1284–#1285)
- [x] Consolidation R3 (#1286) : **1285/1331 résolues** (A 360 + R2 880 + R3 45), **46 restantes** nommées dans `corpus/pop/genre/restes-apres-r3.json` avec la prochaine étape qui trancherait par chanson
- [x] Échantillon de contrôle humain préparé : 30 chansons (10 par état A/R2/R3, tirage reproductible) dans `corpus/pop/genre/echantillon-controle-connaissance.json` — verdicts humains à consigner dans le fichier
- [ ] **R4 web** sur les 46 restes : recherche web par chanson (moteur de recherche, puis page Wikipedia de la chanson — genre en infobox — ou équivalent sourcé), convergence avec les preuves internes. 2 agents lancés (23 + 23).
- [x] **Tag pop des 46 restes** (décision du propriétaire, 22 déc.) : les 46 chansons sans genre après R3 sont taguées `pop/pop_principale` par défaut, sans écoute — `corpus/pop/genre/tag-pop-46.json` (alternatives R3 conservées pour provenance).
- [x] **Traits calculés sur les 50 morceaux aveugles + texte généré depuis les traits (L2 v1)** : les 24 définitions de `language/traits/` calculées par lecture MIDI directe (`corpus/pop/tools/calculer_traits50.py` → `corpus/pop/genre/traits-calcules-50.json`), phrases générées par gabarits (`generer_texte_traits.py` → `corpus/pop/genre/analyses-depuis-traits/a01-a50.md`). Confrontation mesurable aux 50 aveugles (`confrontation_traits_aveugles.py`) : durée 47/50 et métrique 49/50 concordantes ; tempo écrit 27/50 en ±10 % strict, l'essentiel des écarts étant des ratios ~2× (temps double/demi-temps perçu vs écrit) — ambiguïté réelle, pas un bug de calcul. Limites connues : fichiers type-0 à canal unique dégradant les traits par canal ; gabarits v1 encore inégaux (slots non portés résiduels). **Diagnostic moteur (22 déc.)** : les profils `analyse-piece` lancés sans `--midi-profile gm1` bloquaient 18 détecteurs sur 41 (« pitched/percussive channel semantics not declared », `detectors.py:run_detectors`) — harmonie, forme, motifs, contrepoint muets, 848 traits sur Bad Guy au lieu de 2543 avec gm1 (zéro axe vide, `sonority_candidates` 413 observations, `contrapuntal_context` 355…). Reste bloqué légitimement sans entrées additionnelles : audio_* / spectral_* (audio), score_* (partition), performance_setup. Toute production de profils moteur doit passer `--midi-profile gm1`.
- [ ] Promotion éventuelle en annotations signées après contrôle (chantier 57, étape verdicts)

## CLI — première lecture musicale intégrée (22 décembre)

- `analyse-piece --midi-profile gm1 --format lecture` : collections nommées
  localisées, retours, activité des couches, registres/intervalles et familles
  motiviques du moteur, avec texte français et preuves JSON. Correction des
  faux blocages dus aux doublons synchrones, reprise des optimisations
  motiviques locales, cache d'affectations et allocations de rapport réduites.
  Parcours complets relus sur **a07 et a19 seulement** ; lecture a07 : 90,8 s /
  0,94 Go, a19 : 109,1 s / 1,23 Go ; JSON historique léger a07 : 124,3 s /
  1,12 Go. Voir [preuves et limites](analysis/examples/cli-musical-reading-execution.md).
  Les fonctions de sections, les interprétations harmoniques et la couverture
  exhaustive des sujets Gemini et des cours restent ouvertes.

- **Pulsation et harmonie, suite** : a07 expose maintenant le backbeat 2/4 à
  130 BPM (demi-noire écrite), tandis qu'a19 soutient le niveau de la noire
  à 99 BPM. Les réductions harmoniques existantes sont transportées dans la
  lecture : 27 fenêtres soutenues sur a07, 14 sur a19 ; beaucoup restent à
  départager. [Confrontation, coûts et limites](analysis/examples/beat-level-harmonic-reading-execution.md).

- **Noyaux harmoniques, suite** : le CLI réutilise la complétude de
  `anamu.sonority` pour nommer les noyaux présents malgré d'autres notes,
  en conservant ces notes et les alternatives. Sur la guitare d'a07,
  Fa♯ mineur avec Si et Mi majeur avec Fa♯/La deviennent localisables ;
  la quinte sans tierce initiale n'est pas complétée. Validation sur a07 et
  a19, JSON historique a07 toujours sous 2 Gio/25 Mio. [Preuves et limites](analysis/examples/observed-chord-cores-execution.md).

- **Retours contextualisés** : cycles harmoniques par source, cellules
  linéaires concordantes, hypothèses de sections récurrentes et lectures
  tonales conditionnelles dans le CLI. Sur a19, trois blocs Sol–Ré–La–Fa♯
  mineur de huit cycles ; 417 attaques à hauteur unique récupérées malgré
  les attaques polyphoniques. Comparaison des densités et registres par
  retour, sans score de climax. [Preuves et limites](analysis/examples/contextual-returns-execution.md).

- **Vitesse du CLI, 23 décembre** : appariements alternatifs par graphe
  résiduel, réemploi des géométries rythmiques et de collections,
  chronométrage dissocié des tailles, extra natif `performance` pour les
  empreintes compatibles. a07 : lecture 52,2 s, JSON 71,5 s (contre
  128,6 s pour le précédent JSON instrumenté). Les 11 559 traits décodés
  sont identiques hors empreintes du code et instrumentation ; objectif
  10 s encore ouvert. [Mesures et portée](analysis/examples/cli-performance-execution.md).

- **Fournisseurs demandés par la lecture, 23 décembre** : le MIDI seul
  produit par défaut la lecture JSON/française sans déclencher les recherches
  non consommées par celle-ci. Commande entière : a07 **6,46 s**, a19
  **8,23 s**, même contenu musical sur ces deux références, hors métadonnées
  et renumérotation des observations. `--complete-analysis`, les formats de
  traits et les modalités supplémentaires gardent le parcours complet.
  Concepts différés explicitement signalés, aucune règle supprimée.
  [Dépendances, contrôle complet et limites](analysis/examples/reading-scope-execution.md).

## Restes connus

- Pilote MusicBrainz lot100 : 90/100 en cache privé (124 réponses), abandonné sans fichier de sortie — assumé, voir décision ci-dessus.
- 928 B : beaucoup d'hésitations sont des frontières de taxonomie (pop/dance, pop_rb/rb_contemporain, pop_rock/rock_pop) autant que des chansons non reconnues ; R2 sert à les trier.
- Aucune écoute humaine consignée pour les promotions 102 antérieures ; rien n'est promu « à l'écoute » ici non plus.

## Zip source possédé + durées MIDI (peek) — 22 décembre, suite

- Le zip distant du dataset (7,28 Gio, 803 939 membres, 21,58 Gio décompressé) a été **téléchargé et conservé** dans `~/projects/anamu-data/pop/Lyrics-MIDI-Dataset-CC-BY-NC-SA.zip` (hors dépôt). Décision : garder le zip.
- Extraits pour notre catalogue uniquement : **1292/1331** MIDI dans `~/projects/anamu-data/pop/catalogue-1331/midi/` (901 par chemin catalogue + 390 retrouvés par taille+sha256 dans le répertoire central ; 39 introuvables, liste dans le rapport de session). Que les fichiers de notre catalogue sont conservés localement, rien d'autre n'est dézippé.
- **Durées MIDI calculées par peek rapide** (balayage deltas+tempos, validé identique à mido sur échantillon) : `corpus/pop/genre/durees-midi-peek.json`. Distribution sur 1292 : médiane **51,1 s** — le dataset source contient massivement des **extraits d'environ une minute** (30-90 s : 620 fichiers ; <30 s : 184). Candidats complets plausibles : ≥150 s = **413**, ≥180 s = 327.
- Démos/versions au titre dans le catalogue : 26 « Demo », 5 « Take N », 12 « Live » (dont faux positifs nominaux), 8 « Acoustic », 5 « Instrumental », 1 « Remix » — toutes `artist_top10_catalogue` (jamais chartées Billboard, vérifié sur entrées).
- **Objectif nouveau (décision du propriétaire)** : une banque de **1000 MIDI complets uniquement** — éliminer les extraits tronqués, compléter le pool au-delà des 1331 du catalogue (mêmes artistes dans le zip, ~800k membres) avec des fichiers vérifiés complets (durée MIDI peek ≈ vraie durée). Étapes : vraies durées Wikipédia des 1331 (batch API, en cours, checkpoints), ratios de complétude, expansion du pool, sélection finale 1000.
- **Classifieur interne de complétude** (sans appel externe par chanson) : peek durée + couverture des paroles (événements lyric du MIDI ÷ texte complet) + gap de fin. Calibré sur 125 étiquettes Wikipédia (89 tronqués / 36 complets) : **115 justes, 5 douteux, 5 faux**. Application aux 1292 extraits : **404 complets, 814 tronqués, 74 douteux** — détail dans `corpus/pop/genre/classification-completude.json`. Les appels Wikipédia restants sont arrêtés (728 correspondances sauvées comme calibration, pas besoin d'appel par chanson).
- **Expansion du pool** pour atteindre 1000 complets : scan des membres du zip par artistes du catalogue, peek durée en lecture aléatoire, candidats ≥120 s conservés avec journal de progression. En cours (log `.tmp-vague3/pool_scan.log`).
- **Banque de 1000 MIDI complets constituée** (22 déc.) : 404 complets du catalogue (classifieur interne) + 596 candidats du pool du zip vérifiés un par un (extraction, peek durée + couverture des paroles, règle complète ; 4 écartés pour couverture ≤0,4). Pool scanné : 23 093 membres mêmes artistes hors catalogue, 15 243 ≥100 s, 2 782 ≥150 s dédoublonnés hors versions démo/live/acoustic/remix. Fichiers dans `~/projects/anamu-data/pop/banque-1000/` (1000 MIDI, 50 Mio), manifeste dans `corpus/pop/genre/banque-1000-manifest.json`. Durée min de la banque : 150,3 s, médiane 288,3 s. Limite honnête : la complétude du pool repose sur durée+couverture (taux d'erreur mesuré sur calibration : ~5 faux sur 125 pour la règle), pas sur une durée vraie externe par chanson ; un contrôle par échantillon avec vraies durées reste possible sur les 596. **Correction du même jour** : 171 titres-version (démo/live/take/acoustic/instrumental/remix et suffixes .1/.2 — surtout des prises multiples du même morceau, ex. Madonna/Beatles) ont été purgés de la banque puis remplacés par des candidats du pool dédoublonnés par titre de base, toujours 1000 fichiers ; les 11 analyses aveugles correspondantes ont été régénérées en parallèle sur des remplaçantes propres (codes inchangés, manifeste régénéré).
- **50 analyses LLM aveugles terminées** (22 déc.) : prompts sans titre ni artiste ni métadonnées, sur des MIDI complets de la banque uniquement, en parallèle (10 workers). Fichiers anonymes `a01`–`a50` dans `corpus/pop/llm-analysis-blind50/` + `MANIFESTE.md` (clé code→titre/artiste/album/durée, tenue de notre côté après coup ; album sourcé Wikipédia quand disponible, 12/50). Les 7 anciennes analyses restaurées sur MIDI complets mais non aveugles ont été remplacées par leurs versions aveugles (`a44`–`a50`) et retirées du dépôt. Les analyses faites sur extraits restent dumpées (historique git). **Retrait du même jour** : les 7 analyses faites sur des fichiers mono-instrument (un seul canal/programme, rendu tout au piano : a03, a12, a17, a21, a24, a29, a34) sont retirées de la collection — leurs sections timbre/orchestration sont non fiables ; restent 50 analyses multi-instruments.
- **Plafond temps du moteur relevé à 300 s** (décision du propriétaire, 22 déc.) : `BUDGET_TIME_CEILING_SECONDS = 300.0` dans `resource_caps.py` (le garde-fou chantier-43 refusait tout relâchement au-delà de 60 s). Plafonds taille/RAM/CPU inchangés. Conséquence vérifiée : a05, qui échouait à 68 s, passe en 90 s.
