"""Pont `anamu.harmony` — étiquettes et réalisations des diminuées (chantier 10).

Une seule connaissance, deux usages : ce module convertit les lectures de la
septième diminuée vers le vocabulaire `anamu.harmony.chords` (chiffres romains,
`Chord`) **sans dupliquer** les règles d'orthographe ni de qualité. Les pertes
sont déclarées (`BridgeNote`) quand une lecture ne se convertit pas littéralement.
"""

from __future__ import annotations

from dataclasses import dataclass

from anamu.diminished.core import DiminishedReading
from anamu.diminished.spellings import DiminishedSpelling
from anamu.harmony.chords import Chord, Quality, RomanChord
from anamu.harmony.pitch import Key, pc


@dataclass(frozen=True, slots=True)
class BridgeNote:
    """Conversion vers `anamu.harmony` avec pertes déclarées."""

    roman: RomanChord
    chord: Chord
    losses: tuple[str, ...] = ()

    def to_dict(self) -> dict[str, object]:
        return {
            "roman": self.roman.label(),
            "chord": self.chord.to_dict(),
            "losses": list(self.losses),
        }


def roman_for_reading(reading: DiminishedReading, key: Key) -> RomanChord:
    """Chiffre romain de la lecture dans `key`, même critère que `label()`.

    Le degré est cherché dans la gamme de `key` (altération nulle d'abord) :
    `vii°7` pour la sensible, `#i°7` pour le chromatisme. Si aucun degré ne
    tombe dans la fenêtre −2..2, la lecture est exprimée comme appliquée
    `vii°7/x` (cible = fond.+1) ; cette forme est **non réalisable** par
    `harmony.realize` (secondaires réservées aux dominantes) — perte déclarée
    par `harmony_bridge`.
    """
    root = pc(reading.root_pc)
    matches: list[tuple[int, int, int]] = []
    for alter in range(-2, 3):
        for degree in range(1, 8):
            if key.degree_pc(degree, alter) == root:
                matches.append((abs(alter), degree, alter))
    if matches:
        _, degree, alter = min(matches)
        return RomanChord(degree=degree, alter=alter, quality=Quality.DIM7)
    target_tonic = pc(root + 1)
    return RomanChord(
        degree=7, alter=0, quality=Quality.DIM7, secondary=_roman_tonic(target_tonic, key)
    )


def _roman_tonic(target_tonic: int, key: Key) -> str:
    """Tonique cible exprimée en chiffre romain de `key` (bII, III, #IV...)."""
    diff = (target_tonic - pc(key.tonic)) % 12
    if diff == 0:
        return "I"
    steps = {0: "I", 1: "bII", 2: "II", 3: "bIII", 4: "III", 5: "IV", 6: "bV", 7: "V", 8: "bVI", 9: "VI", 10: "bVII", 11: "VII"}
    return steps.get(diff, "I")


def chord_from_spelling(spelling: DiminishedSpelling) -> Chord:
    """`Chord` absolu depuis la graphie réelle (fondamentale = racine écrite)."""
    return Chord(root=spelling.root_pc, quality=Quality.DIM7)


def harmony_bridge(spelling: DiminishedSpelling, key: Key) -> BridgeNote:
    """Conversion complète avec déclaration des pertes (pas de basse observée)."""
    losses: list[str] = []
    chord = chord_from_spelling(spelling)
    reading = DiminishedReading(root_pc=spelling.root_pc, collection=_collection_of(spelling))
    roman = roman_for_reading(reading, key)
    if not spelling.well_spelled:
        losses.append(f"graphie extrême ({spelling.spelling_score} altérations)")
    losses.append("renversement non porté : fondamentale de lecture, pas de basse observée")
    return BridgeNote(roman=roman, chord=chord, losses=tuple(losses))


def _collection_of(spelling: DiminishedSpelling):
    from anamu.diminished.core import DiminishedCollection

    return DiminishedCollection(frozenset(spelling.pcs))
