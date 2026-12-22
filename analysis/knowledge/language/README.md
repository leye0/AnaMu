# Langage v0 — concepts → traits → humain (chantier 102, phase A)

Spécification v0 du langage en trois couches décrit au §3.3 de
[`new_chantiers.md`](../../../new_chantiers.md) (sections 1, 3.2, 3.3).
Ce dossier ne contient que de la **spécification** (données), aucun code :
le moteur d'analyse n'est ni modifié ni exécuté ici.

| Fichier | Rôle |
|---|---|
| `schema.json` | JSON Schema (draft 2020-12) : primitive L0, définition de trait L1, résultat de trait par chanson, registre d'opérateurs v0 |
| `README.md` | ce document : couches, invariants, correspondances, vocabulaire d'opérateurs, hors-périmètre de la phase A |
| `exemples/primitive-tempo-ecrit.exemple.json` | primitive L0 « tempo écrit au fichier », validée |
| `exemples/trait-backbeat.exemple.json` | trait L1 `rythme.backbeat_caisse_claire` (§3.3), validé |
| `exemples/resultat-backbeat-present.exemple.json` | résultat L1/L2 `present` avec spans, validé |

Un document racine validé par `schema.json` est exactement l'un des quatre
types (`type_document` : `primitive`, `trait`, `resultat_trait`,
`registre_operateurs`). Les exemples se valident aussi contre leur
sous-schéma (`#/$defs/primitive`, `#/$defs/trait`, `#/$defs/resultat_trait`).

## 1. Les trois couches

### L0 — primitives

Fait directement lu dans une entrée, avec unité et source : événement MIDI
(hauteur, tick, vélocité, piste/canal **déclarés**, programme GM **déclaré**),
signature de métrique et événement tempo **tels qu'écrits au fichier**, durée
en ticks et en secondes (avec la règle de conversion), paroles alignées
présentes/absentes, métadonnée de genre sourcée (source, identifiant, date).
Une primitive ne porte jamais d'interprétation (« voix », « refrain »,
« swing perçu »).

Dans le schéma, une primitive porte : `primitive_id`, `nom_fr`, `description`,
`unite` (vocabulaire clos v0 : `bpm_declare`, `ticks`, `secondes`,
`mesures`, `attaques_par_noire`, `velocite_0_127`, `touche_midi_declaree`,
`microsecondes_par_noire_declares`, `ratio`, `sans_dimension`,
`nombre_evenements`), `source_calcule` (support : `midi_fichier`,
`meta_fichier`, `audio`, `texte_aligne`), `preuve` (spans ticks toujours,
spans secondes seulement avec `conversion.regle` nommée, pistes déclarées avec
statut d'identification, effectifs), `limites` (non vide), `version`, et
`concept_refs` le cas échéant.

Invariants L0 encodés ou documentés :

- **piste ≠ voix** : tout sélecteur cite son statut d'identification
  (`piste_declaree`, `canal_9`, `programme_gm_declare`,
  `paroles_alignees_presentes`, `non_identifie`) ;
- **programme GM = déclaré non prouvé** : un programme GM est une écriture du
  fichier, jamais la preuve d'un instrument réel ;
- **tempo/métrique = écrits au fichier** sauf champ explicite de mesure : une
  primitive `bpm_declare` doit énoncer « écrit » dans sa description (le
  schéma l'exige), et ses limites rappellent qu'elle ne prouve ni vitesse
  d'exécution ni tempo perçu.

### L1 — traits

Propriété définie **déclarativement** sur les primitives : sélecteur de portée
(piste déclarée avec statut, fenêtre mesure/section/morceau, double publication
ticks+secondes toujours), opérateur par identifiant dans le vocabulaire fermé
v0 (aucun code libre), quantification explicite (métrique, numérateur,
dénominateur), seuil tracé, statuts fermés, preuve (spans, effectifs,
médianes), `rendu_fr` (lien au lexique + gabarit + slots typés), limites non
vides, sources de cours path+heading (au moins une), version du trait.

### L2 — rendu humain

Phrase française produite **depuis le seul trait** (ou le seul résultat),
via le lexique opposable et des gabarits à slots chiffrés. Aucune phrase L2 ne
contient une information absente du trait ou du résultat ; les propriétés
audio-requises sont rendues comme limites nommées, jamais comme observations
MIDI. Le `rendu_fr` d'un trait lie donc : un fichier du lexique r59
(`lexique_ref`), le couple historique `(kind, détecteur)` quand il existe, un
`gabarit` (unités humaines, code technique en citation finale seulement comme
dans `formulation_type` du lexique) et des `slots` typés
(`nombre`, `unite`, `effectif`, `denominateur`, `span_ticks`, `span_secondes`,
`texte`).

## 2. Invariants (§3.3, règles 1 à 5)

1. **Opérateurs fermés d'abord.** Douze opérateurs v0 (§4), dérivés des 41
   détecteurs et des projections v2. Pas de code libre dans un trait.
2. **Piste ≠ voix, programme ≠ instrument.** Voir L0 ci-dessus ; une règle qui
   présuppose une voix chantée identifiée rend `indetermine` quand
   l'identification n'est pas établie.
3. **Seuils tracés et versionnés.** `seuil.type` ∈ {`absolu`,
   `relatif_lot`, `aucune_conclusion`} ; `justification` obligatoire dans les
   trois cas (le schéma l'exige), `valeur` obligatoire sauf
   `aucune_conclusion`, `distribution_lot` obligatoire pour `relatif_lot`.
   Absolu = sourcé (cours ou convention du registre) ; relatif = publié avec
   sa distribution du lot. Un seuil ajusté après observation est consigné
   avec date (`date_version`) et motif ; la version du trait qui a servi à la
   mesure est citée dans le résultat (`version` du résultat).
4. **Statuts honnêtes.** Sous-ensemble fermé par trait :
   `present`, `absent`, `indetermine`, `hors_perimetre_midi`.
   `indetermine` (données insuffisantes) et `hors_perimetre_midi`
   (phénomène audio/contextuel) sont des sorties de première classe, comptées
   dans les bilans. Le résultat impose un `motif` fermé pour ces deux statuts,
   et `valeur` + `effectifs` pour `present`/`absent`.
5. **Double publication des temps.** Chaque span est publié en ticks **et** en
   secondes, avec `conversion.regle` ∈ {`tempo_ecrit_fichier`,
   `carte_tempo_fichier`, `non_porte`}. Des spans en secondes sans règle
   nommée sont refusés par le schéma. Les horodatages des analyses LLM de
   référence sont en secondes de rendu audio : toute comparaison convertit
   dans un sens explicite, jamais en supposant une correspondance tick↔seconde.

**Genre = métadonnée externe, jamais un trait** (§2.6 de `new_chantiers.md`) :
le genre MusicBrainz (chantier 101), l'étiquette source du catalogue et les
annotations r57 sont des contextes/filtres sourcés avec dénominateur ; ils ne
sont jamais une preuve d'un trait musical, et « détecté rock » n'est pas une
sortie du langage.

### Règle des trois (gouvernance, pas schéma)

> Un nouvel opérateur Python n'est admis que s'il sert **au moins trois
> traits** de la verticale et si son impossibilité en composition
> d'opérateurs existants est démontrée sur un contre-exemple écrit. Règle
> journalisée par opérateur ajouté.

Cette règle est une **règle de gouvernance écrite ici** : elle ne peut pas
être encodée dans le schéma (un schéma ne sait pas « ≥ 3 traits utilisent cet
opérateur », et l'impossibilité de composition est un argument écrit). Le
registre d'opérateurs (`registre_operateurs`) reste la forme publiée de
l'inventaire ; tout ajout y est versionné avec son journal.

## 3. Vocabulaire fermé des opérateurs v0

Douze opérateurs, dérivés des détecteurs/projections existants. Pour chacun :
sémantique en une phrase, détecteur(s) source(s) concret(s) du dictionnaire
`DETECTORS` (`analysis/anamu_analysis/detectors.py`, 41 entrées), et kinds
typiques quand ils sont connus dans les projections v2 committées.

| `operateur_id` | Sémantique | Détecteur(s) source(s) |
|---|---|---|
| `presence` | Dit si au moins un fait du type visé existe dans la portée (0/1, sans taux). | `notated_timing` (`declared_timing`), `event_inventory` (`midi_inventory`), `percussion_context` |
| `compte` | Compte les occurrences d'un fait dans la portée (effectif brut, sans dénominateur obligatoire). | `event_inventory`, `velocity_commands` (`encoded_velocity_distribution`), `sustain_commands` (`literal_sustain_commands`) |
| `ratio` | Numérateur explicite sur dénominateur explicite dans la portée (le dénominateur est toujours nommé). | `rhythmic_context` (`backbeat_placement_context`, `rational_subdivision_context`), `percussion_context` |
| `mediane` | Valeur centrale d'une série mesurée dans la portée (bpm déclaré, vélocités par slot, attaques par noire). | `notated_timing` (tempo : `mediane_us_per_quarter`/`mediane_bpm` des projections v2), `rhythmic_context`, `velocity_commands` |
| `moyenne` | Moyenne arithmétique d'une série mesurée, toujours publiée avec l'effectif. | `rhythmic_context` (profils de densité), `pitch_collection_context` |
| `min_max` | Plus petite et plus grande valeur observées d'une série (étendue publiée avec les deux bornes). | `notated_timing` (`etendue_bpm` des projections v2), `pitch_collection_context` |
| `etendue` | Écart max−min d'une série mesurée, publié avec ses deux bornes et son effectif. | `notated_timing` (`etendue_us_per_quarter`), `pitch_collection_context` |
| `repetition_spans` | Dit quelles fenêtres se répètent à l'identique (spans publiés, jamais rebaptisés couplet/refrain). | `exact_recurrence` (`source_partition_recurrence`), `maximal_recurrence_context` (`source_partition_maximal_recurrence`, `source_partition_recurrence_scope`), `rhythmic_context` (`measure_period_recurrence`) |
| `variation_inter_fenetres` | Compare une métrique entre fenêtres/sections mesurées (contraste, changement, retour ; la fenêtre est une unité mesurée, jamais une forme nommée). | `rhythmic_context` (`layer_timing_change`, `layer_timing_return`, `hypermetric_section_contrast`, `attack_rate_contrast`, `agogic_context_contrast`), `pulse_context` (`layer_pulse_relation`) |
| `distribution_slots` | Répartit les attaques d'une fenêtre par slot (phase métrique écrite, touche, canal déclaré). | `percussion_context` (histogramme de touches canal 9 des projections v2), `rhythmic_context` (`multiscale_density_profile`, `two_measure_timeline`) |
| `coincidence_touches` | Compte les dates d'attaque communes ou distinctes entre couches/touches déclarées (coïncidence exacte de dates, pas de synchronie perçue). | `percussion_context` (`percussion.attack_layout`), `contrapuntal_context`, `rhythmic_context` (`partial_layer_correspondence`, `ordered_layer_lag`) |
| `classement_temporal` | Ordonne les fenêtres/événements mesurés par position (premier, culminant mesuré par densité×registre, retour). | `rhythmic_context` (`contextual_phase_change`, `reference_layer_gap`), `formal_context`, `clock_context` (`metric_clock_change`) |

Limites du vocabulaire v0, assumées :

- `mediane`, `moyenne`, `min_max`, `etendue` sont quatre opérateurs distincts
  parce que leurs lectures humaines diffèrent (`formulation_type` du lexique
  cite « médiane » des témoins r52 et les étendues des projections v2) ; les
  fusionner serait une perte de lecture, pas un gain de simplicité.
- `presence` et `compte` se distinguent par la question (existe-t-il ? /
  combien ?) ; un ratio `0/N` est un `ratio`, pas une `presence`.
- Aucun opérateur de **fonction** (`accord_tonal`, `cadence`, `genre`) n'est
  admis en v0 : ces questions sont des concepts sans détecteur fidèle
  (`harmony.function`, `harmony.cadence`…) et relèvent de la décision nommée
  de phase B, pas d'un opérateur inventé.

## 4. Correspondance avec `concepts.json` (extension, pas réécriture)

Le registre `analysis/knowledge/concepts.json` (238 concepts) **n'est pas
modifié** par ce chantier. Un trait L1 **référence** ses concepts sources par
`concept_refs` (ids existants, format validé par schéma :
`^[a-z][a-z0-9_]*(\.[a-z][a-z0-9_]*)+$`, vérifié contre les 238 ids le
22 décembre 2026) et recopie leur `question` ; ses `sources` reprennent la
forme `path`+`heading` du registre (citation exacte, au moins une) ; ses
`requires` utilisent le même vocabulaire fermé que le registre
(`midi`/`score`/`audio`/`context`/`lyrics`, relevé : 184/50/21/12/1
occurrences). Les champs existants du registre (`id`, `name`, `definition`,
`question`, `requires`, `sources`, `limits`, `detectors`, `prerequisites`,
`distinguish_from`) restent la source académique ; le trait ajoute la couche
exécutable (portée, opérateur, quantification, seuil, preuve, rendu, version)
sans réécrire l'entrée.

Le schéma ne vérifie **pas** que `concept_refs` existent dans le registre —
c'est le travail d'un contrôle de registre rejouable (phase A/B), comme les
garde-fous des chantiers précédents. Les deux exemples committés référencent
des ids vérifiés présents (`percussion.attack_layout`,
`rhythm.subdivision_alternatives`, `rhythm.interlayer_timing`,
`rhythm.notated_grid`, `notation.key_events`).

## 5. Correspondance avec le lexique r59 (couples kind/détecteur → `rendu_fr`)

Le lexique committé (`corpus/pop/lexique/schema.json`, inventaire fermé de
**44 couples** `(kind, détecteur)` : 42 traduits, 2 replis
`contextual_pulse_grid` et `floating_pulse_run`) n'est pas modifié. Le lien
L2 se fait ainsi :

- `rendu_fr.lexique_ref` ∈ {`inventaire.json`, `rythme-metrique.json`,
  `basse.json`, `hauteur-harmonie.json`, `a_creer_phase_b`} — le fichier qui
  porte (ou devra porter) le couple ;
- `rendu_fr.kind_detecteur` copie le couple historique quand il existe
  (identité technique, jamais renommé, comme l'exige le schéma du lexique) ;
- `gabarit` suit les règles de `formulation_type` : unités humaines
  (chansons k/N, bpm, secondes, mesures, attaques par noire), aucun
  pourcentage sans effectif, code technique en citation finale entre
  parenthèses ; les slots évitent les pourcentages nus (effectif +
  dénominateur séparés) ;
- une phrase au mode `repli_nom_technique` du lexique (géométrie sans
  équivalent audible direct) reste un repli nommé : le trait ne doit pas
  inventer une traduction fidèle là où le lexique a publié un repli.

Point de vigilance assumé pour le backbeat : le couple
`(backbeat_placement_context, rhythmic_context)` **n'existe pas** dans
l'inventaire fermé des 44 couples des projections v2 committées (vérifié le
22 décembre 2026). Le gabarit de l'exemple est donc marqué comme proposition
de définition, et ses limites disent explicitement qu'il faudra ajouter le
couple au lexique avant de le publier comme formulation r59. C'est le chemin
normal de la phase A (§3.5 : « chaque couple ajouté est relu contre le code
et contre un span réel »).

## 6. Correspondance avec les traits actuels (`analyse-piece`)

Format historique (ne change pas) : chaque observation produite par un
détecteur est un `finding` `{detector, detector_version, kind, claim_level,
concept_ids, span_ticks, observed, candidate_interpretations,
not_established}` (`detectors.py:130-136`), converti en `Trait` doctoral
(`traits.py:292`, schéma `anamu.doctoral-analysis/1|2`) avec disponibilités
explicites (`available`/`unknown`/`not_provided`/`not_applicable`), et les
projections v2 du lot100 en publient des comptes bornés par
`(kind, détecteur)`.

Le format de résultat L1 de ce schéma est **compatible par projection**,
sans casser l'existant :

| Résultat L1 (ce schéma) | Trait actuel (`analyse-piece` / projections v2) |
|---|---|
| `trait_id` + `version` | couple `(kind, detector)` + `detector_version` quand le détecteur existe ; sinon identifiant nouveau du langage, versionné indépendamment |
| `statut` (`present`/`absent`/`indetermine`/`hors_perimetre_midi`) | présence/absence du kind dans `observed` ; `indetermine` = observation présente mais non concluante ou borne non établie ; `hors_perimetre_midi` n'a pas d'équivalent actuel (nouveau, de première classe) |
| `valeur.nombre` + `unite`, `effectifs.numerateur/denominateur` | valeurs déjà dans `observed` des findings (médianes, ratios, comptes) ; les projections v2 publient des comptes, pas des ratios par chanson : la projection perd les effectifs fins, le résultat L1 les conserve |
| `spans.spans_ticks` | `span_ticks` du finding (identique) |
| `spans.spans_secondes` + `conversion` | nouveau : les findings actuels ne publient que des ticks ; la conversion par tempo écrit suit la règle des projections v2 (`duree_secondes_base: declare`, `bpm = 60000000 / microseconds_per_quarter`) |
| `pistes_declarees_concernees` | `track`/`channel` déclarés déjà dans `observed` (ex. `batterie_canal_9`, `patron_basse.partition_basse_selectionnee`) ; le statut d'identification est explicité en L1 |
| `motif` (fermé) | nouveau : les refus actuels des projections v2 sont des refus de run entiers (`refus_nommes`), pas des motifs par trait |
| `rendu_fr.phrase` | `formulation_type` du lexique r59 appliquée au couple (lookup pop) |

Conséquence pour la phase A : brancher le langage ne demande pas de casser
`analyse-piece`/`expand-traits` ni les rapports historiques
(`complete_piece_analysis=False` conservé) ; le moteur exposera les résultats
L1 **en plus** des traits actuels, en projetant les `observed` existants dans
`valeur`/`effectifs`/`spans` et en ajoutant les trois champs nouveaux
(secondes+conversion, motif, statut hors-périmètre explicite).

## 7. Ce que la phase A n'encode pas encore

- **Aucun des 24 traits de la verticale** (§3.4) n'est encodé ici : seul le
  format est spécifié, plus deux exemples (backbeat, tempo écrit) et un
  exemple de résultat illustré. Les 24 définitions seront des données relues
  par ce schéma, pas des modules.
- **Pas de registre committé des primitives ni des 24 traits** : le schéma
  accepte une forme `registre_operateurs`, mais la liste de référence des
  opérateurs v0 est le tableau du §3 ci-dessus ; un fichier de registre
  versionné viendra avec l'encodage.
- **Pas de validation d'existence** (`concept_refs` dans le registre,
  `detecteurs_source` dans `DETECTORS`, couples dans l'inventaire r59) : le
  schéma valide les formats ; le contrôle de registre rejouable reste à
  écrire (phase A/B) — il est arrivé que l'agent vérifie ces existences à la
  main pour les exemples, ce qui ne remplace pas le contrôle.
- **Pas d'exécution** : aucun consommateur des résultats n'est branché ;
  `analyse-piece`/`expand-traits` exposeront les résultats L1 plus tard.
- **Pas de génération L2 automatique** : le `gabarit` est une phrase-type à
  slots ; le remplissage depuis un résultat réel et la comparaison aux
  analyses LLM de référence (triage §3.4) sont des livrables ultérieurs.
- **Pas de trait genre** : le genre reste métadonnée externe (§2.6) ; les
  questions « par genre » consommeront ce format avec source et dénominateur
  cités, sans jamais produire « détecté rock ».
- **Versions v0 datées 2026-12-22** : tout seuil ajusté, tout opérateur
  ajouté et toute unité ajoutée exigeront une révision versionnée du schéma
  ou du registre, avec motif écrit.

## 8. Validation des exemples (22 décembre 2026)

Validation réelle exécutée hors ligne, script temporaire purgé en fin de
tâche (jamais committé), outil : `jsonschema 4.10.3` (Draft2020-12,
`/usr/bin/python3.12`, aucune installation). Méta-validation du schéma :
OK. Résultats :

- `exemples/primitive-tempo-ecrit.exemple.json` : **oui** (sous-schéma
  `#/$defs/primitive` et racine) ;
- `exemples/trait-backbeat.exemple.json` : **oui** (sous-schéma
  `#/$defs/trait` et racine) ;
- `exemples/resultat-backbeat-present.exemple.json` : **oui** (sous-schéma
  `#/$defs/resultat_trait` et racine).

Contre-exemples vérifiés refusés : résultat `indetermine` sans motif ;
résultat `absent` sans valeur/effectifs ; trait sans source ; trait sans
limites ; opérateur libre hors vocabulaire ; seuil absolu sans justification ;
statut hors vocabulaire fermé ; primitive `bpm_declare` sans « écrit » dans
sa description.
