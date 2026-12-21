# Budgets ≤ 25 Mio et métriques taille/temps/RAM — deux plus gros opéras (chantier 42)

**20 décembre 2026 · commit `f4afb27371e4a2dd91c0a8f026042e0e2cf377e0`**
(script `91eb4ecf` + correctif `--out` `f4afb273` ; codec compact livré en `64cb3263`).

## Verdict : budget dépassé, échec explicite, aucune troncature

Le script de contrôle `analysis/validation/compact_report_budget.py` échoue
(code 1) sur les deux entrées : même après le codec compact
`anamu.compact-report/1`, chaque `traits.json` complet dépasse très largement
le budget de 25 Mio (26 214 400 octets). Aucune troncature silencieuse n'est
appliquée : le rapport complet est écrit en entier, mesuré, puis le script
refuse la validation. **Ce verdict bloque la validation du répertoire produit
(`r32-validation-repertoire-produit`) pour ces deux entrées** tant qu'une
représentation ≤ 25 Mio n'est pas livrée par un autre chantier (le codec
compact seul ne suffit pas sur le rapport doctoral complet).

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

## Exécution (sérialisée, unique, après codec compact)

Une analyse à la fois, jamais en parallèle, jamais relancée en cas d'échec ;
`--allow-parallel-heavy` jamais passé. Les entrées (~50 Ko) sont sous le seuil
heavy du CLI (512 Kio) : la sérialisation est donc assurée par ce script
(sous-processus séquentiel), pas par le verrou CLI.

```bash
export TMPDIR=/mnt/new-home/leon-linux/home/leon/projects/devagent/data/tmp
python analysis/validation/compact_report_budget.py \
  --keep --out $TMPDIR/r42-budget-metrics-v2.json   # code de sortie 1
```

Commande CLI par entrée (mesurée sous `/usr/bin/time -v`) :

```bash
python -m anamu_analysis --repo <racine> analyse-piece \
  corpus/opera/items/<entrée>/score.mid --out <TMPDIR>/r42-compact-budget/run-<horodatage>-<pid>/<entrée>/
```

## Métriques mesurées

| Entrée | `traits.json` (octets) | `report.md` (octets) | × budget 25 Mio | Temps mural | RAM pic enfant (`time -v`, maxrss) |
|--------|------------------------|----------------------|------------------|-------------|-------------------------------------|
| DavidEtJonathas-26 | **119 571 286** | 4 522 699 | 4,56× | 60,176 s | 1 623 920 Kio (≈ 1,55 Gio) |
| HippolyteEtAricie-60 | **90 730 487** | 2 963 647 | 3,46× | 43,651 s | 1 230 492 Kio (≈ 1,17 Gio) |

Les deux rapports portent bien l'enveloppe compacte
(`{"payload": … "schema_version":"anamu.compact-report/1" …}`, tri des clés,
séparateurs compacts de `compact_report.dumps_compact`) : le dépassement est
celui du rapport complet après codec, pas d'un défaut de sérialisation.
Le `report.md` n'est pas la cible du budget (« rapport complet » = JSON) mais
est mesuré et consigné ci-dessus ; il tient seul dans le budget.

## Hygiène de stockage

Sorties sous la racine imposée
(`$TMPDIR/r42-compact-budget/run-20261220T232533-57494/…`, hors `anamu-runs/`
pour éviter la redirection/purge automatique du CLI, `--keep` explicite pour
cette mesure unique). Après publication de ce document, le dossier de run est
purgé par ce chantier (cf. `r42-cycle-vie-temporaires-quota`) et aucun artefact
volumineux n'est conservé dans le dépôt ; les métriques JSON restent sous
`$TMPDIR/r42-budget-metrics-v2.json` (purgées par la politique de runs).
Le quota des runs existants n'a pas été touché (mesuré, non évincé).

## Limites

- Le budget vise le rapport JSON complet (`analyse-piece`, format `both` par
  défaut) ; un rapport `analyse` (v1) non mesuré ici ne peut pas être déclaré
  conforme par substitution.
- Deux pièces seulement : aucune généralisation au répertoire n'est affirmée ;
  le dépassement sur les deux plus grosses entrées suffit à bloquer le verdict
  budget pour ces entrées (et, par la règle du script, le contrôle échoue dès
  qu'une entrée dépasse).
- RAM pic = `ru_maxrss` de `/usr/bin/time -v` (Ko, Linux) du processus CLI
  enfant, une mesure par pièce en exécution sérialisée unique.
