#!/usr/bin/env python3
"""Lance le vrai moteur d'analyse (analyse-piece) sur les 50 morceaux aveugles.
Sorties dans analysis/.cache/moteur50/<code>/ (traits.json + report.md),
serialisees (runs lourds bornes par le moteur), checkpoint par chanson,
log horodate dans .tmp-vague3/moteur50.log."""
import json
import os
import subprocess
import time
from pathlib import Path

RACINE = Path(__file__).resolve().parents[3]
MAPPING = RACINE / ".tmp-vague3/llm43_mapping.json"
BANQUE = Path.home() / "projects/anamu-data/pop/banque-1000/midi"
SORTIE = RACINE / "analysis/.cache/moteur50"
LOCK = RACINE / "analysis/.cache/heavy-lock"


def main():
    mapping = json.loads(MAPPING.read_text(encoding="utf-8"))
    codes = sorted(mapping)
    env = {**os.environ, "PYTHONPATH": str(RACINE / "analysis")}
    print(f"moteur sur {len(codes)} morceaux...", flush=True)
    for n, code in enumerate(codes, 1):
        out = SORTIE / code
        out.mkdir(parents=True, exist_ok=True)
        if (out / "traits.json").exists():
            print(f"[{n}/50] {code} DEJA_FAIT", flush=True)
            continue
        midi = BANQUE / f"{mapping[code]['source_id']}.mid"
        if not midi.exists():
            print(f"[{n}/50] {code} MIDI_ABSENT", flush=True)
            continue
        print(f"[{n}/50] {code} DEBUT {time.strftime('%H:%M:%S')}", flush=True)
        t0 = time.time()
        proc = subprocess.run(
            ["python3", "-m", "anamu_analysis.cli", "analyse-piece", str(midi),
             "--format", "both", "--out", str(out), "--heavy-lock-dir", str(LOCK),
             "--resource-ram-fraction", "0.26"],
            env=env, capture_output=True, text=True, timeout=400)
        duree = round(time.time() - t0, 1)
        if proc.returncode == 0 and (out / "traits.json").exists():
            print(f"[{n}/50] {code} FINI en {duree}s", flush=True)
        else:
            derniere = (proc.stderr or proc.stdout).strip().splitlines()[-1][:200] if (proc.stderr or proc.stdout) else "?"
            print(f"[{n}/50] {code} ERREUR apres {duree}s: {derniere}", flush=True)
    print("BATCH MOTEUR TERMINE", flush=True)


if __name__ == "__main__":
    main()
