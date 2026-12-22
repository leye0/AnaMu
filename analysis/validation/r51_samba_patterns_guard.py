"""Garde-fou r51 — patterns samba/bossa nommes depuis les sources imposees.

    timeout 300 python3 analysis/validation/r51_samba_patterns_guard.py --countercase

Cas principal (chemin reel Intent -> plan -> generation -> MIDI type 1 relu) :
forme samba_intro_theme_variation_retour, piano montuno dissocie par lignes,
batterie canal 9 (cinq coups P-7 3-2/2-3 superposes GM42, maracas PR-5),
une mesure de silence total par section visee (silences_at_slot position 0).

Mesures :
- citations : chaque patron promu cite chemin+heading exact des sources
  imposees, ticks sources presents dans le texte, accord plan/vocabulaire ;
- clave visee : cycles cinq coups presents (onsets drum GM76 a +-1 tick)
  dans >=80 % des cycles sonnants des sections visees ;
- montuno : >=75 % des mesures piano sonnantes avec tenor/bass ostinato
  (hauteur unique repete) et alto varie (>=2 hauteurs), lignes separees ;
- roles percussion distincts par touche (>=2 touches, grilles propres) ;
  une seule touche boucle = echec nomme ;
- silences : mesure entiere sans aucun evenement par section visee ;
- canal 9 : table midi_programs, aucun program_change melodique canal 9.

--countercase : les contre-cas doivent etre detectes nommement (rouge
attendu) par les memes helpers : boucle une seule touche, clave inversée
(2-3 mesuree contre 3-2), patron invente refuse au plan, silence absent.
Code 0 ssi cas principal PASS et (flag) tous contre-cas detectes.
Temporaires bornes sous $TMPDIR, nettoyes.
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
from anamu.composition_plan import (  # noqa: E402
    FIGURATION_PATTERNS_PERCUSSION,
    FIGURATION_PATTERNS_PIANO,
    R51_NON_PROMOTED,
    R51_PATTERN_SOURCES,
    build_composition_plan,
)
from anamu.midi_programs import (  # noqa: E402
    GM_PERCUSSION_KEYS,
    PERCUSSION_CHANNEL,
    gm_program_for,
)

RESULTS: list[dict] = []
PPQ = 480
MEASURE_TICKS = 1920
BARS_PER_SECTION = 5
SECTIONS = ("S1", "S2", "S3", "S4")
MONTUNO = "montuno_mg_ostinato_md_variation"
CLAVE_BY_SECTION = {
    "S1": [0, 720, 1440, 2400, 3120],
    "S2": [0, 960, 1920, 2640, 3360],
    "S4": [0, 720, 1440, 2400, 3120],
}
EXPECTED_HEADINGS = {
    "docs/courses/berklee-online/OMPRD-386.md": [
        "P-7 — cinq coups par deux mesures : 3+2 ou 2+3 ne nomme pas un genre",
        "Témoin PR-5 — changer la percussion sans changer les attaques ni la dynamique numérique",
        "Témoin PR-2 — une arrivée fixe, trois préparations différentes",
    ],
    "docs/courses/berklee-online/OPIAN-300.md": [
        "Q1 — Une main peut soutenir le cycle pendant que l’autre transforme la phrase",
        "Trier les indices avant de nommer le style",
        "Vérifier sur le retour de « Rosa morena ».",
    ],
    "docs/courses/berklee-online/OCOMP-493.md": [
        "Une couleur ne se déduit pas d’un accord — Jobim",
    ],
}
EXPECTED_TICK_STRINGS = [
    "0, 720, 1 440", "2 400, 3 120", "0, 960", "1 920, 2 640, 3 360",
    "70 Maracas", "75 Claves", "huit attaques égales",
    "7 080", "7 680", "ostinato de la main gauche",
]


def record(name: str, ok: bool, detail: str, extra: dict | None = None) -> None:
    row = {"cas": name, "statut": "PASS" if ok else "FAIL", "detail": detail}
    if extra:
        row["extra"] = extra
    RESULTS.append(row)
    print(json.dumps(row, ensure_ascii=False, sort_keys=True), flush=True)


def tick_of(start) -> int:
    return int(Fraction(int(start[0]), int(start[1])) * PPQ)


def clave_cycles(onsets76: list[int], section_index: int,
                 expected_cycle: list[int]) -> tuple[int, int]:
    """Cycles sonnants (mesures 1-2, 3-4) dont les 5 onsets sont a +-1 tick."""
    base = section_index * BARS_PER_SECTION * MEASURE_TICKS
    present = total = 0
    for cycle_start_meas in (1, 3):
        total += 1
        start = base + cycle_start_meas * MEASURE_TICKS
        if all(any(abs(o - (start + t)) <= 1 for o in onsets76) for t in expected_cycle):
            present += 1
    return present, total


def roles_distinct(touches: set[int]) -> bool:
    return len(touches) >= 2


def has_total_silence(onsets_all: list[int], section_index: int) -> bool:
    base = section_index * BARS_PER_SECTION * MEASURE_TICKS
    return not any(base <= o < base + MEASURE_TICKS for o in onsets_all)


def build_realisation(figuration: dict, silences: dict | None):
    intent = build_structured_intent(
        style_frame="binary, cadence finale authentique",
        form="samba_intro_theme_variation_retour",
        instrumentation=["piano", "drums"],
        duration={"target_seconds": 60}, tonality={"tonic": "C", "mode": "major"},
        desired_motifs_traits=["cadence_authentique"], constraints=[],
        acceptance_criteria=["cadence finale authentique relue sans écart"])
    params: dict = {"bars_per_section": BARS_PER_SECTION, "bars_per_chord": 1,
                    "figuration_by_section": figuration}
    if silences:
        params["silences_at_slot"] = silences
    plan = build_composition_plan(intent, None, params)
    return plan, generate_realisation(plan, seed=7)


def main(argv: list[str]) -> int:
    started = time.monotonic()
    base = Path(os.environ["TMPDIR"]) / "r51-samba-patterns"
    shutil.rmtree(base, ignore_errors=True)
    base.mkdir(parents=True, exist_ok=True)
    counter = "--countercase" in argv
    detected: list[str] = []
    try:
        # --- citations sources imposees ---
        problems: list[str] = []
        for rel, headings in EXPECTED_HEADINGS.items():
            text = (REPO / rel).read_text(encoding="utf-8", errors="ignore")
            for h in headings:
                if h not in text:
                    problems.append(f"heading absent {rel} :: {h}")
        omprd = (REPO / "docs/courses/berklee-online/OMPRD-386.md").read_text(encoding="utf-8", errors="ignore")
        opian = (REPO / "docs/courses/berklee-online/OPIAN-300.md").read_text(encoding="utf-8", errors="ignore")
        for s in EXPECTED_TICK_STRINGS:
            if s not in omprd and s not in opian:
                problems.append(f"tick source absent: {s}")
        vocab = json.loads((ANALYSIS / "knowledge/composition_vocabulary.json").read_text(encoding="utf-8"))
        ext = vocab.get("extension_r51") or {}
        promoted_ext = {p.get("slug"): p for p in ext.get("patterns_promus") or []}
        for slug, src in R51_PATTERN_SOURCES.items():
            if slug not in FIGURATION_PATTERNS_PERCUSSION and slug not in FIGURATION_PATTERNS_PIANO:
                problems.append(f"patron hors vocabulaire plan: {slug}")
            if slug not in promoted_ext:
                problems.append(f"patron absent extension_r51: {slug}")
                continue
            if promoted_ext[slug].get("source_path") != src["source_path"] \
                    or promoted_ext[slug].get("heading") != src["heading"]:
                problems.append(f"citation divergente plan/vocabulaire: {slug}")
            _ext_ticks = promoted_ext[slug].get("cycle_ticks_ppq480",
                                                promoted_ext[slug].get("ticks_par_mesure_ppq480"))
            if src.get("cycle_ticks_ppq480") is not None and _ext_ticks != src["cycle_ticks_ppq480"]:
                problems.append(f"ticks divergents plan/vocabulaire: {slug}")
            for touch in (src.get("touches_by_tick") or {}):
                if int(touch) not in GM_PERCUSSION_KEYS.values():
                    problems.append(f"touche hors midi_programs: {slug} {touch}")
        non_promoted_names = {p.get("nom") for p in R51_NON_PROMOTED} | \
            {p.get("nom") for p in ext.get("lignes_non_promues") or []}
        for needed in ("surdo_tamborim_touches_non_nommees_sources_imposees",
                       "teleco_teco_ticks_non_cites", "clave_traditionnelle_authentifiee",
                       "forme_samba_authentique"):
            if needed not in non_promoted_names:
                problems.append(f"ligne non promue absente: {needed}")
        for bad_slug in ("surdo", "tamborim", "teleco_teco"):
            if any(bad_slug in p for p in FIGURATION_PATTERNS_PERCUSSION):
                problems.append(f"patron invente promu: {bad_slug}")
        if gm_program_for("drums") is not None or PERCUSSION_CHANNEL != 9:
            problems.append("canal 9/programme drums divergent de midi_programs")
        record("citations_sources_imposees", not problems,
               "headings exacts + ticks sources presents, accord plan/extension_r51/midi_programs"
               if not problems else f"ecarts: {problems[:6]}")

        # --- realisation reelle ---
        figuration = {
            "S1": {"piano": MONTUNO, "drums": "p7_3_2_gm42_superpose"},
            "S2": {"piano": MONTUNO, "drums": "p7_2_3_gm42_superpose"},
            "S3": {"piano": MONTUNO, "drums": "pr5_maracas_huit"},
            "S4": {"piano": MONTUNO, "drums": "p7_3_2_gm42_superpose"},
        }
        silences = {s: {"piano": [0], "drums": [0]} for s in SECTIONS}
        plan, real = build_realisation(figuration, silences)
        events = list(real.document.payload.get("events") or [])
        keys = [s.get("key") for s in plan.sections]
        form_ok = keys == ["introduction", "theme-a", "variation-b", "retour-a"] \
            and real.status == "proposed" and not real.conflicts
        record("forme_et_realisation", form_ok,
               f"sections={keys} statut={real.status} conflits={list(real.conflicts)[:2]}")

        drum76 = sorted(tick_of(e["start"]) for e in events if e.get("drum_touch") == 76)
        cyc_present = cyc_total = 0
        for sec, expected in CLAVE_BY_SECTION.items():
            p, t = clave_cycles(drum76, SECTIONS.index(sec), expected)
            cyc_present += p
            cyc_total += t
        clave_ok = cyc_total > 0 and cyc_present / cyc_total >= 0.80
        record("clave_cinq_coups_presente", clave_ok,
               f"cycles cinq coups a +-1 tick: {cyc_present}/{cyc_total} sections visees {sorted(CLAVE_BY_SECTION)}")

        # montuno par mesure sonnante (mesures 1..4 de chaque section)
        meas_total = meas_ok = 0
        for si in range(4):
            for meas in range(1, BARS_PER_SECTION):
                lo = (si * BARS_PER_SECTION + meas) * MEASURE_TICKS
                hi = lo + MEASURE_TICKS
                by_voice: dict[str, list[int]] = {}
                for e in events:
                    if e.get("part_id") == "piano_1" and lo <= tick_of(e["start"]) < hi:
                        by_voice.setdefault(str(e.get("voice")), []).append(int(e["pitch"]))
                meas_total += 1
                if (len(set(by_voice.get("tenor") or [])) == 1 and by_voice.get("tenor")
                        and len(set(by_voice.get("bass") or [])) == 1 and by_voice.get("bass")
                        and len(set(by_voice.get("alto") or [])) >= 2
                        and by_voice.get("soprano")):
                    meas_ok += 1
        montuno_ok = meas_total > 0 and meas_ok / meas_total >= 0.75
        record("montuno_lignes_separees", montuno_ok,
               f"mesures piano sonnantes ostinato MG + variation MD: {meas_ok}/{meas_total} "
               "(lignes tenor/bass/alto/soprano separees, decision mains non encodees)")

        touches = {int(e["drum_touch"]) for e in events if e.get("drum_touch") is not None}
        roles_ok = roles_distinct(touches) and {42, 70, 76} <= touches
        record("roles_percussion_distincts", roles_ok,
               f"touches canal 9 par role: {sorted(touches)} (42 charleston P-7, 76 cinq coups, 70 maracas PR-5)")

        all_onsets = sorted(tick_of(e["start"]) for e in events)
        sil_ok = all(has_total_silence(all_onsets, si) for si in range(4))
        record("silences_totaux_par_section", sil_ok,
               "mesure 0 de chaque section visee sans aucun evenement (absence verifiee)")

        # --- relecture MIDI export type 1 ---
        midi_bytes, _exp = real.export_midi()
        mf = mido.MidiFile(file=io.BytesIO(midi_bytes))
        canal9_prog = []
        drums_notes, piano_notes = [], []
        for track in mf.tracks:
            tname = next((m.name for m in track if m.type == "track_name"), "")
            for m in track:
                if m.type == "program_change" and int(m.channel) == PERCUSSION_CHANNEL:
                    canal9_prog.append((tname, int(m.program)))
                if m.type == "note_on" and int(getattr(m, "velocity", 0)) > 0:
                    if tname.startswith("drums"):
                        drums_notes.append((int(m.note), int(m.channel)))
                    if tname.startswith("piano"):
                        piano_notes.append((int(m.note), int(m.channel)))
        midi_ok = mf.type == 1 and not canal9_prog \
            and (drums_notes and {c for _n, c in drums_notes} == {PERCUSSION_CHANNEL}) \
            and {n for n, _c in drums_notes} == touches \
            and PERCUSSION_CHANNEL not in {c for _n, c in piano_notes}
        record("midi_type1_canal9_relu", midi_ok,
               f"type={mf.type} programmes_canal9={canal9_prog} touches_drums_midi={sorted({n for n, _c in drums_notes})} touches_generation={sorted(touches)}")

        if counter:
            # boucle une seule touche : dediee sans ambiguite par le helper
            if not roles_distinct({42}):
                detected.append("boucle_une_touche")
                print("ROUGE (attendu) contre-cas boucle_une_touche : roles distincts faux pour {42}", flush=True)
            # clave inversee : onsets 2-3 mesures contre patron vise 3-2
            inv_onsets = sorted(1920 + t for t in [0, 960, 1920, 2640, 3360])
            p_inv, t_inv = clave_cycles(inv_onsets + [1920 + 3840 + t for t in [0, 960, 1920, 2640, 3360]], 0,
                                        CLAVE_BY_SECTION["S1"])
            if t_inv and p_inv / t_inv < 0.80:
                detected.append("clave_inversee")
                print(f"ROUGE (attendu) contre-cas clave_inversee : {p_inv}/{t_inv} cycles 3-2 trouves dans du 2-3", flush=True)
            # silence absent : onsets partout
            dense = list(range(0, MEASURE_TICKS, 240))
            if not has_total_silence(dense, 0):
                detected.append("silence_absent")
                print("ROUGE (attendu) contre-cas silence_absent : mesure dense detectee non silencieuse", flush=True)
            # patron invente refuse au plan (surdo/tamborim/teleco-teco sans fragment)
            refused = False
            try:
                _p2, _r2 = build_realisation(
                    {"S1": {"piano": MONTUNO, "drums": "surdo_invente_r51"}}, silences)
                _blk = next((s.get("figuration") or {} for s in _p2.sections
                             if s.get("section_id") == "S1"), {})
                _dresolved = ((_blk.get("patterns_by_part") or {}).get("drums") or {})
                _dstat = _dresolved.get("status")
                refused = _dstat != "prouve" or bool(_r2.conflicts) or _r2.status != "proposed" \
                    or _dresolved.get("pattern") != "surdo_invente_r51"
            except Exception:
                refused = True
            if refused:
                detected.append("patron_invente_refuse")
                print("ROUGE (attendu) contre-cas patron_invente_refuse : surdo_invente_r51 refuse nomme au plan/generation", flush=True)
    except Exception as exc:
        import traceback
        record("garde_fou_exception", False, f"{type(exc).__name__}: {exc}\n{traceback.format_exc(limit=3)}")
    finally:
        shutil.rmtree(base, ignore_errors=True)

    wall = round(time.monotonic() - started, 3)
    passed = sum(1 for r in RESULTS if r["statut"] == "PASS")
    ok_main = passed == len(RESULTS) and bool(RESULTS)
    if counter:
        needed = {"boucle_une_touche", "clave_inversee", "silence_absent", "patron_invente_refuse"}
        ok_main = ok_main and needed <= set(detected)
        print(json.dumps({"contre_cas_detectes": detected,
                          "requis": sorted(needed)}, ensure_ascii=False, sort_keys=True), flush=True)
    resume = {"garde_fou": "r51_samba_patterns_guard", "cas_total": len(RESULTS),
              "cas_passes": passed, "statut_global": "PASS" if ok_main else "FAIL",
              "duree_secondes": wall}
    print(json.dumps(resume, ensure_ascii=False, sort_keys=True), flush=True)
    return 0 if ok_main else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
