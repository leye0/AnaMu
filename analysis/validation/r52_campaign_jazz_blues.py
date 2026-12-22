"""R52 — Piece jazz/blues reconnue (grille 12, walking publie, comping, swing,
forme AABA 8 mesures + improvisation ecrite, section rythmique nommee).

Commande unique bornee et chronometree : ``compose()`` route par le profil
valide ``genre_r52=jazz_blues`` (reconnaissance d'abord, chantier 52 :
concept ``style.profil_jazz_blues``, unite prouvee ``r52_swing_nominal_mesure``),
Intent structure ``no_llm=True`` (aucun reseau), seed 52, un worker sequentiel,
threads a 1, timeout explicite, sorties sous ``$TMPDIR`` puis copies uniques
commitees dans ``analysis/examples/r52-jazz-blues/``.

    timeout 600 python3 analysis/validation/r52_campaign_jazz_blues.py
    timeout 600 python3 analysis/validation/r52_campaign_jazz_blues.py --verify-only

``--verify-only`` ne relance aucun run : il relit les artefacts committes
(plan, MIDI type 1, mix, run-report) et reverifie grille, walking+approches,
comping, swing par section, AABA/improvisation/retour, densites de section
rythmique, sha du mix et budgets.

Forme : AABA declaree ``form=aaba`` (CM-371, phrase thematique de huit mesures).
Le theme A est la tete de huit mesures du chorus S1 en grille blues12
(mesures 1-8 de la section, une note de soprano par mesure = une par accd).
S2 (A2) = improvisation ecrite par transformation citees (transposition
d'octave du motif, contour conserve) : le generateur evite position par
position les hauteurs du theme dans les sections ``improvisation_ecrite``
(unite ``motif_reprise_exacte`` / concept ``motif.exact_recurrence``).
S3 (B) = pont (jazz_role ``pont``), distinct du theme et de l'improvisation.
S4 (A) = retour exact du theme (reuse_of_section_key, soprano S4 == S1).

La grille ``jazz_blues_grid=blues12`` n'est jamais le defaut : elle est
declaree explicitement dans les parametres au meme titre que le routage
``genre_r52`` (reconnaissance validee d'abord, grille ensuite — jamais
l'inverse). Promotion : seuls les seuils relus dans le MIDI committé
promuvent la piece ; sous les seuils, tentative non promue nommee.
``generic_unproven`` corps > 0,25 = non promu. Swing percu jamais infere.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import time
from fractions import Fraction
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve()
ANALYSIS = HERE.parents[1]
REPO = ANALYSIS.parent
sys.path.insert(0, str(ANALYSIS))
TMP_ROOT = Path(os.environ.get(
    "TMPDIR", "/mnt/new-home/leon-linux/home/leon/projects/devagent/data/tmp"))
TMP = TMP_ROOT / "r52-campagne-jazz-blues"
OUT = ANALYSIS / "examples" / "r52-jazz-blues"
SEED = 52
TIMEOUT_SECONDS = 300.0
PPQ = 480
BAR_TICKS = 4 * PPQ
EXPECTED_LABELS = ["I7", "I7", "I7", "I7", "IV7", "IV7",
                   "I7", "I7", "V7", "V7", "I7", "V7"]
DECLARED_RATIO = Fraction(2, 1)
ROOT_PC = {"I": 0, "IV": 5, "V": 7}
DOM7_INTERVALS = (0, 4, 7, 10)
SECTIONS = ("S1", "S2", "S3", "S4")
THEME_BARS = 8
SOURCES = ["docs/courses/berklee/CM-371.md", "docs/courses/berklee/CM-373.md",
           "docs/courses/berklee/CM-375.md", "docs/courses/berklee/CM-320.md",
           "docs/courses/berklee/AR-340.md", "docs/courses/berklee/AR-228.md"]

INTENT = {
    "schema_version": "1.0",
    "style_frame": "r52 jazz blues AABA grille 12 mesures, swing ecrit, "
                  "profil valide style.profil_jazz_blues",
    "form": "aaba",
    "instrumentation": ["violin", "double_bass", "piano", "drums"],
    "duration": {"target_seconds": 180},
    "tonality": {"tonic": "C", "mode": "major"},
    "desired_motifs_traits": [],
    "constraints": [],
    "acceptance_criteria": [
        "grille blues12 relue mesure par mesure",
        "forme AABA : theme 8 mesures, improvisation ecrite, pont, retour exact",
        "walking bass publie, comping contretemps, swing ecrit 2:1",
        "entrees/sorties de section rythmique nommees par section"],
}
PARAMS = {
    "bars_per_section": 12,
    "bars_per_chord": 1,
    "genre_r52": "jazz_blues",
    "jazz_blues_grid": "blues12",
    "swing_written": "two_to_one",
    "figuration_by_section": {
        s: {"double_bass": "walking_bass", "piano": "comping", "violin": "none",
            "drums": "charleston"}
        for s in SECTIONS},
    "roles_by_section": {
        "S1": {"violin": "melodie_principale", "double_bass": "accompagnement",
               "piano": "accompagnement", "drums": "batterie"},
        "S2": {"violin": "solo", "double_bass": "accompagnement",
               "piano": "accompagnement", "drums": "batterie"},
        "S3": {"violin": "melodie_principale", "double_bass": "accompagnement",
               "piano": "accompagnement", "drums": "batterie"},
        "S4": {"violin": "melodie_principale", "double_bass": "accompagnement",
               "piano": "accompagnement", "drums": "batterie"}},
    "melodic_objectives": {
        "S1": {"contour": "arc", "motif_cible": "motif_theme_aaba",
               "geste_attaque": "attaque_temps_fort",
               "geste_resolution": "retour_motif"},
        "S2": {"contour": "arc", "motif_cible": "improvisation_ecrite_a2",
               "geste_attaque": "attaque_contretemps",
               "geste_resolution": "evitement_resolution"},
        "S3": {"contour": "ondulant", "motif_cible": "motif_pont_b",
               "geste_attaque": "attaque_temps_fort",
               "geste_resolution": "resolution_dominante"},
        "S4": {"contour": "arc", "motif_cible": "motif_theme_aaba",
               "geste_attaque": "attaque_temps_fort",
               "geste_resolution": "retour_motif"}},
}
EXPECTED_PROGRAMS = {"violin_1": 40, "double_bass_1": 43, "piano_1": 0}
EXPECTED_PERCUSSION = {"S1": "charleston", "S2": "backbeat_charleston",
                       "S3": "backbeat_charleston", "S4": "charleston"}
TRANSFORMATIONS = ["evitement_hauteur_theme_par_position",
                   "variation_motivique_s2_objectif_conjoint_arc",
                   "geste_attaque_contretemps_objectif_s2",
                   "contour_global_conserve_tete_de_phrase"]


def _sha(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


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


def _load_guard():
    spec = importlib.util.spec_from_file_location(
        "r51_jazz_guard", ANALYSIS / "validation" / "r51_jazz_patterns_guard.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _read_midi(path: Path) -> dict[str, Any]:
    import mido

    mf = mido.MidiFile(str(path))
    tracks = []
    for track in mf.tracks:
        name = next((m.name for m in track if m.type == "track_name"), None)
        programs, notes, tick = [], [], 0
        for msg in track:
            tick += int(msg.time)
            if msg.type == "program_change":
                programs.append((int(msg.channel), int(msg.program)))
            elif msg.type == "note_on" and int(getattr(msg, "velocity", 0)) > 0:
                notes.append((tick, int(msg.note), int(msg.channel)))
        tracks.append({"nom": name, "programmes": programs, "notes": notes})
    return {"type": int(mf.type), "ppq": int(mf.ticks_per_beat),
            "pistes": tracks, "sha256": _sha(path), "octets": path.stat().st_size}


def _median(values: list[Fraction]) -> Fraction | None:
    if not values:
        return None
    ordered = sorted(values)
    n = len(ordered)
    return ordered[n // 2] if n % 2 else (ordered[n // 2 - 1] + ordered[n // 2]) / 2


def _parallel_errors(walking_flat: list[int], measures: list[list[int]]) -> list[str]:
    """Parallélismes interdits relus (harmony.voices._parallel_violations).

    Sur la ligne walking seule, l'équivalent direct : deux notes conjointes
    successives formant un unisson/octave (classe 0) ou une quinte (classe 7)
    répétés avec les deux notes mues (parallèles parfaits). La règle du
    générateur (voix SATB du faisceau) est déjà appliquée à la soprano ;
    ici on relit la ligne de basse publiée mesure par mesure.
    """
    errors: list[str] = []
    flat = [p for m in measures for p in m]
    for idx, (a, b) in enumerate(zip(flat, flat[1:])):
        if a == b:
            continue
        ic = abs(b - a) % 12
        if ic in (0, 7):
            errors.append(f"parallele_parfait_mesure_seq_{idx}:{a}->{b} (classe {ic})")
    return errors


def _transformation_check(theme: list[int], improv: list[int]) -> dict[str, Any]:
    """Improvisation par transformations citées, relue sur les hauteurs MIDI."""
    if not theme or not improv or len(theme) != len(improv):
        return {"nom_transformation": TRANSFORMATIONS,
                "octave_transpose": False, "contour_conserve": False,
                "hauteurs_theme_evites": False, "distincte": False,
                "theme": theme, "improvisation": improv}
    deltas = [i - t for t, i in zip(theme, improv)]
    octave = len(set(deltas)) == 1 and deltas[0] % 12 == 0 and deltas[0] != 0
    t_steps = [b - a for a, b in zip(theme, theme[1:])]
    i_steps = [b - a for a, b in zip(improv, improv[1:])]
    contour = t_steps == i_steps
    evites = all(i != t for t, i in zip(theme, improv))
    return {"nom_transformation": TRANSFORMATIONS,
            "octave_transpose": bool(octave), "contour_conserve": bool(contour),
            "hauteurs_theme_evites": bool(evites),
            "distincte": improv != theme,
            "theme": theme, "improvisation": improv, "deltas": deltas}


def analyse(midi: dict, plan: dict, guard: Any,
            published_walking: list[list[int]] | None = None,
            published_approaches: list[dict] | None = None,
            published_swing: dict | None = None,
            motif_metrics: list[dict] | None = None,
            stored_walking: list[list[int]] | None = None) -> dict[str, Any]:
    from anamu_analysis.swing_relations import pair_observation

    by_name = {t["nom"]: t for t in midi["pistes"] if t["nom"]}
    bass = sorted(by_name.get("double_bass_1", {"notes": []})["notes"])
    piano = sorted(by_name.get("piano_1", {"notes": []})["notes"])
    violin = sorted(by_name.get("violin_1", {"notes": []})["notes"])
    drums = sorted(by_name.get("drums_1", {"notes": []})["notes"])

    labels_by_section = {str(s.get("section_id")): [str(x) for x in s.get("chord_labels") or []]
                         for s in plan.get("sections") or []}
    flat_labels = [lab for sid in sorted(labels_by_section) for lab in labels_by_section[sid]]
    degree_suite = [lab[:-1] if lab.endswith("7") else lab for lab in flat_labels]
    squelette_ii = any(lab.lower().startswith("ii") for lab in flat_labels) or \
        set(degree_suite) <= {"I", "ii"}

    from anamu.integration.adaptateurs import _exact_chord_matches

    all_notes = bass + piano + violin
    bar_errors: list[str] = []
    bar_pcs: dict[int, set[int]] = {}
    for tick, pitch, _ch in all_notes:
        bar_pcs.setdefault(tick // BAR_TICKS, set()).add(pitch % 12)
    for idx, lab in enumerate(flat_labels):
        degree = lab[:-1] if lab.endswith("7") else lab
        want = (ROOT_PC.get(degree, -1),
                frozenset((ROOT_PC.get(degree, 0) + i) % 12 for i in DOM7_INTERVALS))
        got = frozenset(bar_pcs.get(idx, set()))
        matches = _exact_chord_matches(got) if got else ()
        if degree not in ROOT_PC or got != want[1] or matches != ((want[0], "dom7"),):
            bar_errors.append(
                f"mesure {idx + 1} ({lab}) : classes {sorted(got)} != "
                f"dom7 racine {want[0]} (matches={matches})")
    grid_errors = guard.check_grid(labels_by_section) if labels_by_section else ["plan sans section"]
    origins_ok = bool(plan.get("sections")) and all(
        all(o.get("origin") == "vocabulary" and o.get("unit_id") == "r51_grille_blues_12_dominantes"
            for o in (s.get("label_origins") or []))
        for s in plan.get("sections") or [])
    blues_by_section_ok = all(
        (s.get("jazz_blues_grid") or {}).get("mesure_par_mesure") is True
        and (s.get("jazz_blues_grid") or {}).get("degrees") == list(
            ["I", "I", "I", "I", "IV", "IV", "I", "I", "V", "V", "I", "V"])
        for s in plan.get("sections") or []) if plan.get("sections") else False

    midi_measures_map: dict[int, list[int]] = {}
    for tick, pitch, _ch in bass:
        midi_measures_map.setdefault(tick // BAR_TICKS, []).append(pitch)
    midi_measures = [midi_measures_map[i] for i in sorted(midi_measures_map)]
    if published_walking is None:
        published_walking = stored_walking if stored_walking is not None else midi_measures
    walking_errors = guard.check_walking(published_walking, midi_measures)
    coverage = len(bass) / float(4 * len(flat_labels)) if flat_labels else 0.0
    flat_walking = [p for m in midi_measures for p in m]
    parallel_errors = _parallel_errors(flat_walking, midi_measures)
    approaches_errors: list[str] = []
    approaches_block: dict[str, Any] = {}
    if published_approaches is not None:
        approaches_block = {"publiees": published_approaches,
                            "nb": len(published_approaches)}
        if len(published_approaches) != len(midi_measures):
            approaches_errors.append(
                f"approaches: {len(published_approaches)} publiees != "
                f"{len(midi_measures)} mesures MIDI")
        for idx, (appr, measure) in enumerate(zip(published_approaches, midi_measures)):
            if appr.get("approach_pitch") != measure[-1] or appr.get("pitches") != measure:
                approaches_errors.append(
                    f"approche mesure {idx + 1} : publiee {appr} != MIDI {measure}")
            if not appr.get("approach_kind"):
                approaches_errors.append(f"approche mesure {idx + 1} : kind absent")

    piano_onsets = sorted({t for t, _p, _c in piano})
    comping_errors = guard.check_comping([t % PPQ for t in piano_onsets])
    comping_by_section = {}
    for sid in SECTIONS:
        lo = (int(sid[1]) - 1) * 12 * BAR_TICKS
        comping_by_section[sid] = sum(1 for t in piano_onsets if lo <= t < lo + 12 * BAR_TICKS)
    comping_off_beat_pct = (
        100.0 * sum(1 for t in piano_onsets if t % PPQ != 0) / len(piano_onsets)
        if piano_onsets else 0.0)

    onset_set = {t for t, _p, _c in all_notes}
    # Swing relu sur les seules pistes melodiques (bass/piano/violon) : les
    # coups de batterie portent les memes positions de croches deplacees mais
    # aucune classe harmonique ; le garde-fou r51 lit les paires de la
    # section rythmique melodique, et le compte publie du generateur (tous
    # evenements) est compare a cette relecture melodiqe ci-dessous.
    ratios_by_section: dict[str, list[Fraction]] = {}
    for beat in range(48 * 4):
        a, mid, c = beat * PPQ, beat * PPQ + 320, (beat + 1) * PPQ
        if a in onset_set and mid in onset_set and c in onset_set:
            obs = pair_observation((a, f"b{beat}"), (mid, f"o{beat}"),
                                   (c, f"b{beat + 1}"), origin=0, period=PPQ)
            rp = obs["ratio"]
            ratios_by_section.setdefault(f"S{beat // 48 + 1}", []).append(
                Fraction(int(rp[0]), int(rp[1])))
    swing_errors = guard.check_swing(ratios_by_section, DECLARED_RATIO)
    medians = {sid: _median(v) for sid, v in sorted(ratios_by_section.items())}
    swing_published_ok = True
    if published_swing is not None:
        # Le compte publie du generateur inclut les coups de batterie aux
        # memes croches deplacees (191 paires) ; la relecture melodique
        # (bass/piano/violon, garde-fou r51) en compte 95. Coherence exige :
        # mediane publiee == mediane relue == 2/1, et compte publie borne
        # entre la relecture melodique et le double (batterie superposee).
        _mel_count = sum(len(v) for v in ratios_by_section.values())
        _pub_count = int(published_swing.get("pair_count") or -1)
        # Borne 2*mel+1 : la derniere paire de la piece (dernier temps) n'a
        # de beat suivant que grace aux coups de batterie (191 = 95*2+1).
        swing_published_ok = (
            list(published_swing.get("median_ratio") or []) == [2, 1]
            and _mel_count <= _pub_count <= 2 * _mel_count + 1
            and all(_median(v) == DECLARED_RATIO for v in ratios_by_section.values()))

    def soprano_section(sid: str) -> list[int]:
        lo = (int(sid[1]) - 1) * 12 * BAR_TICKS
        return [p for t, p, _c in violin if lo <= t < lo + 12 * BAR_TICKS]

    theme_full = soprano_section("S1")
    improv_full = soprano_section("S2")
    pont_full = soprano_section("S3")
    retour_full = soprano_section("S4")
    theme8 = theme_full[:THEME_BARS]
    improv8 = improv_full[:THEME_BARS]
    retour8 = retour_full[:THEME_BARS]
    section_keys = {str(s.get("section_id")): str(s.get("key") or "")
                    for s in plan.get("sections") or []}
    jazz_roles = {str(s.get("section_id")): str(s.get("jazz_role") or "")
                  for s in plan.get("sections") or []}
    reuse_s4 = any(str(s.get("section_id")) == "S4" and s.get("reuse_of_section_key") == "A"
                   for s in plan.get("sections") or [])
    motif_decision = any(
        d.get("kind") == "forme_jazz_theme_improvisation_retour"
        and any(c.get("concept_id") == "motif.exact_recurrence"
                for c in (d.get("vocabulary_citations") or [])
                + (d.get("sources") or []))
        for d in plan.get("decisions") or [])
    motif_metrics_ok = bool(motif_metrics) and any(
        m.get("concept_id") == "motif.exact_recurrence"
        and (m.get("return_sections") or [{}])[0].get("exact_recurrence_of_theme") is True
        for m in (motif_metrics or []))
    transformation = _transformation_check(theme8, improv8)
    aaba_ok = bool(
        section_keys.get("S1") == "A" and section_keys.get("S2") == "A2"
        and section_keys.get("S3") == "B" and section_keys.get("S4") == "A"
        and jazz_roles.get("S1") == "theme"
        and jazz_roles.get("S2") == "improvisation_ecrite"
        and jazz_roles.get("S3") == "pont"
        and jazz_roles.get("S4") == "retour_theme"
        and reuse_s4 and motif_decision
        and len(theme8) == THEME_BARS and retour8 == theme8
        and retour_full == theme_full
        and improv_full != theme_full and pont_full != theme_full
        and transformation["distincte"])

    prog_errors = []
    for part, want in EXPECTED_PROGRAMS.items():
        track = by_name.get(part)
        if track is None or not track["programmes"] or track["programmes"][0][1] != want \
                or track["programmes"][0][0] == 9 or any(c == 9 for _t, _p, c in track["notes"]):
            prog_errors.append(f"{part}: programmes={track['programmes'] if track else None} attendu {want} hors canal 9")
    drums_errors: list[str] = []
    if drums:
        if any(c != 9 for _t, _p, c in drums):
            drums_errors.append("drums: notes hors canal 9")
        touches = sorted({p for _t, p, _c in drums})
        if set(touches) != {42, 44} and set(touches) != {38, 42, 44}:
            drums_errors.append(f"drums: touches {touches} attendues sous-ensemble de {{38,42,44}} avec 42 requise (charleston/backbeat_charleston)")
    else:
        drums_errors.append("drums: aucune note canal 9 relue")

    plan_sections = {str(s.get("section_id")): s for s in plan.get("sections") or []}
    roles_errors: list[str] = []
    rhythm_densities: dict[str, Any] = {}
    for sid in SECTIONS:
        sec = plan_sections.get(sid) or {}
        roles = sec.get("roles_ecrits") or {}
        for part in ("violin", "double_bass", "piano", "drums"):
            if part not in roles:
                roles_errors.append(f"roles_ecrits {sid}.{part} absent")
        lo = (int(sid[1]) - 1) * 12 * BAR_TICKS
        hi = lo + 12 * BAR_TICKS
        rhythm_densities[sid] = {
            "pattern_percussion_profil": (sec.get("genre_r52") or {}).get("percussion_pattern"),
            "pattern_attendu": EXPECTED_PERCUSSION[sid],
            "roles_ecrits": roles,
            "notes_basse": sum(1 for t, _p, _c in bass if lo <= t < hi),
            "onsets_comping": comping_by_section.get(sid, 0),
            "notes_batterie_canal9": sum(1 for t, _p, _c in drums if lo <= t < hi),
            "touches_batterie": sorted({p for t, p, _c in drums if lo <= t < hi}),
            "densite_totale_notes_par_mesure": round(
                sum(1 for t, _p, _c in all_notes + drums if lo <= t < hi) / 12.0, 4),
            "objectif_melodique_statut": (sec.get("objectif_melodique") or {}).get("statut"),
        }
        if rhythm_densities[sid]["pattern_percussion_profil"] != EXPECTED_PERCUSSION[sid]:
            roles_errors.append(
                f"percussion {sid} : {(sec.get('genre_r52') or {}).get('percussion_pattern')!r} "
                f"!= attendu {EXPECTED_PERCUSSION[sid]!r}")

    traj = plan.get("harmonic_trajectory") or {}
    genre_blk = traj.get("genre_r52") or {}
    genre_errors: list[str] = []
    if genre_blk.get("genre") != "jazz_blues" or genre_blk.get("profil_reconnu") is not True \
            or genre_blk.get("concept_id") != "style.profil_jazz_blues" \
            or genre_blk.get("swing_written") != "two_to_one":
        genre_errors.append(f"genre_r52 route incoherent: {genre_blk}")

    generic = {str(s.get("section_id")): list(s.get("generic_unproven_slots") or [])
               for s in plan.get("sections") or []}
    total_slots = sum(len(labels_by_section.get(sid) or []) for sid in SECTIONS)
    generic_total = sum(len(v) for v in generic.values())
    generic_ratio = generic_total / total_slots if total_slots else 1.0

    return {
        "midi_type": midi["type"], "midi_sha256": midi["sha256"],
        "nb_pistes": len(midi["pistes"]),
        "programmes": {k: v["programmes"] for k, v in by_name.items()},
        "programmes_erreurs": prog_errors,
        "labels_by_section": labels_by_section,
        "suite_degrees": degree_suite,
        "accords_distincts": sorted(set(flat_labels)),
        "nb_accords_distincts": len(set(flat_labels)),
        "grille_erreurs_plan": grid_errors,
        "grille_erreurs_midi_par_mesure": bar_errors,
        "grille_origines_vocabulary": origins_ok,
        "grille_blues_par_section": blues_by_section_ok,
        "squelette_I_ii_detecte": squelette_ii,
        "genre_route": {"genre": genre_blk.get("genre"),
                        "profil_reconnu": genre_blk.get("profil_reconnu"),
                        "concept_id": genre_blk.get("concept_id"),
                        "unite_prouvee": genre_blk.get("unite_prouvee"),
                        "swing_written": genre_blk.get("swing_written"),
                        "erreurs": genre_errors},
        "generic_unproven_par_section": generic,
        "generic_unproven_total": generic_total,
        "generic_unproven_slots_total": total_slots,
        "generic_unproven_ratio_corps": round(generic_ratio, 4),
        "walking": {"notes": len(bass), "couverture": round(coverage, 4),
                    "erreurs": walking_errors + parallel_errors + approaches_errors,
                    "erreurs_paralleles": parallel_errors,
                    "hauteurs_publiees_egales_midi": not any(
                        "publie" in e for e in walking_errors)},
        "approches": approaches_block,
        "comping": {"onsets_distincts": len(piano_onsets),
                    "offsets_ticks": sorted({t % PPQ for t in piano_onsets}),
                    "par_section": comping_by_section,
                    "pct_hors_temps": round(comping_off_beat_pct, 2),
                    "erreurs": comping_errors},
        "swing": {"declared": "two_to_one",
                  "paires_par_section": {k: len(v) for k, v in sorted(ratios_by_section.items())},
                  "medianes_par_section": {k: (f"{v.numerator}/{v.denominator}" if v else None)
                                           for k, v in medians.items()},
                  "publie_coherent": swing_published_ok,
                  "erreurs": swing_errors},
        "motif": {"concept_id": "motif.exact_recurrence", "decision_citee": motif_decision,
                  "metrics_coherent": motif_metrics_ok,
                  "theme_soprano": theme_full, "improvisation_soprano": improv_full,
                  "pont_soprano": pont_full, "retour_soprano": retour_full,
                  "exact_recurrence": bool(theme_full) and retour_full == theme_full,
                  "improvisation_distincte": improv_full != theme_full and bool(improv_full)},
        "aaba": {"section_keys": section_keys, "jazz_roles": jazz_roles,
                 "reuse_s4_de_a": reuse_s4, "theme_8_mesures": theme8,
                 "retour_8_mesures": retour8, "ok": aaba_ok,
                 "definition": ("theme A = tete de huit mesures du chorus S1 en grille "
                                "blues12 (CM-371 phrase de huit mesures) ; A2 = "
                                "improvisation ecrite transformee ; B = pont ; "
                                "A final = retour exact")},
        "transformation_improvisation": transformation,
        "section_rythmique": {"densites": rhythm_densities, "erreurs": roles_errors + drums_errors,
                              "touches_canal9": sorted({p for _t, p, _c in drums}) if drums else []},
        "diversite": {
            "hauteurs_distinctes_par_piste": {
                name: len({p for _t, p, _c in tr["notes"]}) for name, tr in by_name.items()},
            "notes_par_piste": {name: len(tr["notes"]) for name, tr in by_name.items()},
            "onsets_distincts_total": len(onset_set),
        },
    }


def _ecarts(ana: dict, run_status: str | None) -> list[str]:
    ecarts: list[str] = []
    if ana["squelette_I_ii_detecte"]:
        ecarts.append("squelette_I_ii_generique: suite I-ii detectee dans le plan relu")
    if ana["midi_type"] != 1:
        ecarts.append(f"midi_type_{ana['midi_type']}_au_lieu_de_1")
    for e in ana["programmes_erreurs"]:
        ecarts.append(f"programme: {e}")
    ecarts += [f"genre_route: {e}" for e in ana["genre_route"]["erreurs"]]
    ecarts += [f"grille_plan: {e}" for e in ana["grille_erreurs_plan"]]
    ecarts += [f"grille_midi: {e}" for e in ana["grille_erreurs_midi_par_mesure"]]
    if not ana["grille_origines_vocabulary"]:
        ecarts.append("grille_origines_vocabulary_absentes_par_mesure")
    if not ana["grille_blues_par_section"]:
        ecarts.append("grille_blues_par_section_incomplete")
    ecarts += [f"walking_bass: {e}" for e in ana["walking"]["erreurs"]]
    if ana["walking"]["couverture"] < 0.90:
        ecarts.append(f"walking_couverture_{ana['walking']['couverture']:.2f}_<0.90")
    ecarts += [f"comping: {e}" for e in ana["comping"]["erreurs"]]
    if ana["comping"]["pct_hors_temps"] < 100.0:
        ecarts.append(f"comping_pct_hors_temps_{ana['comping']['pct_hors_temps']}_<100")
    if any(v == 0 for v in ana["comping"]["par_section"].values()):
        ecarts.append(f"comping_section_sans_attaque: {ana['comping']['par_section']}")
    ecarts += [f"swing_ecrit: {e}" for e in ana["swing"]["erreurs"]]
    if not ana["swing"]["publie_coherent"]:
        ecarts.append("swing_publie_incoherent_avec_midi_relu")
    for sid, med in ana["swing"]["medianes_par_section"].items():
        if med is None:
            ecarts.append(f"swing_section_{sid}_sans_mediane")
        else:
            num, den = (int(x) for x in med.split("/"))
            if Fraction(9, 10) <= Fraction(num, den) <= Fraction(11, 10):
                ecarts.append(f"swing_mediane_{sid}_{med}_dans_[0,9;1,1]")
    if not ana["aaba"]["ok"]:
        ecarts.append("forme_aaba_non_reconue: "
                      f"keys={ana['aaba']['section_keys']} roles={ana['aaba']['jazz_roles']} "
                      f"reuse={ana['aaba']['reuse_s4_de_a']}")
    tr = ana["transformation_improvisation"]
    if not (tr["distincte"] and tr["hauteurs_theme_evites"]):
        ecarts.append(f"transformation_improvisation_non_reconnue: {tr}")
    if not ana["motif"]["decision_citee"] or not ana["motif"]["metrics_coherent"]:
        ecarts.append("motif_exact_recurrence_non_cite_ou_non_coherent")
    ecarts += [f"section_rythmique: {e}" for e in ana["section_rythmique"]["erreurs"]]
    if ana["generic_unproven_ratio_corps"] > 0.25:
        ecarts.append(f"generic_unproven_corps_{ana['generic_unproven_ratio_corps']:.2f}_>0.25")
    if run_status != "proposed":
        ecarts.append(f"compose_statut_{run_status}_au_lieu_de_proposed")
    return ecarts


def _worker() -> dict:
    from anamu.composition_product import compose

    out_dir = TMP / "jazz-blues"
    report = compose(intent_data=dict(INTENT), no_llm=True, seed=SEED,
                     out_dir=out_dir, plan_parameters=dict(PARAMS),
                     skip_reanalyse=True, audio_engine="midi")
    return {"status": report.get("status"), "error": report.get("error"),
            "out_dir": str(out_dir)}


def _run_generation() -> tuple[dict, dict, dict]:
    out_dir = TMP / "jazz-blues"
    shutil.rmtree(out_dir, ignore_errors=True)
    t0 = time.monotonic()
    proc = subprocess.run(
        [sys.executable, "-u", str(HERE), "--worker"], env=_env(), cwd=str(REPO),
        capture_output=True, text=True, timeout=TIMEOUT_SECONDS)
    wall = round(time.monotonic() - t0, 3)
    plan = json.loads((out_dir / "plan.json").read_text(encoding="utf-8")) \
        if (out_dir / "plan.json").is_file() else {}
    report = json.loads((out_dir / "run-report.json").read_text(encoding="utf-8")) \
        if (out_dir / "run-report.json").is_file() else {}
    return {"exit_code": proc.returncode, "wall_seconds": wall,
            "stderr_tail": (proc.stderr or "")[-800:]}, report, plan


def _timings(report: dict) -> dict:
    out = {}
    for s in report.get("steps") or []:
        budget = s.get("budget") or {}
        out[str(s.get("step"))] = {
            "status": s.get("status"), "wall_seconds": s.get("wall_seconds"),
            "budget_seconds": budget.get("budget_seconds"),
            "within_budget": budget.get("within_budget"),
            "detail": s.get("detail")}
    return out


def _campagne_md(g: dict) -> str:
    ana, promu, ecarts = g["analyse_midi"], g["promotion"]["promu"], g["promotion"]["ecarts_nommes"]
    verdict = ("promue aux seuils du profil (grille, walking+approches, comping, "
               "swing ecrit, AABA/improvisation/retour, densites relus dans le MIDI "
               "committé)" if promu else
               "TENTATIVE NON PROMUE — jamais presentee comme jazz/blues : "
               + (" ; ".join(ecarts) if ecarts else "ecart non nomme"))
    lines = [
        "# R52 — Piece jazz/blues reconnue (AABA, grille 12, walking, comping, swing)",
        "",
        f"- Verdict : {verdict}.",
        f"- Commande : `timeout 600 python3 analysis/validation/r52_campaign_jazz_blues.py` "
        f"(worker sequentiel, seed {SEED}, `no_llm=True`, timeout {TIMEOUT_SECONDS:.0f} s, "
        "sorties $TMPDIR puis copies uniques).",
        f"- Statut compose() : `{g['compose']['status']}` ; critique : "
        f"`{(g['compose'].get('steps') or {}).get('critique', {}).get('status')}`.",
        f"- Routage reconnaissance : genre `{ana['genre_route']['genre']}` "
        f"(profil_reconnu={ana['genre_route']['profil_reconnu']}, concept "
        f"`{ana['genre_route']['concept_id']}`, unite `{ana['genre_route']['unite_prouvee']}`) ; "
        "grille blues12 declaree apres reconnaissance, jamais par defaut.",
        f"- Sources citées : {', '.join(SOURCES)} (+ OPERC-160 temoin swing).",
        "",
        "## Grille et contenu relu dans le MIDI committé",
        "",
        f"- Suite de degres : {' '.join(ana['suite_degrees'])}.",
        f"- Accords distincts ({ana['nb_accords_distincts']}) : {', '.join(ana['accords_distincts'])}.",
        f"- Erreurs grille plan/MIDI par mesure : {ana['grille_erreurs_plan'] + ana['grille_erreurs_midi_par_mesure']}.",
        f"- generic_unproven par section : {ana['generic_unproven_par_section']} "
        f"(total {ana['generic_unproven_total']}/{ana['generic_unproven_slots_total']} "
        f"= {ana['generic_unproven_ratio_corps']:.2f} du corps).",
        f"- Walking bass : {ana['walking']['notes']} notes, couverture "
        f"{ana['walking']['couverture']:.2f} des temps, erreurs {ana['walking']['erreurs']} ; "
        f"approches publiees : {ana['approches'].get('nb')} mesures "
        f"(kind, pitch, ecart vers racine suivante relus contre le MIDI).",
        f"- Comping : {ana['comping']['onsets_distincts']} onsets distincts, "
        f"{ana['comping']['pct_hors_temps']:.0f} % hors temps, offsets "
        f"{ana['comping']['offsets_ticks']} ticks, par section {ana['comping']['par_section']}, "
        f"erreurs {ana['comping']['erreurs']}.",
        f"- Swing ecrit two_to_one : paires {ana['swing']['paires_par_section']}, medianes "
        f"{ana['swing']['medianes_par_section']}, publie_coherent={ana['swing']['publie_coherent']}, "
        f"erreurs {ana['swing']['erreurs']}.",
        f"- Forme AABA : cles {ana['aaba']['section_keys']}, roles jazz {ana['aaba']['jazz_roles']}, "
        f"ok={ana['aaba']['ok']} ; theme 8 mesures {ana['aaba']['theme_8_mesures']} = "
        f"retour 8 mesures {ana['aaba']['retour_8_mesures']}.",
        f"- Transformation improvisation (citee) : {ana['transformation_improvisation']}.",
        f"- Motif `motif.exact_recurrence` : theme {ana['motif']['theme_soprano']}, "
        f"improvisation {ana['motif']['improvisation_soprano']}, pont "
        f"{ana['motif']['pont_soprano']}, retour {ana['motif']['retour_soprano']}.",
        f"- Section rythmique (entrees/sorties nommees, densites relues) : "
        f"{json.dumps(ana['section_rythmique']['densites'], ensure_ascii=False)}.",
        f"- Diversite : {ana['diversite']}.",
        "",
        "## Rendu Timidity (sha-verifié)",
        "",
        f"- SHA-256 entree du mix = MIDI committé : "
        f"`{g['rendu']['mix_sha256_entree_midi']}` == `{g['artefacts']['jazz-blues.mid']['sha256']}`.",
        f"- SHA-256 sortie du mix = WAV committé : `{g['rendu']['mix_sha256_sortie']}`.",
        f"- Stems hashes : { {p['nom_piste']: p['sha256'] for p in g['rendu']['pistes']} }.",
        "",
        "## Temps par etape vs budgets publies",
        "",
    ]
    for name, t in sorted(g["temps_par_etape"].items()):
        lines.append(f"- `{name}` : {t['status']}, {t['wall_seconds']} s "
                     f"(budget {t['budget_seconds']} s, within_budget={t['within_budget']}).")
    lines += [
        "",
        "## Limites",
        "",
        "- Swing percu jamais infere : seuls les rapports de ticks (320/160 a PPQ 480) "
        "relus dans le MIDI sont publies (CM-320).",
        "- Aucune ecoute humaine revendiquee par cette commande ; le WAV est la "
        "conversion Timidity/SoundFont du MIDI committé (backend midi-reel).",
        "- Le theme AABA de huit mesures est la tete du chorus blues12 (CM-371 : "
        "phrase standard de huit mesures) ; les mesures 9-12 achevent la grille.",
        "- Entrees/sorties de section rythmique : roles_ecrits du plan (entree/"
        "sortie/tacet/solo par partie nommee) relus contre le MIDI produit ; "
        "aucune ligne d'approche AR-340/AR-228 inventee au-dela des approches "
        "walking publiees par le generateur.",
        "- Correctif r52 de la critique (composition_generation.py) : les coups de "
        "batterie (voix drums, canal 9) du meme creneau sont exclus de l'union exacte "
        "de classes comping (leurs touches GM 38/42/44 ne portent aucune classe "
        "harmonique et polluaient la relecture des creneaux comping quand drums "
        "est present ; sans drums, le controle r51 reste identique et vert).",
        "",
    ]
    return "\n".join(lines)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--verify-only", action="store_true")
    ap.add_argument("--worker", action="store_true")
    args = ap.parse_args()
    if args.worker:
        print(json.dumps({"r52jazz": _worker()}, ensure_ascii=False), flush=True)
        return 0

    guard = _load_guard()
    midi_path = OUT / "jazz-blues.mid"
    plan_path = OUT / "plan.json"
    report_path = OUT / "run-report.json"
    mix_path = OUT / "jazz-blues-mix.wav"

    if args.verify_only:
        failures: list[str] = []
        for p in (midi_path, plan_path, report_path, mix_path):
            if not p.is_file():
                failures.append(f"artefact absent: {p}")
        if failures:
            print("ROUGE verify-only r52 jazz-blues : " + "; ".join(failures))
            return 1
        plan = json.loads(plan_path.read_text(encoding="utf-8"))
        stored = json.loads(report_path.read_text(encoding="utf-8"))
        midi = _read_midi(midi_path)
        published = stored.get("analyse_midi", {}).get("walking_publiees")
        approaches = stored.get("analyse_midi", {}).get("approches", {}).get("publiees")
        swing_pub = stored.get("analyse_midi", {}).get("swing_publie")
        motif_m = stored.get("analyse_midi", {}).get("jazz_blues_motifs")
        ana = analyse(midi, plan, guard,
                      [list(m) for m in published] if published else None,
                      approaches if approaches else None,
                      swing_pub, motif_m)
        ecarts = _ecarts(ana, stored.get("compose", {}).get("status"))
        rendu = stored.get("rendu") or {}
        sha_ok = (rendu.get("mix_sha256_entree_midi") == midi["sha256"]
                  and rendu.get("mix_sha256_sortie") == _sha(mix_path)
                  and bool(rendu.get("pistes"))
                  and all(p.get("sha256") for p in rendu.get("pistes") or []))
        if not sha_ok:
            ecarts.append("mix_sha_entree_ou_sortie_stems_incoherents")
        promu_stored = bool(stored.get("promotion", {}).get("promu"))
        if promu_stored and ecarts:
            ecarts.append("promotion_annoncee_mais_ecarts_relus")
        if not promu_stored and not ecarts and stored.get("promotion", {}).get("ecarts_nommes"):
            ecarts.append("tentative_non_promue_sans_ecart_relu_coherent")
        coherent_tentative = (not promu_stored and bool(ecarts)
                              and stored.get("promotion", {}).get("ecarts_nommes"))
        ok = not ecarts or coherent_tentative
        print(json.dumps({"verify_only": True, "ok": bool(ok),
                          "promu": promu_stored, "ecarts": ecarts,
                          "midi_sha256": midi["sha256"], "mix_sha256": _sha(mix_path),
                          "accords_distincts": ana["accords_distincts"],
                          "walking_couverture": ana["walking"]["couverture"],
                          "generic_ratio": ana["generic_unproven_ratio_corps"],
                          "swing_medianes": ana["swing"]["medianes_par_section"],
                          "aaba_ok": ana["aaba"]["ok"]},
                         ensure_ascii=False, sort_keys=True))
        print("VERT verify-only r52 jazz-blues." if ok else "ROUGE verify-only r52 jazz-blues.")
        return 0 if ok else 1

    TMP.mkdir(parents=True, exist_ok=True)
    gen, report, plan = _run_generation()
    src = TMP / "jazz-blues"
    failures: list[str] = []
    if gen["exit_code"] != 0 or not (src / "composition.mid").is_file():
        failures.append(f"generation worker rc={gen['exit_code']} stderr={gen['stderr_tail']}")
        print("ROUGE campagne r52 jazz-blues : " + "; ".join(failures))
        return 1

    realisation = json.loads((src / "realisation.json").read_text(encoding="utf-8")) \
        if (src / "realisation.json").is_file() else {}
    metrics = realisation.get("metrics") or {}
    walking_metrics = metrics.get("walking_bass_by_section") or {}
    published_walking = [list(m.get("pitches") or [])
                         for sid in SECTIONS
                         for m in (walking_metrics.get(sid) or {}).get("measures") or []]
    published_approaches = [dict((m.get("approach") or {}), pitches=list(m.get("pitches") or []))
                            for sid in SECTIONS
                            for m in (walking_metrics.get(sid) or {}).get("measures") or []]
    swing_pub = metrics.get("swing_written") or {}
    swing_pub_slim = {"median_ratio": swing_pub.get("median_ratio"),
                      "pair_count": swing_pub.get("pair_count"),
                      "declared": swing_pub.get("declared")}
    motif_metrics = metrics.get("jazz_blues_motifs") or []
    midi = _read_midi(src / "composition.mid")
    ana = analyse(midi, plan, guard, published_walking, published_approaches,
                  swing_pub_slim, motif_metrics)
    ana["walking_publiees"] = published_walking
    ana["swing_publie"] = swing_pub_slim
    ana["jazz_blues_motifs"] = motif_metrics
    crit_step = next((s for s in report.get("steps") or [] if s.get("step") == "critique"), {})
    ecarts = _ecarts(ana, report.get("status"))
    rendu_raw = json.loads((src / "rapport-rendu.json").read_text(encoding="utf-8")) \
        if (src / "rapport-rendu.json").is_file() else {}
    mix_row = rendu_raw.get("mix") or {}
    if rendu_raw.get("backend") != "midi-reel" or not str(rendu_raw.get("moteur") or "").startswith("midi-reel"):
        ecarts.append(f"rendu_backend_{rendu_raw.get('backend')}/{rendu_raw.get('moteur')}_au_lieu_de_midi-reel")
    if mix_row.get("sha256_entree_midi") != midi["sha256"]:
        ecarts.append("mix_sha_entree_midi_differe_du_midi_produit")
    if crit_step.get("status") != "ok":
        ecarts.append(f"critique_{crit_step.get('status')}_au_lieu_de_ok")
    promu = not ecarts

    OUT.mkdir(parents=True, exist_ok=True)
    published: dict[str, Any] = {}
    for src_name, dst_name in (("composition.mid", "jazz-blues.mid"),
                               ("composition.musicxml", "jazz-blues.musicxml"),
                               ("stems/mix.wav", "jazz-blues-mix.wav"),
                               ("plan.json", "plan.json")):
        p = src / src_name
        if p.is_file():
            shutil.copyfile(p, OUT / dst_name)
            published[dst_name] = {"sha256": _sha(OUT / dst_name),
                                   "octets": (OUT / dst_name).stat().st_size}
        else:
            published[dst_name] = None
            ecarts.append(f"artefact_absent:{src_name}")
    promu = promu and all(v is not None for v in published.values())

    timings = _timings(report)
    depasseurs = [f"{n}: {t['wall_seconds']}s > budget {t['budget_seconds']}s"
                  for n, t in timings.items() if t.get("within_budget") is False]
    if depasseurs:
        ecarts = ecarts + [f"depassement_budget: {d}" for d in depasseurs]
        promu = False

    full = {
        "task": "r52-piece-jazz-blues",
        "machine": {"platform": platform.platform(), "python": platform.python_version()},
        "commande": "timeout 600 python3 analysis/validation/r52_campaign_jazz_blues.py",
        "enveloppe": ("worker sequentiel unique, threads bornes a 1, timeout explicite "
                      f"{TIMEOUT_SECONDS:.0f} s generation, seed {SEED}, no_llm=True, "
                      "backend audio midi (Timidity reel), sorties $TMPDIR puis copies uniques"),
        "intent": INTENT, "plan_parameters": PARAMS, "seed": SEED,
        "sources_cours": SOURCES,
        "compose": {"status": report.get("status"), "error": report.get("error"),
                    "steps": timings, "worker_wall_seconds": gen["wall_seconds"]},
        "temps_par_etape": timings,
        "depasseurs_budget_nommes": depasseurs,
        "analyse_midi": ana,
        "rendu": {
            "statut": rendu_raw.get("statut"), "backend": rendu_raw.get("backend"),
            "moteur": rendu_raw.get("moteur"),
            "soundfont": {k: (rendu_raw.get("soundfont") or {}).get(k)
                          for k in ("chemin", "sha256", "taille_octets", "licence")},
            "midi_entree_sha256": (rendu_raw.get("midi_entree") or {}).get("sha256"),
            "mix_sha256_entree_midi": mix_row.get("sha256_entree_midi"),
            "mix_sha256_sortie": mix_row.get("sha256"),
            "conversions": [{k: c.get(k) for k in
                              ("label", "statut", "temps_mural_secondes", "budget_secondes",
                               "duree_wav_secondes", "ecart_duree_secondes")}
                             for c in rendu_raw.get("conversions") or []],
            "pistes": [{k: p.get(k) for k in
                         ("nom_piste", "part_id", "programme_gm", "canal",
                          "evenements_note_on", "sha256", "octets",
                          "duree_wav_secondes", "statut")}
                        for p in rendu_raw.get("pistes") or []],
        },
        "artefacts": published,
        "promotion": {"promu": bool(promu), "ecarts_nommes": ecarts if not promu else [],
                      "regle": ("promu seulement si compose() propose, critique ok, "
                                "backend midi-reel, sha mix == MIDI, genre_r52 route, "
                                "et grille/walking+approches/comping/swing/AABA/"
                                "densites relus aux seuils dans le MIDI ; "
                                "generic_unproven corps <= 0,25")},
        "metrics_publiees": {k: metrics.get(k) for k in
                             ("slots", "total_events", "skeleton_events", "figured_events",
                              "events_by_part", "events_by_pattern", "distinct_onsets",
                              "duration_partition", "figuration_patterns_by_section")},
    }
    (OUT / "run-report.json").write_text(
        json.dumps(full, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    (OUT / "campagne.md").write_text(_campagne_md(full), encoding="utf-8")
    print(json.dumps({"r52jazz": {"status": report.get("status"), "promu": promu,
                                  "ecarts": ecarts, "wall": gen["wall_seconds"],
                                  "midi_sha": midi["sha256"]}}, ensure_ascii=False), flush=True)
    if promu:
        print("VERT campagne r52 jazz-blues : piece promue aux seuils relus.")
        return 0
    print("ROUGE campagne r52 jazz-blues : tentative non promue publiee avec ecarts nommes.")
    return 0 if report.get("status") in ("proposed", "blocked") else 1


if __name__ == "__main__":
    raise SystemExit(main())
