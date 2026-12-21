"""H38: preuve d'exécution de la confrontation cadence/modalité sur appui grave.

Ce script exécute le parcours natif existant sur les MIDI réels cités par le
contrat du chantier 38, sans modifier le module modal ni le détecteur :

- ``anamu_analysis.detectors.tonal_context`` (via ``read_midi`` profil
  ``gm1`` et ``pitched_segments`` exactement comme le détecteur) émet, pour
  chaque span de ``modal_bass_context``, le finding joint
  ``modal_bass_cadential_confrontation`` produit par
  ``confront_bass_cadence`` (``modal_bass_context.py``) : rotations
  conditionnées au grave, formes strictes ``cadential_arrivals`` inchangées
  et arêtes adjacentes ``dominant_relation``, liées par recouvrement
  temporel (plus la seule trame d'arrivée commençant exactement à la fin du
  span) et identités de notes communes.

Fenêtres citées au contrat (ticks) :

- HR-214 ``exemple.mid`` : span modal attendu [0, 15278] (appui ré grave).
- CM-211 ``six-quartes-trois-fonctions.mid`` : [11520, 13440] (sol, 6/4
  cadentiel) et [46080, 49920] (do, pédale) — contre-fenêtres documentées.
- MTE-1221 ``meme-touche-fa-diese-sol-bemol.mid`` : [9600, 13440] (sol,
  Ger+6 / Cm/G) — aucune rotation exacte attendue.

Contrôles bornés (échec = sortie 1, jamais promus en capacité) :

- empreinte blob Git de chaque MIDI revérifiée avant lecture ;
- chaque fenêtre citée est retrouvée exactement comme span du finding
  joint, avec candidats modaux, comptes cadentiels stricts, arêtes
  dominantes, ``position_relative_to_span`` (``overlapping_span`` /
  ``at_span_end``) et notes communes publiés ;
- l'arrivée ``at_span_end`` n'est jamais comptée comme clôture du span :
  ``phrase_closure`` du finding reste ``not_established`` ;
- les appuis cadentiels de CM-211 ne sont pas promus en centre modal :
  ``center_and_modal_function`` reste ``not_established`` et la rotation
  exacte éventuelle reste conditionnelle au grave ;
- ``readings_independent`` vaut
  ``concurrent_readings_neither_refutes_the_other`` : l'absence de candidat
  cadentiel ne réfute pas la compatibilité modale et réciproquement.

Sorties : une ligne JSON par fichier sur stdout, puis une ligne de síntesis ;
``--jsonl-out`` écrit les mêmes lignes dans le fichier choisi (utiliser le
répertoire tmp imposé par l'environnement pour les sorties volumineuses).
Ce script n'est pas une suite de tests. Exécution depuis la racine :

    python analysis/validation/h38_cadence_confrontation.py \
        --jsonl-out /mnt/new-home/leon-linux/home/leon/projects/devagent/data/tmp/h38.jsonl
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ANALYSIS = ROOT / "analysis"
sys.path.insert(0, str(ANALYSIS))

from anamu_analysis.detectors import tonal_context
from anamu_analysis.midi_io import read_midi

# (chemin relatif, blob Git attendu, fenêtres citées en ticks)
WINDOWS = [
    ("docs/courses/berklee/HR-214/exemple.mid",
     "ba02e2c01adf996765433944420a868f5a756d28",
     [[0, 15278]]),
    ("docs/courses/berklee/CM-211/six-quartes-trois-fonctions.mid",
     "903eba91fc5867c8d6389a128cdbb040e8fef521",
     [[11520, 13440], [46080, 49920]]),
    ("docs/courses/udem/MTE-1221/meme-touche-fa-diese-sol-bemol.mid",
     "17700a57c7d95f4dfb825c63042113fa8970d928",
     [[9600, 13440]]),
]

FAILURES: list[str] = []


def emit(obj: dict, sink=None) -> None:
    line = json.dumps(obj, ensure_ascii=False, allow_nan=False, default=str)
    print(line, flush=True)
    if sink is not None:
        sink.write(line + "\n")


def blob_sha(raw: bytes) -> str:
    return hashlib.sha1(
        b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()


def modal_summary(candidates: list[dict]) -> list[dict]:
    return [{
        "mode_rotation": c["mode_rotation"],
        "equivalent_ionian_center_pc": c["equivalent_ionian_center_pc"],
        "collection": c["collection"],
        "observed_degree_intervals": c["observed_degree_intervals"],
        "missing_pitch_classes": c["missing_pitch_classes"],
        "complete_collection_observed": c["complete_collection_observed"],
        "outside_pitch_classes": c["outside_pitch_classes"],
        "outside_attack_count": c["outside_attack_count"],
        "outside_note_ticks": c["outside_note_ticks"],
        "best_by_both_observation_counts":
            c["best_by_both_observation_counts"],
    } for c in candidates]


def process_file(rel_path: str, expected_blob: str,
                 expected_spans: list[list[int]], sink) -> dict:
    path = ROOT / rel_path
    raw = path.read_bytes()
    actual_blob = blob_sha(raw)
    verified = actual_blob == expected_blob
    if not verified:
        FAILURES.append(f"blob_mismatch:{rel_path}:{actual_blob}!={expected_blob}")
    features = read_midi(path, "gm1")
    findings = [r for r in tonal_context(features)
                if r.get("kind") == "modal_bass_cadential_confrontation"]
    by_span = {tuple(r["span_ticks"]): r for r in findings}
    windows = []
    for span in expected_spans:
        row = by_span.get(tuple(span))
        if row is None:
            FAILURES.append(f"window_missing:{rel_path}:{span}")
            windows.append({"span_ticks": span, "found": False})
            continue
        observed = row["observed"]
        cand = row["candidate_interpretations"][0]
        strict = [{
            "position_relative_to_span": s["position_relative_to_span"],
            "relation": s["relation"],
            "dominant_root_pc": s["dominant_root_pc"],
            "candidate_tonic_pc": s["candidate_tonic_pc"],
            "dominant_quality": s["dominant_quality"],
            "anchor_span_ticks": s["anchor_span_ticks"],
            "arrival_span_ticks": s["arrival_span_ticks"],
            "phrase_closure": s["phrase_closure"],
            "common_note_count": s["common_note_count"],
            "common_note_ids_with_modal_span":
                s["common_note_ids_with_modal_span"],
        } for s in cand["cadential_candidates"]]
        edges = [{
            "position_relative_to_span": e["position_relative_to_span"],
            "dominant_root_pc": e["dominant_root_pc"],
            "quality": e["quality"],
            "expected_target_pc": e["expected_target_pc"],
            "arrival_modes": e["arrival_modes"],
            "anchor_span_ticks": e["anchor_span_ticks"],
            "arrival_span_ticks": e["arrival_span_ticks"],
            "common_note_count": e["common_note_count"],
            "common_note_ids_with_modal_span":
                e["common_note_ids_with_modal_span"],
        } for e in cand["dominant_edge_candidates"]]
        # Contrôles du contrat sur cette fenêtre.
        if observed["center_and_modal_function"] != "not_established":
            FAILURES.append(f"center_promoted:{rel_path}:{span}")
        if observed["phrase_closure"] != "not_established":
            FAILURES.append(f"span_closed:{rel_path}:{span}")
        if observed["readings_independent"] != \
                "concurrent_readings_neither_refutes_the_other":
            FAILURES.append(f"readings_not_independent:{rel_path}:{span}")
        for item in strict:
            if item["phrase_closure"] != "not_established":
                FAILURES.append(
                    f"strict_closure_promoted:{rel_path}:{span}:"
                    f"{item['anchor_span_ticks']}")
            if item["position_relative_to_span"] == "at_span_end" and \
                    item["arrival_span_ticks"][0] != span[1]:
                FAILURES.append(
                    f"at_span_end_misplaced:{rel_path}:{span}")
        windows.append({
            "span_ticks": span,
            "found": True,
            "bass_midi_key": observed["bass_midi_key"],
            "bass_center_pc": observed["bass_center_pc"],
            "support_spans_ticks": observed["support_spans_ticks"],
            "observed_pitch_classes": observed["observed_pitch_classes"],
            "upper_pitch_classes": observed["upper_pitch_classes"],
            "modal_candidates": modal_summary(cand["modal_candidates"]),
            "exact_compatible_modes_at_bass":
                observed["exact_compatible_modes_at_bass"],
            "complete_observed_modes_at_bass":
                observed["complete_observed_modes_at_bass"],
            "cadential_candidate_count": observed["cadential_candidate_count"],
            "dominant_edge_candidate_count":
                observed["dominant_edge_candidate_count"],
            "strict_cadential_candidates": strict,
            "dominant_edge_candidates": edges,
            "readings_independent": observed["readings_independent"],
            "center_and_modal_function":
                observed["center_and_modal_function"],
            "phrase_closure": observed["phrase_closure"],
            "not_established": row["not_established"],
        })
    record = {
        "file": rel_path,
        "blob_sha1": actual_blob,
        "blob_expected_sha1": expected_blob,
        "blob_verified_before_read": verified,
        "attacks": len(features["notes"]),
        "ticks_per_quarter": features["ticks_per_quarter"],
        "confrontation_finding_count": len(findings),
        "windows": windows,
    }
    emit(record, sink)
    return record


def main() -> int:
    parser = argparse.ArgumentParser(
        description="H38 cadence/modal bass confrontation execution proof")
    parser.add_argument("--jsonl-out", type=Path, default=None)
    args = parser.parse_args()

    sink = None
    if args.jsonl_out is not None:
        args.jsonl_out.parent.mkdir(parents=True, exist_ok=True)
        sink = args.jsonl_out.open("w", encoding="utf-8")
    try:
        records = [process_file(rel, blob, spans, sink)
                   for rel, blob, spans in WINDOWS]
        summary = {
            "h38_cadence_confrontation": {
                "execution_status": "complete" if not FAILURES else "echec",
                "files_executed": len(records),
                "windows": [
                    {
                        "file": r["file"],
                        "span_ticks": w["span_ticks"],
                        "bass_center_pc": w.get("bass_center_pc"),
                        "exact_compatible_modes_at_bass":
                            w.get("exact_compatible_modes_at_bass"),
                        "cadential_candidate_count":
                            w.get("cadential_candidate_count"),
                        "dominant_edge_candidate_count":
                            w.get("dominant_edge_candidate_count"),
                        "strict_positions": [
                            s["position_relative_to_span"]
                            for s in w.get("strict_cadential_candidates", [])],
                        "edge_positions": [
                            e["position_relative_to_span"]
                            for e in w.get("dominant_edge_candidates", [])],
                    }
                    for r in records for w in r["windows"]],
                "failures": FAILURES,
                "limits": [
                    "Rotations conditionnelles au grave uniquement ; centre "
                    "modal, centre tonal, fonction et clôture de phrase "
                    "restent not_established dans chaque finding.",
                    "Formes strictes = cadential_arrivals inchangées ; "
                    "arêtes dominantes = dominant_relation adjacente, "
                    "pas des formes cadentielles.",
                    "Une arrivée commençant exactement à la fin du span est "
                    "at_span_end, jamais comptée comme clôture du span ; "
                    "les appuis intérieurs ne sont pas étendus.",
                    "L'absence de candidat cadentiel ne réfute pas la "
                    "compatibilité modale et réciproquement "
                    "(readings_independent).",
                ],
            }
        }
        emit(summary, sink)
    finally:
        if sink is not None:
            sink.close()
    return 0 if not FAILURES else 1


if __name__ == "__main__":
    raise SystemExit(main())
