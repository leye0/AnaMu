# Avancement des chantiers

| # | Chantier | Statut | Avancement | Agent | Notes |
|---|----------|--------|------------|-------|-------|
| 01 | Implémentation principale | pending | 0% | — |  |
| 06 | Modulation, pivots et confirmations multi-échelles | En cours | **80 %** | agent 06 | H06 ; `src/anamu/tonal/modulation.py` + 46 tests unitaires verts (L1–L4) ; reste confrontation répertoire réel. |

## Briefs

### 01 - Implémentation principale

Continuer le projet, qui est avancé. On veut couvrir les chantiers bien définis 


### 06 - Modulation, pivots et confirmations multi-échelles

Brief livré : sujet hérité **H06** (`AVANCEMENT.md`, D01). Branche `chantier/06`,
lots L1–L4 committés avec `[skip ci]`, exécution locale uniquement
(`python3 -m pytest`, 162 tests verts au total).

- **L1** `analyze_pivot` : lectures doubles à la jonction (Am7 = vi7/ii7),
  typage `common_chord` / `partial_pivot` / `applied_dominant` / `abrupt_entry`.
- **L2** `analyze_junction` : imbrication, jonction chromatique, juxtaposition
  aux frontières de régions ; `align_form_boundaries` sur forme déclarée.
- **L3** `confirm_center` : confirmations multi-échelles (trame, fenêtre à
  appuis répétés, cadence, région, œuvre) — cas sol/ré♭ couvert.
- **L4** `analyze_modulation` + `example_report` : rapport intégré (3 jonctions
  typées, 15 comparaisons de centres, confirmations C/G/Db/Ab).

**Reste (H06.f, 0 %)** : confrontation à la partition et au répertoire réel —
aucun corpus disponible dans le repo ; coordonnées possibles avec H35
(classement des trois types d'installation) et H12 (jonctions enharmoniques).
