# AnaMu

Système d'analyse et de création musicale algorithmique.

- Modèle musical pur (`anamu.core`) : Score / Track / Event / TimeMap
- Analyse MIR (`anamu.analysis`) : tempo, beats, tonalité, accords, segments, features
- Génération (`anamu.generation`) : Markov, harmonie, rythme, règles — déterministe par seed
- Rendu (`anamu.render`) : synthèse oscillateur/ADSR, mixage, export WAV
- I/O (`anamu.io`) : WAV, MIDI SMF, JSON Score
- Pipeline (`anamu.pipeline`) : cache par hash, manifeste de run
- CLI : `anamu analyze | generate | render | run | plugins | info`

## Démarrage

```bash
python3.12 -m pytest tests/ -q                          # 80 tests
PYTHONPATH=src python3.12 -m anamu.cli.main plugins
PYTHONPATH=src python3.12 -m anamu.cli.main generate --seed 42 --length 16 --key C --mode major --out out.mid
PYTHONPATH=src python3.12 -m anamu.cli.main analyze out.mid --out analysis.json
```

Voir `architecture.md` et `avancement.md` pour le détail.
