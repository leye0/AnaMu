# Chantier 3 — Prédominantes, ii/IV, napolitaine, préparation de V (H03) — bilan de consolidation

Tâche de consolidation `t_94323b05-dcda-496a-b50b-aa73dff606b6` : préservation,
vérification et bilan du travail déjà présent. Aucune nouvelle fonctionnalité.

## État constaté sur la branche courante

Branche : `chantier/03-harmonie-et-polyphonie`, HEAD `5d3f487c`.
Arbre de travail propre au démarrage (`git status` : nothing to commit,
aucun diff). Aucune modification locale n'était en attente : rien à restaurer,
rien à réécrire. Le périmètre de cette tâche est donc la vérification factuelle
et le présent bilan, commité sur la branche courante.

Les livraisons du chantier 03 sont déjà intégrées à HEAD (ancêtres vérifiés par
`git merge-base --is-ancestor`) :

| Commit | Contenu |
|---|---|
| `ad5794c4` | L1 — primitives hauteur, accords et chiffrage |
| `e306c025` | L2 — fonctions, napolitaine, casse du chiffrage |
| `e2e44698` | L3 — préparation de V, ii/IV, napolitaine, cadences |
| `aa8b5a04` | L4 — réalisation SATB et conduite des voix |
| `9b120fd5` | L5 — harmonisation d'une voix et propositions de cadence |
| `da4cbd1e` | docs — avancement chantier 03 (ligne 03 + détail) |
| `307f5942` | L6 tour 2 — sixtes augmentées It/Ger/Fr comme préparations de V |
| `5176c1ed` | L7 tour 2 — +6 vers V, accord d'attente 6/4, `prepare_v` aug6 |
| `282aea72` | L8 tour 2 — résolution caractéristique 6aug→V et sauts de conduite |
| `f47ddd49` | L9 tour 2 — patrons de cadence 6aug et 6/4, `limit` par patron |
| `195920a5` | L10 tour 2 — parcours exécutable `python -m anamu.harmony` |
| `c71327a2` | docs — avancement tour 2 (lots L6–L10) |

## Livraisons présentes dans l'arbre

Emplacement actuel après la récupération du 20 décembre 2026 (`70e3c5bf`) :
`analysis/anamu/harmony/` (l'historique `avancement.md` cite l'ancien chemin
`src/anamu/harmony/`, dont il ne reste que des `__pycache__`).

- `pitch.py` (252 lignes) : classes de hauteur, tonalités à orthographe
  conservée, degrés 1–7, orthographe par degré/classe.
- `chords.py` (635 lignes) : `Chord`/`RomanChord`, vocabulaire chromatique
  (dont bII napolitaine, bVI, bIII, sixtes augmentées It/Ger/Fr),
  `parse_roman` à casse significative, `realize`, reconnaissance ambiguë déclarée.
- `functions.py` (134 lignes) : lectures tonique / pré-dominante / dominante,
  `is_neapolitan` (triade majeure sur bII ; bII7 exclue), `is_cadential_64`,
  `predominant_candidates` (ii/ii6/IV/IV6/iv/iv6/bII6 + septièmes, aug6 optionnel).
- `progression.py` (497 lignes) : `classify_motion`, `cadence_at` (dont demi-cadence
  en fin de suite seulement, phrygienne iv6–V), `analyze` (terminale littérale
  ii–V–I / substituée IV, N6, I6/4, 6aug / indéterminée), `prepare_v`
  (`only`/`seventh`/`neapolitan`/`aug6`).
- `voices.py` (340 lignes) : voicings SATB, `check_voice_leading` (violations dures :
  parallèles, sensible non résolue en voix supérieure, croisement ; avertissements
  de convention dont doublure de la tierce napolitaine), `realize_pair`.
- `harmonize.py` (178 lignes) : harmonisation à soprano verrouillée,
  `cadence_proposals` (patrons ii/IV/N6/6aug/6/4 → V → I, majeur et mineur).
- `example.py` (108 lignes) + `__main__.py` : parcours déterministe sérialisable.
- Extensions présentes dans le même dossier : `aug6.py`, `augmented.py`,
  `augmented_midi.py`, `augmented_notation.py`, `aug6_example.py`, `guides.py`.
- Module historique parallèle : `analysis/anamu_analysis/predominant_relations.py`
  (100 lignes), bounds au parcours MIDI du 2 décembre 2026
  (`analysis/examples/predominant-paths-execution.md` : 112 attaques,
  5 candidats — 1 napolitaine, 4 préparations diatoniques).
- Représentation voisine : `analysis/anamu/domains/harmony/cadences.py` porte aussi
  `is_neapolitan_six` / variante `bII6 → V` (cf. bilan chantier 9) ; convergence des
  contrats entre représentations reste un chantier séparé.
- Suivi : H03 à 60 % dans `analysis/progress/HISTORIQUE.md` et `AVANCEMENT.md`
  ligne 37, sans modification dans cette tâche (registres globaux hors périmètre).

## Vérification exécutée (20 décembre 2026)

Parcours réel du moteur, sans suite de tests (interdite sans autorisation distincte
par les `AGENTS.md` du dépôt) :

- `PYTHONPATH=analysis python3 -m anamu.harmony` : 6 progressions analysées
  (ii–V–I littéral ; IV, N6, I6/4, It+6, Ger+6 → V–I substitués, préparé=2),
  8 options de `prepare_v(aug6=True)` (ii, ii6, IV, IV6, N6, It+6, Fr+6, Ger+6),
  12 harmonisations de la mélodie (66, 67, 64). Code de retour 0.
- Appels directs : `is_neapolitan(N6)` → `True` ;
  `predominant_candidates(C)` → ii, ii6, IV, IV6, bII6 ;
  `analyze` distingue littéral vs substitué pour les six progressions ci-dessus.
- Imports `anamu.domains.harmony.cadences` (`is_neapolitan_six`) et
  `anamu_analysis.predominant_relations` : OK.

Résultat : les couches L1–L10 répondent sur le centre de référence (do majeur)
aux lectures attendues, avec la substitution signalée plutôt qu'un chiffrage forcé.

## Limites existantes (inchangées par cette consolidation)

- H03 reste à 60 % : confirmer les variantes italienne/française, les autres routes
  via 6/4 et les renversements sur exemples positifs, sans compter deux fois le même
  témoin allemand (`AVANCEMENT.md` ligne 37 ; `predominant-paths-execution.md` :
  les variantes It/Fr n'étaient pas encore validées sur un exemple positif du parcours MIDI).
- Parcours MIDI historique borné aux tranches contiguës immédiates (6/4 intermédiaire
  éventuel) : pas de réduction, pas de reconstruction de voix, pas d'inférence
  d'orthographe ; mouvements de voix `null` quand plusieurs notes partagent
  une piste/un canal. Les formes ii7, ii°, iiø7, IV7 sont représentées sans être
  toutes observées dans ce parcours.
- Reste déclaré dans `avancement.md` (tours 1–2) : confrontation à l'évaluateur
  historique H30 non démontrable dans ce workspace ; contrepoint au-delà de la paire
  d'accords (indépendance des voix, imitation, dissonances non harmoniques) ;
  extensions chromatiques/jazz (substitutions tritoniques, dominantes secondaires
  en préparation) ; accord d'attente comme non-chord tones (suspensions 6–5/4–3) ;
  arbitrage harmonie/voix sous contraintes de tessiture ; opérations non encore
  publiées dans l'`OperationRegistry`.
- Chemin historique `src/anamu/harmony/` vs emplacement actuel
  `analysis/anamu/harmony/` : les sources L1–L10 ont été déplacées lors de la
  récupération ; seuls des `__pycache__` subsistent sous `src/anamu/harmony/` et
  sous `tests/` pour les anciens fichiers de tests d'harmonie (seul
  `tests/test_harmony_augmented.py` subsiste en source à la racine).
- Aucune suite de tests n'a été créée ni exécutée, conformément aux consignes du
  dépôt ; la vérification ci-dessus est un parcours moteur réel borné, pas une
  certification musicologique.
