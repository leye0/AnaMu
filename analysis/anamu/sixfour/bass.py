"""Basses doublées, tenues, trajectoires interrompues et arpégiation — H07.e / H07.g.

La ligne de grave est observée telle qu'elle sonne : les **doublures** sont
plusieurs registres actifs de la même classe à un instant, les **tenues**
couvrent plusieurs tranches sans réattaque, les **interruptions** sont des
coupures réelles de la ligne de grave (un silence sépare deux événements) —
jamais une fin supposée.

L'**arpégiation** regroupe les tranches consécutives qui partagent la même
triade exacte avec la basse sur ses membres ; la figure 6/4 y est repérée
sans imposer de lecture cadentielle, avec le jugement porté par chaque
tranche (``SliceRecord.judge`` : sonnant pour les témoins MIDI à graphie
convention). Deux **lignes correspondantes** (même motif de classes,
registres distincts) sont appariées sans fusionner leurs identités, et
des **lignes de voix parallèles** sur un même segment — plusieurs voix
(identités d'événements, jamais certifiées par le seul registre ou l'ordre
des pistes) suivant le même motif de classes au-dessus du grave du moment
— sont regroupées par motif identique, relation de registre déclarée.
"""

from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction
from typing import Sequence

from .events import NoteEvent, SliceRecord
from .figures import TriadFacts, exact_six_four, triad_readings
from .pitch import Pitch

__all__ = [
    "ArpeggioSegment",
    "BassEvent",
    "BassTrace",
    "Doubling",
    "HeldSpan",
    "Interruption",
    "LineCorrespondence",
    "VoiceLineCorrespondence",
    "analyze_bass",
    "arpeggio_segments",
    "bass_events_from",
    "corresponding_lines",
    "corresponding_voice_lines",
]


@dataclass(frozen=True, slots=True)
class BassEvent:
    """Événement de la ligne de grave : attaque, tenue, réattaque observée."""

    pitch: Pitch
    onset: Fraction
    duration: Fraction
    event_id: str
    reattack: bool

    @property
    def offset(self) -> Fraction:
        return self.onset + self.duration


@dataclass(frozen=True, slots=True)
class Doubling:
    """Classe grave en doublure : plusieurs registres actifs au même instant."""

    pc: int
    onset: Fraction
    registers: tuple[str, ...]

    def as_dict(self) -> dict:
        return {
            "pc": self.pc,
            "onset": str(self.onset),
            "registers": list(self.registers),
        }


@dataclass(frozen=True, slots=True)
class HeldSpan:
    """Événement tenu sans réattaque sur plusieurs tranches."""

    pitch: Pitch
    onset: Fraction
    end: Fraction
    covered_slices: int
    event_id: str = ""

    def as_dict(self) -> dict:
        return {
            "pitch": self.pitch.full_name,
            "onset": str(self.onset),
            "end": str(self.end),
            "covered_slices": self.covered_slices,
            "event_id": self.event_id,
        }


@dataclass(frozen=True, slots=True)
class Interruption:
    """Coupure observée : la ligne de grave ne sonne pas entre deux événements."""

    after: Fraction
    next_onset: Fraction
    gap: Fraction

    def as_dict(self) -> dict:
        return {
            "after": str(self.after),
            "next_onset": str(self.next_onset),
            "gap": str(self.gap),
        }


@dataclass(frozen=True, slots=True)
class BassTrace:
    """Constat complet sur la ligne de grave."""

    events: tuple[BassEvent, ...]
    doublings: tuple[Doubling, ...]
    held: tuple[HeldSpan, ...]
    interruptions: tuple[Interruption, ...]

    @property
    def notes(self) -> tuple[str, ...]:
        out = []
        if self.doublings:
            out.append(f"{len(self.doublings)} doublure(s) grave")
        if self.held:
            out.append(f"{len(self.held)} tenue(s) sur plusieurs tranches")
        if self.interruptions:
            out.append(f"{len(self.interruptions)} interruption(s) de la ligne")
        if not out:
            out.append("ligne continue sans doublure, tenue ni interruption")
        return tuple(out)

    def as_dict(self) -> dict:
        return {
            "events": [
                {
                    "pitch": e.pitch.full_name,
                    "onset": str(e.onset),
                    "duration": str(e.duration),
                    "reattack": e.reattack,
                    "event_id": e.event_id,
                }
                for e in self.events
            ],
            "doublings": [d.as_dict() for d in self.doublings],
            "held": [h.as_dict() for h in self.held],
            "interruptions": [i.as_dict() for i in self.interruptions],
            "notes": list(self.notes),
        }


def bass_events_from(events: Sequence[NoteEvent], bass: Pitch | None = None) -> tuple[BassEvent, ...]:
    """Ligne de grave à partir des événements (basse = plus grave observée).

    Seuls les événements au plus une octave au-dessus de la basse entrent dans
    la ligne ; la réattaque est observée sur les attaques précédentes de la
    même hauteur enregistrée.
    """
    if not events:
        return ()
    if bass is None:
        bass = min((e.pitch for e in events), key=lambda p: (p.midi, p.letter, p.alter))
    selected = [e for e in events if e.pitch.midi <= bass.midi + 12]
    seen: set[int] = set()
    result = []
    for e in sorted(selected, key=lambda e: (e.onset, e.pitch.midi)):
        reattack = e.pitch.midi in seen
        result.append(BassEvent(e.pitch, e.onset, e.duration, e.event_id, reattack))
        seen.add(e.pitch.midi)
    return tuple(result)


def analyze_bass(
    events: Sequence[NoteEvent],
    slice_onsets: Sequence[Fraction] = (),
) -> BassTrace:
    """Doublures, tenues et interruptions observées sur la ligne de grave."""
    trace_events = bass_events_from(events)
    onsets = sorted(set(slice_onsets) | {e.onset for e in trace_events})

    doublings: list[Doubling] = []
    by_onset: dict[Fraction, list[BassEvent]] = {}
    for e in trace_events:
        by_onset.setdefault(e.onset, []).append(e)
    for onset in sorted(by_onset):
        pcs: dict[int, set[str]] = {}
        for e in by_onset[onset]:
            pcs.setdefault(e.pitch.pc, set()).add(e.pitch.full_name)
        for pc, registers in sorted(pcs.items()):
            if len(registers) > 1:
                doublings.append(Doubling(pc, onset, tuple(sorted(registers))))

    held: list[HeldSpan] = []
    for e in sorted(trace_events, key=lambda x: (x.onset, x.pitch.midi)):
        crossed = [o for o in onsets if e.onset <= o < e.offset]
        reattacked = any(
            p.onset != e.onset
            and p.onset in crossed
            and p.pitch.midi == e.pitch.midi
            for p in trace_events
        )
        if len(crossed) >= 2 and not reattacked:
            held.append(HeldSpan(e.pitch, e.onset, e.offset, len(crossed), e.event_id))

    interruptions: list[Interruption] = []
    ordered = sorted(trace_events, key=lambda x: (x.onset, x.pitch.midi))
    for prev, cur in zip(ordered, ordered[1:]):
        if cur.onset > prev.offset:
            interruptions.append(Interruption(prev.offset, cur.onset, cur.onset - prev.offset))

    return BassTrace(tuple(ordered), tuple(doublings), tuple(held), tuple(interruptions))


@dataclass(frozen=True, slots=True)
class ArpeggioSegment:
    """Segment de basse arpégeant les membres d'une même triade exacte."""

    triad: TriadFacts
    bass_pitches: tuple[Pitch, ...]
    onsets: tuple[Fraction, ...]
    six_four_onsets: tuple[Fraction, ...]

    @property
    def count(self) -> int:
        return len(self.bass_pitches)

    @property
    def has_six_four(self) -> bool:
        return bool(self.six_four_onsets)

    @property
    def pc_pattern(self) -> tuple[int, ...]:
        return tuple(p.pc for p in self.bass_pitches)

    def as_dict(self) -> dict:
        return {
            "triad": self.triad.as_dict(),
            "bass_line": [p.full_name for p in self.bass_pitches],
            "onsets": [str(o) for o in self.onsets],
            "six_four_onsets": [str(o) for o in self.six_four_onsets],
        }


def arpeggio_segments(records: Sequence[SliceRecord]) -> tuple[ArpeggioSegment, ...]:
    """Segments consécutifs : même triade exacte, basse sur les membres, ≥2 membres."""
    segments: list[ArpeggioSegment] = []
    current: list[SliceRecord] = []
    current_root: int | None = None

    def flush() -> None:
        nonlocal current, current_root
        if current and current_root is not None:
            basses = tuple(r.bass for r in current)
            distinct_members = {p.pc for p in basses}
            if len(distinct_members) >= 2:
                readings = triad_readings(frozenset(current[0].slice.pcs))
                triad = next((r for r in readings if r.root_pc == current_root), None)
                if triad is not None:
                    six_four = tuple(
                        r.onset
                        for r in current
                        if exact_six_four(r.slice, judge=r.judge).is_exact
                    )
                    segments.append(
                        ArpeggioSegment(
                            triad=triad,
                            bass_pitches=basses,
                            onsets=tuple(r.onset for r in current),
                            six_four_onsets=six_four,
                        )
                    )
        current = []
        current_root = None

    for rec in records:
        readings = triad_readings(rec.slice.pcs)
        if not readings:
            flush()
            continue
        bass_pc = rec.bass.pc
        on_member = any(
            bass_pc in r.member_pcs for r in readings
        )
        if not on_member:
            flush()
            continue
        primary = readings[0].root_pc
        if current_root is None:
            current = [rec]
            current_root = primary
        elif primary == current_root and frozenset(rec.slice.pcs) == frozenset(
            current[0].slice.pcs
        ):
            current.append(rec)
        else:
            flush()
            current = [rec]
            current_root = primary
    flush()
    return tuple(segments)


@dataclass(frozen=True, slots=True)
class LineCorrespondence:
    """Deux segments de grave à motif identique, registres distincts."""

    first: ArpeggioSegment
    second: ArpeggioSegment
    same_pattern: bool
    octave_related: bool

    def as_dict(self) -> dict:
        return {
            "first": self.first.as_dict(),
            "second": self.second.as_dict(),
            "same_pattern": self.same_pattern,
            "octave_related": self.octave_related,
        }


def corresponding_lines(records: Sequence[SliceRecord]) -> tuple[LineCorrespondence, ...]:
    """Paires de segments de même triade (fondamentale et qualité) et même motif.

    Le motif doit être **identique**, position par position — un motif
    renversé n'est pas le même motif et ne fonde aucune correspondance.
    La relation à l'octave est déclarée sans fusionner les registres.
    """
    segments = arpeggio_segments(records)
    pairs: list[LineCorrespondence] = []
    for i, first in enumerate(segments):
        for second in segments[i + 1:]:
            if first.triad.root_pc != second.triad.root_pc:
                continue
            if first.triad.quality != second.triad.quality:
                continue
            if first.pc_pattern != second.pc_pattern:
                continue
            octave = len(first.bass_pitches) == len(second.bass_pitches) and all(
                abs(a.midi - b.midi) % 12 == 0
                for a, b in zip(first.bass_pitches, second.bass_pitches)
            )
            pairs.append(LineCorrespondence(first, second, True, octave))
    return tuple(pairs)


@dataclass(frozen=True, slots=True)
class VoiceLineCorrespondence:
    """Lignes de voix parallèles sur un même segment arpégiant.

    Plusieurs voix (``NoteEvent.voice`` — pour les témoins MIDI, piste et
    canal d'ingestion, jamais une voix musicale certifiée) suivent, aux
    dates du segment, le même motif de classes avec au moins deux membres
    distincts, chacune au plus une octave au-dessus du grave sonnant du
    moment. La relation de registre est déclarée : ``same_register`` si
    toutes les hauteurs sont identiques position par position,
    ``octave_related`` sinon (les classes étant identiques, tout écart est
    nécessairement un multiple de douze demi-tons).
    """

    segment: ArpeggioSegment
    voices: tuple[str, ...]
    pitches_by_voice: tuple[tuple[Pitch, ...], ...]
    same_register: bool
    octave_related: bool

    @property
    def pc_pattern(self) -> tuple[int, ...]:
        if not self.pitches_by_voice:
            return ()
        return tuple(p.pc for p in self.pitches_by_voice[0])

    def as_dict(self) -> dict:
        return {
            "segment": self.segment.as_dict(),
            "voices": list(self.voices),
            "pitches_by_voice": [
                [p.full_name for p in pitches] for pitches in self.pitches_by_voice
            ],
            "pc_pattern": list(self.pc_pattern),
            "same_register": self.same_register,
            "octave_related": self.octave_related,
        }


def corresponding_voice_lines(
    events: Sequence[NoteEvent],
    records: Sequence[SliceRecord],
) -> tuple[VoiceLineCorrespondence, ...]:
    """Lignes de voix parallèles à motif identique sur chaque segment arpégiant.

    La ligne de grave d'une tranche ne retient qu'une hauteur par date : des
    voix distinctes (par exemple deux pistes à l'unisson montant ensemble de
    la fondamentale à la quinte d'une même triade) sont invisibles à
    ``corresponding_lines``. Cette fonction les regroupe, sur les dates du
    segment, par motif de classes identique — sans déduire ni fonction ni
    identité de voix au-delà de l'étiquette d'événement fournie.
    """
    segments = arpeggio_segments(records)
    result: list[VoiceLineCorrespondence] = []
    voices = sorted({e.voice for e in events if e.voice})
    for segment in segments:
        by_pattern: dict[tuple[int, ...], list[tuple[str, tuple[Pitch, ...]]]] = {}
        for voice in voices:
            pitches: list[Pitch] = []
            valid = True
            for onset, moment_bass in zip(segment.onsets, segment.bass_pitches):
                sounding = [
                    e.pitch
                    for e in events
                    if e.voice == voice and e.sounds_at(onset)
                ]
                if len(sounding) != 1:
                    valid = False
                    break
                pitch = sounding[0]
                if pitch.pc not in segment.triad.member_pcs:
                    valid = False
                    break
                if pitch.midi > moment_bass.midi + 12:
                    valid = False
                    break
                pitches.append(pitch)
            if not valid or len({p.pc for p in pitches}) < 2:
                continue
            pattern = tuple(p.pc for p in pitches)
            by_pattern.setdefault(pattern, []).append((voice, tuple(pitches)))
        for pattern in sorted(by_pattern):
            group = sorted(by_pattern[pattern], key=lambda item: item[0])
            if len(group) < 2:
                continue
            same_register = all(
                pitches == group[0][1] for _voice, pitches in group
            )
            octave_related = not same_register and all(
                (a.midi - b.midi) % 12 == 0
                for _v, pitches in group[1:]
                for a, b in zip(pitches, group[0][1])
            )
            result.append(
                VoiceLineCorrespondence(
                    segment=segment,
                    voices=tuple(voice for voice, _pitches in group),
                    pitches_by_voice=tuple(pitches for _voice, pitches in group),
                    same_register=same_register,
                    octave_related=octave_related,
                )
            )
    return tuple(result)
