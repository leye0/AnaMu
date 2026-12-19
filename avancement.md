# Avancement des chantiers

| # | Chantier | Statut | Avancement | Agent | Notes |
|---|----------|--------|------------|-------|-------|
| 01 | Implémentation principale | done | 100% | opencode | Livrable utile : système AnaMu opérationnel, 80 tests verts |

## Briefs

### 01 - Implémentation principale

Continuer le projet, qui est avancé. On veut couvrir les chantiers bien définis

## Journal des lots (chantier 01)

| Lot | Contenu | Statut |
|-----|---------|--------|
| 1 | Socle technique : `pyproject.toml`, `src/anamu/`, pytest (`python3.12 -m pytest`) | done |
| 2 | `anamu.core` : Event/Note/CC/TimeSig/KeySig/Marker, TimeMap (tick↔s exact), Score/Track, AnalysisResult, GenerationSpec, AudioBuffer | done |
| 3 | `anamu.contracts` : Protocols (FormatCodec/Analyzer/Generator/Renderer/PipelineStep/ProjectStore) + registre de plugins | done |
| 4 | `anamu.io` : WAV (stdlib), MIDI SMF (pur Python), sniffing, JSON Score | done |
| 5 | `anamu.analysis` : tempo, beats (DP Ellis), key (Krumhansl-Schmuckler), accords, segments, features | done |
| 6 | `anamu.generation` : Markov, accords (romain/absolu), mélodie, règles, seed déterministe | done |
| 7 | `anamu.render` : synthé (osc+ADSR), mixage (pan/soft-clip), rendu Score→AudioBuffer | done |
| 8 | `anamu.pipeline` + `anamu.cli` : cache hash, manifeste de run, commandes | done |

## Ce qui est livré

Arborescence implémentée (`src/anamu/`) :

```
anamu/
├── core/        Score, Track, Event (Note/CC/TimeSig/KeySig/Marker),
│                TimeMap (source de vérité tick↔seconde),
│                AnalysisResult, GenerationSpec, AudioBuffer
├── contracts/   Protocols (ports) + PluginRegistry
├── io/          WAV (wave stdlib), MIDI SMF (pur Python), JSON Score, sniffing
├── analysis/    DSP (STFT/chroma/onset), tempo, beats, key, chords, segments, features, chain
├── generation/  harmony (échelles/accords), markov, rhythm, rules, MelodicComposer
├── render/      synth (osc/ADSR), mixer (pan/soft-clip), ScoreRenderer, MultiInstrumentRenderer
├── pipeline/    cache (SHA-256 contenu), steps, runner + manifeste, FileProjectStore
└── cli/         anamu analyze | generate | render | run | plugins | info
```

**Tests : 80 verts** (`python3.12 -m pytest tests/ -q`) — core, contrats, io, analysis,
generation, render, pipeline, cli. Round-trips MIDI/JSON/WAV testés, déterminisme de
la génération testé (même seed → mêmes notes).

### Démo de bout en bout validée

```
anamu generate --seed 42 --length 8 --key A --mode minor --progression i VI III VII --out demo.mid
anamu info demo.mid                     → 21 notes, 3 pistes, 4.0 s
anamu generate ... --out demo.wav       → WAV rendu
anamu analyze demo.wav --out analysis.json
        → tempo 117.5 BPM, key A minor (conf. 0.90), accords Am/F, features RMS/ZCR/centroid
anamu render demo.mid --out from-midi.wav
```

## Commandes

```bash
# tests
python3.12 -m pytest tests/ -q

# CLI (sans installation)
PYTHONPATH=src python3.12 -m anamu.cli.main <commande>
# ou après `pip install -e .` :
anamu generate --seed 42 --length 16 --key C --mode major --out out.mid
anamu analyze out.mid --out analysis.json
anamu render out.mid --out out.wav
anamu run pipeline.json --workdir .
anamu plugins
```

## Notes techniques

- Interpréteur : `/usr/bin/python3.12` (numpy 2.4.2, scipy, librosa, soundfile, pytest 9.0.2).
- `python3` (linuxbrew 3.14) n'a pas la stack scientifique → tests via `python3.12 -m pytest`.
- Pas de `mido` : codec MIDI SMF implémenté en pur Python (`anamu/io/midi.py`).
- Pas de `ruff` installé : contrôle qualité par tests + `compileall`.
- `anamu.core` symbolique sans dépendance tierce ; numpy réservé à `core.audio` et au DSP.
- Déterminisme : `random.Random(seed)` + hash SHA-256 canonique du pipeline.

## Dette / suites possibles (hors périmètre de ce chantier)

- FLAC/MP3 via adaptateurs `FormatCodec` (soundfile/librosa) — contrat prêt.
- API HTTP (`anamu.api`) — non implémentée (optionnelle dans l'architecture).
- Corpus de golden files MIR pour calibrer tempo/accords/segmentation.
- Port DSP éventuel en Rust/C derrière les mêmes Protocols.
- Revue de licence des libs DSP/ML avant adoption (cf. architecture §Risques).
