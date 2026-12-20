"""Tests des fondements tonals (chantier 04)."""

from __future__ import annotations

import pytest

from anamu.domains.harmony.tonal import Degree, Key, Mode, normalize_pc, pc_distance


def test_degree_bounds_and_str():
    assert Degree(1).number == 1
    assert Degree(7, -1).alteration == -1
    with pytest.raises(ValueError):
        Degree(0)
    with pytest.raises(ValueError):
        Degree(8)
    assert str(Degree(5)) == "5"
    assert str(Degree(5, 1)) == "#5"
    assert str(Degree(4, -1)) == "b4"


def test_degree_transpose_diatonic():
    assert Degree(5).transpose(1) == Degree(6)
    assert Degree(6).transpose(2) == Degree(1)
    assert Degree(2, -1).transpose(4) == Degree(6, -1)


def test_degree_dict_roundtrip():
    d = Degree(3, 1)
    assert Degree.from_dict(d.to_dict()) == d


def test_key_from_name_and_back():
    c = Key.from_name("C")
    assert c.tonic_pc == 0 and c.mode is Mode.MAJOR
    assert Key.from_name("Eb").tonic_pc == 3
    assert Key.from_name("F#m").tonic_pc == 6
    assert Key.from_name("F#m").mode is Mode.MINOR
    assert Key.from_name("Bbm").tonic_pc == 10
    assert Key.from_name("C#min").mode is Mode.MINOR
    assert Key.from_name("A").name == "A"
    assert Key.from_name("Dbm").name == "C#m"
    with pytest.raises(ValueError):
        Key.from_name("H")
    with pytest.raises(ValueError):
        Key.from_name("")


def test_key_scale_pcs():
    assert Key(0, Mode.MAJOR).scale_pcs() == (0, 2, 4, 5, 7, 9, 11)
    minor = Key(9, Mode.MINOR)
    assert minor.scale_pcs("natural") == (9, 11, 0, 2, 4, 5, 7)
    assert minor.scale_pcs("harmonic") == (9, 11, 0, 2, 4, 5, 8)
    assert minor.scale_pcs("melodic") == (9, 11, 0, 2, 4, 6, 8)


def test_degree_pc_in_key():
    c = Key(0, Mode.MAJOR)
    assert c.degree_pc(Degree(1)) == 0
    assert c.degree_pc(Degree(7)) == 11
    assert c.degree_pc(Degree(5)) == 7
    assert c.degree_pc(Degree(4, -1)) == 4
    a_minor = Key(9, Mode.MINOR)
    assert a_minor.degree_pc(Degree(7)) == 8
    assert a_minor.degree_pc(Degree(7, 1)) == 9


def test_degree_from_pc():
    c = Key(0, Mode.MAJOR)
    assert c.degree_from_pc(0) == Degree(1)
    assert c.degree_from_pc(11) == Degree(7)
    assert c.degree_from_pc(6) == Degree(4, 1) or c.degree_from_pc(6) == Degree(5, -1)
    assert c.degree_from_pc(1) == Degree(2, -1) or c.degree_from_pc(1) == Degree(1, 1)


def test_pc_helpers():
    assert pc_distance(7, 2) == 7
    assert pc_distance(11, 0) == 1
    assert normalize_pc(13) == 1
    assert normalize_pc(-1) == 11
