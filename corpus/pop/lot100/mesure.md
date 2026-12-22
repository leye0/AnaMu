# Mesure de réconciliation du lot pop borné (lot-01) — lecture seule

Mesurée le 2026-12-22T07:13:10Z (UTC), avant tout run d'analyse du lot. Aucune écriture ni réparation dans `lot-01/` pendant la mesure ; sha256 recalculés en streaming.

Entrées : catalogue `corpus/pop/manifest.json` (sha256 `2c4d7d3ded45…`), sélection `corpus/pop/lot100/selection.json` (sha256 `ef7006d6df2c…`), lot `/mnt/new-home/leon-linux/home/leon/projects/anamu-data/pop/lot-01`. Identités : 100.

## Comptages par rôle : observés vs attendus du catalogue

| Rôle | Attendus | Présents | ok | manquant | mismatch | extra | Octets attendus | Octets observés | Δ |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| score.mid | 100 | 100 | 100 | 0 | 0 | 0 | 2066119 | 2066119 | +0 |
| lyrics.txt | 100 | 100 | 100 | 0 | 0 | 0 | 210937 | 210937 | +0 |
| lyrics-timed.tsv | 55 | 55 | 55 | 0 | 0 | 0 | 156983 | 156983 | +0 |
| **Total** | **255** | **255** | **255** | **0** | **0** | **0** | **2434039** | **2434039** | **+0** |

## Discordances nommées (ok/manquant/mismatch/extra)

Aucune discordance : tous les fichiers-rôles attendus sont présents et sha256-conformes, aucun fichier extra.

## Doublons de sha256 entre chansons (par rôle)

Aucun doublon de sha256 observé entre chansons, pour aucun rôle.

## Effectifs

- Par priorité Billboard : song_top5=100
- Par étiquette de genre source (non vérifiée indépendamment) : pop=100, rock=1
- Par combinaison d'étiquettes source : pop=99, pop+rock=1
- Par année de classement (première observation Hot 100 — jamais l'année de sortie) : 2011=16, 2012=13, 2013=14, 2014=15, 2015=12, 2016=10, 2017=9, 2018=4, 2019=7

## Sous-ensemble sha-conforme (lot analysé en 54.5)

Effectif réel sha-conforme : **100/100**. Les identités manquant/mismatch sont exclues de l'analyse bornée par les refus nommés ci-dessous.

Aucune exclusion : les 100 identités sont sha-conformes.

## Candidats invalides du manifeste catalogue

22 candidats en échec dans le manifeste catalogue ; 0 présent(s) dans le lot (refus nommés ci-dessous le cas échéant). Le détail (work_key, membre, raison) est dans mesure.json.

## Honnêtetés

- Genre source non vérifié indépendamment ; année de classement jamais année de sortie.
- Biais de sélection (rappel) : This lot is the most-charted (song_top5), best-tagged ('pop' in the lyrics source tags) and best-transcribed (>=3 sounding channels, MIDI sha256 present, earliest first Hot 100 observations) slice of the committed corpus. It is not a representative sample of the corpus, of the Hot 100, or of pop music; every downstream chantier-54 deliverable must carry this bias.
- `metadata.json` par item est l'artefact de matérialisation, pas un fichier-rôle : ni attendu ni extra (sa présence est signalée par identité dans mesure.json).
- Mesure en métadonnées et empreintes seulement : aucun payload MIDI/parole dans le dépôt.
