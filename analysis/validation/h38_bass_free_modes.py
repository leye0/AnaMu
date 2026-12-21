"""H38: modalités sans appui grave récurrent — parcours natif borné.

Ce script n'est pas une suite de tests. Il exécute, sur les MIDI du dépôt
déjà publiés, la relation nouvelle de ``modal_bass_context`` (fenêtres
déclarées par tranches actives/stables, sans condition de basse) et le
finding du détecteur ``tonal_context``, puis confronte les lectures
concurrentes conservées :

- HR-214 relu sur la fenêtre entière déclarée (0–15278) : les sept
  rotations de la collection de do majeur, complète et sans classe
  étrangère, avec leurs centres équivalents — aucune élection. La lecture
  conditionnée par le grave récurrent (ré dorien complet sur ré2) est
  rapportée à côté, sans être réfutée ni promue.
- HR-214 segment 1920–3758 : quatre classes seulement, abstention motivée.
- CM-211, contre-fenêtres documentées 11520–13440 (sur sol) et
  46080–49920 (sur do) du rapport ``harmonic-geometry-modal-execution`` :
  cinq classes, deux collections exactes concurrentes, rotations
  incomplètes explicites, aucun centre élu.

Les empreintes git (blobs) des deux MIDI sont vérifiées avant lecture.
Sorties : une ligne JSON par cas sur stdout, puis une synthèse ;
``--jsonl-out`` écrit les mêmes lignes dans le fichier choisi (utiliser
le répertoire tmp imposé par l'environnement pour les sorties
volumineuses). Exécution depuis la racine du dépôt :

    python analysis/validation/h38_bass_free_modes.py \
        --jsonl-out /mnt/new-home/leon-linux/home/leon/projects/devagent/data/tmp/h38.jsonl
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ANALYSIS = ROOT / "analysis"
sys.path.insert(0, str(ANALYSIS))

from anamu_analysis.detectors import pitched_segments, tonal_context
from anamu_analysis.midi_io import read_midi
from anamu_analysis.modal_bass_context import (
    bass_free_modal_window,
    bass_free_modal_windows,
    modal_bass_context,
)

HR214 = ("docs/courses/berklee/HR-214/exemple.mid",
         "ba02e2c01adf996765433944420a868f5a756d28")
CM211 = ("docs/courses/berklee/CM-211/six-quartes-trois-fonctions.mid",
         "903eba91fc5867c8d6389a128cdbb040e8fef521")

FAILURES: list[str] = []


def emit(obj: dict, sink=None) -> None:
    line = json.dumps(obj, ensure_ascii=False, allow_nan=False, default=str)
    print(line, flush=True)
    if sink is not None:
        sink.write(line + "\n")


def blob_sha(raw: bytes) -> str:
    return hashlib.sha1(
        b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()


def check(condition: bool, label: str) -> None:
    if not condition:
        FAILURES.append(label)


def load(rel_path: str, expected_blob: str, label: str):
    path = ROOT / rel_path
    raw = path.read_bytes()
    actual = blob_sha(raw)
    verified = actual == expected_blob
    check(verified, f"blob_mismatch:{label}:{actual}!={expected_blob}")
    features = read_midi(path, "gm1")
    segments = pitched_segments(features)
    notes = {n["id"]: n for n in features["notes"]}
    record = {
        "file": rel_path,
        "blob_sha1": actual,
        "blob_expected_sha1": expected_blob,
        "blob_verified_before_read": verified,
        "attacks": len(features["notes"]),
        "frames": sum(len(s) for s in segments),
        "segments": len(segments),
        "ticks_per_quarter": features["ticks_per_quarter"],
    }
    return features, segments, notes, record


def candidate_summary(row: dict) -> list[dict]:
    return [{
        "mode_rotation": c["mode_rotation"],
        "center_pc": c["center_pc"],
        "equivalent_ionian_center_pc": c["equivalent_ionian_center_pc"],
        "missing_pitch_classes": c["missing_pitch_classes"],
        "outside_pitch_classes": c["outside_pitch_classes"],
        "outside_attack_count": c["outside_attack_count"],
        "outside_note_ticks": c["outside_note_ticks"],
        "complete_collection_observed": c["complete_collection_observed"],
        "exact_compatible": c["exact_compatible"],
        "observed_degree_intervals": c["observed_degree_intervals"],
        "equivalent_mode_centers": c["equivalent_mode_centers"],
    } for c in row["candidates"]]


def window_record(name: str, row: dict, extra: dict) -> dict:
    return {
        "case": name,
        **extra,
        "relation": row["relation"],
        "status": row["status"],
        "abstention_reason": row["abstention_reason"],
        "span_ticks": row["span_ticks"],
        "window_source": row["window_source"],
        "frame_count": row["frame_count"],
        "segment_gap_ticks": row["segment_gap_ticks"],
        "active_frame_ticks": row["active_frame_ticks"],
        "distinct_pitch_class_count": row["distinct_pitch_class_count"],
        "minimum_distinct_pitch_classes": row["minimum_distinct_pitch_classes"],
        "observed_pitch_classes": row["observed_pitch_classes"],
        "attack_count": row["attack_count"],
        "attack_counts_by_pc": row["attack_counts_by_pc"],
        "note_ticks_by_pc": row["note_ticks_by_pc"],
        "bass_condition": row["bass_condition"],
        "bass_condition_required": row["bass_condition_required"],
        "retained_collection_ionian_center_pcs":
            row["retained_collection_ionian_center_pcs"],
        "collection_selection_basis": row["collection_selection_basis"],
        "exact_compatible_collections": row["exact_compatible_collections"],
        "complete_observed_collections": row["complete_observed_collections"],
        "equivalent_centers_by_retained_collection":
            row["equivalent_centers_by_retained_collection"],
        "candidate_rotation_count": row["candidate_rotation_count"],
        "candidates": candidate_summary(row),
        "candidates_absent_explicit": not row["candidates"],
        "elected_center_pc": row["elected_center_pc"],
        "elected_mode_rotation": row["elected_mode_rotation"],
        "center_and_modal_function": row["center_and_modal_function"],
    }


def frames_within(segments, lo: int, hi: int) -> list[dict]:
    return [frame for segment in segments for frame in segment
            if lo <= frame["span"][0] and frame["span"][1] <= hi]


def detector_findings(features) -> list[dict]:
    kept = []
    for row in tonal_context(features):
        if row["kind"] != "bass_free_modal_compatibility":
            continue
        observed = row["observed"]
        limits = row["not_established"]
        check(observed.get("center_and_modal_function") == "not_established",
              f"detector_center_not_established:{row['span_ticks']}")
        check(observed.get("bass_condition_required") is False,
              f"detector_bass_condition:{row['span_ticks']}")
        check(observed.get("elected_center_pc") is None
              and observed.get("elected_mode_rotation") is None,
              f"detector_elected_center:{row['span_ticks']}")
        check(any("no recurring-bass condition" in text for text in limits),
              f"detector_limits_no_bass:{row['span_ticks']}")
        check(any("center_and_modal_function=not_established" in text
                  for text in limits),
              f"detector_limits_not_established:{row['span_ticks']}")
        kept.append({
            "span_ticks": row["span_ticks"],
            "status": observed.get("status"),
            "abstention_reason": observed.get("abstention_reason"),
            "observed_pitch_classes": observed.get("observed_pitch_classes"),
            "candidate_count": len(row["candidate_interpretations"]),
            "candidates": [{
                "mode_rotation": c.get("mode_rotation"),
                "center_pc": c.get("center_pc"),
                "missing_pitch_classes": c.get("missing_pitch_classes"),
                "outside_pitch_classes": c.get("outside_pitch_classes"),
                "outside_attack_count": c.get("outside_attack_count"),
                "outside_note_ticks": c.get("outside_note_ticks"),
                "equivalent_mode_centers": c.get("equivalent_mode_centers"),
            } for c in row["candidate_interpretations"]],
            "bass_condition": observed.get("bass_condition"),
            "bass_condition_required": observed.get("bass_condition_required"),
            "elected_center_pc": observed.get("elected_center_pc"),
            "elected_mode_rotation": observed.get("elected_mode_rotation"),
            "center_and_modal_function":
                observed.get("center_and_modal_function"),
            "limits": limits,
        })
    return kept


def main() -> int:
    parser = argparse.ArgumentParser(
        description="H38 bass-free diatonic mode compatibility (bounded native run)")
    parser.add_argument("--jsonl-out", type=Path, default=None)
    args = parser.parse_args()

    sink = None
    if args.jsonl_out is not None:
        args.jsonl_out.parent.mkdir(parents=True, exist_ok=True)
        sink = args.jsonl_out.open("w", encoding="utf-8")
    try:
        hr_features, hr_segments, hr_notes, hr_file = load(*HR214, "hr214")
        cm_features, cm_segments, cm_notes, cm_file = load(*CM211, "cm211")
        hr_ppq = hr_features["ticks_per_quarter"]
        cm_ppq = cm_features["ticks_per_quarter"]
        emit(hr_file, sink)
        emit(cm_file, sink)

        # HR-214, fenêtre entière déclarée par ses tranches actives.
        hr_frames = [frame for segment in hr_segments for frame in segment]
        hr_whole = bass_free_modal_window(
            hr_frames, hr_notes, hr_ppq,
            window_source="hr214_whole_declared_active_frames")
        emit(window_record("hr214_whole_declared_window_bass_free", hr_whole,
                           {"file": HR214[0]}), sink)
        check(hr_whole["status"] == "candidates", "hr_whole_status")
        check(hr_whole["span_ticks"] == [0, 15278], "hr_whole_span")
        check(hr_whole["candidate_rotation_count"] == 7, "hr_whole_seven_rotations")
        check(hr_whole["retained_collection_ionian_center_pcs"] == [0],
              "hr_whole_retained_collection_c_major")
        check(hr_whole["complete_observed_collections"] == [0],
              "hr_whole_complete_collection")
        check(all(not c["missing_pitch_classes"]
                  and not c["outside_pitch_classes"]
                  and c["outside_attack_count"] == 0
                  and c["outside_note_ticks"] == 0
                  and c["complete_collection_observed"]
                  for c in hr_whole["candidates"]),
              "hr_whole_candidates_missing_outside_attacks_ticks")
        expected_centers = [
            {"mode_rotation": name, "center_pc": pc}
            for name, pc in (("ionian", 0), ("dorian", 2), ("phrygian", 4),
                             ("lydian", 5), ("mixolydian", 7),
                             ("aeolian", 9), ("locrian", 11))]
        check(hr_whole["equivalent_centers_by_retained_collection"][0]
              ["equivalent_mode_centers"] == expected_centers,
              "hr_whole_equivalent_centers")
        check(hr_whole["elected_center_pc"] is None
              and hr_whole["elected_mode_rotation"] is None
              and hr_whole["center_and_modal_function"] == "not_established"
              and hr_whole["bass_condition_required"] is False,
              "hr_whole_no_election_no_bass_condition")

        # Lecture concurrente conditionnée par le grave récurrent, inchangée.
        bass_rows = list(modal_bass_context(hr_segments, hr_notes, hr_ppq))
        emit({
            "case": "hr214_bass_conditioned_concurrent_reading",
            "file": HR214[0],
            "rows": [{
                "span_ticks": r["span_ticks"],
                "bass_midi_key": r["bass_midi_key"],
                "observed_pitch_classes": r["observed_pitch_classes"],
                "exact_compatible_modes_at_bass":
                    r["exact_compatible_modes_at_bass"],
                "complete_observed_modes_at_bass":
                    r["complete_observed_modes_at_bass"],
                "center_and_modal_function": r["center_and_modal_function"],
            } for r in bass_rows],
            "musical_note": (
                "ré dorien est l'unique rotation complète et exacte "
                "conditionnée par le ré grave récurrent; la lecture sans "
                "condition de basse conserve les sept centres équivalents "
                "de la même collection sans élire ré dorien ni do ionien"),
        }, sink)
        check(len(bass_rows) == 1
              and bass_rows[0]["exact_compatible_modes_at_bass"] == ["dorian"]
              and bass_rows[0]["complete_observed_modes_at_bass"] == ["dorian"],
              "hr_bass_conditioned_dorian_concurrent")

        # HR-214, segment à quatre classes : abstention motivée.
        hr_short = bass_free_modal_window(hr_segments[1], hr_notes, hr_ppq)
        emit(window_record("hr214_segment_1920_3758_fewer_than_five_classes",
                           hr_short, {"file": HR214[0]}), sink)
        check(hr_short["status"] == "abstention"
              and hr_short["abstention_reason"]
                  == "fewer_than_five_distinct_pitch_classes"
              and hr_short["distinct_pitch_class_count"] == 4
              and hr_short["candidates"] == []
              and hr_short["elected_center_pc"] is None,
              "hr_segment_abstention")

        # CM-211, contre-fenêtres documentées : rotations incomplètes.
        for name, lo, hi, retained in (
                ("cm211_counterwindow_11520_13440_on_g", 11520, 13440, [0, 7]),
                ("cm211_counterwindow_46080_49920_on_c", 46080, 49920, [0, 5])):
            frames = frames_within(cm_segments, lo, hi)
            row = bass_free_modal_window(
                frames, cm_notes, cm_ppq,
                window_source=f"cm211_documented_{lo}_{hi}")
            emit(window_record(name, row, {"file": CM211[0]}), sink)
            check(row["status"] == "candidates", f"{name}_status")
            check(row["distinct_pitch_class_count"] == 5, f"{name}_five_classes")
            check(row["retained_collection_ionian_center_pcs"] == retained,
                  f"{name}_retained_collections")
            check(row["complete_observed_collections"] == []
                  and all(c["missing_pitch_classes"]
                          and not c["complete_collection_observed"]
                          for c in row["candidates"]),
                  f"{name}_incomplete_rotations_explicit")
            check(row["elected_center_pc"] is None
                  and row["elected_mode_rotation"] is None
                  and row["center_and_modal_function"] == "not_established",
                  f"{name}_no_elected_center")

        # Fenêtres automatiques du générateur (segments joints à silence bref).
        for name, segments, notes, ppq, expected_spans in (
                ("hr214_auto_windows", hr_segments, hr_notes, hr_ppq,
                 [[0, 15278]]),
                ("cm211_auto_windows", cm_segments, cm_notes, cm_ppq,
                 [[0, 15360], [17280, 32640], [34560, 49920]])):
            rows = list(bass_free_modal_windows(segments, notes, ppq))
            emit({
                "case": name,
                "windows": [{
                    "span_ticks": r["span_ticks"],
                    "status": r["status"],
                    "segment_gap_ticks": r["segment_gap_ticks"],
                    "observed_pitch_classes": r["observed_pitch_classes"],
                    "candidate_rotation_count": r["candidate_rotation_count"],
                    "retained_collection_ionian_center_pcs":
                        r["retained_collection_ionian_center_pcs"],
                    "elected_center_pc": r["elected_center_pc"],
                    "center_and_modal_function":
                        r["center_and_modal_function"],
                } for r in rows],
                "window_count": len(rows),
            }, sink)
            check([r["span_ticks"] for r in rows] == expected_spans,
                  f"{name}_spans")

        # Findings du détecteur natif tonal_context.
        hr_detector = detector_findings(hr_features)
        emit({"case": "hr214_detector_bass_free_modal_compatibility",
              "file": HR214[0], "findings": hr_detector,
              "finding_count": len(hr_detector)}, sink)
        check(len(hr_detector) == 1
              and hr_detector[0]["span_ticks"] == [0, 15278]
              and hr_detector[0]["candidate_count"] == 7,
              "hr_detector_finding_seven_rotations")

        cm_detector = detector_findings(cm_features)
        emit({"case": "cm211_detector_bass_free_modal_compatibility",
              "file": CM211[0], "findings": cm_detector,
              "finding_count": len(cm_detector),
              "window_scope_note": (
                  "les findings automatiques portent sur les trois segments "
                  "entiers de CM-211 (collection complète), distincts des "
                  "deux contre-fenêtres documentées ci-dessus, partielles "
                  "et sans rotation complète")}, sink)
        check(len(cm_detector) == 3
              and all(f["candidate_count"] == 7 for f in cm_detector),
              "cm_detector_segment_findings")

        summary = {
            "h38_bass_free_modes": {
                "execution_status": "complete" if not FAILURES else "echec",
                "files_executed": [HR214[0], CM211[0]],
                "hr214_whole_window": {
                    "span_ticks": hr_whole["span_ticks"],
                    "candidate_rotation_count":
                        hr_whole["candidate_rotation_count"],
                    "retained_collection_ionian_center_pc": 0,
                    "equivalent_centers": expected_centers,
                    "elected_center_pc": None,
                    "center_and_modal_function": "not_established",
                },
                "hr214_bass_conditioned_concurrent": (
                    ["dorian"] if bass_rows else []),
                "hr214_fewer_than_five_classes_abstention": {
                    "span_ticks": hr_short["span_ticks"],
                    "distinct_pitch_class_count":
                        hr_short["distinct_pitch_class_count"],
                    "abstention_reason": hr_short["abstention_reason"],
                },
                "cm211_counterwindows_incomplete_without_election": [
                    {"span_ticks": [11520, 13440],
                     "retained_collection_ionian_center_pcs": [0, 7]},
                    {"span_ticks": [46080, 49920],
                     "retained_collection_ionian_center_pcs": [0, 5]},
                ],
                "detector_findings": {
                    "hr214": len(hr_detector),
                    "cm211": len(cm_detector),
                    "limits_declare_no_bass_condition": True,
                    "limits_declare_center_and_modal_function_not_established":
                        True,
                },
                "failures": FAILURES,
                "limits": [
                    "Fenêtre déclarée par tranches actives/stables uniquement: "
                    "aucune condition de basse récurrente, aucun plus grave, "
                    "aucune pédale reconstruite; les classes du registre "
                    "grave restent des classes observées parmi les autres.",
                    "Au moins cinq classes distinctes (seuil hérité), sinon "
                    "abstention motivée; les fenêtres automatiques exigent "
                    "aussi quatre noires de tranches actives cumulées.",
                    "Compatibilité de collection seulement: les sept "
                    "rotations et centres équivalents d'une collection "
                    "retenue sont conservés côte à côte, aucun centre ni "
                    "mode n'est élu, et center_and_modal_function reste "
                    "not_established.",
                    "Attaques uniques par identité d'événement et durées "
                    "actives recoupées sur les tranches; les silences brefs "
                    "entre segments joints sont des ticks explicites, sans "
                    "sustain acoustique inventé.",
                    "Les lectures sans basse et conditionnées par le grave "
                    "sont concurrentes: le ré dorien de HR-214 sous appui "
                    "récurrent n'est ni réfuté ni confirmé par la fenêtre "
                    "sans condition, et inversement.",
                    "Sept rotations diatoniques modernes d'une même "
                    "collection, pas des modes historiques, une cadence, "
                    "un style ou une fonction établis.",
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
