"""Competing collection regions from explicit windows, without tonal-center claims."""
from bisect import bisect_right
from fractions import Fraction
from .pitch_class_relations import SCALE_TEMPLATES, pitch_classes, transform


def collection_windows(spans, notes, duration_available=False):
    """Allocate attacks and clipped written/key-down segments independently.

    Notes use onset_tick, release_tick, midi_key, id; optional attack and grace
    flags distinguish score tie continuations and unmeasured grace notes.
    """
    windows = [dict(span, attacks=[], grace_attacks=[], duration_segments=[] if duration_available else None)
               for span in spans]
    ends = [w['span_ticks'][1] for w in windows]
    for i, w in enumerate(windows):
        lo, hi = w['span_ticks']
        if lo >= hi or (i and lo < ends[i-1]):
            raise ValueError('Collection windows must be ordered, positive and nonoverlapping')
    for n in notes:
        a, b = n['onset_tick'], n.get('release_tick')
        item = {'id': n['id'], 'midi_key': n['midi_key']}
        i = bisect_right(ends, a)
        if i < len(windows) and windows[i]['span_ticks'][0] <= a and n.get('attack', True):
            windows[i]['grace_attacks' if n.get('grace') else 'attacks'].append(item)
        if duration_available and not n.get('grace') and b is not None and b > a:
            while i < len(windows):
                lo, hi = windows[i]['span_ticks']
                if lo >= b:
                    break
                ticks = min(b, hi)-max(a, lo)
                if ticks > 0:
                    windows[i]['duration_segments'].append(dict(item, ticks=ticks))
                i += 1
    return windows


def named_collections():
    templates = dict(SCALE_TEMPLATES, diatonic=(0,2,4,5,7,9,11))
    for family, template in templates.items():
        for collection in sorted({pitch_classes(transform(template, 1, n)) for n in range(12)}):
            yield family, collection


def collection_regions(windows, basis='attacks', max_outside=Fraction(1,8),
                       minimum_windows=2, minimum_cardinality=5):
    """Maximal adjacent qualifying runs per collection; retain overlapping rivals.

    Each nonempty window must meet the declared outside-weight threshold.
    Cardinality is evaluated across the run, not forced in every measure.
    The threshold does not classify any individual note as ornamental.
    """
    threshold = Fraction(max_outside)
    if basis not in {'attacks', 'duration_segments'} or not 0 <= threshold < 1:
        raise ValueError('Invalid basis or outside-weight threshold')
    if minimum_windows < 1 or not 1 <= minimum_cardinality <= 12:
        raise ValueError('Invalid minimum run length or cardinality')
    if any(w[basis] is None for w in windows):
        raise ValueError('Requested duration evidence is unavailable')
    results = []
    for family, collection in named_collections():
        pool = set(collection)
        run = []
        def finish():
            observed = {pc for row in run for pc in row['inside_pitch_classes']}
            if len(run) < minimum_windows or len(observed) < minimum_cardinality:
                return
            total = sum(row['total_weight'] for row in run)
            outside = sum(row['outside_weight'] for row in run)
            results.append({'family': family, 'collection': collection,
                'basis': basis, 'span_ticks': [run[0]['span_ticks'][0], run[-1]['span_ticks'][1]],
                'outside_weight': outside, 'total_weight': total,
                'max_outside_fraction': str(threshold),
                'missing_pitch_classes': sorted(pool-observed),
                'complete_collection_witnessed': observed == pool,
                'windows': list(run)})
        for w in windows:
            evidence = w[basis]
            foreign = [n for n in evidence if n['midi_key']%12 not in pool]
            total = sum(n.get('ticks',1) for n in evidence)
            outside = sum(n.get('ticks',1) for n in foreign)
            if run and run[-1]['span_ticks'][1] != w['span_ticks'][0]:
                finish(); run = []
            if not total or Fraction(outside,total) > threshold:
                finish(); run = []
                continue
            run.append({'span_ticks': w['span_ticks'], 'label': w.get('label'),
                'total_weight': total, 'outside_weight': outside,
                'inside_pitch_classes': sorted({n['midi_key']%12 for n in evidence}&pool),
                'inside_note_ids': [n['id'] for n in evidence if n['midi_key']%12 in pool],
                'outside_evidence': foreign})
        finish()
    return sorted(results, key=lambda r:(r['span_ticks'], r['family'], r['collection']))


def midi_collection_windows(features, duration_available=False):
    """Use the existing explicit measure grid, with all pitched partitions combined."""
    from .formal_observations import formal_observations
    spans = sorted({tuple(s['span_ticks']) for row in formal_observations(features, include_partial=True)
                    for s in row['spans']})
    return collection_windows([{'span_ticks': list(s), 'label': i+1} for i,s in enumerate(spans)],
        (n for n in features['notes'] if n['channel'] != 9), duration_available)
