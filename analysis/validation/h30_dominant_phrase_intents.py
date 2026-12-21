"""Parcours musical réel H30 — preuves versionnées dominant_continuation / phrase_hierarchy.

Remplace les specs temporaires hors dépôt des exécutions des chantiers 24
(dominant_continuation) et H26.i (phrase_hierarchy) par les specs versionnées
``analysis/validation/intents/hr212-dominant-continuation.json`` et
``analysis/validation/intents/h26-phrase-hierarchy.json``. Aucun changement de
l'évaluateur : ce script exécute la CLI ``analyse --harmonic-intent`` en profil
gm1 (puis unknown pour HR-212 et MUTH-151) sur les entrées MIDI existantes
HR-212, MUTH-151 et CM-211, puis relit statuts, témoins et limites dans les
rapports JSON produits. Il vérifie en outre que les six intentions historiques
de ``validation/intents/hr212.json`` conservent leurs statuts antérieurs relues
sur la même entrée.

La spec phrase versionnée réunit les contraintes des deux entrées (préfixes
d'identifiant ``muth151-`` / ``cm211-``) car leurs portées d'alternatives
diffèrent (0–23040 et 0–49920 ticks) et une portée hors ``end_tick`` est rejetée
par l'évaluateur. Le script en dérive mécaniquement les deux sous-specs dans
son répertoire de sortie temporaire : les seules entrées rédigées sont les JSON
versionnés, aucun fichier d'intention sous /tmp n'est nécessaire pour reproduire
les tables des comptes rendus.

Ce script n'est pas une suite de tests. Exécution (racine du dépôt) :
    python analysis/validation/h30_dominant_phrase_intents.py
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
from anamu_analysis.run_workspace import run_tempdir as _run_tempdir
from anamu_analysis.compact_report import read_report_value
ENV = {**os.environ, "PYTHONPATH": str(ANALYSIS) + os.pathsep + os.environ.get("PYTHONPATH", "")}

MIDI_HR212 = "docs/courses/berklee/HR-212/dominante-resout-devie-ou-glisse.mid"
MIDI_MUTH151 = "docs/courses/mcgill/MUTH-151/sentence-periode-hybride.mid"
MIDI_CM211 = "docs/courses/berklee/CM-211/six-quartes-trois-fonctions.mid"
SPEC_DOMINANT = ROOT / "analysis/validation/intents/hr212-dominant-continuation.json"
SPEC_PHRASE = ROOT / "analysis/validation/intents/h26-phrase-hierarchy.json"
SPEC_HISTORICAL = ROOT / "analysis/validation/intents/hr212.json"

HISTORICAL_EXPECTED = {
    "iv-v-i": "supported",
    "strict-ii-v-i": "substitution_only",
    "alternative-slot": "supported",
    "avoid-iv-v-i": "avoidance_conflict",
    "deceptive-arrival": "supported",
    "unfulfilled-authentic": "not_demonstrated",
}

LIMIT_MARKER = "absence is not musical impossibility"


def emit(obj: dict) -> None:
    print(json.dumps(obj, ensure_ascii=False, allow_nan=False, default=str), flush=True)


def run_cli(midi_rel: str, profile: str, spec: Path, out: Path) -> tuple[dict, subprocess.CompletedProcess]:
    proc = subprocess.run(
        [
            sys.executable, "-m", "anamu_analysis.cli",
            "--repo", str(ROOT),
            "analyse", str(ROOT / midi_rel),
            "--midi-profile", profile,
            "--harmonic-intent", str(spec),
            "--out", str(out),
        ],
        cwd=ROOT, capture_output=True, text=True, timeout=600, env=ENV,
    )
    report_path = out / "report.json"
    report = read_report_value(report_path) if report_path.is_file() else {}
    return report, proc


def by_id(report: dict) -> dict:
    intent = report.get("harmonic_intent") or {}
    return {c["id"]: c for c in intent.get("constraints") or []}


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
    emit({"checkout": commit})

    with _run_tempdir('h30-dominant-phrase-intents') as tmp_name:
        tmp = Path(tmp_name)

        # --- 1. dominant_continuation sur HR-212 (gm1) ---
        report, proc = run_cli(MIDI_HR212, "gm1", SPEC_DOMINANT, tmp / "hr212-dominant-gm1")
        step("cli_hr212_dominant_gm1_exit", proc.returncode == 0 and bool(report),
             returncode=proc.returncode, stderr=proc.stderr[-500:] if proc.returncode else None)
        rows = by_id(report)
        require_row = rows.get("require-target-arrival") or {}
        witness = (require_row.get("matching_witnesses") or [{}])[0]
        reading = witness.get("reading") or {}
        fes = reading.get("functional_evidence_status") or {}
        step(
            "hr212_require_supported_exact_witness",
            require_row.get("status") == "supported"
            and witness.get("span_ticks") == [9600, 11520]
            and witness_kind(report, witness) == "dominant_context_occurrence"
            and reading.get("root_pc") == 7 and reading.get("target_pc") == 0
            and reading.get("outcome") == "target_arrival"
            and reading.get("evidence_status") == "supported_by_direct_reference_arrival_in_segment"
            and fes.get("basis") == "direct_target_arrival_observed_for_this_occurrence"
            and fes.get("segment") == 0 and fes.get("is_abstention") is False,
            status=require_row.get("status"),
            witness_observation_index=witness.get("observation_index"),
            witness_kind=witness_kind(report, witness),
            witness_span=witness.get("span_ticks"),
            functional_basis=fes.get("basis"),
        )
        functional_row = rows.get("require-functional-evidence") or {}
        functional_witness = (functional_row.get("matching_witnesses") or [{}])[0]
        step(
            "hr212_functional_evidence_supported_same_witness",
            functional_row.get("status") == "supported"
            and functional_witness.get("observation_index") == witness.get("observation_index"),
            status=functional_row.get("status"),
            witness_observation_index=functional_witness.get("observation_index"),
        )
        shifted = rows.get("require-target-arrival-shifted") or {}
        step(
            "hr212_shifted_not_demonstrated",
            shifted.get("status") == "not_demonstrated"
            and not shifted.get("matching_witnesses") and not shifted.get("other_readings"),
            status=shifted.get("status"),
        )
        avoid_row = rows.get("avoid-target-arrival") or {}
        step(
            "hr212_avoid_avoidance_conflict",
            avoid_row.get("status") == "avoidance_conflict"
            and bool(avoid_row.get("matching_witnesses")),
            status=avoid_row.get("status"),
        )

        # --- 2. Même spec dominant en profil unknown : tout bloqué ---
        report_unknown, proc_unknown = run_cli(MIDI_HR212, "unknown", SPEC_DOMINANT, tmp / "hr212-dominant-unknown")
        unknown_rows = by_id(report_unknown)
        step(
            "hr212_unknown_all_blocked",
            proc_unknown.returncode == 0
            and set(unknown_rows) == {"require-target-arrival", "require-target-arrival-shifted",
                                      "avoid-target-arrival", "require-functional-evidence"}
            and all(c.get("status") == "blocked_input_or_detector" and not c.get("matching_witnesses")
                    for c in unknown_rows.values()),
            returncode=proc_unknown.returncode,
            status_counts=(report_unknown.get("harmonic_intent") or {}).get("status_counts"),
        )

        # --- 3. Six intentions historiques HR-212 relues sur la même entrée ---
        report_hist, proc_hist = run_cli(MIDI_HR212, "gm1", SPEC_HISTORICAL, tmp / "hr212-historical-gm1")
        hist_rows = by_id(report_hist)
        step(
            "hr212_historical_intents_preserved",
            proc_hist.returncode == 0
            and {cid: c.get("status") for cid, c in hist_rows.items()} == HISTORICAL_EXPECTED,
            returncode=proc_hist.returncode,
            statuses={cid: c.get("status") for cid, c in hist_rows.items()},
            status_counts=(report_hist.get("harmonic_intent") or {}).get("status_counts"),
        )

        # --- 4. phrase_hierarchy : sous-specs dérivées de la spec versionnée ---
        phrase_spec = json.loads(SPEC_PHRASE.read_text(encoding="utf-8"))
        derived: dict[str, Path] = {}
        for prefix in ("muth151-", "cm211-"):
            subset = {
                "coordinate_system": phrase_spec["coordinate_system"],
                "constraints": [c for c in phrase_spec["constraints"] if c["id"].startswith(prefix)],
            }
            derived_path = tmp / f"{prefix}spec.json"
            derived_path.write_text(json.dumps(subset, ensure_ascii=False, indent=2), encoding="utf-8")
            derived[prefix] = derived_path
        emit({"phrase_specs_derived_from_versioned": str(SPEC_PHRASE),
              "derived": {k: str(v) for k, v in derived.items()}})

        report_muth, proc_muth = run_cli(MIDI_MUTH151, "gm1", derived["muth151-"], tmp / "muth151-phrase-gm1")
        step("cli_muth151_phrase_gm1_exit", proc_muth.returncode == 0 and bool(report_muth),
             returncode=proc_muth.returncode, stderr=proc_muth.stderr[-500:] if proc_muth.returncode else None)
        muth_rows = by_id(report_muth)
        local_row = muth_rows.get("muth151-local-arrival-partition") or {}
        local_witness = (local_row.get("matching_witnesses") or [{}])[0]
        local_reading = local_witness.get("reading") or {}
        other_policies = [((w.get("reading") or {}).get("policy"), (w.get("reading") or {}).get("alternative_id"))
                          for w in local_row.get("other_readings") or []]
        step(
            "muth151_supported_exact_span_with_observation_index",
            local_row.get("status") == "supported"
            and local_witness.get("span_ticks") == [0, 23040]
            and isinstance(local_witness.get("observation_index"), int)
            and witness_kind(report_muth, local_witness) == "harmonic_phrase_hierarchy"
            and local_reading.get("policy") == "local_arrival_partition"
            and local_reading.get("unit_count") == 7
            and local_reading.get("selection") == "not_established",
            status=local_row.get("status"),
            witness_observation_index=local_witness.get("observation_index"),
            witness_kind=witness_kind(report_muth, local_witness),
            witness_span=local_witness.get("span_ticks"),
            alternative_id=local_reading.get("alternative_id"),
        )
        competitor_id = local_reading.get("alternative_id")
        step(
            "muth151_nonnested_competitor_preserved_in_other_readings",
            ("formal_role_unit_partition", "hierarchy:4") in other_policies
            and "hierarchy:4" in (local_reading.get("nonnested_with_alternative_ids") or [])
            and (muth_rows.get("muth151-formal-role-units") or {}).get("status") == "supported"
            and (muth_rows.get("muth151-shared-reference-partition") or {}).get("status") == "supported",
            witness_alternative_id=competitor_id,
            nonnested_with=local_reading.get("nonnested_with_alternative_ids"),
            other_readings=other_policies,
            formal_units_status=(muth_rows.get("muth151-formal-role-units") or {}).get("status"),
            shared_reference_status=(muth_rows.get("muth151-shared-reference-partition") or {}).get("status"),
        )
        absent_muth = muth_rows.get("muth151-absent-span") or {}
        step(
            "muth151_absent_span_not_demonstrated_gm1",
            absent_muth.get("status") == "not_demonstrated" and not absent_muth.get("matching_witnesses"),
            status=absent_muth.get("status"),
        )

        report_cm, proc_cm = run_cli(MIDI_CM211, "gm1", derived["cm211-"], tmp / "cm211-phrase-gm1")
        step("cli_cm211_phrase_gm1_exit", proc_cm.returncode == 0 and bool(report_cm),
             returncode=proc_cm.returncode, stderr=proc_cm.stderr[-500:] if proc_cm.returncode else None)
        cm_rows = by_id(report_cm)
        shared_row = cm_rows.get("cm211-shared-reference-partition") or {}
        shared_witness = (shared_row.get("matching_witnesses") or [{}])[0]
        shared_reading = shared_witness.get("reading") or {}
        step(
            "cm211_supported_exact_span_returns_preserved",
            shared_row.get("status") == "supported"
            and shared_witness.get("span_ticks") == [0, 49920]
            and isinstance(shared_witness.get("observation_index"), int)
            and shared_reading.get("policy") == "shared_reference_partition"
            and shared_reading.get("unit_count") == 5
            and shared_reading.get("boundaries_crossed_by_return_count") == 3
            and shared_reading.get("different_target_interior_return_count") == 2
            and shared_reading.get("selection") == "not_established"
            and (cm_rows.get("cm211-local-arrival-partition") or {}).get("status") == "supported",
            status=shared_row.get("status"),
            witness_observation_index=shared_witness.get("observation_index"),
            witness_span=shared_witness.get("span_ticks"),
            boundaries_crossed_by_return_count=shared_reading.get("boundaries_crossed_by_return_count"),
        )
        absent_cm = cm_rows.get("cm211-absent-span") or {}
        step(
            "cm211_absent_span_not_demonstrated_gm1",
            absent_cm.get("status") == "not_demonstrated" and not absent_cm.get("matching_witnesses"),
            status=absent_cm.get("status"),
        )

        # --- 5. selection jamais établie ; profil unknown bloqué, jamais absence ---
        def selections_established(rep: dict) -> bool:
            for constraint in (rep.get("harmonic_intent") or {}).get("constraints") or []:
                for key in ("matching_witnesses", "substitution_only_witnesses", "other_readings"):
                    for w in constraint.get(key) or []:
                        if (w.get("reading") or {}).get("selection") != "not_established":
                            return True
            return False

        step(
            "phrase_selection_always_not_established",
            not selections_established(report_muth) and not selections_established(report_cm),
            muth_status_counts=(report_muth.get("harmonic_intent") or {}).get("status_counts"),
            cm211_status_counts=(report_cm.get("harmonic_intent") or {}).get("status_counts"),
        )
        report_muth_unknown, proc_muth_unknown = run_cli(
            MIDI_MUTH151, "unknown", derived["muth151-"], tmp / "muth151-phrase-unknown")
        muth_unknown_rows = by_id(report_muth_unknown)
        step(
            "phrase_unknown_blocked_never_phrase_absence",
            proc_muth_unknown.returncode == 0
            and bool(muth_unknown_rows)
            and all(c.get("status") == "blocked_input_or_detector" and not c.get("matching_witnesses")
                    for c in muth_unknown_rows.values()),
            returncode=proc_muth_unknown.returncode,
            status_counts=(report_muth_unknown.get("harmonic_intent") or {}).get("status_counts"),
        )
        step(
            "limits_declared_in_all_reports",
            all(any(LIMIT_MARKER in str(limit)
                    for limit in (rep.get("harmonic_intent") or {}).get("limits") or [])
                for rep in (report, report_muth, report_cm)),
            dominant_limits=(report.get("harmonic_intent") or {}).get("limits"),
        )

    emit({"global_status": "complete" if ok else "echec", "steps": [s["step"] for s in steps]})
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
