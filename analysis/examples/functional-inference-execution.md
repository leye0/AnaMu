# Inférence fonctionnelle académique — centre tranché et degrés (23 décembre 2026)

Branche `agent/cli-l1-backbeat`. Décision propriétaire : les interdictions
de promouvoir une collection en fonction sont levées **quand les
conditions des cours sont réunies** ; sinon `indetermine` motivé, jamais
inventé. Module : `analysis/anamu_analysis/functional_inference.py`
(`anamu.functional-inference/1`), branché dans `musical_reading()` en
additif (échec → `cycles: []` + limite nommée, lecture inchangée) et
publié dans le paquet culturel (`blocs.inference_fonctionnelle`).

## Paroles : ce qui existe réellement

- Banque 1000 : **919 fichiers lyrics séparés** (`banque-1000/lyrics/*.txt`,
  texte brut sans horodatages) ; couverture chiffrée sur 95 items du
  manifeste (médiane 1.025). Les `.txt` ne portent **aucune date** :
  l’alignement syllabique exige une passe distincte (non faite ici).
  événement texte. Aucune parole embarquée dans ces deux fichiers.
- Le trait L1 `texture.paroles_alignees` encode déjà la présence bornée
  via `event_inventory` ; `vocal.text_alignment` reste sans détecteur.

Donc : la présence de paroles est publiée honnêtement (compte au
fichier), l’alignement reste une limite nommée — pas un silence.

## Règles encodées (cours, pas d’invention)

Sources citées dans la sortie (`sources_cours`, path+heading) :

- **CM-211 Q1** — centre candidat depuis les basses + armure notée +
  cadences ; degrés romains comparés ; dominante préparatoire vs accord
  de passage au même contenu de hauteurs.
- **HR-214 Q2** — comparer les collections, examiner fin de phrase,
  accent et maintien de la basse avant d’inférer un centre ; la
  collection seule n’établit pas le centre.
- **AR-111 Q3** — une fonction dépend de ce qui précède **et** suit.
- **concepts.json `harmony.function`** — un V–I en classes ne prouve
  pas une cadence ; l’orthographe peut être indispensable.

Application : pour chaque cycle harmonique du moteur, les centres
conditionnels déjà émis sont départagés par l’**appui de basse
persistante** (compte des runs dont la touche la plus grave égale la
tonique du centre). Centre unique ou appui strictement supérieur →
tranché, degrés romains publiés, fonctions locales par accord
(dominante préparatoire / tonique-arrivée-possible / accord du centre /
hors collection). Égalité ou aucun centre → `indetermine` avec le
motif exact (quintes sans tierce, centres concurrents à appui égal).

## Résultats mesurés (lecture rapide, GM1)

| Pièce | Cycle | Statut | Centre tranché | Degrés |
|---|---|---|---|---|
| a19 | G–D–A–F♯m (piste 5/canal 5) | tranché | Ré majeur (appui basse 547 runs > Si 364) | IV–I–V–iii |
| a19 | 3 cycles en quintes sans tierce | indetermine | — | motif : pas de tierce à inventer |

Contre Gemini a19 (« Si mineur, VI–III–VII–i ») : notre règle tranche
**Ré majeur** parce que la basse persistante favorise Ré — lecture
concurrente légitime, alternatives conservées dans `centres_concurrents`
avec leurs appuis, pas effacées. Gemini et AnaMu divergent sur le
centre, mais tous deux nomment désormais un centre et des degrés ;
la divergence est traçable (appui de basse) plutôt qu’oraculaire.

tranché ne couvre que le pôle Ré–Mi (La majeur, IV–V). Le pôle
B–F♯–E n’a pas de famille harmonique en scope lecture (limite
§3.4 déjà connue) : pas de degrés publiés pour lui, plutôt qu’une
invention.

## Limites assumées

- Orthographe/enharmonie : classes de hauteurs seulement (le MIDI ne
  porte pas la graphie) — `Fa♯/Sol♭` reste affiché comme alternative.
- Armure : les `key_signature` présents sont comptés comme événements,
  leur contenu n’est pas reproduit (contrat `midi_io`) — un départage
  par armure reste possible en exposant `sharps/flats` du fichier.
- Alignement des paroles : non validé (voir ci-dessus).
- Une tonique d’arrivée n’est pas une cadence prouvée : les fonctions
  locales le disent (« arrivée possible »), `harmony.cadence` reste
  sans détecteur de clôture de phrase.

## Rejouer

```bash
mkdir -p analysis/.cache/fonc/tmp analysis/.cache/fonc/lock
TMPDIR=$PWD/analysis/.cache/fonc/tmp .venv/bin/python -m anamu_analysis \
  analyse-piece corpus/pop/llm-analysis-blind50/a19.mid --midi-profile gm1 \
  --format lecture --heavy-lock-dir $PWD/analysis/.cache/fonc/lock \
  --out analysis/.cache/fonc/out2/a19
```
puis lire `payload.functional_inference.cycles[0]` dans `lecture.json`.
