"""Tests H11 : triades augmentées, ambiguïté de fondamentale et destinations."""

from __future__ import annotations

import json

import pytest

from anamu.harmony.augmented import (
    MUTH251_WINDOW,
    ArrivalBasis,
    Concordance,
    DestinationKind,
    TargetMode,
    analyze_sequence,
    analyze_window,
    assess_spelling,
    augmented_collection,
    class_motion,
    confront_destination,
    destination_options,
    example_report,
    parse_note,
    reading_roots,
    shared_destinations,
    triad_readings,
)


class TestPrimitives:
    def test_collection(self) -> None:
        assert augmented_collection(0) == (0, 4, 8)
        assert augmented_collection(8) == (0, 4, 8)  # Ab/G#
        assert augmented_collection(9) == (1, 5, 9)

    def test_trois_racines(self) -> None:
        assert reading_roots((0, 4, 8)) == (0, 4, 8)
        assert reading_roots((8, 0, 4)) == (0, 4, 8)  # ordre indifferent
        assert reading_roots((1, 5, 9)) == (1, 5, 9)

    def test_non_augmente_vide(self) -> None:
        assert reading_roots((0, 4, 7)) == ()
        assert reading_roots((11, 2, 5, 8)) == ()  # B°7
        assert reading_roots(()) == ()

    def test_lecture_triadique(self) -> None:
        assert triad_readings((0, 4, 7)) == ((0, TargetMode.MAJOR),)
        assert triad_readings((9, 0, 4)) == ((9, TargetMode.MINOR),)
        assert triad_readings((11, 2, 5, 8)) == ()  # non triadique
        assert triad_readings((0, 4, 8)) == ()  # augmentee != majeure/mineure


class TestMouvementDeVoix:
    def test_ton_commun_et_demi_ton(self) -> None:
        report = class_motion((0, 4, 8), (0, 4, 7))
        assert report.common == (0, 4)
        assert len(report.moves) == 1
        move = report.moves[0]
        assert (move.source, move.target, move.semitones) == (8, 7, -1)
        assert report.parsimonious

    def test_appariement_minimal(self) -> None:
        report = class_motion((0, 4, 8), (0, 5, 9))
        assert report.common == (0,)
        pairs = {(m.source, m.target): m.semitones for m in report.moves}
        assert pairs[(4, 5)] == 1
        assert pairs[(8, 9)] == 1
        assert report.parsimonious and report.max_semitones == 1

    def test_non_parsimonieux_signale(self) -> None:
        report = class_motion((0, 4, 8), (0, 4, 9))
        assert report.parsimonious  # un seul mouvement +1
        report2 = class_motion((0, 4, 8), (2, 6, 10))
        assert not report2.parsimonious

    def test_serialisation(self) -> None:
        json.dumps(class_motion((0, 4, 8), (0, 4, 7)).to_dict())


class TestDestinations:
    def test_quatre_options_par_racine(self) -> None:
        for root in (0, 4, 8):
            assert len(destination_options(root)) == 4

    def test_deux_parsimonieuses(self) -> None:
        opts = destination_options(0)
        down, up = opts[0], opts[1]
        assert down.kind is DestinationKind.AUGMENTED_FIFTH_DOWN
        assert down.target_root == 0 and down.target_mode is TargetMode.MAJOR
        assert down.target_pcs == (0, 4, 7)
        assert down.common == (0, 4) and down.removed == (8,) and down.added == (7,)
        assert down.altered_semitones == -1
        assert up.kind is DestinationKind.AUGMENTED_FIFTH_UP
        assert up.target_root == 9 and up.target_mode is TargetMode.MINOR
        assert up.target_pcs == (0, 4, 9)
        assert up.common == (0, 4) and up.removed == (8,) and up.added == (9,)
        assert up.altered_semitones == 1

    def test_deux_cibles_de_v_augmente(self) -> None:
        opts = destination_options(0)
        maj, mineur = opts[2], opts[3]
        assert maj.kind is DestinationKind.AUGMENTED_DOMINANT_TARGET
        assert (maj.target_root, maj.target_mode) == (5, TargetMode.MAJOR)
        assert maj.target_pcs == (0, 5, 9)
        assert maj.common == (0,) and maj.removed == (4, 8) and maj.added == (5, 9)
        assert maj.altered_semitones == 1
        assert mineur.kind is DestinationKind.AUGMENTED_DOMINANT_TARGET
        assert (mineur.target_root, mineur.target_mode) == (5, TargetMode.MINOR)
        assert mineur.target_pcs == (0, 5, 8)
        assert mineur.common == (0, 8) and mineur.removed == (4,) and mineur.added == (5,)
        # la quinte ecrite devient la tierce de la cible : ton commun respelle
        assert mineur.altered_semitones == 0

    def test_contrat_historique_les_trois_racines(self) -> None:
        # majeures toujours distinctes entre racines (regions tonales opposees)
        majors = [
            (d.target_root, d.target_mode)
            for root in (0, 4, 8)
            for d in destination_options(root)
            if d.target_mode is TargetMode.MAJOR
        ]
        assert len(majors) == len(set(majors)) == 6

    def test_serialisation(self) -> None:
        json.dumps([d.to_dict() for d in destination_options(0)])


class TestContraste:
    def test_cibles_partagees_sont_les_mineures(self) -> None:
        shared = shared_destinations((0, 4, 8))
        # trois cibles mineures, chacune portee par deux racines ; aucune majeure
        assert len(shared) == 3
        assert all(s.target_mode is TargetMode.MINOR for s in shared)
        by_target = {s.target_root: set(s.source_roots) for s in shared}
        assert by_target[9] == {0, 4}
        assert by_target[5] == {0, 8}
        assert by_target[1] == {4, 8}

    def test_serialisation(self) -> None:
        json.dumps([s.to_dict() for s in shared_destinations((0, 4, 8))])


class TestSequence:
    def test_muth251_arrivee_differee(self) -> None:
        """Witness historique : pas de successeur triadique, C majeur differe."""
        windows = analyze_sequence(MUTH251_WINDOW)
        assert len(windows) == 1
        window = windows[0]
        assert window.collection == (0, 4, 8)
        roots = {r.root for r in window.readings}
        assert roots == {0, 4, 8}
        reading_c = window.readings[0]
        assert reading_c.direct == ()
        assert len(reading_c.later) == 1
        arrival = reading_c.later[0]
        assert arrival.basis is ArrivalBasis.LATER and arrival.offset == 2
        assert arrival.observed == (0, 4, 7)
        dest = arrival.destination
        assert dest.kind is DestinationKind.AUGMENTED_FIFTH_DOWN
        assert dest.common == (0, 4) and dest.removed == (8,) and dest.added == (7,)
        # aucune autre lecture ne recoit d'arrivee : contraste entre lectures
        for reading in window.readings[1:]:
            assert reading.direct == () and reading.later == ()

    def test_resolution_directe(self) -> None:
        windows = analyze_sequence([(0, 4, 8), (0, 4, 7)])
        reading = windows[0].readings[0]
        assert len(reading.direct) == 1
        arrival = reading.direct[0]
        assert arrival.basis is ArrivalBasis.DIRECT and arrival.offset == 1
        assert arrival.destination.kind is DestinationKind.AUGMENTED_FIFTH_DOWN

    def test_directe_vers_la_mineure_relative(self) -> None:
        windows = analyze_sequence([(0, 4, 8), (9, 0, 4)])
        arrival = windows[0].readings[0].direct[0]
        assert arrival.destination.kind is DestinationKind.AUGMENTED_FIFTH_UP
        assert (arrival.destination.target_root) == 9

    def test_directe_vers_la_cible_de_v_augmente(self) -> None:
        windows = analyze_sequence([(0, 4, 8), (5, 9, 0)])
        arrival = windows[0].readings[0].direct[0]
        assert arrival.destination.kind is DestinationKind.AUGMENTED_DOMINANT_TARGET
        assert arrival.destination.target_mode is TargetMode.MAJOR

    def test_reprise_identique_absorbee_puis_arrivee_directe(self) -> None:
        """Une reprise de la meme collection n'est pas une arrivee : le
        groupe est absorbe, et le premier successeur distinct reste direct."""
        windows = analyze_sequence([(0, 4, 8), (0, 4, 8), (0, 4, 7)])
        assert len(windows) == 1  # une seule observation augmentee
        reading = windows[0].readings[0]
        assert len(reading.direct) == 1  # C majeur = successeur distinct immediat
        assert reading.later == ()  # plus rien au-dela

    def test_suite_sans_augmentee(self) -> None:
        assert analyze_sequence([(0, 4, 7), (5, 9, 0)]) == ()

    def test_serialisation(self) -> None:
        json.dumps([w.to_dict() for w in analyze_sequence(MUTH251_WINDOW)])


class TestGraphie:
    def test_parse_note(self) -> None:
        assert parse_note("C") == ("C", 0)
        assert parse_note("G#") == ("G", 8)
        assert parse_note("Ab") == ("A", 8)
        assert parse_note("B#") == ("B", 0)
        assert parse_note("D##") == ("D", 4)
        with pytest.raises(ValueError):
            parse_note("H")

    def test_quinte_haussee(self) -> None:
        assessment = assess_spelling(("C", "E", "G#"))
        assert assessment.collection == (0, 4, 8)
        assert len(assessment.hypotheses) == 1
        hyp = assessment.hypotheses[0]
        assert hyp.pattern == "tertian_thirds"
        assert hyp.alteration == 1 and hyp.tendency == "up"
        assert hyp.endorsed_root_pc == 0
        assert assessment.endorsed_roots == (0,)

    def test_sixte_abaissée(self) -> None:
        assessment = assess_spelling(("C", "E", "Ab"))
        hyp = assessment.hypotheses[0]
        assert hyp.pattern == "lowered_sixth"
        assert hyp.alteration == -1 and hyp.tendency == "down"
        assert hyp.endorsed_root_pc == 0

    def test_autres_racines_ecrites(self) -> None:
        e = assess_spelling(("E", "G#", "B#")).hypotheses[0]
        assert e.endorsed_root_pc == 4 and e.tendency == "up" and e.alteration == 1
        gs = assess_spelling(("G#", "B#", "D##")).hypotheses[0]
        assert gs.endorsed_root_pc == 8 and gs.tendency == "up" and gs.alteration == 1
        ab = assess_spelling(("Ab", "C", "E")).hypotheses[0]
        assert ab.endorsed_root_pc == 8 and ab.tendency == "up"
        # meme collection, graphie differente : meme classe, autre endossement
        assert assess_spelling(("Ab", "C", "E")).collection == (
            assess_spelling(("C", "E", "G#")).collection
        )

    def test_graphie_inverse_sixte(self) -> None:
        """E-G#-C : la sixte baissee C depuis la racine E."""
        hyp = assess_spelling(("E", "G#", "C")).hypotheses[0]
        assert hyp.pattern == "lowered_sixth"
        assert hyp.endorsed_root_pc == 4 and hyp.tendency == "down"

    def test_non_augmentee_rejetee(self) -> None:
        with pytest.raises(ValueError):
            assess_spelling(("C", "E", "G"))
        with pytest.raises(ValueError):
            assess_spelling(("C", "E"))

    def test_serialisation(self) -> None:
        json.dumps(assess_spelling(("C", "E", "G#")).to_dict())


class TestConfrontationGraphieVoix:
    def _destination(self, index: int):
        return destination_options(0)[index]

    def test_quinte_haussee_concorde_avec_le_montant(self) -> None:
        hyp = assess_spelling(("C", "E", "G#")).hypotheses[0]
        # quinte abaissée (mouvement -1) contredite par la graphie #5
        assert confront_destination(self._destination(0), hyp) is Concordance.DISCORDANT
        assert confront_destination(self._destination(1), hyp) is Concordance.CONCORDANT
        assert confront_destination(self._destination(2), hyp) is Concordance.CONCORDANT
        # ton commun respelle : indetermine, jamais decide
        assert confront_destination(self._destination(3), hyp) is Concordance.UNDETERMINED

    def test_sixte_baissee_concorde_avec_le_descendant(self) -> None:
        hyp = assess_spelling(("C", "E", "Ab")).hypotheses[0]
        assert confront_destination(self._destination(0), hyp) is Concordance.CONCORDANT
        assert confront_destination(self._destination(1), hyp) is Concordance.DISCORDANT


class TestRapportIntegre:
    def test_muth251_avec_graphie(self) -> None:
        report = analyze_window(MUTH251_WINDOW, spelling=("C", "E", "G#"))
        json.dumps(report)
        assert report["window_count"] == 1
        assert report["spelling"] is not None
        reading_c = report["windows"][0]["readings"][0]
        assert reading_c["root"] == 0
        assert reading_c["spelling_endorsed"] is True
        concordances = {
            c["kind"] + str(i): [ph["mouvement_concordance"] for ph in c["hypotheses"]]
            for i, c in enumerate(reading_c["spelling_confrontation"])
        }
        assert concordances["augmented_fifth_down0"] == ["discordant"]
        assert concordances["augmented_fifth_up1"] == ["concordant"]
        # les deux cibles de V augmente : +1 concordant, 0 indetermine
        assert concordances["augmented_dominant_target2"] == ["concordant"]
        assert concordances["augmented_dominant_target3"] == ["undetermined"]
        # les lectures E et G# ne sont pas endossees par la graphie C-E-G#
        for reading in report["windows"][0]["readings"][1:]:
            assert reading["spelling_endorsed"] is False
            # mais leurs destinations restent proposees
            assert len(reading["destinations"]) == 4

    def test_rapport_sans_graphie(self) -> None:
        report = analyze_window([(0, 4, 8), (0, 4, 7)])
        json.dumps(report)
        assert report["spelling"] is None
        reading = report["windows"][0]["readings"][0]
        assert "spelling_confrontation" not in reading

    def test_example_report(self) -> None:
        report = example_report()
        json.dumps(report)
        assert set(report) == {"muth251_delayed", "direct_arrival", "readings"}
        assert len(report["readings"]) == 3
        delayed = report["muth251_delayed"]
        direct = report["direct_arrival"]
        assert delayed["window_count"] == 1
        assert direct["window_count"] == 1
        assert delayed["windows"][0]["readings"][0]["later_arrivals"]  # arrivee differee presente
        assert direct["windows"][0]["readings"][0]["direct_arrivals"]
