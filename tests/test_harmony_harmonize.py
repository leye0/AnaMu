"""Tests de l'harmonisation d'une voix et des propositions de cadence (C03)."""

from __future__ import annotations

import pytest

from anamu.harmony.chords import parse_roman
from anamu.harmony.harmonize import cadence_proposals, harmonize_soprano
from anamu.harmony.pitch import Key
from anamu.harmony.progression import SequenceKind

C = Key.parse("C")
AM = Key.parse("Am")


class TestHarmonizeSoprano:
    def test_ii_v_i_melodie_lockee(self) -> None:
        # ré5 - si4 - ut5 : la voix supérieure est verrouillée
        melody = (74, 71, 72)
        results = harmonize_soprano(C, melody, ["ii", "V", "I"])
        assert results
        for result in results:
            assert tuple(v.soprano for v in result.voicings) == melody
            assert result.ok
            assert result.analysis.sequence is SequenceKind.LITERAL_II_V_I
            assert len(result.checks) == 2

    def test_n6_v_i_litteral_vs_substitue(self) -> None:
        # réb5 (b2) - si4 (sensible) - ut5 : conduite classique de la napolitaine
        melody = (73, 71, 72)
        results = harmonize_soprano(C, melody, ["N6", "V", "I"])
        assert results
        assert all(r.analysis.sequence is SequenceKind.SUBSTITUTED for r in results)
        assert all(r.ok for r in results)

    def test_melodie_impossible(self) -> None:
        # ut5 (60+12) n'appartient pas à ii (ré-fa-la)
        assert harmonize_soprano(C, (72,), ["ii"]) == ()

    def test_longueurs_differentes(self) -> None:
        with pytest.raises(ValueError):
            harmonize_soprano(C, (72, 71), ["V", "I", "I"])

    def test_suite_vide(self) -> None:
        with pytest.raises(ValueError):
            harmonize_soprano(C, (), [])

    def test_ordre_stable_et_limite(self) -> None:
        melody = (74, 71, 72)
        first = harmonize_soprano(C, melody, ["ii", "V", "I"], limit=3)
        again = harmonize_soprano(C, melody, ["ii", "V", "I"], limit=3)
        assert first == again
        assert len(first) <= 3

    def test_violations_dures_ecartees(self) -> None:
        melody = (74, 71, 72)
        for result in harmonize_soprano(C, melody, ["ii", "V", "I"]):
            assert all(check.ok for check in result.checks)

    def test_to_dict(self) -> None:
        result = harmonize_soprano(C, (74, 71, 72), ["ii", "V", "I"])[0]
        data = result.to_dict()
        assert data["chords"] == ["ii", "V", "I"]
        assert len(data["voicings"]) == 3
        assert data["analysis"]["sequence"] == "literal_ii_v_i"


class TestCadenceProposals:
    def test_majeur_patrons(self) -> None:
        # si4 (prédominante) - ré5? non : mélodie commune ab4-sol4-ut5 impossible
        # mélodie de soprano sur toute prédominante majeure : la5 = 81? hors range
        # ut5 convient à ii (non), IV (non)... choisir ré5/si4/ut5 couvrant ii
        results = cadence_proposals(C, (74, 71, 72))
        assert results
        patrons = {tuple(r.analysis.sequence_label.split("-")) for r in results}
        assert patrons == {("ii", "V", "I")}

    def test_majeur_napolitaine(self) -> None:
        results = cadence_proposals(C, (73, 71, 72))
        assert results
        labels = {r.analysis.sequence_label for r in results}
        assert labels == {"N6-V-I"}

    def test_majeur_iv(self) -> None:
        # ut5 (IV) - si4 (sensible dans V) - ut5 (I) : résolution classique
        results = cadence_proposals(C, (72, 71, 72))
        labels = {r.analysis.sequence_label for r in results}
        assert "IV-V-I" in labels

    def test_contre_cas_octaves_paralleles(self) -> None:
        # ut5 - sol4 - ut5 avec V et I fondamentales : 5->1 externe en octaves
        # parallèles (soprano et basse sur sol puis ut) — aucune réalisation
        assert cadence_proposals(C, (72, 67, 72)) == ()

    def test_mineur(self) -> None:
        # ut5 (degré 3, tierce de i? non) — mi5=76 dans V (mi), ut5=72 dans i (ut)
        # prédominante mineure portant ut5 : ii° = si-ré-fa ? non ; iv = ré-fa-la : non
        # N6 = réb-fa-lab : non ; ii°6 ? ; choisir mi4? restons simples :
        # soprano si4 (71) dans ii° (si) ✓, mi5? V = mi-sol#-si : si4? doublé possible
        results = cadence_proposals(AM, (71, 71, 72))
        labels = {r.analysis.sequence_label for r in results}
        assert labels  # au moins un patron mineur compatible
        assert all(r.ok for r in results)

    def test_longueur(self) -> None:
        with pytest.raises(ValueError):
            cadence_proposals(C, (72, 71))


class TestCadencesAug6Et64:
    def test_sixtes_augmentees(self) -> None:
        # fa#4 (ou #4) - sol4 - mi4 : toutes les 6aug portent #4
        results = cadence_proposals(C, (66, 67, 64))
        labels = {r.analysis.sequence_label for r in results}
        assert labels == {"It+6-V-I", "Fr+6-V-I", "Ger+6-V-I"}
        assert all(r.ok for r in results)
        assert all(r.analysis.sequence.value == "substituted" for r in results)

    def test_accord_attente_64(self) -> None:
        # mi4 - ré4 - ut4 : 3-2-1 sur I6/4-V-I (seul patron compatible)
        results = cadence_proposals(C, (64, 62, 60))
        labels = {r.analysis.sequence_label for r in results}
        assert labels == {"I6/4-V-I"}
        assert all(r.ok for r in results)

    def test_mineur_6aug(self) -> None:
        # si4 en la mineur convient à ii° et à Fr+6 (2̂)
        results = cadence_proposals(AM, (71, 71, 72))
        labels = {r.analysis.sequence_label for r in results}
        assert any("Fr+6" in label for label in labels), labels
        assert all(r.ok for r in results)

    def test_harmonize_soprano_aug6(self) -> None:
        result = harmonize_soprano(C, (66, 67, 64), ["It+6", "V", "I"])[0]
        assert result.ok
        assert result.analysis.sequence_label == "It+6-V-I"
        data = result.to_dict()
        assert data["chords"] == ["It+6", "V", "I"]
