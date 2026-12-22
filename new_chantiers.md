# Nouveaux chantiers 101 et 102 — genres des chansons pop et langage d'analyse humaine

Date : 22 décembre 2026. Ce document remplace la forme courte initiale (23 lignes,
conservée dans le commit de figeage `c6a53469`, branche
`freeze/20261222-etat-courant`). Il est écrit pour être exécutable par un agent
sans autre consigne : périmètre, entrées exactes, sorties nommées, critères
d'acceptation, budgets et refus nommés y sont fixés avant tout lancement.

Idée d'origine, inchangée sur le fond :

> On va changer d'approche pour le projet en cours. Le projet a eu une soixantaine
> de chantiers mais n'avance pas à mon goût. On va procéder ainsi :
> Chantier 101 : on obtient les genres et les sous-genres des chansons pops midi
> en utilisant musicbrainz ou autre pour trouver les genres et sous-genres.
> Chantier 102 : gros chantier, en gros on travaille à faire correspondre
> l'entièreté des concepts qu'on possède dans notre corpus à ce qu'on détecte
> dans les chansons. Le but est de développer une analyse humaine de la musique.
> On veut éviter de hardcoder des modules, et plutôt développer un langage qui
> va faire le pont entre connaissances académiques -> éléments détectables ->
> description humaine de ces traits. Les éléments de base (notes, instruments,
> vélocités, durée, etc.) ainsi que certaines propriétés plus meta (tempo,
> genre, sous-genre, etc.) sont les constituants de base. Pour le langage humain
> d'analyse, voir le corpus d'analyse LLM de référence dans
> `corpus/pop/llm-analysis`. C'est CE genre de langage qu'on doit être capable
> d'utiliser.

La présente version corrige deux risques de la forme courte : (1) ne pas faire
du chantier 101 un préalable bloquant au 102 ; (2) ne pas lancer le 102 comme
« promotion totale de tous les concepts », qui est précisément le pattern qui a
produit les chantiers 49–53 (fermeture documentaire, conflits de périmètre,
musique générique sous étiquettes prouvées). Le 102 commence par une verticale
bornée et mesurée, puis s'étend seulement si la verticale tient.

---

## 0. État des lieux au moment du figeage (22 décembre 2026)

### 0.1 Ce qui a été figé

Commit `c6a53469` sur la branche `freeze/20261222-etat-courant` (point de départ
des chantiers 101–102 ; à merger sur `main` avant tout exécution, selon la
procédure habituelle de livraison rapide) :

- `AVANCEMENT.md`, `avancement.md` et `summary_of_existing_project.md` déplacés
  vers `archives/` à contenu inchangé (renommages Git vérifiés à 100 % : les
  copies archivées sont identiques byte à byte aux fichiers supprimés à la
  racine). Il n'y a donc plus de tableau de bord racine ; le suivi des acquis
  D01–D13 et des chantiers 40–59 reste lisible dans `archives/AVANCEMENT.md`.
- `AGENTS.md` modifié (consigne « ne jamais utiliser `/tmp`, toujours un tmp
  dans le projet » ajoutée en tête et en fin de fichier).
- `corpus/pop/llm-analysis/` : les analyses LLM de référence (21 fichiers
  `.md` : le lot de 20 de `selection20.txt` plus l'essai Blank Space ; 20 `.json` associés, `manifest.json`, logs de batch, scripts
  d'appel) sont committées. Le sous-dossier `wav/` (382 Mio de rendus Timidity
  de chansons tierces) et `api/` restent **hors dépôt**, ignorés par le
  `.gitignore` local du dossier, conformément à `corpus/pop/README.md` :
  jamais de MIDI/parole/audio tiers dans le dépôt).
- `analysis/examples/r52-orchestral-live/orchestral-live.mid` committé ;
  `orchestral-live.wav` (33 Mio, sans référence dans le dépôt) volontairement
  laissé sur disque, non committé : à décider séparément, ne pas le faire
  entrer par ce figeage.
- `new_chantiers.md` (forme courte) committé tel quel, pour que la réécriture
  soit un diff lisible.

### 0.2 Acquis réels sur lesquels 101 et 102 doivent s'appuyer (et non repartir de zéro)

| Acquis | État chiffré au 22 décembre 2026 | Fichier / entrée |
|---|---|---|
| Registre de concepts académiques | 238 concepts, dont **221 avec au moins un détecteur cité** et **17 sans détecteur** (liste §3.2) ; 41 détecteurs distincts cités | `analysis/knowledge/concepts.json` |
| Détecteurs branchés | dictionnaire `DETECTORS` à 41 entrées | `analysis/anamu_analysis/detectors.py:2277` |
| Moteur d'analyse CLI | commandes `analyse`, `analyse-piece`, `expand-traits` ; index de traits (`trait_index`) ; budgets acquis chantiers 42–43 (scan léger ≤ 60 s, rapport ≤ 25 Mio, enveloppe RAM/CPU ≤ 50 %) | `analysis/anamu_analysis/cli.py`, `traits.py` |
| Corpus pop — catalogue | 1 331 identités Billboard Hot 100 (2011–2026) ; 1 051 structures multicanales ; 459 exports de paroles MIDI embarquées ; étiquette source : 566 `pop`, 132 autre style, **633 sans étiquette** ; 22 candidats en échec nommé | `corpus/pop/manifest.json` (+ shards `entries/*.json.gz`, `source-members/*.json.gz`) |
| Corpus pop — lot analysé | 100 chansons sélectionnées (`song_top5`, genre source `pop`, ≥ 3 canaux sonnants) ; projections v2 : **96 chansons analysées, 4 refus nommés** ; valeurs observées bornées (tempo bpm + unité source, métriques, durée, batterie, basse, densités, vélocités, répétitions mesurées) ; champ absent = `non_porté` nommé | `corpus/pop/lot100/projections-v2.json`, `selection.json`, `mesure.md` |
| Corpus pop — étiquetage genre (r57) | taxonomie publiée v1.0.0 à 11 champs ; 273 annotations par règles + 1 058 propositions assistant **non signées** ; couverture fermée : 646 documentées / **685 `inconnu_motive`** / 1 331 total ; 0 verdict humain consigné ; chantier 57 bloqué à 66 % | `corpus/pop/genre-taxonomie.json`, `corpus/pop/genre/{sources,annotations-regles,annotations-assistant,couverture}.json` |
| Corpus pop — lexique humain (r59) | inventaire fermé de **44 couples** (kind, détecteur) exposés : 42 traduits, 2 replis nommés ; par famille : rythme/métrique 32, hauteur/harmonie 0 (facette v2 traduite, 0 couple), basse 0, batterie 0, voix 0, densité 2, répétition/forme mesurée 7, autre 3 ; chantier 59 en cours à 25 % (3/12) | `corpus/pop/lexique/{inventaire,schema,rythme-metrique,basse,hauteur-harmonie}.json` |
| Analyses LLM de référence | 21 analyses consignées au manifeste (lot de 20 de `selection20.txt` + essai Blank Space) ; modèle consigné `google/gemini-4-carbon` via OpenRouter ; entrée = WAV Timidity mono 22050 Hz du MIDI + contexte titre/artiste ; sortie = analyse française en 10 sections (identification → structure → mélodie → harmonie → rythme → orchestration du rendu → dynamique → paroles → synthèse → certitude) ; 1 à 18 pistes MIDI, 347 à 4 743 notes par chanson ; coût total consigné ≈ 1,56 USD | `corpus/pop/llm-analysis/{manifest.json,*.md,*.json}` |
| Chantiers récents | 40–56 terminés/acceptés ; 57 bloqué (contrôle humain) ; 58 en cours à 0/19 (analyse du corpus entier, pilote de 25 non livré) ; 59 en cours à 25 % (lexique humain). Le chantier 58 n'est **pas** un préalable aux présentes verticales | `archives/AVANCEMENT.md` |

### 0.3 Diagnostic qui motive le changement

1. Le savoir existe en trois endroits qui ne se parlent pas : concepts cours
   (`concepts.json`), traits détectés (rapports `analyse-piece`, projections
   v2), prose humaine (analyses LLM de référence, lexique r59 partiel). Aucune
   chaîne unique et reproductible ne relie une affirmation humaine à un span
   MIDI et à une source de cours.
2. Les tentatives précédentes de pont ont buté sur le hardcode : vocabulaire de
   composition opt-in (r47), puis patterns de genres écrits en Python (r51–r53),
   avec `generic_unproven` résiduel et promotion suspendue à une écoute humaine
   jamais consignée. Ajouter un concept coûte un module, pas une donnée.
3. Le genre des chansons pop est aujourd'hui soit une étiquette source brute
   (633 inconnus), soit une proposition assistant non signée (1 058). Sans
   source externe vérifiable et reproductible, toute question « traits par
   genre » est fragile — c'est l'objet du 101.
4. Les analyses LLM de référence prouvent qu'une prose musicale dense et
   structurée est produisible, mais mélangent trois régimes de vérité :
   observables MIDI directs, propriétés audio du rendu (timbre, réverbération,
   compression), et connaissance de la chanson originale « par ailleurs ».
   Sans tri explicite, imiter ce langage revient à imiter aussi ses
   hallucinations. C'est l'objet central du 102, phase A.

### 0.4 Invariants applicables aux deux chantiers (rappel impératif)

- **Une seule connaissance, deux usages** (`AGENTS.md`, `analysis/AGENTS.md`) :
  les traits définis en 102 sont des définitions communes ; l'analyse les
  observe, la composition pourra les consommer ensuite par leur identifiant.
  Le 102 ne construit pas de théorie parallèle par détecteur.
- **Preuve proportionnée** : un parcours musical réel relu vaut mieux qu'un
  quota. Aucun nombre de sources/cas/pourcentage n'est inventé pour bloquer ;
  les seuils du pilote (§3.5) sont publiés *avant* le run et ajustables avec
  motif écrit, jamais resserrés après coup pour faire passer un résultat.
- **Aucun fichier tiers dans le dépôt** : pas de MIDI pop, pas de WAV pop, pas
  de paroles tierces committées. Les réponses MusicBrainz brutes volumineuses
  vivent dans l'emplacement privé canonique (voir §2.4), seules les annotations
  bornées et le rapport entrent dans le dépôt.
- **Jamais `/tmp`** : tout temporaire vit dans le projet
  (`analysis/.cache/` ou un dossier tmp local du chantier), sous quota, purgé
  en fin de tâche. Les deux scripts figés de `llm-analysis/` contiennent des
  chemins `/tmp/opencode/...` historiques : ne pas les réutiliser tels quels ;
  toute réutilisation passe par une copie corrigée et datée.
- **Budgets d'exécution** (acquis r42–r43) : un seul run lourd à la fois ;
  ≤ 60 s par chanson, rapport borné ≤ 25 Mio, RAM ≤ 50 % et CPU ≤ 50 % mesurés,
  enveloppe existante obligatoire. Un dépassement est un échec nommé, jamais
  une relance parallèle.
- **Pas de suite de tests créée** pour ces chantiers (interdiction générale du
  volet) : la validation est un parcours musical réel rejoué depuis les
  artefacts committés, avec rejeu documenté.
- **Partitions fermées** : tout comptage publié doit sommer au total déclaré
  (1 331 pour le catalogue, 100 pour le lot, 238 pour les concepts). Un reste
  non classé sans motif nommé est un échec du livrable, pas un détail.

---

## 1. Vue d'ensemble des deux chantiers

```
Chantier 101 (données, borné)                Chantier 102-A (verticale du langage)
─────────────────────────────                ─────────────────────────────────────
Catalogue pop (1 331)                        Primitives L0 observées du MIDI + meta
  └─ appariement MusicBrainz                   └─ définitions déclaratives L1 (traits)
       └─ annotations sourcées par source           └─ rendu humain L2 (lexique + gabarits)
            (MBID, tags bruts, niveau)               └─ comparaison aux analyses LLM de référence
  └─ résolution vers la taxonomie AnaMu               affirmation par affirmation
       (accord / désaccord r57 conservés)          Chantier 102-B (extension fermée)
                                                     └─ 238 concepts : encodé / déclaré /
                                                        audio-requis / contextuel / fusionné
```

Dépendances : le 102-A **ne dépend pas** du 101 complet. Il a besoin d'un
genre-méta pour filtrer les questions « par genre », et il peut démarrer sur
l'étiquette source du catalogue + les annotations r57 documentées. Le pilote
MusicBrainz sur le lot de 100 (§2.2) suffit pour brancher la couche genre dans
la verticale. Le 101 complet (1 331) enrichit ensuite le lookup sans changer
le langage.

Vocabulaire commun aux deux chantiers :

- **Primitive (L0)** : fait directement lu dans une entrée, avec unité et
  source : événement MIDI (hauteur, tick de début/fin, vélocité, piste/canal
  déclarés, programme GM déclaré), signature de métrique et événement tempo
  *tels qu'écrits au fichier*, durée en ticks et en secondes (avec la règle de
  conversion utilisée), paroles alignées présentes/absentes, métadonnée de
  genre sourcée (source, identifiant, date). Une primitive ne porte jamais
  d'interprétation (« voix », « refrain », « swing perçu »).
- **Trait (L1)** : propriété définie *déclarativement* sur les primitives —
  sélecteur de portée (piste déclarée, fenêtre en ticks/secondes, section
  mesurée), quantificateur (compte, ratio, médiane, présence), seuil explicite
  (absolu ou relatif au lot, avec dénominateur), statut de sortie
  (`présent` / `absent` / `indéterminé` / `hors_périmètre_midi`), champs de
  preuve (spans, effectifs, médianes). Un trait cite ses concepts de cours
  sources (`path` + `heading` exacts, comme `concepts.json`).
- **Rendu humain (L2)** : phrase française produite depuis le trait seul, via
  le lexique opposable (familles r59 étendues) et des gabarits à slots chiffrés
  (valeur, unité, span temporel, effectif). Aucune phrase L2 ne contient une
  information absente du trait (§3.4) ; les propriétés audio-requises sont
  rendues comme limites nommées, jamais comme observations MIDI.

---

## 2. Chantier 101 — Genres et sous-genres des chansons pop via MusicBrainz

### 2.1 Objectif et non-objectifs

Objectif : pour chaque identité du catalogue pop (1 331 chansons), produire
une **couche d'annotation sourcée par MusicBrainz** — appariement
reproductible, tags bruts conservés, correspondance vers la taxonomie AnaMu
v1.0.0 quand elle est justifiée — qui s'ajoute aux couches existantes (étiquette
source du catalogue, règles r57, assistant r57) **sans les écraser**. Les
désaccords entre sources sont conservés et comptés, jamais résolus en silence.

Non-objectifs : ne pas « finir » le chantier 57 (le contrôle humain signé reste
un livrable séparé) ; ne pas détecter le genre depuis le MIDI (le genre est une
métadonnée externe, §2.6) ; ne pas remplacer la taxonomie AnaMu par le
vocabulaire MusicBrainz ; ne pas étendre le catalogue au-delà des 1 331
identités committées.

### 2.2 Périmètre borné et ordre d'exécution

| Étape | Tâche | Périmètre | Sortie |
|---|---|---|---|
| 101.1 | Normalisation des clés de recherche (titre, artiste, variantes `feat.`, accents, versions `Taylor's Version` et équivalents de `manifest.json`) et génération des requêtes candidat | 1 331 identités du catalogue committé, lecture seule | `corpus/pop/genre/musicbrainz-requetes.json` (une ligne par identité : clé normalisée, requêtes émises, jamais de résultat) |
| 101.2 | **Pilote** : appariement complet sur le lot de 100 (même sélection que `lot100/selection.json`) | 100 chansons | annotations pilote + mesure temps/taux/refus (§2.5) ; **go/no-go écrit** avant extension |
| 101.3 | Appariement du catalogue entier, séquentiel, reprenable et idempotent (cache privé, §2.4) | 1 331 identités | annotations brutes par identité |
| 101.4 | Résolution taxonomique : correspondance tags MusicBrainz → taxonomie AnaMu v1.0.0, table de décision publiée avant application | 1 331 | `corpus/pop/genre/musicbrainz-annotations.json` (couche autonome, §2.5) |
| 101.5 | Confrontation inter-sources : accord/désaccord avec l'étiquette source, les règles r57 et l'assistant r57, ventilés | 1 331 | `corpus/pop/genre/musicbrainz-rapport.md` |
| 101.6 | Rejeu de contrôle : reconstruction des annotations depuis le seul cache privé, sans réseau ; échantillon relu à l'œil (tous les appariements `exact` dont titre/artiste diffère de la clé, + tirage reproductible de 30 `probable`) | pilote + échantillon | preuves de rejeu consignées dans le rapport |

Durée réseau à anticiper dès le pilote : l'API MusicBrainz impose au plus
1 requête/seconde ; 1 331 à ~3 000 requêtes représentent donc 20 à 50 minutes
séquentielles. C'est un budget de collecte, pas d'exécution musicale : les
plafonds RAM/CPU du §0.4 s'appliquent au processus local (il reste trivial),
mais le run est séquentiel, borné, avec journal de progression et reprise sur
cache — jamais de parallélisme de requêtes.

### 2.3 Stratégie d'appariement (décidée avant le pilote)

Pour chaque identité, au plus trois stratégies dans cet ordre, arrêt dès
succès non ambigu :

1. **ISRC** : si l'entrée catalogue porte un ISRC (champ présent dans les
   shards `entries/`), recherche directe par ISRC. Un seul recording renvoyé =
   candidat `exact_isrc`. Plusieurs recordings (versions d'album différentes)
   = candidat à départager par titre/artiste, sinon `ambigu`.
2. **Titre + artiste** : recherche `recording` sur titre normalisé + crédit
   artiste normalisé. Candidats classés par concordance : titre exact
   normalisé, artiste exact normalisé, durée MusicBrainz vs durée MIDI
   *avec tolérance large et motif* (le MIDI tiers n'est pas l'enregistrement :
   sa durée peut différer ; la durée n'est **jamais** un critère éliminatoire
   seul, seulement un indice de départage publié).
3. **Aucun candidat crédible** : statut `aucun_appariement`, jamais de
   « meilleur effort » forcé sur un homonyme.

Statuts fermés d'appariement (partition des 1 331, somme vérifiée) :

- `exact_isrc` / `exact_unique` : un seul candidat, titre et artiste concordent ;
- `probable` : un candidat nettement devant les autres, avec le motif du
  départage écrit (durée, release, crédit featuring) ;
- `ambigu` : plusieurs candidats non départageables (covers, versions) —
  liste des MBID candidats conservée, aucun genre attribué ;
- `aucun_appariement` : aucune stratégie n'a produit de candidat crédible ;
- `refus_technique` : erreur réseau/API après réessais bornés (§2.4) ;
- `identite_invalide` : identité catalogue déjà en échec nommé au manifeste
  (les 22 échecs connus restent des refus, ils ne sont jamais « réparés » par
  le 101).

### 2.4 Accès MusicBrainz : contrat d'appel

- Point d'accès : API web MusicBrainz (`/ws/2/recording`, recherche par
  ISRC/titre/artiste ; format JSON). Données MusicBrainz sous licence CC0 ;
  conserver pour chaque réponse : MBID du recording, MBID(s) d'artiste(s),
  tags (avec leur niveau : recording), champs genre éventuels des artistes et
  releases associés, date de consultation.
- **User-Agent explicite obligatoire** (nom d'application + contact), aucun
  appel anonyme générique ; pas de clé, pas de secret, pas de compte personnel.
- Cadence ≤ 1 requête/seconde, séquentiel, timeout borné par requête,
  réessais bornés (au plus 3, backoff croissant) sur 429/503/5xx uniquement ;
  tout autre échec → `refus_technique` nommé avec le motif HTTP consigné.
- **Cache privé unique** des réponses brutes dans l'emplacement canonique du
  corpus (`~/projects/anamu-data/pop/cache/musicbrainz/`, dans la continuité
  du cache r55, hors dépôt), clé = MBID ou requête hachée. Reprise idempotente :
  une identité déjà en cache n'est jamais re-demandée. Le rejeu (101.6) se fait
  sur ce cache, sans réseau, et doit reproduire les annotations à l'identique.
- Aucun appel ne part pendant une analyse musicale lourde du même chantier
  (un seul processus « lourd » à la fois, §0.4).

### 2.5 Sorties du dépôt et schéma d'annotation

Schéma de la couche (un enregistrement par identité, champs fermés) :

```json
{
  "chanson_id": "badguy-f3b86f48cc7b",
  "statut_appariement": "exact_unique",
  "musicbrainz": {
    "recording_mbid": "…",
    "artist_mbids": ["…"],
    "tags_recording": [{"tag": "pop", "votes": 3}],
    "genres_artiste": ["…"],
    "isrc": ["…"],
    "requete": "titre+artiste normalisés",
    "consulte_le": "2026-12-22"
  },
  "anaMu_taxonomie_v1": {
    "genre": "pop | rock | … | inconnu_motif",
    "sous_genre": "… | inconnu_motif",
    "confiance": 0.0,
    "motif": "accord tags | tag plus étroit que la taxonomie | sans équivalent | ambigu | aucun appariement"
  },
  "provenance": ["manifest.json#<champ exact>", "genre-taxonomie.json v1.0.0"]
}
```

Règles de résolution (table de décision publiée en 101.4 *avant* application
au catalogue, relue sur le pilote) :

- Les **tags bruts priment dans la conservation** : même résolu, le tag
  MusicBrainz d'origine reste dans l'annotation ; la résolution ne remplace
  jamais la donnée source.
- Correspondance admise seulement si le tag couvre le sous-genre AnaMu sans
  le dépasser ni le spécialiser à tort (table explicite tag → genre/sous-genre
  AnaMu, avec mentions `plus_large` / `plus_étroit` / `sans_équivalent`). Un
  tag sans équivalent donne `inconnu_motif = musicbrainz_sans_equivalent_taxonomie`
  avec le tag conservé — pas d'invention de sous-genre.
- Les champs genre au niveau artiste ou release ne servent que d'**indice
  secondaire** consigné séparément ; ils ne produisent jamais à eux seuls une
  résolution `genre` (un artiste multi-genres ne colore pas chaque chanson).
- Confiance bornée et motivée par le statut d'appariement (`exact_isrc` >
  `exact_unique` > `probable` > tout le reste), jamais un chiffre inventé au
  cas par cas. `ambigu`, `aucun_appariement`, `refus_technique` ⇒ aucun genre
  AnaMu, motif fermé.
- La couche MusicBrainz est **additive** : `annotations-regles.json` et
  `annotations-assistant.json` (r57) restent inchangés ; la confrontation
  (101.5) publie pour chaque paire de sources : accords, désaccords motivés
  (qui cite quelle source), non-comparables (un des deux côtés inconnu).
  Totaux : chacune des 1 331 identités apparaît exactement une fois.

### 2.6 Garde-fou anti-circularité (lien avec le 102)

Le genre MusicBrainz est une **métadonnée externe catégorielle**, exactement
comme le tempo écrit au MIDI est une métadonnée du fichier. Dans le 102 :

- il peut servir de **filtre et de contexte** (« parmi les chansons étiquetées
  rock par MusicBrainz, quelle distribution du trait X ? », avec dénominateur) ;
- il ne peut **jamais** être une preuve d'un trait musical, ni être déduit des
  traits puis réinjecté comme étiquette (« détecté rock » est interdit comme
  sortie du moteur d'analyse MIDI ;
  la reconnaissance de style probabiliste, si elle est un jour construite,
  sera un chantier séparé avec profils validés et refus nommé, dans la lignée
  du classifieur borné du chantier 52 — pas un effet de bord du 101) ;
- toute statistique « par genre » publie la source du genre, le statut
  d'appariement et l'effectif réel (règle r59 déjà en vigueur : aucune ligne
  principale sous 3 chansons, seuils publiés dans chaque réponse).

### 2.7 Critères d'acceptation du 101

1. Partition fermée des 1 331 identités (statuts §2.3, somme vérifiée), dont
   les 22 invalides déjà nommées au manifeste comptées en `identite_invalide`.
2. Pilote de 100 livré et mesuré avant extension (taux par statut, temps de
   collecte réel, nombre de requêtes) ; décision go/no-go écrite sur ces
   mesures, pas sur une espérance.
3. Aucune annotation sans provenance complète (MBID + requête + date, ou motif
   fermé) ; aucun genre résolu depuis un champ artiste seul ; aucun tag source
   perdu dans la résolution.
4. Confrontation inter-sources publiée (accords/désaccords/non-comparables
   entre MusicBrainz, étiquette source, règles r57, assistant r57).
5. Rejeu sans réseau depuis le cache privé : annotations reproduites à
   l'identique ; échantillon relu (101.6) sans appariement manifestement faux
   non corrigé — tout faux appariement découvert est corrigé dans les données
   **et** consigné comme contre-exemple publié.
6. Zéro fichier tiers, zéro secret, zéro appel parallèle au dépôt ; caches
   privés hors dépôt, journal de collecte borné et purgé de ses temporaires.

Risques principaux et parades : tags MusicBrainz clairsemés ou populaires mais
non musicaux (→ conservation brute + `sans_équivalent`) ; homonymes et covers
(→ `ambigu` assumé, MBID candidats listés) ; biais de couverture MusicBrainz
plus dense sur les titres célèbres (→ taux publiés par tranche de classement
Billboard du catalogue, jamais moyennés en un seul pourcentage) ; dérive de
l'API (→ cache + rejeu, MBID stables).

---

## 3. Chantier 102 — Le langage : concepts académiques → traits détectables → analyse humaine

### 3.1 Objectif reformulé

Construire, **par-dessus le moteur et les registres existants**, un langage
déclaratif en trois couches (§1) tel que :

- chaque concept académique attesté reçoit une définition L1 (trait) ou une
  décision nommée (§3.7) ;
- ajouter un concept coûte une **donnée** (une entrée de registre), pas un
  module Python ;
- depuis les traits d'une chanson, le moteur produit une analyse en langage
  humain comparable en structure aux analyses LLM de référence — mais où
  **chaque affirmation est reliée à sa preuve** (span, effectifs, source de
  cours) ou explicitement marquée comme limite.

Le 102 ne produit pas de musique (la consommation compositionnelle des traits
est un chantier ultérieur qui citera les identifiants L1), ne requiert aucun
LLM à l'exécution (les analyses LLM existantes sont une référence de
comparaison figée, pas une entrée du pipeline), et ne rallume ni le pipeline
prototype archivé ni les anciens modèles `Score`/MIR.

### 3.2 Inventaire de départ (fermé, à ne pas réinventer)

- **238 concepts** dans `analysis/knowledge/concepts.json`, chacun déjà
  structuré (`id`, `name`, `definition`, `question`, `requires`, `sources`
  avec `path`+`heading`, `limits`, `detectors`, `prerequisites`,
  `distinguish_from`). C'est la matière première du 102 : le langage L1
  **étend** ces entrées, il ne les réécrit pas.
- **221 concepts avec détecteur(s)** cité(s) ; 41 identifiants de détecteurs
  distincts, tous présents dans le dictionnaire `DETECTORS`
  (`detectors.py:2277`).
- **17 concepts sans détecteur** (décision nommée requise dès la phase A,
  §3.7) : `harmony.function`, `harmony.cadence`, `motif.thematic_identity`,
  `rhythm.accent_grouping`, `rhythm.microtiming`, `orchestration.local_roles`,
  `orchestration.register`, `sound.masking`, `form.phrase_hierarchy`,
  `form.adaptive_transition`, `vocal.text_alignment`, `style.grille_blues_12_mesures`,
  `style.walking_bass_ligne`, `style.compings_accords_courts`,
  `style.riff_rock_basse_pontee`, `style.swing_percu`, `style.pop_sans_temoin`.
  Plusieurs ont reçu des mécanismes ad hoc dans les chantiers 50–53 (patterns
  de genres) : le 102 les reprend comme **candidats de traits L1** avec leur
  preuve et leurs limites déjà consignées, pas comme acquis silencieux.
- Hors périmètre MIDI symbolique déjà tranché : spectral/électroacoustique et
  microtonalité native restent hors du langage v1 (décisions r52/r53
  conservées telles quelles).

### 3.3 Spécification du langage v0 (phase A, avant tout encodage massif)

Livrable : un schéma versionné (JSON Schema committé, par ex.
`analysis/knowledge/language/schema.json`) décrivant une **définition de trait**
L1 et une **primitive** L0. Contenu minimal d'une définition de trait :

```json
{
  "trait_id": "rythme.backbeat_caisse_claire",
  "concept_refs": ["rhythm. …"],
  "nom_fr": "backbeat de caisse claire sur les temps 2 et 4",
  "question": "La caisse claire marque-t-elle les temps 2 et 4 de façon systématique ?",
  "requires": ["midi"],
  "portee": {"piste": "déclarée_batterie_ou_canal9", "fenetre": "section, mesure"},
  "operateur": [],
  "quantification": {"metrique": "ratio_mesures_avec_backbeat", "denominateur": "mesures_avec_batterie"},
  "seuil": {"type": "absolu", "valeur": 0.8, "justification": "…"},
  "statuts": ["présent", "absent", "indéterminé", "hors_périmètre_midi"],
  "preuve": {"spans_ticks": true, "effectifs": true, "exemple_temoin": "…"},
  "rendu_fr": {"gabarit": "…", "slots": ["ratio", "mesures", "span"]},
  "limites": ["…"],
  "sources": [{"path": "docs/courses/berklee-online/OMPRD-386.md", "heading": "Apprentissage A — quantification n'est pas microtiming : quatre traitements distincts"}]
}
```

Règles du langage v0 :

1. **Opérateurs fermés d'abord.** L'inventaire des opérateurs se fait à partir
   des 41 détecteurs existants et des projections v2 (compte, ratio, médiane,
   min/max, présence/absence, répétition d'un motif de spans, variation entre
   sections…). Un nouvel opérateur Python n'est admis que s'il sert **au moins
   trois traits** de la verticale et si son impossibilité en composition
   d'opérateurs existants est démontrée sur un contre-exemple écrit. Règle des
   trois, journalisée par opérateur ajouté.
2. **Piste ≠ voix, programme ≠ instrument.** Les sélecteurs de portée citent
   toujours le statut de l'identification (`piste déclarée`, `canal 9`,
   `programme GM déclaré`, `paroles alignées présentes`). Toute règle qui
   présuppose une voix chantée identifiée marque le trait `indéterminé` sur
   les chansons où l'identification n'est pas établie (limite déjà active
   dans les projections v2).
3. **Seuils tracés.** Chaque seuil est soit absolu et sourcé (cours ou
   convention du registre), soit relatif au lot et publié avec sa distribution
   (médiane du lot de 100, quartiles). Un seuil ajusté après observation d'un
   échec est consigné avec la date et le motif ; la version du trait qui a
   servi à la mesure est citée dans le rapport.
4. **Statuts honnêtes.** `indéterminé` (données insuffisantes) et
   `hors_périmètre_midi` (phénomène audio/contextuel) sont des sorties de
   première classe, comptées dans les bilans. Un trait qui ne peut pas
   conclure sur une chanson le dit, il ne devine pas.
5. **Double publication des temps.** Chaque span est publié en ticks **et** en
   secondes, avec la règle de conversion (tempo écrit au fichier, carte de
   tempo si présente, sinon `non_porté` nommé). Les horodatages des analyses
   LLM de référence sont en secondes de rendu audio : la comparaison (§3.5)
   convertit dans un sens explicite, jamais en supposant une correspondance
   tick↔seconde.

### 3.4 Phase A — verticale bornée (premier livrable du 102)

**Sélection des concepts.** Vingt-quatre concepts, choisis pour couvrir les
trois couches et les six familles du prompt de référence (identification,
structure, mélodie, harmonie, rythme, texture), avec détecteur existant et
témoins dans le lot de 100 ou les corpus pédagogiques. Proposition de départ
(à figer par écrit avant encodage, écarts motivés) :

- *Identification/meta (3)* : tempo écrit au fichier (bpm, unité, source),
  métrique(s) écrite(s) et changements de signature, durée et densité globale.
- *Rythme/métrique (4)* : backbeat batterie, subdivisions présentes par
  section, syncopes mesurées (attaques hors temps forts), silences écrits par
  partie déclarée.
- *Hauteur/harmonie (5)* : classes de hauteur par fenêtre (sonorité candidate),
  basse déclarée (hauteurs, continuité/pédale mesurées), répétition d'une
  grille mesurée (accords par mesure, sans fonction affirmée), notes étrangères
  préparées-résolues dans la piste mélodique déclarée, ambitus et tessiture
  par piste déclarée.
- *Mélodie/motif (4)* : motif répété à l'identique (spans), transposition du
  motif, contour (recto-tono, sauts) par fenêtre, culminant localisé.
- *Forme/répétition (3)* : sections par répétition mesurée de spans (jamais
  nommées couplet/refrain comme vérité — répétitions mesurées d'abord,
  équivalences nommées ensuite avec leur statut), entrée/sortie de couches
  par section (densité, pistes actives), climax mesuré (densité × registre).
- *Texture/voix (5)* : effectif de pistes actives par fenêtre, doublages
  (même hauteur, pistes distinctes), rôle de batterie par fenêtre (kick
  systématique ou non), vélocités différenciées par piste déclarée (jamais
  uniformes présentées comme expressivité), présence de paroles alignées et
  alignement syllabique quand il existe.

Pour chaque concept : soit une définition L1 encodée (§3.3) consommant les
détecteurs existants, soit une décision `déclaré_sans_opérateur` motivée.
Aucun des 24 ne peut rester sans ligne au bilan de phase.

**Protocole de comparaison à la référence LLM (le cœur de la preuve).**

1. *Triage des affirmations.* Sur 5 chansons de la sélection de référence
   choisies pour leur diversité (1 piste / 18 pistes, 347 / 4 743 notes,
   d'après `manifest.json`), extraire les affirmations de contenu des analyses
   `.md` (hors formules de politesse du prompt) et les classer, une par une :
   `soutenue_midi` (vérifiable dans le MIDI : span + valeur),
   `audio_seulement` (timbre, réverbération, compression, panoramique…),
   `connaissance_externe` (la chanson originale « par ailleurs »),
   `invérifiable_ou_fausse` (avec le span MIDI qui contredit ou l'absence de
   span). Comptages publiés par chanson et au total ; exemples cités des deux
   côtés de chaque classe. Ce triage est un livrable à part entière
   (`corpus/pop/llm-analysis/triage-affirmations.md` ou équivalent daté).
2. *Génération.* Produire pour les mêmes 5 chansons une analyse humaine L2
   depuis le seul MIDI, via les 24 traits encodés : même découpage en sections
   que le prompt de référence (10 rubriques), mais chaque rubrique ne contient
   que des affirmations issues des traits, avec preuves ; les rubriques
   audio-requises (orchestration fine, dynamique perçue) sont rendues comme
   limites nommées pointant le triage.
3. *Notation.* Pour chaque analyse générée : précision = affirmations
   soutenues / affirmations émises (toute affirmation non soutenue est un
   échec nommé et listé) ; rappel borné = concepts de la référence classés
   `soutenue_midi` et couverts par les 24 traits / total des `soutenue_midi`.
   Cibles du pilote, **publiées avant le run** : précision ≥ 0,95 sur les
   affirmations émises (le langage ne doit presque jamais affirmer faux) ;
   rappel rapporté sans cible de blocage (il mesure la couverture des 24, pas
   une qualité). Si la précision échoue sur une famille de traits, cette
   famille est déclassée en `déclaré` avec le contre-exemple, pas
   « réparée » en silence.
4. *Relecture.* Les 5 analyses générées sont relues section par section contre
   les spans MIDI committés (rejeu depuis les projections/traits conservés,
   rapports complets purgés selon le budget §0.4). L'écoute humaine des WAV
   reste le verdict séparé déjà exigé par les chantiers antérieurs : le 102-A
   ne la remplace pas et ne promeut rien « à l'écoute ».

**Sorties de phase A** : schéma v0 + registre des primitives ; définitions des
24 traits (données, pas modules) ; adaptation minimale des consommateurs
existants (`analyse-piece`/`expand-traits` exposent les traits L1 en plus des
traits actuels, sans casser les rapports historiques — compatibilité
`complete_piece_analysis=False` conservée) ; triage des affirmations ;
5 analyses générées + notation ; bilan de phase avec go/no-go pour l'extension.

### 3.5 Phase B — extension fermée aux 238 concepts

Seulement après un bilan de phase A accepté. Pour chacun des 238 concepts de
`concepts.json`, exactement une décision nommée :

- `encode_langage` : définition L1 complète (§3.3), consommée par le moteur,
  preuve d'exécution citée (chanson, span, version du trait) ;
- `declare_sans_operateur` : concept attesté, pas encore d'opérateur fidèle —
  les 17 sans détecteur y figurent par défaut sauf promotion justifiée par la
  phase A ;
- `audio_requis` / `contextuel_requis` : phénomène réel mais non observable au
  MIDI symbolique (timbre, swing perçu, jouabilité, sens culturel) — rendu L2
  = limite nommée, jamais affirmation ;
- `fusionne` : redondant avec un concept déjà encodé, identifiant de fusion
  explicite (les homonymes de titre ne fusionnent jamais à eux seuls, règle
  existante du registre).

La somme des quatre classes vaut 238, vérifiée par script de contrôle du
registre (pas de re-création d'un « tableau de bord » : le contrôle est un
artefact de validation rejouable, comme les garde-fous des chantiers
précédents). L'extension du lexique L2 suit la même discipline : les familles
r59 aujourd'hui vides (hauteur/harmonie, batterie, basse, voix) sont remplies
depuis les traits encodés, chaque couple `(kind, détecteur)` ajouté est relu
contre le code du détecteur et contre un span réel. Objectif mesurable :
zéro concept `encode_langage` sans entrée de lexique, et zéro phrase du
lexique sans trait qui l'alimente.

### 3.6 Usage « par genre » et articulation au 101

Une fois les phases A/B branchées, les questions de mémoire empirique déjà
visées au §20–21 du `goal.md` deviennent répondables sur le lot de 100 puis le
corpus entier : distribution d'un trait par genre (source MusicBrainz 101,
étiquette source, ou r57 — source toujours citée), lift avec dénominateurs,
effectifs, chansons les plus proches d'un faisceau de traits, citations
(titre, artiste, sha256, span). Règles déjà en vigueur maintenues : aucune
ligne principale sous 3 chansons, seuils publiés dans la réponse, répétitions
mesurées jamais rebaptisées couplet/refrain sans statut d'équivalence explicite.

### 3.7 Critères d'acceptation du 102

Phase A :

1. Schéma v0 committé et validateurs des définitions rejouables ; les 24 traits
   sont des données relues par le schéma, aucun nouveau module « par concept »
   (tout nouvel opérateur respecte la règle des trois, §3.3).
2. Triage des affirmations des 5 chansons publié (4 classes, comptages,
   exemples des deux côtés), avant ou avec la génération — pas après coup.
3. Précision mesurée ≥ cible publiée avant le run ; tout échec listé avec le
   trait fautif déclassé ou corrigé avec versionnage, jamais effacé.
4. Analyses générées relues span par span ; zéro affirmation audio-only
   présentée comme observation MIDI ; zéro genre « détecté » (§2.6).

Phase B :

5. Partition fermée des 238 concepts (quatre classes, somme vérifiée par le
   contrôle rejouable) ; zéro concept sans ligne, zéro ligne sans preuve ou
   sans motif fermé.
6. Lexique L2 fermé sur l'inventaire des traits encodés (complément du
   `compte_total_couples_exposes` de r59), chaque couple relu contre le code.
7. Une question canonique par genre disponible au pilote (101.2) répondue de
   bout en bout depuis les seuls artefacts committés + cache privé, avec
   dénominateurs et sources de genre citées.
8. Budgets §0.4 tenus sur tout run publié (temps/taille/RAM/CPU mesurés,
   un run lourd à la fois, temporaires purgés) ; tout dépassement consigné
   comme échec du run concerné.

### 3.8 Non-objectifs et risques du 102

Non-objectifs : composition automatique depuis les traits (chantier ultérieur,
interface = identifiants L1 seulement) ; reconnaissance de style/genres
depuis le MIDI (§2.6) ; réanalyse « complète » revendiquée au-delà des traits
effectivement produits ; toute promotion « à l'écoute » sans verdict humain
consigné ; nouveau collecteur de corpus (les 1 331 et le lot de 100 suffisent).

Risques et parades :

- *Le langage devient une DSL ad hoc qui recopie les détecteurs* → règle des
  trois (§3.3), schéma minimal, définitions en données relues contre les
  spans ; les détecteurs restent des fournisseurs de primitives, jamais des
  définitions de traits déguisées.
- *Imiter la prose LLM = imiter ses hallucinations* → triage préalable
  (§3.4), précision avant rappel, rubriques audio rendues comme limites.
- *Seuils ajustés pour faire passer les exemples* → seuils publiés avant le
  run, versionnage des traits, contre-exemples conservés.
- *« Entièreté des concepts » comprise comme blocage* → phase A bornée et
  mesurable d'abord ; la complétude de phase B est une partition de décisions,
  pas une promesse que tout concept deviendra un trait exécuté.
- *Double langage avec le vocabulaire de composition (r47–r49)* → les traits
  L1 sont la couche commune ; le vocabulaire de composition, s'il est
  reconnecté plus tard, consommera les mêmes identifiants — le 102 ne le
  modifie pas.

---

## 4. Ordre de lancement recommandé

1. Merger le figeage (`c6a53469`) sur `main` selon la procédure habituelle
   (vérifications, aucune modification de la CI documentaire).
2. Lancer **101.1 → 101.2** (pilote MusicBrainz sur le lot de 100) et, en
   parallèle non bloquant, la **spécification v0 + sélection des 24** (§3.3–3.4).
   Aucune analyse lourde pendant la collecte réseau du pilote.
3. Triage des affirmations (§3.4.1) : il ne dépend ni du 101 ni de l'encodage,
   et il calibre honnêtement ce que « ce genre de langage » peut et ne peut
   pas vouloir dire depuis un MIDI.
4. Encodage des 24 traits, génération et notation des 5 analyses (§3.4.2–4).
   Bilan go/no-go écrit.
5. Seulement ensuite : 101.3–101.6 (catalogue entier) et 102 phase B, dans
   l'ordre des mesures publiées par les pilotes — jamais par extrapolation.

Chaque étape se termine par un rapport d'exécution daté (commande exacte,
entrée, commit, temps/taille mesurés, limites), conservé dans le dépôt avec
les artefacts bornés seuls ; les rapports complets et caches restent dans les
emplacements privés et sont purgés selon les budgets existants. Le suivi de
ces deux chantiers se fait dans leurs rapports, pas dans un nouveau tableau de
bord général : les anciens suivis sont archivés (§0.1) et leçons tirées —
beaucoup de production, peu de consolidation — ne se répètent pas en créant un
registre de suivi supplémentaire.
