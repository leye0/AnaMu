"""H05 — hauteurs, tonalités, degrés et chiffres romains."""

import pytest

from anamu.tonicization.pitch import (
    Key,
    Pitch,
    TonicizationError,
    degree_alteration,
    degree_pitch,
    diatonic_quality,
    fifths_distance,
    leading_tone_pitch,
    parse_pitch,
    pitch_class,
)
from anamu.tonicization.roman import Roman, RomanError, label_for_degree, parse_roman


def test_parse_pitch_exact_spelling():
    assert parse_pitch("C") == Pitch("C", 0)
    assert parse_pitch("F#") == Pitch("F", 1)
    assert parse_pitch("Bb") == Pitch("B", -1)
    assert parse_pitch("Ebb") == Pitch("E", -2)
    assert parse_pitch("F♯").alter == 1
    assert parse_pitch("A#").name == "A#"
    assert parse_pitch("G").pc == 7
    assert pitch_class("Bb") == 10
    with pytest.raises(TonicizationError):
        parse_pitch("H")
    with pytest.raises(TonicizationError):
        parse_pitch("Cq")
    with pytest.raises(TonicizationError):
        parse_pitch("")


def test_pitch_class_and_name_roundtrip():
    assert parse_pitch("C").name == "C"
    assert parse_pitch("Bb").name == "Bb"
    assert parse_pitch("F#").name == "F#"
    assert parse_pitch("Ebb").name == "Ebb"
    assert Pitch("B", -1).name == "Bb"
    assert Pitch("F", 2).name == "F##"


def test_key_scale_and_degree_spelling():
    c = Key(parse_pitch("C"), "major")
    assert c.scale_pcs() == (0, 2, 4, 5, 7, 9, 11)
    assert c.degree_pitch(1) == Pitch("C", 0)
    assert c.degree_pitch(7) == Pitch("B", 0)
    assert c.diatonic_quality(3) == "min"
    assert c.diatonic_quality(7) == "dim"

    bb = Key(parse_pitch("Bb"), "major")
    assert bb.degree_pitch(5).name == "F"
    assert bb.degree_pitch(3).name == "D"
    assert bb.degree_pitch(7).name == "A"

    a = Key(parse_pitch("A"), "minor")
    assert a.scale_pcs() == (9, 11, 0, 2, 4, 5, 7)
    assert a.degree_pitch(3).name == "C"
    assert a.degree_pitch(6).name == "F"
    assert a.diatonic_quality(2) == "dim"
    assert a.diatonic_quality(5) == "min"


def test_degree_alteration_vs_major():
    c_maj = Key(parse_pitch("C"), "major")
    assert all(degree_alteration(c_maj, d) == 0 for d in range(1, 8))
    a_min = Key(parse_pitch("A"), "minor")
    assert degree_alteration(a_min, 3) == -1
    assert degree_alteration(a_min, 6) == -1
    assert degree_alteration(a_min, 7) == -1
    assert degree_alteration(a_min, 1) == 0


def test_leading_tone_pitch_spelling():
    c = Key(parse_pitch("C"), "major")
    assert leading_tone_pitch(c, 1).name == "B"
    assert leading_tone_pitch(c, 2).name == "C#"  # sensible de ré
    assert leading_tone_pitch(c, 5).name == "F#"  # sensible de sol
    assert leading_tone_pitch(c, 4).name == "E"
    assert leading_tone_pitch(c, 6).name == "G#"
    db = Key(parse_pitch("Db"), "major")
    assert leading_tone_pitch(db, 1).name == "C"
    assert leading_tone_pitch(db, 2).name == "D"  # sensible de mi♭
    assert leading_tone_pitch(db, 5).name == "G"  # sensible de la♭


def test_fifths_distance_declared_table():
    c = Key(parse_pitch("C"), "major")
    assert fifths_distance(c, 1) == 0
    assert fifths_distance(c, 5) == -1
    assert fifths_distance(c, 2) == 2
    assert fifths_distance(c, 4) == 1
    with pytest.raises(TonicizationError):
        fifths_distance(c, 0)


def test_parse_roman_basic_and_quality_case():
    assert parse_roman("I").quality == "maj"
    assert parse_roman("i").quality == "min"
    assert parse_roman("V7").quality == "dom7"
    assert parse_roman("ii7").quality == "min7"
    assert parse_roman("vii°").quality == "dim"
    assert parse_roman("vii°7").quality == "dim7"
    assert parse_roman("bII6").alter == -1
    assert parse_roman("bII6").degree == 2
    assert parse_roman("bII6").inversion == 1
    assert parse_roman("V4/3").figure == "4/3"
    assert parse_roman("V4/3").inversion == 2
    assert parse_roman("V65").figure == "6/5"
    assert parse_roman("Imaj7").quality == "maj7"
    assert parse_roman("#iv°7").alter == 1
    assert parse_roman("#iv°7").quality == "dim7"


def test_parse_roman_secondary_and_chains():
    v7_v = parse_roman("V7/V")
    assert v7_v.is_secondary
    assert v7_v.degree == 5
    assert v7_v.quality == "dom7"
    assert v7_v.target is not None
    assert v7_v.target.degree == 5
    assert v7_v.chain_depth == 1
    assert v7_v.local_target.degree == 5

    deep = parse_roman("V7/V/V")
    assert deep.chain_depth == 2
    assert deep.local_target.degree == 5
    assert deep.label() == "V7/V/V"

    vii7_ii = parse_roman("vii°7/ii")
    assert vii7_ii.target.degree == 2
    assert vii7_ii.label() == "vii°7/ii"

    assert parse_roman("V7/bVII").target.alter == -1
    assert parse_roman("V/ii6").target.inversion == 1


def test_parse_roman_errors_and_labels():
    with pytest.raises(RomanError):
        parse_roman("")
    with pytest.raises(RomanError):
        parse_roman("H")
    with pytest.raises(RomanError):
        parse_roman("Vq")
    with pytest.raises(RomanError):
        parse_roman("V/")
    assert label_for_degree(6, -1, minor=True) == "bvi"
    with pytest.raises(RomanError):
        label_for_degree(9)
    assert parse_roman("V7").label() == "V7"
    assert parse_roman("ii6").label() == "ii6"
    assert parse_roman("vi").label() == "vi"
    assert parse_roman("bII6").label() == "bII6"
    assert parse_roman("V/V").label() == "V/V"
    rom = Roman(5, 0, "dom7", "6/5", 1, parse_roman("ii"))
    assert rom.label() == "V6/5/ii"
    assert rom.seventh
    assert str(rom) == "V6/5/ii"
