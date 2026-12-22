"""R52 — Sonde moteur : routage validé, rôles écrits, objectifs, harmonie.

Sonde bornée rejouée (critères d'acceptation r52-moteur-roles-objectifs-harmonie) :

1. Une demande de genre sans profil validé (``pop``, sans témoin MIDI) est
   rejetée nommément par ``compose()`` (« style non identifiable ») ; une
   demande reconnue (``rock`` -> ``rock_funk``) route ses patterns de profil
   dans le plan, citations par position.
2. Rôles/solos/tacets écrits, silences datés (vérifiés par absence au MIDI
   produit), métriques fonctionnelles (signatures relues) et couches
   percussives nommées (touches/canaux/durées publiés) relus dans le MIDI ;
   sections sans objectif mélodique nommées génériques au plan et au
   run-report.
3. Le cycle I–pred–V bouclé n'est plus le moteur par défaut : harmonie
   depuis unités citées par position (rotations nommées) ; le repli
   ``_fill_labels`` n'apparaît que nommé avec motif, compté
   ``generic_unproven``.

Cas principal : Intent structuré ``no_llm``, ``compose(skip_reanalyse=True)``
borné sous ``$TMPDIR``, un seul run lourd séquentiel. ``--countercase``
ajoute : genre ``pop`` rejeté, objectif invalide rejeté, et repli
``generic_fallback_explicit`` compté générique avec motif (jamais prouvé).

Usage :
  timeout 300 python3 analysis/validation/r52_engine_probe.py
  timeout 300 python3 analysis/validation/r52_engine_probe.py --countercase
"""
from __future__ import annotations

import argparse
import io
import json
import os
import sys
import time
from fractions import Fraction
from pathlib import Path

HERE = Path(__file__).resolve()
ANALYSIS = HERE.parents[1]
REPO = ANALYSIS.parent
sys.path.insert(0, str(ANALYSIS))
TMP_ROOT = Path(os.environ.get(
    "TMPDIR", "/mnt/new-home/leon-linux/home/leon/projects/devagent/data/tmp"))
TMP = TMP_ROOT / "r52-engine-probe"
OUT_MD = ANALYSIS / "examples" / "r52-engine-probe.md"

PPQ = 480
SEED = 52
INTENT = {
    "schema_version": "1.0",
    "style_frame": "r52 sonde rock, forme chanson, objectif refrain ascendant",
    "form": "song",
    "instrumentation": ["flute", "piano", "drums"],
    "duration": {"target_seconds": 120, "bars": 20},
    "tonality": {"tonic": "C", "mode": "major"},
    "desired_motifs_traits": ["cadence_authentique"],
    "constraints": [],
    "acceptance_criteria": ["cadence finale authentique relue sans écart"],
}
PARAMETERS = {
    "bars_per_section": 4,
    "bars_per_chord": 1,
    "genre_r52": "rock",
    "meter_by_section": {"S2": {"numerator": 3, "denominator": 4}},
    "meter_at_slot": {"S3": {"2": {"numerator": 6, "denominator": 8}}},
    "silences_at_slot": {"S2": {"flute": [0]}},
    "roles_by_section": {"S3": {"flute": "solo"}},
    "melodic_objectives": {
        "S3": {"contour": "ascendant", "motif_cible": "motif_refrain",
               "geste_attaque": "attaque_temps_fort",
               "geste_resolution": "resolution_tonique"},
    },
}
EXPECTED_DRUM_PATTERN = {"S1": "rock_intro", "S2": "rock_couplet",
                         "S3": "rock_refrain", "S4": "rock_bridge",
                         "S5": "rock_refrain"}


def _frac(value):
    if isinstance(value, (list, tuple)) and len(value) == 2:
        return Fraction(int(value[0]), int(value[1]))
    return None


def _read_midi(data: bytes):
    """(signatures [(tick, num, den)], onsets par canal, notes [(tick, ch, pitch, dur_ticks)], noms)."""
    import mido
    mid = mido.MidiFile(file=io.BytesIO(data))
    sigs, notes, names = [], [], {}
    for ti, track in enumerate(mid.tracks):
        tick = 0
        on = {}
        for msg in track:
            tick += int(getattr(msg, "time", 0) or 0)
            if msg.type == "time_signature":
                sigs.append((tick, int(msg.numerator), int(msg.denominator)))
            elif msg.type == "track_name":
                names[ti] = msg.name
            elif msg.type == "note_on" and msg.velocity > 0:
                on[(msg.channel, msg.note)] = tick
            elif msg.type in ("note_off", "note_on") and (msg.channel, msg.note) in on:
                start = on.pop((msg.channel, msg.note))
                notes.append((start, int(msg.channel), int(msg.note), tick - start))
    return mid, sorted(set(sigs)), notes, names


def _check(label: str, ok: bool, detail: str, errors: list[str]) -> None:
    if not ok:
        errors.append(f"{label}: {detail}")


def build_main() -> tuple[dict, list[str]]:
    from anamu.composition_product import compose
    errors: list[str] = []
    t0 = time.time()
    out_dir = TMP / "compose-rock"
    report = compose(intent_data=dict(INTENT), no_llm=True, seed=SEED,
                     out_dir=out_dir, plan_parameters=dict(PARAMETERS),
                     skip_reanalyse=True)
    plan = json.loads((out_dir / "plan.json").read_text(encoding="utf-8"))
    midi_bytes = (out_dir / "composition.mid").read_bytes()
    mid, sigs, notes, names = _read_midi(midi_bytes)
    steps = {s.get("step"): s for s in report.get("steps") or []}
    plan_step = steps.get("plan") or {}

    # --- 1. routage reconnu, citations par position -------------------------
    _check("genre_route", plan_step.get("status") == "ok",
           f"plan step={plan_step.get('status')}", errors)
    traj = plan.get("harmonic_trajectory") or {}
    genre_blk = traj.get("genre_r52") or {}
    _check("genre_rock_funk", genre_blk.get("genre") == "rock_funk",
           f"trajectory genre={genre_blk.get('genre')!r}", errors)
    _check("genre_concept", genre_blk.get("concept_id") == "style.profil_rock_funk",
           f"concept={genre_blk.get('concept_id')!r}", errors)
    run_blk = plan_step.get("genre_r52") or {}
    _check("run_report_genre", run_blk.get("genre") == "rock_funk",
           f"run-report genre={run_blk.get('genre')!r}", errors)
    for sec in plan.get("sections") or []:
        _check(f"genre_section_{sec.get('section_id')}",
               (sec.get("genre_r52") or {}).get("percussion_pattern")
               == EXPECTED_DRUM_PATTERN.get(str(sec.get("section_id"))),
               f"pattern={(sec.get('genre_r52') or {}).get('percussion_pattern')!r}", errors)
        pats = ((sec.get("figuration") or {}).get("patterns_by_part") or {})
        _check(f"fig_drums_{sec.get('section_id')}",
               (pats.get("drums") or {}).get("pattern")
               == EXPECTED_DRUM_PATTERN.get(str(sec.get("section_id"))),
               f"figuration drums={(pats.get('drums') or {}).get('pattern')!r}", errors)

    # --- 2. objectifs, rôles, silences, métriques, couches ------------------
    by_id = {s.get("section_id"): s for s in plan.get("sections") or []}
    _check("objectif_gouverne_S3",
           (by_id.get("S3", {}).get("objectif_melodique") or {}).get("statut") == "gouverne",
           f"S3={(by_id.get('S3', {}).get('objectif_melodique') or {})}", errors)
    _check("objectif_generique_S1_plan",
           (by_id.get("S1", {}).get("objectif_melodique") or {}).get("statut") == "generique",
           f"S1={(by_id.get('S1', {}).get('objectif_melodique') or {})}", errors)
    run_secs = {s.get("section_id"): s for s in (run_blk.get("sections") or [])}
    _check("objectif_generique_S1_runreport",
           (run_secs.get("S1") or {}).get("objectif_statut") == "generique",
           f"run S1={run_secs.get('S1')}", errors)
    _check("objectif_gouverne_S3_runreport",
           (run_secs.get("S3") or {}).get("objectif_statut") == "gouverne",
           f"run S3={run_secs.get('S3')}", errors)
    roles_s3 = (by_id.get("S3", {}).get("roles_ecrits") or {}).get("flute") or {}
    _check("role_solo_S3", roles_s3.get("role_ecrit") == "solo",
           f"roles S3 flute={roles_s3}", errors)
    roles_s2 = (by_id.get("S2", {}).get("roles_ecrits") or {}).get("flute") or {}
    _check("role_tacet_S2", roles_s2.get("role_ecrit") == "tacet"
           and roles_s2.get("tacet_positions") == [0],
           f"roles S2 flute={roles_s2}", errors)
    # silences datés vérifiés par absence au MIDI (flute canal 0, S2 pos 0 :
    # S1 = 4 mesures 4/4 = 7680 ticks ; S2 (3/4) slot 0 = 1440 ticks)
    s2_start = 4 * 1920
    flute_notes_s2 = [n for n in notes if n[1] == 0 and s2_start <= n[0] < s2_start + 1440]
    _check("silence_date_absent_midi", not flute_notes_s2,
           f"notes flute en S2 pos0 = {flute_notes_s2[:3]}", errors)
    _check("silence_date_publie",
           any(d.get("part") == "flute" and d.get("position") == 0
               for d in (by_id.get("S2", {}).get("silences_dates") or [])),
           f"silences_dates S2={by_id.get('S2', {}).get('silences_dates')}", errors)
    # métriques fonctionnelles relues aux signatures
    _check("metrique_S2_3_4", (3, 4) in [(n, d) for _, n, d in sigs],
           f"signatures={sigs}", errors)
    _check("metrique_S3_6_8", (6, 8) in [(n, d) for _, n, d in sigs],
           f"signatures={sigs}", errors)
    # couches percussives nommées : canal 9, touches publies, piste nommée
    drum_notes = [n for n in notes if n[1] == 9]
    touches = sorted({n[2] for n in drum_notes})
    _check("couche_canal9", bool(drum_notes) and touches == [36, 38, 42, 46],
           f"touches canal9={touches}", errors)
    _check("couche_track_nommee", any("drums" in str(v) for v in names.values()),
           f"noms pistes={names}", errors)
    _check("couche_sans_programme_melodique",
           all(not (m.type == "program_change" and m.channel == 9)
               for tr in mid.tracks for m in tr),
           "program_change mélodique sur canal 9", errors)

    # --- 3. harmonie depuis unités, pas le cycle bouclé par défaut ----------
    rotations = [(s.get("section_id"),
                  (s.get("harmony_rotation") or {}).get("nom"),
                  (s.get("harmony_rotation") or {}).get("statut"))
                 for s in plan.get("sections") or []]
    for sid, nom, statut in rotations:
        _check(f"harmonie_rotation_{sid}", statut == "prouvee" and bool(nom),
               f"{sid} rotation={nom!r} statut={statut!r}", errors)
    _check("harmonie_pas_cycle_boucle",
           not all(
               (s.get("chord_labels") or [])[:3]
               in (["I", "ii", "V"], ["i", "ii", "V"])
               for s in plan.get("sections") or []),
           f"étiquettes={[s.get('chord_labels') for s in plan.get('sections') or []]}", errors)
    generic_total = genre_blk.get("generic_unproven_total")
    fallback_slots = genre_blk.get("generic_fallback_slots")
    _check("repli_compte", isinstance(generic_total, int)
           and isinstance(fallback_slots, int),
           f"generic_total={generic_total!r} fallback={fallback_slots!r}", errors)
    # chaque generic_unproven porte un motif dans corps_par_position
    for sec in plan.get("sections") or []:
        for entry in sec.get("corps_par_position") or []:
            if entry.get("statut_etiquette") == "generic_unproven":
                _check(f"motif_generique_{sec.get('section_id')}_{entry.get('position')}",
                       bool(entry.get("motif_generique")),
                       "générique sans motif", errors)

    doc = {
        "tache": "r52-moteur-roles-objectifs-harmonie",
        "schema": "anamu.r52-engine-probe/1",
        "duree_s": round(time.time() - t0, 3),
        "run_status": report.get("status"),
        "genre_route": {"genre": genre_blk.get("genre"),
                        "concept_id": genre_blk.get("concept_id"),
                        "unite_prouvee": genre_blk.get("unite_prouvee"),
                        "percussion_par_section": genre_blk.get("percussion_par_section")},
        "objectifs": {sid: (s.get("objectif_melodique") or {}).get("statut")
                      for sid, s in by_id.items()},
        "rotations": [{"section_id": sid, "nom": nom, "statut": st}
                      for sid, nom, st in rotations],
        "signatures": [[t, n, d] for t, n, d in sigs],
        "touches_canal9": touches,
        "generic_unproven_total": generic_total,
        "generic_fallback_slots": fallback_slots,
        "erreurs": errors,
    }
    return doc, errors


def build_countercase() -> tuple[dict, list[str]]:
    from anamu.composition_intent import build_structured_intent
    from anamu.composition_plan import PlanRejected, build_composition_plan
    from anamu.composition_product import compose
    errors: list[str] = []
    results: dict[str, Any] = {}
    # pop : rejet nommé par compose()
    out_pop = TMP / "compose-pop"
    rep = compose(intent_data=dict(INTENT), no_llm=True, seed=SEED,
                  out_dir=out_pop,
                  plan_parameters={**PARAMETERS, "genre_r52": "pop"},
                  skip_reanalyse=True)
    results["pop"] = {"status": rep.get("status"),
                      "error": str(rep.get("error") or "")[:220],
                      "refuse": "style non identifiable" in str(rep.get("error") or "")}
    _check("contre_pop_refuse", results["pop"]["refuse"] and rep.get("status") == "failed",
           f"pop -> {results['pop']}", errors)
    # objectif invalide : rejet nommé au plan
    intent = build_structured_intent(
        style_frame="r52 contre-cas objectif", form="binary",
        instrumentation=["violin", "piano"], duration={"target_seconds": 60},
        tonality={"tonic": "C", "mode": "major"},
        acceptance_criteria=["x"])
    try:
        build_composition_plan(intent, None, {
            "bars_per_section": 4,
            "melodic_objectives": {"S1": {"contour": "invente",
                                          "motif_cible": "m",
                                          "geste_attaque": "attaque_temps_fort",
                                          "geste_resolution": "resolution_tonique"}}})
        results["objectif_invalide"] = {"refuse": False}
        _check("contre_objectif_refuse", False, "objectif invalide accepté", errors)
    except PlanRejected as exc:
        results["objectif_invalide"] = {"refuse": True, "motif": str(exc)[:220]}
        _check("contre_objectif_refuse", "contour" in str(exc),
               str(exc)[:160], errors)
    # repli générique explicite : tout compté generic_unproven avec motif
    plan = build_composition_plan(intent, None, {"bars_per_section": 4},
                                  generic_fallback_explicit=True)
    d = plan.to_dict()
    traj = d.get("harmonic_trajectory") or {}
    blk = traj.get("genre_r52") or {}
    results["repli"] = {"generic_total": blk.get("generic_unproven_total"),
                        "fallback_slots": blk.get("generic_fallback_slots"),
                        "executable": d.get("executable")}
    _check("contre_repli_compte",
           (blk.get("generic_unproven_total") or 0) > 0
           and blk.get("generic_fallback_slots") == blk.get("generic_unproven_total"),
           f"repli -> {results['repli']}", errors)
    motifs_ok = all(
        entry.get("motif_generique")
        for sec in d.get("sections") or []
        for entry in sec.get("corps_par_position") or []
        if entry.get("statut_etiquette") == "generic_unproven")
    _check("contre_repli_motifs", motifs_ok,
           "repli générique sans motif publié", errors)
    return {"contre_cas": results, "erreurs": errors}, errors


def write_md(doc: dict, counter: dict | None) -> None:
    L = ["# R52 — Sonde moteur : routage, rôles écrits, objectifs, harmonie",
         "",
         f"Durée mesurée : {doc.get('duree_s')} s. Run compose() borné "
         f"(skip_reanalyse explicite, $TMPDIR), seed {SEED}.",
         "",
         "## Routage par reconnaissance validée",
         "",
         f"- genre routé : `{doc['genre_route'].get('genre')}` "
         f"(concept `{doc['genre_route'].get('concept_id')}`, unité prouvée "
         f"`{doc['genre_route'].get('unite_prouvee')}`) ; patrons par section "
         f"{doc['genre_route'].get('percussion_par_section')}",
         f"- touches canal 9 relues au MIDI : {doc.get('touches_canal9')} ; "
         f"signatures de temps : {doc.get('signatures')}",
         "",
         "## Objectifs mélodiques et harmonie",
         "",
         f"- objectifs par section : {doc.get('objectifs')} "
         "(sections sans objectif nommées génériques au plan et au run-report)",
         f"- rotations harmoniques : {doc.get('rotations')} "
         "(unités prouvées citées par position ; cycle I–pred–V bouclé "
         "absent du défaut)",
         f"- repli générique compté : generic_unproven_total="
         f"{doc.get('generic_unproven_total')}, "
         f"generic_fallback_slots={doc.get('generic_fallback_slots')} "
         "(motif publié par emplacement)",
         ""]
    if counter:
        L += ["## Contre-cas", "",
              f"```json\n{json.dumps(counter, ensure_ascii=False, indent=1)[:3000]}\n```", ""]
    if doc.get("erreurs"):
        L += ["## Échecs nommés", ""] + [f"- {e}" for e in doc["erreurs"]] + [""]
    OUT_MD.parent.mkdir(parents=True, exist_ok=True)
    OUT_MD.write_text("\n".join(L), encoding="utf-8")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--countercase", action="store_true")
    args = ap.parse_args()
    doc, errors = build_main()
    counter = None
    if args.countercase:
        counter, cerr = build_countercase()
        errors = errors + cerr
    write_md(doc, counter)
    ok = not errors
    print(json.dumps({"ok": ok, "erreurs": errors, "duree_s": doc.get("duree_s"),
                      "genre": doc["genre_route"].get("genre"),
                      "objectifs": doc.get("objectifs"),
                      "rotations": doc.get("rotations"),
                      "generic_total": doc.get("generic_unproven_total"),
                      "sortie": str(OUT_MD.relative_to(REPO))},
                     ensure_ascii=False, indent=2))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
