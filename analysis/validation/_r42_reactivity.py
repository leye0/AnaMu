"""Sonde de réactivité pendant un run lourd (chantier r42, validation dédiée).

Lancé sous la même enveloppe que le run mesuré (processus père du script
budget, même session) : échantillonne /proc/loadavg et /proc/vmstat
(pswpin/pswpout cumulés), mesure la latence d'une commande légère bornée
(/usr/bin/true, timeout 2 s) à chaque intervalle, et journalise tout dans
le JSON de métriques du run. Ne lance aucune analyse.
"""
import json
import os
import subprocess
import sys
import time

root = sys.argv[1]
probe_path = os.path.join(root, "reactivity-probe.json")
started = time.time()


def counters():
    vals = {}
    try:
        for line in open("/proc/vmstat"):
            p = line.split()
            if len(p) == 2 and p[0] in ("pswpin", "pswpout"):
                vals[p[0]] = int(p[1])
    except OSError:
        pass
    return vals


def loadavg():
    try:
        p = open("/proc/loadavg").read().split()
        return {"load1": float(p[0]), "load5": float(p[1]), "load15": float(p[2]),
                "running": int(p[3].split("/")[0]), "procs": int(p[3].split("/")[1])}
    except (OSError, ValueError, IndexError):
        return {}


def dump(samples, base):
    cur = counters()
    out = {"samples": samples, "vmstat_start": base, "vmstat_end": cur,
           "pswpin_delta_pages": cur.get("pswpin", 0) - base.get("pswpin", 0),
           "pswpout_delta_pages": cur.get("pswpout", 0) - base.get("pswpout", 0),
           "ended_at": time.time()}
    with open(probe_path, "w") as fh:
        json.dump(out, fh, indent=1)


base = counters()
samples = []
try:
    while True:
        t0 = time.monotonic()
        lat = None
        try:
            subprocess.run(["true"], timeout=2)
            lat = round((time.monotonic() - t0) * 1000.0, 1)
        except (OSError, subprocess.TimeoutExpired):
            lat = None
        samples.append({"t_rel_s": round(time.time() - started, 1),
                        "true_latency_ms": lat, "loadavg": loadavg()})
        if len(samples) % 4 == 0:
            dump(samples, base)
        if os.path.exists(os.path.join(root, "probe.stop")):
            break
        time.sleep(10)
finally:
    dump(samples, base)
