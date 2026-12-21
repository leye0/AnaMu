"""R32 — Validation du rendu par piste/instrument (chantier 41).

Parcours réels et bornés, aucune suite de tests (AGENTS.md) :

1. Pièce complète multi-instruments construite par le moteur du dépôt
   (Intent → plan → réalisation symbolique, cas libre C majeur seed 42
   déjà validé par ``r32_realisation_symbolique``), redistribuée entre
   trois parties **déclarées** (flûte/soprano, alto/viola, violoncelle/
   ténor+basse) via ``application.instrumentation``, puis rendue par
   ``anamu.rendering.render_document_stems`` : un WAV par piste déclarée
   (ou motif d'échec explicite), mix aligné, métadonnées de synthèse
   sérialisées (``<piste>.meta.json`` + ``rapport-rendu.json``).
2. Reproductibilité : même seed → mêmes SHA-256 de WAV ; seed différente
   → SHA-256 différents (la graine est effective). Vérification des
   en-têtes WAV (frames/canal/fréquence) et d'énergie réelle par stem
   (pic et RMS sur fenêtre) — mesures descriptives, pas d'écoute humaine
   (r32-revision-humaine-sons reste une tâche distincte).
3. Pièce réelle du dépôt : ``analysis/examples/composition-generation/
   libre.mid`` (type 0, 1 piste, 32 notes, 4/4, aucun tempo écrit) est
   décodée par ``anamu.sixfour.witness_midi.decode_notes`` (paires
   note_on/off FIFO, voix ``t0:c0`` — jamais d'instrument déduit du
   canal), convertie en document canonique, redistribuée en quatre
   parties SATB déclarées, et rendue. L'absence de tempo est rapportée
   (défaut 120 BPM explicite), jamais masquée.
4. Cas d'échec explicites : partie déclarée sans événement, événement
   sélectionné absent du document, durée inconnue dans la sélection,
   partie ``voice_*`` (rendue par oscillateur, jamais présentée comme
   interprétation vocale), événements hors plan listés, mix refusé
   quand aucune piste n'est rendue.

Sorties : WAV et rapports volumineux sous ``$TMPDIR/r32-rendu-instruments``
(purgés sauf ``--keep``) ; synthèse courte déposée dans
``analysis/examples/rendu-instruments/`` (JSON + MD) — aucune écoute,
aucune jouabilité, aucune interprétation vocale ne sont revendiquées.

Usage : python3 analysis/validation/r32_rendu_instruments.py [--keep]
"""
from __future__ import annotations

import argparse
import array
import hashlib
import json
import os
import sys
import time
import wave
from fractions import Fraction
from pathlib import Path

HERE = Path(file := __file__).resolve()
ANALYSIS = HERE.parents[1]
REPO = ANALYSIS.parent
sys.path.insert(0, str(ANALYSIS))
os.environ.setdefault("TMPDIR", "/mnt/new-home/leon-linux/home/leon/projects/devagent/data/tmp")

from anamu.application.instrumentation import instrumental_distribution  # noqa: E402
from anamu.application.model import MusicalDocument  # noqa: E402
from anamu.composition_generation import generate_realisation  # noqa: E402
from anamu.composition_intent import build_structured_intent  # noqa: E402
from anamu.composition_plan import build_composition_plan  # noqa: E402
from anamu.rendering import render_document_stems  # noqa: E402
from anamu.sixfour.witness_midi import decode_notes, notes_to_events  # noqa: E402

TMP = Path(os.environ["TMPDIR"]) / "r32-rendu-instruments"
OUTDIR = ANALYSIS / "examples" / "rendu-instruments"
LIBRE_MID = ANALYSIS / "examples" / "composition-generation" / "libre.mid"
SEED = 7


def _wav_stats(path: Path) -> dict:
    """Mesures descriptives d'un WAV PCM16 : en-tête, pic, RMS fenêtre 0,4–1,4 s."""
    with wave.open(str(path)) as wf:
        frames, rate, channels, width = (
            wf.getnframes(), wf.getframerate(), wf.getnchannels(), wf.getsampwidth())
        raw = wf.readframes(frames)
    samples = array.array("h")
    samples.frombytes(raw)
    peak = (max(abs(x) for x in samples) / 32768.0) if samples else 0.0
    start, end = int(0.4 * rate) * channels, int(min(frames, 1.4 * rate)) * channels
    segment = samples[start:end]
    rms = ((sum(float(x) * float(x) for x in segment) / len(segment)) ** 0.5 / 32768.0
           if segment else 0.0)
    return {"frames": frames, "sample_rate": rate, "canaux": channels,
            "largeur_octets": width, "pic": round(peak, 4), "rms_fenetre": round(rms, 4),
            "octets": path.stat().st_size,
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}


def _slim(rep: dict) -> dict:
    return {
        "source_affectations": rep["source_affectations"],
        "tempo_source": rep["tempo_source"],
        "compteurs": rep["compteurs"],
        "pistes": [{k: p.get(k) for k in
                    ("part_id", "instrument_key", "statut", "motif_echec", "rendus",
                     "evenements_entres", "pic", "sha256", "octets", "conflits_plan")} |
                   {"waveform": (p.get("synthese") or {}).get("waveform"),
                    "profil": (p.get("synthese") or {}).get("profil"),
                    "graine": (p.get("synthese") or {}).get("graine"),
                    "refuses": p.get("refuses")} for p in rep["pistes"]],
        "mix": rep["mix"].get("statut"),
        "evenements_hors_plan": rep["evenements_hors_plan"],
    }


def _freely_generated_document() -> MusicalDocument:
    """Pièce du moteur (cas libre C majeur, seed 42), déjà validée en amont."""
    intent = build_structured_intent(
        style_frame="binary, cadence finale authentique", form="binary",
        instrumentation=["piano"], duration={"target_seconds": 60},
        tonality={"tonic": "C", "mode": "major"},
        desired_motifs_traits=["cadence_authentique"], constraints=[],
        acceptance_criteria=["cadence finale authentique relue sans écart"])
    plan = build_composition_plan(intent, None,
                                  {"bars_per_section": 4, "bars_per_chord": 1})
    realisation = generate_realisation(plan, seed=42)
    assert realisation.status == "proposed", realisation.status
    return realisation.document


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--keep", action="store_true")
    args = ap.parse_args()
    started = time.monotonic()
    TMP.mkdir(parents=True, exist_ok=True)
    checks: dict[str, bool] = {}
    synthesis: dict = {"task": "r32-rendu-instruments",
                       "generated_by": "analysis/validation/r32_rendu_instruments.py",
                       "serialisation": "stems WAV + meta.json + rapport JSON sous "
                                        "$TMPDIR/r32-rendu-instruments ; synthèse courte déposée"}

    # ------------------------------------------------- 1. pièce moteur, 3 parties
    document = _freely_generated_document()
    parts = [
        {"part_id": "flute_1", "instrument_key": "flute", "voices": ["soprano"]},
        {"part_id": "alto_1", "instrument_key": "viola", "voices": ["alto"]},
        {"part_id": "cello_1", "instrument_key": "violoncello",
         "voices": ["tenor", "bass"]},
    ]
    distributed = instrumental_distribution(document, parts)
    out1 = TMP / "moteur-out1"
    rep1 = render_document_stems(distributed.document, out1, seed=SEED)
    synthesis["cas_moteur"] = {
        "distribution_conflits": [c.get("kind") for c in distributed.conflicts],
        "rapport": _slim(rep1),
        "wav": {p.name: _wav_stats(p) for p in sorted(out1.glob("*.wav"))},
    }
    checks["moteur_3_stems_rendus"] = (
        rep1["compteurs"] == {"parties_declares": 3, "parties_rendues": 3,
                              "parties_en_echec": 0, "evenements_document": 32}
        and all(p["motif_echec"] is None and (out1 / Path(p["fichier"]).name).exists()
                for p in rep1["pistes"])
        and rep1["mix"]["statut"] == "rendu"
        and rep1["evenements_hors_plan"] == [])
    waveforms = {(p.get("synthese") or {}).get("waveform") for p in rep1["pistes"]}
    checks["moteur_profils_distincts"] = (
        {p["part_id"]: (p.get("synthese") or {}).get("waveform") for p in rep1["pistes"]}
        == {"flute_1": "sine", "alto_1": "saw", "cello_1": "saw"}
        and len(waveforms) == 2)
    checks["moteur_stems_non_silencieux"] = all(
        s["pic"] > 0.05 and s["rms_fenetre"] > 0.01
        for s in synthesis["cas_moteur"]["wav"].values())
    checks["moteur_frames_alignes"] = len(
        {s["frames"] for s in synthesis["cas_moteur"]["wav"].values()}) == 1
    checks["moteur_meta_presentes"] = all(
        (out1 / f"{Path(p['fichier']).stem}.meta.json").exists()
        and json.loads((out1 / f"{Path(p['fichier']).stem}.meta.json").read_text())["synthese"]["graine"]
        == p["synthese"]["graine"]
        for p in rep1["pistes"])

    # --------------------------------------- 2. reproductibilité par la graine
    out2 = TMP / "moteur-out2"
    rep2 = render_document_stems(distributed.document, out2, seed=SEED)
    rep3 = render_document_stems(distributed.document, TMP / "moteur-out3", seed=SEED + 92)
    sha = lambda r: [p["sha256"] for p in r["pistes"]]  # noqa: E731
    checks["reproductible_meme_graine"] = sha(rep1) == sha(rep2) and rep1["mix"]["sha256"] == rep2["mix"]["sha256"]
    checks["graine_effective"] = all(a != b for a, b in zip(sha(rep1), sha(rep3)))
    checks["graine_serialisee_par_piste"] = len(
        {p["synthese"]["graine"] for p in rep1["pistes"]
         if p["synthese"] is not None}) == 3

    # ------------------------------------------ 3. pièce réelle libre.mid, SATB
    data = LIBRE_MID.read_bytes()
    ppq, raw_notes = decode_notes(data)
    note_events = notes_to_events(raw_notes, ppq)
    midi_by_id = {e.event_id: e for e in note_events}
    # Réaffectation SATB déclarée par tranche de hauteur dans chaque accord
    # (choix d'validation explicite, jamais déduit du canal unique t0:c0).
    # Les événements portent voice = t0:c0 issu du décodeur ; on les recopie
    # avec le rôle déclaré ici, ids conservés.
    by_onset: dict[Fraction, list] = {}
    for e in note_events:
        by_onset.setdefault(e.onset, []).append(e)
    satb_events = []
    occurrences: dict[str, int] = {}
    for onset in sorted(by_onset):
        chord = sorted(by_onset[onset], key=lambda e: e.pitch.midi)
        for rank, e in enumerate(chord):
            role = ("bass", "tenor", "alto", "soprano")[rank] if rank < 4 else "soprano"
            # Le decodeur sixfour nomme par (piste, canal, hauteur, attaque) :
            # deux unissons SATB legitimes partagent donc le meme id. L'id du
            # document canonique doit etre unique (contrat instrumentation) :
            # occurrence desambiguiee explicite, jamais un evenement fusionne.
            occurrences[e.event_id] = occurrences.get(e.event_id, 0) + 1
            doc_id = e.event_id if occurrences[e.event_id] == 1 else (
                f"{e.event_id}#{occurrences[e.event_id]}")
            satb_events.append({
                "id": doc_id, "pitch": int(e.pitch.midi),
                "start": [onset.numerator, onset.denominator],
                "duration": [e.duration.numerator, e.duration.denominator],
                "voice": role, "clock_id": "score-qn", "source": "libre.mid-decode",
                "velocity": 64,
            })
    # Contrôle de cohérence : midi du décodeur == reconstruction lettre/altération/octave.
    base_pc = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
    assert all(
        ev["pitch"] == 12 * (e.pitch.octave + 1) + base_pc[e.pitch.letter] + e.pitch.alter
        for ev, e in zip(satb_events, [x for o in sorted(by_onset)
                                       for x in sorted(by_onset[o], key=lambda e: e.pitch.midi)]))
    libre_doc = MusicalDocument(payload={
        "document_id": "libre-mid-rendu-validation", "clock_id": "score-qn",
        "ticks_per_quarter": ppq, "events": satb_events})
    satb_parts = [
        {"part_id": "soprano_1", "instrument_key": "flute", "voices": ["soprano"]},
        {"part_id": "alto_1", "instrument_key": "viola", "voices": ["alto"]},
        {"part_id": "tenor_1", "instrument_key": "violoncello", "voices": ["tenor"]},
        {"part_id": "bass_1", "instrument_key": "double_bass", "voices": ["bass"]},
    ]
    libre_dist = instrumental_distribution(libre_doc, satb_parts)
    out_libre = TMP / "libre-out"
    rep_libre = render_document_stems(libre_dist.document, out_libre, seed=SEED)
    synthesis["cas_libre_mid"] = {
        "fichier": str(LIBRE_MID.relative_to(REPO)), "ppq": ppq,
        "notes_decodees": len(raw_notes), "evenements": len(note_events),
        "sha256_entree": hashlib.sha256(data).hexdigest(),
        "distribution_conflits": [c.get("kind") for c in libre_dist.conflicts],
        "rapport": _slim(rep_libre),
        "wav": {p.name: _wav_stats(p) for p in sorted(out_libre.glob("*.wav"))},
    }
    checks["libre_mid_4_stems"] = (
        rep_libre["compteurs"]["parties_rendues"] == 4
        and rep_libre["compteurs"]["evenements_document"] == 32
        and rep_libre["tempo_source"].startswith("defaut-120bpm"))
    checks["libre_mid_sans_silence"] = all(
        s["pic"] > 0.05 for s in synthesis["cas_libre_mid"]["wav"].values())

    # ------------------------------------------------- 4. échecs explicites
    echec_parts = parts + [
        {"part_id": "vide_1", "instrument_key": "harp", "voices": ["inexistant"]},
        {"part_id": "absent_1", "instrument_key": "harp", "event_ids": ["evenement-absent"]},
    ]
    bad_doc = MusicalDocument(payload={
        "document_id": "echec-validation", "clock_id": "score-qn",
        "ticks_per_quarter": 480,
        "events": [
            {"id": "ok-1", "pitch": 69, "start": [0, 1], "duration": [1, 1],
             "voice": "soprano", "clock_id": "score-qn", "velocity": 90,
             "articulation": "staccato"},
            {"id": "duree-nulle-1", "pitch": 64, "start": [1, 1], "duration": None,
             "voice": "soprano", "clock_id": "score-qn"},
            {"id": "hors-plan-1", "pitch": 60, "start": [2, 1], "duration": [1, 1],
             "voice": "alto", "clock_id": "score-qn"},
        ]})
    rep_echec = render_document_stems(bad_doc, TMP / "echec-out", assignments=[
        {"part_id": "flute_ok", "instrument_key": "flute", "voices": ["soprano"]},
        {"part_id": "vide_1", "instrument_key": "harp", "voices": ["inexistant"]},
        {"part_id": "absent_1", "instrument_key": "harp", "event_ids": ["evenement-absent"]},
        {"part_id": "voix_1", "instrument_key": "voice_soprano", "event_ids": ["ok-1"]},
    ], seed=SEED)
    by_part = {p["part_id"]: p for p in rep_echec["pistes"]}
    checks["echec_partie_vide_nommee"] = (
        by_part["vide_1"]["statut"] == "echec"
        and "sans aucun evenement" in (by_part["vide_1"]["motif_echec"] or ""))
    checks["echec_evenement_absent_nomme"] = (
        by_part["absent_1"]["statut"] == "echec"
        and "absent" in (by_part["absent_1"]["motif_echec"] or ""))
    checks["duree_inconnue_refusee_dans_stem"] = (
        by_part["flute_ok"]["statut"] == "rendu" and by_part["flute_ok"]["rendus"] == 1
        and any(r.get("champ") == "duration" for r in by_part["flute_ok"]["refuses"]))
    checks["hors_plan_liste"] = rep_echec["evenements_hors_plan"] == ["hors-plan-1"]
    checks["partie_vocale_non_presentee_comme_voix"] = (
        by_part["voix_1"]["statut"] == "rendu"
        and "non-vocal" in (by_part["voix_1"]["synthese"] or {}).get("profil", "")
        and any("interpretation vocale" in lim for lim in rep_echec["limites"]))
    checks["staccato_compte"] = (
        (by_part["flute_ok"].get("synthese") or {}).get("articulations_comptees")
        == {"staccato": 1})
    rep_vide = render_document_stems(bad_doc, assignments=[
        {"part_id": "seule_vide", "instrument_key": "harp", "voices": ["inexistant"]}], seed=SEED)
    checks["mix_refuse_sans_piste"] = (
        rep_vide["mix"]["statut"] == "echec" and rep_vide["mix"]["fichier"] is None
        and "aucune piste rendue" in (rep_vide["mix"]["motif_echec"] or ""))
    checks["aucun_plan_sans_affectation"] = (
        render_document_stems(bad_doc, seed=SEED)["compteurs"]["parties_declares"] == 0)

    synthesis["cas_echecs"] = {
        "pistes": _slim(rep_echec)["pistes"],
        "evenements_hors_plan": rep_echec["evenements_hors_plan"],
        "mix_sans_piste": rep_vide["mix"],
    }
    synthesis["checks"] = checks
    synthesis["wall_seconds"] = round(time.monotonic() - started, 2)
    synthesis["limites"] = [
        "Mesures descriptives (pic, RMS fenêtre, en-têtes) : aucune écoute humaine "
        "dans cette validation (r32-revision-humaine-sons), aucune jouabilité ni "
        "interprétation vocale revendiquée.",
        "Pièce moteur : réalisation courte déjà validée (8 créneaux SATB) ; pièce "
        "réelle libre.mid : 32 notes, 1 piste source, aucun tempo écrit (120 BPM "
        "par défaut déclaré), réaffectation SATB de validation explicite.",
        "Profils de timbre = formes d'onde + ADSR par famille déclarée, pas des "
        "instruments réels (voir choix r32-choix-rendu-sonore).",
    ]

    OUTDIR.mkdir(parents=True, exist_ok=True)
    (OUTDIR / "synthese.json").write_text(
        json.dumps(synthesis, ensure_ascii=False, indent=2), encoding="utf-8")
    lines = [
        "# R32 — Rendu par instrument/piste : synthèse",
        "",
        f"- Moteur (3 parties déclarées, seed {SEED}) : {checks['moteur_3_stems_rendus']}, "
        f"stems non silencieux : {checks['moteur_stems_non_silencieux']}, "
        f"alignés : {checks['moteur_frames_alignes']}.",
        f"- Reproductibilité : même seed ⇒ mêmes SHA : {checks['reproductible_meme_graine']} ; "
        f"seed différente ⇒ autres SHA : {checks['graine_effective']}.",
        f"- Pièce réelle libre.mid (32 notes) : 4 stems SATB = {checks['libre_mid_4_stems']}.",
        f"- Échecs explicites nommés : partie vide, événement absent, durée inconnue, "
        f"hors-plan listé, mix refusé sans piste.",
        f"- Contrôles : {checks}.",
        "",
        "Limites : " + " ".join(synthesis["limites"]),
        "",
        "Aucune écoute humaine, aucune jouabilité humaine et aucune interprétation "
        "vocale ne sont revendiquées par ce rendu (voir r32-revision-humaine-sons).",
    ]
    (OUTDIR / "synthese.md").write_text("\n".join(lines), encoding="utf-8")

    if not args.keep:
        import shutil

        shutil.rmtree(TMP, ignore_errors=True)
    return 0 if all(checks.values()) else 1


if __name__ == "__main__":
    raise SystemExit(main())
