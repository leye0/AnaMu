"""Score / Track — conteneurs symboliques du modele musical."""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from typing import Any, Iterable, Iterator, Mapping, Sequence

from anamu_pipeline.core.events import (
    ControlChange,
    Event,
    KeySignatureEvent,
    Marker,
    Note,
    TimeSignatureEvent,
    event_tick,
)
from anamu_pipeline.core.timemap import DEFAULT_TICKS_PER_BEAT, TimeMap


def _as_tuple(events: Iterable[Event]) -> tuple[Event, ...]:
    out = tuple(events)
    for e in out:
        if not isinstance(e, (Note, ControlChange, TimeSignatureEvent, KeySignatureEvent, Marker)):
            raise TypeError(f"evenement inconnu: {type(e).__name__}")
    return out


def _sorted_events(events: Iterable[Event]) -> tuple[Event, ...]:
    return tuple(sorted(_as_tuple(events), key=lambda e: (event_tick(e), type(e).__name__)))


@dataclass(frozen=True)
class Track:
    """Piste instrument/voix contenant des evenements tries par tick."""

    name: str = ""
    program: int = 0
    channel: int = 0
    is_drum: bool = False
    events: tuple[Event, ...] = ()

    def __post_init__(self) -> None:
        if not isinstance(self.name, str):
            raise TypeError("name doit etre une chaine")
        if not isinstance(self.program, int) or not (0 <= self.program <= 127):
            raise ValueError(f"program doit etre dans [0, 127], recu {self.program}")
        if not isinstance(self.channel, int) or not (0 <= self.channel <= 15):
            raise ValueError(f"channel doit etre dans [0, 15], recu {self.channel}")
        object.__setattr__(self, "events", _sorted_events(self.events))

    def __iter__(self) -> Iterator[Event]:
        return iter(self.events)

    def __len__(self) -> int:
        return len(self.events)

    @property
    def notes(self) -> tuple[Note, ...]:
        return tuple(e for e in self.events if isinstance(e, Note))

    @property
    def last_tick(self) -> int:
        last = 0
        for e in self.events:
            if isinstance(e, Note):
                last = max(last, e.end_tick)
            else:
                last = max(last, event_tick(e))
        return last

    @property
    def pitch_range(self) -> tuple[int, int] | None:
        notes = self.notes
        if not notes:
            return None
        return min(n.pitch for n in notes), max(n.pitch for n in notes)

    def with_events(self, events: Iterable[Event]) -> Track:
        return replace(self, events=_sorted_events(events))

    def add_event(self, event: Event) -> Track:
        return self.with_events((*self.events, event))

    def transpose(self, semitones: int) -> Track:
        if not isinstance(semitones, int):
            raise TypeError("semitones doit etre un int")
        out: list[Event] = []
        for e in self.events:
            if isinstance(e, Note):
                p = e.pitch + semitones
                if not (0 <= p <= 127):
                    raise ValueError(f"transposition hors registre MIDI: {p}")
                out.append(replace(e, pitch=p))
            else:
                out.append(e)
        return self.with_events(out)


@dataclass(frozen=True)
class Score:
    """Conteneur racine : metadonnees, TimeMap, pistes."""

    metadata: Mapping[str, Any] = field(default_factory=dict)
    timemap: TimeMap = field(default_factory=TimeMap)
    tracks: tuple[Track, ...] = ()

    def __post_init__(self) -> None:
        if not isinstance(self.timemap, TimeMap):
            raise TypeError("timemap doit etre un TimeMap")
        tracks = tuple(self.tracks)
        for t in tracks:
            if not isinstance(t, Track):
                raise TypeError(f"attendu Track, recu {type(t).__name__}")
        object.__setattr__(self, "tracks", tracks)
        object.__setattr__(self, "metadata", dict(self.metadata))

    def __iter__(self) -> Iterator[Track]:
        return iter(self.tracks)

    def __len__(self) -> int:
        return len(self.tracks)

    @property
    def ticks_per_beat(self) -> int:
        return self.timemap.ticks_per_beat

    @property
    def last_tick(self) -> int:
        return max((t.last_tick for t in self.tracks), default=0)

    @property
    def duration_seconds(self) -> float:
        return self.timemap.tick_to_seconds(self.last_tick)

    @property
    def all_notes(self) -> tuple[Note, ...]:
        return tuple(n for t in self.tracks for n in t.notes)

    def track(self, index: int) -> Track:
        return self.tracks[index]

    def with_tracks(self, tracks: Sequence[Track]) -> Score:
        return replace(self, tracks=tuple(tracks))

    def add_track(self, track: Track) -> Score:
        return self.with_tracks((*self.tracks, track))

    def with_metadata(self, **kwargs: Any) -> Score:
        md = dict(self.metadata)
        md.update(kwargs)
        return replace(self, metadata=md)

    @classmethod
    def empty(
        cls,
        bpm: float = 120.0,
        ticks_per_beat: int = DEFAULT_TICKS_PER_BEAT,
        numerator: int = 4,
        denominator: int = 4,
        metadata: Mapping[str, Any] | None = None,
    ) -> Score:
        return cls(
            metadata=dict(metadata or {}),
            timemap=TimeMap.constant(bpm=bpm, ticks_per_beat=ticks_per_beat,
                                     numerator=numerator, denominator=denominator),
            tracks=(),
        )
