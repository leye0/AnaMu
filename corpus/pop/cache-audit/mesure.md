# Audit du cache de téléchargement pop existant — mesure figée (lecture seule)

Mesuré le 2026-12-22T16:08:03Z (UTC) par `corpus/pop/tools/pop_cache_audit.py` (timeout 120 s), parcours borné au seul dossier `/mnt/new-home/leon-linux/home/leon/projects/anamu-data/pop/cache` (un niveau, aucun suivi de lien/sous-dossier). Aucun fichier du cache modifié ni supprimé.

## Composition du cache (mesuré)

| Composante | Fichiers | Octets |
|---|---:|---:|
| Zip genius entier (`genius-clean.zip`) | 1 | 169320360 |
| Intervalles main (`main-*.bin`) | 52 | 3990513 |
| Autres | 0 | 0 |
| **Total** | **53** | **173310873** |

## Intervalles main : somme vs union (mesuré, par noms de fichiers)

- Nombre d'intervalles : 52.
- Somme des spans (noms de fichiers) : 3990513 octets ; somme des tailles de fichiers : 3990513 octets.
- Union des intervalles : 3990513 octets ; somme − union : 0 octet(s).
- Recouvrements : 0 .
- Écarts span (nom) vs taille de fichier : 0.

## Doublons par sha256 de fichier (mesuré)

- Aucun doublon sha256 entre fichiers du cache.

## Octets nécessaires exacts pour la sélection du lot de 100

| Part | Exact (span compressé + en-tête local) | Payload compressé | Décompressé |
|---|---:|---:|---:|
| Membres main (106 membres, 53 chansons) | 407530 | 394332 | 1403597 |
| Membres genius MIDI (47 membres, 47 chansons) | 278171 | 274945 | 766269 |
| Jsonl d'appariement genius (1 membre indivisible) | 11042839 | 11042767 | 41656340 |
| **Total nécessaire exact** | **11728540** | | |

Membres genius nécessaires absents du zip local : aucun.

## Cause racine du gonflement (chiffrée)

- **Archive genius entière vs membres retenus (dominant, mesuré)** : 169320360 o téléchargés pour 11321010 o exactement nécessaires (278171 o de membres MIDI + 11042839 o de jsonl), soit 157999350 o inutiles (97.7% du cache). Le zip compte 25753 membres pour 48 retenus.
- **Bourrage + fusion des groupes Range main actuels (estimé depuis le catalogue, algorithme de materialize.py reproduit)** : 52 groupes couvrent 3990513 o pour 407530 o de membres exacts, soit 3582983 o d'excédent dont 3407872 o de bourrage terminal (constante 65535 dans la formule, 65536 o réellement inclus par le Range inclusif, par groupe) et 175111 o d'inter-membres fusionnés (gap ≤ 131072 o). Groupes reproduits == fichiers main du cache : True.

## Mesuré vs estimé

- **Mesuré** : tailles/sha256 des fichiers du cache, intervalles et union par noms, index central du zip genius local et en-têtes locaux (genius et main dans les spans), spans exacts des membres nécessaires.
- **Estimé** : regroupement Range reproduit depuis les offsets du catalogue committé (le total des octets main du cache est mesuré et confronte le reproduit) ; tout membre main sans en-tête mesurable serait marqué `catalogue_name_len_extra_assumed_0` dans le JSON (extra_len supposé 0).

## Rejeu

```bash
timeout 120 python3 corpus/pop/tools/pop_cache_audit.py --cache ~/projects/anamu-data/pop/cache --selection corpus/pop/lot100/selection.json --out corpus/pop/cache-audit/mesure.json
```

Sorties déterministes hors horodatage `measured_at`. Le détail par membre (offsets, en-têtes, spans exacts) et par groupe Range est dans `mesure.json`.
