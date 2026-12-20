"""Echelles musicales, degres et resolution de progressions d'accords."""

from __future__ import annotations

from dataclasses import dataclass

from anamu_pipeline.core.spec import GenerationSpec, normalize_tonic, tonic_to_pc

MODE_INTERVALS: dict[str, tuple[int, ...]] = {
    "major": (0, 2, 4, 5, 7, 9, 11),
    "minor": (0, 2, 3, 5, 7, 8, 10),
    "dorian": (0, 2, 3, 5, 7, 9, 10),
    "phrygian": (0, 1, 3, 5, 7, 8, 10),
    "lydian": (0, 2, 4, 6, 7, 9, 11),
    "mixolydian": (0, 2, 4, 5, 7, 9, 10),
    "locrian": (0, 1, 3, 5, 6, 8, 10),
}

_ROMAN_TO_DEGREE = {"i": 0, "ii": 1, "iii": 2, "iv": 3, "v": 4, "vi": 5, "vii": 6}

_CHORD_INTERVALS: dict[str, tuple[int, ...]] = {
    "": (0, 4, 7),
    "m": (0, 3, 7),
    "7": (0, 4, 7, 10),
    "maj7": (0, 4, 7, 11),
    "m7": (0, 3, 7, 10),
    "sus4": (0, 5, 7),
    "dim": (0, 3, 6),
    "aug": (0, 4, 8),
}

_SUFFIX = {v: k for k, v in _CHORD_INTERVALS.items() if k in ("", "m", "7", "maj7", "m7", "sus4", "dim", "aug")}

_PC_NAMES = ("C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B")


@dataclass(frozen=True, slots=True)
class Chord:
    """Accord resolu : fondamentale MIDI + intervals + symbole."""

    root: int  # pitch class 0-11
    kind: str  # "", "m", "7", ...
    pitches: tuple[int, ...]  # pitch classes contenus

    @property
    def symbol(self) -> str:
        return f"{_PC_NAMES[self.root % 12]}{self.kind}"

    def voicing(self, octave: int = 4) -> tuple[int, ...]:
        base = 12 * (octave + 1) + self.root
        return tuple(base + i for i in _CHORD_INTERVALS[self.kind])


def scale_pitches(tonic: str, mode: str, lo: int = 0, hi: int = 127) -> tuple[int, ...]:
    """Toutes les notes MIDI de l'echelle dans [lo, hi]."""
    intervals = MODE_INTERVALS[mode]
    root = tonic_to_pc(tonic)
    out: list[int] = []
    for p in range(lo, hi + 1):
        if (p - root) % 12 in intervals:
            out.append(p)
    return tuple(out)


def scale_degree_to_pitch(
    degree: int, tonic: str, mode: str, center: int = 60
) -> int:
    """Convertit un degre d'echelle (0-based, peut depasser 7) en note MIDI."""
    intervals = MODE_INTERVALS[mode]
    n = len(intervals)
    octave, idx = divmod(degree, n)
    root_pc = tonic_to_pc(tonic)
    base = 12 * (center // 12) + root_pc
    return base + 12 * octave + intervals[idx]


def parse_chord_symbol(symbol: str, tonic: str, mode: str) -> Chord:
    """Analyse 'C', 'Am', 'F#m7' ou 'IV', 'ii', 'V7' (romain relatif a la tonalite)."""
    sym = symbol.strip()
    if not sym:
        raise ValueError("symbole d'accord vide")
    root = tonic_to_pc(tonic)
    intervals = MODE_INTERVALS[mode]

    # numerotation romaine
    lowered = sym.lower()
    roman = ""
    i = 0
    while i < len(lowered) and lowered[i] in "ivx":
        roman += lowered[i]
        i += 1
    if roman and roman in _ROMAN_TO_DEGREE:
        degree = _ROMAN_TO_DEGREE[roman]
        suffix = sym[i:]
        third = (intervals[(degree + 2) % 7] - intervals[degree % 7]) % 12
        minor_third = third == 3
        if suffix in ("", "M"):
            kind = "m" if minor_third else ""
        elif suffix in ("m", "min"):
            kind = "m"
        elif suffix == "7":
            kind = "m7" if minor_third else "7"
        elif suffix in _CHORD_INTERVALS:
            kind = suffix
        else:
            raise ValueError(f"suffixe d'accord inconnu: {suffix!r}")
        pc = (root + intervals[degree % 7]) % 12
        return Chord(root=pc, kind=kind, pitches=_chord_pitches(pc, kind))

    # symbole absolu
    name = sym
    kind = ""
    for sfx in sorted(_CHORD_INTERVALS, key=len, reverse=True):
        if name.endswith(sfx) and len(name) > len(sfx):
            root_part = name[: len(name) - len(sfx)]
            if _is_note_name(root_part):
                kind = sfx
                name = root_part
                break
    if not _is_note_name(name):
        raise ValueError(f"symbole d'accord non reconnu: {symbol!r}")
    pc = tonic_to_pc(name)
    return Chord(root=pc, kind=kind, pitches=_chord_pitches(pc, kind))


def _is_note_name(name: str) -> bool:
    try:
        normalize_tonic(name)
        return True
    except ValueError:
        return False


def _chord_pitches(root: int, kind: str) -> tuple[int, ...]:
    return tuple(sorted((root + i) % 12 for i in _CHORD_INTERVALS[kind]))


def default_progression(mode: str) -> tuple[str, ...]:
    if mode == "major":
        return ("I", "V", "vi", "IV")
    return ("i", "VI", "III", "VII")


def resolve_progression(spec: GenerationSpec) -> tuple[Chord, ...]:
    """Progression d'accords par barre (cyclique jusqu'a n_bars)."""
    symbols = spec.chord_progression or default_progression(spec.mode)
    chords = [parse_chord_symbol(s, spec.tonic, spec.mode) for s in symbols]
    if not chords:
        raise ValueError("progression vide")
    out: list[Chord] = []
    for i in range(max(1, spec.n_bars)):
        out.append(chords[i % len(chords)])
    return tuple(out)
