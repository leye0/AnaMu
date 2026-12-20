"""Use the historical MIDI reader and engine through recovered application objects.

No pitch, voice, chord or timing rule is reimplemented here. The complete source
features are retained; the bounded event projection keeps source note IDs and
exact quarter coordinates, and reports a note without a release as an explicit
unknown duration rather than dropping it or inventing an end. This imports and
analyses a source, not arbitrary edits of a document. Callers must not present
the source analysis as analysis of later edits.

The return path (:func:`export_document_midi`) is bounded to representable
note events: entire ticks at the document PPQ, known duration, expected clock.
Anything else is refused in the conversion report, never quantized silently.
"""
from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path

from anamu.application.model import MusicalDocument
from anamu.integration.adaptateurs import (
    DEFAULT_CLOCK,
    RapportConversion,
    export_midi_notes,
    import_legacy,
)

from .engine import analyse
from .knowledge import REPO_ROOT
from .midi_io import read_midi


@dataclass(frozen=True)
class ImportedAnalysis:
    document: MusicalDocument
    conversion: RapportConversion
    analysis: dict
    notes_without_release: tuple[str, ...]


def import_and_analyse(path: Path, *, profile: str = "unknown", repo: Path = REPO_ROOT) -> ImportedAnalysis:
    """Read a real MIDI source once for its document projection and analyse it.

    Source note IDs, exact quarter coordinates and channel provenance survive.
    A channel is never promoted to a voice and MIDI spelling is never invented.
    A note without a release keeps its onset and pitch with an explicitly
    unknown duration; it is not dropped and no end is invented. The historical
    analysis keeps the complete source.
    """
    path = Path(path).resolve()
    features = read_midi(path, profile)
    resolved_repo = Path(repo).resolve()
    features["input_path"] = path.relative_to(resolved_repo).as_posix() if path.is_relative_to(resolved_repo) else path.name
    ppq = features['ticks_per_quarter']
    events = []
    missing = []
    for note in features['notes']:
        if note['release_tick'] is None:
            missing.append(note['id'])
            events.append({
                'id': note['id'], 'pitch': note['midi_key'],
                'start': Fraction(note['onset_tick'], ppq),
                'duration': None,
                'channel': note['channel'], 'velocity': note['velocity'],
            })
            continue
        events.append({
            'id': note['id'], 'pitch': note['midi_key'],
            'start': Fraction(note['onset_tick'], ppq),
            'duration': Fraction(note['release_tick'] - note['onset_tick'], ppq),
            'channel': note['channel'], 'velocity': note['velocity'],
        })
    document, conversion = import_legacy(
        events, source=path.name, document_id='midi-' + features['sha256'],
        ticks_par_noire=ppq,
        meta={'tempos': features.get('tempo_events', []), 'time_signatures': features.get('time_signature_events', [])},
    )
    payload = dict(document.payload)
    payload['source_features'] = features
    payload['source_sha256'] = features['sha256']
    payload['projection_limits'] = {
        'notes_without_release': missing,
        'duration_unknown': 'duration is null with duration_unknown=true; no end invented',
        'voice_identity': 'unattributed; channel is source provenance only',
        'spelling': 'unknown; MIDI pitch spelling is not reconstructed',
        'source_analysis_does_not_cover_later_document_edits': True,
    }
    report = analyse(path, profile=profile, repo=resolved_repo)
    if report["features"]["sha256"] != features["sha256"]:
        raise ValueError("MIDI source changed while importing and analysing")
    return ImportedAnalysis(MusicalDocument(payload=payload), conversion, report, tuple(missing))


def export_document_midi(document: MusicalDocument) -> tuple[bytes, RapportConversion]:
    """Write representable notes as a type-0 MIDI file (bounded return path).

    Only events accepted by :func:`export_midi_notes` become note-on/note-off
    pairs at entire ticks; refused events are listed in the report and no
    timing transformation is applied silently. Track and channel provenance
    of unrepresentable source events (tempos, controls, programs, text) is
    not reconstructed here; the report declares those losses.
    """
    import io

    import mido

    notes, report = export_midi_notes(document, horloge_attendue=DEFAULT_CLOCK)
    ppq = document.payload.get("ticks_per_quarter") or report.ticks_par_noire
    midi = mido.MidiFile(type=0, ticks_per_beat=ppq)
    track = mido.MidiTrack()
    midi.tracks.append(track)
    timed: list[tuple[int, int, int, mido.Message]] = []
    sequence = 0
    for note in notes:
        channel = note["channel"] if note["channel"] is not None else 0
        timed.append((note["onset_tick"], 1, sequence, mido.Message(
            "note_on", note=note["pitch"], velocity=note["velocity"], channel=channel, time=0)))
        sequence += 1
        timed.append((note["release_tick"], 0, sequence, mido.Message(
            "note_off", note=note["pitch"], velocity=64, channel=channel, time=0)))
        sequence += 1
    timed.sort(key=lambda item: (item[0], item[1], item[2]))
    cursor = 0
    for tick, _order, _seq, message in timed:
        message.time = tick - cursor
        cursor = tick
        track.append(message)
    track.append(mido.MetaMessage("end_of_track", time=0))
    buffer = io.BytesIO()
    midi.save(file=buffer)
    return buffer.getvalue(), report


def source_sonorities(imported: ImportedAnalysis, *, alternatives: int = 6) -> list[dict]:
    """Apply recovered sonority operators to historical key-down observations.

    These are ranked collection readings, not certified chord functions, voices
    or phrase boundaries. MIDI pitch spelling is not reconstructed.
    """
    from anamu.sonority.reading import lire_avec_alternatives
    from .detectors import sonority_candidates

    if not 1 <= alternatives <= 64:
        raise ValueError('alternatives must be between 1 and 64')
    features = imported.analysis['features']
    notes = {note['id']: note for note in features['notes']}
    result = []
    for frame in sonority_candidates(features):
        ids = frame['observed']['active_note_ids']
        readings = lire_avec_alternatives([notes[uid]['midi_key'] for uid in ids], limit=alternatives)
        result.append({
            'span_ticks': frame['span_ticks'], 'note_ids': list(ids),
            'coordinate_system': 'midi_ticks', 'ticks_per_quarter': features['ticks_per_quarter'],
            'candidate_interpretations': [reading.to_dict() for reading in readings],
            'limits': ['ranked collection readings, not certified harmonic functions',
                       'key-release intervals are not acoustic durations',
                       'no spelling, voice identity or phrase function inferred'],
        })
    return result
