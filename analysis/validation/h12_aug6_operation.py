"""Parcours C09 des sixtes augmentées — opération ``harmony.compare_augmented_sixths``.

Découverte via ``default_registry()`` (domaine ``harmony``, à côté de
``harmony.evaluate_harmonic_intent`` toujours enregistré), exécution réelle
du comparateur public ``anamu.harmony.compare_variants`` sur do majeur et
la mineur, puis cas clé absente et clé illisible : ``RunResult`` bloqué
nommant ``params.key``, sans exception propagée et sans mutation du
document de la révision. Chaque étape émet une ligne JSON ; le statut
global n'est ``complete`` que si chaque fait attendu a été observé.

Ce script n'est pas une suite de tests. Exécution (racine du dépôt) :
    python analysis/validation/h12_aug6_operation.py
"""
from __future__ import annotations

import copy
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "analysis"))

EXPECTED_C_MAJOR = ["Ab-C-F#", "Ab-C-D-F#", "Ab-C-Eb-F#"]
EXPECTED_A_MINOR_ITALIAN = "F-A-D#"


def emit(obj: dict) -> None:
    print(json.dumps(obj, ensure_ascii=False, allow_nan=False, default=str), flush=True)


def main() -> int:
    from anamu.application.model import MusicalDocument, Revision
    from anamu.integration.ports import (
        COMPARE_AUGMENTED_SIXTHS_LIMITATIONS,
        COMPARE_AUGMENTED_SIXTHS_OPERATION_ID,
        HARMONIC_INTENT_OPERATION_ID,
        OperationContext,
        default_registry,
    )

    steps: list[dict] = []
    ok = True

    def step(name: str, observed: bool, **extra) -> None:
        nonlocal ok
        ok = ok and observed
        row = {"step": name, "status": "observed" if observed else "echec"}
        row.update(extra)
        steps.append(row)
        emit(row)

    commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    emit({"checkout": commit})

    document = MusicalDocument(payload={"document_id": "h12-aug6-operation", "events": []})
    revision = Revision(
        revision_id="rev-h12-aug6",
        project_id="projet-h12-aug6",
        document=document,
    )
    document_before = copy.deepcopy(document.to_dict())

    registry = default_registry()
    harmony_ids = [spec.operation_id for spec in registry.list(domain="harmony")]
    spec = registry.get(COMPARE_AUGMENTED_SIXTHS_OPERATION_ID)
    step(
        "decouverte_registre",
        HARMONIC_INTENT_OPERATION_ID in harmony_ids
        and COMPARE_AUGMENTED_SIXTHS_OPERATION_ID in harmony_ids
        and spec.placeholder is False
        and spec.domains == ("harmony",),
        operations_harmony=harmony_ids,
        placeholder=spec.placeholder,
        limitations=list(spec.limitations),
    )

    def run(params: dict):
        return registry.run(
            COMPARE_AUGMENTED_SIXTHS_OPERATION_ID,
            OperationContext(revision=revision, params=params),
        )

    for key, expected_graphies in (("C", EXPECTED_C_MAJOR), ("Am", None)):
        result = run({"key": key})
        data = result.observations[0].data if result.observations else {}
        graphies = list(data.get("graphies") or [])
        resolutions = list(data.get("resolutions") or [])
        german = next((r for r in resolutions if r.get("label") == "Ger+6"), {})
        enharmonic_labels = [
            (r.get("enharmonic") or {}).get("label") for r in resolutions
        ]
        if key == "C":
            observed = (
                result.status.value == "completed"
                and graphies == expected_graphies
                and german.get("parallel_fifth_risk") is True
                and "quintes parallèles" in str(german.get("risk_note") or "")
                and enharmonic_labels == ["V7 incomplet/bII", "V7b5/V", "V7/bII"]
            )
        else:
            observed = (
                result.status.value == "completed"
                and graphies[:1] == [EXPECTED_A_MINOR_ITALIAN]
            )
        step(
            f"execution_{key}",
            observed,
            key=key,
            status=result.status.value,
            termination=result.termination.value,
            graphies=graphies,
            parallel_fifth_risk_allemande=german.get("parallel_fifth_risk"),
            risk_note_allemande=german.get("risk_note"),
            lectures_enharmoniques=enharmonic_labels,
            evaluations=[
                {"level": e.level, "summary": e.summary}
                for e in result.evaluations
            ],
            limits=list(result.limits),
        )

    for name, params in (("cle_absente", {}), ("cle_illisible", {"key": "??"}), ("cle_non_texte", {"key": 42})):
        result = run(params)
        step(
            name,
            result.status.value == "blocked"
            and result.missing_inputs == ("params.key",)
            and document.to_dict() == document_before,
            status=result.status.value,
            termination=result.termination.value,
            missing_inputs=list(result.missing_inputs),
            errors=list(result.errors),
            document_inchange=document.to_dict() == document_before,
        )

    limitations_ok = all(
        phrase in " ".join(COMPARE_AUGMENTED_SIXTHS_LIMITATIONS)
        for phrase in ("tonalité déclarée", "aucune graphie observée", "aucune détection dans un document")
    )
    step(
        "limitations",
        limitations_ok and all(
            limitation in (run({"key": "C"}).limits)
            for limitation in COMPARE_AUGMENTED_SIXTHS_LIMITATIONS
        ),
        limitations=list(COMPARE_AUGMENTED_SIXTHS_LIMITATIONS),
    )

    emit(
        {
            "status": "complete" if ok else "incomplet",
            "steps": [s["step"] + ":" + s["status"] for s in steps],
        }
    )
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
