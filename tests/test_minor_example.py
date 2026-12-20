"""Parcours d'exemple : `python -m anamu.minor` et rapport sérialisable."""

import json

from anamu.minor.collections import Inflection, MinorForm
from anamu.minor.evidence import DistinctivenessState
from anamu.minor.example import (
    DORIAN_LINE,
    MELODIC_LINE,
    NATURAL_LINE,
    main,
    render,
    walkthrough,
)
from anamu.minor.lines import ConventionState


def test_default_walkthrough_uses_a_minor():
    report = walkthrough()
    assert report.tonic_name == "A"
    assert report.forms["natural"] == ("A", "B", "C", "D", "E", "F", "G")
    assert report.forms["harmonic"] == ("A", "B", "C", "D", "E", "F", "G#")
    assert report.forms["melodic_asc"] == ("A", "B", "C", "D", "E", "F#", "G#")
    assert report.forms["melodic_desc"] == ("A", "B", "C", "D", "E", "F", "G")


def test_melodic_line_follows_classical_convention():
    report = walkthrough()
    assert report.melodic.analysis.convention is ConventionState.FOLLOWS
    assert report.melodic.analysis.is_classical_melodic
    assert report.melodic.raised_sixth.is_distinctive
    assert report.melodic.raised_sixth.state is DistinctivenessState.DISTINCTIVE_MELODIC_MINOR


def test_natural_line_has_no_raised_variable_degrees():
    report = walkthrough()
    assert report.natural.convention is ConventionState.NO_VARIABLE_DEGREES or (
        len(report.natural.raised_sixths) == 0 and len(report.natural.raised_sevenths) == 0
    )
    assert len(report.natural.lowered_sixths) == 1
    assert len(report.natural.lowered_sevenths) == 1


def test_dorian_line_raised_sixth_is_not_distinctive():
    report = walkthrough()
    assert report.dorian.raised_sixth.state is DistinctivenessState.COMPATIBLE_DORIEN
    assert not report.dorian.raised_sixth.is_distinctive


def test_render_is_readable_and_non_empty():
    report = walkthrough()
    lines = render(report)
    assert lines
    text = "\n".join(lines)
    assert "mineur harmonique" not in text.lower() or "harmonic" in text
    assert "Validation du VI haussé" in text
    assert "melodic_asc" in text


def test_walkthrough_to_dict_is_json_serialisable():
    report = walkthrough()
    payload = report.to_dict()
    text = json.dumps(payload, ensure_ascii=False)
    assert "distinctive_melodic_minor" in text
    assert payload["melodic"]["raised_sixth_evidence"]["is_distinctive"] is True


def test_main_text_and_json(capsys):
    assert main([]) == 0
    captured = capsys.readouterr()
    assert "Collections orthographiées" in captured.out

    assert main(["--json"]) == 0
    captured = capsys.readouterr()
    payload = json.loads(captured.out)
    assert payload["tonic"] == "A"


def test_main_custom_tonic(capsys):
    assert main(["--tonic", "C", "--json"]) == 0
    captured = capsys.readouterr()
    payload = json.loads(captured.out)
    assert payload["tonic"] == "C"
    assert payload["forms"]["natural"] == ["C", "D", "Eb", "F", "G", "Ab", "Bb"]


def test_example_line_constants_are_stable():
    assert MELODIC_LINE[5] == "F#4"
    assert MELODIC_LINE[6] == "G#4"
    assert NATURAL_LINE[5] == "F4"
    assert DORIAN_LINE[5] == "F#4"
    assert DORIAN_LINE[6] == "G4"
