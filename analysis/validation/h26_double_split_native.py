"""Native read_kern walkthrough: successive unlabelled splits (BWV 846 prelude)
against the pinned terminal-split and labelled sic/ossia witnesses."""
from collections import Counter
from hashlib import sha1, sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.request import urlopen
import json, subprocess
from anamu_analysis.run_workspace import run_tempdir as _run_tempdir
from anamu_analysis.kern_io import read_kern

FUGUES_REV = '5095752e0503c63663f28f4b8d21a5b6ea081a08'
# Canonical SHA-256 of the whole read_kern result before successive-split support,
# recorded on wtc1f03 (terminal split, BWV 848), wtc1f01 (labelled sic/ossia,
# BWV 846 fugue) and wtc1f04 (BWV 849). A mismatch means those witnesses changed.
PREVIOUS_SCORE_SHA256 = {
    'wtc1f03.krn': 'c1e2fdbcefdda6a3ae18a3fdd4a3c7720c52dc2ac8822c857b6836599c614c8d',
    'wtc1f01.krn': '97508bb0f37784a5623621a7c0b99e23b9cd0b352087019acbdcf48d5bda5dc0',
    'wtc1f04.krn': '23010a59ba7df646fdfc5c2243ac4e348dfdcf70fdf76078ad7581ffbc3b7f28',
}

def verify(p, digest):
    raw = p.read_bytes()
    actual = sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()
    if actual != digest:
        raise ValueError(f'Source blob mismatch: {p} expected {digest}, got {actual}')
    return actual

def emit(value):
    print(json.dumps(value, ensure_ascii=False), flush=True)

def score_sha256(score):
    canonical = json.dumps(score, sort_keys=True, ensure_ascii=False, separators=(',', ':')).encode()
    return sha256(canonical).hexdigest()

def fetch(tmp, url, name, digest):
    with urlopen(url, timeout=30) as response:
        raw = response.read()
    path = Path(tmp) / name
    path.write_bytes(raw)
    return path, verify(path, digest)

def expect_error(label, text, message):
    with _run_tempdir('h26-double-split') as tmp:
        path = Path(tmp) / 'case.krn'
        path.write_text(text)
        try:
            read_kern(path)
        except ValueError as exc:
            if message not in str(exc):
                raise ValueError(f'{label}: expected {message!r}, got {exc}')
            emit({'case': label, 'rejected': str(exc)})
            return
    raise ValueError(f'{label}: expected ValueError {message!r}, score was accepted')

emit({'checkout': subprocess.check_output(['git', 'rev-parse', 'HEAD'], text=True).strip()})
with _run_tempdir('h26-double-split') as tmp:
    for name in ('wtc1f03.krn', 'wtc1f01.krn', 'wtc1f04.krn'):
        path, digest = fetch(tmp,
            f'https://raw.githubusercontent.com/humdrum-tools/bach-wtc-fugues/{FUGUES_REV}/kern/{name}',
            name, {'wtc1f03.krn': 'fc22a8a33080e381d1630f48778b61f9ce60df28',
                   'wtc1f01.krn': '3070752d4acc73f654f21e44ce11b4c9831e07b9',
                   'wtc1f04.krn': '3008416080f634bb983abc401035ebf6e4de98d8'}[name])
        score = read_kern(path)
        actual = score_sha256(score)
        emit({'case': name, 'source_blob': digest, 'score_sha256': actual,
              'unchanged_from_before_successive_splits': actual == PREVIOUS_SCORE_SHA256[name],
              'end_tick': score['end_tick'],
              'spine_events': {line: len(ns) for line, ns in score['spines'].items()},
              'line_start_ticks': score['line_start_ticks'],
              'spine_topology': score['spine_topology']})
        if actual != PREVIOUS_SCORE_SHA256[name]:
            raise ValueError(f'Existing witness changed: {name}')

    path, digest = fetch(tmp,
        'https://raw.githubusercontent.com/humdrum-tools/bach-wtc/master/kern/wtc1p01.krn',
        'wtc1p01.krn', '2ce4e85ed4ed262d82d9ab84ee02b8c8201654ae')
    score = read_kern(path)
    attacks = Counter(e['line'] for e in score['written_events']
                      if e['kind'] == 'pitched' and e['attack'])
    numeric_barlines = [b for b in score['barlines'] if b['label'][1:2].isdigit()]
    chords = [e for ns in score['spines'].values() for e in ns if e['kind'] == 'chord_barrier']
    first_pitched = {}
    for line in sorted(score['spines']):
        first_pitched[line] = next(
            {'id': e['id'], 'onset_tick': e['onset_tick'], 'release_tick': e['release_tick'],
             'midi_key': e.get('midi_key', e.get('midi_keys'))}
            for e in score['written_events'] if e['line'] == line and e['kind'] == 'pitched')
    emit({'case': 'wtc1p01.krn (BWV 846 prelude, double initial split)',
          'source_blob': digest, 'sha256': score['sha256'], 'reading': score['reading'],
          'end_tick': score['end_tick'], 'numeric_barlines': len(numeric_barlines),
          'barline_labels': [b['label'] for b in score['barlines']],
          'spine_events': {line: len(ns) for line, ns in score['spines'].items()},
          'written_attacks_by_line': dict(sorted(attacks.items())),
          'written_attacks_total': sum(attacks.values()),
          'line_start_ticks': score['line_start_ticks'],
          'spine_topology': score['spine_topology'],
          'chord_barriers': chords, 'first_pitched_by_line': first_pitched})
    expected_topology = [
        {'kind': 'spine_split', 'tick': 0, 'source_row': 21, 'first_data_row': 23,
         'parent': 'spine:1', 'children': ['spine:1', 'spine:3']},
        {'kind': 'spine_split', 'tick': 0, 'source_row': 22, 'first_data_row': 23,
         'parent': 'spine:1', 'children': ['spine:1', 'spine:2']}]
    if (list(score['spines']) != ['spine:1', 'spine:2', 'spine:3']
            or score['end_tick'] != 67200 or len(numeric_barlines) != 35
            or sum(attacks.values()) != 549 or score['spine_topology'] != expected_topology
            or score['line_start_ticks'] != {'spine:1': 0, 'spine:2': 0, 'spine:3': 0}
            or len(chords) != 1 or chords[0]['attack_count'] != 3
            or chords[0]['id'] != 'spine:1:row:601:chord'):
        raise ValueError('wtc1p01 native reading mismatch')

    # A successive split after data, at a synchronized point with no open tie,
    # renumbers the following line positionally in every recorded identity.
    path = Path(tmp) / 'successive_after_data.krn'
    path.write_text("**kern\t**kern\n4c\t4c\n*^\t*\n4c\t4c\t4c\n4c\t4c\t4c\n*-\t*-\t*-\n")
    score = read_kern(path)
    emit({'case': 'successive_split_after_data', 'spine_topology': score['spine_topology'],
          'line_start_ticks': score['line_start_ticks'],
          'event_ids_by_line': {line: [e['id'] for e in ns] for line, ns in score['spines'].items()}})
    if score['line_start_ticks'] != {'spine:1': 0, 'spine:2': 480, 'spine:3': 0}:
        raise ValueError('successive_split_after_data: line_start_ticks mismatch')

expect_error('asynchronous_split',
    "**kern\t**kern\n4c\t2c\n*^\t*\n4c\t4c\t4c\n*-\t*-\t*-\n",
    'Unsupported unlabelled spine split')
expect_error('split_with_open_tie',
    "**kern\t**kern\n4c[\t4c\n*^\t*\n4c\t4c\t4c\n*-\t*-\t*-\n",
    'Unsupported unlabelled spine split')
expect_error('merge_without_correspondence',
    "**kern\n4c\n*v\n*-\n",
    'Unsupported spine merge')
expect_error('multiple_splits_one_row',
    "**kern\t**kern\n4c\t4c\n*^\t*^\n4c\t4c\t4c\t4c\n*-\t*-\t*-\t*-\n",
    'Unsupported spine split')
expect_error('merge_not_on_terminal_children',
    "**kern\t**kern\n4c\t4c\n*\t*^\n4c\t4c\t4c\n*v\t*\t*\n*-\t*-\t*-\n",
    'Unsupported terminal spine merge')
emit({'done': True})
