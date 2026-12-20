"""Tests des résolutions directes et différées vers V (chantier 10, L4)."""

from __future__ import annotations

import pytest

from anamu.diminished.interpretation import leading_tone_targets
from anamu.diminished.resolution import (
    ResolutionKind,
    deferred_toward_v,
    direct_resolution,
    passing_paths,
    reinterpret_path,
    resolve_leading_tone,
)


class TestConduite:
    def test_cas_classique_vers_do(self) -> None:
        guides = resolve_leading_tone(11, 0, quality="major")
        motions = {g.from_pc: g.motion_semitones for g in guides}
        assert motions[11] == 1
        assert motions[5] == -1
        assert motions[8] == -1
        assert motions[2] == -2

    def test_alternatives_exposees(self) -> None:
        guides = resolve_leading_tone(11, 0, quality="major")
        third = next(g for g in guides if g.from_pc == 2)
        assert third.alternatives == (4,)

    def test_cible_mineure(self) -> None:
        guides = resolve_leading_tone(8, 9, quality="minor")
        assert guides[0].to_pc == 9
        assert guides[0].motion_semitones == 1

    def test_qualite_inconnue(self) -> None:
        with pytest.raises(ValueError):
            resolve_leading_tone(11, 0, quality="dorian")


def _target(pcs, tonic, quality="major"):
    return next(t for t in leading_tone_targets(pcs, quality=quality) if t.target_tonic_pc == tonic)


class TestResolutionDirecte:
    def test_vii_vers_i(self) -> None:
        target = _target({11, 2, 5, 8}, 0)
        path = direct_resolution(target)
        assert path.kind is ResolutionKind.DIRECT
        assert path.steps == ("B°7", "I@0")
        assert path.target_tonic_pc == 0
        assert not path.deferred
        assert len(path.guides) == 4

    def test_to_dict(self) -> None:
        target = _target({11, 2, 5, 8}, 0)
        data = direct_resolution(target).to_dict()
        assert data["kind"] == "direct"
        assert data["spelling"]["label"] == "B°7"


class TestDiffereVersV:
    def test_quatre_chemins(self) -> None:
        paths = deferred_toward_v(0, quality="major")
        assert len(paths) == 4
        assert all(p.target_tonic_pc == 7 for p in paths)
        assert all(p.kind is ResolutionKind.DEFERRED_V for p in paths)

    def test_direct_et_differe(self) -> None:
        paths = deferred_toward_v(0, quality="major")
        direct = next(p for p in paths if len(p.steps) == 2)
        deferred = next(p for p in paths if len(p.steps) == 3)
        assert not direct.deferred
        assert deferred.deferred
        assert deferred.steps[-1] == "V@7"

    def test_graphie_realisee(self) -> None:
        paths = deferred_toward_v(0, quality="major")
        assert paths[0].spelling is not None
        assert paths[0].spelling.name() == "F#°7"

    def test_mineur(self) -> None:
        paths = deferred_toward_v(9, quality="minor")
        assert paths[0].spelling is not None
        assert paths[0].spelling.root_pc == 3
        assert paths[0].spelling.name() == "D#°7"

    def test_to_dict(self) -> None:
        data = deferred_toward_v(0)[0].to_dict()
        assert data["steps"] == ["F#°7", "V@7"]
        assert data["deferred"] is False


class TestPassageEtReinterpretation:
    def test_passing_paths(self) -> None:
        target = leading_tone_targets({1, 4, 7, 10}, quality="major")[0]
        path = passing_paths(target, before_tonic_pc=0)
        assert path.kind is ResolutionKind.PASSING
        assert path.steps[0] == "I@0"
        assert path.steps[-1] == "I@2"

    def test_reinterpret_path(self) -> None:
        path = reinterpret_path({1, 4, 7, 10}, toward_tonic_pc=5)
        assert path is not None
        assert path.kind is ResolutionKind.REINTERPRETED
        assert path.spelling is not None
        assert path.spelling.root_pc == 4

    def test_reinterpret_path_absent(self) -> None:
        assert reinterpret_path({1, 4, 7, 10}, toward_tonic_pc=0) is None
        assert reinterpret_path({0, 4, 7}, toward_tonic_pc=5) is None
