"""Parcours exécutable H07 — tests."""

import json

from anamu.sixfour.example import main, render, walkthrough
from anamu.sixfour.pitch import noted_line, parse_pitch, written_interval


def test_walkthrough_covers_four_figures_and_refusal():
    report = walkthrough()
    summary = report.summary()
    assert summary["cases"] == 10
    assert summary["figures_exactes"] >= 7
    kinds = summary["by_kind"]
    assert kinds.get("cadentielle", 0) >= 2
    assert kinds.get("de passage", 0) >= 1
    assert kinds.get("de pédale", 0) >= 1
    assert kinds.get("arpégiante", 0) >= 1
    names = [c.name for c in report.cases]
    assert "cadentielle-majeur" in names
    assert "resolution-decalee" in names
    assert "lignes-correspondantes" in names
    assert "refus-motive" in names


def test_walkthrough_delayed_resolution_and_pedal_competition():
    report = walkthrough()
    by_name = {c.name: c for c in report.cases}
    delayed = by_name["resolution-decalee"]
    assert delayed.resolution["kind"] == "décalée"
    pedal = by_name["de-pedale"]
    assert pedal.reading["primary"] == "de pédale"
    assert pedal.resolution["kind"] == "simultanée"
    assert any("pédale" in c for c in pedal.resolution["competing"])


def test_walkthrough_refusal_keeps_reason():
    report = walkthrough()
    refusal = next(c for c in report.cases if c.name == "refus-motive")
    assert refusal.figure["is_exact"] is False
    assert refusal.figure["reasons"]
    assert 2 in refusal.figure["extras"] or refusal.figure["extras"]


def test_walkthrough_writing_case_reports_written_intervals():
    report = walkthrough()
    writing = next(c for c in report.cases if c.name == "graphies-et-lignes")
    labels = " ".join(writing.extra)
    assert "quarte juste" in labels
    assert "sixte majeure" in labels
    assert "True" in labels


def test_render_is_readable_and_json_roundtrips():
    report = walkthrough()
    text = render(report)
    assert "# H07" in text
    assert "Résumé" in text
    payload = json.loads(json.dumps(report.as_dict(), ensure_ascii=False))
    assert len(payload["cases"]) == 10


def test_main_prints_json(capsys):
    code = main(["--json"])
    assert code == 0
    out = capsys.readouterr().out
    payload = json.loads(out)
    assert payload["cases"]


def test_main_prints_text(capsys):
    code = main([])
    assert code == 0
    out = capsys.readouterr().out
    assert "H07" in out


def test_noted_line_successive_written_intervals():
    line = noted_line([parse_pitch(p) for p in ("G3", "C4", "E4", "D4")])
    # Depuis la ligne elle-même : quarte, tierce, seconde descendante.
    assert [i.number for i in line] == [4, 3, 2]
    # Depuis la basse, la figure porte bien quarte et sixte écrites.
    assert written_interval(parse_pitch("G3"), parse_pitch("E4")).number == 6
    assert written_interval(parse_pitch("E4"), parse_pitch("D4")).direction == 1