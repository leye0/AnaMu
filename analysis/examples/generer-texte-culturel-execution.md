# Générateur LLM aval — paquet culturel → prose type Gemini (24 décembre 2026)

Branche `agent/cli-l1-backbeat` (fusion directe dans `main` ensuite).
Outil : `corpus/pop/tools/generer_texte_depuis_culturel.py`.
Modèle testé : `google/gemini-4-carbon` (même que les aveugles de
référence), via OpenRouter, streaming SSE explicite.

## Contrat

- **Aveugle** : aucun titre, artiste ou métadonnée identifiante n’est
  envoyé ; entrée unique = le JSON culturel borné du moteur.
- **Gabarit 10 rubriques** du §3.1 de `new_chantiers.md`.
- **Garde-fous écrits dans le prompt** : chaque affirmation renvoie à
  un fait du paquet (span/effectif/statut) ; rubrique non couverte →
  limite nommée ; programmes GM = déclarés ; piste ≠ voix chantée
  sans paroles horodatées ; centres concurrents présentés, densité
  encodée ≠ climax perçu.
- Sidecar `.json` : modèle, prompt, octets du paquet, usage, durée.
  Le paquet culturel entrant est cité par chemin (jamais son contenu
  identifiant).

Note d’exploitation : sans `stream: true`, OpenRouter renvoie une
réponse JSON unique dont le parseur ligne-à-ligne ne capture rien
(0 caractère mesuré au premier essai) ; le générateur force le
streaming SSE comme le runner aveugle historique.

## Test réel a19 (paquet 130 891 octets, 10/10 rubriques)

Sortie : `corpus/pop/genre/analyses-depuis-culturel/a19-depuis-culturel.md`
(30 042 caractères, 163 s, coût 0.248 $ — 52 341 tokens d’entrée dont
50 284 en cache).

Confrontation à l’aveugle Gemini existante (`a19.md`, audio joint) :

| Sujet | Aveugle Gemini (audio) | Depuis culturel (moteur) | Verdict |
|---|---|---|---|
| Structure datée | Intro A/B/C, couplets, pré-refrains, refrains doubles datés | Passages datés + préparations + hypothèses à rôles concurrents (refrain/section instrumentale/couplet), mêmes frontières aux ±10 s près | **soutenu** aux frontières ; les noms de sections restent des hypothèses nommées, pas des faits |
| Harmonie refrain | G–D–A–Bm, « VI–III–VII–i en Si mineur », cadences plagales | G–D–A–F♯m, centre tranché **Ré majeur** (IV–I–V–iii, appui basse 547) **et** concurrent Si mineur (bVI–bIII–bVII–v) conservé ; « pas une cadence prouvée » | **partiel/divergent tracé** : même boucle, centre opposé mais chiffré et motivé (appui de basse), alternatives explicites |
| Backbeat | « caisse claire sur 2 et 4 », kit décrit à l’oreille | Trait L1 : 86/95 mesures, ratio 0.9053, spans exacts, interruptions localisées | **soutenu et plus précis** (effectifs et interruptions datées) |
| Orchestration | saxophone chant principal, flûte, chœurs, piano du pont… | Programmes GM déclarés par piste (noms GM1), rôles non affirmés | **partiel** : inventaire exact, rôles/inference chant non revendiqués (limite) |
| Paroles | « audio strictement instrumental » | 0 événement lyrics lu → limite nommée | **soutenu** (même conclusion, sourcée fichier) |
| Climax | « 04:15–04:35, saturation spectrale » | Densité datée + conditionnel explicite | **partiel** : densité soutenue, climax perçu non affirmé |

Aucun fait absent du paquet n’a été introduit dans les sections
relues (structure, harmonie, groove) : les horaires, effectifs et
statuts cités proviennent du paquet ; les divergences visibles
(centre tonal, noms de sections) sont des lectures concurrentes
conservées dans le paquet lui-même.

## Limites

- Un seul test réel (a19, sans paroles embarquées) : le bloc paroles
  horodatées n’a pas encore été exercé bout en bout par le générateur
  (a04 est le cas suivant naturel).
- Le coût d’entrée est dominé par le paquet (~130 Ko) ; le cache
  fournisseur réduit fortement sur répétitions du même paquet.
- La confrontation complète affirmation-par-affirmation (grille des
  49) de la prose générée reste à automatiser : comparaison manuelle
  ci-dessus sur 3 rubriques.

## Rejouer

```bash
mkdir -p analysis/.cache/llmgen/tmp analysis/.cache/llmgen/lock
TMPDIR=$PWD/analysis/.cache/llmgen/tmp .venv/bin/python -m anamu_analysis \
  analyse-piece corpus/pop/llm-analysis-blind50/a19.mid --midi-profile gm1 \
  --format lecture --heavy-lock-dir $PWD/analysis/.cache/llmgen/lock \
  --out analysis/.cache/llmgen/out/a19
.venv/bin/python corpus/pop/tools/generer_texte_depuis_culturel.py \
  analysis/.cache/llmgen/out/a19/lecture.json --code a19
```
