"""Contrat de couleur de dominante confronté au répertoire jazz existant (chantier 24).

Exécute en lecture seule le noyau natif ``dominant_contrasts`` (profil
``gm1``) sur les six MIDI existants non encore confrontés à ce contrat dans
``dominant-contrast-execution.md`` :

- ``AR-201/exemple.mid`` et ``AR-201/grille-voicing-jazz.mid`` ;
- ``HR-211/substitution-deux-notes-guides.mid`` et
  ``HR-211/une-note-change-iv-majeur-mineur.mid`` ;
- ``HR-214/exemple.mid`` et ``HR-215/exemple.mid``.

Le blob Git de chaque fichier lu est vérifié avant l'exécution ; un écart
fait échouer le parcours avant tout comptage. Les entrées déjà couvertes par
``dominant-contrast-execution.md`` (HR-112, HR-114, HR-212, HR-213, HR-216)
ne sont ni relues ni recomptées comme témoins indépendants ici.

Pour chaque entrée, le script consigne les occurrences par issue immédiate
et par statut d'évidence fonctionnelle, les occurrences altérées admises,
différées et de planing effectivement rapportées par le noyau, ainsi que les
abstentions motivées : budget d'ancrages
(``blocked_anchor_budget``), aucune dominante admissible ni hors contrat sur
les ancrages de co-attaque retenus, ou occurrence hors contrat non classée.
Une absence d'occurrence produite borne l'observation de ce parcours ; elle
n'affirme ni l'absence de dominante ni l'absence de structure musicale dans
l'entrée, et aucun statut ne déduit fonction, cadence, centre, style, blues
ou couleur perçue des seules qualités d'accords. Sortie JSON sur stdout, une
ligne par entrée puis une ligne de totaux ; aucun MIDI nouveau.
"""
import hashlib
import json
from collections import Counter
from pathlib import Path

from anamu_analysis.dominant_contrasts import dominant_contrasts
from anamu_analysis.harmonic_paths import harmonic_anchors
from anamu_analysis.midi_io import read_midi

REPO = Path(__file__).resolve().parents[2]

CASES = (
    ("docs/courses/berklee/AR-201/exemple.mid",
     "59582fba52f85aefc0cf88e44edb6681bac83cba"),
    ("docs/courses/berklee/AR-201/grille-voicing-jazz.mid",
     "5a549ee5fd57178a96ec76b8b88ae3b376b0535b"),
    ("docs/courses/berklee/HR-211/substitution-deux-notes-guides.mid",
     "3f6bb3b1a5d7cc87f23f6c59ad34814762ce376e"),
    ("docs/courses/berklee/HR-211/une-note-change-iv-majeur-mineur.mid",
     "7405cb89eddbeda05c0d6949ac268de12a81110c"),
    ("docs/courses/berklee/HR-214/exemple.mid",
     "ba02e2c01adf996765433944420a868f5a756d28"),
    ("docs/courses/berklee/HR-215/exemple.mid",
     "e7228ce4e0f16bda129b444e26fa2105b7d28846"),
)

ALLOWED_OUTCOMES = {
    "target_arrival", "tritone_substitute_arrival_candidate",
    "target_dominant_continuation", "deceptive_shape_candidate",
    "parallel_dominant_shape", "other_observed_destination",
    "no_next_anchor_within_horizon", "confounded_next_anchor",
    "out_of_contract",
}
ALLOWED_EVIDENCE = {
    "supported_by_direct_reference_arrival_in_segment",
    "deceptive_with_supported_mode",
    "observed_continuation_without_segment_target_support",
    "not_observable_within_horizon_abstention",
    "abstention_out_of_contract_not_classified",
}
ALLOWED_SOURCE_KINDS = {"exact", "altered", "out_of_contract"}


def blob_sha1(raw: bytes) -> str:
    return hashlib.sha1(
        b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()


def compact_occurrence(row: dict) -> dict:
    following = row["following_anchor"]
    evidence = row["functional_evidence_status"]
    edge = row["dominant_edge_to_following"]
    return {
        "anchor_tick": row["anchor"]["tick"],
        "following_anchor_tick": following["tick"] if following else None,
        "keys": list(row["anchor"]["keys"]),
        "following_keys": list(following["keys"]) if following else None,
        "root_pc": row["root_pc"],
        "target_pc": row["target_pc"],
        "segment": row["segment"],
        "source_kind": row["source_kind"],
        "contract_status": row["contract_status"],
        "outcome": row["outcome"],
        "evidence_status": row["evidence_status"],
        "function_status": row["function_status"],
        "tonal_function_established": row["tonal_function_established"],
        "is_abstention": evidence["is_abstention"],
        "abstention_reason": evidence["abstention_reason"],
        "excluded_from_contrast_outcome_counts":
            evidence["excluded_from_contrast_outcome_counts"],
        "basis": evidence["basis"],
        "target_modes": list(row["target_modes"]),
        "substitute_target_modes": list(row["substitute_target_modes"]),
        "deceptive_modes": list(row["deceptive_modes"]),
        "deceptive_mode_support": list(row["deceptive_mode_support"]),
        "deferred_outcome": row["deferred_outcome"],
        "deferred_arrival_tick": evidence["deferred_arrival_tick"],
        "prolongation_status": row["prolongation_status"],
        "prolongation_interruption": row["prolongation_interruption"],
        "dominant_edge_relation": edge["relation"] if edge else None,
        "root_motion_delta_semitones": row["root_motion_delta_semitones"],
        "uniform_line_shift_semitones": row["uniform_line_shift_semitones"],
        "extension_intervals": list(row["extension_intervals"]),
        "alterations": row["alterations"],
        "competing_natural_degrees_present":
            list(row["competing_natural_degrees_present"]),
        "out_of_contract_reasons": list(row["out_of_contract_reasons"]),
    }


def run_case(rel_path: str, expected_blob: str) -> dict:
    raw = (REPO / rel_path).read_bytes()
    actual_blob = blob_sha1(raw)
    assert actual_blob == expected_blob, (
        f"blob mismatch {rel_path}: {actual_blob} != {expected_blob}")
    features = read_midi(REPO / rel_path, "gm1")
    anchors = harmonic_anchors(features, 2)
    candidate_qualities = Counter(
        c["quality"]
        for anchor in anchors
        for c in anchor.get("coattack_candidates", []))
    class_counts = [len({k % 12 for k in a["keys"]}) for a in anchors]

    scope = dominant_contrasts(features)
    status = scope["status"]
    rows = scope["occurrences"]

    for row in rows:
        assert row["outcome"] in ALLOWED_OUTCOMES, (rel_path, row["outcome"])
        assert row["evidence_status"] in ALLOWED_EVIDENCE, (
            rel_path, row["evidence_status"])
        assert row["source_kind"] in ALLOWED_SOURCE_KINDS, (
            rel_path, row["source_kind"])
        assert row["function_status"] == "not_established", rel_path
        assert row["tonal_function_established"] is False, rel_path
        evidence = row["functional_evidence_status"]
        assert evidence["evidence_status"] == row["evidence_status"], rel_path
        assert evidence["function_status"] == "not_established", rel_path
        assert evidence["tonal_function_established"] is False, rel_path
        assert evidence["target_pc"] == row["target_pc"], rel_path
        assert evidence["segment"] == row["segment"], rel_path
        assert evidence["excluded_from_contrast_outcome_counts"] is (
            evidence["is_abstention"]), rel_path

    outcome_counts = dict(Counter(r["outcome"] for r in rows))
    evidence_counts = dict(Counter(r["evidence_status"] for r in rows))
    abstention_count = sum(
        1 for r in rows if r["functional_evidence_status"]["is_abstention"])

    if status == "observed":
        assert scope["outcome_counts"] == outcome_counts, rel_path
        assert scope["functional_evidence_status_counts"] == (
            evidence_counts), rel_path
        assert scope["abstention_count"] == abstention_count, rel_path
        assert scope["altered_source_count"] == sum(
            1 for r in rows if r["source_kind"] == "altered"), rel_path
        assert scope["out_of_contract_count"] == sum(
            1 for r in rows
            if r["contract_status"] == "out_of_contract"), rel_path
        assert scope["deferred_arrival_count"] == sum(
            1 for r in rows if r["deferred_arrival"] is not None), rel_path
        assert scope["prolongation_interrupted_count"] == sum(
            1 for r in rows
            if r["prolongation_status"] == "interrupted"), rel_path
        assert scope["uniform_translation_sequence_count"] == len(
            scope["sequences"]), rel_path
        anchor_count = scope["anchor_count"]
        altered_count = scope["altered_source_count"]
        ooc_count = scope["out_of_contract_count"]
        deferred_count = scope["deferred_arrival_count"]
        interrupted_count = scope["prolongation_interrupted_count"]
        sequence_count = scope["uniform_translation_sequence_count"]
    else:
        assert status == "blocked_anchor_budget", (rel_path, status)
        assert rows == [], rel_path
        anchor_count = len(anchors)
        outcome_counts, evidence_counts = {}, {}
        abstention_count = 0
        altered_count = ooc_count = deferred_count = 0
        interrupted_count = sequence_count = 0

    for relation in scope["relations"]:
        assert relation["functional_evidence_status_counts"] == dict(
            Counter(r["evidence_status"] for r in relation["occurrences"]))
        assert relation["abstention_count"] == sum(
            1 for r in relation["occurrences"]
            if r["functional_evidence_status"]["is_abstention"])
    for sequence in scope["sequences"]:
        members = sequence["occurrences"]
        assert sequence["functional_evidence_status_counts"] == dict(
            Counter(r["evidence_status"] for r in members))
        assert sequence["abstention_count"] == sum(
            1 for r in members
            if r["functional_evidence_status"]["is_abstention"])
        assert len(sequence["uniform_line_shift_semitones_per_step"]) == (
            len(members) - 1)

    if status == "blocked_anchor_budget":
        file_level = {
            "kind": "abstention_budget_ancrages",
            "detail": (
                "budget d'ancrages dépassé (blocked_anchor_budget): "
                "aucune occurrence n'est produite ni comptée pour cette "
                "entrée dans ce parcours"),
        }
    elif not rows:
        file_level = {
            "kind": "abstention_aucune_dominante_admissible",
            "detail": (
                "statut observé avec ancrages retenus, mais aucune lecture "
                "admissible (exacte ou altérée admise) ni hors contrat "
                "explicite n'est produite sur ces ancrages; ce constat borne "
                "l'observation du parcours et n'affirme pas l'absence de "
                "dominante ni de structure musicale dans l'entrée"),
        }
    elif abstention_count == len(rows):
        file_level = {
            "kind": "occurrences_uniquement_en_abstention",
            "detail": (
                "toutes les occurrences produites sont des abstentions "
                "motivées par occurrence (hors contrat non classé, exclues "
                "des comptages d'issues de contraste); aucune arrivée "
                "immédiate, différée ou séquence de planing n'est rapportée "
                "pour cette entrée"),
        }
    else:
        file_level = {
            "kind": "occurrences_observees",
            "detail": (
                "au moins une occurrence non-abstention est rapportée; les "
                "abstentions éventuelles restent listées par occurrence"),
        }

    return {
        "file": rel_path,
        "blob_sha1_expected": expected_blob,
        "blob_sha1_verified": actual_blob,
        "sha256": hashlib.sha256(raw).hexdigest(),
        "attacks": len(features["notes"]),
        "ticks_per_quarter": features["ticks_per_quarter"],
        "end_tick": features["end_tick"],
        "scope_status": status,
        "anchor_count": anchor_count,
        "anchor_pitch_class_count_min": min(class_counts) if class_counts else None,
        "anchor_pitch_class_count_max": max(class_counts) if class_counts else None,
        "anchor_candidate_quality_counts": dict(candidate_qualities),
        "anchors_without_coattack_candidate": sum(
            1 for a in anchors if not a.get("coattack_candidates")),
        "occurrence_count": len(rows),
        "outcome_counts": outcome_counts,
        "evidence_status_counts": evidence_counts,
        "source_kind_counts": dict(Counter(r["source_kind"] for r in rows)),
        "altered_source_count": altered_count,
        "out_of_contract_count": ooc_count,
        "deferred_arrival_count": deferred_count,
        "prolongation_interrupted_count": interrupted_count,
        "uniform_translation_sequence_count": sequence_count,
        "abstention_count": abstention_count,
        "file_level": file_level,
        "occurrences": [compact_occurrence(r) for r in rows],
        "relations": [{
            "kind": r["kind"],
            "root_pc": r["root_pc"],
            "pitch_classes": list(r["pitch_classes"]),
            "span_ticks": list(r["span_ticks"]),
            "outcomes": dict(r["outcomes"]),
            "functional_evidence_status_counts":
                dict(r["functional_evidence_status_counts"]),
            "abstention_count": r["abstention_count"],
        } for r in scope["relations"]],
        "sequences": [{
            "kind": s["kind"],
            "root_pcs": list(s["root_pcs"]),
            "source_ticks": list(s["source_ticks"]),
            "uniform_line_shift_semitones_per_step":
                list(s["uniform_line_shift_semitones_per_step"]),
            "functional_evidence_status_counts":
                dict(s["functional_evidence_status_counts"]),
            "abstention_count": s["abstention_count"],
        } for s in scope["sequences"]],
    }


def main() -> int:
    results = [run_case(rel, blob) for rel, blob in CASES]
    for row in results:
        print(json.dumps(row, ensure_ascii=False, sort_keys=True), flush=True)
    totals = {
        "h24_dominant_colour_repertoire_totals": {
            "files": len(results),
            "attacks": sum(r["attacks"] for r in results),
            "anchor_count": sum(r["anchor_count"] for r in results),
            "occurrence_count": sum(r["occurrence_count"] for r in results),
            "outcome_counts": dict(sum(
                (Counter(r["outcome_counts"]) for r in results), Counter())),
            "evidence_status_counts": dict(sum(
                (Counter(r["evidence_status_counts"]) for r in results),
                Counter())),
            "altered_source_count": sum(
                r["altered_source_count"] for r in results),
            "out_of_contract_count": sum(
                r["out_of_contract_count"] for r in results),
            "deferred_arrival_count": sum(
                r["deferred_arrival_count"] for r in results),
            "uniform_translation_sequence_count": sum(
                r["uniform_translation_sequence_count"] for r in results),
            "abstention_count": sum(
                r["abstention_count"] for r in results),
            "relation_count": sum(len(r["relations"]) for r in results),
        },
    }
    print(json.dumps(totals, ensure_ascii=False, sort_keys=True), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
