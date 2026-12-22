# R51 — Piece jazz/blues bout en bout

- Verdict : promue aux seuils du profil (grille, walking, comping, swing ecrit, motif relus dans le MIDI committé).
- Commande : `timeout 600 python3 analysis/validation/r51_campaign_jazz_blues.py` (worker sequentiel, seed 7, `no_llm=True`, timeout 300 s, sorties $TMPDIR puis copies uniques).
- Statut compose() : `proposed` ; critique : `ok`.

## Grille et contenu relu dans le MIDI committé

- Suite de degres : I I I I IV IV I I V V I V I I I I IV IV I I V V I V I I I I IV IV I I V V I V.
- Accords distincts (3) : I7, IV7, V7.
- Erreurs grille plan/MIDI par mesure : [].
- generic_unproven par section : {'S1': [], 'S2': [], 'S3': []} (total 0).
- Walking bass : 144 notes, couverture 1.00 des temps, erreurs [].
- Comping : 72 onsets distincts, offsets [320] ticks, par section {'S1': 24, 'S2': 24, 'S3': 24}, erreurs [].
- Swing ecrit two_to_one : paires {'S1': 24, 'S2': 24, 'S3': 23}, medianes {'S1': '2/1', 'S2': '2/1', 'S3': '2/1'}, erreurs [].
- Motif `motif.exact_recurrence` : theme [64, 64, 64, 64, 63, 63, 64, 64, 65, 65, 64, 65], improvisation [70, 70, 70, 70, 69, 69, 70, 70, 71, 74, 70, 74], retour [64, 64, 64, 64, 63, 63, 64, 64, 65, 65, 64, 65].
- Diversite : {'hauteurs_distinctes_par_piste': {'double_bass_1': 19, 'piano_1': 10, 'violin_1': 7}, 'notes_par_piste': {'double_bass_1': 144, 'piano_1': 144, 'violin_1': 36}, 'onsets_distincts_total': 216}.

## Rendu Timidity (sha-verifié)

- SHA-256 entree du mix = MIDI committé : `6f8521dce656001635129901491f15d7506d084e392c33e25c7e813de116808e` == `6f8521dce656001635129901491f15d7506d084e392c33e25c7e813de116808e`.
- SHA-256 sortie du mix = WAV committé : `608104705cb49fe43fec0ff8c25e7f2cd9772f0813d2e6ef4f4d483798375c57`.
- Stems hashes : {'double_bass_1': '29dbee44652cd8c07d53506ee2848689cd45e6cfe4f92322d7a93174e0712038', 'piano_1': '583957fca99f2b3186e1874bddd5d951148d4c897e580032f905e44cebcdb32b', 'violin_1': '2e42d6f9e2677794e66b4ad398f2319808592ba10c6e968bb26593a669ceb1d8'}.

## Temps par etape vs budgets publies

- `audio` : ok, 3.287 s (budget 20.0 s, within_budget=True).
- `critique` : ok, 0.126 s (budget 30.0 s, within_budget=True).
- `facade` : skipped, 0.01 s (budget 60.0 s, within_budget=True).
- `intent` : ok, 0.0 s (budget None s, within_budget=None).
- `plan` : ok, 0.062 s (budget 10.0 s, within_budget=True).
- `reanalyse` : skipped, 0.0 s (budget None s, within_budget=None).
- `review` : ok, 0.099 s (budget None s, within_budget=None).
- `symbolic` : ok, 0.301 s (budget 5.0 s, within_budget=True).
- `traits` : skipped, 0.004 s (budget None s, within_budget=None).

## Limites

- Swing percu jamais infere : seuls les rapports de ticks (320/160 a PPQ 480) relus dans le MIDI sont publies.
- Aucune ecoute humaine revendiquee par cette commande ; le WAV est la conversion Timidity/SoundFont du MIDI committé (backend midi-reel).
- Correctif d'integration de la critique (composition_generation.py) : les lignes comping, deja exclues de la partition par la generation, sont exclues de la relecture de partition, et leurs creneaux deplaces aux contretemps sont relus par union exacte de classes du creneau contre la dominante planifiee.
