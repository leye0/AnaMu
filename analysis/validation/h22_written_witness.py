"""Voie partition (chantier 22) : recherche d'un témoin positif de superposition.

Exécute `written_composite_harmony` (source_layer = ``partie:portée``,
hauteurs de concert, ticks de partition) sur **chaque** MusicXML présent
dans le dépôt — fichiers de cours en lecture seule — et émet un résultat
propre par fichier : tranches stables éligibles (>= 6 notes actives, le
seuil du moteur), `partition_checks`, relations par `basis:kind`, couches
partie:portée des candidats, et motif d'absence quand il n'y a ni relation
ni témoin (inéligibilité au seuil, abstention du lecteur, aucune note
pitched active). Aucun taux global n'est calculé : l'énumération par
fichier est la sortie.

Témoin positif : relation `distinct_triads` en `source_partition` dont
chaque composant porte une lecture de triade et une contribution propre
(classes exclusives non vides des deux côtés) — revérifié ici en plus du
`kind` émis par le moteur. Les `distinct_triads` en `registered_cut`
coupent par registre : ils ne sont jamais présentés comme des
répartitions de parties et ne valent pas témoins positifs. Pour chaque
témoin : ticks de partition, partie:portée, classes et lectures
unifiées concurrentes (`single_chord_alternatives`) conservées côte à
côte. À défaut de témoin, l'absence est énoncée explicitement.

Aucune équivalence MIDI/partition n'est supposée ni vérifiée ici : seule
la voie écrite est confrontée. Sortie JSON sur stdout ; aucun fichier de
cours modifié, aucune suite de tests.
"""
from __future__ import annotations

import argparse
import json
import sys
import xml.etree.ElementTree as ET
from collections import Counter
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "analysis"))

from anamu_analysis.layered_harmony import MAX_NOTES, written_composite_harmony
from anamu_analysis.melodic_harmony import stable_background
from anamu_analysis.musicxml_io import read_musicxml


def _tick(value):
    """Tick exact : entier si intégral, sinon fraction explicite."""
    if isinstance(value, Fraction):
        if value.denominator == 1:
            return int(value)
        return {"numerator": value.numerator, "denominator": value.denominator}
    return value


def _span(span):
    return [_tick(span[0]), _tick(span[1])]


def _component(comp):
    return {
        "source_layers_partie_portee": list(comp["source_layers"]),
        "pitch_classes": list(comp["pitch_classes"]),
        "keys": list(comp["keys"]),
        "note_ids": list(comp["note_ids"]),
        "triad_readings": comp["triad_readings"],
    }


def _is_verified_witness(rel):
    """Contribution propre des deux composants, revérifiée sur la relation."""
    first, second = rel["first"], rel["second"]
    return bool(
        rel["kind"] == "distinct_triads"
        and rel["basis"] == "source_partition"
        and first["triad_readings"]
        and second["triad_readings"]
        and rel["first_only_pitch_classes"]
        and rel["second_only_pitch_classes"]
    )


def _witness_record(rel):
    return {
        "span_ticks_score": _span(rel["span_ticks"]),
        "basis": rel["basis"],
        "kind": rel["kind"],
        "register_relation": rel["register_relation"],
        "first": _component(rel["first"]),
        "second": _component(rel["second"]),
        "common_pitch_classes": list(rel["common_pitch_classes"]),
        "first_only_pitch_classes": list(rel["first_only_pitch_classes"]),
        "second_only_pitch_classes": list(rel["second_only_pitch_classes"]),
        "own_contribution_verified": _is_verified_witness(rel),
        "single_chord_model_status": rel["single_chord_model_status"],
        "unified_competing_readings": rel["single_chord_alternatives"],
        "functional_independence": rel.get("functional_independence"),
        "layer_continuation_candidates": rel.get("layer_continuation_candidates", []),
    }


def discover_files(root: Path) -> list[Path]:
    """MusicXML du dépôt : .musicxml/.mxl, plus .xml en score-partwise."""
    found = set()
    for pattern in ("*.musicxml", "*.mxl"):
        found.update(p for p in root.rglob(pattern) if ".git" not in p.parts)
    for path in root.rglob("*.xml"):
        if ".git" in path.parts:
            continue
        try:
            if ET.parse(path).getroot().tag == "score-partwise":
                found.add(path)
        except Exception:
            continue
    return sorted(found, key=lambda p: p.relative_to(root).as_posix())


def _analyse_file(path: Path, root: Path) -> dict:
    rel_path = path.relative_to(root).as_posix()
    try:
        score = read_musicxml(path)
    except Exception as exc:
        return {
            "file": rel_path,
            "outcome": "abstention_lecteur",
            "reason": f"read_musicxml a abstenu : {type(exc).__name__}: {exc}",
        }

    report = written_composite_harmony(score)
    notes = [
        dict(n, midi_key=n["concert_pitch"]["key"],
             source_layer=f"{n['part']}:{n['staff']}")
        for n in score["notes"] if n["kind"] == "pitched"
    ]
    active = [n for n in notes
              if n["release_tick"] is not None and n["release_tick"] > n["onset_tick"]]

    frame_sizes = None
    frames_over_6 = None
    if len(active) > MAX_NOTES:
        frame_motive = (f"budget de notes du moteur dépassé "
                        f"({len(active)} notes pitched actives > {MAX_NOTES})")
    else:
        frames = list(stable_background(active))
        frame_sizes = Counter(len(f["note_ids"]) for f in frames)
        frames_over_6 = sum(1 for f in frames if len(f["note_ids"]) >= 6)
        frame_motive = None

    relations = report["relations"]
    by_basis_kind = Counter(f"{r['basis']}:{r['kind']}" for r in relations)
    layers_by_basis_kind: dict[str, Counter] = {}
    for r in relations:
        key = f"{r['basis']}:{r['kind']}"
        pair = (tuple(r["first"]["source_layers"]), tuple(r["second"]["source_layers"]))
        layers_by_basis_kind.setdefault(key, Counter())[pair] += 1
    candidate_layers = []
    for key in sorted(layers_by_basis_kind):
        basis = key.split(":", 1)[0]
        candidate_layers.append({
            "basis_kind": key,
            "basis_interpretation": (
                "répartition partie:portée (source_partition)"
                if basis == "source_partition"
                else "coupe de registre entre hauteurs (registered_cut) : "
                     "pas une répartition de parties"),
            "layer_pairs_partie_portee": [
                {"first_source_layers": list(first),
                 "second_source_layers": list(second), "count": count}
                for (first, second), count in sorted(layers_by_basis_kind[key].items())
            ],
        })

    witnesses = [_witness_record(r) for r in relations if _is_verified_witness(r)]
    unverified_distinct = sum(
        1 for r in relations
        if r["basis"] == "source_partition" and r["kind"] == "distinct_triads"
        and not _is_verified_witness(r))

    counts = report["counts"]
    if witnesses:
        outcome = "temoin_positif_source_partition_distinct_triads"
        reason = ("distinct_triads en source_partition avec contribution propre "
                  "des deux composants (revérifié par ce script)")
    elif frame_motive:
        outcome = "abstention_budget_moteur"
        reason = frame_motive
    elif not active:
        outcome = "ineligibilite_aucune_note_pitched_active"
        reason = ("aucune note pitched active : aucune tranche stable, "
                  "le seuil >= 6 notes actives est inapplicable")
    elif counts.get("eligible_frames", 0) == 0:
        outcome = "ineligibilite_seuil_6_notes"
        reason = (f"{sum(frame_sizes.values())} tranches stables, maximum "
                  f"{max(frame_sizes) if frame_sizes else 0} notes actives "
                  f"(< 6) : eligible_frames=0, partition_checks="
                  f"{report['partition_checks']}")
    elif not relations:
        outcome = "eligible_sans_relation"
        reason = (f"tranches éligibles présentes mais aucune relation : les "
                  f"partition_checks n'ont produit aucun couple de composants "
                  f"à >= 3 classes portant une lecture de triade")
    else:
        outcome = "relations_sans_temoin_source_distinct"
        reason = ("relations observées mais aucun distinct_triads en "
                  "source_partition avec contribution propre des deux "
                  "composants : " + ", ".join(
                      f"{k}={v}" for k, v in sorted(by_basis_kind.items())))

    return {
        "file": rel_path,
        "outcome": outcome,
        "reason": reason,
        "ticks_per_quarter_score": score["ticks_per_quarter"],
        "notes_total": len(score["notes"]),
        "pitched_notes": len(notes),
        "pitched_notes_actives": len(active),
        "source_layers_partie_portee": sorted({n["source_layer"] for n in notes}),
        "stable_frames": sum(frame_sizes.values()) if frame_sizes is not None else None,
        "frame_size_distribution_notes_actives":
            {str(k): v for k, v in sorted(frame_sizes.items())} if frame_sizes else {},
        "max_notes_actives_par_tranche_stable":
            max(frame_sizes) if frame_sizes else None,
        "frames_ge_6_notes_actives_recalculees": frames_over_6,
        "eligible_frames_moteur": counts.get("eligible_frames", 0),
        "frames_over_partition_budget": counts.get("frames_over_partition_budget", 0),
        "partition_checks": report["partition_checks"],
        "composite_status": report["status"],
        "coordinate_system": report["coordinate_system"],
        "relations_by_basis_kind": {k: by_basis_kind[k] for k in sorted(by_basis_kind)},
        "candidate_layers_by_basis_kind": candidate_layers,
        "registered_cut_distinct_triads_hors_temoin":
            by_basis_kind.get("registered_cut:distinct_triads", 0),
        "source_partition_distinct_triads_non_verifies": unverified_distinct,
        "positive_witnesses": witnesses,
        "engine_limits": report["limits"],
    }


LIMITS = [
    "voie partition seule (ticks de partition, hauteurs de concert) : aucune "
    "équivalence MIDI/partition supposée ni vérifiée dans cette confrontation",
    "éligibilité du moteur : tranche stable >= 6 notes actives, puis >= 3 "
    "classes de hauteur par composant pour entrer dans une relation",
    "registered_cut = coupe de registre entre hauteurs : jamais présentée "
    "comme une répartition de parties",
    "partie:portée = source_layer « partie:portée » de written_composite_harmony : "
    "une couche d'écriture, pas une voix inférée ni une indépendance fonctionnelle",
    "lecture par read_musicxml par défaut : navigation non linéaire ou grilles "
    "particulières = abstention du lecteur conservée par fichier, sans réécriture",
    "les lectures unifiées concurrentes (single_chord_alternatives) sont "
    "conservées telles quelles : un témoin positif n'exclut pas un accord unique",
]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT,
                        help="racine du dépôt à balayer (défaut : racine du dépôt)")
    args = parser.parse_args()
    root = args.root.resolve()

    files = discover_files(root)
    results = [_analyse_file(p, root) for p in files]
    witness_files = [r["file"] for r in results if r.get("positive_witnesses")]

    payload = {
        "scope": {
            "discovery": "*.musicxml et *.mxl sous la racine, plus *.xml dont la "
                         "racine est score-partwise ; .git exclu ; tri par chemin",
            "files_discovered": [str(p.relative_to(root).as_posix()) for p in files],
        },
        "limits": LIMITS,
        "written_positive_witness_present": bool(witness_files),
        "positive_witness_files": witness_files,
        "absence_statement": None if witness_files else (
            "Absence de témoin écrit positif : sur l'ensemble des MusicXML "
            "énumérés, aucun distinct_triads en source_partition avec "
            "contribution propre de chaque composant n'a été observé ; le "
            "motif propre à chaque fichier (inéligibilité au seuil de "
            "6 notes actives, absence de note pitched active, abstention "
            "du lecteur ou relations sans témoin source) est dans per_file."),
        "per_file": results,
    }
    print(json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
