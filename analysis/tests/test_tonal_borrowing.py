"""Tests unitaires — catalogue d'échange majeur/mineur (H09, lot L1)."""

from __future__ import annotations

from anamu.tonal.borrowing import (
    EXCHANGE_SOURCES,
    home_variant_modes,
    exchange_catalog,
    is_home_explained,
)

C_MAJOR = 0
C_MINOR_MODE = "natural_minor"


def test_home_variant_modes():
    assert home_variant_modes("major") == ("ionian",)
    assert home_variant_modes("ionian") == ("ionian",)
    assert home_variant_modes("natural_minor") == (
        "aeolian",
        "harmonic_minor",
        "melodic_minor",
    )
    assert home_variant_modes("harmonic_minor") == (
        "aeolian",
        "harmonic_minor",
        "melodic_minor",
    )
    assert home_variant_modes("dorian") == ("dorian",)


def test_exchange_sources_are_same_tonic_modes():
    assert set(EXCHANGE_SOURCES) >= {"aeolian", "ionian", "dorian", "phrygian"}


def test_catalog_c_major_historical_windows():
    """Fenêtres attestées H09 : Fm (iv) et Ab (bVI) en contexte candidat de do majeur."""
    catalog = exchange_catalog(C_MAJOR, "major")
    iv = catalog.find(5, "min")
    assert len(iv) == 1
    assert iv[0].label == "iv"
    assert "aeolian" in iv[0].source_modes
    assert iv[0].family == "major_minor"
    bvi = catalog.find(8, "maj")
    assert len(bvi) == 1
    assert bvi[0].label == "bVI"
    assert bvi[0].family == "major_minor"


def test_catalog_c_major_other_borrowed_degrees():
    """Élargissement aux autres degrés empruntés de l'échange majeur/mineur."""
    catalog = exchange_catalog(C_MAJOR, "major")
    labels = catalog.labels
    for expected in ("i", "ii°", "iiø7", "bIII", "iv", "v", "bVI", "bVII"):
        assert expected in labels, expected
    families = {e.label: e.family for e in catalog.entries}
    for major_minor in ("i", "bIII", "iv", "v", "bVI", "bVII"):
        assert families[major_minor] == "major_minor"
    assert families["bII"] == "modal"  # napolitaine : emprunt phrygien
    assert "bII" in labels


def test_catalog_c_major_sevenths():
    catalog = exchange_catalog(C_MAJOR, "major")
    labels = catalog.labels
    assert "iv7" in labels
    assert "i7" in labels
    assert "bVIImaj7" in labels or "bVII7" in labels


def test_catalog_excludes_home_diatonic_identities():
    """Rien de diatonique du centre ne figure au catalogue des emprunts."""
    catalog = exchange_catalog(C_MAJOR, "major")
    labels = catalog.labels
    for diatonic in ("I", "ii", "iii", "IV", "V", "vi", "V7", "ii7", "IVmaj7"):
        assert diatonic not in labels, diatonic


def test_home_explained_major():
    assert is_home_explained("C", C_MAJOR, "major")
    assert is_home_explained("G7", C_MAJOR, "major")
    assert is_home_explained("Dm7", C_MAJOR, "major")
    assert not is_home_explained("Fm", C_MAJOR, "major")
    assert not is_home_explained("Ab", C_MAJOR, "major")
    assert not is_home_explained("Cm", C_MAJOR, "major")


def test_home_explained_minor_variants():
    """Les degrés variables du mineur (H08) ne sont pas des emprunts."""
    assert is_home_explained("G7", C_MAJOR, C_MINOR_MODE)  # V du mineur harmonique
    assert is_home_explained("Bdim", C_MAJOR, C_MINOR_MODE)  # vii° du mineur harmonique
    assert is_home_explained("Dm", C_MAJOR, C_MINOR_MODE)  # ii du mineur mélodique
    assert is_home_explained("F", C_MAJOR, C_MINOR_MODE)  # IV du mineur mélodique
    assert is_home_explained("Ab", C_MAJOR, C_MINOR_MODE)  # bVI du mineur naturel


def test_catalog_c_minor_exchange():
    """Échange majeur/mineur côté mineur : accords du majeur parallèle."""
    catalog = exchange_catalog(C_MAJOR, C_MINOR_MODE)
    labels = catalog.labels
    assert "I" in labels  # tonique majeure parallèle
    assert "II" in labels or "II7" in labels
    assert "iii" in labels
    families = {e.label: e.family for e in catalog.entries}
    assert families["I"] == "major_minor"
    for excluded in ("V", "V7", "vii°", "ii", "IV"):
        assert excluded not in labels, excluded


def test_find_returns_entries_for_unknown_identity():
    catalog = exchange_catalog(C_MAJOR, "major")
    assert catalog.find(1, "min") == ()  # C#m : hors catalogue de do
    assert catalog.find(5, "maj") == ()  # F majeur = IV diatonique


def test_catalog_as_dict_and_determinism():
    first = exchange_catalog(C_MAJOR, "major")
    second = exchange_catalog(C_MAJOR, "major")
    assert first == second
    payload = first.as_dict()
    assert payload["home"] == "0/ionian"
    assert isinstance(payload["entries"], list)
    assert payload["entries"], "le catalogue de do majeur n'est pas vide"

# ---------------------------------------------------------------------------
# L2 — distinction inflexion / appliquée / emprunt / modulation
# ---------------------------------------------------------------------------

from anamu.tonal.borrowing import (  # noqa: E402
    Phenomenon,
    classify_chord,
)


def test_borrowing_iv_fm_historical_window():
    """Fenêtre attestée H09 : C–Fm–G7–C, Fm = iv emprunté, soutenu."""
    events = classify_chord("Fm", C_MAJOR, "major", previous="C", following="G7")
    borrowing = events.of(Phenomenon.BORROWING)
    assert len(borrowing) == 1
    assert borrowing[0].label == "iv"
    assert borrowing[0].status == "supported"
    assert any("aeolian" in e for e in borrowing[0].evidence)
    assert events.primary is not None
    assert events.primary.phenomenon == "borrowing"


def test_borrowing_bvi_historical_window():
    """Fenêtre attestée H09 : Ab = bVI en contexte candidat de do majeur."""
    events = classify_chord("Ab", C_MAJOR, "major", previous="C", following="D")
    borrowing = events.of(Phenomenon.BORROWING)
    assert borrowing[0].label == "bVI"
    assert borrowing[0].status == "supported"
    assert borrowing[0].note == "emprunt major_minor"


def test_borrowing_other_degrees_are_recognized():
    for symbol, label in (("Cm", "i"), ("Eb", "bIII"), ("Gm", "v"), ("Bb", "bVII"), ("Db", "bII")):
        events = classify_chord(symbol, C_MAJOR, "major", previous="C", following="C")
        borrowing = events.of(Phenomenon.BORROWING)
        assert borrowing, symbol
        assert borrowing[0].label == label, symbol
        assert borrowing[0].status == "supported", symbol


def test_diatonic_chord_is_not_a_borrowing():
    events = classify_chord("G7", C_MAJOR, "major", previous="C", following="C")
    assert events.of(Phenomenon.BORROWING) == ()
    assert events.primary.phenomenon == "diatonic"


def test_minor_home_variant_is_not_a_borrowing():
    """G7 en do mineur : V du mineur harmonique (H08), pas un emprunt au majeur."""
    events = classify_chord("G7", C_MAJOR, "natural_minor", previous="Cm", following="Cm")
    assert events.of(Phenomenon.BORROWING) == ()
    primary = events.primary
    assert primary.phenomenon == "diatonic"
    assert any("harmonic_minor" in e or "variante" in e for e in primary.evidence)


def test_applied_with_arrival_is_supported():
    """C–Ab–D–G–C (CM-212) : D = V/V avec arrivée observée sur G."""
    events = classify_chord("D", C_MAJOR, "major", previous="Ab", following="G")
    applied = events.of(Phenomenon.APPLIED)
    assert applied
    assert applied[0].status == "supported"
    assert applied[0].target_degree == 5
    assert applied[0].target_pc == 7
    assert any("arrivée observée" in e for e in applied[0].evidence)
    # lecture concurrente d'emprunt modal conservée (II de lydien)
    assert events.of(Phenomenon.BORROWING)


def test_applied_without_arrival_stays_candidate():
    events = classify_chord("D7", C_MAJOR, "major", previous="C", following="C")
    applied = events.of(Phenomenon.APPLIED)
    assert applied
    assert applied[0].status == "candidate"
    assert any("arrivée non observée" in e for e in applied[0].evidence)


def test_applied_never_declares_modulation():
    events = classify_chord("A7", C_MAJOR, "major", previous="C", following="Dm")
    applied = events.of(Phenomenon.APPLIED)
    assert applied[0].status == "supported"
    assert applied[0].target_degree == 2
    assert "n'installe pas de nouveau centre" in applied[0].note
    assert events.of(Phenomenon.MODULATION) == ()


def test_inflexion_single_tone_alteration():
    """C+ entre C et Am : altération d'une seule hauteur, pas un emprunt."""
    events = classify_chord("Caug", C_MAJOR, "major", previous="C", following="Am")
    inflexion = events.of(Phenomenon.INFLEXION)
    assert inflexion
    assert inflexion[0].status == "supported"
    assert any("seule hauteur altérée" in e for e in inflexion[0].evidence)
    assert events.of(Phenomenon.BORROWING) == ()


def test_inflexion_without_neighbors_is_candidate():
    events = classify_chord("Caug", C_MAJOR, "major")
    inflexion = events.of(Phenomenon.INFLEXION)
    assert inflexion[0].status == "candidate"


def test_neapolitan_borrowing_in_minor():
    """D♭ en do mineur : napolitaine (emprunt phrygien), pas une gamme forcée."""
    events = classify_chord("Db", C_MAJOR, "natural_minor", previous="Ab", following="G7")
    borrowing = events.of(Phenomenon.BORROWING)
    assert borrowing
    assert borrowing[0].label == "bII"
    assert "phrygian" in borrowing[0].source_modes
    assert events.of(Phenomenon.MODULATION) == ()


def test_modulation_requires_foreign_region():
    """Sans région étrangère observée, aucune lecture modulation."""
    events = classify_chord("Bm", C_MAJOR, "major", previous="C", following="G")
    assert events.of(Phenomenon.MODULATION) == ()


def test_modulation_with_supported_region():
    events = classify_chord(
        "Bm",
        C_MAJOR,
        "major",
        following="G",
        foreign_region=((7, "major"), "supported"),
    )
    modulation = events.of(Phenomenon.MODULATION)
    assert modulation
    assert modulation[0].status == "supported"
    assert events.primary.phenomenon == "modulation"


def test_undetermined_when_nothing_matches():
    events = classify_chord("F#m", C_MAJOR, "major", previous="C", following="C")
    assert events.primary.phenomenon == "undetermined"
    assert events.primary.status == "inconclusive"
    assert events.of(Phenomenon.BORROWING) == ()
    assert events.of(Phenomenon.APPLIED) == ()
    assert events.of(Phenomenon.INFLEXION) == ()


def test_unsupported_home_keeps_borrowing_as_candidate():
    events = classify_chord("Fm", C_MAJOR, "major", home_supported=False)
    borrowing = events.of(Phenomenon.BORROWING)
    assert borrowing[0].status == "candidate"
    assert any("non soutenu" in e for e in borrowing[0].evidence)


# ---------------------------------------------------------------------------
# L3 — analyse de progression, rapport, contre-cas
# ---------------------------------------------------------------------------

from anamu.tonal.borrowing import analyze_borrowings  # noqa: E402


def test_analyze_empty_is_no_data():
    report = analyze_borrowings([])
    assert report.no_data
    assert report.summary() == "aucune donnée"


def test_analyze_historical_iv_window():
    """MTE-12042 : C–Fm–G7–C, fenêtre d'emprunt iv sans modulation."""
    report = analyze_borrowings(["C", "Fm", "G7", "C"], C_MAJOR, "major")
    assert report.home_name == "0/ionian"
    counts = report.counts()
    assert counts.get("borrowing") == 1
    assert counts.get("modulation", 0) == 0
    borrowings = report.borrowings()
    assert borrowings[0].symbol == "Fm"
    assert borrowings[0].of(Phenomenon.BORROWING)[0].label == "iv"
    assert borrowings[0].of(Phenomenon.BORROWING)[0].status == "supported"


def test_analyze_historical_cm212_window():
    """CM-212 : C–Ab–D–G–C — bVI emprunté, D appliquée V/V, aucun centre imposé."""
    report = analyze_borrowings(["C", "Ab", "D", "G", "C"], C_MAJOR, "major")
    counts = report.counts()
    assert counts.get("borrowing", 0) >= 1
    assert counts.get("applied", 0) >= 1
    assert counts.get("modulation", 0) == 0
    d_event = next(e for e in report.events if e.symbol == "D")
    assert d_event.of(Phenomenon.APPLIED)[0].status == "supported"
    assert d_event.of(Phenomenon.APPLIED)[0].target_pc == 7


def test_analyze_minor_home_counts_no_borrowings():
    """Do mineur : G7 et Ab expliqués par les variantes — pas d'emprunt."""
    report = analyze_borrowings(["Cm", "Ab", "G7", "Cm"], C_MAJOR, "natural_minor")
    assert report.counts().get("borrowing", 0) == 0
    assert report.counts().get("diatonic", 0) == 4


def test_analyze_diatonic_only_has_no_borrowings():
    report = analyze_borrowings(["C", "Am", "F", "G7", "C"], C_MAJOR, "major")
    assert report.counts().get("borrowing", 0) == 0
    assert report.counts().get("undetermined", 0) == 0


def test_analyze_without_declared_home_uses_context():
    report = analyze_borrowings(["C", "Fm", "G7", "C"])
    assert report.home_tonic == C_MAJOR
    assert report.home_mode == "ionian"
    assert report.counts().get("borrowing") == 1


def test_analyze_indecis_context_forces_nothing():
    """C–G se lit dans deux centres : aucun centre imposé, aucun emprunt fabriqué."""
    report = analyze_borrowings(["C", "G"])
    assert report.home_tonic is None
    assert report.status in ("inconclusive", "unknown")
    assert all(e.primary.phenomenon == "undetermined" for e in report.events)


def test_report_as_dict_lines_summary_are_deterministic():
    report = analyze_borrowings(["C", "Fm", "G7", "C"], C_MAJOR, "major")
    again = analyze_borrowings(["C", "Fm", "G7", "C"], C_MAJOR, "major")
    assert report == again
    payload = report.as_dict()
    assert payload["home"] == "0/ionian"
    assert isinstance(payload["events"], list)
    lines = report.lines()
    assert lines[0].startswith("centre : 0/ionian")
    assert any("iv" in line for line in lines)
    assert "emprunts" in report.summary() or "1 emprunts" in report.summary()


def test_counter_case_no_forced_borrowing_on_pure_diatonic_minor():
    report = analyze_borrowings(["Am", "Dm", "E7", "Am"], 9, "natural_minor")
    assert report.counts().get("borrowing", 0) == 0


# ---------------------------------------------------------------------------
# Pont document canonique -> analyze_borrowings (chantier 9)
# ---------------------------------------------------------------------------

import anamu.application  # noqa: E402,F401 -- ordre d'import du cycle applicatif
from anamu.integration.adaptateurs import (  # noqa: E402
    document_to_tonal_chords,
    import_legacy,
)


def _attaque(pitches, start, prefix):
    return [
        {"id": f"{prefix}{i}", "pitch": p, "start": start, "dur": 1}
        for i, p in enumerate(pitches)
    ]


def _document_pont():
    events = []
    events += _attaque([60, 64, 67], 0, "c1-")
    events += _attaque([65, 68, 72], 1, "fm-")
    events += _attaque([67, 71, 74, 77], 2, "g7-")
    events += _attaque([60, 64, 67], 3, "c2-")
    document, _ = import_legacy(events, source="pont-c-fm-g7-c")
    return document


def test_pont_document_canonique_vers_analyze_borrowings():
    """C, Fm, G7, C en attaques distinctes -> [C, Fm, G7, C] puis
    BorrowingReport avec borrowing = 1 (iv, supported), modulation = 0."""
    document = _document_pont()
    chords, _report = document_to_tonal_chords(document)
    assert [str(c) for c in chords] == ["C", "Fm", "G7", "C"]

    report = analyze_borrowings(chords, C_MAJOR, "major")
    counts = report.counts()
    assert counts.get("borrowing") == 1
    assert counts.get("modulation", 0) == 0
    borrowings = report.borrowings()
    assert len(borrowings) == 1
    assert borrowings[0].symbol == "Fm"
    reading = borrowings[0].of(Phenomenon.BORROWING)[0]
    assert reading.label == "iv"
    assert reading.status == "supported"
    assert borrowings[0].primary is not None
    assert borrowings[0].primary.phenomenon == "borrowing"
    assert borrowings[0].primary.status == "supported"


def test_pont_document_vide_reste_no_data():
    """Document sans evenements -> sequence vide declaree, no_data conserve."""
    document, _ = import_legacy([], source="pont-vide")
    chords, report = document_to_tonal_chords(document)
    assert chords == []
    assert any("sans evenements" in p.raison for p in report.pertes)

    borrowing_report = analyze_borrowings(chords, C_MAJOR, "major")
    assert borrowing_report.status == "no_data"
    assert borrowing_report.no_data
    assert borrowing_report.events == ()


def test_pont_dim7_symetrique_jamais_force_dans_analyze_borrowings():
    """Un onset dim7 {0,3,6,9} est saute par le pont : il n'apparait donc
    dans aucun rapport d'emprunt comme racine arbitraire."""
    document, _ = import_legacy(_attaque([60, 63, 66, 69], 0, "dim7-"), source="pont-dim7")
    chords, report = document_to_tonal_chords(document)
    assert chords == []
    assert any("ambigu" in p.raison for p in report.pertes)
    assert analyze_borrowings(chords).status == "no_data"


# ---------------------------------------------------------------------------
# Confrontation sur partition réelle HR-211 (artefact versionné, chantier 9)
# ---------------------------------------------------------------------------

import hashlib
import json
from collections import defaultdict
from fractions import Fraction
from pathlib import Path

from anamu.sixfour.witness_musicxml import git_blob_sha1, load_partition


def _confrontation_rejeu():
    """Rejoue lecteur consolidé -> import_legacy -> pont -> analyze_borrowings."""
    root = Path(__file__).resolve().parents[2]
    locator = (
        "docs/courses/berklee/HR-211/"
        "partition-une-note-change-iv-majeur-mineur.musicxml"
    )
    partition = load_partition(root / locator, source=locator)
    events = []
    for n in partition.notes:
        p = n.pitch
        spelling = p.letter + ("#" * p.alter if p.alter > 0 else "b" * (-p.alter))
        events.append(
            {
                "id": n.event_id,
                "pitch": p.midi,
                "start": n.onset,
                "dur": n.duration,
                "voice": n.voice,
                "spelling": spelling,
            }
        )
    document, import_report = import_legacy(
        events, source=locator, document_id="confrontation-emprunts-hr211"
    )
    chords, bridge_report = document_to_tonal_chords(document)
    report = analyze_borrowings(chords, C_MAJOR, "major")
    return root, locator, partition, chords, import_report, bridge_report, report


def test_confrontation_partition_emprunts_artefact_coherent():
    """L'artefact docs/preuves/confrontation_emprunts_partition.json est
    exactement le résultat du rejeu du pipeline sur la partition HR-211 :
    Fm (mesure 15) extrait exactement et lu iv borrowing supported ; les
    quatre attaques G7 incompletes {5,7,11} restent non resolues, sans
    aucun emprunt fabrique."""
    root, locator, partition, chords, import_report, bridge_report, report = (
        _confrontation_rejeu()
    )
    artefact = json.loads(
        (root / "docs/preuves/confrontation_emprunts_partition.json").read_text(
            encoding="utf-8"
        )
    )

    # Source : locator, empreintes et effectif de lecture.
    data = (root / locator).read_bytes()
    assert artefact["source"]["locator"] == locator
    assert artefact["source"]["blob_sha"] == git_blob_sha1(data)
    assert artefact["source"]["sha256"] == hashlib.sha256(data).hexdigest()
    assert artefact["source"]["notes_lues"] == len(partition.notes) == 64

    # Rapports des deux conversions, compares champ a champ.
    assert artefact["import_legacy"] == import_report.to_dict()
    assert artefact["pont_document_accords"] == bridge_report.to_dict()
    assert import_report.produits == 64 and import_report.exact

    # Sequence extraite : symboles, onsets et classes exacts.
    by_onset: dict = defaultdict(list)
    for n in partition.notes:
        by_onset[n.onset].append(n)
    sequence = artefact["sequence_extraite"]
    assert [e["chord"] for e in sequence] == [c.symbol for c in chords]
    assert [e["chord"] for e in sequence] == [
        "C", "Am", "Dm", "C", "F", "C", "C", "Am", "Dm", "C", "Fm", "C",
    ]
    for entry, chord in zip(sequence, chords):
        assert entry["root_pc"] == chord.root_pc
        assert entry["quality"] == chord.quality
        onset = entry["onset_fraction"]
        num, den = onset.split("/")
        notes = by_onset[Fraction(int(num), int(den))]
        assert entry["pitch_classes"] == sorted({n.pitch.midi % 12 for n in notes})

    # Accords non resolus : les quatre G7 incomplets, jamais forces.
    non_resolus = artefact["accords_non_resolus"]
    assert [u["onset_fraction"] for u in non_resolus] == ["12/1", "24/1", "48/1", "60/1"]
    assert all(u["pitch_classes"] == [5, 7, 11] for u in non_resolus)
    assert all(
        "sans correspondance exacte" in u["raison"] for u in non_resolus
    )
    assert len(non_resolus) == sum(
        1 for p in bridge_report.pertes if p.champ == "onset"
    )

    # Lectures et effectifs : iv supported sur Fm uniquement.
    assert report.counts() == artefact["effectifs"]["par_phenomene_primaire"]
    assert report.counts() == {"diatonic": 11, "borrowing": 1}
    borrowings = report.borrowings()
    assert [e.symbol for e in borrowings] == ["Fm"]
    reading = borrowings[0].of(Phenomenon.BORROWING)[0]
    assert reading.label == "iv"
    assert reading.status == "supported"
    assert borrowings[0].primary is not None
    assert borrowings[0].primary.phenomenon == "borrowing"
    assert artefact["effectifs"]["emprunts_retenus"] == [
        {
            "index": borrowings[0].index,
            "chord": "Fm",
            "label": "iv",
            "status": "supported",
            "primary": True,
        }
    ]
    assert [e["primary"]["phenomenon"] for e in artefact["lectures_par_accord"]] == [
        str(e.primary.phenomenon) if e.primary else None for e in report.events
    ]
