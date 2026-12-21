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

import copy
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path

from anamu.application.model import MusicalDocument
from anamu.domains.harmony.planning import (
    CadenceIssue,
    CadencePlan,
    CadenceRealization,
    evaluate_realization,
    propose_realizations,
    with_locked_soprano,
)
from anamu.domains.harmony.tonal import Degree, Key as DomainsKey
from anamu.harmony.chords import RomanChord, parse_roman as parse_harmony_roman
from anamu.harmony.chords import realize as realize_harmony_chord
from anamu.harmony.functions import function_of
from anamu.harmony.harmonize import Harmonization, harmonize_soprano
from anamu.harmony.pitch import Key as HarmonyKey
from anamu.integration.adaptateurs import (
    DEFAULT_CLOCK,
    DEFAULT_TICKS_PER_QUARTER,
    RapportConversion,
    export_midi_notes,
    import_legacy,
    to_exact,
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


_FIGURE_SYMBOLS = {"64": "6/4", "65": "6/5", "43": "4/3", "42": "4/2"}
_FIGURE_RE = re.compile(r"^([b#]*[IViv]+)(64|65|43|42)(.*)$")
_ROMAN_DEGREE = {"I": 1, "II": 2, "III": 3, "IV": 4, "V": 5, "VI": 6, "VII": 7}
_TONE_STEPS = (0, 2, 4, 6)


def _harmony_symbol(symbol: str) -> tuple[str, str | None]:
    match = _FIGURE_RE.match(symbol)
    if match and match.group(2) in _FIGURE_SYMBOLS:
        translated = f"{match.group(1)}{_FIGURE_SYMBOLS[match.group(2)]}{match.group(3)}"
        return translated, f"{symbol} (domains figure) -> {translated} (harmony figure)"
    return symbol, None


def _chord_tone_degree(
    harmony_key: HarmonyKey,
    domains_key: DomainsKey,
    roman: RomanChord,
    pitch: int,
) -> tuple[Degree, str]:
    chord = realize_harmony_chord(roman, harmony_key)
    pitch_class = int(pitch) % 12
    tone_index = chord.pcs.index(pitch_class)
    if roman.secondary:
        target_degree = _ROMAN_DEGREE[roman.secondary.upper()]
        root_degree = (target_degree - 1 + 4) % 7 + 1
    else:
        root_degree = roman.degree
    degree_number = (root_degree - 1 + _TONE_STEPS[tone_index]) % 7 + 1
    spelling = "unknown"
    for alter in range(-2, 3):
        if harmony_key.degree_pc(degree_number, alter) == pitch_class:
            spelling = harmony_key.spelling(degree_number, alter)
            break
    alteration = 0
    for candidate in range(-2, 3):
        degree = Degree(degree_number, candidate)
        if domains_key.degree_pc(degree) == pitch_class:
            alteration = candidate
            break
    return Degree(degree_number, alteration), spelling


def _unique_event_id(base: str, used: set[str]) -> str:
    candidate = base
    counter = 2
    while candidate in used:
        candidate = f"{base}.{counter}"
        counter += 1
    return candidate


@dataclass(frozen=True)
class CadenceDocumentProposal:
    """One SATB cadence candidate materialised as document events.

    The base document is never mutated: `document` is an isolated proposal
    copy whose locked soprano events are verbatim and whose produced
    alto/tenor/bass events carry explicit times, ids and provenance.
    """

    document: MusicalDocument
    plan: CadencePlan
    realization: CadenceRealization
    harmonization: Harmonization
    locked_event_ids: tuple[str, ...]
    produced_event_ids: tuple[str, ...]
    evaluation_issues: tuple[CadenceIssue, ...]
    hypotheses: Mapping[str, object]
    limits: tuple[str, ...]
    notation_translations: tuple[str, ...] = ()

    def to_dict(self) -> dict:
        produced = {
            str(event.get("id")): dict(event)
            for event in (self.document.payload.get("events") or ())
            if isinstance(event, Mapping) and event.get("id") in self.produced_event_ids
        }
        return {
            "document_id": self.document.document_id,
            "plan": self.plan.to_dict(),
            "locked_event_ids": list(self.locked_event_ids),
            "produced_event_ids": list(self.produced_event_ids),
            "produced_events": [produced[event_id] for event_id in self.produced_event_ids],
            "domains_realization": self.realization.to_dict(),
            "domains_symbols": list(self.realization.symbols()),
            "harmony_harmonization": self.harmonization.to_dict(),
            "evaluation_issues": [issue.to_dict() for issue in self.evaluation_issues],
            "notation_translations": list(self.notation_translations),
            "hypotheses": copy.deepcopy(dict(self.hypotheses)),
            "limits": list(self.limits),
        }


@dataclass(frozen=True)
class CadenceDocumentOutcome:
    """Cadence proposals for a document, plus declared skipped realizations."""

    proposals: tuple[CadenceDocumentProposal, ...]
    skipped: tuple[dict, ...]
    hypotheses: Mapping[str, object]
    locked_event_ids: tuple[str, ...]

    def to_dict(self) -> dict:
        return {
            "locked_event_ids": list(self.locked_event_ids),
            "proposals": [proposal.to_dict() for proposal in self.proposals],
            "skipped": copy.deepcopy(list(self.skipped)),
            "hypotheses": copy.deepcopy(dict(self.hypotheses)),
        }


def cadence_document_proposals(
    document: MusicalDocument,
    locked_event_ids: Sequence[str],
    plan: CadencePlan,
    *,
    limit_per_realization: int = 4,
    max_proposals: int = 16,
    proposal_prefix: str = "cadence",
) -> CadenceDocumentOutcome:
    """Realise `plan` under a locked soprano taken from an existing document.

    Recovered operators only: cadence templates and verdicts come from
    `anamu.domains.harmony.planning` (`propose_realizations`, reclassification
    by `with_locked_soprano`/`evaluate_realization`, themselves built on
    `classify_cadence`), and SATB voicings plus voice-leading checks and the
    progression analysis come from `anamu.harmony.harmonize.harmonize_soprano`.
    No cadence rule is reimplemented here. The two distinct Key/RomanChord
    conventions are kept apart: only tonic pitch class and mode are mapped
    between them (declared below), figure notation ``64``/``65``/``43``/``42``
    is rewritten to the harmony ``6/4`` forms (declared per realization),
    and chained applied dominants (``V/V/V``) that the harmony vocabulary
    cannot parse are skipped with a declared reason instead of reinterpreted.

    Each produced alto/tenor/bass event copies the rational start, duration
    and clock of the locked event of its step, gets a fresh explicit id with
    ``derived_from`` the locked id and ``source`` the harmonization origin,
    and keeps an unknown duration unknown. Locked soprano events are copied
    verbatim (spelling and flags included); produced spelling is derived
    from the declared key and chord-tone degree, a hypothesis never presented
    as source spelling. Structural contract violations (missing or duplicated
    locked id, missing start, mixed clocks, invalid pitch, decreasing starts)
    raise `ValueError`; musical incompatibilities are declared in `skipped`.
    The input document is not mutated.
    """
    if limit_per_realization < 1:
        raise ValueError("limit_per_realization must be >= 1")
    if max_proposals < 1:
        raise ValueError("max_proposals must be >= 1")
    locked_ids = tuple(str(event_id) for event_id in locked_event_ids)
    if len(locked_ids) < 2:
        raise ValueError("a cadence needs at least two locked soprano events")
    if len(set(locked_ids)) != len(locked_ids):
        raise ValueError("locked event ids must be distinct: one event cannot lock two melody steps")

    raw_events = document.payload.get("events") or ()
    by_id: dict[str, list[Mapping[str, object]]] = {}
    for raw in raw_events:
        if isinstance(raw, Mapping) and raw.get("id"):
            by_id.setdefault(str(raw["id"]), []).append(raw)
    locked: list[Mapping[str, object]] = []
    for event_id in locked_ids:
        occurrences = by_id.get(event_id, [])
        if len(occurrences) != 1:
            raise ValueError(
                f"locked event id {event_id!r} occurs {len(occurrences)} times in the document"
            )
        locked.append(occurrences[0])

    ppq_raw = document.payload.get("ticks_per_quarter")
    ppq = ppq_raw if isinstance(ppq_raw, int) and ppq_raw > 0 else DEFAULT_TICKS_PER_QUARTER
    document_clock = str(document.payload.get("clock_id") or DEFAULT_CLOCK)
    pitches: list[int] = []
    starts: list[Fraction] = []
    durations: list[Fraction | None] = []
    clocks: list[str] = []
    for event_id, event in zip(locked_ids, locked):
        pitch = event.get("pitch")
        if not isinstance(pitch, int) or isinstance(pitch, bool) or not 0 <= pitch <= 127:
            raise ValueError(f"locked event {event_id!r} has no valid pitch: {pitch!r}")
        pitches.append(int(pitch))
        if "start" not in event:
            raise ValueError(f"locked event {event_id!r} has no start: explicit time required")
        try:
            start, _exact = to_exact(event["start"], ppq)
            duration_raw = event.get("duration")
            duration = None if duration_raw is None else to_exact(duration_raw, ppq)[0]
        except Exception as exc:
            raise ValueError(f"locked event {event_id!r} has unreadable times: {exc}") from exc
        if start < 0 or (duration is not None and duration < 0):
            raise ValueError(f"locked event {event_id!r} has negative times")
        starts.append(start)
        durations.append(duration)
        clocks.append(str(event.get("clock_id") or document_clock))
    if len(set(clocks)) != 1:
        raise ValueError(f"locked events span several clocks {sorted(set(clocks))}: no TimeMap conversion")
    if any(later < earlier for earlier, later in zip(starts, starts[1:])):
        raise ValueError("locked event starts decrease: declared order contradicts document times")
    clock_id = clocks[0]

    harmony_key = HarmonyKey.parse(plan.key.name)
    if harmony_key.tonic != plan.key.tonic_pc or harmony_key.mode != plan.key.mode.value:
        raise ValueError(
            f"key mapping {plan.key.name!r} -> {harmony_key.to_dict()} does not preserve tonic_pc/mode"
        )
    hypotheses: dict[str, object] = {
        "key": {
            "domains_convention": "anamu.domains.harmony.tonal.Key(tonic_pc, Mode)",
            "domains": plan.key.to_dict(),
            "harmony_convention": "anamu.harmony.pitch.Key(tonic pc, mode, tonic_letter)",
            "harmony": {
                "tonic_pc": harmony_key.tonic,
                "mode": harmony_key.mode,
                "tonic_spelling_derived": harmony_key.spelling(1),
                "tonic_letter": harmony_key.tonic_letter,
            },
            "mapping": "tonic_pc + mode only; the tonic letter is assumed from the domains Key.name sharp table (declared hypothesis, preserved by HarmonyKey.parse): enharmonic tonic spellings such as Bb vs A# are not distinguished",
        },
        "spelling": "locked soprano spelling unchanged from the base document (possibly unknown); produced spelling derived from declared key + chord-tone degree (harmony_key.spelling), a hypothesis, never source spelling",
        "function": "produced events carry function_of(harmony roman).value; domains verdict is classify_cadence recalculated by planning.with_locked_soprano; harmony and domains CadenceKind vocabularies are reported separately, never merged",
        "voices": "produced voices are SATB roles (alto/tenor/bass) of the recovered Voicing; the soprano role is the locked event itself; no voice is inferred from channel",
        "times": f"produced start/duration are the exact rational quarters of the locked event of the same step on clock {clock_id!r}; unknown duration stays null with duration_unknown=true",
        "locked_soprano_degrees": "degrees for reclassification are derived chord-tone by chord-tone from the declared key (harmony realization membership), in domains Degree alteration relative to the domains scale",
    }

    used_ids = {
        str(event.get("id"))
        for event in raw_events
        if isinstance(event, Mapping) and event.get("id")
    }
    prefix = proposal_prefix or "cadence"
    proposals: list[CadenceDocumentProposal] = []
    skipped: list[dict] = []

    for realization in propose_realizations(plan):
        if len(proposals) >= max_proposals:
            break
        domains_symbols = realization.symbols()
        if len(realization.chords) != len(locked):
            skipped.append({
                "domains_symbols": list(domains_symbols),
                "reason": f"locked melody has {len(locked)} events, realization has {len(realization.chords)} chords",
            })
            continue
        if any(len(chord.applied_chain) > 1 for chord in realization.chords):
            skipped.append({
                "domains_symbols": list(domains_symbols),
                "reason": "chained applied dominant (V/V/V) has no harmony-vocabulary equivalent: skipped, not reinterpreted",
            })
            continue
        translations: list[str] = []
        try:
            harmony_symbols: list[str] = []
            for symbol in domains_symbols:
                harmony_symbol, note = _harmony_symbol(symbol)
                harmony_symbols.append(harmony_symbol)
                if note:
                    translations.append(note)
            romans = tuple(
                parse_harmony_roman(symbol, harmony_key) for symbol in harmony_symbols
            )
        except ValueError as exc:
            skipped.append({
                "domains_symbols": list(domains_symbols),
                "reason": f"symbol not translatable between the two conventions: {exc}",
            })
            continue
        origin = (
            "application_bridge.cadence_document_proposals via "
            f"harmonize_soprano ({'->'.join(domains_symbols)})"
        )
        harmonizations = harmonize_soprano(
            harmony_key, pitches, romans,
            limit=limit_per_realization, origin=origin,
        )
        if not harmonizations:
            skipped.append({
                "domains_symbols": list(domains_symbols),
                "harmony_symbols": [roman.label() for roman in romans],
                "reason": "no SATB voicing under the locked soprano (voicings_for / check_voice_leading)",
            })
            continue
        locked_degrees = tuple(
            _chord_tone_degree(harmony_key, plan.key, roman, pitch)[0]
            for roman, pitch in zip(romans, pitches)
        )
        reclassified = with_locked_soprano(plan, realization, locked_degrees)
        issues = evaluate_realization(plan, reclassified.chords)
        if plan.strict and any(issue.severity == "error" for issue in issues):
            skipped.append({
                "domains_symbols": list(domains_symbols),
                "harmony_symbols": [roman.label() for roman in romans],
                "reason": "strict plan: reclassified realization is incompatible with the locked melody",
                "reclassified_verdict": reclassified.verdict.to_dict(),
                "evaluation_issues": [issue.to_dict() for issue in issues],
            })
            continue
        for harmonization in harmonizations:
            if len(proposals) >= max_proposals:
                break
            produced_events: list[dict[str, object]] = []
            for step, (roman, voicing) in enumerate(zip(romans, harmonization.voicings)):
                for voice_name, pitch in (
                    ("alto", voicing.alto),
                    ("tenor", voicing.tenor),
                    ("bass", voicing.bass),
                ):
                    event_id = _unique_event_id(
                        f"{prefix}-p{len(proposals)}-s{step}-{voice_name}", used_ids
                    )
                    used_ids.add(event_id)
                    try:
                        _degree, spelling = _chord_tone_degree(
                            harmony_key, plan.key, roman, pitch
                        )
                    except ValueError:
                        spelling = "unknown"
                    duration = durations[step]
                    event: dict[str, object] = {
                        "id": event_id,
                        "pitch": int(pitch),
                        "start": [starts[step].numerator, starts[step].denominator],
                        "duration": (
                            None if duration is None
                            else [duration.numerator, duration.denominator]
                        ),
                        "voice": voice_name,
                        "spelling": spelling,
                        "clock_id": clock_id,
                        "source": harmonization.origin,
                        "derived_from": locked_ids[step],
                        "roman": roman.label(),
                        "function": function_of(roman).value,
                        "chord_index": step,
                    }
                    if duration is None:
                        event["duration_unknown"] = True
                    if spelling == "unknown":
                        event["spelling_unknown"] = True
                    produced_events.append(event)
            limits = (
                "isolated proposal document: the base document is unchanged and nothing is adopted",
                "locked soprano events are verbatim (spelling/voice may stay unknown); produced spelling is a key/chord-tone hypothesis",
                "unknown locked duration stays unknown on produced events; bounded MIDI export will refuse them",
                "harmony and domains cadence vocabularies are reported side by side, not merged",
                "chord-tone degree/spelling derivation assumes the triad/seventh tone order (root, 3rd, 5th, 7th) of the planning templates; augmented-sixth chords are outside this bridge",
            )
            metadata: dict[str, object] = {
                "plan": plan.to_dict(),
                "locked_event_ids": list(locked_ids),
                "produced_event_ids": [str(event["id"]) for event in produced_events],
                "origin": harmonization.origin,
                "domains_symbols": list(domains_symbols),
                "harmony_symbols": [roman.label() for roman in romans],
                "domains_verdict": reclassified.verdict.to_dict(),
                "harmony_analysis": harmonization.analysis.to_dict(),
                "evaluation_issues": [issue.to_dict() for issue in issues],
                "notation_translations": list(translations),
                "hypotheses": hypotheses,
                "limits": list(limits),
            }
            payload = copy.deepcopy(dict(document.payload))
            payload["events"] = [
                copy.deepcopy(dict(event)) if isinstance(event, Mapping) else event
                for event in raw_events
            ] + produced_events
            payload["cadence_proposal"] = metadata
            proposals.append(
                CadenceDocumentProposal(
                    document=MusicalDocument(payload=payload),
                    plan=plan,
                    realization=reclassified,
                    harmonization=harmonization,
                    locked_event_ids=locked_ids,
                    produced_event_ids=tuple(str(event["id"]) for event in produced_events),
                    evaluation_issues=issues,
                    hypotheses=hypotheses,
                    limits=limits,
                    notation_translations=tuple(translations),
                )
            )
    return CadenceDocumentOutcome(
        proposals=tuple(proposals),
        skipped=tuple(skipped),
        hypotheses=hypotheses,
        locked_event_ids=locked_ids,
    )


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


#: observation kinds actually consumed by `harmonic_intent.evaluate_harmonic_intent`
#: (its KINDS/DETECTOR tables), plus the scope kinds it consults for blocking.
#: Other engine rows are not forwarded: several contain integer-keyed maps
#: that the C08 JSON codec refuses, and the evaluator ignores them anyway.
_HARMONIC_EVIDENCE_KINDS = frozenset({
    'harmonic_formula_candidate',
    'observed_midi_idiom_candidate',
    'associated_ii_path',
    'extended_dominant_chain',
    'cadential_shape',
    'tonal_installation_comparison',
    'composite_harmony_profile',
    'persistent_bass_support',
    'persistent_interior_support',
    'constant_layer_structure',
    'dominant_context_occurrence',
    'metric_harmonic_reduction',
    'harmonic_phrase_hierarchy',
    'harmonic_syntax_scope',
    'harmonic_path_scope',
    'layered_harmony_scope',
    'dominant_contrast_scope',
})


def harmonic_evidence(imported: ImportedAnalysis) -> dict:
    """Extract the harmonic-intent evidence bundle from a historical analysis.

    Returns `{observations, execution}` in exactly the shape consumed by
    the unique port operation `harmony.evaluate_harmonic_intent`
    (`params.harmonic_observations` / `payload.harmonic_observations`).
    No detector is re-run and no observation is fabricated: the rows are
    the historical engine's own, deep-copied so later mutation by the
    caller cannot rewrite the source report.

    Only the rows the evaluator actually reads are forwarded (its
    KINDS/DETECTOR tables plus the harmonic scope kinds it checks for
    blocking protection): the full engine output contains rows with
    integer-keyed maps that the C08 JSON codec refuses, rows the
    evaluator never reads, and far more bulk than a persisted run
    request can carry. Filtering here is a codec/contract projection
    on already-produced evidence — indices in witnesses refer to this
    bundle, not to the full engine list; the port's provenance records
    the counts and fingerprint of what was actually evaluated.

    The declared end is NOT guessed here: pass
    `imported.analysis['features']['end_tick']` (or leave the document's
    `source_features.end_tick` to the port) explicitly to the facade.
    """
    analysis = imported.analysis
    observations = [
        copy.deepcopy(row)
        for row in (analysis.get('observations') or ())
        if isinstance(row, dict) and row.get('kind') in _HARMONIC_EVIDENCE_KINDS
    ]
    return {
        'observations': observations,
        'execution': copy.deepcopy(list(analysis.get('detector_execution') or ())),
    }

