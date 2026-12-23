"""Commands for source inventory, inspection and first-piece analysis."""
from __future__ import annotations

import argparse
from collections import Counter
import gzip
import json
import os
from pathlib import Path
import shutil
import sys
import time

from .compact_report import dumps_compact, write_compact_report
from .knowledge import MODULE_ROOT, REPO_ROOT, compile_knowledge, write_coverage
from .resource_caps import (BUDGET_SIZE_CEILING_BYTES,
                            BUDGET_TIME_CEILING_SECONDS, EXIT_CAP_CPU,
                            EXIT_CAP_RAM, EXIT_REFUSED,
                            EXIT_TIMEOUT, ResourceCapRefused, run_bounded,
                            validate_budget_ceilings)
from .run_workspace import (DEFAULT_EXPANSION_FACTOR, DEFAULT_LIGHT_MAX_BYTES,
                            DEFAULT_MAX_CONCURRENT, DEFAULT_MEMORY_BUDGET_MB,
                            DEFAULT_POLICY, DEFAULT_WAIT_TIMEOUT_SECONDS,
                            env_float, env_int, estimate_run, guard_heavy_run,
                            is_heavy_by_nature,
                            RunWorkspace, resolve_run_root)

RESOURCE_CAPS_CHILD_ENV = "ANAMU_RESOURCE_CAPS_CHILD"


def _add_heavy_run_options(subparser):
    """Serialisation/budget/envelope options for heavy full-piece runs."""
    subparser.add_argument("--allow-parallel-heavy", action="store_true",
                           help="Explicitly bypass heavy-run serialisation for this run only; the RAM/CPU envelope (<=50%% RAM, <=50%% CPU) and the estimated-memory budget still apply and are never lifted")
    subparser.add_argument("--progress", action="store_true",
                           help="Show a TUI progress bar on stderr: the file being processed, then each detector step as it runs (41 detectors); on a non-TTY it prints one line per detector")
    subparser.add_argument("--explicit-light-piece", action="store_true",
                           help="Explicitly declare a small pedagogical piece: the run is then light (no lock, no envelope) only while its inputs stay below --heavy-light-max-bytes; without this declaration analyse/analyse-piece are heavy by nature whatever their MIDI size")
    subparser.add_argument("--resource-ram-fraction", type=float,
                           default=env_float("ANAMU_RESOURCE_RAM_FRACTION", 0.5),
                           help="RAM cap as a fraction of total RAM for a heavy run (default 0.5; env ANAMU_RESOURCE_RAM_FRACTION; values > 0.5 refused before launch)")
    subparser.add_argument("--resource-cpu-fraction", type=float,
                           default=env_float("ANAMU_RESOURCE_CPU_FRACTION", 0.5),
                           help="CPU cap as a fraction of total CPU capacity for a heavy run (default 0.5; env ANAMU_RESOURCE_CPU_FRACTION; values > 0.5 refused before launch)")
    subparser.add_argument("--resource-caps-mode", choices=["auto", "systemd", "supervisor"],
                           default=(os.environ.get("ANAMU_RESOURCE_MODE", "auto").strip() or "auto"),
                           help="Resource-cap mechanism (default auto: systemd-run scope when available, else the labelled supervisor fallback; env ANAMU_RESOURCE_MODE)")
    subparser.add_argument("--resource-time-ceiling-seconds", type=float,
                           default=env_float("ANAMU_RESOURCE_TIME_CEILING_SECONDS", BUDGET_TIME_CEILING_SECONDS),
                           help="Wall-time ceiling for a heavy complete-piece run in seconds (default 300 since the project owner's 2026-12-22 decision raised the chantier-43 production ceiling from 60; env ANAMU_RESOURCE_TIME_CEILING_SECONDS; values above the production ceiling are refused before launch, lowering it for a forced-exceedance test is allowed)")
    subparser.add_argument("--resource-size-ceiling-bytes", type=int,
                           default=env_int("ANAMU_RESOURCE_SIZE_CEILING_BYTES", BUDGET_SIZE_CEILING_BYTES),
                           help="Size ceiling in bytes for the default report of a heavy complete-piece run (default 26214400 = 25 Mio; env ANAMU_RESOURCE_SIZE_CEILING_BYTES; chantier-43 production ceiling: raising it for a heavy run is refused before launch, lowering it for a forced-exceedance test is allowed)")
    subparser.add_argument("--heavy-max-concurrent", type=int,
                           default=env_int("ANAMU_HEAVY_MAX_CONCURRENT", DEFAULT_MAX_CONCURRENT),
                           help="Heavy run slots allowed at once (default 1; env ANAMU_HEAVY_MAX_CONCURRENT)")
    subparser.add_argument("--heavy-memory-budget-mb", type=int,
                           default=env_int("ANAMU_HEAVY_MEMORY_BUDGET_MB", DEFAULT_MEMORY_BUDGET_MB),
                           help="Estimated-memory budget in MiB for a heavy run, 0 disables (default 2048; env ANAMU_HEAVY_MEMORY_BUDGET_MB)")
    subparser.add_argument("--heavy-light-max-bytes", type=int,
                           default=env_int("ANAMU_HEAVY_LIGHT_MAX_BYTES", DEFAULT_LIGHT_MAX_BYTES),
                           help="Total input size below which a run declared --explicit-light-piece is light and never serialised (default 524288; env ANAMU_HEAVY_LIGHT_MAX_BYTES); size alone never exempts a nature-heavy complete-piece run")
    subparser.add_argument("--heavy-expansion-factor", type=int,
                           default=env_int("ANAMU_HEAVY_EXPANSION_FACTOR", DEFAULT_EXPANSION_FACTOR),
                           help="Estimated memory per input byte for the budget check (default 64; env ANAMU_HEAVY_EXPANSION_FACTOR)")
    subparser.add_argument("--heavy-policy", choices=["refuse", "wait"],
                           default=os.environ.get("ANAMU_HEAVY_POLICY", DEFAULT_POLICY).strip() or DEFAULT_POLICY,
                           help="Contention policy when every heavy slot is held (default refuse; env ANAMU_HEAVY_POLICY)")
    subparser.add_argument("--heavy-wait-timeout", type=float,
                           default=env_float("ANAMU_HEAVY_WAIT_TIMEOUT_SECONDS", DEFAULT_WAIT_TIMEOUT_SECONDS),
                           help="Seconds to wait for a heavy slot under --heavy-policy wait (default 120; env ANAMU_HEAVY_WAIT_TIMEOUT_SECONDS)")
    subparser.add_argument("--heavy-lock-dir", type=Path, default=None,
                           help="Run space holding the heavy lock slots (default: ANAMU_HEAVY_LOCK_DIR, RUNNER_TEMP, then TMPDIR)")


def _heavy_guard(args, command, inputs):
    # analyse/analyse-piece are heavy by nature (complete piece) unless
    # the caller explicitly declared a small light piece; a size above
    # the light threshold keeps the run heavy either way.
    by_nature = is_heavy_by_nature(command) and not getattr(args, "explicit_light_piece", False)
    return guard_heavy_run(
        command, args.midi, inputs,
        light_max_bytes=args.heavy_light_max_bytes,
        expansion_factor=args.heavy_expansion_factor,
        memory_budget_mb=args.heavy_memory_budget_mb,
        max_concurrent=args.heavy_max_concurrent,
        policy=args.heavy_policy,
        wait_timeout=args.heavy_wait_timeout,
        lock_directory=args.heavy_lock_dir,
        allow_parallel=args.allow_parallel_heavy,
        heavy_by_nature=by_nature)


def _heavy_inputs(args):
    if args.command == "analyse-piece":
        return [args.midi, args.score, args.audio, args.context]
    return [args.midi, getattr(args, "audio", None), getattr(args, "score", None),
            getattr(args, "lyrics", None), getattr(args, "context", None)]


def _argv_with_out(argv, new_out):
    out, replaced, i = [], False, 0
    while i < len(argv):
        tok = argv[i]
        if tok == "--out" and i + 1 < len(argv) and not replaced:
            out += ["--out", str(new_out)]
            i += 2
            replaced = True
            continue
        if tok.startswith("--out=") and not replaced:
            out.append(f"--out={new_out}")
            replaced = True
            i += 1
            continue
        out.append(tok)
        i += 1
    if not replaced:
        out += ["--out", str(new_out)]
    return out


def _cap_exit_code(result):
    """Named exit codes for a bounded run (see resource_caps)."""
    status = result.get("status")
    if status == "ok":
        return int(result.get("exit_code") or 0)
    if status == "cap_ram_exceeded":
        return EXIT_CAP_RAM
    if status == "cap_cpu_exceeded":
        return EXIT_CAP_CPU
    if status == "scope_oom":
        return 137
    if status == "timeout_exceeded":
        return EXIT_TIMEOUT
    if status == "supervisor_error":
        return EXIT_CAP_RAM
    code = result.get("exit_code")
    return int(code) if code not in (None, 0) else 1


def _peak_summary(result):
    caps = result.get("caps") or {}
    ram_total = caps.get("ram_total_bytes") or 0
    cpu_total = caps.get("cpu_total_cores") or 0
    peak_ram = int(result.get("peak_ram_bytes") or 0)
    mean_cores = float(result.get("mean_cpu_cores") or 0.0)
    peak_cores = float(result.get("peak_interval_cpu_cores") or 0.0)
    return {
        "status": result.get("status"),
        "mechanism": result.get("mechanism"),
        "kernel_enforced": bool(result.get("kernel_enforced")),
        "supervision_only": bool(result.get("supervision_only")),
        "peak_ram_bytes": peak_ram,
        "ram_total_bytes": ram_total,
        "peak_ram_percent_total": round(100.0 * peak_ram / ram_total, 4) if ram_total else None,
        "memory_max_bytes": caps.get("memory_max_bytes"),
        "cpu_total_cores": cpu_total,
        "mean_cpu_cores": mean_cores,
        "mean_cpu_percent_capacity": round(100.0 * mean_cores / cpu_total, 4) if cpu_total else None,
        "peak_interval_cpu_cores": peak_cores,
        "peak_interval_cpu_percent_capacity": round(100.0 * peak_cores / cpu_total, 4) if cpu_total else None,
        "cpu_seconds": result.get("cpu_seconds"),
        "wall_seconds": result.get("wall_seconds"),
        "child_exit_code": result.get("exit_code"),
    }


def _promote_staging(staging_out, final_out):
    final_out.mkdir(parents=True, exist_ok=True)
    for item in sorted(Path(staging_out).iterdir()):
        dest = final_out / item.name
        if item.is_dir():
            shutil.rmtree(dest, ignore_errors=True)
        elif dest.exists() or dest.is_symlink():
            dest.unlink()
        shutil.move(str(item), str(dest))


def _run_heavy_enveloped(args, effective_argv, final_out, workspace):
    """Re-execute this CLI inside the RAM/CPU envelope; never returns.

    The child (marked via ``ANAMU_RESOURCE_CAPS_CHILD``) is the process
    that takes the heavy flock and runs the engine, writing to a
    staging directory under the mandated run root.  Only on child
    success are the staged reports promoted to ``final_out``; a cap
    failure exits with its named distinct code, promotes nothing and
    discards the staging directory.
    """
    stamp = time.strftime("%Y%m%dT%H%M%S", time.localtime())
    staging_base = resolve_run_root() / "anamu-resource-staging" / f"{args.command}-{stamp}-{os.getpid()}"
    staging_out = staging_base / "out"
    metrics_dir = staging_base / "metrics"
    staging_out.mkdir(parents=True, exist_ok=False)
    metrics_dir.mkdir(parents=True, exist_ok=True)
    child_argv = [sys.executable, "-m", "anamu_analysis",
                  *_argv_with_out(effective_argv, staging_out)]
    child_env = dict(os.environ)
    child_env[RESOURCE_CAPS_CHILD_ENV] = "1"
    analysis_root = str(Path(__file__).resolve().parents[1])
    existing = child_env.get("PYTHONPATH", "").strip()
    child_env["PYTHONPATH"] = analysis_root + (os.pathsep + existing if existing else "")
    try:
        result = run_bounded(
            child_argv, mode=args.resource_caps_mode,
            ram_fraction=args.resource_ram_fraction,
            cpu_fraction=args.resource_cpu_fraction,
            time_ceiling_seconds=args.resource_time_ceiling_seconds,
            size_ceiling_bytes=args.resource_size_ceiling_bytes,
            heavy=True, label=f"anamu-{args.command}",
            run_dir=metrics_dir, env=child_env)
    except ResourceCapRefused as exc:
        shutil.rmtree(staging_base, ignore_errors=True)
        if workspace is not None:
            workspace.close()
        print(json.dumps({"event": "resource_cap_refused_before_launch",
                          "detail": str(exc), "exit_code": EXIT_REFUSED,
                          "partial_report_promoted": False},
                         ensure_ascii=False), file=sys.stderr, flush=True)
        raise SystemExit(EXIT_REFUSED)
    summary = _peak_summary(result)
    code = _cap_exit_code(result)
    if result.get("status") == "ok" and code == 0:
        _promote_staging(staging_out, Path(final_out))
        metrics_path = result.get("metrics_path")
        if metrics_path and Path(metrics_path).is_file():
            shutil.copyfile(metrics_path, Path(final_out) / "resource-caps.json")
        shutil.rmtree(staging_base, ignore_errors=True)
        print(json.dumps({"event": "resource_capped_run", "partial_report_promoted": True,
                          **summary}, ensure_ascii=False), file=sys.stderr, flush=True)
        if workspace is not None:
            print(json.dumps({"run_workspace": workspace.close()}, ensure_ascii=False))
        raise SystemExit(0)
    print(json.dumps({"event": f"resource_cap_exceeded[{result.get('status')}]"
                                if str(result.get("status", "")).startswith(("cap_", "scope_"))
                                else "heavy_run_failed_under_caps",
                      "exit_code": code, "partial_report_promoted": False, **summary},
                     ensure_ascii=False), file=sys.stderr, flush=True)
    shutil.rmtree(staging_base, ignore_errors=True)
    if workspace is not None:
        workspace.close()
    raise SystemExit(code if code else 1)


def output_directory(value, repo):
    path = Path(value).resolve()
    if path.is_relative_to(repo.resolve()) and not path.is_relative_to(MODULE_ROOT):
        raise ValueError("Write analysis outputs inside analysis/ or outside the source repository")
    path.mkdir(parents=True, exist_ok=True)
    return path


def default_out(label):
    """Default --out under the mandated run root (never analysis/.cache)."""
    return resolve_run_root() / "anamu-runs" / label


def write_json(path, value, *, pretty=False):
    """Write a report dict with the compact codec (default schema /2).

    Compact separators are the default; the /2 envelope interns notes,
    contexts and the generalized repeated lists/objects (r43, first of
    all ``rhythmic_context``) with embedded per-table statistics.
    ``pretty=True`` is an explicit, size-bounded option (refused beyond
    ``compact_report.PRETTY_MAX_BYTES``) reserved to small
    reports/extracts -- see :mod:`anamu_analysis.compact_report`.
    Readers expand transparently via ``compact_report.read_report_value``
    (historical v1/doctoral and compact /1 files are read unchanged).
    """
    write_compact_report(path, value, pretty=pretty)


def _md_cell(value):
    return str(value).replace("|", "\\|").replace("\n", " ")


def traits_markdown(traits_report, v1_report=None):
    """Doctoral markdown rendered from traits only (see traits.render_markdown).

    The historical signature accepted the v1 report; the doctoral renderer
    deliberately ignores it so that no musical fact can enter the document
    except through a trait of the ``DoctoralAnalysisReport``.
    """
    from .traits import render_markdown
    return render_markdown(traits_report)


def main(argv=None):
    parser = argparse.ArgumentParser(description="AnaMu — volet indépendant de connaissances et d'analyse")
    parser.add_argument("--repo", type=Path, default=REPO_ROOT)
    parser.add_argument("--keep", action="store_true",
                        help="Keep this run's outputs under the mandated run root instead of purging them at exit (also $ANAMU_RUN_KEEP=1; kept runs are quota-evicted oldest-first, proof-marked files excluded)")
    commands = parser.add_subparsers(dest="command", required=True)
    inventory = commands.add_parser("inventory", help="Index all course text, reconcile curated concepts and expose coverage")
    inventory.add_argument("--out", type=Path, default=default_out("inventory"))
    inspect = commands.add_parser("inspect", help="Inspect one course and all its source fragments")
    inspect.add_argument("course_id", help="For example berklee:CM-211")
    analyse = commands.add_parser("analyse", help="Produce an evidence-bound first analysis of a MIDI piece")
    analyse.add_argument("midi", type=Path)
    analyse.add_argument("--midi-profile", choices=["unknown", "gm1"], default="unknown")
    analyse.add_argument("--harmonic-intent", type=Path, help="Evaluate explicit scoped harmonic constraints in JSON using existing analysis")
    analyse.add_argument("--spectral-setup", type=Path, help="Explicit conditional spectra and assignments for MIDI voicings")
    analyse.add_argument("--audio-reference", type=Path, help="Reference for explicit paired audio windows")
    analyse.add_argument("--audio-spec", type=Path, help="Explicit JSON audio windows and transitions")
    analyse.add_argument("--performance-setup", type=Path, help="Explicit JSON performer, surface and action constraints")
    analyse.add_argument("--out", type=Path, default=default_out("analysis"))
    analyse.add_argument("--pretty", action="store_true",
                         help="Pretty-print the JSON report (explicit option, refused beyond the codec size bound; default is compact)")
    analyse.add_argument("--profile-detectors", action="store_true",
                         help="Maintenir l'instrumentation r43 des timings par détecteur dans le rapport v1 (detector_profile ; mesure seule, aucun finding modifié — les empreintes pré-scan l'excluent)")
    piece = commands.add_parser("analyse-piece", help="Produce doctoral trait reports (JSON traits + markdown) for one MIDI piece, with optional score/audio/context")
    piece.add_argument("midi", type=Path, help="MIDI piece to analyse")
    piece.add_argument("--score", type=Path, help="Optional MusicXML score (restricted linear MusicXML is interpreted; other formats are recorded as not interpreted)")
    piece.add_argument("--audio", type=Path, help="Optional decoded PCM audio (signal observations; format errors stop with an explicit error)")
    piece.add_argument("--context", type=Path, help="Optional context file (recorded as provided but not interpreted)")
    piece.add_argument("--midi-profile", "--profile", dest="midi_profile", choices=["unknown", "gm1"], default="unknown",
                       help="Declared MIDI profile (unknown unless gm1 is explicitly declared)")
    piece.add_argument("--format", choices=["json", "md", "both", "lecture"], default=None,
                       help="Report files: lecture (default: localized musical JSON + French reading), or complete trait reports as json, md, both")
    piece.add_argument('--complete-analysis', action='store_true',
                       help='Run every detector even for lecture output. Complete traits, explicit expansions and additional modalities already request this automatically.')
    piece.add_argument("--evidence", choices=["traits", "full"], default="traits",
                       help="Evidence level of the traits report: 'traits' (default, light traits only, <=25 Mio targeted, no full relations/continuations/rhythmic_context) or 'full' (explicit full evidence, identical to the historical expanded reading)")
    piece.add_argument("--expand-trait", action="append", default=[], metavar="TRAIT_ID",
                       help="Targeted lazy expansion of this trait identifier (repeatable); also implies materializing only the listed traits' evidence in the written report")
    piece.add_argument("--expand-detector", help="Targeted lazy expansion of every trait of this detector")
    piece.add_argument("--expand-kind", help="Targeted lazy expansion of every trait of this kind")
    piece.add_argument("--pretty", action="store_true",
                       help="Pretty-print the JSON report (explicit option, refused beyond the codec size bound; default is compact)")
    piece.add_argument("--profile-detectors", action="store_true",
                       help="Maintenir l'instrumentation r43 des timings par détecteur dans le run (detector_profile sur le rapport v1 source ; mesure seule, aucun finding modifié — exclue des empreintes pré-scan)")
    piece.add_argument("--out", type=Path, default=default_out("analyse-piece"))
    for command_parser in (analyse, piece):
        command_parser.add_argument('--profile-detector-sizes', action='store_true',
            help='Also measure canonical observation byte sizes (expensive); implies --profile-detectors. Without this flag profiling records timings and counts only.')
    _add_heavy_run_options(analyse)
    _add_heavy_run_options(piece)
    for modality in ["audio", "score", "lyrics", "context"]:
        analyse.add_argument("--" + modality, type=Path, help="Interpret restricted MusicXML for --score or decoded PCM for --audio; otherwise record input")
    posttonal = commands.add_parser("posttonal-study", help="Compare encoded chromatic layers and optional declared mobile clocks")
    posttonal.add_argument("source", type=Path)
    posttonal.add_argument("--format", choices=["midi","musicxml"], required=True)
    posttonal.add_argument("--midi-profile", choices=["gm1"], default="gm1")
    posttonal.add_argument("--mobile-spec", type=Path)
    posttonal.add_argument("--out", type=Path, default=default_out("posttonal-study"))
    intent = commands.add_parser("counterpoint-compare", help="Compare existing declared contrapuntal realizations without generating music")
    intent.add_argument("spec", type=Path)
    intent.add_argument("--out", type=Path, default=default_out("counterpoint-compare"))
    counterpoint = commands.add_parser("score-counterpoint", help="Analyse written counterpoint and suspension trajectories without a selected theme")
    counterpoint.add_argument("score", type=Path)
    counterpoint.add_argument("--out", type=Path, default=default_out("score-counterpoint"))
    score = commands.add_parser("score-entries", help="Compare explicitly selected notated entries in a restricted kern score")
    score.add_argument("score", type=Path)
    score.add_argument("--reference-spine", required=True, help="Explicit spine identifier, e.g. spine:3")
    score.add_argument("--reference-attacks", type=int, required=True)
    score.add_argument("--reference-start-attack", type=int, default=0, help="Zero-based attack offset in selected spine")
    score.add_argument("--min-attacks", type=int, default=3)
    score.add_argument("--endpoint-variants", action="store_true", help="Allow bounded, non-combined head ornaments or a final octave shift")
    score.add_argument("--thematic-variants", action="store_true", help="Compare diatonic inversions, long prefixes and one internal interval rewrite separately")
    score.add_argument("--grouped-attacks", action="store_true", help="Allow matching a uniquely selected member of a simultaneous written attack")
    score.add_argument("--response-reference", action="append", default=[], metavar="SPINE@ATTACK", help="Additional explicit template of the same length; zero-based written attack position")
    score.add_argument("--out", type=Path, default=default_out("score-entries"))
    motifs = commands.add_parser("score-motifs", help="Discover recurrent written motif families without a reference")
    motifs.add_argument("score", type=Path)
    motifs.add_argument("--min-attacks", type=int, default=4)
    motifs.add_argument("--max-attacks", type=int, default=32)
    motifs.add_argument("--out", type=Path, default=default_out("score-motifs"))
    collections = commands.add_parser("score-collections", help="Compare attack and written-duration collection regions from DCML TSV")
    collections.add_argument("notes", type=Path)
    collections.add_argument("measures", type=Path)
    collections.add_argument("--max-outside", default="1/8", help="Per-measure maximum foreign weight, as a fraction")
    collections.add_argument("--support-range", action="append", default=[], metavar="FIRST:LAST", help="Additional inclusive DCML measure-count range for support profiles")
    collections.add_argument("--out", type=Path, default=default_out("score-collections"))
    percussion = commands.add_parser("percussion-study", help="Read attack, allocation, gate and controller contrasts; optional declared setup")
    percussion.add_argument("midi", type=Path)
    percussion.add_argument("--midi-profile", choices=["gm1"], required=True)
    percussion.add_argument("--block-measures", type=int, default=4)
    percussion.add_argument("--setup", type=Path)
    percussion.add_argument("--out", type=Path, default=default_out("percussion-study"))
    navigation = commands.add_parser("score-navigation", help="Read declared score navigation and distinct occurrences")
    navigation.add_argument("source",type=Path)
    navigation.add_argument("--format",choices=["musicxml","lily-global"],required=True)
    navigation.add_argument("--midi",type=Path)
    navigation.add_argument("--out",type=Path,default=default_out("score-navigation"))
    navproj = commands.add_parser("navigation-projection", help="Audit exact repeat re-encoding of existing score")
    navproj.add_argument("source",type=Path)
    navproj.add_argument("midi",type=Path)
    navproj.add_argument("--start",type=int,required=True)
    navproj.add_argument("--length",type=int,required=True)
    navproj.add_argument("--mode",choices=["repeat","endings","ds-coda"],required=True)
    navproj.add_argument("--out",type=Path,default=default_out("navigation-projection"))
    ornament = commands.add_parser("written-ornament-study",help="Read selected actual ornament-bearing source passages")
    ornament.add_argument("source",type=Path)
    ornament.add_argument("--lines",required=True)
    ornament.add_argument("--relative")
    ornament.add_argument("--initial-duration",type=int,default=4)
    ornament.add_argument("--german",action="store_true")
    ornament.add_argument("--midi",type=Path)
    ornament.add_argument("--track",type=int)
    ornament.add_argument("--out",type=Path,default=default_out("written-ornament-study"))
    notation = commands.add_parser("score-notation", help="Read linear MusicXML spelling, written lines and percussion; optionally compare MIDI")
    notation.add_argument("score", type=Path)
    notation.add_argument("--midi", type=Path)
    notation.add_argument("--microtonal", action="store_true", help="Read exact fractional written pitches without 12-TET harmonic inference")
    notation.add_argument("--pitch-bend-projection", action="store_true", help="Audit a compensated MIDI key/bend representation of existing notes")
    notation.add_argument("--fractional-notation-projection", action="store_true", help="Re-encode an existing score with fractional written and compensating concert pitches")
    notation.add_argument("--independent-grids", action="store_true", help="Read part/staff-local written grids without assuming shared bar numbers")
    notation.add_argument("--grid-projection", choices=["staff","part","unmeasured"], help="Audit a grid-only re-encoding of an existing score")
    notation.add_argument("--timed-attribute-projection", action="store_true", help="Audit a temporary timed-grid re-encoding of a suitable existing percussion score")
    notation.add_argument("--midi-profile", choices=["gm1"])
    notation.add_argument("--attack-tolerance", default="1/16", help="Conditional symmetric attack window in quarter notes (fraction)")
    notation.add_argument("--attack-offset", default="0", help="Declared constant MIDI minus score shift in quarter notes")
    notation.add_argument("--offset-radius", default="1/2", help="Radius of candidate exact shifts in quarter notes")
    notation.add_argument("--alignment-anchor", action="append", metavar="SCORE:MIDI", help="Declared quarter-coordinate anchor; at least two, ordered")
    notation.add_argument("--discover-reference", help="Reference quarter boundaries separated by colons")
    notation.add_argument("--discover-target", help="Target search quarter start:end")
    notation.add_argument("--auto-segments", action="store_true", help="Infer interior cuts from reference attacks")
    notation.add_argument("--out", type=Path, default=default_out("score-notation"))
    compare = commands.add_parser("midi-correspondence", help="Compare two declared MIDI windows with the shared attack clock map")
    compare.add_argument("reference", type=Path)
    compare.add_argument("target", type=Path)
    compare.add_argument("--midi-profile", choices=["gm1"], required=True)
    compare.add_argument("--alignment-anchor", action="append", metavar="REFERENCE:TARGET")
    compare.add_argument("--discover-reference", help="Reference quarter boundaries separated by colons")
    compare.add_argument("--discover-target", help="Target search quarter start:end")
    compare.add_argument("--clock-axis", choices=["quarters","seconds"], default="quarters")
    compare.add_argument("--attack-tolerance", default="1/16")
    compare.add_argument("--auto-segments", action="store_true", help="Infer interior cuts from reference attacks")
    compare.add_argument("--out", type=Path, default=default_out("midi-correspondence"))
    transp = commands.add_parser("transposition-study", help="Compare selected literal LilyPond prefixes to a selected MIDI track")
    transp.add_argument("declaration", type=Path)
    transp.add_argument("source", type=Path)
    transp.add_argument("midi", type=Path)
    transp.add_argument("--voice-prefix", action="append", required=True, metavar="VARIABLE:COUNT")
    transp.add_argument("--chromatic-only",action="store_true",help="Controlled information-loss projection; do not claim source omitted spelling")
    transp.add_argument("--instrument-key",default=None,help="Caller-declared documented register key (c05-ranges); never inferred from label, track or MIDI program")
    transp.add_argument("--track", type=int, required=True)
    transp.add_argument("--out", type=Path, default=default_out("transposition-study"))
    projection = commands.add_parser("transposition-projection", help="Audit MusicXML re-encoding of existing musical source prefixes")
    projection.add_argument("spec",type=Path)
    projection.add_argument("--out",type=Path,default=default_out("transposition-projection"))
    audio = commands.add_parser("audio-study", help="Measure decoded signal, explicit windows, spectral peaks and envelope transitions")
    audio.add_argument("audio", type=Path)
    audio.add_argument("--spec", type=Path)
    audio.add_argument("--reference", type=Path)
    audio.add_argument("--midi", type=Path)
    audio.add_argument("--midi-profile", choices=["unknown","gm1"], default="unknown")
    audio.add_argument("--out", type=Path, default=default_out("audio-study"))
    spectral = commands.add_parser("spectral-study", help="Evaluate explicitly supplied frequency/amplitude data and conditional transpositions")
    spectral.add_argument("spec", type=Path)
    spectral.add_argument("--out", type=Path, default=default_out("spectral-study"))
    voicing = commands.add_parser("spectral-voicing", help="Evaluate written MIDI key-down intervals with explicit conditional spectra")
    voicing.add_argument("midi", type=Path)
    voicing.add_argument("--midi-profile", choices=["gm1"], required=True)
    voicing.add_argument("--setup", type=Path, required=True)
    voicing.add_argument("--out", type=Path, default=default_out("spectral-voicing"))
    jazz_grid = commands.add_parser("jazz-grid-study", help="Run the annotated-grid adapter and idiom kernel on one local simplified grid file; publish candidates and rejections, never download")
    jazz_grid.add_argument("grid", type=Path, help="Local JSON file: one grid entry object or a list of entries {meter:{numerator,denominator},chords,measures,beats}")
    jazz_grid.add_argument("--source-label", help="Declared source of the local grid file (required unless every entry declares an identical source)")
    jazz_grid.add_argument("--out", type=Path, default=default_out("jazz-grid-study"))
    expand_cmd = commands.add_parser("expand-traits", help="Out-of-session targeted lazy expansion of a traits report (r43): re-read the MIDI source once, then resolve the stored expansion references")
    expand_cmd.add_argument("report", type=Path, help="Traits report JSON (light /2 or historical /1)")
    expand_cmd.add_argument("--midi", type=Path, required=True, help="Source MIDI to re-read once")
    expand_cmd.add_argument("--midi-profile", choices=["unknown", "gm1"], default="unknown")
    expand_cmd.add_argument("--evidence", choices=["traits", "full"], default="full",
                            help="Output evidence level (default full, explicit); 'traits' keeps the light report")
    expand_cmd.add_argument("--expand-trait", action="append", default=[], metavar="TRAIT_ID",
                            help="Targeted expansion of this trait identifier (repeatable)")
    expand_cmd.add_argument("--expand-detector", help="Targeted expansion of every trait of this detector")
    expand_cmd.add_argument("--expand-kind", help="Targeted expansion of every trait of this kind")
    expand_cmd.add_argument("--out", type=Path, default=default_out("expand-traits"))
    compose = commands.add_parser("compose", help="Generation musicale guidee (chantier 41) : Intent -> traits -> plan -> symbolique -> son -> revision humaine en attente")
    from anamu.composition_product import _add_compose_arguments
    _add_compose_arguments(compose)
    args = parser.parse_args(argv)
    if args.command == 'analyse-piece' and args.format is None:
        args.format = ('both' if args.evidence == 'full' or args.expand_trait or
                       args.expand_detector or args.expand_kind or args.score or
                       args.audio or args.context else 'lecture')
    # Heavy full-piece runs never start in this process: the parent CLI
    # re-executes itself inside the RAM/CPU envelope (resource_caps)
    # around the marked child, which takes the heavy flock, runs the
    # engine and writes only to a staging directory promoted here on
    # success.  Classification is by route nature first (complete
    # piece), so no input-size threshold can exempt such a run; only an
    # explicitly declared small light piece stays in-process, unlocked
    # and unenveloped, and only while it remains below the light size.
    _effective_argv = list(sys.argv[1:] if argv is None else argv)
    if getattr(args, "command", None) in ("analyse", "analyse-piece") \
            and os.environ.get(RESOURCE_CAPS_CHILD_ENV) != "1":
        _by_nature = is_heavy_by_nature(args.command) and not args.explicit_light_piece
        _estimate = estimate_run(_heavy_inputs(args), args.heavy_light_max_bytes,
                                 args.heavy_expansion_factor, heavy_by_nature=_by_nature)
        if _estimate["is_heavy"]:
            # Plafonds temps/taille opposables (chantier 43) : tout
            # relevage au-delà de 60 s / 25 Mio pour ce run lourd est
            # refusé avant lancement (avant enveloppe, staging ou
            # verrou) ; l'abaissement en test reste autorisé.
            try:
                validate_budget_ceilings(
                    time_ceiling_seconds=args.resource_time_ceiling_seconds,
                    size_ceiling_bytes=args.resource_size_ceiling_bytes,
                    heavy=True)
            except ResourceCapRefused as exc:
                print(json.dumps({"event": "budget_ceiling_loosening_refused",
                                  "detail": str(exc), "exit_code": EXIT_REFUSED,
                                  "partial_report_promoted": False},
                                 ensure_ascii=False), file=sys.stderr, flush=True)
                raise SystemExit(EXIT_REFUSED)
            _label = "analysis" if args.command == "analyse" else "analyse-piece"
            _is_default = Path(args.out).resolve() == default_out(_label).resolve()
            _ws_obj = None
            try:
                if _is_default:
                    _ws_obj = RunWorkspace(label=args.command, root=resolve_run_root(), keep=args.keep)
                    _final_out = _ws_obj.create()
                else:
                    _final_out = output_directory(args.out, args.repo)
            except (ValueError, OSError) as exc:
                if _ws_obj is not None:
                    _ws_obj.close()
                parser.exit(2, "Analysis stopped: " + str(exc) + "\n")
            _run_heavy_enveloped(args, _effective_argv, _final_out, _ws_obj)
    # Run-workspace lifecycle: ONLY the built-in default --out (never supplied
    # by the caller) is redirected into a dated workspace purged at exit
    # unless --keep/$ANAMU_RUN_KEEP/proof marking.  A caller-supplied --out is
    # used exactly as given and never purged -- including when it happens to
    # live under the mandated root (validation scripts manage their own
    # run_tempdir lifecycle there and must read the report back).
    _ws_root = resolve_run_root()
    _default_labels = {
        "inventory": "inventory", "analyse": "analysis",
        "analyse-piece": "analyse-piece", "expand-traits": "expand-traits",
        "posttonal-study": "posttonal-study",
        "counterpoint-compare": "counterpoint-compare",
        "score-counterpoint": "score-counterpoint", "score-entries": "score-entries",
        "score-motifs": "score-motifs", "score-collections": "score-collections",
        "percussion-study": "percussion-study", "score-navigation": "score-navigation",
        "navigation-projection": "navigation-projection",
        "written-ornament-study": "written-ornament-study",
        "score-notation": "score-notation", "midi-correspondence": "midi-correspondence",
        "transposition-study": "transposition-study",
        "transposition-projection": "transposition-projection",
        "audio-study": "audio-study", "spectral-study": "spectral-study",
        "spectral-voicing": "spectral-voicing", "jazz-grid-study": "jazz-grid-study",
    }
    _label = _default_labels.get(getattr(args, "command", None) or "")
    _is_default_out = bool(_label) and Path(args.out).resolve() == default_out(_label).resolve()
    _ws = None
    _ws_path = None
    if _is_default_out:
        _ws = RunWorkspace(label=args.command or "run", root=_ws_root, keep=args.keep)
        _ws_path = _ws.create()
        args.out = _ws_path
    try:
        if args.command == "inventory":
            knowledge = compile_knowledge(args.repo)
            out = output_directory(args.out, args.repo)
            write_json(out / "coverage.json", {"schema_version": 1,
                "source_fingerprint": knowledge["source_fingerprint"], "coverage": knowledge["coverage"],
                "institutions": dict(Counter(c["institution"] for c in knowledge["courses"])),
                "choice_families": knowledge["choice_families"],
                "multiple_documents_per_course": {k: v for k, v in knowledge["course_identity_groups"].items() if len(v) > 1},
                "contract": knowledge["indexing_contract"]})
            write_coverage(knowledge, out / "courses.csv")
            data = json.dumps(knowledge, ensure_ascii=False, separators=(",", ":")).encode()
            (out / "knowledge.json.gz").write_bytes(gzip.compress(data, mtime=0))
            print(json.dumps(knowledge["coverage"], ensure_ascii=False, indent=2))
        elif args.command == "inspect":
            knowledge = compile_knowledge(args.repo)
            courses = [c for c in knowledge["courses"] if c["course_id"] == args.course_id or c["id"] == args.course_id]
            if not courses:
                raise ValueError("Unknown individual course: " + args.course_id)
            course = courses[0]
            register = next(s["data"] for s in knowledge["structured_sources"]
                            if s["path"] == "docs/data/course-material-progress.json")
            record = register["courses"].get(course["institution"], {}).get(course["code"])
            paths = {c["path"] for c in courses}
            concepts = {id for c in courses for id in c["concept_ids"]}
            print(json.dumps({"course_documents": courses, "fragments": [f for f in knowledge["fragments"] if f["document_path"] in paths],
                "source_register_record": record,
                "concepts": [c for c in knowledge["concepts"] if c["id"] in concepts]}, ensure_ascii=False, indent=2))
        elif args.command == "percussion-study":
            from .midi_io import read_midi
            from .percussion_relations import percussion_observations, action_constraints, gate_evidence_available
            from .knowledge import sha256
            features = read_midi(args.midi,args.midi_profile)
            observations = list(percussion_observations(features,args.block_measures))
            constraints = None
            setup_sha256 = None
            if args.setup:
                raw = args.setup.read_bytes()
                setup_sha256 = sha256(raw)
                constraints = action_constraints(features['notes'],json.loads(raw),gate_evidence_available(features))
            report = {"features":features,"block_measures":args.block_measures,"observations":observations,
                "setup_sha256":setup_sha256,"constraints":constraints}
            out = output_directory(args.out,args.repo)
            write_json(out / "report.json",report)
            print(json.dumps({"note_attacks":len(features['notes']),
                "observations":dict(Counter(r['kind'] for r in observations)),
                "constraint_observations":dict(Counter(r['kind'] for r in constraints['observations'])) if constraints else {}},indent=2))
        elif args.command == "spectral-voicing":
            from .midi_io import read_midi
            from .spectral_voicing import analyze_spectral_voicing
            from .knowledge import sha256
            raw=args.setup.read_bytes()
            report=analyze_spectral_voicing(read_midi(args.midi,args.midi_profile),json.loads(raw))
            report["setup_sha256"]=sha256(raw)
            out=output_directory(args.out,args.repo)
            write_json(out / "report.json",report)
            print(json.dumps({"selected_attacks":report["selected_attacks"],
                "scenarios":[{"id":s["id"],"summaries":s["summaries"]} for s in report["scenarios"]]},indent=2))
        elif args.command == "spectral-study":
            from .spectral_pitch import analyze_spectral_data
            from .knowledge import sha256
            raw=args.spec.read_bytes()
            report=analyze_spectral_data(json.loads(raw))
            report["spec_sha256"]=sha256(raw)
            out=output_directory(args.out,args.repo)
            write_json(out / "report.json",report)
            print(json.dumps({"components":len(report["partial_data"]),
                "within_weighted_sum":report["interactions"]["within_first"]["weighted_sum"],
                "sampled_minima":report.get("interval_scan",{}).get("interior_grid_minima",[])},indent=2))
        elif args.command == "audio-study":
            from .audio_relations import analyze_audio
            from .knowledge import sha256
            raw = args.spec.read_bytes() if args.spec else None
            from .midi_io import read_midi
            features = read_midi(args.midi,args.midi_profile) if args.midi else None
            report = analyze_audio(args.audio,json.loads(raw) if raw is not None else None,args.reference,features)
            report["spec_sha256"] = sha256(raw) if raw is not None else None
            out = output_directory(args.out,args.repo)
            write_json(out / "report.json",report)
            print(json.dumps({"audio":report["audio"],"overall_level":report["overall_level"],
                "window_count":len(report["windows"]),"transition_count":len(report["transitions"]),
                "comparison_count":len(report["comparisons"]),"paired_window_count":len(report["paired_windows"]),
                "midi_clock_status":report["midi_clock_projection"]["status"] if report["midi_clock_projection"] else None},indent=2))
        elif args.command == "transposition-projection":
            from .transposition_projection import audit_projection
            out=output_directory(args.out,args.repo)
            report=audit_projection(args.spec,args.repo,out)
            write_json(out / "report.json",report)
            print(json.dumps(report["summary"],indent=2))
        elif args.command == "transposition-study":
            from .lilypond_pitch_prefix import analyze_transposition_prefix
            voices=[(v.rsplit(":",1)[0],int(v.rsplit(":",1)[1])) for v in args.voice_prefix]
            report=analyze_transposition_prefix(args.declaration,args.source,voices,args.midi,args.track,chromatic_only=args.chromatic_only,instrument_key=args.instrument_key)
            out=output_directory(args.out,args.repo)
            write_json(out / "report.json",report)
            print(json.dumps(report["summary"],indent=2))
        elif args.command == "navigation-projection":
            from .navigation_projection import audit_repeat_projection
            out=output_directory(args.out,args.repo)
            report=audit_repeat_projection(args.source,args.midi,args.start,args.length,args.mode,out)
            write_json(out / "report.json",report)
            print(json.dumps(report["projection_summary"],indent=2))
        elif args.command == "score-navigation":
            from .score_navigation import read_xml_navigation,read_lily_global,midi_navigation_evidence
            report=(read_xml_navigation if args.format=="musicxml" else read_lily_global)(args.source)
            if args.midi:report=midi_navigation_evidence(report,args.midi)
            out=output_directory(args.out,args.repo)
            write_json(out / "report.json",report)
            print(json.dumps({k:report[k] for k in ("written_duration_quarters","playback_duration_quarters","repeat_regions","da_capo","fine")},indent=2))
        elif args.command == "written-ornament-study":
            from .ornament_projection import audit_written_ornaments
            lo,hi=map(int,args.lines.split(":"))
            out=output_directory(args.out,args.repo)
            report=audit_written_ornaments(args.source,lo,hi,args.relative,args.initial_duration,args.german,out,args.midi,args.track)
            write_json(out / "report.json",report)
            print(json.dumps(report["summary"],indent=2))
        elif args.command == "score-notation" and (args.microtonal or args.fractional_notation_projection or args.pitch_bend_projection):
            from .microtonal_score import analyze_microtonal_score
            from .midi_io import read_midi
            if args.midi and args.midi_profile != "gm1":
                raise ValueError("Explicit --midi-profile gm1 required with --midi")
            if args.grid_projection or args.timed_attribute_projection or args.alignment_anchor or args.discover_reference or args.discover_target or args.auto_segments:
                raise ValueError("Use a separate route for grid/clock projections")
            out=output_directory(args.out,args.repo)
            features=read_midi(args.midi,"gm1") if args.midi else None
            report=analyze_microtonal_score(args.score,out,features,args.fractional_notation_projection)
            if args.pitch_bend_projection:
                if features is None:raise ValueError("MIDI input required for bend projection")
                from .midi_pitch_bends import audit_bend_projection
                report["midi_bend_projection"]=audit_bend_projection(args.midi,out,features)
            write_json(out / "report.json",report)
            print(json.dumps(report["summary"],indent=2))
        elif args.command == "score-notation" and (args.independent_grids or args.grid_projection):
            from .independent_grids import analyze_independent_grids
            from .midi_io import read_midi
            if args.midi and args.midi_profile != "gm1":
                raise ValueError("Explicit --midi-profile gm1 required with --midi")
            if args.timed_attribute_projection or args.alignment_anchor or args.discover_reference or args.discover_target or args.auto_segments:
                raise ValueError("Use the dedicated shared-grid route for these options")
            out=output_directory(args.out,args.repo)
            report=analyze_independent_grids(args.score,out,args.grid_projection,read_midi(args.midi,"gm1") if args.midi else None)
            write_json(out / "report.json",report)
            print(json.dumps(report["summary"],indent=2))
        elif args.command == "score-notation":
            from .notation_relations import analyze_score_notation
            from .midi_io import read_midi
            if args.midi and args.midi_profile != "gm1":
                raise ValueError("Explicit --midi-profile gm1 required with --midi")
            from .anchored_correspondence import parse_anchors
            if (args.alignment_anchor or args.discover_reference or args.discover_target) and not args.midi:
                raise ValueError("Alignment anchors require MIDI")
            if bool(args.discover_reference)!=bool(args.discover_target):
                raise ValueError("Both discovery windows required")
            if args.auto_segments and not args.discover_reference:
                raise ValueError("Automatic segmentation requires discovery windows")
            discovery=(args.discover_reference.split(":"),args.discover_target.split(":"),args.auto_segments) if args.discover_reference else None
            report = analyze_score_notation(args.score, read_midi(args.midi,"gm1") if args.midi else None,
                tolerance=args.attack_tolerance, offset=args.attack_offset, offset_radius=args.offset_radius,
                anchors=parse_anchors(args.alignment_anchor) if args.alignment_anchor else None,discovery=discovery)
            out = output_directory(args.out,args.repo)
            if args.timed_attribute_projection:
                from .attribute_projection import audit_timed_attributes
                report["attribute_projection"] = audit_timed_attributes(args.score, report,
                    read_midi(args.midi,"gm1") if args.midi else None, out)
            write_json(out / "report.json",report)
            print(json.dumps({"written_attacks":sum(n["attack"] for n in report["score"]["notes"]),
                "measures":len(report["score"]["measures"]),"pitched_frames":len(report["pitched_frames"]),
                "enharmonic_groups":len(report["enharmonic_groups"]),"spelling_contexts":len(report["spelling_contexts"]),
                "percussion_layouts":len(report["percussion_layouts"]),
                "matched_midi_attacks":report["midi_alignment"]["matched_attack_events"] if report["midi_alignment"] else None},indent=2))
        elif args.command == "midi-correspondence":
            from .midi_io import read_midi
            from .anchored_correspondence import compare_midi_windows, parse_anchors
            reference,target=read_midi(args.reference,args.midi_profile),read_midi(args.target,args.midi_profile)
            if bool(args.discover_reference)!=bool(args.discover_target) or bool(args.alignment_anchor)==bool(args.discover_reference):
                raise ValueError("Choose declared anchors or both discovery windows")
            if args.auto_segments and not args.discover_reference:
                raise ValueError("Automatic segmentation requires discovery windows")
            if args.discover_reference:
                from .clock_discovery import discover_midi_maps
                report={"discovery":discover_midi_maps(reference,target,args.discover_reference.split(":"),args.discover_target.split(":"),args.attack_tolerance,args.clock_axis,auto_segments=args.auto_segments)}
                summary={k:report["discovery"].get(k) for k in ("status","best_rank","best_path_count")}
            else:
                if args.clock_axis!="quarters":raise ValueError("Declared anchor mode uses quarters")
                report=compare_midi_windows(reference,target,parse_anchors(args.alignment_anchor),args.attack_tolerance)
                summary=report["alignment"]["by_kind"]
            out = output_directory(args.out,args.repo)
            write_json(out / "report.json",report)
            print(json.dumps(summary,indent=2))
        elif args.command == "score-collections":
            from .dcml_collections import analyze_dcml_collections
            ranges = []
            for value in args.support_range:
                first,last = map(int,value.split(":"))
                ranges.append((first,last))
            report = analyze_dcml_collections(args.notes, args.measures, args.max_outside, ranges)
            out = output_directory(args.out, args.repo)
            write_json(out / "report.json", report)
            print(json.dumps({"note_rows": report["note_rows"], "ordinary_attacks": report["ordinary_attacks"],
                "measures": len(report["windows"]), "support_profiles": len(report["pitch_support"]),
                "region_counts": {basis: {t: len(r) for t,r in cases.items()}
                    for basis,cases in report["regions"].items()}}, ensure_ascii=False, indent=2))
        elif args.command == "score-motifs":
            from .score_motifs import analyse_score_motifs
            report = analyse_score_motifs(args.score, args.min_attacks, args.max_attacks)
            out = output_directory(args.out, args.repo)
            write_json(out / "report.json", report)
            print(json.dumps(report["summary"], ensure_ascii=False, indent=2))
        elif args.command == "posttonal-study":
            from .posttonal_counterpoint import midi_posttonal,musicxml_posttonal
            from .knowledge import sha256
            if args.format == "midi":
                from .midi_io import read_midi
                features=read_midi(args.source,args.midi_profile)
                spec=json.loads(args.mobile_spec.read_text()) if args.mobile_spec else None
                report=midi_posttonal(features,spec)
            else:
                from .musicxml_io import read_musicxml
                if args.mobile_spec:raise ValueError("Mobile clock comparison requires a MIDI realization")
                score=read_musicxml(args.source)
                report=musicxml_posttonal(score)
                report["source_measure_count"]=len(score["measures"])
                report["source_pitched_attack_count"]=sum(n["kind"]=="pitched" and n["attack"] for n in score["notes"])
            report["source_sha256"]=sha256(args.source.read_bytes())
            out=output_directory(args.out,args.repo)
            write_json(out / "report.json",report)
            print(json.dumps({"status":report["status"],"summary":report.get("summary"),
                              "micropolyphony_verdict":report.get("micropolyphony_verdict")},indent=2))
        elif args.command == "counterpoint-compare":
            from .counterpoint_intent import compare_realizations_under_intent
            report = compare_realizations_under_intent(json.loads(args.spec.read_text(encoding="utf-8")),args.spec.resolve().parent)
            out = output_directory(args.out,args.repo)
            write_json(out / "report.json",report)
            print(json.dumps(report["summary"],ensure_ascii=False,indent=2))
        elif args.command == "score-counterpoint":
            from .score_counterpoint_report import analyse_counterpoint_score
            report = analyse_counterpoint_score(args.score)
            out = output_directory(args.out, args.repo)
            write_json(out / "report.json", report)
            print(json.dumps(report["summary"], ensure_ascii=False, indent=2))
        elif args.command == "score-entries":
            from .score_entries import analyse_score_entries
            report = analyse_score_entries(args.score, args.reference_spine, args.reference_attacks,
                                           args.reference_start_attack, args.min_attacks, args.grouped_attacks,
                                           args.response_reference, args.endpoint_variants, args.thematic_variants)
            out = output_directory(args.out, args.repo)
            write_json(out / "report.json", report)
            print(json.dumps(report["summary"], ensure_ascii=False, indent=2))
        elif args.command == "jazz-grid-study":
            from .jazz_grid_io import (MAX_GRID_CHORDS, MAX_GRID_DOCUMENT_BYTES,
                                       MAX_GRID_ENTRIES, declared_grid_source,
                                       jazz_grid_entries, jht_grid)
            from .jazz_idioms import jazz_idiom_context, summarize_jazz_idioms
            from .knowledge import sha256
            raw = args.grid.read_bytes()
            if len(raw) > MAX_GRID_DOCUMENT_BYTES:
                raise ValueError("jazz_grid_document_too_large: " + str(len(raw)) + " bytes")
            try:
                document = json.loads(raw.decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                raise ValueError("invalid_json_grid " + args.grid.name + ": " + str(exc)) from exc
            entries = jazz_grid_entries(document)
            declared = declared_grid_source(entries, args.source_label)
            entry_reports = []
            rejected = []
            aggregate = Counter()
            declaration_count = 0
            unsupported_count = 0
            for index, entry in enumerate(entries):
                title = entry.get("title") if isinstance(entry.get("title"), str) else None
                try:
                    score, symbols = jht_grid(entry)
                except (KeyError, TypeError, ValueError) as exc:
                    reason = {"index": index, "title": title, "reason": str(exc)}
                    rejected.append(reason)
                    entry_reports.append(dict(reason, status="rejected"))
                    continue
                rows = jazz_idiom_context(score, symbols, source="declared_annotated_grid")
                summary = summarize_jazz_idioms(rows)
                unsupported = [{"direction_index": s["direction_index"],
                                "source_symbol": s["declaration"].get("source_symbol")}
                               for s in symbols
                               if s["declaration"]["status"] != "interpreted_declared_symbol"]
                declaration_count += len(symbols)
                unsupported_count += len(unsupported)
                aggregate.update(summary["kind_counts"])
                entry_reports.append({"index": index, "title": title, "status": "accepted",
                                      "declaration_count": len(symbols),
                                      "unsupported_symbols": unsupported,
                                      "summary": summary, "candidates": rows})
            if all(r["status"] != "accepted" for r in entry_reports):
                raise ValueError("jazz_grid_rejected: " + "; ".join(
                    "entry " + str(r["index"]) + ": " + r["reason"] for r in rejected))
            accepted = sum(1 for r in entry_reports if r["status"] == "accepted")
            report = {"schema_version": 1, "command": "jazz-grid-study",
                      "source": {"declared": declared, "sha256": sha256(raw),
                                 "file_name": args.grid.name},
                      "format": ("local JSON document, one grid entry object or a list of "
                                 "entries; each entry carries meter {numerator, denominator}, "
                                 "chords, measures and beats (1-indexed denominator units) "
                                 "in the simplified grammar decoded by jazz_grid_io.jht_grid"),
                      "bounds": {"max_file_bytes": MAX_GRID_DOCUMENT_BYTES,
                                 "max_entries": MAX_GRID_ENTRIES,
                                 "max_chords_per_entry": MAX_GRID_CHORDS},
                      "entry_count": len(entries), "accepted_count": accepted,
                      "rejected_count": len(rejected),
                      "declaration_count": declaration_count,
                      "unsupported_symbol_count": unsupported_count,
                      "aggregate_kind_counts": dict(aggregate),
                      "rejected": rejected, "entries": entry_reports,
                      "limits": ["local file only: no download and no third-party corpus embedded or redistributed",
                                 "a structurally invalid document, an undeclared source or a fully rejected document stops with an explicit error",
                                 "in a list, entries rejected by the adapter are published in rejected/entries with their jht_grid reason",
                                 "unsupported symbols (e.g. a lone '^') interrupt idiom paths; they are never silently converted",
                                 "candidates are conditional declared-symbol readings; no genre, chorus or function verdict"]}
            out = output_directory(args.out, args.repo)
            write_json(out / "report.json", report)
            print(json.dumps({"declared_source": declared, "source_sha256": sha256(raw),
                              "entries": len(entries), "accepted": accepted,
                              "rejected": rejected, "declaration_count": declaration_count,
                              "unsupported_symbol_count": unsupported_count,
                              "kind_counts": dict(aggregate)}, ensure_ascii=False, indent=2))
        elif args.command == "expand-traits":
            from .traits import read_report, expand_report, to_json_value as _tjv
            from .midi_io import read_midi as _read_midi
            from .detectors import run_detectors as _run_detectors
            from .scan import ExpansionCache as _ECache
            if not args.report.exists():
                raise ValueError(f"input_missing[report]: {args.report}")
            if not args.midi.exists():
                raise ValueError(f"input_missing[midi]: {args.midi}")
            source = read_report(args.report)
            features = _read_midi(args.midi, args.midi_profile)
            cache = _ECache()
            try:
                observations, _execution = _run_detectors(features)
                cache.put("__pass__", observations)
                selectors = {}
                if args.expand_trait:
                    selectors["trait_ids"] = args.expand_trait
                if args.expand_detector:
                    selectors["detector"] = args.expand_detector
                if args.expand_kind:
                    selectors["kind"] = args.expand_kind
                expanded = expand_report(source, observations=observations,
                                         detector_execution=_execution,
                                         **selectors)
            finally:
                cache.close()
            level = args.evidence
            out = output_directory(args.out, args.repo)
            if level == "traits":
                write_json(out / "traits.json", _tjv(source), pretty=False)
                written = "traits.json"
            else:
                write_json(out / "traits.json", _tjv(expanded), pretty=False)
                written = "traits.json"
            print(json.dumps({"command": "expand-traits", "evidence_level": level,
                              "traits": len(expanded.traits),
                              "expanded_traits": sum(1 for t in expanded.traits if t.evidence_state.value == "available"),
                              "out": str(out / written)}, ensure_ascii=False, indent=2))
        elif args.command == "analyse-piece":
            from .engine import analyse as run_engine
            if args.midi_profile not in {"unknown", "gm1"}:
                raise ValueError(f"profile_incompatible: {args.midi_profile!r} (supported: unknown, gm1)")
            for label, supplied in (("midi", args.midi), ("score", args.score),
                                    ("audio", args.audio), ("context", args.context)):
                if supplied is None:
                    continue
                if not supplied.exists():
                    raise ValueError(f"input_missing[{label}]: {supplied}")
                if not supplied.is_file():
                    raise ValueError(f"input_not_a_file[{label}]: {supplied}")
            heavy_lock = _heavy_guard(args, "analyse-piece",
                                      [args.midi, args.score, args.audio, args.context])
            try:
                if getattr(args, "progress", False):
                    print(f"[analyse-piece] fichier : {args.midi}", file=sys.stderr, flush=True)
                v1_report = run_engine(args.midi, args.midi_profile, args.repo,
                                       {m: getattr(args, m) for m in ["audio", "score", "context"]},
                                       profile_detectors=bool(getattr(args, "profile_detectors", False)),
                                       profile_detector_sizes=bool(getattr(args, "profile_detector_sizes", False)),
                                       analysis_scope=('reading' if args.format == 'lecture' and
                                           not args.complete_analysis and args.evidence != 'full' and
                                           not (args.expand_trait or args.expand_detector or args.expand_kind or
                                                args.score or args.audio or args.context) else 'complete'),
                                       progress=bool(getattr(args, "progress", False)))
            finally:
                if heavy_lock is not None:
                    heavy_lock.release()
            if args.format == "lecture":
                from .musical_reading import render_reading
                reading = v1_report["musical_reading"]
                reading["detector_execution"] = v1_report["detector_execution"]
                reading["implementation_sha256"] = v1_report["implementation_sha256"]
                reading["knowledge_source_fingerprint"] = v1_report["knowledge_source_fingerprint"]
                if args.profile_detectors or args.profile_detector_sizes:
                    reading["detector_profile"] = v1_report["detector_profile"]
                out = output_directory(args.out, args.repo)
                write_json(out / "lecture.json", reading, pretty=args.pretty)
                (out / "lecture.md").write_text(render_reading(reading), encoding="utf-8")
                print(json.dumps({"command": "analyse-piece", "format": "lecture",
                    "input": args.midi.name, "outputs": ["lecture.json", "lecture.md"],
                    "out": str(out)}, ensure_ascii=False))
                if _ws is not None:
                    print(json.dumps({"run_workspace": _ws.close()}, ensure_ascii=False))
                return
            from .traits import report_from_v1, to_json_value, expand_report as _expand_report
            from .scan import ExpansionCache as _ECache, ExpansionError as _ScanExpansionError
            level = getattr(args, "evidence", "traits") or "traits"
            targeted = bool(getattr(args, "expand_trait", None)
                            or getattr(args, "expand_detector", None)
                            or getattr(args, "expand_kind", None))
            if targeted and level == "traits":
                base = report_from_v1(v1_report, evidence_level="traits")
                cache = _ECache()
                try:
                    selectors = {}
                    if args.expand_trait:
                        selectors["trait_ids"] = args.expand_trait
                    if args.expand_detector:
                        selectors["detector"] = args.expand_detector
                    if args.expand_kind:
                        selectors["kind"] = args.expand_kind
                    try:
                        traits_report = _expand_report(
                            base, observations=v1_report["observations"],
                            source_report=v1_report,
                            detector_execution=v1_report.get("detector_execution"),
                            harmonic_overviews=v1_report.get("harmonic_overviews"),
                            **selectors)
                    except ValueError as exc:
                        raise _ScanExpansionError(str(exc)) from exc
                finally:
                    cache.close()
            else:
                traits_report = report_from_v1(v1_report, evidence_level=level)
            if bool(getattr(args, "profile_detectors", False) or getattr(args, "profile_detector_sizes", False)):
                # Timings r43 maintenus dans le run : portés par la
                # provenance du rapport doctoral (mesure seule ;
                # l'empreinte source des traits exclut detector_profile
                # via fingerprint_prescan_report côté validation).
                _prof = v1_report.get("detector_profile") or {}
                if _prof.get("detectors"):
                    if not isinstance(traits_report.provenance, dict):
                        traits_report.provenance = dict(traits_report.provenance or {})
                    traits_report.provenance["detector_profile"] = _prof
            out = output_directory(args.out, args.repo)
            outputs = []
            if args.format in ("json", "both"):
                write_json(out / "traits.json", to_json_value(traits_report), pretty=args.pretty)
                outputs.append("traits.json")
            if args.format in ("md", "both"):
                if targeted or level == "full":
                    md_report = traits_report
                else:
                    # Markdown depuis les traits expansés (revérifié
                    # byte-identique à l'ancien chemin par la projection
                    # complète, 21 déc. 2026) : évite une seconde
                    # projection full (~20 s sur David) par run.
                    md_report = _expand_report(
                        traits_report, observations=v1_report["observations"],
                        source_report=v1_report,
                        detector_execution=v1_report.get("detector_execution"),
                        harmonic_overviews=v1_report.get("harmonic_overviews"))
                (out / "report.md").write_text(traits_markdown(md_report), encoding="utf-8")
                outputs.append("report.md")
                from .musical_reading import render_reading
                reading = traits_report.provenance.get("musical_reading")
                if reading is not None:
                    (out / "lecture.md").write_text(render_reading(reading), encoding="utf-8")
                    outputs.append("lecture.md")
            traits_summary = traits_report.summary
            assemblage = traits_report.provenance.get("assemblage") if isinstance(traits_report.provenance, dict) else None
            scales = assemblage.get("scales_attested") if isinstance(assemblage, dict) else []
            modalities = traits_report.input_modalities if isinstance(traits_report.input_modalities, dict) else {}
            print(json.dumps({
                "command": "analyse-piece",
                "input": args.midi.name,
                "midi_profile": args.midi_profile,
                "format": args.format,
                "evidence_level": level,
                "traits": traits_summary["traits"],
                "observations": traits_summary["observations"],
                "traits_by_kind": traits_summary["traits_by_kind"],
                "traits_by_scope_kind": traits_summary["traits_by_scope_kind"],
                "scales_attested": {r["scale"]: r["state"] for r in scales if isinstance(r, dict) and "scale" in r},
                "input_modalities": {name: {"state": info.get("state"),
                                            "adapter_status": info.get("adapter_status")}
                                     for name, info in modalities.items() if isinstance(info, dict)},
                "not_interpreted_modalities": [name for name, info in modalities.items()
                                               if isinstance(info, dict) and info.get("state") == "provided_not_interpreted"],
                "complete_piece_analysis": traits_summary["complete_piece_analysis"],
                "outputs": outputs,
                "out": str(out)}, ensure_ascii=False, indent=2))
        elif args.command == "compose":
            from anamu.composition_product import compose as _compose_product, ProductRejected as _ProductRejected
            if getattr(args, "no_llm", False) and (getattr(args, "prompt", None) or getattr(args, "prompt_opt", None)):
                raise ValueError("--no-llm interdit le prompt libre : fournir --intent")
            if args.intent is None and not (args.prompt or args.prompt_opt) and not args.no_llm:
                raise ValueError("fournir --intent (sans LLM) ou un prompt (LLM configure)")
            if args.intent is None and not args.no_llm and not args.budget_cents:
                raise ValueError("--budget-cents requis avant tout appel LLM (budget explicite)")
            _intent_data = None
            if args.intent is not None:
                _loaded = json.loads(Path(args.intent).read_text(encoding="utf-8"))
                if not isinstance(_loaded, dict):
                    raise ValueError("--intent : objet JSON attendu")
                _intent_data = _loaded
            _declared = json.loads(Path(args.declared_pieces).read_text(encoding="utf-8")) if args.declared_pieces else None
            _parts = json.loads(Path(args.parts).read_text(encoding="utf-8")) if args.parts else None
            _params = json.loads(Path(args.plan_parameters).read_text(encoding="utf-8")) if args.plan_parameters else None
            _report = _compose_product(
                intent_data=_intent_data, prompt=(args.prompt_opt or args.prompt),
                no_llm=bool(args.no_llm), seed=int(args.seed), out_dir=Path(args.out),
                trait_index_path=args.index, trait_reports=list(args.trait_report or ()),
                declared_pieces=_declared if isinstance(_declared, dict) else None,
                parts_data=_parts if isinstance(_parts, dict) else None,
                plan_parameters=_params if isinstance(_params, dict) else None,
                budget_cents=args.budget_cents, sample_rate=int(args.sample_rate),
                tempo_bpm=args.tempo_bpm, prepared_by=str(args.prepared_by),
                skip_reanalyse=bool(args.skip_reanalyse))
            print(json.dumps({"status": _report.get("status"), "command": "compose",
                              "steps": {s["step"]: s["status"] for s in _report.get("steps") or []},
                              "run_report": str(Path(args.out) / "run-report.json")},
                             ensure_ascii=False, indent=2))
            if _report.get("status") != "proposed":
                raise SystemExit(1)
        else:
            from .engine import analyse as run, markdown_report
            heavy_lock = _heavy_guard(args, "analyse",
                                      [args.midi, getattr(args, "audio", None),
                                       getattr(args, "score", None),
                                       getattr(args, "lyrics", None),
                                       getattr(args, "context", None)])
            try:
                if getattr(args, "progress", False):
                    print(f"[analyse] fichier : {args.midi}", file=sys.stderr, flush=True)
                report = run(args.midi, args.midi_profile, args.repo,
                             {m: getattr(args, m) for m in ["audio", "score", "lyrics", "context"]}, args.performance_setup, args.audio_spec, args.audio_reference, args.spectral_setup, args.harmonic_intent,
                             profile_detectors=bool(getattr(args, "profile_detectors", False)),
                             profile_detector_sizes=bool(getattr(args, "profile_detector_sizes", False)),
                             progress=bool(getattr(args, "progress", False)))
            finally:
                if heavy_lock is not None:
                    heavy_lock.release()
            out = output_directory(args.out, args.repo)
            write_json(out / "report.json", report, pretty=args.pretty)
            (out / "report.md").write_text(markdown_report(report), encoding="utf-8")
            print(json.dumps(report["summary"], ensure_ascii=False, indent=2))
    except (ValueError, OSError, EOFError, KeyError) as exc:
        if _ws is not None:
            _ws.close()
        parser.exit(2, "Analysis stopped: " + str(exc) + "\n")
    if _ws is not None:
        _outcome = _ws.close()
        print(json.dumps({"run_workspace": _outcome}, ensure_ascii=False))


if __name__ == "__main__":
    main()
