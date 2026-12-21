"""H32 (BWV 846) : découpage U.S.H. candidat sur le prélude cité par Beaudet.

Lecture seule. Le kern ``wtc1p01.krn`` épinglé (blob Git
``2ce4e85ed4ed262d82d9ab84ee02b8c8201654ae``, humdrum-tools/bach-wtc master)
est récupéré, son blob revérifié avant toute lecture, puis lu par le lecteur
natif ``read_kern`` (PPQ 480, liaisons fusionnées, double division initiale
spine:1 -> spine:1/spine:2/spine:3 au tick 0). Aucun lecteur kern général
nouveau, aucune redistribution du corpus.

Le patron d'adaptateur local des validations H26 est réutilisé tel quel :
des ancres de coattaque au format de ``harmonic_anchors`` (documenté dans
``analysis/anamu_analysis/harmonic_paths.py`` : groupes d'attaque simultanés,
``keys`` = touches coattaquées, ``active_keys`` = sonorité active complète,
``root_pc`` = plus petite touche coattaquée) sont construites depuis les
événements écrits du lecteur natif, puis le pont d'arrivée cadentiel
(``arrival_bridge.bridge_arrival_anchors``, utilisé par le détecteur
``jazz_voicing_context``) peut promouvoir uniquement des dyades racine-tierce
à des bords V-I déjà supportés. Les unités candidates (``functional_units``)
et les partitions candidates (``ush_candidate_partitions``) sont ensuite
calculées par les noyaux natifs, sans modification du noyau.

Pour ce prélude en arpège, la coattaque stricte est quasi vide (545 dates
d'attaque distinctes, une seule avec >=3 classes de hauteur coattaquées : la
barrière d'accord finale). L'adaptateur rapporte donc deux lectures
d'ancrage explicites et bornées, jamais confondues :

- ``coattack_strict`` : patron H26 littéral (``keys`` = touches attaquées à
  la date). Résultat observé sur le fichier épinglé : 1 ancre, 0 unité,
  0 partition — l'absence est rapportée comme telle, pas comblée.
- ``active_sonority`` : ``keys`` = sonorité active à la date d'attaque
  (identique à ``active_keys``), l'adaptateur étant alors équivalent au
  patron ``harmonic_anchors`` appliqué à des notes synthétiques issues des
  spines (canal 0, identifiants spine:ligne conservés). Avec le pont
  d'arrivée H26 appliqué comme dans le détecteur. Résultat observé :
  0 unité candidate malgré les ancres — le noyau exige une dominante en
  position fondamentale immédiatement suivie d'une tonique en position
  fondamentale, absentes sur les sonorités actives de cet arpège (les
  dominantes de fonction y sont en inversion ou sans tonique suivante en
  position fondamentale). L'absence est consignée avec ses motifs, jamais
  compensée par une sonorité inventée.

Dans les deux lectures, les unités et partitions candidates sont rapportées
par plage de ticks et de mesures (mesures lues comparative­ement depuis les
barlines numériques du kern, pas comme vérité terrain), avec zones non
couvertes et chevauchements explicites. Aucune phrase, modulation,
segmentation définitive ni clôture n'est affirmée : tous les champs
``phrase_boundary`` / ``global_segmentation`` / ``modulation`` / ``closure``
restent ``not_established``, vérifiés avant émission.

Ce script n'est pas une suite de tests. Exécution (racine du dépôt) :
    python analysis/validation/h32_bwv846_ush.py
Chaque ligne émise est un JSON strict ; le statut global n'est ``complete``
que si le blob concorde, les comptes de lecture réels du fichier épinglé
sont observés (549 attaques écrites, 545 dates, fin 67200, 36 barlines,
double division initiale), les ancres sont consignées et aucun statut
n'est promu. En échec, le script nomme la raison et sort en non-zéro sans
statut promu. Aucun rapport n'est écrit dans le dépôt : la sortie JSON va
sur stdout (le workflow la capture en artefact).
"""
from __future__ import annotations

import copy
import json
import sys
import subprocess
from collections import Counter, defaultdict
from hashlib import sha1
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[2]
ANALYSIS = ROOT / "analysis"
if str(ANALYSIS) not in sys.path:
    sys.path.insert(0, str(ANALYSIS))
from anamu_analysis.run_workspace import run_tempdir as _run_tempdir

from anamu_analysis.kern_io import read_kern  # noqa: E402
from anamu_analysis.arrival_bridge import bridge_arrival_anchors  # noqa: E402
from anamu_analysis.functional_units import functional_units  # noqa: E402
from anamu_analysis.ush_segmentation import ush_candidate_partitions  # noqa: E402
from anamu_analysis.harmonic_paths import harmonic_anchors  # noqa: E402
from anamu_analysis.jazz_voicings import chord_candidates  # noqa: E402
from anamu_analysis.score_tonal_context import written_frames  # noqa: E402

FAILURES: list[str] = []

SOURCE_URL = "https://raw.githubusercontent.com/humdrum-tools/bach-wtc/master/kern/wtc1p01.krn"
SOURCE_BLOB = "2ce4e85ed4ed262d82d9ab84ee02b8c8201654ae"

# Comptes observés du lecteur natif sur le fichier épinglé (h26_double_split_native).
EXPECTED = {
    "written_attacks": 549,
    "written_events_pitched": 615,
    "written_events_rest": 132,
    "distinct_attack_dates": 545,
    "end_tick": 67200,
    "numeric_barlines": 35,
    "total_barlines": 36,
    "spine_notes": 546,
    "chord_barriers": 1,
}

ADAPTER_LIMITS = [
    "Adaptateur local borné au patron H26 : ancres au format harmonic_anchors construites depuis les événements écrits (spines à liaisons fusionnées, barrière d'accord non séparée) lus par read_kern ; aucun lecteur kern général nouveau, aucune sonorité inventée, aucune voix structurelle inférée.",
    "Double division initiale : les trois spines spine:1/spine:2/spine:3 naissent au tick 0 (topologie spine_split rows 21/22, première donnée row 23) ; l'adaptateur ne redistribue ni ne fusionne les spines, il lit les dates d'attaque et les sonorités actives littérales.",
    "Ornements non développés : la lecture retient 'sic; ossia excluded; ornaments not expanded; chords not separated' du lecteur natif ; aucun ornement n'est expandé ni supprimé de la sonorité active, et la barrière d'accord finale (spine:1:row:601:chord) reste un événement groupé dont les touches membres sont seulement énumérées pour la sonorité active.",
    "Coattaque stricte quasi vide sur cet arpège : une seule date possède >=3 classes de hauteur coattaquées (la barrière finale) ; l'absence d'unités sur cette lecture est une absence bornée à ce patron d'ancrage, pas une absence de structure musicale ni une segmentation définitive.",
    "Lecture active : keys = sonorité active à la date d'attaque (identique à active_keys) ; le noyau fonctionnel exige alors une dominante en position fondamentale suivie d'une tonique en position fondamentale sur des ancres consécutives, condition non remplie sur les sonorités de cet arpège (résultat observé : 0 unité) ; cet échec n'est pas compensé.",
    "La mesure est une coordonnée comparative lue depuis les barlines numériques du kern (1920 ticks par mesure en 4/4, PPQ 480), pas une vérité terrain de segmentation ; aucune phrase, modulation, frontière de phrase ni clôture n'est établie.",
]


def fail(reason: str) -> None:
    FAILURES.append(reason)


def emit(obj: dict) -> None:
    print(json.dumps(obj, ensure_ascii=False, allow_nan=False, default=str), flush=True)


def blob_sha(raw: bytes) -> str:
    return sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()


def group_index_map(attack_ticks: list[int]) -> dict[int, int]:
    return {t: i for i, t in enumerate(attack_ticks)}


def build_sounding_notes(score: dict) -> list[dict]:
    """Notes sonnantes littérales : spines à liaisons fusionnées + barrière éclatée en touches membres (énumération seulement, événement groupé conservé ailleurs)."""
    notes = []
    for line, events in score["spines"].items():
        for event in events:
            if event["kind"] == "note":
                notes.append({
                    "id": event["id"], "line": line, "midi_key": event["midi_key"],
                    "onset_tick": event["onset_tick"], "release_tick": event["release_tick"],
                    "attack": True, "source_event_kind": "note",
                })
            elif event["kind"] == "chord_barrier":
                for key in event["midi_keys"]:
                    notes.append({
                        "id": f"{event['id']}:{key}", "line": line, "midi_key": key,
                        "onset_tick": event["onset_tick"], "release_tick": event["release_tick"],
                        "attack": True, "source_event_kind": "chord_barrier_member",
                        "barrier_id": event["id"],
                    })
    notes.sort(key=lambda n: (n["onset_tick"], n["midi_key"], n["id"]))
    return notes


def _qualities(keys: list[int]) -> list[dict]:
    return [c for c in chord_candidates(keys) if c["bass_is_root"] and c["root_present"]]


def build_anchors(score: dict, sounding: list[dict], mode: str, min_pitch_classes: int = 3) -> list[dict]:
    """Ancres au format harmonic_anchors. mode='coattack_strict' : keys = touches attaquées. mode='active_sonority' : keys = sonorité active à la date."""
    attack_ticks = sorted({n["onset_tick"] for n in sounding})
    gidx = group_index_map(attack_ticks)
    anchors = []
    for tick in attack_ticks:
        active = [n for n in sounding if n["onset_tick"] <= tick < n["release_tick"]]
        attacks = [n for n in sounding if n["onset_tick"] == tick]
        held = [n for n in active if n["onset_tick"] < tick]
        active_keys = sorted(n["midi_key"] for n in active)
        attack_keys = sorted(n["midi_key"] for n in attacks)
        keys = list(attack_keys) if mode == "coattack_strict" else list(active_keys)
        if len({k % 12 for k in keys}) < min_pitch_classes:
            continue
        anchors.append({
            "tick": tick,
            "attack_group_index": gidx[tick],
            "keys": keys,
            "root_pc": min(keys) % 12 if keys else None,
            "note_ids": [n["id"] for n in attacks],
            "held_note_ids": [n["id"] for n in held],
            "active_keys": active_keys,
            "coattack_candidates": _qualities(keys),
            "active_candidates": _qualities(active_keys),
        })
    return anchors


def build_features_from_sounding(sounding: list[dict], ppq: int) -> dict:
    """Features au format read_midi pour réutiliser harmonic_anchors tel quel (canal 0, pas de percussion)."""
    return {
        "ticks_per_quarter": ppq,
        "notes": [
            {"id": n["id"], "channel": 0, "midi_key": n["midi_key"],
             "onset_tick": n["onset_tick"], "release_tick": n["release_tick"]}
            for n in sounding
        ],
    }


def measure_of_tick(tick: int, barline_ticks: list[int]) -> int | None:
    """Mesure (1-based) contenant le tick, d'après les barlines numériques ; None avant la première / après la dernière bornée connue."""
    # barline_ticks[0] == 0 (=1-), puis une mesure par 1920 ticks ; la dernière barline listée est le ==|! final.
    if tick < barline_ticks[0]:
        return None
    for i in range(len(barline_ticks) - 1):
        if barline_ticks[i] <= tick < barline_ticks[i + 1]:
            return i + 1
    if tick >= barline_ticks[-1]:
        return len(barline_ticks)
    return None


def tick_range_to_measures(lo: int, hi: int, barline_ticks: list[int]) -> dict:
    return {
        "tick_range": [lo, hi],
        "measures": [measure_of_tick(lo, barline_ticks), measure_of_tick(hi, barline_ticks)],
        "measure_span": [measure_of_tick(lo, barline_ticks), measure_of_tick(hi, barline_ticks)],
    }


def check_candidate_only(label: str, report: dict) -> None:
    if report.get("partition_status") != "candidate":
        fail(f"{label}_partition_status_not_candidate:{report.get('partition_status')!r}")
    for field in ("phrase_boundary", "global_segmentation", "modulation", "closure"):
        if report.get(field) != "not_established":
            fail(f"{label}_report_{field}_promoted:{report.get(field)!r}")
    for p in report.get("partitions") or []:
        if p.get("status") != "candidate":
            fail(f"{label}_partition_status_not_candidate:p{p.get('partition_index')}")
        for field in ("phrase_boundary", "global_segmentation", "modulation", "closure"):
            if p.get(field) != "not_established":
                fail(f"{label}_partition_{field}_promoted:p{p.get('partition_index')}")
        for seg in p.get("segments") or []:
            if seg.get("status") != "candidate":
                fail(f"{label}_segment_status_not_candidate:u{seg.get('unit_index')}")
            for field in ("phrase_boundary", "global_segmentation", "closure"):
                if seg.get(field) != "not_established":
                    fail(f"{label}_segment_{field}_promoted:u{seg.get('unit_index')}")
        horizon = report.get("anchor_count")
        covered = set(p.get("covered_anchor_indices") or [])
        uncovered = set(p.get("uncovered_anchor_indices") or [])
        if horizon is not None and covered | uncovered != set(range(horizon)):
            fail(f"{label}_coverage_not_anchor_horizon:p{p.get('partition_index')}")
        if covered & uncovered:
            fail(f"{label}_coverage_overlap:p{p.get('partition_index')}")


def anchor_measure_view(anchors: list[dict], barline_ticks: list[int]) -> list[dict]:
    return [
        {
            "anchor_index": i,
            "tick": a["tick"],
            "measure": measure_of_tick(a["tick"], barline_ticks),
            "attack_group_index": a["attack_group_index"],
            "keys": a["keys"],
            "root_pc": a["root_pc"],
            "note_id_count": len(a["note_ids"]),
        }
        for i, a in enumerate(anchors)
    ]


def run_reading(label: str, score: dict, sounding: list[dict], barline_ticks: list[int],
                anchors_plain: list[dict], frames: list[dict]) -> dict:
    ppq = score["ticks_per_quarter"]
    # Pont d'arrivée H26 : patron du détecteur jazz_voicing_context (dyades min_pc=2 + frames écrites).
    # Sur les frames écrites de ce prélude, cadential_arrivals ne produit aucune arrivée (vérifié) ;
    # le pont est donc appliqué tel quel et son compte consigné, jamais forcé.
    anchors3 = anchors_plain
    dyad_anchors = build_anchors(score, sounding,
                                  "active_sonority" if label == "active_sonority" else "coattack_strict",
                                  min_pitch_classes=2)
    bridge = bridge_arrival_anchors(frames, anchors3, dyad_anchors)
    functional_anchors = bridge["anchors"]
    before = copy.deepcopy(functional_anchors)
    units = functional_units(functional_anchors, ppq)
    relations = units.get("relations") or []
    report = ush_candidate_partitions(units, anchors=functional_anchors, ppq=ppq)
    if functional_anchors != before:
        fail(f"{label}_ush_input_mutated")
    # functional_units ne doit pas muter les ancres d'entrée (copie défensive vérifiée par deepcopy ci-dessus sur la liste passée au noyau U.S.H.).
    check_candidate_only(label, report)

    def unit_view(u: dict) -> dict:
        span = u.get("span_ticks")
        return {
            "kind": u.get("kind"),
            "tonic_pc": u.get("tonic_pc"),
            "mode": u.get("mode"),
            "start_index": u.get("start_index"),
            "end_index": u.get("end_index"),
            "span_ticks": span,
            "measures": ([measure_of_tick(span[0], barline_ticks),
                          measure_of_tick(span[1], barline_ticks)] if span else None),
            "terminal": u.get("terminal"),
            "anchor_shape": u.get("anchor_shape"),
            "principal_dominant_index": u.get("principal_dominant_index"),
        }

    def partition_view(p: dict) -> dict:
        span = p.get("span_ticks")
        zones = []
        for z in p.get("uncovered_anchor_zones") or []:
            tr = z.get("tick_range")
            zones.append({
                "position": z.get("position"),
                "anchor_range": z.get("anchor_range"),
                "anchor_indices": z.get("anchor_indices"),
                "tick_range": tr,
                "measures": ([measure_of_tick(tr[0], barline_ticks),
                              measure_of_tick(tr[1], barline_ticks)] if tr else None),
                "beyond_search_horizon": z.get("beyond_search_horizon"),
            })
        return {
            "partition_index": p.get("partition_index"),
            "status": p.get("status"),
            "unit_indices": p.get("unit_indices"),
            "span_ticks": span,
            "measures": ([measure_of_tick(span[0], barline_ticks),
                          measure_of_tick(span[1], barline_ticks)] if span else None),
            "covered_anchor_indices": p.get("covered_anchor_indices"),
            "uncovered_anchor_indices": p.get("uncovered_anchor_indices"),
            "uncovered_anchor_zones": zones,
            "shared_boundary_anchor_indices": p.get("shared_boundary_anchor_indices"),
            "excluded_conflicting_unit_indices": p.get("excluded_conflicting_unit_indices"),
            "nested_competing_units": [
                {"unit_index": n.get("unit_index"), "enclosing_unit_index": n.get("enclosing_unit_index")}
                for n in p.get("nested_competing_units") or []
            ],
        }

    row = {
        "reading": label,
        "anchor_basis": "coattack_strict" if label == "coattack_strict" else "active_sonority_at_attack_date",
        "plain_anchor_count": len(anchors_plain),
        "dyad_anchor_count_min_pc2": len(dyad_anchors),
        "bridge_original_anchor_count": bridge.get("original_anchor_count"),
        "bridge_promoted_anchor_count": bridge.get("promoted_anchor_count"),
        "bridge_relation_count": len(bridge.get("relations") or []),
        "functional_anchor_count": len(functional_anchors),
        "functional_anchor_ticks": [a["tick"] for a in functional_anchors],
        "functional_anchor_measures": [measure_of_tick(a["tick"], barline_ticks) for a in functional_anchors],
        "units_status": units.get("status"),
        "unit_count": len(relations),
        "units": [unit_view(u) for u in relations],
        "partitions_status": report.get("partition_status"),
        "enumeration_status": report.get("enumeration_status"),
        "partition_count": report.get("partition_count"),
        "partitions": [partition_view(p) for p in report.get("partitions") or []],
        "unresolved_overlap_zones": [
            {"unit_indices": z.get("unit_indices"), "geometry": z.get("geometry"),
             "anchor_range": z.get("anchor_range")}
            for z in report.get("unresolved_overlap_zones") or []
        ],
        "report_level_uncovered_anchor_zone": (
            {**report["report_level_uncovered_anchor_zone"],
             "measures": [measure_of_tick(report["report_level_uncovered_anchor_zone"]["tick_range"][0], barline_ticks),
                          measure_of_tick(report["report_level_uncovered_anchor_zone"]["tick_range"][1], barline_ticks)]
             if report.get("report_level_uncovered_anchor_zone") and report["report_level_uncovered_anchor_zone"].get("tick_range")
             else report.get("report_level_uncovered_anchor_zone")}
        ),
        "phrase_boundary": report.get("phrase_boundary"),
        "global_segmentation": report.get("global_segmentation"),
        "modulation": report.get("modulation"),
        "closure": report.get("closure"),
    }
    # JSON strict round-trip
    json.loads(json.dumps(row, ensure_ascii=False, allow_nan=False))
    return row


def main() -> int:
    commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    emit({"checkout": commit})

    with _run_tempdir('h32-bwv846-ush') as tmp:
        with urlopen(SOURCE_URL, timeout=60) as response:
            raw = response.read()
        actual_blob = blob_sha(raw)
        emit({"source": SOURCE_URL, "expected_blob": SOURCE_BLOB, "actual_blob": actual_blob,
              "blob_verified": actual_blob == SOURCE_BLOB, "bytes": len(raw)})
        if actual_blob != SOURCE_BLOB:
            fail(f"source_blob_mismatch:{actual_blob}!={SOURCE_BLOB}")
            emit({"h32_bwv846_ush": {"status": "echec", "promoted_status": False, "failures": FAILURES}})
            return 1
        path = Path(tmp) / "wtc1p01.krn"
        path.write_bytes(raw)
        score = read_kern(path)
    ppq = score["ticks_per_quarter"]

    written_pitched_attacks = [e for e in score["written_events"]
                               if e["kind"] == "pitched" and e["attack"]]
    written_pitched = [e for e in score["written_events"] if e["kind"] == "pitched"]
    written_rests = [e for e in score["written_events"] if e["kind"] == "rest"]
    attack_dates = sorted({e["onset_tick"] for e in written_pitched_attacks})
    spine_notes = [e for evs in score["spines"].values() for e in evs if e["kind"] == "note"]
    chord_barriers = [e for evs in score["spines"].values() for e in evs if e["kind"] == "chord_barrier"]
    numeric_barlines = [b for b in score["barlines"] if b["label"][1:2].isdigit()]
    barline_ticks = [b["tick"] for b in score["barlines"]]

    counts = {
        "written_pitched_attacks": len(written_pitched_attacks),
        "written_events_pitched": len(written_pitched),
        "written_events_rest": len(written_rests),
        "distinct_attack_dates": len(attack_dates),
        "end_tick": score["end_tick"],
        "numeric_barlines": len(numeric_barlines),
        "total_barlines": len(score["barlines"]),
        "spine_notes": len(spine_notes),
        "chord_barriers": len(chord_barriers),
        "spine_event_counts": {k: len(v) for k, v in score["spines"].items()},
    }
    emit({"score": {
        "source_blob": SOURCE_BLOB,
        "verified_blob": actual_blob,
        "reading": score["reading"],
        "ticks_per_quarter": ppq,
        "line_start_ticks": score["line_start_ticks"],
        "spine_topology": score["spine_topology"],
        "counts": counts,
        "barline_labels": [b["label"] for b in score["barlines"]],
    }})

    checks = {
        "written_attacks_549": counts["written_pitched_attacks"] == EXPECTED["written_attacks"],
        "written_pitched_615": counts["written_events_pitched"] == EXPECTED["written_events_pitched"],
        "written_rests_132": counts["written_events_rest"] == EXPECTED["written_events_rest"],
        "distinct_dates_545": counts["distinct_attack_dates"] == EXPECTED["distinct_attack_dates"],
        "end_tick_67200": counts["end_tick"] == EXPECTED["end_tick"],
        "numeric_barlines_35": counts["numeric_barlines"] == EXPECTED["numeric_barlines"],
        "total_barlines_36": counts["total_barlines"] == EXPECTED["total_barlines"],
        "spine_notes_546": counts["spine_notes"] == EXPECTED["spine_notes"],
        "chord_barriers_1": counts["chord_barriers"] == EXPECTED["chord_barriers"],
        "ppq_480": ppq == 480,
        "double_initial_split": score["spine_topology"] == [
            {"kind": "spine_split", "tick": 0, "source_row": 21, "first_data_row": 23,
             "parent": "spine:1", "children": ["spine:1", "spine:3"]},
            {"kind": "spine_split", "tick": 0, "source_row": 22, "first_data_row": 23,
             "parent": "spine:1", "children": ["spine:1", "spine:2"]},
        ],
        "ornaments_not_expanded_reading": "ornaments not expanded" in score["reading"],
    }
    for name, ok in checks.items():
        if not ok:
            fail(f"score_check_failed:{name}")
    emit({"score_checks": checks})

    sounding = build_sounding_notes(score)
    frames = written_frames(score["spines"])
    emit({"sounding_notes": len(sounding), "written_frames": len(frames),
          "frame_span_ticks_sample": [f["span"] for f in frames[:3]]})

    # Lecture 1 : coattaque stricte (patron H26 littéral).
    anchors_strict = build_anchors(score, sounding, "coattack_strict", min_pitch_classes=3)
    # Contrôle croisé : même patron via harmonic_anchors sur features synthétiques.
    feats = build_features_from_sounding(sounding, ppq)
    anchors_strict_midi = harmonic_anchors(feats, min_pitch_classes=3)
    if [a["tick"] for a in anchors_strict] != [a["tick"] for a in anchors_strict_midi]:
        fail("strict_anchor_ticks_differ_from_harmonic_anchors")
    if [a["keys"] for a in anchors_strict] != [a["keys"] for a in anchors_strict_midi]:
        fail("strict_anchor_keys_differ_from_harmonic_anchors")
    emit({"strict_crosscheck": {
        "adapter_anchor_count": len(anchors_strict),
        "harmonic_anchors_count": len(anchors_strict_midi),
        "ticks_match": [a["tick"] for a in anchors_strict] == [a["tick"] for a in anchors_strict_midi],
        "anchor_ticks": [a["tick"] for a in anchors_strict],
        "anchor_keys": [a["keys"] for a in anchors_strict],
    }})

    strict_row = run_reading("coattack_strict", score, sounding, barline_ticks, anchors_strict, frames)
    emit(strict_row)

    # Lecture 2 : sonorité active à la date d'attaque (équivalent harmonic_anchors sur features synthétiques avec keys=actives).
    anchors_active = build_anchors(score, sounding, "active_sonority", min_pitch_classes=3)
    emit({"active_anchor_view": {
        "anchor_count": len(anchors_active),
        "first_anchors": anchor_measure_view(anchors_active[:8], barline_ticks),
        "last_anchor": anchor_measure_view(anchors_active[-1:], barline_ticks),
    }})
    active_row = run_reading("active_sonority", score, sounding, barline_ticks, anchors_active, frames)
    emit(active_row)

    # Faits observés attendus sur le fichier épinglé (comptes reproduits par le lecteur natif) :
    # coattaque stricte -> 1 ancre, 0 unité, 0 partition ; active -> ancres relevées, 0 unité, 0 partition.
    # Ces faits sont des constats bornés à l'adaptateur, jamais des promotions.
    observed_facts = {
        "strict_anchor_count_is_1": strict_row["plain_anchor_count"] == 1,
        "strict_unit_count_is_0": strict_row["unit_count"] == 0,
        "strict_partition_count_is_0": strict_row["partition_count"] == 0,
        "active_unit_count_is_0": active_row["unit_count"] == 0,
        "active_partition_count_is_0": active_row["partition_count"] == 0,
        "strict_anchor_at_final_barrier": (
            len(anchors_strict) == 1 and anchors_strict[0]["tick"] == 65280
            and chord_barriers and anchors_strict[0]["tick"] == chord_barriers[0]["onset_tick"]
        ),
    }
    for name, ok in observed_facts.items():
        if not ok:
            fail(f"observed_fact_failed:{name}")
    emit({"observed_facts": observed_facts})

    ok = not FAILURES
    emit({
        "h32_bwv846_ush": {
            "status": "complete" if ok else "echec",
            "promoted_status": bool(ok),
            "source_blob": SOURCE_BLOB,
            "actual_blob": actual_blob,
            "ticks_per_quarter": ppq,
            "counts": counts,
            "strict": {k: strict_row[k] for k in (
                "reading", "plain_anchor_count", "functional_anchor_count",
                "unit_count", "partition_count", "enumeration_status")},
            "active": {k: active_row[k] for k in (
                "reading", "plain_anchor_count", "functional_anchor_count",
                "unit_count", "partition_count", "enumeration_status")},
            "failures": FAILURES,
            "limits": ADAPTER_LIMITS,
            "phrase_boundary": "not_established",
            "global_segmentation": "not_established",
            "modulation": "not_established",
            "closure": "not_established",
        }
    })
    if not ok:
        print("H32 BWV 846 USH validation FAILED: " + "; ".join(FAILURES), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
