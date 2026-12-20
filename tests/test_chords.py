"""Tests des accords tonals et des chiffres romains (chantier 04)."""

from __future__ import annotations

import pytest

from anamu.domains.harmony.chords import (
    ChordQuality,
    Inversion,
    TonalChord,
    format_roman,
    parse_roman,
)
from anamu.domains.harmony.tonal import Degree, Key, Mode


def test_parse_simple_romans():
    c = Key(0, Mode.MAJOR)
    v = parse_roman("V", c)
    assert v.degree == Degree(5)
    assert v.quality is ChordQuality.MAJOR
    assert v.inversion is Inversion.ROOT
    assert v.bass == Degree(5)

    v7 = parse_roman("V7", c)
    assert v7.quality is ChordQuality.DOMINANT_SEVENTH
    assert v7.is_seventh

    vi = parse_roman("vi", c)
    assert vi.degree == Degree(6)
    assert vi.quality is ChordQuality.MINOR

    iv6 = parse_roman("iv6", c)
    assert iv6.degree == Degree(4)
    assert iv6.inversion is Inversion.FIRST
    assert iv6.bass == Degree(6)


def test_parse_inversions_and_six_four():
    c = Key(0, Mode.MAJOR)
    assert parse_roman("I64", c).inversion is Inversion.SECOND
    assert parse_roman("I6", c).inversion is Inversion.FIRST
    assert parse_roman("V65", c).inversion is Inversion.FIRST
    assert parse_roman("V65", c).is_seventh
    assert parse_roman("V43", c).inversion is Inversion.SECOND
    assert parse_roman("V42", c).inversion is Inversion.THIRD
    assert parse_roman("V2", c).inversion is Inversion.THIRD


def test_parse_applied_and_alterations():
    c = Key(0, Mode.MAJOR)
    vv = parse_roman("V/V", c)
    assert vv.applied_to == Degree(5)
    assert vv.degree == Degree(5)
    bvi = parse_roman("bVI", c)
    assert bvi.degree == Degree(6, -1)
    assert bvi.quality is ChordQuality.MAJOR
    viidim = parse_roman("vii°", c)
    assert viidim.quality is ChordQuality.DIMINISHED
    assert viidim.degree == Degree(7)
    viihalf = parse_roman("viiø7", c)
    assert viihalf.quality is ChordQuality.HALF_DIMINISHED_SEVENTH


def test_minor_key_quality():
    a = Key(9, Mode.MINOR)
    i = parse_roman("i", a)
    assert i.quality is ChordQuality.MINOR
    iv6 = parse_roman("iv6", a)
    assert iv6.quality is ChordQuality.MINOR
    assert iv6.inversion is Inversion.FIRST


def test_format_roman_roundtrip_symbols():
    c = Key(0, Mode.MAJOR)
    for symbol in ("V", "V7", "vi", "iv6", "I64", "V65", "I"):
        chord = parse_roman(symbol, c)
        text = format_roman(chord)
        again = parse_roman(text, c)
        assert again.degree == chord.degree
        assert again.inversion == chord.inversion
        assert again.is_seventh == chord.is_seventh


def test_chord_dict_roundtrip():
    chord = parse_roman("V7/V", Key(0, Mode.MAJOR)).with_soprano(Degree(2))
    data = chord.to_dict()
    again = TonalChord.from_dict(data)
    assert again.degree == chord.degree
    assert again.soprano == chord.soprano
    assert again.applied_to == chord.applied_to
    assert again.quality == chord.quality


def test_invalid_roman_raises():
    with pytest.raises(ValueError):
        parse_roman("H7")
    with pytest.raises(ValueError):
        parse_roman("")
    with pytest.raises(ValueError):
        TonalChord(degree=Degree(1), inversion=Inversion(4))
