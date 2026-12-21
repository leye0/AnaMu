"""Compact report codec: interned notes/contexts, compact JSON by default.

Additive serialization layer over the historical report dicts (v1
``schema_version: 1`` from :mod:`anamu_analysis.engine` and doctoral
``anamu.doctoral-analysis/1`` from :mod:`anamu_analysis.traits`).  The
in-memory dicts are unchanged; only their file projection changes:

* a ``notes`` table defines every native MIDI note record (a dict carrying
  ``id``, ``onset_tick`` and ``release_tick`` plus the native MIDI fields
  ``track``/``channel``/``midi_key``/``velocity`` emitted by
  :mod:`anamu_analysis.midi_io`) exactly once, deduplicated by its native
  stable id -- exact-content duplicates share the entry, and the same id
  with different native content is an explicit error, never a silent
  overwrite.  Enriched graph nodes that merely reuse a note id (the
  ``metric``/``vertical_context``/``counterpoint_role_candidates`` nodes of
  ``motif_reduction``) are derived projections, not native note records:
  they stay inline, so a v1 report carrying both shapes for one id stays
  exactly expandable (confrontation r42-equivalence, 2026-12-20);
* a ``contexts`` table defines every repeated derived context exactly
  once, deduplicated by exact canonical content (JSON with sorted keys;
  list order preserved, as emitted).  Contexts are recognized by the
  shapes the detectors actually emit: the ``reference_context`` /
  ``response_context`` objects of ``opening_model_extents``, the
  ``support_by_tick`` frames of ``imitative_answers``, the
  ``matched_attack_contexts`` backgrounds of ``motif_alignment``, the
  ``{line, note_ids, onsets_ticks, keys}`` evidence of
  ``relational_memory``, and the continuation frames of
  ``continuation_context`` (fields ``frame`` / ``actual_frame`` /
  ``reference_context`` / ``response_context`` / ``context_evidence`` /
  ``continuation_evidence``, plus any dict shaped ``{note_ids, keys}``);
* relations keep their own properties (including ``transform``) inline
  and reference the tables with single-key markers ``{"$ctx": ...}``,
  ``{"$note": ...}`` and ``{"$notes_list": [...]}``;
* serialization is compact by default (no indent).  Pretty-printing is
  an explicit option bounded to small reports: beyond
  :data:`PRETTY_MAX_BYTES` it is refused with an error, never silently
  applied to a whole opera report.

:func:`expand_value` is the exact inverse: expanding a compact envelope
returns the original dict (canonical JSON equality).  Historical files
(``schema_version`` 1 or ``anamu.doctoral-analysis/1``) are not compact
envelopes and pass through untouched, so they remain readable as-is.
No detector or musical operator is involved: this module only changes
codec, emission and reading of already-produced dicts.
"""
from __future__ import annotations

import copy
import hashlib
import json
from pathlib import Path

COMPACT_SCHEMA_VERSION = "anamu.compact-report/1"
PRETTY_MAX_BYTES = 1_000_000

_REF_CTX = "$ctx"
_REF_NOTE = "$note"
_REF_NOTES = "$notes_list"

# Fields whose dict values are derived contexts, whatever their exact
# shape (opening-model contexts, continuation frames, relational
# evidence).  ``support_by_tick`` is handled per frame below.
_CONTEXT_KEYS = frozenset({
    "reference_context", "response_context",
    "context_evidence", "continuation_evidence",
    "actual_frame", "frame",
})


def _canonical(value) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"))


def _is_note_record(value) -> bool:
    # Native MIDI note records only (midi_io.read_midi): the enriched
    # motif_reduction graph nodes share the same native id/onset/release
    # but are projections (metric/vertical_context/...), not the note
    # itself -- interning them by id would collide with the native record.
    return (isinstance(value, dict)
            and isinstance(value.get("id"), str)
            and "onset_tick" in value and "release_tick" in value
            and "midi_key" in value and "track" in value
            and "channel" in value and "velocity" in value)


def _is_context_shape(value) -> bool:
    return (isinstance(value, dict)
            and isinstance(value.get("note_ids"), list)
            and isinstance(value.get("keys"), list))


class _Encoder:
    def __init__(self):
        self.notes = {}
        self.contexts = {}
        self._ctx_by_canonical = {}

    def _intern_context(self, transformed) -> str:
        canonical = _canonical(transformed)
        known = self._ctx_by_canonical.get(canonical)
        if known is not None:
            return known
        ref = "ctx:" + hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:20]
        if ref in self.contexts and _canonical(self.contexts[ref]) != canonical:
            raise ValueError("compact_report: context reference collision")
        self.contexts[ref] = transformed
        self._ctx_by_canonical[canonical] = ref
        return ref

    def _register_note(self, transformed) -> str:
        note_id = transformed["id"]
        known = self.notes.get(note_id)
        if known is not None and _canonical(known) != _canonical(transformed):
            raise ValueError(
                "compact_report: note id %r with conflicting content" % note_id)
        self.notes[note_id] = transformed
        return note_id

    def walk(self, value, force_context=False):
        if isinstance(value, dict):
            if _is_note_record(value):
                transformed = {k: self.walk(v) for k, v in value.items()}
                return {_REF_NOTE: self._register_note(transformed)}
            if force_context or _is_context_shape(value):
                transformed = {k: self.walk(v) for k, v in value.items()}
                return {_REF_CTX: self._intern_context(transformed)}
            out = {}
            for key, item in value.items():
                if key == "support_by_tick" and isinstance(item, dict):
                    out[key] = {tick: self.walk(frame, force_context=True)
                                for tick, frame in item.items()}
                else:
                    out[key] = self.walk(item, force_context=key in _CONTEXT_KEYS)
            return out
        if isinstance(value, (list, tuple)):
            if value and all(_is_note_record(item) for item in value):
                ids = []
                for item in value:
                    marker = self.walk(item)
                    ids.append(marker[_REF_NOTE])
                return {_REF_NOTES: ids}
            return [self.walk(item) for item in value]
        return value


def compact_value(value) -> dict:
    """Wrap a report dict in the compact envelope (tables + payload)."""
    if not isinstance(value, dict):
        raise TypeError("compact_value expects a report dict")
    encoder = _Encoder()
    payload = encoder.walk(value)
    level = value.get("evidence_level")
    if level is None and isinstance(value.get("provenance"), dict):
        level = value["provenance"].get("evidence_level")
    if level is None and value.get("schema_version") == "anamu.doctoral-analysis/2":
        level = "traits"
    if level is None and value.get("schema_version") == "anamu.doctoral-analysis/1":
        level = "full"
    envelope = {
        "schema_version": COMPACT_SCHEMA_VERSION,
        "source_schema_version": value.get("schema_version"),
        "tables": {"notes": encoder.notes, "contexts": encoder.contexts},
        "payload": payload,
    }
    if level is not None:
        envelope["evidence_level"] = level
    return envelope


def is_compact(value) -> bool:
    return (isinstance(value, dict)
            and value.get("schema_version") == COMPACT_SCHEMA_VERSION
            and "payload" in value
            and isinstance(value.get("tables"), dict))


def evidence_level_of(value):
    """Declared evidence level of a report value (``traits``/``full``/None)."""
    if not isinstance(value, dict):
        return None
    if isinstance(value.get("evidence_level"), str):
        return value["evidence_level"]
    prov = value.get("provenance")
    if isinstance(prov, dict) and isinstance(prov.get("evidence_level"), str):
        return prov["evidence_level"]
    if value.get("schema_version") == "anamu.doctoral-analysis/2":
        return "traits"
    if value.get("schema_version") == "anamu.doctoral-analysis/1":
        return "full"
    return None


def expand_value(value):
    """Inverse of :func:`compact_value`; non-compact values pass through."""
    if not is_compact(value):
        return value
    tables = value["tables"]
    notes = tables.get("notes") or {}
    contexts = tables.get("contexts") or {}

    def lookup(table, key, kind):
        try:
            return copy.deepcopy(table[key])
        except (KeyError, TypeError):
            raise ValueError(
                "compact_report: %s reference %r missing from tables"
                % (kind, key)) from None

    def expand(node):
        if isinstance(node, dict):
            if len(node) == 1:
                if _REF_CTX in node:
                    return expand(lookup(contexts, node[_REF_CTX], "context"))
                if _REF_NOTE in node:
                    return expand(lookup(notes, node[_REF_NOTE], "note"))
                if _REF_NOTES in node:
                    return [expand(lookup(notes, note_id, "note"))
                            for note_id in node[_REF_NOTES]]
            return {k: expand(v) for k, v in node.items()}
        if isinstance(node, list):
            return [expand(item) for item in node]
        return node

    expanded = expand(value["payload"])
    declared = value.get("evidence_level")
    actual = evidence_level_of(expanded)
    if declared is not None and actual is not None and declared != actual:
        raise ValueError(
            "compact_report: evidence_level mismatch between envelope "
            f"({declared!r}) and payload ({actual!r})")
    return expanded


def dumps_compact(value, *, pretty=False) -> str:
    """Serialize ``value`` as a compact envelope (bounded pretty option)."""
    envelope = compact_value(value)
    compact_text = json.dumps(envelope, ensure_ascii=False, sort_keys=True,
                               separators=(",", ":")) + "\n"
    if not pretty:
        return compact_text
    size = len(compact_text.encode("utf-8"))
    if size > PRETTY_MAX_BYTES:
        raise ValueError(
            "compact_report: pretty-print refused for a %d-byte compact "
            "report (limit %d bytes); use the compact form or extract a "
            "smaller excerpt" % (size, PRETTY_MAX_BYTES))
    return json.dumps(envelope, ensure_ascii=False, sort_keys=True,
                      indent=2) + "\n"


def write_compact_report(path, value, *, pretty=False) -> Path:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(dumps_compact(value, pretty=pretty), encoding="utf-8")
    return target


def loads_report_value(text: str):
    """Parse JSON text; expand transparently if it is a compact envelope."""
    return expand_value(json.loads(text))


def read_report_value(path):
    """Read a JSON report file (v1, doctoral /1, or compact), expanded."""
    return loads_report_value(Path(path).read_text(encoding="utf-8"))


def canonical_equal(left, right) -> bool:
    """Canonical-JSON equality used to prove round-trip identity."""
    return _canonical(left) == _canonical(right)
