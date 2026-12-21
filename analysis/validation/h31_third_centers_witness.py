"""Parcours musical réel H31 — centres éloignés par tierce OLART-234.

Versionne la preuve déjà produite par ``tonal_region_paths`` sur
``la-tonique-avant-le-theme.mid`` : do majeur <-> la majeur, relation
``chromatic_mediant_compatible`` (une classe commune), A->C en
``repeated_target_support`` avec quatre arrivées de destination et
C->A en ``single_target_then_reference_return``. Aucun nouveau kind
d'intention, aucun nouveau détecteur : la spec
``olart234-third-centers.json`` réemploie le kind existant
``tonal_installation`` (modèle ``cm212-region.json``).

Ce script exécute la CLI native en profil gm1, sans puis avec
``--harmonic-intent``, et relit dans les rapports JSON produits :
``summary.third_related_centers``, les observations
``tonal_installation_comparison`` (dont ``destination_arrival_count``)
et les statuts ``harmonic_intent``. Il conserve les limites :
comparaison d'installation seulement, ``installation_degree_and_
modulation=not_established``, aucune région certifiée, aucune
classification générale des modulations.

Ce script n'est pas une suite de tests. Exécution (racine du dépôt) :
    python analysis/validation/h31_third_centers_witness.py
Chaque étape émet une ligne JSON ; le statut global n'est ``complete``
que si chaque fait attendu a été observé.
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

MIDI_OLART234 = "docs/courses/berklee-online/OLART-234/la-tonique-avant-le-theme.mid"
SPEC = ROOT / "analysis/validation/intents/olart234-third-centers.json"

# Faits attendus indépendamment relevés dans le rapport sans intention :
# span d'observation, centre de référence -> destination, arrivées de
# destination, continuation, géométrie de tierce et portée d'intention
# [arrivée de référence, première arrivée de destination] (contrat de
# harmonic_intent pour kind tonal_installation).
EXPECTED = [
    {
        "span_ticks": [1440, 8400], "reference": {"pc": 0, "mode": "major"},
        "destination": {"pc": 9, "mode": "major"},
        "reference_tick": 1440, "destination_ticks": [5280],
        "destination_arrival_count": 1,
        "continuation_evidence": "single_target_then_reference_return",
        "root_displacement_pc": 9, "common_pitch_classes": [4],
        "left_only_pitch_classes": [0, 7], "right_only_pitch_classes": [1, 9],
        "intent_span_ticks": [1440, 5280],
    },
    {
        "span_ticks": [5280, 21120], "reference": {"pc": 9, "mode": "major"},
        "destination": {"pc": 0, "mode": "major"},
        "reference_tick": 5280, "destination_ticks": [7680, 11040, 13440, 16800],
        "destination_arrival_count": 4,
        "continuation_evidence": "repeated_target_support",
        "root_displacement_pc": 3, "common_pitch_classes": [4],
        "left_only_pitch_classes": [1, 9], "right_only_pitch_classes": [0, 7],
        "intent_span_ticks": [5280, 7680],
    },
    {
        "span_ticks": [20640, 27312], "reference": {"pc": 0, "mode": "major"},
        "destination": {"pc": 9, "mode": "major"},
        "reference_tick": 20640, "destination_ticks": [24480],
        "destination_arrival_count": 1,
        "continuation_evidence": "single_target_then_reference_return",
        "root_displacement_pc": 9, "common_pitch_classes": [4],
        "left_only_pitch_classes": [0, 7], "right_only_pitch_classes": [1, 9],
        "intent_span_ticks": [20640, 24480],
    },
    {
        "span_ticks": [24480, 36480], "reference": {"pc": 9, "mode": "major"},
        "destination": {"pc": 0, "mode": "major"},
        "reference_tick": 24480, "destination_ticks": [26880, 30240, 32640, 36000],
        "destination_arrival_count": 4,
        "continuation_evidence": "repeated_target_support",
        "root_displacement_pc": 3, "common_pitch_classes": [4],
        "left_only_pitch_classes": [1, 9], "right_only_pitch_classes": [0, 7],
        "intent_span_ticks": [24480, 26880],
    },
]

LIMIT_MARKER = "absence is not musical impossibility"
NO_CERTIFIED_MARKER = "no certified function, key, style, or aesthetic score"


def emit(obj: dict) -> None:
    print(json.dumps(obj, ensure_ascii=False, allow_nan=False, default=str), flush=True)


def run_cli(spec: Path | None, out: Path) -> tuple[dict, subprocess.CompletedProcess]:
    cmd = [
        sys.executable, "-m", "anamu_analysis.cli",
        "--repo", str(ROOT),
        "analyse", str(ROOT / MIDI_OLART234),
        "--midi-profile", "gm1",
    ]
    if spec is not None:
        cmd += ["--harmonic-intent", str(spec)]
    cmd += ["--out", str(out)]
    proc = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, timeout=600, env=ENV)
    report_path = out / "report.json"
    report = read_report_value(report_path) if report_path.is_file() else {}
    return report, proc


def installation_observations(report: dict) -> list[tuple[int, dict]]:
    return [(i, o.get("observed") or {})
            for i, o in enumerate(report.get("observations") or [])
            if o.get("kind") == "tonal_installation_comparison"]


def witness_kind(report: dict, witness: dict) -> str | None:
    idx = witness.get("observation_index")
    observations = report.get("observations") or []
    if isinstance(idx, int) and 0 <= idx < len(observations):
        return observations[idx].get("kind")
    return None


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
    emit({"checkout": commit, "midi": MIDI_OLART234, "spec": str(SPEC)})

    mandated_tmp = Path("/mnt/new-home/leon-linux/home/leon/projects/devagent/data/tmp/opencode")
    if mandated_tmp.is_dir():
        tmp_parent = mandated_tmp
    elif os.environ.get("TMPDIR"):
        tmp_parent = Path(os.environ["TMPDIR"])
    else:
        tmp_parent = None

    with tempfile.TemporaryDirectory(dir=str(tmp_parent) if tmp_parent else None) as tmp_name:
        tmp = Path(tmp_name)

        # --- 1. CLI gm1 sans intention ---
        report, proc = run_cli(None, tmp / "olart234-gm1-no-intent")
        step("cli_without_intent_gm1_exit", proc.returncode == 0 and bool(report),
             returncode=proc.returncode, stderr=proc.stderr[-500:] if proc.returncode else None,
             harmonic_intent=report.get("harmonic_intent"),
             note_attacks=(report.get("summary") or {}).get("note_attacks"))

        # --- 2. summary.third_related_centers : deux directions ---
        summary_rows = (report.get("summary") or {}).get("third_related_centers") or []

        def summary_matches(exp: dict) -> bool:
            return any(
                row.get("reference") == exp["reference"]
                and row.get("destination") == exp["destination"]
                and row.get("continuation") == exp["continuation_evidence"]
                and row.get("span_ticks") == exp["span_ticks"]
                and (row.get("relation") or {}).get("collection_relation") == "chromatic_mediant_compatible"
                and (row.get("relation") or {}).get("root_displacement_pc") == exp["root_displacement_pc"]
                and (row.get("relation") or {}).get("common_pitch_classes") == exp["common_pitch_classes"]
                and (row.get("relation") or {}).get("left_only_pitch_classes") == exp["left_only_pitch_classes"]
                and (row.get("relation") or {}).get("right_only_pitch_classes") == exp["right_only_pitch_classes"]
                for row in summary_rows)

        step(
            "summary_third_related_centers_both_directions",
            len(summary_rows) == len(EXPECTED) and all(summary_matches(e) for e in EXPECTED),
            rows=[
                {"reference": r.get("reference"), "destination": r.get("destination"),
                 "root_displacement_pc": (r.get("relation") or {}).get("root_displacement_pc"),
                 "common_pitch_classes": (r.get("relation") or {}).get("common_pitch_classes"),
                 "collection_relation": (r.get("relation") or {}).get("collection_relation"),
                 "continuation": r.get("continuation"), "span_ticks": r.get("span_ticks")}
                for r in summary_rows],
        )

        # --- 3. Observations tonal_installation_comparison ---
        obs_rows = installation_observations(report)

        def observation_matches(pair: tuple[int, dict], exp: dict) -> bool:
            _, o = pair
            relation = o.get("third_related_centers") or {}
            return (
                o.get("span_ticks") == exp["span_ticks"]
                and o.get("reference_center") == exp["reference"]
                and o.get("destination_center") == exp["destination"]
                and (o.get("reference_arrival") or {}).get("tick") == exp["reference_tick"]
                and [a.get("tick") for a in o.get("destination_arrivals") or []] == exp["destination_ticks"]
                and o.get("destination_arrival_count") == exp["destination_arrival_count"]
                and o.get("continuation_evidence") == exp["continuation_evidence"]
                and relation.get("collection_relation") == "chromatic_mediant_compatible"
                and relation.get("root_displacement_pc") == exp["root_displacement_pc"]
                and relation.get("common_pitch_classes") == exp["common_pitch_classes"]
                and relation.get("left_only_pitch_classes") == exp["left_only_pitch_classes"]
                and relation.get("right_only_pitch_classes") == exp["right_only_pitch_classes"]
            )

        step(
            "observations_a_to_c_four_arrivals_repeated_and_c_to_a_single_return",
            len(obs_rows) == len(EXPECTED)
            and all(observation_matches(pair, exp) for pair, exp in zip(obs_rows, EXPECTED)),
            observations=[
                {"observation_index": idx, "span_ticks": o.get("span_ticks"),
                 "reference_center": o.get("reference_center"),
                 "destination_center": o.get("destination_center"),
                 "destination_arrival_count": o.get("destination_arrival_count"),
                 "destination_arrival_ticks": [a.get("tick") for a in o.get("destination_arrivals") or []],
                 "continuation_evidence": o.get("continuation_evidence"),
                 "collection_relation": (o.get("third_related_centers") or {}).get("collection_relation"),
                 "common_pitch_classes": (o.get("third_related_centers") or {}).get("common_pitch_classes")}
                for idx, o in obs_rows],
        )

        # --- 4. CLI gm1 avec la spec versionnée ---
        spec_data = json.loads(SPEC.read_text(encoding="utf-8"))
        report_intent, proc_intent = run_cli(SPEC, tmp / "olart234-gm1-with-intent")
        step("cli_with_intent_gm1_exit", proc_intent.returncode == 0 and bool(report_intent),
             returncode=proc_intent.returncode,
             stderr=proc_intent.stderr[-500:] if proc_intent.returncode else None)

        # --- 5. Statuts harmonic_intent : require supported ---
        intent = report_intent.get("harmonic_intent") or {}
        rows_by_id = {c["id"]: c for c in intent.get("constraints") or []}
        expected_by_span = {tuple(e["intent_span_ticks"]): e for e in EXPECTED}
        intent_ok = (
            spec_data.get("coordinate_system") == "midi_ticks"
            and intent.get("coordinate_system") == "midi_ticks"
            and len(spec_data.get("constraints") or []) == len(EXPECTED)
            and set(rows_by_id) == {c["id"] for c in spec_data.get("constraints") or []}
            and (intent.get("status_counts") or {}).get("supported") == len(EXPECTED)
        )
        witness_rows = []
        for constraint in spec_data.get("constraints") or []:
            row = rows_by_id.get(constraint["id"]) or {}
            witnesses = row.get("matching_witnesses") or []
            witness = witnesses[0] if witnesses else {}
            reading = witness.get("reading") or {}
            exp = expected_by_span.get(tuple(constraint.get("span_ticks") or ()))
            row_ok = (
                constraint.get("kind") == "tonal_installation"
                and constraint.get("expect") == "require"
                and row.get("status") == "supported"
                and row.get("span_ticks") == constraint.get("span_ticks")
                and len(witnesses) == 1
                and witness.get("span_ticks") == constraint.get("span_ticks")
                and witness.get("basis") == "observed_candidate"
                and witness_kind(report_intent, witness) == "tonal_installation_comparison"
                and all(reading.get(k) == v for k, v in (constraint.get("match") or {}).items())
                and exp is not None
                and reading.get("reference_pc") == exp["reference"]["pc"]
                and reading.get("destination_pc") == exp["destination"]["pc"]
                and reading.get("continuation_evidence") == exp["continuation_evidence"]
            )
            intent_ok = intent_ok and row_ok
            witness_rows.append(
                {"id": constraint["id"], "status": row.get("status"),
                 "span_ticks": row.get("span_ticks"),
                 "witness_observation_index": witness.get("observation_index"),
                 "witness_kind": witness_kind(report_intent, witness),
                 "reading": reading})
        step("harmonic_intent_require_constraints_supported", intent_ok,
             status_counts=intent.get("status_counts"), witnesses=witness_rows,
             summary_same_with_intent=(
                 (report_intent.get("summary") or {}).get("third_related_centers") == summary_rows))

        # --- 6. Limites conservées dans les deux rapports ---
        def limits_preserved(rep: dict) -> bool:
            return all(
                o.get("installation_degree_and_modulation") == "not_established"
                and (o.get("boundary_evidence") or {}).get("juxtaposition")
                == "not_established_without_formal_boundary"
                for _, o in installation_observations(rep))

        intent_limits = intent.get("limits") or []
        step(
            "limits_not_established_no_certified_region",
            limits_preserved(report) and limits_preserved(report_intent)
            and any(LIMIT_MARKER in str(limit) for limit in intent_limits)
            and any(NO_CERTIFIED_MARKER in str(limit) for limit in intent_limits),
            installation_degree_and_modulation=[
                o.get("installation_degree_and_modulation") for _, o in obs_rows],
            boundary_juxtaposition=[
                (o.get("boundary_evidence") or {}).get("juxtaposition") for _, o in obs_rows],
            harmonic_intent_limits=intent_limits,
        )

    emit({"global_status": "complete" if ok else "echec", "steps": [s["step"] for s in steps]})
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
