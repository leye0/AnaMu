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
