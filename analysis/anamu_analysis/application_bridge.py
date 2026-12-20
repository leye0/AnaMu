"""Use the historical MIDI reader and engine through recovered application objects.

No pitch, voice, chord or timing rule is reimplemented here. The complete source
features are retained; the bounded event projection reports rejected notes and
unmapped metadata. This imports and analyses a source, not arbitrary edits of a
document. Callers must not present the source analysis as analysis of later edits.
"""
from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path

from anamu.application.model import MusicalDocument
from anamu.integration.adaptateurs import RapportConversion, import_legacy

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
    A channel is never promoted to a voice. Unpaired releases are reported rather
    than assigned a duration. The historical analysis keeps the complete source.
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
        'voice_identity': 'unattributed; channel is source provenance only',
        'source_analysis_does_not_cover_later_document_edits': True,
    }
    report = analyse(path, profile=profile, repo=resolved_repo)
    if report["features"]["sha256"] != features["sha256"]:
        raise ValueError("MIDI source changed while importing and analysing")
    return ImportedAnalysis(MusicalDocument(payload=payload), conversion, report, tuple(missing))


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
