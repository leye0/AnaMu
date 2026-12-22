"""Garde-fou r51 — patterns jazz/blues nommes (grille 12, walking, comping, swing ecrit).

Commande unique bornee :

    timeout 300 python3 analysis/validation/r51_jazz_patterns_guard.py
    timeout 300 python3 analysis/validation/r51_jazz_patterns_guard.py --countercase

Cas reels (Intent -> plan -> generate_realisation -> MIDI relu en ticks) :
1. ``grille_12_mesures`` — etiquettes du plan mesure par mesure contre les
   degres BLUES12_DEGREES realises en dominantes-septiemes (I7/IV7/V7),
   jamais le squelette I-ii ; origine ``vocabulary`` citee par mesure.
2. ``walking_bass_comping`` — walking relu dans le MIDI : une note par
   temps sur >= 90 % des temps, hauteurs publiees par mesure identiques
   au MIDI, pas conjoints (<= 7 demi-tons, frontieres comprises) ;
   comping relu au MIDI : attaques aux contretemps declares (offset de
   noire = split declare), aucune attaque sur les temps (distinct du plaque).
3. ``swing_ecrit_motif`` — paires relues par swing_relations.pair_observation
   sur les onsets du MIDI produit : ratio median hors [0,9;1,1], ratios
   par section coherents avec le temoin OPERC-160 (320/160 a PPQ 480) ;
   motif theme cite par concept_id motif.exact_recurrence retrouve a la
   relecture (soprano S1 == S3, improvisation S2 distincte).

Contre-cas (--countercase) : grille mutee en ii, pas de walking abrupte,
comping plaque sur les temps, ratio median 1:1 — tous detectes nommes.

Sorties temporaires sous $TMPDIR, nettoyees ; code 0 ssi tous les cas PASS.
Swing percu jamais infere : seuls les rapports de ticks sont verifies.
"""

from __future__ import annotations

import io
import json
import os
import shutil
import sys
import time
from fractions import Fraction
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
ANALYSIS = REPO / "analysis"
if str(ANALYSIS) not in sys.path:
    sys.path.insert(0, str(ANALYSIS))
os.environ.setdefault("TMPDIR", "/mnt/new-home/leon-linux/home/leon/projects/devagent/data/tmp")

import mido  # noqa: E402

from anamu.composition_generation import generate_realisation  # noqa: E402
from anamu.composition_intent import build_structured_intent  # noqa: E402
from anamu.composition_plan import BLUES12_DEGREES, build_composition_plan  # noqa: E402
from anamu_analysis.swing_relations import pair_observation  # noqa: E402

EXPECTED_LABELS_C = ["I7", "I7", "I7", "I7", "IV7", "IV7",
                     "I7", "I7", "V7", "V7", "I7", "V7"]
PPQ = 480
BAR_TICKS = 4 * PPQ
RESULTS: list[dict] = []


def _record(name: str, ok: bool, detail: str, extra: dict | None = None) -> None:
    row = {"cas": name, "statut": "PASS" if ok else "FAIL", "detail": detail}
    if extra:
        row["extra"] = extra
    RESULTS.append(row)
    print(json.dumps(row, ensure_ascii=False, sort_keys=True), flush=True)


# --------------------------------------------------------------------------- #
# Verificateurs purs (reutilises par les contre-cas)                          #
# --------------------------------------------------------------------------- #

def check_grid(labels_by_section: dict[str, list[str]]) -> list[str]:
    errors: list[str] = []
    for sid, labels in sorted(labels_by_section.items()):
        if len(labels) != 12:
            errors.append(f"grille {sid} : {len(labels)} etiquettes (12 mesures exigees)")
            continue
        for pos, (label, expected) in enumerate(zip(labels, EXPECTED_LABELS_C)):
            if label != expected:
                errors.append(f"grille {sid} mesure {pos + 1} : etiquette {label!r} "
                              f"!= {expected} (degre {BLUES12_DEGREES[pos]})")
            if label.lower().startswith("ii"):
                errors.append(f"grille {sid} mesure {pos + 1} : squelette I-ii detecte ({label!r})")
    return errors


def check_walking(published: list[list[int]], midi_measures: list[list[int]]) -> list[str]:
    errors: list[str] = []
    flat_pub = [p for measure in published for p in measure]
    flat_midi = [p for measure in midi_measures for p in measure]
    if flat_pub != flat_midi:
        errors.append(f"walking : hauteurs publiees != MIDI ({len(flat_pub)} vs {len(flat_midi)} notes)")
    for idx, measure in enumerate(midi_measures):
        if len(measure) != 4:
            errors.append(f"walking : mesure {idx} a {len(measure)} notes (une par temps = 4)")
    for a, b in zip(flat_midi, flat_midi[1:]):
        if abs(b - a) > 7:
            errors.append(f"walking : pas non conjoint {a}->{b} (> 7 demi-tons)")
            break
    beats_total = 4 * len(midi_measures)
    coverage = len(flat_midi) / beats_total if beats_total else 0.0
    if coverage < 0.9:
        errors.append(f"walking : couverture {coverage:.2f} < 0.90 des temps")
    return errors


def check_comping(onset_offsets_in_beat: list[int], declared_split_ticks: int = 320) -> list[str]:
    errors: list[str] = []
    if not onset_offsets_in_beat:
        return ["comping : aucune attaque relue"]
    for off in onset_offsets_in_beat:
        if off == 0:
            errors.append("comping : attaque sur un temps (plaque), contretemps exige")
            break
        if off != declared_split_ticks:
            errors.append(f"comping : offset {off} ticks != split declare {declared_split_ticks}")
            break
    return errors


def check_swing(ratios_by_section: dict[str, list[Fraction]], declared_ratio: Fraction) -> list[str]:
    errors: list[str] = []
    all_ratios = [r for ratios in ratios_by_section.values() for r in ratios]
    if not all_ratios:
        return ["swing : aucune paire relue"]
    ordered = sorted(all_ratios)
    median = ordered[len(ordered) // 2] if len(ordered) % 2 else \
        (ordered[len(ordered) // 2 - 1] + ordered[len(ordered) // 2]) / 2
    if Fraction(9, 10) <= median <= Fraction(11, 10):
        errors.append(f"swing : ratio median {float(median):.3f} dans [0,9;1,1] (declare exige hors intervalle)")
    for sid, ratios in sorted(ratios_by_section.items()):
        if not ratios:
            errors.append(f"swing : section {sid} sans paire")
            continue
        for ratio in ratios:
            if ratio != declared_ratio:
                errors.append(f"swing : section {sid} ratio {ratio} != declare {declared_ratio}")
                break
    return errors


# --------------------------------------------------------------------------- #
# Parcours reel                                                               #
# --------------------------------------------------------------------------- #

def _build():
    intent = build_structured_intent(
        style_frame="jazz blues grille 12 mesures, swing ecrit", form="aba",
        instrumentation=["violin", "double_bass", "piano"],
        duration={"target_seconds": 120}, tonality={"tonic": "C", "mode": "major"},
        desired_motifs_traits=[], constraints=[],
        acceptance_criteria=["grille blues12 relue mesure par mesure"])
    params = {"bars_per_section": 12, "bars_per_chord": 1,
              "jazz_blues_grid": "blues12", "swing_written": "two_to_one",
              "figuration_by_section": {
                  s: {"double_bass": "walking_bass", "piano": "comping", "violin": "none"}
                  for s in ("S1", "S2", "S3")}}
    plan = build_composition_plan(intent, None, params)
    real = generate_realisation(plan, seed=7)
    return plan, real


def _track_notes(midi_bytes: bytes) -> dict[str, list[tuple[int, int]]]:
    """{track_name: [(tick_absolu, pitch)]} des note_on velocite > 0."""
    mf = mido.MidiFile(file=io.BytesIO(midi_bytes))
    out: dict[str, list[tuple[int, int]]] = {}
    for track in mf.tracks:
        name = next((m.name for m in track if m.type == "track_name"), "sans_nom")
        tick = 0
        notes: list[tuple[int, int]] = []
        for msg in track:
            tick += int(msg.time)
            if msg.type == "note_on" and int(getattr(msg, "velocity", 0)) > 0:
                notes.append((tick, int(msg.note)))
        out[str(name)] = notes
    return out


def _sections_notes(notes: list[tuple[int, int]]) -> dict[str, list[int]]:
    sections: dict[str, list[int]] = {}
    for tick, pitch in sorted(notes):
        sections.setdefault(f"S{tick // (12 * BAR_TICKS) + 1}", []).append(pitch)
    return sections


def _run_countercases() -> int:
    failures: list[str] = []

    bad_grid = {"S1": list(EXPECTED_LABELS_C)}
    bad_grid["S1"][4] = "ii7"
    results = {
        "grille_mutiee_ii": check_grid(bad_grid),
        "walking_saut": check_walking([[48, 52, 55, 59]], [[48, 52, 55, 72]]),
        "walking_mismatch": check_walking([[48, 52, 55, 59]], [[48, 52, 55, 60]]),
        "comping_plaque": check_comping([0, 0, 320]),
        "swing_1_1": check_swing({"S1": [Fraction(1, 1)]}, Fraction(2, 1)),
    }
    required = {
        "grille_mutiee_ii": "squelette I-ii",
        "walking_saut": "pas non conjoint",
        "walking_mismatch": "hauteurs publiees != MIDI",
        "comping_plaque": "attaque sur un temps",
        "swing_1_1": "ratio median",
    }
    for name, errs in results.items():
        if errs and any(required[name] in e for e in errs):
            print(f"ROUGE (attendu) contre-cas {name} : {errs[0]}")
        else:
            failures.append(name)
            print(f"VERT INATTENDU contre-cas {name} : marque absente ({errs!r})")
    if failures:
        print(f"ROUGE garde-fou r51 --countercase : non detectes {failures}")
        return 1
    print("VERT garde-fou r51 --countercase : tous les contre-cas detectes nommes.")
    return 0


def main() -> int:
    if "--countercase" in sys.argv:
        return _run_countercases()
    started = time.monotonic()
    base = Path(os.environ["TMPDIR"]) / "r51-jazz-patterns-garde-fou"
    shutil.rmtree(base, ignore_errors=True)
    base.mkdir(parents=True, exist_ok=True)
    try:
        plan, real = _build()
        plan_dict = plan.to_dict()
        labels_by_section = {str(s.get("section_id")): list(s.get("chord_labels") or [])
                             for s in plan_dict.get("sections") or []}
        grid_errors = check_grid(labels_by_section)
        origins_ok = all(
            all(o.get("origin") == "vocabulary" and o.get("unit_id") == "r51_grille_blues_12_dominantes"
                for o in (s.get("label_origins") or []))
            for s in plan_dict.get("sections") or [])
        _record("grille_12_mesures",
                plan.executable and not grid_errors and origins_ok and real.status == "proposed",
                (f"sections={sorted(labels_by_section)} erreurs={grid_errors} "
                 f"origines_vocabulary_par_mesure={origins_ok} plan_executable={plan.executable} "
                 f"realisation={real.status}"),
                {"labels_by_section": labels_by_section})

        midi_bytes, _exp = real.export_midi()
        (base / "r51-patterns.mid").write_bytes(midi_bytes)
        tracks = _track_notes(midi_bytes)
        bass_notes = tracks.get("double_bass_1") or []
        piano_notes = tracks.get("piano_1") or []
        violin_notes = tracks.get("violin_1") or []

        published_measures: list[list[int]] = []
        walking_metrics = real.metrics.get("walking_bass_by_section") or {}
        for sid in ("S1", "S2", "S3"):
            for measure in (walking_metrics.get(sid) or {}).get("measures") or []:
                published_measures.append(list(measure.get("pitches") or []))
        midi_measures_map: dict[int, list[int]] = {}
        for tick, pitch in sorted(bass_notes):
            midi_measures_map.setdefault(tick // BAR_TICKS, []).append(pitch)
        midi_measures = [midi_measures_map[i] for i in sorted(midi_measures_map)]
        walking_errors = check_walking(published_measures, midi_measures)
        piano_onsets = sorted({tick for tick, _p in piano_notes})
        comping_errors = check_comping([tick % PPQ for tick in piano_onsets])
        coverage = len(bass_notes) / (36 * 4)
        _record("walking_bass_comping",
                not walking_errors and not comping_errors and real.status == "proposed",
                (f"walking notes={len(bass_notes)} couverture={coverage:.2f} "
                 f"erreurs_walking={walking_errors} erreurs_comping={comping_errors} "
                 f"piano_onsets={len(piano_onsets)} offsets={sorted({t % PPQ for t in piano_onsets})}"),
                {"published_measures": published_measures[:2],
                 "midi_measures_first": midi_measures[:2]})

        # Swing : paires beat -> contretemps comping -> beat suivant, relues
        # par swing_relations.pair_observation sur les onsets du MIDI.
        all_onsets = sorted({tick for notes in (bass_notes, piano_notes, violin_notes)
                             for tick, _p in notes})
        onset_set = set(all_onsets)
        ratios_by_section: dict[str, list[Fraction]] = {}
        for beat in range(36 * 4):
            a = beat * PPQ
            c = a + PPQ
            mid = a + 320
            if a in onset_set and mid in onset_set and c in onset_set:
                obs = pair_observation((a, f"beat{beat}"), (mid, f"off{beat}"),
                                       (c, f"beat{beat + 1}"), origin=0, period=PPQ)
                ratio_parts = obs["ratio"]
                ratio = Fraction(int(ratio_parts[0]), int(ratio_parts[1]))
                sid = f"S{beat // 48 + 1}"
                ratios_by_section.setdefault(sid, []).append(ratio)
        swing_errors = check_swing(ratios_by_section, Fraction(2, 1))
        published_swing = real.metrics.get("swing_written") or {}
        swing_published_ok = (
            published_swing.get("median_ratio") == [2, 1]
            and published_swing.get("pair_count") == sum(len(v) for v in ratios_by_section.values()))

        soprano_sections = _sections_notes(violin_notes)
        theme = soprano_sections.get("S1") or []
        improv = soprano_sections.get("S2") or []
        retour = soprano_sections.get("S3") or []
        motif_metrics = (real.metrics.get("jazz_blues_motifs") or [{}])[0]
        motif_ok = (
            bool(theme) and retour == theme and improv != theme
            and motif_metrics.get("concept_id") == "motif.exact_recurrence"
            and any(d.get("kind") == "forme_jazz_theme_improvisation_retour"
                    for d in plan_dict.get("decisions") or []))
        _record("swing_ecrit_motif",
                not swing_errors and swing_published_ok and motif_ok,
                (f"paires_par_section={{ {', '.join(f'{k}:{len(v)}' for k, v in sorted(ratios_by_section.items()))} }} "
                 f"erreurs_swing={swing_errors} publie_median={published_swing.get('median_ratio')} "
                 f"publie_paires={published_swing.get('pair_count')} motif_ok={motif_ok} "
                 f"theme={theme} improvisation={improv} retour={retour}"),
                {"ratios_by_section": {k: [f"{r.numerator}/{r.denominator}" for r in v]
                                       for k, v in sorted(ratios_by_section.items())},
                 "theme_soprano": theme, "improvisation_soprano": improv})
    finally:
        shutil.rmtree(base, ignore_errors=True)
    failed = [r for r in RESULTS if r["statut"] != "PASS"]
    elapsed = time.monotonic() - started
    if failed:
        print(f"ROUGE garde-fou r51 : {len(failed)} cas en echec ({elapsed:.1f}s).")
        return 1
    print(f"VERT garde-fou r51 : 3 cas PASS ({elapsed:.1f}s).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
