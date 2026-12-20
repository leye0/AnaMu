# Bilan de consolidation — chantier 12 : Sixtes augmentées italienne, française, allemande ; équivalences enharmoniques

Date : 2026-12-20
Tâche : `t_73bd04be-18a0-4f21-8093-d590c861b456`
Branche et worktree courants : `chantier/12-sixtes-augment-es-italienne-fran`
Périmètre de la tâche : **aucune nouvelle fonctionnalité** — préserver, vérifier et
documenter le travail déjà produit. Aucune fusion, aucun push, aucun registre global
d'avancement modifié.

## 1. Travail déjà produit (inventaire factuel)

### Zone livrée — `analysis/anamu/harmony/aug6.py` (490 lignes, module unique)

Module pur (`Key` + `Quality`, stdlib seule avec `anamu.harmony.chords`/`pitch`),
consommable dans les deux sens (analyse et composition, lectures concurrentes
exposées côte à côte, aucune tranchée en silence). À l'origine livré sous
`src/anamu/harmony/aug6.py` (commit `39692064`), renommé sans modification de
contenu (similarité 100 % vérifiée par `git diff 39692064 HEAD` : `rename
src/... → analysis/...`, 0 ligne changée) lors de la reprise consolidée du
20 décembre 2026 (commit `70e3c5bf`).

| Détail (docstring du module, lignes 1–18) | Opérateur | Contenu |
| --- | --- | --- |
| Primitives de graphie (l. 27–71, 224–253) | `AUG6_VARIANTS`, `AUG6_VARIANT_LABELS`, `_ROLES`, `_ROLE_DEGREE`, `_role_alter`, `_tone`, `aug6_tones(key, quality)`, `graphie(key, quality)` | Ordre brief It/Fr/Ger ; rôles partagés `sixth/tonic/sharp_four`, Fr ajoute `second`, Ger ajoute `third` ; altérations relatives au mode (b6 en majeur, b3 en majeur / 3 naturelle en mineur, #4 toujours) ; `ValueError` si variante hors It/Fr/Ger |
| Tons et mouvements (l. 74–151) | `Tone`, `Motion`, `Graphie`, `SixFourRoute` (dataclasses sérialisables `to_dict`) | Ton écrit (rôle, libellé, degré, altération, graphie, classe) ; mouvement de voix attendu vers une cible, flag `chromatic` |
| Résolution directe (l. 281–307) | `direct_resolution(key, quality)` | Invariants b6→5 et #4→5 (ouverture en octave), 1→7 ; Fr garde son 2̂ commun avec V (sans risque) ; Ger descend b3→2 : **quintes parallèles b6/b3→5/2 signalées** (`parallel_fifth_risk=True`, note explicite) ; It : doublure 1̂ rejoint 2̂ (5e de V), sans risque |
| Route via 6/4 (l. 310–349) | `six_four_route(key)` (Ger seule, via `resolution_report`) | Accord d'attente cadentielle puis V ; en mineur le b3 de Ger est commun avec i6/4 (tierce tenue) ; en majeur montée chromatique de b3 vers la tierce de I6/4, signalée `chromatic=True` |
| Équivalence enharmonique (l. 352–437) | `EnharmonicReading`, `enharmonic_reading(key, quality)` | It : V7 **incomplète** sur b6 (sans quinte) → bII déceptif ; Ger : V7 **complète** sur b6 → bII déceptif (#4 respellé b7, ex. F#→Gb en do) ; Fr : V7b5 sur 2̂ (rotation, mêmes lettres, fondamentale 2̂) → V, non déceptive |
| Comparaison intégrée (l. 182–221, 440–469) | `ResolutionReport`, `VariantComparison`, `resolution_report`, `compare_variants`, `aug6_pcs` | Trois graphies et trois résolutions (directe / via 6/4 / enharmonique) par tonalité, tons communs exposés ; classes de hauteur de la variante (fondamentale = b6/6) |

Le module n'est **pas** ré-exporté par `analysis/anamu/harmony/__init__.py`
(seuls `AUG6_LABELS` et `is_augmented_sixth` y figurent, via `chords`/`functions`) ;
il s'importe directement (`from anamu.harmony.aug6 import …`), comme le font
`analysis/anamu/harmony/aug6_example.py` et
`analysis/anamu/diminished/interpretation.py` (`enharmonic_reading`, `aug6_tones`
pour Ger+6/V7 contextuel).

### Parcours exécutable — `analysis/anamu/harmony/aug6_example.py` (91 lignes)

`Aug6Walkthrough`, `walkthrough()`, `render()`, `main()` sur les tonalités
contrastées `C` (majeur) et `Am` (mineur) : trois graphies, risque de quintes
parallèles, lecture enharmonique et route 6/4 de l'allemande par tonalité.
Livré au commit `69abe992` sous `src/anamu/harmony/aug6_example.py`, renommé
sans changement (similarité 100 %) vers `analysis/anamu/harmony/aug6_example.py`.

### Socle chords/functions (chantier 03 antérieur, consommé par aug6)

Commit `307f5942` (chantier 03, L1 tour 2) : `Quality.ITA6/GER6/FRA6`,
`INTERVALS` (It `{0,4,10}`, Ger `{0,4,7,10}`, Fr `{0,4,6,10}` depuis b6/6),
`AUG_SIXTHS`, `AUG6_LABELS`, entrée dans `CHROMATIC_VOCAB`,
`RomanChord.is_augmented_sixth`, `functions.is_augmented_sixth`, parsing
`it|ger|fr+6`. Ce socle est distinct du module aug6 du chantier 12 : aug6
compare graphies/résolutions/enharmonies par tonalité ; chords/functions
portent l'étiquetage symbolique. Les deux coexistent sous `analysis/anamu/harmony/`.

### Concepts de connaissance reliés

`analysis/knowledge/concepts.json` porte `harmony.augmented_sixth_variants`
(« Collections de sixtes augmentées italienne et française » : b6/1/#4 partagés,
française +2, graphie à vérifier ; limites : graphie et fonction non établies,
l'allemande traitée par `harmony.enharmonic_sixth_context`, pas de validation
musicale positive des espèces italienne et française dans cette itération) et
`harmony.enharmonic_sixth_context` (allemande = V7 enharmonique). Le contrat du
module aug6 est aligné sur ces définitions.

### Tests — présents dans l'historique Git, absents de l'arbre courant

`tests/test_harmony_aug6.py` (222 lignes, **23 fonctions `def test_`**) et
`tests/test_harmony_aug6_example.py` (37 lignes, **4 fonctions `def test_`**)
ont été livrés avec les modules aux commits `39692064`/`69abe992`, puis retirés
de l'arbre lors de la reprise consolidée (`70e3c5bf`) qui a renommé
`src/` → `analysis/` ; `git ls-tree HEAD` confirme leur absence (seuls
`analysis/tests/test_harmony_augmented.py`, `test_integration_adaptateurs.py`,
`test_tonal_borrowing.py` subsistent). Le registre `AVANCEMENT.md` (ligne H12,
commit `33e15ee5`) indique « 23 tests unitaires verts » + « 4 tests » et
« suite locale 844 tests verts » lors de la dernière exécution antérieure.
**Ces tests n'ont pas été ré-exécutés ni restaurés dans cette tâche** : les
créer/restaurer et exécuter des suites relèvent d'une autorisation distincte
(`AGENTS.md` racine et `analysis/AGENTS.md` interdisent les suites sans
autorisation distincte). L'état « verts » reste un fait daté antérieur, pas une
preuve de cette tâche. Les modules livrés n'ont subi aucune modification de
contenu depuis `39692064`/`69abe992` (renommages seuls), ce qui rend l'ancien
état vert plausible mais non prouvé par cette tâche.

### Commits du chantier (vérifiés ancêtres de HEAD)

| Commit | Objet |
| --- | --- |
| `39692064` | feat(harmony) : sixtes augmentées — graphies, résolutions, équivalences enharmoniques (chantier 12) — module `src/anamu/harmony/aug6.py` (490 l.) + `tests/test_harmony_aug6.py` (222 l., 23 tests) |
| `69abe992` | feat(harmony) : parcours exécutable `python -m anamu.harmony.aug6_example` (chantier 12) — `src/anamu/harmony/aug6_example.py` (91 l.) + `tests/test_harmony_aug6_example.py` (37 l., 4 tests) |
| `33e15ee5` | docs : avancement chantier 12 — H12 comparaison graphies/résolutions/enharmoniques (ligne H12 à 60 % dans `AVANCEMENT.md`) |
| `70e3c5bf` | reprise consolidée : renommages `src/anamu/harmony/aug6*.py` → `analysis/anamu/harmony/aug6*.py` (similarité 100 % chacun) |

État observé avant consolidation : `git status` propre sur
`chantier/12-sixtes-augment-es-italienne-fran` (HEAD `f50659b8`, merge de
`origin/main` via PR #317), aucune modification locale non committée ni fichier
utile non suivi — seuls des reliquats ignorés
(`src/anamu/**/__pycache__` sans sources, `.pytest_cache/`, `.ruff_cache/`)
sont laissés tels quels. Tout le travail du chantier est donc déjà committé sur
la branche courante ; cette consolidation n'y retire rien et ne restaure pas
les tests retirés (voir limites).

## 2. Vérifications réellement effectuées (2026-12-20)

1. `git status` → branche `chantier/12-sixtes-augment-es-italienne-fran`,
   arbre propre avant consolidation ; `git log --all --oneline --grep=sixtes
   augmentees` et `git show --stat 39692064` / `69abe992` → module, parcours et
   tests du chantier identifiés ; `git merge-base --is-ancestor 39692064 HEAD`
   → oui.
2. `git diff 39692064 HEAD -- src/anamu/harmony/aug6.py
   analysis/anamu/harmony/aug6.py` et équivalent pour `aug6_example.py` →
   renommages seuls, similarité 100 %, 0 ligne changée ; `git ls-tree HEAD` →
   modules présents sous `analysis/`, tests aug6 absents de l'arbre (voir § 1).
3. `PYTHONPATH=analysis python3 -m anamu.harmony.aug6_example` (parcours
   existant du module) → rendu texte, code de sortie 0 : en do majeur tons
   communs `Ab C F#`, It `Ab C F#` / Fr `Ab C D F#` / Ger `Ab C Eb F#` avec
   route 6/4 `G C E` puis V ; en la mineur tons communs `F A D#`, It
   `F A D#` / Fr `F A B D#` / Ger `F A C D#` avec route 6/4 `E A C` puis V.
4. Imports et appels bornés sur les opérateurs existants (aucune suite de
   tests) — `compare_variants(Key.parse('C'))` et `Key.parse('Am')` :
   - do majeur : It pcs `{0,6,8}` sans risque, lecture V7 incomplète/bII
     déceptive (respellé `F# → Gb`) ; Fr pcs `{0,2,6,8}` sans risque, lecture
     V7b5/V (`dom7♭5`, fondamentale 2̂) non déceptive vers V ; Ger pcs
     `{0,3,6,8}` **quintes parallèles signalées**, route 6/4 `(G, C, E)`,
     lecture V7/bII complète déceptive ;
   - la mineur : It pcs `{3,5,9}`, Fr `{3,5,9,11}`, Ger `{0,3,5,9}` avec les
     mêmes contrastes (route 6/4 `(E, A, C)`, respellé `D# → Eb`) ;
   - conforme aux graphies du registre H12 (`Ab-C-F#` / `Ab-C-D-F#` /
     `Ab-C-Eb-F#` en do, `F-A-D#` en la) et aux invariants b6→5, #4→5.
5. `python3 -m py_compile analysis/anamu/harmony/aug6.py
   analysis/anamu/harmony/aug6_example.py` → OK ; `ruff check` sur les deux
   modules → `All checks passed!`
6. Suites de tests unitaires : **non exécutées** (consigne `AGENTS.md`) ; les
   fichiers de tests du chantier sont de toute façon absents de l'arbre
   courant (voir § 1). Aucune validation métier inventée : les vérifications
   ci-dessus sont le parcours et les appels bornés existants du module.

## 3. Limites existantes

### Déjà documentées (`AVANCEMENT.md` H12, commit `33e15ee5`, et concepts)

- **Témoins italiens et français dans le répertoire : manquants.** Le registre
  H12 (60 %) indique « variantes italienne/française implémentées sans témoin
  positif » et en suite prioritaire : « témoins italiens et français dans le
  répertoire (corpus absent de ce workspace) ; confronter les lectures
  enharmoniques à des œuvres ». Le concept
  `harmony.augmented_sixth_variants` confirme : « Pas de validation musicale
  positive des espèces italienne et française dans cette itération »,
  graphie et fonction non établies. La seule route allemande attestée par
  exécutions historiques est celle des rapports `chromatic-context` et
  `harmonic-geometry-modal` (Ger+6 → Cm/G → G → Cm), antérieure au module.
- **Aucune confrontation du module aug6 à une œuvre réelle** : le module
  raisonne par tonalité (`Key` + `Quality`) ; ni lecture MIDI ni graphie
  notée de partition ne sont reliées à `compare_variants` dans l'arbre
  courant. Les lectures enharmoniques concurrentes sont exposées, jamais
  arbitrées par le contexte d'une œuvre.
- **Export via `OperationRegistry` (C09) éventuel** : le module n'est pas
  ré-exporté par `anamu.harmony.__init__` (import direct requis) ; seul
  `analysis/anamu/diminished/interpretation.py` l'importe actuellement
  (Ger+6/V7 contextuel). Aucun blocage dur ; aucune dépendance à un autre
  chantier pour ce périmètre.

### Observées lors de cette consolidation

- **Tests retirés de l'arbre** : les 27 tests du chantier (23 + 4) ne sont plus
  dans `tests/` depuis la reprise consolidée `70e3c5bf` ; ils ne subsistent
  que dans l'historique Git (`39692064`, `69abe992`). Leur restauration et leur
  ré-exécution ne sont pas faites ici (autorisation distincte requise) ; l'état
  « 23 + 4 verts, suite locale 844 verts » n'a donc pas été re-vérifié. Le
  contenu des modules n'a subi aucune modification depuis leur livraison
  (renommages seuls), ce qui rend l'ancien état vert plausible mais non prouvé
  par cette tâche.
- **Chemin documenté périmé** : `AVANCEMENT.md` H12 cite encore
  `src/anamu/harmony/aug6.py`, `tests/test_harmony_aug6.py` et
  `python -m anamu.harmony.aug6_example [--json]` alors que les modules vivent
  sous `analysis/anamu/harmony/` et que les tests ont disparu de l'arbre. Non
  corrigé ici : `AVANCEMENT.md` est un registre global, hors périmètre de
  cette tâche.
- **Écart `--json` en CLI observé** : `python3 -m anamu.harmony.aug6_example
  --json` avec `PYTHONPATH=analysis` imprime le **rendu texte** (582 octets,
  identique à l'invocation sans `--json`), pas du JSON — le flag n'est honoré
  qu'en appel programmatique (`main(['--json'])` → JSON valide, 2 comparaisons,
  code de sortie 0, vérifié). Cause probable non isolée ici (non modifiée :
  hors périmètre « aucune nouvelle fonctionnalité ») ; l'écart est signalé,
  le rendu texte et l'API programmatique sont conformes.
- **Reliquats ignorés** : `src/anamu/harmony/__pycache__/aug6*.pyc` et caches
  pytest/ruff sans sources correspondantes sous `src/` sont laissés tels
  quels (ignorés par Git).

## 4. Modifications locales conservées

- Aucune modification locale non committée utile dans ce worktree avant la
  consolidation (arbre propre) ; les caches ignorés / reliquat
  `src/anamu/**/__pycache__` sans sources sont laissés en place tels quels.
- Seul ajout de cette tâche : le présent bilan
  `docs/preuves/chantier_12_bilan_consolidation.md`, commité sur la branche
  courante. Aucun code modifié, aucun test restauré ou créé.
- Registres globaux non modifiés : `avancement.md`, `AVANCEMENT.md`, `goal.md`,
  `architecture.md`, `README.md`, `analysis/planning/WORK_PLAN.json`.
