# Chantier 13 — Substitutions tritoniques et notes-guides : bilan de consolidation

Consolidation du 20 décembre 2026, branche `chantier/13-substitutions-tritoniques-et-not`.
Aucune fonctionnalité nouvelle : inventaire et reverification du travail deja present.
L'historique global (H13, 60 %) n'est pas modifie par ce bilan.

## Livraisons existantes

### Noyau commun / composition — `analysis/anamu/harmony/guides.py` (H13 recupere)

- `guide_tones(root_pc, quality)` : couple tierce/septieme en classes de hauteur
  pour les qualites a septieme (`DOM7`, `MAJ7`, `MIN7`, `HALFDIM7`, `DIM7`) ;
  `None` pour les triades et les sixtes augmentees (exclues, relevent de `aug6.py`).
- `has_guide_tritone` / `tritone_pcs` : triton de guides (dominante a septieme, septieme diminuee).
- `resolve_guides(source, target_root_pc, target_quality)` : arrivées canoniques
  tierce -> fondamentale de la cible, septieme -> tierce de la cible ;
  mouvement classe (`inward`, `outward`, `parallel`, `oblique`, `static`).
- `guide_targets(source, tonic_pc, mode)` : trois destinations usuelles
  (tonique, degre 6, mediante) sans en promouvoir une seule.
- Le module est pur (classes de hauteur, qualites de `anamu.harmony.chords`) :
  aucune graphie ni contexte tonal n'y est tranche, par contrat declare en tete de fichier.

### Analyse — `analysis/anamu_analysis/tonal_context.py`

- `tritone_substitution(before, after, reference_pc=None)` : candidat structural
  (`tritone_substitution_candidate`) pour une septieme de dominante complete
  dont la fondamentale est a un demi-ton au-dessus de la cible, avec basse
  descendante d'un demi-ton, modes d'arrivee, classes de guides partagees avec
  la dominante ordinaire, et niveau de support (`bass_and_guide_resolution`
  si les lignes guide monte/descend sont presentes, sinon `bass_and_target_only`).
- `tonal_context_relations(frames)` : substitution, emprunt modal parallele et
  pivot diatonique, consommes par `detectors.tonal_context` et
  `notation_relations` (frames ecrites).
- Consommateurs par relation de fondamentale seule (pas de preuve de resolution
  des guides) : `harmonic_paths`, `dominant_paths`, `jazz_idioms`,
  `harmonic_overview`, `jazz_voicings`, `harmonic_hierarchy`.
- Notes-guides ecrites : `written_harmony_evidence` (chemins de guides, fonction
  de resolution declaree `not_established`) et `harmony_symbols` (hypothese de
  fondamentale sans fondamentale observee exigeant l'accord des deux guides).

### Executions documentees existantes

- `analysis/examples/tonal-context-execution.md` (30 novembre 2026) : HR-211
  `substitution-deux-notes-guides.mid`, Db7 -> C a 28800–30720, basse -1,
  classes de guides communes 5 et 11 ; la variante G7 ordinaire ne produit pas
  le candidat.
- `analysis/examples/jazz-voicings-execution.md` : memes arrivees HR-211,
  mouvements ascendant de la sensible et descendant de la septieme observes sur
  deux arrivees seulement.
- `analysis/examples/written-harmony-evidence-execution.md` (H27) : 59 preuves
  de notes-guides sur les six comparateurs pedagogiques, avec la limite posee
  par ce document (lectures candidates, pas 59 evenements independants).
- `analysis/examples/altered-dominant-execution.md` : HR-213, relation de
  fondamentale `tritone_substitute_root` vers do maj7, sans deduction de graphie
  ni de resolution des tensions.

## reverification effectuee pour cette consolidation

Executions locales bornees (aucune suite de tests du depot) :

1. `anamu.harmony.guides` : G7 donne les guides (11, 5), triton vrai ;
   Db7 donne le meme ensemble de classes {5, 11} — fait fondateur de la
   substitution. `resolve_guides(G7 -> do majeur)` donne (11 -> 0, 5 -> 4),
   mouvement `inward`. Une triade n'a pas de couple de guides (`None`).
2. `anamu_analysis.tonal_context.tritone_substitution` sur des frames du contrat :
   Db7 -> C produit le candidat (racine substitut 1, dominante ordinaire 7,
   cible 0, classes partagees [5, 11]) ; avec des lignes assignees
   (sensible 11 -> 0, septieme 5 -> 4) le support passe a
   `bass_and_guide_resolution`, sans lignes il reste `bass_and_target_only`.
   Contre-cas observes : G7 -> C ne produit pas le candidat ; basse non
   descendante d'un demi-ton : aucun candidat ; Db7 incomplete (quinte omise) :
   aucun candidat.
3. `analyse()` du moteur sur le meme MIDI HR-211 (profil par defaut) : le
   concept `harmony.tritone_substitution` est rapporte
   `blocked_detector_contract`, 0 observation, et la chaine
   `bass_and_guide_resolution` est absente du resultat ; `detector_execution`
   indique des detecteurs bloques faute de semantique de canaux
   pitched/percussive declaree. Le resultat du module (30 novembre) et celui
   de l'entree moteur par defaut ne sont donc pas equivalents.

## Limites existantes (conservees, non corrigees par cette tache)

- `guides.py` n'est importe par aucun autre module du depot au 20 decembre 2026 :
  il n'est branche ni a `harmonize`, ni a `operations`/`progression`, ni a la
  facade. C'est un operateur pur en attente d'integration, pas une capacite
  de composition exposee.
- `resolve_guides` applique l'assignation canonique de la dominante ordinaire
  (tierce -> fondamentale). Pour un substitut (Db7 -> C), cette assignation
  donne tierce 5 -> 0 (saut de classe), alors que le cote analyse suit les
  classes directement (11 -> 0 montant, 5 -> 4 descendant). L'echange de roles
  propre au substitut n'est pas modelise cote composition.
- Le detecteur analytique exige une septieme de dominante complete (0, 4, 7,
  10), fondamentale en basse et mouvement de basse de -1 demi-ton ; les
  dominantes sans fondamentale ou sans quinte sont hors de ce contrat
  (traitees separement par `harmony_symbols`).
- Un candidat de substitution n'atteste ni intention, ni style, ni fonction :
  ce sont des candidats structurels, comme le declarent les executions citees.
- Sans semantique de canaux declaree, l'entree moteur par defaut ne produit
  pas l'observation du concept ; la preuve disponible reste celle du module
  execute directement sur les fichiers HR-211/HR-213 existants.
- Reste ouvert (deja consigne dans l'historique H13, non modifie ici) :
  etendre aux accords sans fondamentale, aux graphies et aux resolutions
  concurrentes sans confusion avec les sixtes augmentees (+6).

## Perimetre de cette consolidation

Aucun code modifie, aucun registre global d'avancement modifie, aucune
nouvelle fonctionnalite. Seul ce bilan est ajoute ; le reste du chantier
(integration de `guides.py`, echange de roles du substitut, semantique de
canaux pour l'entree moteur) appartient aux taches suivantes.
