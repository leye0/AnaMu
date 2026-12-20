# Marches à sonorités non coattaquées (base tranches actives) — 20 décembre 2026

## Matière et opération

`analysis/anamu_analysis/harmonic_syntax.py` admet une entrée optionnelle et distincte `active_slice_anchors_input` : une liste d’ancrages construite par `active_slice_anchors` (une tranche active stable par frontière d’attaque/de relâchement, à la manière de `jazz_idioms._midi_active_frames` : percussion exclue, gates non positifs exclus et jamais réparés). Chaque tranche porte la collection littérale active à sa date (`keys == active_keys`), la classe de la plus petite touche enregistrée comme racine, les identifiants des notes actives et tenues, et la plage `[début, fin)` de la tranche. `active_slice_sequence_candidates` lit ces tranches sous le kind séparé `active_slice_sequence_candidate` avec le même contrat que `sequence_candidates` coattaquée (transposition chromatique exacte, modèle de 2 à 6 sonorités, formes relatives à la basse identiques, décalage chromatique non nul et constant, au moins deux racines distinctes dans le modèle, garde des modèles à seules quintes : symétrie rythmique initiale et formes contrastées ou arête de septième de dominante vers la quinte). Le parcours par défaut de `harmonic_syntax` (sans cette entrée) est inchangé : les relations coattaquées gardent leur ordre et leurs comptes, et les candidates actives s’y ajoutent seulement après, sans entrer dans le croisement `interpolated_sequence_relations`.

Aucune identité de voix n’est inférée depuis une tranche : `voice_identity` et `tonal_sequence_type_and_modulation` valent `not_established` sur chaque candidate active. Les positions exposent, comme le chemin coattaqué, tick, collection, classe de racine et identifiants de notes (`blocks`), plus la plage de tranche et les notes attaquées à la date de la tranche.

## Exécution locale

Script borné `analysis/validation/h34_noncoattacked_sequences_execution.py` (sortie JSON relue sous `/mnt/new-home/leon-linux/home/leon/projects/devagent/data/tmp/h34nc/run1.jsonl`, statut `complete`, aucun échec). Entrées du dépôt en lecture seule (blobs Git vérifiés) plus deux réalisations originales déclarées construites. Aucune suite de tests.

| Cas | Ancrages coattaqués | Marches coattaquées | Tranches actives (≥3 classes) | Marches actives |
| --- | ---: | ---: | ---: | ---: |
| Construit déclaré (C–E arpégés, puis D–F# à +2) | 0 | 0 | 4 | 1 |
| Dyades construites racine–tierce | — | — | 0 | 0 |
| HR-216/exemple.mid (défaut inchangé) | 9 | 1 | 9 | 1 (même marche) |
| HR-112/exemple.mid (défaut inchangé) | 7 | 0 | 7 | 0 |

- **Contraste construit** : triades majeures C [48,52,55] et E [52,56,59] arpégées (notes décalées de 480 ticks, sonnantes 1440 ticks, donc jamais trois classes coattaquées à une même date), reproduites à +2 demi-tons en D [50,54,57] puis F# [54,58,61]. Base coattaquée : 0 ancrage, 0 marche. Base tranches actives : tranches aux ticks 960, 2880, 4800, 6720 (chacune : 1 note attaquée à sa date, 2 tenues), et 1 candidate `active_slice_sequence_candidate` de portée 960–6720 (tranches 960–7200), modèle de 2 sonorités, pas de basse du modèle [4], décalage de reproduction +2, profils internes égaux [0,1920], déplacements de basse enregistrés [2,2]. Les quatre positions exposent tick, plage de tranche, collection, racine (0,4,2,6) et identifiants de notes.
- **Défaut inchangé** : HR-216 garde 5 lectures de formules, 1 récurrence et la marche chromatique E7–A7 → D7–G7 (ticks 0–5760, modèle 2, décalage 10) ; HR-112 garde 4 formules et 1 récurrence. Avec l’entrée tranches actives, le préfixe des relations par défaut est identique (kinds dans le même ordre) sur les deux fichiers.
- **Convergence sur texte coattaqué** : HR-216 est intégralement coattaqué (tranches = coattaques) ; la base active y redétecte la même marche (0–5760, décalage 10) sous le kind actif, sans doublon dans le parcours par défaut.
- **Dyades exclues** : des dyades racine–tierce construites aux mêmes dates géométriques ne produisent aucune tranche à ≥3 classes ni aucune marche ; en forçant la construction à deux classes, la garde de forme (<3 classes) refuse toujours ces positions. Les dyades fondamentales–tierces promues ne franchissent donc pas cette base non plus.

## Limites

Lecture chromatique exacte uniquement sur cette base : la reproduction diatonique à qualité variable reste lue sur la base coattaquée (`diatonic_sequence_candidates` inchangé). Une tranche est une collection littérale stable, pas une segmentation : des mélodies tenues ou des notes de passage peuvent entrer dans la collection active sans être des positions de modèle — seule la reproduction immédiate exacte les promeut, sous les mêmes gardes que la voie coattaquée. Les candidates actives et coattaquées décrivant les mêmes événements ne sont pas des preuves indépendantes. Ni type de marche de Beaudet, ni centre, ni modulation, ni identité de voix ne sont établis. Les réalisations construites sont des constructions déclarées pour cette exécution, pas des témoins de répertoire.

Note de parcours : à formes égales et pas quintal (triades majeures uniformes liées par quintes), la garde historique refuse la marche sur les deux bases — la réalisation construite retient donc un pas non quintal (+4) avec formes contrastées par le décalage de reproduction. Le script `h34_catalogue_motifs_execution.py` échoue avant comme après ce changement (totaux 51→83 contre 45→63 attendus, inchangés par cette extension) : écart préexistant, hors périmètre de cette tâche.
