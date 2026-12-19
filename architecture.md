# Architecture

## Vue d'ensemble

AnaMu est un système d'analyse et de création musicale algorithmique. L'architecture retenue est un **monolithe modulaire à ports et adaptateurs** : un cœur métier (modèle musical + algorithmes) totalement indépendant des formats d'entrée/sortie, des interfaces et du rendu. Les domaines (I/O, analyse, génération, rendu, pipeline, interfaces) ne communiquent qu'via des contrats Python explicites (`typing.Protocol`), ce qui rend les chantiers dévelopables et testables indépendamment.

Arborescence cible :

```
anamu/
├── core/          # modèle musical pur (Score, Track, Event, TimeMap)
├── io/            # codecs audio/MIDI, sniffing de format
├── analysis/      # plugins MIR : tempo, beats, tonalité, accords, segmentation
├── generation/    # plugins de composition algorithmique
├── render/        # synthèse symbolique → audio, mixage, export
├── pipeline/      # orchestration, cache, reproductibilité
├── cli/           # interface en ligne de commande
└── api/           # API HTTP (optionnelle, ultérieure)
```

Point d'état : `goal.md` présente le projet comme « avancé » alors que le workspace est actuellement vierge (aucun code, aucune stack). L'architecture ci-dessous est donc une **architecture de construction**, pas une cartographie de l'existant (voir Risques & dettes).

## Composants

| Composant | Rôle | Dépend de |
|---|---|---|
| `anamu.core` | Modèle musical central, règles pures, conversions temporelles | rien |
| `anamu.io` | Lecture/écriture WAV, MP3, FLAC, MIDI ; détection de format | core |
| `anamu.analysis` | Capteurs MIR (tempo, beats, tonalité, accords, sections, features) | core (+ DSP via adapters) |
| `anamu.generation` | Composition : règles, chaînes de Markov, contraintes, préparation ML | core |
| `anamu.render` | Rendu audio depuis le symbolique (synthé/échantillonneur), mixage basique | core, io |
| `anamu.pipeline` | Orchestration analyse → génération → rendu, cache par hash | contrats de tous les domaines |
| `anamu.cli` / `anamu.api` | Interfaces humaines/machine (CLI d'abord) | pipeline |

Chaque composant expose des **ports** (Protocols) ; les implémentations concrètes sont des **adaptateurs** interchangeables (ex. `Analyzer` → `TempoAnalyzer`, `ChordAnalyzer`).

## Données / modèles

Modèles centraux (`anamu.core`) — purs, sérialisables, immuables par défaut :

- `Score` : conteneur racine (métadonnées, `TimeMap`, liste de `Track`)
- `Track` : instrument/voix, liste d'`Event`
- `Event` (union) : `Note` (pitch, vélocité, offset, durée), `ControlChange`, `TimeSignatureEvent`, `KeySignatureEvent`, `Marker`
- `TimeMap` : table tempo/mesure, **source de vérité unique** tick ↔ seconde
- `AnalysisResult` : sorties d'analyse (tempo, beats, tonalité, accords, sections, features) avec scores de confiance et provenance (nom + version de l'analyseur)
- `GenerationSpec` : contraintes d'entrée pour la génération (grille, style, seed, longueur, tessitures, motifs)

Représentations :

- Audio : buffers `float32` + `AudioFormat` (sample rate, canaux) — jamais de PCM sans métadonnées
- Symbolique : `Score` ; persistance JSON lisible, binaire optionnel (Parquet/NPZ) pour les grosses séries de features
- Artefacts de pipeline : fichiers de cache adressés par hash des paramètres (reproductibilité)

Pas de SGBD à ce stade : dépôt fichier par projet (`project.yaml` + répertoire `artifacts/`). SQLite envisageable plus tard pour l'indexation.

## Flux

1. **Analyse** : fichier audio/MIDI → `io.read` → pré-traitements (resample, mono) → chaîne d'`Analyzer` (tempo → beats → tonalité → accords → segmentation) → `AnalysisResult` sérialisé.
2. **Génération** : `GenerationSpec` (+ seed) → `Generator` → `Score` → re-analyse optionnelle (auto-évaluation) → `render` → export WAV/MIDI.
3. **Boucle complète (variation/style)** : analyse d'une pièce existante → paramètres/style → génération d'une variation → rendu → comparaison de features.
4. **Pipeline** : chaque étape est un nœud déterministe (entrée hashée, sortie cachée) ; exécution locale, séquentielle ou parallèle selon les dépendances.

## Décisions structurantes

1. **Python 3.11+ comme socle** — écosystème MIR (numpy, scipy, soundfile, librosa/mido). Le code chaud (DSP) pourra être porté en Rust/C plus tard **sans modifier les contrats**.
2. **Monolithe modulaire hexagonal** — pas de microservices ; frontières = Protocols Python testables par fakes.
3. **Cœur sans dépendance lourde** — `anamu.core` reste pur et portable (pas de numpy dans le modèle symbolique).
4. **Temps explicite** — une seule source de vérité (`TimeMap`) pour tick ↔ seconde ; conversions ad hoc interdites.
5. **Déterminisme & reproductibilité** — toute génération prend une `seed` ; étapes de pipeline idempotentes et cachées par hash ; version des analyseurs tracée dans `AnalysisResult`.
6. **Registre de plugins** — analyzers et generators enregistrés par nom ; ajouter un algorithme = ajouter un module, sans toucher au pipeline.
7. **CLI-first** — `anamu analyze | generate | render | run` ; API HTTP optionnelle ultérieure.
8. **Licences & IP** — revue systématique des licences des libs DSP/ML avant adoption.

## Interfaces

Contrats principaux (Protocols) — vocabulaire stable entre chantiers :

- `FormatCodec` : `read(path) -> Score | AudioBuffer`, `write(model, path)`, `sniff(path) -> Format`
- `Analyzer` : `analyze(input: Score | AudioBuffer, ctx) -> AnalysisResult` (attributs `name`, `version`)
- `Generator` : `generate(spec: GenerationSpec, ctx) -> Score`
- `Renderer` : `render(score: Score, ctx) -> AudioBuffer`
- `PipelineStep` : `run(inputs, params) -> artifacts` (hash d'entrée, hash de sortie)
- `ProjectStore` : `load/save` projet + artefacts

CLI cible :

- `anamu analyze <fichier> [--out analysis.json]`
- `anamu generate --spec spec.yaml [--seed N] [--out out.mid|wav]`
- `anamu render <score> [--out out.wav]`
- `anamu run <pipeline.yaml>`

## Risques & dettes

- **Incohérence goal/réel** : `goal.md` déclare un projet « avancé » alors que le workspace est vide ; risque de mauvais cadrage à clarifier avant développement lourd.
- **Contraintes techniques absentes** (« Voir discussion ») : choix de stack et décisions ci-dessus provisoires, à valider.
- **Critères d'acceptation non mesurables** (« Le livrable répond à l'objectif ») : dette de cadrage produit.
- **Qualité MIR** : précision tempo/accords/segmentation dépend des bibliothèques et d'un corpus de référence (golden files) à constituer tôt.
- **Dépendances lourdes / licences** : librosa, music21, éventuellement torch — revue licence et poids avant de les rendre obligatoires.
- **Dérive ML** : « création algorithmique puissante » peut dériver vers du ML lourd ; maintenir derrière `Generator` et traiter en chantier séparé.
- **Performance DSP** : Python pur peut devenir un goulot ; dette assumée (profilage, puis port Rust/C si nécessaire, contrats stables).

## Découpage recommandé en chantiers (indépendants)

1. **Socle technique & qualité** — `pyproject.toml`, packaging, lint/format (ruff), tests (pytest), CI minimale, config/logging, arborescence `src/anamu`. Immédiatement posable, sans dépendance.
2. **Cœur du modèle musical (`core`)** — `Score`, `Track`, `Event`, `TimeMap`, `AnalysisResult`, `GenerationSpec` + tests de propriétés (conversions temporelles, invariants). Aucune lib DSP requise.
3. **I/O & formats (`io`)** — lecture/écriture WAV/FLAC (soundfile), MIDI (mido), sniffing de format, round-trips testés sur golden files. Dépend uniquement de `core`.
4. **Moteur d'analyse (`analysis`)** — implémente `Analyzer` : tempo, beats, tonalité, accords, segmentation + features ; chaque analyseur = plugin versionné. Dépend de `core` (libs DSP isolées dans les adaptateurs).
5. **Moteur de génération (`generation`)** — implémente `Generator` : aléatoire contrôlé, chaînes de Markov, règles harmoniques/rythmiques, interface prête pour ML. Dépend de `core` uniquement.
6. **Rendu & synthèse (`render`)** — implémente `Renderer` : MIDI→audio (synthé simple/échantillonneur), mixage, export WAV. Dépend de `core` + `io`.
7. **Pipeline & orchestration (`pipeline`)** — enchaînement des étapes, cache par hash, manifeste de run, reproductibilité. Dépend des contrats, jamais des implémentations internes.
8. **Interfaces (`cli`, `api` optionnelle)** — commandes CLI, sortie d'artefacts, verbeux/JSON. Chantier d'intégration final, découplé par les contrats.

Parallélisation : 1–3 posent le socle (parallélisables) ; 4, 5, 6 sont indépendants entre eux via les contrats ; 7–8 intègrent sans dépendre des choix internes de 4–6.

ARCHITECTURE READY
