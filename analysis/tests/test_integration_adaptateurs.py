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
    # Graphie absente a la source : inconnue declaree (jamais inferee du MIDI).
    assert any(p.champ == "spelling" for p in report.pertes)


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


# ---------------------------------------------------------------------------
# Pont document canonique -> tonal.Chord (chantier 9, emprunts modaux)
# ---------------------------------------------------------------------------

from anamu.integration.adaptateurs import document_to_tonal_chords  # noqa: E402


def _attaque(pitches, start, prefix):
    return [
        {"id": f"{prefix}{i}", "pitch": p, "start": start, "dur": 1}
        for i, p in enumerate(pitches)
    ]


def _document_c_fm_g7_c():
    events = []
    events += _attaque([60, 64, 67], 0, "c1-")
    events += _attaque([65, 68, 72], 1, "fm-")
    events += _attaque([67, 71, 74, 77], 2, "g7-")
    events += _attaque([60, 64, 67], 3, "c2-")
    document, _ = import_legacy(events, source="synthese-c-fm-g7-c")
    return document


def test_document_to_chords_produit_c_fm_g7_c():
    document = _document_c_fm_g7_c()
    chords, report = document_to_tonal_chords(document)
    assert [str(c) for c in chords] == ["C", "Fm", "G7", "C"]
    assert [c.quality for c in chords] == ["maj", "min", "dom7", "maj"]
    assert report.sens == "document_to_chords"
    assert report.entrees == 13 and report.produits == 4
    assert report.exact is True
    # Graphie de racine faute de contexte partition : perte declaree.
    assert any(p.champ == "spelling" for p in report.pertes)
    # Rapport serialisable dans le style Perte/RapportConversion.
    data = report.to_dict()
    assert data["sens"] == "document_to_chords"
    assert data["produits"] == 4
    assert data["pertes_declarees"] is True
    assert isinstance(data["pertes"], list)


def test_document_to_chords_onset_non_exact_declare_et_saute():
    """Ensemble {0,1,2} sans correspondance exacte : declare avec son
    instant, absent de la sequence, aucune exception."""
    events = []
    events += _attaque([60, 64, 67], 0, "c-")
    events += _attaque([60, 61, 62], 1, "bad-")
    events += _attaque([60, 64, 67], 2, "c2-")
    document, _ = import_legacy(events, source="onset-invalide")
    chords, report = document_to_tonal_chords(document)
    assert [str(c) for c in chords] == ["C", "C"]
    assert report.exact is False
    assert any(
        p.champ == "onset" and "1/1" in p.raison and "sans correspondance exacte" in p.raison
        for p in report.pertes
    )


def test_document_to_chords_onset_trop_petit_declare_et_saute():
    """Une note seule (< 3 classes) : declare avec son instant, sautee."""
    events = []
    events += _attaque([60, 64, 67], 0, "c-")
    events += _attaque([60], 1, "solo-")
    document, _ = import_legacy(events, source="onset-petit")
    chords, report = document_to_tonal_chords(document)
    assert [str(c) for c in chords] == ["C"]
    assert any(
        p.champ == "onset" and "1/1" in p.raison and "trop petit" in p.raison
        for p in report.pertes
    )


def test_document_to_chords_dim7_symetrique_ambigu_saute():
    """{0,3,6,9} : quatre racines exactes — declare ambigu, jamais force."""
    document, _ = import_legacy(_attaque([60, 63, 66, 69], 0, "dim7-"), source="dim7")
    chords, report = document_to_tonal_chords(document)
    assert chords == []
    assert report.produits == 0
    assert any(
        p.champ == "onset" and "ambigu" in p.raison and "0/1" in p.raison
        and "dim7" in p.raison
        for p in report.pertes
    )


def test_document_to_chords_triade_augmentee_ambigu_saute():
    """{0,4,8} : trois racines exactes — meme refus deterministe."""
    document, _ = import_legacy(_attaque([60, 64, 68], 0, "aug-"), source="aug")
    chords, report = document_to_tonal_chords(document)
    assert chords == []
    assert any(p.champ == "onset" and "ambigu" in p.raison for p in report.pertes)


def test_document_to_chords_document_vide():
    document, _ = import_legacy([], source="vide")
    chords, report = document_to_tonal_chords(document)
    assert chords == []
    assert report.entrees == 0 and report.produits == 0
    assert report.pertes_declarees is True
    assert any("sans evenements" in p.raison for p in report.pertes)


def test_document_to_chords_deterministe():
    """Meme document -> meme sequence ordonnee par instant d'attaque ;
    l'ordre des evenements dans le document ne change rien."""
    document = _document_c_fm_g7_c()
    first, _ = document_to_tonal_chords(document)
    second, _ = document_to_tonal_chords(document)
    assert [str(c) for c in first] == [str(c) for c in second] == ["C", "Fm", "G7", "C"]

    events = []
    events += _attaque([60, 64, 67], 0, "c1-")
    events += _attaque([65, 68, 72], 1, "fm-")
    events += _attaque([67, 71, 74, 77], 2, "g7-")
    events += _attaque([60, 64, 67], 3, "c2-")
    reversed_document, _ = import_legacy(list(reversed(events)), source="inverse")
    reversed_chords, _ = document_to_tonal_chords(reversed_document)
    assert [str(c) for c in reversed_chords] == ["C", "Fm", "G7", "C"]


def test_document_to_chords_notes_non_simultanees_ne_forment_pas_un_accord():
    """Trois notes attaquees a des instants distincts ne sont pas un accord :
    chaque onset mono-note est declare trop petit et saute."""
    events = []
    events += _attaque([60], 0, "n0-")
    events += _attaque([64], 1, "n1-")
    events += _attaque([67], 2, "n2-")
    document, _ = import_legacy(events, source="arpege")
    chords, report = document_to_tonal_chords(document)
    assert chords == []
    assert sum(1 for p in report.pertes if p.champ == "onset") == 3