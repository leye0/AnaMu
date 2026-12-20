"""Notes-guides et résolutions — H13 (lot 1)."""

from __future__ import annotations

import pytest

from anamu.harmony.chords import Quality
from anamu.harmony.guides import (
    GuideTones,
    ResolutionMotion,
    guide_targets,
    guide_tones,
    has_guide_tritone,
    resolve_guides,
    tritone_pcs,
)
from anamu.harmony.pitch import pc


def test_guide_tones_dominant_is_tritone():
    # G7 : guides B(11) et F(5) — triton
    guides = guide_tones(7, Quality.DOM7)
    assert guides is not None
    assert guides.third_pc == 11
    assert guides.seventh_pc == 5
    assert guides.is_tritone
    assert guides.pcs == frozenset({11, 5})


def test_guide_tones_other_qualities():
    # Cmaj7 : guides E(4) et B(11) — quinte, pas un triton
    maj7 = guide_tones(0, Quality.MAJ7)
    assert maj7 is not None
    assert (maj7.third_pc, maj7.seventh_pc) == (4, 11)
    assert not maj7.is_tritone

    # Am7 : guides C(0) et G(7)
    min7 = guide_tones(9, Quality.MIN7)
    assert min7 is not None
    assert (min7.third_pc, min7.seventh_pc) == (0, 7)
    assert not min7.is_tritone

    # Bm7b5 : guides D(2) et A(9)
    halfdim = guide_tones(11, Quality.HALFDIM7)
    assert halfdim is not None
    assert (halfdim.third_pc, halfdim.seventh_pc) == (2, 9)

    # Bdim7 : guides D(2) et Ab(8) — triton (accord symétrique)
    dim7 = guide_tones(11, Quality.DIM7)
    assert dim7 is not None
    assert dim7.is_tritone
    assert dim7.pcs == frozenset({2, 8})


def test_no_guides_for_triads_and_aug_sixths():
    assert guide_tones(0, Quality.MAJ) is None
    assert guide_tones(0, Quality.MIN) is None
    assert guide_tones(0, Quality.AUG) is None
    # sixtes augmentées exclues explicitement (distinction dans tritone.py)
    assert guide_tones(8, Quality.GER6) is None
    assert guide_tones(8, Quality.ITA6) is None
    assert guide_tones(8, Quality.FRA6) is None


def test_has_guide_tritone():
    assert has_guide_tritone(7, Quality.DOM7)
    assert has_guide_tritone(11, Quality.DIM7)
    assert not has_guide_tritone(0, Quality.MAJ7)
    assert not has_guide_tritone(0, Quality.MIN7)
    assert not has_guide_tritone(0, Quality.MAJ)


def test_tritone_pcs_helper():
    assert tritone_pcs(7, Quality.DOM7) == frozenset({11, 5})
    assert tritone_pcs(0, Quality.MAJ7) is None
    assert tritone_pcs(0, Quality.MAJ) is None


def test_resolve_guides_v7_to_i():
    # G7 -> C : B->C (11->0), F->E (5->4) — triton convergent
    guides = guide_tones(7, Quality.DOM7)
    assert guides is not None
    resolution = resolve_guides(guides, 0, Quality.MAJ)
    assert resolution.third_path == (11, 0)
    assert resolution.seventh_path == (5, 4)
    assert resolution.motion is ResolutionMotion.INWARD
    assert resolution.opens_inward
    assert any("triton" in note for note in resolution.notes)


def test_resolve_guides_subv_to_i():
    # Db7 -> C : F->E (5->4), Cb->C (11->0) — mêmes arrivées que G7 -> C
    guides = guide_tones(1, Quality.DOM7)
    assert guides is not None
    resolution = resolve_guides(guides, 0, Quality.MAJ)
    # tierce (F=5) -> fondamentale cible (0), septième (Cb=11) -> tierce cible (4)
    assert resolution.third_path == (5, 0)
    assert resolution.seventh_path == (11, 4)
    assert resolution.motion is ResolutionMotion.INWARD


def test_resolve_guides_deceptive_to_vi():
    # G7 -> Am (déceptive) : mêmes arrivées de guides, cible différente
    guides = guide_tones(7, Quality.DOM7)
    resolution = resolve_guides(guides, 9, Quality.MIN)
    assert resolution.target_root_pc == 9
    assert resolution.third_path == (11, 9)
    assert resolution.seventh_path == (5, 0)
    assert resolution.motion is ResolutionMotion.INWARD


def test_resolve_guides_reports_seventh_free_target():
    guides = guide_tones(7, Quality.DOM7)
    resolution = resolve_guides(guides, 0, Quality.MAJ)
    assert any("sans septième" in note for note in resolution.notes)


def test_resolve_guides_rejects_unknown_quality():
    guides = guide_tones(7, Quality.DOM7)
    with pytest.raises(ValueError):
        resolve_guides(guides, 0, Quality.ITA6)


def test_motion_classification_static_and_oblique():
    # résolution nulle : même couple
    guides = GuideTones(root_pc=0, quality=Quality.DOM7, third_pc=4, seventh_pc=10)
    static = resolve_guides(guides, 0, Quality.MIN7)
    # tierce source 4 -> fondamentale 0 ; septième 10 -> tierce 3 : mouvement
    assert static.motion is not ResolutionMotion.STATIC


def test_guide_targets_three_paths():
    guides = guide_tones(7, Quality.DOM7)  # G7 dans C
    assert guides is not None
    targets = guide_targets(guides, tonic_pc=0, mode="major")
    assert len(targets) == 3
    roots = [t.target_root_pc for t in targets]
    assert roots == [0, 9, 4]  # I, vi, iii
    assert all(t.motion is ResolutionMotion.INWARD for t in targets)


def test_guide_targets_minor_mode():
    guides = guide_tones(7, Quality.DOM7)  # G7 dans Am
    assert guides is not None
    targets = guide_targets(guides, tonic_pc=9, mode="minor")
    assert len(targets) == 3
    assert targets[0].target_root_pc == 9  # i
    assert targets[0].target_quality == Quality.MIN
    assert targets[1].target_root_pc == pc(9 + 8)  # VI (b6 du mineur relatif)


def test_guide_tones_dict_is_json_ready():
    guides = guide_tones(7, Quality.DOM7)
    data = guides.to_dict()
    assert data["root_pc"] == 7
    assert data["is_tritone"] is True
    resolution = resolve_guides(guides, 0, Quality.MAJ)
    rd = resolution.to_dict()
    assert rd["motion"] == "inward"
    assert rd["third_path"] == [11, 0]
