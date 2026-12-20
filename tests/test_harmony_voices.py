"""Tests de la réalisation à quatre voix et de la conduite (C03, D02)."""

from __future__ import annotations

import pytest

from anamu.harmony.chords import parse_roman
from anamu.harmony.pitch import Key, pc
from anamu.harmony.voices import (
    VoiceCheck,
    Voicing,
    check_voice_leading,
    function_is_tonic,
    realize_pair,
    voicings_for,
)

C = Key.parse("C")
AM = Key.parse("Am")


class TestVoicing:
    def test_validation(self) -> None:
        voicing = Voicing(72, 67, 64, 48)
        assert voicing.parts == (72, 67, 64, 48)
        assert voicing.pcs == (0, 7, 4, 0)
        with pytest.raises(ValueError):
            Voicing(200, 67, 64, 48)

    def test_to_dict(self) -> None:
        data = Voicing(72, 67, 64, 48).to_dict()
        assert data["soprano"] == 72 and data["bass"] == 48


class TestVoicingsFor:
    def test_tonique_complete(self) -> None:
        voicings = voicings_for(parse_roman("I", C), C, limit=16)
        assert voicings
        for voicing in voicings:
            assert set(voicing.pcs) == {0, 4, 7}
            assert voicing.soprano >= voicing.alto >= voicing.tenor >= voicing.bass
            assert pc(voicing.bass) == 0  # fondamentale à la basse

    def test_renversement(self) -> None:
        voicings = voicings_for(parse_roman("ii6", C), C, limit=8)
        assert voicings
        assert all(pc(v.bass) == 5 for v in voicings)  # fa à la basse (ii6 = D/F)

    def test_napolitaine(self) -> None:
        voicings = voicings_for(parse_roman("N6", C), C, limit=8)
        assert voicings
        assert all(pc(v.bass) == 5 for v in voicings)  # fa = tierce de Db

    def test_limite_et_ordre_stable(self) -> None:
        assert len(voicings_for(parse_roman("I", C), C, limit=5)) == 5
        first = voicings_for(parse_roman("I", C), C, limit=5)
        second = voicings_for(parse_roman("I", C), C, limit=5)
        assert first == second


class TestCheckVoiceLeading:
    def test_quintes_paralleles(self) -> None:
        a = Voicing(67, 62, 55, 43)  # G4/D4
        b = Voicing(69, 64, 57, 45)  # A4/E4
        check = check_voice_leading(a, b, C, parse_roman("I", C), parse_roman("ii", C))
        assert not check.ok
        assert any("parallèles" in v for v in check.violations)

    def test_mouvement_oblique_vers_quinte(self) -> None:
        # alto descend E4 -> C4, soprano figé G4 : quinte par mouvement oblique, admise
        a = Voicing(67, 64, 60, 48)
        b = Voicing(67, 60, 60, 48)
        check = check_voice_leading(a, b, C, parse_roman("I", C), parse_roman("V", C))
        assert not any("parallèles" in v for v in check.violations)

    def test_sensible_resolue(self) -> None:
        # V -> I : B4 (soprano) -> C5
        a = Voicing(71, 67, 62, 43)  # B4 G4 D4 G2
        b = Voicing(72, 67, 64, 48)  # C5 G4 E4 C3
        check = check_voice_leading(a, b, C, parse_roman("V", C), parse_roman("I", C))
        assert not any("sensible" in v for v in check.violations)

    def test_sensible_non_resolue(self) -> None:
        a = Voicing(71, 67, 62, 43)  # B4 ...
        b = Voicing(74, 67, 64, 48)  # D5 ... (la sensible saute sur la 2e)
        check = check_voice_leading(a, b, C, parse_roman("V", C), parse_roman("I", C))
        assert any("sensible non résolue en soprano" in v for v in check.violations)

    def test_sensible_basse_liberte(self) -> None:
        # V6 -> I : la sensible à la basse peut descendre à la 5e (B2 -> G2)
        a = Voicing(67, 62, 55, 47)  # G4 D4 G3 B2
        b = Voicing(67, 64, 60, 43)  # G4 E4 C4 G2
        check = check_voice_leading(a, b, C, parse_roman("V6", C), parse_roman("I", C))
        assert not any("sensible non résolue en" in v for v in check.violations)
        assert not any("sensible à la basse" in w for w in check.warnings)

    def test_doublure_sensible(self) -> None:
        a = Voicing(71, 71, 62, 43)  # sensible doublée (octaves non requises)
        b = Voicing(72, 67, 64, 48)
        check = check_voice_leading(a, b, C, parse_roman("V", C), parse_roman("I", C))
        assert any("sensible doublée" in w for w in check.warnings)

    def test_napolitaine_doublure(self) -> None:
        neo_bad = Voicing(73, 69, 61, 53)  # Db5 Ab4 Db4 F3 : tierce non doublée
        neo_good = Voicing(73, 65, 61, 53)  # Db5 F4 Db4 F3 : tierce (F) doublée
        target = Voicing(67, 62, 59, 43)
        bad = check_voice_leading(
            neo_bad, target, C, parse_roman("N6", C), parse_roman("V", C)
        )
        good = check_voice_leading(
            neo_good, target, C, parse_roman("N6", C), parse_roman("V", C)
        )
        assert any("tierce n'est pas" in w for w in bad.warnings)
        assert not any("tierce n'est pas" in w for w in good.warnings)

    def test_napolitaine_resolution_b2(self) -> None:
        # Db5 -> D5 (2e) : conduite chromatique admise ; Db5 -> F5 : avertissement
        a = Voicing(73, 65, 61, 53)
        ok_target = Voicing(74, 67, 62, 43)  # D5
        odd_target = Voicing(77, 67, 62, 43)  # F5
        ok = check_voice_leading(a, ok_target, C, parse_roman("N6", C), parse_roman("V", C))
        odd = check_voice_leading(a, odd_target, C, parse_roman("N6", C), parse_roman("V", C))
        assert not any("b2" in w for w in ok.warnings)
        assert any("b2" in w for w in odd.warnings)

    def test_check_serialisable(self) -> None:
        data = VoiceCheck(violations=("x",), warnings=("y",)).to_dict()
        assert data["ok"] is False
        assert data["violations"] == ["x"]


class TestRealizePair:
    def test_ii_v_majeur(self) -> None:
        pairs = realize_pair(C, parse_roman("ii", C), parse_roman("V", C))
        assert pairs
        assert all(pair.check.ok for pair in pairs)
        assert all(pc(pair.first.bass) == 2 for pair in pairs)  # ré à la basse
        assert all(pc(pair.second.bass) == 7 for pair in pairs)  # sol pour V

    def test_iv_v_et_ii6_v(self) -> None:
        assert realize_pair(C, parse_roman("IV", C), parse_roman("V", C))
        assert realize_pair(C, parse_roman("ii6", C), parse_roman("V", C))

    def test_n6_v(self) -> None:
        pairs = realize_pair(C, parse_roman("N6", C), parse_roman("V", C))
        assert pairs
        assert all(pair.check.ok for pair in pairs)
        # chaque réalisation porte b2 (Db) et b6 (Ab)
        assert all(1 in pair.first.pcs and 8 in pair.first.pcs for pair in pairs)
        # au moins une réalisation traite b2 vers sensible (11) ou 2e (2)
        def b2_resolue(pair: object) -> bool:
            first = pair.first  # type: ignore[attr-defined]
            second = pair.second  # type: ignore[attr-defined]
            return all(
                pc(vb) in (11, 2)
                for va, vb in zip(first.parts, second.parts)
                if pc(va) == 1
            )

        assert any(b2_resolue(pair) for pair in pairs), [p.to_dict() for p in pairs[:3]]

    def test_v_i_mineur(self) -> None:
        pairs = realize_pair(AM, parse_roman("V", AM), parse_roman("i", AM))
        assert pairs
        assert all(pair.check.ok for pair in pairs)

    def test_mode_strict_et_permissif(self) -> None:
        strict = realize_pair(C, parse_roman("I", C), parse_roman("ii", C), limit=64)
        loose = realize_pair(
            C, parse_roman("I", C), parse_roman("ii", C), limit=64, strict=False
        )
        assert len(loose) >= len(strict)
        assert all(pair.check.ok for pair in strict)

    def test_serialisable(self) -> None:
        pair = realize_pair(C, parse_roman("ii", C), parse_roman("V", C))[0]
        data = pair.to_dict()
        assert "first" in data and "second" in data and "check" in data


class TestFunctionIsTonic:
    def test_degres(self) -> None:
        assert function_is_tonic(C, parse_roman("I", C))
        assert function_is_tonic(C, parse_roman("vi", C))
        assert not function_is_tonic(C, parse_roman("V", C))
        assert not function_is_tonic(C, parse_roman("V/vi", C))


class TestAug6Voices:
    def test_caracteristique_resolue(self) -> None:
        # It+6 en do : F#4 C4 C4 Ab3 -> G4 D4 B3 G3 (b6 et #4 vers 5, 1 doublé)
        a = Voicing(66, 60, 60, 56)
        b = Voicing(67, 62, 59, 55)
        check = check_voice_leading(a, b, C, parse_roman("It+6", C), parse_roman("V", C))
        assert check.ok
        assert not any("sixte augmentée" in v for v in check.violations)

    def test_caracteristique_non_resolue(self) -> None:
        a = Voicing(66, 60, 60, 56)
        b = Voicing(71, 62, 59, 55)  # soprano F# -> B : #4 non résolu sur 5
        check = check_voice_leading(a, b, C, parse_roman("It+6", C), parse_roman("V", C))
        assert any("#4 de la sixte augmentée" in v for v in check.violations)

    def test_b6_non_resolue(self) -> None:
        a = Voicing(66, 60, 60, 56)
        b = Voicing(67, 62, 59, 60)  # basse Ab -> C : b6 non résolue
        check = check_voice_leading(a, b, C, parse_roman("It+6", C), parse_roman("V", C))
        assert any("b6 de la sixte augmentée" in v for v in check.violations)

    def test_doublure_italienne(self) -> None:
        # F# doublé au lieu de 1 (C) : avertissement de convention
        a = Voicing(66, 66, 60, 56)
        b = Voicing(67, 62, 59, 55)
        check = check_voice_leading(a, b, C, parse_roman("It+6", C), parse_roman("V", C))
        assert any("1̂ n'est pas la note doublée" in w for w in check.warnings)

    def test_saut_octave_averti(self) -> None:
        a = Voicing(66, 63, 60, 56)  # Ger+6 : F#4 Eb4 C4 Ab3
        b = Voicing(67, 59, 50, 43)  # basses et tenor sautent d'octave
        check = check_voice_leading(a, b, C, parse_roman("Ger+6", C), parse_roman("V", C))
        assert check.ok
        assert any("saut de plus d'une octave" in w for w in check.warnings)

    def test_realize_pair_it_et_fr(self) -> None:
        for text in ("It+6", "Fr+6"):
            pairs = realize_pair(C, parse_roman(text, C), parse_roman("V", C))
            assert pairs, text
            assert all(pair.check.ok for pair in pairs)
            for pair in pairs:
                for va, vb in zip(pair.first.parts, pair.second.parts):
                    if pc(va) in (8, 6):  # b6 et #4
                        assert pc(vb) == 7, pair.to_dict()

    def test_realize_pair_ger6(self) -> None:
        pairs = realize_pair(C, parse_roman("Ger+6", C), parse_roman("V", C))
        assert pairs
        assert all(pair.check.ok for pair in pairs)
        # toute réalisation dure traite bien la paire caractéristique
        for pair in pairs:
            for va, vb in zip(pair.first.parts, pair.second.parts):
                if pc(va) in (8, 6):
                    assert pc(vb) == 7, pair.to_dict()
