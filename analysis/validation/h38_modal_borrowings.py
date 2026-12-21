"""H38: preuve d'exécution des candidats d'emprunt non fonctionnels en span modal.

Ce script exécute le parcours natif existant sur les MIDI réels cités,
sans suite de tests :

- ``anamu_analysis.detectors.tonal_context`` (via ``read_midi`` profil
  ``gm1`` et ``pitched_segments`` exactement comme le détecteur) émet,
  pour chaque span de ``modal_bass_context``, les findings
  ``modal_bass_cadential_confrontation`` (joint modal/cadentiel, avec
  les ``borrowing_candidates`` et leur support cadentiel dans le span)
  et ``modal_bass_borrowing_candidates`` (mêmes candidats sans le joint).
- Les candidats sandwich ``parallel_minor_borrowing_candidate`` de
  ``tonal_context_relations`` sont lus sur les mêmes entrées pour
  comparer explicitement les témoins et éviter tout double comptage.

Témoins réels mobilisés :

- HR-214 ``exemple.mid`` : span [0, 15278], appui ré (pc 2), ré dorien
  exact et complet, aucun candidat cadentiel. Attendu : 0 candidat
  d'emprunt (la collection conditionnée couvre tout le span).
- MTE-1316 ``exemple.mid`` : span [0, 7680], appui do (pc 0), aucune
  rotation exacte (ionien meilleur). Attendu : Cm7 [1920, 3840],
  degré 1 du mineur naturel parallèle en do, étranger à la collection
  ionienne conditionnée (pcs 3 et 10 dehors), sans support cadentiel
  dans le span (strict 0, arêtes 0) -> couleur candidate seulement.
- CM-221 ``trois-voix-une-descente.mid`` : span [30720, 35938], appui
  fa♯ (pc 6), mixolydien meilleur. Attendu : F♯m7 [35280, 35438],
  degré 1 du mineur naturel parallèle en fa♯, avec support cadentiel
  dans le span (arête dominante overlapping_span partageant une note),
  jamais une fonction ni une modulation établie.
- MTE-1221 ``meme-touche-fa-diese-sol-bemol.mid`` : span [9600, 13440],
  appui sol (pc 7), aucune rotation exacte. Le Cm de [9600, 11520] est
  exact sous le mineur harmonique de sol (variante du centre) : il ne
  doit pas être classé emprunt. Seul le G de [11520, 13440] peut
  apparaître (degré 1 majeur en sol, sous les rotations mineures
  retenues), sans support cadentiel.
- HR-211 ``une-note-change-iv-majeur-mineur.mid`` et MTE-12042
  ``exemple.mid`` : témoins d'emprunt documentés du lot tonal (iv/Fm
  en do). Aucun span modal n'y est produit ; le sandwich de HR-211
  (Fm [26880, 28800], degré 4 mineur naturel en do, entre arrivées
  G7->C) est le témoin de comparaison : disjoint des spans modaux,
  il ne doit compter ni comme candidat modal ni être décompté deux fois.

Contrôles bornés (échec = sortie 1, jamais promus en capacité) :

- empreinte blob Git de chaque MIDI revérifiée avant lecture ;
- chaque candidat publié porte échelle source, rôle exact
  (``diatonic_roles_for_scale``), span de trame localisé, classes
  étrangères à la collection conditionnée et indicateur
  ``cadential_support_in_span`` issu de la confrontation vérifiée ;
- un accord expliqué par une variante harmonique/mélodique du centre
  n'apparaît jamais parmi les candidats ;
- tout candidat sans support cadentiel reste
  ``borrowing_colour_candidate_without_cadential_support`` avec
  ``function=not_established_colours_candidate_only`` et
  ``modulation=not_established`` ; avec support, le libellé reste
  candidat et la fonction reste non établie ;
- comparaison sandwich : intersection vide entre les trames sandwich
  et les trames candidates modales sur le lot mobilisé.

Sorties : une ligne JSON par fichier sur stdout, puis une ligne de
synthesis ; ``--jsonl-out`` écrit les mêmes lignes dans le fichier
choisi (utiliser le répertoire tmp imposé par l'environnement pour
les sorties volumineuses). Ce script n'est pas une suite de tests.
Exécution depuis la racine :

    python analysis/validation/h38_modal_borrowings.py \
        --jsonl-out /mnt/new-home/leon-linux/home/leon/projects/devagent/data/tmp/h38-borrowings.jsonl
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
from anamu_analysis.tonal_context import SCALES, TONAL_SCALE_VARIANTS, diatonic_roles_for_scale

# (chemin relatif, blob Git attendu)
FILES = [
    ("docs/courses/berklee/HR-214/exemple.mid",
     "ba02e2c01adf996765433944420a868f5a756d28"),
    ("docs/courses/udem/MTE-1316/exemple.mid",
     "99da7bc2bc7a6dc1c507028d6c24d25989caf333"),
    ("docs/courses/berklee/CM-221/trois-voix-une-descente.mid",
     "9aaa59dd4fd84bd6cc44d6dd23efcce342c3e07d"),
    ("docs/courses/udem/MTE-1221/meme-touche-fa-diese-sol-bemol.mid",
     "17700a57c7d95f4dfb825c63042113fa8970d928"),
    ("docs/courses/berklee/HR-211/une-note-change-iv-majeur-mineur.mid",
     "7405cb89eddbeda05c0d6949ac268de12a81110c"),
    ("docs/courses/udem/MTE-12042/exemple.mid",
     "d9cfd98c3c532c0c672595f4e83b04bab724ce50"),
]

# Attentes bornées par fichier : (span modal, trame candidate, rotation,
# échelle source, racine pc, degré, support cadentiel attendu ou None,
# support strict/arêtes attendus du span ou None).
EXPECTATIONS = {
    "docs/courses/berklee/HR-214/exemple.mid": {
        "spans": {tuple([0, 15278]): {"borrowings": [], "strict": 0, "edges": 0}},
    },
    "docs/courses/udem/MTE-1316/exemple.mid": {
        "spans": {tuple([0, 7680]): {
            "borrowings": [([1920, 3840], "ionian", "natural_minor", 0, 1, False)],
            "strict": 0, "edges": 0}},
    },
    "docs/courses/berklee/CM-221/trois-voix-une-descente.mid": {
        "spans": {tuple([30720, 35938]): {
            "borrowings": [([35280, 35438], "mixolydian", "natural_minor", 6, 1, True)],
            "strict": 0, "edges": 8}},
    },
    "docs/courses/udem/MTE-1221/meme-touche-fa-diese-sol-bemol.mid": {
        "spans": {tuple([9600, 13440]): {
            "borrowings": [([11520, 13440], "aeolian", "major", 7, 1, False),
                            ([11520, 13440], "phrygian", "major", 7, 1, False)],
            "strict": 0, "edges": 2}},
        # Le Cm [9600, 11520] est expliqué par la variante harmonique
        # du centre sol : jamais un candidat, sous aucune rotation.
        "excluded_frames": [[9600, 11520]],
    },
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


def borrowing_summary(cand: dict) -> dict:
    return {
        "frame_span_ticks": cand["frame_span_ticks"],
        "pitch_classes": cand["pitch_classes"],
        "note_ids": cand["note_ids"],
        "conditioned_rotation": cand["conditioned_rotation"],
        "conditioned_center_pc": cand["conditioned_center_pc"],
        "conditioned_collection": cand["conditioned_collection"],
        "conditioned_ionian_center_pc": cand["conditioned_ionian_center_pc"],
        "source_scale": cand["source_scale"],
        "source_center_pc": cand["source_center_pc"],
        "source_roles": cand["source_roles"],
        "outside_conditioned_pitch_classes":
            cand["outside_conditioned_pitch_classes"],
        "cadential_support_in_span": cand.get("cadential_support_in_span"),
        "cadential_support_kinds": cand.get("cadential_support_kinds"),
        "colour_label": cand.get("colour_label"),
        "function": cand["function"],
        "modulation": cand["modulation"],
        "center_established": cand["center_established"],
    }


def process_file(rel_path: str, expected_blob: str, sink) -> dict:
    path = ROOT / rel_path
    raw = path.read_bytes()
    actual_blob = blob_sha(raw)
    verified = actual_blob == expected_blob
    tag = rel_path
    if not verified:
        FAILURES.append(f"blob_mismatch:{tag}:{actual_blob}!={expected_blob}")
    features = read_midi(path, "gm1")
    rows = tonal_context(features)
    confrontations = [r for r in rows
                      if r.get("kind") == "modal_bass_cadential_confrontation"]
    standalones = [r for r in rows
                   if r.get("kind") == "modal_bass_borrowing_candidates"]
    by_span = {tuple(r["span_ticks"]): r for r in confrontations}
    standalone_by_span = {tuple(r["span_ticks"]): r for r in standalones}

    windows = []
    all_borrowings = []
    for r in confrontations:
        span = tuple(r["span_ticks"])
        cand = r["candidate_interpretations"][0] if r["candidate_interpretations"] else {}
        borrowings = cand.get("borrowing_candidates", [])
        all_borrowings.extend(borrowings)
        observed = r["observed"]
        # Le finding autonome publie les mêmes candidats (sans le joint).
        solo = standalone_by_span.get(span)
        solo_count = len(solo["candidate_interpretations"]) if solo else -1
        if solo_count != len(borrowings):
            FAILURES.append(f"standalone_count_mismatch:{tag}:{span}:{solo_count}!={len(borrowings)}")
        windows.append({
            "span_ticks": list(span),
            "bass_center_pc": observed.get("bass_center_pc"),
            "exact_compatible_modes_at_bass": observed.get("exact_compatible_modes_at_bass"),
            "cadential_candidate_count": observed.get("cadential_candidate_count"),
            "dominant_edge_candidate_count": observed.get("dominant_edge_candidate_count"),
            "borrowing_candidate_count": observed.get("borrowing_candidate_count"),
            "borrowing_candidates": [borrowing_summary(b) for b in borrowings],
            "center_and_modal_function": observed.get("center_and_modal_function"),
            "modulation": observed.get("modulation"),
        })
        # Contrôles génériques du contrat sur chaque candidat publié.
        for b in borrowings:
            where = f"{tag}:{span}:{b['frame_span_ticks']}:{b['conditioned_rotation']}"
            if b["function"] != "not_established_colours_candidate_only":
                FAILURES.append(f"function_promoted:{where}")
            if b["modulation"] != "not_established" or b["center_established"]:
                FAILURES.append(f"modulation_or_center_promoted:{where}")
            if not b["outside_conditioned_pitch_classes"]:
                FAILURES.append(f"not_foreign_to_conditioned:{where}")
            # Rôle exact revérifié indépendamment du détecteur.
            intervals = (TONAL_SCALE_VARIANTS["natural_minor"]
                         if b["source_scale"] == "natural_minor" else SCALES["major"])
            keys = [pc for pc in b["pitch_classes"]]
            # diatonic_roles_for_scale attend des hauteurs ; les classes suffisent.
            recheck = diatonic_roles_for_scale(keys, b["source_center_pc"], intervals)
            if [(x["degree"], x["root_pc"], x["chord_size"]) for x in recheck] != \
               [(x["degree"], x["root_pc"], x["chord_size"]) for x in b["source_roles"]]:
                FAILURES.append(f"role_recheck_mismatch:{where}:{recheck}!={b['source_roles']}")
            # Une variante harmonique/mélodique du centre explique ce
            # candidat : il ne devrait jamais avoir été publié.
            for variant in ("harmonic_minor", "melodic_minor"):
                explained = diatonic_roles_for_scale(
                    keys, b["conditioned_center_pc"], TONAL_SCALE_VARIANTS[variant])
                if explained:
                    FAILURES.append(f"variant_explained_but_published:{where}:{variant}")
            if not b.get("cadential_support_in_span"):
                if b.get("colour_label") != "borrowing_colour_candidate_without_cadential_support":
                    FAILURES.append(f"unsupported_label_wrong:{where}:{b.get('colour_label')}")
                if b.get("cadential_support_kinds"):
                    FAILURES.append(f"unsupported_kinds_nonempty:{where}")
            else:
                if b.get("colour_label") != "borrowing_candidate_with_cadential_support_in_span":
                    FAILURES.append(f"supported_label_wrong:{where}:{b.get('colour_label')}")
        if observed.get("center_and_modal_function") != "not_established":
            FAILURES.append(f"center_promoted:{tag}:{span}")
        # Le finding joint ne porte pas de champ modulation propre (None) ;
        # la non-modulation se lit sur chaque candidat ci-dessus.

    # Attentes bornées par témoin.
    expectations = EXPECTATIONS.get(rel_path, {})
    for span, want in expectations.get("spans", {}).items():
        row = by_span.get(span)
        if row is None:
            FAILURES.append(f"window_missing:{tag}:{list(span)}")
            continue
        if want.get("strict") is not None and \
                row["observed"].get("cadential_candidate_count") != want["strict"]:
            FAILURES.append(f"strict_count_mismatch:{tag}:{span}")
        if want.get("edges") is not None and \
                row["observed"].get("dominant_edge_candidate_count") != want["edges"]:
            FAILURES.append(f"edge_count_mismatch:{tag}:{span}")
        got = {(tuple(b["frame_span_ticks"]), b["conditioned_rotation"],
                b["source_scale"], b["source_center_pc"],
                b["source_roles"][0]["degree"], b.get("cadential_support_in_span"))
               for b in row["candidate_interpretations"][0].get("borrowing_candidates", [])}
        wanted = {(tuple(frame), rot, scale, root, degree, support)
                  for frame, rot, scale, root, degree, support in want["borrowings"]}
        if got != wanted:
            FAILURES.append(f"borrowings_mismatch:{tag}:{span}:got={sorted(got)}!=want={sorted(wanted)}")
    for frame in expectations.get("excluded_frames", []):
        if any(b["frame_span_ticks"] == frame for b in all_borrowings):
            FAILURES.append(f"variant_frame_classified_borrowing:{tag}:{frame}")

    # Comparaison sandwich : témoins explicites, jamais décomptés deux fois.
    sandwich = []
    for r in rows:
        for c in r.get("candidate_interpretations", []) or []:
            if isinstance(c, dict) and c.get("relation") == "parallel_minor_borrowing_candidate":
                frame = r["observed"].get("chord_span_ticks")
                sandwich.append({
                    "relation": c["relation"],
                    "frame_span_ticks": frame,
                    "target_pc": c.get("target_pc"),
                    "borrowed_roles": c.get("borrowed_roles"),
                    "outside_major_pitch_classes": c.get("outside_major_pitch_classes"),
                    "evidence_indices": c.get("evidence_indices"),
                })
                # Le sandwich exige deux arrivées majeures autour (avant
                # et après) : c'est sa condition propre, distincte du span.
    modal_frames = {tuple(b["frame_span_ticks"]) for b in all_borrowings}
    sandwich_frames = {tuple(s["frame_span_ticks"]) for s in sandwich
                       if s["frame_span_ticks"] is not None}
    overlap = modal_frames & sandwich_frames
    if overlap:
        FAILURES.append(f"sandwich_modal_overlap:{tag}:{sorted(overlap)}")
    # Témoin iv/Fm documenté du lot tonal (HR-211 une-note) : le sandwich
    # Fm doit être présent exactement une fois, sans span modal associé.
    if rel_path.endswith("une-note-change-iv-majeur-mineur.mid"):
        want = [s for s in sandwich if s["frame_span_ticks"] == [26880, 28800]
                and s["borrowed_roles"] == [{"degree": 4, "root_pc": 5, "chord_size": 3,
                                             "intervals": [0, 3, 7]}]]
        if len(want) != 1:
            FAILURES.append(f"iv_sandwich_witness_missing:{tag}:{sandwich}")
        if confrontations:
            FAILURES.append(f"iv_temoin_has_modal_span_unexpected:{tag}:{windows}")
        if all_borrowings:
            FAILURES.append(f"iv_temoin_borrowings_unexpected:{tag}:{all_borrowings}")

    record = {
        "file": rel_path,
        "blob_sha1": actual_blob,
        "blob_expected_sha1": expected_blob,
        "blob_verified_before_read": verified,
        "attacks": len(features["notes"]),
        "ticks_per_quarter": features["ticks_per_quarter"],
        "confrontation_finding_count": len(confrontations),
        "standalone_borrowing_finding_count": len(standalones),
        "windows": windows,
        "sandwich_candidates": sandwich,
        "sandwich_modal_frame_overlap": sorted([list(x) for x in overlap]),
    }
    emit(record, sink)
    return record


def main() -> int:
    parser = argparse.ArgumentParser(
        description="H38 modal borrowing candidates execution proof")
    parser.add_argument("--jsonl-out", type=Path, default=None)
    args = parser.parse_args()

    sink = None
    if args.jsonl_out is not None:
        args.jsonl_out.parent.mkdir(parents=True, exist_ok=True)
        sink = args.jsonl_out.open("w", encoding="utf-8")
    try:
        records = [process_file(rel, blob, sink) for rel, blob in FILES]
        total_borrowings = sum(len(w["borrowing_candidates"])
                               for r in records for w in r["windows"])
        total_sandwich = sum(len(r["sandwich_candidates"]) for r in records)
        summary = {
            "h38_modal_borrowings": {
                "execution_status": "complete" if not FAILURES else "echec",
                "files_executed": len(records),
                "borrowing_candidates_total": total_borrowings,
                "sandwich_candidates_total": total_sandwich,
                "windows": [
                    {
                        "file": r["file"],
                        "span_ticks": w["span_ticks"],
                        "bass_center_pc": w.get("bass_center_pc"),
                        "borrowing_candidate_count": w.get("borrowing_candidate_count"),
                        "candidates": [
                            {
                                "frame_span_ticks": b["frame_span_ticks"],
                                "conditioned_rotation": b["conditioned_rotation"],
                                "source_scale": b["source_scale"],
                                "source_center_pc": b["source_center_pc"],
                                "degree": b["source_roles"][0]["degree"],
                                "cadential_support_in_span": b["cadential_support_in_span"],
                                "colour_label": b["colour_label"],
                            } for b in w["borrowing_candidates"]],
                    }
                    for r in records for w in r["windows"]],
                "sandwich_by_file": [
                    {"file": r["file"], "count": len(r["sandwich_candidates"]),
                     "frames": [s["frame_span_ticks"] for s in r["sandwich_candidates"]],
                     "overlap_with_modal": r["sandwich_modal_frame_overlap"]}
                    for r in records],
                "failures": FAILURES,
                "limits": [
                    "Candidats d'échange parallèle au centre grave, exacts et étrangers à la collection "
                    "conditionnée ; un accord expliqué par une variante harmonique/mélodique du même "
                    "centre n'est jamais un candidat.",
                    "Sans support cadentiel dans le span : couleur candidate seulement. Avec support "
                    "(forme stricte ou arête dominante overlapping_span partageant une note) : "
                    "toujours candidat, jamais fonction ni modulation établie.",
                    "Une arrivée à la fin du span (at_span_end) ne soutient jamais un candidat.",
                    "Le sandwich parallèle-mineur exige deux arrivées majeures ; il est disjoint des "
                    "spans modaux sur le lot mobilisé (HR-211 iv/Fm sans span modal, MTE-12042 sans "
                    "sandwich ni span) : aucun témoin n'est compté deux fois.",
                    "Rotations conditionnelles au grave uniquement ; centre, fonction et modulation "
                    "restent not_established.",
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
