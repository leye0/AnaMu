"""R46 — Validation du rendu MIDI reel par stems (chantier 46).

Parcours reels bornes, aucune suite de tests (AGENTS.md), sorties sous
``$TMPDIR/r46-rendu-midi-reel`` purgees sauf ``--keep`` :

1. MIDI violon+piano construit par le builder d'export reel
   (``midi_file_bytes`` avec parties declarees : violon programme GM 40,
   piano programme GM 0), converti par ``render_midi_stems`` (moteur
   decouvert bornee) : stems solo distincts, mix = conversion du MIDI
   complet (sha256 d'entree identique au fichier), rapport publie par
   conversion (moteur/version, SoundFont chemin+taille+sha256+licence
   locale, programme/canal par piste, temps mural sous budget, sha256
   de sortie, duree WAV confrontee), WAV non silencieux.
2. Contre-cas bornes : moteur masque du PATH (sous-processus a PATH vide)
   et SoundFont declare introuvable -> echec explicite nomme, aucun WAV
   produit dans le dossier de sortie.
3. Chemin produit ``compose`` en mode midi par defaut (reanalyse skippée
   explicitement) : ``composition.mid`` publie relu, sha256 d'entree du
   mix identique, programmes 40/0 au rapport de rendu du run.
4. Compatibilite numpy : ``compose`` avec ``--audio-engine numpy``
   explicite -> stems/mix ``synthese-numpy-locale``, aucun champ MIDI reel.

Usage : python3 analysis/validation/r46_rendu_midi_reel.py [--keep]
"""
from __future__ import annotations

import argparse
import array
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
import wave
from pathlib import Path

HERE = Path(__file__).resolve()
ANALYSIS = HERE.parents[1]
REPO = ANALYSIS.parent
sys.path.insert(0, str(ANALYSIS))
os.environ.setdefault(
    "TMPDIR",
    "/mnt/new-home/leon-linux/home/leon/projects/devagent/data/tmp")

TMP = Path(os.environ["TMPDIR"]) / "r46-rendu-midi-reel"
SEED = 3


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _wav_peak(path: Path) -> float:
    with wave.open(str(path)) as handle:
        frames = handle.getnframes()
        raw = handle.readframes(frames)
    samples = array.array("h")
    samples.frombytes(raw)
    return (max(abs(int(x)) for x in samples) / 32768.0) if samples else 0.0


def _check_direct() -> dict:
    from anamu.application.model import MusicalDocument
    from anamu.integration.adaptateurs import midi_file_bytes
    from anamu.rendering import render_midi_stems

    events = []
    # Violon (soprano) : gamme descendante simple, piano (alto/tenor/basse).
    for i, pitch in enumerate((76, 74, 72, 74)):
        events.append({"id": f"v{i}", "pitch": pitch, "start": [i, 1],
                       "duration": [1, 1], "voice": "soprano",
                       "clock_id": "score-qn", "velocity": 92})
    for voice, start_pitch in (("alto", 67), ("tenor", 60), ("bass", 48)):
        for i in range(4):
            events.append({"id": f"{voice}{i}", "pitch": start_pitch,
                           "start": [i, 1], "duration": [1, 1], "voice": voice,
                           "clock_id": "score-qn", "velocity": 88})
    document = MusicalDocument(payload={
        "document_id": "r46-midi-reel-test", "clock_id": "score-qn",
        "ticks_per_quarter": 480, "tempo_bpm": 120,
        "meter": {"numerator": 4, "denominator": 4},
        "events": events})
    parties = [
        {"part_id": "violon_1", "instrument_key": "violin", "voices": ["soprano"]},
        {"part_id": "piano_1", "instrument_key": "piano",
         "voices": ["alto", "tenor", "bass"]},
    ]
    midi_bytes, _report = midi_file_bytes(document, parties=parties)
    midi_path = TMP / "violon-piano.mid"
    midi_path.write_bytes(midi_bytes)
    out_dir = TMP / "direct-out"
    t0 = time.monotonic()
    rep = render_midi_stems(midi_path, out_dir)
    wall = round(time.monotonic() - t0, 3)
    programmes = {p["nom_piste"]: p["programme_gm"] for p in rep["pistes"]}
    checks = {
        "statut_ok": rep["statut"] == "ok",
        "programmes_40_et_0": programmes.get("violon_1") == 40
        and programmes.get("piano_1") == 0,
        "canaux_relues": {p["nom_piste"]: p["canal"] for p in rep["pistes"]}
        == {"violon_1": 0, "piano_1": 1},
        "stems_distincts": len({p["sha256"] for p in rep["pistes"]}) == 2
        and len({p["fichier"] for p in rep["pistes"]}) == 2,
        "mix_entree_sha_identique_au_fichier":
            rep["mix"]["sha256_entree_midi"] == _sha256(midi_path)
            == rep["midi_entree"]["sha256"],
        "soundfont_complet": bool(rep["soundfont"])
        and rep["soundfont"]["licence"] == "MIT"
        and len(rep["soundfont"]["sha256"]) == 64
        and rep["soundfont"]["taille_octets"] > 0,
        "moteur_version": bool(rep["moteur_detail"])
        and "TiMidity" in rep["moteur_detail"]["version"],
        "temps_sous_budget": all(c["dans_budget"] and c["temps_mural_secondes"] is not None
                                 for c in rep["conversions"]),
        "durees_confrontees": all(c["ecart_duree_secondes"] is not None
                                  for c in rep["conversions"]),
        "wav_non_silencieux": all(_wav_peak(Path(p["fichier"])) > 0.01
                                  for p in rep["pistes"]),
        "solo_mid_present": all(Path(p["fichier_midi_solo"]).is_file()
                                for p in rep["pistes"]),
    }
    return {"checks": checks, "wall_secondes": wall,
            "moteur": rep["moteur"], "version": rep["moteur_detail"]["version"],
            "soundfont": {k: rep["soundfont"][k] for k in
                          ("chemin", "taille_octets", "sha256", "licence",
                           "licence_source")},
            "programmes": programmes,
            "argv_mix": rep["mix"]["conversion"]["argv"],
            "conversions": [{k: c[k] for k in
                             ("label", "statut", "temps_mural_secondes",
                              "budget_secondes", "duree_wav_secondes",
                              "ecart_duree_secondes")} for c in rep["conversions"]]}


def _check_countercases() -> dict:
    from anamu.rendering import render_midi_stems

    midi_path = TMP / "violon-piano.mid"
    # SoundFont declare introuvable (in-process).
    out_sf = TMP / "contre-cas-soundfont"
    rep_sf = render_midi_stems(midi_path, out_sf,
                               soundfont_path=TMP / "absent.sf2")
    # Moteur masque du PATH (sous-processus borne, PATH vide).
    out_engine = TMP / "contre-cas-moteur"
    result_path = TMP / "contre-cas-moteur.json"
    code = (
        "import json,sys; sys.path.insert(0, sys.argv[1]);"
        "from anamu.rendering import render_midi_stems;"
        f"rep=render_midi_stems({str(midi_path)!r},{str(out_engine)!r});"
        f"open({str(result_path)!r},'w').write(json.dumps(rep))"
    )
    env = dict(os.environ)
    env["PATH"] = ""
    env["PYTHONPATH"] = str(ANALYSIS)
    proc = subprocess.run([sys.executable, "-c", code, str(ANALYSIS)],
                          capture_output=True, text=True, timeout=120, env=env)
    rep_engine = (json.loads(result_path.read_text(encoding="utf-8"))
                  if result_path.is_file() else {})
    checks = {
        "soundfont_echec_nomme": rep_sf["statut"] == "echec"
        and str(rep_sf["motif_echec"]).startswith("soundfont_absente:"),
        "soundfont_aucun_wav": not list(out_sf.rglob("*.wav")),
        "moteur_echec_nomme": rep_engine.get("statut") == "echec"
        and str(rep_engine.get("motif_echec") or "").startswith("moteur_midi_absent:"),
        "moteur_aucun_wav": not list(out_engine.rglob("*.wav")) if out_engine.exists() else True,
        "moteur_sous_processus_ok": proc.returncode == 0,
    }
    return {"checks": checks,
            "motif_soundfont": rep_sf["motif_echec"],
            "motif_moteur": rep_engine.get("motif_echec"),
            "stderr_moteur": (proc.stderr or "")[-400:]}


def _product_intent() -> dict:
    return {
        "schema_version": "1.0",
        "style_frame": "binary, cadence finale authentique", "form": "binary",
        "instrumentation": ["violin", "piano"],
        "duration": {"target_seconds": 30, "bars": 4},
        "tonality": {"tonic": "C", "mode": "major"},
        "desired_motifs_traits": ["cadence_authentique"], "constraints": [],
        "acceptance_criteria": ["cadence finale authentique relue sans écart"]}


def _check_product_midi() -> dict:
    from anamu.composition_product import compose

    parts_data = {"parts": [
        {"part_id": "violon_1", "instrument_key": "violin", "voices": ["soprano"]},
        {"part_id": "piano_1", "instrument_key": "piano",
         "voices": ["alto", "tenor", "bass"]}]}
    out_dir = TMP / "produit-midi"
    report = compose(intent_data=_product_intent(), no_llm=True, seed=SEED,
                     out_dir=out_dir, parts_data=parts_data,
                     plan_parameters={"bars_per_chord": 1},
                     skip_reanalyse=True)
    rep = json.loads((out_dir / "rapport-rendu.json").read_text(encoding="utf-8"))
    audio_step = next(s for s in report["steps"] if s["step"] == "audio")
    programmes = {p["nom_piste"]: p["programme_gm"] for p in rep["pistes"]}
    checks = {
        "run_proposed": report.get("status") == "proposed",
        "backend_midi_reel": audio_step.get("backend") == "midi-reel"
        and audio_step.get("audio_engine") == "midi",
        "mix_entree_sha_egale_composition_mid":
            rep["mix"]["sha256_entree_midi"] == _sha256(out_dir / "composition.mid"),
        "programmes_40_et_0": programmes.get("violon_1") == 40
        and programmes.get("piano_1") == 0,
        "mix_wav_present": Path(rep["mix"]["fichier"]).is_file(),
    }
    return {"checks": checks, "status_run": report.get("status"),
            "audio_step": audio_step.get("status"), "programmes": programmes}


def _check_product_numpy() -> dict:
    from anamu.composition_product import compose

    out_dir = TMP / "produit-numpy"
    report = compose(intent_data=_product_intent(), no_llm=True, seed=SEED,
                     out_dir=out_dir, audio_engine="numpy",
                     plan_parameters={"bars_per_chord": 1},
                     skip_reanalyse=True)
    rep = json.loads((out_dir / "rapport-rendu.json").read_text(encoding="utf-8"))
    text = json.dumps(rep, ensure_ascii=False)
    checks = {
        "run_proposed": report.get("status") == "proposed",
        "libelle_numpy": "synthese-numpy-locale" in text,
        "aucun_backend_midi": rep.get("backend") != "midi-reel"
        and not str(rep.get("moteur") or "").startswith("midi-reel"),
    }
    return {"checks": checks, "status_run": report.get("status"),
            "moteur": rep.get("moteur")}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--keep", action="store_true",
                    help="conserver les sorties sous $TMPDIR/r46-rendu-midi-reel")
    args = ap.parse_args()
    if TMP.exists():
        shutil.rmtree(TMP)
    TMP.mkdir(parents=True, exist_ok=True)
    started = time.monotonic()
    try:
        synthese = {
            "tache": "r46-rendu-midi-reel-stems",
            "direct": _check_direct(),
            "contre_cas": _check_countercases(),
            "produit_midi_defaut": _check_product_midi(),
            "produit_numpy_explicite": _check_product_numpy(),
            "wall_secondes_total": round(time.monotonic() - started, 3),
        }
    finally:
        if not args.keep:
            shutil.rmtree(TMP, ignore_errors=True)
    checks = {}
    for section in ("direct", "contre_cas", "produit_midi_defaut",
                    "produit_numpy_explicite"):
        checks.update({f"{section}.{k}": bool(v)
                       for k, v in synthese[section]["checks"].items()})
    synthese["checks"] = checks
    synthese["tous_les_checks_passent"] = all(checks.values())
    print(json.dumps(synthese, ensure_ascii=False, indent=1))
    return 0 if synthese["tous_les_checks_passent"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
