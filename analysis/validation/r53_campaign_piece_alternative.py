"""R53 — Pièce contemporaine alternative complète, commande unique chronométrée.

Commande unique bornée (spec r53-structure-alternative-commande) :

    timeout 900 python3 analysis/validation/r53_campaign_piece_alternative.py --timing-only
    timeout 900 python3 analysis/validation/r53_campaign_piece_alternative.py            # complète + publication
    timeout 300 python3 analysis/validation/r53_campaign_piece_alternative.py --verify-only
    timeout 300 python3 analysis/validation/r53_campaign_piece_alternative.py --countercase

``compose()`` (Intent structuré ``no_llm=True``, aucun réseau — campagne par
défaut en Intent structuré sans LLM ; Intent LLM séparé si présent, hors
budget symbolique), seed 53, un seul run lourd séquentiel (sous-processus
worker, threads bornés à 1, timeout explicite 600 s), sorties sous
``$TMPDIR`` puis copies uniques committées dans
``analysis/examples/r53-piece-alternative/``.

Pièce : forme contemporaine alternative nommée au plan
(intro/couplet/refrain/bridge/solo/outro, paramètre additif
``structure_alternative``) avec métriques changeantes fonctionnelles par
section relues aux signatures MIDI (4/4 → 3/4 → 6/8 → 4/4), ruptures nommées
aux frontières (fill avant refrain, métrique bridge/solo/outro) relues aux
positions MIDI, densités par section publiées et recalculées depuis les
octets ; basse gouvernante composée en premier (r53, ligne complète par
mesure), batterie complète canal 9, voix + 2 guitares à rôles alternés,
subtilités écrites relues au MIDI (dépendances r53 livrées). Le gabarit
classique (``song``) reste disponible hors de cette pièce.

Budgets publiés inchangés (``anamu.composition-time-budgets/2``, r43/r44/r46) :
plan ≤10 s, symbolique par paliers de créneaux, critique ≤30 s, façade
≤60 s, audio ≤20 s, conversions Timidity ≤20 s/conversion, réanalyse ≤60 s
(hors symbolique, enveloppe ≤50 % RAM/CPU chantier 42/43). Temps réels par
étape et total bout-en-bout publiés dans le run-report ; tout dépassement
est un échec nommé, jamais une relance manuelle de la commande.

Modes :
- ``--timing-only`` (défaut de la validation spec) : génération complète
  bornée sans audio (``skip_reanalyse`` + ``audio_engine="none"`` quand
  supporté, sinon ``midi`` sans publication audio), temps par étape publiés,
  densités + signatures métriques relues au MIDI produit, aucun artefact
  de pièce committé (sorties sous ``$TMPDIR`` purgées) ;
- (défaut sans flag) : pièce complète avec audio Timidity, publication des
  copies uniques (plan, MIDI type 1, MusicXML, mix WAV, run-report) ;
- ``--verify-only`` : relecture bornée des artefacts committés (aucun run
  lourd), code 0 ssi tous les contrôles passent ;
- ``--countercase`` : contre-cas rouges nommés rejoués en mémoire.
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import io
import json
import os
import statistics
import shutil
import subprocess
import sys
import time
from fractions import Fraction
from pathlib import Path
from typing import Any, Mapping

HERE = Path(__file__).resolve()
ANALYSIS = HERE.parents[1]
REPO = ANALYSIS.parent
sys.path.insert(0, str(ANALYSIS))
sys.path.insert(0, str(HERE.parent))
TMP_ROOT = Path(os.environ.get(
    "TMPDIR", "/mnt/new-home/leon-linux/home/leon/projects/devagent/data/tmp"))
TMP = TMP_ROOT / "r53-campagne-piece-alternative"
OUT_ROOT = ANALYSIS / "examples" / "r53-piece-alternative"
OUT_MIDI = OUT_ROOT / "piece-alternative.mid"
OUT_WAV = OUT_ROOT / "mix.wav"
OUT_STEMS = OUT_ROOT / "stems"
OUT_XML = OUT_ROOT / "piece-alternative.musicxml"
OUT_PLAN = OUT_ROOT / "plan.json"
OUT_REPORT = OUT_ROOT / "run-report.json"
OUT_MD = OUT_ROOT / "campagne.md"
PRIOR_SUITE_FILES = [
    "analysis/examples/r52-samba/run-report.json",
    "analysis/examples/r52-jazz-blues/run-report.json",
    "analysis/examples/r52-rock/run-report.json",
    "analysis/examples/r52-moderne-film-voix/run-report.json",
    "analysis/examples/r52-classique/run-report.json",
    "analysis/examples/r51-rock/run-report.json",
    "analysis/examples/r51-jazz-blues/run-report.json",
    "analysis/examples/r51-samba/run-report.json",
    "analysis/examples/r51-moderne-classique/run-report.json",
]

SEED = 53
TIMEOUT_SECONDS = 600.0
CONVERSION_BUDGET_SECONDS = 20.0
PPQ = 480

INTENT = {
    "schema_version": "1.0",
    "style_frame": "piece contemporaine alternative r53, basse gouvernante, batterie, voix et guitares",
    "form": "song_alternative",
    "instrumentation": ["voice_soprano", "double_bass", "guitar", "guitar", "drums"],
    "duration": {"target_seconds": 60, "bars": 24},
    "tonality": {"tonic": "E", "mode": "minor"},
    "desired_motifs_traits": [],
    "constraints": [],
    "acceptance_criteria": [
        "structure contemporaine alternative nommee au plan (intro/couplet/refrain/bridge/solo/outro) avec densites par section publiees",
        "metriques changeantes fonctionnelles par section relues aux signatures et positions MIDI, ruptures nommees relues",
        "basse gouvernante complete publiee par mesure, batterie complete canal 9, voix + 2 guitares a roles alternes, subtilites ecrites relues au MIDI",
    ],
}


def _syllables(n: int, prefix: str) -> list[str]:
    return [f"{prefix}{i}" for i in range(n)]


def _lead(porte: str, voix: dict, g1: dict, g2: dict, **kw: Any) -> dict:
    d = {"porte": porte, "voix": voix, "guitare_rythmique": g1, "guitare_lead": g2}
    d.update(kw)
    return d


PLAN_PARAMETERS: dict[str, Any] = {
    "bars_per_section": 4,
    "bars_per_chord": 1,
    "tempo_bpm": 120,
    "meter_by_section": {
        "S1": {"numerator": 4, "denominator": 4},
        "S2": {"numerator": 4, "denominator": 4},
        "S3": {"numerator": 4, "denominator": 4},
        "S4": {"numerator": 3, "denominator": 4},
        "S5": {"numerator": 6, "denominator": 8},
        "S6": {"numerator": 4, "denominator": 4},
    },
    "bass_governing_by_section": {
        "S1": {"role": "pulse"}, "S2": {"role": "walking"},
        "S3": {"role": "ostinato_riff"}, "S4": {"role": "pedale"},
        "S5": {"role": "walking"}, "S6": {"role": "pulse"},
    },
    "lead_roles_by_section": {
        "S1": _lead("voix", {"etat": "lead", "syllabes": _syllables(24, "a")},
                    {"etat": "accompagnement"}, {"etat": "tacet"}),
        "S2": _lead("voix", {"etat": "lead", "syllabes": _syllables(24, "b")},
                    {"etat": "accompagnement"}, {"etat": "texture"}),
        "S3": _lead("riff_guitare_rythmique",
                    {"etat": "accompagnement", "syllabes": _syllables(16, "c")},
                    {"etat": "riff"}, {"etat": "tacet"}),
        "S4": _lead("voix", {"etat": "lead", "syllabes": _syllables(16, "d")},
                    {"etat": "accompagnement"}, {"etat": "texture"}),
        "S5": _lead("guitare_solo", {"etat": "tacet"}, {"etat": "tacet"},
                    {"etat": "lead"},
                    solo={"partie": "guitare_lead", "mode": "silence_autres"}),
        "S6": _lead("voix", {"etat": "lead", "syllabes": _syllables(24, "f")},
                    {"etat": "accompagnement"}, {"etat": "texture"}),
    },
    "figuration_by_section": {
        "S1": {"drums": "rock_intro"}, "S2": {"drums": "rock_couplet"},
        "S3": {"drums": "rock_refrain"}, "S4": {"drums": "rock_bridge"},
        "S5": {"drums": "rock_refrain"}, "S6": {"drums": "rock_intro"},
    },
    "structure_alternative": {
        "S1": {"nom": "intro", "densite": "sparse"},
        "S2": {"nom": "couplet", "densite": "moderate"},
        "S3": {"nom": "refrain", "densite": "dense", "rupture": "fill"},
        "S4": {"nom": "bridge", "densite": "sparse", "rupture": "metrique"},
        "S5": {"nom": "solo", "densite": "dense", "rupture": "metrique"},
        "S6": {"nom": "outro", "densite": "moderate", "rupture": "metrique"},
    },
}

EXPECTED_NAMES = ["intro", "couplet", "refrain", "bridge", "solo", "outro"]
EXPECTED_METERS = {"S1": (4, 4), "S2": (4, 4), "S3": (4, 4),
                   "S4": (3, 4), "S5": (6, 8), "S6": (4, 4)}


def _env() -> dict:
    env = dict(os.environ)
    env.setdefault("TMPDIR", str(TMP_ROOT))
    env["PYTHONPATH"] = str(ANALYSIS) + (
        os.pathsep + env["PYTHONPATH"] if env.get("PYTHONPATH") else "")
    env.pop("ANAMU_HEAVY_MAX_CONCURRENT", None)
    for var in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS",
                "NUMEXPR_NUM_THREADS"):
        env.setdefault(var, "1")
    return env


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _frac(value: Any) -> Fraction | None:
    if isinstance(value, (list, tuple)) and len(value) == 2:
        return Fraction(int(value[0]), int(value[1]))
    if isinstance(value, int):
        return Fraction(value)
    return None


def _worker(timing_only: bool) -> dict:
    from anamu.composition_product import compose

    out_dir = TMP / "piece"
    kwargs: dict[str, Any] = {
        "intent_data": dict(INTENT), "no_llm": True, "seed": SEED,
        "out_dir": out_dir,
        "plan_parameters": json.loads(json.dumps(PLAN_PARAMETERS)),
        "skip_reanalyse": True,
    }
    if timing_only:
        kwargs["audio_budget_seconds"] = 20.0
        # Pas de moteur audio déclaré : le chemin symbolique seul est
        # chronométré ; la conversion Timidity reste hors mode timing-only
        # (budget publié vérifié au mode complet via les conversions).
        kwargs["audio_engine"] = "none"
    else:
        kwargs["audio_engine"] = "midi"
    try:
        report = compose(**kwargs)
    except (TypeError, ValueError) as exc:
        # audio_engine="none" non supporté par cette version : repli nommé
        # sur le backend midi réel, toujours borné et chronométré.
        kwargs["audio_engine"] = "midi"
        report = compose(**kwargs)
        report["_fallback_audio_engine"] = f"{type(exc).__name__}: {exc}"
    return {"status": report.get("status"), "error": report.get("error"),
            "out_dir": str(out_dir), "timing_only": timing_only}


def _run_worker(timing_only: bool) -> dict:
    shutil.rmtree(TMP, ignore_errors=True)
    TMP.mkdir(parents=True, exist_ok=True)
    t0 = time.monotonic()
    try:
        proc = subprocess.run(
            [sys.executable, "-u", str(HERE), "--worker",
             "--timing-only" if timing_only else "--full"],
            env=_env(), cwd=str(REPO), capture_output=True, text=True,
            timeout=TIMEOUT_SECONDS)
        wall = round(time.monotonic() - t0, 3)
        payload = None
        for line in (proc.stdout or "").splitlines():
            line = line.strip()
            if line.startswith('{"r53camp":'):
                try:
                    payload = json.loads(line)["r53camp"]
                except ValueError:
                    payload = None
        src = TMP / "piece"

        def _load(name: str) -> dict:
            p = src / name
            return json.loads(p.read_text(encoding="utf-8")) if p.is_file() else {}

        return {"exit_code": proc.returncode, "worker_ok": payload is not None,
                "wall_seconds": wall, "stderr_tail": (proc.stderr or "")[-1200:],
                "payload": payload or {},
                "report": _load("run-report.json"), "plan": _load("plan.json"),
                "realisation": _load("realisation.json"),
                "rendu": _load("rapport-rendu.json"),
                "midi_present": (src / "composition.mid").is_file(),
                "wav_present": (src / "stems" / "mix.wav").is_file(),
                "src": src}
    except subprocess.TimeoutExpired:
        return {"exit_code": None, "worker_ok": False,
                "wall_seconds": round(time.monotonic() - t0, 3),
                "stderr_tail": f"timeout worker {TIMEOUT_SECONDS:g}s",
                "payload": {}, "report": {}, "plan": {}, "realisation": {},
                "rendu": {}, "midi_present": False, "wav_present": False,
                "src": TMP / "piece"}


def _read_midi_bytes(data: bytes) -> dict[str, Any]:
    import mido

    mf = mido.MidiFile(file=io.BytesIO(data))
    tracks: list[dict[str, Any]] = []
    sig_events: list[dict[str, Any]] = []
    for idx, track in enumerate(mf.tracks):
        name: str | None = None
        tick = 0
        notes: list[dict[str, Any]] = []
        touches: set[int] = set()
        channels: set[int] = set()
        programmes: list[dict[str, int]] = []
        on_stack: dict[tuple[int, int], list[int]] = {}
        for msg in track:
            tick += int(msg.time)
            if msg.type == "track_name":
                name = msg.name
            elif msg.type == "program_change":
                programmes.append({"tick": tick, "channel": int(msg.channel),
                                   "program": int(msg.program)})
            elif msg.type == "time_signature" and idx == 0:
                sig_events.append({"tick": tick, "numerator": int(msg.numerator),
                                   "denominator": int(msg.denominator)})
            elif msg.type == "note_on" and int(getattr(msg, "velocity", 0)) > 0:
                touches.add(int(msg.note))
                channels.add(int(msg.channel))
                on_stack.setdefault((int(msg.channel), int(msg.note)), []).append(
                    (tick, int(msg.velocity)))
            elif msg.type == "note_off" or (msg.type == "note_on"
                                            and int(getattr(msg, "velocity", 0)) == 0):
                stack = on_stack.get((int(msg.channel), int(msg.note))) or []
                if stack:
                    start, vel = stack.pop(0)
                    notes.append({"pitch": int(msg.note), "tick": int(start),
                                  "velocity": int(vel),
                                  "duree_ticks": int(tick - start),
                                  "canal": int(msg.channel)})
        tracks.append({"index": idx, "nom": name, "notes": notes,
                       "programmes": programmes,
                       "touches": sorted(touches), "canaux": sorted(channels)})
    return {"type": int(mf.type), "ppq": int(mf.ticks_per_beat),
            "pistes": tracks, "signatures": sig_events,
            "sha256": "sha256:" + hashlib.sha256(data).hexdigest(),
            "octets": len(data)}


def _read_midi_programs(data: bytes) -> dict[str, list[dict[str, int]]]:
    import mido

    mf = mido.MidiFile(file=io.BytesIO(data))
    out: dict[str, list[dict[str, int]]] = {}
    for track in mf.tracks:
        name = next((m.name for m in track if m.type == "track_name"), "sans_nom")
        tick = 0
        rows: list[dict[str, int]] = []
        for msg in track:
            tick += int(msg.time)
            if msg.type == "program_change":
                rows.append({"tick": tick, "channel": int(msg.channel),
                             "program": int(msg.program)})
        out[str(name)] = rows
    return out


def _prior_suites() -> dict[str, list[str]]:
    found: dict[str, list[str]] = {}

    def _walk(obj: Any, path: str) -> None:
        if isinstance(obj, Mapping):
            for k, v in obj.items():
                if k in ("suite_degrees", "suite_degres", "degres_suite", "flat_chord_labels") \
                        and isinstance(v, list) and v and all(isinstance(x, str) for x in v):
                    key = f"{path}/{k}"
                    if key not in found:
                        found[key] = [str(x) for x in v]
                _walk(v, f"{path}/{k}")
        elif isinstance(obj, list):
            for i, v in enumerate(obj):
                _walk(v, f"{path}[{i}]")

    for rel in PRIOR_SUITE_FILES:
        p = REPO / rel
        if p.is_file():
            try:
                _walk(json.loads(p.read_text(encoding="utf-8")), rel)
            except (OSError, ValueError):
                continue
    return found


def _sequence_ratio(a: list[str], b: list[str]) -> float:
    import difflib

    if not a or not b:
        return 0.0
    n = min(len(a), len(b))
    trunc = sum(1 for x, y in zip(a[:n], b[:n]) if x == y) / n if n else 0.0
    sm = difflib.SequenceMatcher(None, a, b).ratio()

    def _rel(x: list[str], y: list[str]) -> float:
        m = len(y)
        if not x or not y:
            return 0.0
        eq = 0
        for i, v in enumerate(x):
            j = round(i * (m - 1) / (len(x) - 1)) if len(x) > 1 else 0
            eq += int(v == y[j])
        return eq / len(x)

    return round(max(trunc, _rel(a, b), _rel(b, a), sm), 4)


def _pattern_diversity(realisation: dict, midi_info: dict, windows: dict) -> dict[str, Any]:
    metrics = realisation.get("metrics") or {}
    dp = metrics.get("drum_patterns") or {}
    drum_by_section: dict[str, Any] = {}
    for pid, blk in (dp.items() if isinstance(dp, Mapping) else []):
        for sid, sec in ((blk.get("patterns_by_section") or {}).items()
                         if isinstance(blk, Mapping) else []):
            drum_by_section[str(sid)] = {
                "pattern": sec.get("pattern"),
                "touches_gm1": sorted({int(h.get("touch")) for h in (sec.get("hits") or [])
                                       if isinstance(h, Mapping) and h.get("touch") is not None}),
                "hits": len(sec.get("hits") or []),
            }
    by_name = {str(t.get("nom") or ""): t for t in midi_info.get("pistes") or []}
    patterns_by_instrument: dict[str, Any] = {}
    for name, track in by_name.items():
        seqs = set()
        for sid in sorted(windows):
            lo, hi = windows[sid]
            seq = tuple(sorted((int(n["tick"]) - lo, int(n["pitch"]))
                               for n in track.get("notes") or []
                               if lo <= int(n["tick"]) < hi))
            seqs.add(seq)
        patterns_by_instrument[name] = {
            "patterns_distincts_par_section": len(seqs),
            "sections": sorted(windows.keys()),
        }
    total_onsets = len({int(n["tick"]) for t in midi_info.get("pistes") or []
                        for n in t.get("notes") or []})
    return {
        "batterie_par_section": drum_by_section,
        "patterns_par_instrument": patterns_by_instrument,
        "onsets_distincts_total": total_onsets,
        "events_par_partie": metrics.get("events_by_part") or {},
        "distinct_onsets_metriques": metrics.get("distinct_onsets"),
    }


def _read_midi(path: Path) -> dict[str, Any]:
    return _read_midi_bytes(path.read_bytes())


def _section_windows(plan: dict, realisation: dict, ppq: int) -> dict[str, tuple[int, int]]:
    """Bornes ticks par section depuis les créneaux publiés (fractions exactes)."""
    slots = realisation.get("slots") or []
    windows: dict[str, tuple[int, int]] = {}
    for slot in slots:
        sid = str(slot.get("section_id") or "")
        start = _frac(slot.get("start")) or Fraction(0)
        dur = _frac(slot.get("duration")) or Fraction(4)
        lo = int(start * ppq)
        hi = int((start + dur) * ppq)
        if sid in windows:
            windows[sid] = (min(windows[sid][0], lo), max(windows[sid][1], hi))
        else:
            windows[sid] = (lo, hi)
    if not windows:
        # Repli plan : cumul métrique par section (bars × quarts/mesure).
        cursor = Fraction(0)
        for sec in plan.get("sections") or []:
            sid = str(sec.get("section_id") or "")
            meter = (sec.get("meter") or {}) if isinstance(sec.get("meter"), Mapping) else {}
            num = int(meter.get("numerator") or 4)
            den = int(meter.get("denominator") or 4)
            bars = int(sec.get("bars") or 0)
            qpb = Fraction(num * 4, den)
            lo = int(cursor * ppq)
            cursor += qpb * bars
            windows[sid] = (lo, int(cursor * ppq))
    return windows


def _densities(plan: dict, realisation: dict, midi_info: dict) -> dict[str, Any]:
    """Densités par section recalculées depuis les octets MIDI (jamais recopiées)."""
    ppq = int(midi_info.get("ppq") or PPQ)
    windows = _section_windows(plan, realisation, ppq)
    bars_by_section = {str(s.get("section_id")): int(s.get("bars") or 0)
                       for s in plan.get("sections") or []}
    out: dict[str, Any] = {}
    for sid in sorted(windows):
        lo, hi = windows[sid]
        per_part: dict[str, int] = {}
        for t in midi_info.get("pistes") or []:
            nm = t.get("nom") or f"piste_{t.get('index')}"
            per_part[str(nm)] = sum(1 for n in t.get("notes") or []
                                    if lo <= int(n["tick"]) < hi)
        total = sum(per_part.values())
        bars = bars_by_section.get(sid) or 0
        out[sid] = {
            "bornes_ticks": [lo, hi],
            "mesures": bars,
            "note_on_total": total,
            "note_on_par_partie": per_part,
            "densite_par_mesure": round(total / bars, 4) if bars else None,
        }
    return out


def _step(report: dict, name: str) -> dict:
    return next((s for s in report.get("steps") or [] if s.get("step") == name), {})


def _timings(report: dict) -> dict[str, Any]:
    return {str(s.get("step")): {
        "status": s.get("status"), "wall_seconds": s.get("wall_seconds"),
        "budget_seconds": (s.get("budget") or {}).get("budget_seconds"),
        "within_budget": (s.get("budget") or {}).get("within_budget")}
        for s in report.get("steps") or []}


def _depasseurs(timings: dict) -> list[str]:
    return [f"{name}: {v['wall_seconds']}s > budget {v['budget_seconds']}s"
            for name, v in timings.items() if v.get("within_budget") is False]


def _aggregate(plan: dict, realisation: dict, midi_info: dict,
               report: dict) -> dict[str, Any]:
    traj = plan.get("harmonic_trajectory") or {}
    alt = traj.get("structure_alternative_r53") or {}
    alt_sections = list(alt.get("sections") or [])
    names = [str(r.get("nom") or "") for r in alt_sections]
    meters_plan = {str(r.get("section_id")): (int((r.get("meter") or {}).get("numerator") or 0),
                                              int((r.get("meter") or {}).get("denominator") or 0))
                   for r in alt_sections}
    ruptures = list(alt.get("ruptures") or [])
    densites = _densities(plan, realisation, midi_info)
    # Signatures MIDI : première piste, positions exactes en ticks.
    sigs = list(midi_info.get("signatures") or [])
    sig_by_tick = {int(s["tick"]): (int(s["numerator"]), int(s["denominator"]))
                   for s in sigs}
    ppq = int(midi_info.get("ppq") or PPQ)
    windows = _section_windows(plan, realisation, ppq)
    sig_at_section_start: dict[str, Any] = {}
    for sid, (lo, _hi) in sorted(windows.items()):
        # signature effective à la frontière : dernière signature <= lo
        eff = None
        for s in sigs:
            if int(s["tick"]) <= lo:
                eff = (int(s["numerator"]), int(s["denominator"]))
        sig_at_section_start[sid] = list(eff) if eff else None
    meter_changes_midi = [{"tick": t, "meter": list(m)} for t, m in sorted(sig_by_tick.items()) if t > 0]
    # Ruptures relues : métrique (signature au tick de frontière) + fill.
    by_name = {str(t.get("nom") or ""): t for t in midi_info.get("pistes") or []}
    drum_track = by_name.get("drums_1") or {}
    drum_notes = list(drum_track.get("notes") or [])
    rupture_relu: list[dict[str, Any]] = []
    for r in ruptures:
        sid = str(r.get("section_id") or "")
        lo = windows.get(sid, (0, 0))[0]
        declared = r.get("rupture_declaree")
        entry: dict[str, Any] = {
            "section_id": sid, "from_section_id": r.get("from_section_id"),
            "nom_from": r.get("nom_from"), "nom_to": r.get("nom_to"),
            "rupture_declaree": declared,
        }
        if r.get("meter_changed"):
            sig = sig_by_tick.get(lo)
            entry["rupture_metrique_relu_midi"] = (list(sig) == list(
                (meters_plan.get(sid) or (0, 0))) and sig is not None)
            entry["signature_midi_tick"] = lo
            entry["signature_midi"] = list(sig) if sig else None
        if declared == "fill":
            # fill relu : touches toms (41-50) dans la dernière mesure de la
            # section précédente (destination = frontière).
            prev_sid = str(r.get("from_section_id") or "")
            plo, phi = windows.get(prev_sid, (0, 0))
            prev_meter = EXPECTED_METERS.get(prev_sid, (4, 4))
            last_meas_ticks = int(Fraction(prev_meter[0] * 4, prev_meter[1]) * ppq)
            seg = [n for n in drum_notes
                   if phi - last_meas_ticks <= int(n["tick"]) < phi]
            toms = sorted({int(n["pitch"]) for n in seg if 41 <= int(n["pitch"]) <= 50})
            entry["fill_toms_derniere_mesure_precedente"] = toms
            entry["rupture_fill_relu_midi"] = bool(toms)
        rupture_relu.append(entry)
    # Densités déclarées vs relues : ordre sparse < moderate < dense publié,
    # comparaison des densités par mesure recalculées (jamais d'égalité exigée
    # avec la déclaration, seulement la publication des deux).
    dens_declared = {str(r.get("section_id")): r.get("densite_declaree")
                     for r in alt_sections}
    timings = _timings(report)
    gates = {
        "sections_nommees_completes": (names == EXPECTED_NAMES and alt.get("actif") is True),
        "metriques_plan_conformes": all(
            meters_plan.get(sid) == m for sid, m in EXPECTED_METERS.items()),
        "signatures_midi_par_section": all(
            sig_at_section_start.get(sid) == list(m)
            for sid, m in EXPECTED_METERS.items()),
        "changements_metrique_midi": sig_by_tick.get(windows.get("S4", (0, 0))[0]) == (3, 4)
        and sig_by_tick.get(windows.get("S5", (0, 0))[0]) == (6, 8)
        and sig_by_tick.get(windows.get("S6", (0, 0))[0]) == (4, 4),
        "ruptures_metrique_relu_midi": all(
            e.get("rupture_metrique_relu_midi") is True
            for e in rupture_relu if e.get("rupture_declaree") == "metrique"),
        "rupture_fill_relu_midi": all(
            e.get("rupture_fill_relu_midi") is True
            for e in rupture_relu if e.get("rupture_declaree") == "fill"),
        "densites_publiees_par_section": (
            set(densites.keys()) == {"S1", "S2", "S3", "S4", "S5", "S6"}
            and all(v.get("note_on_total", 0) > 0 and v.get("densite_par_mesure") is not None
                    for v in densites.values())),
        "midi_type1": int(midi_info.get("type") or 0) == 1,
        "batterie_canal9_touches": (
            sorted(drum_track.get("canaux") or []) == [9]
            and {36, 38, 42, 46} <= set(int(x) for x in (drum_track.get("touches") or []))),
    }
    # vélocités différenciées (dépendance subtilités) recalculées si piste présente
    vel_stats: dict[str, Any] = {}
    for t in midi_info.get("pistes") or []:
        vels = [int(n["velocity"]) for n in t.get("notes") or []]
        if vels:
            vel_stats[str(t.get("nom") or "?")] = {
                "min": min(vels), "mediane": float(statistics.median(vels)),
                "max": max(vels),
                "ecart_type": round(statistics.pstdev(vels), 4) if len(vels) > 1 else 0.0,
                "n": len(vels)}
    gates["velocites_non_uniformes"] = bool(vel_stats) and all(
        v["ecart_type"] > 0 for v in vel_stats.values())
    # --- pièce complète §2-§5 : basse/drum/subtilités relus au MIDI + §8 ---
    metrics = realisation.get("metrics") or {}
    bass_block = metrics.get("bass_gouvernante_r53") or {}
    bass_plan = bass_block.get("plan") or {}
    bass_track = by_name.get("double_bass_1") or {}
    bass_measures_pub = list(bass_plan.get("mesures") or [])
    bass_relu: list[dict[str, Any]] = []
    bass_concordant = True
    for bm in bass_measures_pub:
        sid = str(bm.get("slot_id") or "")
        lo = None
        for _s in realisation.get("slots") or []:
            if str(_s.get("slot_id")) == sid:
                _st = _frac(_s.get("start")) or Fraction(0)
                lo = int(_st * ppq)
                break
        if lo is None:
            sec_lo = windows.get(str(bm.get("section_id") or ""), (0, 0))[0]
            pos = int(bm.get("position_in_section") or 0)
            mtr = EXPECTED_METERS.get(str(bm.get("section_id") or ""), (4, 4))
            lo = sec_lo + pos * int(Fraction(mtr[0] * 4, mtr[1]) * ppq)
        hi = lo + int(Fraction((bm.get("beats") or 4)) * ppq) if bm.get("beats") else lo + 4 * ppq
        pitches_relu = sorted(int(n["pitch"]) for n in bass_track.get("notes") or []
                              if lo <= int(n["tick"]) < hi)
        pitches_sorted_pub = sorted(int(p) for p in (bm.get("pitches") or []))
        ok_b = pitches_relu == pitches_sorted_pub
        bass_concordant = bass_concordant and ok_b
        bass_relu.append({"slot_id": sid, "section_id": bm.get("section_id"),
                          "role": bm.get("role"), "motif": bm.get("motif"),
                          "pitches_publiees": bm.get("pitches"),
                          "pitches_relu_midi": pitches_relu,
                          "concordant": ok_b,
                          "transition": bm.get("transition")})
    subt_block = (metrics.get("subtilites_ecrites_r53") or {}).get("plan") or {}
    subt_parties = dict(((metrics.get("subtilites_ecrites_r53") or {}).get("parties") or {}))
    subt_track_of = {"voix": str(subt_parties.get("voix") or "voice_soprano_1"),
                     "guitare_lead": str(subt_parties.get("guitare_lead") or "guitar_2"),
                     "guitare_rythmique": str(subt_parties.get("guitare_rythmique") or "guitar_1"),
                     "basse": "double_bass_1"}
    foreign_relu: list[dict[str, Any]] = []
    for fo in subt_block.get("notes_etrangeres") or []:
        pos = _frac(fo.get("position"))
        tick = int(pos * ppq) if pos is not None else -1
        tname = subt_track_of.get(str(fo.get("partie") or ""), "")
        hit = any(int(n["tick"]) == tick and int(n["pitch"]) == int(fo.get("hauteur_etranger") or -1)
                  for n in (by_name.get(tname) or {}).get("notes") or [])
        foreign_relu.append({"id": fo.get("id"), "type": fo.get("type"),
                             "partie": fo.get("partie"), "tick": tick,
                             "hauteur_etranger": fo.get("hauteur_etranger"),
                             "relu_midi": bool(hit)})
    silences_relu: list[dict[str, Any]] = []
    for sil in subt_block.get("silences_ecrits") or []:
        lo_f, hi_f = _frac(sil.get("start")), _frac(sil.get("end"))
        loi = int(lo_f * ppq) if lo_f is not None else -1
        hii = int(hi_f * ppq) if hi_f is not None else -1
        tname = subt_track_of.get(str(sil.get("partie") or ""), "")
        n_in = sum(1 for n in (by_name.get(tname) or {}).get("notes") or []
                   if loi <= int(n["tick"]) < hii) if loi >= 0 else -1
        silences_relu.append({"partie": sil.get("partie"), "nom": sil.get("nom"),
                              "slot_id": sil.get("slot_id"), "notes_dans_fenetre": n_in,
                              "silence_verifie": n_in == 0})
    drum_pub = ((metrics.get("drum_patterns") or {}).get("drums_1") or {})
    drum_relu_positions: list[dict[str, Any]] = []
    drum_set = {(int(n["tick"]), int(n["pitch"])) for n in drum_notes}
    drum_hits_ok = True
    for sid_s, sec_s in (drum_pub.get("patterns_by_section") or {}).items():
        for hit in sec_s.get("hits") or []:
            st = _frac(hit.get("start"))
            tick = int(st * ppq) if st is not None else -1
            ok_h = (tick, int(hit.get("touch") or -1)) in drum_set
            drum_hits_ok = drum_hits_ok and ok_h
            if len(drum_relu_positions) < 400:
                drum_relu_positions.append({"section": sid_s, "tick": tick,
                                            "touch": hit.get("touch"),
                                            "role": hit.get("role"), "relu_midi": ok_h})
    roles_block = ((metrics.get("voix_guitares_roles_r53") or {}).get("plan") or {})
    solo_block = roles_block.get("solo_ecrit") or {}
    solo_ok = bool(solo_block.get("partie")) and int(solo_block.get("mesures") or 0) >= 4
    track_names = sorted(by_name.keys())
    complete_tracks_ok = all(n in track_names for n in
                             ("voice_soprano_1", "guitar_1", "guitar_2", "double_bass_1", "drums_1"))
    suite_degrees = [str(x) for x in (traj.get("flat_chord_labels") or [])]
    accords_distincts = sorted(set(suite_degrees))
    generic_by_section: dict[str, Any] = {}
    for sec in plan.get("sections") or []:
        sid = str(sec.get("section_id") or "")
        slots_sec = list(sec.get("generic_unproven_slots") or [])
        total_sec = len(sec.get("chord_labels") or [])
        generic_by_section[sid] = {
            "generic": len(slots_sec), "slots": total_sec,
            "part": round(len(slots_sec) / total_sec, 4) if total_sec else 0.0,
            "slots_nommmes": slots_sec,
        }
    generic_total = int(traj.get("generic_unproven_slots_total") or 0)
    generic_slots_total = len(suite_degrees)
    generic_share = round(generic_total / generic_slots_total, 4) if generic_slots_total else 0.0
    priors = _prior_suites()
    share_max = 0.0
    share_detail: dict[str, float] = {}
    for key, prior in priors.items():
        r = _sequence_ratio(suite_degrees, prior)
        share_detail[key] = r
        share_max = max(share_max, r)
    diversity = _pattern_diversity(realisation, midi_info, windows)
    anti_ok = (share_max <= 0.80 and generic_share <= 0.25
               and all(v["ecart_type"] > 0 for v in vel_stats.values()))
    gates.update({
        "basse_gouvernante_relu_midi": bool(bass_plan.get("actif")) and bass_concordant
        and len(bass_relu) == len(bass_measures_pub) and len(bass_relu) >= 24,
        "deux_guitares_presentes": complete_tracks_ok,
        "batterie_positions_relu_midi": bool(drum_hits_ok and drum_notes),
        "subtilites_notes_etrangeres_relu_midi": bool(foreign_relu)
        and all(f["relu_midi"] for f in foreign_relu)
        and len({f["type"] for f in foreign_relu}) >= 3,
        "subtilites_silences_verifies": bool(silences_relu)
        and all(s["silence_verifie"] for s in silences_relu),
        "solo_ecrit_publie": solo_ok,
        "anti_recyclage_dur_ok": anti_ok,
    })
    return {
        "noms_sections": names,
        "metriques_plan": {k: list(v) for k, v in sorted(meters_plan.items())},
        "signatures_midi_par_section": sig_at_section_start,
        "signatures_midi": sigs,
        "changements_metrique_midi": meter_changes_midi,
        "ruptures_publiees": ruptures,
        "ruptures_relu_midi": rupture_relu,
        "densites_declarees": dens_declared,
        "densites_par_section": densites,
        "velocites_par_partie": vel_stats,
        "timings": timings,
        "depasseurs_budget_nommes": _depasseurs(timings),
        "gates": gates,
        "midi_relu": {k: midi_info.get(k) for k in
                      ("type", "sha256", "octets")},
        "pistes": [{kk: t.get(kk) for kk in ("nom", "touches", "canaux", "programmes")}
                   for t in midi_info.get("pistes") or []],
        "basse_par_mesure": bass_relu,
        "basse_concordant_midi": bool(bass_concordant),
        "batterie_positions_relu_midi": drum_relu_positions,
        "batterie_touches": sorted({int(n["pitch"]) for n in drum_notes}),
        "subtilites": {
            "notes_etrangeres": foreign_relu,
            "types_relus": sorted({f["type"] for f in foreign_relu}),
            "suspensions": subt_block.get("suspensions") or [],
            "silences_ecrits": silences_relu,
            "velocites_par_partie_publiees": subt_block.get("velocites_par_partie") or {},
            "microtimings": subt_block.get("microtimings") or {},
            "articulations": subt_block.get("articulations") or {},
            "concordant_midi_metriques": (metrics.get("subtilites_ecrites_r53") or {}).get("concordant_midi"),
        },
        "roles_voix_guitares": {
            "parties": ((metrics.get("voix_guitares_roles_r53") or {}).get("parties") or {}),
            "concordant_plan": (metrics.get("voix_guitares_roles_r53") or {}).get("concordant_plan"),
            "solo_ecrit": solo_block,
            "roles_par_section": roles_block.get("roles_par_section") or {},
        },
        "anti_recyclage": {
            "suite_degrees": suite_degrees,
            "accords_distincts": accords_distincts,
            "accords_distincts_n": len(accords_distincts),
            "generic_unproven_par_section": generic_by_section,
            "generic_unproven_total": generic_total,
            "generic_unproven_slots_total": generic_slots_total,
            "generic_unproven_part_corps": generic_share,
            "seuil_generic": 0.25,
            "partage_max_avec_pieces_anterieures": share_max,
            "seuil_partage": 0.80,
            "partages_par_piece_anterieure": share_detail,
            "diversite_patterns": diversity,
            "velocites_uniformes": not all(v["ecart_type"] > 0 for v in vel_stats.values()),
            "ok_seuils_durs": anti_ok,
        },
    }


def _countercase() -> dict[str, Any]:
    """Contre-cas rouges nommés rejoués en mémoire (jamais de vert inventé)."""
    from anamu.composition_plan import alternative_structure_errors

    sections_fake = [{"section_id": f"S{i + 1}", "key": k,
                      "meter": {"numerator": m[0], "denominator": m[1]}}
                     for i, (k, m) in enumerate([
                         ("intro", (4, 4)), ("couplet", (4, 4)), ("refrain", (4, 4)),
                         ("bridge", (3, 4)), ("solo", (6, 8)), ("outro", (4, 4))])]
    base_block = {"actif": True, "sections": [
        {"section_id": f"S{i + 1}", "nom": n,
         "meter": {"numerator": m[0], "denominator": m[1]},
         "densite_declaree": d, "rupture": r}
        for i, (n, m, d, r) in enumerate([
            ("intro", (4, 4), "sparse", None), ("couplet", (4, 4), "moderate", None),
            ("refrain", (4, 4), "dense", "fill"), ("bridge", (3, 4), "sparse", "metrique"),
            ("solo", (6, 8), "dense", "metrique"), ("outro", (4, 4), "moderate", "metrique")])],
        "ruptures": []}
    results: dict[str, list[str]] = {}
    # 1. section sans nom
    b1 = copy.deepcopy(base_block)
    b1["sections"][4]["nom"] = ""
    results["section_sans_nom"] = alternative_structure_errors(b1, sections_fake)
    # 2. solo renommé (section exigée absente)
    b2 = copy.deepcopy(base_block)
    b2["sections"][4]["nom"] = "couplet"
    results["section_exigee_absente"] = alternative_structure_errors(b2, sections_fake)
    # 3. rupture métrique fantôme
    b3 = copy.deepcopy(base_block)
    b3["sections"][1]["rupture"] = "metrique"
    results["rupture_metrique_fantome"] = alternative_structure_errors(b3, sections_fake)
    # 4. structure absente (bloc inactif)
    results["structure_absente"] = alternative_structure_errors(
        {"actif": False, "sections": []}, sections_fake)
    # 5. dépassement de budget synthétique : la règle de publication nomme
    # l'échec sans relance (fonction pure _depasseurs).
    results["budget_depasse_nomme"] = _depasseurs(
        {"symbolic": {"wall_seconds": 99.0, "budget_seconds": 5.0,
                      "within_budget": False}})
    required = {
        "section_sans_nom": "STRUCTURE_SECTION_SANS_NOM",
        "section_exigee_absente": "STRUCTURE_SECTION_MANQUANTE",
        "rupture_metrique_fantome": "STRUCTURE_RUPTURE_METRIQUE_FANTOME",
        "structure_absente": "STRUCTURE_ALTERNATIVE_ABSENTE",
        "budget_depasse_nomme": "symbolic: 99.0s > budget 5.0s",
    }
    ok = all(any(required[k] in e for e in errs) for k, errs in results.items())
    return {"detecte": ok, "erreurs_nommees": results}


def _md_cell(v: Any) -> str:
    return str(v).replace("|", "\\|").replace("\n", " ")


def _render_md(run_report: dict) -> str:
    agg = run_report.get("relecture") or {}
    L = [
        "# R53 — Pièce contemporaine alternative complète (commande unique chronométrée)",
        "",
        "Commande unique bornée `timeout 900 python3 analysis/validation/r53_campaign_piece_alternative.py --timing-only` "
        "(mode complet sans flag + audio Timidity) : `compose()` Intent structuré "
        "`no_llm=True` (aucun réseau ; Intent LLM séparé si présent, hors budget "
        "symbolique), seed 53, un run lourd séquentiel (worker sous-processus, "
        "threads à 1, timeout 600 s), sorties sous `$TMPDIR` puis copies uniques "
        "committées. Budgets publiés inchangés (`anamu.composition-time-budgets/2`, "
        "r43/r44/r46) : plan ≤10 s, symbolique par paliers, critique ≤30 s, façade "
        "≤60 s, audio ≤20 s, conversions ≤20 s/conversion ; tout dépassement est un "
        "échec nommé, jamais une relance manuelle.",
        "",
        f"**Statut : `{run_report.get('run_status')}`** (échecs nommés : "
        f"`{run_report.get('failures')}`). Enveloppe : un worker à la fois, threads "
        "bornés à 1 (≤50 % RAM/CPU chantier 42/43 par construction séquentielle).",
        "",
        "## Structure alternative publiée au plan",
        "",
        f"- Sections nommées : `{agg.get('noms_sections')}` ; métriques plan "
        f"`{_md_cell(agg.get('metriques_plan'))}`.",
        f"- Signatures MIDI par section (relues aux octets) : "
        f"`{_md_cell(agg.get('signatures_midi_par_section'))}` ; changements : "
        f"`{_md_cell(agg.get('changements_metrique_midi'))}`.",
        f"- Ruptures publiées : `{_md_cell(agg.get('ruptures_publiees'))[:700]}` ; "
        f"relues au MIDI : `{_md_cell(agg.get('ruptures_relu_midi'))[:700]}`.",
        f"- Densités déclarées : `{agg.get('densites_declarees')}` ; par section "
        f"(recalculées depuis les octets) : `{_md_cell(agg.get('densites_par_section'))[:900]}`.",
        f"- Vélocités par partie (min/médiane/max/écart-type relus) : "
        f"`{_md_cell(agg.get('velocites_par_partie'))[:500]}`.",
        f"- Basse gouvernante par mesure (hauteurs relues au MIDI) : "
        f"`{_md_cell(agg.get('basse_par_mesure'))[:900]}` concordance "
        f"`{agg.get('basse_concordant_midi')}`.",
        f"- Batterie : touches `{agg.get('batterie_touches')}` ; positions "
        f"relues au MIDI : `{_md_cell(agg.get('batterie_positions_relu_midi'))[:500]}`.",
        f"- Subtilités : `{_md_cell((agg.get('subtilites') or {}).get('notes_etrangeres'))[:500]}` ; "
        f"suspensions `{len((agg.get('subtilites') or {}).get('suspensions') or [])}` ; "
        f"silences vérifiés `{_md_cell((agg.get('subtilites') or {}).get('silences_ecrits'))[:400]}`.",
        f"- Anti-recyclage §8 : `{_md_cell(agg.get('anti_recyclage'))[:700]}`.",
        f"- Promotion : `{_md_cell(run_report.get('promotion'))[:400]}`.",
        "",
        "## Temps par étape vs budgets publiés (r43/r44/r46)",
        "",
        f"- Total bout-en-bout publié : `{run_report.get('wall_seconds_total')} s` ; "
        f"worker : `{run_report.get('wall_seconds')} s`.",
        f"- Étapes : `{_md_cell(agg.get('timings'))}` ; dépasseurs nommés : "
        f"`{agg.get('depasseurs_budget_nommes')}`.",
        f"- Conversions Timidity (≤20 s/conversion) : "
        f"`{_md_cell(run_report.get('conversions'))[:500]}`.",
        "",
        "## Gates relues",
        "",
        f"- `{_md_cell(agg.get('gates'))}`.",
        "",
        "## Contre-cas",
        "",
        f"- `{_md_cell(run_report.get('contre_cas'))[:700]}`.",
        "",
        "## Contrôles",
        "",
    ]
    for ch in run_report.get("checks") or []:
        L.append(f"- {'OK' if ch.get('ok') else 'ÉCHEC'} `{ch.get('check')}` "
                 f"{_md_cell(ch.get('detail'))[:400]}")
    L += ["",
          "## Limites",
          "",
          "- La forme alternative est un gabarit déclaré au plan (paramètre "
          "additif `structure_alternative`), jamais une forme détectée promue ; "
          "le gabarit classique (`song`) reste disponible hors de cette pièce.",
          "- L'enveloppe ≤50 % RAM/CPU est garantie par construction (un worker "
          "séquentiel, threads à 1, plafonds publiés r42/r43) ; aucune mesure "
          "d'occupation instantanée n'est publiée au-delà des budgets temps.",
          "- Écoute humaine : non consignée ici (panneau devagent, tâche distincte).",
          "",
          "JSON machine joint : `run-report.json`.",
          ""]
    return "\n".join(L)


def _verify_only() -> int:
    checks: list[dict] = []
    failures: list[str] = []

    def check(name: str, ok: bool, detail: str = "") -> None:
        checks.append({"check": name, "ok": bool(ok), "detail": str(detail)[:800]})
        if not ok:
            failures.append(f"{name}: {detail}")

    if not (OUT_PLAN.is_file() and OUT_MIDI.is_file() and OUT_WAV.is_file()
            and OUT_XML.is_file() and OUT_REPORT.is_file()
            and OUT_STEMS.is_dir()
            and all((OUT_STEMS / n).is_file() for n in
                    ("voice_soprano_1.wav", "guitar_1.wav", "guitar_2.wav",
                     "double_bass_1.wav", "drums_1.wav"))):
        print(json.dumps({"task": "r53-piece-alternative", "mode": "verify-only",
                          "ok": False, "failures": ["artefacts_manquants"]},
                         ensure_ascii=False))
        return 1
    plan = json.loads(OUT_PLAN.read_text(encoding="utf-8"))
    report = json.loads(OUT_REPORT.read_text(encoding="utf-8"))
    realisation = (report.get("relecture") or {})
    midi_info = _read_midi(OUT_MIDI)
    check("midi_type1", midi_info.get("type") == 1,
          f"type={midi_info.get('type')} sha={midi_info.get('sha256')}")
    check("midi_sha_egale_run_report",
          midi_info.get("sha256") == (realisation.get("midi_relu") or {}).get("sha256"),
          f"midi={midi_info.get('sha256')}")
    agg = _aggregate(plan, {"slots": report.get("_slots_committed") or [],
                            "metrics": (report.get("metrics_committed") or {})}
                     if report.get("_slots_committed") or report.get("metrics_committed") else
                     {"slots": _slots_from_plan(plan)}, midi_info, report)
    # Slots committés : si le run-report porte les fenêtres, elles priment ;
    # sinon relecture plan seule (densités par bornes plan).
    gates = agg.get("gates") or {}
    check("sections_nommees", gates.get("sections_nommees_completes") is True,
          f"{agg.get('noms_sections')}")
    check("signatures_midi", gates.get("signatures_midi_par_section") is True
          and gates.get("changements_metrique_midi") is True,
          f"{agg.get('signatures_midi_par_section')} / {agg.get('changements_metrique_midi')}")
    check("densites_publiees", gates.get("densites_publiees_par_section") is True,
          f"{sorted((agg.get('densites_par_section') or {}).keys())}")
    check("mix_wav_non_vide", OUT_WAV.stat().st_size > 1000,
          f"octets={OUT_WAV.stat().st_size} sha={_sha256_file(OUT_WAV)}")
    pub = report.get("published") or {}
    mix_pub = (pub.get("mix.wav") or {})
    check("mix_sha_egale_publie", mix_pub.get("sha256") == _sha256_file(OUT_WAV),
          f"publie={mix_pub.get('sha256')}")
    rendu = report.get("rendu_timidity") or {}
    check("mix_sha_entree_egale_midi_commite",
          str(rendu.get("sha256_entree_midi") or "") ==
          hashlib.sha256(OUT_MIDI.read_bytes()).hexdigest()
          and str(rendu.get("sha256_entree_midi") or "") != "",
          f"entree={rendu.get('sha256_entree_midi')}")
    check("stems_committes_non_vides",
          all((OUT_STEMS / n).stat().st_size > 1000 for n in
              ("voice_soprano_1.wav", "guitar_1.wav", "guitar_2.wav",
               "double_bass_1.wav", "drums_1.wav")),
          f"stems={sorted(p.name for p in OUT_STEMS.glob('*.wav'))}")
    check("deux_guitares_midi",
          gates.get("deux_guitares_presentes") is True,
          f"pistes={[p.get('nom') for p in agg.get('pistes') or []]}")
    check("basse_gouvernante_relu_midi",
          gates.get("basse_gouvernante_relu_midi") is True,
          f"mesures={len(agg.get('basse_par_mesure') or [])}")
    check("anti_recyclage_ok",
          gates.get("anti_recyclage_dur_ok") is True,
          f"anti={(agg.get('anti_recyclage') or {}).get('ok_seuils_durs')} "
          f"partage_max={(agg.get('anti_recyclage') or {}).get('partage_max_avec_pieces_anterieures')}")
    cc = report.get("contre_cas") or {}
    check("contre_cas_detecte", bool(cc.get("detecte")),
          f"{str(cc)[:300]}")
    ok = not failures
    print(json.dumps({"task": "r53-piece-alternative", "mode": "verify-only",
                      "ok": ok, "checks": checks, "failures": failures},
                     ensure_ascii=False))
    return 0 if ok else 1


def _slots_from_plan(plan: dict) -> list[dict]:
    """Créneaux reconstruits depuis le plan publié (repli verify-only)."""
    slots: list[dict] = []
    cursor = Fraction(0)
    for sec in plan.get("sections") or []:
        sid = str(sec.get("section_id") or "")
        meter = (sec.get("meter") or {}) if isinstance(sec.get("meter"), Mapping) else {}
        num = int(meter.get("numerator") or 4)
        den = int(meter.get("denominator") or 4)
        qpb = Fraction(num * 4, den)
        for idx in range(len(sec.get("chord_labels") or [])):
            slots.append({"section_id": sid,
                          "start": [cursor.numerator, cursor.denominator],
                          "duration": [qpb.numerator, qpb.denominator]})
            cursor += qpb
    return slots


def main() -> int:
    from typing import Mapping  # noqa: F401  (ré-export local pour _aggregate)
    ap = argparse.ArgumentParser()
    ap.add_argument("--keep", action="store_true",
                    help="conserver les sorties sous $TMPDIR/r53-campagne-piece-alternative")
    ap.add_argument("--worker", action="store_true")
    ap.add_argument("--timing-only", action="store_true",
                    help="génération bornée chronométrée sans publication audio/pièce")
    ap.add_argument("--full", action="store_true",
                    help="mode complet avec audio Timidity (défaut sans --timing-only)")
    ap.add_argument("--verify-only", action="store_true",
                    help="relecture bornée des artefacts committés (aucun run lourd)")
    ap.add_argument("--countercase", action="store_true",
                    help="contre-cas rouges nommés seuls (aucun run lourd)")
    args = ap.parse_args()
    if args.worker:
        timing_only = "--timing-only" in sys.argv
        print(json.dumps({"r53camp": _worker(timing_only)}, ensure_ascii=False),
              flush=True)
        return 0
    if args.countercase:
        cc = _countercase()
        print(json.dumps({"task": "r53-piece-alternative", "mode": "countercase",
                          "ok": bool(cc.get("detecte")), "contre_cas": cc},
                         ensure_ascii=False))
        return 0 if cc.get("detecte") else 1
    if args.verify_only:
        return _verify_only()

    timing_only = bool(args.timing_only)
    started_all = time.monotonic()
    checks: list[dict] = []
    failures: list[str] = []

    def check(name: str, ok: bool, detail: str = "") -> None:
        checks.append({"check": name, "ok": bool(ok), "detail": str(detail)[:800]})
        if not ok:
            failures.append(f"{name}: {detail}")

    result = _run_worker(timing_only)
    report, plan = result.get("report") or {}, result.get("plan") or {}
    realisation, rendu = result.get("realisation") or {}, result.get("rendu") or {}
    src: Path = result.get("src") or (TMP / "piece")
    sym = _step(report, "symbolic")
    crit = _step(report, "critique")
    aud = _step(report, "audio")
    sym_ok = (sym.get("status") == "ok"
              and (sym.get("budget") or {}).get("within_budget") is True)
    check("worker_ok", result.get("worker_ok") and result.get("exit_code") == 0,
          f"exit={result.get('exit_code')} wall={result.get('wall_seconds')} "
          f"stderr={(result.get('stderr_tail') or '')[-300:]} "
          f"payload={result.get('payload')}")
    timings = _timings(report)
    depasseurs = _depasseurs(timings)
    # Statut produit : la critique du produit décide de la promotion.
    # « proposed » seulement si critique ok + toutes gates vertes ;
    # sinon tentative non promue nommée (jamais un partiel promu).
    crit_status = crit.get("status")
    check("etapes_ok_dans_budgets",
          sym_ok and aud.get("status") in ("ok", None, "skipped") and not depasseurs and result.get("midi_present"),
          f"sym={sym.get('status')}/{(sym.get('budget') or {}).get('within_budget')} "
          f"crit={crit_status} depasseurs={depasseurs} "
          f"err={report.get('error')}")
    check("critique_statut_publie_sans_promotion",
          timing_only or crit_status == "ok",
          f"critique={crit_status} (mode complet : proposed exige critique ok ; "
          "sinon tentative non promue nommée au rapport)")
    # Conversions Timidity : budget ≤20 s/conversion publié par le rendu
    # (mode complet ; en timing-only, audio moteur midi réel borné par
    # l'étape audio ≤20 s — conversion vérifiée si présente).
    conversions = [{k: c.get(k) for k in
                    ("label", "statut", "temps_mural_secondes", "budget_secondes")}
                   for c in (rendu.get("conversions") or [])]
    conv_over = [c for c in conversions
                 if isinstance(c.get("temps_mural_secondes"), (int, float))
                 and isinstance(c.get("budget_secondes"), (int, float))
                 and float(c["temps_mural_secondes"]) > float(c["budget_secondes"])]
    check("conversions_dans_budget_20s", not conv_over,
          f"depassees={conv_over} n={len(conversions)}")
    if timing_only:
        check("audio_hors_mode_timing_only",
              aud.get("status") in ("ok", "skipped", None),
              f"audio={aud.get('status')} (timing-only : conversion non requise)")

    midi_tmp = src / "composition.mid"
    agg: dict[str, Any] = {}
    midi_info: dict[str, Any] = {}
    if not midi_tmp.is_file():
        check("midi_genere_present", False, f"absent sous {src}")
    else:
        midi_info = _read_midi(midi_tmp)
        agg = _aggregate(plan, realisation, midi_info, report)
        for gate, ok in (agg.get("gates") or {}).items():
            check(f"gate_{gate}", bool(ok), f"{gate}={ok}")
    cc = _countercase()
    check("contre_cas_rouges_nommes", cc.get("detecte") is True, f"{cc}")

    total_wall = round(time.monotonic() - started_all, 3)
    run_report: dict[str, Any] = {
        "task": "r53-piece-alternative",
        "mode": "timing-only" if timing_only else "complet",
        "commande": ("timeout 900 python3 analysis/validation/"
                     "r53_campaign_piece_alternative.py --timing-only"
                     if timing_only else
                     "timeout 900 python3 analysis/validation/"
                     "r53_campaign_piece_alternative.py"),
        "seed": SEED,
        "run_status": report.get("status"),
        "wall_seconds": result.get("wall_seconds"),
        "wall_seconds_total": total_wall,
        "time_budgets": report.get("time_budgets"),
        "timings": timings,
        "depasseurs_budget_nommes": depasseurs,
        "conversions": conversions,
        "conversions_depassees_nommees": conv_over,
        "relecture": agg,
        "contre_cas": cc,
        "checks": checks,
        "failures": failures,
        "worker": {"exit_code": result.get("exit_code"),
                   "worker_ok": result.get("worker_ok"),
                   "stderr_tail": result.get("stderr_tail"),
                   "payload": result.get("payload")},
        "enveloppe": ("un run lourd a la fois (worker sequentiel), threads bornes "
                      "a 1, timeout explicite 600 s ; enveloppe <=50 % RAM/CPU "
                      "chantier 42/43 par construction"),
    }

    if not timing_only:
        # Publication des copies uniques (plan, MIDI, mix, MusicXML, rapport).
        OUT_ROOT.mkdir(parents=True, exist_ok=True)
        published: dict[str, Any] = {}
        if (src / "plan.json").is_file():
            shutil.copyfile(src / "plan.json", OUT_PLAN)
            published["plan.json"] = {"sha256": _sha256_file(OUT_PLAN),
                                      "octets": OUT_PLAN.stat().st_size}
        if midi_tmp.is_file():
            shutil.copyfile(midi_tmp, OUT_MIDI)
            published[OUT_MIDI.name] = {"sha256": _sha256_file(OUT_MIDI),
                                        "octets": OUT_MIDI.stat().st_size}
        wav_tmp = src / "stems" / "mix.wav"
        if wav_tmp.is_file():
            shutil.copyfile(wav_tmp, OUT_WAV)
            published[OUT_WAV.name] = {"sha256": _sha256_file(OUT_WAV),
                                       "octets": OUT_WAV.stat().st_size}
        # Stems Timidity séparés committés (copies uniques du rendu).
        stems_src = src / "stems"
        if stems_src.is_dir():
            OUT_STEMS.mkdir(parents=True, exist_ok=True)
            for stem_name in ("voice_soprano_1.wav", "guitar_1.wav", "guitar_2.wav",
                              "double_bass_1.wav", "drums_1.wav"):
                stem_src = stems_src / stem_name
                if stem_src.is_file():
                    shutil.copyfile(stem_src, OUT_STEMS / stem_name)
                    published[f"stems/{stem_name}"] = {
                        "sha256": _sha256_file(OUT_STEMS / stem_name),
                        "octets": (OUT_STEMS / stem_name).stat().st_size}
        # Ancien nom du mix (campagne précédente) : supprimé pour ne pas
        # laisser deux mixes divergents dans le dépôt.
        _old_mix = OUT_ROOT / "piece-alternative-mix.wav"
        if _old_mix.is_file() and _old_mix != OUT_WAV:
            _old_mix.unlink()
        xml_tmp = src / "composition.musicxml"
        if xml_tmp.is_file():
            shutil.copyfile(xml_tmp, OUT_XML)
            published[OUT_XML.name] = {"sha256": _sha256_file(OUT_XML),
                                       "octets": OUT_XML.stat().st_size}
        # Relecture finale sur les copies committées.
        if OUT_MIDI.is_file():
            committed = _read_midi(OUT_MIDI)
            check("midi_commite_sha_egale_generation",
                  committed.get("sha256") == midi_info.get("sha256"),
                  f"commite={committed.get('sha256')} genere={midi_info.get('sha256')}")
        mix_row = (rendu.get("mix") or {})
        _mix_sha = str(mix_row.get("sha256_entree_midi") or "")
        _midi_sha = str(midi_info.get("sha256") or "").removeprefix("sha256:")
        check("mix_sha_entree_egale_midi",
              bool(_mix_sha) and _mix_sha == _midi_sha,
              f"mix_entree={_mix_sha} midi={_midi_sha}")
        run_report["rendu_timidity"] = {
            "moteur": rendu.get("moteur"), "backend": rendu.get("backend"),
            "sha256_entree_midi": _mix_sha,
            "mix_sha256_sortie": (rendu.get("mix") or {}).get("sha256"),
            "conversions": conversions,
        }
        run_report["_slots_committed"] = list(realisation.get("slots") or [])
        run_report["metrics_committed"] = {
            "bass_gouvernante_r53": (realisation.get("metrics") or {}).get("bass_gouvernante_r53") or {},
            "voix_guitares_roles_r53": (realisation.get("metrics") or {}).get("voix_guitares_roles_r53") or {},
            "subtilites_ecrites_r53": (realisation.get("metrics") or {}).get("subtilites_ecrites_r53") or {},
            "drum_patterns": (realisation.get("metrics") or {}).get("drum_patterns") or {},
            "events_by_part": (realisation.get("metrics") or {}).get("events_by_part") or {},
            "distinct_onsets": (realisation.get("metrics") or {}).get("distinct_onsets"),
        }
        _failed_now = [c.get("check") for c in checks if not c.get("ok")]
        _promu = (crit_status == "ok" and not _failed_now)
        run_report["promotion"] = {
            "promu": _promu,
            "statut_piece": "proposed" if _promu else "tentative_non_promue",
            "motifs_non_promotion": _failed_now if not _promu else [],
            "regle": ("promu ssi critique ok + toutes gates vertes + mix sha "
                      "= MIDI committé ; sinon tentative NON promue nommée, "
                      "jamais un partiel promu"),
        }
        check("promotion_seulement_si_ok", True,
              f"promu={_promu} motifs={_failed_now}")
        run_report["published"] = published
        run_report["checks"] = checks
        run_report["failures"] = [c.get("check") for c in checks if not c.get("ok")]
        run_report["relecture"] = agg
        OUT_REPORT.parent.mkdir(parents=True, exist_ok=True)
        OUT_REPORT.write_text(json.dumps(run_report, ensure_ascii=False,
                                         indent=2, sort_keys=True) + "\n",
                              encoding="utf-8")
        OUT_MD.write_text(_render_md(run_report), encoding="utf-8")
        run_report["published"]["run-report.json"] = {
            "sha256": _sha256_file(OUT_REPORT), "octets": OUT_REPORT.stat().st_size}

    if not args.keep:
        shutil.rmtree(TMP, ignore_errors=True)
    else:
        run_report["tmp_conserve"] = str(TMP)
    failed = [c for c in checks if not c.get("ok")]
    print(json.dumps({
        "task": "r53-piece-alternative",
        "mode": "timing-only" if timing_only else "complet",
        "ok": not failed,
        "run_status": report.get("status"),
        "wall_seconds_total": total_wall,
        "timings": timings,
        "depasseurs_budget_nommes": depasseurs,
        "conversions_depassees": conv_over,
        "noms_sections": agg.get("noms_sections"),
        "signatures_midi_par_section": agg.get("signatures_midi_par_section"),
        "densites_par_section": agg.get("densites_par_section"),
        "gates": agg.get("gates"),
        "checks": checks,
        "failures": [c.get("check") for c in failed],
    }, ensure_ascii=False, sort_keys=True), flush=True)
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
