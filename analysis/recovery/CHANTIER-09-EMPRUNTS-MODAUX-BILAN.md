# Chantier 9 — Emprunts modaux et échange majeur/mineur (H09) — bilan de consolidation

Tâche de consolidation `t_90bfd890-9b30-4423-b34c-e20775d0cc62` : préservation,
vérification et bilan du travail déjà présent. Aucune nouvelle fonctionnalité.

## État constaté sur la branche courante

Branche : `chantier/09-int-gration-verticale-et-cl-ture`, HEAD `c6cb0dd0`.
Arbre de travail propre au démarrage (`git status` : nothing to commit). La
branche est 1 commit en avant de `origin/main` (merge d'intégration), sans
écart non commité.

Les livraisons H09 sont déjà intégrées à HEAD (ancêtres vérifiés par
`git merge-base --is-ancestor`) :

| Commit | Contenu |
|---|---|
| `7d12fdaa` | L1 — catalogue emprunts modaux et échange majeur/mineur (`exchange_catalog`) |
| `8b533185` | L2 — classification inflexion / appliquée / emprunt / modulation (`classify_chord`) |
| `01415297` | L3 — analyse de progression + rapport sérialisable (`analyze_borrowings`), exports `anamu.tonal` |
| `24d3f936` | Cadences modales empruntées : plagale mixture, phrygienne empruntée/napolitaine, mixolydienne, éolienne |

Aucune modification locale n'était en attente : rien à restaurer, rien à
réécrire. Le périmètre de cette tâche est donc la vérification factuelle et
le présent bilan, commité sur la branche courante.

## Livraisons présentes dans l'arbre

- `analysis/anamu/tonal/borrowing.py` (793 lignes) : catalogue d'échange
  (`exchange_catalog`, `EXCHANGE_SOURCES`, `PARALLEL_MODES`), aides
  (`home_variant_modes`, `is_home_explained`), classification à lectures
  concurrentes (`classify_chord`, `Phenomenon`, `PhenomenonReading`) et
  analyse de progression (`analyze_borrowings`, `BorrowingReport.as_dict()`).
  Règles déclarées en tête de module : un accord expliqué par une variante
  du centre n'est pas un emprunt ; une appliquée n'installe pas un centre ;
  pas de modulation sans appui cadentiel ; `undetermined`/`candidate` plutôt
  qu'un chiffrage forcé.
- `analysis/anamu/domains/harmony/cadences.py` (751 lignes) : sous-types
  `mixture_plagal_iv`, `mixture_phrygian_iv6`, `napolitan_bii6`,
  `mixolydian_bvii`, `aeolian_v` ; aides `is_borrowed_subdominant`,
  `is_borrowed_phrygian_six`, `is_mixolydian_subtonic`, `is_neapolitan_six`.
- `analysis/anamu/domains/harmony/planning.py` (623 lignes) : planification
  associée aux cadences empruntées (commit `24d3f936`).
- Suivi historique : ligne H09 à 60 % dans `analysis/progress/HISTORIQUE.md`
  (fenêtres Fm et A♭ en contexte candidat de do majeur), sans modification
  dans cette tâche (registre global hors périmètre).

## Vérification exécutée (20 décembre 2026)

Parcours réel du moteur, sans suite de tests (interdite par `analysis/AGENTS.md`) :

- `exchange_catalog(0, 'ionian')` : 35 entrées empruntées en do majeur
  (ex. `i`, `ii°`, `bIII`, `iv`, `bVI`, `bVII`, `bII`, `II`, `#iv°`, `I7`),
  familles `major_minor` / `modal` distinguées, modes sources conservés.
- `classify_chord` : `Bb` en do ionien → `borrowing/candidate` ;
  `Fm` en do ionien → `borrowing/candidate` + `inflexion/candidate` ;
  `Eb` en do ionien → `borrowing/candidate` ; `G` en do ionien →
  `diatonic/supported` ; `G7` en la éolien → `diatonic/supported`
  (variante du mineur harmonique, non comptée comme emprunt — conforme à la
  règle déclarée).
- `analyze_borrowings(['C','Fm','Bb','G7'], 0, 'ionian')` : 4 événements,
  rapport sérialisable (`status`, `home`, `counts`, `events`, `catalog`).
- `anamu.domains.harmony.cadences` : import OK, sous-types empruntés et aides
  `is_borrowed_*` présents.

Résultat : les trois couches L1–L3 et les cadences empruntées s'importent et
produisent les lectures attendues sur le centre de référence (do majeur /
la mineur), avec concurrent readings plutôt qu'une classification forcée.

## Limites existantes (inchangées par cette consolidation)

- Confrontation aux partitions notées (« avec partition ») non exécutée :
  `borrowing.py` travaille sur données symboliques ; la validation sur
  lecteur MIDI/MusicXML reste à faire quand le moteur historique sera
  importé (limite déclarée dans l'en-tête du module).
- La lecture de H09 reste à 60 % dans l'historique : les fenêtres attestées
  initialement (Fm, A♭ en do majeur candidat) sont couvertes, mais l'élargissement
  à d'autres degrés/centres et la distinction complète avec partition restent
  à démontrer sur passages réels.
- Lectures `candidate` : `Bb`/`Fm`/`Eb` en do majeur sont des candidats
  d'emprunt, pas des emprunts certifiés — aucun appui cadentiel ni contexte
  d'œuvre n'a été mobilisé dans cette vérification.
- Deux représentations `Chord` coexistent encore dans le dépôt
  (`anamu.tonal` vs `anamu.domains.harmony`) ; la convergence des contrats
  reste un chantier séparé (cf. `analysis/recovery/README.md`).
- Aucune suite de tests n'a été créée ni exécutée, conformément aux
  consignes du dépôt ; la vérification ci-dessus est un parcours moteur
  réel borné, pas une certification musicologique.
