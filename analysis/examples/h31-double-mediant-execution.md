# H31 — Témoin positif de double médiante chromatique (Handel, Rinaldo)

## Objet et mécanisme existant

Ce compte rendu versionne la preuve, déjà produite par le moteur, d'un témoin
littéral de double médiante chromatique du chantier 31 (médiantes
chromatiques, relations de tierces et régions éloignées). Aucun mécanisme
nouveau : `third_geometry` (`analysis/anamu_analysis/tonal_mode_relations.py:30`)
classe les collections de triades exactes, et `literal_third_relations`
(`analysis/anamu_analysis/tonal_mode_relations.py:56`) compare des fenêtres
actives contiguës, avec `retained_note_ids` calculés sur les identités de
notes. Le détecteur (`analysis/anamu_analysis/detectors.py:394`) publie
`relation_counts` et les candidats dans `summary.literal_third_relations`.
Aucune modification du moteur, du corpus ni registres globaux.

## Entrée, identité catalogue et commande

- Fichier relu, en lecture seule :
  `corpus/opera/items/mutopia-1308-main/score.mid`
  (Georg Friedrich Händel, *Rinaldo*, « Cara sposa, amanta cara »).
- Identité catalogue : `mutopia-1308-main` (`corpus/opera/manifest.json`,
  `score_midi_sha256` `a81dd450c29117cffdb5284a3f72c176cdf92bbb3afa47795a203174d9bf9fa3`,
  15843 octets ; champs `composer`, `opera`, `title` concordants).
- Commande CLI native rejouée par le script de parcours :

  ```text
  python3 -m anamu_analysis.cli --repo <racine du dépôt> analyse \
    <racine>/corpus/opera/items/mutopia-1308-main/score.mid \
    --midi-profile gm1 --out <répertoire temporaire>
  ```

- Script versionné : `analysis/validation/h31_double_mediant_witness.py`
  (parcours de validation du dépôt, pas une suite de tests). Il écrit ses
  sorties temporaires sous
  `/mnt/new-home/leon-linux/home/leon/projects/devagent/data/tmp`
  et relit le `report.json` produit.
- Validation exécutée le 20 décembre 2026 sur le checkout
  `90d1bbef57e5ef4febbd922b3b45c2b41012742c` :
  `python analysis/validation/h31_double_mediant_witness.py` → code 0,
  `global_status=complete`, six étapes `observed`. Relecture indépendante
  du `report.json` produit par la CLI native sur la même entrée (548 Mio,
  17742 observations) concordante sur tous les champs ci-dessous.

## Témoin relu

| Champ | Valeur relue |
|---|---|
| Attaques MIDI (`summary.note_attacks`) | 1585 |
| PPQ (`features.ticks_per_quarter`, `literal_third_relations`) | 384 |
| Profil déclaré | `gm1` |
| Empreinte (`features.sha256`) | `a81dd450c29117cffdb5284a3f72c176cdf92bbb3afa47795a203174d9bf9fa3` |
| Portée (`span_ticks`) | 63360–64128 |
| Frontière (`boundary_tick`) | 63744 |
| Triade gauche | Am : `root_pc=9`, `mode=minor`, `bass_interval=0`, touches `[57, 60, 64, 69, 72]`, classes `[0, 4, 9]` |
| Triade droite | F♯ majeur : `root_pc=6`, `mode=major`, `bass_interval=0`, touches `[54, 66, 70, 73]`, classes `[1, 6, 10]` |
| Déplacement de racine | 9 demi-tons (`root_displacement_pc`) |
| `collection_relation` | `double_chromatic_mediant_compatible` |
| `common_pitch_classes` | `[]` |
| `retained_note_ids` | `[]` |
| `region_change` | `not_established` |

Comptes du résumé : `chromatic_mediant_compatible=4`,
`two_common_tones=7`, `double_chromatic_mediant_compatible=1` — soit
12 candidats littéraux au total, dont exactement 1 double médiante
chromatique, sur la portée 63360–64128. Le script sort en échec si ce
témoin exact n'est pas présent exactement 1 fois (portée, triades,
`bass_interval`, classes communes vides, notes retenues vides).

## Limites du détecteur

- `region_change=not_established` : une relation de tierce littérale ne
  prouve pas un changement de région tonale ; une preuve d'arrivée
  séparée serait requise.
- Classes communes ≠ voix tenues : les collections de classes de hauteur
  ne désignent pas des voix retenues ; ici, de toute façon,
  `common_pitch_classes=[]` et `retained_note_ids=[]`.
- Exact active triads : seules des triades majeures/mineures exactes et
  contiguës sont comparées ; aucune note étrangère n'est éliminée et
  aucune voix n'est reconstruite.
- `no inferred enharmonic spelling` : aucune graphie enharmonique
  (fa dièse contre sol bémol, etc.) n'est déduite du MIDI ; les noms
  Am/F♯ majeur désignent les classes `root_pc`/`mode` relues.
- Le témoin prouve la capacité du mécanisme sur cette occurrence
  littérale précise, non une généralisation à tout le répertoire ni
  une intention compositionnelle de Handel.
