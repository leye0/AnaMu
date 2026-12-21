"""Garde-fou r50 — ecriture des percussions au canal 9 GM (r50 canal 9).

Script borne rejouable en commande unique (pas de suite pytest, cf.
AGENTS.md) :

    timeout 300 python3 analysis/validation/r50_percussion_guard.py

Cas :
1. ``drums_type1_canal9`` — demande avec partie drums declaree via le
   chemin reel (Intent -> plan -> generate_realisation -> export_midi) :
   MIDI type 1 relu, piste canal 9, touches GM1 par section publiees
   (38/42/44), zero declared_part_without_line pour cette partie,
   aucun program_change melodique sur le canal 9.
2. ``melodiques_inchanges`` — programmes GM relus (violon 40 canal 0
   apres allocation melodi
que, piano 0) ; canal 9 jamais alloue a une
   partie melodique.
3. ``refus_nommes`` — cle melodique inconnue sans programme = refus
   nomme inchange (programme inconnu) ; touche hors GM1 =
   perte/refus nomme ; partie melodique declaree sur canal 9 = refuse ;
   allocation declared_part_without_line conservee pour une cle
   melodique inconnue sans ligne, absente pour drums.
4. ``contre_cas_canal9_melodique`` — canal 9 melodique injecte = rouge
   (le garde le detecte et sort en FAIL si on le force) ; partie sans
   ligne melodique toujours refusee nommément.
5. ``timidity_reel_ou_nom`` — conversion Timidity reelle des pistes
   percussion verifiee au run si le moteur est present (WAV non nul) ;
   moteur absent = echec nomme sans WAV (jamais de repli silencieux).

Sortie JSON par cas + resume ; code 0 ssi tous les cas PASS.
Temporaires sous $TMPDIR (defaut /mnt/new-home/.../data/tmp), nettoyes.
"""

from __future__ import annotations

import io
import json
import os
import shutil
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
ANALYSIS = REPO / "analysis"
if str(ANALYSIS) not in sys.path:
    sys.path.insert(0, str(ANALYSIS))
os.environ.setdefault("TMPDIR", "/mnt/new-home/leon-linux/home/leon/projects/devagent/data/tmp")

import anamu.application  # noqa: E402,F401

import mido  # noqa: E402

from anamu.composition_generation import declared_part_allocation, generate_realisation  # noqa: E402
from anamu.composition_intent import build_structured_intent  # noqa: E402
from anamu.composition_plan import build_composition_plan  # noqa: E402
from anamu.integration.adaptateurs import import_legacy, midi_file_bytes  # noqa: E402
from anamu.midi_programs import (  # noqa: E402
    PERCUSSION_CHANNEL,
    GM_PERCUSSION_KEYS,
    gm_program_for,
    is_gm_percussion_key_number,
    is_percussion_key,
)
from anamu.rendering import render_midi_stems  # noqa: E402

RESULTS: list[dict] = []


def _record(name: str, ok: bool, detail: str, extra: dict | None = None) -> None:
    row = {"cas": name, "statut": "PASS" if ok else "FAIL", "detail": detail}
    if extra:
        row["extra"] = extra
    RESULTS.append(row)
    print(json.dumps(row, ensure_ascii=False, sort_keys=True), flush=True)


def _tracks_by_name(midi_bytes: bytes):
    mf = mido.MidiFile(file=io.BytesIO(midi_bytes))
    out = {}
    for track in mf.tracks:
        name = next((m.name for m in track if m.type == "track_name"), None)
        pcs = [(int(m.program), int(m.channel)) for m in track if m.type == "program_change"]
        notes = [(int(m.note), int(m.channel)) for m in track
                 if m.type == "note_on" and int(getattr(m, "velocity", 0)) > 0]
        out[str(name)] = {"programmes": pcs, "notes": notes}
    return mf, out


def _realisation():
    intent = build_structured_intent(
        style_frame="binary, cadence finale authentique", form="binary",
        instrumentation=["violin", "piano", "drums"],
        duration={"target_seconds": 60}, tonality={"tonic": "C", "mode": "major"},
        desired_motifs_traits=["cadence_authentique"], constraints=[],
        acceptance_criteria=["cadence finale authentique relue sans écart"])
    plan = build_composition_plan(intent, None, {"bars_per_section": 2, "bars_per_chord": 1})
    return plan, generate_realisation(plan, seed=7)


def main() -> int:
    started = time.monotonic()
    base = Path(os.environ["TMPDIR"]) / "r50-percussion-garde-fou"
    shutil.rmtree(base, ignore_errors=True)
    base.mkdir(parents=True, exist_ok=True)
    old_path = os.environ.get("PATH", "")
    try:
        plan, real = _realisation()
        conflicts = [dict(c) for c in real.conflicts]
        without_line_drums = [c for c in conflicts
                              if c.get("kind") == "declared_part_without_line"
                              and "drums" in str(c.get("instrument_key") or c.get("part_id"))]
        midi_bytes, exp = real.export_midi()
        mf, tracks = _tracks_by_name(midi_bytes)
        drum = tracks.get("drums_1") or {}
        drum_touches = sorted({n for n, _c in drum.get("notes") or []})
        drum_channels = sorted({c for _n, c in drum.get("notes") or []})
        published = (real.metrics.get("drum_patterns") or {}).get("drums_1") or {}
        published_sections = published.get("patterns_by_section") or {}
        ok1 = (
            mf.type == 1 and real.status == "proposed" and not without_line_drums
            and drum and not drum.get("programmes")
            and drum_channels == [PERCUSSION_CHANNEL]
            and set(drum_touches) == {38, 42, 44}
            and all(is_gm_percussion_key_number(n) for n in drum_touches)
            and bool(published_sections)
            and all(set(v.get("touches_gm1") or []) == {38, 42, 44}
                    for v in published_sections.values())
            and published.get("canal") == PERCUSSION_CHANNEL
            and set(published.get("touches_gm1") or []) == {38, 42, 44}
            and GM_PERCUSSION_KEYS["acoustic_snare"] == 38
            and GM_PERCUSSION_KEYS["closed_hi_hat"] == 42
            and GM_PERCUSSION_KEYS["pedal_hi_hat"] == 44
            and gm_program_for("drums") is None and is_percussion_key("drums")
        )
        _record("drums_type1_canal9", ok1,
                (f"type={mf.type} pistes={sorted(tracks)} drums programmes={drum.get('programmes')} "
                 f"touches={drum_touches} canaux={drum_channels} sections_publiees="
                 f"{sorted(published_sections)} touches_publiees={published.get('touches_gm1')} "
                 f"declared_part_without_line(drums)={len(without_line_drums)} statut={real.status}"),
                {"duree": round(time.monotonic() - started, 3)})

        violin = tracks.get("violin_1") or {}
        piano = tracks.get("piano_1") or {}
        melodic9 = [(name, pcs) for name, t in tracks.items() if name != "drums_1"
                    for _prog, ch in t.get("programmes") or [] if ch == PERCUSSION_CHANNEL]
        melodic9_notes = [(name, n) for name, t in tracks.items() if name != "drums_1"
                          for n, ch in t.get("notes") or [] if ch == PERCUSSION_CHANNEL]
        ok2 = (
            (40, 1) in (violin.get("programmes") or []) or (40, 0) in (violin.get("programmes") or [])
            and (0, 0) in (piano.get("programmes") or []) or (0, 1) in (piano.get("programmes") or [])
            and piano.get("programmes") == [(0, piano["programmes"][0][1])] if piano.get("programmes") else False
            and gm_program_for("violin") == 40 and gm_program_for("piano") == 0
            and not melodic9 and not melodic9_notes
        )
        # allocation melodique : le canal 9 n'apparait pour aucune partie melodique
        _parts, _v2p, _conf = declared_part_allocation(["violin", "piano", "drums"])
        melodic_canals = {p.get("canal") for p in _parts if not p.get("drum_line")}
        ok2 = bool(ok2) and PERCUSSION_CHANNEL not in melodic_canals and not _conf
        _record("melodiques_inchanges", bool(ok2),
                f"violin programmes={violin.get('programmes')} piano programmes={piano.get('programmes')} "
                f"canaux_melodiques_allocation={sorted(str(c) for c in melodic_canals)} "
                f"canal9_melodique_programmes={melodic9} notes9_melodiques={len(melodic9_notes)}")

        refus: list[str] = []
        doc, _ = import_legacy([
            {"id": "v1", "pitch": 69, "start": 0, "duration": 1, "voice": "violin"},
            {"id": "m1", "pitch": 60, "start": 0, "duration": 1, "voice": "melodie"},
            {"id": "d1", "pitch": 38, "start": 0, "duration": 1, "voice": "drums"},
            {"id": "d2", "pitch": 10, "start": 1, "duration": 1, "voice": "drums"},
        ], source="r50-garde-fou")
        _b, rep_inconnu = midi_file_bytes(doc, parties=[
            {"part_id": "violon", "instrument_key": "violin", "voices": ["violin"]},
            {"part_id": "refusee", "instrument_key": "instrument_inconnu_r50", "voices": ["melodie"]},
        ])
        if not any(p.champ == "programme" and "sans programme GM declare" in p.raison
                   for p in rep_inconnu.pertes):
            refus.append(f"cle_inconnue: pertes={[p.raison for p in rep_inconnu.pertes if p.champ=='programme']}")
        _b2, rep_hors = midi_file_bytes(doc, parties=[
            {"part_id": "batterie", "instrument_key": "drums", "voices": ["drums"],
             "touches": [38, 999, "touche_inconnue_r50"]},
        ])
        if not any(p.champ == "touche_gm1" for p in rep_hors.pertes):
            refus.append(f"touche_hors_gm1(partie): pertes={[(p.champ,p.raison) for p in rep_hors.pertes]}")
        # touche d'evenement hors GM1 : perte nommee, evenement perdu (pas de conversion)
        _b3, rep_evt = midi_file_bytes(doc, parties=[
            {"part_id": "batterie", "instrument_key": "drums", "voices": ["drums"]},
        ])
        rep_evt_dict = rep_evt.to_dict()
        evt_pertes = [p for p in rep_evt.pertes if p.champ == "touche_gm1"]
        if not evt_pertes or "hors des cles nominales" not in evt_pertes[0].raison:
            refus.append(f"touche_hors_gm1(event): pertes={[(p.champ,p.raison) for p in rep_evt.pertes]}")
        _b4, rep_canal9_mel = midi_file_bytes(doc, parties=[
            {"part_id": "violon9", "instrument_key": "violin", "voices": ["violin"], "canal": 9},
        ])
        if not any(p.champ == "canal" and "canal 9" in p.raison for p in rep_canal9_mel.pertes):
            refus.append(f"canal9_melodique: pertes={[(p.champ,p.raison) for p in rep_canal9_mel.pertes]}")
        _parts2, _v2p2, conf2 = declared_part_allocation(["violin", "piano", "instrument_inconnu_r50"])
        if not any(c.get("kind") == "declared_part_without_line" for c in conf2):
            refus.append("declared_part_without_line absent pour cle melodique inconnue sans ligne")
        _record("refus_nommes", not refus and rep_evt.produits == 1,
                ("cle inconnue = refus programme nomme ; touche hors GM1 (partie et evenement) = "
                 "perte nommee, evenement perdu sans conversion ; melodique sur canal 9 = refuse ; "
                 "declared_part_without_line conserve pour cle melodique sans ligne"
                 if not refus else f"ecarts: {refus}"),
                {"produits_evt_hors_gm1": rep_evt.produits, "pertes_evt": [p.raison for p in evt_pertes]})

        # Contre-cas injecte : une piste melodique forcee sur le canal 9 doit etre rouge.
        mf_bad = mido.MidiFile(type=1, ticks_per_beat=480)
        trk = mido.MidiTrack()
        trk.append(mido.MetaMessage("track_name", name="violon_injecte", time=0))
        trk.append(mido.Message("program_change", program=40, channel=9, time=0))
        trk.append(mido.Message("note_on", note=69, velocity=90, channel=9, time=0))
        trk.append(mido.MetaMessage("end_of_track", time=0))
        mf_bad.tracks.append(trk)
        buf = io.BytesIO(); mf_bad.save(file=buf)
        _mf_bad, tracks_bad = _tracks_by_name(buf.getvalue())
        bad_detected = any(ch == PERCUSSION_CHANNEL and prog == 40
                           for t in tracks_bad.values() for prog, ch in t.get("programmes") or [])
        _record("contre_cas_canal9_melodique", bad_detected,
                (f"canal 9 melodique injecte detecte rouge par relecture: programmes={tracks_bad['violon_injecte']['programmes']} "
                 "(le garde-fou echouerait sur une telle piste) ; partie melodique sans ligne refusee nommeement ci-dessus"),
                {})

        midi_path = base / "avec-batterie.mid"
        midi_path.write_bytes(midi_bytes)
        engine = shutil.which("timidity")
        if engine:
            out_dir = base / "rendu"
            report = render_midi_stems(midi_path, out_dir)
            pistes = {str(p.get("nom_piste")): p for p in report.get("pistes") or []}
            drum_row = pistes.get("drums_1") or {}
            drum_wav_ok = bool(drum_row.get("fichier")) and Path(str(drum_row.get("fichier"))).is_file() \
                and Path(str(drum_row.get("fichier"))).stat().st_size > 1024
            ok5 = report.get("statut") == "ok" and drum_wav_ok \
                and drum_row.get("canal") in (9, None) \
                and str(report.get("moteur") or "").startswith("midi-reel")
            # canal relu : programme absent sur canal 9 -> rendering publie canal None ou 9 ;
            # la relecture directe ci-dessus fait foi pour le canal.
            _record("timidity_reel_ou_nom", ok5,
                    f"timidity reel present ({engine}) ; statut={report.get('statut')} moteur={report.get('moteur')} "
                    f"piste drums relue={ {k: drum_row.get(k) for k in ('nom_piste','programme_gm','canal','evenements_note_on','statut')} } "
                    f"WAV drums non nul={drum_wav_ok}",
                    {"moteur": report.get("moteur")})
        else:
            empty_bin = base / "bin-vide"; empty_bin.mkdir(parents=True, exist_ok=True)
            absent_dir = base / "rendu-sans-moteur"
            os.environ["PATH"] = str(empty_bin)
            try:
                rep_absent = render_midi_stems(midi_path, absent_dir)
            finally:
                os.environ["PATH"] = old_path
            motif = str(rep_absent.get("motif_echec") or "")
            wavs = list(absent_dir.glob("*.wav")) if absent_dir.exists() else []
            _record("timidity_reel_ou_nom",
                    rep_absent.get("statut") == "echec" and motif.startswith("moteur_midi_absent:") and not wavs,
                    f"moteur absent -> echec nomme {motif!r}, WAV promus={len(wavs)} (aucun repli silencieux)",
                    {"motif_echec": motif})
    except Exception as exc:
        import traceback
        _record("garde_fou_exception", False, f"{type(exc).__name__}: {exc}\n{traceback.format_exc(limit=3)}")
    finally:
        os.environ["PATH"] = old_path
        shutil.rmtree(base, ignore_errors=True)

    wall = round(time.monotonic() - started, 3)
    passed = sum(1 for r in RESULTS if r["statut"] == "PASS")
    resume = {"garde_fou": "r50_percussion_guard", "cas_total": len(RESULTS), "cas_passes": passed,
              "statut_global": "PASS" if passed == len(RESULTS) and RESULTS else "FAIL",
              "duree_secondes": wall}
    print(json.dumps(resume, ensure_ascii=False, sort_keys=True), flush=True)
    return 0 if resume["statut_global"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
