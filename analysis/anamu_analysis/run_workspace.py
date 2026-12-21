"""Bounded run workspaces and heavy-run serialisation for AnaMu.

Part A -- run-workspace lifecycle (chantier 42): one mandated root
``$ANAMU_RUN_ROOT`` / ``$TMPDIR`` / project ``data/tmp`` (implicit ``/tmp``,
``/var/tmp`` and the home directory are rejected), one dated folder per run
under ``anamu-runs/``, purged by default, kept only on explicit opt-in
(``--keep`` / ``$ANAMU_RUN_KEEP=1`` / proof marking ``.keep-proof``), quota
``$ANAMU_RUN_QUOTA_BYTES`` (default 512 MiB) with oldest-first eviction of
kept runs; proof-marked runs are never evicted.  ``run_tempdir`` is the
drop-in replacement for ``TemporaryDirectory()`` in validation scripts.

Part B -- heavy-run serialisation (below): a flock-guarded, budget-checked
serialisation of heavy full-piece CLI analyses in the same imposed run
space.

"""
# --- Part B: heavy-run serialisation ---
# '''Bounded serialisation of heavy full-piece analyses.
#
# Run serialisation for the heavy CLI paths (``analyse`` and
# ``analyse-piece`` on a complete work).  The goal is to stop unbounded
# parallel launches from saturating a small machine (the 8 GB case that
# motivates chantier 42): by default at most one heavy run is active at a
# time, per machine/run space, across processes.
#
# Policy
# ------
# * A run is *heavy* when its route is heavy by nature (a full-piece
#   ``analyse``/``analyse-piece`` run, or a caller route explicitly
#   declared heavy such as a confrontation/equivalence script) OR when
#   the total size of its declared inputs exceeds ``light_max_bytes``
#   (default 512 KiB).  ``heavy_by_nature`` runs are never exempted by
#   size alone: the two largest operas of the repository weigh only
#   48-56 KiB as MIDI yet expand to ~1.5 GiB of analysis, so the input
#   thresholds can no longer clear a complete work.  Nature-heavy runs
#   are only made light by an explicit caller declaration (small
#   pedagogical piece declared as such by the caller); reading/
#   expanding existing reports and such explicitly light pieces stay
#   free of the lock and of the envelope.
# * Estimated memory is ``input_bytes * expansion_factor`` (default
#   factor 64, a crude expansion heuristic for the in-memory report
#   radically larger than the MIDI input).  If the estimate exceeds the
#   configured memory budget (default 2048 MiB) the run is refused with
#   an explicit, motivated message -- never launched silently.
# * Heavy runs take an advisory POSIX ``flock`` on a slot file in the
#   imposed run space: ``--heavy-lock-dir``, else ``ANAMU_HEAVY_LOCK_DIR``,
#   else ``RUNNER_TEMP``, else ``TMPDIR``.  (No fallback to cwd or to
#   ``/tmp``: if none is set the run is refused with an explicit reason.)
#   Slots are ``anamu-heavy-<i>.lock`` for ``i < max_concurrent``.
# * Default contention policy is ``refuse``: if every slot is held the
#   new run is refused (exit through the CLI error path) with the holder
#   identity (pid, command, input, start) read from the slot file.
#   ``--heavy-policy wait`` polls until a slot frees or
#   ``--heavy-wait-timeout`` seconds elapse, then refuses the same way.
# * ``--allow-parallel-heavy`` is the explicit documented override: it
#   skips the lock (with one stderr warning) but the per-run memory
#   budget still applies and the RAM/CPU envelope still applies: it
#   lifts serialisation only, never the caps.  ``--heavy-max-concurrent N``
#   raises the slot count instead of bypassing serialisation entirely.
#
# Configuration (CLI flag > environment > default)
# -------------------------------------------------
# ``--heavy-max-concurrent`` / ``ANAMU_HEAVY_MAX_CONCURRENT`` (1)
# ``--heavy-memory-budget-mb`` / ``ANAMU_HEAVY_MEMORY_BUDGET_MB`` (2048; 0 disables)
# ``--heavy-light-max-bytes`` / ``ANAMU_HEAVY_LIGHT_MAX_BYTES`` (524288)
# ``--heavy-policy`` / ``ANAMU_HEAVY_POLICY`` (refuse)
# ``--heavy-wait-timeout`` / ``ANAMU_HEAVY_WAIT_TIMEOUT_SECONDS`` (120)
# ``--heavy-expansion-factor`` / ``ANAMU_HEAVY_EXPANSION_FACTOR`` (64)
# ``--heavy-lock-dir`` / ``ANAMU_HEAVY_LOCK_DIR`` (run space above)
#
# Refusals are logged soberly: one compact JSON line on stderr (via the
# CLI error message) and one line appended to a bounded refusal log
# (``anamu-heavy-refusals.log`` in the lock dir, reset when it would
# exceed 64 KiB).  No voluminous log is created.
# """
from __future__ import annotations

import json
import os
import re
import shutil
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

try:
    import fcntl
except ImportError:  # pragma: no cover - non-POSIX fallback
    fcntl = None

DEFAULT_MAX_CONCURRENT = 1
DEFAULT_MEMORY_BUDGET_MB = 2048
DEFAULT_LIGHT_MAX_BYTES = 512 * 1024
DEFAULT_POLICY = "refuse"
DEFAULT_WAIT_TIMEOUT_SECONDS = 120.0
DEFAULT_EXPANSION_FACTOR = 64
REFUSAL_LOG_MAX_BYTES = 64 * 1024
_POLL_SECONDS = 0.2
_HOLDER_READ_BYTES = 1024


class HeavyRunRefused(ValueError):
    """A heavy run was refused: budget exceeded or every slot held."""


HEAVY_BY_NATURE_COMMANDS = frozenset({"analyse", "analyse-piece"})


def is_heavy_by_nature(command, declared_heavy=False):
    """Heavy by route nature, independently of any input size.

    ``analyse``/``analyse-piece`` analyse a complete piece; a caller may
    additionally declare its own route heavy (``declared_heavy=True``,
    e.g. a confrontation/equivalence script).  Only an explicit light
    declaration by the caller (see the CLI ``--explicit-light-piece``)
    demotes a nature-heavy route, and then only when the size estimate
    also stays light.
    """
    return bool(declared_heavy) or str(command) in HEAVY_BY_NATURE_COMMANDS


def env_int(name, default):
    raw = os.environ.get(name, "").strip()
    if not raw:
        return default
    try:
        return int(raw)
    except ValueError:
        return default


def env_float(name, default):
    raw = os.environ.get(name, "").strip()
    if not raw:
        return default
    try:
        return float(raw)
    except ValueError:
        return default


def lock_dir(explicit=None):
    chosen = (explicit or os.environ.get("ANAMU_HEAVY_LOCK_DIR", "").strip()
              or os.environ.get("RUNNER_TEMP", "").strip()
              or os.environ.get("TMPDIR", "").strip())
    if not chosen:
        raise HeavyRunRefused(
            "heavy_lock_dir_unavailable: no run space imposed "
            "(--heavy-lock-dir, ANAMU_HEAVY_LOCK_DIR, RUNNER_TEMP and "
            "TMPDIR are all unset); refusing heavy run instead of "
            "falling back to an uncontrolled location")
    path = Path(chosen)
    path.mkdir(parents=True, exist_ok=True)
    return path


def estimate_run(inputs, light_max_bytes, expansion_factor, heavy_by_nature=False):
    """Estimate from input sizes only; no parsing or analysis is done.

    ``heavy_by_nature`` forces the heavy classification regardless of
    the input size (see :func:`is_heavy_by_nature`); the size estimate
    is still reported for the budget check and the refusal records.
    """
    total = 0
    for supplied in inputs:
        if supplied is None:
            continue
        try:
            total += Path(supplied).stat().st_size
        except OSError:
            continue
    by_nature = bool(heavy_by_nature)
    by_size = total > light_max_bytes
    return {
        "input_bytes": total,
        "is_heavy": by_nature or by_size,
        "heavy_by_nature": by_nature,
        "classification": "nature" if by_nature else ("size" if by_size else "light"),
        "estimated_memory_bytes": total * expansion_factor,
    }


def _refusal_line(record):
    return json.dumps(record, ensure_ascii=False, separators=(",", ":"))[:512]


def _append_refusal(log_path, record):
    line = _refusal_line(record) + "\n"
    try:
        if log_path.is_file() and log_path.stat().st_size > REFUSAL_LOG_MAX_BYTES:
            log_path.write_text(line, encoding="utf-8")
        else:
            with log_path.open("a", encoding="utf-8") as handle:
                handle.write(line)
    except OSError:
        pass  # the refusal itself is already reported on stderr


def _holder_info(slot_path):
    try:
        raw = slot_path.read_bytes()[:_HOLDER_READ_BYTES]
        holder = json.loads(raw.decode("utf-8", errors="replace").splitlines()[0])
        if isinstance(holder, dict):
            return {k: holder.get(k) for k in ("pid", "command", "input", "started_at")}
    except (OSError, ValueError, IndexError):
        pass
    return None


class HeavyLock:
    def __init__(self, handle, slot_path):
        self._handle = handle
        self.slot_path = slot_path

    def release(self):
        if self._handle is None:
            return
        try:
            if fcntl is not None:
                fcntl.flock(self._handle.fileno(), fcntl.LOCK_UN)
        except OSError:
            pass
        self._handle.close()
        self._handle = None


def check_budget(estimate, budget_mb, expansion_factor, command, primary_input, directory):
    if budget_mb and budget_mb > 0:
        budget_bytes = budget_mb * 1024 * 1024
        if estimate["estimated_memory_bytes"] > budget_bytes:
            record = {
                "event": "heavy_run_refused", "reason": "memory_budget_exceeded",
                "command": command, "input": str(primary_input),
                "input_bytes": estimate["input_bytes"],
                "estimated_memory_bytes": estimate["estimated_memory_bytes"],
                "expansion_factor": expansion_factor,
                "budget_mb": budget_mb, "pid": os.getpid(),
                "at": datetime.now(timezone.utc).isoformat(),
            }
            _append_refusal(directory / "anamu-heavy-refusals.log", record)
            raise HeavyRunRefused(
                "heavy_memory_budget_exceeded: estimated "
                f"{estimate['estimated_memory_bytes']} bytes "
                f"({estimate['input_bytes']} input bytes x{expansion_factor}) "
                f"> budget {budget_mb} MiB for {primary_input}; "
                "raise --heavy-memory-budget-mb explicitly to proceed")


def acquire_heavy_lock(*, command, primary_input, estimate, max_concurrent,
                       policy, wait_timeout, directory):
    """Take one advisory slot, or raise HeavyRunRefused with the holder."""
    if fcntl is None:
        raise HeavyRunRefused(
            "heavy_lock_unavailable: POSIX flock not available on this platform; "
            "refusing heavy run rather than launching it unserialised")
    slots = max(1, int(max_concurrent))
    deadline = time.monotonic() + max(0.0, float(wait_timeout)) if policy == "wait" else None
    while True:
        holders = []
        for index in range(slots):
            slot_path = directory / f"anamu-heavy-{index}.lock"
            slot_path.parent.mkdir(parents=True, exist_ok=True)
            handle = slot_path.open("a+")
            try:
                fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
            except OSError:
                holders.append(_holder_info(slot_path))
                handle.close()
                continue
            holder = {
                "pid": os.getpid(), "command": command,
                "input": str(primary_input),
                "input_bytes": estimate["input_bytes"],
                "estimated_memory_bytes": estimate["estimated_memory_bytes"],
                "started_at": datetime.now(timezone.utc).isoformat(),
            }
            handle.seek(0)
            handle.truncate()
            handle.write(json.dumps(holder, ensure_ascii=False) + "\n")
            handle.flush()
            return HeavyLock(handle, slot_path)
        if deadline is None or time.monotonic() >= deadline:
            record = {
                "event": "heavy_run_refused", "reason": "heavy_run_already_active",
                "command": command, "input": str(primary_input),
                "input_bytes": estimate["input_bytes"],
                "estimated_memory_bytes": estimate["estimated_memory_bytes"],
                "max_concurrent": slots, "policy": policy,
                "holders": holders, "pid": os.getpid(),
                "at": datetime.now(timezone.utc).isoformat(),
            }
            _append_refusal(directory / "anamu-heavy-refusals.log", record)
            raise HeavyRunRefused(
                "heavy_run_already_active: "
                f"{slots} heavy run slot(s) held (holders={holders}); "
                f"refusing {primary_input} instead of running in parallel "
                "(policy=" + policy + "; use --heavy-policy wait, "
                "--heavy-max-concurrent N, or --allow-parallel-heavy explicitly)")
        time.sleep(_POLL_SECONDS)


def guard_heavy_run(command, primary_input, inputs, *, light_max_bytes,
                    expansion_factor, memory_budget_mb, max_concurrent,
                    policy, wait_timeout, lock_directory, allow_parallel,
                    heavy_by_nature=None, declared_heavy=False):
    """Return a HeavyLock for a heavy run, or None for light/bypassed runs.

    Budget refusal applies to heavy runs even under --allow-parallel-heavy.
    ``--allow-parallel-heavy`` lifts only the lock: the RAM/CPU envelope
    (``resource_caps``) is applied by the CLI parent around this whole
    run and is never lifted by it.  Light runs return None before the
    budget check, the lock-dir resolution and the lock itself: their
    estimate is by construction below the heavy threshold's expansion,
    and they must never be blocked by the heavy guard -- not even when
    no run space is imposed.  Nature-heavy runs (``heavy_by_nature`` or
    a route declared heavy via ``declared_heavy``) are heavy whatever
    their input size, so a complete work is never exempted by the
    ``light_max_bytes``/expansion thresholds alone.  The
    missing-run-space refusal therefore targets heavy runs only.
    """
    by_nature = bool(declared_heavy) or (
        is_heavy_by_nature(command) if heavy_by_nature is None else bool(heavy_by_nature))
    estimate = estimate_run(inputs, light_max_bytes, expansion_factor,
                            heavy_by_nature=by_nature)
    if not estimate["is_heavy"]:
        return None
    directory = lock_dir(lock_directory)
    check_budget(estimate, memory_budget_mb, expansion_factor, command,
                 primary_input, directory)
    if allow_parallel:
        print("heavy_run_parallel_allowed: --allow-parallel-heavy given; "
              f"serialisation bypassed for {primary_input} "
              f"(input_bytes={estimate['input_bytes']}, "
              f"estimated_memory_bytes={estimate['estimated_memory_bytes']}); "
              "the RAM/CPU envelope (<=50% RAM, <=50% CPU) still applies and "
              "is never lifted by --allow-parallel-heavy",
              file=sys.stderr, flush=True)
        return None
    return acquire_heavy_lock(
        command=command, primary_input=primary_input, estimate=estimate,
        max_concurrent=max_concurrent, policy=policy,
        wait_timeout=wait_timeout, directory=directory)

__all__ = [
    "DEFAULT_EXPANSION_FACTOR", "DEFAULT_LIGHT_MAX_BYTES",
    "DEFAULT_MAX_CONCURRENT", "DEFAULT_MEMORY_BUDGET_MB",
    "DEFAULT_POLICY", "DEFAULT_WAIT_TIMEOUT_SECONDS",
    "DEFAULT_QUOTA_BYTES", "HEAVY_BY_NATURE_COMMANDS", "KEEP_PROOF_NAME",
    "KEEP_PROOF_SUFFIX",
    "REJECTED_ROOTS", "REFUSAL_LOG_MAX_BYTES", "HeavyLock",
    "HeavyRunRefused", "RunWorkspace", "acquire_heavy_lock",
    "check_budget", "dated_run_dir", "default_quota_bytes", "enforce_quota",
    "env_float", "env_int", "estimate_run", "guard_heavy_run", "is_heavy_by_nature",
    "keep_requested", "lock_dir", "mandated_root", "measure_runs", "purge_run",
    "resolve_run_root", "run_tempdir", "sanitize_label",
]


# --- Run-workspace lifecycle (one mandated root, dated per-run folders,
# --- purged by default, quota-evicted when kept) ---
DEFAULT_QUOTA_BYTES = 512 * 1024 * 1024
KEEP_PROOF_NAME = "KEEP_PROOF"
KEEP_PROOF_SUFFIX = ".keep-proof"
MANDATED_TMP = Path("/mnt/new-home/leon-linux/home/leon/projects/devagent/data/tmp")
REJECTED_ROOTS = (Path("/tmp"), Path("/var/tmp"), Path.home())
_QUOTA_ENV = "ANAMU_RUN_QUOTA_BYTES"
_KEEP_ENV = "ANAMU_RUN_KEEP"
_ROOT_ENV = "ANAMU_RUN_ROOT"
_RUNS_SUBDIR = "anamu-runs"


def _is_rejected(path: Path) -> bool:
    return any(path == rejected or path.is_relative_to(rejected) for rejected in REJECTED_ROOTS)


def mandated_root() -> Path | None:
    """The project-mandated tmp beside the repository, when it exists."""
    if MANDATED_TMP.is_dir():
        return MANDATED_TMP
    for parent in Path(__file__).resolve().parents:
        candidate = parent / "data" / "tmp"
        if candidate.is_dir():
            return candidate
    return None


def resolve_run_root(explicit=None) -> Path:
    """Resolve the single mandated root for run temporaries.

    ``explicit`` (or ``$ANAMU_RUN_ROOT``) wins and is trusted as an explicit
    choice.  Otherwise ``$TMPDIR``, then the mandated project tmp, then
    ``analysis/.cache/runs``.  Implicit candidates equal to or under
    ``/tmp``, ``/var/tmp`` or the home directory are skipped.
    """
    chosen = explicit or os.environ.get(_ROOT_ENV, "").strip() or None
    if chosen:
        return Path(chosen).expanduser().resolve()
    analysis_root = Path(__file__).resolve().parents[1]
    candidates = []
    tmpdir = os.environ.get("TMPDIR", "").strip()
    if tmpdir:
        candidates.append(Path(tmpdir).expanduser())
    mandated = mandated_root()
    if mandated is not None:
        candidates.append(mandated)
    candidates.append(analysis_root / ".cache" / "runs")
    for candidate in candidates:
        resolved = candidate.resolve()
        if _is_rejected(resolved):
            continue
        return resolved
    return (analysis_root / ".cache" / "runs").resolve()


def default_quota_bytes() -> int:
    raw = os.environ.get(_QUOTA_ENV, "").strip()
    if raw:
        try:
            value = int(raw)
        except ValueError:
            value = -1
        if value > 0:
            return value
    return DEFAULT_QUOTA_BYTES


def keep_requested(keep=None) -> bool:
    if keep is not None:
        return bool(keep)
    return os.environ.get(_KEEP_ENV, "").strip().lower() in ("1", "true", "yes", "on")


def sanitize_label(label) -> str:
    text = re.sub(r"[^A-Za-z0-9_-]+", "-", str(label or "run")).strip("-_")
    return text[:64] or "run"


def _folder_size(path: Path) -> int:
    total = 0
    for root, _dirs, files in os.walk(path):
        for name in files:
            try:
                total += (Path(root) / name).stat().st_size
            except OSError:
                continue
    return total


def _marked_proofs(folder: Path) -> bool:
    if (folder / KEEP_PROOF_NAME).exists():
        return True
    return any(p.is_file() and p.name.endswith(KEEP_PROOF_SUFFIX) for p in folder.rglob("*"))


def runs_root(root=None) -> Path:
    return resolve_run_root(root) / _RUNS_SUBDIR


def measure_runs(root=None) -> dict:
    """Total bytes and per-run sizes under the runs root (kept proofs flagged)."""
    base = runs_root(root)
    runs = []
    if base.is_dir():
        for folder in sorted(p for p in base.iterdir() if p.is_dir()):
            runs.append({
                "name": folder.name,
                "path": str(folder),
                "bytes": _folder_size(folder),
                "mtime": folder.stat().st_mtime,
                "proof_protected": _marked_proofs(folder),
            })
    total = sum(r["bytes"] for r in runs)
    evictable = sum(r["bytes"] for r in runs if not r["proof_protected"])
    return {"root": str(base), "total_bytes": total, "evictable_bytes": evictable,
            "quota_bytes": default_quota_bytes(), "runs": runs}


def enforce_quota(root=None, quota_bytes=None) -> dict:
    """Evict oldest non-proof kept runs until evictable bytes fit the quota."""
    quota = default_quota_bytes() if quota_bytes is None else int(quota_bytes)
    if quota <= 0:
        raise ValueError("quota_bytes must be positive")
    state = measure_runs(root)
    evictable = state["evictable_bytes"]
    evicted = []
    # Oldest first; proof-marked runs are never candidates.
    candidates = sorted((r for r in state["runs"] if not r["proof_protected"]),
                        key=lambda r: (r["mtime"], r["name"]))
    for run in candidates:
        if evictable <= quota:
            break
        shutil.rmtree(run["path"], ignore_errors=True)
        if not Path(run["path"]).exists():
            evicted.append({"name": run["name"], "bytes": run["bytes"]})
            evictable -= run["bytes"]
    after = measure_runs(root)
    return {"quota_bytes": quota, "evicted": evicted,
            "evictable_bytes_after": after["evictable_bytes"],
            "total_bytes_after": after["total_bytes"],
            "within_quota": after["evictable_bytes"] <= quota}


def dated_run_dir(label="run", root=None) -> Path:
    """Create ``<root>/anamu-runs/<label>-<timestamp>-<pid>/`` (no purge).

    For callers that manage their own lifecycle (e.g. validation/run.py,
    whose artifact must survive until the host uploads it).  The caller is
    responsible for purging (see :func:`purge_run`) or donating the folder
    to quota eviction via :func:`enforce_quota` afterwards.
    """
    stamp = time.strftime("%Y%m%dT%H%M%S", time.localtime())
    path = resolve_run_root(root) / _RUNS_SUBDIR / f"{sanitize_label(label)}-{stamp}-{os.getpid()}"
    path.mkdir(parents=True, exist_ok=False)
    return path


def purge_run(path) -> bool:
    """Remove a run folder (and its contents); True if gone afterwards."""
    target = Path(path)
    if not target.exists():
        return True
    shutil.rmtree(target, ignore_errors=True)
    return not target.exists()


class RunWorkspace:
    """One dated run folder under the mandated root; purged unless kept."""

    def __init__(self, label="run", root=None, keep=None, quota_bytes=None):
        self.label = sanitize_label(label)
        self.root = resolve_run_root(root)
        self.keep = keep_requested(keep)
        self.quota_bytes = quota_bytes
        stamp = time.strftime("%Y%m%dT%H%M%S", time.localtime())
        self.path = self.root / _RUNS_SUBDIR / f"{self.label}-{stamp}-{os.getpid()}"
        self._created = False

    def create(self) -> Path:
        self.path.mkdir(parents=True, exist_ok=False)
        self._created = True
        return self.path

    def __enter__(self) -> Path:
        return self.create()

    def mark_proof(self, name="report.json") -> Path:
        """Explicitly mark ``name`` (inside the run) as a proof to conserve."""
        self.path.mkdir(parents=True, exist_ok=True)
        marker = self.path / f"{name}{KEEP_PROOF_SUFFIX}"
        marker.write_text("kept by explicit proof marking\n", encoding="utf-8")
        self.keep = True
        return marker

    def close(self) -> dict:
        if not self._created or not self.path.exists():
            return {"path": str(self.path), "kept": False, "purged": False, "bytes": 0}
        size = _folder_size(self.path)
        if self.keep or _marked_proofs(self.path):
            quota = enforce_quota(self.root, self.quota_bytes)
            return {"path": str(self.path), "kept": True, "purged": False,
                    "bytes": size, "quota": quota}
        shutil.rmtree(self.path, ignore_errors=True)
        return {"path": str(self.path), "kept": False,
                "purged": not self.path.exists(), "bytes": size}

    def __exit__(self, exc_type, exc, tb):
        self.close()
        return False


def run_tempdir(label="run", root=None, keep=None):
    """Drop-in for CLI/validation scripts: a purged-by-default run folder.

    Usage mirrors ``TemporaryDirectory``::

        with run_tempdir("my-case") as tmp:   # tmp is a Path inside the root
            ...
    """
    return RunWorkspace(label=label, root=root, keep=keep)
