"""H11.f — graphies notées réelles des triades augmentées (MusicXML du dépôt)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from anamu.harmony.augmented_notation import (  # noqa: E402
    confront_written_triple,
    inventory_report,
    main,
    paired_writings_report,
    scan_musicxml_bytes,
)

EXPECTED_FILES = [
    "docs/courses/berklee-online/OMPRD-386/partition-batterie-1.musicxml",
    "docs/courses/berklee-online/OMPRD-386/partition-batterie-2.musicxml",
    "docs/courses/berklee/CM-211/partition-six-quartes-trois-fonctions.musicxml",
    "docs/courses/berklee/CM-212/partition-tonicisation-ou-region-en-sol.musicxml",
    "docs/courses/berklee/CM-343/partition-peaux-trois-interpretes.musicxml",
    "docs/courses/berklee/HR-211/partition-substitution-deux-notes-guides.musicxml",
    "docs/courses/berklee/HR-211/partition-une-note-change-iv-majeur-mineur.musicxml",
    "docs/courses/berklee/HR-212/partition-dominante-resout-devie-ou-glisse.musicxml",
    "docs/courses/mcgill/MUTH-251/partition-diminue-ornement-ou-dominante.musicxml",
    "docs/courses/mcgill/MUTH-251/partition-septieme-diminuee-quatre-destinations.musicxml",
    "docs/courses/udem/MTE-1221/partition-meme-touche-fa-diese-sol-bemol.musicxml",
]


def _confrontation(report, root, kind, target_root, target_mode):
    reading = next(r for r in report["readings"] if r["root"] == root)
    entry = next(
        c
        for c in reading["confrontations"]
        if c["kind"] == kind and c["target_root"] == target_root and c["target_mode"] == target_mode
    )
    return entry["hypotheses"][0]["mouvement_concordance"]


def test_inventory_zero_without_invented_spelling():
    report = inventory_report()
    assert report["files_searched"] == EXPECTED_FILES
    assert report["file_count"] == 11
    assert report["errors"] == []
    assert report["triple_count"] == 0
    assert report["triples"] == []
    assert "zéro" in report["note"]
    assert report["arbitrated"] is False


def test_synthetic_chord_is_extracted_as_written():
    xml = b"""<?xml version="1.0"?><score-partwise><part><measure number="1">
    <attributes><divisions>1</divisions></attributes>
    <note><pitch><step>C</step><octave>4</octave></pitch><duration>4</duration></note>
    <note><chord/><pitch><step>E</step><octave>4</octave></pitch><duration>4</duration></note>
    <note><chord/><pitch><step>G</step><alter>1</alter><octave>4</octave></pitch><duration>4</duration></note>
    </measure></part></score-partwise>"""
    hits = scan_musicxml_bytes(xml, "synthetic.musicxml")
    assert len(hits) == 1
    hit = hits[0]
    assert hit["source"] == "synthetic.musicxml"
    assert hit["notes_written"] == ["C", "E", "G#"]
    assert hit["collection"] == [0, 4, 8]
    hyp = hit["spelling"]["hypotheses"]
    assert len(hyp) == 1
    assert hyp[0]["pattern"] == "tertian_thirds"
    assert hyp[0]["tendency"] == "up"
    assert hyp[0]["altered_note"] == "G#"
    assert [r["root"] for r in hit["readings"]] == [0, 4, 8]


def test_found_triple_carries_confrontation_per_destination():
    report = confront_written_triple(("C", "E", "G#"))
    assert _confrontation(report, 0, "augmented_fifth_down", 0, "major") == "discordant"
    assert _confrontation(report, 0, "augmented_fifth_up", 9, "minor") == "concordant"
    assert _confrontation(report, 0, "augmented_dominant_target", 5, "minor") == "undetermined"


def test_same_collection_two_writings_keep_both_tendencies():
    report = paired_writings_report()
    assert report["synthetic"] is True
    assert report["collection"] == [0, 4, 8]
    assert report["tendencies_preserved"] == ["down", "up"]
    assert report["arbitrated"] is False
    sharp, flat = report["writings"]
    assert sharp["notes_written"] == ["C", "E", "G#"]
    assert flat["notes_written"] == ["C", "E", "Ab"]
    assert sharp["spelling"]["hypotheses"][0]["tendency"] == "up"
    assert flat["spelling"]["hypotheses"][0]["tendency"] == "down"
    assert _confrontation(flat, 0, "augmented_fifth_down", 0, "major") == "concordant"
    assert _confrontation(flat, 0, "augmented_fifth_up", 9, "minor") == "discordant"


def test_main_returns_zero_and_valid_json(capsys):
    assert main([]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["inventory"]["files_searched"] == EXPECTED_FILES
    assert payload["inventory"]["triple_count"] == 0
    assert payload["paired_writings"]["tendencies_preserved"] == ["down", "up"]
