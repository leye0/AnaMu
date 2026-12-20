# H07 — Concordance MIDI / écrit sur les deux œuvres à double média

Vérification que la route sonante (MIDI, `witness_midi`) et la route écrite
(MusicXML, `witness_musicxml`) décrivent les mêmes événements de CM-211 et
MTE-1221, sans confondre hauteur de concert et graphie ni attribuer de
graphie aux témoins sans partition.

Module : `analysis/anamu/sixfour/concordance.py` (pur ; seul `main` lit les
témoins en lecture seule). Commande :

```
PYTHONPATH=analysis python3.12 -m anamu.sixfour.concordance [--json]
```

## Alignement déclaré

Les deux flux sont comparés **un à un** sur le seul tuple
**(attaque, durée, hauteur de concert = numéro MIDI)**, en fractions de
noire déclarée des deux côtés (MIDI : ticks/PPQ ; MusicXML : divisions).
Appariement exact avec multiplicités ; tout événement sans correspondance
exacte est rapporté non apparié — aucun alignement forcé. La voix n'intervient
ni dans la clé ni dans le résultat : aucune voix certifiée, aucun texte de
fonction, aucune cadence n'est déduit (le rapport porte explicitement
`voice_certified: false`, `function_text: null`, `cadence: null`).

## Résultats

| Œuvre | MIDI | Écrit | Tuples concordants | Non appariés MIDI | Non appariés écrits | Graphies identiques | Graphies enharmoniques |
|---|---:|---:|---:|---:|---:|---:|---:|
| CM-211 | 108 | 108 | **108** | 0 | 0 | 108 | 0 |
| MTE-1221 | 64 | 64 | **64** | 0 | 0 | 43 | 21 |
| **Total** | **172** | **172** | **172** | **0** | **0** | **151** | **21** |

Confrontation au constat historique (« Les 108 + 64 tuples
attaque/durée/hauteur concordent exactement avec les tuples MIDI
réutilisés », `analysis/examples/six-four-closure-execution.md` sur
`origin/main`) : **confirmé exactement** — 108 + 64 = 172 tuples
concordants, zéro écart localisé.

Écarts éventuels : aucun sur le tuple sonant. Les listes `only_midi` et
`only_written` du rapport JSON sont vides pour les deux œuvres.

## Statuts de graphie : source, convention, absent

- **source** (côté MusicXML) : graphie lue dans la partition
  (step/alter/octave), conservée à côté de la hauteur de concert dans chaque
  paire appariée.
- **convention** (côté MIDI) : graphie dérivée d'une hauteur MIDI nue par la
  convention explicite de `witness_midi` (étendue diésée naturelle), jamais
  revendiquée comme fait de source.
- **absent** (témoins sans partition) : aucune graphie attribuée.

Une différence de graphie à hauteur de concert égale enrichit le rapport sans
invalider l'identité sonante. C'est le cas de **21 paires enharmoniques** sur
MTE-1221 (convention MIDI → source écrite) :

| MIDI (convention) | Écrit (source) | Occurrences |
|---|---|---:|
| D♯ | E♭ | 8 |
| G♯ | A♭ | 7 |
| C♯ | D♭ | 4 |
| F♯ | G♭ | 2 |

Sur CM-211, les 108 graphies coïncident (108 identiques, 0 enharmonique) :
la convention diésée y reproduit la graphie source note à note, sans que
cette coïncidence transforme la convention en fait de source.

## Contre-cas Rameau : aucune graphie attribuée

Les trois témoins MIDI sans partition vérifiée servent de contre-cas de
statut. Seuls attaque, durée et numéro de concert sont rapportés
(`spelling: null`, `spelling_status: absent`, graphies attribuées : 0) ; la
graphie conventionnelle interne des événements MIDI n'est pas sérialisée —
elle ne deviendrait pas un fait de source par copie.

| Témoin | Événements de concert | Statut | Graphies attribuées |
|---|---:|---|---:|
| Rameau-12 | 120 | absent | 0 |
| Rameau-3 | 196 | absent | 0 |
| Rameau-35 | 360 | absent | 0 |

## Hors périmètre

Identification de voix, cadence, hiérarchie formelle (H28/H29), invention de
graphie pour les témoins sans partition : non déduits, non produits.

## Validation

- `PYTHONPATH=analysis python3.12 -m anamu.sixfour.concordance` : exécuté,
  sortie examinée (172 tuples concordants, 21 graphies enharmoniques
  rapportées, 3 contre-cas Rameau à statut absent) ; `--json` complet relu et
  recompté.
- `PYTHONPATH=analysis python3.12 -m anamu.sixfour` : parcours existant
  inchangé, toujours exécutable (50 lignes de sortie).
- Suite locale existante (`python3.12 -m pytest analysis/tests`) : 63 tests
  verts — aucune nouvelle suite, aucun workflow CI ajouté.
- Empreintes des quatre témoins vérifiées à l'exécution (blob Git des deux
  MIDI via `EXPECTED_BLOB_SHA`, des deux MusicXML via `read_witness`).
