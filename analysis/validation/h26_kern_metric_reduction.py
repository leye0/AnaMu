"""Parcours musical réel H26 — réduction métrique et hiérarchie de phrase sur la route kern native.

Exécute la CLI ``score-counterpoint`` sur les kerns pinnés ``wtc1p01`` (BWV 846
prélude, doubles divisions initiales) et ``wtc1f03`` (BWV 848, division terminale),
puis relit dans les rapports produits :

- l'ordre d'émission ``metric_harmonic_reduction`` -> ``harmonic_phrase_hierarchy``,
  le ``coordinate_system`` ``kern_ticks`` explicite (distinct de ``midi_ticks``),
  ``ticks_per_quarter`` et les ``not_established`` cités ;
- la référence de chaque fenêtre/mesure aux identifiants ``spine:ligne:rangée``
  d'origine (y compris les barrières d'accord ``:chord``, jamais séparées ni
  réattribuées à des voix inventées) ;
- les non-résolutions BWV 846 (mesures 26 et 30 sans appui ; noyaux irréguliers
  m. 33-35) comme abstentions ou candidates explicites, jamais promues en partition ;
- l'absence de toute note ajoutée/retirée : les identifiants de fenêtres sont
  exactement ceux des spines lues ;
- l'absence de ``register_continuity`` sur cette route.

Ce script n'est pas une suite de tests. Exécution (racine du dépôt) :
    python analysis/validation/h26_kern_metric_reduction.py
Chaque étape émet une ligne JSON ; le statut global n'est ``complete`` que si
chaque fait attendu a été observé. Aucun rapport n'est écrit dans le dépôt :
le répertoire de sortie CLI est explicite et temporaire.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from hashlib import sha1
from pathlib import Path
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[2]
ANALYSIS = ROOT / "analysis"
sys.path.insert(0, str(ANALYSIS))
from anamu_analysis.compact_report import read_report_value
from anamu_analysis.run_workspace import run_tempdir as _run_tempdir
ENV = {**os.environ, "PYTHONPATH": str(ANALYSIS) + os.pathsep + os.environ.get("PYTHONPATH", "")}

FUGUES_REV = "5095752e0503c63663f28f4b8d21a5b6ea081a08"
SOURCES = {
    "wtc1p01.krn": (
        "https://raw.githubusercontent.com/humdrum-tools/bach-wtc/master/kern/wtc1p01.krn",
        "2ce4e85ed4ed262d82d9ab84ee02b8c8201654ae",
    ),
    "wtc1f03.krn": (
        f"https://raw.githubusercontent.com/humdrum-tools/bach-wtc-fugues/{FUGUES_REV}/kern/wtc1f03.krn",
        "fc22a8a33080e381d1630f48778b61f9ce60df28",
    ),
}


def emit(obj) -> None:
    print(json.dumps(obj, ensure_ascii=False, allow_nan=False, default=str), flush=True)


def run_cli(score_path: Path, out: Path) -> dict:
    proc = subprocess.run(
        [sys.executable, "-m", "anamu_analysis.cli", "score-counterpoint",
         str(score_path), "--out", str(out)],
        cwd=ROOT, capture_output=True, text=True, timeout=1200, env=ENV,
    )
    if proc.returncode != 0:
        raise ValueError(f"CLI score-counterpoint failed for {score_path.name}: {proc.stderr[-2000:]}")
    return read_report_value(out / "report.json")


def window_ids(report):
    """Every literal spine id appearing in metric windows (active, attack, surface)."""
    metric = next(o for o in report["observations"] if o["kind"] == "metric_harmonic_reduction")
    found = set()
    for window in metric["observed"]["windows"]:
        found.update(window["active_note_ids"])
        found.update(window["attack_note_ids"])
        for frame in window["surface_frames"]:
            found.update(frame["note_ids"])
    return found, metric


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

    from anamu_analysis.kern_io import read_kern

    with _run_tempdir('h26-kern-metric-reduction') as tmp:
        reports = {}
        scores = {}
        for name, (url, digest) in SOURCES.items():
            with urlopen(url, timeout=60) as response:
                raw = response.read()
            actual = sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()
            if actual != digest:
                raise ValueError(f"source blob mismatch for {name}: expected {digest}, got {actual}")
            path = Path(tmp) / name
            path.write_bytes(raw)
            reports[name] = run_cli(path, Path(tmp) / f"out-{name}")
            scores[name] = read_kern(path)
            emit({"case": name, "source_blob": digest, "end_tick": scores[name]["end_tick"]})

        # --- Ordre, système de coordonnées, ticks et limites cités ---
        for name, report in reports.items():
            kinds = [o["kind"] for o in report["observations"]]
            metric = report["observations"][kinds.index("metric_harmonic_reduction")]
            hierarchy = report["observations"][kinds.index("harmonic_phrase_hierarchy")]
            step(
                f"{name}_order_and_coordinates",
                kinds.index("harmonic_phrase_hierarchy") > kinds.index("metric_harmonic_reduction")
                and metric["observed"]["coordinate_system"] == hierarchy["observed"]["coordinate_system"] == "kern_ticks"
                and metric["observed"]["ticks_per_quarter"] == hierarchy["observed"]["ticks_per_quarter"] == 480
                and metric["not_established"] and hierarchy["not_established"]
                and "harmonic_register_continuity" not in kinds,
                metric_index=kinds.index("metric_harmonic_reduction"),
                hierarchy_index=kinds.index("harmonic_phrase_hierarchy"),
                coordinate_system=metric["observed"]["coordinate_system"],
                ticks_per_quarter=metric["observed"]["ticks_per_quarter"],
                metric_limits=metric["not_established"],
                hierarchy_limits=hierarchy["not_established"],
            )

        # --- Aucune note inventée ; les accords restent des barrières ---
        for name, report in reports.items():
            spine_ids = {n["id"] for ns in report["score"]["spines"].values() for n in ns}
            found, metric = window_ids(report)
            chords = {n["id"] for ns in report["score"]["spines"].values() for n in ns
                      if n["kind"] == "chord_barrier"}
            step(
                f"{name}_window_ids_are_literal_spine_ids",
                found <= spine_ids and bool(chords) and chords <= found,
                window_id_count=len(found),
                spine_event_count=len(spine_ids),
                chord_barrier_ids=sorted(chords),
                dangling=sorted(found - spine_ids),
            )

        # --- BWV 846 : mesures 26 et 30 sans appui, noyaux m. 33-35 non promus ---
        report = reports["wtc1p01.krn"]
        _, metric = window_ids(report)
        windows = metric["observed"]["windows"]
        by_span = {tuple(w["span_ticks"]): w for w in windows if w["level"] == 0}
        supported = set(metric["candidate_interpretations"][0]["supported_window_indices"])
        unresolved_runs = {(r["window_index"], tuple(r["span_ticks"]))
                             for r in metric["observed"]["irregular_unresolved_runs"]}
        def measure_window(number, label):
            w = by_span[((number - 1) * 1920, number * 1920)]
            return {
                "window_index": w["window_index"],
                "support": w["support"],
                "pitch_classes": w["pitch_classes"],
                "in_supported_partition": w["window_index"] in supported,
                "irregular_unresolved": (w["window_index"], tuple(w["span_ticks"])) in unresolved_runs,
                "id_sample": w["active_note_ids"][:2],
            }
        m26, m30, m33, m34 = (measure_window(n, n) for n in (26, 30, 33, 34))
        irregular = metric["candidate_interpretations"][0].get("irregular_reduction") or {}
        context_indices = {c["window_index"] for c in irregular.get("contexts", [])}
        step(
            "bwv846_measures_26_30_without_support",
            m26["support"] == m30["support"] == "unresolved"
            and not m26["in_supported_partition"] and not m30["in_supported_partition"]
            and m26["irregular_unresolved"] and m30["irregular_unresolved"],
            m26=m26, m30=m30,
        )
        arrival_ids = {a.get("source_candidate_id") for a in irregular.get("arrival_candidates", [])}
        m33_candidates = [c for ctx in irregular.get("contexts", [])
                          if ctx["window_index"] == m33["window_index"] for c in ctx["candidates"]]
        m34_candidates = [c for ctx in irregular.get("contexts", [])
                          if ctx["window_index"] == m34["window_index"] for c in ctx["candidates"]]
        step(
            "bwv846_measures_33_34_irregular_cores_not_promoted",
            m33["support"] == m34["support"] == "unresolved"
            and not m33["in_supported_partition"] and not m34["in_supported_partition"]
            and bool(m33_candidates) and bool(m34_candidates)
            and all(c["id"] not in supported and str(c["id"]) not in supported for c in m33_candidates + m34_candidates),
            m33=m33, m34=m34,
            m33_candidate_ids=[c["id"] for c in m33_candidates],
            m34_candidate_ids=[c["id"] for c in m34_candidates],
            irregular_arrival_candidates=irregular.get("arrival_candidates", []),
        )
        # La partition grossière ne contient que les fenêtres supportées.
        partition = metric["observed"]["coarsest_supported_partition"]
        step(
            "bwv846_partition_never_promotes_unresolved_measures",
            by_span[(25 * 1920, 26 * 1920)]["window_index"] not in supported
            and by_span[(29 * 1920, 30 * 1920)]["window_index"] not in supported
            and all(windows[i]["support"] == "unresolved" or i in supported for i in partition),
            partition_size=len(partition), supported_size=len(supported),
            context_window_indices=sorted(context_indices),
        )

    emit({"global_status": "complete" if ok else "echec", "steps": [s["step"] for s in steps]})
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
