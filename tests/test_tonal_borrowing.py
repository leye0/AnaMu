"""Tests unitaires — catalogue d'échange majeur/mineur (H09, lot L1)."""

from __future__ import annotations

from anamu.tonal.borrowing import (
    EXCHANGE_SOURCES,
    home_variant_modes,
    exchange_catalog,
    is_home_explained,
)

C_MAJOR = 0
C_MINOR_MODE = "natural_minor"


def test_home_variant_modes():
    assert home_variant_modes("major") == ("ionian",)
    assert home_variant_modes("ionian") == ("ionian",)
    assert home_variant_modes("natural_minor") == (
        "aeolian",
        "harmonic_minor",
        "melodic_minor",
    )
    assert home_variant_modes("harmonic_minor") == (
        "aeolian",
        "harmonic_minor",
        "melodic_minor",
    )
    assert home_variant_modes("dorian") == ("dorian",)


def test_exchange_sources_are_same_tonic_modes():
    assert set(EXCHANGE_SOURCES) >= {"aeolian", "ionian", "dorian", "phrygian"}


def test_catalog_c_major_historical_windows():
    """Fenêtres attestées H09 : Fm (iv) et Ab (bVI) en contexte candidat de do majeur."""
    catalog = exchange_catalog(C_MAJOR, "major")
    iv = catalog.find(5, "min")
    assert len(iv) == 1
    assert iv[0].label == "iv"
    assert "aeolian" in iv[0].source_modes
    assert iv[0].family == "major_minor"
    bvi = catalog.find(8, "maj")
    assert len(bvi) == 1
    assert bvi[0].label == "bVI"
    assert bvi[0].family == "major_minor"


def test_catalog_c_major_other_borrowed_degrees():
    """Élargissement aux autres degrés empruntés de l'échange majeur/mineur."""
    catalog = exchange_catalog(C_MAJOR, "major")
    labels = catalog.labels
    for expected in ("i", "ii°", "iiø7", "bIII", "iv", "v", "bVI", "bVII"):
        assert expected in labels, expected
    families = {e.label: e.family for e in catalog.entries}
    for major_minor in ("i", "bIII", "iv", "v", "bVI", "bVII"):
        assert families[major_minor] == "major_minor"
    assert families["bII"] == "modal"  # napolitaine : emprunt phrygien
    assert "bII" in labels


def test_catalog_c_major_sevenths():
    catalog = exchange_catalog(C_MAJOR, "major")
    labels = catalog.labels
    assert "iv7" in labels
    assert "i7" in labels
    assert "bVIImaj7" in labels or "bVII7" in labels


def test_catalog_excludes_home_diatonic_identities():
    """Rien de diatonique du centre ne figure au catalogue des emprunts."""
    catalog = exchange_catalog(C_MAJOR, "major")
    labels = catalog.labels
    for diatonic in ("I", "ii", "iii", "IV", "V", "vi", "V7", "ii7", "IVmaj7"):
        assert diatonic not in labels, diatonic


def test_home_explained_major():
    assert is_home_explained("C", C_MAJOR, "major")
    assert is_home_explained("G7", C_MAJOR, "major")
    assert is_home_explained("Dm7", C_MAJOR, "major")
    assert not is_home_explained("Fm", C_MAJOR, "major")
    assert not is_home_explained("Ab", C_MAJOR, "major")
    assert not is_home_explained("Cm", C_MAJOR, "major")


def test_home_explained_minor_variants():
    """Les degrés variables du mineur (H08) ne sont pas des emprunts."""
    assert is_home_explained("G7", C_MAJOR, C_MINOR_MODE)  # V du mineur harmonique
    assert is_home_explained("Bdim", C_MAJOR, C_MINOR_MODE)  # vii° du mineur harmonique
    assert is_home_explained("Dm", C_MAJOR, C_MINOR_MODE)  # ii du mineur mélodique
    assert is_home_explained("F", C_MAJOR, C_MINOR_MODE)  # IV du mineur mélodique
    assert is_home_explained("Ab", C_MAJOR, C_MINOR_MODE)  # bVI du mineur naturel


def test_catalog_c_minor_exchange():
    """Échange majeur/mineur côté mineur : accords du majeur parallèle."""
    catalog = exchange_catalog(C_MAJOR, C_MINOR_MODE)
    labels = catalog.labels
    assert "I" in labels  # tonique majeure parallèle
    assert "II" in labels or "II7" in labels
    assert "iii" in labels
    families = {e.label: e.family for e in catalog.entries}
    assert families["I"] == "major_minor"
    for excluded in ("V", "V7", "vii°", "ii", "IV"):
        assert excluded not in labels, excluded


def test_find_returns_entries_for_unknown_identity():
    catalog = exchange_catalog(C_MAJOR, "major")
    assert catalog.find(1, "min") == ()  # C#m : hors catalogue de do
    assert catalog.find(5, "maj") == ()  # F majeur = IV diatonique


def test_catalog_as_dict_and_determinism():
    first = exchange_catalog(C_MAJOR, "major")
    second = exchange_catalog(C_MAJOR, "major")
    assert first == second
    payload = first.as_dict()
    assert payload["home"] == "0/ionian"
    assert isinstance(payload["entries"], list)
    assert payload["entries"], "le catalogue de do majeur n'est pas vide"