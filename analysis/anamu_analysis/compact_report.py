"""Compact report codec: interned notes/contexts and repeated values.

Additive serialization layer over the historical report dicts (v1
``schema_version: 1`` from :mod:`anamu_analysis.engine` and doctoral
``anamu.doctoral-analysis/1`` from :mod:`anamu_analysis.traits`).  The
in-memory dicts are unchanged; only their file projection changes.

Schema ``anamu.compact-report/1`` (historical, still emitted on explicit
request and still read unchanged):

* a ``notes`` table defines every native MIDI note record (a dict carrying
  ``id``, ``onset_tick`` and ``release_tick`` plus the native MIDI fields
  ``track``/``channel``/``midi_key``/``velocity`` emitted by
  :mod:`anamu_analysis.midi_io`) exactly once, deduplicated by its native
  stable id -- exact-content duplicates share the entry, and the same id
  with different native content is an explicit error, never a silent
  overwrite.  Enriched graph nodes that merely reuse a note id stay inline;
* a ``contexts`` table defines every repeated derived context exactly
  once, deduplicated by exact canonical content (JSON with sorted keys;
  list order preserved, as emitted).  Contexts are recognized by the
  shapes the detectors actually emit (``reference_context`` /
  ``response_context``, ``support_by_tick`` frames,
  ``matched_attack_contexts``, ``{line, note_ids, onsets_ticks, keys}``
  evidence, continuation frames, and any dict shaped ``{note_ids, keys}``).

Schema ``anamu.compact-report/2`` (default since r43) adds two tables on
top of the /1 projection, generalizing the interning to the repeated
values that dominate full-evidence reports -- first of all those of the
``rhythmic_context`` detector (``attacks`` / ``note_ids`` and equivalent
lists, ``pulse_levels`` / ``accent_grid_profiles`` sub-objects, and
candidates duplicated between ``observed`` and
``candidate_interpretations`` when canonically identical):

* ``lists`` defines every repeated list exactly once;
* ``objects`` defines every repeated dict exactly once.

A list/dict of the /1 payload is interned into these tables only when its
exact canonical content (sorted-key JSON, list order preserved) occurs at
least twice and the estimated saving is positive (canonical bytes at
least :data:`INTERN_MIN_BYTES`, minus the reference marker and table
entry overhead).  Deduplication is by that complete canonical content:
the encoder verifies the full canonical string of every interned
occurrence against the stored definition, and a reference collision (same
reference, different canonical content) is an explicit ``ValueError``,
never a silent overwrite -- the /1 behaviour for note ids and contexts is
preserved unchanged.  A payload dict that itself looks like a codec
marker (single ``$ctx``/``$note``/``$notes_list``/``$list``/``$obj`` key)
is likewise an explicit error instead of a silent reinterpretation.
Interning is a pure projection: no detector is modified and nothing is
truncated or merged lossily -- alternatives stay distinct occurrences
unless canonically identical.

Relations keep their own properties inline and reference the tables with
single-key markers ``{"$ctx": ...}``, ``{"$note": ...}``,
``{"$notes_list": [...]}``, ``{"$list": ...}`` and ``{"$obj": ...}``.
Serialization is compact by default (no indent); pretty-printing is an
explicit option bounded to small reports (:data:`PRETTY_MAX_BYTES`).

:func:`expand_value` is the exact inverse for both schemas: expanding a
compact envelope returns the original dict (canonical JSON equality).
Historical files (``schema_version`` 1, ``anamu.doctoral-analysis/1`` and
``anamu.compact-report/1``) pass through the same reader unchanged.  /2
envelopes carry per-table ``statistics`` (definitions, references,
definition/reference/occurrence bytes, stage-1-relative saved bytes, and
the ``rhythmic_context`` share of stage-1 repeated occurrences; see
:func:`table_statistics`).
"""
from __future__ import annotations

import copy
import functools
import hashlib
import json
from collections import Counter
from pathlib import Path

COMPACT_SCHEMA_VERSION = "anamu.compact-report/2"
LEGACY_COMPACT_SCHEMA_VERSION = "anamu.compact-report/1"
COMPACT_SCHEMA_VERSIONS = frozenset({
    COMPACT_SCHEMA_VERSION, LEGACY_COMPACT_SCHEMA_VERSION})
PRETTY_MAX_BYTES = 1_000_000

# Minimum canonical size (bytes) for a repeated list/dict to be considered
# for the /2 tables; the final decision also requires a positive estimated
# saving for its actual occurrence count (see _GenericEncoder).
INTERN_MIN_BYTES = 48

_REF_CTX = "$ctx"
_REF_NOTE = "$note"
_REF_NOTES = "$notes_list"
_REF_LIST = "$list"
_REF_OBJ = "$obj"

_MARKER_TO_TABLE = {
    _REF_CTX: "contexts",
    _REF_NOTE: "notes",
    _REF_LIST: "lists",
    _REF_OBJ: "objects",
}
_MARKER_KEYS = frozenset(_MARKER_TO_TABLE) | {_REF_NOTES}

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


def _byte_len(text: str) -> int:
    return len(text.encode("utf-8"))


@functools.lru_cache(maxsize=262144)
def _str_canon(value: str) -> bytes:
    return json.dumps(value, ensure_ascii=False).encode("utf-8")


def _scalar_canon(value) -> bytes:
    t = type(value)
    if t is str:
        return _str_canon(value)
    if t is int:
        return str(value).encode("ascii")
    if t is bool:
        return b"true" if value else b"false"
    if value is None:
        return b"null"
    return json.dumps(value, ensure_ascii=False,
                      separators=(",", ":")).encode("utf-8")


_key_canon_cache: dict = {}


def _key_canon(key) -> bytes:
    if type(key) is str or type(key) is int:
        cached = _key_canon_cache.get(key)
        if cached is not None:
            return cached
    if isinstance(key, str):
        cached = _str_canon(key)
    elif type(key) is int:
        cached = json.dumps(str(key)).encode("ascii")
    else:
        return json.dumps(key, ensure_ascii=False, default=str).encode("utf-8")
    _key_canon_cache[key] = cached
    return cached


def _key_sort(item):
    key = item[0]
    if type(key) is int:
        return (0, key, "")
    if type(key) is str:
        return (1, 0, key)
    return (2, 0, _key_canon(key).decode("utf-8", "replace"))


_marker_bytes_cache: dict = {}


def _marker_canon(marker_key: str, ref) -> bytes:
    cached = _marker_bytes_cache.get((marker_key, ref))
    if cached is None:
        cached = _canonical({marker_key: ref}).encode("utf-8")
        _marker_bytes_cache[(marker_key, ref)] = cached
    return cached


def _notes_list_canon(ids) -> bytes:
    parts = [json.dumps(i, ensure_ascii=False).encode("utf-8") for i in ids]
    return b'{"$notes_list":[' + b",".join(parts) + b"]}"


def _marker_kind(node):
    # Type exact uniquement (chevauchement nul avec l'ancien isinstance
    # pour les dicts ordinaires ; tout dict est exactement dict ici) :
    # l'ancien test isinstance coûtait ~1,5 s cumulées sur David
    # (profil r42, 21 déc. 2026), sortie identique.
    if type(node) is dict and len(node) == 1:
        key = next(iter(node))
        if key in _MARKER_KEYS:
            return key
    return None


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


class _Stage1Encoder:
    """The historical /1 projection: notes + contexts tables."""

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
            if _marker_kind(value) is not None:
                raise ValueError(
                    "compact_report: payload marker collision on key %r "
                    "(single-key codec markers are reserved)"
                    % next(iter(value)))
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


# Backwards-compatible private alias (validation scripts referenced it).
_Encoder = _Stage1Encoder


class _Analyzer:
    """Count exact occurrences of candidate values in a stage-1 tree.

    Bottom-up structural digest (list order preserved, dict keys sorted
    with their types distinguished) plus exact canonical byte length.
    The digest only *selects* candidates: the encoder verifies the full
    canonical content of every interned occurrence, so a digest
    collision surfaces as an explicit error, never a silent merge.
    """

    def __init__(self):
        # (digest, is_list) -> [occurrences, canonical_bytes,
        #                       rhythmic_occurrences, rhythmic_bytes]
        self.counts: dict = {}

    def _record(self, digest, is_list, blen, rhythmic):
        row = self.counts.get((digest, is_list))
        if row is None:
            self.counts[(digest, is_list)] = [1, blen,
                                              1 if rhythmic else 0,
                                              blen if rhythmic else 0]
        else:
            row[0] += 1
            if rhythmic:
                row[2] += 1
                row[3] += blen

    def analyze(self, node, rhythmic=False, root=False):
        kind = _marker_kind(node)
        if kind is not None:
            if kind == _REF_NOTES:
                canon = _notes_list_canon(node[kind])
            else:
                canon = _marker_canon(kind, node[kind])
            return b"M" + canon, len(canon)
        if isinstance(node, dict):
            child_rhythmic = rhythmic or node.get("detector") == "rhythmic_context"
            entries = []
            blen = 2
            items = list(node.items())
            for key, item in items:
                child_hash, child_len = self.analyze(item, child_rhythmic)
                key_canon = _key_canon(key)
                entries.append((key, key_canon, child_hash))
                blen += len(key_canon) + 1 + child_len
            if len(items) > 1:
                blen += len(items) - 1
            entries.sort(key=_key_sort)
            hasher = hashlib.sha256(b"D")
            for _key, key_canon, child_hash in entries:
                hasher.update(b"\x00" + key_canon + b"\x00" + child_hash)
            digest = hasher.digest()
            if not root and items and blen >= INTERN_MIN_BYTES:
                self._record(digest, False, blen, rhythmic)
            return digest, blen
        if isinstance(node, (list, tuple)):
            hasher = hashlib.sha256(b"L")
            blen = 2
            for index, item in enumerate(node):
                child_hash, child_len = self.analyze(item, rhythmic)
                hasher.update(b"\x00" + child_hash)
                blen += child_len + (1 if index else 0)
            digest = hasher.digest()
            if not root and node and blen >= INTERN_MIN_BYTES:
                self._record(digest, True, blen, rhythmic)
            return digest, blen
        canon = _scalar_canon(node)
        return b"S" + canon, len(canon)


class _GenericEncoder:
    """Exact second-pass interning of repeated lists/dicts (/2 tables)."""

    def __init__(self, counts):
        self.lists: dict = {}
        self.objects: dict = {}
        self._canon_by_ref: dict = {}
        self._digest_by_ref: dict = {}
        self.eligible: dict = {}
        for (digest, is_list), row in counts.items():
            occurrences, blen = row[0], row[1]
            if occurrences < 2:
                continue
            marker, prefix = (_REF_LIST, "lst:") if is_list else (_REF_OBJ, "obj:")
            ref = prefix + digest.hex()[:20]
            marker_len = len(_marker_canon(marker, ref))
            entry_overhead = len(json.dumps(ref).encode("utf-8")) + 2
            saving = (occurrences - 1) * blen - occurrences * marker_len - entry_overhead
            if saving > 0:
                self.eligible[digest] = (is_list, ref, marker)

    def _intern(self, encoded, stage1_node, digest, blen, is_list, ref, marker):
        canonical = _canonical(stage1_node)
        known = self._canon_by_ref.get(ref)
        if known is not None and known != canonical:
            raise ValueError(
                "compact_report: repeated-value reference collision for %r "
                "(canonical content differs)" % ref)
        if known is None:
            seen_digest = self._digest_by_ref.get(ref)
            if seen_digest is not None and seen_digest != digest:
                raise ValueError(
                    "compact_report: repeated-value reference collision for %r" % ref)
            table = self.lists if is_list else self.objects
            table[ref] = encoded
            self._canon_by_ref[ref] = canonical
            self._digest_by_ref[ref] = digest
        return {marker: ref}, digest, blen

    def encode(self, node, rhythmic=False, root=False):
        kind = _marker_kind(node)
        if kind is not None:
            if kind == _REF_NOTES:
                canon = _notes_list_canon(node[kind])
                return {_REF_NOTES: list(node[kind])}, b"M" + canon, len(canon)
            canon = _marker_canon(kind, node[kind])
            return {kind: node[kind]}, b"M" + canon, len(canon)
        if isinstance(node, dict):
            child_rhythmic = rhythmic or node.get("detector") == "rhythmic_context"
            encoded = {}
            entries = []
            blen = 2
            for index, (key, item) in enumerate(node.items()):
                enc, child_hash, child_len = self.encode(item, child_rhythmic)
                encoded[key] = enc
                key_canon = _key_canon(key)
                entries.append((key, key_canon, child_hash))
                blen += len(key_canon) + 1 + child_len + (1 if index else 0)
            entries.sort(key=_key_sort)
            hasher = hashlib.sha256(b"D")
            for _key, key_canon, child_hash in entries:
                hasher.update(b"\x00" + key_canon + b"\x00" + child_hash)
            digest = hasher.digest()
            hit = self.eligible.get(digest) if not root else None
            if hit is not None:
                is_list, ref, marker = hit
                return self._intern(encoded, node, digest, blen, is_list, ref, marker)
            return encoded, digest, blen
        if isinstance(node, (list, tuple)):
            encoded = []
            hasher = hashlib.sha256(b"L")
            blen = 2
            for index, item in enumerate(node):
                enc, child_hash, child_len = self.encode(item, rhythmic)
                encoded.append(enc)
                hasher.update(b"\x00" + child_hash)
                blen += child_len + (1 if index else 0)
            digest = hasher.digest()
            hit = self.eligible.get(digest) if not root else None
            if hit is not None:
                is_list, ref, marker = hit
                return self._intern(encoded, node, digest, blen, is_list, ref, marker)
            return encoded, digest, blen
        canon = _scalar_canon(node)
        return node, b"S" + canon, len(canon)


def _count_references(roots):
    """Reference counts per table/ref over payload + every table value."""
    counts = {name: Counter() for name in ("notes", "contexts", "lists", "objects")}
    stack = list(roots)
    while stack:
        node = stack.pop()
        kind = _marker_kind(node)
        if kind is not None:
            if kind == _REF_NOTES:
                for note_id in node[kind]:
                    counts["notes"][note_id] += 1
            else:
                counts[_MARKER_TO_TABLE[kind]][node[kind]] += 1
            continue
        if isinstance(node, dict):
            stack.extend(node.values())
        elif isinstance(node, (list, tuple)):
            stack.extend(node)
    return counts


def _inline_single_use(payload, tables):
    """Inline back lists/objects definitions used at most once.

    A definition referenced by a single retained marker always costs more
    (table entry + marker) than the inline value it replaces, so such
    definitions -- including values whose only retained occurrence sits
    inside an interned parent definition -- are substituted at their
    sole reference site and dropped from the tables, iteratively until
    every remaining lists/objects definition has at least two retained
    references.
    """

    def substitute(node, defs):
        kind = _marker_kind(node)
        if kind in (_REF_LIST, _REF_OBJ):
            name = _MARKER_TO_TABLE[kind]
            if node[kind] in defs[name]:
                # Recurse: the inlined definition may itself reference
                # other single-use definitions dropped in this round.
                return substitute(defs[name][node[kind]], defs)
            return node
        if isinstance(node, dict):
            for key in list(node):
                node[key] = substitute(node[key], defs)
            return node
        if isinstance(node, list):
            for index in range(len(node)):
                node[index] = substitute(node[index], defs)
            return node
        return node

    while True:
        roots = [payload] + [definition for table in tables.values()
                             for definition in table.values()]
        counts = _count_references(roots)
        singles = {
            name: {ref for ref in tables.get(name, {})
                   if counts[name].get(ref, 0) <= 1}
            for name in ("lists", "objects")
        }
        if not any(singles.values()):
            return payload
        defs = {name: {ref: tables[name][ref] for ref in singles[name]}
                for name in singles}
        payload = substitute(payload, defs)
        for name, table in tables.items():
            dropped = singles.get(name, set())
            for ref in list(table):
                if ref in dropped:
                    continue
                table[ref] = substitute(table[ref], defs)
        for name, refs in singles.items():
            for ref in refs:
                del tables[name][ref]


def _expanded_lengths(tables):
    """Memoized stage-consistent expanded length per table definition.

    The expanded length of a definition expands references to its *own*
    table recursively and keeps other tables' markers as-is: exactly the
    inline size that one occurrence would have had at that stage.
    """
    memo: dict = {}

    def def_len(table_name, ref, stack):
        key = (table_name, ref)
        if key in memo:
            return memo[key]
        table = tables.get(table_name) or {}
        if ref not in table:
            raise ValueError(
                "compact_report: %s reference %r missing from tables"
                % (table_name, ref))
        if key in stack:
            raise ValueError(
                "compact_report: cyclic %s table reference %r" % (table_name, ref))
        stack.add(key)
        length = node_len(table[ref], table_name, stack)
        stack.discard(key)
        memo[key] = length
        return length

    def node_len(node, own_table, stack):
        kind = _marker_kind(node)
        if kind is not None:
            if kind == _REF_NOTES:
                if own_table == "notes":
                    return 2 + sum(def_len("notes", i, stack) for i in node[kind]) \
                        + max(0, len(node[kind]) - 1)
                return len(_notes_list_canon(node[kind]))
            if _MARKER_TO_TABLE[kind] == own_table:
                return def_len(own_table, node[kind], stack)
            return len(_marker_canon(kind, node[kind]))
        if isinstance(node, dict):
            total = 2 + max(0, len(node) - 1)
            for key, item in node.items():
                total += len(_key_canon(key)) + 1 + node_len(item, own_table, stack)
            return total
        if isinstance(node, (list, tuple)):
            return 2 + max(0, len(node) - 1) + sum(
                node_len(item, own_table, stack) for item in node)
        return len(_scalar_canon(node))

    return def_len


def table_statistics(envelope) -> dict:
    """Per-table statistics of a compact envelope, recounted from it.

    For each table: ``definitions``, ``references`` (marker occurrences
    over payload + all table definitions; ``$notes_list`` counts one per
    element), ``definition_bytes``, ``reference_bytes``,
    ``occurrence_bytes`` (stage-consistent inline size of every reference,
    see :func:`_expanded_lengths`) and ``saved_bytes`` (occurrence minus
    definition minus reference bytes -- stage-relative, nested savings
    are not additive across tables).  The ``rhythmic_context`` share of
    stage-1 repeated occurrences is published by the /2 envelope's
    embedded ``statistics`` (computed during encoding, where the /1
    payload attribution is still available).
    """
    if not isinstance(envelope, dict) or not isinstance(envelope.get("tables"), dict):
        raise TypeError("table_statistics expects a compact envelope")
    tables = envelope["tables"]
    payload = envelope.get("payload")
    names = ("notes", "contexts", "lists", "objects")
    def_len = _expanded_lengths(tables)

    roots = [payload] + [definition for name in names
                         for definition in (tables.get(name) or {}).values()]
    counts = {name: Counter() for name in names}
    reference_bytes = {name: 0 for name in names}
    stack = list(roots)
    while stack:
        node = stack.pop()
        kind = _marker_kind(node)
        if kind is not None:
            if kind == _REF_NOTES:
                for note_id in node[kind]:
                    counts["notes"][note_id] += 1
                reference_bytes["notes"] += len(_notes_list_canon(node[kind]))
            else:
                name = _MARKER_TO_TABLE[kind]
                counts[name][node[kind]] += 1
                reference_bytes[name] += len(_marker_canon(kind, node[kind]))
            continue
        if isinstance(node, dict):
            stack.extend(node.values())
        elif isinstance(node, (list, tuple)):
            stack.extend(node)

    result = {}
    for name in names:
        table = tables.get(name) or {}
        references = 0
        occurrence_bytes = 0
        for ref, count in counts[name].items():
            if ref not in table:
                raise ValueError(
                    "compact_report: %s reference %r missing from tables"
                    % (name, ref))
            references += count
            occurrence_bytes += count * def_len(name, ref, set())
        definition_bytes = sum(_byte_len(_canonical(definition))
                               for definition in table.values())
        result[name] = {
            "definitions": len(table),
            "references": references,
            "definition_bytes": definition_bytes,
            "reference_bytes": reference_bytes[name],
            "occurrence_bytes": occurrence_bytes,
            "saved_bytes": occurrence_bytes - definition_bytes - reference_bytes[name],
        }
    return result


def _evidence_level(value):
    level = value.get("evidence_level")
    if level is None and isinstance(value.get("provenance"), dict):
        level = value["provenance"].get("evidence_level")
    if level is None and value.get("schema_version") == "anamu.doctoral-analysis/2":
        level = "traits"
    if level is None and value.get("schema_version") == "anamu.doctoral-analysis/1":
        level = "full"
    return level


def compact_value(value, *, schema_version=None) -> dict:
    """Wrap a report dict in a compact envelope (tables + payload).

    Default is :data:`COMPACT_SCHEMA_VERSION` (/2, with the generalized
    repeated-value tables and embedded ``statistics``).  Passing
    ``schema_version=LEGACY_COMPACT_SCHEMA_VERSION`` emits the historical
    /1 envelope (notes/contexts only), byte-identical in shape to the
    pre-r43 codec.
    """
    if not isinstance(value, dict):
        raise TypeError("compact_value expects a report dict")
    version = schema_version or COMPACT_SCHEMA_VERSION
    if version not in COMPACT_SCHEMA_VERSIONS:
        raise ValueError("compact_value: unsupported schema_version %r" % (version,))
    encoder = _Stage1Encoder()
    payload1 = encoder.walk(value)
    level = _evidence_level(value)
    if version == LEGACY_COMPACT_SCHEMA_VERSION:
        envelope = {
            "schema_version": LEGACY_COMPACT_SCHEMA_VERSION,
            "source_schema_version": value.get("schema_version"),
            "tables": {"notes": encoder.notes, "contexts": encoder.contexts},
            "payload": payload1,
        }
        if level is not None:
            envelope["evidence_level"] = level
        return envelope

    analyzer = _Analyzer()
    analyzer.analyze(payload1, root=True)
    for definition in encoder.contexts.values():
        analyzer.analyze(definition, root=True)
    generic = _GenericEncoder(analyzer.counts)
    payload2, _digest, _blen = generic.encode(payload1, root=True)
    contexts2 = {}
    for ref, definition in encoder.contexts.items():
        encoded, _d, _b = generic.encode(definition, root=True)
        contexts2[ref] = encoded
    tables = {
        "notes": encoder.notes,
        "contexts": contexts2,
        "lists": generic.lists,
        "objects": generic.objects,
    }
    # The stage-1 tree is no longer needed once payload2/contexts2 exist;
    # freeing it before the inlining/statistics passes bounds peak memory
    # on opera-sized reports (tables keep their own definitions alive).
    del payload1
    payload2 = _inline_single_use(payload2, tables)
    envelope = {
        "schema_version": COMPACT_SCHEMA_VERSION,
        "source_schema_version": value.get("schema_version"),
        "tables": tables,
        "payload": payload2,
    }
    if level is not None:
        envelope["evidence_level"] = level

    # Stage-1 rhythmic share of the interned repeated values: occurrences
    # counted in the /1 payload under rhythmic_context observations, for
    # the digests actually retained in the /2 tables.
    retained = {}
    stage1 = {}
    for name in ("lists", "objects"):
        refs = set(tables[name])
        occurrences = occurrence_bytes = 0
        total_occurrences = total_bytes = 0
        for (digest, is_list), row in analyzer.counts.items():
            prefix = "lst:" if is_list else "obj:"
            if prefix + digest.hex()[:20] in refs:
                total_occurrences += row[0]
                total_bytes += row[0] * row[1]
                occurrences += row[2]
                occurrence_bytes += row[3]
        retained[name] = {
            "rhythmic_context_stage1_occurrences": occurrences,
            "rhythmic_context_stage1_occurrence_bytes": occurrence_bytes,
            "stage1_occurrences": total_occurrences,
            "stage1_occurrence_bytes": total_bytes,
        }
        stage1[name] = {
            "stage1_occurrences": total_occurrences,
            "stage1_occurrence_bytes": total_bytes,
        }
    envelope["statistics"] = {
        "tables": table_statistics(envelope),
        "plain_canonical_bytes": _byte_len(_canonical(value)),
        "rhythmic_context_stage1": retained,
        "stage1_repeated": stage1,
        "intern_min_bytes": INTERN_MIN_BYTES,
    }
    return envelope


def is_compact(value) -> bool:
    return (isinstance(value, dict)
            and value.get("schema_version") in COMPACT_SCHEMA_VERSIONS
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
    """Inverse of :func:`compact_value`; non-compact values pass through.

    Expands /2 envelopes (notes/contexts/lists/objects) and historical /1
    envelopes alike.  A reference missing from its table, a cyclic table
    reference, or a malformed marker is an explicit ``ValueError``.
    """
    if not is_compact(value):
        return value
    tables = value["tables"]
    notes = tables.get("notes") or {}
    contexts = tables.get("contexts") or {}
    lists = tables.get("lists") or {}
    objects = tables.get("objects") or {}
    table_by_marker = {
        _REF_CTX: contexts,
        _REF_NOTE: notes,
        _REF_LIST: lists,
        _REF_OBJ: objects,
    }
    active: list = []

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
                kind = next(iter(node))
                if kind == _REF_NOTES:
                    ids = node[kind]
                    if not isinstance(ids, list):
                        raise ValueError(
                            "compact_report: $notes_list marker is not a list")
                    return [expand(lookup(notes, note_id, "note"))
                            for note_id in ids]
                if kind in table_by_marker:
                    ref = node[kind]
                    guard = (kind, ref)
                    if guard in active:
                        raise ValueError(
                            "compact_report: cyclic table reference %r" % (ref,))
                    active.append(guard)
                    try:
                        return expand(lookup(table_by_marker[kind], ref, kind))
                    finally:
                        active.pop()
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


def dumps_compact(value, *, pretty=False, schema_version=None) -> str:
    """Serialize ``value`` as a compact envelope (bounded pretty option)."""
    envelope = compact_value(value, schema_version=schema_version)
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


def write_compact_report(path, value, *, pretty=False, schema_version=None) -> Path:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(dumps_compact(value, pretty=pretty,
                                    schema_version=schema_version),
                      encoding="utf-8")
    return target


def loads_report_value(text: str):
    """Parse JSON text; expand transparently if it is a compact envelope."""
    return expand_value(json.loads(text))


def read_report_value(path):
    """Read a JSON report file (v1, doctoral /1, compact /1 or /2), expanded."""
    return loads_report_value(Path(path).read_text(encoding="utf-8"))


def canonical_equal(left, right) -> bool:
    """Canonical-JSON equality used to prove round-trip identity."""
    return _canonical(left) == _canonical(right)
