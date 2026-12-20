"""H34: marches dont les sonorités ne sont pas coattaquées (tranches actives).

Ce script n'est pas une suite de tests. Exécution bornée, lecture seule sur
les entrées du dépôt, plus une réalisation construite déclarée :

- ``analysis/anamu_analysis/harmonic_syntax.py`` admet une entrée optionnelle
  et distincte ``active_slice_anchors_input`` : les ancrages y sont des
  tranches actives stables (``active_slice_anchors`` : collection littérale
  active à la date, ``keys == active_keys``, racine = plus petite touche
  enregistrée pour classe), lues par ``active_slice_sequence_candidates``
  sous le kind séparé ``active_slice_sequence_candidate``. Le parcours par
  défaut (sans cette entrée) est inchangé.

Cas exercés :

1. Réalisation originale déclarée construite (arpèges décalés, aucune
   coattaque à trois classes) : modèle C–E puis reproduction D–F# à +2
   demi-tons. Sur la base coattaques par défaut : 0 ancrage, 0 marche.
   Sur la base tranches actives : 4 tranches à >=3 classes et 1 marche,
   chaque position exposant tick, plage de tranche, collection, classe
   de racine et identifiants de notes (même exposition que le chemin
   coattaqué, plus la plage de tranche).
2. Parcours par défaut inchangé sur le lot historique : HR-216 garde
   5 formules, 1 récurrence, 1 marche chromatique (ticks 0–5760,
   décalage 10) ; HR-112 garde 4 formules et 1 récurrence. L'ajout des
   tranches actives n'altère pas le préfixe des relations par défaut ;
   sur HR-216 (texte entièrement coattaqué) la base active redétecte la
   même marche sous le kind actif (convergence des deux bases).
3. Dyades exclues des marches via cette base : une réalisation construite
   en dyades racine-tierce n'émet aucune tranche à >=3 classes et aucune
   marche, même si l'on force la construction à deux classes (garde de
   forme <3 classes dans le détecteur).
4. Aucune identité de voix inférée depuis les tranches actives :
   ``voice_identity == 'not_established'`` sur chaque candidate active.

Exécution (racine du dépôt) :
    python analysis/validation/h34_noncoattacked_sequences_execution.py
Chaque ligne émise est un JSON strict ; le statut global n'est
``complete`` que si tous les faits consignés sont observés. En échec, le
script nomme la raison et sort en non-zéro sans statut promu.
"""
from __future__ import annotations

import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ANALYSIS = ROOT / "analysis"
if str(ANALYSIS) not in sys.path:
    sys.path.insert(0, str(ANALYSIS))

from anamu_analysis.midi_io import read_midi  # noqa: E402
from anamu_analysis.harmonic_paths import harmonic_anchors  # noqa: E402
from anamu_analysis.functional_units import functional_units  # noqa: E402
from anamu_analysis.harmonic_syntax import (  # noqa: E402
    active_slice_anchors, active_slice_sequence_candidates,
    harmonic_syntax, sequence_candidates,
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


def verify_blob(rel_path: str, expected_sha: str) -> bool:
    raw = (ROOT / rel_path).read_bytes()
    actual = blob_sha(raw)
    if actual != expected_sha:
        fail(f"blob_mismatch:{rel_path}:{actual}!={expected_sha}")
        return False
    return True


PPQ = 480


def _note(prefix: str, index: int, key: int, onset: int, release: int) -> dict:
    return {"id": f"{prefix}:{index}", "channel": 0, "midi_key": key,
            "onset_tick": onset, "release_tick": release}


def built_arpeggio_case() -> dict:
    """Réalisation originale déclarée : triades arpégées jamais coattaquées.

    Modèle : C majeur [48,52,55] puis E majeur [52,56,59] (pas de racine
    +4, non quintal). Reproduction à +2 demi-tons : D majeur [50,54,57]
    puis F# majeur [54,58,61]. Chaque note entre 480 ticks après la
    précédente et sonne 1440 ticks : à chaque attaque, une seule touche
    nouvelle, donc aucune date ne coattaque trois classes.
    """
    notes = []
    for keys, base in (([48, 52, 55], 0), ([52, 56, 59], 1920),
                       ([50, 54, 57], 3840), ([54, 58, 61], 5760)):
        for offset, key in enumerate(keys):
            onset = base + 480 * offset
            notes.append(_note("built", len(notes), key, onset, onset + 1440))
    return {"ticks_per_quarter": PPQ, "notes": notes}


def built_dyad_case() -> dict:
    """Dyades racine-tierce construites, même géométrie que le modèle."""
    notes = []
    for keys, base in (([48, 52], 0), ([52, 56], 1920),
                       ([50, 54], 3840), ([54, 58], 5760)):
        for offset, key in enumerate(keys):
            onset = base + 480 * offset
            notes.append(_note("dyad", len(notes), key, onset, onset + 1440))
    return {"ticks_per_quarter": PPQ, "notes": notes}


def position_view(candidate: dict) -> list[dict]:
    rows = []
    for block_index, block in enumerate(candidate["blocks"]):
        for position_index, row in enumerate(block):
            rows.append({
                "block_index": block_index,
                "position_in_model": position_index,
                "tick": row["tick"],
                "slice_span_ticks": row["slice_span_ticks"],
                "root_pc": row["root_pc"],
                "keys": row["keys"],
                "active_keys": row["active_keys"],
                "note_ids": row["note_ids"],
                "held_note_ids": row["held_note_ids"],
                "attack_note_ids_at_slice": row["attack_note_ids_at_slice"],
                "attack_group_index": row["attack_group_index"],
            })
    return rows


def run_built_case() -> dict:
    features = built_arpeggio_case()
    coattack = harmonic_anchors(features)
    slices = active_slice_anchors(features)
    units = functional_units(coattack, PPQ)
    default = harmonic_syntax(coattack, units, PPQ)
    with_slices = harmonic_syntax(coattack, units, PPQ,
                                  active_slice_anchors_input=slices)
    candidates = list(active_slice_sequence_candidates(slices, PPQ))
    coattack_marches = list(sequence_candidates(coattack, PPQ))

    checks = {
        "coattack_anchor_count_is_0": len(coattack) == 0,
        "coattack_marche_count_is_0": len(coattack_marches) == 0,
        "active_slice_count_is_4": len(slices) == 4,
        "each_slice_has_3_classes": all(
            len({k % 12 for k in a["keys"]}) == 3 for a in slices),
        "units_status_observed": units["status"] == "observed",
        "default_formula_count_is_0": default["formula_count"] == 0,
        "default_relation_count_is_0": len(default["relations"]) == 0,
        "active_candidate_count_is_1": len(candidates) == 1,
        "syntax_active_count_is_1": with_slices["active_slice_sequence_count"] == 1,
        "default_is_prefix_of_with_slices": (
            [r["kind"] for r in default["relations"]] ==
            [r["kind"] for r in with_slices["relations"][:len(default["relations"])]]),
    }
    candidate = candidates[0] if candidates else {}
    if candidate:
        checks.update({
            "candidate_kind": candidate["kind"] == "active_slice_sequence_candidate",
            "candidate_basis": candidate["anchor_basis"] == "active_slice",
            "candidate_model_size_2": candidate["model_size"] == 2,
            "candidate_shift_2": candidate["reproduction_shift_pc"] == 2,
            "candidate_steps": candidate["model_bass_pc_steps"] == [4],
            "candidate_span": candidate["span_ticks"] == [960, 6720],
            "candidate_timing_equal": candidate["first_reproduction_timing_equal"] is True,
            "candidate_voice_not_established":
                candidate["voice_identity"] == "not_established",
            "candidate_modulation_not_established":
                candidate["tonal_sequence_type_and_modulation"] == "not_established",
            "blocks_expose_tick_span_collection_ids": all(
                row.get("tick") is not None
                and len(row.get("slice_span_ticks") or []) == 2
                and row.get("keys")
                and row.get("note_ids")
                for block in candidate["blocks"] for row in block),
            "block_count_2_positions_2": (
                len(candidate["blocks"]) == 2
                and all(len(b) == 2 for b in candidate["blocks"])),
            "expected_collections": (
                [row["keys"] for block in candidate["blocks"] for row in block] ==
                [[48, 52, 55], [52, 56, 59], [50, 54, 57], [54, 58, 61]]),
            "expected_roots": (
                [row["root_pc"] for block in candidate["blocks"] for row in block] ==
                [0, 4, 2, 6]),
        })
    for name, ok in checks.items():
        if not ok:
            fail(f"built_case_check_failed:{name}")
    emit({"built_case_checks": checks})
    return {
        "case": "built_noncoattacked_arpeggios",
        "declared_construction": (
            "Original declared realization: C major then E major triads "
            "arpeggiated (notes staggered 480 ticks, ringing 1440), "
            "reproduced at +2 semitones as D major then F# major; no date "
            "coattacks three pitch classes."),
        "coattack_anchor_count": len(coattack),
        "active_slice_anchor_count": len(slices),
        "active_slices": [
            {"tick": a["tick"], "slice_span_ticks": a["slice_span_ticks"],
             "root_pc": a["root_pc"], "keys": a["keys"],
             "held_note_count": len(a["held_note_ids"]),
             "attack_note_ids_at_slice": a["attack_note_ids_at_slice"]}
            for a in slices],
        "default_status": default["status"],
        "default_formula_count": default["formula_count"],
        "default_relation_kinds": [r["kind"] for r in default["relations"]],
        "coattack_marche_count": len(coattack_marches),
        "with_slices_active_sequence_count": with_slices["active_slice_sequence_count"],
        "candidates": [position_view(c) for c in candidates],
        "candidate_summaries": [
            {"kind": c["kind"], "anchor_basis": c["anchor_basis"],
             "span_ticks": c["span_ticks"],
             "span_slice_ticks": c["span_slice_ticks"],
             "model_size": c["model_size"],
             "model_bass_pc_steps": c["model_bass_pc_steps"],
             "reproduction_shift_pc": c["reproduction_shift_pc"],
             "fifth_only": c["fifth_only"],
             "internal_onset_profiles": c["internal_onset_profiles"],
             "registered_bass_displacements": c["registered_bass_displacements"],
             "voice_identity": c["voice_identity"]}
            for c in candidates],
    }


def run_dyad_case() -> dict:
    features = built_dyad_case()
    slices = active_slice_anchors(features)
    forced = active_slice_anchors(features, min_pitch_classes=2)
    candidates = list(active_slice_sequence_candidates(slices, PPQ))
    forced_candidates = list(active_slice_sequence_candidates(forced, PPQ))
    checks = {
        "dyad_active_slice_count_is_0": len(slices) == 0,
        "dyad_candidate_count_is_0": len(candidates) == 0,
        "forced_dyad_slice_count_is_4": len(forced) == 4,
        "forced_dyad_candidate_count_is_0": len(forced_candidates) == 0,
        "no_two_class_anchor_in_forced_model": all(
            len({k % 12 for k in a["keys"]}) == 2 for a in forced),
    }
    for name, ok in checks.items():
        if not ok:
            fail(f"dyad_case_check_failed:{name}")
    emit({"dyad_case_checks": checks})
    return {
        "case": "built_root_third_dyads",
        "declared_construction": (
            "Declared dyad-only realization: root-third pairs arpeggiated "
            "at the same dates as the triad model; no slice reaches three "
            "pitch classes."),
        "active_slice_anchor_count_min3": len(slices),
        "active_candidates_min3": len(candidates),
        "forced_min2_slice_count": len(forced),
        "forced_min2_candidate_count": len(forced_candidates),
    }


# Lot historique : mêmes fichiers/blobs que harmonic-syntax ; comptes du
# parcours par défaut figés avant l'extension (HR-216 : 5 formules, 1
# récurrence, 1 marche ; HR-112 : 4 formules, 1 récurrence).
HISTORICAL_CASES = [
    ("docs/courses/berklee/HR-216/exemple.mid",
     "3355aaf3d7b24531202f8d05b1988cf91d254c84", 45, 9, 2, 5, 1, 1),
    ("docs/courses/berklee/HR-112/exemple.mid",
     "d4f4ce1055ef66ef67c9257e08d7284de273464b", 35, 7, 3, 4, 1, 0),
]


def run_historical_case(case: tuple) -> dict:
    rel_path, expected_blob, attacks, anchors_n, units_n, formulas_n, \
        recurrences_n, marches_n = case
    blob_ok = verify_blob(rel_path, expected_blob)
    features = read_midi(ROOT / rel_path)
    coattack = harmonic_anchors(features)
    units = functional_units(coattack, features["ticks_per_quarter"])
    default = harmonic_syntax(coattack, units, features["ticks_per_quarter"])
    slices = active_slice_anchors(features)
    with_slices = harmonic_syntax(coattack, units, features["ticks_per_quarter"],
                                  active_slice_anchors_input=slices)
    kinds = Counter(r["kind"] for r in default["relations"])
    march = next((r for r in default["relations"]
                  if r["kind"] == "multi_sonority_sequence_candidate"), None)
    active_marches = [r for r in with_slices["relations"]
                      if r["kind"] == "active_slice_sequence_candidate"]
    checks = {
        "blob_verified": blob_ok,
        "attack_count": len(features["notes"]) == attacks,
        "anchor_count": len(coattack) == anchors_n,
        "unit_count": len(units["relations"]) == units_n,
        "default_status_observed": default["status"] == "observed",
        "formula_count_default": default["formula_count"] == formulas_n,
        "recurrence_count_default":
            kinds.get("harmonic_formula_recurrence", 0) == recurrences_n,
        "coattack_marche_count_default":
            kinds.get("multi_sonority_sequence_candidate", 0) == marches_n,
        "active_slice_anchor_count_matches": 
            with_slices["active_slice_anchor_count"] == len(slices),
        "with_slices_status_observed": with_slices["status"] == "observed",
        "default_relations_prefix_preserved": (
            [r["kind"] for r in default["relations"]] ==
            [r["kind"] for r in with_slices["relations"][:len(default["relations"])]]),
    }
    if rel_path.endswith("HR-216/exemple.mid"):
        checks.update({
            "hr216_marche_span": bool(march) and march["span_ticks"] == [0, 5760],
            "hr216_marche_shift_10": bool(march) and march["reproduction_shift_pc"] == 10,
            "hr216_marche_model_2": bool(march) and march["model_size"] == 2,
            "hr216_active_redetection": (
                len(active_marches) == 1
                and active_marches[0]["span_ticks"] == [0, 5760]
                and active_marches[0]["reproduction_shift_pc"] == 10),
        })
    for name, ok in checks.items():
        if not ok:
            fail(f"historical_case_check_failed:{rel_path}:{name}")
    emit({"historical_checks": {rel_path: checks}})
    return {
        "file": rel_path,
        "blob_sha1": expected_blob,
        "attacks": attacks,
        "coattack_anchor_count": len(coattack),
        "unit_count": len(units["relations"]),
        "default_formula_count": default["formula_count"],
        "default_relation_kinds": dict(sorted(kinds.items())),
        "default_marche": (
            {"span_ticks": march["span_ticks"], "model_size": march["model_size"],
             "reproduction_shift_pc": march["reproduction_shift_pc"]}
            if march else None),
        "active_slice_anchor_count": len(slices),
        "with_slices_active_sequence_count": with_slices["active_slice_sequence_count"],
        "with_slices_active_marches": [
            {"span_ticks": r["span_ticks"], "model_size": r["model_size"],
             "reproduction_shift_pc": r["reproduction_shift_pc"],
             "anchor_basis": r["anchor_basis"]}
            for r in active_marches],
    }


def main() -> int:
    built = run_built_case()
    emit(built)
    dyads = run_dyad_case()
    emit(dyads)
    rows = []
    for case in HISTORICAL_CASES:
        row = run_historical_case(case)
        rows.append(row)
        emit(row)

    ok = not FAILURES
    emit({
        "h34_noncoattacked_sequences": {
            "status": "complete" if ok else "echec",
            "promoted_status": bool(ok),
            "built_case": built["case"],
            "built_contrast": {
                "coattack_anchors": built["coattack_anchor_count"],
                "coattack_marches": built["coattack_marche_count"],
                "active_slices": built["active_slice_anchor_count"],
                "active_marches": built["with_slices_active_sequence_count"],
            },
            "dyad_case": {
                "active_slices_min3": dyads["active_slice_anchor_count_min3"],
                "active_candidates_min3": dyads["active_candidates_min3"],
                "forced_candidates_min2": dyads["forced_min2_candidate_count"],
            },
            "historical": rows,
            "failures": FAILURES,
            "limits": [
                "Active-slice candidates are cumulative with the coattack "
                "path only when the caller supplies the distinct slice "
                "anchor input; the default harmonic_syntax output is "
                "unchanged (prefix preserved, counts above).",
                "Slice anchors are literal stable active collections: "
                "no voice, line, function or centre is inferred from a "
                "slice; voice_identity stays not_established.",
                "Models keep the historical >=3 pitch-class floor: "
                "promoted root-third dyads never enter a marche through "
                "either basis.",
                "Exact chromatic transposition only on this basis; "
                "diatonic-degree reproduction stays on the coattack "
                "basis (diatonic_sequence_candidates unchanged).",
                "Built realizations are original declared constructions "
                "for this execution, not repertoire witnesses.",
            ],
            "voice_identity": "not_established",
            "tonal_sequence_type_and_modulation": "not_established",
        }
    })
    if not ok:
        print("H34 non-coattacked sequences validation FAILED: "
              + "; ".join(FAILURES), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
