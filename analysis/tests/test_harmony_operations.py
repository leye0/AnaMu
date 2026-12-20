"""Publication des operations d'harmonie au registre d'integration (J1).

Verifie le contrat de `anamu.harmony.operations` consomme par
`anamu.integration.ports` : specs `harmony.*` listees apres enregistrement
explicite, execution via le registre avec params minimaux rendant les
`to_dict` des fonctions pures dans un `RunResult` serialisable, absence
d'effet de bord a l'import, et refus propre du double enregistrement.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

from anamu.application.errors import ValidationFailed
from anamu.application.model import Revision, RunStatus
from anamu.harmony import register_operations
from anamu.harmony.chords import parse_roman
from anamu.harmony.harmonize import cadence_proposals, harmonize_soprano
from anamu.harmony.pitch import Key
from anamu.harmony.progression import analyze, cadence_at, prepare_v
from anamu.harmony.voices import realize_pair
from anamu.integration.ports import (
    OPERATION_FAMILIES,
    OperationContext,
    OperationRegistry,
    default_registry,
)

KEY_C = Key.parse("C")
REVISION = Revision(revision_id="rev-harmony-ops", project_id="test")

EXPECTED_IDS = {
    "harmony.analyze",
    "harmony.prepare_v",
    "harmony.cadence_at",
    "harmony.harmonize_soprano",
    "harmony.cadence_proposals",
    "harmony.realize_pair",
}


def _registry() -> OperationRegistry:
    return register_operations(OperationRegistry())


def _run(registry: OperationRegistry, operation_id: str, params: dict):
    return registry.run(operation_id, OperationContext(revision=REVISION, params=params))


def _data(result) -> dict:
    assert result.status is RunStatus.COMPLETED, result.to_dict()
    assert result.observations, result.to_dict()
    json.dumps(result.to_dict())
    return result.observations[0].data


def test_register_operations_lists_declared_specs():
    registry = _registry()
    specs = registry.list(domain="harmony")
    assert {spec.operation_id for spec in specs} == EXPECTED_IDS
    assert {spec.operation_id for spec in registry.list()} == EXPECTED_IDS
    for spec in specs:
        assert spec.operation_id.startswith("harmony.")
        assert spec.version
        assert spec.family in OPERATION_FAMILIES
        assert "harmony" in spec.domains
        assert spec.capabilities
        assert spec.objective
        assert spec.to_dict()["family"] == spec.family
    described = registry.describe()
    assert described["count"] == len(EXPECTED_IDS)
    assert "harmony" in described["domains"]


def test_analyze_via_registry_carries_pure_to_dict():
    result = _run(_registry(), "harmony.analyze", {"key": "C", "chords": ["ii", "V", "I"]})
    assert result.operation_id == "harmony.analyze"
    assert _data(result)["analysis"] == analyze(KEY_C, ["ii", "V", "I"]).to_dict()


def test_prepare_v_via_registry_carries_pure_to_dicts():
    result = _run(_registry(), "harmony.prepare_v", {"key": "C"})
    options = _data(result)["options"]
    assert options == [option.to_dict() for option in prepare_v(KEY_C)]
    assert {"ii", "IV", "N6"} <= {option["label"] for option in options}


def test_cadence_at_via_registry_carries_pure_to_dict():
    result = _run(
        _registry(),
        "harmony.cadence_at",
        {"key": "C", "chords": ["ii", "V", "I"], "index": 2},
    )
    romans = tuple(parse_roman(text, KEY_C) for text in ("ii", "V", "I"))
    assert _data(result)["cadence"] == cadence_at(romans, 2).to_dict()


def test_harmonize_soprano_via_registry_carries_pure_to_dicts():
    params = {"key": "C", "melody": [72, 71, 72], "chords": ["I6/4", "V", "I"], "limit": 2}
    result = _run(_registry(), "harmony.harmonize_soprano", params)
    expected = harmonize_soprano(KEY_C, (72, 71, 72), ["I6/4", "V", "I"], limit=2)
    assert expected
    assert _data(result)["harmonizations"] == [item.to_dict() for item in expected]


def test_cadence_proposals_via_registry_carries_pure_to_dicts():
    result = _run(
        _registry(),
        "harmony.cadence_proposals",
        {"key": "C", "melody": [72, 71, 72], "limit": 2},
    )
    expected = cadence_proposals(KEY_C, (72, 71, 72), limit=2)
    assert expected
    assert _data(result)["harmonizations"] == [item.to_dict() for item in expected]


def test_realize_pair_via_registry_carries_pure_to_dicts():
    result = _run(
        _registry(),
        "harmony.realize_pair",
        {"key": "C", "first": "I6/4", "second": "V", "limit": 2},
    )
    expected = realize_pair(KEY_C, parse_roman("I6/4", KEY_C), parse_roman("V", KEY_C), limit=2)
    assert expected
    assert _data(result)["voice_leadings"] == [pair.to_dict() for pair in expected]


def test_each_registered_operation_runs_with_minimal_params():
    registry = _registry()
    minimal_params = {
        "harmony.analyze": {"key": "C", "chords": ["ii", "V", "I"]},
        "harmony.prepare_v": {"key": "C"},
        "harmony.cadence_at": {"key": "C", "chords": ["ii", "V", "I"], "index": 2},
        "harmony.harmonize_soprano": {
            "key": "C",
            "melody": [72, 71, 72],
            "chords": ["I6/4", "V", "I"],
            "limit": 1,
        },
        "harmony.cadence_proposals": {"key": "C", "melody": [72, 71, 72], "limit": 1},
        "harmony.realize_pair": {"key": "C", "first": "ii", "second": "V", "limit": 1},
    }
    assert set(minimal_params) == EXPECTED_IDS
    for operation_id, params in minimal_params.items():
        result = _run(registry, operation_id, params)
        assert result.operation_id == operation_id
        assert result.status is RunStatus.COMPLETED, (operation_id, result.to_dict())
        json.dumps(result.to_dict())


def test_import_without_registration_fills_no_registry():
    assert OperationRegistry().list() == []
    default_ids = {spec.operation_id for spec in default_registry().list()}
    assert default_ids.isdisjoint(EXPECTED_IDS)


def test_fresh_interpreter_import_has_no_side_effect():
    root = Path(__file__).resolve().parents[1]
    script = (
        "import anamu.harmony\n"
        "from anamu.integration.ports import OperationRegistry, default_registry\n"
        "reg = OperationRegistry()\n"
        "assert reg.list() == [], reg.list()\n"
        "ids = {s.operation_id for s in default_registry().list()}\n"
        "published = {'harmony.analyze','harmony.prepare_v','harmony.cadence_at',"
        "'harmony.harmonize_soprano','harmony.cadence_proposals','harmony.realize_pair'}\n"
        "assert ids.isdisjoint(published), ids\n"
        "print('ok')\n"
    )
    completed = subprocess.run(
        [sys.executable, "-c", script],
        cwd=str(root),
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert completed.returncode == 0, completed.stderr
    assert "ok" in completed.stdout


def test_double_registration_fails_without_silent_overwrite():
    registry = _registry()
    before = {spec.operation_id: spec for spec in registry.list()}
    with pytest.raises(ValidationFailed):
        register_operations(registry)
    with pytest.raises(ValidationFailed):
        registry.register(before["harmony.analyze"])
    after = {spec.operation_id: spec for spec in registry.list()}
    assert after == before
    assert set(after) == EXPECTED_IDS


def test_missing_params_render_blocked_result_not_exception():
    result = _run(_registry(), "harmony.analyze", {})
    assert result.status is RunStatus.BLOCKED
    assert "params.key" in result.missing_inputs
    assert "params.chords" in result.missing_inputs
    json.dumps(result.to_dict())
