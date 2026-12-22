"""R51 — Piece jazz/blues bout en bout (grille 12, walking, comping, swing ecrit).

Commande unique bornée et chronométrée : ``compose()`` défaut étendu
(vocabulaire chargé par défaut), Intent structuré ``no_llm=True``
(aucun réseau), seed 7, un worker séquentiel à la fois, timeouts
explicites, sorties sous ``$TMPDIR`` puis copies uniques commitées
dans ``analysis/examples/r51-jazz-blues/``.

    timeout 600 python3 analysis/validation/r51_campaign_jazz_blues.py
    timeout 600 python3 analysis/validation/r51_campaign_jazz_blues.py --verify-only

``--verify-only`` ne relance aucun run : il relit les artefacts
commités (plan, MIDI type 1, mix, run-report) et reverifie grille,
walking, comping, ratios de swing par section, motif
theme/improvisation/retour, sha du mix et temps vs budgets.

Promotion : la piece n'est presentee comme jazz/blues promu que si
compose() propose sans ecart bloquant ET si tous les seuils du profil
sont relus dans le MIDI committé (grille blues12 mesure par mesure,
walking >= 90 % des temps hauteurs publiees identiques, comping aux
contretemps declares sans attaque sur les temps, swing ecrit deux_to_one
ratio median par section hors [0,9;1,1] et egal au declare, motif
``motif.exact_recurrence`` retrouve). Squelette I-ii generique =
echec nomme ``squelette_I_ii_generique``. En dessous des seuils :
tentative non promue avec ecarts nommes au run-report, jamais
presentee comme le genre. Swing percu jamais infere : seuls des
rapports de ticks relus dans le MIDI.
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
TMP = TMP_ROOT / "r51-campagne-jazz-blues"
OUT = ANALYSIS / "examples" / "r51-jazz-blues"
SEED = 7
TIMEOUT_SECONDS = 300.0
PPQ = 480
BAR_TICKS = 4 * PPQ
EXPECTED_LABELS = ["I7", "I7", "I7", "I7", "IV7", "IV7",
                   "I7", "I7", "V7", "V7", "I7", "V7"]
DECLARED_RATIO = Fraction(2, 1)
ROOT_PC = {"I": 0, "IV": 5, "V": 7}  # do majeur, plan publie
DOM7_INTERVALS = (0, 4, 7, 10)

INTENT = {
    "schema_version": "1.0",
    "style_frame": "r51 jazz blues grille 12 mesures, swing ecrit",
    "form": "aba",
    "instrumentation": ["violin", "double_bass", "piano"],
    "duration": {"target_seconds": 120},
    "tonality": {"tonic": "C", "mode": "major"},
    "desired_motifs_traits": [],
    "constraints": [],
    "acceptance_criteria": ["grille blues12 relue mesure par mesure"],
}
PARAMS = {
    "bars_per_section": 12,
    "bars_per_chord": 1,
    "jazz_blues_grid": "blues12",
    "swing_written": "two_to_one",
    "figuration_by_section": {
        s: {"double_bass": "walking_bass", "piano": "comping", "violin": "none"}
        for s in ("S1", "S2", "S3")},
}
EXPECTED_PROGRAMS = {"violin_1": 40, "double_bass_1": 43, "piano_1": 0}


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


def analyse(midi: dict, plan: dict, guard: Any,
            published_walking: list[list[int]] | None = None) -> dict[str, Any]:
    """Relecture complete du MIDI committé contre le plan publie."""
    from anamu_analysis.swing_relations import pair_observation

    by_name = {t["nom"]: t for t in midi["pistes"] if t["nom"]}
    bass = sorted(by_name.get("double_bass_1", {"notes": []})["notes"])
    piano = sorted(by_name.get("piano_1", {"notes": []})["notes"])
    violin = sorted(by_name.get("violin_1", {"notes": []})["notes"])

    labels_by_section = {str(s.get("section_id")): [str(x) for x in s.get("chord_labels") or []]
                         for s in plan.get("sections") or []}
    flat_labels = [lab for sid in sorted(labels_by_section) for lab in labels_by_section[sid]]
    degree_suite = [lab[:-1] if lab.endswith("7") else lab for lab in flat_labels]
    squelette_ii = any(lab.lower().startswith("ii") for lab in flat_labels) or \
        set(degree_suite) <= {"I", "ii"}

    # Union de classes par mesure (toutes pistes) contre la dominante-septieme
    # planifiee de la mesure : correspondance exacte unique (racine, dom7).
    from anamu.integration.adaptateurs import _exact_chord_matches

    all_notes = bass + piano + violin
    bar_errors: list[str] = []
    bar_pcs: dict[int, set[int]] = {}
    for tick, pitch, _ch in all_notes:
        bar_pcs.setdefault(tick // BAR_TICKS, set()).add(pitch % 12)
    flat_bars = flat_labels
    for idx, lab in enumerate(flat_bars):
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

    midi_measures_map: dict[int, list[int]] = {}
    for tick, pitch, _ch in bass:
        midi_measures_map.setdefault(tick // BAR_TICKS, []).append(pitch)
    midi_measures = [midi_measures_map[i] for i in sorted(midi_measures_map)]
    if published_walking is None:
        published_walking = midi_measures
    walking_errors = guard.check_walking(published_walking, midi_measures)
    coverage = len(bass) / float(4 * len(flat_bars)) if flat_bars else 0.0

    piano_onsets = sorted({t for t, _p, _c in piano})
    comping_errors = guard.check_comping([t % PPQ for t in piano_onsets])
    comping_by_section = {}
    for sid in ("S1", "S2", "S3"):
        lo = (int(sid[1]) - 1) * 12 * BAR_TICKS
        comping_by_section[sid] = sum(1 for t in piano_onsets if lo <= t < lo + 12 * BAR_TICKS)

    onset_set = {t for t, _p, _c in all_notes}
    ratios_by_section: dict[str, list[Fraction]] = {}
    for beat in range(36 * 4):
        a, mid, c = beat * PPQ, beat * PPQ + 320, (beat + 1) * PPQ
        if a in onset_set and mid in onset_set and c in onset_set:
            obs = pair_observation((a, f"b{beat}"), (mid, f"o{beat}"),
                                   (c, f"b{beat + 1}"), origin=0, period=PPQ)
            rp = obs["ratio"]
            ratios_by_section.setdefault(f"S{beat // 48 + 1}", []).append(
                Fraction(int(rp[0]), int(rp[1])))
    swing_errors = guard.check_swing(ratios_by_section, DECLARED_RATIO)
    medians = {sid: _median(v) for sid, v in sorted(ratios_by_section.items())}

    def soprano_section(sid: str) -> list[int]:
        lo = (int(sid[1]) - 1) * 12 * BAR_TICKS
        return [p for t, p, _c in violin if lo <= t < lo + 12 * BAR_TICKS]

    theme, improv, retour = (soprano_section(s) for s in ("S1", "S2", "S3"))
    motif_decision = any(
        d.get("kind") == "forme_jazz_theme_improvisation_retour"
        and any(c.get("concept_id") == "motif.exact_recurrence"
                for c in (d.get("vocabulary_citations") or [])
                + (d.get("sources") or []))
        for d in plan.get("decisions") or [])
    motif_ok = bool(theme) and retour == theme and improv != theme and motif_decision

    prog_errors = []
    for part, want in EXPECTED_PROGRAMS.items():
        track = by_name.get(part)
        if track is None or not track["programmes"] or track["programmes"][0][1] != want \
                or track["programmes"][0][0] == 9 or any(c == 9 for _t, _p, c in track["notes"]):
            prog_errors.append(f"{part}: programmes={track['programmes'] if track else None} attendu {want} hors canal 9")

    generic = {str(s.get("section_id")): list(s.get("generic_unproven_slots") or [])
               for s in plan.get("sections") or []}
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
        "squelette_I_ii_detecte": squelette_ii,
        "generic_unproven_par_section": generic,
        "generic_unproven_total": sum(len(v) for v in generic.values()),
        "walking": {"notes": len(bass), "couverture": round(coverage, 4),
                    "erreurs": walking_errors,
                    "hauteurs_publiees_egales_midi": not any(
                        "publie" in e for e in walking_errors)},
        "comping": {"onsets_distincts": len(piano_onsets),
                    "offsets_ticks": sorted({t % PPQ for t in piano_onsets}),
                    "par_section": comping_by_section, "erreurs": comping_errors},
        "swing": {"declared": "two_to_one",
                  "paires_par_section": {k: len(v) for k, v in sorted(ratios_by_section.items())},
                  "medianes_par_section": {k: (f"{v.numerator}/{v.denominator}" if v else None)
                                           for k, v in medians.items()},
                  "erreurs": swing_errors},
        "motif": {"concept_id": "motif.exact_recurrence", "decision_citee": motif_decision,
                  "theme_soprano": theme, "improvisation_soprano": improv,
                  "retour_soprano": retour, "exact_recurrence": bool(theme) and retour == theme,
                  "improvisation_distincte": improv != theme and bool(improv)},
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
    ecarts += [f"grille_plan: {e}" for e in ana["grille_erreurs_plan"]]
    ecarts += [f"grille_midi: {e}" for e in ana["grille_erreurs_midi_par_mesure"]]
    if not ana["grille_origines_vocabulary"]:
        ecarts.append("grille_origines_vocabulary_absentes_par_mesure")
    ecarts += [f"walking_bass: {e}" for e in ana["walking"]["erreurs"]]
    if ana["walking"]["couverture"] < 0.90:
        ecarts.append(f"walking_couverture_{ana['walking']['couverture']:.2f}_<0.90")
    ecarts += [f"comping: {e}" for e in ana["comping"]["erreurs"]]
    if any(v == 0 for v in ana["comping"]["par_section"].values()):
        ecarts.append(f"comping_section_sans_attaque: {ana['comping']['par_section']}")
    ecarts += [f"swing_ecrit: {e}" for e in ana["swing"]["erreurs"]]
    if not ana["motif"]["exact_recurrence"] or not ana["motif"]["improvisation_distincte"] \
            or not ana["motif"]["decision_citee"]:
        ecarts.append("motif_exact_recurrence_non_retrouve: "
                      f"{ana['motif']['exact_recurrence']}/{ana['motif']['improvisation_distincte']}"
                      f"/{ana['motif']['decision_citee']}")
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
    verdict = ("promue aux seuils du profil (grille, walking, comping, swing "
               "ecrit, motif relus dans le MIDI committé)" if promu else
               "TENTATIVE NON PROMUE — jamais presentee comme jazz/blues : "
               + (" ; ".join(ecarts) if ecarts else "ecart non nomme"))
    lines = [
        "# R51 — Piece jazz/blues bout en bout",
        "",
        f"- Verdict : {verdict}.",
        f"- Commande : `timeout 600 python3 analysis/validation/r51_campaign_jazz_blues.py` "
        f"(worker sequentiel, seed {SEED}, `no_llm=True`, timeout {TIMEOUT_SECONDS:.0f} s, "
        "sorties $TMPDIR puis copies uniques).",
        f"- Statut compose() : `{g['compose']['status']}` ; critique : "
        f"`{(g['compose'].get('steps') or {}).get('critique', {}).get('status')}`.",
        "",
        "## Grille et contenu relu dans le MIDI committé",
        "",
        f"- Suite de degres : {' '.join(ana['suite_degrees'])}.",
        f"- Accords distincts ({ana['nb_accords_distincts']}) : {', '.join(ana['accords_distincts'])}.",
        f"- Erreurs grille plan/MIDI par mesure : {ana['grille_erreurs_plan'] + ana['grille_erreurs_midi_par_mesure']}.",
        f"- generic_unproven par section : {ana['generic_unproven_par_section']} "
        f"(total {ana['generic_unproven_total']}).",
        f"- Walking bass : {ana['walking']['notes']} notes, couverture "
        f"{ana['walking']['couverture']:.2f} des temps, erreurs {ana['walking']['erreurs']}.",
        f"- Comping : {ana['comping']['onsets_distincts']} onsets distincts, offsets "
        f"{ana['comping']['offsets_ticks']} ticks, par section {ana['comping']['par_section']}, "
        f"erreurs {ana['comping']['erreurs']}.",
        f"- Swing ecrit two_to_one : paires {ana['swing']['paires_par_section']}, medianes "
        f"{ana['swing']['medianes_par_section']}, erreurs {ana['swing']['erreurs']}.",
        f"- Motif `motif.exact_recurrence` : theme {ana['motif']['theme_soprano']}, "
        f"improvisation {ana['motif']['improvisation_soprano']}, retour "
        f"{ana['motif']['retour_soprano']}.",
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
        "relus dans le MIDI sont publies.",
        "- Aucune ecoute humaine revendiquee par cette commande ; le WAV est la "
        "conversion Timidity/SoundFont du MIDI committé (backend midi-reel).",
        "- Correctif d'integration de la critique (composition_generation.py) : les "
        "lignes comping, deja exclues de la partition par la generation, sont exclues "
        "de la relecture de partition, et leurs creneaux deplaces aux contretemps sont "
        "relus par union exacte de classes du creneau contre la dominante planifiee.",
        "",
    ]
    return "\n".join(lines)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--verify-only", action="store_true")
    ap.add_argument("--worker", action="store_true")
    args = ap.parse_args()
    if args.worker:
        print(json.dumps({"r51jazz": _worker()}, ensure_ascii=False), flush=True)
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
            print("ROUGE verify-only r51 jazz-blues : " + "; ".join(failures))
            return 1
        plan = json.loads(plan_path.read_text(encoding="utf-8"))
        stored = json.loads(report_path.read_text(encoding="utf-8"))
        midi = _read_midi(midi_path)
        published = stored.get("analyse_midi", {}).get("walking_publiees")
        ana = analyse(midi, plan, guard,
                      [list(m) for m in published] if published else None)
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
                          "swing_medianes": ana["swing"]["medianes_par_section"]},
                         ensure_ascii=False, sort_keys=True))
        print("VERT verify-only r51 jazz-blues." if ok else "ROUGE verify-only r51 jazz-blues.")
        return 0 if ok else 1

    TMP.mkdir(parents=True, exist_ok=True)
    gen, report, plan = _run_generation()
    src = TMP / "jazz-blues"
    failures: list[str] = []
    if gen["exit_code"] != 0 or not (src / "composition.mid").is_file():
        failures.append(f"generation worker rc={gen['exit_code']} stderr={gen['stderr_tail']}")
        print("ROUGE campagne r51 jazz-blues : " + "; ".join(failures))
        return 1

    realisation = json.loads((src / "realisation.json").read_text(encoding="utf-8")) \
        if (src / "realisation.json").is_file() else {}
    metrics = realisation.get("metrics") or {}
    walking_metrics = metrics.get("walking_bass_by_section") or {}
    published_walking = [list(m.get("pitches") or [])
                         for sid in ("S1", "S2", "S3")
                         for m in (walking_metrics.get(sid) or {}).get("measures") or []]
    midi = _read_midi(src / "composition.mid")
    ana = analyse(midi, plan, guard, published_walking)
    ana["walking_publiees"] = published_walking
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
        "task": "r51-piece-jazz-blues",
        "machine": {"platform": platform.platform(), "python": platform.python_version()},
        "commande": "timeout 600 python3 analysis/validation/r51_campaign_jazz_blues.py",
        "enveloppe": ("worker sequentiel unique, threads bornes a 1, timeout explicite "
                      f"{TIMEOUT_SECONDS:.0f} s generation, seed {SEED}, no_llm=True, "
                      "backend audio midi (Timidity reel), sorties $TMPDIR puis copies uniques"),
        "intent": INTENT, "plan_parameters": PARAMS, "seed": SEED,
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
                                "backend midi-reel, sha mix == MIDI, et grille/walking/"
                                "comping/swing/motif relus aux seuils dans le MIDI")},
        "metrics_publiees": {k: metrics.get(k) for k in
                             ("slots", "total_events", "skeleton_events", "figured_events",
                              "events_by_part", "events_by_pattern", "distinct_onsets",
                              "duration_partition", "figuration_patterns_by_section")},
    }
    (OUT / "run-report.json").write_text(
        json.dumps(full, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    (OUT / "campagne.md").write_text(_campagne_md(full), encoding="utf-8")
    print(json.dumps({"r51jazz": {"status": report.get("status"), "promu": promu,
                                  "ecarts": ecarts, "wall": gen["wall_seconds"],
                                  "midi_sha": midi["sha256"]}}, ensure_ascii=False), flush=True)
    if promu:
        print("VERT campagne r51 jazz-blues : piece promue aux seuils relus.")
        return 0
    print("ROUGE campagne r51 jazz-blues : tentative non promue publiee avec ecarts nommes.")
    return 0 if report.get("status") in ("proposed", "blocked") else 1


if __name__ == "__main__":
    raise SystemExit(main())
