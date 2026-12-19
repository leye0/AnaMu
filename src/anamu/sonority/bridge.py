"""Pont entre lectures de sonorite et vocabulaire harmonique — chantier 01.

Convertit une `Lecture` (fondamentale + qualite + renversement + incompletude)
en objets du vocabulaire existant `anamu.harmony` (Chord, RomanChord), sans
recopier ce vocabulaire. Les informations propres a H01 (coquille, sans
fondamentale, notes etrangeres) restent accessibles via la `Lecture` d'origine.

Convention : l'adaptateur **declare les pertes** — un accord sans fondamentale
est converti en `Chord` avec la fondamentale candidate, mais `rootless` reste
lisible dans la lecture source.
"""

from __future__ import annotations

from dataclasses import dataclass

from anamu.harmony.chords import Chord as HarmonyChord
from anamu.harmony.chords import Quality as HarmonyQuality
from anamu.harmony.chords import RomanChord
from anamu.harmony.chords import label as harmony_label
from anamu.harmony.pitch import Key

from .qualities import Quality as SonorityQuality
from .reading import Lecture

#: correspondance qualité de sonorite -> qualite harmonique existante
_QUALITY_MAP: dict[SonorityQuality, HarmonyQuality] = {
    SonorityQuality.MAJ: HarmonyQuality.MAJ,
    SonorityQuality.MIN: HarmonyQuality.MIN,
    SonorityQuality.DIM: HarmonyQuality.DIM,
    SonorityQuality.AUG: HarmonyQuality.AUG,
    SonorityQuality.DOM7: HarmonyQuality.DOM7,
    SonorityQuality.MAJ7: HarmonyQuality.MAJ7,
    SonorityQuality.MIN7: HarmonyQuality.MIN7,
    SonorityQuality.MINMAJ7: HarmonyQuality.MAJ7,  # perte declaree : pas de MINMAJ7 harmonique
    SonorityQuality.HALFDIM7: HarmonyQuality.HALFDIM7,
    SonorityQuality.DIM7: HarmonyQuality.DIM7,
    SonorityQuality.MAJ6: HarmonyQuality.MAJ,  # perte declaree : la sixte n'a pas de qualite dediee
    SonorityQuality.MIN6: HarmonyQuality.MIN,  # perte declaree
}


@dataclass(frozen=True, slots=True)
class HarmonyBridge:
    """Resultat de la conversion d'une lecture vers le vocabulaire harmonique."""

    chord: HarmonyChord
    roman: RomanChord
    losses: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "chord": self.chord.to_dict(),
            "roman": self.roman.label(),
            "losses": list(self.losses),
        }


def to_harmony_chord(lecture: Lecture) -> HarmonyChord:
    """Convertit la fondamentale + qualite + basse d'une lecture en `harmony.Chord`."""
    quality = _QUALITY_MAP[lecture.quality]
    return HarmonyChord(root=lecture.root, quality=quality, bass=lecture.bass_pc)


def to_roman(lecture: Lecture, key: Key) -> RomanChord:
    """Chiffre la lecture dans une tonalite via `anamu.harmony.label`."""
    return harmony_label(to_harmony_chord(lecture), key)


def bridge(lecture: Lecture, key: Key) -> HarmonyBridge:
    """Conversion complete avec declaration des pertes de vocabulaire."""
    losses: list[str] = []
    if lecture.quality is SonorityQuality.MINMAJ7:
        losses.append("qualite minmaj7 ramenee a maj7 (perte de la tierce mineure)")
    if lecture.quality is SonorityQuality.MAJ6:
        losses.append("qualite maj6 ramenee a maj (la sixte est une extension)")
    if lecture.quality is SonorityQuality.MIN6:
        losses.append("qualite min6 ramenee a min (la sixte est une extension)")
    if lecture.rootless:
        losses.append("accord sans fondamentale : la fondamentale candidate est fournie au Chord, mais elle n'est pas dans la sonorite")
    if lecture.foreign_bass:
        losses.append("basse independante : le renversement n'est pas encode dans harmony.Chord")
    if lecture.incomplete:
        missing = ", ".join(str(i) for i in lecture.completeness.missing_core)
        losses.append(f"accord incomplet : noyau manquant ({missing})")
    return HarmonyBridge(
        chord=to_harmony_chord(lecture),
        roman=to_roman(lecture, key),
        losses=tuple(losses),
    )
