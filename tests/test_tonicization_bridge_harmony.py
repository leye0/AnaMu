"""H05 — pont tonicisation ↔ vocabulaire harmonique (`anamu.harmony`)."""

from __future__ import annotations

import ast
from pathlib import Path

import pytest

from anamu.harmony import chords as harmony_chords
from anamu.harmony.chords import Quality as HarmonyQuality
from anamu.harmony.chords import RomanChord, realize
from anamu.harmony.chords import parse_roman as harmony_parse_roman
from anamu.harmony.functions import HarmonyFunction, describes_dominant, function_of
from anamu.harmony.pitch import Key as HarmonyKey
from anamu.tonicization import bridge_harmony
from anamu.tonicization.bridge_harmony import (
    HarmonyBridge,
    HarmonyBridgeError,
    TonicizationBridge,
    bridge_applied,
    bridge_from_harmony,
    bridge_roman,
    to_harmony_applied,
    to_harmony_roman,
    to_secondary_dominant,
    to_tonicization_roman,
)
from anamu.tonicization.pitch import Key, parse_pitch
from anamu.tonicization.roman import parse_roman
from anamu.tonicization.secondary import Evidence, build_applied

HC = HarmonyKey.parse("C")
C = Key(parse_pitch("C"), "major")
TONICIZATION_ROOT = Path(__file__).resolve().parents[1] / "src" / "anamu" / "tonicization"
CORE_MODULES = (
    "__init__.py",
    "__main__.py",
    "continuation.py",
    "episodes.py",
    "example.py",
    "pitch.py",
    "roman.py",
    "secondary.py",
    "targets.py",
)


class TestAllerRetourChamps:
    @pytest.mark.parametrize(
        "text,expected",
        [
            ("V7/ii", (5, 0, HarmonyQuality.DOM7, 0, "ii")),
            ("V7/V", (5, 0, HarmonyQuality.DOM7, 0, "V")),
            ("vii°7/V", (7, 0, HarmonyQuality.DIM7, 0, "V")),
        ],
    )
    def test_roman_vers_harmony_vers_roman(
        self, text: str, expected: tuple[int, int, HarmonyQuality, int, str]
    ) -> None:
        roman = parse_roman(text)
        chord = to_harmony_roman(roman)
        assert (
            chord.degree,
            chord.alter,
            chord.quality,
            chord.inversion,
            chord.secondary,
        ) == expected
        back = to_tonicization_roman(chord)
        assert (
            back.degree,
            back.alter,
            back.quality,
            back.inversion,
            back.target.label() if back.target else None,
        ) == (
            roman.degree,
            roman.alter,
            roman.quality,
            roman.inversion,
            roman.target.label() if roman.target else None,
        )
        assert back.label() == text
        assert to_harmony_roman(back) == chord

    @pytest.mark.parametrize("text", ["V7/ii", "V7/V", "vii°7/V"])
    def test_aller_retour_depuis_harmony(self, text: str) -> None:
        chord = harmony_parse_roman(text, HC)
        back = to_tonicization_roman(chord)
        assert to_harmony_roman(back) == chord

    def test_dominante_appliquée_construite(self) -> None:
        applied = build_applied(C, 2)
        chord = to_harmony_applied(applied)
        assert chord.degree == 5
        assert chord.secondary == "ii"
        assert to_harmony_applied(build_applied(C, 5)).secondary == "V"
        dim = to_harmony_applied(build_applied(C, 5, diminished=True))
        assert dim.degree == 7
        assert dim.secondary == "V"

    def test_aller_retour_secondary_dominant(self) -> None:
        applied = build_applied(C, 2)
        chord = to_harmony_applied(applied)
        back = to_secondary_dominant(chord, C)
        assert back.label() == "V7/ii"
        assert back.target_degree == 2
        assert to_harmony_applied(back) == chord
        from_parser = to_secondary_dominant(harmony_parse_roman("V7/V", HC), C)
        assert from_parser.label() == "V7/V"

    def test_secondary_dominant_refuse_hors_vocabulaire(self) -> None:
        with pytest.raises(HarmonyBridgeError):
            to_secondary_dominant(RomanChord(5, 0, HarmonyQuality.DOM7), C)
        with pytest.raises(HarmonyBridgeError):
            to_secondary_dominant(RomanChord(5, 0, HarmonyQuality.MIN7, secondary="V"), C)


class TestClassesPubliquesHarmony:
    def test_function_of_classe_la_sortie(self) -> None:
        for text in ("V7/ii", "V7/V", "vii°7/V"):
            assert function_of(to_harmony_roman(parse_roman(text))) is HarmonyFunction.DOMINANT
        assert function_of(to_harmony_roman(parse_roman("ii6"))) is HarmonyFunction.PREDOMINANT
        assert function_of(to_harmony_roman(parse_roman("I"))) is HarmonyFunction.TONIC
        assert describes_dominant(to_harmony_roman(parse_roman("V7/V")))

    def test_realise_avec_harmony_public(self) -> None:
        chord = realize(to_harmony_roman(parse_roman("V7/ii")), HC)
        assert chord.root == 9
        assert chord.quality is HarmonyQuality.DOM7

    def test_qualite_membre_reel_sans_recopie(self) -> None:
        chord = to_harmony_roman(parse_roman("vii°7/V"))
        assert chord.quality is HarmonyQuality.DIM7
        assert isinstance(chord.quality, harmony_chords.Quality)
        assert bridge_harmony.HarmonyQuality is harmony_chords.Quality
        assert bridge_harmony.RomanChord is harmony_chords.RomanChord
        assert bridge_harmony.harmony_is_seventh is harmony_chords.is_seventh

    def test_aucune_regle_de_classification_locale(self) -> None:
        tree = ast.parse((TONICIZATION_ROOT / "bridge_harmony.py").read_text(encoding="utf-8"))
        classes = {node.name for node in ast.walk(tree) if isinstance(node, ast.ClassDef)}
        functions = {node.name for node in ast.walk(tree) if isinstance(node, ast.FunctionDef)}
        assert "Quality" not in classes
        assert "RomanChord" not in classes
        assert "HarmonyFunction" not in classes
        assert "function_of" not in functions

    def test_casse_cible_conservee_harmony_parseur_dit_le_contraire(self) -> None:
        mine = to_harmony_roman(parse_roman("V7/ii"))
        theirs = harmony_parse_roman("V7/ii", HC)
        assert (mine.degree, mine.alter, mine.quality, mine.inversion) == (
            theirs.degree,
            theirs.alter,
            theirs.quality,
            theirs.inversion,
        )
        assert mine.secondary == "ii"
        assert theirs.secondary == "II"
        assert mine.secondary.lower() == theirs.secondary.lower()


class TestFiguresDeContinuo:
    def test_4_3_et_6_5_renversements(self) -> None:
        c43 = to_harmony_roman(parse_roman("V4/3"))
        assert c43.inversion == 2
        assert c43.secondary == ""
        back43 = to_tonicization_roman(c43)
        assert back43.figure == "4/3"
        assert back43.inversion == 2
        assert back43.target is None

        c65 = to_harmony_roman(parse_roman("V6/5"))
        assert c65.inversion == 1
        assert c65.secondary == ""
        back65 = to_tonicization_roman(c65)
        assert back65.figure == "6/5"
        assert back65.inversion == 1
        assert back65.target is None

    def test_figure_et_cible_ne_se_melangent_jamais(self) -> None:
        c43 = to_harmony_roman(parse_roman("V4/3/ii"))
        assert c43.inversion == 2
        assert c43.secondary == "ii"
        assert "3" not in c43.secondary
        c65 = to_harmony_roman(parse_roman("V6/5/V"))
        assert c65.inversion == 1
        assert c65.secondary == "V"
        assert "5" not in c65.secondary
        back = to_tonicization_roman(c43)
        assert back.figure == "4/3"
        assert back.target is not None
        assert back.target.label() == "ii"


class TestPertesDeclarees:
    def test_cible_emboitee_perte_ou_null(self) -> None:
        roman = parse_roman("V7/V/V")
        chord = to_harmony_roman(roman)
        assert chord.secondary == ""
        result = bridge_roman(roman)
        assert result.source_label == "V7/V/V"
        assert any("emboîtée" in loss for loss in result.losses)
        assert any("V7/V/V" in loss for loss in result.losses)

    def test_evidence_resolution_continuation_en_perte(self) -> None:
        applied = build_applied(C, 2)
        assert applied.evidence() is Evidence.CHROMATIC_APPLIED
        result = bridge_applied(applied)
        assert function_of(result.roman) is HarmonyFunction.DOMINANT
        assert any("Evidence" in loss for loss in result.losses)
        assert any("résolution" in loss for loss in result.losses)
        assert any("épisode" in loss and "continuation" in loss for loss in result.losses)

    def test_appliquee_emboitee_cumule_les_pertes(self) -> None:
        result = bridge_applied(build_applied(C, 5, depth=2))
        assert result.roman.secondary == ""
        assert any("emboîtée" in loss for loss in result.losses)
        assert any("Evidence" in loss for loss in result.losses)

    def test_limite_realize_vii_declaree(self) -> None:
        result = bridge_roman(parse_roman("vii°7/V"))
        assert result.roman.degree == 7
        assert result.roman.secondary == "V"
        assert any("realize" in loss for loss in result.losses)

    def test_aug7_ramenee_declaree(self) -> None:
        result = bridge_roman(parse_roman("V+7"))
        assert result.roman.quality is HarmonyQuality.AUG
        assert any("aug7" in loss for loss in result.losses)

    def test_drapeau_napolitain_declare(self) -> None:
        result = bridge_from_harmony(
            RomanChord(2, -1, HarmonyQuality.MAJ, inversion=1, neapolitan=True)
        )
        assert result.roman.label() == "bII6"
        assert any("napolitain" in loss for loss in result.losses)

    def test_aucune_perte_sur_v7_v(self) -> None:
        assert bridge_roman(parse_roman("V7/V")).losses == ()

    def test_to_dict(self) -> None:
        data = HarmonyBridge.to_dict(bridge_roman(parse_roman("V7/V")))
        assert data["source_label"] == "V7/V"
        assert data["roman"]["label"] == "V7/V"
        assert data["losses"] == []
        reverse = TonicizationBridge.to_dict(bridge_from_harmony(harmony_parse_roman("V7/V", HC)))
        assert reverse["roman"] == "V7/V"
        assert isinstance(reverse["losses"], list)


class TestAutonomieDuCoeur:
    def test_aucun_import_harmony_tonal_dans_le_coeur(self) -> None:
        forbidden = ("anamu.harmony", "anamu.tonal")
        for name in CORE_MODULES:
            path = TONICIZATION_ROOT / name
            tree = ast.parse(path.read_text(encoding="utf-8"))
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        assert not any(
                            alias.name == f or alias.name.startswith(f + ".") for f in forbidden
                        ), name
                elif isinstance(node, ast.ImportFrom):
                    module = node.module or ""
                    assert not any(
                        module == f or module.startswith(f + ".") for f in forbidden
                    ), name

    def test_pont_optionnel_non_reexporte(self) -> None:
        import anamu.tonicization as tonicization_pkg

        assert not hasattr(tonicization_pkg, "to_harmony_roman")
        source = (TONICIZATION_ROOT / "__init__.py").read_text(encoding="utf-8")
        assert "bridge_harmony" not in source
