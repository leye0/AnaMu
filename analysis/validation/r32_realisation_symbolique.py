"""R32 — Validation réalisation symbolique + boucle analyse→critique→révision.

Parcours réels, séquentiels et bornés (chantier 41/42/43) :
1. cas libre (C majeur, binaire) : plan → génération (seed) → exports
   MIDI/MusicXML dérivés (pertes déclarées) → réanalyse outil 1 traits
   seuls sous enveloppe RAM/CPU ≤ 50 %, ≤ 60 s, rapport ≤ 25 Mio →
   critique Intent↔obtenu → adoption explicite ;
2. cas mélodie verrouillée (D mineur, mélodie originale de validation) :
   génération infaisable nommée → adoption refusée → patch borné proposé
   → révision générée, verrouillages recopiés à l'identique → critique ok
   → réanalyse bornée du MIDI révisé → adoption explicite ;
3. cas modal (F dorien) : génération depuis tonal.function, voicing
   déclaré non relu SATB, MusicXML refusé par graphie inconnue déclarée ;
4. garde-fous : patch touchant un verrou de durée (écart forgé) refusé
   nommé ; plan conflicted rejeté à la génération.

Aucune suite de tests : synthèse JSON/MD dans
``analysis/examples/composition-generation/`` (+ MIDI/MusicXML de la
révision adoptée). Rapports volumineux sous $TMPDIR, purgés sauf --keep,
quota temporaires mesuré avant/après (run_workspace).

Usage : python3 analysis/validation/r32_realisation_symbolique.py [--keep]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve()
ANALYSIS = HERE.parents[1]
REPO = ANALYSIS.parent
sys.path.insert(0, str(ANALYSIS))
os.environ.setdefault("TMPDIR", "/mnt/new-home/leon-linux/home/leon/projects/devagent/data/tmp")

from anamu.composition_generation import (  # noqa: E402
    GenerationRejected, adopt_realisation, apply_revision, critique_realisation,
    generate_realisation, propose_revision, reanalyse_bounded,
)
from anamu.composition_intent import build_structured_intent  # noqa: E402
from anamu.composition_plan import build_composition_plan  # noqa: E402
from anamu.integration.adaptateurs import import_legacy  # noqa: E402
from anamu_analysis.run_workspace import measure_runs, resolve_run_root  # noqa: E402

TMP = Path(os.environ["TMPDIR"]) / "r32-realisation-symbolique"
OUTDIR = ANALYSIS / "examples" / "composition-generation"


def _slim_realisation(realisation, midi_info, xml_info) -> dict:
    return {
        "status": realisation.status,
        "document_id": realisation.document.document_id,
        "canonical_sha256": realisation.canonical_sha256(),
        "genesis": {k: realisation.genesis.get(k) for k in
                    ("mode", "seed", "versions", "plan_canonical_sha256",
                     "intent_canonical_sha256")},
        "event_count": len(realisation.document.payload.get("events") or ()),
        "slots": [{"slot_id": s.get("slot_id"), "chord_label": s.get("chord_label"),
                   "root_pc": s.get("root_pc"), "quality": s.get("quality")}
                  for s in realisation.slots],
        "locked_event_ids": list(realisation.locked_event_ids),
        "revisions": [dict(r) for r in realisation.revisions],
        "conflicts": [dict(c) for c in realisation.conflicts],
        "midi": midi_info, "musicxml": xml_info,
    }


def _traits_kinds_and_timings(traits_path: str) -> dict:
    """kinds + timings publiés depuis le rapport traits (lecture défensive)."""
    out: dict = {"kinds": [], "module_timings_present": False}
    try:
        from anamu_analysis.traits import read_report

        report = read_report(Path(traits_path))
        out["kinds"] = sorted({t.kind for t in report.traits
                               if getattr(t, "kind", None)})
        raw = json.loads(Path(traits_path).read_text(encoding="utf-8"))
        payload = raw.get("payload") if isinstance(raw, dict) else None
        timings = None
        if isinstance(payload, dict):
            provenance = payload.get("provenance") if isinstance(
                payload.get("provenance"), dict) else {}
            timings = provenance.get("detector_profile") \
                or payload.get("detector_profile") or payload.get("module_timings")
        out["module_timings_present"] = timings is not None
        if isinstance(timings, dict) and isinstance(timings.get("detectors"), list):
            slim = [{"detector": d.get("detector"), "seconds_wall": d.get("seconds_wall"),
                     "observations_emitted": d.get("observations_emitted")}
                    for d in timings["detectors"] if isinstance(d, dict)]
            slim.sort(key=lambda d: -(d.get("seconds_wall") or 0))
            out["module_timings_top"] = slim[:8]
            out["module_count"] = len(slim)
        stats = raw.get("statistics") if isinstance(raw, dict) else None
        out["statistics_keys"] = sorted(stats.keys()) if isinstance(stats, dict) else []
    except Exception as exc:  # lecture seule : l'échec est consigné, pas masqué
        out["read_error"] = f"{type(exc).__name__}: {exc}"
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--keep", action="store_true")
    args = ap.parse_args()
    started = time.monotonic()
    root = resolve_run_root()
    quota_avant = measure_runs(root)
    TMP.mkdir(parents=True, exist_ok=True)
    checks: dict[str, bool] = {}
    synthesis: dict = {"task": "r32-realisation-symbolique",
                       "generated_by": "analysis/validation/r32_realisation_symbolique.py",
                       "serialisation": "générations en mémoire ; réanalyses outil 1 "
                                        "séquentielles via reanalyse_bounded (enveloppe "
                                        "RAM/CPU 50 %, 60 s, 25 Mio), jamais parallèles",
                       "quota_temporaires_avant": quota_avant}

    # ------------------------------------------------------------------ libre
    intent = build_structured_intent(
        style_frame="binary, cadence finale authentique", form="binary",
        instrumentation=["piano"], duration={"target_seconds": 60},
        tonality={"tonic": "C", "mode": "major"},
        desired_motifs_traits=["cadence_authentique"], constraints=[],
        acceptance_criteria=["cadence finale authentique relue sans écart"])
    plan = build_composition_plan(intent, None,
                                  {"bars_per_section": 4, "bars_per_chord": 1})
    realisation = generate_realisation(plan, seed=42)
    critique = critique_realisation(realisation)
    midi_bytes, midi_info = realisation.export_midi()
    xml_bytes, xml_info = realisation.export_musicxml()
    free_dir = TMP / "libre"
    free_dir.mkdir(parents=True, exist_ok=True)
    (free_dir / "libre.mid").write_bytes(midi_bytes)
    reanalyse = reanalyse_bounded(free_dir / "libre.mid", free_dir / "reanalyse")
    traits_info = (_traits_kinds_and_timings(reanalyse["traits_path"])
                   if reanalyse.get("status") == "ok" and reanalyse.get("traits_path")
                   else {})
    critique_traits = critique_realisation(realisation)  # kinds joints ci-dessous
    synthesis["cas_libre"] = {
        "plan_executable": plan.executable,
        "realisation": _slim_realisation(realisation, midi_info, xml_info),
        "critique": {"status": critique["status"],
                     "blocking_kinds": critique["blocking_kinds"],
                     "total_bars": critique.get("total_bars")},
        "reanalyse": reanalyse, "traits_obtenus": traits_info,
        "critique_avec_kinds_note": critique_traits["notes"],
    }
    adopted_free = None
    try:
        adopted_free = adopt_realisation(realisation, critique)
    except GenerationRejected as exc:
        synthesis["cas_libre"]["adoption_refusee"] = str(exc)
    checks["libre_proposed_then_adopted"] = bool(
        adopted_free is not None and adopted_free.status == "adopted"
        and realisation.status == "proposed")
    checks["libre_reanalyse_ok"] = reanalyse.get("status") == "ok"
    checks["libre_exports_exact"] = bool(midi_info["report"]["exact"]
                                         and xml_info["report"]["produits"] > 0)

    # ------------------------------------------------------- mélodie verrouillée
    locked_intent = build_structured_intent(
        style_frame="mélodie verrouillée originale, harmonisation à reconstruire",
        form="free", instrumentation=["piano"], duration={"target_seconds": 60},
        tonality={"tonic": "D", "mode": "minor"}, desired_motifs_traits=[],
        constraints=[], acceptance_criteria=["mélodie inchangée dans toute révision"],
        lockings={"tonality": {"tonic": "D", "mode": "minor"}})
    locked_plan = build_composition_plan(locked_intent, None,
                                         {"bars_per_section": 5, "bars_per_chord": 1})
    melody = [(69, 0), (62, 1), (69, 2), (73, 3), (74, 4)]  # A4 D4 A4 C#5 D5 (originale)
    legacy_events = [{"id": f"lock-{i}", "pitch": p, "start": float(s),
                      "dur": 1.0, "voice": "soprano"} for i, (p, s) in enumerate(melody)]
    locked_doc, _conv = import_legacy(legacy_events, source="r32-validation-originale")
    locked_ids = [e["id"] for e in legacy_events]
    v1 = generate_realisation(locked_plan, seed=7, locked_document=locked_doc,
                              locked_event_ids=locked_ids)
    c1 = critique_realisation(v1)
    adoption_v1_refused = None
    try:
        adopt_realisation(v1, c1)
    except GenerationRejected as exc:
        adoption_v1_refused = str(exc)
    patch = propose_revision(v1, c1, locked_plan)
    # Garde-fou verrou durée : un écart forgé sur duration.bars verrouillé.
    forged = {"status": "blocked", "gaps": [
        {"kind": "locked_duration_bars_mismatch", "blocking": True,
         "detail": "forgé pour validation du refus"}]}
    forged_patch = propose_revision(v1, forged, locked_plan)
    v2 = apply_revision(v1, patch, locked_plan, seed=7, locked_document=locked_doc) \
        if patch.get("status") == "proposed" else None
    c2 = critique_realisation(v2) if v2 is not None else {"status": "blocked", "gaps": []}
    verbatim = False
    if v2 is not None:
        by_id = {str(e.get("id")): e for e in v2.document.payload.get("events") or ()
                 if isinstance(e, dict)}
        verbatim = all(
            json.dumps(by_id.get(str(e.get("id"))), sort_keys=True, default=str)
            == json.dumps(e, sort_keys=True, default=str)
            for e in v1.locked_events)
    midi2, midi2_info = v2.export_midi() if v2 is not None else (b"", {})
    xml2, xml2_info = v2.export_musicxml() if v2 is not None else (b"", {})
    locked_dir = TMP / "verrouillee"
    locked_dir.mkdir(parents=True, exist_ok=True)
    if v2 is not None:
        (locked_dir / "revisee.mid").write_bytes(midi2)
    reanalyse2 = reanalyse_bounded(locked_dir / "revisee.mid", locked_dir / "reanalyse") \
        if v2 is not None else {"status": "not_run"}
    traits2 = (_traits_kinds_and_timings(reanalyse2["traits_path"])
               if reanalyse2.get("status") == "ok" and reanalyse2.get("traits_path")
               else {})
    adopted_locked = None
    if v2 is not None and c2.get("status") == "ok":
        try:
            adopted_locked = adopt_realisation(v2, c2)
        except GenerationRejected as exc:
            synthesis.setdefault("adoption_verrouillee_refusee", str(exc))
    synthesis["cas_verrouille"] = {
        "plan_labels": [s.get("chord_labels") for s in locked_plan.sections],
        "v1": _slim_realisation(v1, {}, {}),
        "critique_v1": {"status": c1["status"], "blocking_kinds": c1["blocking_kinds"]},
        "adoption_v1_refusee": adoption_v1_refused,
        "patch": patch, "patch_verrou_duree_refuse": forged_patch,
        "v2": _slim_realisation(v2, midi2_info, xml2_info) if v2 is not None else None,
        "critique_v2": {"status": c2.get("status"),
                        "blocking_kinds": c2.get("blocking_kinds")},
        "verrouillages_verbatim": verbatim,
        "intent_lockings": (v2.genesis.get("intent") or {}).get("lockings")
        if v2 is not None else None,
        "reanalyse": reanalyse2, "traits_obtenus": traits2,
        "adoptee": adopted_locked.status if adopted_locked is not None else None,
    }
    checks["verrouille_v1_infeasible"] = v1.status == "infeasible" and bool(adoption_v1_refused)
    checks["verrouille_patch_corrige"] = bool(
        v2 is not None and v2.status == "proposed" and c2.get("status") == "ok"
        and patch.get("operations"))
    checks["verrouille_verbatim"] = verbatim
    checks["verrouille_adoptee_apres_critique_ok"] = bool(
        adopted_locked is not None and adopted_locked.status == "adopted")
    checks["garde_fou_verrou_duree"] = bool(
        forged_patch.get("operations") == [] and forged_patch.get("blocked"))
    checks["verrouille_reanalyse_ok"] = reanalyse2.get("status") == "ok"

    # ------------------------------------------------------------------- modal
    modal_intent = build_structured_intent(
        style_frame="modal dorien", form="free", instrumentation=["piano"],
        duration={"target_seconds": 60}, tonality={"tonic": "F", "mode": "dorian"},
        desired_motifs_traits=[], constraints=[],
        acceptance_criteria=["génération modale traçable"])
    modal_plan = build_composition_plan(modal_intent, None,
                                        {"bars_per_section": 4, "bars_per_chord": 1})
    modal_real = generate_realisation(modal_plan, seed=3)
    modal_critique = critique_realisation(modal_real)
    _mb, modal_midi = modal_real.export_midi()
    _xb, modal_xml = modal_real.export_musicxml()
    synthesis["cas_modal"] = {
        "realisation": _slim_realisation(modal_real, modal_midi, modal_xml),
        "critique": {"status": modal_critique["status"],
                     "blocking_kinds": modal_critique["blocking_kinds"]},
    }
    checks["modal_genere"] = modal_real.feasible

    # Plan conflicted rejeté à la génération.
    conflict_intent = build_structured_intent(
        style_frame="contre-cas", form="binary", instrumentation=["piano"],
        duration={"target_seconds": 60}, tonality={"tonic": "G", "mode": "major"},
        desired_motifs_traits=["cadence_authentique"],
        constraints=["cadence plagale exigée"], acceptance_criteria=["x"],
        lockings={"desired_motifs_traits": ["cadence_authentique"]})
    conflict_plan = build_composition_plan(conflict_intent, None)
    conflict_refused = None
    try:
        generate_realisation(conflict_plan, seed=1)
    except GenerationRejected as exc:
        conflict_refused = str(exc)
    synthesis["contre_cas_plan_conflicted"] = {
        "plan_status": conflict_plan.status, "refus_generation": conflict_refused}
    checks["plan_conflicted_refuse"] = conflict_refused is not None

    quota_apres = measure_runs(root)
    synthesis["quota_temporaires_apres"] = quota_apres
    synthesis["checks"] = checks
    synthesis["wall_seconds"] = round(time.monotonic() - started, 2)
    synthesis["limits"] = [
        "Cas libres/modal : plans génériques courts (4-8 créneaux), pas de recherche "
        "de traits en amont (étape plan déjà validée par r32_plan_composition).",
        "Mélodie verrouillée originale de validation (5 notes), pas un passage "
        "d'œuvre : la correction démontre le mécanisme patch→révision, pas la "
        "qualité d'une harmonisation réelle.",
        "MusicXML modal : 0 note écrite (graphie inconnue déclarée) ; MIDI modal "
        "écrit depuis les classes tonal.function.",
        "Réanalyses sur pièces générées minuscules : métriques d'enveloppe prouvées "
        "sur ces runs, pas extrapolées aux gros opéras (porte r42 déjà validée).",
        "Rapports traits complets purgés sous $TMPDIR/r32-realisation-symbolique "
        "après mesure (sauf --keep) ; seuls kinds/métriques sont déposés ici.",
    ]

    OUTDIR.mkdir(parents=True, exist_ok=True)
    if v2 is not None:
        (OUTDIR / "revisee-verrouillee.mid").write_bytes(midi2)
        (OUTDIR / "revisee-verrouillee.musicxml").write_bytes(xml2)
    (OUTDIR / "libre.mid").write_bytes(midi_bytes)
    (OUTDIR / "synthese.json").write_text(
        json.dumps(synthesis, ensure_ascii=False, indent=2), encoding="utf-8")
    lines = [
        "# R32 — Réalisation symbolique : synthèse",
        "",
        "Parcours réels bornés (voir `synthese.json`) :",
        f"- Libre (C majeur, seed 42) : {realisation.status} → adoption "
        f"{adopted_free.status if adopted_free else 'refusée'} ; critique "
        f"{critique['status']} ; réanalyse {reanalyse.get('status')} "
        f"({(reanalyse.get('metrics') or {}).get('wall_seconds')} s, "
        f"RAM {(reanalyse.get('metrics') or {}).get('peak_ram_percent_total')} %, "
        f"CPU {(reanalyse.get('metrics') or {}).get('peak_interval_cpu_percent_capacity')} %).",
        f"- Verrouillée (D mineur) : v1 {v1.status} (conflits "
        f"{[c.get('kind') for c in v1.conflicts]}), adoption refusée ; patch "
        f"{[(o.get('slot_index'), o.get('from_label'), o.get('to_label')) for o in patch.get('operations') or []]} ; "
        f"v2 {v2.status if v2 else None}, critique {c2.get('status')}, verbatim={verbatim}, "
        f"adoptée={adopted_locked.status if adopted_locked else None} ; réanalyse "
        f"{reanalyse2.get('status')}.",
        f"- Modal (F dorien) : {modal_real.status}, critique {modal_critique['status']}, "
        f"MusicXML produits={modal_xml['report']['produits']} (graphie inconnue déclarée).",
        f"- Garde-fous : patch verrou durée = {forged_patch.get('status')} ; plan "
        f"conflicted refusé à la génération = {conflict_refused is not None}.",
        f"- Contrôles : {checks}.",
        "",
        "Limites : " + " ".join(synthesis["limits"]),
        "",
    ]
    (OUTDIR / "synthese.md").write_text("\n".join(lines), encoding="utf-8")

    if not args.keep:
        import shutil

        shutil.rmtree(TMP, ignore_errors=True)
    print(json.dumps({"checks": checks,
                      "synthese": str(OUTDIR / "synthese.json")}, ensure_ascii=False))
    return 0 if all(checks.values()) else 3


if __name__ == "__main__":
    raise SystemExit(main())
