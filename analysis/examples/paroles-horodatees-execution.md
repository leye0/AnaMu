# Paroles horodatées embarquées — phrases datées dans la lecture (24 décembre 2026)

Branche `agent/cli-l1-backbeat` (fusion directe dans `main` ensuite).
Périmètre décidé par le propriétaire : **tests paroles uniquement sur
le sous-ensemble de la banque qui porte des paroles embarquées**.

## Mesure complète (banque 1000 MIDI, balayage mido)

| Catégorie | Fichiers | Part |
|---|---|---|
| Événements `lyrics` SMF embarqués (tick + texte) | **154** | 15.4 % |
| Événements `text` | 283 | 28.3 % |
| Les deux | 67 | — |
| Erreurs de lecture | 0 | — |

Événements lyrics par fichier porteur : min 60, médiane 439, max 1589.
Aveugles concernés : **14/49** (a04, a13, a35, a36, a37, a38, a43, a44,
a48, a49, a50, a53, a54, a55). Les `.txt` séparés de la banque (919)
restent sans horodatages : alignement = passe séparée, non faite ici.

## Changements

- `midi_io.py` : pour les événements de type `lyrics` uniquement, le
  champ `text` est exposé dans `features.text_events` (les autres
  types restent hashés comme avant).
- `arrangement_reading.py._lyric_phrases` : reconstruction en phrases
  datées depuis les événements triés (tick, track). Convention SMF
  bornée et déclarée dans le code : concaténation des syllabes ;
  frontière de phrase sur saut de ligne explicite dans le texte de
  l’événement ou ponctuation finale (. ! ?). Aucun alignement inventé :
  `tick_debut`/`secondes_debut` viennent du fichier.
- `cultural_elements.py` : `blocs.identification.phrases_horodatees`
  publie les phrases (texte, ticks, secondes, piste source).

## Test réel (a04, `analyse-piece --format lecture`, GM1)

- 489 événements lyrics → **83 phrases horodatées** reconstruites.
- Exemple : tick 4441 (20.9 s) « HE IS A HUSTLER, », tick 5104 (24.1 s)
  « HE'S NO GOOD AT ALL », tick 5402 « HE IS A LOSER, »…
- Rubrique 8 (paroles) du contrat minimal : couverte via le compte
  d’événements ; les phrases donnent au LLM aval de quoi écrire la
  rubrique sans inventer (chanté vs parlé reste une lecture du LLM,
  bornée par les phrases datées).

## Limites

- 85 % de la banque n’a pas de lyrics embarqués : pour eux,
  `phrases_horodatees` est vide et le compte publié reste 0 — fait du
  fichier, pas une affirmation sur la chanson.
- Les fichiers `Normalized`/`Deduped` du zip source ont perdu leurs
  meta lyrics (vérifié sur Alejandro : 0 événement, contre 32 dans le
  `Raw/Meta MIDI` tronqué) : la passe d’alignement des `.txt` reste le
  chantier pour les 85 % restants.
- La reconstruction en phrases suit la convention SMF ci-dessus ; les
  fichiers à conventions différentes peuvent produire des phrases
  plus longues ou plus courtes — les ticks restent exacts.

## Rejouer

```bash
mkdir -p analysis/.cache/lyr/tmp analysis/.cache/lyr/lock
TMPDIR=$PWD/analysis/.cache/lyr/tmp .venv/bin/python -m anamu_analysis \
  analyse-piece corpus/pop/llm-analysis-blind50/a04.mid --midi-profile gm1 \
  --format lecture --heavy-lock-dir $PWD/analysis/.cache/lyr/lock \
  --out analysis/.cache/lyr/out/a04
```
puis `payload.arrangement.lyric_phrases` dans `lecture.json`.
