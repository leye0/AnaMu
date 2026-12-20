"""Conduite des voix entre sonorites — chantier 01 (H01).

Decrit le **mouvement** des notes entre deux sonorites consecutives :
tons communs, mouvements conjoints/disjoints, paralleles de quintes et
d'octaves. C'est le complement des renversements : la meme progression peut
etre lue de facon differente selon la conduite.

Le module decrit geometriquement — il ne qualifie pas une conduite de
« correcte » selon un style donne.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Sequence

from .models import Sonority, pc


@dataclass(frozen=True, slots=True)
class VoiceMove:
    """Mouvement d'une paire de notes entre deux sonorites."""

    from_key: int
    to_key: int
    interval: int
    conjoint: bool
    common_tone: bool

    @property
    def from_pc(self) -> int:
        return pc(self.from_key)

    @property
    def to_pc(self) -> int:
        return pc(self.to_key)

    def to_dict(self) -> dict[str, object]:
        return {
            "from_key": self.from_key,
            "to_key": self.to_key,
            "interval": self.interval,
            "conjoint": self.conjoint,
            "common_tone": self.common_tone,
        }


@dataclass(frozen=True, slots=True)
class VoiceLeading:
    """Conduite des voix entre deux sonorites."""

    from_keys: tuple[int, ...]
    to_keys: tuple[int, ...]
    moves: tuple[VoiceMove, ...]
    common_tones: tuple[int, ...]
    stepwise_count: int
    leap_count: int
    parallel_fifths: bool
    parallel_octaves: bool

    @property
    def size(self) -> int:
        return len(self.moves)

    @property
    def has_common_tones(self) -> bool:
        return bool(self.common_tones)

    @property
    def all_stepwise(self) -> bool:
        return self.leap_count == 0 and self.size > 0

    def to_dict(self) -> dict[str, object]:
        return {
            "from_keys": list(self.from_keys),
            "to_keys": list(self.to_keys),
            "moves": [m.to_dict() for m in self.moves],
            "common_tones": list(self.common_tones),
            "stepwise_count": self.stepwise_count,
            "leap_count": self.leap_count,
            "parallel_fifths": self.parallel_fifths,
            "parallel_octaves": self.parallel_octaves,
        }


def _pair_moves(from_keys: tuple[int, ...], to_keys: tuple[int, ...]) -> tuple[VoiceMove, ...]:
    """Apparie les notes de deux sonorites par la plus proche dans l'ordre.

    Strategie gloutonne : chaque note de depart est liee a la note d'arrivee
    la plus proche non encore utilisee. C'est un appariement simplifie, pas
    une affectation de voix canonique (qui exigerait des identites de voix).
    """
    if not from_keys or not to_keys:
        return ()
    remaining = sorted(to_keys)
    moves: list[VoiceMove] = []
    for source in sorted(from_keys):
        if not remaining:
            break
        best = min(remaining, key=lambda t: abs(t - source))
        remaining.remove(best)
        interval = best - source
        moves.append(
            VoiceMove(
                from_key=source,
                to_key=best,
                interval=interval,
                conjoint=abs(interval) <= 2,
                common_tone=pc(source) == pc(best),
            )
        )
    return tuple(moves)


def _has_parallel(moves: tuple[VoiceMove, ...], interval_size: int) -> bool:
    """Paralleles exactes : deux voix a l'intervalle donne, mouvement dans le meme sens.

    L'intervalle est mesure **entre les deux voix** (pas le mouvement) :
    quintes paralleles = intervalle 7 entre les voix, octaves = 12.
    """
    for i, a in enumerate(moves):
        for b in moves[i + 1 :]:
            from_gap = abs(a.from_key - b.from_key)
            to_gap = abs(a.to_key - b.to_key)
            if from_gap == interval_size and to_gap == interval_size:
                if a.interval > 0 and b.interval > 0:
                    return True
                if a.interval < 0 and b.interval < 0:
                    return True
    return False


def voice_leading(
    from_sonority: Sonority | Sequence[int],
    to_sonority: Sonority | Sequence[int],
) -> VoiceLeading:
    """Conduite des voix entre deux sonorites consecutives."""
    if isinstance(from_sonority, Sonority):
        from_keys = from_sonority.registered_keys
    else:
        from_keys = tuple(sorted(int(k) for k in from_sonority))  # type: ignore[union-attr]
    if isinstance(to_sonority, Sonority):
        to_keys = to_sonority.registered_keys
    else:
        to_keys = tuple(sorted(int(k) for k in to_sonority))  # type: ignore[union-attr]

    moves = _pair_moves(from_keys, to_keys)
    common = tuple(sorted({m.from_key for m in moves if m.common_tone}))
    stepwise = sum(1 for m in moves if m.conjoint)
    leaps = sum(1 for m in moves if not m.conjoint)
    return VoiceLeading(
        from_keys=from_keys,
        to_keys=to_keys,
        moves=moves,
        common_tones=common,
        stepwise_count=stepwise,
        leap_count=leaps,
        parallel_fifths=_has_parallel(moves, 7),
        parallel_octaves=_has_parallel(moves, 12),
    )


def sequence_voice_leading(
    sonorities: Sequence[Sonority | Sequence[int]],
) -> tuple[VoiceLeading, ...]:
    """Conduite des voix sur toute une progression."""
    items = [
        s if isinstance(s, Sonority) else Sonority.from_keys(int(k) for k in s)
        for s in sonorities
    ]
    return tuple(voice_leading(items[i], items[i + 1]) for i in range(len(items) - 1))
