"""Bounded, self-cleaning run workspaces for CLI and validation temporaries.

One mandated root, one dated subfolder per run, purged by default:

* Root resolution, in order: ``$ANAMU_RUN_ROOT``, ``$TMPDIR``, the mandated
  project tmp (``data/tmp`` beside the repository, i.e.
  ``/mnt/new-home/leon-linux/home/leon/projects/devagent/data/tmp`` in the
  canonical checkout), then ``<repo>/analysis/.cache/runs`` as a last resort
  (ignored by git, inside the analysis tree).  ``/tmp``, ``/var/tmp`` and the
  home directory are never chosen implicitly: a root that resolves to any of
  them is rejected unless it was given explicitly through ``$ANAMU_RUN_ROOT``.
* Every run writes in ``<root>/anamu-runs/<label>-<timestamp>-<pid>`` and is
  purged at the end of the run by default.  Conservation requires an explicit
  opt-in: ``keep=True`` / CLI ``--keep`` / ``$ANAMU_RUN_KEEP=1``, or a file
  explicitly marked ``KEEP_PROOF`` inside the run (or a ``.keep-proof``
  marker naming it).  Kept runs are subject to the quota.
* Quota: ``$ANAMU_RUN_QUOTA_BYTES`` (integer bytes) or
  :data:`DEFAULT_QUOTA_BYTES` = 512 MiB.  :func:`enforce_quota` evicts the
  oldest kept runs first (by run-folder mtime) until the total size of
  ``anamu-runs/`` fits; a run containing a proof marker is never evicted and
  its bytes are excluded from the evictable total, so marked proofs can
  legitimately exceed the quota alone.
* Nothing here touches the host (opencode) logs/metrics: bounding those is an
  external host requirement, documented in
  ``analysis/recovery/CHANTIER-42-CYCLE-VIE-TEMPORAIRES.md``.
"""
from __future__ import annotations

import os
import re
import shutil
import time
from pathlib import Path

__all__ = [
    "DEFAULT_QUOTA_BYTES",
    "KEEP_PROOF_NAME",
    "KEEP_PROOF_SUFFIX",
    "REJECTED_ROOTS",
    "RunWorkspace",
    "default_quota_bytes",
    "enforce_quota",
    "keep_requested",
    "mandated_root",
    "measure_runs",
    "resolve_run_root",
    "run_tempdir",
    "sanitize_label",
]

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
