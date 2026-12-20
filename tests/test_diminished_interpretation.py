"""Tests d'interprétation : note commune, passage, cibles (chantier 10, L3)."""

from __future__ import annotations

import pytest

from anamu.diminished.interpretation import (
    Role,
    common_tone_report,
    leading_tone_targets,
    passage_function,
    reinterpretation_routes,
    reinterpretation_targets,
)


class TestTonsCommuns:
    def test_rapport(self) -> None:
        report = common_tone_report({1, 4, 7, 10}, {0, 4, 7})
        assert report.shared == frozenset({4, 7})
        assert report.only_dim == frozenset({1, 10})
        assert report.only_other == frozenset({0})
        assert report.count == 2

    def test_to_dict(self) -> None:
        data = common_tone_report({1, 4, 7, 10}, {0, 4, 7}).to_dict()
        assert data["shared"] == [4, 7]
        assert data["count"] == 2


class TestCibles:
    def test_huit_cibles(self) -> None:
        targets = leading_tone_targets({1, 4, 7, 10}, quality="both")
        assert len(targets) == 8
        assert {t.target_tonic_pc for t in targets} == {2, 5, 8, 11}

    def test_filtrage_qualite(self) -> None:
        majors = leading_tone_targets({1, 4, 7, 10}, quality="major")
        minors = leading_tone_targets({1, 4, 7, 10}, quality="minor")
        assert len(majors) == 4
        assert len(minors) == 4
        assert all(t.target_quality == "major" for t in majors)

    def test_qualite_inconnue(self) -> None:
        with pytest.raises(ValueError):
            leading_tone_targets({1, 4, 7, 10}, quality="dorian")

    def test_non_diminuee(self) -> None:
        assert leading_tone_targets({0, 4, 7}) == ()

    def test_cible_vers_tonique(self) -> None:
        found = reinterpretation_targets({1, 4, 7, 10}, toward_tonic_pc=5)
        assert len(found) == 2
        assert all(t.target_tonic_pc == 5 for t in found)


class TestReinterpretation:
    def test_douze_routes(self) -> None:
        routes = reinterpretation_routes({1, 4, 7, 10})
        assert len(routes) == 12
        assert all(sorted(r.from_spelling.pcs) == sorted(r.to_spelling.pcs) for r in routes)

    def test_to_dict(self) -> None:
        route = reinterpretation_routes({1, 4, 7, 10})[0]
        data = route.to_dict()
        assert data["from"] and data["to"]
        assert data["respelled"]


class TestFonctionDePassage:
    def test_voisinage(self) -> None:
        analysis = passage_function({0, 4, 7}, {1, 4, 7, 10}, {0, 4, 7})
        assert analysis.role is Role.NEIGHBOR
        assert analysis.prev_equals_next
        assert analysis.common_prev.count == 2

    def test_passage(self) -> None:
        analysis = passage_function({0, 4, 7}, {1, 4, 7, 10}, {2, 5, 9})
        assert analysis.role is Role.PASSING
        assert not analysis.prev_equals_next

    def test_ton_tenu(self) -> None:
        analysis = passage_function({0, 4, 7}, {1, 4, 7, 10}, {2, 5, 7})
        assert analysis.role is Role.COMMON_TONE
        assert 7 in analysis.common_next.shared

    def test_non_diminuee(self) -> None:
        with pytest.raises(ValueError):
            passage_function({0, 4, 7}, {0, 3, 6, 10}, {0, 4, 7})

    def test_to_dict(self) -> None:
        data = passage_function({0, 4, 7}, {1, 4, 7, 10}, {2, 5, 9}).to_dict()
        assert data["role"] == "passing"
        assert data["notes"] == [1, 4, 7, 10]
