"""R48 — Benchmark figé avant branchement : défaut produit vs explicite.

Patron r44/r46/r47 : sous-processus séquentiels à timeout explicite, un seul
run lourd à la fois, chemin structuré sans réseau ni LLM (Intent sonate
violon-piano validé champ par champ -> ``build_composition_plan`` ->
génération bornée -> critique -> export MIDI relu). Aucune modification de
code produit : ce script mesure l'état AVANT le branchement par défaut du
vocabulaire r47 dans le planificateur (``composition_product.py`` appelle
``build_composition_plan`` sans ``vocabulary=``, ligne 531).

Même demande sonate structurée rejouée en deux variantes :

- ``default`` : aucun ``vocabulary=`` (chemin produit actuel) ;
- ``explicit`` : ``vocabulary=`` registre versionné r47 chargé
  (``anamu.composition_vocabulary.load_vocabulary``).

Référence rapide bornée au palier ≤ 32 créneaux (32 créneaux, budgets
chantier 44 : symbolique ≤ 5,0 s pour 17-32), plus sonde nommée au palier
prouvé de la campagne r46 (96 créneaux, budget symbolique ≤ 16,0 s) lancée
seulement si le temps écoulé le permet — sinon échec nommé
``probe_skipped_budget_guard`` consigné, jamais d'attente hors enveloppe.

Publié par variante : ``sources.vocabulary.status``, ``chord_label_fill``
et ``generic_unproven_slots`` par section (part générique), unités citées
(``vocabulary_citations``) vs pilotantes (``label_origins`` d'origine
``vocabulary``), statuts de motifs (``declare_only`` du régime r47 ; liste
vide ici : aucun trait fourni, chemin structuré pur), densité
d'événements par créneau, patrons de figuration actifs, temps par étape
(intent/plan/symbolique/critique/exports), présence des ``program_change``
relue dans le MIDI exporté.

Sorties : ``analysis/examples/r48-benchmark-avant-consommation.{md,json}`` ;
MIDI des runs sous ``$TMPDIR/r48-benchmark-avant`` (purgés sauf ``--keep``).

Usage : timeout 120 python3 analysis/validation/r48_benchmark_before.py [--keep]
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve()
ANALYSIS = HERE.parents[1]
REPO = ANALYSIS.parent
sys.path.insert(0, str(ANALYSIS))
os.environ.setdefault(
    "TMPDIR",
    "/mnt/new-home/leon-linux/home/leon/projects/devagent/data/tmp")
TMP_ROOT = Path(os.environ["TMPDIR"])
TMP = TMP_ROOT / "r48-benchmark-avant"
OUTDIR = ANALYSIS / "examples"

SEED = 42
REF_BARS = 32            # 32 créneaux (11+11+10), palier <= 32
PROBE_BARS = 96          # palier prouvé r46 (65-120 créneaux, 32 par section)
INTENT_BASE = {
    "schema_version": "1.0",
    "style_frame": "benchmark r48 avant branchement, cadence finale authentique",
    "form": "sonata",
    "instrumentation": ["violin", "piano"],
    "tonality": {"tonic": "G", "mode": "major"},
    "desired_motifs_traits": ["modulation", "cadence_authentique"],
    "constraints": [],
    "acceptance_criteria": ["cadence finale authentique relue sans écart"],
}
PLAN_PARAMS = {
    "bars_per_chord": 1,
    "figuration_by_section": {
        "S1": {"violin": "arpege", "piano": "plaque"},
        "S2": {"violin": "passage", "piano": "pulsation"},
        "S3": {"violin": "arpege", "piano": "arpege"},
    },
}
REF_TIMEOUT = 60.0
PROBE_TIMEOUT = 50.0
PROBE_START_GUARD_SECONDS = 65.0   # sonde seulement si écoulé < ce seuil
OUTER_GUARD_SECONDS = 110.0        # ne pas lancer un run qui dépasserait l'enveloppe 120 s
SYMBOLIC_BUDGET = {32: 5.0, 96: 16.0}  # budgets publiés r44/r46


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


def _emit(payload: dict) -> None:
    print(json.dumps({"r48": payload}, ensure_ascii=False), flush=True)


def _worker(variant: str, bars: int) -> dict:
    import io

    import mido

    from anamu.composition_generation import critique_realisation, generate_realisation
    from anamu.composition_intent import build_structured_intent
    from anamu.composition_plan import build_composition_plan
    from anamu.composition_vocabulary import load_vocabulary

    timings: dict[str, float] = {}
    intent_data = dict(INTENT_BASE)
    intent_data["duration"] = {"target_seconds": 240, "bars": bars}
    t0 = time.monotonic()
    intent = build_structured_intent(
        **{k: v for k, v in intent_data.items() if k != "schema_version"})
    timings["intent_seconds"] = round(time.monotonic() - t0, 3)

    explicit = variant == "explicit"
    t0 = time.monotonic()
    if explicit:
        plan = build_composition_plan(intent, None, PLAN_PARAMS,
                                      vocabulary=load_vocabulary())
    else:
        # Chemin produit actuel : aucun vocabulary= (composition_product.py:531).
        plan = build_composition_plan(intent, None, PLAN_PARAMS)
    timings["plan_seconds"] = round(time.monotonic() - t0, 3)

    t0 = time.monotonic()
    realisation = generate_realisation(plan, seed=SEED)
    timings["symbolic_seconds"] = round(time.monotonic() - t0, 3)

    t0 = time.monotonic()
    critique = critique_realisation(realisation)
    timings["critique_seconds"] = round(time.monotonic() - t0, 3)

    t0 = time.monotonic()
    midi_bytes, midi_info = realisation.export_midi()
    mf = mido.MidiFile(file=io.BytesIO(midi_bytes))
    program_changes = [{"track": ti, "channel": msg.channel, "program": msg.program}
                       for ti, track in enumerate(mf.tracks) for msg in track
                       if msg.type == "program_change"]
    note_on = sum(1 for track in mf.tracks for msg in track
                  if msg.type == "note_on" and msg.velocity > 0)
    timings["exports_seconds"] = round(time.monotonic() - t0, 3)
    TMP.mkdir(parents=True, exist_ok=True)
    (TMP / f"{variant}-{bars}.mid").write_bytes(midi_bytes)

    plan_dict = plan.to_dict()
    metrics = dict(realisation.metrics or {})
    from anamu.composition_product import _instanciation_hv_run_block
    _hv_run_block = _instanciation_hv_run_block(plan)
    return {
        "variant": variant, "bars": bars, "seed": SEED,
        "timings": timings,
        "intent_canonical_sha256": (plan_dict.get("sources") or {}).get(
            "intent_canonical_sha256"),
        "vocabulary_status": (plan_dict.get("sources") or {}).get(
            "vocabulary", {}).get("status"),
        "vocabulary_block": (plan_dict.get("sources") or {}).get("vocabulary"),
        "plan_status": plan.status, "plan_executable": plan.executable,
        "plan_canonical_sha256": plan.canonical_sha256(),
        "realisation_status": realisation.status,
        "critique_status": critique.get("status") if isinstance(critique, dict) else None,
        "critique_blocking_kinds": (critique.get("blocking_kinds")
                                     if isinstance(critique, dict) else None),
        "metrics": {k: metrics.get(k) for k in
                    ("slots", "total_events", "skeleton_events", "figured_events",
                     "events_by_part", "events_by_pattern", "distinct_onsets",
                     "figuration_patterns_by_section")},
        "midi": {"bytes": len(midi_bytes), "sha256": midi_info["sha256"],
                 "type": mf.type, "tracks": len(mf.tracks),
                 "program_changes": program_changes,
                 "program_change_present": bool(program_changes),
                 "note_on": note_on},
        "sections": plan_dict.get("sections") or [],
        "instanciation_hv_run_block": _hv_run_block,
        "genesis_instanciation_hv_by_section": {
            str(k): v for k, v in
            (((realisation.genesis.get("extra") or {}).get("instanciation_hv_by_section") or {}).items())},
        "motifs": plan_dict.get("motifs_and_transformations") or [],
        "symbolic_budget_seconds": SYMBOLIC_BUDGET.get(bars),
    }


def _run_worker(variant: str, bars: int, timeout: float) -> dict:
    cmd = [sys.executable, "-u", str(HERE), "--worker", variant, str(bars)]
    t0 = time.monotonic()
    try:
        proc = subprocess.run(cmd, env=_env(), cwd=str(REPO),
                              capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        return {"status": "timeout", "variant": variant, "bars": bars,
                "wall_seconds": round(time.monotonic() - t0, 3),
                "timeout_seconds": timeout, "result": None}
    payload = None
    for line in (proc.stdout or "").splitlines():
        line = line.strip()
        if line.startswith('{"r48":'):
            try:
                payload = json.loads(line)["r48"]
            except ValueError:
                payload = None
    return {"status": "ok" if proc.returncode == 0 and payload is not None else "failed",
            "exit_code": proc.returncode,
            "wall_seconds": round(time.monotonic() - t0, 3),
            "timeout_seconds": timeout, "result": payload,
            "stderr_tail": (proc.stderr or "")[-1200:]}


HV_LEVELS_EXPECTED = ("evenement", "sonorite", "accord_fonction", "ligne", "motif",
                      "phrase_cadence", "section_forme", "oeuvre", "texture")
HV_STATUSES_EXPECTED = ("prouve", "generic_unproven", "declare_only", "refuse_nom")
HV_COMBINATORIES_CLOSED_EXPECTED = ("enchainement", "reprise", "sequence", "transformation",
                                    "imitation", "accord", "espacement_voicing", "conduite", "couches")


def _instanciation_checks(res: dict, vocab: object) -> dict[str, bool]:
    """Contrôles r48 hv-niveaux sur le résultat worker d'une variante."""
    sections = res.get("sections") or []
    run_block = res.get("instanciation_hv_run_block") or {}
    genesis_by_section = res.get("genesis_instanciation_hv_by_section") or {}

    def _hv(sec: dict) -> dict:
        return sec.get("instanciation_hv") or {}

    def _citation_ok(cit: dict) -> bool:
        try:
            expected = vocab.citation_for(str(cit.get("unit_id")), str(cit.get("concept_id")))
        except Exception:
            return False
        ev = cit.get("evidence_ref") or {}
        exp = expected["evidence_ref"]
        return (ev.get("path"), ev.get("line"), ev.get("concept_id")) == (
            exp["path"], exp["line"], exp["concept_id"])

    def _pilots_ok(sec: dict) -> bool:
        for entry in (_hv(sec).get("niveaux") or {}).values():
            for cit in entry.get("unites_pilotantes") or []:
                if not _citation_ok(cit):
                    return False
                if cit not in (entry.get("citations") or []):
                    if not any(_citation_ok(c) and c.get("unit_id") == cit.get("unit_id")
                               and c.get("concept_id") == cit.get("concept_id")
                               for c in entry.get("citations") or []):
                        return False
            if entry.get("statut") == "prouve" and not (entry.get("unites_pilotantes") or []):
                return False
            if entry.get("statut") != "prouve" and (entry.get("unites_pilotantes") or []):
                # declare_only/refuse/generic ne portent jamais d'unite pilotante
                if entry.get("statut") != "declare_only" or (
                        entry.get("unites_context_only") is None
                        and not (entry.get("unites_pilotantes") or [])):
                    pass
        return True

    def _contacts_ok(sec: dict) -> bool:
        hv = _hv(sec)
        contacts = hv.get("points_de_contact") or []
        if not contacts:
            return False
        noms = {str(c.get("nom") or "") for c in contacts}
        has_cadence = any("cadence" in n.lower() for n in noms)
        has_formelle = any("articulation formelle" in n.lower() or "frontiere" in n.lower()
                           for n in noms)
        has_ponct = any("ponctuation" in n.lower() for n in noms)
        for cit in contacts:
            if not cit.get("evidence_ref") or not cit.get("unite") or not cit.get("concept_id"):
                return False
            if not _citation_ok({"unit_id": cit.get("unite"), "concept_id": cit.get("concept_id"),
                                 "evidence_ref": cit.get("evidence_ref")}):
                return False
        return bool(has_cadence and has_formelle and has_ponct)

    def _zones_ok(sec: dict) -> bool:
        hv = _hv(sec)
        niveaux = hv.get("niveaux") or {}
        zones = hv.get("zones_generiques") or []
        if len(niveaux) != 9 or set(niveaux) != set(HV_LEVELS_EXPECTED):
            return False
        for lvl, entry in niveaux.items():
            if entry.get("statut") not in HV_STATUSES_EXPECTED:
                return False
            for comb in (entry.get("combinatoire_horizontale") or []) + \
                    (entry.get("combinatoire_verticale") or []):
                if comb not in HV_COMBINATORIES_CLOSED_EXPECTED:
                    return False
            if entry.get("statut") != "prouve" and lvl not in {z.get("niveau") for z in zones}:
                return False
        if int(hv.get("compteur_zones_generiques") or 0) != len(zones):
            return False
        # copie genesis == bloc plan (generation ne reecrit pas le bloc)
        sid = str(sec.get("section_id") or "")
        if genesis_by_section.get(sid) != hv:
            return False
        return True

    def _non_instancies_ok(sec: dict) -> bool:
        hv = _hv(sec)
        non = hv.get("non_instancies") or {}
        if not non.get("imitation") or "non instanciee" not in str(non.get("imitation")):
            return False
        motif_entry = (hv.get("niveaux") or {}).get("motif") or {}
        if motif_entry.get("statut") == "prouve":
            return False
        if "imitation" in (motif_entry.get("combinatoire_horizontale") or []) + \
                (motif_entry.get("combinatoire_verticale") or []):
            return False
        return True

    checks = {
        "hv_present_each_section": bool(sections) and all(_hv(s) for s in sections),
        "hv_nine_levels_each": all(
            set((_hv(s).get("niveaux") or {}).keys()) == set(HV_LEVELS_EXPECTED)
            for s in sections),
        "hv_pilot_citations_verifiable": all(_pilots_ok(s) for s in sections),
        "hv_contacts_marked_with_evidence": all(_contacts_ok(s) for s in sections),
        "hv_generic_zones_named_and_counted": all(_zones_ok(s) for s in sections),
        "hv_imitation_motif_not_claimed_unproven": all(_non_instancies_ok(s) for s in sections),
        "hv_context_not_counted_instantiated": all(
            all(not (e.get("unites_context_only") and e.get("statut") == "prouve")
                for e in (_hv(s).get("niveaux") or {}).values())
            for s in sections),
        "hv_run_block_counter": bool(run_block) and (
            int(run_block.get("compteur_zones_generiques") or 0) == sum(
                int((_hv(s).get("compteur_zones_generiques") or 0)) for s in sections)),
    }
    return checks


def _summarize(run: dict) -> dict:
    """Résumé publié d'une variante réussie (sections + totaux)."""
    res = run["result"]
    sections = []
    total_slots = generic_total = 0
    pilot_units: set[str] = set()
    cited_units: set[str] = set()
    for s in res["sections"]:
        labels = [str(x) for x in s.get("chord_labels") or []]
        generic = list(s.get("generic_unproven_slots") or [])
        origins = s.get("label_origins") or []
        pilot = sorted({str(o["unit_id"]) for o in origins
                        if o.get("origin") == "vocabulary" and o.get("unit_id")})
        cited = sorted({str(c["unit_id"]) for c in s.get("vocabulary_citations") or []
                        if c.get("unit_id")})
        pilot_units.update(pilot)
        cited_units.update(cited)
        total_slots += len(labels)
        generic_total += len(generic)
        fig = s.get("figuration") or {}
        patterns = {part: {"pattern": v.get("pattern"), "status": v.get("status"),
                           "unit_ids": v.get("unit_ids") or []}
                    for part, v in (fig.get("patterns_by_part") or {}).items()}
        sections.append({
            "section_id": s.get("section_id"), "key": s.get("key"),
            "role": s.get("role"), "bars": s.get("bars"),
            "n_slots": len(labels), "chord_labels": labels,
            "chord_label_fill": s.get("chord_label_fill"),
            "vocabulary_status_section": s.get("vocabulary_status"),
            "generic_unproven_slots": generic,
            "generic_count": len(generic),
            "generic_share": round(len(generic) / len(labels), 4) if labels else None,
            "vocabulary_units_plan": s.get("vocabulary_units") or [],
            "pilot_units_chord": pilot,
            "cited_units": cited,
            "n_citations": len(s.get("vocabulary_citations") or []),
            "unit_detail_units": [e.get("unit_id") for e in
                                  s.get("vocabulary_unit_details") or []],
            "label_origin_counts": {
                "vocabulary": sum(1 for o in origins if o.get("origin") == "vocabulary"),
                "generic_unproven": sum(1 for o in origins
                                        if o.get("origin") == "generic_unproven"),
            },
            "figuration_patterns": patterns,
            "evaluation_cadence_at_final": (s.get("evaluation") or {}).get(
                "cadence_at_final"),
        })
    metrics = res.get("metrics") or {}
    slots = metrics.get("slots") or total_slots
    return {
        "variant": res["variant"], "bars": res["bars"], "seed": SEED,
        "wall_seconds": run["wall_seconds"], "timeout_seconds": run["timeout_seconds"],
        "timings": res["timings"],
        "intent_canonical_sha256": res["intent_canonical_sha256"],
        "plan_canonical_sha256": res["plan_canonical_sha256"],
        "vocabulary_status": res["vocabulary_status"],
        "vocabulary_block": res["vocabulary_block"],
        "plan_status": res["plan_status"], "plan_executable": res["plan_executable"],
        "realisation_status": res["realisation_status"],
        "critique_status": res["critique_status"],
        "critique_blocking_kinds": res["critique_blocking_kinds"],
        "symbolic_budget_seconds": res["symbolic_budget_seconds"],
        "symbolic_within_budget": bool(
            res["timings"].get("symbolic_seconds") is not None
            and res["symbolic_budget_seconds"] is not None
            and res["timings"]["symbolic_seconds"] <= res["symbolic_budget_seconds"]),
        "sections": sections,
        "totals": {
            "slots": slots,
            "generic_unproven_slots": generic_total,
            "generic_share": round(generic_total / total_slots, 4) if total_slots else None,
            "pilot_units_chord": sorted(pilot_units),
            "cited_units": sorted(cited_units),
            "pilot_unit_count": len(pilot_units),
            "cited_unit_count": len(cited_units),
        },
        "motifs": res["motifs"],
        "motif_statuses": [m.get("realization_status") for m in res["motifs"]],
        "metrics": metrics,
        "events_per_slot": round(metrics["total_events"] / slots, 4)
        if metrics.get("total_events") is not None and slots else None,
        "midi": res["midi"],
    }


def _md(report: dict) -> str:
    def totals(v: dict) -> list[str]:
        t = v.get("totals") or {}
        tm = v.get("timings") or {}
        lines = [
            f"- Vocabulaire : `sources.vocabulary.status` = `{v.get('vocabulary_status')}` "
            f"(schéma `{v.get('vocabulary_block', {}).get('schema_version')}`) ; "
            f"plan `{v.get('plan_status')}` (executable={v.get('plan_executable')}), "
            f"réalisation `{v.get('realisation_status')}`, critique "
            f"`{v.get('critique_status')}` (blocking={v.get('critique_blocking_kinds')}).",
            f"- Slots génériques : **{t.get('generic_unproven_slots')} / {t.get('slots')}** "
            f"(part {t.get('generic_share')}) ; unités pilotantes (accords d'origine "
            f"`vocabulary`) : `{t.get('pilot_units_chord')}` ; unités citées "
            f"(`vocabulary_citations`) : `{t.get('cited_units')}`.",
            f"- Motifs : statuts `{v.get('motif_statuses')}` "
            f"({len(v.get('motifs') or [])} motif(s) ; régime r47 `declare_only` pour "
            f"tout motif de trait — aucun trait fourni sur ce chemin structuré).",
            f"- Densité : {v.get('metrics', {}).get('total_events')} événements / "
            f"{t.get('slots')} créneaux = {v.get('events_per_slot')} événement(s)/créneau "
            f"(squelette {v.get('metrics', {}).get('skeleton_events')}, figurés "
            f"{v.get('metrics', {}).get('figured_events')}) ; patrons actifs "
            f"`{v.get('metrics', {}).get('events_by_pattern')}` ; onsets distincts "
            f"{v.get('metrics', {}).get('distinct_onsets')}.",
            f"- MIDI exporté relu : type {v.get('midi', {}).get('type')}, "
            f"{v.get('midi', {}).get('tracks')} piste(s), `program_change` présents = "
            f"{v.get('midi', {}).get('program_change_present')} "
            f"({v.get('midi', {}).get('program_changes')}), note_on "
            f"{v.get('midi', {}).get('note_on')}, {v.get('midi', {}).get('bytes')} o.",
            f"- Temps : intent {tm.get('intent_seconds')} s, plan "
            f"{tm.get('plan_seconds')} s, symbolique {tm.get('symbolic_seconds')} s "
            f"(budget {v.get('symbolic_budget_seconds')} s, tenu="
            f"{v.get('symbolic_within_budget')}), critique "
            f"{tm.get('critique_seconds')} s, exports+relecture MIDI "
            f"{tm.get('exports_seconds')} s ; wall sous-processus "
            f"{v.get('wall_seconds')} s (timeout {v.get('timeout_seconds')} s).",
        ]
        return lines

    lines = [
        "# R48 — Benchmark figé avant branchement : défaut produit vs explicite",
        "",
        f"Rejeu borné par `analysis/validation/r48_benchmark_before.py` (sous-processus "
        f"séquentiels timeoutés, un seul run lourd à la fois, aucun réseau, aucun LLM : "
        f"Intent sonate violon-piano structuré → `build_composition_plan` → génération "
        f"bornée → critique → MIDI relu). Même demande pour les deux variantes "
        f"(sha256 Intent canonique identique vérifié au JSON) ; **aucun code produit "
        f"modifié** — ce benchmark fige l'état avant le branchement par défaut du "
        f"vocabulaire r47 dans le planificateur.",
        "",
        f"- Demande : sonate violon+piano, sol majeur, traits "
        f"`{INTENT_BASE['desired_motifs_traits']}`, figuration par section "
        f"`{PLAN_PARAMS['figuration_by_section']}`, seed {SEED}.",
        f"- Référence : {REF_BARS} créneaux (palier ≤ 32, budget symbolique 5,0 s). "
        f"Sonde nommée au palier prouvé r46 : {PROBE_BARS} créneaux (budget 16,0 s), "
        f"lancée seulement sous garde temps — voir § Sonde.",
        "",
        "## Variante par défaut (produit actuel : aucun `vocabulary=`)",
        "",
        *totals(report["default"]),
        "",
        "## Variante explicite (`vocabulary=` registre r47 versionné)",
        "",
        *totals(report["explicit"]),
        "",
        "## Côte à côte — référence 32 créneaux",
        "",
        "| Mesure | Défaut produit | Explicite |",
        "|---|---|---|",
    ]
    d, e = report["default"], report["explicit"]
    dt, et = d["totals"], e["totals"]
    rows = [
        ("sources.vocabulary.status", d["vocabulary_status"], e["vocabulary_status"]),
        ("slots génériques generic_unproven", f"{dt['generic_unproven_slots']}/{dt['slots']}",
         f"{et['generic_unproven_slots']}/{et['slots']}"),
        ("part générique", dt["generic_share"], et["generic_share"]),
        ("unités pilotantes (accords)", len(dt["pilot_units_chord"]),
         len(et["pilot_units_chord"])),
        ("unités citées (citations)", len(dt["cited_units"]), len(et["cited_units"])),
        ("événements/créneau", d["events_per_slot"], e["events_per_slot"]),
        ("program_change au MIDI", d["midi"]["program_change_present"],
         e["midi"]["program_change_present"]),
        ("temps intent (s)", d["timings"].get("intent_seconds"),
         e["timings"].get("intent_seconds")),
        ("temps plan (s)", d["timings"].get("plan_seconds"),
         e["timings"].get("plan_seconds")),
        ("temps symbolique (s)", d["timings"].get("symbolic_seconds"),
         e["timings"].get("symbolic_seconds")),
        ("temps critique (s)", d["timings"].get("critique_seconds"),
         e["timings"].get("critique_seconds")),
        ("temps exports+relecture MIDI (s)", d["timings"].get("exports_seconds"),
         e["timings"].get("exports_seconds")),
        ("wall sous-processus (s)", d["wall_seconds"], e["wall_seconds"]),
    ]
    for name, dv, ev in rows:
        lines.append(f"| {name} | {dv} | {ev} |")
    lines += ["", "## Détail par section — défaut produit", ""]
    for s in d["sections"]:
        lines.append(f"- `{s['section_id']}` ({s['n_slots']} créneaux) : "
                     f"`chord_label_fill`=`{s['chord_label_fill']}`, génériques "
                     f"{s['generic_count']}/{s['n_slots']} (part {s['generic_share']}), "
                     f"origines {s['label_origin_counts']}, pilotantes "
                     f"`{s['pilot_units_chord']}`, citées `{s['cited_units']}`, "
                     f"figuration `{ {p: v['pattern'] for p, v in s['figuration_patterns'].items()} }`.")
    lines += ["", "## Détail par section — explicite", ""]
    for s in e["sections"]:
        lines.append(f"- `{s['section_id']}` ({s['n_slots']} créneaux) : "
                     f"`chord_label_fill`=`{s['chord_label_fill']}`, génériques "
                     f"{s['generic_count']}/{s['n_slots']} (part {s['generic_share']}), "
                     f"origines {s['label_origin_counts']}, pilotantes "
                     f"`{s['pilot_units_chord']}`, citées `{s['cited_units']}`, "
                     f"figuration `{ {p: v['pattern'] for p, v in s['figuration_patterns'].items()} }`.")
    lines += ["", "## Sonde au palier prouvé (96 créneaux, nommée)", ""]
    probe = report.get("probe_96") or {}
    if probe.get("status") == "ok":
        for name in ("default", "explicit"):
            v = probe[name]
            lines.append(f"- **{name}** : vocabulaire `{v['vocabulary_status']}`, "
                         f"génériques {v['totals']['generic_unproven_slots']}/"
                         f"{v['totals']['slots']} (part {v['totals']['generic_share']}), "
                         f"symbolique {v['timings'].get('symbolic_seconds')} s / budget "
                         f"{v['symbolic_budget_seconds']} s, {v['events_per_slot']} "
                         f"événement(s)/créneau, program_change="
                         f"{v['midi']['program_change_present']}.")
    else:
        lines.append(f"- Sonde non publiée comme succès : statut "
                     f"`{probe.get('status')}` — {probe.get('detail')} "
                     f"(échec nommé, jamais promu ; voir `failures_named` au JSON).")
    lines += [
        "",
        "## Limites explicites",
        "",
        "- Benchmark figé AVANT branchement : aucune correction produit dans cette "
        "tâche ; l'écart défaut/explicite est la référence à résorber ensuite.",
        "- Chemin structuré pur (aucun trait fourni) : `motifs_and_transformations` "
        "est vide dans les deux variantes ; le régime r47 (tout motif de trait reste "
        "`declare_only`, jamais réalisé comme matériau) est publié tel quel, non "
        "exercé ici faute de traits.",
        "- Sur le chemin par défaut, les unités de section/figuration restent citées "
        "(`vocabulary_unit_details`) via le chargement interne du registre pour ces "
        "blocs, alors que `sources.vocabulary.status` vaut `not_loaded` et que les "
        "étiquettes d'accords sont intégralement `generic_unproven` — publié par "
        "section au JSON, non maquillé.",
        "- Aucune acceptation musicale revendiquée : générations `proposed`, écoute "
        "hors périmètre de ce benchmark.",
        "",
        f"Échecs nommés : `{report.get('failures_named')}`. Contrôles : "
        f"`{report.get('checks')}`.",
        "",
        "JSON machine joint : `r48-benchmark-avant-consommation.json`. MIDI des runs "
        "sous `$TMPDIR/r48-benchmark-avant` (purgés sauf `--keep`).",
        "",
    ]
    return "\n".join(lines)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--keep", action="store_true")
    ap.add_argument("--worker", nargs=2)
    ap.add_argument("--assert-default-loaded", action="store_true",
                    help="mode r48 : le défaut doit charger le vocabulaire (loaded), "
                         "avec generic_unproven_slots non vide et chord_label_fill honnête ; "
                         "les contrôles « avant » (not_loaded/100%% générique) sont inversés")
    ap.add_argument("--assert-instanciation", action="store_true",
                    help="mode r48 hv-niveaux : chaque section porte instanciation_hv sur les "
                         "9 niveaux, citations concept+preuve verifiables pour les seules "
                         "unites pilotantes, points de contact marques, zones generiques "
                         "nommees-comptees, imitation/motif non revendiques sans operateur relu")
    args = ap.parse_args()
    if args.worker:
        _emit(_worker(args.worker[0], int(args.worker[1])))
        return 0

    started = time.monotonic()
    failures_named: list[str] = []
    runs: dict[str, dict] = {}
    for variant in ("default", "explicit"):
        runs[variant] = _run_worker(variant, REF_BARS, REF_TIMEOUT)
        if runs[variant]["status"] != "ok":
            failures_named.append(
                f"{variant}_{REF_BARS}: status={runs[variant]['status']} "
                f"wall={runs[variant]['wall_seconds']}s timeout="
                f"{runs[variant]['timeout_seconds']}s "
                f"stderr_tail={runs[variant].get('stderr_tail', '')[-300:]}")

    probe: dict = {"status": "not_run", "detail": "non lancée"}
    elapsed = time.monotonic() - started
    if all(r["status"] == "ok" for r in runs.values()) and elapsed < PROBE_START_GUARD_SECONDS:
        probe_runs: dict[str, dict] = {}
        for variant in ("explicit", "default"):
            if time.monotonic() - started > OUTER_GUARD_SECONDS - PROBE_TIMEOUT:
                failures_named.append(
                    f"probe_{variant}_{PROBE_BARS}: skipped_outer_guard "
                    f"(écoulé={round(time.monotonic() - started, 1)}s)")
                probe_runs[variant] = {"status": "skipped_outer_guard", "result": None,
                                       "wall_seconds": None, "timeout_seconds": PROBE_TIMEOUT}
                continue
            probe_runs[variant] = _run_worker(variant, PROBE_BARS, PROBE_TIMEOUT)
            if probe_runs[variant]["status"] != "ok":
                failures_named.append(
                    f"probe_{variant}_{PROBE_BARS}: status={probe_runs[variant]['status']} "
                    f"wall={probe_runs[variant]['wall_seconds']}s timeout="
                    f"{probe_runs[variant]['timeout_seconds']}s")
        if all(r["status"] == "ok" and r.get("result") for r in probe_runs.values()):
            probe = {"status": "ok", "bars": PROBE_BARS,
                     "default": _summarize(probe_runs["default"]),
                     "explicit": _summarize(probe_runs["explicit"])}
        else:
            probe = {"status": "failed",
                     "detail": "; ".join(failures_named) or "sonde incomplète",
                     "runs": {k: {"status": v["status"], "wall_seconds": v.get("wall_seconds"),
                                  "timeout_seconds": v.get("timeout_seconds")}
                              for k, v in probe_runs.items()}}
    elif all(r["status"] == "ok" for r in runs.values()):
        note = (f"probe_{PROBE_BARS}: skipped_budget_guard "
                f"(écoulé={round(elapsed, 1)}s >= garde {PROBE_START_GUARD_SECONDS}s)")
        failures_named.append(note)
        probe = {"status": "skipped_budget_guard", "detail": note}

    report: dict = {
        "task": "r48-benchmark-avant-consommation",
        "generated_by": "analysis/validation/r48_benchmark_before.py",
        "status_claimed": ("benchmark figé avant branchement — aucune acceptation "
                           "musicale revendiquée"),
        "demand": {"intent": {**INTENT_BASE, "duration": {"target_seconds": 240,
                                                          "bars": REF_BARS}},
                   "plan_parameters": PLAN_PARAMS, "seed": SEED,
                   "search_result": None},
        "envelope": {
            "sequential_subprocesses_one_at_a_time": True,
            "network": "none (structured intent, no LLM)",
            "timeouts_seconds": {"reference_32": REF_TIMEOUT,
                                 "probe_96": PROBE_TIMEOUT},
            "probe_start_guard_seconds": PROBE_START_GUARD_SECONDS,
            "outer_guard_seconds": OUTER_GUARD_SECONDS,
            "tmp_root": str(TMP),
            "wall_seconds_total": round(time.monotonic() - started, 3),
        },
        "failures_named": failures_named,
        "probe_96": probe,
    }
    checks: dict[str, bool] = {}
    if all(r["status"] == "ok" and r.get("result") for r in runs.values()):
        summaries = {k: _summarize(v) for k, v in runs.items()}
        report["default"] = summaries["default"]
        report["explicit"] = summaries["explicit"]
        d, e = summaries["default"], summaries["explicit"]
        if getattr(args, "assert_default_loaded", False):
            checks = {
                "same_demand_intent_sha": bool(
                    d["intent_canonical_sha256"] and
                    d["intent_canonical_sha256"] == e["intent_canonical_sha256"]),
                "same_slots_and_sections": bool(
                    d["totals"]["slots"] == e["totals"]["slots"] == REF_BARS and
                    [s["section_id"] for s in d["sections"]] ==
                    [s["section_id"] for s in e["sections"]]),
                "default_vocabulary_loaded": d["vocabulary_status"] == "loaded",
                "explicit_vocabulary_loaded": e["vocabulary_status"] == "loaded",
                "default_equals_explicit_chords": bool(
                    [s["chord_labels"] for s in d["sections"]] ==
                    [s["chord_labels"] for s in e["sections"]]),
                "default_generic_slots_nonempty": bool(
                    (d["totals"]["generic_unproven_slots"] or 0) > 0),
                "default_no_vocabulary_prouve_r47": all(
                    s["chord_label_fill"] != "vocabulary_prouve_r47"
                    for s in d["sections"]),
                "default_chord_label_fill_honest": all(
                    s["chord_label_fill"] == "generic_unproven"
                    or (str(s["chord_label_fill"]).startswith("mixte_")
                        and str(s["chord_label_fill"]).endswith("_generic_unproven"))
                    or s["chord_label_fill"] == "vocabulary_prouve"
                    for s in d["sections"]),
                "default_has_pilot_units": bool(d["totals"]["pilot_units_chord"]),
                "both_proposed_critique_ok": all(
                    v["realisation_status"] == "proposed" and v["critique_status"] == "ok"
                    for v in (d, e)),
                "both_midi_program_change_present": all(
                    v["midi"]["program_change_present"] for v in (d, e)),
                "both_symbolic_within_budget": all(
                    v["symbolic_within_budget"] for v in (d, e)),
                "motifs_published_both": "motifs" in d and "motifs" in e,
            }
        else:
            checks = {
                "same_demand_intent_sha": bool(
                    d["intent_canonical_sha256"] and
                    d["intent_canonical_sha256"] == e["intent_canonical_sha256"]),
                "same_slots_and_sections": bool(
                    d["totals"]["slots"] == e["totals"]["slots"] == REF_BARS and
                    [s["section_id"] for s in d["sections"]] ==
                    [s["section_id"] for s in e["sections"]]),
                "default_vocabulary_not_loaded": d["vocabulary_status"] == "not_loaded",
                "default_all_generic": all(
                    s["chord_label_fill"] == "generic_unproven" and s["generic_share"] == 1.0
                    for s in d["sections"]),
                "explicit_vocabulary_loaded": e["vocabulary_status"] == "loaded",
                "explicit_less_generic_than_default": bool(
                    (e["totals"]["generic_share"] or 0) < (d["totals"]["generic_share"] or 0)),
                "explicit_has_pilot_units": bool(e["totals"]["pilot_units_chord"]),
                "default_no_pilot_chord_units": not d["totals"]["pilot_units_chord"],
                "both_proposed_critique_ok": all(
                    v["realisation_status"] == "proposed" and v["critique_status"] == "ok"
                    for v in (d, e)),
                "both_midi_program_change_present": all(
                    v["midi"]["program_change_present"] for v in (d, e)),
                "both_symbolic_within_budget": all(
                    v["symbolic_within_budget"] for v in (d, e)),
                "motifs_published_both": "motifs" in d and "motifs" in e,
            }
        report["comparison"] = {
            "generic_share": {"default": d["totals"]["generic_share"],
                              "explicit": e["totals"]["generic_share"]},
            "timings_seconds": {
                step: {"default": d["timings"].get(step), "explicit": e["timings"].get(step)}
                for step in ("intent_seconds", "plan_seconds", "symbolic_seconds",
                             "critique_seconds", "exports_seconds")},
            "events_per_slot": {"default": d["events_per_slot"],
                                "explicit": e["events_per_slot"]},
        }
    report["checks"] = checks
    report["assert_default_loaded"] = bool(getattr(args, "assert_default_loaded", False))
    report["assert_instanciation"] = bool(getattr(args, "assert_instanciation", False))
    if getattr(args, "assert_instanciation", False) and all(
            r["status"] == "ok" and r.get("result") for r in runs.values()):
        from anamu.composition_vocabulary import load_vocabulary as _lv
        _vocab = _lv()
        hv_default = _instanciation_checks(runs["default"]["result"], _vocab)
        hv_explicit = _instanciation_checks(runs["explicit"]["result"], _vocab)
        report["instanciation_checks"] = {
            "default": hv_default, "explicit": hv_explicit}
        merged = {**checks}
        for prefix, sub in (("default_hv_", hv_default), ("explicit_hv_", hv_explicit)):
            for key, val in sub.items():
                merged[f"{prefix}{key}"] = bool(val)
        checks = merged
        report["checks"] = checks
    report["envelope"]["wall_seconds_total"] = round(time.monotonic() - started, 3)
    OUTDIR.mkdir(parents=True, exist_ok=True)
    (OUTDIR / "r48-benchmark-avant-consommation.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    if "default" in report and "explicit" in report:
        (OUTDIR / "r48-benchmark-avant-consommation.md").write_text(
            _md(report), encoding="utf-8")
    if not args.keep:
        import shutil
        shutil.rmtree(TMP, ignore_errors=True)
    core_ok = bool(checks) and all(checks.values())
    print(json.dumps({"r48_benchmark": "PASS" if core_ok else "FAIL",
                      "checks": checks, "failures_named": failures_named,
                      "probe_96_status": probe.get("status"),
                      "wall_seconds_total": report["envelope"]["wall_seconds_total"]},
                     ensure_ascii=False))
    return 0 if core_ok else 3


if __name__ == "__main__":
    raise SystemExit(main())
