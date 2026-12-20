# Gestes plagaux candidats — validation h32 (chantier 32)

## Contrat

`functional_units.py` émet des `plagal_unit_candidate` bornés : une préparation de degré 2 ou 4 observée vers une tonique arrondie au grave (`tonic_in_bass`, `arrival_bass_pc`), avec cible explicite (`target_pc` = `tonic_pc`), mode, intervalles de basse de la préparation et `principal_dominant_index: null`. Aucun candidat ne revendique cadence, phrase ou clôture : `cadence`, `phrase_boundary` et `closure` valent `not_established` sur chaque ligne. La classification cadentielle plagale de `analysis/anamu/domains/harmony/cadences.py` (verdict `CadenceKind.PLAGAL`) n'est pas dupliquée : ici, seule une paire préparation→tonique candidate est décrite. La même relation bornée pourra évaluer une réalisation proposée en composition sans produire de verdict cadentiel.

Deux ancrages, même exclusion (aucune dominante dont la cible attendue est la tonique d'arrivée ne doit siéger à l'ancre de préparation) :

- **entouré** (`surrounding_tonic`) : tonique – IV/ii – tonique sur trois ancrages liés ;
- **isolé** (`isolated_preparation_tonic`) : IV/ii – tonique sur deux ancrages liés, tonique au grave, degré préparatoire observé, cible explicite. La paire est supprimée si l'ancre tonique appartient déjà à une unité fonctionnelle d'un autre centre (y compris comme dominante principale — le cas de la sixte-quarte cadentielle), si elle se lit comme prédominante (degré 2/4) vers la cible de la dominante immédiatement suivante dans un autre centre, si l'ancre de préparation est une dominante principale ailleurs, ou si elle termine un candidat plagal antérieur (pas de réinterprétation en chaîne dans un nouveau centre).

## CM-211 — les trois candidats entourés existants, localisés

Fichier `docs/courses/berklee/CM-211/six-quartes-trois-fonctions.mid` (blob vérifié par le script h32). Le parcours h29 est inchangé : **4 unités fonctionnelles + 3 plagaux = 7**, avant et après les ancres-pont ; le script h29 rejoué donne toujours 24→33 unités et 45→63 formules sur son lot. Aucun écart de compte à motiver pour CM-211.

| Ticks | Ancrages (PPQ 480) | Lecture | Qualification |
|---|---|---|---|
| 24960–28800 | I `[48,55,64,72]` – ii6 `[41,57,62,69]` (ré mineur, basse fa, `bass_interval` 3) – I `[48,55,60,64]` | en do majeur | **Progression interne** : l'ancre de départ est la terminale de l'unité fonctionnelle 17280–24960 ; l'ancre suivante est liée (+960 ticks, 29760). Aucune frontière établie. |
| 42240–46080 | I `[48,55,64,72]` – ii6 `[41,57,62,69]` – I `[48,55,60,64]` | en do majeur | **Progression interne** : départ terminal de l'unité 34560–42240, poursuite liée à 47040 (+960). |
| 46080–48000 | I `[48,55,60,64]` – IV sur basse tonique `[48,57,60,65]` (fa majeur, basse do, `bass_interval` 7) – I `[48,55,60,64]` | en do majeur | **Frontière candidate faible** : dernier ancrage du fichier (fin 49920), mais la préparation repose sur la basse tonique (voisine/pédale, pas de saut de basse IV–I) et le départ prolonge le candidat précédent. Aucune clôture revendiquée. |

Contre-lecture écartée, comptes inchangés : à 11520–12480, l'ancre `[43,55,60,64]` (do majeur sur sol, I6/4 en do) lue comme IV de sol vers l'accord de sol `[43,55,59,62]` n'est **pas** émise comme plagale isolée : cette ancre de sol est la dominante principale de l'unité en do majeur 7680–13440. C'est une réinterprétation subordonnée de la sixte-quarte cadentielle. De même, les spans IV–V–I de CM-211 (F–G7–C se terminant à 24960 et 42240) restent des unités fonctionnelles : aucun candidat plagal ne se termine sur ces toniques depuis l'ancre de dominante (vérifié en fichier complet et sur les trois ancres réelles consécutives 21120/23040/24960 repassées au noyau natif).

## OLART-234 — témoins isolés effectivement examinés

| Fichier | Ticks | Lecture isolée | Qualification |
|---|---|---|---|
| `meme-retour-autre-destination.mid` | 11520–12000 | F (basse fa) `[53,57,60,77]` – C `[48,55,64,76]`, degré 4, `bass_interval` 0, do majeur | Progression interne : la tonique d'arrivée ouvre l'unité authentique en do 12000–13440 du même centre. |
| `meme-retour-autre-destination.mid` | 21120–21600 | F `[53,57,60,77]` – C `[48,55,64,76]`, degré 4, racine au grave | Progression interne candidate bornée, sans unité fonctionnelle englobante émise sur la continuation. |
| `le-second-theme-revient-dabord.mid` | 18240–20160 et 29760–31680 | IV en première inversion `[47,55,62,71]` (basse si, `bass_interval` 4) – D `[38,54,62,69]`, ré majeur | Oscillations internes en ré majeur, préparation inversée explicite : candidats plus faibles que les témoins en position fondamentales ci-dessus. |

Le même fichier `meme-retour-autre-destination.mid` conserve son candidat entouré préexistant à 0–2400 (C–F–C, degré 4 en position fondamentale). Les réinterprétations en chaîne C–G (2400–2880, 12000–12480, 21600–22080) restent exclues : la préparation y est la tonique terminale d'un candidat plagal, ou l'ancre de sol est la dominante principale de l'unité en do.

Cas négatif examiné : `cadencer-sans-conclure.mid`, 13920–14400 (G mineur `[43,58,62,67]` – F mineur `[41,48,51,56]`) n'est pas émis. Sur les ancres-pont, l'ancre de fa mineur ouvre l'unité en do mineur 14400–15360 ; sur les ancres ordinaires, elle se lit iv en do mineur vers l'ancre G7 suivante (14880). La suppression vaut donc sur les deux bases d'ancres, ce qui préserve les comptes h29 de ce fichier.

Les autres MIDI d'OLART-234 (exemple, double-retour, la-meme-ligne, la-tonique-avant-le-theme, le-cor, relais, un-motif) ne produisent aucun candidat plagal ; CM-212 (exemple : 2 unités fonctionnelles ; tonicisation : 9) et les neuf MIDI du lot fonctionnel historique n'en produisent aucun non plus. Total du lot h32 : 8 candidats plagaux, dont 4 isolés.

## Limites révisées (seuls témoins ci-dessus)

La mention « sans exemple positif validé dans ce lot » du concept `harmony.functional_unit_candidate` est remplacée par les témoins localisés ci-dessus (CM-211 entourés ; OLART-234 isolés fondamentaux et inversés), avec leurs suppressions documentées. Aucune généralisation au-delà des fichiers exécutés : les préparations inversées restent explicites par `bass_interval`, un candidat isolé interne n'est pas une frontière, et ni la cadence, ni la phrase, ni la clôture ne sont établies pour aucun candidat plagal.

## Validation exécutée

`python analysis/validation/h32_plagal_execution.py` (depuis la racine du dépôt, lecture seule, blobs Git des 22 fichiers revérifiés) : statut `complete`, 8 candidats plagaux dont 4 isolés, CM-211 à 7 unités (4+3). Le script h29 existant a été rejoué sans modification : `complete`, 24→33 unités, 45→63 formules. Le workflow dédié `.github/workflows/h32-plagal-execution.yml` est ajouté sur le même modèle que h29 ; il n'a pas été déclenché depuis cette branche de travail locale (aucun push), donc aucune exécution distante n'est revendiquée ici.
