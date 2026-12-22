"""Garde-fou r53 — voix lead chantable, deux guitares distinctes, rôles alternés.

Commande unique bornée :

    timeout 600 python3 analysis/validation/r53_roles_guard.py

Chemin réel : Intent -> plan -> generate_realisation -> MIDI relu en ticks
(type 1, PPQ 480). Cas :

1. ``sources_citees`` — fragments exacts voix/guitare (CM-355 tessiture/
   respiration et alignement syllabe, CM-225 voicings/arpèges/interaction,
   MHIS-322) et concepts (vocal.text_alignment,
   voice.writing_tessitura_and_breath, guitar.idiomatic_voicings,
   orchestration.reciprocal_exchange) présents au fichier cité.
2. ``trois_lignes_distinctes_relu_midi`` — voix (programme GM 52), guitare
   rythmique (GM 24, canal propre) et guitare lead/texture (GM 24, autre
   canal) : hauteurs relues au MIDI == lignes publiées par mesure ;
   recouvrement des deux guitares < 80 % des mesures, publié et relu ;
   run-report (metrics ``voix_guitares_roles_r53``) concordant au plan.
3. ``tessiture_texte_respirations_non_satb`` — tessiture voix relue dans
   le registre écrit, syllabes alignées 1-1 avec les notes sonnantes,
   fenêtres de respiration sans événement voix au MIDI ; voix distincte
   d'une soprano SATB (registre écrit ≠ [60,79], silences de phrase,
   contour publié).
4. ``alternance_tacet_solo_relu_midi`` — porteur publié par section ;
   tacet des parties en silence relu par zéro événement dans leurs
   fenêtres de section ; solo écrit guitare lead >= 4 mesures avec les
   autres parties mélodiques en silence vérifié et transformations citées.
5. ``contre_cas_rouges_nommes`` — soprano SATB renommée voix, texte
   désaligné, tacet non silencieux, recouvrement excessif, solo absent :
   détectés nommément par ``lead_role_line_errors``.

Sorties temporaires sous $TMPDIR, nettoyées ; code 0 ssi tous les cas PASS.
La voix est une ligne chantable guide GM : la synthèse vocale chantée
réelle reste une limite nommée (bloc ``limites``), jamais livrée ici.
"""
from __future__ import annotations

import copy
import io
import json
import os
import shutil
import sys
import time
from fractions import Fraction
from pathlib import Path
from typing import Mapping

REPO = Path(__file__).resolve().parents[2]
ANALYSIS = REPO / "analysis"
if str(ANALYSIS) not in sys.path:
    sys.path.insert(0, str(ANALYSIS))
os.environ.setdefault(
    "TMPDIR", "/mnt/new-home/leon-linux/home/leon/projects/devagent/data/tmp")

import mido  # noqa: E402

from anamu.composition_generation import generate_realisation  # noqa: E402
from anamu.composition_intent import build_structured_intent  # noqa: E402
from anamu.composition_plan import (  # noqa: E402
    LEAD_ROLES_CONCEPTS,
    LEAD_ROLES_SOURCES,
    build_composition_plan,
    lead_role_line_errors,
)

PPQ = 480
RESULTS: list[dict] = []


def _syllables(n: int, prefix: str) -> list[str]:
    return [f"{prefix}{i}" for i in range(n)]


PARAMS = {
    "bars_per_section": 4,
    "bars_per_chord": 1,
    "lead_roles_by_section": {
        "S1": {"porte": "voix", "voix": {"etat": "lead", "syllabes": _syllables(24, "a")},
               "guitare_rythmique": {"etat": "accompagnement"},
               "guitare_lead": {"etat": "tacet"}},
        "S2": {"porte": "voix", "voix": {"etat": "lead", "syllabes": _syllables(24, "b")},
               "guitare_rythmique": {"etat": "accompagnement"},
               "guitare_lead": {"etat": "texture"}},
        "S3": {"porte": "guitare_solo", "voix": {"etat": "tacet"},
               "guitare_rythmique": {"etat": "tacet"},
               "guitare_lead": {"etat": "lead"},
               "solo": {"partie": "guitare_lead", "mode": "silence_autres"}},
        "S4": {"porte": "riff_guitare_rythmique",
               "voix": {"etat": "accompagnement", "syllabes": _syllables(16, "d")},
               "guitare_rythmique": {"etat": "riff"},
               "guitare_lead": {"etat": "tacet"}},
        "S5": {"porte": "voix", "voix": {"etat": "lead", "syllabes": _syllables(24, "e")},
               "guitare_rythmique": {"etat": "accompagnement"},
               "guitare_lead": {"etat": "texture"}},
    },
}
EXPECTED_PORTES = {"S1": "voix", "S2": "voix", "S3": "guitare_solo",
                   "S4": "riff_guitare_rythmique", "S5": "voix"}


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


def _ticks(frac: Fraction, ppq: int = PPQ) -> int:
    scaled = frac * ppq
    assert scaled.denominator == 1, f"tick non entier {scaled}"
    return int(scaled)


def check_sources() -> list[str]:
    errors: list[str] = []
    required = {"vocal.text_alignment", "voice.writing_tessitura_and_breath",
                "guitar.idiomatic_voicings", "orchestration.reciprocal_exchange"}
    if not required <= set(LEAD_ROLES_CONCEPTS):
        errors.append(f"SOURCES_CONCEPTS_MANQUANTS: {sorted(required - set(LEAD_ROLES_CONCEPTS))}")
    cache: dict[str, str] = {}
    for src in LEAD_ROLES_SOURCES:
        path = REPO / src["path"]
        if not path.is_file():
            errors.append(f"SOURCE_ABSENTE: {src['path']}")
            continue
        if src["path"] not in cache:
            cache[src["path"]] = " ".join(
                path.read_text(encoding="utf-8", errors="ignore").split())
        if " ".join(src["heading"].split()) not in cache[src["path"]]:
            errors.append(f"SOURCE_HEADING_INTROUVABLE: {src['path']} « {src['heading'][:60]} »")
    return errors


def _build():
    intent = build_structured_intent(
        style_frame="rock alternatif, voix lead chantable, deux guitares à rôles alternés",
        form="song",
        instrumentation=["voice_soprano", "double_bass", "guitar", "guitar", "drums"],
        duration={"target_seconds": 60},
        tonality={"tonic": "E", "mode": "minor"},
        desired_motifs_traits=[], constraints=[],
        acceptance_criteria=["voix chantable et guitares distinctes relues au MIDI"])
    plan = build_composition_plan(intent, None, dict(PARAMS))
    return plan


def _track_notes(midi_bytes: bytes) -> dict[str, dict]:
    """{track_name: {programmes, canaux, notes[(tick,pitch,vel)]}} relus au MIDI."""
    mf = mido.MidiFile(file=io.BytesIO(midi_bytes))
    out: dict[str, dict] = {}
    for track in mf.tracks:
        name = next((m.name for m in track if m.type == "track_name"), "sans_nom")
        tick = 0
        notes: list[tuple[int, int, int]] = []
        progs: list[int] = []
        chans: set[int] = set()
        for msg in track:
            tick += int(msg.time)
            if msg.type == "program_change":
                progs.append(int(msg.program))
                chans.add(int(msg.channel))
            if msg.type == "note_on" and int(getattr(msg, "velocity", 0)) > 0:
                notes.append((tick, int(msg.note), int(msg.velocity)))
                chans.add(int(msg.channel))
        out[str(name)] = {"programmes": progs, "canaux": sorted(chans), "notes": notes,
                          "type": int(mf.type), "ppq": int(mf.ticks_per_beat)}
    return out


def _per_measure(notes: list[tuple[int, int, int]], windows: list[tuple[int, int]],
                 origin_tick: int) -> list[tuple[tuple[int, int], ...]]:
    """Séquences (offset_en_ticks_dans_mesure, hauteur) par mesure, triées."""
    seqs: list[tuple[tuple[int, int], ...]] = []
    for lo, hi in windows:
        seq = tuple(sorted((t - lo, p) for t, p, _v in notes if lo <= t < hi))
        seqs.append(seq)
    return seqs


def _countercases(block: dict) -> dict[str, list[str]]:
    satb = copy.deepcopy(block)
    for m in satb["voix"]["mesures"]:
        if m.get("etat") != "tacet":
            m["silence_phrase"] = None
            m["pitches"] = [60 + (i % 8) for i in range(len(m.get("pitches") or []))]
            m["registre"] = [60, 79]
    desaligne = copy.deepcopy(block)
    des = next(m for m in desaligne["voix"]["mesures"] if m.get("etat") == "lead")
    des["syllabes"] = des["syllabes"][:-1]
    tacet = copy.deepcopy(block)
    tac = next(m for m in tacet["voix"]["mesures"] if m.get("etat") == "tacet")
    tac["pitches"] = [65]
    rec = copy.deepcopy(block)
    for m in rec["guitare_rythmique"]["mesures"]:
        m["attacks"] = []
    for m in rec["guitare_lead"]["mesures"]:
        m["notes"] = []
    sans_solo = copy.deepcopy(block)
    sans_solo["solo_ecrit"] = None
    return {
        "satb_renommee_voix": lead_role_line_errors(satb),
        "texte_desaligne": lead_role_line_errors(desaligne),
        "tacet_non_silencieux": lead_role_line_errors(tacet),
        "recouvrement_excessif": lead_role_line_errors(rec),
        "solo_absent": lead_role_line_errors(sans_solo),
    }


def main() -> int:
    started = time.monotonic()
    base = Path(os.environ["TMPDIR"]) / "r53-roles-guard"
    shutil.rmtree(base, ignore_errors=True)
    base.mkdir(parents=True, exist_ok=True)
    try:
        plan = _build()
        block = dict(plan.harmonic_trajectory.get("voix_guitares_roles") or {})
        src_errors = check_sources()
        block_src_ok = (set(block.get("concepts") or []) >= set(LEAD_ROLES_CONCEPTS)
                        and block.get("sources") == [dict(s) for s in LEAD_ROLES_SOURCES])
        _record("sources_citees", plan.executable and not src_errors and block_src_ok,
                (f"erreurs_sources={src_errors} bloc_sources_concordant={block_src_ok} "
                 f"concepts={block.get('concepts')} fragments={len(LEAD_ROLES_SOURCES)} "
                 f"plan={plan.status} conflits={[c.get('kind') for c in plan.conflicts]}"),
                {"sources": [dict(s) for s in LEAD_ROLES_SOURCES]})

        real = generate_realisation(plan, seed=3)
        gov = dict(real.metrics.get("voix_guitares_roles_r53") or {})
        run_plan = dict(gov.get("plan") or {})
        midi_bytes, _exp = real.export_midi()
        (base / "r53-voix-guitares-roles.mid").write_bytes(midi_bytes)
        tracks = _track_notes(midi_bytes)

        slots = [dict(s) for s in real.slots]
        windows: list[tuple[int, int]] = []
        for s in slots:
            st = _frac(s.get("start")) or Fraction(0)
            du = _frac(s.get("duration")) or Fraction(4)
            windows.append((_ticks(st), _ticks(st + du)))
        section_of_slot = [str(s.get("section_id")) for s in slots]
        sec_windows: dict[str, tuple[int, int]] = {}
        for sid, w, s in zip(section_of_slot, windows, slots):
            lo = (sec_windows.get(sid) or (w[0], w[1]))[0]
            sec_windows[sid] = (min(lo, w[0]), max(w[1], (sec_windows.get(sid) or (0, w[1]))[1]))

        def _plan_pitches(partie: str, measures: list[dict]) -> list[list[int]]:
            out: list[list[int]] = []
            for m in measures:
                if partie == "voix":
                    out.append([int(p) for p in (m.get("pitches") or [])])
                elif partie == "guitare_rythmique":
                    out.append([int(p) for a in (m.get("attacks") or []) for p in (a.get("pitches") or [])])
                else:
                    out.append([int(n.get("pitch") or 0) for n in (m.get("notes") or [])])
            return out

        voice_measures = list(((block.get("voix") or {}).get("mesures") or []))
        g1_measures = list(((block.get("guitare_rythmique") or {}).get("mesures") or []))
        g2_measures = list(((block.get("guitare_lead") or {}).get("mesures") or []))
        parties = dict(gov.get("parties") or {})
        track_of = {"voix": str(parties.get("voix") or "voice_soprano_1"),
                    "guitare_rythmique": str(parties.get("guitare_rythmique") or "guitar_1"),
                    "guitare_lead": str(parties.get("guitare_lead") or "guitar_2")}
        measures_src = {"voix": voice_measures, "guitare_rythmique": g1_measures,
                        "guitare_lead": g2_measures}
        midi_ok_all = True
        midi_detail: dict[str, Any] = {}
        seqs_midi: dict[str, list[tuple]] = {}
        for partie, tname in track_of.items():
            tr = tracks.get(tname) or {"notes": [], "programmes": [], "canaux": []}
            seqs = _per_measure(list(tr["notes"]), windows, 0)
            seqs_midi[partie] = seqs
            midi_measures = [[p for _off, p in seq] for seq in seqs]
            plan_measures = _plan_pitches(partie, measures_src[partie])
            # les accords guitare frappent toutes leurs hauteurs au même tick :
            # la séquence MIDI triée (tick, hauteur) doit égaler la publication
            ok = midi_measures == plan_measures
            midi_ok_all = midi_ok_all and ok
            midi_detail[partie] = {"track": tname, "programmes": tr["programmes"],
                                   "canaux": tr["canaux"], "notes": len(tr["notes"]),
                                   "mesures_concordantes": sum(1 for a, b in zip(midi_measures, plan_measures) if a == b)}
        g1_seqs, g2_seqs = seqs_midi.get("guitare_rythmique", []), seqs_midi.get("guitare_lead", [])
        identical_midi = sum(1 for a, b in zip(g1_seqs, g2_seqs) if a == b)
        total_m = min(len(g1_seqs), len(g2_seqs)) or 1
        ratio_midi = identical_midi / total_m
        rec_pub = block.get("recouvrement_guitares") or {}
        runreport_ok = (run_plan == block and gov.get("concordant_plan") is True)
        progs_ok = (tracks.get(track_of["voix"], {}).get("programmes") == [52]
                    and tracks.get(track_of["guitare_rythmique"], {}).get("programmes") == [24]
                    and tracks.get(track_of["guitare_lead"], {}).get("programmes") == [24]
                    and tracks.get(track_of["guitare_rythmique"], {}).get("canaux")
                    != tracks.get(track_of["guitare_lead"], {}).get("canaux"))
        distinct_ok = not (seqs_midi.get("voix") == seqs_midi.get("guitare_rythmique")
                           or seqs_midi.get("voix") == seqs_midi.get("guitare_lead"))
        _record("trois_lignes_distinctes_relu_midi",
                bool(plan.executable and real.status == "proposed" and midi_ok_all
                     and progs_ok and distinct_ok and runreport_ok
                     and ratio_midi < 0.80 and not lead_role_line_errors(block)),
                (f"parties={parties} detail_midi={midi_detail} concordance_totale={midi_ok_all} "
                 f"programmes_canaux_ok={progs_ok} lignes_distinctes={distinct_ok} "
                 f"recouvrement_midi={identical_midi}/{total_m}={ratio_midi:.2f} "
                 f"recouvrement_publie={rec_pub} runreport={runreport_ok} "
                 f"statut={real.status} conflits={[c.get('kind') for c in real.conflicts]}"),
                {"parties": parties, "recouvrement_midi_ratio": ratio_midi})

        # tessiture / texte / respirations relus au MIDI
        voice_notes = list((tracks.get(track_of["voix"]) or {}).get("notes") or [])
        voice_seqs = seqs_midi.get("voix", [])
        tess_ok = True
        texte_ok = True
        breath_ok = True
        all_voice_pitches: list[int] = []
        breath_count = 0
        for idx, m in enumerate(voice_measures):
            pitches_midi = [p for _off, p in voice_seqs[idx]] if idx < len(voice_seqs) else []
            all_voice_pitches.extend(pitches_midi)
            reg = m.get("registre") or [57, 76]
            if m.get("etat") == "tacet":
                continue
            if any(p < int(reg[0]) or p > int(reg[1]) for p in pitches_midi):
                tess_ok = False
            syl = list(m.get("syllabes") or [])
            if len(syl) != len(pitches_midi) or any(not str(s).strip() for s in syl):
                texte_ok = False
            sp = m.get("silence_phrase") or {}
            st_frac = _frac(sp.get("start_fraction"))
            if st_frac is None:
                breath_ok = False
                continue
            breath_count += 1
            lo_tick = windows[idx][0] + _ticks(st_frac * Fraction(4))
            hi_tick = windows[idx][1]
            if any(lo_tick <= t < hi_tick for t, _p, _v in voice_notes):
                breath_ok = False
        vmin = min(all_voice_pitches) if all_voice_pitches else None
        vmax = max(all_voice_pitches) if all_voice_pitches else None
        reg_def = list(block.get("registre_voix_defaut") or [])
        non_satb_ok = (reg_def != [60, 79] and vmin is not None and vmax is not None
                       and (vmin, vmax) != (60, 79) and breath_count >= 1)
        _record("tessiture_texte_respirations_non_satb",
                bool(tess_ok and texte_ok and breath_ok and non_satb_ok),
                (f"registre_ecrit_defaut={reg_def} voix_relue_min={vmin} max={vmax} "
                 f"tessiture_ok={tess_ok} texte_aligne_1_1={texte_ok} "
                 f"respirations_sans_evenement={breath_ok} respirations={breath_count} "
                 f"non_satb={non_satb_ok} (soprano SATB = [60,79] sans respiration ecrite)"),
                {"registre_ecrit": reg_def, "min": vmin, "max": vmax,
                 "respirations": breath_count})

        # alternance par section, tacet relu, solo écrit
        roles_pub = block.get("roles_par_section") or {}
        portes_pub = {sid: (v.get("porte") if isinstance(v, Mapping) else None)
                      for sid, v in roles_pub.items()}
        sections_order = [str(s.get("section_id")) for s in plan.sections]

        def _notes_in(track: str, sid: str) -> int:
            lo, hi = sec_windows.get(sid, (0, 0))
            return sum(1 for t, _p, _v in (tracks.get(track) or {}).get("notes", [])
                       if lo <= t < hi)
        etat_by_section_partie: dict[tuple[str, str], str] = {}
        for partie, tname in track_of.items():
            for m in measures_src[partie]:
                etat_by_section_partie[(str(m.get("section_id")), partie)] = str(m.get("etat"))
        tacet_ok = True
        tacet_detail: dict[str, Any] = {}
        for sid in sections_order:
            for partie, tname in track_of.items():
                if etat_by_section_partie.get((sid, partie)) == "tacet":
                    n = _notes_in(tname, sid)
                    tacet_detail[f"{sid}.{partie}"] = n
                    if n != 0:
                        tacet_ok = False
        solo = block.get("solo_ecrit") or {}
        solo_sid = str(solo.get("section_id") or "S3")
        solo_part = str(solo.get("partie") or "guitare_lead")
        solo_notes = _notes_in(track_of.get(solo_part, ""), solo_sid)
        solo_other_zero = all(
            _notes_in(track_of[p], solo_sid) == 0
            for p in track_of if p != solo_part) if solo.get("mode") == "silence_autres" else True
        solo_transformations = list(solo.get("transformations") or [])
        solo_ok = (int(solo.get("mesures") or 0) >= 4 and solo_notes > 0
                   and solo_other_zero and len(solo_transformations) >= 4
                   and all(solo_transformations))
        carrier_ok = all(portes_pub.get(sid) == EXPECTED_PORTES.get(sid)
                         for sid in sections_order)
        _record("alternance_tacet_solo_relu_midi",
                bool(carrier_ok and tacet_ok and solo_ok),
                (f"portes_publies={portes_pub} porteurs_attendus={EXPECTED_PORTES} "
                 f"tacet_zero_relu_detail={tacet_detail} tacet_ok={tacet_ok} "
                 f"solo={solo} solo_notes_midi={solo_notes} "
                 f"solo_autres_en_silence={solo_other_zero}"),
                {"solo": solo, "tacet_detail": tacet_detail})

        cc = _countercases(block)
        required = {
            "satb_renommee_voix": "VOIX_SATB_RENAMMEE",
            "texte_desaligne": "VOIX_TEXTE_DESALIGNE",
            "tacet_non_silencieux": "TACET_NON_SILENCIEUX",
            "recouvrement_excessif": "GUITARES_RECOUVREMENT_EXCESSIF",
            "solo_absent": "SOLO_ECRIT_ABSENT",
        }
        cc_ok = all(any(required[k] in e for e in errs) for k, errs in cc.items())
        _record("contre_cas_rouges_nommes", bool(cc_ok),
                f"contre_cas={ {k: v[:2] for k, v in cc.items()} }",
                {"contre_cas": cc})
    except Exception as exc:
        import traceback
        _record("garde_fou_exception", False,
                f"{type(exc).__name__}: {exc}\n{traceback.format_exc(limit=3)}")
    finally:
        shutil.rmtree(base, ignore_errors=True)

    wall = round(time.monotonic() - started, 3)
    passed = sum(1 for r in RESULTS if r["statut"] == "PASS")
    resume = {"garde_fou": "r53_roles_guard", "cas_total": len(RESULTS),
              "cas_passes": passed,
              "statut_global": "PASS" if passed == len(RESULTS) and RESULTS else "FAIL",
              "duree_secondes": wall}
    print(json.dumps(resume, ensure_ascii=False, sort_keys=True), flush=True)
    return 0 if resume["statut_global"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
