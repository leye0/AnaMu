"""Integration verticale C09 : import/export historique avec pertes declarees."""

from __future__ import annotations

from fractions import Fraction

import pytest

from anamu.application.errors import ValidationFailed
from anamu.integration.adaptateurs import (
    export_legacy,
    import_legacy,
    to_exact,
)


def test_to_exact_fraction_entiere_et_impossible():
    assert to_exact(4) == (Fraction(4, 1), True)
    assert to_exact(0.5) == (Fraction(1, 2), True)
    assert to_exact([3, 8]) == (Fraction(3, 8), True)
    assert to_exact("2/4") == (Fraction(1, 2), True)
    value, exact = to_exact(0.123456789)
    assert exact is False
    assert abs(float(value) - 0.123456789) < 1e-4
    with pytest.raises(ValidationFailed):
        to_exact(object())


def test_import_conserve_identites_et_temps_exacts():
    document, report = import_legacy(
        [
            {"id": "e1", "pitch": 60, "start": 0.0, "dur": 1.0, "voice": "melody"},
            {"id": "e2", "pitch": 64, "start": 1.0, "dur": 0.5, "voice": "melody"},
        ],
        source="exemple.mid",
    )
    events = document.payload["events"]
    assert [e["id"] for e in events] == ["e1", "e2"]
    assert events[0]["start"] == [0, 1] and events[0]["duration"] == [1, 1]
    assert events[1]["duration"] == [1, 2]
    assert events[0]["source"] == "exemple.mid"
    assert report.entrees == 2 and report.produits == 2
    assert report.sens == "import"
    assert report.exact is True
    assert report.pertes_declarees is False


def test_import_rejette_entrees_invalides():
    document, report = import_legacy(
        [
            {"pitch": 999, "start": 0, "dur": 1},
            {"pitch": "C4", "start": 0, "dur": 1},
            {"pitch": 60, "start": -1, "dur": 1},
            "pas-un-dict",
        ],
        source="bad",
    )
    assert document.payload["events"] == []
    assert report.produits == 0
    assert [r.raison for r in report.rejets] == [
        "hauteur invalide",
        "hauteur invalide",
        "temps negatif",
        "evenement non structure",
    ]


def test_import_ne_derive_jamais_la_voix_du_canal_midi():
    document, report = import_legacy(
        [{"pitch": 60, "start": 0, "dur": 1, "channel": 3}],
        source="canal.mid",
    )
    event = document.payload["events"][0]
    assert event["voice"] == "unattributed"
    assert event["source_channel"] == 3
    assert any(p.champ == "voice" and "canal MIDI" in p.raison for p in report.pertes)


def test_import_identite_absente_generate_et_declare():
    document, report = import_legacy([{"pitch": 62, "start": 0, "dur": 1}])
    event = document.payload["events"][0]
    assert event["id"].startswith("cmd-")
    assert event["derived_from"] == "legacy[0]"
    assert any(p.champ == "id" for p in report.pertes)


def test_import_temps_hors_grille_declare():
    document, report = import_legacy([{"pitch": 60, "start": 1 / 7, "dur": 1 / 7}])
    assert report.exact is False
    assert any("grille" in p.raison for p in report.pertes)
    events = document.payload["events"]
    assert events[0]["start"] == [1, 7]


def test_import_meta_tempo_declaree_comme_perte():
    document, report = import_legacy(
        [{"id": "e1", "pitch": 60, "start": 0, "dur": 1}],
        meta={"tempo_bpm": 120, "mesure": "4/4"},
    )
    assert document.payload["meta_unmapped"] == {"tempo_bpm": 120, "mesure": "4/4"}
    assert any(p.champ == "mesure,tempo_bpm" for p in report.pertes)
    assert any("TimeMap" in p.raison for p in report.pertes)


def test_import_champ_inconnu_declare():
    _, report = import_legacy([{"pitch": 60, "start": 0, "dur": 1, "ornament": "mordent"}])
    assert any(p.champ == "ornament" for p in report.pertes)


def test_export_du_canonique_vers_legacy_declare_les_pertes():
    document, import_report = import_legacy(
        [
            {"id": "e1", "pitch": 60, "start": 0.0, "dur": 1.0, "voice": "melody",
             "channel": 2, "articulation": "staccato"},
        ],
        source="x.mid",
    )
    assert any(p.champ == "ornament_articulation" or p.champ == "articulation"
               for p in import_report.pertes)
    events, export_report = export_legacy(document)
    assert len(events) == 1
    legacy = events[0]
    assert legacy["id"] == "e1"
    assert legacy["voice"] == "melody"
    assert legacy["start"] == 0.0 and legacy["dur"] == 1.0
    champs = {p.champ for p in export_report.pertes}
    assert {"clock_id", "source", "source_channel"} <= champs
    assert export_report.sens == "export"


def test_aller_retour_preserve_le_noyau():
    original = [
        {"id": "a", "pitch": 72, "start": 0.5, "dur": 0.25, "voice": "haut"},
        {"id": "b", "pitch": 55, "start": 1.5, "dur": 0.25, "voice": "bas"},
    ]
    document, _ = import_legacy(original)
    back, report = export_legacy(document)
    assert [(e["id"], e["pitch"], e["voice"]) for e in back] == [
        (e["id"], e["pitch"], e["voice"]) for e in original
    ]
    assert [round(e["start"], 6) for e in back] == [e["start"] for e in original]
    assert report.produits == 2


def test_export_document_absent():
    events, report = export_legacy(None)
    assert events == []
    assert report.entrees == 0
    assert any(p.champ == "document" for p in report.pertes)


def test_rapport_serialisable():
    _, report = import_legacy([{"pitch": 60, "start": 0, "dur": 1, "channel": 1}])
    data = report.to_dict()
    assert data["sens"] == "import"
    assert data["pertes_declarees"] is True
    assert isinstance(data["pertes"], list)
    assert data["ticks_par_noire"] == 480