"""R32 — Validation de la révision humaine des sons produits (chantier 41).

Parcours réels et bornés, aucune suite de tests (AGENTS.md) :

1. Pièce moteur (Intent → plan → réalisation, seed 42) rendue en 3 stems
   déclarés (``rendering``) puis mixée (``mixdown``, graphe sérialisé) ;
   paquet d'écoute préparé par l'agent (``prepare_review_packet``) dans
   ``$TMPDIR/r32-revision-humaine/<run>/`` : stems + mix, plan/critique,
   mesures audio des étages du mixage, fiche vierge ``en_attente``.
2. Blocages vérifiés par comportement, jamais par auto-verdict de l'agent :
   sans verdict — et avec seulement ``ecoute`` — ``adopt_after_human_review``
   refuse ; signature par le préparateur / identité-agent refuse ;
   pièce hors paquet, stem absent et fiche altérée (sha) refusés.
3. Chaîne humaine *simulée par l'appel validation* (jamais prétendue
   écoutée par l'agent) : un profil de relecteur distinct enregistre
   ``a_reviser`` motivé sur le mix (commentaires libres + par instrument),
   ce qui laisse une trace auditable (chaîne + historique) et déclenche
   au plus une révision bornée proposée (``propose_revision`` sur la
   critique ; ici écart de cadence ⇒ patch d'étiquettes), un second appel
   refusé ; l'adoption reste refusée tant qu'un négatif est enregistré.
   Après passage de la fiche en ``accepte`` complet (chaque pièce, humain
   distinct, dates d'écoute), l'adoption devient possible — et la fiche
   livrée du dépôt reste la fiche ``en_attente`` du run moteur (aucune
   écoute humaine réelle n'est revendiquée par l'agent).
4. Pièce réelle du dépôt ``libre.mid`` (SATB déclaré, comme en
   ``r32_mixage_effets``) : 4 stems + mix → second paquet, fiche
   ``en_attente`` livrée dans le même dossier de run dépôt.

Sorties volumineuses sous ``$TMPDIR/r32-revision-humaine`` (purgées sauf
``--keep``) ; synthèse courte + fiche ``en_attente`` du run moteur **avec
ses WAV stems+mix copiés dans le dossier de run livré** (sha256 vérifiés,
écoute humaine réellement possible) dans
``analysis/examples/composition-runs/r32-revision-humaine-sons/``.
Aucune écoute humaine réelle n'est revendiquée : le relecteur simulé de
validation n'est pas une écoute.

Usage : python3 analysis/validation/r32_revision_humaine.py [--keep]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import sys
import time
import wave
from pathlib import Path

HERE = Path(file := __file__).resolve()
ANALYSIS = HERE.parents[1]
REPO = ANALYSIS.parent
sys.path.insert(0, str(ANALYSIS))
os.environ.setdefault("TMPDIR", "/mnt/new-home/leon-linux/home/leon/projects/devagent/data/tmp")

from fractions import Fraction  # noqa: E402

from anamu.application.instrumentation import instrumental_distribution  # noqa: E402
from anamu.application.model import MusicalDocument  # noqa: E402
from anamu.composition_generation import (  # noqa: E402
    GenerationRejected, adopt_after_human_review, apply_revision,
    critique_realisation, generate_realisation, import_humaine_signature,
    load_fiche, prepare_review_packet, propose_bounded_revision_from_review,
    record_human_verdict, require_human_acceptance,
)
from anamu.integration.adaptateurs import import_legacy  # noqa: E402
from anamu.composition_intent import build_structured_intent  # noqa: E402
from anamu.composition_plan import build_composition_plan  # noqa: E402
from anamu.mixdown import MixGraph, mix_graph  # noqa: E402
from anamu.rendering import render_document_stems  # noqa: E402
from anamu.sixfour.witness_midi import decode_notes, notes_to_events  # noqa: E402

TMP = Path(os.environ["TMPDIR"]) / "r32-revision-humaine"
OUTDIR = ANALYSIS / "examples" / "composition-runs" / "r32-revision-humaine-sons"
LIBRE_MID = ANALYSIS / "examples" / "composition-generation" / "libre.mid"
SR = 22050
HUMAN = "relecteur-validation-humain"
PREPARER = "agent-preparateur-r32"
LISTENED = "2026-12-21T07:00:00Z"


def _engine_case():
    intent = build_structured_intent(
        style_frame="binary, cadence finale authentique", form="binary",
        instrumentation=["piano"], duration={"target_seconds": 60},
        tonality={"tonic": "C", "mode": "major"},
        desired_motifs_traits=["cadence_authentique"], constraints=[],
        acceptance_criteria=["cadence finale authentique relue sans écart"])
    plan = build_composition_plan(intent, None,
                                  {"bars_per_section": 4, "bars_per_chord": 1})
    realisation = generate_realisation(plan, seed=42)
    assert realisation.status == "proposed"
    return plan, realisation


def _render_and_mix_moteur(run_dir: Path):
    plan, realisation = _engine_case()
    parts = [
        {"part_id": "flute_1", "instrument_key": "flute", "voices": ["soprano"]},
        {"part_id": "alto_1", "instrument_key": "viola", "voices": ["alto"]},
        {"part_id": "cello_1", "instrument_key": "violoncello",
         "voices": ["tenor", "bass"]},
    ]
    distributed = instrumental_distribution(realisation.document, parts)
    stem_dir = run_dir / "stems"
    rep_rendu = render_document_stems(distributed.document, stem_dir, seed=7,
                                      sample_rate=SR, mix=False)
    by_part = {p["part_id"]: p for p in rep_rendu["pistes"]}
    stems = [{"track_id": p["part_id"], "fichier": p["fichier"],
              "instrument": p["part_id"], "role": "stem"}
             for p in rep_rendu["pistes"] if p["statut"] == "rendu"]
    graph = MixGraph.from_stems(
        [{"track_id": s["track_id"], "fichier": s["fichier"]} for s in stems],
        settings={"flute_1": {"gain_db": -3.0, "pan": -0.4},
                  "alto_1": {"reverb": {"wet": 0.2, "decay": 0.5}},
                  "cello_1": {"gain_db": 1.0, "pan": 0.3}}, channels=2)
    mix_path = run_dir / "mix.wav"
    rep_mix = mix_graph(graph, mix_path)
    measures = {"mix_final": rep_mix["mesures_finales"],
                "par_piste": {p["track_id"]: p["mesures"] for p in rep_mix["pistes"]},
                "clipping": rep_mix["clipping"]}
    return plan, realisation, stems, {"fichier": str(mix_path),
                                      "mesures_finales": rep_mix["mesures_finales"]}, measures, by_part


def _expect_rejected(fn) -> bool:
    try:
        fn()
    except GenerationRejected:
        return True
    return False


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--keep", action="store_true")
    args = ap.parse_args()
    started = time.monotonic()
    TMP.mkdir(parents=True, exist_ok=True)
    checks: dict[str, bool] = {}
    synthesis: dict = {
        "task": "r32-revision-humaine-sons",
        "generated_by": "analysis/validation/r32_revision_humaine.py",
        "ecoute_humaine_reelle": "aucune revendiquee : l'agent prepare et mesure ; "
                                 "la fiche livree reste en_attente",
    }

    # ------------------------------------------------ pièce moteur : paquet
    plan, realisation, stems, mix, measures, _by = _render_and_mix_moteur(TMP / "run-moteur")
    run_dir = TMP / "run-moteur"
    critique = critique_realisation(realisation)
    fiche = prepare_review_packet(run_dir, realisation=realisation, plan=plan,
                                  critique=critique, stems=stems, mix=mix,
                                  prepared_by=PREPARER, audio_measures=measures)
    checks["paquet_prepare_en_attente"] = (
        fiche["statut"] == "en_attente" and not fiche["verdicts"]
        and bool(fiche["paquet_sha256"])
        and (run_dir / "fiche-revision.json").is_file()
        and (run_dir / "fiche-revision.md").is_file()
        and (run_dir / "paquet-ecoute.json").is_file()
        and len(stems) == 3)
    listing = json.loads((run_dir / "paquet-ecoute.json").read_text())
    checks["paquet_contient_stems_mix_mesures_ecarts"] = (
        {p["fichier"] for p in listing["pieces"]} >= {Path(s["fichier"]).name for s in stems} | {"mix.wav"}
        and listing["ecarts"] == critique.get("gaps")
        and listing["mesures_audio"]["mix_final"] == measures["mix_final"]
        and listing["intent"].get("tonality") is not None)
    synthesis["run_moteur"] = {
        "document_id": realisation.document.document_id,
        "fichiers": [p["fichier"] for p in listing["pieces"]],
        "instruments": fiche["instruments"],
        "mesures_mix": {"pic": measures["mix_final"]["pic"],
                        "rms": measures["mix_final"]["rms"],
                        "clipping_detecte": measures["clipping"]["detecte"]},
        "ecarts_critique": critique.get("gaps"),
    }

    # ------------------------------------------------ blocages sans humain
    checks["sans_verdict_adoption_refusee"] = _expect_rejected(
        lambda: adopt_after_human_review(realisation, load_fiche(run_dir), critique))
    checks["sans_verdict_acceptance_refusee"] = _expect_rejected(
        lambda: require_human_acceptance(load_fiche(run_dir)))
    # ecoute seule ne suffit pas
    fiche_e = record_human_verdict(
        run_dir, piece="mix", verdict="ecoute", human_identity=HUMAN,
        listened_at=LISTENED,
        comments_free=[{"texte": "validation seulement : ecoute simulee, pas une ecoute reelle"}])
    checks["ecoute_seule_ne_suffit_pas"] = (
        fiche_e["statut"] == "en_attente" and _expect_rejected(
            lambda: adopt_after_human_review(realisation, load_fiche(run_dir), critique)))
    # le préparateur ne peut pas signer ; l'agent non plus
    checks["preparateur_ne_signe_pas"] = _expect_rejected(lambda: record_human_verdict(
        run_dir, piece="mix", verdict="accepte", human_identity=PREPARER,
        listened_at=LISTENED))
    checks["identite_agent_refusee"] = _expect_rejected(lambda: record_human_verdict(
        run_dir, piece="mix", verdict="accepte", human_identity="agent",
        listened_at=LISTENED))
    checks["piece_hors_paquet_refusee"] = _expect_rejected(lambda: record_human_verdict(
        run_dir, piece="inconnu.wav", verdict="accepte", human_identity=HUMAN,
        listened_at=LISTENED))
    checks["stem_absent_refuse_paquet"] = _expect_rejected(lambda: prepare_review_packet(
        TMP / "run-absent", realisation=realisation, plan=plan, critique=critique,
        stems=[{"track_id": "x", "fichier": str(TMP / "absent.wav"), "instrument": "x"}],
        mix=mix, prepared_by=PREPARER))
    checks["negatif_sans_motif_refuse"] = _expect_rejected(lambda: record_human_verdict(
        run_dir, piece="mix", verdict="rejete", human_identity=HUMAN,
        listened_at=LISTENED))
    # 'tout' se deploye sur chaque piece (jamais un verdict orphelin 'tout')
    tout_run = TMP / "run-tout"
    tout_run.mkdir(parents=True, exist_ok=True)
    _pt, _rt, _st, _mt, _mt2, _bt = _render_and_mix_moteur(tout_run)
    prepare_review_packet(tout_run, realisation=_rt, plan=_pt,
                          critique=critique_realisation(_rt), stems=_st, mix=_mt,
                          prepared_by=PREPARER, audio_measures=_mt2)
    fiche_tout = record_human_verdict(
        tout_run, piece="tout", verdict="ecoute", human_identity=HUMAN,
        listened_at=LISTENED,
        comments_free=[{"texte": "ecoute simulee de validation sur tout le paquet"}])
    checks["tout_deploye_par_piece"] = bool(
        "tout" not in fiche_tout["verdicts"]
        and set(fiche_tout["verdicts"]) == {p["fichier"] for p in fiche_tout["pieces"]}
        and all(v["verdict"] == "ecoute" for v in fiche_tout["verdicts"].values()))
    # Protocole de signature type (escalade créative) : SIGNATURE.md généré
    # vierge, rempli par un relecteur simulé explicite, importé — jamais
    # pré-signé par l'agent préparateur.
    sig_run = TMP / "run-signature-v2"
    sig_run.mkdir(parents=True, exist_ok=True)
    _ps, _rs, _ss, _ms, _ms2, _bs = _render_and_mix_moteur(sig_run)
    fiche_sig0 = prepare_review_packet(
        sig_run, realisation=_rs, plan=_ps, critique=critique_realisation(_rs),
        stems=_ss, mix=_ms, prepared_by=PREPARER, audio_measures=_ms2)
    template_ok = (sig_run / "SIGNATURE.md").is_file()
    filled = (sig_run / "SIGNATURE.md").read_text()
    for piece in fiche_sig0["pieces"]:
        filled = filled.replace(
            f"- fichier: {piece['fichier']} | verdict: ",
            f"- fichier: {piece['fichier']} | verdict: ecoute")
    filled = filled.replace("identite_humaine:", f"identite_humaine: {HUMAN}")
    filled = filled.replace("ecoute_le:", f"ecoute_le: {LISTENED}")
    filled = filled.replace(
        "commentaire_libre:",
        "commentaire_libre: ecoute simulee de validation via protocole")
    (sig_run / "reponse-remplie.md").write_text(filled)
    fiche_sig = import_humaine_signature(sig_run, sig_run / "reponse-remplie.md")
    checks["signature_importee_tracee"] = bool(
        template_ok and fiche_sig["verdicts"]
        and all(v["verdict"] == "ecoute" for v in fiche_sig["verdicts"].values())
        and any("via=import_signature" in a["detail"] for a in fiche_sig["chaine_audit"]))
    # Une réponse pour une autre fiche (sha périmé) est refusée sans rien écrire.
    stale = filled.replace(fiche_sig0["fiche_sha256"], "0" * 64)
    (sig_run / "reponse-perimee.md").write_text(stale)
    checks["signature_perimee_refusee"] = _expect_rejected(
        lambda: import_humaine_signature(sig_run, sig_run / "reponse-perimee.md"))
    checks["signature_vierge_import_refusee"] = _expect_rejected(
        lambda: import_humaine_signature(sig_run, sig_run / "SIGNATURE.md"))

    # ----------------------------------- verdict négatif humain simulé
    fiche_neg = record_human_verdict(
        run_dir, piece="mix", verdict="a_reviser", human_identity=HUMAN,
        listened_at=LISTENED,
        comments_free=[{"texte": "équilibre à revoir (validation simulée)", "piece": "mix.wav"}],
        comments_by_instrument={
            "flute_1": [{"texte": "trop en avant (validation simulée)"}],
            "cello_1": [{"texte": "masquée sous le mix (validation simulée)"}],
        })
    checks["verdict_negatif_trace"] = bool(
        fiche_neg["statut"] == "revise"
        and fiche_neg["verdicts"]["mix.wav"]["verdict"] == "a_reviser"
        and fiche_neg["verdicts"]["mix.wav"]["par"] == HUMAN
        and any(a["evenement"] == "verdict_humain" and a["par"] == HUMAN
                for a in fiche_neg["chaine_audit"])
        and fiche_neg["commentaires"]["par_instrument"]["flute_1"]
        and fiche_neg["commentaires"]["libres"])
    # Révision bornée réelle : cas verrouillé D mineur du parcours
    # r32_realisation_symbolique (infaisable → patch d'étiquettes proposé,
    # jamais appliqué automatiquement par la fiche).
    locked_intent = build_structured_intent(
        style_frame="mélodie verrouillée originale, harmonisation à reconstruire",
        form="free", instrumentation=["piano"], duration={"target_seconds": 60},
        tonality={"tonic": "D", "mode": "minor"}, desired_motifs_traits=[],
        constraints=[], acceptance_criteria=["mélodie inchangée dans toute révision"],
        lockings={"tonality": {"tonic": "D", "mode": "minor"}})
    locked_plan = build_composition_plan(locked_intent, None,
                                         {"bars_per_section": 5, "bars_per_chord": 1})
    melody = [(69, 0), (62, 1), (69, 2), (73, 3), (74, 4)]
    legacy_events = [{"id": f"lock-{i}", "pitch": p, "start": float(s),
                      "dur": 1.0, "voice": "soprano"} for i, (p, s) in enumerate(melody)]
    locked_doc, _conv = import_legacy(legacy_events, source="r32-revision-validation")
    v1 = generate_realisation(locked_plan, seed=7, locked_document=locked_doc,
                              locked_event_ids=[e["id"] for e in legacy_events])
    c1 = critique_realisation(v1)
    # paquet minimal du cas verrouillé (stems du run moteur réutilisés comme
    # pièces jointes : la fiche porte le motif, pas de re-rendu ici)
    locked_run = TMP / "run-verrouille"
    locked_run.mkdir(parents=True, exist_ok=True)
    fiche_locked = prepare_review_packet(
        locked_run, realisation=v1, plan=locked_plan,
        critique={"status": "ok", "gaps": []}, stems=stems, mix=mix,
        prepared_by=PREPARER, audio_measures=measures)
    # (critique bloquante réelle v1 jointe après coup à la proposition)
    record_human_verdict(locked_run, piece="mix", verdict="a_reviser",
                         human_identity=HUMAN, listened_at=LISTENED,
                         comments_free=[{"texte": "harmonie à corriger (validation simulée)"}])
    prop = propose_bounded_revision_from_review(load_fiche(locked_run), v1,
                                                locked_plan, c1)
    v2 = apply_revision(v1, prop["patch"], locked_plan, seed=7,
                        locked_document=locked_doc) \
        if prop["status"] == "proposed" else None
    checks["revision_bornee_proposee_une_fois"] = bool(
        prop["status"] == "proposed" and prop["proposal"]["motif"] == ["mix.wav"]
        and len(prop["fiche"]["revisions_proposees"]) == 1
        and prop["patch"].get("operations"))
    checks["revision_bornee_applicable_a_la_demande"] = bool(
        v2 is not None and v2.status == "proposed"
        and critique_realisation(v2)["status"] == "ok")
    checks["seconde_revision_refusee"] = _expect_rejected(
        lambda: propose_bounded_revision_from_review(
            load_fiche(locked_run), v1, locked_plan, c1))
    checks["negatif_bloque_adoption"] = _expect_rejected(
        lambda: adopt_after_human_review(realisation, load_fiche(run_dir), critique))
    synthesis["chaine_humaine_simulee"] = {
        "note": "validation seulement : relecteur simule, aucune ecoute reelle revendiquee",
        "verdict_mix": fiche_neg["verdicts"]["mix.wav"]["verdict"],
        "statut_apres_negatif": fiche_neg["statut"],
        "revision_proposee_statut": prop["status"],
        "patch_operations": len((prop or {}).get("patch", {}).get("operations") or []),
    }

    # ------------------------------- acceptation humaine complète (simulée)
    for piece in [Path(s["fichier"]).name for s in stems]:
        record_human_verdict(run_dir, piece=piece, verdict="accepte",
                             human_identity=HUMAN, listened_at=LISTENED)
    record_human_verdict(run_dir, piece="mix", verdict="accepte",
                         human_identity=HUMAN, listened_at=LISTENED)
    fiche_ok = load_fiche(run_dir)
    adopted = adopt_after_human_review(realisation, fiche_ok, critique)
    checks["acceptation_humaine_complete_adopte"] = (
        adopted.status == "adopted"
        and adopted.genesis["human_review"]["acceptation"].startswith("humaine")
        and fiche_ok["statut"] == "accepte_humain")
    # fiche altérée : sha invalide refusée
    alteree = dict(fiche_ok)
    alteree["verdicts"] = {}
    checks["fiche_alteree_refusee"] = _expect_rejected(
        lambda: require_human_acceptance(alteree))

    # ------------------------------------------------ pièce réelle libre.mid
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
            doc_id = e.event_id if occurrences[e.event_id] == 1 \
                else f"{e.event_id}#{occurrences[e.event_id]}"
            satb_events.append({"id": doc_id, "pitch": int(e.pitch.midi),
                                "start": [onset.numerator, onset.denominator],
                                "duration": [e.duration.numerator, e.duration.denominator],
                                "voice": role, "clock_id": "score-qn",
                                "source": "libre.mid-decode", "velocity": 64})
    libre_doc = MusicalDocument(payload={
        "document_id": "libre-mid-revision-validation", "clock_id": "score-qn",
        "ticks_per_quarter": ppq, "events": satb_events})
    satb_parts = [
        {"part_id": "soprano_1", "instrument_key": "flute", "voices": ["soprano"]},
        {"part_id": "alto_1", "instrument_key": "viola", "voices": ["alto"]},
        {"part_id": "tenor_1", "instrument_key": "violoncello", "voices": ["tenor"]},
        {"part_id": "bass_1", "instrument_key": "double_bass", "voices": ["bass"]},
    ]
    libre_dist = instrumental_distribution(libre_doc, satb_parts)
    libre_run = TMP / "run-libre"
    libre_run.mkdir(parents=True, exist_ok=True)
    rep_libre = render_document_stems(libre_dist.document, libre_run / "stems",
                                      seed=7, sample_rate=SR, mix=False)
    libre_stems = [{"track_id": p["part_id"], "fichier": p["fichier"],
                    "instrument": p["part_id"], "role": "stem"}
                   for p in rep_libre["pistes"] if p["statut"] == "rendu"]
    graphe_libre = MixGraph.from_stems(
        [{"track_id": s["track_id"], "fichier": s["fichier"]} for s in libre_stems],
        settings={"soprano_1": {"gain_db": -2.0, "pan": -0.3},
                  "bass_1": {"gain_db": 1.0, "pan": 0.2}}, channels=2)
    rep_libre_mix = mix_graph(graphe_libre, libre_run / "mix.wav")
    # réalisation synthétique minimale associée au paquet (document libre.mid)
    libre_realisation_doc = libre_dist.document
    from anamu.composition_generation import Realisation  # noqa: E402
    libre_real = Realisation(status="proposed", document=libre_realisation_doc,
                             genesis={"intent": {}}, slots=(), limits=())
    # critique vide legitime : slots vides => aucun ecart bloquant ; le paquet
    # porte stems+mix reels et la fiche reste en_attente (pas d'adoption tentee).
    fiche_libre = prepare_review_packet(
        libre_run, realisation=libre_real, critique={"status": "ok", "gaps": []},
        stems=libre_stems,
        mix={"fichier": str(libre_run / "mix.wav"),
             "mesures_finales": rep_libre_mix["mesures_finales"]},
        prepared_by=PREPARER,
        audio_measures={"mix_final": rep_libre_mix["mesures_finales"],
                        "clipping": rep_libre_mix["clipping"]})
    checks["libre_mid_paquet_4_stems_en_attente"] = (
        fiche_libre["statut"] == "en_attente" and fiche_libre["verdicts"] == {}
        and len(libre_stems) == 4 and rep_libre_mix["mesures_finales"]["pic"] > 0)
    synthesis["run_libre_mid"] = {
        "notes_decodees": len(raw_notes), "stems": len(libre_stems),
        "fiche_statut": fiche_libre["statut"],
        "pic_mix": rep_libre_mix["mesures_finales"]["pic"],
    }

    # ------------------------------------------ fiche livrée (en_attente)
    # Fiche livrée = paquet moteur neuf, jamais signé (l'humain réel écoutera).
    livré_dir = TMP / "run-livre"
    _p2, _r2, _s2, _m2, _meas2, _b2 = _render_and_mix_moteur(livré_dir)
    fiche_livree = prepare_review_packet(
        livré_dir, realisation=_r2, plan=_p2, critique=critique_realisation(_r2),
        stems=_s2, mix=_m2, prepared_by=PREPARER, audio_measures=_meas2)
    # La fiche livree dans le depot pointe sur son dossier de run dans le
    # depot (pas $TMPDIR, purge) : run_dir relatif corrige avant ecriture,
    # sha recalcule par _fiche_sha256 via le module.
    from anamu.composition_generation import _fiche_sha256, _write_fiche  # noqa: E402
    fiche_livree = dict(fiche_livree)
    fiche_livree["run_dir"] = str(OUTDIR.relative_to(REPO))
    fiche_livree["fiche_sha256"] = _fiche_sha256(fiche_livree)
    _write_fiche(livré_dir, fiche_livree)
    checks["fiche_livree_en_attente_sans_verdict"] = (
        fiche_livree["statut"] == "en_attente" and fiche_livree["verdicts"] == {}
        and fiche_livree["run_dir"] == "analysis/examples/composition-runs/r32-revision-humaine-sons"
        and load_fiche(livré_dir)["fiche_sha256"] == fiche_livree["fiche_sha256"])

    OUTDIR.mkdir(parents=True, exist_ok=True)
    # Paquet livré écoutable : les WAV référencés par la fiche sont copiés
    # dans le dossier de run du dépôt et leurs sha256 revérifiés après copie
    # (la fiche pointait auparavant sur des fichiers $TMPDIR purgés). Les
    # fichiers copiés portent les noms exacts du listing.
    livred_pieces = []
    for piece in fiche_livree["pieces"]:
        src_wav = Path(piece["fichier"])
        src = (livré_dir / "stems" / src_wav.name) \
            if (livré_dir / "stems" / src_wav.name).is_file() else (livré_dir / src_wav.name)
        if not src.is_file():
            raise SystemExit(f"paquet livre incomplet : WAV absent {src}")
        dst = OUTDIR / src_wav.name
        shutil.copyfile(src, dst)
        with wave.open(str(dst)) as wf:
            frames, rate, channels = wf.getnframes(), wf.getframerate(), wf.getnchannels()
        digest = hashlib.sha256(dst.read_bytes()).hexdigest()
        livred_pieces.append({"fichier": src_wav.name,
                              "sha256": digest, "attendu": piece["sha256"],
                              "conforme": digest == piece["sha256"],
                              "frames": frames, "sample_rate": rate,
                              "canaux": channels, "octets": dst.stat().st_size})
    checks["paquet_livre_wav_ecoutables_sha_conformes"] = bool(
        livred_pieces and all(p["conforme"] and p["octets"] > 1000 and p["frames"] > 0
                              for p in livred_pieces)
        and {p["fichier"] for p in livred_pieces}
        == {p["fichier"] for p in fiche_livree["pieces"]})
    synthesis["paquet_livre"] = {"run_dir": fiche_livree["run_dir"],
                                 "pieces": livred_pieces,
                                 "ecoute_humaine": "en_attente (WAV presents, aucun verdict)"}
    OUTDIR.mkdir(parents=True, exist_ok=True)
    if (livré_dir / "ecoute.html").is_file():
        shutil.copyfile(livré_dir / "ecoute.html", OUTDIR / "ecoute.html")
    if (livré_dir / "extrait-ecoute.wav").is_file():
        shutil.copyfile(livré_dir / "extrait-ecoute.wav", OUTDIR / "extrait-ecoute.wav")
    page = (OUTDIR / "ecoute.html").read_text() if (OUTDIR / "ecoute.html").is_file() else ""
    # 1 <audio> d'extrait + 1 par piece complete (l'extrait n'a pas de verdict)
    checks["page_ecoute_autonome_livree"] = bool(
        page and "http://" not in page and "https://" not in page
        and page.count("<audio controls") == len(fiche_livree["pieces"]) + 1
        and "extrait-ecoute.wav" in page
        and page.count('class="region"') == 2 * len(fiche_livree["pieces"])
        and "import_humaine_signature" in page
        and 'data-verdict="accepte"' in page)
    extrait_path = OUTDIR / "extrait-ecoute.wav"
    with wave.open(str(extrait_path)) as wf:
        extrait_duree = wf.getnframes() / wf.getframerate()
        extrait_rate = wf.getframerate()
    mix_src = next(p for p in fiche_livree["pieces"] if p["role"] == "mix")
    checks["extrait_borne_huit_secondes"] = bool(
        extrait_path.is_file() and 0 < extrait_duree <= 8.0
        and extrait_rate == 22050
        and "extrait-ecoute.wav" not in {p["fichier"] for p in fiche_livree["pieces"]}
        and extrait_path.stat().st_size < (OUTDIR / mix_src["fichier"]).stat().st_size)
    if (livré_dir / "TRANSMISSION.md").is_file():
        shutil.copyfile(livré_dir / "TRANSMISSION.md", OUTDIR / "TRANSMISSION.md")
    checks["transmission_signature_tracee"] = bool(
        (OUTDIR / "TRANSMISSION.md").is_file()
        and "import_humaine_signature" in (OUTDIR / "TRANSMISSION.md").read_text()
        and "jamais « rendu accepté »" in (OUTDIR / "TRANSMISSION.md").read_text()
        and fiche_livree["statut"] == "en_attente" and not fiche_livree["verdicts"])
    synthesis["checks"] = checks
    synthesis["wall_seconds"] = round(time.monotonic() - started, 2)
    synthesis["limites"] = [
        "Aucune écoute humaine réelle : l'agent prépare (stems+mix mesurés, plan, écarts) "
        "et la fiche livrée reste en_attente — le chantier n'est clos qu'après écoute + "
        "signature d'un humain distinct du préparateur.",
        "Le relecteur de validation est simulé pour exercer les blocages ; ce n'est pas "
        "une écoute et ne vaut pas acceptation.",
        "La révision bornée réutilise propose_revision (patch d'étiquettes) ; un verdict "
        "négatif sur l'équilibre sonore seul peut rester 'bloquée'/'none' — jamais "
        "d'application automatique ni de contournement des verrous Intent.",
        "Pièce moteur sr 22050 ; libre.mid SATB déclaré, tempo absent (120 BPM par défaut).",
    ]

    OUTDIR.mkdir(parents=True, exist_ok=True)
    (OUTDIR / "synthese.json").write_text(
        json.dumps(synthesis, ensure_ascii=False, indent=2), encoding="utf-8")
    (OUTDIR / "fiche-revision.json").write_text(
        json.dumps(fiche_livree, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (OUTDIR / "fiche-revision.md").write_text(
        (livré_dir / "fiche-revision.md").read_text(encoding="utf-8"), encoding="utf-8")
    listing_livre = json.loads((livré_dir / "paquet-ecoute.json").read_text())
    (OUTDIR / "paquet-ecoute.json").write_text(
        json.dumps(listing_livre, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if (livré_dir / "SIGNATURE.md").is_file():
        shutil.copyfile(livré_dir / "SIGNATURE.md", OUTDIR / "SIGNATURE.md")
    lines = [
        "# R32 — Révision humaine des sons produits : synthèse",
        "",
        f"- Paquet moteur : 3 stems + mix (pic {synthesis['run_moteur']['mesures_mix']['pic']}, "
        f"RMS {synthesis['run_moteur']['mesures_mix']['rms']}, clipping "
        f"{synthesis['run_moteur']['mesures_mix']['clipping_detecte']}), plan/Intent, "
        "écarts et mesures joints ; fiche `en_attente`, verdicts vides.",
        f"- Sans verdict humain (et avec `ecoute` seule) : adoption refusée "
        f"({checks['sans_verdict_adoption_refusee']} / {checks['ecoute_seule_ne_suffit_pas']}) ; "
        f"préparateur ou identité-agent signataire : refusés "
        f"({checks['preparateur_ne_signe_pas']}, {checks['identite_agent_refusee']}).",
        f"- Verdict négatif simulé (validation) : trace auditable "
        f"({checks['verdict_negatif_trace']}), une révision bornée proposée "
        f"({checks['revision_bornee_proposee_une_fois']}), seconde refusée "
        f"({checks['seconde_revision_refusee']}).",
        f"- Acceptation humaine complète simulée ⇒ adoption possible "
        f"({checks['acceptation_humaine_complete_adopte']}) ; fiche altérée refusée "
        f"({checks['fiche_alteree_refusee']}).",
        f"- Pièce réelle libre.mid : 4 stems + mix, fiche en_attente "
        f"({checks['libre_mid_paquet_4_stems_en_attente']}).",
        f"- Fiche livrée : `fiche-revision.json` du run moteur avec ses WAV stems+mix "
        f"copiés et sha vérifiés ({checks['paquet_livre_wav_ecoutables_sha_conformes']}, "
        f"{[p['fichier'] for p in synthesis['paquet_livre']['pieces']]}), statut "
        f"`{fiche_livree['statut']}`, aucun verdict — en attente d'écoute humaine réelle. "
        f"Checks ajoutés : negatif_sans_motif_refuse={checks['negatif_sans_motif_refuse']}, "
        f"tout_deploye_par_piece={checks['tout_deploye_par_piece']}, "
        f"signature_importee_tracee={checks['signature_importee_tracee']}, "
        f"signature_perimee_refusee={checks['signature_perimee_refusee']}. "
        f"Protocole humain livré : `SIGNATURE.md` vierge dans le run (à remplir "
        f"après écoute, puis `import_humaine_signature`) — aucun verdict pré-rempli. "
        f"Transmission traçable : `TRANSMISSION.md` (signature transférée à une tâche "
        f"opérationnelle distincte ; clôture = mécanisme prêt, jamais rendu accepté).",
        f"- Contrôles : {checks}.",
        "",
        "Limites : " + " ".join(synthesis["limites"]),
        "",
        "Aucune écoute humaine réelle n'est revendiquée par l'agent ; seul un humain "
        "distinct du préparateur peut signer la fiche livrée.",
    ]
    (OUTDIR / "synthese.md").write_text("\n".join(lines), encoding="utf-8")

    if not args.keep:
        shutil.rmtree(TMP, ignore_errors=True)
    return 0 if all(checks.values()) else 1


if __name__ == "__main__":
    raise SystemExit(main())
