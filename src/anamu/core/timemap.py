"""TimeMap — source de verite unique tick <-> seconde.

Conversions ad hoc interdites dans tout le reste du code.
"""

from __future__ import annotations

from bisect import bisect_right
from dataclasses import dataclass, field
from typing import Sequence

DEFAULT_TICKS_PER_BEAT = 480
DEFAULT_BPM = 120.0
MIN_BPM = 1.0
MAX_BPM = 1000.0


def _check_tick(value: int, name: str = "tick") -> None:
    if not isinstance(value, int) or isinstance(value, bool):
        raise TypeError(f"{name} doit etre un int")
    if value < 0:
        raise ValueError(f"{name} doit etre >= 0")


@dataclass(frozen=True, slots=True)
class TempoEvent:
    tick: int
    bpm: float

    def __post_init__(self) -> None:
        _check_tick(self.tick, "tick")
        if not isinstance(self.bpm, (int, float)) or isinstance(self.bpm, bool):
            raise TypeError("bpm doit etre numerique")
        if not (MIN_BPM <= float(self.bpm) <= MAX_BPM):
            raise ValueError(f"bpm doit etre dans [{MIN_BPM}, {MAX_BPM}], recu {self.bpm}")


@dataclass(frozen=True, slots=True)
class MeterEvent:
    tick: int
    numerator: int
    denominator: int

    def __post_init__(self) -> None:
        _check_tick(self.tick, "tick")
        if not isinstance(self.numerator, int) or not (1 <= self.numerator <= 32):
            raise ValueError(f"numerator doit etre dans [1, 32], recu {self.numerator}")
        if self.denominator not in (1, 2, 4, 8, 16, 32):
            raise ValueError(f"denominator invalide: {self.denominator}")


@dataclass(frozen=True)
class TimeMap:
    """Table tempo/mesure ; conversions exactes tick <-> seconde <-> battement.

    Invariants :
    - ticks_per_beat >= 1
    - exactement un TempoEvent et un MeterEvent a tick 0 (apres normalisation)
    - listes triees par tick strictement croissant
    """

    ticks_per_beat: int = DEFAULT_TICKS_PER_BEAT
    tempo_events: tuple[TempoEvent, ...] = (TempoEvent(0, DEFAULT_BPM),)
    meter_events: tuple[MeterEvent, ...] = (MeterEvent(0, 4, 4),)
    _tempo_ticks: tuple[int, ...] = field(init=False, repr=False, compare=False, default=())
    _sec_at_tempo: tuple[float, ...] = field(init=False, repr=False, compare=False, default=())
    _meter_ticks: tuple[int, ...] = field(init=False, repr=False, compare=False, default=())

    def __post_init__(self) -> None:
        if not isinstance(self.ticks_per_beat, int) or self.ticks_per_beat < 1:
            raise ValueError(f"ticks_per_beat doit etre >= 1, recu {self.ticks_per_beat}")

        tempo = self._normalize_tempos(self.tempo_events)
        meter = self._normalize_meters(self.meter_events)
        object.__setattr__(self, "tempo_events", tempo)
        object.__setattr__(self, "meter_events", meter)

        tempo_ticks = tuple(e.tick for e in tempo)
        sec_at: list[float] = [0.0]
        for i in range(1, len(tempo)):
            prev = tempo[i - 1]
            dticks = tempo[i].tick - prev.tick
            dsec = (dticks / self.ticks_per_beat) * (60.0 / float(prev.bpm))
            sec_at.append(sec_at[-1] + dsec)
        object.__setattr__(self, "_tempo_ticks", tempo_ticks)
        object.__setattr__(self, "_sec_at_tempo", tuple(sec_at))
        object.__setattr__(self, "_meter_ticks", tuple(e.tick for e in meter))

    # ------------------------------------------------------------------ #

    @staticmethod
    def _normalize_tempos(events: Sequence[TempoEvent]) -> tuple[TempoEvent, ...]:
        if not events:
            return (TempoEvent(0, DEFAULT_BPM),)
        evs = sorted(events, key=lambda e: e.tick)
        by_tick: dict[int, TempoEvent] = {}
        for e in evs:
            by_tick[e.tick] = e  # le dernier declare gagne
        ordered = [by_tick[t] for t in sorted(by_tick)]
        if ordered[0].tick != 0:
            ordered.insert(0, TempoEvent(0, DEFAULT_BPM))
        return tuple(ordered)

    @staticmethod
    def _normalize_meters(events: Sequence[MeterEvent]) -> tuple[MeterEvent, ...]:
        if not events:
            return (MeterEvent(0, 4, 4),)
        evs = sorted(events, key=lambda e: e.tick)
        by_tick: dict[int, MeterEvent] = {}
        for e in evs:
            by_tick[e.tick] = e
        ordered = [by_tick[t] for t in sorted(by_tick)]
        if ordered[0].tick != 0:
            ordered.insert(0, MeterEvent(0, 4, 4))
        return tuple(ordered)

    # ------------------------------------------------------------------ #
    # Conversions
    # ------------------------------------------------------------------ #

    def tick_to_seconds(self, tick: int) -> float:
        _check_tick(tick)
        ticks = self._tempo_ticks
        idx = bisect_right(ticks, tick) - 1
        e = self.tempo_events[idx]
        base = self._sec_at_tempo[idx]
        return base + ((tick - e.tick) / self.ticks_per_beat) * (60.0 / float(e.bpm))

    def seconds_to_tick(self, seconds: float) -> int:
        if not isinstance(seconds, (int, float)) or isinstance(seconds, bool):
            raise TypeError("seconds doit etre numerique")
        if seconds <= 0:
            return 0
        secs = self._sec_at_tempo
        idx = bisect_right(secs, seconds) - 1
        idx = max(0, min(idx, len(secs) - 1))
        e = self.tempo_events[idx]
        rel = seconds - secs[idx]
        ticks = e.tick + rel * (float(e.bpm) / 60.0) * self.ticks_per_beat
        return int(round(ticks))

    def beat_to_tick(self, beat: float) -> int:
        if not isinstance(beat, (int, float)) or isinstance(beat, bool):
            raise TypeError("beat doit etre numerique")
        return int(round(beat * self.ticks_per_beat))

    def tick_to_beat(self, tick: int) -> float:
        _check_tick(tick)
        return tick / self.ticks_per_beat

    def tick_to_bar_beat(self, tick: int) -> tuple[int, float]:
        """Retourne (index de bar 0-based, position en battements dans la barre).

        Convention MIDI : un changement de signature reinitialise la barre.
        """
        _check_tick(tick)
        active = max(bisect_right(self._meter_ticks, tick) - 1, 0)
        bars = 0
        for i in range(active):
            ev = self.meter_events[i]
            seg_ticks = self.meter_events[i + 1].tick - ev.tick
            bars += seg_ticks // (self.ticks_per_beat * ev.numerator)
        ev = self.meter_events[active]
        seg_ticks = tick - ev.tick
        tpb_bar = self.ticks_per_beat * ev.numerator
        bars += seg_ticks // tpb_bar
        leftover = seg_ticks % tpb_bar
        return bars, leftover / self.ticks_per_beat

    def tick_to_milliseconds(self, tick: int) -> int:
        return int(round(self.tick_to_seconds(tick) * 1000.0))

    # ------------------------------------------------------------------ #
    # Acces
    # ------------------------------------------------------------------ #

    def tempo_at_tick(self, tick: int) -> TempoEvent:
        _check_tick(tick)
        idx = bisect_right(self._tempo_ticks, tick) - 1
        return self.tempo_events[max(idx, 0)]

    def bpm_at_tick(self, tick: int) -> float:
        return float(self.tempo_at_tick(tick).bpm)

    def meter_at_tick(self, tick: int) -> MeterEvent:
        _check_tick(tick)
        idx = bisect_right(self._meter_ticks, tick) - 1
        return self.meter_events[max(idx, 0)]

    def duration_seconds(self, last_tick: int) -> float:
        return self.tick_to_seconds(last_tick)

    # ------------------------------------------------------------------ #
    # Fabriques
    # ------------------------------------------------------------------ #

    @classmethod
    def constant(
        cls,
        bpm: float = DEFAULT_BPM,
        ticks_per_beat: int = DEFAULT_TICKS_PER_BEAT,
        numerator: int = 4,
        denominator: int = 4,
    ) -> TimeMap:
        return cls(
            ticks_per_beat=ticks_per_beat,
            tempo_events=(TempoEvent(0, float(bpm)),),
            meter_events=(MeterEvent(0, numerator, denominator),),
        )

    def with_tempo(self, tick: int, bpm: float) -> TimeMap:
        return TimeMap(
            ticks_per_beat=self.ticks_per_beat,
            tempo_events=(*self.tempo_events, TempoEvent(tick, float(bpm))),
            meter_events=self.meter_events,
        )

    def with_meter(self, tick: int, numerator: int, denominator: int) -> TimeMap:
        return TimeMap(
            ticks_per_beat=self.ticks_per_beat,
            tempo_events=self.tempo_events,
            meter_events=(*self.meter_events, MeterEvent(tick, numerator, denominator)),
        )
