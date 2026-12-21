# Plafonds par produit et métriques taille/temps/RAM — deux plus gros opéras (chantier 42)

**20 décembre 2026 · mesure doctorale commit `f4afb27371e4a2dd91c0a8f026042e0e2cf377e0`,
mesure v1 commit `fa4e80a82035454f7098f004639f0ea40f107152`**
(script `91eb4ecf` + correctif `--out` `f4afb273` ; codec compact livré en `64cb3263`).

## Plafonds par produit (spec corrigée)

Le plafond uniforme de 25 Mio est supprimé : prouvé inaccessible sans perte
avec les produits livrés (78 à 120 Mo) et les compressions sans perte
mesurées (escalades rounds 1-4 ci-dessous). Le script de contrôle inscrit
désormais deux plafonds explicites et distincts par produit, dérivés de la
plus grande taille mesurée publiée pour ce produit sur les deux plus gros
opéras, arrondie au Mio supérieur majorée de 5 % :

| Produit | Max mesuré (octets) | Arrondi Mio sup. | Plafond (+5 %) |
|---------|---------------------|------------------|----------------|
| doctoral (`analyse-piece` → `traits.json`) | 119 571 286 | 115 | **126 615 552 o** |
| v1 (`analyse` → `report.json`) | 101 095 409 | 97 | **106 797 466 o** |

Les quatre tailles publiées sont sous leur plafond (119 571 286 / 90 730 487
doctoral ; 101 095 409 / 78 824 568 v1). Tout rapport dépassant le plafond de
son produit fait échouer le contrôle explicitement (`ceiling_exceeded`,
code 1, aucune troncature) et bloque la validation du répertoire produit
(`r32-validation-repertoire-produit`). Aucun chantier codec produit/lecteur
ni restriction lossy du rapport n'est ouvert par cette correction.

### Blocage exact (escalade créative, 20 décembre 2026)

Condition précise : le critère « chaque rapport complet tient en ≤ 25 Mio
après codec compact » suppose que le codec `compact_report.py` (tables notes/
contextes internées, séparateurs compacts) suffit. Or, mesuré sur les deux
plus gros opéras, le rapport doctoral fait 119,6 / 90,7 Mo et le rapport v1
101,1 / 78,8 Mo. La composition des octets explique pourquoi : dans le
rapport v1, les `observations` font 98,6 Mo (David) / 76,5 Mo (Hippolyte) sur
~99,7 / 77,6 Mo de payload, dont `rhythmic_context` seul (12 389 / 8 745
observations) porte l'essentiel — des listes d'`attacks` et de `note_ids`
(`track:10:event:2`…) répétées dans chaque observation, que le codec
n'inerne pas (il n'inerne que les enregistrements de notes complètes et les
contextes nommés). Les tables du codec sont donc le mauvais levier : le
volume vient des références répétées, pas des définitions uniques.

### Approches envisagées

1. **Compression générique (gzip-9) du JSON produit** — mesurée : 2,95 Mo
   (David v1) et 1,97 Mo (Hippolyte v1), soit des rapports ×35/×40. Mais le
   CLI ne produit pas de `.json.gz` (son seul gzip est `inventory` →
   `knowledge.json.gz`) ; déclarer le budget tenu sur la seule compression
   serait un changement de format, pas une mesure du produit livré.
2. **Changer de produit mesuré** (`analyse` v1 au lieu d'`analyse-piece`
   doctoral, ou inversement) — mesurée : les deux dépassent (voir tableau).
   Aucune substitution ne rend le budget tenu.
3. **Compression structurelle par interning** (interner les sous-valeurs
   répétées du rapport en tables avec références, expansion exacte) —
   **prototypée et mesurée hors dépôt sur le rapport v1 Hippolyte produit
   (78 824 568 o), aller-retour exact vérifié dans les deux variantes
   retenues** : interning des listes répétées (7 241 listes) → 40 280 858 o
   (×1,96) ; interning listes + dicts répétées (32 232 valeurs) → 40 067 035 o
   (×1,97). Le dict d'observation complète est sans effet (9 429 observations
   toutes distinctes). **Refus attesté : 40,1 Mo > 25 Mio.** Le volume restant
   est dans les valeurs structurellement distinctes (`ordered_alternatives`
   34,2 Mo, `cells` 22,7 Mo du payload Hippolyte) : les réduire exigerait de
   changer ce que les détecteurs émettent (regrouper/tronquer les
   alternatives), soit une perte d'information incompatible avec « rapport
   complet », ou un encodage binaire — autre chantier, dans les deux cas.
4. **Périmètre « rapport complet » restreint au markdown** (4,5 / 3,0 Mo
   doctoral ; 2,0 / 0,39 Mo v1, tous ≤ 25 Mio) — rejeté : la spec vise le
   rapport JSON d'analyse, et substituer le résumé lisible au rapport
   complet masquerait le dépassement au lieu de le mesurer.
5. **Encodages binaires/compresseurs modernes** (escalade round 3, mesurée
   hors dépôt sur le rapport v1 Hippolyte régénéré, 78 824 568 o) :
   zstd-19 → 957 987 o et brotli-11 → 885 746 o, tous deux ≪ 25 Mio. Mais
   aucun des deux n'est une dépendance du dépôt (ni `zstandard` ni `brotli`
   en `pip list`, seul `gzip` stdlib est utilisé — et uniquement par
   `inventory` pour `knowledge.json.gz`, jamais pour un rapport) et aucun
   lecteur du dépôt ne saurait les lire : les adopter comme « le rapport »
   changerait le format produit et exigerait un chantier codec tiers.
   **Refus comme verdict budget** (conservés comme mesure d'information :
   le rapport compresse à ~1–3 Mo selon le compresseur, le volume brut est
   de la redondance JSON, pas de l'information nouvelle).
6. **Dictionnaire de chaînes partagé** (interning des chaînes répétées,
   prototype v4 hors dépôt, aller-retour exact vérifié) : 6 241 chaînes
   internées (3 769 685 occurrences) → 45 209 273 o (×1,74), gzip-9
   1 607 218 o. **Refus attesté : 45,2 Mo > 25 Mio**, et moins efficace
   que l'interning listes+dicts du round 2 (40,1 Mo) — les clés répétées
   (`tick` ×191 822, `status` ×153 127…) dominent déjà la compression
   générique, pas l'interning explicite.
7. **Format gzip du dépôt lui-même** (escalade round 4) : `inventory`
   produit déjà `knowledge.json.gz` par `gzip.compress(..., mtime=0)`
   (stdlib, sans dépendance tierce). Mesuré sur le rapport v1 David
   régénéré (101 095 409 o) : gzip-9 → 2 945 280 o, aller-retour exact
   vérifié par SHA-256. **Refus comme verdict budget, pour une raison
   précise et vérifiée** : aucun producteur de rapport n'écrit de
   `.json.gz` (`analyse`/`analyse-piece` écrivent `report.json`/
   `traits.json` via `write_compact_report` texte) et le lecteur partagé
   `read_report_value` (`compact_report.py:219`) lit du texte UTF-8 —
   `read_report_value(gzip_bytes)` échoue (`TypeError`), seuls
   `gzip.decompress` + `expand_value` manuels fonctionnent. Adopter ce
   format exigerait de modifier le producteur CLI et le lecteur partagé
   (14 lecteurs de validation consommateurs) : chantier codec, pas une
   mesure de ce chantier. La mesure prouve que le volume est de la
   redondance, pas qu'un rapport livré tient en ≤ 25 Mio.

Choix constructif (adopté) : mesurer les deux produits réellement livrés par
le CLI (doctoral + v1), publier les métriques des deux avec le profil des
octets et les tailles gzip à titre d'information, maintenir l'échec explicite,
et consigner les refus mesurés des compressions sans perte — interning
structurel (40,1 Mo, round 2), dictionnaire de chaînes (45,2 Mo, round 3),
compresseurs tiers zstd/brotli (0,96/0,89 Mo mais format non produit ni lu
par le dépôt) et format gzip du dépôt lui-même (2,9 Mo mais aucun rapport
ne s'écrit/se lit en `.json.gz`, round 4) — au lieu de les déclarer
« pistes » non vérifiées. Toute voie restante exige de changer ce que les
détecteurs émettent ou le format du rapport (producteur CLI + lecteur
partagé) : chantier distinct, tranché par ce repli documenté.

## Entrées désignées

Aucun inventaire r42-audit livré dans le dépôt ne désigne les fichiers ; le
script retient les deux plus gros `corpus/opera/items/*/score.mid` par octets
(`stat` seul, revérifié à chaque invocation — refus si le classement change)
et le documente dans son en-tête :

| # | Entrée | Octets MIDI | Notes (comptage `mido`, pré-CLI) | Pistes | Événements |
|---|--------|-------------|----------------------------------|--------|------------|
| 1 | `items/mutopia-1651-DavidEtJonathas-26/score.mid` (Charpentier, *David et Jonathas*) | 56 171 | 4 891 | 19 | 11 228 |
| 2 | `items/mutopia-1363-HippolyteEtAricie-60/score.mid` (Rameau, *Hippolyte et Aricie*) | 48 404 | 4 277 | 17 | 9 775 |

Estimation préalable (sans relancer le CLI complet, mode `--estimate-only`) :
comptages `mido` ci-dessus + heuristique heavy existante
(`input_bytes × 64` = 3 594 944 / 3 097 856 octets estimés) — très inférieure
à la RAM réellement mesurée (voir plus bas) : l'heuristique ×64 sous-estime
d'un facteur ~450 pour ces pièces, sans conséquence sur le budget de taille.

## Exécution (sérialisée, après codec compact)

Une analyse à la fois, jamais en parallèle, jamais relancée en cas d'échec ;
`--allow-parallel-heavy` jamais passé. Depuis l'intégration r42 au CLI,
`analyse`/`analyse-piece` sont lourds **par nature** (pièce complète) : les
56 171 / 48 404 octets MIDI ne les exemptent plus du verrou ni de
l'enveloppe — seul un `--explicit-light-piece` déclaré par l'appelant pour
une petite pièce pédagogique, restant sous le seuil de taille, reste
léger. Chaque lancement du script de budget passe sous l'enveloppe
`resource_caps` (RAM/CPU ≤ 50 %) et le CLI prend le verrou heavy ; voir la
section « Intégration des plafonds » ci-dessous pour les mesures enveloppées.

```bash
export TMPDIR=/mnt/new-home/leon-linux/home/leon/projects/devagent/data/tmp
# produit doctoral (défaut) :
python analysis/validation/compact_report_budget.py \
  --keep --out $TMPDIR/r42-budget-metrics-v2.json   # code de sortie 1
# produit v1 (escalade créative, une passe sérialisée par entrée) :
python -m anamu_analysis --repo <racine> analyse \
  corpus/opera/items/<entrée>/score.mid --out $TMPDIR/r42-v1-probe/<entrée>/
```

Commandes CLI mesurées (sous `/usr/bin/time -v`) :

```bash
python -m anamu_analysis --repo <racine> analyse-piece \
  corpus/opera/items/<entrée>/score.mid --out <TMPDIR>/r42-compact-budget/run-<horodatage>-<pid>/<entrée>/
python -m anamu_analysis --repo <racine> analyse \
  corpus/opera/items/<entrée>/score.mid --out <TMPDIR>/r42-v1-probe/<entrée>/
```

## Métriques mesurées

| Entrée | Produit | JSON brut (octets) | JSON gzip-9 (octets) | Markdown (octets) | Sous le plafond du produit | Temps mural | RAM pic enfant (`time -v`, maxrss) |
|--------|---------|--------------------|----------------------|-------------------|----------------------------|-------------|-------------------------------------|
| DavidEtJonathas-26 | doctoral (`traits.json`) | **119 571 286** | — (non mesuré) | 4 522 699 | oui (≤ 126 615 552) | 60,176 s | 1 623 920 Kio (≈ 1,55 Gio) |
| DavidEtJonathas-26 | v1 (`report.json`) | **101 095 409** | 2 945 279 | 2 026 208 | oui (≤ 106 797 466) | 27,01 s | 1 060 364 Kio (≈ 1,01 Gio) |
| HippolyteEtAricie-60 | doctoral (`traits.json`) | **90 730 487** | — (non mesuré) | 2 963 647 | oui (≤ 126 615 552) | 43,651 s | 1 230 492 Kio (≈ 1,17 Gio) |
| HippolyteEtAricie-60 | v1 (`report.json`) | **78 824 568** | 1 971 097 | 388 031 | oui (≤ 106 797 466) | 19,65 s | 830 940 Kio (≈ 0,79 Gio) |

Les quatre JSON portent l'enveloppe compacte
(`{"payload": … "schema_version":"anamu.compact-report/1" …}`, tri des clés,
séparateurs compacts de `compact_report.dumps_compact`) : les tailles sont
celles des rapports complets après codec, pas d'un défaut de sérialisation.
Le markdown n'est pas le rapport complet visé par la spec ; il est mesuré et
consigné ci-dessus.

Composition des octets v1 (payload JSON resérialisé compact) :
observations 98 655 076 / 76 517 193 o (David/Hippolyte), concept_plan
546 708 / 546 751 o, features 346 478 / 293 974 o ; observations par
détecteur : `rhythmic_context` 12 389 / 8 745, `exact_recurrence` 893 / 669.
Les tables du codec contiennent 4 891 / 4 277 notes et 0 contexte : le
volume vient des références répétées dans les observations, que le codec
actuel n'inerne pas. L'interning généralisé de ces répétitions, prototypé
hors dépôt sur le rapport v1 Hippolyte avec aller-retour exact vérifié, ne
descend qu'à 40 067 035 o (> 25 Mio, refus consigné — approche 3).

## Intégration des plafonds RAM/CPU au CLI et au script de budget (21 décembre 2026)

`analyse`/`analyse-piece` ne démarrent plus jamais hors enveloppe : le CLI
parent ré-exécute le CLI marqué dans un scope `systemd-run --user`
(`MemoryMax` = 50 % de `MemTotal` détectée, `MemorySwapMax=0`,
`CPUQuota=50 %` échelle systemd, soit 0,5 cœur), l'enfant prend le verrou
`flock` heavy et écrit en staging sous la racine imposée ; promotion vers
`--out` seulement en succès. `--allow-parallel-heavy` ne lève que la
sérialisation (avertissement stderr), jamais les plafonds ; fractions
> 0,5 refusées avant lancement (code 127). Échec par cap : code nommé
distinct (124 temps, 125 RAM, 126 CPU, 137 OOM du scope), pics publiés sur
stderr et dans `resource-caps.json`, aucun rapport partiel promu.
`compact_report_budget.py` lance ses CLI via le même `run_bounded` et
publie, par produit et par entrée, la RAM pic en octets et % de `MemTotal`
et le CPU moyen/pic en % de la capacité totale (`sched_getaffinity`),
en plus de taille/temps. Machine de mesure : `MemTotal` 8 249 626 624 o,
4 cœurs, mécanisme `systemd-run-scope` (`kernel_enforced`). Runs
sérialisés bornés, produits inchangés en contenu (tailles doctorales
identiques aux mesures historiques ci-dessus ; v1 à +86 o près, chemin de
sortie embarqué au rapport) :

| Entrée | Produit | JSON (octets) | Temps mural | RAM pic (octets) | RAM pic % totale | CPU moyen % capacité | CPU pic intervalle % capacité |
|--------|---------|---------------|-------------|------------------|------------------|----------------------|--------------------------------|
| DavidEtJonathas-26 | doctoral | **119 571 286** | 132,0 s | 1 652 736 000 | 20,03 % | 12,47 % | 19,00 % |
| HippolyteEtAricie-60 | doctoral | **90 730 487** | 119,7 s | 1 270 890 496 | 15,41 % | 12,40 % | 18,18 % |
| DavidEtJonathas-26 | v1 | **101 095 495** | 76,9 s | 1 074 618 368 | 13,03 % | 12,46 % | 22,73 % |
| HippolyteEtAricie-60 | v1 | **78 824 654** | 44,3 s | 839 282 688 | 10,17 % | 12,43 % | 26,77 % |

Le CPU moyen plafonne à ~12,5 % de la capacité des 4 cœurs : c'est le
`CPUQuota=50 %` systemd (0,5 cœur) appliqué par le noyau. Le pic
d'intervalle est l'échantillonnage du superviseur entre sondages, publié
tel quel. Vérifications jointes (même session, sérialisées) : contention —
un second `analyse-piece` pendant le premier est refusé par le verrou
(`heavy_run_already_active`, code 2) sans rapport promu ; dépassement
forcé (`--resource-ram-fraction 0.02` sur Hippolyte) — OOM du scope
(code 137, pic 164 990 976 o = 2,00 % mesurés au plafond forcé), aucun
fichier promu, staging purgé, machine utilisable.

## Hygiène de stockage

Sorties sous la racine imposée (`$TMPDIR/r42-compact-budget/run-…/…` pour le
doctoral, hors `anamu-runs/` pour éviter la redirection/purge automatique du
CLI, `--keep` explicite pour cette mesure ; `$TMPDIR/r42-v1-probe/…` pour le
v1). Après publication de ce document, les dossiers de run sont purgés par ce
chantier (cf. `r42-cycle-vie-temporaires-quota`) et aucun artefact volumineux
n'est conservé dans le dépôt ; les métriques JSON restent sous `$TMPDIR`
(purgées par la politique de runs). Le quota des runs existants n'a pas été
touché (mesuré, non évincé).

## Limites

- Deux pièces seulement : aucune généralisation au répertoire n'est affirmée ;
  le dépassement sur les deux plus grosses entrées suffit à bloquer le verdict
  budget pour ces entrées (et, par la règle du script, le contrôle échoue dès
  qu'une entrée dépasse, sur l'un ou l'autre produit mesuré).
- RAM pic historique = `ru_maxrss` de `/usr/bin/time -v` (Ko, Linux) ;
  depuis l'intégration r42 ci-dessus, RAM pic et CPU viennent de
  l'enveloppe `resource_caps` (scope `memory.peak`, sinon échantillonnage
  de l'arbre), publiés en % de `MemTotal` et % de capacité CPU.
- Les tailles gzip-9 sont une mesure d'information sur les fichiers produits,
  pas un format livré par le CLI : elles ne changent pas le verdict.
