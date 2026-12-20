"""Confrontation H08 à des lignes attestées du dépôt (repertoire.py).

Chaque ligne du jeu porte une provenance vérifiable vers un fichier réel
de ``docs/courses/**`` ; le rapport sérialisable donne inflexions de
degrés variables, convention, verdict du VI haussé et limites nommées,
sans correction. Les extraits non identifiables sans ambiguïté sont
exclus ou marqués UNKNOWN.
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "analysis"))

import pytest

from anamu.minor.evidence import DistinctivenessState
from anamu.minor.lines import ConventionState
from anamu.minor.repertoire import (
    EXCLUDED_SOURCES,
    REPERTOIRE_LINES,
    AttestationStatus,
    RepertoireLine,
    confront_repertoire,
    repertoire_report,
)

REPO_ROOT = Path(__file__).resolve().parents[1]


def _by_id(report, line_id):
    for entry in report.entries:
        if entry.line.line_id == line_id:
            return entry
    raise AssertionError(f"ligne absente du rapport: {line_id}")


def test_every_line_has_verifiable_provenance_in_repo():
    report = confront_repertoire()
    assert report.entries
    for line in REPERTOIRE_LINES:
        assert line.source_path.startswith(("docs/courses/", "corpus/"))
        assert line.source_location, line.line_id
        assert line.voice, line.line_id
        # Le fichier cité existe réellement dans l'arbre de travail.
        assert (REPO_ROOT / line.source_path).is_file(), line.source_path
    assert len({line.line_id for line in REPERTOIRE_LINES}) == len(REPERTOIRE_LINES)


def test_provenance_locations_match_source_text():
    muth304 = (REPO_ROOT / "docs/courses/mcgill/MUTH-304.md").read_text(encoding="utf-8")
    assert "mi–sol–si–mi en haut" in muth304
    assert "mi–si–sol–mi en bas" in muth304
    assert "BWV 855, mi mineur" in muth304

    muth251 = (REPO_ROOT / "docs/courses/mcgill/MUTH-251.md").read_text(encoding="utf-8")
    assert "Prélude en mi mineur" in muth251
    assert "fa♯ / la / mi → fa♯ / la / mi♭" in muth251
    assert "mi / sol / do → mi / fa♯ / do" in muth251
    assert "omet les réattaques identiques" in muth251

    et112 = (REPO_ROOT / "docs/courses/berklee/ET-112.md").read_text(encoding="utf-8")
    assert "sol♯ (MIDI 80) aux mesures 3 et 6" in et112
    assert "pas d'exemple distinct de mineur mélodique" in et112
    assert (REPO_ROOT / "docs/courses/berklee/ET-112/exemple.mid").is_file()

    cm221 = (REPO_ROOT / "docs/courses/berklee/CM-221.md").read_text(encoding="utf-8")
    assert "fa♯–fa–mi" in cm221
    assert "mi–mi♭–ré et si♭–la–sol♯" in cm221
    assert "en mi mineur" in cm221

    cp311 = (REPO_ROOT / "docs/courses/berklee/CP-311.md").read_text(encoding="utf-8")
    assert "ré–la–sol–fa–mi–ré" in cp311
    assert "ré–la–si–do–ré–mi" in cp311


def test_bwv855_lines_have_no_variable_degrees_and_minor_third_evidence():
    report = confront_repertoire()
    for line_id in ("bwv855-m39-upper", "bwv855-m39-lower"):
        entry = _by_id(report, line_id)
        assert entry.line.tonic == "E"
        assert entry.variable_inflections == ()
        assert entry.convention is ConventionState.NO_VARIABLE_DEGREES
        assert entry.raised_sixth_verdict is DistinctivenessState.NOT_OBSERVED
        assert "lowered_third_observed" in entry.raised_sixth_evidence["minor_evidence"]
        assert "octave_not_attested" in entry.limits


def test_chopin_upper_line_reports_raised_degrees_without_correction():
    entry = _by_id(confront_repertoire(), "chopin-e-minor-lh-upper-m1-m5")
    labels = [(v["position"], v["label"]) for v in entry.variable_inflections]
    assert labels == [(2, "7"), (3, "7"), (4, "b7"), (5, "b7"), (6, "b7"), (7, "6"), (8, "b6")]
    assert entry.convention is ConventionState.DIVERGES
    assert entry.divergences == (
        "raised_seventh_in_descending_run",
        "raised_sixth_in_descending_run",
    )
    # Le VI haussé de descente n'est pas « corrigé » en b6 : le verdict
    # reste compatible avec le degré 6 du majeur (pas de b3 dans cette
    # seule voix haute transcrite).
    assert entry.raised_sixth_verdict is DistinctivenessState.COMPATIBLE_MAJOR
    assert "repeated_attacks_omitted_in_source" in entry.limits


def test_chopin_middle_and_bass_lines_report_outside_inflections():
    report = confront_repertoire()
    middle = _by_id(report, "chopin-e-minor-lh-middle-m1-m5")
    assert [o["name"] for o in middle.outside_inflections] == [
        "raised_third",
        "raised_third",
    ]
    assert middle.variable_inflections == ()

    bass = _by_id(report, "chopin-e-minor-lh-bass-m1-m5")
    assert [o["name"] for o in bass.outside_inflections] == ["lowered_second"]


def test_et112_flute_line_is_harmonic_not_melodic_sixth():
    entry = _by_id(confront_repertoire(), "et112-flute-m3-sixth-measure")
    assert entry.line.notes == ("A", "C", "E", "G#", "E", "C")
    assert [(v["position"], v["label"]) for v in entry.variable_inflections] == [(3, "7")]
    assert entry.convention is ConventionState.FOLLOWS
    assert entry.raised_sixth_verdict is DistinctivenessState.NOT_OBSERVED
    assert entry.divergences == ()


def test_cm221_workshop_lines_are_named_not_style_claims():
    report = confront_repertoire()
    upper = _by_id(report, "cm221-descents-piano-upper")
    assert [(v["position"], v["label"]) for v in upper.variable_inflections] == [
        (1, "7"),
        (2, "b7"),
    ]
    assert upper.convention is ConventionState.DIVERGES
    assert upper.divergences == ("raised_seventh_in_descending_run",)
    lower = _by_id(report, "cm221-descents-piano-lower")
    assert [o["name"] for o in lower.outside_inflections] == [
        "lowered_fifth",
        "raised_third",
    ]
    cello = _by_id(report, "cm221-descents-cello")
    assert [o["name"] for o in cello.outside_inflections] == ["lowered_second"]
    for entry in (upper, lower, cello):
        assert "pas une transcription de Chopin" in entry.line.course_or_work


def test_contrapunctus_lines_mark_tonic_unknown():
    report = confront_repertoire()
    for line_id in ("contrapunctus-vii-tenor-m1", "contrapunctus-vii-bass-m5"):
        entry = _by_id(report, line_id)
        assert entry.line.attestation is AttestationStatus.UNKNOWN_TONIC
        assert "tonic_UNKNOWN_not_attested" in entry.limits
        assert "tonic_not_attested_in_cited_passage" in entry.limits


def test_contrapunctus_bass_raised_sixth_is_not_distinctive():
    entry = _by_id(confront_repertoire(), "contrapunctus-vii-bass-m5")
    assert [(v["position"], v["label"]) for v in entry.variable_inflections] == [
        (2, "6"),
        (3, "b7"),
    ]
    assert entry.raised_sixth_verdict is DistinctivenessState.COMPATIBLE_MAJOR
    assert entry.usage is not None and entry.usage.value == "dorian_borrowing"


def test_report_is_serialisable_and_complete():
    payload = repertoire_report()
    text = json.dumps(payload, ensure_ascii=False)
    assert "chopin-e-minor-lh-upper-m1-m5" in text
    assert payload["entry_count"] == len(REPERTOIRE_LINES)
    assert payload["excluded_count"] == len(EXCLUDED_SOURCES)
    for entry in payload["entries"]:
        assert set(entry) >= {
            "line_id",
            "tonic",
            "notes",
            "provenance",
            "variable_inflections",
            "outside_inflections",
            "convention",
            "usage",
            "divergences",
            "raised_sixth_verdict",
            "raised_sixth_evidence",
            "whole_line_forms",
            "is_classical_melodic",
            "limits",
        }
        prov = entry["provenance"]
        assert prov["path"].startswith(("docs/courses/", "corpus/"))
        assert prov["location"]


def test_excluded_sources_are_unknown_not_transcribed():
    report = confront_repertoire()
    paths = {e.path for e in report.excluded}
    assert "docs/courses/**/*.musicxml" in paths
    assert "corpus/**/*.mid" in paths
    assert all(e.status == "UNKNOWN" for e in report.excluded)
    # Aucune ligne ne provient d'un MusicXML ni d'un MIDI du corpus.
    for line in REPERTOIRE_LINES:
        assert not line.source_path.endswith(".musicxml")
        assert not line.source_path.endswith(".mid")


def test_repertoire_line_rejects_unverifiable_provenance():
    with pytest.raises(ValueError):
        RepertoireLine(
            line_id="x",
            tonic="A",
            notes=("A",),
            source_path="ailleurs.md",
            source_location="nulle part",
            voice="?",
            course_or_work="?",
        )
    with pytest.raises(ValueError):
        RepertoireLine(
            line_id="x",
            tonic="A",
            notes=(),
            source_path="docs/courses/mcgill/MUTH-304.md",
            source_location="ligne 244",
            voice="?",
            course_or_work="?",
        )


def test_module_is_pure_no_io_or_network():
    source = (
        REPO_ROOT / "analysis" / "anamu" / "minor" / "repertoire.py"
    ).read_text(encoding="utf-8")
    for forbidden in ("import os", "import sys", "open(", "socket", "urllib", "requests", "mido", "pathlib"):
        assert forbidden not in source, forbidden


def test_example_lines_are_not_duplicated_in_repertoire():
    from anamu.minor.example import MELODIC_LINE

    repertoire_notes = {line.notes for line in REPERTOIRE_LINES}
    assert tuple(MELODIC_LINE) not in repertoire_notes
