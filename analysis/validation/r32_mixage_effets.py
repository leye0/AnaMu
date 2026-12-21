"""R32 — Validation du mixage et effets simples (chantier 41, mixage-effets).

Parcours réels et bornés, aucune suite de tests (AGENTS.md) :

1. Pièce moteur (Intent → plan → réalisation, seed 42) rendue en 3 stems déclarés
   par ``render_document_stems`` (sr 22050 pour bornes de temps), puis mixée par
   ``anamu.mixdown`` : graphe neutre → mesures ; graphe ajusté (gain/pan/fondus/
   réverbération bornée) → mesures comparées avant/après, graphe sérialisé.
2. Clipping : gain master poussé → dépassement mesuré et signalé (pic > 1,
   compteur, première occurrence, WAV borné sans masquage) ; même graphe avec
   ``reduce_to_fit`` (headroom 1 dB déclaré) → pic ramené sous le plafond,
   réduction tracée. Aucun objectif de loudness dans les deux cas.
3. Déterminisme : même graphe, deux exécutions → mêmes octets (SHA-256) ;
   graphe relu depuis son JSON sérialisé → même ``graphe_sha256`` et mêmes octets.
   Modification d'un seul réglage sur le graphe relu → autre mix, stems inchangés
   (SHA des stems identiques avant/après).
4. Pièce réelle du dépôt : ``libre.mid`` (32 notes, SATB déclaré comme en
   ``r32_rendu_instruments``) → 4 stems → mix ajusté mesuré.
5. Cas nommés : gain hors bornes, fondu trop long, fréquences incohérentes,
   graphe vide.

Sorties volumineuses sous ``$TMPDIR/r32-mixage-effets`` (purgées sauf ``--keep``) ;
synthèse courte dans ``analysis/examples/mixage-effets/``. Aucune écoute humaine
n'est revendiquée (tâche distincte r32-revision-humaine-sons) : la comparaison
avant/après est par mesures relues (pic/RMS aux étages).

Usage : python3 analysis/validation/r32_mixage_effets.py [--keep]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import time
from fractions import Fraction
from pathlib import Path

HERE = Path(file := __file__).resolve()
ANALYSIS = HERE.parents[1]
REPO = ANALYSIS.parent
sys.path.insert(0, str(ANALYSIS))
os.environ.setdefault("TMPDIR", "/mnt/new-home/leon-linux/home/leon/projects/devagent/data/tmp")

import numpy as np  # noqa: E402

from anamu.application.instrumentation import instrumental_distribution  # noqa: E402
from anamu.application.model import MusicalDocument  # noqa: E402
from anamu.composition_generation import generate_realisation  # noqa: E402
from anamu.composition_intent import build_structured_intent  # noqa: E402
from anamu.composition_plan import build_composition_plan  # noqa: E402
from anamu.mixdown import (  # noqa: E402
    FadeSettings, MasterSettings, MixGraph, TrackSettings, mix_graph,
)
from anamu.rendering import render_document_stems  # noqa: E402
from anamu.sixfour.witness_midi import decode_notes, notes_to_events  # noqa: E402

TMP = Path(os.environ["TMPDIR"]) / "r32-mixage-effets"
OUTDIR = ANALYSIS / "examples" / "mixage-effets"
LIBRE_MID = ANALYSIS / "examples" / "composition-generation" / "libre.mid"
SEED = 7
SR = 22050


def _freely_generated_document() -> MusicalDocument:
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


def _stem_items(rep: dict) -> list[dict]:
    return [{"track_id": p["part_id"], "fichier": p["fichier"]}
            for p in rep["pistes"] if p["statut"] == "rendu"]


def _slim(rep: dict) -> dict:
    return {
        "clipping_detecte": rep["clipping"]["detecte"],
        "avant_quantification": rep["clipping"]["avant_quantification"],
        "pic_final": rep["mesures_finales"]["pic"],
        "pic_dbfs_final": rep["mesures_finales"]["pic_dbfs"],
        "rms_final": rep["mesures_finales"]["rms"],
        "reduction_de_pic_declaree": rep["reduction_de_pic_declaree"],
        "sortie_sha256": (rep["sortie"] or {}).get("sha256"),
        "pistes": [{ "track_id": p["track_id"],
                     "entree_pic": p["mesures"]["entree"]["pic"],
                     "apres_gain_pan_pic": p["mesures"]["apres_gain_pan"]["pic"],
                     "apres_effet_pic": (p["mesures"]["apres_effet"] or {}).get("pic")}
                    for p in rep["pistes"]],
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--keep", action="store_true")
    args = ap.parse_args()
    started = time.monotonic()
    TMP.mkdir(parents=True, exist_ok=True)
    checks: dict[str, bool] = {}
    synthesis: dict = {"task": "r32-mixage-effets",
                       "generated_by": "analysis/validation/r32_mixage_effets.py",
                       "ecoute_humaine": "aucune revendiquee (mesures relues ; r32-revision-humaine-sons distincte)"}

    # ------------------------------------------------ pièce moteur, 3 stems
    document = _freely_generated_document()
    parts = [
        {"part_id": "flute_1", "instrument_key": "flute", "voices": ["soprano"]},
        {"part_id": "alto_1", "instrument_key": "viola", "voices": ["alto"]},
        {"part_id": "cello_1", "instrument_key": "violoncello", "voices": ["tenor", "bass"]},
    ]
    distributed = instrumental_distribution(document, parts)
    stem_dir = TMP / "moteur-stems"
    rep_rendu = render_document_stems(distributed.document, stem_dir, seed=SEED,
                                      sample_rate=SR, mix=False)
    stems_sha_avant = {p["part_id"]: p["sha256"] for p in rep_rendu["pistes"]}
    checks["stems_rendus"] = rep_rendu["compteurs"]["parties_rendues"] == 3
    checks["rendering_cretes_avant_ecretement_tracees"] = all(
        (p.get("synthese") or {}).get("pic_avant_ecretement") is not None
        and "depasse_plafond_avant_ecretement" in (p.get("synthese") or {})
        for p in rep_rendu["pistes"])
    items = _stem_items(rep_rendu)

    # Graphe neutre (réglages par défaut tracés explicitement)
    graphe_neutre = MixGraph.from_stems(items, channels=2)
    rep_neutre = mix_graph(graphe_neutre, TMP / "mix-neutre.wav")
    synthesis["mix_neutre"] = _slim(rep_neutre)
    checks["mix_neutre_mesure"] = (
        rep_neutre["mesures_finales"]["pic"] > 0
        and rep_neutre["loudness"].startswith("aucun objectif")
        and len(rep_neutre["pistes"]) == 3
        and all(p["mesures"]["entree"]["frames"] == rep_neutre["frames"]
                for p in rep_neutre["pistes"]))

    # Graphe ajusté : gains/pan/fondus + réverbération bornée sur alto_1
    graphe_ajuste = MixGraph.from_stems(items, settings={
        "flute_1": {"gain_db": -3.0, "pan": -0.4,
                    "fade": {"in_seconds": 0.05, "out_seconds": 0.1, "curve": "cosinus"}},
        "alto_1": {"gain_db": 0.0, "pan": 0.0,
                   "reverb": {"wet": 0.25, "decay": 0.6, "pre_delay_ms": 10.0, "damping": 0.3}},
        "cello_1": {"gain_db": 2.0, "pan": 0.5,
                    "fade": {"in_seconds": 0.0, "out_seconds": 0.2, "curve": "lineaire"}},
    }, channels=2)
    (TMP / "graphe-ajuste.json").write_text(graphe_ajuste.to_json(), encoding="utf-8")
    rep_ajuste = mix_graph(graphe_ajuste, TMP / "mix-ajuste.wav")
    synthesis["mix_ajuste"] = _slim(rep_ajuste)
    checks["avant_apres_mesures_differentes"] = (
        rep_ajuste["mesures_finales"]["pic"] != rep_neutre["mesures_finales"]["pic"]
        and rep_ajuste["mesures_finales"]["rms"] != rep_neutre["mesures_finales"]["rms"])
    by_track = {p["track_id"]: p for p in rep_ajuste["pistes"]}
    checks["gain_applique_mesure"] = (
        abs(by_track["flute_1"]["mesures"]["apres_gain_pan"]["pic"]
            - by_track["flute_1"]["mesures"]["apres_fondu"]["pic"]
            * (10 ** (-3.0 / 20.0)) * 0.7071067811865476) < 0.05)  # pan -0.4 : canal max ~0.86, tolérance large
    checks["effet_mesure_stade_present"] = (
        by_track["alto_1"]["mesures"]["apres_effet"] is not None
        and by_track["alto_1"]["mesures"]["apres_effet"]["rms"]
        != by_track["alto_1"]["mesures"]["apres_fondu"]["rms"])
    checks["graphe_serialise_relu"] = (
        MixGraph.from_dict(json.loads((TMP / "graphe-ajuste.json").read_text()))
        == graphe_ajuste)

    # Déterminisme + relecture JSON
    rep_ajuste2 = mix_graph(graphe_ajuste, TMP / "mix-ajuste-bis.wav")
    graphe_relu = MixGraph.from_json((TMP / "graphe-ajuste.json").read_text())
    rep_relu = mix_graph(graphe_relu, TMP / "mix-ajuste-relu.wav")
    checks["deterministe_meme_graphe"] = (
        rep_ajuste["sortie"]["sha256"] == rep_ajuste2["sortie"]["sha256"]
        == rep_relu["sortie"]["sha256"]
        and rep_ajuste["graphe_sha256"] == rep_relu["graphe_sha256"])
    stems_sha_apres = {p["part_id"]: hashlib.sha256(Path(p["fichier"]).read_bytes()).hexdigest()
                       for p in rep_rendu["pistes"]}
    checks["stems_inchanges_par_mixage"] = stems_sha_avant == stems_sha_apres

    # Modification sans régénérer le symbolique : un réglage du graphe relu
    graphe_modifie = graphe_relu.with_track_changes("cello_1", gain_db=-6.0)
    rep_modifie = mix_graph(graphe_modifie, TMP / "mix-modifie.wav")
    checks["reglage_modifie_sans_rerendu"] = (
        rep_modifie["sortie"]["sha256"] != rep_relu["sortie"]["sha256"]
        and {p["part_id"]: p["sha256"] for p in rep_rendu["pistes"]} == stems_sha_apres)

    # Clipping : master poussé, puis secours déclaré
    graphe_clip = graphe_neutre.with_master(MasterSettings(gain_db=18.0))
    rep_clip = mix_graph(graphe_clip, TMP / "mix-clip.wav")
    synthesis["mix_clip"] = _slim(rep_clip)
    checks["clipping_signale_non_masque"] = (
        rep_clip["clipping"]["detecte"] is True
        and rep_clip["clipping"]["avant_quantification"] > 0
        and rep_clip["mesures_finales"]["pic"] > 1.0
        and rep_clip["clipping"]["premier_depassement"] is not None
        and (rep_clip["sortie"] or {}).get(
            "echantillons_au_plafond_apres_quantification", 0) > 0)
    graphe_secours = graphe_neutre.with_master(
        MasterSettings(gain_db=18.0, reduce_to_fit=True, headroom_db=1.0))
    rep_secours = mix_graph(graphe_secours, TMP / "mix-secours.wav")
    synthesis["mix_secours"] = _slim(rep_secours)
    checks["secours_pic_declare"] = (
        rep_secours["clipping"]["detecte"] is False
        and rep_secours["reduction_de_pic_declaree"] is not None
        and abs(rep_secours["mesures_finales"]["pic"] - 10 ** (-1.0 / 20.0)) < 1e-4)

    # ------------------------------------------------ pièce réelle libre.mid SATB
    data = LIBRE_MID.read_bytes()
    ppq, raw_notes = decode_notes(data)
    note_events = notes_to_events(raw_notes, ppq)
    by_onset: dict[Fraction, list] = {}
    for e in note_events:
        by_onset.setdefault(e.onset, []).append(e)
    satb_events, occurrences = [], {}
    for onset in sorted(by_onset):
        chord = sorted(by_onset[onset], key=lambda e: e.pitch.midi)
        for rank, e in enumerate(chord):
            role = ("bass", "tenor", "alto", "soprano")[rank] if rank < 4 else "soprano"
            occurrences[e.event_id] = occurrences.get(e.event_id, 0) + 1
            doc_id = e.event_id if occurrences[e.event_id] == 1 else f"{e.event_id}#{occurrences[e.event_id]}"
            satb_events.append({
                "id": doc_id, "pitch": int(e.pitch.midi),
                "start": [onset.numerator, onset.denominator],
                "duration": [e.duration.numerator, e.duration.denominator],
                "voice": role, "clock_id": "score-qn", "source": "libre.mid-decode",
                "velocity": 64})
    libre_doc = MusicalDocument(payload={
        "document_id": "libre-mid-mixage-validation", "clock_id": "score-qn",
        "ticks_per_quarter": ppq, "events": satb_events})
    satb_parts = [
        {"part_id": "soprano_1", "instrument_key": "flute", "voices": ["soprano"]},
        {"part_id": "alto_1", "instrument_key": "viola", "voices": ["alto"]},
        {"part_id": "tenor_1", "instrument_key": "violoncello", "voices": ["tenor"]},
        {"part_id": "bass_1", "instrument_key": "double_bass", "voices": ["bass"]},
    ]
    libre_dist = instrumental_distribution(libre_doc, satb_parts)
    rep_libre_rendu = render_document_stems(libre_dist.document, TMP / "libre-stems",
                                            seed=SEED, sample_rate=SR, mix=False)
    graphe_libre = MixGraph.from_stems(_stem_items(rep_libre_rendu), settings={
        "soprano_1": {"gain_db": -2.0, "pan": -0.3},
        "alto_1": {"gain_db": 0.0, "pan": -0.1,
                   "reverb": {"wet": 0.2, "decay": 0.5, "pre_delay_ms": 0.0, "damping": 0.2}},
        "bass_1": {"gain_db": 1.0, "pan": 0.2,
                   "fade": {"in_seconds": 0.05, "out_seconds": 0.05}},
    }, channels=2)
    rep_libre = mix_graph(graphe_libre, TMP / "libre-mix.wav")
    synthesis["cas_libre_mid"] = {
        "notes_decodees": len(raw_notes), "evenements": len(note_events),
        "stems_rendus": rep_libre_rendu["compteurs"]["parties_rendues"],
        "mix": _slim(rep_libre)}
    checks["libre_mid_mix_4_pistes"] = (
        rep_libre_rendu["compteurs"]["parties_rendues"] == 4
        and len(rep_libre["pistes"]) == 4
        and rep_libre["mesures_finales"]["pic"] > 0.05)

    # ------------------------------------------------ cas d'échec nommés
    def _expect_valueerror(fn) -> bool:
        try:
            fn()
        except ValueError:
            return True
        return False

    checks["gain_hors_bornes_refuse"] = _expect_valueerror(
        lambda: TrackSettings(track_id="x", gain_db=99.0))
    checks["pan_hors_bornes_refuse"] = _expect_valueerror(
        lambda: TrackSettings(track_id="x", pan=2.0))
    checks["graphe_vide_refuse"] = _expect_valueerror(
        lambda: MixGraph.from_stems([]))
    # fondu trop long sur stem en mémoire (1 s à 1000 Hz)
    petit = MixGraph(
        tracks=(TrackSettings(track_id="a", fade=FadeSettings(in_seconds=0.9)),),
        sources={"a": "memoire://a"}, channels=1)
    checks["fondu_trop_long_refuse"] = _expect_valueerror(
        lambda: mix_graph(petit, stems={"a": (np.ones((1000, 1)), 1000, 1)}))
    # fréquences incohérentes
    deux = MixGraph(
        tracks=(TrackSettings(track_id="a"), TrackSettings(track_id="b")),
        sources={"a": "memoire://a", "b": "memoire://b"}, channels=1)
    checks["frequences_incoherentes_refusees"] = _expect_valueerror(
        lambda: mix_graph(deux, stems={
            "a": (np.ones((100, 1)) * 0.1, 1000, 1),
            "b": (np.ones((100, 1)) * 0.1, 2000, 1)}))
    synthesis["cas_echecs"] = {
        "gain_hors_bornes": checks["gain_hors_bornes_refuse"],
        "fondu_trop_long": checks["fondu_trop_long_refuse"],
        "frequences_incoherentes": checks["frequences_incoherentes_refusees"],
        "graphe_vide": checks["graphe_vide_refuse"]}

    synthesis["checks"] = checks
    synthesis["wall_seconds"] = round(time.monotonic() - started, 2)
    synthesis["limites"] = [
        "Comparaison avant/après par mesures (pic/RMS par étage) : aucune écoute humaine "
        "(r32-revision-humaine-sons distincte), aucun loudness (ni LUFS), aucun effet "
        "qualifié de réaliste : réverbération algorithmique bornée à délais fixes.",
        "Pièce moteur : 3 stems déclarés sr 22050 (bornes de validation) ; pièce réelle "
        "libre.mid : 32 notes, SATB déclaré, tempo absent (défaut 120 BPM du rendu amont).",
        "Le mix historique de render_document_stems (tanh + normalisation pic 0.9 déclarée) "
        "reste inchangé ; le mixage ajusté passe par anamu.mixdown sans régénérer les stems.",
    ]

    OUTDIR.mkdir(parents=True, exist_ok=True)
    (OUTDIR / "synthese.json").write_text(
        json.dumps(synthesis, ensure_ascii=False, indent=2), encoding="utf-8")
    lines = [
        "# R32 — Mixage et effets simples : synthèse",
        "",
        f"- Mix neutre (3 stems moteur) : pic final {synthesis['mix_neutre']['pic_final']}, "
        f"RMS {synthesis['mix_neutre']['rms_final']}, clipping {synthesis['mix_neutre']['clipping_detecte']}.",
        f"- Mix ajusté (gain −3 dB/pan −0,4/fondu flûte ; réverb alto ; +2 dB/pan +0,5 violoncelle) : "
        f"pic {synthesis['mix_ajuste']['pic_final']}, RMS {synthesis['mix_ajuste']['rms_final']} — "
        f"avant/après mesurés : {checks['avant_apres_mesures_differentes']}.",
        f"- Clipping master +18 dB : détecté={synthesis['mix_clip']['clipping_detecte']}, "
        f"échantillons > ±1 : {synthesis['mix_clip']['avant_quantification']}, "
        f"pic rapporté {synthesis['mix_clip']['pic_final']} (jamais masqué).",
        f"- Secours déclaré (headroom 1 dB) : pic {synthesis['mix_secours']['pic_final']}, "
        f"réduction tracée : {synthesis['mix_secours']['reduction_de_pic_declaree']}.",
        f"- Déterminisme (même graphe, relecture JSON) : {checks['deterministe_meme_graphe']} ; "
        f"réglage modifié sans re-rendu : {checks['reglage_modifie_sans_rerendu']}.",
        f"- Pièce réelle libre.mid : 4 stems SATB mixés, pic {synthesis['cas_libre_mid']['mix']['pic_final']}.",
        f"- Contrôles : {checks}.",
        "",
        "Limites : " + " ".join(synthesis["limites"]),
        "",
        "Aucune écoute humaine, aucun objectif de loudness ; le dépassement éventuel est "
        "mesuré et rapporté, jamais écrêté en cachette.",
    ]
    (OUTDIR / "synthese.md").write_text("\n".join(lines), encoding="utf-8")

    if not args.keep:
        import shutil
        shutil.rmtree(TMP, ignore_errors=True)
    return 0 if all(checks.values()) else 1


if __name__ == "__main__":
    raise SystemExit(main())
