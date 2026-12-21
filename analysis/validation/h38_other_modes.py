"""H38: confronter d'autres modes jazzisés complets conditionnés au grave.

Chantier 38 — Harmonie modale de jazz, centres modaux et emprunts non
fonctionnels. Le seul témoin positif antérieur est HR-214 : ré dorien
complet conditionné par la basse ré (MIDI 38), si naturel excluant une
compatibilité exacte avec ré éolien, sans établir le centre perceptif
(voir ``analysis/examples/harmonic-geometry-modal-execution.md``).

Ce script n'est pas une suite de tests. Exécution bornée, lecture seule
sur les entrées réelles du dépôt, aucun nouveau détecteur : il réutilise
le mécanisme existant ``modal_bass_context`` (primitives partagées
``persistent_bass_support``, ``MODE_NAMES``/``SCALES``, comptages d'attaques
uniques et de durées actives écrêtées), exactement comme l'intègre
``detectors.tonal_context`` sous le profil explicite ``gm1``.

Périmètre balayé (borné, déclaré) :

- les MIDI de cours jazz du dépôt : ``docs/courses/berklee/HR-*/*.mid``
  (11 fichiers : HR-112, HR-114, HR-211×3, HR-212×2, HR-213, HR-214,
  HR-215, HR-216) ;
- si présents localement, les témoins corpus déjà acquis :
  ``corpus/opera/items/*/score.mid`` (439 partitions complètes ; les
  ``vocal.mid`` monodiques n'y sont pas balayés car ils n'offrent par
  construction aucun appui grave polyphonique — ils sont comptés comme
  hors périmètre déclaré, pas comme absents).

Pour chaque fichier balayé, le rapport donne :

- le nombre de groupes d'appui grave ``bass_support_groups`` retenus
  (groupes ayant passé les jointures de ``modal_bass_context`` : appuis
  adjacents de même hauteur/partition séparés d'au plus un quart de
  noire) et le nombre de groupes abstenus (groupes pour lesquels
  ``compare_bass_modes`` rend ``None`` : support cumulé < 4 noires ou
  < 5 classes observées) — retenus + abstenus = groupes totaux ;
- pour chaque groupe retenu, par rotation complète observée
  (``complete_collection_observed`` : les 7 classes de la collection
  sont toutes présentes dans la fenêtre, sans classe extérieure), les
  classes extérieures (``outside_pitch_classes``) avec leurs attaques
  uniques (``outside_attack_count``) et leurs durées actives écrêtées
  (``outside_note_ticks``), plus degrés observés, classes manquantes,
  span en ticks, basse, collection et centres équivalents de la même
  collection.

Gardes (vérifiées par le script, échec nommé sinon) :

- aucune sortie n'établit ``centre_and_modal_function`` : chaque ligne
  retenue porte ``center_and_modal_function == 'not_established'`` et
  la clé ne prend jamais une autre valeur ;
- les centres équivalents de la même collection restent listés : pour
  chaque rotation complète, ``equivalent_mode_centers`` contient les
  7 rotations (ionien…locrien) de la même collection diatonique ;
- tout mode autre que dorien positif est localisé (fichier, span en
  ticks, basse, collection) ou explicitement déclaré absent du stock
  balayé (``absent_modes`` par mode, limité au stock balayé — aucune
  absence musicale n'est inférée) ;
- HR-214 reproduit le témoin historique : span [0, 15278], basse 38,
  collection {0,2,4,5,7,9,11}, dorien comme unique rotation complète
  conditionnée au grave, 2 attaques et 3638 ticks actifs de si naturel
  (pc 11) excluant ré éolien.

Exécution (racine du dépôt) :
    python analysis/validation/h38_other_modes.py
Optionnellement ``--output PATH`` (hors dépôt, ex. sous le tmp opérateur)
persiste le rapport JSON complet ; sans l'option, rien n'est écrit.
Chaque ligne émise est un JSON strict ; le statut global n'est
``complete`` que si tous les faits consignés sont observés. En échec,
le script nomme la raison et sort en non-zéro sans statut promu.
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
if str(ANALYSIS) not in sys.path:
    sys.path.insert(0, str(ANALYSIS))

from anamu_analysis.cp_profiles import MODE_NAMES  # noqa: E402
from anamu_analysis.detectors import pitched_segments  # noqa: E402
from anamu_analysis.midi_io import read_midi  # noqa: E402
from anamu_analysis.modal_bass_context import (  # noqa: E402
    bass_support_groups, modal_bass_context,
)

FAILURES: list[str] = []


def fail(reason: str) -> None:
    FAILURES.append(reason)


def emit(obj: dict) -> None:
    print(json.dumps(obj, ensure_ascii=False, allow_nan=False, default=str),
          flush=True)


def blob_sha(raw: bytes) -> str:
    return hashlib.sha1(
        b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()


def scan_file(rel_path: str) -> dict:
    """Balaye un MIDI réel via le détecteur existant, profil gm1 explicite."""
    path = ROOT / rel_path
    raw = path.read_bytes()
    features = read_midi(path, "gm1")
    segments = pitched_segments(features)
    notes = {n["id"]: n for n in features["notes"]}
    ppq = features["ticks_per_quarter"]
    groups = list(bass_support_groups(segments, notes, ppq))
    rows = list(modal_bass_context(segments, notes, ppq))
    retained = len(rows)
    abstained = len(groups) - retained
    if abstained < 0:
        fail(f"retained_exceeds_groups:{rel_path}:{retained}>{len(groups)}")

    def by_pc(mapping: dict) -> dict[str, int]:
        # Clés pc entières du détecteur, sérialisées en chaînes JSON.
        return {str(k): v for k, v in sorted(mapping.items())}

    complete_rotations = []
    for row in rows:
        if row.get("center_and_modal_function") != "not_established":
            fail(f"center_established:{rel_path}:{row.get('span_ticks')}:"
                 f"{row.get('center_and_modal_function')!r}")
        for cand in row["candidates"]:
            if not cand["complete_collection_observed"]:
                continue
            equiv = cand["equivalent_mode_centers"]
            if {e["mode_rotation"] for e in equiv} != set(MODE_NAMES) \
                    or len(equiv) != len(MODE_NAMES):
                fail(f"equivalent_centers_incomplete:{rel_path}:"
                     f"{cand['mode_rotation']}")
            complete_rotations.append({
                "mode_rotation": cand["mode_rotation"],
                "span_ticks": row["span_ticks"],
                "bass_midi_key": row["bass_midi_key"],
                "bass_center_pc": row["bass_center_pc"],
                "collection": cand["collection"],
                "equivalent_ionian_center_pc":
                    cand["equivalent_ionian_center_pc"],
                "outside_pitch_classes": cand["outside_pitch_classes"],
                "outside_attack_count": cand["outside_attack_count"],
                "outside_note_ticks": cand["outside_note_ticks"],
                "missing_pitch_classes": cand["missing_pitch_classes"],
                "observed_degree_intervals":
                    cand["observed_degree_intervals"],
                "equivalent_mode_centers": equiv,
                "center_and_modal_function":
                    row["center_and_modal_function"],
            })
    return {
        "file": rel_path,
        "git_blob_sha1": blob_sha(raw),
        "sha256": hashlib.sha256(raw).hexdigest(),
        "byte_size": len(raw),
        "ticks_per_quarter": ppq,
        "attack_count": len(features["notes"]),
        "end_tick": features["end_tick"],
        "bass_support_group_count": len(groups),
        "bass_support_groups_retained": retained,
        "bass_support_groups_abstained": abstained,
        "retained_spans": [
            {"span_ticks": r["span_ticks"], "bass_midi_key": r["bass_midi_key"],
             "bass_center_pc": r["bass_center_pc"],
             "observed_pitch_classes": r["observed_pitch_classes"],
             "attack_counts_by_pc": by_pc(r["attack_counts_by_pc"]),
             "note_ticks_by_pc": by_pc(r["note_ticks_by_pc"])}
            for r in rows],
        "complete_rotations": complete_rotations,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output", default=None,
        help="chemin du rapport JSON complet (hors dépôt recommandé)")
    args = parser.parse_args()

    hr_files = sorted(
        str(p.relative_to(ROOT))
        for p in (ROOT / "docs/courses/berklee").glob("HR-*/*.mid"))
    corpus_files = sorted(
        str(p.relative_to(ROOT))
        for p in (ROOT / "corpus/opera/items").glob("*/score.mid"))
    vocal_files = sorted(
        str(p.relative_to(ROOT))
        for p in (ROOT / "corpus/opera/items").glob("*/vocal.mid"))

    emit({"h38_inventory": {
        "hr_jazz_course_midi_count": len(hr_files),
        "hr_jazz_course_midi_files": hr_files,
        "corpus_opera_score_midi_count": len(corpus_files),
        "corpus_opera_vocal_midi_out_of_scope_count": len(vocal_files),
        "profile": "gm1 (explicite; canal 9 exclu des sonorités)",
        "mechanism": "anamu_analysis.modal_bass_context (existant, "
                     "aucun nouveau détecteur)",
    }})

    rows: list[dict] = []
    for rel_path in hr_files + corpus_files:
        try:
            row = scan_file(rel_path)
        except Exception as exc:  # lecture/analyse impossible: nommé, non promu
            fail(f"scan_failed:{rel_path}:{type(exc).__name__}:{exc}")
            row = {"file": rel_path, "scan_error":
                   f"{type(exc).__name__}: {exc}",
                   "bass_support_groups_retained": 0,
                   "bass_support_groups_abstained": 0,
                   "complete_rotations": []}
        rows.append(row)
        emit(row)

    mode_counts: Counter = Counter()
    non_dorian_witnesses: dict[str, list[dict]] = {}
    for row in rows:
        for rot in row["complete_rotations"]:
            mode_counts[rot["mode_rotation"]] += 1
            if rot["mode_rotation"] != "dorian":
                non_dorian_witnesses.setdefault(
                    rot["mode_rotation"], []).append({
                        "file": row["file"],
                        "span_ticks": rot["span_ticks"],
                        "bass_midi_key": rot["bass_midi_key"],
                        "bass_center_pc": rot["bass_center_pc"],
                        "collection": rot["collection"],
                        "outside_attack_count": rot["outside_attack_count"],
                        "outside_note_ticks": rot["outside_note_ticks"],
                    })

    # Garde HR-214 : témoin historique reproduit à l'identique.
    hr214 = next((r for r in rows
                  if r["file"] == "docs/courses/berklee/HR-214/exemple.mid"),
                 None)
    hr214_checks = {}
    if hr214 is None:
        fail("hr214_missing_from_sweep")
    else:
        rots = hr214["complete_rotations"]
        dor = next((r for r in rots if r["mode_rotation"] == "dorian"), None)
        aeolian = None
        hr214_checks = {
            "single_complete_rotation_dorian":
                [r["mode_rotation"] for r in rots] == ["dorian"],
            "span_0_15278": bool(dor) and dor["span_ticks"] == [0, 15278],
            "bass_midi_38": bool(dor) and dor["bass_midi_key"] == 38,
            "collection_c_major_pcs":
                bool(dor) and dor["collection"] == [0, 2, 4, 5, 7, 9, 11],
            "no_outside_class": bool(dor) and dor["outside_pitch_classes"] == [],
            "si_naturel_2_attacks_3638_ticks": (
                hr214["retained_spans"][0]["attack_counts_by_pc"].get("11") == 2
                and hr214["retained_spans"][0]["note_ticks_by_pc"].get("11") == 3638),
            "equivalent_centers_7_listed": bool(dor) and {
                e["mode_rotation"] for e in dor["equivalent_mode_centers"]
            } == set(MODE_NAMES),
            "center_not_established": bool(dor) and all(
                r["center_and_modal_function"] == "not_established"
                for r in rots),
        }
        for name, ok in hr214_checks.items():
            if not ok:
                fail(f"hr214_check_failed:{name}")
    emit({"hr214_historical_checks": hr214_checks})

    # Garde globale : aucun centre établi nulle part dans le balayage.
    established = [
        (r["file"], rot["span_ticks"])
        for r in rows for rot in r["complete_rotations"]
        if rot["center_and_modal_function"] != "not_established"]
    if established:
        fail(f"center_established_somewhere:{established[:5]}")

    absent_modes = [m for m in MODE_NAMES if mode_counts.get(m, 0) == 0]
    summary = {
        "status": "complete" if not FAILURES else "echec",
        "promoted_status": not FAILURES,
        "files_swept": len(rows),
        "hr_files_swept": len(hr_files),
        "corpus_score_files_swept": len(corpus_files),
        "corpus_vocal_files_out_of_scope": len(vocal_files),
        "bass_support_groups_retained_total": sum(
            r["bass_support_groups_retained"] for r in rows),
        "bass_support_groups_abstained_total": sum(
            r["bass_support_groups_abstained"] for r in rows),
        "complete_rotation_counts_by_mode": {
            m: mode_counts.get(m, 0) for m in MODE_NAMES},
        "absent_modes_in_swept_stock": absent_modes,
        "absence_scope_note": (
            "Modes déclarés absents le sont uniquement du stock balayé "
            "ci-dessus (HR-* + corpus/opera/items/*/score.mid au commit "
            "examiné) ; aucune absence musicale générale n'est inférée."),
        "non_dorian_complete_rotation_witnesses": non_dorian_witnesses,
        "hr214_checks": hr214_checks,
        "center_and_modal_function": "not_established",
        "limits": [
            "Rotation complète = collection diatonique de 7 classes "
            "exactement observée dans la fenêtre d'appui grave "
            "(complete_collection_observed) ; une fenêtre incomplète "
            "(<7 classes) ou avec classe extérieure n'est jamais promue "
            "mode, même si une rotation conditionnelle l'admettrait.",
            "Compatibilité conditionnée à la basse comme centre candidat ; "
            "les 7 centres équivalents de la même collection restent "
            "listés pour chaque rotation complète et aucun centre "
            "perceptif ni fonction modale n'est établi.",
            "Appui grave = plus petite touche du partition source "
            "(track/canal), pas une voix de basse inférée ; jointures "
            "existant du détecteur (silences brefs <= 1/4 de noire entre "
            "segments adjacents, >= 4 noires cumulées, >= 5 classes).",
            "Attaques uniques et durées actives écrêtées à la fenêtre ; "
            "aucune résonance à travers les silences n'est ajoutée.",
            "Profil gm1 explicite : le canal 9 (percussion) est exclu des "
            "sonorités ; l'orthographe, la fonction harmonique, la cadence "
            "et le style restent non établis.",
            "Corpus : seules les partitions complètes score.mid déjà "
            "acquises localement sont balayées ; les vocal.mid monodiques "
            "et les unpacked/* par instrument sont hors périmètre "
            "déclaré, pas des absences.",
        ],
        "failures": FAILURES,
    }
    emit({"h38_other_modes": summary})
    if args.output:
        report = {"inventory": {
                      "hr_jazz_course_midi_files": hr_files,
                      "corpus_score_midi_count": len(corpus_files),
                      "corpus_vocal_midi_out_of_scope_count": len(vocal_files)},
                  "files": rows, "summary": summary}
        Path(args.output).write_text(
            json.dumps(report, ensure_ascii=False, indent=1, allow_nan=False),
            encoding="utf-8")
    if FAILURES:
        print("H38 other-modes validation FAILED: " + "; ".join(FAILURES),
              file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
