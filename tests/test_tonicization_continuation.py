"""H05 — continuations : appui, retour, appuis répétés, clôture non confondue."""

from anamu.tonicization.continuation import (
    Continuation,
    analyze_tonicizations,
)
from anamu.tonicization.pitch import Key, parse_pitch


def _c() -> Key:
    return Key(parse_pitch("C"), "major")


def test_return_to_reference_after_single_appui():
    # CM-212 variante A : D7->G, puis retour a do (G7->C).
    seq = ["V7/V", "V", "V7", "I"]
    rep = analyze_tonicizations(_c(), seq)
    r = rep.readings[0]
    assert r.kind is Continuation.RETOUR_REFERENCE
    assert r.arrivals_on_target == 1
    assert r.return_observed
    assert r.is_appui
    assert r.closure_status == "cloture_non_etablie"
    assert not r.closure_established


def test_repeated_appuis_installation_candidate():
    # CM-212 variante B : trois appuis en sol, aucun retour a do.
    seq = ["V7/V", "V", "V7/V", "V", "V7/V", "V"]
    rep = analyze_tonicizations(_c(), seq)
    assert rep.readings[0].arrivals_on_target == 3
    assert rep.readings[0].kind is Continuation.INSTALLATION_CANDIDATE
    assert not rep.readings[0].return_observed
    # Deux appuis seulement : appuis repetes, pas encore installation.
    seq2 = ["V7/V", "V", "V7/V", "V", "vi"]
    rep2 = analyze_tonicizations(_c(), seq2)
    assert rep2.readings[0].arrivals_on_target == 2
    assert rep2.readings[0].kind is Continuation.APPUIS_REPETES


def test_isolated_appui_is_not_a_closure():
    seq = ["V7/ii", "ii", "vi7"]
    rep = analyze_tonicizations(_c(), seq)
    r = rep.readings[0]
    assert r.kind is Continuation.APPUI_ISOLE
    assert r.is_appui
    assert r.closure_status == "cloture_non_etablie"
    assert not r.closure_established
    assert rep.closures_established == 0


def test_single_arrival_at_end_is_closure_candidate_only():
    seq = ["I", "V7/V", "V"]
    rep = analyze_tonicizations(_c(), seq)
    r = rep.readings[0]
    assert r.kind is Continuation.CLOTURE_CANDIDAT_FINALE
    assert r.ends_on_target
    assert r.closure_status == "cloture_candidat_finale"
    assert rep.closure_candidates_finale == 1
    # Meme ce candidat n'etablit pas une cloture.
    assert rep.closures_established == 0


def test_evaded_episode_has_no_appui():
    seq = ["V7/V", "vi", "ii", "V7", "I"]
    rep = analyze_tonicizations(_c(), seq)
    r = rep.readings[0]
    assert r.kind is Continuation.SANS_ARRIVEE
    assert not r.is_appui
    assert r.arrivals_on_target == 0
    assert r.closure_status == "cloture_non_etablie"


def test_return_dominates_repetition_and_report_summary():
    # Appuis repetes puis retour : le retour prime (convention declaree).
    seq = ["V7/V", "V", "V7/V", "V", "I"]
    rep = analyze_tonicizations(_c(), seq)
    assert rep.readings[0].kind is Continuation.RETOUR_REFERENCE
    assert rep.readings[0].arrivals_on_target == 2
    summary = rep.summary()
    assert summary["key"] == "C majeur"
    assert summary["appuis"] == 2  # deux episodes confirme sur V
    assert summary["closures_established"] == 0
    assert "appui n'est pas une clôture" in summary["note"]
    kinds = summary["kinds"]
    assert kinds.get("retour_reference", 0) >= 1


def test_report_serialization_and_lines():
    seq = ["I", "V7/ii", "ii", "V7", "I"]
    rep = analyze_tonicizations(_c(), seq)
    data = rep.as_dict()
    assert data["summary"]["episodes"] == 1
    assert data["readings"][0]["kind"] == "retour_reference"
    lines = rep.lines()
    assert len(lines) == 1
    assert "V7/ii" in lines[0]
    assert "cloture_non_etablie" in lines[0]


def test_chained_episode_continuation():
    seq = ["V7/V/V", "V7/V", "V", "V7", "I"]
    rep = analyze_tonicizations(_c(), seq)
    # Deux episodes : le premier arrive sur V/V (chaine), le second sur V.
    assert len(rep.readings) == 2
    assert rep.readings[0].episode.status.value == "chained"
    # Le second episode voit un retour (I final).
    assert rep.readings[1].kind is Continuation.RETOUR_REFERENCE
