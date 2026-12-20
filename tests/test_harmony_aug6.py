"""Tests des sixtes augmentées : graphies, résolutions, équivalences enharmoniques (H12)."""

from __future__ import annotations

import pytest

from anamu.harmony.aug6 import (
    AUG6_VARIANT_LABELS,
    AUG6_VARIANTS,
    aug6_pcs,
    aug6_tones,
    compare_variants,
    direct_resolution,
    enharmonic_reading,
    graphie,
    resolution_report,
    six_four_route,
)
from anamu.harmony.chords import Quality, parse_roman, realize
from anamu.harmony.pitch import Key

C = Key.parse("C")
AM = Key.parse("Am")


class TestGraphies:
    def test_variantes_et_libelles(self) -> None:
        assert AUG6_VARIANTS == (Quality.ITA6, Quality.FRA6, Quality.GER6)
        assert AUG6_VARIANT_LABELS[Quality.ITA6] == "It+6"
        assert AUG6_VARIANT_LABELS[Quality.FRA6] == "Fr+6"
        assert AUG6_VARIANT_LABELS[Quality.GER6] == "Ger+6"

    def test_graphie_do_majeur(self) -> None:
        assert graphie(C, Quality.ITA6).spellings == ("Ab", "C", "F#")
        assert graphie(C, Quality.FRA6).spellings == ("Ab", "C", "D", "F#")
        assert graphie(C, Quality.GER6).spellings == ("Ab", "C", "Eb", "F#")

    def test_graphie_la_mineur(self) -> None:
        # b6 en majeur, 6 naturelle en mineur ; #4 identique
        assert graphie(AM, Quality.ITA6).spellings == ("F", "A", "D#")
        assert graphie(AM, Quality.FRA6).spellings == ("F", "A", "B", "D#")
        assert graphie(AM, Quality.GER6).spellings == ("F", "A", "C", "D#")

    def test_roles_et_etiquettes(self) -> None:
        it = graphie(C, Quality.ITA6)
        assert [tone.role for tone in it.tones] == ["sixth", "tonic", "sharp_four"]
        assert [tone.label for tone in it.tones] == ["b6", "1", "#4"]
        fr = graphie(C, Quality.FRA6)
        assert fr.tones[2].label == "2"
        ger = graphie(C, Quality.GER6)
        assert ger.tones[2].label == "b3"
        # en mineur, la sixte et la tierce ne sont pas altérées
        ger_am = graphie(AM, Quality.GER6)
        assert [tone.label for tone in ger_am.tones] == ["6", "1", "3", "#4"]

    def test_tons_communs_et_pcs(self) -> None:
        shared = {tone.pitch_class for tone in graphie(C, Quality.ITA6).tones}
        for quality in AUG6_VARIANTS:
            assert shared <= aug6_pcs(C, quality)
        # It ⊂ Ger, la française ajoute 2̂ (D), l'allemande b3̂ (Eb)
        assert aug6_pcs(C, Quality.ITA6) == frozenset({8, 0, 6})
        assert aug6_pcs(C, Quality.FRA6) == frozenset({8, 0, 2, 6})
        assert aug6_pcs(C, Quality.GER6) == frozenset({8, 0, 3, 6})

    def test_coherence_avec_realize(self) -> None:
        # la fondamentale est le 6e degré (b6 en majeur) — cf. chords.realize
        for label, expected in (
            ("It+6", graphie(C, Quality.ITA6)),
            ("Fr+6", graphie(C, Quality.FRA6)),
            ("Ger+6", graphie(C, Quality.GER6)),
        ):
            chord = realize(parse_roman(label, C), C)
            assert chord.root == expected.tones[0].pitch_class
            assert frozenset(chord.pcs) == aug6_pcs(C, expected.quality)

    def test_variante_inconnue(self) -> None:
        with pytest.raises(ValueError):
            aug6_tones(C, Quality.DOM7)
        with pytest.raises(ValueError):
            aug6_pcs(C, Quality.MAJ)


class TestResolutionsDirectes:
    def test_invariants_communs(self) -> None:
        for quality in AUG6_VARIANTS:
            motions, _, _ = direct_resolution(C, quality)
            by_role = {motion.role: motion for motion in motions if motion.role != "tonic"}
            assert by_role["sixth"].to_spelling == "G"  # b6 → 5
            assert by_role["sharp_four"].to_spelling == "G"  # #4 → 5 (octave)
            tonic_targets = [m.to_spelling for m in motions if m.role == "tonic"]
            assert "B" in tonic_targets  # 1 → 7

    def test_francaise_ton_commun(self) -> None:
        motions, risk, note = direct_resolution(C, Quality.FRA6)
        assert risk is False
        by_role = {motion.role: motion for motion in motions}
        assert by_role["second"].to_spelling == "D"  # 2̂ commun avec V
        assert by_role["second"].to_pitch_class == 2
        assert "quinte" in note or "commun" in note

    def test_italienne_doublure(self) -> None:
        motions, risk, _ = direct_resolution(C, Quality.ITA6)
        assert risk is False
        # 1̂ doublé : une voix va à 7̂ (B), la doublure à 2̂ (D)
        targets = sorted(motion.to_spelling for motion in motions)
        assert targets == ["B", "D", "G", "G"]

    def test_allemande_quintes_paralleles(self) -> None:
        motions, risk, note = direct_resolution(C, Quality.GER6)
        assert risk is True
        assert "quintes parallèles" in note
        by_role = {motion.role: motion for motion in motions}
        assert by_role["third"].to_spelling == "D"  # b3 → 2

    def test_resolution_mineur(self) -> None:
        motions, risk, _ = direct_resolution(AM, Quality.GER6)
        assert risk is True
        by_role = {motion.role: motion for motion in motions}
        assert by_role["sixth"].to_spelling == "E"  # 6 → 5
        assert by_role["sharp_four"].to_spelling == "E"
        assert by_role["tonic"].to_spelling == "G#"  # sensible mineure


class TestRouteSixQuatre:
    def test_route_allemande_mineur(self) -> None:
        route = six_four_route(AM)
        assert route is not None
        # F-A-C-D# → E-A-C (i6/4 = E-A-C) puis E-G#-B
        assert route.six_four_spellings == ("E", "A", "C")
        to_64 = {motion.role: motion for motion in route.to_six_four}
        assert to_64["sixth"].to_spelling == "E"
        assert to_64["sharp_four"].to_spelling == "E"
        assert to_64["tonic"].to_spelling == "A"  # 1̂ tenu
        assert to_64["third"].to_spelling == "C"  # 3̂ tenu
        assert to_64["third"].chromatic is False
        to_v = {motion.role: motion for motion in route.to_dominant}
        assert to_v["tonic"].to_spelling == "G#"
        assert to_v["third"].to_spelling == "B"

    def test_route_allemande_majeur_chromatique(self) -> None:
        route = six_four_route(C)
        assert route is not None
        assert route.six_four_spellings == ("G", "C", "E")
        to_64 = {motion.role: motion for motion in route.to_six_four}
        # en majeur le b3 de Ger+6 doit monter chromatiquement vers la tierce
        assert to_64["third"].to_spelling == "E"
        assert to_64["third"].chromatic is True

    def test_report_reserve_route_a_allemande(self) -> None:
        assert resolution_report(C, Quality.ITA6).via_six_four is None
        assert resolution_report(C, Quality.FRA6).via_six_four is None
        assert resolution_report(C, Quality.GER6).via_six_four is not None


class TestEquivalencesEnharmoniques:
    def test_allemande_septieme_completes(self) -> None:
        reading = enharmonic_reading(C, Quality.GER6)
        assert reading.label == "V7/bII"
        assert reading.partner_quality == "dom7"
        assert reading.deceptive is True
        assert reading.spellings == ("Ab", "C", "Eb", "Gb")
        assert reading.respelled == ("F# → Gb",)
        assert reading.target_label == "bII"
        assert reading.target_spellings == ("Db", "F", "Ab")

    def test_italienne_septieme_incomplete(self) -> None:
        reading = enharmonic_reading(C, Quality.ITA6)
        assert reading.label == "V7 incomplet/bII"
        assert "incomplet" in reading.partner_quality
        assert reading.spellings == ("Ab", "C", "Gb")  # sans quinte
        assert reading.deceptive is True
        assert reading.target_spellings == ("Db", "F", "Ab")

    def test_francaise_quinte_bemol_sur_2(self) -> None:
        reading = enharmonic_reading(C, Quality.FRA6)
        assert reading.label == "V7b5/V"
        assert reading.root_role == "second"
        assert reading.deceptive is False
        # rotation : D-F#-Ab-C = D7♭5 (dominante altérée de V)
        assert reading.spellings == ("D", "F#", "Ab", "C")
        assert reading.target_label == "V"
        assert reading.target_spellings == ("G", "B", "D")
        assert reading.respelled == ()

    def test_enharmonique_mineur(self) -> None:
        reading = enharmonic_reading(AM, Quality.GER6)
        # F-A-C-D# ≈ F-A-C-Eb = F7 = V7/Bb (bII de la mineur)
        assert reading.spellings == ("F", "A", "C", "Eb")
        assert reading.respelled == ("D# → Eb",)
        assert reading.target_spellings == ("Bb", "D", "F")

    def test_variante_inconnue(self) -> None:
        with pytest.raises(ValueError):
            enharmonic_reading(C, Quality.MIN7)


class TestComparaison:
    def test_comparaison_do_majeur(self) -> None:
        comparison = compare_variants(C)
        assert comparison.key == {"tonic": "C", "mode": "major"}
        assert comparison.shared_roles == ("sixth", "tonic", "sharp_four")
        assert comparison.shared_spellings == ("Ab", "C", "F#")
        assert [variant.label for variant in comparison.variants] == ["It+6", "Fr+6", "Ger+6"]
        assert len(comparison.resolutions) == 3

    def test_serialisation(self) -> None:
        payload = compare_variants(AM).to_dict()
        assert payload["key"]["mode"] == "minor"
        assert payload["shared_spellings"] == ["F", "A", "D#"]
        ger = payload["resolutions"][2]
        assert ger["label"] == "Ger+6"
        assert ger["parallel_fifth_risk"] is True
        assert ger["via_six_four"] is not None
        assert ger["enharmonic"]["deceptive"] is True

    def test_lecture_concurrente_non_tranchee(self) -> None:
        # la sonorité de Ger+6 porte deux lectures : aucune n'est supprimée
        reading = enharmonic_reading(C, Quality.GER6)
        direct, risk, _ = direct_resolution(C, Quality.GER6)
        assert risk is True  # la lecture directe garde son risque signalé
        assert reading.deceptive is True  # la lecture enharmonique reste disponible
        assert len(direct) == 4
