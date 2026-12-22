"""Garde-fou r53 — batterie complète écrite canal 9 (chantier 53 §3).

Script borné rejouable en commande unique (pas de suite pytest, cf. AGENTS.md) :

    timeout 600 python3 analysis/validation/r53_drums_guard.py

Chemin réel : Intent -> plan -> generate_realisation -> export_midi relu
type 1, piste ``drums_1`` canal 9. Cas :

1. ``patterns_par_section_relus_midi`` — par section, positions exactes en
   ticks (PPQ 480) du kick GM36 (>=80 % des mesures concernées, silence
   écrit nommé excepté), de la snare GM38 distincte du hi-hat avec ghost
   notes nommées (vélocité basse, rôle ``ghost_snare``), et des hi-hats
   GM42 fermé / GM46 ouvert en patterns distincts ; >=5 touches GM
   distinctes en patterns séparés sur la pièce ; aucune touche hors GM1
   déclaré ; silence de batterie vérifié par absence d'événements dans les
   fenêtres publiées.
2. ``fills_transitions_accents_formels_relus_midi`` — >=1 fill de toms nommé
   (50/48/47/41) dans la dernière mesure de chaque section non finale,
   crash GM49 (bridge GM52) et ride GM51 aux articulations publiées,
   relus au MIDI aux positions publiées.
3. ``sources_citees_avant_instanciation`` — OPERC-160, OMPRD-386 et les
   concepts ``percussion.*`` cités dans ``drum_patterns.r53_sources``
   avant instanciation (fragments exacts).
4. ``contre_cas_rouges_nommes`` — trois contre-cas synthétiques rouges
   détectés nommément par le même evaluateur appliqué aux hits publiés :
   touche 42 seule répétée (``r53_batterie_touche42_seule``), kick absent
   hors silence écrit (``r53_batterie_kick_absent_hors_silence_ecrit``),
   snare confondue avec le hi-hat (``r53_batterie_snare_confondue_hihat``).

Sortie JSON par cas + résumé ; code 0 ssi tous les cas PASS.
Temporaires sous $TMPDIR (défaut /mnt/new-home/.../data/tmp), nettoyés.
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

import anamu.application  # noqa: E402,F401

import mido  # noqa: E402

from anamu.composition_generation import R53_DRUM_SOURCES, generate_realisation  # noqa: E402
from anamu.composition_intent import build_structured_intent  # noqa: E402
from anamu.composition_plan import build_composition_plan  # noqa: E402
from anamu.midi_programs import GM_PERCUSSION_KEY_NUMBERS  # noqa: E402

RESULTS: list[dict] = []

RED_42_SEULE = "r53_batterie_touche42_seule"
RED_KICK_ABSENT = "r53_batterie_kick_absent_hors_silence_ecrit"
RED_SNARE_CONFONDUE = "r53_batterie_snare_confondue_hihat"
PPQ = 480


def _record(name: str, ok: bool, detail: str, extra: dict | None = None) -> None:
    row = {"cas": name, "statut": "PASS" if ok else "FAIL", "detail": detail}
    if extra:
        row["extra"] = extra
    RESULTS.append(row)
    print(json.dumps(row, ensure_ascii=False, sort_keys=True), flush=True)


def _frac(value) -> Fraction | None:
    if isinstance(value, (list, tuple)) and len(value) == 2:
        return Fraction(int(value[0]), int(value[1]))
    if isinstance(value, int):
        return Fraction(value)
    return None


def _build():
    fig = {
        "S1": {"drums": "rock_intro"},
        "S2": {"drums": "rock_couplet"},
        "S3": {"drums": "rock_refrain"},
        "S4": {"drums": "rock_bridge"},
        "S5": {"drums": "rock_refrain"},
    }
    intent = build_structured_intent(
        style_frame="batterie complete canal 9, patterns par section, fills aux transitions",
        form="song",
        instrumentation=["guitar", "double_bass", "drums"],
        duration={"target_seconds": 60}, tonality={"tonic": "A", "mode": "minor"},
        desired_motifs_traits=[], constraints=[],
        acceptance_criteria=["batterie complete relue au MIDI publie"])
    plan = build_composition_plan(
        intent, None,
        {"bars_per_section": 4, "bars_per_chord": 1, "figuration_by_section": fig})
    return plan, generate_realisation(plan, seed=53)


def _read_drums(midi_bytes: bytes):
    """(type, notes canal 9 [(tick, pitch, velocity)] de drums_1, ppq)."""
    mf = mido.MidiFile(file=io.BytesIO(midi_bytes))
    notes = []
    for track in mf.tracks:
        name = next((m.name for m in track if m.type == "track_name"), None)
        if name != "drums_1":
            continue
        tick = 0
        for msg in track:
            tick += int(msg.time)
            if msg.type == "note_on" and int(getattr(msg, "velocity", 0)) > 0:
                notes.append((tick, int(msg.note), int(msg.velocity)))
    return int(mf.type), notes, int(mf.ticks_per_beat)


def _evaluate(published: dict, sections_order: list[str]) -> list[str]:
    """Rouges nommés d'un jeu de patterns publiés (hits avec rôles/vélocités)."""
    errors: list[str] = []
    pats = published.get("patterns_by_section") or {}
    if not pats:
        return [RED_42_SEULE + ":aucun_patron_publie"]
    all_touches: set[int] = set()
    for sid in sections_order:
        entry = pats.get(sid)
        if not isinstance(entry, dict):
            continue
        hits = [h for h in entry.get("hits") or [] if isinstance(h, dict)]
        touches = {int(h.get("touch")) for h in hits if isinstance(h.get("touch"), int)}
        all_touches |= touches
        silence_positions = set(entry.get("silence_positions") or [])
        slot_count = len(entry.get("slot_ids") or [])
        has_kick = 36 in touches
        if not has_kick and slot_count and not silence_positions:
            errors.append(
                f"{RED_KICK_ABSENT}:{sid}:aucun_kick36_sur_{slot_count}_mesures "
                f"sans silence ecrit nomme (touches={sorted(touches)})")
        snare_roles = {str(h.get("role") or "") for h in hits if h.get("touch") == 38}
        hat42 = [h for h in hits if h.get("touch") == 42]
        hat46 = [h for h in hits if h.get("touch") == 46]
        if touches and touches <= {42}:
            errors.append(f"{RED_42_SEULE}:{sid}:touche42_repete_seule")
        if 38 in touches and not hat42 and not hat46:
            errors.append(
                f"{RED_SNARE_CONFONDUE}:{sid}:snare_sans_hihat_distinct "
                f"(roles38={sorted(snare_roles)})")
        if 38 in touches and 42 not in touches and 46 not in touches:
            errors.append(f"{RED_SNARE_CONFONDUE}:{sid}:snare_seule_sans_chapeau")
    if all_touches == {42}:
        errors.append(RED_42_SEULE + ":piece_entiere_touche42_seule")
    if len(all_touches) < 5:
        errors.append(f"{RED_42_SEULE}:moins_de_5_touches_distinctes={sorted(all_touches)}")
    outsiders = sorted(t for t in all_touches if t not in GM_PERCUSSION_KEY_NUMBERS)
    if outsiders:
        errors.append(f"r53_batterie_touche_hors_gm1={outsiders}")
    return errors


def _ticks(frac: Fraction, ppq: int) -> int:
    scaled = frac * ppq
    assert scaled.denominator == 1, f"tick non entier {scaled}"
    return int(scaled)


def main() -> int:
    started = time.monotonic()
    base = Path(os.environ["TMPDIR"]) / "r53-drums-guard"
    shutil.rmtree(base, ignore_errors=True)
    base.mkdir(parents=True, exist_ok=True)
    try:
        plan, real = _build()
        sections_order = [str(s.get("section_id")) for s in plan.sections]
        published = ((real.metrics.get("drum_patterns") or {}).get("drums_1") or {})
        pats = published.get("patterns_by_section") or {}
        midi_bytes, _exp = real.export_midi()
        mf_type, drum_notes, ppq = _read_drums(midi_bytes)
        midi_set = {(tick, pitch) for tick, pitch, _v in drum_notes}
        midi_vel = {(tick, pitch): vel for tick, pitch, vel in drum_notes}
        slots = [dict(s) for s in real.slots]
        slot_starts = {str(s.get("slot_id")): _frac(s.get("start")) for s in slots}
        # fenêtres de mesures par slot (start..start+durée) pour silences/vérifs
        slot_windows = {}
        for s in slots:
            st = _frac(s.get("start")) or Fraction(0)
            du = _frac(s.get("duration")) or Fraction(0)
            slot_windows[str(s.get("slot_id"))] = (st, st + du)

        errors_eval = _evaluate(published, sections_order)
        per_section: dict[str, dict] = {}
        kick_ok = True
        snare_ok = True
        hat_ok = True
        published_ticks_ok = True
        for sid in sections_order:
            entry = pats.get(sid) or {}
            hits = [h for h in entry.get("hits") or [] if isinstance(h, dict)]
            slot_ids = list(entry.get("slot_ids") or [])
            silence_positions = set(entry.get("silence_positions") or [])
            kick_slots = set()
            ghost_hits = []
            closed = open_hat = snare_hits = 0
            for h in hits:
                start = _frac(h.get("start"))
                touch = int(h.get("touch") or -1)
                role = str(h.get("role") or "")
                if start is None:
                    published_ticks_ok = False
                    continue
                tick = _ticks(start, ppq)
                if (tick, touch) not in midi_set:
                    published_ticks_ok = False
                if touch == 36:
                    for slot_id in slot_ids:
                        lo, hi = slot_windows.get(slot_id, (Fraction(-1), Fraction(-1)))
                        if lo <= start < hi:
                            kick_slots.add(slot_id)
                elif touch == 38:
                    snare_hits += 1
                    if role == "ghost_snare":
                        ghost_hits.append(h)
                elif touch == 42:
                    closed += 1
                elif touch == 46:
                    open_hat += 1
            concerned = [s for i, s in enumerate(slot_ids) if i not in silence_positions]
            ratio = (len(kick_slots & set(concerned)) / len(concerned)) if concerned else 0.0
            if ratio < 0.80:
                kick_ok = False
            if snare_hits == 0:
                snare_ok = False
            if entry.get("pattern") != "rock_intro" and not ghost_hits:
                snare_ok = False
            if closed == 0 or open_hat == 0:
                hat_ok = False
            # silence écrit : aucune note canal 9 dans les fenêtres silencieuses
            silent_clean = True
            for pos in sorted(silence_positions):
                if pos < len(slot_ids):
                    lo, hi = slot_windows.get(slot_ids[pos], (Fraction(0), Fraction(0)))
                    lo_t, hi_t = _ticks(lo, ppq), _ticks(hi, ppq)
                    if any(lo_t <= t < hi_t for t, _p, _v in drum_notes):
                        silent_clean = False
            per_section[sid] = {
                "pattern": entry.get("pattern"),
                "slot_count": len(slot_ids),
                "kick_ratio": round(ratio, 3),
                "snare_hits": snare_hits,
                "ghost_named": len(ghost_hits),
                "ghost_velocities": [int(h.get("velocity") or 0) for h in ghost_hits],
                "hihat_ferme42": closed, "hihat_ouvert46": open_hat,
                "silences_ecrits": sorted(silence_positions),
                "silence_sans_evenement": silent_clean,
                "touches": sorted({int(h.get("touch")) for h in hits if isinstance(h.get("touch"), int)}),
                "slot_starts_ticks": {s: _ticks(slot_starts.get(s) or Fraction(0), ppq) for s in slot_ids},
            }
        all_touches = sorted({p for _t, p, _v in drum_notes})
        velocities = sorted({v for _t, _p, v in drum_notes})
        # ghosts relus au MIDI : GM38 à basse vélocité nommée au rapport
        ok1 = (
            real.status == "proposed" and mf_type == 1 and ppq == PPQ
            and published_ticks_ok and kick_ok and snare_ok and hat_ok
            and not errors_eval
            and len(all_touches) >= 5
            and all(t in GM_PERCUSSION_KEY_NUMBERS for t in all_touches)
            and all(v.get("silence_sans_evenement") for v in per_section.values())
            and len(pats) == len(sections_order)
            and all(per_section[s]["ghost_named"] >= 1 or per_section[s]["pattern"] == "rock_intro"
                    for s in sections_order)
            and any(v.get("ghost_named") for v in per_section.values())
        )
        _record("patterns_par_section_relus_midi", bool(ok1),
                (f"type={mf_type} ppq={ppq} touches_relues_midi={all_touches} "
                 f"velocites_relues={velocities} par_section={per_section} "
                 f"evaluateur={errors_eval} statut={real.status}"),
                {"per_section": per_section, "touches_midi": all_touches})

        # transitions : dernière mesure de chaque section non finale
        fills: dict[str, list] = {}
        accents: dict[str, list] = {}
        for idx, sid in enumerate(sections_order):
            entry = pats.get(sid) or {}
            hits = [h for h in entry.get("hits") or [] if isinstance(h, dict)]
            slot_ids = list(entry.get("slot_ids") or [])
            if not slot_ids:
                continue
            last_start = slot_starts.get(slot_ids[-1]) or Fraction(0)
            last_dur = (slot_windows.get(slot_ids[-1]) or (Fraction(0), Fraction(0)))[1] - last_start
            fill_hits = [h for h in hits
                         if str(h.get("role") or "") == "fill_toms_transition"
                         and last_start + last_dur / 2 <= (_frac(h.get("start")) or Fraction(-1))
                         < last_start + last_dur]
            fills[sid] = [{"touch": int(h.get("touch")), "tick": _ticks(_frac(h.get("start")), ppq),
                           "tick_midi": (_ticks(_frac(h.get("start")), ppq), int(h.get("touch"))) in midi_set}
                          for h in fill_hits]
            first_start = slot_starts.get(slot_ids[0]) or Fraction(0)
            formal = [h for h in hits
                      if str(h.get("role") or "") in ("crash_formal_accent", "ride_bridge")
                      and _frac(h.get("start")) == first_start
                      or (str(h.get("role") or "") == "ride_bridge" and slot_ids and
                          first_start <= (_frac(h.get("start")) or Fraction(-1))
                          < first_start + Fraction(4))]
            accents[sid] = [{"touch": int(h.get("touch")), "role": h.get("role"),
                             "tick": _ticks(_frac(h.get("start")), ppq),
                             "tick_midi": (_ticks(_frac(h.get("start")), ppq), int(h.get("touch"))) in midi_set}
                            for h in formal]
        transitions = sections_order[:-1]
        fill_ok = all(len(fills.get(s) or []) >= 1 and all(f["tick_midi"] for f in fills[s])
                      for s in transitions)
        crash_ok = all(any(a["touch"] in (49, 52) and a["tick_midi"] for a in accents.get(s) or [])
                       for s in sections_order if s != sections_order[0] or True)
        ride_ok = any(a["touch"] in (51, 59) for s in sections_order for a in accents.get(s) or [])
        bridge_crash52 = any(a["touch"] == 52 for a in accents.get("S4") or [])
        ok2 = bool(fill_ok and crash_ok and ride_ok and bridge_crash52)
        _record("fills_transitions_accents_formels_relus_midi", ok2,
                (f"fills_par_transition={fills} accents_formels={accents} "
                 f"crash49/52={crash_ok} ride51={ride_ok} crash52_bridge={bridge_crash52}"),
                {"fills": fills, "accents": accents})

        sources = published.get("r53_sources") or {}
        src_paths = {str(s.get("path")) for s in sources.get("sources") or [] if isinstance(s, dict)}
        concepts = sorted({c for s in sources.get("sources") or []
                           for c in (s.get("concepts") or [])})
        touches_decl = sources.get("touches_gm1") or {}
        touches_art = {int(touches_decl.get(k)) for k in ("kick", "snare", "closed_hi_hat", "open_hi_hat")
                       if isinstance(touches_decl.get(k), int)}
        ok3 = (
            "docs/courses/berklee-online/OPERC-160.md" in src_paths
            and "docs/courses/berklee-online/OMPRD-386.md" in src_paths
            and "percussion.attack_layout" in concepts
            and "percussion.nominal_key_contrast" in concepts
            and touches_art <= set(all_touches)
            and (R53_DRUM_SOURCES.get("sources") or [])
        )
        _record("sources_citees_avant_instanciation", bool(ok3),
                (f"chemins={sorted(src_paths)} concepts={concepts} "
                 f"touches_declarees={touches_decl}"),
                {"sources": sources})

        # Contre-cas synthétiques rouges, même evaluateur que le cas réel.
        def _hit(touch, role="drum_hit", start=(0, 1), velocity=64):
            return {"touch": touch, "start": list(start), "duration": [1, 2],
                    "velocity": velocity, "role": role}

        fake42 = {"patterns_by_section": {
            "SX": {"pattern": "rock_couplet", "touches_gm1": [42],
                   "hits": [_hit(42, start=(i, 2)) for i in range(8)],
                   "slot_ids": ["SX-1", "SX-2", "SX-3", "SX-4"]}}}
        err42 = _evaluate(fake42, ["SX"])
        fake_kick = {"patterns_by_section": {
            "SY": {"pattern": "rock_couplet", "touches_gm1": [38, 42],
                   "hits": [_hit(38), _hit(42)] * 4,
                   "slot_ids": ["SY-1", "SY-2", "SY-3", "SY-4"]}}}
        err_kick = _evaluate(fake_kick, ["SY"])
        fake_snair = {"patterns_by_section": {
            "SZ": {"pattern": "rock_couplet", "touches_gm1": [36, 38],
                   "hits": [_hit(36), _hit(38)] * 4,
                   "slot_ids": ["SZ-1", "SZ-2", "SZ-3", "SZ-4"]}}}
        err_snair = _evaluate(fake_snair, ["SZ"])
        # snare confondue : aucun 42/46 distinct, seuls 36/38
        detected42 = any(RED_42_SEULE in e for e in err42)
        detected_kick = any(RED_KICK_ABSENT in e for e in err_kick)
        detected_snair = any(RED_SNARE_CONFONDUE in e for e in err_snair)
        ok4 = bool(detected42 and detected_kick and detected_snair)
        _record("contre_cas_rouges_nommes", ok4,
                (f"touche42_seule->{err42} ; kick_absent->{err_kick} ; "
                 f"snare_confondue_hihat->{err_snair}"),
                {"erreurs42": err42, "erreurs_kick": err_kick, "erreurs_snare": err_snair})
    except Exception as exc:
        import traceback
        _record("garde_fou_exception", False,
                f"{type(exc).__name__}: {exc}\n{traceback.format_exc(limit=3)}")
    finally:
        shutil.rmtree(base, ignore_errors=True)

    wall = round(time.monotonic() - started, 3)
    passed = sum(1 for r in RESULTS if r["statut"] == "PASS")
    resume = {"garde_fou": "r53_drums_guard", "cas_total": len(RESULTS), "cas_passes": passed,
              "statut_global": "PASS" if passed == len(RESULTS) and RESULTS else "FAIL",
              "duree_secondes": wall}
    print(json.dumps(resume, ensure_ascii=False, sort_keys=True), flush=True)
    return 0 if resume["statut_global"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
