"""Recherche d'un passage à couches autonomes ou irréductible (H22).

Balayage en lecture seule des MIDI réels du dépôt :
`corpus/opera/items/*/score.mid` et `docs/courses/**/*.mid`, avec
`read_midi` (profil gm1 explicite), `layered_harmony` et
`midi_composite_harmony` déjà intégrés. Aucun mécanisme n'est
réimplémenté ici et aucun moteur n'est modifié.

Critère de clôture restant du chantier 22 — un passage satisfait l'un
des trois motifs suivants :

1. continuation asymétrique qualifiée : relation composite
   `distinct_triads` portant `layer_continuation_candidates` non vide ;
2. triade strictement supérieure : bloc co-gaté lu comme triade dont
   tous les fonds actifs sont strictement en dessous
   (`strictly_upper_triad_blocks`), à partitions source disjointes du
   fond ;
3. superposition de deux triades sans lecture unifiée compatible dans
   le modèle tertiaire courant : relation composite `distinct_triads`
   de statut `no_compatible_root_present_model`.

Chaque témoin conserve ses lectures unifiées concurrentes
(`single_chord_alternatives`, éventuellement vides) et le statut
`functional_independence=not_established` : aucune polytonalité
n'est affirmée. Un résultat négatif explicite est un livrable :
l'absence de témoin est déclarée fichier par fichier. Les
abstentions de budget (`blocked_note_budget`,
`partial_partition_budget`, `blocked_slice_budget`,
`blocked_pair_budget`, `frames_over_partition_budget`) sont
énumérées sans être converties en absences musicales.

Quasi-candidats : passages qui échouent uniquement à cause des
bornes actuelles de continuation de `composite_harmony`, détectés par
un balayage indépendant des tranches `stable_background` (pas de
réimplémentation de `chord_candidates` : seuls `triad_readings` du
module et les classes de hauteur des tranches sont utilisés) :

- `composant_stable_rearticule` : même bipartition source, classes du
  composant stable inchangées sur tranches contiguës, classes du
  composant mobile modifiées, mais aucun identifiant de note stable
  conservé (réarticulation) et écart ≤ une noire ;
- `discontinuite_au_dela_dune_noire` : même bipartition, classes
  stables inchangées, classes mobiles modifiées, mais écart entre
  tranches > une noire ;
- `interruption_sous_le_seuil_de_six_notes` : écart ≤ une noire avec
  identifiants stables entièrement conservés et classes mobiles
  modifiées, mais les tranches intermédiaires comptent moins de six
  notes actives (seuil d'éligibilité de `composite_harmony`).

Sortie JSON sur stdout ; aucun MIDI modifié, aucune musique créée,
aucun quota de témoins.
"""
from __future__ import annotations

import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path

from anamu_analysis.layered_harmony import (
    layered_harmony,
    midi_composite_harmony,
    triad_readings,
)
from anamu_analysis.melodic_harmony import stable_background
from anamu_analysis.midi_io import read_midi

ROOT = Path(__file__).resolve().parents[2]

BUDGET_LAYERS = {
    "blocked_note_budget",
    "blocked_slice_budget",
    "blocked_pair_budget",
}
BUDGET_COMPOSITE = {
    "blocked_note_budget",
    "partial_partition_budget",
}


def _layer(note: dict) -> str:
    return f"track:{note['track']}:channel:{note['channel']}"


def _component(notes: list[dict], labels: tuple[str, ...]) -> dict:
    keys = sorted(n["midi_key"] for n in notes)
    return {
        "source_layers": list(labels),
        "keys": keys,
        "note_ids": sorted(n["id"] for n in notes),
        "pitch_classes": sorted({k % 12 for k in keys}),
        "triad_readings": triad_readings(keys),
    }


def _is_distinct(comp_a: dict, comp_b: dict) -> bool:
    """Même critère que `_composite_reading` pour `distinct_triads`."""
    if not (comp_a["triad_readings"] and comp_b["triad_readings"]):
        return False
    pcs_a, pcs_b = set(comp_a["pitch_classes"]), set(comp_b["pitch_classes"])
    return bool(pcs_a - pcs_b and pcs_b - pcs_a)


def _quasi_candidates(features: dict) -> list[dict]:
    """Balayage des bornes de continuation, tranche par tranche."""
    notes = [
        dict(n, source_layer=_layer(n))
        for n in features["notes"]
        if n["channel"] != 9
        and n["release_tick"] is not None
        and n["release_tick"] > n["onset_tick"]
    ]
    if len(notes) > 4096:
        # Même budget que composite_harmony : abstention, pas absence.
        return []
    lookup = {n["id"]: n for n in notes}
    tpq = features["ticks_per_quarter"]
    history: dict[tuple, dict] = {}
    found: list[dict] = []
    seen: set[tuple] = set()

    def record(kind: str, prev: dict, current: dict, stable: str,
               gap: int, intervening: list[int], retained: list[str]) -> None:
        sig = (kind, tuple(prev["span_ticks"]), tuple(current["span_ticks"]))
        if sig in seen:
            return
        seen.add(sig)
        found.append({
            "rejection": kind,
            "previous_span_ticks": prev["span_ticks"],
            "current_span_ticks": current["span_ticks"],
            "stable_component": stable,
            "stable_classes": current[stable]["pitch_classes"],
            "previous_moving_classes": prev["other"]["pitch_classes"],
            "current_moving_classes": current["other"]["pitch_classes"],
            "first_source_layers": current["first"]["source_layers"],
            "second_source_layers": current["second"]["source_layers"],
            "retained_note_ids": retained,
            "gap_ticks": gap,
            "intervening_notes": intervening,
            "single_chord_model_status": current["single_chord_model_status"],
        })

    for frame_index, frame in enumerate(stable_background(notes)):
        a, b = frame["span_ticks"]
        active = [lookup[uid] for uid in frame["note_ids"]]
        groups: dict[str, list[dict]] = defaultdict(list)
        for n in active:
            groups[n["source_layer"]].append(n)
        labels = sorted(groups)

        if len(active) < 6:
            # Tranche d'interruption : conservée dans l'historique pour
            # les quasi-candidats sous le seuil (six notes).
            for key, entry in history.items():
                entry["intervening"].append(len(active))
            continue

        current: dict[tuple, dict] = {}
        if 2 <= len(labels) <= 8:
            for size in range(1, len(labels)):
                from itertools import combinations

                for tail in combinations(labels[1:], size - 1):
                    left = (labels[0],) + tail
                    right = tuple(k for k in labels if k not in left)
                    if not right:
                        continue
                    comp_left = _component(
                        [n for k in left for n in groups[k]], left)
                    comp_right = _component(
                        [n for k in right for n in groups[k]], right)
                    if len(comp_left["pitch_classes"]) < 3 or \
                            len(comp_right["pitch_classes"]) < 3:
                        continue
                    if not _is_distinct(comp_left, comp_right):
                        continue
                    key = (left, right)
                    row = {
                        "span_ticks": [a, b],
                        "first": comp_left,
                        "second": comp_right,
                        "other": comp_right,
                        "single_chord_model_status": None,
                    }
                    current[key] = row

                    prev = history.get(key)
                    if prev is None:
                        continue
                    gap = a - prev["span_ticks"][1]
                    for stable, moving in (("first", "second"),
                                           ("second", "first")):
                        if prev[stable]["pitch_classes"] != \
                                row[stable]["pitch_classes"]:
                            continue
                        if prev[moving]["pitch_classes"] == \
                                row[moving]["pitch_classes"]:
                            continue
                        retained = sorted(
                            set(prev[stable]["note_ids"])
                            & set(row[stable]["note_ids"]))
                        entry = dict(row)
                        entry["other"] = row[moving]
                        eligible = (
                            gap == 0
                            # contigu : continuation qualifiée du moteur
                            or (prev["span_ticks"][1] == a
                                and not prev["intervening"])
                        )
                        if eligible and retained:
                            # Continuation asymétrique déjà qualifiée par
                            # le moteur (témoin) : pas un quasi-candidat.
                            continue
                        if gap > tpq:
                            record("discontinuite_au_dela_dune_noire",
                                   prev, entry, stable, gap,
                                   prev["intervening"], retained)
                        elif prev["intervening"] and \
                                all(c < 6 for c in prev["intervening"]):
                            record("interruption_sous_le_seuil_de_six_notes",
                                   prev, entry, stable, gap,
                                   prev["intervening"], retained)
                        elif not retained:
                            record("composant_stable_rearticule",
                                   prev, entry, stable, gap,
                                   prev["intervening"], retained)

        for key, row in current.items():
            row = dict(row)
            row["intervening"] = []
            history[key] = row
        # Les entrées non réactualisées gardent leur historique et
        # accumulent les tranches intermédiaires comptées ci-dessus.
    return found


def _strictly_upper_witnesses(lay: dict, lookup: dict[int, dict]) -> list[dict]:
    witnesses = []
    for rel in lay.get("relations", []):
        if rel.get("kind") != "triad_layer_background":
            continue
        block = rel["block"]
        slices = block.get("background_slices", [])
        if not slices or not all(
                s["register_relation"] == "above" for s in slices):
            continue
        background_layers: set[str] = set()
        for s in slices:
            for nid in s["background_note_ids"]:
                note = lookup.get(nid)
                if note is not None:
                    background_layers.add(_layer(note))
        if set(block["source_layers"]) & background_layers:
            continue
        witnesses.append({
            "motif": "triade_strictement_superieure",
            "span_ticks": block["span_ticks"],
            "block_keys": block["keys"],
            "block_source_layers": block["source_layers"],
            "block_basis": block["basis"],
            "block_triad_readings": block["triad_readings"],
            "block_pitch_classes": sorted({k % 12 for k in block["keys"]}),
            "background_slices": [
                {
                    "span_ticks": s["span_ticks"],
                    "background_keys": s["background_keys"],
                    "background_pitch_classes": sorted(
                        {k % 12 for k in s["background_keys"]}),
                    "register_relation": s["register_relation"],
                }
                for s in slices
            ],
            "single_chord_alternatives": [
                {"span_ticks": s["span_ticks"],
                 "reading": c["reading"],
                 "block_relative_pitch_classes":
                     c["block_relative_pitch_classes"],
                 "block_extension_intervals":
                     c["block_extension_intervals"]}
                for s in slices
                for c in s["full_root_present_readings"]
            ],
            "functional_independence": "not_established",
        })
    return witnesses


def _composite_witness(rel: dict, motif: str) -> dict:
    return {
        "motif": motif,
        "span_ticks": rel["span_ticks"],
        "basis": rel["basis"],
        "kind": rel["kind"],
        "first": rel["first"],
        "second": rel["second"],
        "register_relation": rel["register_relation"],
        "common_pitch_classes": rel["common_pitch_classes"],
        "first_only_pitch_classes": rel["first_only_pitch_classes"],
        "second_only_pitch_classes": rel["second_only_pitch_classes"],
        "single_chord_model_status": rel["single_chord_model_status"],
        "single_chord_alternatives": rel["single_chord_alternatives"],
        "layer_continuation_candidates":
            rel.get("layer_continuation_candidates", []),
        "functional_independence": rel["functional_independence"],
    }


def _independent_triad_witness(rel: dict) -> dict:
    return {
        "motif": "superposition_deux_triades_partitions_disjointes",
        "span_ticks": rel["span_ticks"],
        "register_relation": rel["register_relation"],
        "combined_pitch_classes": rel["combined_pitch_classes"],
        "first_block": rel["first_block"],
        "second_block": rel["second_block"],
            "single_chord_alternatives": rel["combined_block_chord_candidates"],
            "single_chord_model_status": None,
            "functional_independence": "not_established",
        }


def _analyse_file(path: Path) -> dict:
    rel_path = path.relative_to(ROOT).as_posix()
    try:
        features = read_midi(path, "gm1")
    except Exception as exc:
        return {
            "file": rel_path,
            "read_status": "illisible",
            "reason": f"{type(exc).__name__}: {exc}",
            "notes": 0,
            "ticks_per_quarter": None,
            "layered_status": None,
            "composite_status": None,
            "budget_abstentions": [],
            "witnesses": [],
            "quasi_candidates": [],
            "verdict": "illisible",
            "detail": f"fichier illisible ({type(exc).__name__}) : "
                      "aucune conclusion musicale",
        }

    notes = features["notes"]
    lookup = {n["id"]: n for n in notes}
    lay = layered_harmony(features)
    comp = midi_composite_harmony(features)

    abstentions = []
    if lay.get("status") in BUDGET_LAYERS:
        abstentions.append(f"layered_harmony:{lay['status']}")
    if comp.get("status") in BUDGET_COMPOSITE:
        abstentions.append(f"composite_harmony:{comp['status']}")
    if comp.get("counts", {}).get("frames_over_partition_budget"):
        abstentions.append(
            "composite_harmony:frames_over_partition_budget:"
            f"{comp['counts']['frames_over_partition_budget']}")

    witnesses: list[dict] = []
    witnesses.extend(_strictly_upper_witnesses(lay, lookup))
    for rel in lay.get("relations", []):
        if rel.get("kind") == "independent_triad_overlap":
            witnesses.append(_independent_triad_witness(rel))
    for rel in comp.get("relations", []):
        if rel.get("kind") != "distinct_triads":
            continue
        if rel["basis"] != "source_partition":
            continue
        if rel.get("layer_continuation_candidates"):
            witnesses.append(_composite_witness(
                rel, "continuation_asymetrique_qualifiee"))
        if rel["single_chord_model_status"] == \
                "no_compatible_root_present_model":
            witnesses.append(_composite_witness(
                rel, "superposition_sans_modele_unifie"))

    quasi = _quasi_candidates(features)

    # Un quasi-candidat dont la tranche courante est déjà un témoin de
    # continuation qualifiée (autre paire / autre bipartition) reste
    # listé : il documente une borne distincte, sans être promu.

    if witnesses:
        verdict = "temoin"
        detail = (f"{len(witnesses)} témoin(s) du critère de clôture "
                  "H22 dans ce fichier")
    elif abstentions:
        verdict = "abstention_budget"
        detail = ("aucun témoin observé, mais abstentions de budget : "
                  + ", ".join(abstentions)
                  + " — ne constitue pas une absence musicale")
    elif quasi:
        verdict = "quasi_candidats_seuls"
        detail = (f"aucun témoin ; {len(quasi)} quasi-candidat(s) "
                  "bloqué(s) par les bornes actuelles de continuation")
    else:
        verdict = "sans_temoin"
        detail = ("aucun témoin du critère de clôture H22 dans ce "
                  "fichier (balayage complet, sans abstention)")

    return {
        "file": rel_path,
        "read_status": "lu",
        "notes": len(notes),
        "ticks_per_quarter": features["ticks_per_quarter"],
        "layered_status": lay.get("status"),
        "composite_status": comp.get("status"),
        "composite_counts": comp.get("counts", {}),
        "layered_counts": lay.get("counts", {}) if lay.get("status") == "observed" else {},
        "budget_abstentions": abstentions,
        "witnesses": witnesses,
        "quasi_candidates": quasi,
        "verdict": verdict,
        "detail": detail,
    }


def discover_files() -> list[Path]:
    opera = sorted(ROOT.glob("corpus/opera/items/*/score.mid"))
    opera_set = set(opera)
    courses = [p for p in sorted(ROOT.glob("docs/courses/**/*.mid"))
               if p not in opera_set]
    return opera + courses


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--limit", type=int, default=None,
                        help="limite le balayage (développement)")
    parser.add_argument("--only", type=str, default=None,
                        help="sous-chaîne du chemin (développement)")
    args = parser.parse_args()

    files = discover_files()
    if args.only:
        files = [p for p in files if args.only in p.as_posix()]
    if args.limit is not None:
        files = files[: args.limit]

    results = [_analyse_file(p) for p in files]
    read_results = [r for r in results if r["read_status"] == "lu"]
    witnesses = [w for r in results for w in r["witnesses"]]
    quasi = [q for r in results for q in r["quasi_candidates"]]

    payload = {
        "limites": [
            "profil gm1 explicite : canal 9 exclu des sonorités ; "
            "track/channel = partition source, pas une voix établie",
            "chaque témoin conserve ses lectures unifiées concurrentes "
            "(single_chord_alternatives) ; functional_independence=not_established : "
            "aucune polytonalité n'est affirmée",
            "les abstentions de budget sont rapportées telles quelles et ne "
            "valent pas absence musicale",
            "quasi-candidats = échecs aux bornes actuelles de continuation "
            "de composite_harmony, détectés par balayage indépendant des "
            "tranches stable_background (triad_readings réutilisés, "
            "chord_candidates non réimplémenté)",
            "les témoins composites sont restreints aux bipartitions source ; "
            "les coupes de registre ne certifient pas une répartition source",
        ],
        "scope": {
            "opera_score_mid": len([p for p in files
                                    if "corpus/opera/items/"
                                    in p.relative_to(ROOT).as_posix()]),
            "docs_courses_mid": len([p for p in files
                                     if p.relative_to(ROOT).as_posix()
                                     .startswith("docs/courses/")]),
            "total_files_discovered": len(files),
        },
        "files_actually_read": [r["file"] for r in read_results],
        "files_unreadable": [
            {"file": r["file"], "reason": r["reason"]}
            for r in results if r["read_status"] != "lu"
        ],
        "total_notes_read": sum(r["notes"] for r in results),
        "total_witnesses": len(witnesses),
        "witnesses_by_motif": dict(Counter(w["motif"] for w in witnesses)),
        "witnesses_by_basis": dict(Counter(
            str(w.get("basis")) for w in witnesses
            if w["motif"] in ("continuation_asymetrique_qualifiee",
                              "superposition_sans_modele_unifie"))),
        "quasi_by_rejection": dict(Counter(q["rejection"] for q in quasi)),
        "files_with_witnesses": [
            r["file"] for r in results if r["witnesses"]],
        "files_with_budget_abstentions": [
            {"file": r["file"], "abstentions": r["budget_abstentions"]}
            for r in results if r["budget_abstentions"]],
        "per_file": results,
    }
    print(json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
