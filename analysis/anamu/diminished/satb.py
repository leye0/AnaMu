"""Réalisation SATB des résolutions — chantier 10 (L7).

Relie les guides au niveau des classes de hauteur (`resolution`) à la conduite
à quatre voix réelle du module `anamu.harmony.voices` : les paires retournées
sont sans violation dure (parallèles, sensible non résolue, croisement),
exactement les mêmes évaluateurs que le reste du projet — une seule
connaissance, deux usages.

Perte déclarée : si la lecture n'est exprimable dans `key` que par une
secondaire `vii°7/x` (non réalisable par `harmony.realize`), aucune paire
n'est fabriquée et `ResolutionSatb.losses` le dit.
"""

from __future__ import annotations

from dataclasses import dataclass

from anamu.diminished.bridge import roman_for_reading
from anamu.diminished.core import DiminishedReading
from anamu.diminished.resolution import resolve_leading_tone
from anamu.harmony.chords import Quality, RomanChord
from anamu.harmony.pitch import Key, pc
from anamu.harmony.voices import VoiceLeading, realize_pair


def _roman_for_tonic(tonic_pc: int, key: Key, *, quality: str) -> RomanChord | None:
    """Chiffre romain de la triade portée par `tonic_pc` dans `key` (altération nulle d'abord)."""
    wanted = Quality.MAJ if quality == "major" else Quality.MIN
    matches: list[tuple[int, int, int]] = []
    for alter in range(-2, 3):
        for degree in range(1, 8):
            if key.degree_pc(degree, alter) == tonic_pc:
                matches.append((abs(alter), degree, alter))
    if not matches:
        return None
    _, degree, alter = min(matches)
    return RomanChord(degree=degree, alter=alter, quality=wanted)


@dataclass(frozen=True, slots=True)
class ResolutionSatb:
    """Paires SATB d'une résolution + guides et pertes associés."""

    source_roman: RomanChord
    target_roman: RomanChord | None
    pairs: tuple[VoiceLeading, ...]
    guides: tuple[object, ...]
    losses: tuple[str, ...] = ()

    @property
    def realized(self) -> bool:
        return bool(self.pairs)

    def to_dict(self) -> dict[str, object]:
        return {
            "source": self.source_roman.label(),
            "target": self.target_roman.label() if self.target_roman else None,
            "pair_count": len(self.pairs),
            "first_soprano_motion": (
                self.pairs[0].second.soprano - self.pairs[0].first.soprano
                if self.pairs
                else None
            ),
            "guides": [g.to_dict() for g in self.guides],  # type: ignore[union-attr]
            "losses": list(self.losses),
        }


def realize_resolution(
    reading: DiminishedReading,
    key: Key,
    *,
    target_quality: str = "major",
    limit: int = 8,
) -> ResolutionSatb:
    """Réalise SATB `vii°7 → I/i` pour une lecture exprimable dans `key`.

    Les guides (classes de hauteur) sont conservés à côté des paires pour
    confronte le niveau théorique et le niveau musical.
    """
    if target_quality not in ("major", "minor"):
        raise ValueError(f"qualité inconnue : {target_quality!r}")
    source = roman_for_reading(reading, key)
    target_pc = (pc(reading.root_pc) + 1) % 12
    target = _roman_for_tonic(target_pc, key, quality=target_quality)
    guides = resolve_leading_tone(reading.root_pc, target_pc, quality=target_quality)
    losses: list[str] = []
    if source.secondary:
        losses.append(
            f"lecture {source.label()} exprimée en secondaire : non réalisable "
            "par harmony.realize (secondaires réservées aux dominantes)"
        )
    if target is None:
        losses.append(f"triade cible @ {target_pc} hors fenêtre de degrés de key")
    if source.secondary or target is None:
        return ResolutionSatb(
            source_roman=source,
            target_roman=target,
            pairs=(),
            guides=guides,
            losses=tuple(losses),
        )
    pairs = realize_pair(key, source, target, limit=limit)
    if not pairs:
        losses.append("aucune paire SATB sans violation dure trouvée")
    return ResolutionSatb(
        source_roman=source,
        target_roman=target,
        pairs=pairs,
        guides=guides,
        losses=tuple(losses),
    )


__all__ = ["ResolutionSatb", "realize_resolution"]