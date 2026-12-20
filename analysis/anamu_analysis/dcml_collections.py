"""Restricted DCML note/measure TSV adapter for written collection analysis.

No repeat unfolding, tie-chain inference, performed timing or voice reassignment.
"""
import csv
import hashlib
from fractions import Fraction
from math import lcm
from pathlib import Path
from .collection_regions import collection_windows, collection_regions
from .pitch_support import support_observations
from .dcml_continuity import dcml_written_continuity
from .written_layout import dcml_layout


def _read(path, required):
    raw = Path(path).read_bytes()
    reader = csv.DictReader(raw.decode('utf-8-sig').splitlines(), delimiter='\t')
    if not required <= set(reader.fieldnames or []):
        raise ValueError(f'Missing required columns: {sorted(required-set(reader.fieldnames or []))}')
    rows = list(reader)
    if any(None in row or any(row[k] is None for k in required) for row in rows):
        raise ValueError('Malformed TSV row')
    return rows, hashlib.sha256(raw).hexdigest()


def read_dcml_collections(notes_path, measures_path):
    measures, mh = _read(measures_path, {'mc','mn','quarterbeats','act_dur','next'})
    rows, nh = _read(notes_path, {'mc','mn','quarterbeats','mc_onset','staff','voice','duration','gracenote','tied','tpc','midi'})
    spans, by_mc = [], {}
    for i, r in enumerate(measures):
        mc = int(r['mc'])
        a, b = Fraction(r['quarterbeats']), Fraction(r['quarterbeats'])+4*Fraction(r['act_dur'])
        if mc in by_mc or b<=a or (i and a!=spans[-1]['span_ticks'][1]):
            raise ValueError('Noncontiguous or duplicate measures')
        expected_next = int(measures[i+1]['mc']) if i+1<len(measures) else -1
        if r['next'] != str(expected_next):
            raise ValueError('Nonlinear measure navigation is unsupported')
        span = {'label': r['mn'], 'mc': mc, 'span_ticks': [a,b]}
        spans.append(span); by_mc[mc] = span
    if not spans:
        raise ValueError('No measures')
    notes = []
    for i,r in enumerate(rows,2):
        span = by_mc[int(r['mc'])]
        lo,hi = span['span_ticks']
        a = Fraction(r['quarterbeats']); b = a+4*Fraction(r['duration'])
        key = int(r['midi']); grace = r['gracenote']; tie = r['tied']
        if (r['mn']!=span['label'] or a!=lo+4*Fraction(r['mc_onset']) or not lo<=a<hi
                or b<a or b>hi or not 0<=key<=127 or tie not in {'','1','0','-1'}):
            raise ValueError(f'Unsupported note row {i}')
        notes.append({'id': f'row:{i}', 'mc': span['mc'], 'staff': int(r['staff']),
            'voice': int(r['voice']), 'tpc': int(r['tpc']), 'midi_key': key,
            'onset_tick': a, 'release_tick': b, 'grace': grace, 'tie': tie,
            'attack': tie not in {'0','-1'}})
    ppq = lcm(*(x.denominator for s in spans for x in s['span_ticks']),
              *(n[k].denominator for n in notes for k in ('onset_tick','release_tick')))
    for span in spans:
        span['span_ticks'] = [int(x*ppq) for x in span['span_ticks']]
    for n in notes:
        for k in ('onset_tick','release_tick'):
            n[k] = int(n[k]*ppq)
    return {'notes_sha256': nh, 'measures_sha256': mh, 'ticks_per_quarter': ppq,
            'spans': spans, 'notes': notes}


def analyze_dcml_collections(notes_path, measures_path, max_outside=Fraction(1,8), support_ranges=()):
    data = read_dcml_collections(notes_path, measures_path)
    windows = collection_windows(data['spans'], data['notes'], duration_available=True)
    threshold = Fraction(max_outside)
    regions = {basis: {str(t): collection_regions(windows,basis,t)
            for t in sorted({Fraction(0),threshold})} for basis in ('attacks','duration_segments')}
    all_regions = [r for cases in regions.values() for rows in cases.values() for r in rows]
    support = list(support_observations(data['notes'],windows,all_regions,
        lambda n: f"staff:{n['staff']}",True,support_ranges))
    continuity = dcml_written_continuity(data)
    return {'source': 'DCML note and measure TSV; written segments, not acoustic duration',
        'ticks_per_quarter': data['ticks_per_quarter'],
        'notes_sha256': data['notes_sha256'], 'measures_sha256': data['measures_sha256'],
        'max_outside_fraction': str(threshold), 'note_rows': len(data['notes']),
        'ordinary_attacks': sum(n['attack'] and not n['grace'] for n in data['notes']),
        'grace_rows': sum(bool(n['grace']) for n in data['notes']),
        'source_note_rows': data['notes'], 'windows': windows, 'regions': regions,
        'pitch_support': support, 'written_continuity': continuity, 'written_layout': dcml_layout(data, continuity)}
