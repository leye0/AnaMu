"""H38: confrontation mélodique par ligne des candidats modaux sur appui grave.

Ce script exécute le parcours natif borné, sans suite de tests :

- ``modal_bass_context`` (comparaison existante étendue) rattache à chaque
  span conditionné au grave, par ligne source (partition piste/canal), les
  comptes d'attaques et de ticks recoupés par intervalle-degré relatif à la
  classe du grave prise comme centre conditionnel, les notes extérieures à
  chaque collection candidate, et la première/dernière hauteur de la ligne.
  Une ligne sans note comptée sur les trames du span est une abstention
  explicite. Les degrés caractéristiques sont des faits par ligne contre
  une rotation candidate ; aucune ligne n'élit le centre et aucun verdict
  mélodique de mode n'est émis.
- Le finding ``modal_bass_context`` de ``tonal_context`` porte la même
  confrontation dans son observé, avec ses limites.

Fenêtres citées (ticks), blobs Git revérifiés avant lecture :

- HR-214 ``exemple.mid`` [0, 15278] : les deux attaques de si naturel
  (pc 11, MIDI 71) doivent être attribuées à leur ligne
  (``track:0:channel:0``), avec leurs ticks recoupés, comme notes
  extérieures du ré éolien conditionnel au grave (degré 9 contre ré) —
  exclusion mélodique attestée ligne par ligne, pas seulement au niveau
  de la collection globale.
- CM-211 ``six-quartes-trois-fonctions.mid`` [11520, 13440] (sol) et
  [46080, 49920] (do) : contre-fenêtres tonales documentées.
- MTE-1221 ``meme-touche-fa-diese-sol-bemol.mid`` [9600, 13440] (sol) :
  aucune rotation exacte.
- CM-312 ``vingt-quatre-noires-un-rendez-vous.mid`` [0, 2088] : témoin
  réel d'abstention — deux lignes de l'univers du fichier n'ont aucune
  note comptée sur les trames du span.

Contrôles bornés (échec = sortie 1, jamais promus en capacité) :
empreintes revérifiées ; chaque fenêtre retrouvée exactement ; somme des
comptes par ligne réconciliée avec les comptes globaux par classe de
hauteur ; notes extérieures par ligne/candidat cohérentes avec les notes
de la ligne ; première/dernière hauteur ; abstentions explicites ;
``elected_center_pc``/verdict mélodique restant nuls ou
``not_established`` au niveau du span, de chaque ligne et de chaque
confrontation candidat.

Sorties : une ligne JSON par fichier sur stdout, puis une synthèse ;
``--jsonl-out`` écrit les mêmes lignes dans le fichier choisi (répertoire
tmp imposé). Exécution depuis la racine :

    python analysis/validation/h38_melody_confrontation.py \
        --jsonl-out /mnt/new-home/leon-linux/home/leon/projects/devagent/data/tmp/h38/h38-melody.jsonl
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ANALYSIS = ROOT / "analysis"
sys.path.insert(0, str(ANALYSIS))

from anamu_analysis.detectors import pitched_segments, tonal_context
from anamu_analysis.midi_io import read_midi
from anamu_analysis.modal_bass_context import modal_bass_context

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
    ("docs/courses/berklee/CM-312/vingt-quatre-noires-un-rendez-vous.mid",
     "f85710afaf7f01252bb4252522f5eeb1168cc847",
     [[0, 2088]]),
]

HR214 = WINDOWS[0][0]
CM312 = WINDOWS[3][0]
FAILURES: list[str] = []


def emit(obj: dict, sink=None) -> None:
    line = json.dumps(obj, ensure_ascii=False, allow_nan=False, default=str)
    print(line, flush=True)
    if sink is not None:
        sink.write(line + "\n")


def blob_sha(raw: bytes) -> str:
    return hashlib.sha1(
        b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()


def check(condition: bool, label: str) -> None:
    if not condition:
        FAILURES.append(label)


def pitch_or_none(detail):
    return detail["midi_key"] if detail else None


def line_summary(line: dict) -> dict:
    return {
        "source_line": line["source_line"],
        "line_id": line["line_id"],
        "status": line["status"],
        "abstention_reason": line["abstention_reason"],
        "is_bass_source_partition": line["is_bass_source_partition"],
        "attack_count": line["attack_count"],
        "counted_note_count": line["counted_note_count"],
        "first_pitch_midi_key": pitch_or_none(line["first_pitch"]),
        "last_pitch_midi_key": pitch_or_none(line["last_pitch"]),
        "attack_counts_by_degree_interval": {
            str(k): v for k, v in
            line["attack_counts_by_degree_interval"].items()},
        "note_ticks_by_degree_interval": {
            str(k): v for k, v in
            line["note_ticks_by_degree_interval"].items()},
        "candidate_outside_summary": [{
            "mode_rotation": c["mode_rotation"],
            "outside_pitch_classes": c["outside_pitch_classes"],
            "outside_degree_intervals": c["outside_degree_intervals"],
            "outside_attack_count": c["outside_attack_count"],
            "outside_note_ticks": c["outside_note_ticks"],
            "outside_note_ids": c["outside_note_ids"],
        } for c in line["candidate_confrontations"]],
        "elected_center_pc": line["elected_center_pc"],
        "center_established_by_this_line":
            line["center_established_by_this_line"],
        "melodic_mode_verdict": line["melodic_mode_verdict"],
    }


def window_record(rel_path: str, row: dict, notes: dict) -> dict:
    span = row["span_ticks"]
    melody = row["melody_confrontation_by_source_line"]
    center = row["bass_center_pc"]
    # Univers des lignes: partitions non-drum présentes dans le fichier.
    universe_set = {(n["track"], n["channel"]) for n in notes.values()
                    if n.get("channel") != 9}
    try:
        universe = sorted(universe_set)
    except TypeError:
        universe = sorted(universe_set,
                          key=lambda k: (str(k[0]), str(k[1])))
    seen = [(l["source_line"]["track"], l["source_line"]["channel"])
            for l in melody["lines"]]
    check(seen == universe, f"line_universe:{rel_path}:{span}:{seen}!={universe}")
    check(melody["conditional_bass_center_pc"] == center,
          f"conditional_center:{rel_path}:{span}")
    check(melody["elected_center_pc"] is None
          and melody["elected_mode_rotation"] is None
          and melody["center_established_by_any_line"] is False
          and melody["melodic_mode_verdict"] == "not_established"
          and melody["center_and_modal_function"] == "not_established",
          f"no_line_elects_center_top:{rel_path}:{span}")
    # Réconciliation ligne par ligne <-> comptes globaux par classe.
    attack_by_pc = Counter()
    ticks_by_pc = Counter()
    for line in melody["lines"]:
        check(line["elected_center_pc"] is None
              and line["center_established_by_this_line"] is False
              and line["melodic_mode_verdict"] == "not_established",
              f"line_elects_center:{rel_path}:{span}:{line['line_id']}")
        for pc, value in line["attack_counts_by_pitch_class"].items():
            attack_by_pc[int(pc)] += value
        for pc, value in line["note_ticks_by_pitch_class"].items():
            ticks_by_pc[int(pc)] += value
        if line["status"] == "abstention":
            check(line["abstention_reason"]
                  == "no_counted_note_over_bass_support_frames_in_span"
                  and line["first_pitch"] is None
                  and line["last_pitch"] is None
                  and not line["candidate_confrontations"]
                  and not line["notes"],
                  f"abstention_shape:{rel_path}:{span}:{line['line_id']}")
            continue
        details = line["notes"]
        check(line["first_pitch"] == details[0]
              and line["last_pitch"] == details[-1],
              f"first_last:{rel_path}:{span}:{line['line_id']}")
        check(line["attack_count"] == sum(
            1 for d in details if d["attack_in_span"]),
            f"attack_count:{rel_path}:{span}:{line['line_id']}")
        check(all(d["degree_interval"] == (d["pitch_class"] - center) % 12
                  for d in details),
              f"degree_interval:{rel_path}:{span}:{line['line_id']}")
        check(len(line["candidate_confrontations"]) == 7,
              f"seven_candidates:{rel_path}:{span}:{line['line_id']}")
        for conf in line["candidate_confrontations"]:
            check(conf["outside_note_ids"]
                  == [d["note_id"] for d in conf["outside_notes"]]
                  and conf["outside_attack_count"] == sum(
                      1 for d in conf["outside_notes"]
                      if d["attack_in_span"])
                  and conf["outside_note_ticks"] == sum(
                      d["clipped_note_ticks"]
                      for d in conf["outside_notes"])
                  and conf["elected_center_pc"] is None
                  and conf["center_established_by_this_line"] is False
                  and conf["melodic_mode_verdict"] == "not_established",
                  f"outside_notes:{rel_path}:{span}:{line['line_id']}:"
                  f"{conf['mode_rotation']}")
    check(dict(sorted(attack_by_pc.items())) == row["attack_counts_by_pc"],
          f"reconcile_attacks:{rel_path}:{span}")
    check(dict(sorted(ticks_by_pc.items())) == row["note_ticks_by_pc"],
          f"reconcile_ticks:{rel_path}:{span}")
    for fact in melody["characteristic_degree_facts"]:
        check(fact["degree_interval"]
              == (fact["pitch_class"] - center) % 12
              and fact["conditional_center_pc"] == center,
              f"fact_degree:{rel_path}:{span}:{fact['mode_rotation']}")
    return {
        "span_ticks": span,
        "bass_midi_key": row["bass_midi_key"],
        "bass_center_pc": center,
        "exact_compatible_modes_at_bass":
            row["exact_compatible_modes_at_bass"],
        "complete_observed_modes_at_bass":
            row["complete_observed_modes_at_bass"],
        "observed_pitch_classes": row["observed_pitch_classes"],
        "melody": {
            "conditional_bass_center_pc":
                melody["conditional_bass_center_pc"],
            "line_count": melody["line_count"],
            "observed_line_count": melody["observed_line_count"],
            "abstention_line_count": melody["abstention_line_count"],
            "elected_center_pc": melody["elected_center_pc"],
            "elected_mode_rotation": melody["elected_mode_rotation"],
            "center_established_by_any_line":
                melody["center_established_by_any_line"],
            "melodic_mode_verdict": melody["melodic_mode_verdict"],
            "center_and_modal_function":
                melody["center_and_modal_function"],
            "lines": [line_summary(l) for l in melody["lines"]],
            "characteristic_degree_facts":
                melody["characteristic_degree_facts"],
        },
        "attack_counts_by_pc": {
            str(k): v for k, v in row["attack_counts_by_pc"].items()},
        "note_ticks_by_pc": {
            str(k): v for k, v in row["note_ticks_by_pc"].items()},
        "reconciles_with_global_counts": (
            dict(sorted(attack_by_pc.items()))
            == row["attack_counts_by_pc"]
            and dict(sorted(ticks_by_pc.items()))
            == row["note_ticks_by_pc"]),
    }


def hr214_specific_records(records) -> list[dict]:
    """Faits mélodiques HR-214 : si naturel contre ré éolien, par ligne."""
    out = []
    for record in records:
        if record["file"] != HR214:
            continue
        for window in record["windows"]:
            if window["span_ticks"] != [0, 15278]:
                continue
            melody = window["melody"]
            for line in melody["lines"]:
                for conf in line["candidate_outside_summary"]:
                    if conf["mode_rotation"] == "aeolian":
                        out.append({
                            "line_id": line["line_id"],
                            "mode_rotation": "aeolian",
                            "conditional_center_pc": 2,
                            "outside_pitch_classes":
                                conf["outside_pitch_classes"],
                            "outside_degree_intervals":
                                conf["outside_degree_intervals"],
                            "outside_attack_count":
                                conf["outside_attack_count"],
                            "outside_note_ticks":
                                conf["outside_note_ticks"],
                            "outside_note_ids":
                                conf["outside_note_ids"],
                        })
            facts = [f for f in melody["characteristic_degree_facts"]
                     if f["mode_rotation"] == "aeolian"
                     and f["degree_interval"] == 9]
            check(facts == [{
                "source_line": {"track": 0, "channel": 0},
                "line_id": "track:0:channel:0",
                "mode_rotation": "aeolian",
                "conditional_center_pc": 2,
                "degree_interval": 9,
                "pitch_class": 11,
                "attack_count": 2,
                "note_ticks": 3638,
                "note_ids": ["track:0:event:37", "track:0:event:85"],
                "midi_keys": [71, 71],
                "fact_scope": ("outside_notes_of_this_line_against_"
                               "candidate_collection; no "
                               "melodic_mode_verdict"),
            }], "hr214_aeolian_degree9_fact_on_channel0")
            ch0 = [l for l in melody["lines"]
                   if l["line_id"] == "track:0:channel:0"][0]
            dorian = [c for c in ch0["candidate_outside_summary"]
                      if c["mode_rotation"] == "dorian"][0]
            check(not dorian["outside_pitch_classes"]
                  and dorian["outside_attack_count"] == 0
                  and dorian["outside_note_ticks"] == 0,
                  "hr214_channel0_inside_dorian")
            check(ch0["attack_counts_by_degree_interval"].get("9") == 2
                  and ch0["note_ticks_by_degree_interval"].get("9") == 3638,
                  "hr214_channel0_degree9_counts")
    return out


def detector_summary(features, rel_path: str) -> list[dict]:
    kept = []
    for row in tonal_context(features):
        if row["kind"] != "modal_bass_context":
            continue
        observed = row["observed"]
        melody = observed.get("melody_confrontation_by_source_line")
        check(melody is not None,
              f"detector_melody_missing:{rel_path}:{row['span_ticks']}")
        check(observed.get("center_and_modal_function")
              == "not_established",
              f"detector_center:{rel_path}:{row['span_ticks']}")
        check(any("per-source-line melody confrontation" in text
                  for text in row["not_established"]),
              f"detector_limits_melody:{rel_path}:{row['span_ticks']}")
        check(any("no line elects the modal center" in text
                  for text in row["not_established"]),
              f"detector_limits_no_election:{rel_path}:{row['span_ticks']}")
        if melody:
            check(all(l["elected_center_pc"] is None
                      and l["center_established_by_this_line"] is False
                      for l in melody["lines"]),
                  f"detector_line_election:{rel_path}:{row['span_ticks']}")
        kept.append({
            "span_ticks": row["span_ticks"],
            "melody_present": melody is not None,
            "line_count": melody["line_count"] if melody else None,
            "observed_line_count":
                melody["observed_line_count"] if melody else None,
            "abstention_line_count":
                melody["abstention_line_count"] if melody else None,
            "center_and_modal_function":
                observed.get("center_and_modal_function"),
        })
    return kept


def process_file(rel_path: str, expected_blob: str,
                 expected_spans: list[list[int]], sink) -> dict:
    path = ROOT / rel_path
    raw = path.read_bytes()
    actual_blob = blob_sha(raw)
    verified = actual_blob == expected_blob
    if not verified:
        FAILURES.append(
            f"blob_mismatch:{rel_path}:{actual_blob}!={expected_blob}")
    features = read_midi(path, "gm1")
    notes = {n["id"]: n for n in features["notes"]}
    segments = pitched_segments(features)
    rows = list(modal_bass_context(
        segments, notes, features["ticks_per_quarter"]))
    by_span = {tuple(r["span_ticks"]): r for r in rows}
    windows = []
    for span in expected_spans:
        row = by_span.get(tuple(span))
        if row is None:
            FAILURES.append(f"window_missing:{rel_path}:{span}")
            windows.append({"span_ticks": span, "found": False})
            continue
        record = window_record(rel_path, row, notes)
        record["found"] = True
        windows.append(record)
    detector = detector_summary(features, rel_path)
    record = {
        "file": rel_path,
        "blob_sha1": actual_blob,
        "blob_expected_sha1": expected_blob,
        "blob_verified_before_read": verified,
        "attacks": len(features["notes"]),
        "ticks_per_quarter": features["ticks_per_quarter"],
        "modal_span_count": len(rows),
        "detector_modal_findings": detector,
        "windows": windows,
    }
    emit(record, sink)
    return record


def main() -> int:
    parser = argparse.ArgumentParser(
        description="H38 melody confrontation over bass-conditioned spans")
    parser.add_argument("--jsonl-out", type=Path, default=None)
    args = parser.parse_args()

    sink = None
    if args.jsonl_out is not None:
        args.jsonl_out.parent.mkdir(parents=True, exist_ok=True)
        sink = args.jsonl_out.open("w", encoding="utf-8")
    try:
        records = [process_file(rel, blob, spans, sink)
                   for rel, blob, spans in WINDOWS]
        hr_facts = hr214_specific_records(records)
        # Témoin d'abstention réel (CM-312): lignes présentes dans le
        # fichier, absentes des trames comptées du premier span.
        cm312_abstentions = []
        for record in records:
            if record["file"] == CM312:
                for window in record["windows"]:
                    cm312_abstentions = [
                        l["line_id"] for l in window["melody"]["lines"]
                        if l["status"] == "abstention"]
        check(cm312_abstentions
              == ["track:3:channel:2", "track:4:channel:3"],
              f"cm312_abstention_witness:{cm312_abstentions}")
        summary = {
            "h38_melody_confrontation": {
                "execution_status": "complete" if not FAILURES else "echec",
                "files_executed": len(records),
                "windows": [
                    {
                        "file": r["file"],
                        "span_ticks": w["span_ticks"],
                        "bass_center_pc": w.get("bass_center_pc"),
                        "exact_compatible_modes_at_bass":
                            w.get("exact_compatible_modes_at_bass"),
                        "observed_lines":
                            w.get("melody", {}).get("observed_line_count"),
                        "abstention_lines":
                            w.get("melody", {}).get("abstention_line_count"),
                        "reconciles_with_global_counts":
                            w.get("reconciles_with_global_counts"),
                    }
                    for r in records for w in r["windows"]],
                "hr214_aeolian_outside_by_line": hr_facts,
                "cm312_abstention_witness_lines": cm312_abstentions,
                "detector_modal_findings": [
                    {"file": r["file"],
                     "findings": r["detector_modal_findings"]}
                    for r in records],
                "failures": FAILURES,
                "limits": [
                    "Degrés relatifs à la classe du grave prise comme "
                    "centre conditionnel des candidats uniquement ; "
                    "aucune ligne n'élit le centre modal et aucun "
                    "verdict mélodique de mode n'est émis "
                    "(melodic_mode_verdict=not_established partout).",
                    "Les faits caractéristiques sont des notes "
                    "extérieures à la collection d'une rotation "
                    "candidate, attribuées à leur ligne source avec "
                    "attaques et ticks recoupés sur les mêmes trames "
                    "que les comptes globaux — pas un verdict de mode "
                    "par la mélodie.",
                    "Une ligne sans note comptée sur les trames "
                    "d'appui du span est une abstention explicite "
                    "(statut, motif, première/dernière hauteur nulles), "
                    "jamais un silence ni une négation musicale.",
                    "Lignes source = partitions piste/canal comptées "
                    "sur les trames d'appui ; l'identité de voix "
                    "musicale, le centre perçu, la fonction et la "
                    "clôture restent not_established.",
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
