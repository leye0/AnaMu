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
    bass_view_for_window,
    direct_witnesses_from_report,
    inventory_midi_arpeggios,
    inventory_midi_direct_witnesses,
    observed_basses_from_slices,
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


class TestBasseObserveeH11f:
    """H11.f : basse observée par fenêtre, distincte des lectures/endossement."""

    def test_muth251_basse_observee_des_evenements(self) -> None:
        report = analyze_midi_file(MUTH251_MID)
        assert len(report.basses) == 1
        view = report.basses[0]
        # Basse observée de la première tranche : C3 (48), issue des événements.
        assert view.observed_bass.known
        assert view.observed_bass.pitch is not None
        assert view.observed_bass.pitch.full_name == "C3"
        assert view.observed_bass.pc == 0
        assert view.observed_bass.midi == 48
        assert view.observed_bass.source == "slice"
        assert view.observed_bass.event_ids  # identités d'événements actifs
        # Corroboration ligne de grave sixfour (sans duplication de primitive).
        assert view.observed_bass.bass_line_pitch == "C3"
        assert view.observed_bass.trace_notes
        # Distincte des trois lectures candidates : membership seulement.
        assert view.candidate_roots == (0, 4, 8)
        assert view.bass_pc == 0
        assert view.bass_in_candidates is True
        # Racine endossée par graphie conventionnelle, présentée séparément.
        assert view.endorsed_roots == (0,)
        assert view.endorsed_by == "C-E-G#"
        assert view.bass_endorsed is True
        # Sérialisation : plans séparés dans le JSON du rapport.
        payload = report.to_dict()
        assert payload["basses"][0]["observed_bass"]["pitch"] == "C3"
        assert payload["basses"][0]["observed_bass"]["pc"] == 0
        assert payload["basses"][0]["candidate_roots"] == [0, 4, 8]
        assert payload["windows_with_bass"][0]["observed_bass"]["midi"] == 48
        assert "basse observée" in payload["bass_notes"]
        json.dumps(payload)

    def test_basse_inconnue_explicite_sans_tranche(self) -> None:
        """Aucune note grave identifiable : inconnue explicite, pas de racine fabriquée."""
        window = analyze_sequence(((0, 4, 8), (0, 4, 7)))[0]
        observed = observed_basses_from_slices((), ((0, 4, 8),), events=())
        assert observed[0].pitch is None
        assert observed[0].pc is None
        assert observed[0].midi is None
        assert observed[0].source == "unknown"
        view = bass_view_for_window(window, observed[0])
        assert view.bass_pc is None
        assert view.bass_in_candidates is False
        assert view.candidate_roots == (0, 4, 8)  # candidates inchangées
        payload = view.to_dict()
        assert payload["observed_bass"]["status"] == "unknown"
        assert payload["observed_bass"]["pitch"] is None
        assert payload["observed_bass"]["pc"] is None
        assert "inconnue" in payload["note"]
        assert "fabriquée" in payload["note"]

    def test_rapport_distigue_basse_endossee_et_arrivee(self) -> None:
        """Basse observée ≠ racine endossée ≠ arrivée observée : trois plans."""
        report = analyze_midi_file(MUTH251_MID)
        view = report.basses[0]
        payload = report.to_dict()
        win = payload["windows"][0]
        # Arrivée observée : lecture 0 différée (offset 2) vers C majeur.
        by_root = {r["root"]: r for r in win["readings"]}
        later = by_root[0]["later_arrivals"]
        assert len(later) == 1
        assert later[0]["basis"] == "later_collection_only"
        assert later[0]["offset"] == 2
        assert later[0]["observed"] == [0, 4, 7]
        # La basse observée n'impose pas la lecture : les 3 racines restent.
        assert [r["root"] for r in win["readings"]] == [0, 4, 8]
        assert view.candidate_roots == (0, 4, 8)
        # Endossement conventionnel séparé (statut convention, jamais source).
        assert view.endorsed_roots == (0,)
        assert payload["basses"][0]["spelling_status"] == "convention"
        assert payload["windows_with_bass"][0]["endorsed_roots"] == [0]
        # Note du rapport nommant les trois plans distinctement.
        assert "endossée" in payload["bass_notes"]
        assert "arrivées observées" in payload["bass_notes"]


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


def _note(midi, onset, duration=480, track=0, channel=0, tag=""):
    return {
        "id": tag,
        "track": track,
        "channel": channel,
        "midi_key": midi,
        "onset_tick": onset,
        "release_tick": onset + duration,
    }


class TestArpegesAugmentes:
    """H11.f : collections augmentées arpégées, attaques non simultanées."""

    def test_arpege_melodique_jamais_simultane(self):
        """C5-E5-G#5 successifs : segment mélodique, lectures 0/4/8, aucun window."""
        notes = (
            _note(72, 0, tag="c"),
            _note(76, 240, tag="e"),
            _note(80, 480, tag="g"),
        )
        report = analyze_midi_notes(notes, path="mel.mid", ppq=480)
        # Aucune tranche simultanée {0,4,8} : pas de fenêtre analyze_sequence.
        assert report.windows == ()
        assert len(report.arpeggio_segments) == 1
        seg = report.arpeggio_segments[0]
        assert seg.form == "melodic"
        assert seg.path == "mel.mid"
        assert seg.collection == (0, 4, 8)
        assert seg.notes == ("C5", "E5", "G#5")
        assert [str(o) for o in seg.onsets] == ["0", "240", "480"]
        assert seg.event_ids == ("c", "e", "g")
        assert seg.roots == (0, 4, 8)
        assert seg.simultaneous is False
        # Destinations exposées, aucune arrivée inventée.
        for reading in seg.readings:
            assert len(reading.destinations) == 4
            assert reading.direct == ()
            assert reading.later == ()
        json.dumps(report.to_dict(), ensure_ascii=False)

    def test_arpege_melodique_ordre_inverse_conserve(self):
        notes = (
            _note(80, 0, tag="g"),
            _note(76, 480, tag="e"),
            _note(72, 960, tag="c"),
        )
        report = analyze_midi_notes(notes, path="mel2.mid", ppq=480)
        assert len(report.arpeggio_segments) == 1
        seg = report.arpeggio_segments[0]
        assert seg.notes == ("G#5", "E5", "C5")
        assert [str(o) for o in seg.onsets] == ["0", "480", "960"]
        assert seg.collection == (0, 4, 8)

    def test_attaque_groupee_deux_classes_coupe_accumulation(self):
        """Deux classes au même temps : pas d'accumulation mélodique ici."""
        notes = (
            _note(72, 0, tag="c"),
            _note(76, 0, tag="e"),
            _note(80, 480, tag="g"),
        )
        report = analyze_midi_notes(notes, path="mini.mid", ppq=480)
        assert report.arpeggio_segments == ()

    def test_flux_distincts_ne_se_melangent_pas(self):
        notes = (
            _note(72, 0, track=0, tag="c"),
            _note(76, 240, track=1, tag="e"),
            _note(80, 480, track=0, tag="g"),
        )
        report = analyze_midi_notes(notes, path="mini.mid", ppq=480)
        assert report.arpeggio_segments == ()

    def test_arpege_de_basse_sur_triade_exacte(self):
        """Basse C3-E3-G#3 sur tranches complètes {0,4,8} : forme basse."""
        def chord(onset, bass, others, tag):
            return [_note(bass, onset, tag=f"{tag}b")] + [
                _note(m, onset, tag=f"{tag}{i}") for i, m in enumerate(others)
            ]

        notes = tuple(
            chord(0, 48, [64, 68], "a")
            + chord(480, 52, [60, 68], "b")
            + chord(960, 56, [60, 64], "c")
        )
        report = analyze_midi_notes(notes, path="bass.mid", ppq=480)
        bass_segs = [s for s in report.arpeggio_segments if s.form == "bass"]
        assert len(bass_segs) == 1
        seg = bass_segs[0]
        assert seg.collection == (0, 4, 8)
        assert seg.notes == ("C3", "E3", "G#3")
        assert [str(o) for o in seg.onsets] == ["0", "480", "960"]
        assert seg.roots == (0, 4, 8)
        # Chaque tranche porte déjà la collection complète : simultané signalé,
        # et la fenêtre analyze_sequence reste distincte (non fusionnée).
        assert seg.simultaneous is True
        assert report.windows

    def test_simultane_seul_pas_d_arpege_melodique(self):
        """Accord simultané {0,4,8} : fenêtre, aucun segment mélodique inventé."""
        notes = (
            _note(48, 0, tag="c"),
            _note(52, 0, tag="e"),
            _note(56, 0, tag="g"),
        )
        report = analyze_midi_notes(notes, path="sim.mid", ppq=480)
        assert report.windows
        assert report.arpeggio_segments == ()

    def test_reel_et112_arpege_jamais_simultane(self):
        """ET-112 réel : C5-E5-G#5 mélodiques sur accord tenu, zéro fenêtre."""
        path = REPO_ROOT / "docs" / "courses" / "berklee" / "ET-112" / "exemple.mid"
        report = analyze_midi_file(path)
        assert report.windows == ()
        hits = [s for s in report.arpeggio_segments if s.collection == (0, 4, 8)]
        assert hits
        first = hits[0]
        assert first.form == "melodic"
        assert first.path == str(path)
        assert first.notes == ("C5", "E5", "G#5")
        assert [str(o) for o in first.onsets] == ["3120", "3360", "3600"]
        assert first.roots == (0, 4, 8)
        assert first.simultaneous is False

    def test_reel_muth251_simultane_sans_arpege(self):
        """MUTH-251 réel : fenêtre simultanée, zéro segment arpégié."""
        report = analyze_midi_file(MUTH251_MID)
        assert report.has_augmented_window
        assert report.arpeggio_segments == ()

    def test_inventaire_borne_documente_chaque_fichier(self):
        """Inventaire borné : chaque fichier listé, zéro documenté."""
        paths = [
            MUTH251_MID,
            REPO_ROOT / "docs" / "courses" / "berklee" / "ET-112" / "exemple.mid",
        ]
        inventory = inventory_midi_arpeggios(paths)
        assert inventory["file_count"] == 2
        assert inventory["files_searched"] == [str(p) for p in paths]
        by_name = {Path(f["path"]).name + "@" + Path(f["path"]).parent.name: f for f in inventory["files"]}
        muth = by_name["exemple.mid@MUTH-251"]
        assert muth["arpeggio_count"] == 0
        assert muth["window_count"] == 1
        et112 = by_name["exemple.mid@ET-112"]
        assert et112["arpeggio_count"] >= 2
        assert et112["window_count"] == 0
        json.dumps(inventory, ensure_ascii=False)


if __name__ == "__main__":
    raise SystemExit(pytest.main([__file__, "-q"]))

class TestTemoinDirectH11c:
    """H11.c : fenêtre directe sur MIDI réel, ou absence documentée bornée."""

    def test_muth251_toujours_differee_sans_directe(self) -> None:
        report = analyze_midi_file(MUTH251_MID)
        assert len(report.windows) == 1
        assert report.window_onsets == (("0",),)
        assert direct_witnesses_from_report(report) == []
        for reading in report.windows[0].readings:
            assert reading.direct == ()
        assert sum(len(r.later) for r in report.windows[0].readings) == 1
        assert json.loads(json.dumps(report.to_dict()))["window_onsets"] == [["0"]]

    def test_inventaire_borne_liste_chaque_fichier_zero_inclus(self) -> None:
        paths = [
            MUTH251_MID,
            REPO_ROOT / "docs" / "courses" / "berklee" / "ET-112" / "exemple.mid",
        ]
        inv = inventory_midi_direct_witnesses(paths)
        assert inv["file_count"] == 2
        assert inv["files_searched"] == [str(p) for p in paths]
        assert [f["window_count"] for f in inv["files"]] == [1, 0]
        assert inv["total_windows"] == 1
        assert inv["total_direct_arrivals"] == 0
        assert inv["has_direct_witness"] is False
        assert inv["h11c_promoted"] is False
        assert "aucun témoin direct" in inv["result"]
        assert "H11.c non promue" in inv["result"]
        json.dumps(inv, ensure_ascii=False)

    def test_temoin_direct_reel_opera_cite_complet(self) -> None:
        path = REPO_ROOT / "corpus/opera/items/handel-giulio-bddsesto/score.mid"
        report = analyze_midi_file(path)
        witnesses = direct_witnesses_from_report(report)
        assert witnesses
        w = witnesses[0]
        assert w["path"] == str(path)
        assert w["collection"] == [0, 4, 8]
        assert w["attack_ticks"] == ["62400"]
        assert w["basis"] == "direct_collection"
        assert w["offset"] == 1
        assert w["destination_root"] == 0
        assert w["destination_mode"] == "major"
        assert w["observed"] == [0, 4, 7]
        inv = inventory_midi_direct_witnesses([path])
        assert inv["has_direct_witness"] is True
        assert inv["h11c_promoted"] is False
        assert inv["files"][0]["window_count"] >= 1
        assert inv["files"][0]["direct_arrival_count"] >= 1
        json.dumps(inv, ensure_ascii=False)
