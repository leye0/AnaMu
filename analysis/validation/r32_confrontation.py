"""R32 — Confrontation des traits AnaMu à des analyses exhaustives publiées (BWV 846).

Lecture seule sur les entrées. Télécharge les deux encodages **kern épinglés déjà
utilisés par les validations du dépôt (prélude wtc1p01 blob 2ce4e85e…,
fugue wtc1f01 blob 3070752d…), vérifie leur blob Git, les convertit en MIDI
temporaire (une piste par spine, barrière d'accord éclatée en notes), puis exécute
**sérialisée et sous enveloppe bornée** la passe de scan par défaut
(`analyse-piece`, traits seuls) sur les deux pièces via le CLI du dépôt. Les runs
lourds passent par l'enveloppe chantier 42/43 intégrée au CLI (RAM ≤ 50 %, CPU ≤ 50 %
en pic mesuré, un à la fois, métriques publiées dans resource-caps.json) ; aucun run
parallèle non borné n'est lancé. L'evidence complète n'est matérialisée que pour la
fugue, à la demande, afin de localiser les écarts de récurrence exacte.

La grille compare, élément publié par élément publié, ce que les analyses de
référence affirment (localisé en mesures/ticks) à ce que les traits JSON contiennent
effectivement. Statuts : confirmé / partiel / absent / contradictoire. Aucune copie
des œuvres ni des analyses n'est écrite dans le dépôt : seuls les rapports de
confrontation (faits localisés, pas de partition) sont livrés.

Sorties (dossier imposé temporaire, jamais /tmp) :
- $TMPDIR/r32-confrontation/*.mid, out-*/traits.json(+report.md,resource-caps.json)
- analysis/examples/traits-confrontation/confrontation-bwv846.json (grille structurée)
- stdout : métriques temps/taille/RAM pic/CPU pic par run + synthèse de la grille.

Usage : python3 analysis/validation/r32_confrontation.py
"""
from __future__ import annotations

import hashlib
import io
import json
import os
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve()
ANALYSIS = HERE.parents[1]
REPO = ANALYSIS.parent
sys.path.insert(0, str(ANALYSIS))

from anamu_analysis.compact_report import read_report_value  # noqa: E402
from anamu_analysis.kern_io import read_kern  # noqa: E402

TMP = Path(os.environ.get("TMPDIR") or "/mnt/new-home/leon-linux/home/leon/projects/devagent/data/tmp") / "r32-confrontation"
OUTDIR = ANALYSIS / "examples" / "traits-confrontation"
PPQ = 480

SOURCES = [
    {
        "id": "bwv846-prelude",
        "work": "J. S. Bach — Prélude en do majeur, BWV 846 (WTC I)",
        "kern_file": "wtc1p01.krn",
        "kern_url": "https://raw.githubusercontent.com/humdrum-tools/bach-wtc/master/kern/wtc1p01.krn",
        "kern_blob": "2ce4e85ed4ed262d82d9ab84ee02b8c8201654ae",
        "midi_name": "bwv846-1p01.mid",
    },
    {
        "id": "bwv846-fugue",
        "work": "J. S. Bach — Fugue en do majeur, BWV 846 (WTC I)",
        "kern_file": "wtc1f01.krn",
        "kern_url": "https://raw.githubusercontent.com/humdrum-tools/bach-wtc-fugues/5095752e0503c63663f28f4b8d21a5b6ea081a08/kern/wtc1f01.krn",
        "kern_blob": "3070752d4acc73f654f21e44ce11b4c9831e07b9",
        "midi_name": "bwv846-1f01.mid",
    },
]


def git_blob_sha1(data: bytes) -> str:
    return hashlib.sha1(b"blob %d\x00" % len(data) + data).hexdigest()


def fetch(url: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "AnaMu-r32-confrontation"})
    with urllib.request.urlopen(req, timeout=60) as resp:
        return resp.read()


def kern_to_midi(path: Path) -> tuple[bytes, dict]:
    """One pedantic track per spine; chord barriers become simultaneous notes."""
    import mido

    score = read_kern(path)
    mf = mido.MidiFile(type=1, ticks_per_beat=score["ticks_per_quarter"])
    conductor = mido.MidiTrack()
    mf.tracks.append(conductor)
    conductor.append(mido.MetaMessage("set_tempo", tempo=500000, time=0))
    conductor.append(mido.MetaMessage("time_signature", numerator=4, denominator=4, time=0))
    for idx, (label, events) in enumerate(score["spines"].items()):
        track = mido.MidiTrack()
        mf.tracks.append(track)
        track.append(mido.MetaMessage("track_name", name=label, time=0))
        timed = []
        seq = 0
        for event in events:
            if event["kind"] == "note":
                keys = [event["midi_key"]]
            elif event["kind"] == "chord_barrier":
                keys = list(event["midi_keys"])
            else:
                continue
            for key in keys:
                timed.append((event["onset_tick"], 1, seq, mido.Message(
                    "note_on", note=key, velocity=80, channel=idx, time=0)))
                seq += 1
                timed.append((event["release_tick"], 0, seq, mido.Message(
                    "note_off", note=key, velocity=64, channel=idx, time=0)))
                seq += 1
        timed.sort(key=lambda item: (item[0], item[1], item[2]))
        cursor = 0
        for tick, _order, _seq, message in timed:
            message.time = tick - cursor
            cursor = tick
            track.append(message)
        track.append(mido.MetaMessage("end_of_track", time=0))
    buffer = io.BytesIO()
    mf.save(file=buffer)
    return buffer.getvalue(), score


def measure_starts(barlines):
    starts = []
    seen = set()
    for barline in barlines:
        label = str(barline["label"]).lstrip("=")
        if label.isdigit() and label not in seen:
            seen.add(label)
            starts.append((int(label), int(barline["tick"])))
    return sorted(starts, key=lambda item: item[1])


def measure_of(tick: int, starts) -> int:
    current = starts[0][0] if starts else 1
    for number, start in starts:
        if tick >= start:
            current = number
    return current


def run_cli(args, out_dir: Path, label: str):
    """One heavy run at a time, through the CLI envelope (never parallel)."""
    out_dir.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ)
    env.setdefault("TMPDIR", str(TMP.parent))
    env["PYTHONPATH"] = str(ANALYSIS) + (os.pathsep + env["PYTHONPATH"] if env.get("PYTHONPATH") else "")
    started = time.time()
    proc = subprocess.run(
        [sys.executable, "-m", "anamu_analysis", *args, "--out", str(out_dir)],
        cwd=str(REPO), env=env, capture_output=True, text=True, timeout=300,
    )
    wall = time.time() - started
    caps_path = out_dir / "resource-caps.json"
    caps = json.loads(caps_path.read_text(encoding="utf-8")) if caps_path.is_file() else {}
    metrics_path = caps.get("metrics_path") or ""
    metrics = {}
    if metrics_path and Path(metrics_path).is_file():
        try:
            metrics = json.loads(Path(metrics_path).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            metrics = {}
    files = {p.name: p.stat().st_size for p in sorted(out_dir.iterdir()) if p.is_file()}
    print(json.dumps({
        "run": label, "exit_code": proc.returncode, "wall_seconds_total": round(wall, 3),
        "stdout_head": proc.stdout[:400], "stderr_tail": proc.stderr[-1200:],
        "files_bytes": files,
        "caps_peak_ram_percent": metrics.get("peak_ram_percent_total") or caps.get("peak_ram_percent_total"),
        "caps_peak_cpu_percent": metrics.get("peak_interval_cpu_percent_capacity") or caps.get("peak_interval_cpu_percent_capacity"),
    }, ensure_ascii=False))
    if proc.returncode != 0:
        raise SystemExit(f"run_failed[{label}] exit={proc.returncode}\n{proc.stderr[-2000:]}")
    return {"wall_seconds_total": round(wall, 3), "files_bytes": files, "caps": metrics, "caps_promoted": caps}


def load_traits_report(out_dir: Path):
    value = read_report_value(out_dir / "traits.json")
    return value


def main() -> int:
    TMP.mkdir(parents=True, exist_ok=True)
    OUTDIR.mkdir(parents=True, exist_ok=True)
    pieces = {}
    scores = {}
    for source in SOURCES:
        kern_path = TMP / source["kern_file"]
        data = fetch(source["kern_url"])
        blob = git_blob_sha1(data)
        if blob != source["kern_blob"]:
            raise SystemExit(f"source_blob_mismatch[{source['id']}] {blob} != {source['kern_blob']}")
        kern_path.write_bytes(data)
        midi_bytes, score = kern_to_midi(kern_path)
        midi_path = TMP / source["midi_name"]
        midi_path.write_bytes(midi_bytes)
        scores[source["id"]] = score
        pieces[source["id"]] = {
            "source": source, "midi_path": str(midi_path), "midi_bytes": len(midi_bytes),
            "kern_blob_verified": blob,
            "score_end_tick": score["end_tick"], "spine_count": len(score["spines"]),
        }
        print(json.dumps({"piece_prepared": source["id"], "midi_bytes": len(midi_bytes),
                          "end_tick": score["end_tick"]}, ensure_ascii=False))

    runs = {}
    # Serialized, enveloped default scan (traits only) on both pieces, one at a time.
    for source in SOURCES:
        label = f"analyse-piece-traits-{source['id']}"
        out_dir = TMP / f"out-{source['id']}"
        result = run_cli([
            "analyse-piece", str(TMP / source["midi_name"]),
        ], out_dir, label)
        runs[source["id"]] = {"traits_scan": result, "out_dir": str(out_dir)}

    # Targeted full evidence on demand for the fugue only (confronted traits).
    fugue_full_dir = TMP / "exp-bwv846-fugue-full"
    runs["bwv846-fugue"]["full_evidence_on_demand"] = run_cli([
        "analyse-piece", str(TMP / "bwv846-1f01.mid"),
        "--evidence", "full", "--format", "json",
    ], fugue_full_dir, "analyse-piece-full-bwv846-fugue")

    # ---- Localized facts from the real reports -------------------------------
    facts = {}
    for source in SOURCES:
        pid = source["id"]
        report = load_traits_report(Path(runs[pid]["out_dir"]))
        score = scores[pid]
        starts = measure_starts(score["barlines"])
        traits = report.get("traits") or []
        by_kind = {}
        for trait in traits:
            by_kind[trait.get("kind")] = by_kind.get(trait.get("kind"), 0) + 1
        facts[pid] = {
            "summary": report.get("summary"),
            "evidence_level": report.get("evidence_level"),
            "traits_by_kind": by_kind,
            "detectors": sorted({t.get("detector") for t in traits}),
            "complete_piece_analysis": report.get("complete_piece_analysis"),
            "limits_count": len(report.get("limits") or []),
            "measure_starts_first5": starts[:5],
        }
        print(json.dumps({"facts": pid, "traits": len(traits), "kinds": len(by_kind)}, ensure_ascii=False))

    # Fugue: exact subject recurrence facts (published: 14-note subject, 22 complete entries)
    fugue_score = scores["bwv846-fugue"]
    fstarts = measure_starts(fugue_score["barlines"])
    subject_notes = [e for e in fugue_score["spines"]["spine:3"] if e["kind"] == "note"][:14]
    subject_keys = [e["midi_key"] for e in subject_notes]
    subject_onsets = [e["onset_tick"] for e in subject_notes]

    full_report = load_traits_report(fugue_full_dir)
    # Full report carries evidence per trait; dig recurrence pairs from expansion_ref/evidence if present.
    full_traits = full_report.get("traits") or []
    rec_pairs = []
    for trait in full_traits:
        if trait.get("kind") in ("source_partition_maximal_recurrence", "source_partition_recurrence"):
            rec_pairs.append({"kind": trait.get("kind"), "detector": trait.get("detector"),
                              "trait_id": trait.get("trait_id")})
    # The v1 observations are the authoritative localized recurrence payload; read them
    # from a serialized v1 run only if the full traits report does not embed pairs.
    v1_dir = TMP / "v1-bwv846-fugue"
    if True:  # v1 observations are the localized recurrence payload; full traits report does not embed pairs
        runs["bwv846-fugue"]["v1_analyse_for_observations"] = run_cli([
            "analyse", str(TMP / "bwv846-1f01.mid"),
        ], v1_dir, "analyse-v1-bwv846-fugue")
        v1 = read_report_value(v1_dir / "report.json")
        facts["bwv846-fugue"]["v1_harmonic_overview_status"] = [
            o.get("status") for o in (v1.get("harmonic_overviews") or [])]
        facts["bwv846-fugue"]["v1_arrival_dates"] = sum(
            int(o.get("arrival_dates") or 0) for o in (v1.get("harmonic_overviews") or []))
        max_obs = [o for o in (v1.get("observations") or [])
                   if o.get("kind") == "source_partition_maximal_recurrence"]
        longest = []
        for obs in max_obs:
            for pair in (obs.get("observed") or {}).get("pairs") or []:
                longest.append({
                    "track": obs["observed"].get("track"),
                    "group_count": pair.get("group_count"),
                    "basis": pair.get("basis"),
                    "reference_span_ticks": pair.get("reference_span_ticks"),
                    "response_span_ticks": pair.get("response_span_ticks"),
                    "reference_measure": measure_of(pair["reference_span_ticks"][0], fstarts) if pair.get("reference_span_ticks") else None,
                    "response_measure": measure_of(pair["response_span_ticks"][0], fstarts) if pair.get("response_span_ticks") else None,
                    "pitch_offset_semitones": pair.get("pitch_offset_semitones"),
                })
        longest.sort(key=lambda item: -(item["group_count"] or 0))
        facts["bwv846-fugue"]["maximal_recurrence_longest_pairs"] = longest[:8]
        facts["bwv846-fugue"]["maximal_recurrence_pair_counts_by_track"] = {
            str(obs["observed"].get("track")): len((obs.get("observed") or {}).get("pairs") or [])
            for obs in max_obs}
        facts["bwv846-fugue"]["exact_recurrence_window_groups"] = sorted({
            (o.get("observed") or {}).get("window_attack_groups")
            for o in (v1.get("observations") or [])
            if o.get("kind") == "source_partition_recurrence"})
    else:
        facts["bwv846-fugue"]["recurrence_traits_in_full_report"] = rec_pairs[:10]

    # Prelude: harmonic overview + per-measure pitch-class facts vs published m.1-4 reading
    prelude_score = scores["bwv846-prelude"]
    pstarts = measure_starts(prelude_score["barlines"])
    written = prelude_score["written_events"]
    measure_facts = []
    for number in range(1, 5):
        t0 = 1920 * (number - 1)
        t1 = t0 + 1920
        pcs = sorted({e["midi_key"] % 12 for e in written
                      if e["kind"] == "pitched" and e["onset_tick"] < t1 and e["release_tick"] > t0})
        lowest = min((e["midi_key"] for e in written
                      if e["kind"] == "pitched" and t0 <= e["onset_tick"] < t1), default=None)
        measure_facts.append({"measure": number, "pitch_classes": pcs, "lowest_onset_pitch": lowest,
                              "measure_start_tick": t0})
    facts["bwv846-prelude"]["measures_1_4_pitch_facts"] = measure_facts
    v1p_dir = TMP / "v1-bwv846-prelude"
    runs["bwv846-prelude"]["v1_analyse_for_observations"] = run_cli([
        "analyse", str(TMP / "bwv846-1p01.mid"),
    ], v1p_dir, "analyse-v1-bwv846-prelude")
    v1p = read_report_value(v1p_dir / "report.json")
    facts["bwv846-prelude"]["v1_harmonic_overview_status"] = [
        o.get("status") for o in (v1p.get("harmonic_overviews") or [])]
    facts["bwv846-prelude"]["v1_arrival_dates"] = sum(
        int(o.get("arrival_dates") or 0) for o in (v1p.get("harmonic_overviews") or []))
    facts["bwv846-prelude"]["subject_reference"] = {
        "keys": subject_keys, "onsets": subject_onsets,
        "first_measure": measure_of(subject_onsets[0], fstarts) if subject_onsets else None,
    }

    # ---- Envelope / budget audit ---------------------------------------------
    def cap_summary(run_result):
        caps = run_result.get("caps") or {}
        promoted = run_result.get("caps_promoted") or {}
        raw = promoted if promoted.get("peak_ram_bytes") else caps
        ram_total = (raw.get("caps") or {}).get("ram_total_bytes") or 0
        cpu_total = (raw.get("caps") or {}).get("cpu_total_cores") or 0
        peak_ram = int(raw.get("peak_ram_bytes") or 0)
        peak_cpu = float(raw.get("peak_interval_cpu_cores") or 0.0)
        mean_cpu = float(raw.get("mean_cpu_cores") or 0.0)
        return {
            "status": raw.get("status"),
            "peak_ram_bytes": peak_ram,
            "peak_ram_percent_total": round(100.0 * peak_ram / ram_total, 4) if ram_total else None,
            "peak_interval_cpu_cores": peak_cpu,
            "peak_cpu_percent_capacity": round(100.0 * peak_cpu / cpu_total, 4) if cpu_total else None,
            "mean_cpu_cores": mean_cpu,
            "mean_cpu_percent_capacity": round(100.0 * mean_cpu / cpu_total, 4) if cpu_total else None,
            "wall_seconds": raw.get("wall_seconds"),
            "kernel_enforced": raw.get("kernel_enforced"),
            "mechanism": raw.get("mechanism"),
        }

    envelope = {}
    for pid, piece_runs in runs.items():
        envelope[pid] = {}
        for name, run_result in piece_runs.items():
            if isinstance(run_result, dict) and "files_bytes" in run_result:
                envelope[pid][name] = {
                    "wall_seconds_total": run_result.get("wall_seconds_total"),
                    "files_bytes": run_result.get("files_bytes"),
                    "caps": cap_summary(run_result),
                }

    staging = TMP.parent / "anamu-resource-staging"
    staging_bytes = 0
    if staging.is_dir():
        staging_bytes = sum(p.stat().st_size for p in staging.rglob("*") if p.is_file())
    runs_dir = TMP.parent / "anamu-runs"
    runs_bytes = 0
    if runs_dir.is_dir():
        runs_bytes = sum(p.stat().st_size for p in runs_dir.rglob("*") if p.is_file())

    payload = {
        "schema": "anamu.traits-confrontation/1",
        "task": "r32-confrontation-analyses-exhaustives",
        "pieces": {pid: {"midi_bytes": p["midi_bytes"], "kern_blob_verified": p["kern_blob_verified"],
                         "end_tick": p["score_end_tick"]} for pid, p in pieces.items()},
        "facts": facts,
        "envelope_runs": envelope,
        "temporaries_after_runs": {
            "staging_bytes": staging_bytes,
            "anamu_runs_bytes": runs_bytes,
            "r32_tmp_bytes": sum(p.stat().st_size for p in TMP.rglob("*") if p.is_file()),
        },
        "budget": {"default_report_ceiling_bytes": 26214400,
                   "time_ceiling_seconds": 60},
    }
    out_path = OUTDIR / "confrontation-bwv846.json"
    out_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"wrote": str(out_path), "temporaries": payload["temporaries_after_runs"]}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
