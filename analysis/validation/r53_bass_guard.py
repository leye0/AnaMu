"""Garde-fou r53 — basse gouvernante composée en premier.

Commande unique bornée :

    timeout 600 python3 analysis/validation/r53_bass_guard.py
    timeout 300 python3 analysis/validation/r53_bass_guard.py --countercase

Cas réel (Intent -> plan -> generate_realisation -> MIDI relu en ticks) :
1. ``sources_citees`` — fragments exacts (chemin + heading) des cours
   basse/guitare/batterie et concepts imposés
   (harmony.persistent_bass_support, harmony.modal_bass_center,
   style.walking_bass_ligne, style.riff_rock_basse_pontee) présents au
   fichier cité, avant instanciation.
2. ``ligne_complete_plan_runreport`` — le plan publie la ligne complète par
   mesure (hauteurs, rôle par section pulse/walking/ostinato_riff/pedale/
   silence_ecrit, motif, registre écrit) ; le run-report de génération
   (metrics ``bass_gouvernante_r53``) reprend le bloc du plan intégralement
   et les hauteurs réellement émises concordent mesure par mesure ; toute
   mesure sans basse est un silence écrit nommé.
3. ``transitions_gouvernees`` — chaque changement suivant est annoncé
   (approche/anticipation) ou conformé (racine au temps fort, pédale tenue)
   par la ligne, relu mesure par mesure.
4. ``midi_relu_idiomatique`` — le MIDI produit est relu aux octets : la
   piste basse contient exactement les hauteurs publiées par mesure
   (silences écrits = absence), motifs nommés et registre écrit relus ;
   une ligne SATB plaquée renommée basse échoue nominativement
   (``BASSE_SATB_RENAMMEE``).

Contre-cas synthétiques (toujours rejoués, ``--countercase`` les rejoue
seuls) : ligne SATB renommée basse, mesure absente non nommée, marche non
conjointe, transition mensongère (approche fantôme), plan sans basse
gouvernante — tous détectés avec leur nom.
Sorties temporaires sous $TMPDIR, nettoyées ; code 0 ssi cas réels PASS et
contre-cas détectés.
"""
from __future__ import annotations

import copy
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
os.environ.setdefault(
    "TMPDIR", "/mnt/new-home/leon-linux/home/leon/projects/devagent/data/tmp")

import mido  # noqa: E402

from anamu.composition_generation import generate_realisation  # noqa: E402
from anamu.composition_intent import build_structured_intent  # noqa: E402
from anamu.composition_plan import (  # noqa: E402
    BASS_GOVERNING_CONCEPTS,
    BASS_GOVERNING_SOURCES,
    BASS_GOVERNING_TRANSITIONS,
    bass_idiomatism_errors,
    build_composition_plan,
)

PPQ = 480
MEAS = 4 * PPQ
RESULTS: list[dict] = []

PARAMS = {
    "bars_per_section": 4,
    "bars_per_chord": 1,
    "bass_governing_by_section": {
        "S1": {"role": "pulse"},
        "S2": {"role": "walking"},
        "S3": {"role": "ostinato_riff"},
        "S4": {"role": "pedale"},
        "S5": {"role": "silence_ecrit"},
    },
}
EXPECTED_ROLES = {"S1": "pulse", "S2": "walking", "S3": "ostinato_riff",
                  "S4": "pedale", "S5": "silence_ecrit"}


def _record(name: str, ok: bool, detail: str, extra: dict | None = None) -> None:
    row = {"cas": name, "statut": "PASS" if ok else "FAIL", "detail": detail}
    if extra:
        row["extra"] = extra
    RESULTS.append(row)
    print(json.dumps(row, ensure_ascii=False, sort_keys=True), flush=True)


# --------------------------------------------------------------------------- #
# Vérificateurs purs (réutilisés par les contre-cas)                          #
# --------------------------------------------------------------------------- #

def check_complete(block: dict, expected_measures: int) -> list[str]:
    errors: list[str] = []
    if not block or not block.get("actif"):
        return ["BASSE_GOUVERNANTE_ABSENTE: bloc bass_gouvernante inactif/absent au plan "
                "(ligne gouvernante jamais publiée)"]
    measures = block.get("mesures") or []
    if len(measures) != expected_measures:
        errors.append(f"BASSE_LIGNE_INCOMPLETE: {len(measures)} mesures publiées "
                      f"!= {expected_measures} attendues (ligne complète exigée)")
    if block.get("roles_par_section") != EXPECTED_ROLES:
        errors.append(f"BASSE_ROLES_DIVERGENTS: roles_par_section="
                      f"{block.get('roles_par_section')} != {EXPECTED_ROLES}")
    for m in measures:
        if m.get("role") == "silence_ecrit":
            if not m.get("silence_nom"):
                errors.append(f"BASSE_SILENCE_SANS_NOM: mesure {m.get('slot_id')} "
                              "sans silence écrit nommé")
            if m.get("pitches"):
                errors.append(f"BASSE_SILENCE_ECRIT_NON_SILENCIEUX: {m.get('slot_id')}")
        elif m.get("silence_nom") is not None:
            errors.append(f"BASSE_SILENCE_NOMME_A_TORT: {m.get('slot_id')} rôle "
                          f"{m.get('role')} avec silence_nom={m.get('silence_nom')!r}")
    errors += bass_idiomatism_errors(measures)
    return errors


def check_transitions(measures: list[dict]) -> list[str]:
    errors: list[str] = []
    for idx, m in enumerate(measures):
        nxt = measures[idx + 1] if idx + 1 < len(measures) else None
        tr = m.get("transition") or {}
        kind = str(tr.get("kind") or "")
        where = f"mesure {idx} ({m.get('slot_id')})"
        if kind not in BASS_GOVERNING_TRANSITIONS:
            errors.append(f"BASSE_TRANSITION_SANS_NOM: {where} kind={kind!r} hors "
                          f"transitions nommées {list(BASS_GOVERNING_TRANSITIONS)}")
            continue
        if nxt is None:
            if not kind.startswith("fin_piece"):
                errors.append(f"BASSE_TRANSITION_FIN_MANQUANTE: {where} kind={kind!r} "
                              "sur la dernière mesure (fin_piece exigée)")
            continue
        if tr.get("next_root_pc") != nxt.get("root_pc"):
            errors.append(f"BASSE_TRANSITION_CIBLE_DIVERGENTE: {where} next_root_pc="
                          f"{tr.get('next_root_pc')} != racine suivante {nxt.get('root_pc')}")
        pitches = [int(p) for p in (m.get("pitches") or [])]
        if kind == "approche":
            if not pitches or tr.get("approach_pitch") != pitches[-1]:
                errors.append(f"BASSE_APPROCHE_FANTOME: {where} approach_pitch="
                              f"{tr.get('approach_pitch')} != dernière hauteur {pitches[-1:] }")
            delay = tr.get("delay_semitones_to_next_root")
            if delay is None or abs(int(delay)) > 6:
                errors.append(f"BASSE_APPROCHE_LOINTAINE: {where} délai {delay} > 6 demi-tons")
        elif kind == "anticipation":
            if not pitches or pitches[-1] % 12 != nxt.get("root_pc"):
                errors.append(f"BASSE_ANTICIPATION_FANTOME: {where} dernière hauteur "
                              f"{pitches[-1:] } != racine suivante pc={nxt.get('root_pc')}")
        elif kind == "pedale":
            if len(set(pitches)) != 1:
                errors.append(f"BASSE_PEDALE_NON_TENUE: {where} hauteurs {pitches}")
        elif kind == "changement_confirme_racine_suivante":
            nxt_pitches = [int(p) for p in (nxt.get("pitches") or [])]
            if nxt_pitches and nxt_pitches[0] % 12 != nxt.get("root_pc"):
                errors.append(f"BASSE_CHANGEMENT_NON_CONFIRME: {where} première hauteur "
                              f"suivante {nxt_pitches[0]} != racine pc={nxt.get('root_pc')}")
    return errors


def check_sources() -> list[str]:
    errors: list[str] = []
    concepts = set(BASS_GOVERNING_CONCEPTS)
    required = {"harmony.persistent_bass_support", "harmony.modal_bass_center",
                "style.walking_bass_ligne", "style.riff_rock_basse_pontee"}
    if not required <= concepts:
        errors.append(f"SOURCES_CONCEPTS_MANQUANTS: {sorted(required - concepts)}")
    cache: dict[str, str] = {}
    for src in BASS_GOVERNING_SOURCES:
        path = REPO / src["path"]
        if not path.is_file():
            errors.append(f"SOURCE_ABSENTE: {src['path']} (fragment cité introuvable)")
            continue
        if src["path"] not in cache:
            cache[src["path"]] = " ".join(
                path.read_text(encoding="utf-8", errors="ignore").split())
        if " ".join(src["heading"].split()) not in cache[src["path"]]:
            errors.append(f"SOURCE_HEADING_INTROUVABLE: {src['path']} "
                          f"« {src['heading'][:60]} »")
    return errors


# --------------------------------------------------------------------------- #
# Parcours réel                                                               #
# --------------------------------------------------------------------------- #

def _build(with_bass: bool = True):
    intent = build_structured_intent(
        style_frame="rock alternatif, basse gouvernante composée en premier",
        form="song",
        instrumentation=["voice_soprano", "double_bass", "guitar", "percussion"],
        duration={"target_seconds": 60},
        tonality={"tonic": "E", "mode": "minor"},
        desired_motifs_traits=[], constraints=[],
        acceptance_criteria=["basse gouvernante publiée par mesure et relue au MIDI"])
    params = dict(PARAMS) if with_bass else {"bars_per_section": 4, "bars_per_chord": 1}
    plan = build_composition_plan(intent, None, params)
    return plan


def _track_notes(midi_bytes: bytes) -> dict[str, list[tuple[int, int]]]:
    mf = mido.MidiFile(file=io.BytesIO(midi_bytes))
    out: dict[str, list[tuple[int, int]]] = {}
    for track in mf.tracks:
        name = next((m.name for m in track if m.type == "track_name"), "sans_nom")
        tick = 0
        notes: list[tuple[int, int]] = []
        for msg in track:
            tick += int(msg.time)
            if msg.type == "note_on" and int(getattr(msg, "velocity", 0)) > 0:
                notes.append((tick, int(msg.note)))
        out[str(name)] = notes
    return out


def _run_countercases(plan_measures: list[dict] | None = None) -> int:
    failures: list[str] = []
    if plan_measures is None:
        plan = _build()
        plan_measures = list(
            (plan.harmonic_trajectory.get("bass_gouvernante") or {}).get("mesures") or [])
    # SATB plaquée renommée basse : hauteurs du squelette (1/mesure), motif none.
    satb = copy.deepcopy(plan_measures)
    for i, m in enumerate(satb):
        m["pitches"] = [48 + (i % 5)]
        m["motif"] = "none"
    # Mesure absente non nommée.
    absente = copy.deepcopy(plan_measures)
    absente[1]["pitches"] = []
    # Marche non conjointe.
    saut = copy.deepcopy(plan_measures)
    walk_idx = next(i for i, m in enumerate(saut) if m["role"] == "walking")
    saut[walk_idx]["pitches"] = [40, 41, 42, 60]
    # Transition mensongère : approche fantôme sur la première marche.
    fantome = copy.deepcopy(plan_measures)
    fantome[walk_idx]["transition"] = {**fantome[walk_idx]["transition"],
                                       "approach_pitch": 99}
    results = {
        "satb_renommee_basse": bass_idiomatism_errors(satb),
        "mesure_absente_non_nommee": bass_idiomatism_errors(absente),
        "marche_non_conjointe": bass_idiomatism_errors(saut),
        "approche_fantome": check_transitions(fantome),
        "sans_basse_gouvernante": check_complete({"actif": False, "mesures": []}, 20),
    }
    required = {
        "satb_renommee_basse": "BASSE_SATB_RENAMMEE",
        "mesure_absente_non_nommee": "BASSE_ABSENTE_NON_NOMMEE",
        "marche_non_conjointe": "BASSE_WALKING_NON_CONJOINTE",
        "approche_fantome": "BASSE_APPROCHE_FANTOME",
        "sans_basse_gouvernante": "BASSE_GOUVERNANTE_ABSENTE",
    }
    for name, errs in results.items():
        if errs and any(required[name] in e for e in errs):
            print(f"ROUGE (attendu) contre-cas {name} : {errs[0]}", flush=True)
        else:
            failures.append(name)
            print(f"VERT INATTENDU contre-cas {name} : marque absente ({errs!r})", flush=True)
    if failures:
        print(f"ROUGE garde-fou r53 --countercase : non détectés {failures}", flush=True)
        return 1
    print("VERT garde-fou r53 --countercase : tous les contre-cas détectés nommés.", flush=True)
    return 0


def main() -> int:
    if "--countercase" in sys.argv:
        return _run_countercases()
    started = time.monotonic()
    base = Path(os.environ["TMPDIR"]) / "r53-bass-guard"
    shutil.rmtree(base, ignore_errors=True)
    base.mkdir(parents=True, exist_ok=True)
    try:
        plan = _build()
        block = dict(plan.harmonic_trajectory.get("bass_gouvernante") or {})
        measures = list(block.get("mesures") or [])
        src_errors = check_sources()
        block_src_ok = (set(block.get("concepts") or []) >= set(BASS_GOVERNING_CONCEPTS)
                          and block.get("sources") == [dict(s) for s in BASS_GOVERNING_SOURCES])
        _record("sources_citees", plan.executable and not src_errors and block_src_ok,
                (f"erreurs_sources={src_errors} bloc_sources_concordant={block_src_ok} "
                 f"concepts={block.get('concepts')} fragments={len(BASS_GOVERNING_SOURCES)}"),
                {"sources": [dict(s) for s in BASS_GOVERNING_SOURCES]})

        complete_errors = check_complete(block, 20)
        transition_errors = check_transitions(measures)
        per_section_ok = block.get("roles_par_section") == EXPECTED_ROLES
        section_blocks_ok = all(
            len((s.get("bass_gouvernante") or {}).get("mesures") or []) == 4
            for s in plan.sections)

        real = generate_realisation(plan, seed=3)
        gov = dict(real.metrics.get("bass_gouvernante_r53") or {})
        run_plan = dict(gov.get("plan") or {})
        run_measures = list(run_plan.get("mesures") or [])
        realised = list(gov.get("mesures_realisees") or [])
        runreport_ok = (
            run_measures == measures
            and run_plan.get("roles_par_section") == EXPECTED_ROLES
            and run_plan.get("sources") == block.get("sources")
            and run_plan.get("concepts") == block.get("concepts")
            and gov.get("concordant_plan") is True
            and [{"slot_id": r.get("slot_id"), "pitches": r.get("pitches")} for r in realised]
                == [{"slot_id": m.get("slot_id"), "pitches": m.get("pitches")} for m in measures])
        _record("ligne_complete_plan_runreport",
                plan.executable and real.status == "proposed" and not complete_errors
                and per_section_ok and section_blocks_ok and runreport_ok,
                (f"mesures={len(measures)} erreurs_complete={complete_errors} "
                 f"roles_par_section={block.get('roles_par_section')} "
                 f"blocs_section_4_mesures={section_blocks_ok} "
                 f"runreport_integral={runreport_ok} concordant={gov.get('concordant_plan')} "
                 f"realisation={real.status} conflits={[c.get('kind') for c in real.conflicts]}"),
                {"mesures_publiees": len(measures),
                 "roles_par_section": block.get("roles_par_section")})
        _record("transitions_gouvernees",
                not transition_errors and real.status == "proposed",
                (f"erreurs_transitions={transition_errors} kinds="
                 f"{sorted({str((m.get('transition') or {}).get('kind')) for m in measures})}"),
                {"transitions": [{"slot_id": m.get("slot_id"),
                                  "transition": m.get("transition")} for m in measures]})

        midi_bytes, _exp = real.export_midi()
        (base / "r53-basse-gouvernante.mid").write_bytes(midi_bytes)
        tracks = _track_notes(midi_bytes)
        bass_notes = tracks.get("double_bass_1") or []
        by_measure: dict[int, list[int]] = {}
        for tick, pitch in sorted(bass_notes):
            by_measure.setdefault(tick // MEAS, []).append(pitch)
        midi_measures = [by_measure.get(i, []) for i in range(20)]
        plan_pitches = [[int(p) for p in (m.get("pitches") or [])] for m in measures]
        midi_ok = midi_measures == plan_pitches
        midi_idio = bass_idiomatism_errors(
            [{**m, "pitches": midi_measures[i]} for i, m in enumerate(measures)])
        silences_ok = all(
            (midi_measures[i] == [] and m.get("silence_nom"))
            for i, m in enumerate(measures) if m.get("role") == "silence_ecrit")
        others_ok = bool(tracks.get("guitar_1")) and bool(tracks.get("voice_soprano_1"))
        _record("midi_relu_idiomatique",
                midi_ok and not midi_idio and silences_ok and others_ok,
                (f"piste_basse_notes={len(bass_notes)} mesures_concordantes="
                 f"{sum(1 for a, b in zip(midi_measures, plan_pitches) if a == b)}/20 "
                 f"erreurs_idiomatisme_midi={midi_idio} silences_ecrits_relus={silences_ok} "
                 f"guitare_notes={len(tracks.get('guitar_1') or [])} "
                 f"voix_notes={len(tracks.get('voice_soprano_1') or [])}"),
                {"midi_measures_first": midi_measures[:2]})
        cc = _run_countercases(measures)
        if cc != 0:
            _record("contre_cas_satb_rouge", False,
                    "contre-cas synthétiques non tous détectés (voir lignes ROUGE ci-dessus)")
    finally:
        shutil.rmtree(base, ignore_errors=True)
    failed = [r for r in RESULTS if r["statut"] != "PASS"]
    elapsed = time.monotonic() - started
    if failed:
        print(f"ROUGE garde-fou r53 : {len(failed)} cas en échec ({elapsed:.1f}s).", flush=True)
        return 1
    print(f"VERT garde-fou r53 : {len(RESULTS)} cas PASS ({elapsed:.1f}s).", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
