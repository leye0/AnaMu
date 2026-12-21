"""Parcours musical réel H31 — centres écrits exposés dans le résumé.

Vérifie, via les CLI natives du dépôt, que les comparaisons
d'installation écrites (``written_tonal_installation_comparison``,
détecteur ``score_notation_context``) ne sont plus invisibles dans
``summary.third_related_centers`` ni absentes des ``regions`` de
l'overview, et que les centres MIDI existants restent inchangés
hormis le tag explicite de coordonnées.

Cas CM-212 (MIDI + partition, ``--score``) :
``docs/courses/berklee/CM-212/tonicisation-ou-region-en-sol.mid`` avec
``partition-tonicisation-ou-region-en-sol.musicxml``. Les trois
comparaisons écrites do<->sol (delta 7, géométrie de tierce ``null``
parce que ``third_geometry`` ne retient que les déplacements 3/4/8/9)
doivent apparaître en ``summary.third_related_centers`` avec
``coordinate_system=score_ticks`` et ``relation=null``, distinctement
des entrées ``midi_ticks``, et les ``region_comparisons`` des deux
overviews doivent porter la clé ``third_related_centers`` (ici
``null``). La voie écrite littérale est déjà présente :
``literal_third_relations`` en ``score_ticks`` avec
``two_common_tones`` x3.

Cas OLART-234 (MIDI gm1 seul) :
``docs/courses/berklee-online/OLART-234/la-tonique-avant-le-theme.mid``.
Les quatre entrées historiques do<->la (``chromatic_mediant_compatible``)
doivent être inchangées hormis ``coordinate_system=midi_ticks`` ajouté,
et ses régions portent la géométrie.

Ce script n'est pas une suite de tests. Exécution (racine du dépôt) :
    python analysis/validation/h31_written_third_summary.py
Chaque étape émet une ligne JSON ; le statut global n'est ``complete``
que si chaque fait attendu a été observé. Les sorties temporaires sont
écrites sous le répertoire tmp imposé par l'environnement.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ANALYSIS = ROOT / "analysis"
sys.path.insert(0, str(ANALYSIS))
from anamu_analysis.compact_report import read_report_value
ENV = {**os.environ, "PYTHONPATH": str(ANALYSIS) + os.pathsep + os.environ.get("PYTHONPATH", "")}

CM212_MIDI = "docs/courses/berklee/CM-212/tonicisation-ou-region-en-sol.mid"
CM212_SCORE = "docs/courses/berklee/CM-212/partition-tonicisation-ou-region-en-sol.musicxml"
OLART234_MIDI = "docs/courses/berklee-online/OLART-234/la-tonique-avant-le-theme.mid"

# CM-212 : trois comparaisons do(0,major)<->sol(7,major), delta 7 ou 5
# selon la direction, donc third_geometry -> None dans les deux sens.
CM212_EXPECTED = [
    {"reference": {"pc": 0, "mode": "major"}, "destination": {"pc": 7, "mode": "major"},
     "continuation": "single_target_then_reference_return", "span_ticks": [5760, 15360]},
    {"reference": {"pc": 7, "mode": "major"}, "destination": {"pc": 0, "mode": "major"},
     "continuation": "repeated_target_support", "span_ticks": [11520, 40320]},
    {"reference": {"pc": 0, "mode": "major"}, "destination": {"pc": 7, "mode": "major"},
     "continuation": "repeated_target_support", "span_ticks": [38400, 63360]},
]

# OLART-234 : entrées historiques inchangées (relues dans h31-third-centers).
OLART_EXPECTED = [
    {"reference": {"pc": 0, "mode": "major"}, "destination": {"pc": 9, "mode": "major"},
     "continuation": "single_target_then_reference_return", "span_ticks": [1440, 8400],
     "relation": {"root_displacement_pc": 9, "common_pitch_classes": [4],
                  "left_only_pitch_classes": [0, 7], "right_only_pitch_classes": [1, 9],
                  "collection_relation": "chromatic_mediant_compatible"}},
    {"reference": {"pc": 9, "mode": "major"}, "destination": {"pc": 0, "mode": "major"},
     "continuation": "repeated_target_support", "span_ticks": [5280, 21120],
     "relation": {"root_displacement_pc": 3, "common_pitch_classes": [4],
                  "left_only_pitch_classes": [1, 9], "right_only_pitch_classes": [0, 7],
                  "collection_relation": "chromatic_mediant_compatible"}},
    {"reference": {"pc": 0, "mode": "major"}, "destination": {"pc": 9, "mode": "major"},
     "continuation": "single_target_then_reference_return", "span_ticks": [20640, 27312],
     "relation": {"root_displacement_pc": 9, "common_pitch_classes": [4],
                  "left_only_pitch_classes": [0, 7], "right_only_pitch_classes": [1, 9],
                  "collection_relation": "chromatic_mediant_compatible"}},
    {"reference": {"pc": 9, "mode": "major"}, "destination": {"pc": 0, "mode": "major"},
     "continuation": "repeated_target_support", "span_ticks": [24480, 36480],
     "relation": {"root_displacement_pc": 3, "common_pitch_classes": [4],
                  "left_only_pitch_classes": [1, 9], "right_only_pitch_classes": [0, 7],
                  "collection_relation": "chromatic_mediant_compatible"}},
]


def emit(obj: dict) -> None:
    print(json.dumps(obj, ensure_ascii=False, allow_nan=False, default=str), flush=True)


def run_cli(midi_rel: str, out: Path, score_rel: str | None = None) -> tuple[dict, subprocess.CompletedProcess]:
    cmd = [
        sys.executable, "-m", "anamu_analysis.cli",
        "--repo", str(ROOT),
        "analyse", str(ROOT / midi_rel),
        "--midi-profile", "gm1",
    ]
    if score_rel is not None:
        cmd += ["--score", str(ROOT / score_rel)]
    cmd += ["--out", str(out)]
    proc = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, timeout=600, env=ENV)
    report_path = out / "report.json"
    report = read_report_value(report_path) if report_path.is_file() else {}
    return report, proc


def summary_rows(report: dict) -> list[dict]:
    return (report.get("summary") or {}).get("third_related_centers") or []


def overview_by_coord(report: dict) -> dict[str, dict]:
    return {o.get("coordinate_system"): o for o in report.get("harmonic_overviews") or []}


def regions_have_third_key(overview: dict) -> bool:
    regs = overview.get("region_comparisons") or []
    return bool(regs) and all("third_related_centers" in r for r in regs)


def main() -> int:
    steps: list[dict] = []
    ok = True

    def step(name: str, observed: bool, **extra) -> None:
        nonlocal ok
        ok = ok and observed
        row = {"step": name, "status": "observed" if observed else "echec"}
        row.update(extra)
        steps.append(row)
        emit(row)

    commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    emit({"checkout": commit, "cm212_midi": CM212_MIDI, "cm212_score": CM212_SCORE,
          "olart234_midi": OLART234_MIDI})

    mandated_tmp = Path("/mnt/new-home/leon-linux/home/leon/projects/devagent/data/tmp/opencode")
    if mandated_tmp.is_dir():
        tmp_parent = mandated_tmp
    elif os.environ.get("TMPDIR"):
        tmp_parent = Path(os.environ["TMPDIR"])
    else:
        tmp_parent = None

    with tempfile.TemporaryDirectory(dir=str(tmp_parent) if tmp_parent else None) as tmp_name:
        tmp = Path(tmp_name)

        # --- CM-212 MIDI + score ---
        cm_report, cm_proc = run_cli(CM212_MIDI, tmp / "cm212-gm1-score", CM212_SCORE)
        step("cm212_cli_gm1_score_exit", cm_proc.returncode == 0 and bool(cm_report),
             returncode=cm_proc.returncode,
             stderr=cm_proc.stderr[-500:] if cm_proc.returncode else None,
             note_attacks=(cm_report.get("summary") or {}).get("note_attacks"))

        cm_rows = summary_rows(cm_report)
        cm_written = [r for r in cm_rows if r.get("coordinate_system") == "score_ticks"]
        cm_midi = [r for r in cm_rows if r.get("coordinate_system") == "midi_ticks"]

        def cm212_matches(row: dict, exp: dict) -> bool:
            return (row.get("reference") == exp["reference"]
                    and row.get("destination") == exp["destination"]
                    and row.get("continuation") == exp["continuation"]
                    and row.get("span_ticks") == exp["span_ticks"]
                    and row.get("relation") is None)

        step(
            "cm212_summary_lists_written_c_g_null_explicit_score_ticks",
            len(cm_written) == len(CM212_EXPECTED)
            and all(any(cm212_matches(r, e) for r in cm_written) for e in CM212_EXPECTED),
            written_rows=[
                {"reference": r.get("reference"), "destination": r.get("destination"),
                 "relation": r.get("relation"), "continuation": r.get("continuation"),
                 "span_ticks": r.get("span_ticks"), "coordinate_system": r.get("coordinate_system")}
                for r in cm_written],
            midi_row_count=len(cm_midi),
            total_row_count=len(cm_rows),
        )
        step(
            "cm212_summary_midi_rows_distinct_from_written",
            len(cm_midi) == len(CM212_EXPECTED)
            and all(any(cm212_matches(r, e) for r in cm_midi) for e in CM212_EXPECTED)
            and all(r.get("relation") is None for r in cm_midi),
            midi_rows=[
                {"reference": r.get("reference"), "destination": r.get("destination"),
                 "relation": r.get("relation"), "span_ticks": r.get("span_ticks"),
                 "coordinate_system": r.get("coordinate_system")}
                for r in cm_midi],
        )

        cm_overviews = overview_by_coord(cm_report)
        midi_ov = cm_overviews.get("midi_ticks") or {}
        score_ov = cm_overviews.get("score_ticks") or {}
        step(
            "cm212_overview_regions_carry_third_key_both_coordinates_null",
            regions_have_third_key(midi_ov) and regions_have_third_key(score_ov)
            and all(r.get("third_related_centers") is None
                    for r in (midi_ov.get("region_comparisons") or []))
            and all(r.get("third_related_centers") is None
                    for r in (score_ov.get("region_comparisons") or [])),
            midi_region_count=len(midi_ov.get("region_comparisons") or []),
            score_region_count=len(score_ov.get("region_comparisons") or []),
            midi_regions=[{"reference": r.get("reference"), "destination": r.get("destination"),
                           "third_related_centers": r.get("third_related_centers")}
                          for r in midi_ov.get("region_comparisons") or []],
            score_regions=[{"reference": r.get("reference"), "destination": r.get("destination"),
                            "third_related_centers": r.get("third_related_centers")}
                           for r in score_ov.get("region_comparisons") or []],
        )

        # Voie écrite littérale déjà présente (score_ticks) : two_common_tones x3.
        literal = (cm_report.get("summary") or {}).get("literal_third_relations") or []
        lit_score = [o for o in literal if o.get("coordinate_system") == "score_ticks"]
        lit_midi = [o for o in literal if o.get("coordinate_system") == "midi_ticks"]
        step(
            "cm212_literal_written_route_present_two_common_tones_x3",
            len(lit_score) == 1 and (lit_score[0].get("relation_counts") or {}).get("two_common_tones") == 3
            and len(lit_midi) == 1 and (lit_midi[0].get("relation_counts") or {}).get("two_common_tones") == 3,
            score_relation_counts=[o.get("relation_counts") for o in lit_score],
            midi_relation_counts=[o.get("relation_counts") for o in lit_midi],
        )

        # --- OLART-234 MIDI gm1 seul ---
        ol_report, ol_proc = run_cli(OLART234_MIDI, tmp / "olart234-gm1")
        step("olart234_cli_gm1_exit", ol_proc.returncode == 0 and bool(ol_report),
             returncode=ol_proc.returncode,
             stderr=ol_proc.stderr[-500:] if ol_proc.returncode else None,
             note_attacks=(ol_report.get("summary") or {}).get("note_attacks"))

        ol_rows = summary_rows(ol_report)

        def olart_matches(row: dict, exp: dict) -> bool:
            return (row.get("reference") == exp["reference"]
                    and row.get("destination") == exp["destination"]
                    and row.get("continuation") == exp["continuation"]
                    and row.get("span_ticks") == exp["span_ticks"]
                    and row.get("relation") == exp["relation"]
                    and row.get("coordinate_system") == "midi_ticks")

        step(
            "olart234_summary_centers_unchanged_apart_from_coordinate_tag",
            len(ol_rows) == len(OLART_EXPECTED)
            and all(any(olart_matches(r, e) for r in ol_rows) for e in OLART_EXPECTED),
            rows=[
                {"reference": r.get("reference"), "destination": r.get("destination"),
                 "relation": r.get("relation"), "continuation": r.get("continuation"),
                 "span_ticks": r.get("span_ticks"), "coordinate_system": r.get("coordinate_system")}
                for r in ol_rows],
        )

        ol_overviews = overview_by_coord(ol_report)
        ol_midi_ov = ol_overviews.get("midi_ticks") or {}
        ol_regs = ol_midi_ov.get("region_comparisons") or []
        step(
            "olart234_overview_regions_carry_third_geometry",
            regions_have_third_key(ol_midi_ov)
            and len(ol_regs) == len(OLART_EXPECTED)
            and all((r.get("third_related_centers") or {}).get("collection_relation")
                    == "chromatic_mediant_compatible" for r in ol_regs)
            and all((r.get("third_related_centers") or {}).get("common_pitch_classes") == [4]
                    for r in ol_regs),
            regions=[
                {"reference": r.get("reference"), "destination": r.get("destination"),
                 "third_related_centers": r.get("third_related_centers")}
                for r in ol_regs],
        )

    emit({"global_status": "complete" if ok else "echec", "steps": [s["step"] for s in steps]})
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
