"""Inventaire MIDI réel H11 : adaptateur ``augmented_midi`` sur fichiers réels.

Branchement de ``analyze_sequence`` sur ``docs/courses/mcgill/MUTH-251/
exemple.mid`` lu par événements (``anamu_analysis.midi_io.read_midi``,
mido), sans constante codée en dur dans le chemin d'extraction.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from anamu.harmony.augmented import (
    MUTH251_WINDOW,
    ArrivalBasis,
    DestinationKind,
    TargetMode,
    analyze_sequence,
)
from anamu.harmony.augmented_midi import (
    AugmentedMidiStatus,
    analyze_midi_file,
    analyze_midi_notes,
)

REPO_ROOT = Path(__file__).resolve().parents[1]
MUTH251_MID = REPO_ROOT / "docs" / "courses" / "mcgill" / "MUTH-251" / "exemple.mid"
ADAPTER_SRC = (
    REPO_ROOT / "analysis" / "anamu" / "harmony" / "augmented_midi.py"
)

EXPECTED_WINDOW_SEQUENCE = ((0, 4, 8), (11, 2, 5, 8), (0, 4, 7))


def _reading_c_sans_arrivee_directe(report) -> None:
    window = report.windows[0]
    assert window.collection == (0, 4, 8)
    by_root = {r.root: r for r in window.readings}
    assert set(by_root) == {0, 4, 8}
    # B°7 (11,2,5,8) n'est pas triadique : aucune arrivee directe, quelle que
    # soit la lecture de fondamentale.
    for reading in window.readings:
        assert reading.direct == ()
    # C majeur seulement en arrivee differee (offset 2) pour la lecture 0.
    later = by_root[0].later
    assert len(later) == 1
    arrival = later[0]
    assert arrival.basis is ArrivalBasis.LATER
    assert arrival.offset == 2
    assert arrival.observed == (0, 4, 7)
    dest = arrival.destination
    assert dest.kind is DestinationKind.AUGMENTED_FIFTH_DOWN
    assert dest.target_root == 0
    assert dest.target_mode is TargetMode.MAJOR
    assert dest.target_pcs == (0, 4, 7)
    # Les lectures 4 et 8 restent sans arrivee : contraste expose, non tranche.
    for root in (4, 8):
        assert by_root[root].later == ()


class TestMuth251Reel:
    def test_fichier_present(self) -> None:
        assert MUTH251_MID.is_file()

    def test_extraction_depuis_exemple_mid(self) -> None:
        report = analyze_midi_file(MUTH251_MID)
        assert report.status is AugmentedMidiStatus.OK
        assert report.ppq == 480
        assert report.note_count == 22
        assert report.event_count == 22
        assert report.slice_count == 5
        assert report.has_augmented_window
        # Collections dedouites des notes sonnantes, basses observees d'abord.
        assert report.collections == (
            (0, 4, 8),
            (11, 2, 5, 8),
            (0, 4, 7),
            (7, 2, 5, 11),
            (0, 4, 7),
        )
        assert report.window_sequence == EXPECTED_WINDOW_SEQUENCE
        assert len(report.windows) == 1
        _reading_c_sans_arrivee_directe(report)
        json.dumps(report.to_dict())

    def test_fenetre_lue_egale_fenetre_historique_comme_analyse(self) -> None:
        """La sequence lue reproduit la fenetre H11 par les evenements seuls.

        La constante codee en dur reste un cas de test de ``augmented`` ;
        l'egalite prouve la lecture MIDI, elle ne la remplace pas.
        """
        report = analyze_midi_file(MUTH251_MID)
        assert report.window_sequence == MUTH251_WINDOW
        assert analyze_sequence(report.window_sequence) == analyze_sequence(MUTH251_WINDOW)

    def test_chemin_extraction_sans_constante_codee_en_dur(self) -> None:
        source = ADAPTER_SRC.read_text(encoding="utf-8")
        assert "MUTH251_WINDOW" not in source
        assert "(0, 4, 8)" not in source
        assert "(11, 2, 5, 8)" not in source


class TestIllisibleEtSansTriade:
    def test_fichier_invalide_rapporte_sans_fenetre(self, tmp_path: Path) -> None:
        bad = tmp_path / "pas-un-midi.mid"
        bad.write_bytes(b"ceci n'est pas un fichier MIDI")
        report = analyze_midi_file(bad)
        assert report.status is AugmentedMidiStatus.UNREADABLE
        assert report.collections == ()
        assert report.windows == ()
        assert report.window_sequence == ()
        assert report.errors
        assert "illisible" in report.errors[0]

    def test_fichier_absent_rapporte_sans_fenetre(self, tmp_path: Path) -> None:
        report = analyze_midi_file(tmp_path / "absent.mid")
        assert report.status is AugmentedMidiStatus.UNREADABLE
        assert report.windows == ()
        assert report.errors
        assert "introuvable" in report.errors[0]

    def test_notes_vides_rapporte_sans_fenetre(self) -> None:
        report = analyze_midi_notes(())
        assert report.status is AugmentedMidiStatus.NO_NOTES
        assert report.windows == ()
        assert report.errors

    def test_notes_sans_fin_rapporte_sans_fenetre(self) -> None:
        """Attaques sans liberation : exclues, aucune fin inventee."""
        notes = (
            {"id": "x1", "track": 0, "channel": 0, "midi_key": 60,
             "onset_tick": 0, "release_tick": None},
            {"id": "x2", "track": 0, "channel": 0, "midi_key": 64,
             "onset_tick": 0, "release_tick": None},
            {"id": "x3", "track": 0, "channel": 0, "midi_key": 68,
             "onset_tick": 0, "release_tick": None},
        )
        report = analyze_midi_notes(notes)
        assert report.status is AugmentedMidiStatus.NO_NOTES
        assert report.event_count == 0
        assert report.windows == ()
        assert report.errors

    def test_sans_triade_augmentee_rapporte_sans_fenetre(self) -> None:
        """C majeur suivi de F majeur lus reellement : statut declare, rien fabrique."""
        def chord(midis, onset, tag):
            return [
                {"id": f"{tag}-{i}", "track": 0, "channel": 0, "midi_key": m,
                 "onset_tick": onset, "release_tick": onset + 480}
                for i, m in enumerate(midis)
            ]

        notes = chord([60, 64, 67], 0, "c") + chord([65, 69, 72], 480, "f")
        report = analyze_midi_notes(tuple(notes), path="mini.mid", ppq=480)
        assert report.status is AugmentedMidiStatus.NO_AUGMENTED_TRIAD
        # Basse d'abord : C (0,4,7), puis F (5, puis 0 et 9 croissants).
        assert report.collections == ((0, 4, 7), (5, 0, 9))
        assert report.windows == ()
        assert report.window_sequence == ()
        assert report.errors
        assert "augmentée" in report.errors[0]


if __name__ == "__main__":
    raise SystemExit(pytest.main([__file__, "-q"]))
