"""Regles musicales appliquees aux sequences de notes generees."""

from __future__ import annotations

from dataclasses import dataclass

from anamu_pipeline.core import Note

MAX_LEAP_SEMITONES = 12


def clamp_pitch(pitch: int, lo: int, hi: int) -> int:
    return min(max(pitch, lo), hi)


def fix_leaps(
    pitches: list[int],
    lo: int,
    hi: int,
    max_leap: int = MAX_LEAP_SEMITONES,
) -> list[int]:
    """Ramene les sauts trop grands vers un mouvement conjoint dans la direction opposee."""
    if not pitches:
        return []
    out = [clamp_pitch(pitches[0], lo, hi)]
    for p in pitches[1:]:
        p = clamp_pitch(p, lo, hi)
        prev = out[-1]
        if abs(p - prev) > max_leap:
            step = 1 if p > prev else -1
            p = clamp_pitch(prev + step, lo, hi)
        out.append(p)
    return out


def apply_voice_leading(
    melody: list[int],
    harmony_pitches: list[set[int]],
    lo: int,
    hi: int,
) -> list[int]:
    """Biaise la melodie vers les notes de l'accord courant quand elle est loin."""
    out: list[int] = []
    for i, p in enumerate(melody):
        p = clamp_pitch(p, lo, hi)
        if i < len(harmony_pitches) and harmony_pitches[i]:
            target = min(harmony_pitches[i], key=lambda h: abs(h - p))
            if abs(target - p) > 7:
                p = clamp_pitch((p + target) // 2, lo, hi)
        out.append(p)
    return out


def apply_density(keep: list[bool]) -> list[bool]:
    return keep


@dataclass(frozen=True)
class RuleSet:
    max_leap: int = MAX_LEAP_SEMITONES
    prefer_chord_tones: bool = True
    avoid_repeats: bool = True

    def post_process(
        self,
        pitches: list[int],
        lo: int,
        hi: int,
        harmony: list[set[int]] | None = None,
    ) -> list[int]:
        out = fix_leaps(pitches, lo, hi, self.max_leap)
        if self.prefer_chord_tones and harmony:
            out = apply_voice_leading(out, harmony, lo, hi)
        if self.avoid_repeats:
            for i in range(1, len(out)):
                if out[i] == out[i - 1]:
                    out[i] = clamp_pitch(out[i] + (1 if out[i] < hi else -1), lo, hi)
        return out


def velocities_for(
    offsets: list[float],
    rng_vel: list[int],
    lo: int,
    hi: int,
) -> list[int]:
    return [min(max(v, lo), hi) for v in rng_vel]
