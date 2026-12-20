"""Tests de la préparation de V : ii/IV, napolitaine, cadences (C03)."""

from __future__ import annotations

import pytest

from anamu.harmony.chords import parse_roman
from anamu.harmony.functions import HarmonyFunction, function_of
from anamu.harmony.pitch import Key
from anamu.harmony.progression import (
    CadenceKind,
    MotionKind,
    NOTE_AUG6_RESOLUTION,
    NOTE_CADENTIAL_64,
    NOTE_NEAPOLITAN_DOUBLING,
    NOTE_SUBSTITUTION,
    NOTE_UNPREPARED_V,
    SequenceKind,
    analyze,
    cadence_at,
    classify_motion,
    prepare_v,
)

C = Key.parse("C")
AM = Key.parse("Am")


class TestClassifyMotion:
    def test_ii_v_prepare(self) -> None:
        motion = classify_motion(parse_roman("ii", C), parse_roman("V", C))
        assert motion.kind is MotionKind.PREDOMINANT_TO_DOMINANT
        assert motion.prepared
        assert motion.label == "ii-V"

    def test_n6_v_prepare(self) -> None:
        motion = classify_motion(parse_roman("N6", C), parse_roman("V", C))
        assert motion.kind is MotionKind.PREDOMINANT_TO_DOMINANT
        assert motion.prepared
        assert NOTE_NEAPOLITAN_DOUBLING in motion.notes

    def test_i_v_non_prepare(self) -> None:
        motion = classify_motion(parse_roman("I", C), parse_roman("V", C))
        assert motion.kind is MotionKind.TONIC_TO_DOMINANT
        assert not motion.prepared
        assert NOTE_UNPREPARED_V in motion.notes

    def test_v_vx_chaine(self) -> None:
        motion = classify_motion(parse_roman("V/V", C), parse_roman("V", C))
        assert motion.kind is MotionKind.DOMINANT_CHAIN

    def test_v_i_et_v_vi(self) -> None:
        assert classify_motion(parse_roman("V", C), parse_roman("I", C)).kind is (
            MotionKind.DOMINANT_TO_TONIC
        )
        deceptive = classify_motion(parse_roman("V", C), parse_roman("vi", C))
        assert deceptive.kind is MotionKind.DECEPTIVE

    def test_plagal(self) -> None:
        assert classify_motion(parse_roman("IV", C), parse_roman("I", C)).kind is MotionKind.PLAGAL


class TestCadenceAt:
    def test_authentique(self) -> None:
        chords = [parse_roman(t, C) for t in ("ii", "V", "I")]
        cadence = cadence_at(chords, 2)
        assert cadence is not None
        assert cadence.kind is CadenceKind.AUTHENTIC
        assert "parfaite" in " ".join(cadence.notes)

    def test_trompee(self) -> None:
        chords = [parse_roman(t, C) for t in ("V", "vi")]
        cadence = cadence_at(chords, 1)
        assert cadence is not None
        assert cadence.kind is CadenceKind.DECEPTIVE

    def test_plagale(self) -> None:
        chords = [parse_roman(t, C) for t in ("IV", "I")]
        cadence = cadence_at(chords, 1)
        assert cadence is not None
        assert cadence.kind is CadenceKind.PLAGAL

    def test_demi_cadence_fin_seule(self) -> None:
        fin = [parse_roman(t, C) for t in ("ii", "V")]
        assert cadence_at(fin, 1) is not None
        assert cadence_at(fin, 1).kind is CadenceKind.HALF  # type: ignore[union-attr]
        milieu = [parse_roman(t, C) for t in ("ii", "V", "I")]
        assert cadence_at(milieu, 1) is None  # V médian : mouvement, pas fermeture

    def test_phrygienne(self) -> None:
        chords = [parse_roman(t, AM) for t in ("iv6", "V")]
        cadence = cadence_at(chords, 1)
        assert cadence is not None
        assert cadence.kind is CadenceKind.PHRYGIAN

    def test_hors_bornes(self) -> None:
        chords = [parse_roman("I", C)]
        assert cadence_at(chords, 0) is None
        assert cadence_at(chords, 1) is None


class TestAnalyze:
    def test_ii_v_i_litteral(self) -> None:
        result = analyze(C, ["ii", "V", "I"])
        assert result.sequence is SequenceKind.LITERAL_II_V_I
        assert result.sequence_label == "ii-V-I"
        assert result.motions[0].prepared
        assert result.cadences[-1].kind is CadenceKind.AUTHENTIC
        assert result.notes == ("ii-V-I littéral",)

    def test_variante_ii6_v_i_litteral(self) -> None:
        result = analyze(C, ["ii6", "V7", "I"])
        assert result.sequence is SequenceKind.LITERAL_II_V_I

    def test_substitution_n6(self) -> None:
        result = analyze(C, ["N6", "V", "I"])
        assert result.sequence is SequenceKind.SUBSTITUTED
        assert NOTE_SUBSTITUTION in result.notes
        assert any("napolitaine" in note for note in result.notes)

    def test_substitution_iv(self) -> None:
        result = analyze(C, ["IV", "V", "I"])
        assert result.sequence is SequenceKind.SUBSTITUTED
        assert any("IV-V-I" in note for note in result.notes)

    def test_ii7_non_litteral(self) -> None:
        result = analyze(C, ["ii7", "V", "I"])
        assert result.sequence is SequenceKind.SUBSTITUTED

    def test_demi_cadence_preparee(self) -> None:
        result = analyze(C, ["I", "IV", "V"])
        assert result.sequence is SequenceKind.NONE
        assert result.cadences[-1].kind is CadenceKind.HALF
        assert result.motions[-1].prepared

    def test_demi_cadence_non_preparee(self) -> None:
        result = analyze(C, ["I", "V"])
        assert result.cadences[-1].kind is CadenceKind.HALF
        assert any(NOTE_UNPREPARED_V in note for note in result.cadences[-1].notes)
        assert any(NOTE_UNPREPARED_V in note for note in result.notes)

    def test_trompee(self) -> None:
        result = analyze(C, ["V", "vi"])
        assert result.cadences[-1].kind is CadenceKind.DECEPTIVE

    def test_mineur_phrygienne(self) -> None:
        result = analyze(AM, ["i", "iv6", "V"])
        assert result.cadences[-1].kind is CadenceKind.PHRYGIAN
        assert result.motions[-1].prepared

    def test_suite_vide(self) -> None:
        result = analyze(C, [])
        assert result.sequence is SequenceKind.NONE
        assert not result.motions

    def test_accepte_objets_et_textes(self) -> None:
        mixte = analyze(C, [parse_roman("ii", C), "V", "I"])
        assert mixte.sequence is SequenceKind.LITERAL_II_V_I

    def test_to_dict(self) -> None:
        data = analyze(C, ["ii", "V", "I"]).to_dict()
        assert data["sequence"] == "literal_ii_v_i"
        assert data["chords"] == ["ii", "V", "I"]
        assert isinstance(data["motions"], list)
        assert isinstance(data["cadences"], list)

    def test_chiffrage_invalide(self) -> None:
        with pytest.raises(ValueError):
            analyze(C, ["zzz"])


class TestPrepareV:
    def test_majeur(self) -> None:
        labels = tuple(opt.label for opt in prepare_v(C))
        assert labels == ("ii", "ii6", "IV", "IV6", "N6")

    def test_mineur(self) -> None:
        labels = tuple(opt.label for opt in prepare_v(AM))
        assert labels[0] == "ii°"
        assert "iv" in labels and "iv6" in labels and "N6" in labels

    def test_napolitaine_detaillee(self) -> None:
        options = {opt.label: opt for opt in prepare_v(C)}
        neo = options["N6"]
        assert neo.kind == "chromatic"
        assert neo.target == "V"
        assert any(NOTE_NEAPOLITAN_DOUBLING == note for note in neo.voice_notes)
        assert options["ii"].kind == "diatonic"

    def test_options(self) -> None:
        labels = tuple(opt.label for opt in prepare_v(C, neapolitan=False))
        assert "N6" not in labels
        sevenths = tuple(opt.label for opt in prepare_v(C, seventh=True))
        assert "ii7" in sevenths and "N6" in sevenths

    def test_filtre_only(self) -> None:
        labels = tuple(opt.label for opt in prepare_v(C, only=("ii6", "N6")))
        assert labels == ("ii6", "N6")

    def test_cible_non_dominante(self) -> None:
        with pytest.raises(ValueError):
            prepare_v(C, target="I")

    def test_to_dict(self) -> None:
        data = prepare_v(C)[0].to_dict()
        assert data["label"] == "ii"
        assert data["target"] == "V"


class TestAug6EtAccordAttente:
    def test_sixte_augmentee_v_prepare(self) -> None:
        motion = classify_motion(parse_roman("It+6", C), parse_roman("V", C))
        assert motion.kind is MotionKind.PREDOMINANT_TO_DOMINANT
        assert motion.prepared
        assert NOTE_AUG6_RESOLUTION in motion.notes

    def test_ger6_vers_tonique(self) -> None:
        motion = classify_motion(parse_roman("Ger+6", C), parse_roman("I6/4", C))
        assert motion.kind is MotionKind.PLAGAL
        assert any("sixte augmentée" in note for note in motion.notes)

    def test_accord_attente_v(self) -> None:
        motion = classify_motion(parse_roman("I6/4", C), parse_roman("V", C))
        assert motion.kind is MotionKind.CADENTIAL_PREPARATION
        assert motion.prepared
        assert NOTE_CADENTIAL_64 in motion.notes

    def test_suite_64_v_i(self) -> None:
        result = analyze(C, ["I6/4", "V", "I"])
        assert result.sequence is SequenceKind.SUBSTITUTED
        assert any("accord d'attente" in note for note in result.notes)
        assert result.cadences[-1].kind is CadenceKind.AUTHENTIC

    def test_suite_ger6_v_i(self) -> None:
        result = analyze(C, ["Ger+6", "V", "I"])
        assert result.sequence is SequenceKind.SUBSTITUTED
        assert any("sixte augmentée" in note for note in result.notes)
        assert result.motions[0].prepared

    def test_demi_cadence_apres_64(self) -> None:
        result = analyze(C, ["I6/4", "V"])
        assert result.cadences[-1].kind is CadenceKind.HALF
        assert result.motions[-1].prepared

    def test_prepare_v_aug6(self) -> None:
        labels = tuple(opt.label for opt in prepare_v(C, aug6=True))
        assert labels == ("ii", "ii6", "IV", "IV6", "N6", "It+6", "Fr+6", "Ger+6")
        ger = [opt for opt in prepare_v(C, aug6=True, only=("Ger+6",))][0]
        assert ger.kind == "chromatic"
        assert any(NOTE_AUG6_RESOLUTION == note for note in ger.voice_notes)
        assert ger.target == "V"

    def test_prepare_v_mineur_aug6(self) -> None:
        labels = tuple(opt.label for opt in prepare_v(AM, aug6=True))
        assert "It+6" in labels and "Ger+6" in labels
        assert all(
            function_of(opt.roman) is HarmonyFunction.PREDOMINANT
            for opt in prepare_v(AM, aug6=True)
        )
