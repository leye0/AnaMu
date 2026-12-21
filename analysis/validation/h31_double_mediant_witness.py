"""Parcours musical réel H31 — témoin positif de double médiante chromatique.

Versionne, en lecture seule, la preuve déjà produite par le moteur natif sur
``corpus/opera/items/mutopia-1308-main/score.mid`` (Handel, Rinaldo,
« Cara sposa, amanta cara », identité catalogue ``mutopia-1308-main``) :
relation littérale Am → F♯ majeur aux ticks 63360–64128 (PPQ 384),
``collection_relation=double_chromatic_mediant_compatible``, aucun pc commun,
aucune note retenue. Aucun changement du moteur : le mécanisme existe
(``third_geometry``, ``literal_third_relations``). Aucun corpus modifié,
aucun nouveau MIDI.

Ce script exécute la CLI ``analyse`` en profil gm1 sur l'entrée corpus
existante, puis relit ``summary.literal_third_relations`` (relation_counts)
et les ``candidate_interpretations`` de l'observation
``literal_third_relations`` dans le rapport JSON produit. Il sort en échec
si ``double_chromatic_mediant_compatible`` n'est pas présent exactement
1 fois sur la portée 63360–64128 avec triades Am (bass_interval 0) →
F♯ majeur (bass_interval 0), ``common_pitch_classes=[]`` et
``retained_note_ids=[]``.

Ce script n'est pas une suite de tests. Exécution (racine du dépôt) :
    python analysis/validation/h31_double_mediant_witness.py
Chaque étape émet une ligne JSON ; le statut global n'est ``complete`` que si
chaque fait attendu a été observé.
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

MIDI_REL = "corpus/opera/items/mutopia-1308-main/score.mid"
CATALOG_ID = "mutopia-1308-main"
EXPECTED_SHA256 = "a81dd450c29117cffdb5284a3f72c176cdf92bbb3afa47795a203174d9bf9fa3"
EXPECTED_PPQ = 384
EXPECTED_NOTE_ATTACKS = 1585
EXPECTED_SPAN = [63360, 64128]
EXPECTED_BOUNDARY = 63744
DOUBLE_RELATION = "double_chromatic_mediant_compatible"
EXPECTED_LEFT_TRIAD = {"root_pc": 9, "mode": "minor", "bass_interval": 0}
EXPECTED_RIGHT_TRIAD = {"root_pc": 6, "mode": "major", "bass_interval": 0}
EXPECTED_LIMITS = {
    "exact active triads; common classes are not held voices",
    "region change requires separate arrival evidence",
    "no inferred enharmonic spelling",
}
MANDATORY_TMP = Path("/mnt/new-home/leon-linux/home/leon/projects/devagent/data/tmp")


def emit(obj: dict) -> None:
    print(json.dumps(obj, ensure_ascii=False, allow_nan=False, default=str), flush=True)


def run_cli(out: Path) -> tuple[dict, subprocess.CompletedProcess, list[str]]:
    command = [
        sys.executable, "-m", "anamu_analysis.cli",
        "--repo", str(ROOT),
        "analyse", str(ROOT / MIDI_REL),
        "--midi-profile", "gm1",
        "--out", str(out),
    ]
    proc = subprocess.run(
        command, cwd=ROOT, capture_output=True, text=True, timeout=600, env=ENV,
    )
    report_path = out / "report.json"
    report = read_report_value(report_path) if report_path.is_file() else {}
    return report, proc, command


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
    emit({"checkout": commit, "input": MIDI_REL, "catalog_id": CATALOG_ID})

    tmp_base = str(MANDATORY_TMP) if MANDATORY_TMP.is_dir() else os.environ.get("TMPDIR") or None
    with tempfile.TemporaryDirectory(dir=tmp_base) as tmp_name:
        tmp = Path(tmp_name)
        report, proc, command = run_cli(tmp / "mutopia-1308-main-gm1")
        emit({"cli_command": " ".join(command), "returncode": proc.returncode})
        step("cli_gm1_exit", proc.returncode == 0 and bool(report),
             returncode=proc.returncode,
             stderr=proc.stderr[-500:] if proc.returncode else None)

        features = report.get("features") or {}
        summary = report.get("summary") or {}
        note_attacks = summary.get("note_attacks")
        step(
            "input_identity_ppq_and_note_attacks",
            features.get("input_path") == MIDI_REL
            and features.get("profile_declared") == "gm1"
            and features.get("ticks_per_quarter") == EXPECTED_PPQ
            and features.get("sha256") == EXPECTED_SHA256
            and note_attacks == EXPECTED_NOTE_ATTACKS,
            input_path=features.get("input_path"),
            sha256=features.get("sha256"),
            profile_declared=features.get("profile_declared"),
            ticks_per_quarter=features.get("ticks_per_quarter"),
            note_attacks=note_attacks,
        )

        literal_summary = summary.get("literal_third_relations") or []
        relation_counts = (literal_summary[0].get("relation_counts") if literal_summary else {}) or {}
        step(
            "summary_relation_counts_double_exactly_one",
            len(literal_summary) == 1
            and literal_summary[0].get("ticks_per_quarter") == EXPECTED_PPQ
            and relation_counts.get(DOUBLE_RELATION) == 1,
            relation_counts=relation_counts,
            ticks_per_quarter=(literal_summary[0].get("ticks_per_quarter") if literal_summary else None),
        )

        observations = [o for o in (report.get("observations") or [])
                        if o.get("kind") == "literal_third_relations"]
        candidates = (observations[0].get("candidate_interpretations") or []) if len(observations) == 1 else []
        doubles = [c for c in candidates if c.get("collection_relation") == DOUBLE_RELATION]
        on_span = [c for c in doubles if c.get("span_ticks") == EXPECTED_SPAN]
        witness = on_span[0] if len(on_span) == 1 else {}
        step(
            "candidate_witness_exactly_one_on_span_am_to_fsharp_major",
            len(observations) == 1
            and len(doubles) == 1
            and len(on_span) == 1
            and witness.get("span_ticks") == EXPECTED_SPAN
            and witness.get("boundary_tick") == EXPECTED_BOUNDARY
            and witness.get("left_triad") == EXPECTED_LEFT_TRIAD
            and witness.get("right_triad") == EXPECTED_RIGHT_TRIAD
            and witness.get("root_displacement_pc") == 9,
            candidate_count=len(candidates),
            double_count=len(doubles),
            on_span_count=len(on_span),
            span_ticks=witness.get("span_ticks"),
            boundary_tick=witness.get("boundary_tick"),
            left_triad=witness.get("left_triad"),
            right_triad=witness.get("right_triad"),
        )
        step(
            "witness_no_common_pc_no_retained_note_region_not_established",
            witness.get("common_pitch_classes") == []
            and witness.get("retained_note_ids") == []
            and witness.get("region_change") == "not_established"
            and witness.get("left_only_pitch_classes") == [0, 4, 9]
            and witness.get("right_only_pitch_classes") == [1, 6, 10],
            common_pitch_classes=witness.get("common_pitch_classes"),
            retained_note_ids=witness.get("retained_note_ids"),
            region_change=witness.get("region_change"),
            left_only_pitch_classes=witness.get("left_only_pitch_classes"),
            right_only_pitch_classes=witness.get("right_only_pitch_classes"),
            left_keys=(witness.get("left") or {}).get("keys"),
            right_keys=(witness.get("right") or {}).get("keys"),
        )

        limits = (observations[0].get("not_established") or []) if observations else []
        step(
            "detector_limits_declared",
            set(limits) >= EXPECTED_LIMITS,
            limits=limits,
        )

    emit({"global_status": "complete" if ok else "echec", "steps": [s["step"] for s in steps]})
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
