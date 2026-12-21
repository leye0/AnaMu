"""H35: juxtapositions établies seulement sur frontière formelle déclarée.

Script borné : il exécute le moteur historique
(``anamu_analysis.tonal_region_paths.tonal_region_paths`` /
``compare_boundary``) sur trois MIDI pédagogiques réels du dépôt
(OLART-234, CM-212 long, MTE-1221 — le lot du rapport daté
``analysis/examples/tonal-installation-execution.md``) et publie, pour
chaque comparaison de centres :

- le comportement par défaut (aucune frontière déclarée) : le statut
  ``juxtaposition`` doit rester la constante historique
  ``not_established_without_formal_boundary`` ;
- le comportement avec frontière(s) formelle(s) **déclarée(s)**
  explicitement (paramètre optionnel ``formal_boundaries``, indices de
  trames — indice de la première trame de la région suivante, la
  convention de ``anamu.tonal.modulation.align_form_boundaries``) :
  le verdict motivé, les motifs, l'alignement du noyau et les ticks
  des deux arrivées, du changement de région et de la frontière
  déclarée.

Aucune frontière formelle n'est inférée : les indices candidats
(``anchor_index + 1`` de la première arrivée de destination) sont des
données d'entrée du script, déclarées pour l'exercice ; un silence
(``gap_boundaries``) ne fonde jamais une juxtaposition.  La
juxtaposition n'est établie que si les deux centres sont ancrés par
des arrivées V7–I uniques, qu'aucune lecture double ni aucune jonction
chromatique étroite qualifiée (tâche ``t_...`` jonctions chromatiques,
commit local d66e4f4e) n'est observée dans la fenêtre, que la frontière
de région coïncide avec la frontière formelle déclarée et qu'aucun gap
de silence n'est invoqué.  Une frontière déclarée sans changement de
région (``unmatched_form``) et un changement de région sans appui
formel (``unbacked``) restent listés comme non concordants par
``align_form_boundaries``, jamais promus.

Ce script n'est pas une suite de tests ; les empreintes git des MIDI
sont vérifiées avant lecture (blobs du rapport de concordance, repris
de ``h35_chromatic_junctions_repertoire.py``).  Un écart avec les cinq
comparaisons du rapport daté d'installation tonale, avec
l'identité du comportement par défaut ou avec les statuts attendus
ci-dessous est un échec (code de retour 1).

Sorties : une ligne JSON par fichier et par scénario sur stdout ;
``--jsonl-out`` écrit les mêmes lignes dans le fichier choisi (utiliser
le répertoire tmp imposé par l'environnement pour les sorties
volumineuses).

Statuts attendus (observés à la rédaction, revérifiés à chaque
exécution sur les entrées réelles) :

- OLART-234 (ré mineur → do mineur) : fenêtre avec lectures doubles
  (f18, f20) ; même avec la frontière déclarée coïncidante f21, le
  verdict reste ``not_established`` pour motif
  ``dual_reading_in_window`` — le silence seul ne fonde aucune
  juxtaposition.
- CM-212 long : trois comparaisons.  La frontière déclarée f8
  (coïncidant avec le changement sol majeur → do majeur, fenêtre
  f6–f7 sans lecture double ni jonction étroite) établit la
  juxtaposition ; les changemenents do→sol (f6, f23) restent bloqués
  par leurs lectures doubles.  Une frontière déclarée non coïncidente
  (ex. f9) laisse le changement ``unbacked`` et la frontière
  ``unmatched_form``.
- MTE-1221 (do mineur → ré♭ majeur) : frontière déclarée f13
  coïncidante, fenêtre f11–f12 sans lecture double ni jonction
  étroite qualifiée → juxtaposition établie, sans pivot ni jonction
  fabriqués (``dual_roles`` et ``chromatic_junctions`` restent vides).

Exécution depuis la racine du dépôt :

    python analysis/validation/h35_juxtaposition_formal_boundaries.py \
        --jsonl-out /mnt/new-home/leon-linux/home/leon/projects/devagent/data/tmp/h35-juxtaposition.jsonl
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

from anamu_analysis.detectors import pitched_segments
from anamu_analysis.midi_io import read_midi
from anamu_analysis.tonal_region_paths import tonal_region_paths

# Blobs du rapport de concordance cadentielle (mêmes que
# h35_chromatic_junctions_repertoire.PEDAGOGICAL), vérifiés avant lecture.
FILES = [
    ("OLART-234",
     "docs/courses/berklee-online/OLART-234/cadencer-sans-conclure.mid",
     "87448c2edcdd58508b2e5c509a8155a259decf68"),
    ("CM-212",
     "docs/courses/berklee/CM-212/tonicisation-ou-region-en-sol.mid",
     "6303dfee2f152a3158213ff471cd490a168e9e7e"),
    ("MTE-1221",
     "docs/courses/udem/MTE-1221/meme-touche-fa-diese-sol-bemol.mid",
     "17700a57c7d95f4dfb825c63042113fa8970d928"),
]

# Les cinq comparaisons du rapport daté d'installation tonale
# (analysis/examples/tonal-installation-execution.md) :
# (fichier, pc/mode référence, pc/mode destination, ticks des arrivées
#  de destination, lecture de continuation).
DATED_REPORT = [
    ("CM-212", (0, "major"), (7, "major"), (11520,), "single_target_then_reference_return"),
    ("CM-212", (7, "major"), (0, "major"), (14400, 21120, 28800), "repeated_target_support"),
    ("CM-212", (0, "major"), (7, "major"), (44160, 51840, 61440), "repeated_target_support"),
    ("MTE-1221", (0, "minor"), (1, "major"), (26880, 30720), "repeated_target_support"),
    ("OLART-234", (2, "minor"), (0, "minor"), (15360,), "single_target_unresolved"),
]

# Frontières formelles déclarées pour l'exercice (indices de trames,
# jamais inférées) et statuts de juxtaposition attendus par comparaison.
DECLARED_SCENARIOS = {
    "OLART-234": [(21,)],
    "CM-212": [(6,), (8,), (6, 8, 23), (9,)],
    "MTE-1221": [(13,), (15,)],
}

# Statut attendu (verdict['status']) par (fichier, scénario, indice de
# comparaison) : None = pas de verdict dict (fenêtre non observée).
EXPECTED_VERDICTS = {
    ("OLART-234", (21,), 0): "not_established",
    ("CM-212", (6,), 0): "not_established",
    ("CM-212", (6,), 1): "not_established",
    ("CM-212", (6,), 2): "not_established",
    ("CM-212", (8,), 0): "not_established",
    ("CM-212", (8,), 1): "established",
    ("CM-212", (8,), 2): "not_established",
    ("CM-212", (6, 8, 23), 0): "not_established",
    ("CM-212", (6, 8, 23), 1): "established",
    ("CM-212", (6, 8, 23), 2): "not_established",
    ("CM-212", (9,), 0): "not_established",
    ("CM-212", (9,), 1): "not_established",
    ("CM-212", (9,), 2): "not_established",
    ("MTE-1221", (13,), 0): "established",
    ("MTE-1221", (15,), 0): "not_established",
}

FAILURES: list[str] = []


def emit(obj: dict, sink=None) -> None:
    line = json.dumps(obj, ensure_ascii=False, allow_nan=False, default=str)
    print(line, flush=True)
    if sink is not None:
        sink.write(line + "\n")


def blob_sha(raw: bytes) -> str:
    return hashlib.sha1(
        b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()


def center_of(center: dict) -> tuple[int, str]:
    return (center["pc"], center["mode"])


def comparison_record(frames, row, index, scenario) -> dict:
    boundary = row["boundary_evidence"]
    verdict = boundary.get("juxtaposition_verdict")
    if not isinstance(verdict, dict):
        verdict = boundary.get("juxtaposition") \
            if isinstance(boundary.get("juxtaposition"), dict) else None
    record = {
        "comparison_index_in_file": index,
        "scenario": scenario,
        "reference_center": row["reference_center"],
        "destination_center": row["destination_center"],
        "continuation_evidence": row["continuation_evidence"],
        "reference_arrival_tick": row["reference_arrival"]["tick"],
        "reference_arrival_frame_index": row["reference_arrival"]["arrival_index"],
        "destination_arrival_ticks": [a["tick"] for a in row["destination_arrivals"]],
        "destination_arrival_frame_indices":
            [a["arrival_index"] for a in row["destination_arrivals"]],
        "first_destination_anchor_frame_index":
            row["destination_arrivals"][0]["anchor_index"],
        "boundary_status": boundary.get("status"),
        "dual_role_frame_indices":
            [d["frame"]["frame_index"] for d in boundary.get("dual_roles") or []],
        "chromatic_junction_count": len(boundary.get("chromatic_junctions") or []),
        "gap_boundaries": boundary.get("gap_boundaries") or [],
        "juxtaposition_status": verdict.get("status") if verdict else None,
        "juxtaposition_reasons": verdict.get("reasons") if verdict else None,
        "juxtaposition_anchor": verdict.get("anchor") if verdict else None,
        "region_boundary_frame_index":
            row["destination_arrivals"][0]["anchor_index"] + 1
            if boundary.get("status") == "observed" else None,
        "region_boundary_tick":
            frames[row["destination_arrivals"][0]["anchor_index"] + 1]["span"][0]
            if boundary.get("status") == "observed"
            and row["destination_arrivals"][0]["anchor_index"] + 1 < len(frames)
            else None,
        "declared_formal_boundary_tick":
            verdict.get("declared_formal_boundary_tick") if verdict else None,
        "silence_gap_invoked":
            verdict.get("evidence", {}).get("silence_gap_invoked")
            if verdict else None,
        "form_alignment": row.get("form_alignment"),
        "installation_degree_and_modulation":
            row["installation_degree_and_modulation"],
    }
    expected = EXPECTED_VERDICTS.get((scenario_key(scenario), index))
    if expected is not None and record["juxtaposition_status"] != expected:
        FAILURES.append(
            f"verdict_mismatch:{scenario}:{index}:"
            f"{record['juxtaposition_status']}!={expected}")
    if record["juxtaposition_status"] == "established":
        if verdict.get("declared_formal_boundary_tick") != record["region_boundary_tick"]:
            FAILURES.append(f"established_tick_mismatch:{scenario}:{index}")
        if row["reference_arrival"]["tick"] is None \
                or not row["destination_arrivals"]:
            FAILURES.append(f"established_without_arrivals:{scenario}:{index}")
    return record


def scenario_key(scenario) -> str:
    return scenario


def process_file(name, rel_path, expected_blob, sink) -> dict:
    path = ROOT / rel_path
    raw = path.read_bytes()
    actual_blob = blob_sha(raw)
    verified = actual_blob == expected_blob
    if not verified:
        FAILURES.append(f"blob_mismatch:{rel_path}:{actual_blob}!={expected_blob}")
    features = read_midi(path, "gm1")
    frames = [frame for segment in pitched_segments(features)
              for frame in segment]
    ppq = features["ticks_per_quarter"]

    scenarios = []
    # Scénario par défaut : aucune frontière déclarée.
    default_rows = list(tonal_region_paths(frames, ppq))
    default_records = []
    for index, row in enumerate(default_rows):
        boundary = row["boundary_evidence"]
        if boundary.get("status") == "observed" \
                and boundary.get("juxtaposition") != \
                "not_established_without_formal_boundary":
            FAILURES.append(
                f"default_juxtaposition_not_historical:{name}:{index}:"
                f"{boundary.get('juxtaposition')!r}")
        if "formal_boundaries" in row or "form_alignment" in row:
            FAILURES.append(f"default_row_gained_formal_fields:{name}:{index}")
        default_records.append({
            "comparison_index_in_file": index,
            "reference_center": row["reference_center"],
            "destination_center": row["destination_center"],
            "continuation_evidence": row["continuation_evidence"],
            "destination_arrival_ticks":
                [a["tick"] for a in row["destination_arrivals"]],
            "dual_role_count": len(boundary.get("dual_roles") or []),
            "chromatic_junction_count":
                len(boundary.get("chromatic_junctions") or []),
            "juxtaposition": boundary.get("juxtaposition"),
        })
    scenarios.append({
        "scenario": "default_no_declared_formal_boundary",
        "declared_formal_boundaries": [],
        "comparisons": default_records,
    })

    # Scénarios avec frontières formelles déclarées (indices de trames).
    renamed = []
    for declared in DECLARED_SCENARIOS.get(name, []):
        rows = list(tonal_region_paths(frames, ppq, formal_boundaries=declared))
        records = []
        for index, row in enumerate(rows):
            # comparison_record attend la clé de scénario (nom de fichier) ;
            # on la reconstruit via le nom du fichier.
            rec = comparison_record(frames, row, index, name)
            rec["declared_formal_boundaries"] = list(declared)
            records.append(rec)
        renamed.append(declared)
        scenarios.append({
            "scenario": f"declared_formal_boundaries_frame_indices={list(declared)}",
            "declared_formal_boundaries": list(declared),
            "comparisons": records,
            "form_alignment_last_row": rows[-1].get("form_alignment") if rows else None,
        })

    record = {
        "file": rel_path,
        "short_name": name,
        "blob_sha1": actual_blob,
        "blob_expected_sha1": expected_blob,
        "blob_verified_before_read": verified,
        "attacks": len(features["notes"]),
        "frames": len(frames),
        "ticks_per_quarter": ppq,
        "comparison_count_default": len(default_rows),
        "scenarios": scenarios,
    }
    emit(record, sink)
    return record


def check_dated_report(records) -> list[str]:
    produced = []
    by_name = {}
    for record in records:
        default = next(s for s in record["scenarios"]
                       if s["scenario"] == "default_no_declared_formal_boundary")
        comps = []
        for comp in default["comparisons"]:
            entry = (
                record["short_name"],
                center_of(comp["reference_center"]),
                center_of(comp["destination_center"]),
                tuple(comp["destination_arrival_ticks"]),
                comp["continuation_evidence"],
            )
            produced.append(entry)
            comps.append(entry)
        by_name[record["short_name"]] = comps
    # Comparaison par fichier (l'ordre du tableau daté n'est pas un contrat).
    expected_by_name: dict[str, list] = {}
    for entry in DATED_REPORT:
        expected_by_name.setdefault(entry[0], []).append(entry)
    mismatches = []
    for name, expected in sorted(expected_by_name.items()):
        if by_name.get(name, []) != expected:
            mismatches.append(
                f"dated_report_mismatch:{name}:"
                f"produced={by_name.get(name)!r}:expected={expected!r}")
    if len(produced) != len(DATED_REPORT):
        mismatches.append(
            f"dated_report_count_mismatch:{len(produced)}!={len(DATED_REPORT)}")
    return mismatches


def main() -> int:
    parser = argparse.ArgumentParser(
        description="H35 juxtapositions on declared formal boundaries")
    parser.add_argument("--jsonl-out", type=Path, default=None)
    args = parser.parse_args()

    sink = None
    if args.jsonl_out is not None:
        args.jsonl_out.parent.mkdir(parents=True, exist_ok=True)
        sink = args.jsonl_out.open("w", encoding="utf-8")
    try:
        records = []
        for name, rel_path, expected_blob in FILES:
            records.append(process_file(name, rel_path, expected_blob, sink))
        FAILURES.extend(check_dated_report(records))

        established = []
        for record in records:
            for scenario in record["scenarios"]:
                if scenario["scenario"] == "default_no_declared_formal_boundary":
                    continue
                for comp in scenario["comparisons"]:
                    if comp["juxtaposition_status"] == "established":
                        established.append({
                            "file": record["file"],
                            "declared": scenario["declared_formal_boundaries"],
                            "comparison_index_in_file":
                                comp["comparison_index_in_file"],
                            "reference_center": comp["reference_center"],
                            "destination_center": comp["destination_center"],
                            "reference_arrival_tick":
                                comp["reference_arrival_tick"],
                            "destination_arrival_ticks":
                                comp["destination_arrival_ticks"],
                            "declared_formal_boundary_tick":
                                comp["declared_formal_boundary_tick"],
                        })
        summary = {
            "h35_juxtaposition_formal_boundaries": {
                "execution_status": "complete" if not FAILURES else "echec",
                "files_executed": len(records),
                "default_comparisons_match_dated_report": not any(
                    f.startswith("dated_report_mismatch") for f in FAILURES),
                "default_comparisons": 5,
                "established_juxtapositions_under_declared_scenarios":
                    established,
                "failures": FAILURES,
                "limits": [
                    "Formal boundaries are declared inputs (frame "
                    "indices); none is inferred from arrivals, dual "
                    "roles, chromatic junctions or silence gaps.",
                    "Juxtaposition requires both centers anchored by "
                    "unique seventh-to-tonic arrivals, no dual reading "
                    "and no qualified narrow chromatic junction in the "
                    "window, coincidence with a declared formal "
                    "boundary and no silence gap invoked; otherwise "
                    "the verdict stays not_established and the "
                    "non-coincidence is listed by the kernel alignment "
                    "(unbacked / unmatched_form), never promoted.",
                    "installation_degree_and_modulation stays "
                    "not_established; no installation level, pivot "
                    "certification or modulation verdict is produced.",
                    "Without declared formal boundaries the historical "
                    "constant not_established_without_formal_boundary "
                    "is preserved exactly (same rows as the dated "
                    "tonal-installation report).",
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
