# Avancement — AnaMu

**Projet :** AnaMu — système d'analyse et de création musicale algorithmique
**Date :** 2026-12-19
**Statut global :** PLANNED — découpage des chantiers effectué, aucune implémentation encore.

## Chantiers

| # | Titre | Brief | Priorité | Statut |
|---|---|---|---|---|
| 1 | Socle technique & qualité | `pyproject.toml`, packaging, ruff, pytest, CI minimale, config/logging, arborescence `src/anamu`. | 1 | À faire |
| 2 | Cœur du modèle musical (`core`) | `Score`, `Track`, `Event`, `TimeMap`, `AnalysisResult`, `GenerationSpec` + tests de propriétés (conversions temporelles, invariants). Aucune lib DSP. | 1 | À faire |
| 3 | I/O & formats (`io`) | Lecture/écriture WAV/FLAC (soundfile), MIDI (mido), sniffing de format, round-trips sur golden files. Dépend de `core`. | 2 | À faire |
| 4 | Moteur d'analyse (`analysis`) | Plugins `Analyzer` versionnés : tempo, beats, tonalité, accords, segmentation, features. DSP isolé dans les adaptateurs. | 2 | À faire |
| 5 | Moteur de génération (`generation`) | `Generator` : aléatoire contrôlé (seed), chaînes de Markov, règles harmoniques/rythmiques, interface prête pour ML. Dépend de `core`. | 2 | À faire |
| 6 | Rendu & synthèse (`render`) | `Renderer` : MIDI→audio (synthé simple/échantillonneur), mixage basique, export WAV. Dépend de `core` + `io`. | 3 | À faire |
| 7 | Pipeline & orchestration (`pipeline`) | Enchaînement analyse → génération → rendu, cache par hash, manifeste de run, reproductibilité. Dépend des contrats uniquement. | 3 | À faire |
| 8 | Interfaces (`cli`) | CLI `anamu analyze\|generate\|render\|run`, sortie artefacts, verbeux/JSON. Chantier d'intégration final. | 3 | À faire |

## Dépendances / parallélisation

- Chantiers 1–3 : socle, parallélisables entre eux (2 et 3 nécessitent 1 pour le packaging).
- Chantiers 4, 5, 6 : indépendants entre eux via les contrats (`Analyzer`, `Generator`, `Renderer`) ; nécessitent 2 (+ 3 pour `render`).
- Chantiers 7–8 : intègrent les contrats, sans dépendre des choix internes de 4–6.

## Notes

- Découpage repris de `architecture.md` (section « Découpage recommandé en chantiers »).
- `goal.md` décrit le projet comme « avancé » alors que le workspace était vierge ; l'architecture est donc une architecture de construction.
