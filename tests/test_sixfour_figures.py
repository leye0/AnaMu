"""Collections exactes 6/4 — tests H07.a."""

from anamu.sixfour.figures import (
    TriadQuality,
    exact_six_four,
    inventory_constant_bass,
    parse_slice,
    triad_readings,
)


def test_triad_readings_major_and_minor():
    major = triad_readings({0, 4, 7})
    assert len(major) == 1
    assert major[0].quality is TriadQuality.MAJOR
    assert major[0].root_pc == 0
    minor = triad_readings({0, 3, 7})
    assert len(minor) == 1
    assert minor[0].quality is TriadQuality.MINOR


def test_triad_readings_keep_symmetric_alternatives():
    # Diminuée : une seule fondamentale (3+3+6) ; augmentée : trois lectures.
    diminished = triad_readings({2, 5, 8})
    assert len(diminished) == 1
    assert diminished[0].quality is TriadQuality.DIMINISHED
    augmented = triad_readings({0, 4, 8})
    assert len(augmented) == 3
    assert all(r.quality is TriadQuality.AUGMENTED for r in augmented)


def test_triad_readings_refuse_non_triadic():
    assert triad_readings({0, 4, 7, 11}) == ()
    assert triad_readings({0, 4}) == ()
    assert triad_readings({0, 2, 4, 6, 7, 9, 11}) == ()


def test_exact_cadential_six_four_c_major():
    sl = parse_slice("G3", "C4", "E4")
    verdict = exact_six_four(sl)
    assert verdict.is_exact
    fig = verdict.figure
    assert fig is not None
    assert fig.triad.root_pc == 0
    assert fig.triad.quality is TriadQuality.MAJOR
    assert fig.bass.full_name == "G3"
    assert fig.written_fourth.full_name == "C4"
    assert fig.written_sixth.full_name == "E4"


def test_exact_six_four_minor_triad_over_fifth():
    sl = parse_slice("A3", "D4", "F4")
    verdict = exact_six_four(sl)
    assert verdict.is_exact
    assert verdict.figure.triad.quality is TriadQuality.MINOR
    assert verdict.figure.triad.root_pc == 2


def test_exact_six_four_allows_doublings():
    sl = parse_slice("G2", "G3", "C4", "E4", "G4")
    verdict = exact_six_four(sl)
    assert verdict.is_exact
    assert verdict.figure.doublings[7] == 3
    assert verdict.figure.doublings[0] == 1


def test_refuses_extra_pitch_class():
    sl = parse_slice("G3", "C4", "E4", "D4")
    verdict = exact_six_four(sl)
    assert not verdict.is_exact
    assert any("non triadiques" in r or "triade" in r for r in verdict.reasons)


def test_refuses_bass_outside_fifth():
    sl = parse_slice("C3", "C4", "E4", "G4")
    verdict = exact_six_four(sl)
    assert not verdict.is_exact
    assert any("hors quinte" in r for r in verdict.reasons)
    assert verdict.readings


def test_refuses_incomplete_triad():
    sl = parse_slice("G3", "C4")
    verdict = exact_six_four(sl)
    assert not verdict.is_exact
    assert any("incomplète" in r for r in verdict.reasons)


def test_refuses_missing_written_sixth():
    # Fb4 sonne la tierce de do mais n'est pas une sixte écrite depuis G3.
    sl = parse_slice("G3", "C4", "Fb4")
    verdict = exact_six_four(sl)
    assert not verdict.is_exact
    assert any("sixte écrite" in r for r in verdict.reasons)


def test_inventory_constant_bass_groups_and_keeps_refusals():
    s1 = parse_slice("G3", "C4", "E4", label="cadentiel")
    s2 = parse_slice("G3", "C4", "E4", "G4", label="doublé")
    s3 = parse_slice("C3", "C4", "E4", "G4", label="fondamentale")
    s4 = parse_slice("G3", "C4", "D4", "E4", label="étrangère")
    groups = inventory_constant_bass([s1, s2, s3, s4])
    assert [g.bass.full_name for g in groups] == ["C3", "G3"]
    by_name = {g.bass.full_name: g for g in groups}
    assert by_name["G3"].count == 2
    assert by_name["C3"].count == 0
    assert len(by_name["G3"].refusals) == 1
    assert by_name["G3"].refusals[0].is_exact is False
    assert by_name["G3"].as_dict()["bass"] == "G3"
