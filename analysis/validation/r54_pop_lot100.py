#!/usr/bin/env python3
"""Analyse bornée séquentielle du lot pop 100 (chantier 54, tâche 54.5).

Pour chaque chanson sha-conforme de la mesure 54.4 (corpus/pop/lot100/
mesure.json, sous-ensemble `sha_conforme`), lance le CLI existant
`analyse-piece` (niveau d'évidence `traits`, profil MIDI par défaut
`unknown`) un run lourd à la fois, sous l'enveloppe intégrée existante
(≤60 s, rapport ≤25 Mio, RAM/CPU ≤50 %, verrou lourd séquentiel du CLI,
aucun `--allow-parallel-heavy`). Sorties du run uniquement sous $TMPDIR
imposé. Après extraction de la projection bornée (métadonnées catalogue +
facettes légères des traits + métriques d'enveloppe + limites), chaque
rapport complet est purgé ; aucun rapport, MIDI ou parole ne subsiste
dans le dépôt ni dans $TMPDIR à l'issue du lot.

Les non-conformes de la mesure n'entrent jamais dans les runs : la liste
d'entrée est l'intersection stricte sélection ∩ sha-conforme de la
mesure, et le sha256 du MIDI est revérifié en lecture seule avant chaque
run (refus nommé `sha_non_conforme` sinon).

Projections publiées (traits abstraits seulement, aucun passage musical
ou textuel) : corpus/pop/lot100/projections.json (schéma versionné
additif `anamu-pop-lot100-projections/v1`) et enveloppe.md (totaux du lot).

Usage :
  python3 analysis/validation/r54_pop_lot100.py                # lot complet
  python3 analysis/validation/r54_pop_lot100.py --dry-run-check # vérifie sans lancer
  python3 analysis/validation/r54_pop_lot100.py --limit N       # N premières (test borné)
"""
from __future__ import annotations

import argparse
import collections
import hashlib
import json
import os
import shutil
import statistics
import subprocess
import sys
import time
import unicodedata
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
ANALYSIS = REPO / "analysis"
if str(ANALYSIS) not in sys.path:
    sys.path.insert(0, str(ANALYSIS))

LOT_REL = Path("corpus/pop/lot100")
SELECTION_PATH = REPO / LOT_REL / "selection.json"
MESURE_PATH = REPO / LOT_REL / "mesure.json"
PROJECTIONS_PATH = REPO / LOT_REL / "projections.json"
ENVELOPPE_MD_PATH = REPO / LOT_REL / "enveloppe.md"
SCHEMA = "anamu-pop-lot100-projections/v1"

TIME_CEILING_S = 60.0
SIZE_CEILING_BYTES = 26_214_400  # 25 Mio
CALLER_TIMEOUT_S = 90.0  # enveloppe 60 s + marge de teardown des caps
RAM_FRACTION = 0.5
CPU_FRACTION = 0.5

EXIT_NAMES = {
    124: "timeout_enveloppe_60s",
    125: "cap_ram_depassee",
    126: "cap_cpu_depassee",
    127: "refus_enveloppe",
    137: "oom_scope",
}

# Familles de facettes nommées (règles de mots-clés déterministes sur
# kind/detector/concept_ids ; une famille absente est publiée à 0, jamais
# inventée). Les traits dont l'identification dépend d'une voix chantée
# sont marqués `vocal_dependent` (pondération/exclusion du lookup principal
# décidée en 54.6 ; limite publiée ici).
VOCAL_MARKERS = ("voice", "vocal", "lyric")
FAMILIES = [
    ("tempo_metrique", ("tempo", "metric", "clock", "pulse", "grid", "subdivision", "declared_timing")),
    ("tonalite_mode", ("tonal", "mode_collection", "key_collection")),
    ("harmonie_progressions", ("harmonic", "sonority", "chord", "progress", "cadence", "dominant", "triad")),
    ("batterie_percussion", ("percussion", "drum", "backbeat")),
    ("basse", ("bass",)),
    ("densites_texture", ("density", "texture", "multiscale")),
    ("motifs_repetitions_mesurees", ("recurrence", "motif", "repetition", "period_recurrence")),
    ("lignes_melodie", ("melod", "line_pair", "contrapuntal")),
]
REPETITION_KINDS = (
    "source_partition_recurrence",
    "source_partition_maximal_recurrence",
    "source_partition_recurrence_scope",
    "measure_period_recurrence",
    "hypermetric_dynamic_recurrence",
)

RUNNER_LIMITS = [
    "Genre source non vérifié indépendamment (étiquettes lyrics_source_genre_tags publiées telles quelles).",
    "chart_year = année de classement (première observation Hot 100), jamais année de sortie ; "
    "les années de sortie déclarées par la source paroles sont publiées séparément, non vérifiées.",
    "Répétitions publiées comme répétitions mesurées (exact_recurrence/maximal_recurrence/période de mesure) ; "
    "jamais nommées couplet/refrain ni promues en forme.",
    "Traits marqués vocal_dependent=1 : identification vocale non établie pour ce lot MIDI seul ; "
    "pondération/exclusion du lookup principal décidée en 54.6.",
    "Niveau d'évidence traits : les charges observed ne sont pas expansées dans le rapport ; "
    "les médianes publiées portent sur les comptes, positions (ticks) et portées des facettes, "
    "pas sur des valeurs observed (tempo en µs/noire notamment non porté à ce niveau).",
    "MIDI seul analysé (aucun audio, partition ni parole) ; biais de sélection du lot hérité de 54.3/54.4.",
]


def sha256_stream(path: Path):
    h = hashlib.sha256()
    total = 0
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
            total += len(chunk)
    return h.hexdigest(), total


def normalize(text):
    """Même pli que la sélection 54.3 (NFKD, marques retirées, casefold,
    suites non [0-9a-z] → un espace)."""
    decomposed = unicodedata.normalize("NFKD", text or "")
    stripped = "".join(c for c in decomposed if not unicodedata.combining(c))
    folded = stripped.casefold()
    out, prev_space = [], True
    for c in folded:
        if c.isascii() and c.isalnum():
            out.append(c)
            prev_space = False
        elif not prev_space:
            out.append(" ")
            prev_space = True
    return "".join(out).strip()


def median_or_none(values):
    vals = [v for v in values if v is not None]
    if not vals:
        return None
    return statistics.median(vals)


def tmpdir_root() -> Path:
    root = Path(os.environ.get("TMPDIR") or "/mnt/new-home/leon-linux/home/leon/projects/devagent/data/tmp")
    root.mkdir(parents=True, exist_ok=True)
    return root


def lot_dir_default(mesure: dict) -> Path:
    env = os.environ.get("ANAMU_POP_LOT_DIR", "").strip()
    if env:
        return Path(env).expanduser()
    home_default = Path.home() / "projects" / "anamu-data" / "pop" / "lot-01"
    if home_default.is_dir():
        return home_default
    recorded = (mesure.get("inputs") or {}).get("lot_dir") or ""
    return Path(recorded) if recorded else home_default


def load_inputs():
    selection = json.loads(SELECTION_PATH.read_text(encoding="utf-8"))
    mesure = json.loads(MESURE_PATH.read_text(encoding="utf-8"))
    conforme = set((mesure.get("sha_conforme") or {}).get("catalogue_ids") or [])
    excluded = set((mesure.get("sha_conforme") or {}).get("exclus") or [])
    songs = []
    for song in selection["songs"]:
        cid = song["catalogue_id"]
        if cid in conforme and cid not in excluded:
            songs.append(song)
    songs.sort(key=lambda s: s.get("rank_in_lot") or 0)
    return selection, mesure, songs, conforme, excluded


def scope_span_ticks(scope):
    """(start, end, ticks_per_quarter) depuis un scope du rapport résolu."""
    if not isinstance(scope, dict):
        return None, None, None
    def rat(v):
        if isinstance(v, dict) and "numerator" in v:
            return v["numerator"] / max(v.get("denominator") or 1, 1)
        if isinstance(v, (list, tuple)) and len(v) == 2 and all(isinstance(x, (int, float)) for x in v):
            return v[0] / max(v[1], 1)
        if isinstance(v, (int, float)):
            return float(v)
        return None
    raw = scope.get("raw_span")
    if isinstance(raw, (list, tuple)) and len(raw) == 2:
        start, end = float(raw[0]), float(raw[1])
    else:
        start, end = rat(scope.get("start")), rat(scope.get("end"))
    tpq = rat(scope.get("ticks_per_quarter"))
    return start, end, tpq


def facet_aggregate(traits):
    """Agrégats légers par (kind, detector) depuis les facettes du rapport."""
    groups = {}
    for t in traits:
        kind = t.get("kind") or "unknown"
        detector = t.get("detector") or "unknown"
        key = (kind, detector)
        g = groups.setdefault(key, {
            "kind": kind, "detector": detector, "count": 0,
            "concept_ids": set(), "claim_levels": set(),
            "scope_kinds": collections.Counter(),
            "starts": [], "lengths": [], "durations_q": [],
            "limits": set(),
        })
        g["count"] += 1
        for c in t.get("concept_ids") or []:
            if isinstance(c, str):
                g["concept_ids"].add(c)
        if t.get("claim_level"):
            g["claim_levels"].add(str(t["claim_level"]))
        lims = t.get("limits")
        if isinstance(lims, list):
            for lim in lims:
                if isinstance(lim, str):
                    g["limits"].add(lim)
        scope = t.get("scope") if isinstance(t.get("scope"), dict) else {}
        sk = scope.get("scope_kind") or "unknown"
        g["scope_kinds"][str(sk)] += 1
        start, end, tpq = scope_span_ticks(scope)
        if start is not None:
            g["starts"].append(start)
        if start is not None and end is not None:
            g["lengths"].append(end - start)
            if tpq:
                g["durations_q"].append((end - start) / tpq)
    out = []
    for g in sorted(groups.values(), key=lambda x: (x["kind"], x["detector"])):
        hay = " ".join([g["kind"], g["detector"], " ".join(sorted(g["concept_ids"]))]).lower()
        out.append({
            "kind": g["kind"],
            "detector": g["detector"],
            "count": g["count"],
            "concept_ids": sorted(g["concept_ids"]),
            "claim_levels": sorted(g["claim_levels"]),
            "scope_kind_counts": dict(sorted(g["scope_kinds"].items())),
            "span_ticks_median": median_or_none(g["lengths"]),
            "span_ticks_min": min(g["lengths"]) if g["lengths"] else None,
            "span_ticks_max": max(g["lengths"]) if g["lengths"] else None,
            "start_ticks_median": median_or_none(g["starts"]),
            "duration_quarters_median": median_or_none(g["durations_q"]),
            "vocal_dependent": any(m in hay for m in VOCAL_MARKERS),
            "limits": sorted(g["limits"]),
        })
    return out


def family_facets(aggregates, traits):
    families = []
    for name, keywords in FAMILIES:
        kinds = [a for a in aggregates
                 if any(k in " ".join([a["kind"], a["detector"], " ".join(a["concept_ids"])]).lower()
                        for k in keywords)]
        families.append({
            "famille": name,
            "regle_mots_cles": list(keywords),
            "kinds_presents": sorted({a["kind"] for a in kinds}),
            "trait_count": sum(a["count"] for a in kinds),
        })
    by_kind = collections.Counter(t.get("kind") for t in traits)
    rep_positions = []
    for t in traits:
        if t.get("kind") in REPETITION_KINDS:
            start, _end, _tpq = scope_span_ticks(t.get("scope") if isinstance(t.get("scope"), dict) else {})
            if start is not None:
                rep_positions.append(start)
    tempo_positions = []
    for t in traits:
        if t.get("kind") in ("metric_clock_change", "contextual_phase_change"):
            start, _end, _tpq = scope_span_ticks(t.get("scope") if isinstance(t.get("scope"), dict) else {})
            if start is not None:
                tempo_positions.append(start)
    return {
        "familles": families,
        "tempo_metrique": {
            "declared_timing_count": by_kind.get("declared_timing", 0),
            "metric_clock_change_count": by_kind.get("metric_clock_change", 0),
            "contextual_phase_change_count": by_kind.get("contextual_phase_change", 0),
            "metric_clock_positions_ticks": sorted(tempo_positions)[:50],
            "performees_median_span_ticks": median_or_none(
                [a["span_ticks_median"] for a in aggregates if a["kind"] == "declared_timing"]),
            "limite": "Valeurs tempo (µs/noire) et signatures non portées au niveau d'évidence traits ; "
                      "comptes et positions des événements de changement seulement.",
        },
        "repetitions_mesurees": {
            "etiquette": "répétitions mesurées (récurrence exacte/maximale, période de mesure) ; "
                         "jamais nommées couplet/refrain, aucune forme affirmée",
            "counts_par_kind": {k: by_kind.get(k, 0) for k in REPETITION_KINDS},
            "positions_debut_ticks": sorted(rep_positions)[:200],
            "positions_tronquees_a": 200 if len(rep_positions) > 200 else None,
            "total_traits_repetition": sum(by_kind.get(k, 0) for k in REPETITION_KINDS),
        },
    }


def catalogue_block(song):
    return {
        "titre": song.get("title"),
        "artiste": song.get("artist"),
        "artiste_normalise": normalize(song.get("artist") or ""),
        "priorite_billboard": song.get("priority"),
        "billboard_evidence": song.get("billboard_evidence"),
        "first_observed_hot100_date": song.get("first_observed_hot100_date"),
        "chart_year": song.get("chart_year"),
        "chart_year_label": song.get("chart_year_label") or "année de classement / première observation Hot 100",
        "chart_year_est_annee_de_classement_pas_de_sortie": True,
        "genre_source_tags": song.get("lyrics_source_genre_tags") or [],
        "genre_source_non_verifie_independamment": True,
        "genre_triage": song.get("genre_triage"),
        "pop_genre_independently_verified": song.get("pop_genre_independently_verified"),
        "release_years_declared_by_lyrics_source": song.get("release_years_declared_by_lyrics_source") or [],
        "release_date_independently_verified": song.get("release_date_independently_verified"),
        "sounding_channel_count": song.get("sounding_channel_count"),
    }


def staging_snapshot(root: Path):
    base = root / "anamu-resource-staging"
    if not base.is_dir():
        return set()
    return set(base.glob("analyse-piece-*"))


def purge_run_outputs(run_out: Path, root: Path, before_staging: set):
    shutil.rmtree(run_out, ignore_errors=True)
    for leftover in staging_snapshot(root) - before_staging:
        shutil.rmtree(leftover, ignore_errors=True)


def run_one(song, lot_dir: Path, root: Path, run_root: Path):
    cid = song["catalogue_id"]
    midi_path = lot_dir / "items" / cid / "score.mid"
    base = {
        "catalogue_id": cid,
        "rank_in_lot": song.get("rank_in_lot"),
        "midi_sha256": song.get("midi_sha256"),
        "midi_bytes_catalogue": song.get("midi_bytes"),
    }
    if not midi_path.is_file():
        return {**base, "statut": "refus", "refus": "manquant",
                "detail": f"score.mid absent pour {cid} dans lot-01 (aucun run lancé)"}
    observed_sha, observed_bytes = sha256_stream(midi_path)
    if observed_sha != song.get("midi_sha256"):
        return {**base, "statut": "refus", "refus": "sha_non_conforme",
                "detail": f"sha256 MIDI revérifié {observed_sha[:12]}… != catalogue "
                          f"{(song.get('midi_sha256') or '')[:12]}… ; aucun run lancé",
                "sha256_observe_trunc": observed_sha[:12]}

    run_out = run_root / cid
    shutil.rmtree(run_out, ignore_errors=True)
    run_out.parent.mkdir(parents=True, exist_ok=True)
    before_staging = staging_snapshot(root)
    env = dict(os.environ)
    env["PYTHONPATH"] = str(ANALYSIS) + (os.pathsep + env["PYTHONPATH"] if env.get("PYTHONPATH") else "")
    env["TMPDIR"] = str(root)
    # Neutralisation explicite de tout contournement parallèle hérité de l'env.
    for var in ("ANAMU_HEAVY_MAX_CONCURRENT", "ANAMU_HEAVY_POLICY"):
        env.pop(var, None)
    env["ANAMU_HEAVY_POLICY"] = "refuse"
    cmd = [sys.executable, "-m", "anamu_analysis", "analyse-piece", str(midi_path),
           "--evidence", "traits", "--format", "json", "--out", str(run_out),
           "--resource-caps-mode", "auto",
           "--resource-ram-fraction", str(RAM_FRACTION),
           "--resource-cpu-fraction", str(CPU_FRACTION),
           "--resource-time-ceiling-seconds", str(TIME_CEILING_S),
           "--resource-size-ceiling-bytes", str(SIZE_CEILING_BYTES)]
    started = time.monotonic()
    try:
        proc = subprocess.run(cmd, env=env, cwd=str(REPO), capture_output=True,
                              text=True, timeout=CALLER_TIMEOUT_S)
    except subprocess.TimeoutExpired:
        wall = time.monotonic() - started
        purge_run_outputs(run_out, root, before_staging)
        return {**base, "statut": "refus", "refus": "timeout_caller_90s",
                "detail": f"timeout côté appelant {CALLER_TIMEOUT_S:g} s (enveloppe interne 60 s) ; "
                          f"mur mesuré {wall:.3f} s, aucun rapport promu",
                "wall_seconds_caller": round(wall, 4)}
    wall = round(time.monotonic() - started, 4)
    exit_code = proc.returncode
    traits_path = run_out / "traits.json"
    caps_path = run_out / "resource-caps.json"
    stderr_tail = (proc.stderr or "")[-600:].strip()

    def refuse(code, detail, extra=None):
        purge_run_outputs(run_out, root, before_staging)
        return {**base, "statut": "refus", "refus": code, "detail": detail,
                "exit_code": exit_code, "wall_seconds_caller": wall,
                **(extra or {})}

    if exit_code != 0:
        code = EXIT_NAMES.get(exit_code, "echec_analyse")
        return refuse(code, f"run borné en échec exit={exit_code} ; aucun rapport promu. "
                            f"stderr_tail={stderr_tail[-300:]!r}")
    if not traits_path.is_file():
        return refuse("rapport_absent", "exit 0 sans traits.json : jamais de partiel promu")
    report_bytes = traits_path.stat().st_size
    if report_bytes > SIZE_CEILING_BYTES:
        return refuse("depassement_taille_25Mio",
                      f"rapport de {report_bytes} o > plafond {SIZE_CEILING_BYTES} o (25 Mio), purgé")
    if not caps_path.is_file():
        return refuse("envelope_metrics_missing",
                      "resource-caps.json absent : métriques RAM/CPU/temps non publiées",
                      {"report_bytes_before_purge": report_bytes})
    caps = json.loads(caps_path.read_text(encoding="utf-8"))
    if (caps.get("status") or "ok") != "ok":
        return refuse(EXIT_NAMES.get(exit_code) or str(caps.get("status")),
                      f"statut caps {caps.get('status')!r} ; rapport non admis",
                      {"report_bytes_before_purge": report_bytes,
                       "wall_seconds_caps": caps.get("wall_seconds")})
    peak_ram_pct = caps.get("peak_ram_percent_total")
    peak_cpu_pct = caps.get("peak_interval_cpu_percent_capacity")
    caps_block = caps.get("caps") if isinstance(caps.get("caps"), dict) else {}
    ram_total = caps.get("ram_total_bytes") or caps_block.get("ram_total_bytes")
    cpu_total = caps.get("cpu_total_cores") or caps_block.get("cpu_total_cores")
    if peak_ram_pct is None and caps.get("peak_ram_bytes") and ram_total:
        peak_ram_pct = round(100.0 * float(caps["peak_ram_bytes"]) / float(ram_total), 4)
    if peak_cpu_pct is None and caps.get("peak_interval_cpu_cores") and cpu_total:
        peak_cpu_pct = round(100.0 * float(caps["peak_interval_cpu_cores"]) / float(cpu_total), 4)
    if (peak_ram_pct is not None and float(peak_ram_pct) > 50.0) or \
       (peak_cpu_pct is not None and float(peak_cpu_pct) > 50.0):
        return refuse("depassement_enveloppe_ram_cpu",
                      f"pic RAM {peak_ram_pct} % / CPU {peak_cpu_pct} % > 50 % ; rapport non admis",
                      {"report_bytes_before_purge": report_bytes,
                       "wall_seconds_caps": caps.get("wall_seconds")})

    report_sha, _ = sha256_stream(traits_path)
    sys.path.insert(0, str(ANALYSIS))
    from anamu_analysis.compact_report import read_report_value
    try:
        report = read_report_value(traits_path)
    except Exception as exc:  # rapport illisible : refus nommé, purge quand même
        return refuse("rapport_illisible", f"lecture du rapport échouée : {exc}",
                      {"report_bytes_before_purge": report_bytes})
    traits = report.get("traits") or []
    summary = report.get("summary") or {}
    aggregates = facet_aggregate(traits)
    enveloppe = {
        "wall_seconds_caller": wall,
        "wall_seconds_caps": caps.get("wall_seconds"),
        "cpu_seconds": caps.get("cpu_seconds"),
        "peak_ram_bytes": caps.get("peak_ram_bytes"),
        "peak_ram_percent_total": peak_ram_pct,
        "peak_interval_cpu_percent_capacity": peak_cpu_pct,
        "mean_cpu_percent_capacity": caps.get("mean_cpu_percent_capacity"),
        "caps_status": caps.get("status"),
        "caps_exit_code": caps.get("exit_code"),
        "caps_mechanism": caps.get("mechanism"),
        "caps_kernel_enforced": caps.get("kernel_enforced"),
        "report_bytes_before_purge": report_bytes,
        "report_sha256": report_sha,
        "midi_profile": "unknown",
        "evidence_level": "traits",
        "time_ceiling_seconds": TIME_CEILING_S,
        "size_ceiling_bytes": SIZE_CEILING_BYTES,
    }
    projection = {
        **base,
        "statut": "projection",
        "midi_bytes_observed": observed_bytes,
        "catalogue": catalogue_block(song),
        "enveloppe_run": enveloppe,
        "traits_summary": {
            "traits_total": summary.get("traits", len(traits)),
            "observations_total": summary.get("observations"),
            "traits_by_kind": summary.get("traits_by_kind") or {},
            "traits_by_scope_kind": summary.get("traits_by_scope_kind") or {},
            "facettes_par_kind_detecteur": aggregates,
            "vocal_dependent_trait_count": sum(a["count"] for a in aggregates if a["vocal_dependent"]),
        },
        "facettes_nommees": family_facets(aggregates, traits),
        "report_limits": report.get("limits") or [],
        "limites": list(RUNNER_LIMITS),
        "provenance": {
            "report_schema_version": report.get("schema_version"),
            "report_source_schema_version": report.get("source_schema_version"),
            "input_fingerprint": report.get("input_fingerprint"),
            "knowledge_source_fingerprint": report.get("knowledge_source_fingerprint"),
        },
    }
    purge_run_outputs(run_out, root, before_staging)
    if traits_path.exists() or run_out.exists():
        return {**base, "statut": "refus", "refus": "purge_echouee",
                "detail": "rapport non purgé après extraction : projection refusée par sûreté"}
    projection["purge_verifiee"] = True
    return projection


def totals_block(results):
    proj = [r for r in results if r.get("statut") == "projection"]
    refus = [r for r in results if r.get("statut") == "refus"]
    walls = [r["enveloppe_run"]["wall_seconds_caller"] for r in proj]
    sizes = [r["enveloppe_run"]["report_bytes_before_purge"] for r in proj]
    traits_counts = [r["traits_summary"]["traits_total"] for r in proj]
    by_refus = collections.Counter(r.get("refus") for r in refus)
    return {
        "sha_conformes": len(results),
        "projections": len(proj),
        "refus_nommes": len(refus),
        "refus_par_cause": dict(sorted(by_refus.items())),
        "taux_echec_refus_sur_sha_conformes": (len(refus) / len(results)) if results else None,
        "wall_seconds_caller_median_sur_projections": median_or_none(walls),
        "wall_seconds_caller_total_sur_projections": round(sum(walls), 4) if walls else None,
        "wall_seconds_caller_total_tous_runs": round(
            sum(r.get("wall_seconds_caller") or (r.get("enveloppe_run") or {}).get("wall_seconds_caller") or 0
                for r in results), 4),
        "report_bytes_median_sur_projections": median_or_none(sizes),
        "report_bytes_max_sur_projections": max(sizes) if sizes else None,
        "report_bytes_total_sur_projections": sum(sizes) if sizes else None,
        "traits_par_chanson_median": median_or_none(traits_counts),
        "traits_par_chanson_min": min(traits_counts) if traits_counts else None,
        "traits_par_chanson_max": max(traits_counts) if traits_counts else None,
        "traits_total_rendus": sum(traits_counts) if traits_counts else 0,
    }


def write_enveloppe_md(doc, results):
    t = doc["totaux"]
    lines = [
        "# Enveloppe du lot pop 100 — analyse bornée séquentielle (54.5)",
        "",
        f"Généré le {doc['generated_at']} par `analysis/validation/r54_pop_lot100.py` "
        f"(schéma `{SCHEMA}`). Entrées : sélection 54.3 + mesure sha 54.4 "
        f"(`sha_conforme.count` = {doc['inputs']['sha_conforme_count']}).",
        "",
        "## Protocole (borné, séquentiel)",
        "",
        "- CLI existant `analyse-piece`, `--evidence traits`, profil MIDI par défaut `unknown`, "
        "un run lourd à la fois (verrou du CLI, aucun contournement parallèle), "
        "sorties uniquement sous `$TMPDIR` imposé, purge de chaque rapport après extraction vérifiée.",
        f"- Enveloppe par chanson : ≤{TIME_CEILING_S:g} s, rapport ≤{SIZE_CEILING_BYTES} o (25 Mio), "
        "RAM/CPU ≤50 % (caps intégrées du CLI) ; timeout appelant "
        f"{CALLER_TIMEOUT_S:g} s.",
        "- Niveaux d'évidence `traits` : les charges `observed` ne sont pas expansées ; "
        "les projections publient comptes, positions (ticks) et portées des facettes.",
        "",
        "## Totaux du lot",
        "",
        f"- Chansons sha-conformes entrées dans les runs : **{t['sha_conformes']}** "
        f"(les non-conformes de la mesure 54.4 n'entrent jamais dans les runs).",
        f"- Projections committées : **{t['projections']}** ; refus nommés : **{t['refus_nommes']}** "
        f"(taux d'échec {t['refus_nommes']}/{t['sha_conformes']}"
        + (f" = {t['taux_echec_refus_sur_sha_conformes']:.3f}" if t["taux_echec_refus_sur_sha_conformes"] is not None else "")
        + ").",
        f"- Refus par cause : {t['refus_par_cause'] or 'aucun'}.",
        f"- Temps appelant (sur projections) : médian "
        f"{t['wall_seconds_caller_median_sur_projections']} s, total "
        f"{t['wall_seconds_caller_total_sur_projections']} s ; total tous runs "
        f"{t['wall_seconds_caller_total_tous_runs']} s.",
        f"- Rapports avant purge (sur projections) : médian {t['report_bytes_median_sur_projections']} o, "
        f"max {t['report_bytes_max_sur_projections']} o, total {t['report_bytes_total_sur_projections']} o "
        f"(plafond {SIZE_CEILING_BYTES} o).",
        f"- Traits rendus par chanson : médian {t['traits_par_chanson_median']}, "
        f"min {t['traits_par_chanson_min']}, max {t['traits_par_chanson_max']} ; "
        f"total {t['traits_total_rendus']}.",
        "",
        "Ces mesures (temps médian/total, tailles, rendement en traits, taux d'échec nommé) "
        "sont la base de décision pour toute extension au-delà de 100 ; aucune extension n'est "
        "lancée par ce livrable.",
        "",
        "## Par chanson",
        "",
        "| Rang | catalogue_id | Statut | Mur (s) | Rapport (o, avant purge) | Traits | Refus/notes |",
        "|---:|---|---|---:|---:|---:|---|",
    ]
    for r in sorted(results, key=lambda x: x.get("rank_in_lot") or 0):
        if r.get("statut") == "projection":
            e = r["enveloppe_run"]
            lines.append(f"| {r.get('rank_in_lot')} | {r['catalogue_id']} | projection | "
                         f"{e['wall_seconds_caller']} | {e['report_bytes_before_purge']} | "
                         f"{r['traits_summary']['traits_total']} | traits vocaux-dépendants: "
                         f"{r['traits_summary']['vocal_dependent_trait_count']} |")
        else:
            lines.append(f"| {r.get('rank_in_lot')} | {r['catalogue_id']} | refus | "
                         f"{r.get('wall_seconds_caller')} | — | — | {r.get('refus')}: "
                         f"{(r.get('detail') or '')[:120]} |")
    lines += [
        "",
        "## Limites publiées",
        "",
    ] + [f"- {lim}" for lim in RUNNER_LIMITS] + [
        "- Biais de sélection hérité (rappel mesure 54.4) : tranche la plus chartée "
        "(`song_top5`), étiquetée `pop` par la source paroles, ≥3 canaux sonores — "
        "non représentative du corpus, du Hot 100 ni de la pop.",
        "",
    ]
    ENVELOPPE_MD_PATH.write_text("\n".join(lines), encoding="utf-8")


def head_commit():
    try:
        out = subprocess.run(["git", "rev-parse", "HEAD"], cwd=str(REPO),
                             capture_output=True, text=True, timeout=10)
        return out.stdout.strip() or None
    except Exception:
        return None


def publish(results, selection, mesure, lot_dir: Path, songs):
    doc = {
        "schema": SCHEMA,
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "task": "r54-analyse-projections-lot100 (54.5)",
        "inputs": {
            "selection": "corpus/pop/lot100/selection.json",
            "selection_sha256": sha256_stream(SELECTION_PATH)[0],
            "mesure": "corpus/pop/lot100/mesure.json",
            "mesure_sha256": sha256_stream(MESURE_PATH)[0],
            "mesure_sha_conforme_definition": (mesure.get("sha_conforme") or {}).get("definition"),
            "sha_conforme_count": len(songs),
            "lot_dir": str(lot_dir),
            "runner": "analysis/validation/r54_pop_lot100.py",
            "repo_head_at_generation": head_commit(),
        },
        "envelope_config": {
            "command": "analyse-piece --evidence traits (profil MIDI par défaut unknown)",
            "time_ceiling_seconds": TIME_CEILING_S,
            "size_ceiling_bytes": SIZE_CEILING_BYTES,
            "ram_fraction": RAM_FRACTION,
            "cpu_fraction": CPU_FRACTION,
            "caller_timeout_seconds": CALLER_TIMEOUT_S,
            "sequential_one_heavy_at_a_time": True,
            "outputs_under_tmpdir_only": True,
            "purge_after_extraction_verified": True,
        },
        "honesty": {
            "genre": "genre source non vérifié indépendamment, publié tel quel",
            "chart_year": "année de classement (première observation Hot 100), jamais année de sortie",
            "repetitions": "répétitions mesurées seulement ; jamais nommées couplet/refrain comme vérité",
            "vocal_dependent_traits": "marqués vocal_dependent dans la projection ; pondération/exclusion 54.6",
            "selection_bias": (mesure.get("honesty") or {}).get("selection_bias"),
        },
        "totaux": totals_block(results),
        "projections": [r for r in results if r.get("statut") == "projection"],
        "refus_nommes": [r for r in results if r.get("statut") == "refus"],
    }
    PROJECTIONS_PATH.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    write_enveloppe_md(doc, results)
    return doc


def dry_run_check():
    selection, mesure, songs, conforme, excluded = load_inputs()
    lot_dir = lot_dir_default(mesure)
    problems = []
    ids = [s["catalogue_id"] for s in songs]
    if len(ids) != len(set(ids)):
        problems.append("identités sha-conformes dupliquées dans l'entrée")
    leaked = [i for i in ids if i in excluded]
    if leaked:
        problems.append(f"non-conformes présents dans l'entrée: {leaked}")
    if not PROJECTIONS_PATH.is_file():
        print(json.dumps({"dry_run_check": "projections_absent",
                          "sha_conformes": len(songs), "lot_dir": str(lot_dir),
                          "problems": problems}, ensure_ascii=False))
        return 1
    doc = json.loads(PROJECTIONS_PATH.read_text(encoding="utf-8"))
    proj_ids = [p["catalogue_id"] for p in doc.get("projections") or []]
    refus_ids = [p["catalogue_id"] for p in doc.get("refus_nommes") or []]
    union = set(proj_ids) | set(refus_ids)
    if union != set(ids):
        problems.append(f"couverture projections/refus != sha-conforme "
                        f"(manquants={sorted(set(ids)-union)[:5]}, extra={sorted(union-set(ids))[:5]})")
    if set(proj_ids) & set(refus_ids):
        problems.append("chevauchement projections ∩ refus")
    for p in doc.get("projections") or []:
        cat = p.get("catalogue") or {}
        if not cat.get("genre_source_non_verifie_independamment"):
            problems.append(f"{p['catalogue_id']}: genre non marqué non vérifié")
        if not cat.get("chart_year_est_annee_de_classement_pas_de_sortie"):
            problems.append(f"{p['catalogue_id']}: chart_year non marqué classement")
        if not p.get("purge_verifiee"):
            problems.append(f"{p['catalogue_id']}: purge non vérifiée")
        if (p.get("enveloppe_run") or {}).get("report_bytes_before_purge", 0) > SIZE_CEILING_BYTES:
            problems.append(f"{p['catalogue_id']}: rapport au-dessus du plafond 25 Mio")
    rep_label = ((doc.get("projections") or [{}])[0].get("facettes_nommees") or {}).get("repetitions_mesurees", {}).get("etiquette", "")
    if "jamais nommées couplet/refrain" not in rep_label:
        problems.append("étiquette répétitions mesurées absente de la première projection")
    # Aucun rapport/MIDI/parole committé dans corpus/pop/lot100.
    tracked = subprocess.run(["git", "ls-files", "corpus/pop/lot100"], cwd=str(REPO),
                             capture_output=True, text=True, timeout=30).stdout.splitlines()
    bad = [f for f in tracked if f.endswith((".mid", ".midi", ".txt", ".tsv")) or "traits.json" in f]
    if bad:
        problems.append(f"fichiers interdits committés dans lot100: {bad}")
    # Purge $TMPDIR : notre espace de run ne doit plus exister.
    run_root = tmpdir_root() / "r54-lot100-run"
    if run_root.exists():
        problems.append(f"espace de run non purgé: {run_root}")
    status = "ok" if not problems else "failed"
    print(json.dumps({"dry_run_check": status, "sha_conformes": len(ids),
                      "projections": len(proj_ids), "refus_nommes": len(refus_ids),
                      "lot_dir": str(lot_dir), "tracked_lot100": tracked,
                      "problems": problems}, ensure_ascii=False))
    return 0 if not problems else 1


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--dry-run-check", action="store_true",
                    help="vérifie entrée sha-conforme + projections publiées + purge, sans lancer d'analyse")
    ap.add_argument("--limit", type=int, default=None,
                    help="limite aux N premières chansons du rang (test borné ; n'écrit pas les livrables si < lot complet)")
    args = ap.parse_args(argv)
    if args.dry_run_check:
        return dry_run_check()

    selection, mesure, songs, conforme, excluded = load_inputs()
    lot_dir = lot_dir_default(mesure)
    if args.limit is not None:
        songs = songs[:args.limit]
    root = tmpdir_root()
    run_root = root / "r54-lot100-run"
    run_root.mkdir(parents=True, exist_ok=True)
    checkpoint = run_root / "checkpoint.json"
    done = {}
    if checkpoint.is_file():
        try:
            done = {r["catalogue_id"]: r for r in json.loads(checkpoint.read_text(encoding="utf-8"))}
        except (OSError, ValueError):
            done = {}
    results = []
    for song in songs:
        cid = song["catalogue_id"]
        if cid in done:
            results.append(done[cid])
            continue
        result = run_one(song, lot_dir, root, run_root)
        results.append(result)
        done[cid] = result
        checkpoint.write_text(json.dumps(results, ensure_ascii=False), encoding="utf-8")
        print(json.dumps({"catalogue_id": cid, "statut": result.get("statut"),
                          "refus": result.get("refus"),
                          "wall": (result.get("enveloppe_run") or {}).get("wall_seconds_caller")
                                  or result.get("wall_seconds_caller")}, ensure_ascii=False),
              flush=True)
    complete = args.limit is None or args.limit >= len(load_inputs()[2])
    if not complete:
        print(json.dumps({"event": "limit_mode_no_publish", "count": len(results)}))
        # purge checkpoint du test borné pour ne pas polluer un run complet
        shutil.rmtree(run_root, ignore_errors=True)
        return 0
    doc = publish(results, selection, mesure, lot_dir, load_inputs()[2])
    shutil.rmtree(run_root, ignore_errors=True)
    print(json.dumps({"event": "lot100_published", "totaux": doc["totaux"]}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
