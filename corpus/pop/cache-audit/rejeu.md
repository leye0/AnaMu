# Rejeu de bout en bout du cache sans doublons — nouveau régime depuis un cache vide (chantier 55)

Rejeu exécuté le 2026-12-22T16:20:58Z–16:21:33Z (UTC), un seul run réseau borné, sans écriture dans le dépôt : cache vide sous `$TMPDIR/pop-r55-rejeu-cache`, destination temporaire `$TMPDIR/pop-r55-rejeu-dest`, sélection committée du lot de 100 (`corpus/pop/lot100/selection.json`, sha256 `ef7006d6df2cb52eceba1218f905feae51363b869521f5b629c29b2f8a61ff21`). Temporaires purgés après mesure (voir « Purge »).

## Contribution à l'usage idéal

Pour que le compositeur puisse interroger tout le corpus pop Billboard sans que le produit stocke deux fois les mêmes octets, ce rejeu oppose deux chiffres mesurés sur le chemin réel le plus petit (le lot de 100) : l'audit de l'ancien régime (`mesure.md`, 173310873 o dont le zip genius entier) et ce rejeu du nouveau régime depuis un cache vide. C'est le couple avant/après opposable du chantier 55, préalable à toute extension du corpus au-delà du lot.

## Commandes exécutées (bornées, séquentielles)

```bash
timeout 900 python3 corpus/pop/tools/materialize.py --destination $TMPDIR/pop-r55-rejeu-dest --cache $TMPDIR/pop-r55-rejeu-cache --selection corpus/pop/lot100/selection.json
# exit 0, 19 s mesurées ; 103 intervalles téléchargés, 0 réutilisé (cache vide au départ)

timeout 300 python3 corpus/pop/tools/pop_cache_audit.py --cache $TMPDIR/pop-r55-rejeu-cache --selection corpus/pop/lot100/selection.json --out $TMPDIR/pop-r55-rejeu-audit.json
# exit 0 ; audit historique : 14888161 o, 103 fichiers (voir limite ci-dessous)
```

Distribution publiée par `materialize.py` dans le manifeste du rejeu (`cache_download_intervals`) : `main` requis/téléchargé/réutilisé 407530/407530/0 o (53 intervalles) ; `genius_queue` 3159621/3159621/0 o (2 intervalles, dont queue bornée de recherche EOCD 65557 o) ; `genius_members` 11321010/11321010/0 o (48 intervalles) ; total 14888161 o, 103 intervalles.

## Matérialisation : 100/100 sha-conformes, aucun refus

- `bounded_materialization` du manifeste du rejeu : `materialized_ids` = les 100 identités de la sélection, `refusals` = [] (0 refus nommé).
- Vérification indépendante (recalcul streaming sha256 de chaque fichier écrit, confronté au manifeste du rejeu et au `midi_sha256`/`midi_bytes` de la sélection committée) : 255/255 fichiers-rôles présents et sha-conformes (score.mid 100/100, lyrics.txt 100/100, lyrics-timed.tsv 55/55), 0 absent, 0 écart de taille, 0 mismatch.
- Identité au canonique : les 255 fichiers du rejeu sont bit-identiques à ceux de `~/projects/anamu-data/pop/lot-01/` (sha256 égaux, 0 différence) et les dictionnaires `files` par identité sont égaux à ceux du manifeste canonique. Le `manifest.json` du rejeu diffère seulement par ses métadonnées de parcours (chemin absolu de sélection, `cache_download_intervals`, horodatages) : sha256 `fbdb64f831ca72bffac500c814dc873bcc1beec23da4b597e1f48dc1bcf84391` contre `38ebe64664679c20014befe2edbc77817948442c21f7dc0f1805b86a82e6e9b7` pour le canonique — écart déclaré, non promu.
- Aucun fichier écrit dans le dépôt (`git status` vide pendant et après le run, hors ce rapport) ni hors des deux destinations temporaires déclarées sous `$TMPDIR`.

## Cache du rejeu : somme = union, recouvrement 0, aucun doublon

Mesure indépendante par noms de fichiers du cache (`<source>-<start>-<end_inclusif>-<sha256>.bin`, longueur et sha embarqué revérifiés fichier par fichier : 103/103 concordants) :

| Source | Fichiers | Somme (o) | Union des intervalles (o) | Recouvrement (o) |
|---|---:|---:|---:|---:|
| `main` | 53 | 407530 | 407530 | 0 |
| `genius` (membres retenus) | 48 | 11321010 | 11321010 | 0 |
| `genius-queue` (queue EOCD + répertoire central) | 2 | 3159621 | 3159621 | 0 |
| **Total** | **103** | **14888161** | **14888161** | **0** |

- Doublons par sha256 de fichier : aucun (103 sha256 distincts sur 103 fichiers).
- `genius-clean.zip` : absent du cache du rejeu (0 fichier de ce nom ; aucun fichier non-`.bin`).
- Formule mesurée (pas un chiffre rond) : total du rejeu 14888161 o = octets nécessaires exacts 11728540 o (= main 407530 + genius MIDI retenus 278171 + jsonl 11042839) + métadonnées de cache publiées 3159621 o (= queue bornée 65557 + répertoire central exact 3094064). Soit 14,20 Mio < 25 Mio pour le lot.
- Détail genius-queue : `[166160739, 169254802]` = 3094064 o (répertoire central `[cd_offset, total)`) et `[169254803, 169320359]` = 65557 o (queue bornée de recherche EOCD, tarifiée une fois, sans recouvrement avec le répertoire central). Le plus grand intervalle `genius` est le jsonl indivisible `[4389644, 15432482]` = 11042839 o ; les 47 autres totalisent 278171 o.

Limite déclarée de l'audit historique sur ce cache : `pop_cache_audit.py` classe les fichiers du nouveau régime en « autres » (103 fichiers, 14888161 o) et annonce 407530 o « nécessaires » parce qu'il lit les membres genius dans le zip entier local, absent ici par construction. Ses chiffres genius (0 membre lu) ne sont donc pas utilisés pour ce rejeu ; la mesure d'union ci-dessus est indépendante, par noms de fichiers et sha revérifiés. L'audit historique mesurera de nouveau correctement un cache ancien ; il ne prouve pas le nouveau régime, ce rapport le fait par les noms/sha du cache produit.

## Tableau avant / après (chiffres opposables du chantier)

| Régime | Cache total | Détail par source (o) |
|---|---:|---|
| Avant — audit mesuré (`mesure.md` / `mesure.json`, cache canonique purgé ensuite) | 173310873 o (165,28 Mio), 53 fichiers | zip genius entier 169320360 o (161,48 Mio, 25753 membres dont 48 retenus) + intervalles main 3990513 o (52 groupes avec bourrage terminal 3407872 o et inter-membres fusionnés 175111 o) |
| Après — ce rejeu, cache vide → intervalles exacts | **14888161 o (14,20 Mio), 103 fichiers** | main exacts 407530 (53 intervalles) + genius retenus 11321010 (47 MIDI 278171 + jsonl 11042839) + répertoire central et queue bornée 3159621 (3094064 + 65557) ; zip entier 0 |
| Écart | **−158462712 o (−91,4 %)** | dont −169320360 o de zip entier supprimé, contre +3159621 o de métadonnées de cache publiées |

Octets nécessaires par source (inchangés avant/après, définis par la sélection) : main 407530 ; genius MIDI retenus 278171 ; jsonl d'appariement 11042839 ; répertoire central exact 3094064 ; queue bornée EOCD 65557. Total nécessaire exact hors métadonnées : 11728540 o.

## Purge des temporaires et intégrité du canonique

- Après mesure, `$TMPDIR/pop-r55-rejeu-dest`, `$TMPDIR/pop-r55-rejeu-cache` et les journaux/audits temporaires du rejeu ont été supprimés fichier par fichier de façon bornée (aucune suppression récursive aveugle hors des deux dossiers déclarés créés par ce run).
- `lot-01/` canonique inchangé : vérification bloquante avant le run (`--verify-lot01`, 255/255 fichiers sha-conformes, manifeste `38ebe64664679c20014befe2edbc77817948442c21f7dc0f1805b86a82e6e9b7`, 670307 o) et inventaire complet relus après mesure avec le même résultat ; les 255 fichiers du rejeu sont bit-identiques à ceux du canonique (ci-dessus).
- Aucun fichier du dépôt n'a été écrit par le run réseau ; seul ce rapport `corpus/pop/cache-audit/rejeu.md` est committé par cette tâche.

## Rejeu ultérieur

```bash
timeout 900 python3 corpus/pop/tools/materialize.py --destination $TMPDIR/pop-r55-rejeu-dest --cache $TMPDIR/pop-r55-rejeu-cache --selection corpus/pop/lot100/selection.json
timeout 300 python3 corpus/pop/tools/pop_cache_audit.py --cache $TMPDIR/pop-r55-rejeu-cache --selection corpus/pop/lot100/selection.json --out $TMPDIR/pop-r55-rejeu-audit.json
# puis mesure d'union par noms <source>-<start>-<end>-<sha256>.bin du cache produit (voir tableau ci-dessus)
```

Attendu d'un rejeu propre : 100/100 matérialisées, 0 refus, cache 14888161 o en 103 fichiers sans doublon ni zip entier, à provenance des sources inchangée. Toute divergence de taille/sha des sources publiées doit apparaître comme refus nommé ou écart de mesure, jamais comme succès silencieux.
