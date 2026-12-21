# R45 — Validation d'acceptation : rejeu lecture seule et écoute humaine à venir

Tâche `r45-validation-acceptation-ecoute` (livraison seule). Ce document confronte chaque création produite par la campagne `r45-campagne-llm-bout-en-bout` (commit `debcf802`) à son `run-report.json` publié, sous `$TMPDIR/r45-llm-campaign/…`. Aucun rejeu réseau, aucun nouvel audio : les mix/MIDI/stems ci-dessous sont les fichiers déjà produits, relus tels quels.

**Statut final : `proposed` — en attente du verdict d'écoute humaine (ListeningReview) enregistré ensuite par le relecteur.** Aucune acceptation musicale n'est revendiquée par la commande.

## Budgets opposables publiés (confrontation)

- Symbolique chantier 44 : ≤ 2.0 s (≤ 16 créneaux ; prompts bornés à 12 mesures = 12 créneaux).
- Réanalyse chantier 43 : ≤ 60.0 s, ≤ 25 Mio, enveloppe RAM/CPU ≤ 50 %, sérialisée.
- Audio borné : ≤ 20.0 s.
- Réseau LLM : séparé, jamais imputé au symbolique ni à l'audio ; budget global d'essais = max_attempts (3) × timeout/essai publié par le run (60 s → 180 s).

## sonata-piano-c-major — Sonate pour piano seul, do majeur

- Statut du run-report : `proposed` (généré 2026-12-21T19:06:14Z, seed=45, wall total 5.823 s) ; revendication publiée : « artefacts produits et verdict humain en attente seulement ; aucune ecoute ni acceptation revendiquee ».
- Mix à écouter : `69cb942ca408af7253a5ca104f57aacb8614d92e9d1ef1fecdf049f7204f2c67` (2160944 o, 24.5 s, 2 canaux, 22050 Hz) ; extrait d'écoute : `dd63048c1cc7861a8eb1c36b53a60b71d722c75b8c830fa01c05dcba993e1924` (705644 o) ; MIDI : `88198206f3b1429ea40262f3d1dbd808f14654e83971e242ac1e5baf5bf1ac42` (358 o) ; stems : 4 fichiers WAV (voice_soprano/alto/tenor/bass_1.wav).
- Dossier de run : `/mnt/new-home/leon-linux/home/leon/projects/devagent/data/tmp/r45-llm-campaign/sonata-piano-c-major/run-report.json`.

| Étape | Statut | Wall (s) | Budget publié |
|---|---|---:|---|
| intent | ok | 2.941 | — (voir budgets ci-dessous) |
| traits | skipped | 0.004 | — (voir budgets ci-dessous) |
| plan | ok | 0.003 | 10.0 s within=True |
| symbolic | ok | 0.185 | 2.0 s within=True |
| reanalyse | ok | 1.726 | 60.0 s within=True |
| facade | ok | 0.141 | 60.0 s within=True |
| critique | ok | 0.058 | 30.0 s within=True |
| audio | ok | 0.553 | 20.0 s within=True |
| review | ok | 0.205 | — (voir budgets ci-dessous) |

- Attendu du prompt : forme `sonata`, tonique `C`, mode `major`, instrumentation ['piano'].
- Intent validé publié : forme `sonata`, tonalité `{'mode': 'major', 'tonic': 'C'}`, instrumentation `['piano']`, lockings `{}`.
- Intent LLM : mode=`llm`, provider=`openrouter`, modèle=`openai/gpt-4o-mini`, essais=3 max, timeout/essai=60.0 s, budget global=180.0 s, essai sélectionné=1, prompt_sha256=`ba3a34c7d892863fb253f24e658f845018019219ed4c3f9fc67a5d1a1e2467f4`, intent_sha256=`3bde36b5cce5ed0adb1ed2845f0e267f6996bf57de4174ae7134fcbc07f5176b`.
- Temps réseau LLM (étape intent, hors budget symbolique) : 2.941 s (budget global d'essais 180.0 s).
  - essai 1 : outcome=`accepted` selected=True erreurs=[] sortie_sha256=`3a569a2ee7d222a3…` (368 car., tronquée=False).
- Critique publiée : statut=`ok` blocking=[] gaps=[] (aucune note bloquante consignée ; le verdict musical reste l'écoute humaine).

## free-trio-d-dorian — Forme libre, trio violon/violoncelle/piano, ré dorien

- Statut du run-report : `proposed` (généré 2026-12-21T19:06:23Z, seed=45, wall total 9.157 s) ; revendication publiée : « artefacts produits et verdict humain en attente seulement ; aucune ecoute ni acceptation revendiquee ».
- Mix à écouter : `96cabe7f699aaa701c41e1f0df3e6e535941e697c92e0511c89d1f971adc432a` (2160944 o, 24.5 s, 2 canaux, 22050 Hz) ; extrait d'écoute : `b73853d23b4a838cae57e7995263e1280e3a0b02a7586bfaf2530b2589e191c7` (705644 o) ; MIDI : `bb0ea90288db2dc164b36802b99be195f19b135072b6c230e49be592fcf89097` (358 o) ; stems : 4 fichiers WAV (voice_soprano/alto/tenor/bass_1.wav).
- Dossier de run : `/mnt/new-home/leon-linux/home/leon/projects/devagent/data/tmp/r45-llm-campaign/free-trio-d-dorian/run-report.json`.

| Étape | Statut | Wall (s) | Budget publié |
|---|---|---:|---|
| intent | ok | 6.209 | — (voir budgets ci-dessous) |
| traits | skipped | 0.009 | — (voir budgets ci-dessous) |
| plan | ok | 0.091 | 10.0 s within=True |
| symbolic | ok | 0.036 | 2.0 s within=True |
| reanalyse | ok | 1.949 | 60.0 s within=True |
| facade | blocked | 0.173 | 60.0 s within=True |
| critique | ok | 0.003 | 30.0 s within=True |
| audio | ok | 0.666 | 20.0 s within=True |
| review | ok | 0.016 | — (voir budgets ci-dessous) |

- Attendu du prompt : forme `free`, tonique `D`, mode `dorian`, instrumentation ['cello', 'piano', 'violin'].
- Intent validé publié : forme `free`, tonalité `{'mode': 'dorian', 'tonic': 'D'}`, instrumentation `['cello', 'piano', 'violin']`, lockings `{}`.
- Intent LLM : mode=`llm`, provider=`openrouter`, modèle=`openai/gpt-4o-mini`, essais=3 max, timeout/essai=60.0 s, budget global=180.0 s, essai sélectionné=2, prompt_sha256=`fbabf3746cccfd85a06471530c0020ac0cc3473eb2965db64a9107fcaa983705`, intent_sha256=`6d47a78811a412d9d732c7aecdf5dcea8515e58f7656a3782ad0191cdc073549`.
- Temps réseau LLM (étape intent, hors budget symbolique) : 6.209 s (budget global d'essais 180.0 s).
  - essai 1 : outcome=`rejected` selected=False erreurs=['style_frame: texte vide interdit — chaîne non vide attendue'] sortie_sha256=`d5209b6d67c85a14…` (396 car., tronquée=False).
  - essai 2 : outcome=`accepted` selected=True erreurs=[] sortie_sha256=`17369066fc27c50b…` (456 car., tronquée=False).
- Critique publiée : statut=`ok` blocking=[] gaps=[] (aucune note bloquante consignée ; le verdict musical reste l'écoute humaine). Étape facade `blocked` conservée telle quelle (jamais promue en `ok`) : « specification d'intention invalide: harmonic intent requires 1–64 constraints ».

## binary-voices-g-mixolydian — Pièce binaire vocale (soprano/alto) et piano, sol mixolydien

- Statut du run-report : `proposed` (généré 2026-12-21T19:06:29Z, seed=45, wall total 5.606 s) ; revendication publiée : « artefacts produits et verdict humain en attente seulement ; aucune ecoute ni acceptation revendiquee ».
- Mix à écouter : `a710f9585ffebaf81d203a09f12208198bcffc82d5ce99ec7caf77ae0b79e737` (2160944 o, 24.5 s, 2 canaux, 22050 Hz) ; extrait d'écoute : `bca004419af71bfe3852843b7d118ba95130bb9478398e9dffab001556f3ae3c` (705644 o) ; MIDI : `6329f42d0131fa97bb5142af68232da60052c3d3024097aaa2264b2f36276d00` (358 o) ; stems : 4 fichiers WAV (voice_soprano/alto/tenor/bass_1.wav).
- Dossier de run : `/mnt/new-home/leon-linux/home/leon/projects/devagent/data/tmp/r45-llm-campaign/binary-voices-g-mixolydian/run-report.json`.

| Étape | Statut | Wall (s) | Budget publié |
|---|---|---:|---|
| intent | ok | 3.046 | — (voir budgets ci-dessous) |
| traits | skipped | 0.004 | — (voir budgets ci-dessous) |
| plan | ok | 0.075 | 10.0 s within=True |
| symbolic | ok | 0.041 | 2.0 s within=True |
| reanalyse | ok | 1.782 | 60.0 s within=True |
| facade | blocked | 0.131 | 60.0 s within=True |
| critique | ok | 0.003 | 30.0 s within=True |
| audio | ok | 0.507 | 20.0 s within=True |
| review | ok | 0.013 | — (voir budgets ci-dessous) |

- Attendu du prompt : forme `binary`, tonique `G`, mode `mixolydian`, instrumentation ['piano', 'voice_alto', 'voice_soprano'].
- Intent validé publié : forme `binary`, tonalité `{'mode': 'mixolydian', 'tonic': 'G'}`, instrumentation `['piano', 'voice_alto', 'voice_soprano']`, lockings `{}`.
- Intent LLM : mode=`llm`, provider=`openrouter`, modèle=`openai/gpt-4o-mini`, essais=3 max, timeout/essai=60.0 s, budget global=180.0 s, essai sélectionné=1, prompt_sha256=`49f9109d9a6155378a69a1fb8795ddd376d0e4fe72d7b51d00de9569b44b4a74`, intent_sha256=`1cca76e08bcd866684a6dd9b53a38fdefa0e8c7b519d858de735d581e2f2907d`.
- Temps réseau LLM (étape intent, hors budget symbolique) : 3.046 s (budget global d'essais 180.0 s).
  - essai 1 : outcome=`accepted` selected=True erreurs=[] sortie_sha256=`f4adf384709af137…` (369 car., tronquée=False).
- Critique publiée : statut=`ok` blocking=[] gaps=[] (aucune note bloquante consignée ; le verdict musical reste l'écoute humaine). Étape facade `blocked` conservée telle quelle (jamais promue en `ok`).

## invalide-volontaire-reessai — invalide-volontaire-reessai

- Statut du run-report : `proposed` (généré 2026-12-21T19:07:36Z, seed=45, wall total 4.153 s) ; revendication publiée : « artefacts produits et verdict humain en attente seulement ; aucune ecoute ni acceptation revendiquee ».
- Mix à écouter : `a710f9585ffebaf81d203a09f12208198bcffc82d5ce99ec7caf77ae0b79e737` (2160944 o, 24.5 s, 2 canaux, 22050 Hz) ; extrait d'écoute : `bca004419af71bfe3852843b7d118ba95130bb9478398e9dffab001556f3ae3c` (705644 o) ; MIDI : `6329f42d0131fa97bb5142af68232da60052c3d3024097aaa2264b2f36276d00` (358 o) ; stems : 4 fichiers WAV.
- Dossier de run : `/mnt/new-home/leon-linux/home/leon/projects/devagent/data/tmp/r45-llm-campaign/invalide-volontaire-reessai/run-report.json`.

| Étape | Statut | Wall (s) | Budget publié |
|---|---|---:|---|
| intent | ok | 0.001 | — (voir budgets ci-dessous) |
| traits | skipped | 0.026 | — (voir budgets ci-dessous) |
| plan | ok | 0.234 | 10.0 s within=True |
| symbolic | ok | 0.034 | 2.0 s within=True |
| reanalyse | ok | 2.784 | 60.0 s within=True |
| facade | blocked | 0.173 | 60.0 s within=True |
| critique | ok | 0.003 | 30.0 s within=True |
| audio | ok | 0.879 | 20.0 s within=True |
| review | ok | 0.014 | — (voir budgets ci-dessous) |

- Écart nommé (jamais promu) : le `run-report.json` publié de ce cas (étape intent `structured`, essais consignés = 0) ne persiste pas la trace du transport factice ; les walls ci-dessus (relus dans ce run-report) diffèrent de ceux de la synthèse de campagne précédente (intent 0.0 s, plan 0.063 s, symbolic 0.031 s, reanalyse 1.715 s, facade 0.158 s, audio 0.513 s, review 0.042 s) — le dossier sur disque a été régénéré après cette synthèse, sans que les budgets soient dépassés. La trace ci-dessous est celle attestée par la synthèse de campagne précédente (transport factice déterministe, 2 appels, plafond `MAX_ATTEMPTS=3`, essai sélectionné=2, Intent corrigé sha256=`6f7cf9031daa52d557ca0dc89a2d8af1fb7567acd04f31fca2cfc0c6cb526665`, forme `binary`, instrumentation `['piano', 'voice_alto', 'voice_soprano']`, tonalité G mixolydien, lockings `{'form': 'binary'}`) et rejouable en lecture seule par le mode `--acceptance` du script (validation noyau, aucun réseau, aucun `compose()`) : essai 1 `rejected` avec motifs nommés (`instrumentation: liste non vide de chaînes attendue…`, `lockings.tonality.tonic: champ non verrouillable inconnu…`, sortie sha256=`efd85a7ef4a9cbc8…`, 359 car.) puis essai 2 `accepted`/selected (sortie sha256=`b3d995e9f51b49ff…`, 387 car.). Le hors-schéma n'a jamais été exécuté ; seul l'Intent corrigé publié (`intent.json` : forme `binary`, G mixolydien, `['piano', 'voice_alto', 'voice_soprano']`, lockings `{'form': 'binary'}`) a été mené jusqu'à l'audio ci-dessus. Cet écart est nommé comme limite non persistée, non comme preuve supplémentaire.

## Écoute humaine (ListeningReview) — à enregistrer par le relecteur

- Fichiers à écouter : les `mix.wav` (24,5 s, 2 canaux, 22050 Hz) et `extrait-ecoute.wav` des 4 dossiers ci-dessus, au regard de l'intention validée publiée par création (forme, tonalité/mode, instrumentation, 12 mesures). Ordre de lecture suggéré : sonata-piano-c-major → free-trio-d-dorian → binary-voices-g-mixolydian → invalide-volontaire-reessai (ce dernier partage le même mix/MIDI que binary-voices-g-mixolydian : même Intent corrigé, même seed 45).
- Critères du relecteur : chaque pièce est musicalement acceptable comme proposition du moteur au regard de l'intention publiée — aucune note bloquante, cadence/conduite conformes aux critères déclarés ; le cas invalide volontaire doit bien apparaître rejeté puis corrigé par réessai borné avec trace ; les temps publiés doivent correspondre aux budgets opposables et aux run-report.json joints.
- La commande n'enregistre **aucun** verdict : la ligne `ListeningReview` reste à remplir par le relecteur humain après écoute (`proposed` jusqu'à ce verdict explicite).
- Limite d'écoute nommée : la facade `blocked` (3 créations) et le mode modal (`voicing direct depuis tonal Chord.stack, non relu par check_voice_leading`, consigné dans les limites des run-reports dorien/mixolydien) sont des faits publiés à juger à l'écoute, pas des échecs d'audio : critique `ok`/blocking=[] partout, audio `ok` partout.

## Limites non prouvées (nommées, jamais promues)

- Écoute : non effectuée par cette tâche (livraison seule) ; aucun verdict musical n'est revendiqué. Qualité avant écoute non prouvée.
- Réseau/modèle : seuls provider/modèle publiés par la campagne d'origine (`openrouter` / `openai/gpt-4o-mini`) sont prouvés ; tout autre modèle/endpoint reste non prouvé. Le rejeu d'acceptation n'appelle ni réseau ni LLM.
- Cas invalide : la trace transport n'est pas persistée dans le run-report publié du dossier régénéré ; elle est attestée par la synthèse de campagne précédente et rejouable par `--acceptance` (voir écart nommé ci-dessus).
- Temps : publiés par étape dans les run-reports relus, sur la machine de la campagne d'origine ; le rejeu d'acceptation ne mesure aucun temps de génération nouveau.
- Étape facade `blocked` sur 3 créations : statut conservé tel quel dans les run-reports publiés (jamais promu en `ok`) ; l'audio, la critique et la revue publiés restent les pièces soumises à écoute.

Contrôles de campagne relus : {'sonata-piano-c-major': 'complet et conforme', 'free-trio-d-dorian': 'complet et conforme', 'binary-voices-g-mixolydian': 'complet et conforme', 'invalide-volontaire-reessai': 'complet et conforme'}.
