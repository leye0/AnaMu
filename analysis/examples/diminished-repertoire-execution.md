# Diminués — confrontation du module aux MIDI pédagogiques documentés

Script : `analysis/validation/diminished_repertoire.py` (lecture seule de
`analysis.anamu_analysis.midi_io.read_midi`, module `analysis/anamu/diminished/`
non modifié). Rapport historique confronté : `diminished-paths-execution.md`
(238 attaques, 8 occurrences, 32 lectures symétriques, 7 lectures avec cible
et montée de sensible observées, un retour ornemental).

**Méthode.** Ancres de co-attaque : groupes d'au moins 3 notes au même
`onset_tick`, touches enregistrées par track/channel. Lectures :
`readings_from_keys` (registre réel, quatre lectures par occurrence).
Confirmation d'une lecture : (1) le guide `resolve_leading_tone` de la
fondamentale vise `fondamentale + 1` demi-ton, (2) la triade cible complète
(majeure ou mineure) est un sous-ensemble des classes de l'ancre suivante,
(3) le pas de sensible `root_key → root_key + 1` est présent sur la même
ligne track/channel à l'ancre suivante. Une montée d'un demi-ton sans
triade cible complète est un contre-cas (`semi_without_target`), jamais
promue en cible. `passage_function(prev, dim, next)` n'est calculée que
sur les triples complets nécessaires.

| Fichier | Blob git | Attaques | Occurrences | Lectures | Confirmations |
|---|---|---:|---:|---:|---:|
| `docs/courses/berklee/HR-215/exemple.mid` | `e7228ce4e0f16bda129b444e26fa2105b7d28846` | 46 | 2 | 8 | 2 |
| `docs/courses/mcgill/MUTH-251/septieme-diminuee-quatre-destinations.mid` | `3350cbbcab0140236d16b06c6a311d2515b0fe13` | 128 | 4 | 16 | 4 |
| `docs/courses/mcgill/MUTH-251/diminue-ornement-ou-dominante.mid` | `8f41d6c7c4aed04d3ac0dcbb8084ada742d68752` | 64 | 2 | 8 | 1 |
| **Total** | | **238** | **8** | **32** | **7** |

Aucun écart chiffré avec le rapport historique : les compteurs et les
7 confirmations sont reproduits à l'identique. La huitième lecture
confirmée par sensible du rapport historique est ici classée contre-cas
ornemental (voir ci-dessous) ; le total de 7 confirmations au sens strict
(triade complète + pas de sensible sur la ligne) est inchangé.

## HR-215 — une seule lecture confirmée par arrivée, les trois autres sans classement

Occurrences aux ticks 1920 et 7680, touches `[35, 59, 62, 65, 68, 71]`
(classes `{2, 5, 8, 11}`), arrivées do majeur enrichies aux ticks 3840
(`[36, 60, 64, 67, 71, 76]`) et 9600 (`[36, 60, 64, 67, 71, 79]`).

- **Confirmée (les deux occurrences)** : lecture `root_pc=11`,
  `root_key=35`, tonique 0 (do) ; guide `resolve_leading_tone` `11 → 0`
  `+1` ; ligne `track:0:channel:1` : 35 au tick 1920/7680 → 36 à
  l'arrivée 3840/9600. La triade majeure `{0, 4, 7}` est un sous-ensemble
  de l'arrivée (`{0, 4, 7, 11}`). C'est la **seule** lecture confirmée
  des deux occurrences.
- **Non confirmées, sans classement** : `root_pc=2` (`root_key=62`,
  tonique 3), `root_pc=5` (`root_key=65`, tonique 6), `root_pc=8`
  (`root_key=68`, tonique 9) — ni montée de sensible sur
  `track:0:channel:0` (l'arrivée y porte `[60, 64, 67, 71]`), ni triade
  cible en sous-ensemble. Aucun ordre de préférence n'est émis.
- `passage_function` : tick 1920 → `common_tone` (tons communs prev
  `{2, 5}`, next `{11}`, voisins différents) ; tick 7680 → `passing`
  (prev `{}` commun, next `{11}`).

## Quatre destinations — quatre lectures confirmées, quatre cibles distinctes

Occurrences aux ticks 0, 17280, 34560, 51840, touches répétées
`[48, 54, 57, 63]` (classes `{0, 3, 6, 9}`), une lecture confirmée par
occurrence, vers quatre toniques distinctes :

| Tick diminué | Lecture confirmée | Cible (triade majeure) | Ligne de sensible | Arrivée |
|---:|---|---|---|---|
| 0 | `root_pc=6`, `root_key=54` → 55 | sol (7), `{2, 7, 11}` | `track:2:channel:1` 54→55 | tick 1920 `[47, 55, 59, 62]` |
| 17280 | `root_pc=9`, `root_key=57` → 58 | si♭ (10), `{2, 5, 10}` | `track:3:channel:2` 57→58 | tick 19200 `[46, 53, 58, 62]` |
| 34560 | `root_pc=0`, `root_key=48` → 49 | ré♭ (1), `{1, 5, 8}` | `track:1:channel:0` 48→49 | tick 36480 `[49, 53, 56, 61]` |
| 51840 | `root_pc=3`, `root_key=63` → 64 | mi (4), `{4, 8, 11}` | `track:4:channel:3` 63→64 | tick 53760 `[47, 52, 56, 64]` |

Les trois autres lectures de chaque occurrence restent non confirmées
(ni pas de sensible sur leur ligne, ni triade en sous-ensemble).
`passage_function` : `passing` aux ticks 17280, 34560, 51840 (aucun ton
commun avec ni l'un ni l'autre voisin) ; au tick 0, pas de triple complet
(pas d'ancre précédente) — aucune fonction de passage n'est fabriquée.
Quatre lectures confirmées par sensible montante vers quatre cibles
distinctes **ne sont pas** quatre modulations : le rapport historique
constate déjà que « pas quatre modulations depuis un ton commun » ;
l'arrivée est locale à chaque partition, sans déduction de centre.

## Ornement ou dominante — voisinage à do, puis arrivée sol distinguée

Occurrences aux ticks 3840 et 21120, touches `[48, 54, 63, 69]`
(classes `{0, 3, 6, 9}`).

**Tick 3840 — entre `[48, 55, 64, 67]` et `[48, 55, 64, 67]` (retour).**
`passage_function(prev, dim, next)` : rôle `common_tone`, détail
« retour à l'accord précédent avec au moins un ton tenu » ; tons communs
prev `{0}`, next `{0}`, `prev_equals_next=true` ; la note do (48) reste
dans la même partition `track:1:channel:0`. C'est la fonction de
voisinage / note commune mesurée, conforme au « un retour ornemental »
historique. Les montées fa♯→sol (54→55, `track:2:channel:1`) et
mi♭→mi (63→64, `track:3:channel:2`) sont **observées** mais classées
`semi_without_target` : l'arrivée est do majeur (`{0, 4, 7}`), ni la
triade de sol (`{2, 7, 11}`) ni celle de mi (`{4, 8, 11}`) n'y est
incluse — elles ne sont donc pas promues en cibles.

**Tick 21120 — arrivée sol `[43, 55, 62, 71]` au tick 23040, distinguée.**
Lecture `root_pc=6`, `root_key=54` → 55 sur `track:2:channel:1` ;
triade majeure de sol `{2, 7, 11}` en sous-ensemble de l'arrivée :
confirmée. `passage_function` : `passing` (ton commun prev `{0}`,
next `{}`). Cette seconde occurrence est donc distinguée de la première :
mêmes touches, fonction différente (voisinage à do contre sensible vers
sol), sans qu'un centre sol soit déduit de la seule arrivée locale.

## Limites

- Ancres de co-attaque **seules** (≥ 3 notes au même `onset_tick`) :
  les notes tenues séparées et les attaques isolées ne forment pas
  d'ancre et ne sont pas comptées comme occurrences.
- Aucune preuve de **graphie** ni de **perception** : le MIDI ne porte
  ni altérations écrites ni accent perçu ; les noms de notes (fa♯,
  mi♭…) reprennent ceux du rapport historique, non une graphie mesurée.
- Une ligne track/channel n'est pas une voix : la montée de sensible
  est observée sur une partition source, sans correspondance singleton
  érigée en séparation de voix.
- Les classes de hauteurs sont compatibles avec les qualités déclarées,
  mais une note de basse attaquée ne prouve pas une fondamentale ; les
  lectures restent équiprobables tant que l'arrivée ne confirme pas.
- Confirmation de lecture ≠ modulation, ≠ centre tonal, ≠ classement :
  les lectures non confirmées restent listées sans ordre.

## Vérifications

```sh
PYTHONPATH=analysis python3 analysis/validation/diminished_repertoire.py
ruff check analysis/validation/diminished_repertoire.py
