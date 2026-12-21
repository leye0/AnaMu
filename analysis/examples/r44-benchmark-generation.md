# R44 — Benchmark figé de la génération bornée (référence avant correction)

Reproduction bornée rejouée par `analysis/validation/r44_benchmark_generation.py` (Intent structuré piano sans réseau, 12 créneaux, seed 42 ; un sous-processus à la fois, timeout explicite par étape). Aucune modification du moteur.

## Chiffres de référence figés (bilan r_5c11a61f, 21 décembre 2026)

- Intent structuré : ~0 s ; plan : 0.162 s ; génération modale symbolique : 0.009 s ; critique modale : 0,003 s ; exports MIDI/MusicXML modaux : 0,021 / 0,003 s.
- Génération majeure libre seed 42 : **> 240 s tuée par timeout explicite, aucun résultat**.
- Appels ``harmonize_soprano`` infaisables mesurés : 4.639 s, 19.39 s, > 37 (tué) s (contre ~0,002 s en faisable) ; **197 appels** dès le créneau 11 (revalidation du préfixe complet par candidat du faisceau).
- Espace brut du préfixe fautif (11 pas : 5, 9, 5, 5, 5, 3, 5, 9, 5, 5, 4 voicings) : **75 937 500** combinaisons ; ancien code : ``()`` en 19,390 s.
- Coûts par nature, hors budget symbolique : rendu audio modal 1.694 s ; réanalyse bornée d'un MIDI minuscule 3.484 s (budget chantier 43 : ≤ 60 s, ≤ 25 Mio, enveloppe RAM/CPU 50 %) ; LLM éventuel : timeout transport 30 s/120 s existant, Intent validé champ par champ, jamais imputé au symbolique ni exercé ici.

## Mesures de ce run (rejoué, horodaté par étape)

- Intent+plan majeur (12 créneaux, labels ['I', 'vi', 'I', 'ii', 'I', 'V', 'I', 'vi', 'I', 'ii', 'V', 'I']) : intent 0.0 s, plan 0.164 s, status proposed executable=True (timeout étape 30 s).
- Modal symbolique : génération 0.008 s (status proposed), critique 0.003 s (ok), exports 0.025 s (MIDI produits=48, MusicXML produits=0 — graphie modale inconnue déclarée).
- **Majeur libre seed 42 : statut « ok » après 0.524 s (timeout explicite 30.0 s)** — génération 0.185 s, statut proposed. Avant l'incrémental (DP seule) : 0,496 s avec 218 appels préfixe complet ; avant DP : > 240 s tuée. Budget symbolique ≤ 2 s désormais tenu par construction (faisceau incrémental, 0 appel préfixe dans la boucle). compteurs génération (hors plan) : harmonize_soprano=0 parse_roman_generation=8 ≤ 12 créneaux, key_parse_generation=1 ≤ 1 ; compteurs bruts : (par longueur de préfixe {}, cumul ≤ 11 pas : 0), voicings_for=21, check_voice_leading=2606, secondes harmonize cumulées=0.0.
- Mélodie verrouillée infaisable (D mineur, cas r32) : 0.003 s, status infeasible, conflits ['locked_pitch_not_in_chord'] (refus nommé rapide, timeout 30 s).
- Réanalyse bornée du MIDI modal minuscule (enveloppe 50 %) : status ok, wall 2.212 s, rapport 121733 o (timeout étape 90 s).
- ``compose`` modal sans réanalyse : status proposed, wall 0.736 s dont audio 0.563 s (timeout étape 120 s) — coût par nature, séparé du symbolique.

## Corpus doré (ancien code, appels isolés en sous-processus)

| Préfixe | Pas | Voicings/pas | Espace brut | limit=1 (attendu) | limit=16 (attendu) | Temps isolé limit=1 / limit=16 |
|---|---:|---|---:|---|---|---|
| `fautif-11` | 11 | [5, 9, 5, 5, 5, 3, 5, 9, 5, 5, 4] | 75937500 | 0 (0) | 0 (0) | 0.005 s / 0.005 s |
| `fautif-prefixe-10` | 10 | [5, 9, 5, 5, 5, 3, 5, 9, 5, 5] | 18984375 | 1 (1) | 16 (16) | 0.002 s / 0.004 s |
| `fautif-prefixe-8` | 8 | [5, 9, 5, 5, 5, 3, 5, 9] | 759375 | 1 (1) | 16 (16) | 0.002 s / 0.004 s |
| `faisable-1-pas` | 1 | [5] | 5 | 1 (1) | 5 (5) | 0.0 s / 0.0 s |
| `faisable-2-pas` | 2 | [5, 5] | 25 | 1 (1) | 16 (16) | 0.0 s / 0.001 s |
| `faisable-3-pas` | 3 | [5, 5, 10] | 250 | 1 (1) | 16 (16) | 0.001 s / 0.002 s |
| `faisable-4-pas` | 4 | [5, 3, 5, 10] | 750 | 1 (1) | 16 (16) | 0.001 s / 0.003 s |
| `infaisable-sensible` | 2 | [10, 1] | 10 | 0 (0) | 0 (0) | 0.0 s / 0.0 s |
| `infaisable-etrangere` | 2 | [5, 2] | 10 | 0 (0) | 0 (0) | 0.0 s / 0.0 s |
| `verrouillee-style-dmineur` | 5 | [5, 7, 5, 6, 1] | 1050 | 0 (0) | 0 (0) | 0.001 s / 0.001 s |

Pour chaque préfixe : labels, mélodie, nombre de candidats attendu (ancien code), premier candidat le cas échéant et temps isolé sont dans `r44-benchmark-generation.json` (machine-readable, consommé par les tâches DP/incrémental pour la preuve d'équivalence).

## Lecture : coût par nature vs défaut d'algorithmique

- **Défaut d'algorithmique (à corriger à la racine, tâches suivantes)** : preuve d'infaisabilité exponentielle dans `harmonize_soprano.extend` sans mémoïsation (appels infaisables de plusieurs secondes sur un préfixe borné, espace brut 75 937 500), multipliée par la revalidation du préfixe complet à chaque candidat du faisceau de génération (197 appels dès le créneau 11). Contraintes locales au pas : décidable en DP O(N·V²), faisceau incrémental sans revalidation.
- **Coût par nature (borné, séquentiel, chronométré séparément, jamais confondu avec le symbolique)** : réanalyse complète par 41+ détecteurs en sous-processus sous enveloppe RAM/CPU ≤ 50 % (budget chantier 43), rendu audio proportionnel à la durée × fréquence, appel LLM éventuel sous timeout transport existant (non exercé : Intent structuré).

Contrôles du run : {'intent_plan_majeur_12_creneaux': True, 'modal_plan_12_creneaux': True, 'modal_symbolique_rapide': True, 'modal_exports_presents': True, 'majeur_libre_reproduit_ou_corrige': True, 'majeur_libre_incremental_corrige': True, 'verrouillee_infaisable_nommee': True, 'corpus_dore_conforme_ancien_code': True, 'corpus_dore_conforme': True, 'espace_brut_fautif_75937500': True, 'voicings_par_pas_fautif': True, 'reanalyse_bornee_ok': True, 'compose_modal_audio_ok': True}. Wall total du rejeu : 11.954 s. Sorties lourdes sous `$TMPDIR/r44-benchmark-generation` (purgées après mesure).

Limites : Le timeout majeur libre de ce run (--major-timeout, défaut 240 s) borne la reproduction : un statut timeout est le symptôme figé reproduit, pas un échec du benchmark ; après correction par les tâches DP/incrémental, le même rejeu doit terminer vite avec les mêmes verdicts dorés. Les temps dorés du préfixe fautif sont ceux de l'ancien code sur cette machine au run de dépôt ; la référence du bilan (19,390 s) reste citée comme chiffre figé indépendant. Réanalyse et audio sont chronométrés séparément, hors budget symbolique : coût par nature (analyse complète 41+ détecteurs, rendu proportionnel à la durée), distinct du défaut algorithmique de preuve d'infaisabilité. LLM non exercé (Intent structuré, aucun réseau) ; son coût éventuel (timeout transport 30 s/120 s existant) est externe et jamais imputé au budget symbolique.
