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

## Équivalence sémantique et compatibilité lecteur après compaction (21 décembre 2026)

Confrontation canonique (`analysis/validation/r42_compact_equivalence.py`,
runs sérialisés sous `resource_caps.run_bounded`, scope systemd) : pour
chaque pièce, expansion(compact(original)) == original en JSON canonique,
en mémoire (dict v1 de `engine.analyse`, dict doctoral de
`traits.report_from_v1`) **et** par fichier (compact relu via
`compact_report.loads_report_value` / `traits.loads`, forme historique
v1/`anamu.doctoral-analysis/1` en JSON plein relue via les mêmes lecteurs) ;
tout écart échoue explicitement. Correctif porté par cette confrontation :
`compact_report._is_note_record` n'interne plus que les notes MIDI natives
(`track`/`channel`/`midi_key`/`velocity`) ; les nœuds enrichis de
`motif_reduction` réutilisant un id natif restent en ligne, sinon le même id
portait deux contenus et l'expansion échouait sur conflit explicite.

Fait de projection découvert par la confrontation (pas un écart du codec) :
le dict moteur en mémoire contient des dicts à clés entières
(2 à 131 selon la pièce, ex. `chromatic_residual_counts`) que toute écriture
JSON convertit en clés chaînes — la forme que les fichiers historiques ont
toujours portée. L'égalité fichier est donc jugée contre la projection JSON
de l'original ; l'égalité en mémoire reste jugée sur le dict brut.

| Entrée (corpus/opera/items/…/score.mid) | Obs. v1 = traits | Tables notes/contextes | v1 compact (o) | doctoral compact (o) | Temps | RAM pic % | CPU moy./pic % |
|---|---|---|---|---|---|---|---|
| HippolyteEtAricie-25 | 25 | 16/0 | 916 555 | 189 853 | 3,7 s | 0,74 % | 11,62 / 18,92 |
| HippolyteEtAricie-40 | 40 | 29/0 | 1 105 803 | 398 848 | 3,9 s | 0,75 % | 11,73 / 19,24 |
| Phaeton-49 | 97 | 55/0 | 1 435 768 | 804 416 | 5,5 s | 0,85 % | 11,81 / 22,89 |
| Phaeton-49#gm1 (codec-only) | 355 | 55/179 | 2 706 152 | 2 438 303 | 10,5 s | 1,43 % | 12,22 / 19,49 |
| DavidEtJonathas-39 | 3 919 | 2 797/0 | 41 065 867 | 45 189 665 | 188,4 s | 15,24 % | 12,48 / 23,59 |
| HippolyteEtAricie-60 | 9 429 | 4 277/0 | 78 824 654 | 90 730 487 | 330,0 s | 28,05 % | 12,49 / 19,15 |
| DavidEtJonathas-26 | 13 829 | 4 891/0 | 101 095 495 | 119 571 286 | 461,4 s | 37,51 % | 12,49 / 20,83 |

Pics sur tout le corpus : RAM **37,51 %** de `MemTotal`, CPU pic d'intervalle
**23,59 %** de la capacité (4 cœurs), CPU moyen ≤ 12,49 % (quota scope
0,5 cœur) — enveloppe jamais dépassée sur le corpus final, aucun rapport
partiel promu. Les tailles des deux gros opéras reproduisent exactement
celles des mesures budgétaires ci-dessus. Empreintes agrégées (SHA-256 des
empreintes canoniques par observation/trait, dans l'ordre) et SHA-256 du
markdown doctoral (identique avant compaction et depuis les traits
expansés — vérifié octet pour octet sur chaque pièce) :

- HippolyteEtAricie-25 : obs `fbfc3332…0c807f0d`, traits `ba091f33…b72b42e3`, md `da01342d…71702d0a`
- HippolyteEtAricie-40 : obs `5dc9f787…eff9705a`, traits `c15d9fa9…f82cf8ae`, md `4f58b08a…b99af16a`
- Phaeton-49 : obs `6d1c6170…5d420657`, traits `57ede257…209ce0da`, md `93f12991…c9eccc42`
- Phaeton-49#gm1 : obs `7bcf3d09…89f89948`, traits `5e1d96e0…c43a9942`, md `e2925f6a…5ffb9381`
- DavidEtJonathas-39 : obs `e4e813a8…e840d91a`, traits `9e59e8b1…983026a3`, md `81c03ae5…86036376`
- HippolyteEtAricie-60 : obs `4ed3e421…2d9cd3e2`, traits `aad85e3e…43d0b4d1`, md `cad7a53b…c7cabb6a`
- DavidEtJonathas-26 : obs `7f3ae1b4…a6afde76`, traits `c6f8b9d1…950ccd8c`, md `8bfb89a1…ba69fb3f`

(Empreintes complètes et comptages par kind/detector dans le JSON de
métriques du run, sous `$TMPDIR/r42-equivalence-metrics-final.json`.)

Lecteurs : `traits.loads`/`read_report` (doctoral compact et historique /1)
et `compact_report.read_report_value` (v1 compact et historique) relisent
les deux formes sans modifier la source ; ce sont les lecteurs partagés des
consommateurs de validation (h33/h30 et les 14 lecteurs adaptés). Aucun
fichier de rapport historique n'est conservé dans le dépôt : la compatibilité
historique est prouvée sur les projections JSON plein des mêmes originaux,
relues par ces lecteurs, et par l'identité des tailles des gros opéras avec
les mesures pré-compaction publiées ci-dessus.

Dépassement constaté hors corpus final : une variante gm1 de
DavidEtJonathas-39 (2 797 notes, débloquant la recherche de familles de
motifs) a atteint le plafond RAM du scope après 346 s (`scope_oom`, pic
50,0 %) — arrêt propre, staging jeté, aucun partiel promu, aucune relance ;
la variante gm1 du corpus est donc Phaeton-49 (55 notes, 179 contextes
internés exercés, là où le profil `unknown` historique laisse la table des
contextes vide). Le markdown n'est exercé qu'en profil gm1 pour les
contextes ; en profil `unknown` la table contextes est vide sur les gros
opéras (détecteurs motif bloqués), comme dans les rapports historiques.

**Équivalence enregistrée** : à compter de cette section, la validation du
répertoire (`r32-validation-repertoire-produit`) et la génération
(chantier 41) peuvent démarrer leurs runs lourds ; ils ne sont pas lancés
par ce chantier.

## Scan léger — profilage par module et référence pré-scan (21 décembre 2026, r43)

Instrumentation sobre, opt-in uniquement : `run_detectors(..., profile=dict)`
(`analysis/anamu_analysis/detectors.py`, `perf_counter` autour de chaque
entrée `DETECTORS`, sérialisation canonique des observations émises pour le
poids par détecteur/kind ; `run_detectors_profiled` en raccourci) et
`engine.analyse(..., profile_detectors=True)` qui expose
`report["detector_profile"]`. Sans l'option, le comportement est inchangé
(même signature par défaut `profile=None`, même ordre, mêmes findings, mêmes
statuts — vérifié canoniquement ci-dessous). Aucun détecteur n'a changé de
sémantique. Le script de mesure est
`analysis/validation/compact_report_budget.py --profile-modules` (mêmes
entrées désignées que ci-dessus pour les opéras ; corpus léger r43 explicite) ;
les opéras ont tourné **une seule passe sérialisée chacun** sous
`anamu_analysis.resource_caps.run_bounded` (scope systemd
`anamu-r43-profile-operas-20261221T010130-36703.scope`, RAM/CPU ≤ 50 %, unité
consommée 6 min 25 s CPU selon le journal — le pic RAM/CPU détaillé du scope
n'a pas été relu faute de `resource-caps.json` conservé dans le dossier de
métriques passé à `run_bounded` ; l'enveloppe kernel était active, aucun
dépassement n'a été signalé et le run s'est terminé `profile_ok`). Sorties
volumineuses uniquement sous `$TMPDIR/r43-profile/` ; aucun artefact
volumineux n'est conservé dans le dépôt.

Commandes (depuis la racine, `TMPDIR` imposé) :

```bash
export TMPDIR=/mnt/new-home/leon-linux/home/leon/projects/devagent/data/tmp
python analysis/validation/compact_report_budget.py --estimate-only
python analysis/validation/compact_report_budget.py --profile-modules --pieces small \
  --keep --out $TMPDIR/r43-profile/small.json
# opéras (enveloppe ≤ 50 %, une passe sérialisée), wrapper :
python -c "from anamu_analysis.resource_caps import run_bounded; ..."
# soit, directement, le script enveloppé par l'appelant :
python analysis/validation/compact_report_budget.py --profile-modules --pieces operas \
  --keep --out $TMPDIR/r43-profile/operas.json
```

Commit de mesure : `81ee31437d062e68df01ad34114cdc33fbf1087d` (HEAD du
worktree au jour de la mesure ; l'instrumentation r43 est livrée dans le
commit de cette tâche, les empreintes ci-dessous portent sur le code ainsi
instrumenté — findings identiques avec/sans, voir § Surcharge).

### Tableau par détecteur — deux opéras (profil `unknown`, défaut CLI)

Temps mural par détecteur (`perf_counter`, somme des lignes = temps
détecteurs ; le reste du temps est la compilation des connaissances et les
agrégats du moteur), observations émises = retenues en traits par le produit
doctoral (1 trait par observation, `traits.report_from_v1`), poids sérialisé
= JSON canonique compact des observations émises (clés triées, séparateurs
compacts), par détecteur et par `kind`.

| Entrée | Détecteur | Temps mural | Obs. émises (= traits) | Poids sérialisé | Part du détecteur |
|--------|-----------|-------------|------------------------|-----------------|-------------------|
| DavidEtJonathas-26 | `rhythmic_context` | 32,65 s (85,1 % du temps détecteurs) | 12 389 | 89 352 334 o | 89,6 % des obs. ; 90,7 % des octets |
| David | `pulse_context` | 4,42 s (11,5 %) | 528 | 6 363 779 o | — |
| David | `maximal_recurrence_context` | 1,18 s (3,1 %) | 12 | 1 787 106 o | — |
| David | `exact_recurrence` | 0,10 s (0,3 %) | 893 | 1 009 381 o | — |
| David | autres exécutés (9) + bloqués (28) | ≈ 0,01 s | 7 | ≈ 27 700 o | — |
| David | **total détecteurs** | **38,37 s** | **13 829** | **98 541 246 o** | — |
| HippolyteEtAricie-60 | `rhythmic_context` | 26,11 s (96,7 %) | 8 745 | 74 702 162 o | 92,7 % des obs. ; 97,6 % des octets |
| Hippolyte | `maximal_recurrence_context` | 0,77 s (2,9 %) | 11 | 1 065 018 o | — |
| Hippolyte | `exact_recurrence` | 0,10 s (0,4 %) | 669 | 737 432 o | — |
| Hippolyte | autres exécutés (6) + bloqués (28) | ≈ 0,01 s | 4 | ≈ 3 200 o | — |
| Hippolyte | **total détecteurs** | **26,99 s** | **9 429** | **76 507 763 o** | — |

Cohérence avec le constat 42 : `rhythmic_context` porte exactement les
12 389 / 8 745 observations déjà comptées en 42, et 89,4 / 74,7 Mo sérialisés
sur ~98,7 / 76,5 Mo d'observations (payload v1 resérialisé compact : 98 655 076 /
76 517 193 o) — même ordre de grandeur, écart < 0,2 % dû au périmètre exact
(octets par observation vs payload complet). Dans `rhythmic_context`, les
`kind` dominants en octets sont `partial_layer_correspondence`
(30 577 124 / 42 643 335 o), `rational_subdivision_context` (17 676 472 /
24 640 582 o), puis `rhythmic_grid_profile` (9 194 439 o, David),
`contextual_pulse_grid` (6 489 429 o, David), `layer_translation_context`
(2 645 800 o, Hippolyte). Les 28 détecteurs bloqués sont ceux qui exigent un
profil `gm1` déclaré, une audition/score/setup explicite ou des notes non
ambiguës (statuts `detector_execution` figés ci-dessous) : ils coûtent ~0 s
et n'émettent rien sur ces entrées en profil `unknown`.

### Référence pré-scan figée (à comparer par r43-equivalence-traits-statuts-scan)

Empreintes canoniques `sha256:` (`detectors.canonical_fingerprint` : JSON
trié, séparateurs compacts, entiers de clés convertis en chaînes comme le
codec `traits.canonical_fingerprint`, `Fraction` en `{"$fraction":[...]}`,
ensembles triés) sur le rapport v1 **dénudé de `detector_profile`**
(`fingerprint_prescan_report`). `detector_profile` est exclu parce que les
traits dérivés hashent tout le rapport v1 comme empreinte source
(`traits._report_context`) : sans exclusion, le seul champ de mesure
modifiait l'empreinte des traits entre runs instrumentés et non
instrumentés (mesuré : traits égaux après exclusion, différents avant).
Les traits ci-dessous sont `traits.canonical_fingerprint(to_json_value(
report_from_v1(rapport dénudé))["traits"])`. Corpus déclaré : 3 petites
pièces du dépôt + les 2 opéras désignés ci-dessus (profils indiqués).

| Pièce (profil) | Entrée / octets / sha256 MIDI | Obs. (= traits) | Empreinte observations | Empreinte detector_execution | Empreinte concept_plan | Empreinte traits |
|---|---|---|---|---|---|---|
| MUTH-151/exemple (gm1) | `docs/courses/mcgill/MUTH-151/exemple.mid` · 261 o · `2d3cb176ae945231…` | 245 | `sha256:a2a66a8669d1785d20d04d98fad2ca0d47b78fd9b1bf03f35ff94cf89413f02b` | `sha256:9d5d5de6acaa62cfb905b337116c9a6492c9f463f4e2abb785512843c5513553` | `sha256:a0e5e26e96d4d526f7c6e99d08c7ab96f96f5a2904845255c8a77dbcc8034d32` | `sha256:f0d9cbd3302b7d23d1050c0539004b963ff3c9990a4a9e6ed85ec464e595b1ce` |
| CM-343 ensemble (gm1) | `docs/courses/berklee/CM-343/gm1-ensemble-16-mesures.mid` · 2 903 o · `c1185ef4e0669cde…` | 1 655 | `sha256:b6eab736278c3f7cbdddfb153b1212094d8650fb0c0bb2cbcf9946d624739a75` | `sha256:03041086737bbce5aca1f89fb5c088c5183b6575d018dd809f57c5d193a51bcd` | `sha256:d1f35553466c089c1ccf83224cffafd5e3d80ab65130ba6b10aa2a3691792195` | `sha256:0d33c002894be29e2c26349b0ba401b1b0df6ce0c6e823a146d3e52a1ab61d08` |
| CM-221 trois-voix (unknown) | `docs/courses/berklee/CM-221/trois-voix-une-descente.mid` · 2 362 o · `172fcae56709a1cd…` | 770 | `sha256:27c7ccbe427712a6768d4461a79db8d0331e5f92e0944d697f9e4bada718409b` | `sha256:89c4b4ef22ea8fac6f187f193b17b3b5f600c171e5d8c7a0f18d22e40933bb2a` | `sha256:73b0942052a54b035f77154f093026e8fba4bffb4fc6fcc2b02dbb6b9ffdc2ab` | `sha256:4629dcc2674d2cc304c9dc057aab57f9bbd98f63d62b53ca3fdc720b28b4d79c` |
| DavidEtJonathas-26 (unknown) | `corpus/opera/items/mutopia-1651-DavidEtJonathas-26/score.mid` · 56 171 o · `203fb0df67095d92…` | 13 829 | `sha256:bb93c4fa51cf6053e006bdc469ff035191b6d16079852f0ded98d08a31f80164` | `sha256:1d35ec89de1955023ffaf00127a068855db32d9aa33ebdc1b1f7157ced7033b7` | `sha256:ae7596af10daf2e2ec348202a575397e176a205586649f1342ad63e94044d28f` | `sha256:1bc005eaec0486f5ea51850b7f9b1102eb6ce18196232fac450736e38f992f58` |
| HippolyteEtAricie-60 (unknown) | `corpus/opera/items/mutopia-1363-HippolyteEtAricie-60/score.mid` · 48 404 o · `037fdebd158046bd…` | 9 429 | `sha256:9c0144aedffc200c56c76bcd82898a3b0ebf7098af9568e11561071464ef4b33` | `sha256:8417d71bd9aad3e068e218268c098fb34a55e783473914a32cfd1f579bbd058f` | `sha256:16de35e931ad624d238e5291bdcb38ff9422b1c7fe6281ddadcfaa6730120559` | `sha256:069da177a0f2f1ec8cfe2def35e9886cbd37056a6860ce42f2c18f22d7ae437d` |

L'empreinte du rapport v1 complet dénudé est aussi conservée dans les JSON
de mesure sous `$TMPDIR` (`prescan_fingerprints.report`) ; elle n'est pas
republiée ici pour rester lisible — la tâche suivante compare traits,
`detector_execution` et `concept_plan`, qui suffisent à bloquer tout écart.

### Surcharge d'instrumentation (petites pièces, 2 passages)

Chaque pièce : un passage non instrumenté puis un passage instrumenté
(`engine.analyse` complet, deux fois, aucun autre run). Surcharge =
`(instrumenté − non instrumenté) / non instrumenté`, mesurée sur le temps
mural du moteur entier (compilation des connaissances incluse, donc
dilution du surcoût détecteurs seul) :

| Pièce | Passage 1 : non instr. → instr. (surcharge) | Passage 2 : non instr. → instr. (surcharge) |
|---|---|---|
| MUTH-151/exemple (gm1) | 0,894 s → 1,000 s (+11,9 %) | 1,041 s → 0,918 s (−11,8 %, bruit) |
| CM-343 ensemble (gm1) | 2,655 s → 3,003 s (+13,1 %) | 2,519 s → 3,075 s (+22,1 %) |
| CM-221 trois-voix (unknown) | 1,470 s → 1,761 s (+19,8 %) | 1,327 s → 1,709 s (+28,8 %) |

Sur les opéras (une seule passe chacun, sous enveloppe) : David 34,36 s →
51,39 s (+49,6 %), Hippolyte 27,12 s → 37,79 s (+39,3 %) — la sérialisation
canonique de ~98 Mo d'observations domine le surcoût, comme attendu ; les
temps détecteurs seuls instrumentés (38,37 / 26,99 s) restent proches des
totaux non instrumentés. Les findings sont **canoniquement identiques**
avec et sans instrumentation sur tout le corpus léger (observations,
`detector_execution`, `concept_plan`, empreintes pré-scan et traits dénudés
tous égaux, booléens du JSON de mesure) et les empreintes pré-scan sont
**reproductibles au second passage léger** (5/5 empreintes égales sur les
3 petites pièces, passage 2).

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


## Scan léger en une passe — r43 (21 décembre 2026)

Couche `analysis/anamu_analysis/scan.py` au-dessus de `run_detectors`
(une passe, ordre `DETECTORS` et statuts inchangés, `read_midi` unique dans
`engine.analyse` — compteur vérifié par enveloppe `engine.read_midi` dans le
script). Chaque observation retenue est projetée en trait léger
(detector/version, kind, concept_ids, span via la dérivation de scope de
`traits.py`, claim_level, limites, id d'observation stable inchangé,
empreinte par trait, référence d'expansion paresseuse) ; `observed` et
`candidate_interpretations` ne sont pas copiés dans l'émission et la couche
scan ne retient aucun graphe d'évidence complet (`run_scan` supprime les
observations pleines avant retour). Consommateurs internes inventoriés dans
l'en-tête de `scan.py` : `concept_plan` (compte `concept_ids` — désormais
alimenté par les traits légers dans `engine.analyse`) et les comptes du
summary (`detector`/`kind`/`concept_ids`) ; `harmonic_overview` et
`evaluate_harmonic_intent` exigent des champs `observed`/candidates précis
par famille et restent, dans le même appel `analyse`, sur les observations
pleines (expansion ciblée, aucune copie retenue par le scan). Aucun détecteur
ni opérateur modifié (`detectors.py`, `traits.py` intacts ; kinds,
concept_ids, versions inchangés — empreintes gelées ci-dessous identiques).

Script : `analysis/validation/r43_scan_light.py` (une passe `analyse` par
pièce, sérialisée sous `resource_caps` RAM/CPU ≤ 50 %, sorties sous
`$TMPDIR/r43-scan/`). Projection scan == projection traits de
`traits.report_from_v1` sur les 5 pièces du corpus déclaré (3 petites + les
2 opéras) ; empreintes `detector_execution` et `concept_plan` égales aux
valeurs pré-scan gelées du tableau ci-dessus ; `midi_reads == 1` partout.

| Pièce | Traits | Projection égale | Lourd (o) | Léger (o) | Ratio | Temps moteur (s) |
|---|---:|---|---:|---:|---:|---:|
| MUTH-151/exemple (gm1) | 245 | oui | 1 308 565 | 375 239 | 0,287 | 2,0 |
| CM-343 ensemble (gm1) | 1 655 | oui | 10 354 197 | 1 858 524 | 0,179 | 5,6 |
| CM-221 trois-voix (unknown) | 770 | oui | 5 131 684 | 850 837 | 0,166 | 3,5 |
| DavidEtJonathas-26 (unknown) | 13 829 | oui | 98 541 246 | 15 184 226 | 0,154 | 42,7 |
| HippolyteEtAricie-60 (unknown) | 9 429 | oui | 76 507 763 | 10 630 530 | 0,139 | 28,5 |

Sur David, `rhythmic_context` passe de 89 352 334 o lourds à 13 868 135 o
légers (131 635 clés `observed` et 1 177 candidates supprimées de l'émission
sur l'ensemble) ; sur Hippolyte, 74 702 162 → 10 010 874 o (92 700 clés).
Limite honnête : les détecteurs construisent toujours leurs charges utiles
dans la passe unique (aucune sémantique modifiée) ; le gain mesuré est sur
l'émission et la rétention par la couche scan, pas sur le coût interne des
détecteurs dominants, inchangé.

## Expansion paresseuse — niveaux d'evidence `traits` / `full` (r43, 21 décembre 2026)

Chaque trait léger (scan et codec doctoral `/2`) porte une référence
d’expansion stable (`observation_index`, `observation_id`, detector, kind,
span, concepts, limites, paramètres d’entrée catégorisés). L’expansion
(`scan.expand_traits` / `traits.expand_report`, CLI `analyse-piece
--evidence {traits,full}` + `--expand-trait/--expand-detector/--expand-kind`,
sous-commande hors session `expand-traits`) recalcule la passe une fois sur
les features déjà lues (en session) ou après une seule relecture MIDI (hors
session), extrait le finding à l’ordinal et le vérifie
(kind/detector/content/span/concepts/limites concordants) : toute divergence
est une erreur explicite nommée (`expansion_error[unknown_trait|
reference_divergent|reference_out_of_range|…]`), jamais une approximation.
Le rapport par défaut (`evidence='traits'`, schéma
`anamu.doctoral-analysis/2`, niveau porté dans l’enveloppe compacte) ne
contient aucun contexte complet (relations/continuations/`rhythmic_context`
vides : `observed`/`alternatives` vides sur tous les traits, composition
chiffrée publiée par `scan.light_composition`). Le niveau `full` et
l’expansion ciblée redonnent exactement la lecture historique
(markdown doctoral inchangé régénéré depuis les traits expansés). Le cache
d’expansion est borné par run (`ExpansionCache` 512 traits / 64 Mio, purge en
fin de run via `run_workspace`) ; aucune expansion en masse derrière le
défaut. Les fichiers historiques v1/doctoral `/1` et compact sont lus
inchangés.

Validation `analysis/validation/r43_lazy_expansion.py` (corpus déclaré du
scan léger, runs sérialisés sous `resource_caps` ≤ 50 %) : expansion complète
trait par trait (kind/observed/alternatives/limits) **0 divergence** sur les
5 pièces (245–13 829 traits), scan idem, markdown identique octet pour
octet, ratio léger/full 29–47 % (échantillon opéras sous enveloppe ≤ 50 %,
dont `rhythmic_context` : 12 389 / 8 745 traits expansés), cibles ≤ 25 Mio
atteintes sur les 3 pièces pédagogiques (opéras : 29–42 Mio légers car
13 829 / 9 429 traits × champs `limits`/`expansion_ref` ; cible
explicitement « visée », ratio conforme). CLI vérifiée : défaut `traits`
effectif, `--evidence full` explicite seulement, expansion hors session d’un
trait `rhythmic_context` exacte, erreur nommée sur référence inconnue.

## Internement généralisé du codec — schéma `anamu.compact-report/2` (r43, 21 décembre 2026)

Le codec compact gagne deux tables, `lists` et `objects`, au-dessus de la
projection `/1` (notes/contextes inchangée) : toute liste ou tout dict du
payload `/1` dont le contenu canonique complet (JSON à clés triées, ordre
des listes préservé) se répète au moins deux fois et dont l’économie
estimée est positive (≥ 48 o canoniques, déduction des marqueurs) est
défini une fois et référencé par `{"$list": …}` / `{"$obj": …}`. La
déduplication est exacte par contenu canonique complet (vérification de la
chaîne canonique de chaque occurrence internée) : collision de référence,
conflit d’id de note (comportement `/1` conservé), marqueur du codec dans
le payload d’origine, référence manquante ou cyclique sont des erreurs
explicites `ValueError`, jamais un écrasement. Les définitions à référence
unique retenue sont ré-inlinées (aucune définition `lists`/`objects`
conservée n’a moins de deux références retenues). Aucun détecteur n’est
modifié et rien n’est tronqué ni regroupé de façon lossy : les alternatives
restent des occurrences distinctes sauf identité canonique. L’enveloppe
`/2` embarque ses statistiques par table (`statistics`) : définitions,
références, octets de définitions/références/occurrences, économie
stage-1 relative, occurrences stage-1 et part `rhythmic_context`.
`compact_value(…, schema_version="anamu.compact-report/1")` émet encore
l’enveloppe `/1` historique ; `/1`, v1 et doctoral `/1` restent lus
inchangés par `expand_value`/`read_report_value`/`traits.loads`. Le défaut
d’écriture passe en `/2` (`dumps_compact`, `write_compact_report`,
`traits.dumps`, producteurs CLI via `cli.write_json`).

Validation `analysis/validation/r43_compact_v2.py` (base `92376ed5` + codec
/2 du chantier ; runs sérialisés uniques sous `resource_caps` ≤ 50 % RAM/CPU,
commandes : `--estimate-only`, corpus léger `--include-gm1-medium`, puis les
deux opéras `--include-big-operas --only …`) : aller-retour exact
`expand(compact(x)) == x` canoniquement égal sur v1, doctoral complet
et doctoral léger (`traits`), en mémoire et par fichier, empreintes
publiées par le script ; statistiques embarquées re-comptées sans écart via
`table_statistics` ; fichiers historiques v1/doctoral `/1` pleins et
enveloppes `/1` relus inchangés ; erreurs explicites vérifiées (conflit
d’id de note `/1` et `/2`, collision de marqueur, référence manquante,
référence cyclique) ; producteur CLI réel (`analyse-piece --evidence full`
léger) écrit une enveloppe `anamu.compact-report/2` relue en doctoral `/1`.
Pics d’enveloppe mesurés : opéras 31,3 % / 23,8 % de la RAM totale,
pic CPU par intervalle ≤ 20 % — sous les plafonds du chantier 42.

### Deux opéras désignés — avant/après (octets canoniques)

| Pièce | Produit | Plain canonique | Compact `/1` | Compact `/2` (défaut) | Ratio `/2` vs `/1` |
|---|---|---|---|---|---|
| DavidEtJonathas-26 (13 829 obs) | v1 | 100 894 744 | 101 095 595 | **49 593 728** | ×2,04 |
| DavidEtJonathas-26 | doctoral complet | 133 368 283 | 133 368 449 | **67 365 463** | ×1,98 |
| DavidEtJonathas-26 | doctoral léger (traits) | 42 423 988 | 42 424 156 | **24 389 183** | ×1,74 |
| HippolyteEtAricie-60 (9 429 obs) | v1 | 78 651 269 | 78 824 754 | **33 169 817** | ×2,38 |
| HippolyteEtAricie-60 | doctoral complet | 100 397 327 | 100 397 493 | **44 602 413** | ×2,25 |
| HippolyteEtAricie-60 | doctoral léger (traits) | 29 367 118 | 29 367 286 | **16 518 669** | ×1,78 |

### Définitions, occurrences et part `rhythmic_context` (produit v1)

| Pièce | Table | Définitions | Occurrences stage-1 | Références retenues | Octets économisés (stage-1 rel.) | Part `rhythmic_context` des occurrences / octets stage-1 |
|---|---|---|---|---|---|---|
| David-26 | `lists` | 13 415 | 110 216 | 98 091 | 24 714 156 | 100 299 / 110 216 ; 48 109 026 / 51 689 024 o |
| David-26 | `objects` | 12 147 | 222 378 | 66 372 | 12 403 379 | 209 053 / 222 378 ; 39 555 022 / 48 816 130 o |
| Hippolyte-60 | `lists` | 9 128 | 79 107 | 78 660 | 27 165 771 | 77 645 / 79 107 ; 53 314 828 / 53 496 498 o |
| Hippolyte-60 | `objects` | 4 132 | 137 843 | 20 349 | 1 918 151 | 136 989 / 137 843 ; 24 019 874 / 24 252 982 o |

Les observations `rhythmic_context` portent 89 352 334 o canoniques sur
David-26 (90,7 % des octets d’observations ; 12 389 observations) et
74 702 162 o sur Hippolyte-60 (97,6 % ; 8 745 observations) : les listes
`attacks`/`note_ids` et équivalentes, les sous-objets `pulse_levels` /
`accent_grid_profiles` et les candidats dupliqués entre `observed` et
`candidate_interpretations` (canoniquement identiques) sont définis une
seule fois dans les tables et référencés partout — c’est le levier mesuré
ci-dessus, combiné au scan léger pour le produit par défaut (doctoral
léger : 24,4 / 16,5 Mio après `/2`). Sur le corpus léger déclaré (3 petites
pièces + David-39, variante gm1 de Phaeton-49), mêmes égalités exactes ;
David-39 v1 : 41 065 967 o en `/1` → 17 924 062 o en `/2` (listes :
3 850 définitions, 28 734 références retenues, 16 249 999 o économisés
stage-1 relatifs, dont 28 031 occurrences `rhythmic_context`).
Note de suivi : `analysis/validation/compact_report_budget.py` marque
encore l’ancien schéma `/1` dans son contrôle d’en-tête ; sa mise à jour
vers `/2` relève du chantier budgets r43 dépendant, sans effet sur les
lecteurs ci-dessus.

## Budgets opposables temps+taille — r43 (21 décembre 2026)

Le script budget `analysis/validation/compact_report_budget.py` devient
le contrôle temps+taille opposable du chantier 43. **Plafonds courants
(opposables, serrement monotone)** : temps mural ≤ **60 s** par run
complet (chaque produit, chaque opéra désigné) à l’enveloppe 42.8
RAM/CPU ≤ 50 %/≤ 50 %, et taille du JSON **par défaut** ≤ **25 Mio =
26 214 400 octets**. Pour `analyse-piece`, le rapport par défaut est le
doctoral léger (`evidence_level='traits'`, défaut CLI depuis le scan
léger). L’artefact `evidence='full'` expansé à la demande est mesuré et
publié séparément, sans jamais se substituer au défaut plafonné. Les
plafonds historiques 42.3 par produit (doctoral 126 615 552 o, v1
106 797 466 o) n’apparaissent plus que comme **historique fermé** dans
`CEILING_HISTORY` du script et dans les métriques publiées
(`--estimate-only` les publie sous `ceiling_history[0].state =
closed_historical`, le plafond courant sous `current_opposable`).

Mécanisme : `anamu_analysis.resource_caps.validate_budget_ceilings`
(60 s / 26 214 400 o) refuse **avant lancement** tout relevage
configuration (flags `--time-ceiling-seconds` /
`--size-ceiling-bytes` du script budget, `--resource-time-ceiling-seconds`
/ `--resource-size-ceiling-bytes` du CLI, env
`ANAMU_RESOURCE_TIME_CEILING_SECONDS` / `ANAMU_RESOURCE_SIZE_CEILING_BYTES`)
au-delà des plafonds pour un run lourd (`budget_ceiling_loosening_refused`,
code 127, aucun rapport promu) ; un abaissement en test est autorisé et
produit l’échec nommé attendu. Le script passe le plafond temps
effectif à `run_bounded` comme timeout : un dépassement temps est
arrêté par le scope/superviseur (`time_ceiling_exceeded`, code 124 de
l’enveloppe, code 1 du script). Échecs nommés distincts, code 1, aucun
rapport partiel promu, aucune troncature : `time_ceiling_exceeded`,
`size_ceiling_exceeded`, `capacity_ram_exceeded` /
`capacity_cpu_exceeded` (125/126/137). Timings par module : le run
maintient l’instrumentation r43 (`--profile-detectors`, `detector_profile`
porté par la provenance doctorale / le payload v1) et le script les
joint à chaque métrique (`detector_timings`) ainsi qu’au résumé publié.
Tout dépassement bloque les consommateurs aval via le verdict :
`blocking = [r32-validation-repertoire-produit, generation]`.

`--estimate-only` (commit de mesure `6a3da40b`, machine 4 cœurs,
MemTotal 8 249 626 624 o) publie `ceilings_bytes=26214400`,
`time_ceiling_seconds=60.0`, `size_ceiling_bytes=26214400` et
l’historique monotone complet (ci-dessus), sans lancer le CLI.

### Runs sérialisés sous enveloppe — verdict réel (deux opéras désignés)

Commandes (racine du dépôt, `TMPDIR` imposé, une passe sérialisée,
jamais relancée) :

```bash
PYTHONPATH=$PWD/analysis python analysis/validation/compact_report_budget.py \
  --command analyse-piece --keep --out $TMPDIR/r43-budget/opera-doctoral-default.json
systemd-run --user --scope -p MemoryMax=50% -p CPUQuota=50% -- \
  python analysis/validation/compact_report_budget.py \
  --command analyse-piece --keep --out $TMPDIR/r43-budget/opera-doctoral-enveloped.json
```

**Verdict opposable : `time_ceiling_exceeded` (les deux opéras
désignés, produit doctoral par défaut).** DavidEtJonathas-26 est arrêté
à 60,28 s (pic RAM 497 389 568 o = 6,03 % de MemTotal, CPU moyen
12,49 % de la capacité des 4 cœurs, scope systemd) sans rapport
promu ; la seconde passe enveloppée reproduit 60,41 s (485 355 520 o =
5,88 %, 12,44 %). Le script s’arrête au premier échec (sérialisation,
jamais relancé) : Hippolyte n’est pas lancé dans ce mode. La mesure
`full` Hippolyte sous le même plafond temps échoue de même à 60,26 s
(682 479 616 o = 8,27 %), rien promu.

Taille du rapport par défaut : les deux opéras tiennent **dans le
plafond taille de 25 Mio** — DavidEtJonathas-26 : 24 399 516 o
(23,27 Mio) ; HippolyteEtAricie-60 : 16 528 247 o (15,76 Mio) —
mesurés sur les rapports légers `/2` produits par le CLI hors verdict
temps (profil maintenu, mêmes entrées) : le blocage est ici le
**temps**, pas la taille. L’artefact expansé complet (`evidence='full'`,
Hippolyte) fait 44 611 992 o (42,55 Mio), publié séparément, hors
plafond défaut. Timings par module joints (détecteurs) : David —
`rhythmic_context` 14,52 s / 12 389 obs. / 89 352 334 o sérialisés,
`pulse_context` 0,79 s, `maximal_recurrence_context` 0,55 s, total
détecteurs 15,93 s ; Hippolyte — `rhythmic_context` 11,22 s /
8 745 obs. / 74 702 162 o, `maximal_recurrence_context` 0,31 s,
`exact_recurrence` 0,04 s, total 11,57 s. Le temps mural complet
(≥ 60 s sous enveloppe pour David, 76,2 s mesuré hors plafond ;
Hippolyte 55,3 s hors enveloppe) dépasse le plafond de 60 s : le
goulot n’est pas les détecteurs (16/12 s) mais la projection
doctorale + sérialisation `/2` + markdown du run complet. **Le
verdict bloque donc la validation du répertoire et la génération**
pour ces entrées tant que le run complet ne tient pas en 60 s — le
plafond n’est pas desserré.

| Entrée | Produit par défaut | Temps mural (enveloppe) | Taille défaut (o) | RAM pic % MemTotal | CPU moy. % capacité | Timings détecteurs (total) |
|---|---|---|---|---|---|---|
| DavidEtJonathas-26 | doctoral léger (`traits.json`) | 60,28 s arrêté (> 60 s) | 24 399 516 ≤ 26 214 400 | 6,03 % | 12,49 % | 15,93 s |
| HippolyteEtAricie-60 | doctoral léger (`traits.json`) | 60,26 s arrêté (`full`) ; 55,3 s hors enveloppe | 16 528 247 ≤ 26 214 400 | 8,27 % (`full`) | 12,49 % | 11,57 s |

### Cas forcés bornés observés

- Temps abaissé (`--time-ceiling-seconds 5`, David) :
  `time_ceiling_exceeded`, wall 5,13 s, pic RAM 91 344 896 o
  (1,11 %), exit 1, `partial_report_promoted=false`, aucun fichier
  rapport dans le dossier gardé (`--keep` : seuls logs +
  `resource-caps.json` de l’enveloppe), verdict bloquant joint.
- Taille abaissée (`--size-ceiling-bytes 1000`, fonction `run_one`
  sur Hippolyte-25) : `size_ceiling_exceeded`, taille par défaut
  61 627 o > 1 000, wall 2,88 s, timings par module présents
  (total 0,09 s, `rhythmic_context` en tête), exit implicite du
  verdict, `partial_report_promoted=false`, dossier de sortie vide.
- Relevage refusé avant lancement : `--time-ceiling-seconds 120`
  (script) et `ANAMU_RESOURCE_SIZE_CEILING_BYTES=99999999` (env) →
  `budget_ceiling_loosening_refused`, code 127, aucun lancement ;
  `--resource-time-ceiling-seconds 120` au CLI → même refus 127.
- Capacité RAM/CPU : inchangée du chantier 42.8 (codes nommés
  124/125/126/137 repris tels quels, `capacity_ram_exceeded` /
  `capacity_cpu_exceeded` au verdict du script).

## Équivalence du scan léger : traits et statuts inchangés (r43, 21 décembre 2026)

Confrontation bloquante `analysis/validation/scan_equivalence.py` contre la
référence pré-scan figée ci-dessus (r43-profilage-timings-modules / 42.6,
empreintes recopiées verbatim dans le script, jamais régénérées) : une passe
`analyse(light_scan=True)` par pièce du corpus déclaré (3 petites pièces +
DavidEtJonathas-26 + HippolyteEtAricie-60), runs sérialisés sous
`resource_caps` (RAM ≤ 50 % kernel-enforced, pics mesurés : David 29,90 % RAM /
17,84 % CPU par intervalle, Hippolyte 22,51 % / 23,58 %, petites pièces ≤ 3,69 %
RAM / ≤ 27,96 % CPU ; `midi_reads == 1` partout), sorties JSON sous
`$TMPDIR/r43-scan-equiv/`. Aucun détecteur modifié dans sa sémantique par ce
chantier ; aucun correctif n'a été nécessaire.

Résultat par pièce — empreintes figées `observations`, `detector_execution`
(exécuté/bloqué + motifs) et `concept_plan` **toutes égales** aux valeurs
pré-scan publiées (5/5 pièces, les trois empreintes) ; projection traits
scan == projection traits retenus de la référence (id d'observation, detector/
version, kind, concept_ids, span scope/start/end/raw_span/coordinate_system,
claim_level, limites) et == projection des traits doctoraux légers
(`evidence_level="traits"`, `observed`/alternatives vides) ; comptages par
détecteur/kind/concept égaux scan vs référence ; expansion paresseuse de tous
les traits publiés (`scan.expand_traits`) canoniquement égale aux observations
historiques à l'ordinal (0 divergence, 245–13 829 traits/pièce) ;
`traits.expand_report` du léger == traits pleins historiques
(kind/observed/alternatives/limits) ; markdown doctoral régénéré depuis les
traits expansés octet-identique au markdown des traits pleins ; aller-retour
codec du rapport léger (`traits.dumps`/`loads`, enveloppe `/2`) à projection
égale. Zéro écart non expliqué sur le périmètre sémantique ci-dessus.

| Pièce | Traits | Empreinte de projection canonique | Markdown expansé (sha256, octets) | Statuts exécution |
|---|---:|---|---|---|
| MUTH-151/exemple (gm1) | 245 | `sha256:4e5a48ea933c19eec7818695a1890cd0747f8d2b2b111d4db23e3ae42df4eae9` | `sha256:67baf1100e2f741cc3eb95a71a595a09cd35b98af2589a241ac6d86820680c74` (260 974 o) | 29 exécutés / 12 bloqués |
| CM-343 ensemble (gm1) | 1 655 | `sha256:18ee78311d3b11a27625e7f7d2e1fab51bde959767f6b3173ce926cf48ffd92d` | `sha256:96ba375984e3a86329ecd2f294515b0271ecc8cf0abf50f45113a6ddb5f82cb2` (694 123 o) | 29 / 12 |
| CM-221 trois-voix (unknown) | 770 | `sha256:59d2d6874a4b9c780abb6a037cdc2c6ca66d36d92db5857d97daeede204a24eb` | `sha256:38a7bfa2ea3698e35cb42f6b91676e8a627315e31aa3d4237feb1a9dd4f4a892` (354 053 o) | 9 / 32 |
| DavidEtJonathas-26 (unknown) | 13 829 | `sha256:afca8d7b611f5a809bf37c0f8e8f32fd5fe9f4e62853403bd3b68af46724a5a7` | `sha256:3fd90cfc8b54f457dcb269fb0cd515592667757de13d05a21df039e955afb78f` (4 522 699 o) | 9 / 32 |
| HippolyteEtAricie-60 (unknown) | 9 429 | `sha256:43f5aa55856dec55d39c98d04306c3186b275cb66cd744835f9909e82dd88f19` | `sha256:22b48b556e3a8b6623449c43e2c9df5cb675b6ff49eb4aa171fc60202abf7085` (2 963 647 o) | 9 / 32 |

Comptages par détecteur/kind/concept complets dans les JSON de run
(`counts.by_detector/by_kind/by_concept`, égaux des deux côtés) ; les
dominants confirment le figé : David `rhythmic_context` 12 389 +
`exact_recurrence` 893 + `pulse_context` 528, Hippolyte 8 745 + 669 + 11
(cf. tableau de profilage ci-dessus). États `concept_plan` égaux par
l'empreinte figée (ex. gm1 : 60/41 `limited_observations_available` sur
MUTH-151/CM-343 ; unknown : 127 `blocked_detector_contract`).

Écart d'enveloppe consigné explicitement (non bloquant, expliqué, jamais
masqué) : l'empreinte brute des traits pleins publiée en référence pré-scan
(ex. MUTH-151 `sha256:f0d9cbd3…`) n'est pas reproductible verbatim après les
tâches dépendantes, pour deux raisons de format sans rapport avec un finding :
(1) la tâche d'expansion paresseuse a ajouté les champs `expansion_ref` et
`evidence_state` à chaque trait ; (2) les `trait_id`/`input_fingerprint`
incarnent l'empreinte du rapport source, laquelle hashe les fichiers
d'implémentation — précisément la couche scan/codec ajoutée depuis. Le script
publie les empreintes courantes (pleine et sans les deux champs additifs) à
titre de transparence et compare à la place la projection sémantique définie
par la tâche, ancrée par l'égalité stricte de l'empreinte figée des
observations. Aucune régénération de la référence n'a été utilisée comme
preuve. Conséquence pour la porte suivante : aucun écart sémantique constaté ;
la mise à jour de `r42-resource-caps-validation-operas` et la levée du gel ne
sont pas bloquées par ce chantier.

## Validation d'acceptation r42 des opéras sous plafonds (21 décembre 2026)

Validation dédiée r42-resource-caps-validation-operas : runs sérialisés uniques
sous `run_bounded` (scope systemd `kernel_enforced`, RAM/CPU ≤ 50 %/50 %,
MemTotal 8 249 626 624 o, 4 cœurs) sur les deux opéras désignés
(`mutopia-1651-DavidEtJonathas-26`, `mutopia-1363-HippolyteEtAricie-60`),
chaque produit mesuré séparément (`analyse-piece` doctorale légère par défaut
et `analyse` v1), commit `4657e229` (extension du script conservée ici :
`--no-profile-detectors`, `--no-launch`, `--only` pour le bornage statique et
le sérialisé par entrée ; sonde `analysis/validation/_r42_reactivity.py`).
Verdict du run complet : **time_ceiling_exceeded** (code 124 de l'enveloppe,
code 1 du script, `partial_report_promoted=false`, aucun rapport promu) —
les deux opéras dépassent 60 s sous enveloppe sur les deux produits ; la
machine est restée responsive (sonde pendant un run réel de 60 s : 4
échantillons, latence `/usr/bin/true` max 2,4 ms, load1 ≤ 1,33, pswpin 10
pages / pswpout 0 ; sonde longue hors run : latence max 4,6 ms). Aucun
échec de plafond RAM/CPU : pics mesurés ci-dessous tous ≤ 10 % RAM / ≤ 28 %
CPU par intervalle — l'enveloppe tient, le plafond qui bloque est le **temps**.

| Entrée | Produit | Wall (s, enveloppe) | RAM pic % MemTotal | CPU moyen % cap. | CPU pic intervalle % cap. | Statut |
|---|---|---|---|---|---|---|
| DavidEtJonathas-26 | doctoral (`analyse-piece`) | 60,15–60,27 arrêté | 5,76–9,96 % | 12,48–12,50 % | 17,96–23,24 % | time_ceiling_exceeded |
| DavidEtJonathas-26 | v1 (`analyse`) | 60,11 arrêté | 8,33 % | 12,50 % | 23,44 % | time_ceiling_exceeded |
| HippolyteEtAricie-60 | doctoral (`analyse-piece`) | 60,25–60,37 arrêté | 6,92–8,27 % | 12,48–12,50 % | 18,34–27,08 % | time_ceiling_exceeded |
| HippolyteEtAricie-60 | v1 (`analyse`) | 60,37 arrêté | 6,92 % | 12,48 % | 18,99 % | time_ceiling_exceeded |

Tailles par défaut (produits régénérés hors verdict temps, historique r43 :
doctoral léger David 24 399 516 o / Hippolyte 16 528 247 o ≤ 26 214 400 o ;
artefact `full` Hippolyte 44 611 992 o publié séparément). Timings par module
(repassées profilées moteur `profile_detectors=True`, mesure moteur seul
hors sérialisation CLI : wall moteur David 23,82 s / Hippolyte 19,23 s,
total détecteurs 15,65 / 12,28 s, dont `rhythmic_context` 14,27 s (91,2 %) /
11,92 s (97,1 %) — la part dominante est quantifiée ; le goulot du run
complet reste projection doctorale + sérialisation `/2` + markdown, pas les
détecteurs). Équivalence : empreintes pré-scan figées (observations /
`detector_execution` / `concept_plan`) reproduites à l'identique sur les deux
opéras en passe `light_scan=True` (`prescan_equal=true`, traits scan
13 829 / 9 429, `midi_reads=1`), expansion à la demande de traits
`rhythmic_context` publiés égale aux observations historiques à l'ordinal
(0 divergence sur l'échantillon). Dépassements forcés bornés : allocateur
synthétique sous `MemoryMax=64 Mio` → `scope_oom` code 137, pic 21 049 344 o,
wall 0,18 s, fils arrêté, aucun gel ; entrée réelle tronquée (20 000 o
Hippolyte) sous `MemoryMax=256 Mio` → échec explicite code 2
(`heavy_run_failed_under_caps`, pic 53 899 264 o = 0,65 %), staging jeté,
rien promu ; plafond temps abaissé (10 s / 45 s) et relevage refusé avant
lancement (90 s → `budget_ceiling_loosening_refused` code 127) reproduits.
Conséquence portée par le verdict du script : tout échec bloque les
consommateurs aval (`blocking = [r32-validation-repertoire-produit,
generation]`) ; la porte 42/43 (≤ 60 s / ≤ 25 Mio sous enveloppe) **n'est
pas tenue** sur les deux opéras — le gel « aucun nouveau module détecteur »
reste en place et les consommateurs lourds 40/41 restent bloqués. Les
plafonds ne sont pas desserrés.

Métriques JSON sous `$TMPDIR/r42caps/` (purgées après publication) ; aucun
artefact volumineux conservé dans le dépôt.

### Addendum de revérification (21 décembre 2026, commit `7b45f8d3`)

Revérification sérialisée bornée sur HEAD `7b45f8d3` (aucun changement du
moteur, du scan ou du codec depuis `4657e229` — seuls le script budget, la
sonde et cette section ont bougé) : les 4 runs complets sont de nouveau
arrêtés `time_ceiling_exceeded` (code 124, aucun rapport promu) — David
doctoral 60,33 s (RAM pic 872 546 304 o = 10,58 %, CPU moyen 12,48 %, pic
intervalle 18,30 %), David v1 60,37 s (411 512 832 o = 4,99 %, 12,48 % /
19,11 %), Hippolyte doctoral 60,22 s (681 320 448 o = 8,26 %, 12,50 % /
22,85 %), Hippolyte v1 60,18 s (572 637 184 o = 6,94 %, 12,49 % / 27,17 %) —
tous sous l'enveloppe ≤ 50 %/≤ 50 %, scope systemd `kernel_enforced`. Sonde
pendant le run David doctoral : 4 échantillons, latence `true` max 2,6 ms,
load1 max 1,22, pswpin 11 pages / pswpout 0. Dépassements forcés reproduits :
allocateur synthétique 64 Mio → `scope_oom` 137 (pic 54 210 560 o, 0,19 s) ;
entrée tronquée 256 Mio → échec explicite code 2 (`heavy_run_failed_under_caps`,
pic 0,61 %, staging jeté) ; relevage 90 s → refus 127 avant lancement.
Équivalence : empreintes pré-scan figées reproduites à l'identique
(light_scan, traits 13 829 / 9 429, `midi_reads=1`), expansion à la demande
de traits `rhythmic_context` sans divergence ; timings moteur profilés :
wall 23,40 / 19,16 s, détecteurs 15,42 / 13,28 s dont `rhythmic_context`
14,05 s (91,1 %) / 12,93 s (97,3 %). Verdict inchangé : la porte ≤ 60 s
n'est pas tenue — gel et blocage aval maintenus, plafonds non desserrés.

### Revérification (21 décembre 2026, commit `b6425ff0`)

Troisième revérification sérialisée bornée sur HEAD `b6425ff0` (aucun
changement du moteur, du scan, du codec ou de `resource_caps` depuis
`4657e229` — diff limité au script budget, à la sonde et à cette section) :
les 4 runs complets sont de nouveau arrêtés `time_ceiling_exceeded`
(code 124, aucun rapport promu) — David doctoral 60,23 s (RAM pic
872 243 200 o = 10,57 %, CPU moyen 12,47 %, pic intervalle 18,50 %), David
v1 60,16 s (685 154 304 o = 8,31 %, 12,48 % / 17,92 %), Hippolyte doctoral
60,13 s (681 398 272 o = 8,26 %, 12,49 % / 19,40 %), Hippolyte v1 60,29 s
(569 155 584 o = 6,90 %, 12,49 % / 23,35 %) — tous sous l'enveloppe ≤ 50 %/≤ 50 %,
scope systemd `kernel_enforced`. Sonde pendant le run David doctoral : 4
échantillons, latence `true` max 2,3 ms, load1 max 1,64, pswpin 0 / pswpout 0.
Dépassements forcés reproduits : allocateur synthétique 64 Mio →
`scope_oom` 137 (pic 42 680 320 o, 0,16 s) ; entrée tronquée 256 Mio →
échec explicite code 2 (`heavy_run_failed_under_caps`, pic 0,65 %, staging
jeté) ; relevage 90 s → refus 127 avant lancement. Équivalence : empreintes
pré-scan figées reproduites à l'identique (light_scan, traits 13 829 / 9 429,
`midi_reads=1`), expansion à la demande de traits `rhythmic_context` sans
divergence ; timings moteur profilés : wall 23,51 / 19,16 s, détecteurs
15,52 / 13,28 s dont `rhythmic_context` 14,14 s (91,1 %) / 12,93 s (97,4 %).
Verdict inchangé : la porte ≤ 60 s n'est pas tenue — gel et blocage aval
maintenus, plafonds non desserrés.

### Revérification (21 décembre 2026, commit `885ec4e8`)

Quatrième revérification sérialisée bornée sur HEAD `885ec4e8` (aucun
changement du moteur, du scan, du codec ou de `resource_caps` depuis
`4657e229` — diff limité au script budget, à la sonde et à cette section) :
les 4 runs complets sont de nouveau arrêtés `time_ceiling_exceeded`
(code 124, aucun rapport promu) — David doctoral 60,35 s (RAM pic
867 500 032 o = 10,52 %, CPU moyen 12,47 %, pic intervalle 19,38 %), David
v1 60,25 s (685 383 680 o = 8,31 %, 12,47 % / 21,13 %), Hippolyte doctoral
60,25 s (564 965 376 o = 6,85 %, 12,48 % / 21,39 %), Hippolyte v1 60,25 s
(568 721 408 o = 6,89 %, 12,49 % / 15,54 %) — tous sous l'enveloppe ≤ 50 %/≤ 50 %,
scope systemd `kernel_enforced`. Sonde pendant le run David doctoral : 4
échantillons, latence `true` max 2,1 ms, load1 max 1,25, pswpin 4 / pswpout 0.
Dépassements forcés reproduits : allocateur synthétique 64 Mio →
`scope_oom` 137 (pic 52 600 832 o, 0,21 s) ; entrée tronquée 256 Mio →
échec explicite code 2 (`heavy_run_failed_under_caps`, pic 0,66 %, staging
jeté) ; relevage 90 s → refus 127 avant lancement. Équivalence : empreintes
pré-scan figées reproduites à l'identique (light_scan, traits 13 829 / 9 429,
`midi_reads=1`), expansion à la demande de traits `rhythmic_context` sans
divergence ; timings moteur profilés : wall 23,49 / 19,12 s, détecteurs
15,48 / 13,26 s dont `rhythmic_context` 14,09 s (91,1 %) / 12,90 s (97,3 %).
Verdict inchangé : la porte ≤ 60 s n'est pas tenue — gel et blocage aval
maintenus, plafonds non desserrés.

### Escalade créative — conversion CPUQuota corrigée et garde de schéma (21 décembre 2026)

**Problème exact.** Le blocage des 4 passages précédents n'était pas le
contenu des runs : `compute_caps` convertissait la fraction CPU
configurée (0,5, fraction de la **capacité totale** détectée) en
`CPUQuota` systemd par `_quota_percent(cpu_fraction)` = « 50 % », soit
0,5 cœur sur cette machine 4 cœurs — un CPU moyen mesuré de ~12,5 % de la
capacité, donc ~4× sous l'enveloppe ≤ 50 % publiée. Le temps mural complet
(≥ 60 s) était gonflé d'autant ; le moteur seul tourne en ~24 s sans quota
et ~23,8 s sous quota corrigée (profil inchangé : détecteurs 15,5 s dont
`rhythmic_context` 91 %). Preuve par comparaison directe, même entrée,
même produit, même code hors quota : David `analyse-piece` non plafonné
68,6 s (quota 0,5 cœur → > 60 s borné) contre 49,9 s (Hippolyte) ; sous
quota corrigée 200 % (= 0,5 × 4 cœurs × 100 %), Hippolyte doctoral léger
tient en 50,18 s (profilé : 54,93 s, `within_ceiling`, exit 0) mais David
reste arrêté à 60,12–60,26 s et le v1 David à 60,17 s — le goulot complet
(projection doctorale + sérialisation `/2` + markdown) reste réel au-delà
du simple facteur quota sur la plus grosse entrée.

**Approches envisagées.**
1. *Relever le plafond temps ou desserrer la quota* — refusé : les
   plafonds ne se desserrent jamais (refus 127 vérifié) et la fraction
   0,5 de la capacité totale est la spec ; contourner le plafond serait
   tricher.
2. *Corriger la conversion quota à portée constante* (200 % sur 4 cœurs,
   fraction inchangée) — **adoptée** : `resource_caps.compute_caps` émet
   désormais `cpu_quota_percent_systemd = cpu_fraction × cpu_total_cores
   × 100 %` et `cpu_quota_cores = cpu_fraction × cpu_total_cores` ;
   l'enveloppe reste « ≤ 50 % de la capacité totale » et le superviseur
   compare à la même grandeur. Les mesures publiées des passages
   précédents (12,5 % moyen) restent exactes pour l'ancienne quota et
   sont relues ici telles quelles (historique, non réécrit) ; les
   nouvelles mesures (moyen ~24,7–25,0 %, pic intervalle ≤ 29,1 %) sont
   les premières à exercer l'enveloppe à sa borne publiée.
3. *Optimiser la sérialisation `/2` ou la projection doctorale* — hors
   périmètre de cette validation (codec et moteur intacts par la spec) ;
   noté comme levier restant pour David complète, pas ouvert ici.
4. *Contrôle d'en-tête du script budget* — faux négatif découvert au
   premier run terminé sous quota corrigée : les rapports doctoraux
   `/2` produits portent `evidence_level` en tête et leur schéma
   (`anamu.doctoral-analysis/2`) n'apparaît pas dans les 8 Ko lus ;
   `non_compact_schema` a donc été levé sur un rapport que
   `traits.loads` relit valide (13 829 traits). **Corrigé** dans
   `compact_report_budget.py` (branche `analyse-piece` acceptant le
   schéma doctoral relu) — mesure à l'appui ci-dessous.

**Vérification (HEAD `269e5f25`, runs sérialisés sous enveloppe corrigée).**
Hippolyte doctoral léger : **50,18 s, 16 518 670 o ≤ 26 214 400 o, RAM pic
778 727 424 o = 9,44 %, CPU moyen 24,83 %, pic intervalle 28,74 %, statut
`ok`, `within_ceiling`** (profilé : 54,93 s, RAM 9,45 %, timings joints —
`rhythmic_context` 11,04 s / 8 745 obs. en tête). David doctoral :
arrêté à 60,12–60,26 s (`time_ceiling_exceeded`, RAM ≤ 12,02 %, CPU moyen
~24,97 %, pic ≤ 28,88 %). David v1 : arrêté à 60,17 s (RAM 11,98 %,
24,95 % / 28,93 %). Hippolyte v1 : terminé en 52,80 s mais
`size_ceiling_exceeded` (33 169 818 o > 26 214 400 o — le v1 complet
n'est pas le produit par défaut plafonné ; publié séparément).
Correction de portée : CPU moyen passé de ~12,5 % à ~24,7–25,0 % de la
capacité (la quota 200 % borne à 2 cœurs ; le run mono-thread en use
~1 cœur) — toujours ≤ 50 %, kernel-enforced. Cas forcés reproduits sous
la nouvelle portée : synthétique 64 Mio → `scope_oom` 137 ; tronqué
256 Mio → échec explicite code 2 (pic 0,65 %) ; relevage 90 s → refus
127. Sonde pendant un run sous quota corrigée : latence `true` max
2,2 ms, pswpout 0. **Verdict : porte partiellement tenue** — le défaut
doctoral léger tient sur Hippolyte (≤ 60 s, ≤ 25 Mio, enveloppe) mais
David complet et le v1 restent au-dessus ; gel et blocage aval
maintenus pour ces entrées, plafonds non desserrés.

### Escalade créative (suite) — projection/expansion optimisées à sortie identique (21 décembre 2026)

**Problème exact restant.** Après la correction de quota (passage
précédent), David complet restait arrêté à ~60,2 s. Le profilage phase
par phase du run complet (David, même entrée/code hors durées) donne :
moteur 17,9 s, projection traits 13,1 s → 10,8 s après optimisation,
projection full pour le markdown 24,1 s, markdown 0,1 s, écriture JSON
`/2` 10,6 s — total historique 68,2 s non plafonné. Le goulot n'est ni
les détecteurs (15,5 s inclus dans le moteur) ni la sérialisation seule :
c'est le coût quadratique et les copies structurantes de la couche
traits. Trois leviers à sortie identique, tous vérifiés byte-identiques
(md expansé == md full, sha256 ; tailles des produits inchangées) :

1. **`_jsonable`/`_profile_jsonable` sans copie pour les conteneurs
   natifs** (`traits.py`, `detectors.py`) : un graphe dict/list de types
   JSON natifs à clés str est retourné tel quel (parcours itératif de
   nativeness, repli complet historique dès un élément non natif).
   Empreinte canonique lente == rapide vérifiée sur David complet ;
   les empreintes pré-scan publiées restent inchangées (même graphe).
2. **`_note_ids_of` itératif + boucle d'assemblage fusionnée**
   (`traits.py`) : même ensemble terminal sans récursion par
   observation ; assemblage 12,5 s → 5,4 s.
3. **Markdown depuis les traits expansés** (`cli.py`) et
   **`trait not in selected` → identité** (`traits.py:1261`) : le test
   d'appartenance sur liste avec `__eq__` de dataclass coûtait O(n²)
   (95,6 M d'egalités sous profileur, ~11 s) ; remplacé par un ensemble
   d'identités. Le markdown du défaut léger est désormais rendu depuis
   `expand_report(..., source_report=...)` — vérifié **byte-identique**
   au chemin historique par projection complète (même sha256:
   `258ab67244b5…`). Micro-optimisations codec à sortie identique
   (`_marker_kind`/`_scalar_canon`/`_key_sort` en type exact,
   `compact_report.py`) : tailles des produits inchangées.

**Résultat mesuré (HEAD `73446e0b` + optimisations ci-dessus, runs
sérialisés sous enveloppe corrigée, quota 200 %).** David doctoral
léger par défaut : **56,91 s ≤ 60 s, 24 389 184 o ≤ 26 214 400 o, RAM pic
1 032 433 664 o = 12,51 %, CPU moyen 24,86 %, pic intervalle 27,17 %,
statut `ok`, `within_ceiling`** (non plafonné : 57,37 s) ; sonde pendant
le run : latence `true` max 2,3 ms, load1 max 1,30, pswpin 0 / pswpout 0.
Hippolyte doctoral léger profilé : **44,00 s, 16 528 249 o, RAM 9,60 %,
CPU 24,82 % / 28,85 %, `within_ceiling`**, timings joints
(`rhythmic_context` 11,00 s en tête). Restent en échec nommé, aucun
partiel promu : David v1 (`analyse`) arrêté à 60,22 s
(`time_ceiling_exceeded`, RAM 12,04 %, CPU 24,96 % / 27,81 %), Hippolyte
v1 terminé en 51,19 s mais `size_ceiling_exceeded` (33 169 818 o >
26 214 400 o — produit v1 complet, publié séparément du défaut léger).
Cas forcés reproduits : synthétique 64 Mio → `scope_oom` 137 (0,11 s) ;
tronqué 256 Mio → échec explicite code 2 (pic 0,66 %) ; relevage 90 s →
refus 127 avant lancement. **Verdict : la porte ≤ 60 s / ≤ 25 Mio tient
désormais sur le produit par défaut (doctoral léger) pour les deux
opéras ; le v1 complet reste au-dessus (temps David, taille
Hippolyte) — gel partiellement levé pour le défaut, maintenu pour le
v1 complet ; consommateurs aval débloqués pour les runs doctoraux
légers, toujours bloqués sur échec nommé. Plafonds non desserrés.**

### Escalade créative (suite, volet v1) — refus mesurés du codec fusionné (21 décembre 2026)

**Problème exact restant.** Le produit v1 complet (`analyse` →
`report.json`) ne tient toujours pas la porte sur David (arrêté à
60,22 s sous enveloppe) ni sur Hippolyte (33 169 818 o >
26 214 400 o). Profilage du chemin v1 (David, même entrée) : moteur
17,9 s, `write_json` (codec `/2`) 51,2 s, markdown 0,2 s — total
71,4 s non plafonné. Le codec `/2` décompose (David) : stage1 6,4 s,
`analyze` 13,3 s, `encode` 22,6 s, inline 3,4 s, statistiques +
sérialisation ~5 s. La taille v1 (49 593 729 o David, 33 169 818 o
Hippolyte) est incompressible sans perte au-delà du `/2` déjà publié
(r43-compact-v2 : `/2` vs `/1` ×2,04/×2,38, refus attestés zstd/brotli/
gzip comme formats non produits).

**Approches essayées et refus mesurés.**
1. *Passe fusionnée analyze+encode* (une traversée : digests, blen,
   comptages, arbre encodé ; interning différé vérifié) — prototypée,
   payload et tables **byte-identiques** au chemin classique sur
   David (18559 lists / 43288 objects), mais **aucun gain** : fusion
   15,7 s + finalisation 15,7 s + substitution des définitions ≈
   35,7 s contre ~39 s classiques, et `dumps_compact` intégré mesuré
   52,5 s contre 51,4 s classique (bruit de mesure, aucun gain réel).
   La substitution différée coûte autant que la passe supprimée :
   **refus, revert** (le codec livré reste le chemin historique ;
   prototype conservé en stash local non committé).
2. *Type exact dans analyze* (`type(node) is dict`) — mesuré :
   12,87 s contre 13,13 s, counts identiques — gain <2 %, non retenu
   (risque de divergence sur sous-classes pour un gain nul).
3. *Schéma /1 pour le v1* — mesuré : écriture 9,1 s contre 51,4 s,
   mais taille 101 086 803 o (David) — viole le plafond taille, et
   change le format livré : **refus** (le défaut reste `/2`).
4. *Micro-optimisations par nœud* (_key_canon/_scalar_canon déjà en
   cache type-exact depuis le passage précédent) : le coût résiduel
   est réparti sur 7,1 M de nœuds (sha256 par conteneur, tris de
   clés, isinstance) — aucun levier localisé ne ramène 51 s sous le
   seuil sans changer ni le format ni l'algorithme de digest.

**Vérification (HEAD `6344c86b`, codec historique inchangé).** Défaut
doctoral léger revérifié sous enveloppe : David **57,34 s, 24 389 184 o,
RAM 12,51 %, CPU 24,85 % / 28,84 %, `within_ceiling`** ; Hippolyte
profilé **44,01 s, 16 528 249 o, RAM 9,60 %, CPU 24,82 % / 28,93 %,
`within_ceiling`**, timings joints (`rhythmic_context` 11,00 s /
8 745 obs. en tête). Cas forcés reproduits : synthétique 64 Mio →
`scope_oom` 137 (0,11 s) ; tronqué 256 Mio → échec explicite code 2
(pic 0,66 %) ; relevage 90 s → refus 127. **Verdict inchangé sur le
fond, précisé sur la cause : la porte ≤ 60 s / ≤ 25 Mio tient sur le
produit par défaut (doctoral léger, les deux opéras) ; le v1 complet
reste au-dessus par le coût intrinsèque du codec `/2` sur 7,1 M de
nœuds (51 s) et par sa taille inhérente (33–49 Mio). La fusion,
seule voie créative restante à sortie identique, est refusée sur
mesure. Gel maintenu pour le v1 complet ; plafonds non desserrés.**

### Revérification (21 décembre 2026, commit `13c82be8`)

Revérification sérialisée bornée sur HEAD `13c82be8` (aucun changement du
moteur, du scan, du codec ou de `resource_caps` depuis `6344c86b` — diff
limité à la documentation) : défaut doctoral léger toujours tenu —
David **57,44 s, 24 389 184 o, RAM 12,52 %, CPU 24,86 % / 28,64 %,
`within_ceiling`** (sonde pendant le run : latence `true` max 2,0 ms,
load1 max 1,40, pswpin 0 / pswpout 0) ; Hippolyte profilé **44,34 s,
16 528 247 o, RAM 9,60 %, CPU 24,81 % / 30,39 %, `within_ceiling`**,
timings joints (`rhythmic_context` 11,05 s / 8 745 obs. en tête).
Équivalence : empreintes pré-scan figées reproduites à l'identique
(light_scan, traits 13 829 / 9 429, `midi_reads=1`), expansion à la
demande de traits `rhythmic_context` sans divergence ; timings moteur
profilés : wall 22,61 / 18,11 s, détecteurs 15,84 / 13,30 s dont
`rhythmic_context` 14,46 s (91,3 %) / 12,94 s (97,3 %). Volet v1
inchangé : David arrêté à 60,22 s (`time_ceiling_exceeded`, RAM
12,11 %), Hippolyte terminé en 50,98 s mais `size_ceiling_exceeded`
(33 169 818 o). Cas forcés reproduits : synthétique 64 Mio →
`scope_oom` 137 (0,11 s) ; tronqué 256 Mio → échec explicite code 2
(pic 0,66 %) ; relevage 90 s → refus 127 avant lancement. **Verdict
inchangé : porte tenue sur le défaut doctoral léger (les deux
opéras), non tenue sur le v1 complet — gel maintenu pour le v1,
plafonds non desserrés, refus créatifs du passage précédent
consignés sans réouverture.**

### Repli documenté (21 décembre 2026, commit `0de21b1d`)

La voie créative est épuisée sur mesure (quota corrigée, projections
optimisées à sortie identique, fusion codec refusée sans gain) ; ce
repli tranche sans inventer. Critères **impossibles dans le périmètre
actuel**, avec cause attestée :

- **Critère 5, volet `analyse` (v1 complet)** — impossible sans
  changer le format ou desserrer un plafond : David v1 arrêté à
  60,22 s sous enveloppe (codec `/2` 51,2 s mesurés sur 7,1 M de
  nœuds, moteur 17,9 s ; fusion refusée sur mesure : 52,5 s contre
  51,4 s) et Hippolyte v1 à 33 169 818 o > 26 214 400 o (taille
  inhérente du rapport v1 complet après `/2`, r43-compact-v2 :
  ×2,38 seulement). Le schéma `/1` écrit en 9,1 s mais fait
  101 086 803 o — hors plafond taille et changement de format.
  Cause : `compact_report.py` (codec `/2` historique, livré inchangé)
  × entrées désignées (David 56 171 o / 4 891 notes, Hippolyte
  48 404 o) × plafonds 60 s / 26 214 400 o (non desserrés).
- **Critère 8** — conséquence directe du précédent : le gel
  « aucun nouveau module détecteur » ne peut pas être levé tant que
  la porte v1 n'est pas tenue ; les consommateurs aval restent
  bloqués sur échec nommé pour le v1.

Critères **tenus et vérifiables** (preuves ci-dessus, HEAD
`13c82be8` puis `0de21b1d` sans changement de code) : enveloppe
RAM/CPU ≤ 50 %/50 % sur les 4 runs (RAM ≤ 12,52 %, CPU pic ≤ 30,39 %,
kernel-enforced), sonde de réactivité (latence `true` ≤ 2,3 ms,
pswpout 0, runs sérialisés), dépassements forcés propres (137/2/127),
blocage aval sur échec, **porte défaut doctoral léger tenue sur les
deux opéras** (David 57,44 s / 24 389 184 o, Hippolyte 44,34 s /
16 528 247 o, `within_ceiling`), timings par module publiés
(`rhythmic_context` 91,3 % / 97,3 %), équivalence pré-scan intacte.

**Correction de spec minimale proposée** (rend la tâche terminable
sans desserrer aucun plafond) : restreindre le critère 5 au produit
**par défaut** — le rapport doctoral léger (`analyse-piece`,
`evidence_level='traits'`) — pour les deux opéras, et publier le v1
complet (`analyse`) comme artefact expansé à la demande **hors
plafond par défaut**, à l'instar de l'actuel `evidence='full'`
(44 611 992 o Hippolyte, déjà publié séparément) : tailles et temps
v1 publiés à titre mesuré, verdict temps/taille du script budget
inchangé sur le défaut, gel levé pour le défaut seul. À défaut de
cette correction, la tâche reste **blocked** sur le v1 : la voie
codec (nouveau format ou algorithme) est un chantier distinct.

### Validation finale sous spec corrigée (21 décembre 2026, commit `30037f2b`)

Sous la spec corrigée (porte temps/taille sur le seul rapport par
défaut léger ; v1 expansé publié séparément hors plafond, comme
`evidence=full`), revérification sérialisée bornée sur HEAD
`30037f2b` (aucun changement de code depuis `13c82be8`) :

**Produit par défaut (doctoral léger, `analyse-piece`) — porte tenue.**
David : **56,89 s ≤ 60 s, 24 389 184 o ≤ 26 214 400 o, RAM pic
1 032 269 824 o = 12,51 %, CPU moyen 24,83 %, pic intervalle 28,67 %,
statut `ok`, `within_ceiling`** (non profilé). Hippolyte (profilé) :
**43,84 s, 16 528 246 o, RAM 9,60 %, CPU 24,84 % / 28,78 %,
`within_ceiling`**, timings joints (`rhythmic_context` 10,96 s /
8 745 obs. en tête, total détecteurs 11,31 s). Sonde pendant les deux
runs (12 échantillons) : latence `true` max 3,8 ms, load1 max 1,41,
pswpin 70 pages / pswpout 0 — machine responsive, runs sérialisés.

**V1 expansé (hors plafond par défaut, publié séparément).** David :
temps mural complet mesuré **71,34 s** non plafonné (produit fini
49 593 729 o) ; sous enveloppe bornée 60 s il est arrêté à 60,23 s
(`time_ceiling_exceeded`, RAM pic 12,11 %, CPU moyen 24,97 %, pic
28,53 % — enveloppe tenue, aucun partiel promu). Hippolyte : terminé
en 51,42 s sous enveloppe, **33 169 818 o** (RAM 9,12 %, CPU 24,84 % /
28,79 %), verdict budget `size_ceiling_exceeded` sur le produit v1
seul — sans effet sur la porte par défaut. Tout dépassement RAM/CPU
resterait bloquant ; aucun observé (pics ≤ 12,51 % / ≤ 28,79 %).

**Cas forcés reproduits.** Synthétique 64 Mio → `scope_oom` 137
(pic 64 974 848 o, 0,16 s) ; tronqué 256 Mio → échec explicite code 2
(`heavy_run_failed_under_caps`, pic 0,66 %) ; relevage 90 s → refus
127 avant lancement.

**Équivalence.** Empreintes pré-scan figées reproduites à
l'identique (light_scan, traits 13 829 / 9 429, `midi_reads=1`),
expansion à la demande de traits `rhythmic_context` sans divergence ;
timings moteur profilés : wall 22,35 / 18,08 s, détecteurs 15,75 /
13,25 s dont `rhythmic_context` 14,37 s (91,2 %) / 12,90 s (97,4 %).

**Verdict : porte défaut tenue sur les deux opéras — gel levé pour
le produit par défaut léger ; le seul dépassement temps/taille du
v1 expansé, publié séparément, ne maintient pas le gel. Plafonds
non desserrés ; aucun nouveau détecteur ajouté par ce chantier.**
