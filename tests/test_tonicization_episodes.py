"""H05 — épisodes de tonicisation : confirmation, chaîne, déception, interruption."""

from anamu.tonicization.episodes import EpisodeStatus, detect_episodes, find_candidates
from anamu.tonicization.pitch import Key, parse_pitch


def _c() -> Key:
    return Key(parse_pitch("C"), "major")


def test_explicit_secondary_confirmed_arrival():
    seq = ["I", "V7/ii", "ii", "V7", "I"]
    eps = detect_episodes(_c(), seq)
    assert len(eps) == 1
    ep = eps[0]
    assert ep.status is EpisodeStatus.CONFIRMED_ARRIVAL
    assert ep.index == 1
    assert ep.arrival_index == 2
    assert ep.arrival_label == "ii"
    assert ep.claimed
    assert ep.target_label == "ii"
    d = ep.as_dict()
    assert d["status"] == "confirmed_arrival"
    assert d["claimed"] is True


def test_chained_episodes_follow_the_fifths():
    seq = ["V7/V/V", "V7/V", "V", "I"]
    eps = detect_episodes(_c(), seq)
    assert [e.status for e in eps] == [EpisodeStatus.CHAINED, EpisodeStatus.CONFIRMED_ARRIVAL]
    assert eps[0].applied.depth == 2
    assert eps[0].arrival_label == "V7/V"
    assert eps[1].arrival_label == "V"


def test_evaded_arrival_deceptive():
    # V7/V → vi : la cible (V) n'est pas atteinte.
    seq = ["V7/V", "vi", "ii", "V7", "I"]
    eps = detect_episodes(_c(), seq)
    assert len(eps) == 1
    assert eps[0].status is EpisodeStatus.EVADED
    assert eps[0].evaded_to == "vi"
    assert eps[0].arrival_index is None


def test_interrupted_at_end_of_suite():
    seq = ["I", "V7/ii"]
    eps = detect_episodes(_c(), seq)
    assert len(eps) == 1
    assert eps[0].status is EpisodeStatus.INTERRUPTED
    assert eps[0].arrival_index is None


def test_inferred_by_root_chromatic_claimed():
    # VI7 en do = A7 (racine la = quinte de ré) : cible inférée ii, chromatiue.
    seq = ["I", "VI7", "ii", "V7", "I"]
    cands = find_candidates(_c(), seq)
    assert len(cands) == 1
    cand = cands[0]
    assert cand.index == 1
    assert not cand.explicit
    assert cand.claimed
    assert cand.applied.local_target.label() == "ii"


def test_diatonic_false_positive_never_claimed():
    # I lu « V/IV » : le contre-cas historique. Détecté, jamais revendiqué.
    seq = ["I", "IV", "I"]
    assert find_candidates(_c(), seq) == ()
    ambig = find_candidates(_c(), seq, include_ambiguous=True)
    # Les deux « I » de la suite sont lus V/IV en candidat, jamais revendiqués.
    assert [c.index for c in ambig] == [0, 2]
    assert not ambig[0].claimed
    # Les épisodes revendiqués restent vides.
    assert detect_episodes(_c(), seq) == ()
    # Exposés seulement si demandé.
    eps = detect_episodes(_c(), seq, include_ambiguous=True)
    assert len(eps) == 2 and not eps[0].claimed


def test_minor_seventh_not_a_candidate():
    # vi7 (la–do–mi–sol en do) n'est pas une dominante appliquée.
    seq = ["vi7", "ii", "V7", "I"]
    assert find_candidates(_c(), seq) == ()


def test_diatomic_triad_chromatic_is_claimed():
    # II majeur (ré–fa#–la) en do : fa# étranger → V/V revendiqué, inféré.
    seq = ["II", "V", "I"]
    cands = find_candidates(_c(), seq)
    assert len(cands) == 1
    assert cands[0].claimed
    assert cands[0].applied.local_target.label() == "V"


def test_applied_inversion_preserved():
    seq = ["V6/5/ii", "ii", "V7", "I"]
    eps = detect_episodes(_c(), seq)
    assert eps[0].applied.inversion == 1
    assert eps[0].status is EpisodeStatus.CONFIRMED_ARRIVAL