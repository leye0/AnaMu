# Chantiers 101/102 — état courant et suite

Mis à jour le 22 décembre 2026. Ce document remplace la spécification initiale du
matin (plan initial, 655 lignes, conservée dans l'historique git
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
  39 introuvables dans le zip).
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
  les 46 restantes sont taguées `pop` par décision du propriétaire (§3.1),
  soit 1331/1331 avec un genre nommé, dont 46 par défaut non vérifié.
- Restes nommés : [`corpus/pop/genre/restes-apres-r3.json`](corpus/pop/genre/restes-apres-r3.json)
  (état avant le tag pop du §3.1 ; chaque item y dit ce qui aurait tranché).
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

### Le langage en trois couches : concepts → traits → texte (chantier 102, commencé, pas encore branché)

- Schéma v0 + spécification : `analysis/knowledge/language/schema.json`,
  `README.md`, `exemples/` (primitive tempo, trait backbeat, résultat).
- **24 définitions de traits L1** en données : `analysis/knowledge/language/traits/`
  (+ `SELECTION.md` : familles, écarts, validation 24/24 contre le schéma).
- Registre de concepts source : `analysis/knowledge/concepts.json` (239 concepts).
- **Non encore fait** : aucun consommateur des traits dans le moteur, aucune
  génération d'analyse humaine depuis les traits — **sauf** la première
  verticale `rythme.backbeat_caisse_claire` branchée le 23 décembre
  (§3.4, « Première verticale L1 »).
- Session moteur du 22 décembre (détail dans `avancement.md`) :
  `motif_family_context` ramenée de ~45 s à ~5 s sur a19 (optimisations à sortie
  identique + budgets d'appel), émissions partielles sur dépassement de budget
  désormais partout dans ce détecteur et dans `discover_families`, lignes de
  mélodie récupérées prudemment des canaux polyphoniques (confiné à ce
  détecteur), et nouvelle étape **familles de contour** (concept
  `motif.contour_families`, MUTH-304 : le contour génère des candidats, des
  appuis exacts vérifient).

## 2. Invariants toujours valides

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
  `verification_independante=false` tant qu'aucune relecture humaine n'est
  consignée.
- Budgets machine inchangés (un run lourd à la fois pour le moteur d'analyse ;
  les peeks et appels API parallèles sont bornés par leurs compteurs).

## 3. Objectif : détecter toute la matière abordée dans les analyses Gemini

Les 50 analyses aveugles (§1) ne sont pas seulement une référence de
confrontation : elles définissent **la matière complète que notre système doit
viser à détecter**, affirmation par affirmation. Elles emploient un vocabulaire
musical riche — noms de sections, tessitures, hooks, rôles d'instruments,
mélodie, **accords**, parlando, climax — qui recouvre en grande partie la
matière de nos cours universitaires. Deux couches manquent pour y arriver
(§3.3) : un **layer intermédiaire** qui transforme les traits en objets nommés
dans ce vocabulaire, et un **layer humain** qui génère une analyse comparable
à celles de Gemini. La boucle de travail est la confrontation : chaque famille
d'affirmations non soutenue définit le prochain trait ou concept à ajouter
(ou la décision nommée qui l'exclut : audio-requis, contextuel…).

### 3.1 Le gabarit et le lexique des 50 analyses (inventaire mesuré)

Le gabarit est quasi constant (10 sections, fréquences sur 50 fichiers) :
1. Identification (49) ; 2. Structure / section par section (49) ;
3. Mélodie principale (~35 titres explicites, vocabulaire mélodique partout) ;
4. Harmonie / par section (50) ; 5. Rythme et groove (50) ;
6. Orchestration du rendu MIDI (45+) ; 7. Dynamique, texture et climax (~47) ;
8. Paroles (50) ; 9. Synthèse critique (50) ; 10. Niveau de certitude /
limites (~45).

Lexique par famille (fichiers contenant le terme, sur 50) :

- **Structure** : intro 46, couplet 48, refrain 48, pont 45, outro 44,
  retour 46, pré-refrain 30, montée 31, relance 33, hook 22, verse 19,
  coda 18, breakdown 12, double refrain 6 ; climax 50 (partout).
- **Harmonie et accords** : accord 50 (accords nommés du type « Do majeur »
  dans 49 fichiers), tonalité 50, progression 43, cadence 47, degrés 47,
  modulation 43, mineur/majeur 48, arpège 34, plaqué 33, emprunt 19,
  boucle harmonique 14, septième 11, grille harmonique 6.
- **Mélodie** : motif 50, contour 50, registre 50, ambitus 48, tessiture 46,
  culminant 46, conjoint 45, saut 30, arche 29, phrasé 24, chromatique 22,
  broderie 22, point culminant 17, syllabique 13, note pivot 3.
- **Rythme et groove** : tempo, bpm, mesure, croche, groove, pulsation 50,
  syncope 45, ostinato 29, backbeat 14, swing 10, anacrouse 9, double-croche 8.
- **Timbre et orchestration** : piste 50, synthé 49, basse 50, batterie 50,
  piano 39, guitare 38, percussion 37, doublé 33, cordes 28, flûte 23,
  cuivres 18, saxophone 13, clavinet 11 ; artefact GM/TiMidity 50,
  souffle 16, clap 8, cymbale inversée (récurrent).
- **Texture et dynamique** : densité 49, tension 39, relance 33, crescendo 21,
  superposition 18, soustraction 8, empilement 8, relâchement 5.
- **Voix et paroles** : chant, voix, paroles 50, lead 41, chœur 18,
  syllabique 13, parlé-chanté/parlando ~8.
- **Identification et jugement** : caractère 50, durée 50, style 16, genre 5 ;
  certitude/probable/limite 49–50 (chaque analyse note ses degrés).

Formulations types : tessiture chiffrée datée par section (« de Fa#3 à Mi5 »),
motif hook nommé par ses hauteurs et ses instants (« Do#4–La3–Fa#3 à 00:01,
01:12, 02:09 »), progression en degrés romains par section, « note pivot »,
« point culminant mélodique », présence/absence d'instruments par section,
artefacts du rendu GM signalés comme tels (jamais décrits comme des timbres).

### 3.2 Cartographie sur notre existant

Couverture actuelle (24 traits L1 en données dans
`analysis/knowledge/language/traits/`, 41 détecteurs moteur) :

- **Identification** : couverte par `meta.*` (durée, tempo écrit, signatures
  métriques). Genre/style relèvent des connaissances (§1), jamais du moteur.
- **Structure** : `forme.sections_repetees_mespans` + retours de
  `formal_context` existent ; **nommer** couplet/refrain/hook/pont (retours +
  harmonie + paroles + densité) est un travail de layer intermédiaire, pas un
  détecteur de plus.
- **Mélodie** : la famille la mieux couverte — traits `melodie.*` (contour,
  culminant, motifs répété/transposé), `hauteur.ambitus_tessiture_canal_declare`,
  détecteurs `motif_*` (familles exactes, contour, variantes à insertions,
  transpositions, rétrogrades, réseau). Confrontation déjà menée sur 13
  fichiers : motifs littéraux datés retrouvés en famille ou en contour dans la
  majorité des cas ; les contours de phrase du LLM restent partiellement hors
  de portée (voir avancement).
- **Harmonie et accords** : `hauteur.grille_accords_repetee`, notes étrangères,
  classes de sonorité + `tonal_context`, `pitch_collection_context`,
  `sonority_candidates`, `cadential_context` détectent la matière, mais
  **aucune sortie « accord nommé par section »** n'existe — c'est le chantier
  intermédiaire prioritaire n°1 (affirmation présente dans 49/50 analyses).
- **Rythme et groove** : traits `rythme.*` (backbeat, attaques hors temps
  forts, subdivisions par section) + `rhythmic_context`, `pulse_context`,
  `clock_context` ; le branchement par section reste à faire.
- **Texture et dynamique** : traits `texture.*` et
  `forme.climax_mesure_densite_registre` ; densité/climax par section
  dérivables des traits existants une fois branchés.
- **Timbre et orchestration** : `event_inventory` (pistes, canaux, programmes,
  vélocités) et traits `texture.*` (effectif actif, doublages) ; la
  présence/absence d'instrument **par section** et l'identification de la
  « piste chant supposée » sont des décisions de layer intermédiaire.
  Les artefacts GM se signalent via commandes de vélocité/sustain et se
  décrivent comme artefacts, jamais comme timbres.
- **Voix et paroles** : paroles intégrées au MIDI (événements texte) +
  trait `texture.paroles_alignees` ; le chant intelligible n'existe pas dans
  ces rendus (instrumental), ce que le layer humain doit dire explicitement.
- **Synthèse critique et certitude** : layer humain uniquement — jugement
  argumenté depuis les traits, degrés de certitude par affirmation.

### 3.3 Les deux couches à construire, dans l'ordre

1. **Layer intermédiaire (traits → objets nommés).** Brancher les 24 traits au
   moteur, puis ajouter par famille prioritaire les objets nommés du lexique
   §3.1 : accords nommés par section d'abord, puis sections nommées
   (couplet/refrain/hook), rôle chant, densité/climax par section, parlando
   syllabique. Règle inchangée : définitions en données dans le format L1
   existant, pas de module par concept ; nouvel opérateur seulement s'il sert
   ≥3 traits. Chaque objet intermédiaire cite ses traits sources.
2. **Layer humain (L2).** Générer une analyse au gabarit Gemini (10 sections
   du §3.1) **depuis les traits seuls**, chaque phrase sourcée, incertitudes
   explicites, artefacts GM signalés. Confronter affirmation par affirmation
   aux 50 aveugles (protocole vague 1 : triage soutenu/non-soutenu,
   **précision avant rappel**, jamais de pourcentage inventé) — **par famille
   de termes** : le score qui guide le travail est la liste des familles non
   soutenues, qui définit le prochain trait.
3. **Extension fermée aux 239 concepts.** Pour chaque concept de
   `analysis/knowledge/concepts.json` au-delà des 24+1 déjà encodés : soit une
   définition L1 dans le même format, soit une décision nommée (déclaré sans
   opérateur / audio-requis / contextuel / fusionné avec identifiant
   explicite).
4. **Requêtes genre ↔ traits sur la banque.** Détecter les traits encodés
   (points 1–3) sur les 1000 MIDI de la banque, puis répondre aux questions
   de mémoire empirique par genre/sous-genre (annotations v3 + tag pop) :
   distributions et cooccurrences avec effectifs et dénominateurs, chansons
   les plus proches d'un faisceau de traits, citations complètes. Le genre
   reste une métadonnée sourcée : jamais un trait détecté par le moteur.

`analyse-piece --midi-profile gm1 --format lecture` produit désormais une
lecture JSON localisée et un texte français en dix rubriques, depuis le vrai
moteur. Ce parcours réutilise les observations, les familles motiviques et les
contrats existants ; il ne passe pas par les anciens scripts traits50 et ne
constitue pas encore le branchement déclaratif des 24 définitions L1.

La [confrontation musicale et les coûts mesurés](analysis/examples/cli-musical-reading-execution.md)
les expansions et la coda d'a19. Le lecteur ne bloque plus l'analyse pour des
passe sous 2 Gio après correction des allocations de projection et d'empreinte.
Les recherches bornées et les interprétations encore manquantes sont exposées.

Ce premier rendu ne résout pas les noms de sections, les fonctions harmoniques,
la voix chantée, le groove perçu ni le jugement critique. Les réductions et
relations déjà calculées doivent encore être mobilisées pour ces descriptions.
Les limites de §3.4 restent à examiner ; les données motiviques complètes
restent volumineuses même si le format lecture évite de toutes les sérialiser.

### Retours contextualisés — progression, fragments et axes indépendants

Le CLI fournit maintenant les cycles d'accords attaqués par source, leurs
retours synchronisés et des lectures en degrés conditionnelles via le noyau
tonal commun. Sur a19, trois blocs de huit cycles Sol–Ré–La–Fa♯ mineur sont
retrouvés ; la grille G–D–A–Bm annoncée par Gemini n'est pas imposée aux notes.
La concordance avec une deuxième couche harmonique et les cellules linéaires
répétées soutient une hypothèse de refrain, avec des alternatives explicites.
Les fins sont des prédictions de grille, distinctes des relâchements MIDI.

Les 417 attaques à hauteur unique de la piste 3 / canal 3 d'a19 sont
conservées malgré 36 attaques polyphoniques ; aucune voix supérieure n'est
extraite des accords. Les retours sont comparés séparément par densité,
registre et couches avec attaques. Cette lecture contextuelle ne modifie
pas le contrat strict des familles motiviques ni ne résout toute la forme.
[Résultats, sources académiques, coûts et limites](analysis/examples/contextual-returns-execution.md).

### 3.4 Ce qui manque et n'est pas encore tranché

**Brief musical déterministe et génération homogène (24 décembre,
correction du pipeline précédent) :** le JSON brut du moteur n’est plus
jamais envoyé au LLM (l’essai Carbon/JSON — 34 pièces, 10.15 $ — est
abandonné). `analysis/anamu_analysis/musical_brief.py` produit un
**brief anglais déterministe** où la musique est le sujet : mm:ss
seulement, accords/registres/motifs datés, sons en langage courant,
paroles horodatées citées pour les 14 pièces porteuses, limites en
phrases musicales — zéro `file`/`declared`/tick/canal/programme/hash
(vérifié par script). Prompt v2.1 verrouillé en conséquence, modèle
**meta/muse-ember-1.1** (Carbon réservé aux originales audio).
**49/49 régénérées pour 0.067 $ au total** ; confrontation déterministe
49/49 : rubriques 10/10, horodatages rappel 0.963, tempo concordant ou
équivalent 39/49, accords rappel 0.444, paroles couverture 0.898.
[Résultats, correction et limites](analysis/examples/generation-confrontation-execution.md).

**Générateur LLM aval branché (24 décembre) :**
`corpus/pop/tools/generer_texte_depuis_culturel.py` écrit la prose type
Gemini (10 rubriques, prompt aveugle sans titre/artiste, garde-fous
écrits : fait du paquet ou limite nommée, programmes GM déclarés,
piste ≠ voix, alternatives conservées) **uniquement depuis le paquet
culturel**. Test réel a19 (130 Ko, 163 s, 0.248 $) : structure datée
aux mêmes frontières que l’aveugle audio (noms de sections en
hypothèses concurrentes), harmonie G–D–A–F♯m avec centre tranché Ré
majeur **et** concurrent Si mineur conservé (divergence tracée par
l’appui de basse, contre le Si mineur de Gemini), backbeat L1
86/95 plus précis que l’aveugle, paroles 0 → limite nommée.
Aucun fait hors paquet introduit dans les sections relues.
[Résultats, confrontation et limites](analysis/examples/generer-texte-culturel-execution.md).
Cas paroles horodatées (a04) = test suivant naturel.

**Paroles horodatées embarquées (24 décembre) :** balayage complet de
la banque : **154/1000 MIDI (15.4 %)** portent des événements `lyrics`
SMF horodatés (titres porteurs des 49 aveugles : 14 pièces). Le texte
de ces événements est désormais exposé par `midi_io` et reconstruit en
phrases datées (`arrangement.lyric_phrases` → paquet culturel),
convention SMF bornée déclarée. Test a04 : 489 événements → 83 phrases
datées. Les 85 % sans lyrics embarqués gardent le compte publié (0) ;
les `.txt` séparés de la banque (919, sans temps) attendent la passe
d’alignement. [Mesures, convention et limites](analysis/examples/paroles-horodatees-execution.md).

**Scope lecture élargi (24 décembre) :** les cinq détecteurs
structure/dynamique/percussion/récurrence (`formal_context`,
`orchestral_texture_context`, `percussion_context`, `exact_recurrence`,
`maximal_recurrence_context`) sont ouverts en lecture rapide — détecteurs
déjà existants, coût mesuré a19 : lecture 5.7 s → 17.8 s (complet 65 s),
29 concepts avec observations. Les findings sont projetés bornés dans
la lecture (`structure_findings`) puis le paquet culturel ; les pièces
à appariement ambigu (ex. a01, `overlapping_same_key`) publient des
trous nommés plutôt qu’un vide. La couverture affirmations de la grille
passe de 61 % à ~94 % en capacité lecture (hors pièces bloquées par le
contrat d’appariement). [Coûts, bornes et limites](analysis/examples/scope-lecture-elargi-execution.md).

**Inférence fonctionnelle académique (23 décembre, décision
propriétaire : les interdits sont levés quand les conditions des cours
sont réunies) :** `harmony.function`/`harmony.cadence` encodés depuis
CM-211 Q1 (centre depuis basses+armure+cadences, degrés comparés),
HR-214 Q2 (comparer collections, fin de phrase, accent, maintien de
basse) et AR-111 Q3 (précède **et** suit) dans
`analysis/anamu_analysis/functional_inference.py` : centre tranché par
appui de basse persistante, degrés romains, fonctions locales.
a19 : cycle G–D–A–F♯m tranché **Ré majeur** (IV–I–V–iii, appui 547 >
Si mineur 364 — concurrent conservé, contre le Si mineur de Gemini) ;
majeur (IV–V). Paroles : banque = 919 `.txt` sans horodatages (pas
2 `key_signature`) — présence publiée, alignement en limite nommée.
[Règles, résultats et limites](analysis/examples/functional-inference-execution.md).

**Contrat minimal top-down (23 décembre) :** au lieu de couvrir concept
par concept, le paquet culturel déclare, pour chacune des 10 rubriques
du gabarit Gemini, l’**info minimale** qui permet au LLM aval de
l’écrire sans inventer (`couverture_rubriques_gemini` dans
`anamu.cultural-elements/1`) : durée/tempos/métriques, passages+retours
datés, lignes monophoniques datées, cycles nommés à centres
conditionnels, surfaces GM + backbeat L1, inventaire GM nommé, densité
datée, compte de paroles, discours déjà sourcé, limites+trous. Sur
analyses existantes (aucun détecteur nouveau) — ~110/76 Ko, 0 référence
interne. Une rubrique non couverte sort en `limite_a_rendre` plutôt
qu’en prose inventée. [Contrat et limites](analysis/examples/cultural-elements-execution.md).

**Grille affirmation-par-affirmation des 50 aveugles (23 décembre) :**
l’exercice prescrit au §3.3.2 est enfin matérialisé de façon
reproductible (`analysis/validation/grille_affirmations50.py` →
`corpus/pop/genre/grille-affirmations-50.json`, synthèse
`analysis/examples/grille-affirmations-50.md`) : **2599 affirmations**
extraites des bullets des 50 fichiers, classées en 11 familles, chacune
rattachée aux concepts de `concepts.json` qui la motivent (cours
path+heading copiés) et à la capacité moteur du concept. Couverture :
50/50 fichiers, 39–67 affirmations par pièce, 0 affirmation technique
sans source de cours, 528/528 bullets de structure datés.
Capacités : scope lecture 1588, complet seulement 861, sans détecteur
150. Le trou dominant est la **structure** (707 affirmations,
`complet_seulement` : `formal_context`/`exact_recurrence` hors scope
lecture rapide), puis la dynamique/climax (154, `orchestral_texture_context`
hors scope) ; la mélodie compte 313 dont les contours relèvent du
détecteur tronqué en lecture. La synthèse/certitude (687 bullets dans
les sections Gemini dédiées) reste du layer humain. C’est une
cartographie de couverture, pas un taux de réussite ; le triage
soutenu/non-soutenu pièce par pièce (seuils §3.4) reste à faire.

**Pont culturel avant LLM (23 décembre) :** `lecture.json` (enveloppe
compacte 3–4 Mio, milliers de pointeurs `$obj`/`$list` illisibles par un
LLM) se transforme désormais en **éléments culturels** bornés et sourcés
cours (`analysis/anamu_analysis/cultural_elements.py`,
`anamu.cultural-elements/1`) : décompactage exact, faits déjà établis
seulement, nommés via les concepts de `concepts.json` (chaque bloc cite
concept + path/heading de cours), spans mm:ss + ticks, alternatives et
limites conservées. a19 : 4.3 Mio → ~109 Ko, 0 référence interne,
85 citations de cours ; le cycle principal devient lisible
(`Sol majeur – Ré majeur – La majeur – Fa♯ mineur`, centres
conditionnels Ré majeur / Si mineur naturel conservés). Les programmes
GM portent leurs noms GM1 déclarés, les surfaces de percussion leurs
noms nominaux (`anamu.midi_programs`). Deux trous nommés restent
`documented_not_implemented` (`orchestration.register`,
`vocal.text_alignment`) — rendus comme limites, jamais remplis.
[Résultats, correspondance concepts→cours et limites](analysis/examples/cultural-elements-execution.md).
Le générateur LLM aval (prompt aveugle, gabarit 10 rubriques,
confrontation aux 50 aveugles) reste à brancher sur ce JSON culturel.

**Première verticale L1 branchée (23 décembre) :** le trait déclaratif
`rythme.backbeat_caisse_claire` (définitions en données
`analysis/knowledge/language/traits/`) est désormais **projeté en lecture
rapide** depuis les findings déjà émis par `rhythmic_context`, sans
détecteur supplémentaire : `lecture.json` publie un document
`resultat_trait` conforme au schéma (statut, valeur, effectifs, spans
ticks+secondes avec conversion nommée), et la phrase L2 du gabarit du
trait paraît dans le détail de `lecture.md`. Sur a19 : `present`,
(0/69, les appuis soutenus relèvent d'un autre niveau de pulsation,
hors portée du trait) ; hors profil GM1 : `indetermine`/`profil_non_gm1`,
jamais `absent`. [Résultats, patron de projection et limites](analysis/examples/l1-backbeat-execution.md).
Les 15 traits L1 dont le détecteur source est déjà en scope lecture
restent à projeter sur le même patron ; les 9 traits hors scope et les
seuils `relatif_lot` (distribution de lot à précalculer) restent ouverts.

**Lecture interprétative en premier (23 décembre) :** la sortie française
commence désormais par des arguments musicaux reliant matériau, contexte
et destination. Les méthodes d'AR-111, MUCO-242, CM-103 et HR-215 déjà
présentes dans les fiches servent à expliquer préparation, contraste,
retour, gestes de ligne et fin, avec références et autres lectures possibles.
Les tableaux et le texte détaillé antérieurs sont intégralement conservés
dans les détails. Le récit reste déterministe et limité aux relations
prises en charge ; il ne suffit pas encore à reproduire toute la profondeur
[Lectures produites, méthode et limites](analysis/examples/musical-discourse-execution.md).
Le récit emploie désormais les noms usuels de refrain, pré-refrain, pont,
break et outro ; les gestes courts sont datés dans chaque refrain concerné.
Les frontières encore indécises sont annoncées explicitement, notamment

**Mélodie et harmonie active (23 décembre) :** la lecture rapproche les
attaques singleton des noyaux réellement actifs dans une autre source.
Elle fournit des arpégiations, broderies et passages conjoints candidats,
La–Fa♯–Ré et Sol♯–La–Sol♯ sont retrouvés dans leur support, ainsi que des
figures graves ; sur a19, des descentes conjointes sont localisées sous
les accords des retours. Les cycles d'attaques ne sont pas prolongés en
tenues fictives et les alternatives ne multiplient pas les occurrences.
confirmer en contexte. [Résultats, sources et limites](analysis/examples/melodic-harmony-reading-execution.md).

**Palette de percussion par région (23 décembre) :** surfaces nominales,
espacements, vélocités et taux d'attaques par région, comparaisons entre
préparation et retour et premières apparitions dans les régions intermédiaires
sont intégrés à la lecture. Sur a19, les retours densifient la grosse caisse
et ajoutent GM55 splash sans modifier le taux de caisse GM38 ; aucun GM42/44/46
n'est présent. Les touches 82/85 conservent leur mappage inconnu sous GM1.
La lecture distingue les changements observés des descriptions acoustiques
à approfondir. [Résultats, sources et limites](analysis/examples/regional-groove-execution.md).

**Préparations et contrastes contextualisés (23 décembre) :** le CLI ajoute
les suffixes communs précédant les retours, les profils mélodiques locaux,
les coupures de touches par source et les nouvelles couches dans les
régions intermédiaires. Sur a19, les trois préparations de quatre mesures
et le passage contrastant avant la troisième sont localisés ; une coupure
d'accompagnement reste distincte d'un silence global. Les noms de pré-refrain
de préparation commune localisable, sans conclure à son absence musicale.
Parcours rapides examinés : 8,01 s / 6,16 s.
[Matière académique, résultats et limites](analysis/examples/section-preparations-execution.md).

**Lecture à fournisseurs demandés (23 décembre) :** le chemin MIDI courant
entière**. Il ne demande plus les recherches sans consommateur dans cette
lecture : réécritures/permutations au-delà des familles, analyses temporelles
détaillées, voicings et collections, mémoire et recherches formelles
détaillées. Ces opérations ne sont pas supprimées ni déclarées inutiles
pour toute autre question. Le mode complet est conservé et contrôlé ; les
statuts non demandés sont distincts des résultats négatifs.
[Preuves, choix de sortie et portée](analysis/examples/reading-scope-execution.md).

lecture et 71,5 s en JSON avec chronométrage léger. Les 11 559 traits sont
conservés, ainsi que les lectures et alternatives ; les limites de recherche
ne sont pas diminuées. Le coût des tailles est désormais explicite via
`--profile-detector-sizes`, l'accélérateur facultatif via `[performance]`.
[Preuves, protocoles et limites](analysis/examples/cli-performance-execution.md).
L'objectif de 10 s reste ouvert ; les anciens coûts ci-dessous sont datés.

Limites moteur mesurées (session du 22 décembre, confrontation §3.2) :

- **Taille de rapport** : les findings de `motif_family_context` seuls font
  ~45 Mio sur a19/a38 (familles autonomes 27,7 Mio, contours ~1 Mio après
  plafonnement) — au-dessus du plafond moteur de 25 Mio pour un rapport
  complet. Les profils de production via le runner lourd ne sont pas vérifiés
  depuis ces changements ; la taille, pas seulement le temps, doit entrer
  dans le calibrage.
- **Biais d'énumération des résultats partiels** : quand un budget coupe une
  recherche, les relations émises sont celles du début de l'énumération
  (ex. `discover_order_extents` épuise son budget sur les reversals avant les
  permutations, qui sortent à zéro sur fichiers denses). Le statut `blocked`
  le signale, mais pas le sens du biais.
- **Étapes quasi vides aux budgets de production** : `segmented` n'a jamais
  complété sur aucun fichier testé (partiels token de quelques relations) ;
  `sparse` émet 0 relation sur a19 au plafond d'appel actuel (43 formes
  complètes coûteraient ~1,5 s). Garder, resserrer ou remplacer ces étapes
  est une décision ouverte.
- **Angle mort monophonique résiduel** : les lignes récupérées gloutonneusement
  exigent ≥45 % de couverture d'onsets ; les canaux mixtes denses (ex. piste

Décisions et vérifications manquantes :

- **Seuils de confrontation non définis** : le triage soutenu/non-soutenu du
  §3.3.2 n'a pas de critères opérationnels écrits (tolérance d'horodatage,
  exactitude des hauteurs exigée, statut d'une sous-séquence « contour »).
  La session a utilisé des verdicts ad hoc (±10 s, sous-séquence en fenêtre).
- **Format du layer intermédiaire non spécifié** : les traits L1 existent en
  données, mais les objets nommés (frontières de sections nommées, grille
  d'accords par section, ligne de chant candidate) n'ont ni représentation ni
  critères d'acceptation définis.
- **Conventions d'accords non tranchées** : racine en cas d'ambiguïté,
  inversions, extensions (7e, 9e), emprunts — à décider depuis les cours
  (voicings jazz, tonalité) avant d'implémenter les accords nommés §3.2.
- **Vérification moteur de bout en bout absente** : depuis les changements de
  session, seul l'appel direct au détecteur a été mesuré ; un run complet
- **Coût de production par type de fichier** : les fichiers type-0 denses
  (~3300 attaques éligibles après récupération) coûtent ~7 s pour ce seul
  détecteur ; le budget temps d'un batch profils sur les 50 aveugles (puis la
  banque) n'est pas encore chiffré dans ce document.

## 4. Données locales privées (hors dépôt, inventaire)

- `~/projects/anamu-data/pop/Lyrics-MIDI-Dataset-CC-BY-NC-SA.zip` — zip source
  conservé (7,28 Gio), d'où tout est re-extractible.
- `~/projects/anamu-data/pop/catalogue-1331/` — 1292 MIDI + paroles du catalogue.
- `~/projects/anamu-data/pop/banque-1000/` — la banque de 1000 (50 Mio).
- `~/projects/anamu-data/pop/lot-01/` — lot de 100 matérialisé antérieurement.
- `~/projects/anamu-data/pop/cache/` — intervalles Range du source (40 Mio).
