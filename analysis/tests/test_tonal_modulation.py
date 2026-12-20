"""Jonctions enharmoniques explicites à la frontière — H06/H12 (modulation).

Cas de démonstration : do mineur → ré♭ majeur avec ``Ab7`` à la frontière et
appuis répétés en ré♭. La réécriture exacte ``Gb→F#`` (mêmes classes de
hauteurs, graphie différente) est visible en preuve, à côté de la lecture
dominante appliquée (``V7`` en ré♭), sans pivot diatonique fabriqué et sans
aucune catégorie de sixte augmentée (périmètre H12).
"""

from anamu.tonal.modulation import (
    ABRUPT_ENTRY,
    APPLIED_DOMINANT,
    CHROMATIC_JUNCTION,
    COMMON_CHORD,
    ENHARMONIC_JUNCTION,
    EPISTEMIC_STATUS,
    IMBRICATION,
    JUXTAPOSITION,
    PARTIAL_PIVOT,
    UNDETERMINED_JUNCTION,
    analyze_junction,
    analyze_pivot,
    junction_kind_label,
    pivot_kind_label,
)

C_MAJOR = (0, "major")
G_MAJOR = (7, "major")
A_MINOR = (9, "natural_minor")
C_MINOR = (0, "natural_minor")
D_FLAT_MAJOR = (1, "major")


def test_enharmonic_pair_gb_f_sharp_is_exact_and_visible():
    pivot = analyze_pivot("Ab7", C_MINOR, D_FLAT_MAJOR)
    assert pivot.enharmonic is not None
    assert pivot.enharmonic.pair_names == (("Gb", "F#"),)
    assert [p.name for p in pivot.enharmonic.literal_pitches] == ["Ab", "C", "Eb", "Gb"]
    assert [p.name for p in pivot.enharmonic.rewritten_pitches] == ["Ab", "C", "Eb", "F#"]
    assert pivot.enharmonic.exact
    assert pivot.enharmonic.pitch_classes == frozenset({0, 3, 6, 8})
    payload = pivot.as_dict()
    assert payload["enharmonic"]["pairs"] == [["Gb", "F#"]]
    assert payload["enharmonic"]["pitch_classes"] == [0, 3, 6, 8]
    assert any("Gb→F#" in item for item in pivot.evidence)


def test_enharmonic_reading_sits_beside_applied_dominant_without_pivot():
    pivot = analyze_pivot("Ab7", C_MINOR, D_FLAT_MAJOR)
    # Lecture dominante appliquée conservée (V7 du centre d'arrivée)…
    assert pivot.kind == APPLIED_DOMINANT
    assert pivot.labels == ("bVI7", "V7")
    assert pivot.target_reading.status == "observed"
    # …à côté de la lecture enharmonique, sans pivot diatonique fabriqué.
    assert pivot.enharmonic is not None
    assert not pivot.is_pivot
    assert not pivot.observed_in_both
    assert pivot.kind not in (COMMON_CHORD, PARTIAL_PIVOT)
    assert pivot_kind_label(pivot.kind).startswith("jonction chromatique")


def test_enharmonic_type_is_explicitly_not_certified():
    pivot = analyze_pivot("Ab7", C_MINOR, D_FLAT_MAJOR)
    assert pivot.enharmonic is not None
    assert pivot.enharmonic.epistemic_status == EPISTEMIC_STATUS
    assert "non certifié" in pivot.enharmonic.epistemic_status
    assert pivot.as_dict()["enharmonic"]["epistemic_status"] == EPISTEMIC_STATUS
    assert ENHARMONIC_JUNCTION == "enharmonic_junction"
    assert "non certifiée" in junction_kind_label(ENHARMONIC_JUNCTION)


def test_enharmonic_junction_at_boundary_with_repeated_db_supports():
    chords = ["Cm", "Eb", "Ab7", "Db", "Ab7", "Db"]
    junction = analyze_junction(chords, 2, C_MINOR, D_FLAT_MAJOR, span=1)
    # Le typage existant prime (dominante appliquée) ; la lecture enharmonique
    # est exposée à côté, sans pivot commun fabriqué.
    assert junction.kind == CHROMATIC_JUNCTION
    assert junction.junction_frame == 2
    assert junction.pivot is not None
    assert junction.pivot.kind == APPLIED_DOMINANT
    assert junction.pivot.labels == ("bVI7", "V7")
    assert junction.enharmonic is not None
    assert junction.enharmonic.pair_names == (("Gb", "F#"),)
    payload = junction.as_dict()
    assert payload["enharmonic"]["pairs"] == [["Gb", "F#"]]
    assert payload["pivot"]["kind"] == APPLIED_DOMINANT


def test_no_enharmonic_rewriting_keeps_undetermined_junction():
    pivot = analyze_pivot("Bb", C_MAJOR, G_MAJOR)
    assert pivot.enharmonic is None
    junction = analyze_junction(["C", "F", "Bb"], 2, C_MAJOR, G_MAJOR)
    assert junction.kind == UNDETERMINED_JUNCTION
    assert junction.pivot is None
    assert junction.enharmonic is None


def test_no_enharmonic_when_common_reading_exists():
    pivot = analyze_pivot("Ab", C_MINOR, D_FLAT_MAJOR)
    assert pivot.kind == COMMON_CHORD
    assert pivot.enharmonic is None


def test_no_enharmonic_when_source_already_reads_the_chord():
    # D7 est déjà lu côté départ (V7/V en do majeur) : la frontière est déjà
    # expliquée chromatiquement, aucune réécriture n'est fabriquée.
    pivot = analyze_pivot("D7", C_MAJOR, G_MAJOR)
    assert pivot.kind == APPLIED_DOMINANT
    assert pivot.labels == ("V7/V", "V7")
    assert pivot.enharmonic is None
    junction = analyze_junction(["C", "F", "D7", "G"], 2, C_MAJOR, G_MAJOR, span=0)
    assert junction.kind == CHROMATIC_JUNCTION
    assert junction.enharmonic is None


def test_existing_types_and_priority_unchanged_without_enharmonic_case():
    assert analyze_pivot("Am7", C_MAJOR, G_MAJOR).kind == COMMON_CHORD
    assert analyze_pivot("C", C_MAJOR, C_MINOR).kind == PARTIAL_PIVOT
    assert analyze_pivot("Bb", C_MAJOR, (10, "major")).kind == ABRUPT_ENTRY
    assert analyze_pivot("E7", C_MAJOR, A_MINOR).enharmonic is None
    imbrication = analyze_junction(
        ["C", "F", "Am7", "D7", "G"], 3, C_MAJOR, G_MAJOR
    )
    assert imbrication.kind == IMBRICATION
    juxtaposition = analyze_junction(
        ["C", "F", "G", "C", "Bb", "Eb", "Bb"], 4, C_MAJOR, (10, "major")
    )
    assert juxtaposition.kind == JUXTAPOSITION
    assert juxtaposition.pivot is not None
    assert juxtaposition.pivot.kind == ABRUPT_ENTRY


def test_no_augmented_sixth_category_is_produced():
    pivot = analyze_pivot("Ab7", C_MINOR, D_FLAT_MAJOR)
    junction = analyze_junction(
        ["Cm", "Eb", "Ab7", "Db"], 2, C_MINOR, D_FLAT_MAJOR, span=1
    )
    banned = ("aug6", "Ger", "It+", "Fr+", "sixte augmentée", "italienne", "allemande")
    for obj in (pivot, junction):
        text = repr(obj.as_dict()).lower()
        for marker in banned:
            assert marker.lower() not in text
    assert pivot.kind == APPLIED_DOMINANT
    assert junction.kind == CHROMATIC_JUNCTION
