# Génération homogène depuis brief musical — 49/49 + confrontation (24 décembre 2026)

Suite directe de `generer-texte-culturel-execution.md`, qui documentait
le premier essai (JSON brut envoyé à Gemini Carbon, 34 pièces, 10.15 $).
Cette itération remplace ce pipeline fautif — le LLM recevait un dump
de données du moteur et parlait « ticks, canaux, programmes MIDI » —
par le contrat corrigé, validé pièce par pièce (a01, puis a04 avec
paroles) avant le batch complet.

## Le brief musical déterministe

`analysis/anamu_analysis/musical_brief.py` transforme le paquet
culturel en **texte anglais lisible**, sans aucun appel LLM :

- la **musique est le sujet** (« Duration 2:48. Tempo 40 BPM. Meter
  4/4. A bright synth lead enters at 0:00 ») — jamais le fichier :
  zéro occurrence de `file` ou `declared` dans le brief (vérifié par
  script sur a01/a04/a19) ;
- temps en mm:ss seulement ; zéro tick, canal, numéro de programme,
  hash, nom de champ ou de détecteur ;
- accords traduits en anglais (« F#/Gb minor »), centres concurrents
  conservés, fonctions locales conditionnelles ;
- batteries nommées en langage courant (grosse caisse, caisse claire,
  charleston), densités qualitatives relatives ;
- **paroles horodatées incluses** pour les pièces qui en portent
  (phrases citées avec leur heure ; les textes de crédit contenant un
  courriel sont filtrés) ;
- limites réécrites en phrases musicales (« The music carries no
  sung words », « Note spelling is not recovered »).

Taille du brief : ~4.5–12 Ko, contre ~130 Ko de JSON culturel.

## Prompt v2.1 et modèle

`generer_texte_depuis_culturel.py` (batch : `generer_texte_batch.py`) :
prompt anglais verrouillé — interdiction explicite des mots internes
dont `file` et `declared`, sons nommés directement, fait du brief ou
limite nommée. Modèle par défaut : **`meta/muse-ember-1.1`** (rédaction
texte seul ; Carbon reste réservé aux analyses audio d’origine, où sa
capacité auditive est pertinente). Le batch initial en Carbon (34
pièces, 10.15 $) est abandonné et remplacé intégralement.

## Résultats mesurés (49/49)

- Génération : **49/49** en Muse Ember, 4 workers, zéro erreur ;
  coût total mesuré des sidecars : **0.067 $** (contre 10.15 $ pour
  les 34 en Carbon/JSON).
- Scan des mots bannis sur les 49 proses : **aucun** tick/canal/
  programme/hash/`file`/`declared`. Deux hits bénins : « observations »
  au sens générique (a15) et « track » cité dans des paroles (a53).
- Paroles : **14 pièces** avec phrases horodatées au brief
  (a04 83, a13 91, a35 58, a36 87, a37 82, a38 88, a43 95, a44 7,
  a48 36, a49 68, a50 90, a53 122, a54 35, a55 38) ; les phrases du
  brief se retrouvent citées dans la prose générée.

## Confrontation déterministe (49/49, aucun appel LLM)

Sorties : `corpus/pop/genre/confrontation-generations.json`,
`analysis/examples/confrontation-generations-execution.md`.

| Métrique | Valeur |
|---|---|
| Rubriques communes (moy.) | 10.0 / 10 |
| Horodatages : rappel / précision (±15 s) | 0.963 / 0.972 |
| Tempo : concordant / équivalent niveau / divergent | 32 / 7 / 10 |
| Accords nommés : rappel moyen | 0.444 |
| Paroles : pièces / couverture lexicale moyenne | 14 / 0.898 |
| Proxy invention : pièces flaggées | 21 (terme unique « synthe », anglicisme générique) |

Lecture honnête : la prose Muse/brief est plus courte que les
références audio (6–13 Ko contre ~10–30 Ko) et nomme moins d’accords
explieitement (rappel 0.444, contre 0.684 pour la série Carbon/JSON
abandonnée sur 34 pièces) ; en revanche les frontières datées, le
tempo (39/49 concordant ou équivalent de niveau) et les paroles sont
soutenus au même niveau. Les divergences de tempo restantes sont des
niveaux écrit/perçu (ex. a19 : 96–99 écrits contre 122 perçus).

## Rejouer

```bash
mkdir -p analysis/.cache/gen49/tmp analysis/.cache/gen49/lock
TMPDIR=$PWD/analysis/.cache/gen49/tmp .venv/bin/python -m anamu_analysis \
  analyse-piece corpus/pop/llm-analysis-blind50/a19.mid --midi-profile gm1 \
  --format lecture --heavy-lock-dir $PWD/analysis/.cache/gen49/lock \
  --out analysis/.cache/gen49/out/a19
.venv/bin/python corpus/pop/tools/generer_texte_batch.py --workers 4
.venv/bin/python corpus/pop/tools/confronter_generations.py
```
(le batch saute les sorties existantes de plus de 1000 caractères ;
supprimer un couple `.md`/`.json` pour régénérer une pièce.)
