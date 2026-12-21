"""H35: qualification bornée des jonctions chromatiques sur répertoire réel.

Ce script exécute le parcours natif existant sur les MIDI du dépôt :
le lot de dix fichiers du rapport daté d'installation tonale
(``analysis/examples/tonal-installation-execution.md``, blobs du rapport
de concordance cadentielle) et, par défaut, les 440 ``score.mid`` de
``corpus/opera``. Il ne modifie ni le noyau symbolique ni le moteur.

Mécanismes réemployés, sans réimplémentation de leur théorie :

- ``anamu_analysis.midi_io.read_midi`` (profil ``gm1``) et
  ``anamu_analysis.detectors.pitched_segments`` construisent les trames
  de touches actives exactement comme le détecteur ``tonal_context`` ;
- ``anamu_analysis.tonal_region_paths.tonal_region_paths`` produit les
  comparaisons de centres ; chaque fenêtre frontière est recalculée par
  ``compare_boundary`` et chaque paire positive par
  ``chromatic_connection`` (même cardinalité de classes de hauteurs,
  1 à 2 remplacements par demi-ton, au moins une classe commune,
  aucun gap : la paire est adjacente et ancienne-compatible ->
  nouvelle-compatible). Un écart avec la preuve publiée est un échec.
- ``anamu.tonal.modulation.analyze_junction`` / ``analyze_pivot``
  relient chaque paire candidate à un type du noyau symbolique : pour
  chaque trame de la paire, les accords exacts (collection de classes
  égale à un gabarit tertiaire du noyau, racine en graphie dièse
  canonique déclarée, non certifiée comme graphie notée) donnent lieu
  à une lecture pivot par candidat et à un typage de jonction sur la
  séquence minimale [gauche, droite] à la frontière = droite, span 1.
  Les candidats multiples restent listés, sans élection.

Distinction conservée dans chaque enregistrement :

- ``historical_narrow`` : témoin positif au sens étroit ci-dessus,
  localisé par ticks et indices de trames. C'est une connexion de
  classes adjacente compatible des deux côtés, pas la preuve que
  l'une des trames est la dernière ou la première fonction d'une région, ni
  une frontière formelle, ni une modulation établie
  (``installation_degree_and_modulation=not_established`` hérité).
- ``symbolic`` : le kind ``chromatic_junction`` du noyau correspond à
  une candidate de dominante appliquée dans la zone ; il n'implémente
  pas la condition étroite de même cardinalité. Une candidate
  symbolique seule n'est donc jamais promue en témoin qualifié, et un
  témoin étroit peut recevoir un autre kind symbolique (imbrication,
  indéterminée…) : les deux statuts sont publiés côte à côte avec
  ``epistemic_status`` du type (vocabulaire historique du
  pivotement, certification historique non établie, typage perceptif
  non évalué).

Pour chaque comparaison sans jonction étroite, le script publie un
diagnostic borné des paires adjacentes de la fenêtre (cardinalités,
classes retirées/ajoutées, gap, compatibilités), afin qu'un négatif
soit explicite fichier par fichier et comparaison par comparaison —
par exemple MTE-1221 (do mineur -> réb majeur) : la seule paire de la
fenêtre passe de 3 à 4 classes distinctes, la même cardinalité exigée
par ``chromatic_connection`` fait défaut, et ``dual_roles`` est vide :
aucun pivot diatonique n'est fabriqué.

Sorties : une ligne JSON par fichier exécuté sur stdout (comparaisons,
dual_roles et chromatic_junctions localisés, ou absence explicite),
puis une ligne de synthèse. ``--jsonl-out`` écrit les mêmes lignes
dans le fichier choisi (utiliser le répertoire tmp imposé par
l'environnement pour les sorties volumineuses). Ce script n'est pas
une suite de tests ; les empreintes git des MIDI sont vérifiées avant
lecture (blobs attendus pour le lot pédagogique, arbre HEAD pour
l'opéra). Exécution depuis la racine du dépôt :

    python analysis/validation/h35_chromatic_junctions_repertoire.py \
        --jsonl-out /mnt/new-home/leon-linux/home/leon/projects/devagent/data/tmp/h35.jsonl
"""
from __future__ import annotations

import argparse
import hashlib
import itertools
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ANALYSIS = ROOT / "analysis"
sys.path.insert(0, str(ANALYSIS))

from anamu_analysis.detectors import pitched_segments
from anamu_analysis.midi_io import read_midi
from anamu_analysis.tonal_region_paths import (
    chromatic_connection,
    compare_boundary,
    readings,
    tonal_region_paths,
)
from anamu.tonal.chords import QUALITY_INTERVALS, Chord
from anamu.tonal.modulation import (
    THREE_TYPE_EPISTEMIC_STATUS,
    analyze_junction,
    analyze_pivot,
)
from anamu.tonal.pitch import Pitch

PEDAGOGICAL = [
    ("docs/courses/berklee/CM-211/six-quartes-trois-fonctions.mid",
     "903eba91fc5867c8d6389a128cdbb040e8fef521"),
    ("docs/courses/mcgill/MUTH-251/exemple.mid",
     "eeba8bf3a0337b88424b4014a722d202befcf760"),
    ("docs/courses/berklee/HR-214/exemple.mid",
     "ba02e2c01adf996765433944420a868f5a756d28"),
    ("docs/courses/udem/MTE-1221/meme-touche-fa-diese-sol-bemol.mid",
     "17700a57c7d95f4dfb825c63042113fa8970d928"),
    ("docs/courses/berklee-online/OLART-234/cadencer-sans-conclure.mid",
     "87448c2edcdd58508b2e5c509a8155a259decf68"),
    ("docs/courses/berklee/CM-212/tonicisation-ou-region-en-sol.mid",
     "6303dfee2f152a3158213ff471cd490a168e9e7e"),
    ("docs/courses/berklee/CM-227/exemple.mid",
     "bacd38e1defbafc97003df379972b9c52ec7538b"),
    ("docs/courses/mcgill/MUTH-251/diminue-ornement-ou-dominante.mid",
     "8f41d6c7c4aed04d3ac0dcbb8084ada742d68752"),
    ("docs/courses/berklee/CM-212/exemple.mid",
     "b2101b340652b80c0295bfd536bc4f6dc66af07a"),
    ("docs/courses/berklee/HR-213/exemple.mid",
     "3d8f53e6a5205a34146cbeb06063894123bdc506"),
]

SHARP_SPELLING = {
    0: ("C", 0), 1: ("C", 1), 2: ("D", 0), 3: ("D", 1), 4: ("E", 0),
    5: ("F", 0), 6: ("F", 1), 7: ("G", 0), 8: ("G", 1), 9: ("A", 0),
    10: ("A", 1), 11: ("B", 0),
}
SYMBOL_SUFFIX = {
    "maj": "", "min": "m", "dim": "dim", "aug": "aug", "maj7": "maj7",
    "min7": "m7", "dom7": "7", "dim7": "dim7", "min7b5": "m7b5",
    "maj6": "6", "min6": "m6", "aug7": "aug7", "sus2": "sus2",
    "sus4": "sus4",
}

FAILURES: list[str] = []


def emit(obj: dict, sink=None) -> None:
    line = json.dumps(obj, ensure_ascii=False, allow_nan=False, default=str)
    print(line, flush=True)
    if sink is not None:
        sink.write(line + "\n")


def blob_sha(raw: bytes) -> str:
    return hashlib.sha1(
        b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()


def head_blobs() -> dict[str, str]:
    proc = subprocess.run(
        ["git", "ls-tree", "-r", "HEAD", "--", "docs/courses", "corpus/opera"],
        cwd=ROOT, capture_output=True, text=True, timeout=120)
    if proc.returncode != 0:
        FAILURES.append(f"git_ls_tree_failed:{proc.stderr[-300:]}")
        return {}
    blobs = {}
    for line in proc.stdout.splitlines():
        meta, _, path = line.partition("\t")
        parts = meta.split()
        if len(parts) == 3 and parts[1] == "blob":
            blobs[path.strip()] = parts[2]
    return blobs


def exact_chord_candidates(pitch_classes) -> list[Chord]:
    target = frozenset(pitch_classes)
    found = []
    for quality, intervals in QUALITY_INTERVALS.items():
        for root_pc in range(12):
            if frozenset((root_pc + i) % 12 for i in intervals) == target:
                letter, alter = SHARP_SPELLING[root_pc]
                found.append(Chord(root=Pitch(letter, alter), quality=quality))
    return sorted(found, key=lambda c: (c.root_pc, c.quality))


def chord_label(chord: Chord) -> dict:
    letter_name = chord.root.name
    suffix = SYMBOL_SUFFIX.get(chord.quality)
    symbol = f"{letter_name}{suffix}" if suffix is not None else None
    return {
        "root_pc": chord.root_pc,
        "quality": chord.quality,
        "symbol": symbol,
        "template_label": f"{letter_name}<{chord.quality}>",
        "pitch_classes": sorted(chord.pitch_classes),
    }


def center_of(center: dict) -> tuple[int, str]:
    return (center["pc"], center["mode"])


def symbolic_pivot(chord: Chord, source, target) -> dict:
    reading = analyze_pivot(chord, source, target)
    return {
        "symbol": chord_label(chord)["symbol"],
        "template_label": chord_label(chord)["template_label"],
        "kind": reading.kind,
        "labels": list(reading.labels),
        "observed_in_source": reading.observed_in_source,
        "observed_in_target": reading.observed_in_target,
        "epistemic_status": reading.epistemic_status,
    }


def symbolic_link(left_frame, right_frame, source, target) -> dict:
    left_pcs = {k % 12 for k in left_frame["keys"]}
    right_pcs = {k % 12 for k in right_frame["keys"]}
    left_candidates = exact_chord_candidates(left_pcs)
    right_candidates = exact_chord_candidates(right_pcs)
    link = {
        "left_candidates": [chord_label(c) for c in left_candidates],
        "right_candidates": [chord_label(c) for c in right_candidates],
        "left_pivots": [symbolic_pivot(c, source, target)
                        for c in left_candidates],
        "right_pivots": [symbolic_pivot(c, source, target)
                         for c in right_candidates],
        "junctions": [],
        "junction_kinds": [],
        "epistemic_status": THREE_TYPE_EPISTEMIC_STATUS,
        "note": (
            "candidate symbols are exact pitch-class template matches "
            "with canonical sharp root spelling (not certified notation); "
            "analyze_junction is run on the minimal pair sequence "
            "[left, right] with boundary=right, span=1; ambiguous "
            "candidates are all listed, none is elected"
        ),
    }
    if not left_candidates or not right_candidates:
        link["status"] = "frame_not_exact_tertian_template"
        return link
    link["status"] = "typed_over_all_exact_candidates"
    kinds = set()
    for left_chord, right_chord in itertools.product(
            left_candidates, right_candidates):
        junction = analyze_junction(
            [left_chord, right_chord], 1, source, target, span=1)
        kinds.add(junction.kind)
        side = None
        if junction.junction_frame == 0:
            side = "left"
        elif junction.junction_frame == 1:
            side = "right"
        link["junctions"].append({
            "left_symbol": chord_label(left_chord)["symbol"],
            "right_symbol": chord_label(right_chord)["symbol"],
            "kind": junction.kind,
            "kind_label": junction.label,
            "junction_side": side,
            "pivot_kind": junction.pivot.kind if junction.pivot else None,
            "pivot_chord_symbol": (
                chord_label(junction.pivot.chord)["symbol"]
                if junction.pivot else None),
            "epistemic_status": junction.epistemic_status,
        })
    link["junction_kinds"] = sorted(kinds)
    return link


def narrow_checks(left_frame, right_frame, links) -> dict:
    left_pcs = sorted({k % 12 for k in left_frame["keys"]})
    right_pcs = sorted({k % 12 for k in right_frame["keys"]})
    return {
        "left_pitch_classes": left_pcs,
        "right_pitch_classes": right_pcs,
        "left_cardinality": len(left_pcs),
        "right_cardinality": len(right_pcs),
        "same_cardinality": len(left_pcs) == len(right_pcs),
        "common_pitch_classes": sorted(set(left_pcs) & set(right_pcs)),
        "removed_pitch_classes": sorted(set(left_pcs) - set(right_pcs)),
        "added_pitch_classes": sorted(set(right_pcs) - set(left_pcs)),
        "gap_ticks": right_frame["span"][0] - left_frame["span"][1],
        "connections": links,
    }


def window_pair_diagnostics(frames, start, stop, source, target) -> list[dict]:
    rows = []
    for i in range(start, stop):
        left_frame, right_frame = frames[i], frames[i + 1]
        left_pcs = {k % 12 for k in left_frame["keys"]}
        right_pcs = {k % 12 for k in right_frame["keys"]}
        removed = sorted(left_pcs - right_pcs)
        added = sorted(right_pcs - left_pcs)
        reasons = []
        if right_frame["span"][0] - left_frame["span"][1] > 0:
            reasons.append("gap")
        if len(left_pcs) != len(right_pcs):
            reasons.append("cardinality_mismatch")
        if not 1 <= len(removed) <= 2 or len(removed) != len(added):
            reasons.append("replacements_out_of_narrow_range")
        if not (left_pcs & right_pcs):
            reasons.append("no_common_pitch_class")
        if not readings(left_frame, source):
            reasons.append("left_not_source_compatible")
        if not readings(right_frame, target):
            reasons.append("right_not_destination_compatible")
        links = chromatic_connection(left_frame, right_frame)
        if left_pcs and right_pcs and not reasons and not links:
            reasons.append("no_semitone_permutation")
        rows.append({
            "left_index": i,
            "right_index": i + 1,
            "left_span_ticks": left_frame["span"],
            "right_span_ticks": right_frame["span"],
            "left_pitch_classes": sorted(left_pcs),
            "right_pitch_classes": sorted(right_pcs),
            "left_cardinality": len(left_pcs),
            "right_cardinality": len(right_pcs),
            "removed_pitch_classes": removed,
            "added_pitch_classes": added,
            "common_pitch_classes": sorted(left_pcs & right_pcs),
            "gap_ticks": right_frame["span"][0] - left_frame["span"][1],
            "chromatic_connection_count": len(links),
            "rejection_reasons": reasons,
        })
    return rows


def process_comparison(frames, ppq, comparison, index) -> dict:
    source = center_of(comparison["reference_center"])
    target = center_of(comparison["destination_center"])
    start = comparison["reference_arrival"]["arrival_index"]
    stop = comparison["destination_arrivals"][0]["anchor_index"]
    boundary = comparison["boundary_evidence"]
    crosscheck = "not_applicable_overlapping_arrivals"
    if start <= stop:
        recomputed = compare_boundary(frames, start, stop, source, target, ppq)
        crosscheck = "equal" if recomputed == boundary else "MISMATCH"
        if crosscheck == "MISMATCH":
            FAILURES.append(
                f"compare_boundary_mismatch:comparison={index}:"
                f"span={comparison.get('span_ticks')}")
    duals = []
    for dual in boundary.get("dual_roles") or []:
        frame_index = dual["frame"]["frame_index"]
        pcs = {k % 12 for k in frames[frame_index]["keys"]}
        candidates = exact_chord_candidates(pcs)
        duals.append({
            **dual,
            "symbolic": {
                "candidates": [chord_label(c) for c in candidates],
                "pivots": [symbolic_pivot(c, source, target)
                           for c in candidates],
                "pivot_kinds": sorted({symbolic_pivot(c, source, target)["kind"]
                                        for c in candidates}),
                "epistemic_status": THREE_TYPE_EPISTEMIC_STATUS,
            },
        })
    junctions = []
    for junction in boundary.get("chromatic_junctions") or []:
        left_index = junction["left"]["frame_index"]
        right_index = junction["right"]["frame_index"]
        recomputed_links = chromatic_connection(
            frames[left_index], frames[right_index])
        links_match = recomputed_links == junction["pitch_class_connections"]
        if not links_match:
            FAILURES.append(
                f"chromatic_connection_mismatch:comparison={index}:"
                f"frames={left_index}->{right_index}")
        junctions.append({
            **junction,
            "historical_narrow": {
                "status": "qualified_narrow_adjacent_pair",
                "definition": (
                    "same pitch-class cardinality, 1-2 semitone "
                    "replacements, at least one common pitch class, "
                    "no gap, left source-compatible and right "
                    "destination-compatible (compare_boundary)"),
                "recomputed_connection_equal": links_match,
                **narrow_checks(frames[left_index], frames[right_index],
                                junction["pitch_class_connections"]),
            },
            "symbolic": symbolic_link(
                frames[left_index], frames[right_index], source, target),
            "distinction": (
                "historical narrow pair vs symbolic applied-dominant "
                "candidate: neither status promotes the other; "
                "installation_degree_and_modulation stays "
                "not_established"),
        })
    record = {
        "comparison_index_in_file": index,
        "reference_center": comparison["reference_center"],
        "destination_center": comparison["destination_center"],
        "span_ticks": comparison["span_ticks"],
        "continuation_evidence": comparison["continuation_evidence"],
        "installation_degree_and_modulation":
            comparison["installation_degree_and_modulation"],
        "boundary_window": {
            "start_frame_index": start,
            "stop_frame_index": stop,
            "start_tick": frames[start]["span"][0] if frames else None,
            "stop_tick": frames[stop]["span"][1]
            if frames and 0 <= stop < len(frames) else None,
            "compare_boundary_recomputed": crosscheck,
        },
        "boundary_status": boundary.get("status"),
        "juxtaposition": boundary.get("juxtaposition"),
        "dual_roles": duals,
        "dual_role_count": len(duals),
        "chromatic_junctions": junctions,
        "chromatic_junction_count": len(junctions),
        "chromatic_junctions_absent_explicit": not junctions,
        "gap_boundaries": boundary.get("gap_boundaries") or [],
    }
    if not junctions and start <= stop:
        record["adjacent_pair_diagnostics_when_no_narrow_junction"] = \
            window_pair_diagnostics(frames, start, stop, source, target)
    return record


def process_file(rel_path, expected_blob, blob_source, sink) -> dict:
    path = ROOT / rel_path
    raw = path.read_bytes()
    actual_blob = blob_sha(raw)
    verified = actual_blob == expected_blob
    if not verified:
        FAILURES.append(f"blob_mismatch:{rel_path}:{actual_blob}!={expected_blob}")
    features = read_midi(path, "gm1")
    frames = [frame for segment in pitched_segments(features)
              for frame in segment]
    ppq = features["ticks_per_quarter"]
    comparisons = [
        process_comparison(frames, ppq, comparison, index)
        for index, comparison in enumerate(
            tonal_region_paths(frames, ppq))
    ]
    dual_count = sum(c["dual_role_count"] for c in comparisons)
    junction_count = sum(c["chromatic_junction_count"] for c in comparisons)
    record = {
        "file": rel_path,
        "blob_sha1": actual_blob,
        "blob_expected_sha1": expected_blob,
        "blob_verified_before_read": verified,
        "blob_expected_source": blob_source,
        "attacks": len(features["notes"]),
        "frames": len(frames),
        "ticks_per_quarter": ppq,
        "comparisons": comparisons,
        "comparison_count": len(comparisons),
        "comparisons_absent_explicit": not comparisons,
        "dual_role_count": dual_count,
        "chromatic_junction_count": junction_count,
        "chromatic_junctions_absent_explicit": junction_count == 0,
        "gap_boundary_count": sum(
            len(c["gap_boundaries"]) for c in comparisons),
    }
    emit(record, sink)
    return record


def main() -> int:
    parser = argparse.ArgumentParser(
        description="H35 chromatic junctions on the repository repertoire")
    parser.add_argument("--lot", choices=["all", "pedagogical", "opera"],
                        default="all")
    parser.add_argument("--limit-opera", type=int, default=0,
                        help="prefix bound on sorted opera files, 0 = all")
    parser.add_argument("--jsonl-out", type=Path, default=None)
    args = parser.parse_args()

    sink = None
    if args.jsonl_out is not None:
        args.jsonl_out.parent.mkdir(parents=True, exist_ok=True)
        sink = args.jsonl_out.open("w", encoding="utf-8")
    try:
        blobs = head_blobs()
        targets: list[tuple[str, str, str]] = []
        if args.lot in ("all", "pedagogical"):
            targets.extend(
                (rel, blob, "tonal-installation pitched lot (cadential report)")
                for rel, blob in PEDAGOGICAL)
        opera_count = 0
        if args.lot in ("all", "opera"):
            opera_files = sorted(
                str(p.relative_to(ROOT))
                for p in (ROOT / "corpus" / "opera").rglob("score.mid"))
            if args.limit_opera > 0:
                opera_files = opera_files[:args.limit_opera]
            opera_count = len(opera_files)
            for rel in opera_files:
                expected = blobs.get(rel)
                if expected is None:
                    FAILURES.append(f"head_blob_missing:{rel}")
                    expected = ""
                targets.append((rel, expected, "git HEAD tree corpus/opera"))

        records = []
        for rel_path, expected_blob, source in targets:
            records.append(process_file(rel_path, expected_blob, source, sink))

        pedagogical_records = records[:len(PEDAGOGICAL)] \
            if args.lot in ("all", "pedagogical") else []
        symbolic_chromatic_pairs = 0
        narrow_pairs = 0
        for record in records:
            for comparison in record["comparisons"]:
                for junction in comparison["chromatic_junctions"]:
                    narrow_pairs += 1
                    if "chromatic_junction" in \
                            junction["symbolic"].get("junction_kinds", []):
                        symbolic_chromatic_pairs += 1
        mte1221 = next(
            (r for r in records
             if r["file"] == PEDAGOGICAL[3][0]), None)
        summary = {
            "h35_chromatic_junctions_repertoire": {
                "execution_status": "complete" if not FAILURES else "echec",
                "lot": args.lot,
                "files_executed": len(records),
                "pedagogical_files_executed": len(pedagogical_records),
                "opera_files_executed": opera_count,
                "comparison_count": sum(
                    r["comparison_count"] for r in records),
                "dual_role_count": sum(
                    r["dual_role_count"] for r in records),
                "chromatic_junction_count_narrow": narrow_pairs,
                "gap_boundary_count": sum(
                    r["gap_boundary_count"] for r in records),
                "files_with_narrow_chromatic_junction": [
                    r["file"] for r in records
                    if r["chromatic_junction_count"] > 0],
                "files_with_narrow_chromatic_junction_count": sum(
                    1 for r in records if r["chromatic_junction_count"] > 0),
                "pedagogical_chromatic_junction_count": sum(
                    r["chromatic_junction_count"]
                    for r in pedagogical_records),
                "pedagogical_negative_scope": (
                    "bounded to the ten MIDI files of the tonal-"
                    "installation report; never a general musical absence"),
                "symbolic_chromatic_junction_candidate_pairs": (
                    symbolic_chromatic_pairs),
                "narrow_pairs_whose_symbolic_kinds_include_chromatic_junction":
                    symbolic_chromatic_pairs,
                "narrow_pairs_without_symbolic_chromatic_kind":
                    narrow_pairs - symbolic_chromatic_pairs,
                "mte1221_pedagogical_record_summary": (
                    None if mte1221 is None else {
                        "file": mte1221["file"],
                        "blob_verified_before_read":
                            mte1221["blob_verified_before_read"],
                        "comparison_count": mte1221["comparison_count"],
                        "dual_role_count": mte1221["dual_role_count"],
                        "chromatic_junction_count":
                            mte1221["chromatic_junction_count"],
                        "comparisons": [
                            {
                                "reference_center":
                                    c["reference_center"],
                                "destination_center":
                                    c["destination_center"],
                                "dual_role_count": c["dual_role_count"],
                                "chromatic_junction_count":
                                    c["chromatic_junction_count"],
                                "adjacent_pair_diagnostics":
                                    c.get(
                                        "adjacent_pair_diagnostics_"
                                        "when_no_narrow_junction"),
                            }
                            for c in mte1221["comparisons"]],
                    }),
                "failures": FAILURES,
                "limits": [
                    "Narrow chromatic junction = adjacent pitch-class "
                    "pair (same cardinality, 1-2 semitone replacements, "
                    "common class, no gap, source-compatible left and "
                    "destination-compatible right); pitch-class bijections "
                    "are not actual corresponding voice motion and do not "
                    "certify a pivot, form boundary or modulation.",
                    "Symbolic chromatic_junction (applied dominant "
                    "candidate in the junction zone) does not implement "
                    "the narrow same-cardinality condition and is never "
                    "promoted to a qualified narrow witness; statuses are "
                    "kept side by side per pair.",
                    f"Symbolic typing epistemic status (preserved): "
                    f"{THREE_TYPE_EPISTEMIC_STATUS}.",
                    "installation_degree_and_modulation and "
                    "juxtaposition verdicts stay not_established; no "
                    "formal boundary is inferred from a silence or gap.",
                    "Candidate chord symbols are exact pitch-class "
                    "template matches under a declared canonical sharp "
                    "root spelling; notation, spelling and voice identity "
                    "are never certified from MIDI pitch classes, and "
                    "ambiguous candidates are listed without election.",
                    "A zero count is explicit only for the executed "
                    "files listed line by line; it is never a general "
                    "musical absence.",
                ],
            }
        }
        emit(summary, sink)
    finally:
        if sink is not None:
            sink.close()
    return 0 if not FAILURES else 1


if __name__ == "__main__":
    raise SystemExit(main())
