#!/usr/bin/env python3
"""Retrieve the acquired pop corpus from pinned sources; no musical inference.

Requires mido==1.3.3 only to export existing MIDI lyric events. Payloads are
written outside the public repository. The manifest contains quality limits.

Downloads use exact byte intervals only: for the main archive, the merged
union of [offset, offset+30+len(name)+compressed_size) over retained members;
for the genius-clean archive, a bounded tail range (EOCD search), the central
directory at its end, then merged exact intervals of retained members. The
whole genius archive is never downloaded. Cache files are named
``<source>-<start>-<end_inclusive>-<sha256 of span>.bin`` and reused only when
their length and embedded sha256 both match. Every run publishes required,
downloaded and cache-reused bytes per source.
"""
import argparse
import gzip
import hashlib
import io
import json
from pathlib import Path, PurePosixPath
import struct
import urllib.request
import zlib

import mido

ROOT = Path(__file__).resolve().parents[1]
GENIUS_MATCHES_MEMBER = 'Lyrics/genius_lyrics_cleaned_matches.jsonl'
# Bounded tail fetched first for the genius archive: 22-byte EOCD plus the
# maximum 65535-byte archive comment. The central directory itself is then
# fetched as the exact preceding interval [cd_offset, tail_start).
GENIUS_TAIL_BOUND = 22 + 65535


class NeedMore(Exception):
    """Local header shows the member span extends past the fetched interval."""

    def __init__(self, needed_end):
        super().__init__(f'member extends to {needed_end}')
        self.needed_end = needed_end


def digest(data):
    return hashlib.sha256(data).hexdigest()


def retrieve(url, start=None, end=None):
    headers = {'Range': f'bytes={start}-{end}'} if start is not None else {}
    request = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(request, timeout=120) as response:
        if start is not None:
            expected = f'bytes {start}-{end}/'
            if response.status != 206 or not response.headers.get('Content-Range', '').startswith(expected):
                raise ValueError('Source did not honor the requested byte range')
        return response.read()


def embedded_lyrics(data):
    midi = mido.MidiFile(file=io.BytesIO(data))
    result = 'source_track\tabsolute_tick\ttext_json\n'
    for ti, track in enumerate(midi.tracks):
        tick = 0
        for event in track:
            tick += event.time
            if event.type == 'lyrics' and event.text.strip():
                result += f'{ti}\t{tick}\t{json.dumps(event.text, ensure_ascii=False)}\n'
    return result.encode('utf-8')


def unpack_member(span, start, spec):
    offset = spec['offset'] - start
    if offset < 0 or offset + 30 > len(span):
        raise NeedMore(offset + start + 30)
    fields = struct.unpack('<4s5H3L2H', span[offset:offset + 30])
    if fields[0] != b'PK\x03\x04':
        raise ValueError('Invalid ZIP member header')
    payload_offset = offset + 30 + fields[-2] + fields[-1]
    payload_end = payload_offset + spec['compressed_size']
    if payload_end > len(span):
        raise NeedMore(start + payload_end)
    data = span[payload_offset:payload_end]
    if fields[3] == 8:
        data = zlib.decompress(data, -15)
    elif fields[3] != 0:
        raise ValueError('Unsupported ZIP compression')
    if len(data) != spec['size'] or (zlib.crc32(data) & 0xffffffff) != spec['crc32']:
        raise ValueError('ZIP member checksum mismatch')
    return data


def merge_intervals(specs):
    """Exact member spans merged only where they overlap or touch.

    Span of a member: [offset, offset+30+len(name)+compressed_size). Gaps
    greater than zero between members are never downloaded.
    """
    spans = sorted(
        (s['offset'], s['offset'] + 30 + len(s['name'].encode('utf-8')) + s['compressed_size'], s)
        for s in specs)
    merged = []
    for start, end, spec in spans:
        if merged and start <= merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], end)
            merged[-1][2].append(spec)
        else:
            merged.append([start, end, [spec]])
    return merged


def new_bucket():
    return {'required_bytes': 0, 'downloaded_bytes': 0, 'reused_bytes': 0, 'interval_count': 0}


def fetch_interval(cache, prefix, url, start, end, bucket):
    """Return bytes [start, end) of url, reusing a sha-named cache file.

    A cache file is reused only when its name embeds the sha256 of its exact
    content and its length matches the interval; stale/corrupt files with our
    naming scheme but wrong content are removed and re-downloaded.
    """
    needed = end - start
    bucket['required_bytes'] += needed
    bucket['interval_count'] += 1
    pattern = f'{prefix}-{start}-{end - 1}-*.bin'
    for candidate in sorted(cache.glob(pattern)):
        data = candidate.read_bytes()
        embedded = candidate.name[len(f'{prefix}-{start}-{end - 1}-'):-4]
        if len(data) == needed and digest(data) == embedded:
            bucket['reused_bytes'] += len(data)
            return data
        candidate.unlink()
    data = retrieve(url, start, end - 1)
    if len(data) != needed:
        raise ValueError(f'Short range response for {prefix} {start}-{end - 1}: '
                         f'{len(data)} of {needed} bytes')
    bucket['downloaded_bytes'] += len(data)
    (cache / f'{prefix}-{start}-{end - 1}-{digest(data)}.bin').write_bytes(data)
    return data


def unpack_with_extension(cache, prefix, url, span, start, spec, bucket):
    """Unpack, fetching only the missing tail bytes if the local header
    (e.g. an extra field) makes the member extend past the interval."""
    try:
        return unpack_member(span, start, spec)
    except NeedMore as more:
        current_end = start + len(span)
        if more.needed_end <= current_end:
            raise
        extra = fetch_interval(cache, prefix, url, current_end, more.needed_end, bucket)
        return unpack_member(span + extra, start, spec)


def find_eocd(chunk, chunk_start):
    """Locate the End Of Central Directory record inside a bounded tail."""
    signature = b'PK\x05\x06'
    index = chunk.rfind(signature)
    while index != -1:
        if index + 22 <= len(chunk):
            fields = struct.unpack('<4s4H2LH', chunk[index:index + 22])
            if index + 22 + fields[-1] == len(chunk):
                total_entries, cd_size, cd_offset = fields[4], fields[5], fields[6]
                if total_entries == 0xFFFF or cd_size == 0xFFFFFFFF or cd_offset == 0xFFFFFFFF:
                    raise ValueError('ZIP64 genius archive not supported by bounded tail reader')
                if cd_offset + cd_size <= chunk_start + index:
                    return cd_offset, cd_size, total_entries
        index = chunk.rfind(signature, 0, index)
    raise ValueError('End of central directory not found in bounded tail range')


def parse_central_directory(cd_data):
    specs = {}
    pos = 0
    while pos + 46 <= len(cd_data):
        fields = struct.unpack('<4s6H3L5H2L', cd_data[pos:pos + 46])
        if fields[0] != b'PK\x01\x02':
            raise ValueError('Invalid central directory entry')
        name_len, extra_len, comment_len = fields[10], fields[11], fields[12]
        name = cd_data[pos + 46:pos + 46 + name_len].decode('utf-8', 'surrogateescape')
        if name not in specs:
            specs[name] = {
                'name': name,
                'offset': fields[16],
                'compressed_size': fields[8],
                'size': fields[9],
                'crc32': fields[7],
                'compression': fields[4],
            }
        pos += 46 + name_len + extra_len + comment_len
    return specs


def selection_ids(path, by_id):
    """Identities requested by an explicit selection file, in file order.

    Accepts the published lot selection ({"songs": [{"catalogue_id": ...,
    "midi_sha256": ...}, ...]}), a JSON list of ids/objects, a JSON object
    with ids/catalogue_ids/identities, or a text file with one id per line.
    Every deviation (duplicate, unknown, midi sha mismatch) is a named
    refusal before any download.
    """
    raw = path.read_bytes()
    file_sha = digest(raw)
    ids = []
    declared_sha = {}
    try:
        doc = json.loads(raw)
    except (UnicodeDecodeError, json.JSONDecodeError):
        doc = None
    items = None
    if isinstance(doc, dict):
        for key in ('songs', 'ids', 'catalogue_ids', 'identities'):
            if isinstance(doc.get(key), list):
                items = doc[key]
                break
        if items is None:
            raise ValueError(f'Selection file has no songs/ids list: {path}')
    elif isinstance(doc, list):
        items = doc
    elif doc is None:
        items = raw.decode('utf-8').splitlines()
    for item in items:
        if isinstance(item, str):
            item_id = item.strip()
            if not item_id or item_id.startswith('#'):
                continue
        elif isinstance(item, dict):
            item_id = item.get('catalogue_id') or item.get('id') or ''
            if item.get('midi_sha256'):
                declared_sha[item_id] = item['midi_sha256']
        else:
            raise ValueError(f'Invalid selection entry: {item!r}')
        if not item_id or PurePosixPath(item_id).name != item_id or item_id in ('.', '..'):
            raise ValueError(f'Invalid item ID in selection: {item_id!r}')
        ids.append(item_id)
    if not ids:
        raise ValueError(f'Selection file names no identitites: {path}')
    if len(set(ids)) != len(ids):
        dupes = sorted({i for i in ids if ids.count(i) > 1})
        raise ValueError('Duplicate identities in selection: ' + ', '.join(dupes))
    unknown = [i for i in ids if i not in by_id]
    if unknown:
        raise ValueError('Selection identities absent from catalogue: ' + ', '.join(unknown))
    for item_id, sha in declared_sha.items():
        expected = by_id[item_id]['files']['score.mid']['sha256']
        if sha != expected:
            raise ValueError(f'Selection midi sha256 mismatch for {item_id}: '
                             f'{sha} != catalogue {expected}')
    return ids, file_sha


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--destination', type=Path, required=True)
    parser.add_argument('--cache', type=Path, required=True)
    parser.add_argument('--selection', type=Path, default=None,
                        help='bounded selection file (identities to materialize; '
                             'without it, all catalogue identities)')
    args = parser.parse_args()
    destination = args.destination.resolve()
    repo = ROOT.parents[1]
    if destination == repo or repo in destination.parents:
        parser.error('Choose a destination outside the public repository')
    cache = args.cache.resolve()
    if cache == repo or repo in cache.parents:
        parser.error('Choose a cache outside the public repository')
    destination.mkdir(parents=True, exist_ok=True)
    cache.mkdir(parents=True, exist_ok=True)
    manifest = json.loads((ROOT / 'manifest.json').read_text())
    sources = json.loads((ROOT / 'sources.json').read_text())
    member_specs = {}
    for shard in manifest['source_member_shards']:
        path = PurePosixPath(shard['path'])
        if path.is_absolute() or '..' in path.parts:
            raise ValueError('Invalid source-member shard path')
        data = (ROOT / path).read_bytes()
        if digest(data) != shard['sha256']:
            raise ValueError('Source-member shard checksum mismatch')
        member_specs.update(json.loads(gzip.decompress(data)))
    entries = []
    for shard in manifest['entry_shards']:
        path = PurePosixPath(shard['path'])
        if path.is_absolute() or '..' in path.parts:
            raise ValueError('Invalid shard path')
        data = (ROOT / path).read_bytes()
        if digest(data) != shard['sha256']:
            raise ValueError('Entry shard checksum mismatch')
        entries.extend(json.loads(gzip.decompress(data)))
    if len(entries) != manifest['summary']['distinct_song_identities_acquired']:
        raise ValueError('Entry count mismatch')
    by_id = {e['id']: e for e in entries}
    selected_ids = None
    selection_sha256 = None
    if args.selection is not None:
        selected_ids, selection_sha256 = selection_ids(args.selection.resolve(), by_id)
        entries = [by_id[i] for i in selected_ids]
    refusals = []

    def refuse(item_id, reason):
        refusals.append({'id': item_id, 'reason': str(reason)})

    stats = {'main': new_bucket(), 'genius_queue': new_bucket(), 'genius_members': new_bucket()}
    retrieved = {}
    failed_members = {}
    main_url = sources['main_archive']['download_url']
    main_members = {n for e in entries if e['source']['source'] == 'lyrics-midi-main'
                    for n in (e['source']['midi_member'], e['source']['lyrics_member'])}
    specs = [member_specs[n] for n in sorted(main_members) if n in member_specs]
    for name in sorted(main_members):
        if name not in member_specs:
            failed_members[name] = 'member absent from catalogue'
    for start, end, group in merge_intervals(specs):
        try:
            span = fetch_interval(cache, 'main', main_url, start, end, stats['main'])
            for spec in group:
                retrieved[spec['name']] = unpack_with_extension(
                    cache, 'main', main_url, span, start, spec, stats['main'])
        except Exception as error:  # per-interval refusal, named per song below
            for spec in group:
                failed_members[spec['name']] = f'range {start}-{end - 1}: {error}'
    clean_entries = [e for e in entries if e['source']['source'] == 'lyrics-midi-genius']
    retrieved_genius = {}
    failed_genius = {}
    clean_error = None
    lyric_rows = {}
    if clean_entries:
        genius_url = sources['clean_archive']['download_url']
        try:
            total = sources['clean_archive']['bytes']
            # The bounded tail over-fetches the EOCD search window; once the
            # central directory is located, required counts only the exact
            # queue [cd_offset, total). Downloaded/reused stay as measured.
            tail_len = min(total, GENIUS_TAIL_BOUND)
            tail_start = total - tail_len
            chunk = fetch_interval(cache, 'genius-queue', genius_url,
                                   tail_start, total, stats['genius_queue'])
            stats['genius_queue']['downloaded_tail_bytes'] = (
                stats['genius_queue']['downloaded_bytes']
                + stats['genius_queue']['reused_bytes'])
            cd_offset, cd_size, _total_entries = find_eocd(chunk, tail_start)
            if cd_offset < tail_start:
                prefix = fetch_interval(cache, 'genius-queue', genius_url,
                                        cd_offset, tail_start, stats['genius_queue'])
                cd_data = prefix + chunk[:cd_offset + cd_size - tail_start]
            else:
                cd_data = chunk[cd_offset - tail_start:cd_offset + cd_size - tail_start]
            cd_specs = parse_central_directory(cd_data)
            # Required queue is the exact [cd_offset, total) span, however
            # much of it arrived inside the bounded EOCD search tail.
            stats['genius_queue']['required_bytes'] = total - cd_offset
        except Exception as error:
            cd_specs = None
            clean_error = error
        if cd_specs is not None:
            needed_names = sorted({e['source']['midi_member'] for e in clean_entries}
                                  | {GENIUS_MATCHES_MEMBER})
            needed_specs = []
            for name in needed_names:
                if name in cd_specs:
                    needed_specs.append(cd_specs[name])
                else:
                    failed_genius[name] = 'member absent from central directory'
            for start, end, group in merge_intervals(needed_specs):
                try:
                    span = fetch_interval(cache, 'genius', genius_url, start, end,
                                          stats['genius_members'])
                    for spec in group:
                        retrieved_genius[spec['name']] = unpack_with_extension(
                            cache, 'genius', genius_url, span, start, spec,
                            stats['genius_members'])
                except Exception as error:
                    for spec in group:
                        failed_genius[spec['name']] = f'range {start}-{end - 1}: {error}'
            if GENIUS_MATCHES_MEMBER in retrieved_genius:
                try:
                    for line in retrieved_genius[GENIUS_MATCHES_MEMBER].splitlines():
                        row = json.loads(line)
                        for name in row[1]:
                            lyric_rows.setdefault('MIDIs/' + name, []).extend(row[2])
                except Exception as error:
                    clean_error = error
                    lyric_rows = {}
            elif GENIUS_MATCHES_MEMBER not in failed_genius:
                clean_error = 'matches member unavailable'

    for entry in entries:
        item_id = entry['id']
        if PurePosixPath(item_id).name != item_id or item_id in ('.', '..'):
            refuse(item_id, 'Invalid item ID')
            continue
        source = entry['source']
        try:
            if source['source'] == 'lyrics-midi-genius':
                if source['midi_member'] in failed_genius:
                    raise ValueError(f"source member unavailable ({failed_genius[source['midi_member']]})")
                if GENIUS_MATCHES_MEMBER in failed_genius or not lyric_rows:
                    raise ValueError(
                        f"clean archive unavailable: {clean_error or failed_genius.get(GENIUS_MATCHES_MEMBER)}")
                midi = retrieved_genius[source['midi_member']]
                matches = [m['lyrics'].encode('utf-8') for m in lyric_rows[source['midi_member']]]
                lyrics = next((v for v in matches if digest(v) == entry['files']['lyrics.txt']['sha256']), None)
                if lyrics is None:
                    raise ValueError('Published lyric pairing not found in pinned source')
            else:
                for member in (source['midi_member'], source['lyrics_member']):
                    if member in failed_members:
                        raise ValueError(f'source member unavailable ({failed_members[member]})')
                midi = retrieved[source['midi_member']]
                lyrics = retrieved[source['lyrics_member']]
            payloads = {'score.mid': midi, 'lyrics.txt': lyrics}
            if 'lyrics-timed.tsv' in entry['files']:
                payloads['lyrics-timed.tsv'] = embedded_lyrics(midi)
        except Exception as error:
            refuse(item_id, error)
            continue
        # Confront every payload (bytes + sha256) before writing anything.
        mismatched = [name for name, payload in payloads.items()
                      if len(payload) != entry['files'][name]['bytes']
                      or digest(payload) != entry['files'][name]['sha256']]
        if mismatched:
            refuse(item_id, 'Published file checksum mismatch: '
                   + ', '.join(item_id + '/' + n for n in mismatched))
            continue
        folder = destination / 'items' / item_id
        folder.mkdir(parents=True, exist_ok=True)
        try:
            for name, payload in payloads.items():
                path = folder / name
                if path.exists() and path.read_bytes() != payload:
                    raise ValueError('Refusing to replace a different local file: ' + str(path))
            for name, payload in payloads.items():
                (folder / name).write_bytes(payload)
        except Exception as error:
            refuse(item_id, error)
            continue
        (folder / 'metadata.json').write_text(json.dumps(entry, ensure_ascii=False, indent=2) + '\n')

    totals = new_bucket()
    for bucket in stats.values():
        for key in ('required_bytes', 'downloaded_bytes', 'reused_bytes', 'interval_count'):
            totals[key] += bucket[key]
    cache_stats = {'buckets': stats, 'total': totals}

    expanded = {k: v for k, v in manifest.items() if k != 'entry_shards'}
    expanded['entries'] = entries
    expanded['cache_download_intervals'] = cache_stats
    if selected_ids is not None:
        expanded['bounded_materialization'] = {
            'selection_path': str(args.selection.resolve()),
            'selection_sha256': selection_sha256,
            'requested_ids': selected_ids,
            'materialized_ids': [e['id'] for e in entries
                                 if e['id'] not in {r['id'] for r in refusals}],
            'refusals': refusals,
        }
    else:
        expanded['bounded_materialization'] = {'refusals': refusals}
    (destination / 'manifest.json').write_text(json.dumps(expanded, ensure_ascii=False, indent=2) + '\n')
    materialized = len(entries) - len(refusals)
    print(f'Materialized {materialized} acquired song identities; '
          f'{len(refusals)} named refusals. Quality limits remain in manifest.json.')
    for label, bucket in stats.items():
        print(f"CACHE {label}: required={bucket['required_bytes']} bytes "
              f"downloaded={bucket['downloaded_bytes']} bytes "
              f"reused={bucket['reused_bytes']} bytes intervals={bucket['interval_count']}")
    print(f"CACHE total: required={totals['required_bytes']} bytes "
          f"downloaded={totals['downloaded_bytes']} bytes "
          f"reused={totals['reused_bytes']} bytes intervals={totals['interval_count']}")
    for refusal in refusals:
        print(f"REFUSED {refusal['id']}: {refusal['reason']}")
    if refusals:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
