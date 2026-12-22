"""Hard RAM/CPU caps for heavy child processes (chantier 42).

Guarantees *by mechanism*, not by prompt discipline, that no heavy
process launched through this runner exceeds RAM or CPU caps:

* Primary path (Linux + user systemd): the command runs inside a
  transient ``systemd-run --user --scope`` unit with ``MemoryMax``
  (50 % of detected total RAM by default, integer bytes),
  ``MemorySwapMax=0`` and ``CPUQuota`` on the systemd scale
  (``100%`` = one core; the default configured fraction 0.5 is a
  fraction of TOTAL detected capacity, so the quota is
  ``0.5 × cpu_total_cores × 100 %`` — 200 % on a 4-core host, i.e.
  exactly ≤ 50 % of total capacity; see ``compute_caps``).  The kernel enforces these; an over-allocation is
  stopped by the scope OOM killer.  Availability is probed for real
  before launch, and if the systemd path was explicitly declared
  (``mode="systemd"``) but is unavailable the run is *refused*, never
  silently downgraded.
* Fallback path (no systemd-run / cgroup v2, CI, other hosts): a
  portable supervisor.  The child starts in its own session/process
  group; the tree's ``VmRSS+VmSwap`` (``/proc/<pid>/status``) and
  cumulative CPU time (``utime+stime``) are polled at most every
  0.5 s and the whole group receives ``SIGTERM`` then, after a
  bounded grace, ``SIGKILL`` on exceedance.  This is honestly
  *monitoring and stopping*, not a kernel ceiling: between polls a
  process can transiently exceed the sampled threshold, and the
  report always names the mechanism actually used.

Configuration (argument > environment > default): ``mode``
(``auto``/``systemd``/``supervisor``), RAM/CPU fractions (default
0.5; a heavy run configured above 0.5 is refused *before* launch),
an optional absolute ``MemoryMax`` in bytes (accepted only strictly
below the computed production cap, for forced-exceedance tests),
poll interval (clamped to <= 0.5 s), termination grace and an
optional wall timeout.  Heavy-run serialisation stays with
:mod:`anamu_analysis.run_workspace` (``guard_heavy_run``); this
module reuses its imposed run space for the sober JSON metrics
record and never writes temporaries elsewhere.  No automatic relaunch.

CLI::

    python -m anamu_analysis.resource_caps [--keep] -- <command...>

Exit codes: the child's own code on normal completion, 124 wall
timeout, 125 RAM cap exceeded, 126 CPU cap exceeded, 127 refused
before launch, 137 scope OOM.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

from .run_workspace import RunWorkspace

__all__ = [
    "BUDGET_SIZE_CEILING_BYTES", "BUDGET_TIME_CEILING_SECONDS",
    "DEFAULT_FRACTION", "EXIT_CAP_CPU", "EXIT_CAP_RAM", "EXIT_REFUSED",
    "EXIT_TIMEOUT", "MAX_HEAVY_FRACTION", "ResourceCapRefused",
    "compute_caps", "detect_resources", "run_bounded", "systemd_available",
    "validate_budget_ceilings",
]

DEFAULT_FRACTION = 0.5
MAX_HEAVY_FRACTION = 0.5
# Plafonds opposables temps+taille du chantier 43 (script budget r43) :
# analyse complète <= 60 s à l'enveloppe 50 % RAM/CPU, rapport par défaut
# (doctoral léger, evidence ``traits``) <= 25 Mio.  Serrement monotone :
# ces valeurs ne peuvent que baisser ; les relever pour un run lourd est
# refusé avant lancement (voir ``validate_budget_ceilings``).
# Décision du propriétaire du projet (22 décembre 2026) : le plafond temps
# est relevé à 300 s pour permettre l'analyse des pièces longues de la
# banque ; les plafonds taille, RAM et CPU restent inchangés.
BUDGET_TIME_CEILING_SECONDS = 300.0
BUDGET_SIZE_CEILING_BYTES = 26_214_400
# Limite RAM absolue hardcodée (décision du propriétaire du projet,
# 22 décembre 2026) : aucun run lourd ne dépasse 2 Gio de MemoryMax, quelle
# que soit la fraction déclarée — la machine de développement (8 Gio partagés
# avec l'IDE) a gelé sous un run au plafond fractionnaire de 50 %.
HARDCODED_MEMORY_MAX_BYTES = 2 * 1024**3
MAX_POLL_INTERVAL_SECONDS = 0.5
DEFAULT_POLL_INTERVAL_SECONDS = 0.25
DEFAULT_TERM_GRACE_SECONDS = 2.0
PROBE_TIMEOUT_SECONDS = 5.0
EXIT_TIMEOUT = 124
EXIT_CAP_RAM = 125
EXIT_CAP_CPU = 126
EXIT_REFUSED = 127

_ENV_PREFIX = "ANAMU_RESOURCE_"


class ResourceCapRefused(ValueError):
    """A bounded run was refused before launch (bad cap or unavailable path)."""


def detect_resources() -> dict:
    """Total RAM (``MemTotal``) and total CPU capacity at startup."""
    ram_total = None
    try:
        for line in Path("/proc/meminfo").read_text(encoding="utf-8").splitlines():
            if line.startswith("MemTotal:"):
                ram_total = int(line.split()[1]) * 1024
                break
    except (OSError, ValueError, IndexError):
        pass
    if not ram_total:
        try:
            ram_total = os.sysconf("SC_PHYS_PAGES") * os.sysconf("SC_PAGE_SIZE")
        except (ValueError, OSError, AttributeError):
            ram_total = None
    if not ram_total:
        raise ResourceCapRefused(
            "resource_detection_failed: cannot read total RAM "
            "(/proc/meminfo MemTotal unavailable); refusing heavy run")
    try:
        cpu_total = len(os.sched_getaffinity(0))
    except (OSError, AttributeError):
        cpu_total = os.cpu_count() or 1
    return {"ram_total_bytes": int(ram_total), "cpu_total_cores": int(cpu_total)}


def _validate_fraction(name, value, heavy):
    limit = MAX_HEAVY_FRACTION if heavy else 1.0
    try:
        fraction = float(value)
    except (TypeError, ValueError):
        raise ResourceCapRefused(f"resource_cap_invalid_fraction: {name}={value!r} is not a number")
    if not 0.0 < fraction <= limit:
        raise ResourceCapRefused(
            f"resource_cap_fraction_refused: {name}={fraction} outside (0, {limit}] "
            f"for a {'heavy' if heavy else 'light'} run; heavy runs are hard-capped "
            "at 50% RAM / 50% CPU by mechanism, refusing before launch")
    return fraction


def validate_budget_ceilings(*, time_ceiling_seconds=None,
                               size_ceiling_bytes=None, heavy=True):
    """Refus avant lancement de tout relevage des plafonds temps/taille.

    Plafonds production (chantier 43) : temps mural ≤ 60 s, taille du
    rapport par défaut ≤ 25 Mio (26 214 400 o).  Pour un run lourd,
    toute valeur configurée (argument ou environnement ``ANAMU_…``)
    *au-delà* de ces plafonds est refusée avant lancement — les plafonds
    ne peuvent que se resserrer.  Baisser un plafond (cas forcé en test)
    est autorisé et doit produire l'échec explicite nommé au verdict.
    Les runs légers ne sont pas soumis à ce refus (les plafonds 60 s /
    25 Mio visent l'analyse complète lourde des opéras).

    Retourne le couple effectif ``(time_ceiling, size_ceiling)``.
    """
    time_ceiling = BUDGET_TIME_CEILING_SECONDS if time_ceiling_seconds is None \
        else time_ceiling_seconds
    size_ceiling = BUDGET_SIZE_CEILING_BYTES if size_ceiling_bytes is None \
        else size_ceiling_bytes
    try:
        time_ceiling = float(time_ceiling)
        size_ceiling = int(size_ceiling)
    except (TypeError, ValueError):
        raise ResourceCapRefused(
            "budget_ceiling_invalid: time/size ceilings must be numeric "
            f"(time={time_ceiling_seconds!r}, size={size_ceiling_bytes!r})")
    if time_ceiling <= 0 or size_ceiling <= 0:
        raise ResourceCapRefused(
            "budget_ceiling_invalid: ceilings must be positive "
            f"(time={time_ceiling}, size={size_ceiling})")
    if heavy and time_ceiling > BUDGET_TIME_CEILING_SECONDS:
        raise ResourceCapRefused(
            "budget_ceiling_loosening_refused: time ceiling "
            f"{time_ceiling} s exceeds the chantier-43 production ceiling "
            f"{BUDGET_TIME_CEILING_SECONDS} s for a heavy run; ceilings "
            "only tighten (monotone tightening), refusing before launch")
    if heavy and size_ceiling > BUDGET_SIZE_CEILING_BYTES:
        raise ResourceCapRefused(
            "budget_ceiling_loosening_refused: size ceiling "
            f"{size_ceiling} bytes exceeds the chantier-43 production ceiling "
            f"{BUDGET_SIZE_CEILING_BYTES} bytes (25 Mio) for a heavy run; "
            "ceilings only tighten (monotone tightening), refusing before launch")
    return time_ceiling, size_ceiling


def _quota_percent(cpu_fraction):
    pct = cpu_fraction * 100.0
    return f"{pct:.0f}%" if abs(pct - round(pct)) < 1e-9 else f"{pct:.2f}".rstrip("0").rstrip(".") + "%"


def compute_caps(*, ram_fraction=DEFAULT_FRACTION, cpu_fraction=DEFAULT_FRACTION,
                 absolute_memory_max_bytes=None, heavy=True, resources=None):
    """Compute the production caps; refuse invalid/over-limit config."""
    res = resources or detect_resources()
    ram_fraction = _validate_fraction("ram_fraction", ram_fraction, heavy)
    cpu_fraction = _validate_fraction("cpu_fraction", cpu_fraction, heavy)
    production_memory_max = min(int(res["ram_total_bytes"] * ram_fraction),
                                  HARDCODED_MEMORY_MAX_BYTES)
    absolute = None
    if absolute_memory_max_bytes is not None:
        try:
            absolute = int(absolute_memory_max_bytes)
        except (TypeError, ValueError):
            raise ResourceCapRefused(
                f"resource_cap_invalid_absolute_memory: {absolute_memory_max_bytes!r} is not an integer byte count")
        if absolute <= 0 or absolute > production_memory_max:
            raise ResourceCapRefused(
                "resource_cap_absolute_refused: absolute MemoryMax must be positive and "
                f"at or below the production cap ({production_memory_max} bytes, "
                f"hardcoded ceiling {HARDCODED_MEMORY_MAX_BYTES} bytes); it exists only for forced-exceedance tests")
    return {
        "ram_total_bytes": res["ram_total_bytes"],
        "cpu_total_cores": res["cpu_total_cores"],
        "ram_fraction": ram_fraction,
        "cpu_fraction": cpu_fraction,
        "production_memory_max_bytes": production_memory_max,
        "absolute_memory_max_bytes": absolute,
        "memory_max_bytes": absolute if absolute is not None else production_memory_max,
        "memory_swap_max_bytes": 0,
        # Portée corrigée (revérification r42, 21 déc. 2026) : ``cpu_fraction``
        # est une fraction de la CAPACITÉ TOTALE détectée au démarrage
        # (sched_getaffinity), pas une fraction d'un cœur. La quota systemd
        # est donc ``cpu_fraction × cpu_total_cores × 100 %`` (échelle
        # systemd : 100 % = un cœur) — soit 0,5 × 4 = 200 % sur 4 cœurs, et
        # non 50 % (0,5 cœur). L'ancienne conversion faisait tourner les runs
        # à CPU moyen ~12,5 % de la capacité (0,5 cœur), soit ~4× sous
        # l'enveloppe ≤ 50 % publiée, et gonflait le temps mural de ~4× :
        # c'est cette conversion, et non le contenu des runs, qui rendait
        # la porte ≤ 60 s impossible. Le plafond (fraction ≤ 0,5) et sa
        # sémantique « ≤ 50 % de la capacité totale » sont inchangés ;
        # ``cpu_quota_cores`` devient ``cpu_fraction × cpu_total_cores`` et
        # le superviseur compare à cette même grandeur.
        "cpu_quota_percent_systemd": _quota_percent(cpu_fraction * res["cpu_total_cores"]),
        "cpu_quota_cores": cpu_fraction * res["cpu_total_cores"],
        "cpu_fraction_of_total_systemd_path": cpu_fraction / max(1, res["cpu_total_cores"]),
    }


def _env_value(name):
    return os.environ.get(_ENV_PREFIX + name, "").strip() or None


def resolve_mode(explicit=None):
    forced = _env_value("FORCE_SUPERVISOR")
    raw = explicit or _env_value("MODE") or ("supervisor" if forced and forced.lower() in ("1", "true", "yes", "on") else "auto")
    mode = str(raw).lower()
    if mode not in ("auto", "systemd", "supervisor"):
        raise ResourceCapRefused(f"resource_cap_mode_refused: mode={raw!r} not in auto|systemd|supervisor")
    return mode


def systemd_available(timeout=PROBE_TIMEOUT_SECONDS):
    """Real probe: ``systemd-run --user --scope`` running ``true`` under a tiny cap."""
    binary = shutil.which("systemd-run")
    if not binary:
        return False, "systemd-run binary not found on PATH"
    try:
        proc = subprocess.run(
            [binary, "--user", "--scope", "-p", "MemoryMax=134217728",
             "-p", "MemorySwapMax=0", "-p", "CPUQuota=50%", "--", "true"],
            capture_output=True, text=True, timeout=timeout)
    except (OSError, subprocess.TimeoutExpired) as exc:
        return False, f"systemd-run probe failed to run: {exc}"
    detail = (proc.stderr or proc.stdout or "").strip().splitlines()
    return proc.returncode == 0, (detail[0][:200] if detail else f"exit {proc.returncode}")


def _tree_pids(root_pid):
    children = {}
    try:
        entries = os.listdir("/proc")
    except OSError:
        return [root_pid]
    for entry in entries:
        if not entry.isdigit():
            continue
        try:
            stat = Path(f"/proc/{entry}/stat").read_text(encoding="utf-8", errors="replace")
            rest = stat.rsplit(")", 1)[-1].split()
            ppid = int(rest[1])
        except (OSError, ValueError, IndexError):
            continue
        children.setdefault(ppid, []).append(int(entry))
    seen, stack = [], [root_pid]
    while stack:
        pid = stack.pop()
        if pid in seen:
            continue
        seen.append(pid)
        stack.extend(children.get(pid, []))
    return seen


def _sample_tree(root_pid):
    """(ram_bytes, cpu_seconds) over the tree, or None if the root vanished."""
    ticks = os.sysconf("SC_CLK_TCK") or 100
    ram = cpu_ticks = 0
    found = False
    for pid in _tree_pids(root_pid):
        try:
            status = Path(f"/proc/{pid}/status").read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        values = {}
        for line in status.splitlines():
            parts = line.split()
            if len(parts) >= 2 and parts[0] in ("VmRSS:", "VmSwap:"):
                try:
                    values[parts[0]] = int(parts[1]) * 1024
                except ValueError:
                    pass
        try:
            stat = Path(f"/proc/{pid}/stat").read_text(encoding="utf-8", errors="replace")
            rest = stat.rsplit(")", 1)[-1].split()
            cpu_ticks += int(rest[11]) + int(rest[12])  # utime+stime (fields 14,15)
            found = True
        except (OSError, ValueError, IndexError):
            continue
        ram += values.get("VmRSS:", 0) + values.get("VmSwap:", 0)
    return (ram, cpu_ticks / ticks) if found else None


def _cgroup_dir(root_pid, unit):
    for pid in _tree_pids(root_pid):
        try:
            text = Path(f"/proc/{pid}/cgroup").read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        for line in text.splitlines():
            path = line.rsplit(":", 1)[-1] if ":" in line else ""
            if unit and path.endswith("/" + unit):
                return Path("/sys/fs/cgroup") / path.lstrip("/")
    return None


def _cgroup_dir_via_systemctl(unit):
    try:
        proc = subprocess.run(["systemctl", "--user", "show", unit,
                               "-p", "ControlGroup", "--value"],
                              capture_output=True, text=True, timeout=2)
    except (OSError, subprocess.TimeoutExpired):
        return None
    if proc.returncode != 0:
        return None
    rel = proc.stdout.strip()
    if not rel:
        return None
    directory = Path("/sys/fs/cgroup") / rel.lstrip("/")
    return directory if directory.is_dir() else None


def _scope_result(unit):
    try:
        proc = subprocess.run(["systemctl", "--user", "show", unit,
                               "-p", "Result", "--value"],
                              capture_output=True, text=True, timeout=2)
    except (OSError, subprocess.TimeoutExpired):
        return None
    result = proc.stdout.strip() if proc.returncode == 0 else ""
    return result or None


def _cgroup_meaningful(cgroup):
    return bool(cgroup) and (cgroup.get("memory_peak_bytes") is not None
                             or cgroup.get("memory_current_bytes") is not None
                             or cgroup.get("memory_events"))


def _read_int_file(path):
    try:
        raw = path.read_text(encoding="utf-8").strip()
        return None if raw == "max" else int(raw)
    except (OSError, ValueError):
        return None


def _read_cgroup(directory):
    if directory is None:
        return None
    events, cpu_stat = {}, {}
    try:
        for line in (directory / "memory.events").read_text(encoding="utf-8").splitlines():
            parts = line.split()
            if len(parts) == 2:
                try:
                    events[parts[0]] = int(parts[1])
                except ValueError:
                    pass
    except OSError:
        pass
    try:
        for line in (directory / "cpu.stat").read_text(encoding="utf-8").splitlines():
            parts = line.split()
            if len(parts) == 2:
                try:
                    cpu_stat[parts[0]] = int(parts[1])
                except ValueError:
                    pass
    except OSError:
        pass
    return {
        "path": str(directory),
        "memory_current_bytes": _read_int_file(directory / "memory.current"),
        "memory_peak_bytes": _read_int_file(directory / "memory.peak"),
        "memory_events": events,
        "cpu_usage_usec": cpu_stat.get("usage_usec"),
        "cpu_throttled_usec": cpu_stat.get("throttled_usec"),
        "cpu_nr_throttled": cpu_stat.get("nr_throttled"),
    }


def _terminate(proc, term_grace, unit=None):
    """SIGTERM (group, or scope unit) then bounded SIGKILL; returns how it ended."""
    if unit:
        try:
            subprocess.run(["systemctl", "--user", "stop", unit],
                           capture_output=True, timeout=5)
        except (OSError, subprocess.TimeoutExpired):
            pass
    try:
        os.killpg(proc.pid, signal.SIGTERM)
    except (ProcessLookupError, PermissionError, OSError):
        pass
    try:
        proc.wait(timeout=max(0.1, term_grace))
        return "terminated_after_sigterm"
    except subprocess.TimeoutExpired:
        pass
    try:
        os.killpg(proc.pid, signal.SIGKILL)
    except (ProcessLookupError, PermissionError, OSError):
        pass
    try:
        proc.wait(timeout=5)
    except subprocess.TimeoutExpired:
        pass
    return "killed_after_sigkill"


def run_bounded(command, *, mode=None, ram_fraction=None, cpu_fraction=None,
                absolute_memory_max_bytes=None, poll_interval=None,
                term_grace_seconds=None, timeout_seconds=None, heavy=True,
                label="bounded-run", run_dir=None, keep=False, proof=False,
                cwd=None, env=None, time_ceiling_seconds=None,
                size_ceiling_bytes=None):
    """Run ``command`` under the RAM/CPU caps; return the metrics dict.

    Raises :class:`ResourceCapRefused` before launch for over-limit or
    invalid configuration, or when the systemd path was declared but is
    unavailable.  Never relaunches the command.
    """
    if not command:
        raise ResourceCapRefused("resource_cap_refused: empty command")
    command = [str(part) for part in command]
    if "/" not in command[0] and shutil.which(command[0]) is None:
        raise ResourceCapRefused(f"resource_cap_refused: command not found: {command[0]}")
    resolved_mode = resolve_mode(mode)
    if ram_fraction is None and _env_value("RAM_FRACTION"):
        ram_fraction = _env_value("RAM_FRACTION")
    if cpu_fraction is None and _env_value("CPU_FRACTION"):
        cpu_fraction = _env_value("CPU_FRACTION")
    if absolute_memory_max_bytes is None and _env_value("MEMORY_MAX_BYTES"):
        absolute_memory_max_bytes = _env_value("MEMORY_MAX_BYTES")
    if poll_interval is None and _env_value("POLL_INTERVAL_SECONDS"):
        poll_interval = _env_value("POLL_INTERVAL_SECONDS")
    if term_grace_seconds is None and _env_value("TERM_GRACE_SECONDS"):
        term_grace_seconds = _env_value("TERM_GRACE_SECONDS")
    if timeout_seconds is None and _env_value("TIMEOUT_SECONDS"):
        timeout_seconds = _env_value("TIMEOUT_SECONDS")
    # Plafonds temps/taille opposables (chantier 43) : configuration
    # argument/env ; un relevage au-delà de 60 s / 25 Mio pour un run
    # lourd est refusé ici, avant tout lancement.  Le plafond temps
    # effectif borne aussi le timeout du superviseur (arrêt nommé
    # ``timeout_exceeded`` à son échéance), sans jamais relever un
    # timeout explicite plus court.
    if time_ceiling_seconds is None and _env_value("TIME_CEILING_SECONDS"):
        time_ceiling_seconds = _env_value("TIME_CEILING_SECONDS")
    if size_ceiling_bytes is None and _env_value("SIZE_CEILING_BYTES"):
        size_ceiling_bytes = _env_value("SIZE_CEILING_BYTES")
    eff_time_ceiling, eff_size_ceiling = validate_budget_ceilings(
        time_ceiling_seconds=time_ceiling_seconds,
        size_ceiling_bytes=size_ceiling_bytes, heavy=heavy)
    caps = compute_caps(
        ram_fraction=DEFAULT_FRACTION if ram_fraction is None else ram_fraction,
        cpu_fraction=DEFAULT_FRACTION if cpu_fraction is None else cpu_fraction,
        absolute_memory_max_bytes=absolute_memory_max_bytes, heavy=heavy)
    try:
        poll = DEFAULT_POLL_INTERVAL_SECONDS if poll_interval is None else float(poll_interval)
        grace = DEFAULT_TERM_GRACE_SECONDS if term_grace_seconds is None else float(term_grace_seconds)
        if timeout_seconds is not None:
            timeout_seconds = float(timeout_seconds)
    except (TypeError, ValueError):
        raise ResourceCapRefused("resource_cap_invalid_timing: poll/grace/timeout must be numeric seconds")
    if heavy:
        # Le timeout effectif ne dépasse jamais le plafond temps du
        # run lourd ; un plafond abaissé en test borne donc l'arrêt.
        timeout_seconds = eff_time_ceiling if timeout_seconds is None \
            else min(timeout_seconds, eff_time_ceiling)
    poll_requested = poll
    poll = min(max(poll, 0.05), MAX_POLL_INTERVAL_SECONDS)
    mechanism = "supervisor"
    probe_detail = None
    unit = None
    if resolved_mode in ("auto", "systemd"):
        available, probe_detail = systemd_available()
        if available:
            mechanism = "systemd-run-scope"
        elif resolved_mode == "systemd":
            raise ResourceCapRefused(
                "resource_cap_systemd_unavailable: systemd path declared "
                f"(mode=systemd) but unavailable ({probe_detail}); refusing "
                "instead of launching uncapped or claiming a cgroup guarantee")

    stamp = time.strftime("%Y%m%dT%H%M%S", time.localtime())
    unit = f"anamu-{re.sub(r'[^A-Za-z0-9_-]+', '-', label).strip('-_')[:40]}-{stamp}-{os.getpid()}.scope"
    argv = command
    if mechanism == "systemd-run-scope":
        argv = ["systemd-run", "--user", "--scope", f"--unit={unit}",
                "-p", f"MemoryMax={caps['memory_max_bytes']}",
                "-p", f"MemorySwapMax={caps['memory_swap_max_bytes']}",
                "-p", f"CPUQuota={caps['cpu_quota_percent_systemd']}", "--", *command]

    workspace = None
    if run_dir is not None:
        metrics_dir = Path(run_dir)
        metrics_dir.mkdir(parents=True, exist_ok=True)
    else:
        workspace = RunWorkspace(label=label, keep=keep or proof)
        metrics_dir = workspace.create()

    started = datetime.now(timezone.utc).isoformat()
    t0 = time.monotonic()
    proc = subprocess.Popen(argv, cwd=cwd, env=env, start_new_session=True)
    if mechanism == "systemd-run-scope":
        # The scope (and thus its cgroup) is created before the child
        # execs; resolve its path promptly so even a fast OOM death
        # leaves a readable memory.peak behind.
        resolve_deadline = time.monotonic() + 2.0
        while time.monotonic() < resolve_deadline and proc.poll() is None:
            cgroup_dir = _cgroup_dir(proc.pid, unit) or _cgroup_dir_via_systemctl(unit)
            if cgroup_dir is not None:
                break
            time.sleep(0.02)
    peak_ram, scope_peak, peak_interval_cpu = 0, 0, 0.0
    cpu_seconds, prev_cpu, prev_t = 0.0, None, t0
    cgroup = None
    if mechanism != "systemd-run-scope":
        cgroup_dir = None
    stop_reason, termination = None, None
    samples = 0
    poll_error = None
    try:
        while True:
            rc = proc.poll()
            if mechanism == "systemd-run-scope":
                if cgroup_dir is None:
                    cgroup_dir = (_cgroup_dir(proc.pid, unit)
                                  or _cgroup_dir_via_systemctl(unit))
                read_now = _read_cgroup(cgroup_dir)
                if _cgroup_meaningful(read_now):
                    cgroup = read_now
                    scope_peak = max(scope_peak,
                                     read_now.get("memory_peak_bytes") or 0,
                                     read_now.get("memory_current_bytes") or 0)
            sample = _sample_tree(proc.pid)
            if sample is not None:
                samples += 1
                ram_now, cpu_now = sample
                cpu_seconds = max(cpu_seconds, cpu_now)
                now = time.monotonic()
                if prev_cpu is not None and now > prev_t:
                    peak_interval_cpu = max(peak_interval_cpu, max(0.0, cpu_now - prev_cpu) / (now - prev_t))
                prev_cpu, prev_t = cpu_now, now
                peak_ram = max(peak_ram, ram_now)
                if mechanism == "systemd-run-scope":
                    if cgroup_dir is None:
                        cgroup_dir = (_cgroup_dir(proc.pid, unit)
                                      or _cgroup_dir_via_systemctl(unit))
                    read_now = _read_cgroup(cgroup_dir)
                    if _cgroup_meaningful(read_now):
                        cgroup = read_now
                    if cgroup and cgroup.get("memory_peak_bytes"):
                        scope_peak = max(scope_peak, cgroup["memory_peak_bytes"])
                    if cgroup and cgroup.get("memory_current_bytes"):
                        scope_peak = max(scope_peak, cgroup["memory_current_bytes"])
                elapsed = now - t0
                if timeout_seconds is not None and elapsed > float(timeout_seconds):
                    stop_reason = "timeout_exceeded"
                elif ram_now > caps["memory_max_bytes"] and mechanism == "supervisor":
                    stop_reason = "cap_ram_exceeded"
                elif elapsed >= 1.0 and cpu_seconds / elapsed > caps["cpu_quota_cores"] * 1.2 \
                        and mechanism == "supervisor":
                    stop_reason = "cap_cpu_exceeded"
                elif mechanism == "systemd-run-scope" and cgroup \
                        and cgroup.get("memory_events", {}).get("oom_kill", 0) > 0:
                    stop_reason = "scope_oom"
            if stop_reason:
                termination = _terminate(proc, grace, unit if mechanism == "systemd-run-scope" else None)
                break
            if rc is not None:
                break
            elapsed_so_far = time.monotonic() - t0
            time.sleep(0.05 if elapsed_so_far < 2.0 else poll)
    except Exception as exc:  # supervisor failure must still stop the child
        poll_error = f"{type(exc).__name__}: {exc}"
        termination = _terminate(proc, grace, unit if mechanism == "systemd-run-scope" else None)
        stop_reason = stop_reason or "supervisor_error"
    wall = time.monotonic() - t0
    try:
        final_rc = proc.wait(timeout=5)
    except subprocess.TimeoutExpired:
        termination = _terminate(proc, grace, unit if mechanism == "systemd-run-scope" else None)
        final_rc = proc.poll()
    if mechanism == "systemd-run-scope":
        if cgroup_dir is None:
            cgroup_dir = _cgroup_dir(proc.pid, unit) or _cgroup_dir_via_systemctl(unit)
        final_cgroup = _read_cgroup(cgroup_dir)
        if _cgroup_meaningful(final_cgroup):
            cgroup = final_cgroup
            scope_peak = max(scope_peak, final_cgroup.get("memory_peak_bytes") or 0)
        elif cgroup and cgroup.get("memory_peak_bytes"):
            scope_peak = max(scope_peak, cgroup["memory_peak_bytes"])
    if mechanism == "systemd-run-scope" and scope_peak:
        peak_ram = scope_peak
    scope_result = _scope_result(unit) if mechanism == "systemd-run-scope" else None
    if stop_reason:
        status = stop_reason
    elif mechanism == "systemd-run-scope" and (
            scope_result == "oom-kill"
            or (cgroup and cgroup.get("memory_events", {}).get("oom_kill", 0) > 0)
            or (final_rc in (-9, 137) and scope_peak >= 0.8 * caps["memory_max_bytes"])):
        status = "scope_oom"
    elif final_rc == 0:
        status = "ok"
    else:
        status = "failed"
    result = {
        "event": "resource_capped_run",
        "command": command,
        "mechanism": mechanism,
        "mechanism_declared": resolved_mode,
        "kernel_enforced": mechanism == "systemd-run-scope",
        "supervision_only": mechanism == "supervisor",
        "caps": caps,
        "poll_interval_seconds": poll,
        "poll_interval_requested_seconds": poll_requested,
        "term_grace_seconds": grace,
        "timeout_seconds": timeout_seconds,
        "budget_time_ceiling_seconds": eff_time_ceiling,
        "budget_size_ceiling_bytes": eff_size_ceiling,
        "wall_seconds": round(wall, 4),
        "exit_code": final_rc,
        "status": status,
        "stop_reason": stop_reason,
        "termination": termination,
        "peak_ram_bytes": int(peak_ram),
        "peak_ram_source": ("scope memory.peak/memory.current sampled" if scope_peak
                            else "tree VmRSS+VmSwap sampled"),
        "peak_ram_within_cap": bool(peak_ram <= caps["memory_max_bytes"]),
        "cpu_seconds": round(cpu_seconds, 4),
        "mean_cpu_cores": round(cpu_seconds / wall, 4) if wall > 0 else 0.0,
        "peak_interval_cpu_cores": round(peak_interval_cpu, 4),
        "cpu_fraction_of_total_mean": round((cpu_seconds / wall) / caps["cpu_total_cores"], 4) if wall > 0 else 0.0,
        "samples": samples,
        "child_pid": proc.pid,
        "systemd": {"unit": unit if mechanism == "systemd-run-scope" else None,
                    "result": scope_result,
                    "probe": probe_detail, "cgroup": cgroup},
        "supervisor_error": poll_error,
        "started_at": started,
        "pid": os.getpid(),
    }
    metrics_path = metrics_dir / "resource-caps.json"
    try:
        metrics_path.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        result["metrics_path"] = str(metrics_path)
    except OSError as exc:
        result["metrics_path"] = None
        result["metrics_write_error"] = f"{type(exc).__name__}: {exc}"
    print(json.dumps({k: result[k] for k in
                      ("event", "mechanism", "status", "exit_code", "peak_ram_bytes",
                       "mean_cpu_cores", "wall_seconds", "metrics_path")},
                     ensure_ascii=False), file=sys.stderr, flush=True)
    if workspace is not None:
        if proof:
            workspace.mark_proof("resource-caps.json")
        result["workspace"] = workspace.close()
    return result


def _status_exit_code(result):
    return {"ok": result["exit_code"] or 0, "cap_ram_exceeded": EXIT_CAP_RAM,
            "cap_cpu_exceeded": EXIT_CAP_CPU, "scope_oom": 137,
            "timeout_exceeded": EXIT_TIMEOUT, "supervisor_error": 125,
            "failed": result["exit_code"] if result["exit_code"] not in (None, 0) else 1}.get(
                result["status"], 1)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--mode", choices=("auto", "systemd", "supervisor"))
    parser.add_argument("--ram-fraction", type=float)
    parser.add_argument("--cpu-fraction", type=float)
    parser.add_argument("--memory-max-bytes", type=int)
    parser.add_argument("--poll-interval", type=float)
    parser.add_argument("--term-grace-seconds", type=float)
    parser.add_argument("--timeout-seconds", type=float)
    parser.add_argument("--time-ceiling-seconds", type=float,
                        help="Plafond temps mural (défaut 60 s ; env ANAMU_RESOURCE_TIME_CEILING_SECONDS) ; tout relevage au-delà pour un run lourd est refusé avant lancement")
    parser.add_argument("--size-ceiling-bytes", type=int,
                        help="Plafond taille du rapport par défaut (défaut 26214400 o = 25 Mio ; env ANAMU_RESOURCE_SIZE_CEILING_BYTES) ; tout relevage au-delà pour un run lourd est refusé avant lancement")
    parser.add_argument("--label", default="bounded-run")
    parser.add_argument("--run-dir")
    parser.add_argument("--keep", action="store_true")
    parser.add_argument("--proof", action="store_true")
    parser.add_argument("--not-heavy", action="store_true")
    parser.add_argument("command", nargs=argparse.REMAINDER)
    args = parser.parse_args(argv)
    command = args.command[1:] if args.command[:1] == ["--"] else args.command
    if not command:
        parser.error("a command is required after --")
    try:
        result = run_bounded(
            command, mode=args.mode, ram_fraction=args.ram_fraction,
            cpu_fraction=args.cpu_fraction,
            absolute_memory_max_bytes=args.memory_max_bytes,
            poll_interval=args.poll_interval, term_grace_seconds=args.term_grace_seconds,
            timeout_seconds=args.timeout_seconds, heavy=not args.not_heavy,
            time_ceiling_seconds=args.time_ceiling_seconds,
            size_ceiling_bytes=args.size_ceiling_bytes,
            label=args.label, run_dir=args.run_dir, keep=args.keep, proof=args.proof)
    except ResourceCapRefused as exc:
        print(json.dumps({"event": "resource_cap_refused", "detail": str(exc)}, ensure_ascii=False),
              file=sys.stderr)
        return EXIT_REFUSED
    return _status_exit_code(result)


if __name__ == "__main__":
    raise SystemExit(main())
