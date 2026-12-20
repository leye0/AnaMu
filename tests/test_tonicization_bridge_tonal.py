"""H05 — pont vers le vocabulaire tonal public `anamu.tonal.function`."""

from __future__ import annotations

from pathlib import Path

import anamu.tonicization as tonicization_pkg
from anamu.tonal.chords import parse_chord
from anamu.tonal.function import (
    DegreeReading,
    HarmonicFunction,
    RomanChord,
    read_chord,
)
from anamu.tonal.function import parse_roman as tonal_parse_roman
from anamu.tonicization.bridge_tonal import (
    TonalReadingBridge,
    TonalRomanBridge,
    bridge_episode,
    bridge_roman,
    bridge_secondary,
    to_degree_reading,
    to_h05_roman,
    to_tonal_roman,
)
from anamu.tonicization.episodes import detect_episodes
from anamu.tonicization.pitch import Key, parse_pitch
from anamu.tonicization.roman import parse_roman
from anamu.tonicization.secondary import build_applied

#: Formes déjà couvertes par les tests existants du chantier 05.
FORMS = ("V7/ii", "V7/V", "vii°7/V")


def _c_major() -> Key:
    return Key(parse_pitch("C"), "major")


def test_aller_retour_champs_documentes_roman_roman_chord():
    for text in FORMS:
        h05 = parse_roman(text)
        rc = to_tonal_roman(h05)
        assert isinstance(rc, RomanChord)
        assert (
            rc.degree,
            rc.alteration,
            rc.quality,
            rc.figure,
            rc.inversion,
        ) == (
            h05.degree,
            h05.alter,
            h05.quality,
            h05.figure,
            h05.inversion,
        )
        # comparaison aux classes publiques réelles, aucune règle recopiée
        assert rc == tonal_parse_roman(text)
        back = to_h05_roman(rc)
        assert back == h05
        assert to_h05_roman(tonal_parse_roman(text)) == h05


def test_bridge_roman_sans_perte_sur_formes_simples():
    for text in FORMS:
        result = bridge_roman(parse_roman(text))
        assert isinstance(result, TonalRomanBridge)
        assert result.losses == ()
        assert result.to_dict()["roman"] == text


def test_dominante_appliquee_statut_tonicization_candidate():
    key = _c_major()
    for target_degree, symbol in ((2, "A7"), (5, "D7")):
        applied = build_applied(key, target_degree)
        reading = to_degree_reading(applied)
        oracle = read_chord(parse_chord(symbol), 0, "major")
        assert isinstance(reading, DegreeReading)
        assert reading.status == oracle.status == DegreeReading.TONICIZATION_CANDIDATE
        assert reading.target_pc == oracle.target_pc == applied.target_root().pc
        assert reading.function is HarmonicFunction.TONICIZATION
        assert reading.quality == oracle.quality == "dom7"
        assert reading.tonic_pc == oracle.tonic_pc == 0
        assert reading.mode == oracle.mode == "major"


def test_vii_diminuee_tonicization_candidate_et_perte_libelle():
    key = _c_major()
    applied = build_applied(key, 5, diminished=True)
    assert applied.label() == "vii°7/V"
    reading = to_degree_reading(applied)
    assert reading.status == DegreeReading.TONICIZATION_CANDIDATE
    assert reading.target_pc == applied.target_root().pc == 7
    losses = bridge_secondary(applied).losses
    assert any("vii°" in loss for loss in losses)


def test_figures_continu_renversements_jamais_cibles():
    for text, figure, inversion in (("V4/3", "4/3", 2), ("V6/5", "6/5", 1)):
        h05 = parse_roman(text)
        rc = to_tonal_roman(h05)
        assert rc.figure == figure
        assert rc.inversion == inversion
        assert rc.target_degree is None
        assert rc == tonal_parse_roman(text)
        back = to_h05_roman(rc)
        assert back.figure == figure
        assert back.inversion == inversion
        assert back.target is None
    v65_ii = to_tonal_roman(parse_roman("V6/5/ii"))
    assert v65_ii.figure == "6/5"
    assert v65_ii.inversion == 1
    assert v65_ii.target_degree == 2
    assert v65_ii.target_minor is True
    applied = build_applied(_c_major(), 2, inversion=2)
    assert applied.label() == "V4/3/ii"
    reading = to_degree_reading(applied)
    assert reading.inversion == 2
    assert reading.target_pc == 2


def test_perte_cible_emboitee_declaree_jamais_reconstruite():
    roman = parse_roman("V7/V/V")
    assert roman.label() == "V7/V/V"
    result = bridge_roman(roman)
    assert any("cible emboîtée" in loss for loss in result.losses)
    assert any("non exprimable en cible plate" in loss for loss in result.losses)
    assert any("V7/V/V" in loss for loss in result.losses)
    assert result.roman.target_degree is None
    assert result.roman.target_alteration == 0
    assert result.roman.target_minor is False
    chained = bridge_secondary(build_applied(_c_major(), 5, depth=2))
    assert any("cible emboîtée" in loss for loss in chained.losses)
    assert any("non exprimable en cible plate" in loss for loss in chained.losses)


def test_pertes_evidence_resolution_continuation_declarees():
    result = bridge_secondary(build_applied(_c_major(), 2))
    assert isinstance(result, TonalReadingBridge)
    assert any("Evidence" in loss for loss in result.losses)
    assert any("résolution" in loss for loss in result.losses)
    assert any("continuation" in loss for loss in result.losses)
    assert result.status == DegreeReading.TONICIZATION_CANDIDATE
    assert result.target_pc == 2
    data = result.to_dict()
    assert isinstance(data["losses"], list)
    assert data["status"] == DegreeReading.TONICIZATION_CANDIDATE


def test_pont_episode_declare_statut_arrivee_et_continuation():
    episodes = detect_episodes(_c_major(), ["I", "V7/ii", "ii", "V7", "I"])
    assert episodes
    result = bridge_episode(episodes[0])
    assert any("Evidence" in loss for loss in result.losses)
    assert any("continuation" in loss for loss in result.losses)
    assert any("épisode" in loss for loss in result.losses)
    assert any("arrivée ou évasion" in loss for loss in result.losses)
    assert result.reading.status == DegreeReading.TONICIZATION_CANDIDATE
    assert result.reading.target_pc == 2


def test_coeur_tonicization_sans_import_tonal_ni_harmony():
    pkg_dir = Path(tonicization_pkg.__file__).parent
    for path in sorted(pkg_dir.glob("*.py")):
        # les ponts (bridge_*) importent leur vocabulaire ; le cœur reste pur
        if path.name.startswith("bridge_"):
            continue
        source = path.read_text(encoding="utf-8")
        assert "anamu.tonal" not in source, path.name
        assert "anamu.harmony" not in source, path.name


def test_vocabulaire_destination_non_recopie_dans_le_pont():
    from anamu.tonicization import bridge_tonal

    source = Path(bridge_tonal.__file__).read_text(encoding="utf-8")
    assert "class RomanChord" not in source
    assert "class DegreeReading" not in source
    assert "class HarmonicFunction" not in source
    assert bridge_tonal.RomanChord is RomanChord
    assert bridge_tonal.DegreeReading is DegreeReading
    assert bridge_tonal.HarmonicFunction is HarmonicFunction