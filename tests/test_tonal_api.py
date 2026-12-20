"""API publique `anamu.tonal` : surface exportée et usage combiné."""

from anamu import tonal


def test_all_exports_are_really_importable():
    assert tonal.__all__
    for name in tonal.__all__:
        assert hasattr(tonal, name), name
    assert len(tonal.__all__) == len(set(tonal.__all__))


def test_documented_entry_points_are_exported():
    for name in (
        "parse_pitch",
        "scale_pitches",
        "parse_chord",
        "parse_roman",
        "read_chord",
        "read_chord_all",
        "readings_for_centers",
        "analyze_chords",
        "analyze_work",
        "is_cadence",
        "cadence_credits",
        "analyze_journey",
        "describe_journey",
        "walkthrough",
        "render",
    ):
        assert name in tonal.__all__
        assert callable(getattr(tonal, name))
    assert "WORK_PROGRESSION" in tonal.__all__
    assert "WalkthroughReport" in tonal.__all__
    assert "JourneyReport" in tonal.__all__


def test_combined_walk_from_symbol_to_work_analysis():
    progression = ["C", "Am", "F", "G7", "C", "G", "Am", "D7", "G"]
    chords = [tonal.parse_chord(symbol) for symbol in progression]
    assert chords[0].root_pc == tonal.parse_pitch("C").pc
    assert chords[3].root_pc == tonal.parse_pitch("G").pc

    reading = tonal.read_chord(chords[3], 0, "major")
    assert reading.label == "V7"
    assert reading.function_name == "DOMINANT"

    work = tonal.analyze_work(progression)
    assert work.status == "supported"
    labels = [region.label for region in work.regions if region.status == "supported"]
    assert "C/major" in labels and "G/major" in labels

    context = tonal.analyze_chords(["C", "G7", "C"])
    best = context.best()
    assert best is not None and best.name == "C/major"
    assert tonal.is_cadence(
        tonal.read_chord(tonal.parse_chord("G7"), 0, "major"),
        tonal.read_chord(tonal.parse_chord("C"), 0, "major"),
    )


def test_journey_entry_points_are_exported_and_pure():
    report = tonal.analyze_journey(["C", "Am", "F", "G7", "C"])
    assert report.status == "supported"
    assert report.leading_center == "C/major"
    text = tonal.describe_journey(["C", "Am", "F", "G7", "C"])
    assert text == "\n".join(report.lines())
    credits = tonal.cadence_credits(
        [tonal.read_chord(tonal.parse_chord(s), 0, "major") for s in ("C", "G7", "C")]
    )
    assert credits == {2: 1}


def test_borrowing_surface_is_complete():
    from anamu.tonal import borrowing

    assert tonal.EXCHANGE_SOURCES is borrowing.EXCHANGE_SOURCES
    assert tonal.PARALLEL_MODES is borrowing.PARALLEL_MODES
    for name in borrowing.__all__:
        assert name in tonal.__all__, name
        assert hasattr(tonal, name), name
    assert len(tonal.__all__) == len(set(tonal.__all__))
    assert "analyze_borrowings" in (tonal.__doc__ or "")


def test_borrowing_combined_public_api():
    report = tonal.analyze_borrowings(["C", "Fm", "G7", "C"], 0, "major")
    assert report.counts().get("borrowing") == 1
