"""GenerationSpec — contraintes d'entree pour la generation de Score."""

from __future__ import annotations

from dataclasses import dataclass, field
from types import MappingProxyType
from typing import Any, Mapping, Sequence

MODES = ("major", "minor", "dorian", "phrygian", "lydian", "mixolydian", "locrian")
DEFAULT_MODES = ("major", "minor")

_PITCH_NAMES = ("C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B")


def normalize_tonic(tonic: str) -> str:
    if not isinstance(tonic, str) or not tonic:
        raise ValueError("tonic invalide")
    t = tonic.strip()
    aliases = {"Db": "C#", "Eb": "D#", "Gb": "F#", "Ab": "G#", "Bb": "A#",
               "E#": "F", "B#": "C", "Cb": "B", "Fb": "E"}
    t = aliases.get(t, t)
    if t not in _PITCH_NAMES:
        raise ValueError(f"tonic inconnu: {tonic!r}")
    return t


def tonic_to_pc(tonic: str) -> int:
    return _PITCH_NAMES.index(normalize_tonic(tonic))


@dataclass(frozen=True)
class GenerationSpec:
    """Contraintes deterministes de generation. Toute generation prend une seed."""

    seed: int
    length_beats: float = 16.0
    tempo_bpm: float = 120.0
    ticks_per_beat: int = 480
    time_signature: tuple[int, int] = (4, 4)
    tonic: str = "C"
    mode: str = "major"
    chord_progression: tuple[str, ...] = ()
    pitch_range: tuple[int, int] = (48, 84)
    density: float = 0.5
    velocity_range: tuple[int, int] = (64, 112)
    style: str = "default"
    swing: float = 0.0
    constraints: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not isinstance(self.seed, int) or isinstance(self.seed, bool):
            raise TypeError("seed doit etre un int")
        if not (1.0 <= float(self.length_beats) <= 10_000.0):
            raise ValueError(f"length_beats hors bornes: {self.length_beats}")
        if not (20.0 <= float(self.tempo_bpm) <= 400.0):
            raise ValueError(f"tempo_bpm hors bornes: {self.tempo_bpm}")
        if not isinstance(self.ticks_per_beat, int) or self.ticks_per_beat < 24:
            raise ValueError(f"ticks_per_beat invalide: {self.ticks_per_beat}")
        ts = tuple(self.time_signature)
        if len(ts) != 2 or not isinstance(ts[0], int) or not isinstance(ts[1], int):
            raise ValueError("time_signature doit etre (int, int)")
        num, den = ts
        if not (1 <= num <= 32) or den not in (1, 2, 4, 8, 16, 32):
            raise ValueError(f"time_signature invalide: {ts}")
        if self.mode not in MODES:
            raise ValueError(f"mode invalide: {self.mode!r}")
        tonic = normalize_tonic(self.tonic)
        object.__setattr__(self, "tonic", tonic)
        lo, hi = self.pitch_range
        if not (isinstance(lo, int) and isinstance(hi, int) and 0 <= lo <= hi <= 127):
            raise ValueError(f"pitch_range invalide: {self.pitch_range}")
        if not (0.0 <= float(self.density) <= 1.0):
            raise ValueError(f"density doit etre dans [0, 1], recu {self.density}")
        vlo, vhi = self.velocity_range
        if not (isinstance(vlo, int) and isinstance(vhi, int) and 1 <= vlo <= vhi <= 127):
            raise ValueError(f"velocity_range invalide: {self.velocity_range}")
        if not (0.0 <= float(self.swing) <= 1.0):
            raise ValueError(f"swing doit etre dans [0, 1], recu {self.swing}")
        chords = tuple(str(c) for c in self.chord_progression)
        object.__setattr__(self, "time_signature", (num, den))
        object.__setattr__(self, "chord_progression", chords)
        object.__setattr__(self, "pitch_range", (lo, hi))
        object.__setattr__(self, "velocity_range", (vlo, vhi))
        object.__setattr__(self, "constraints", MappingProxyType(dict(self.constraints)))

    @property
    def total_ticks(self) -> int:
        return int(round(self.length_beats * self.ticks_per_beat))

    @property
    def beats_per_bar(self) -> int:
        return self.time_signature[0]

    @property
    def n_bars(self) -> int:
        return int(round(self.length_beats / self.beats_per_bar))

    @property
    def tonic_pc(self) -> int:
        return tonic_to_pc(self.tonic)

    def with_seed(self, seed: int) -> GenerationSpec:
        return GenerationSpec(
            seed=seed,
            length_beats=self.length_beats,
            tempo_bpm=self.tempo_bpm,
            ticks_per_beat=self.ticks_per_beat,
            time_signature=self.time_signature,
            tonic=self.tonic,
            mode=self.mode,
            chord_progression=self.chord_progression,
            pitch_range=self.pitch_range,
            density=self.density,
            velocity_range=self.velocity_range,
            style=self.style,
            swing=self.swing,
            constraints=dict(self.constraints),
        )

    @classmethod
    def from_mapping(cls, data: Mapping[str, Any]) -> GenerationSpec:
        known = {
            "seed", "length_beats", "tempo_bpm", "ticks_per_beat", "time_signature",
            "tonic", "mode", "chord_progression", "pitch_range", "density",
            "velocity_range", "style", "swing", "constraints",
        }
        kwargs: dict[str, Any] = {}
        constraints = dict(data.get("constraints") or {})
        for k, v in data.items():
            if k in known:
                kwargs[k] = v
            else:
                constraints[k] = v
        if "time_signature" in kwargs and isinstance(kwargs["time_signature"], Sequence):
            kwargs["time_signature"] = tuple(kwargs["time_signature"])
        if "chord_progression" in kwargs and isinstance(kwargs["chord_progression"], Sequence):
            kwargs["chord_progression"] = tuple(kwargs["chord_progression"])
        for rk in ("pitch_range", "velocity_range"):
            if rk in kwargs and isinstance(kwargs[rk], Sequence):
                kwargs[rk] = tuple(kwargs[rk])
        kwargs["constraints"] = constraints
        if "seed" not in kwargs:
            raise ValueError("seed est obligatoire")
        return cls(**kwargs)

    def to_dict(self) -> dict[str, Any]:
        return {
            "seed": self.seed,
            "length_beats": self.length_beats,
            "tempo_bpm": self.tempo_bpm,
            "ticks_per_beat": self.ticks_per_beat,
            "time_signature": list(self.time_signature),
            "tonic": self.tonic,
            "mode": self.mode,
            "chord_progression": list(self.chord_progression),
            "pitch_range": list(self.pitch_range),
            "density": self.density,
            "velocity_range": list(self.velocity_range),
            "style": self.style,
            "swing": self.swing,
            "constraints": dict(self.constraints),
        }
