# Avancement des chantiers

| # | Chantier | Statut | Avancement | Agent | Notes |
|---|----------|--------|------------|-------|-------|
| 01 | Implémentation principale | in_progress | 25% | opencode | Lots 1-2 livrés : socle + `anamu.core` (15 tests verts) |

## Briefs

### 01 - Implémentation principale

Continuer le projet, qui est avancé. On veut couvrir les chantiers bien définis

## Journal des lots (chantier 01)

| Lot | Contenu | Statut |
|-----|---------|--------|
| 1 | Socle technique : `pyproject.toml`, `src/anamu/`, pytest (`python3.12 -m pytest`) | done |
| 2 | `anamu.core` : Event/Note/CC/TimeSig/KeySig/Marker, TimeMap (tick↔s exact), Score/Track, AnalysisResult, GenerationSpec, AudioBuffer | done |
| 3 | `anamu.contracts` : Protocols (FormatCodec/Analyzer/Generator/Renderer/PipelineStep/ProjectStore) + registre de plugins | pending |
| 4 | `anamu.io` : WAV (stdlib), MIDI SMF (pure python), sniffing, JSON Score | pending |
| 5 | `anamu.analysis` : tempo, beats, key (K-K), accords, segments, features | pending |
| 6 | `anamu.generation` : Markov, accords, mélodie, règles, seed déterministe | pending |
| 7 | `anamu.render` : synthé (osc+ADSR), mixage, export WAV | pending |
| 8 | `anamu.pipeline` + `anamu.cli` : cache hash, manifest, commandes | pending |

## Notes techniques

- Interpréteur : `/usr/bin/python3.12` (numpy 2.4.2, scipy, librosa, soundfile, pytest 9.0.2 disponibles).
- `python3` (linuxbrew 3.14) n'a pas la stack scientifique → tests via `python3.12 -m pytest`.
- Pas de `mido` : codec MIDI SMF implémenté en pur Python dans `anamu.io.midi`.
- Pas de `ruff` installé : contrôle qualité par tests + compilation (`py_compile`).
- `anamu.core` (symbolique) sans dépendance tierce ; numpy réservé à `core.audio` et au DSP.
