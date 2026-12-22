"""Contour families: recurrent melodic shapes verified at their endpoints.

Windows are grouped by signed contour shape and reduced gap proportions
only (no exact interval magnitudes). A group is emitted only when at least
two disjoint occurrences also agree on the signed endpoint interval, so
the contour acts as candidate generation and exact endpoint relations as
verification (MUTH-304: compare relations, not contour alone).
"""
from collections import defaultdict
from math import gcd

from .motif_discovery import _independent


def _pitch(n, axis):
    return n['midi_key'] % 12 if axis == 'pitch_class' else n[axis]


def discover_contour_families(runs, axis='midi_key', minimum=6, maximum=12,
                              max_windows=60000, max_groups=5000):
    """Group windows by (length, contour shape, gap proportions), anchor-verified.

    On a budget failure the groups already retained are returned with
    status 'blocked' (partial, never complete).
    """
    if axis not in ('midi_key', 'diatonic_index', 'pitch_class') or not 3 <= minimum <= maximum \
            or min(max_windows, max_groups) <= 0:
        raise ValueError('invalid contour scope')
    runs = sorted([(line, list(ns)) for line, ns in runs if ns],
                  key=lambda r: (r[0], r[1][0]['onset_tick'], r[1][0]['id']))
    scope = dict(axis=axis, minimum=minimum, maximum=maximum,
                 max_windows=max_windows, max_groups=max_groups,
                 run_count=len(runs), attack_count=sum(len(ns) for _, ns in runs))
    groups = []

    def blocked(reason, **counts):
        return dict(scope, status='blocked', reason=reason, groups=groups, **counts)

    ids = [n['id'] for _, ns in runs for n in ns]
    if len(ids) != len(set(ids)):
        return blocked('reused_note_identifiers')
    if any(n.get('midi_key') is None or (axis == 'diatonic_index' and n.get(axis) is None)
           for _, ns in runs for n in ns):
        return blocked('missing_coordinate')
    if any(n['release_tick'] <= n['onset_tick'] for _, ns in runs for n in ns) \
            or any(a['release_tick'] > b['onset_tick'] for _, ns in runs for a, b in zip(ns, ns[1:])):
        return blocked('invalid_monophonic_intervals')
    parrays = [([_pitch(n, axis) for n in ns], [n['onset_tick'] for n in ns]) for _, ns in runs]
    pdiffs = [([y - x for x, y in zip(ks, ks[1:])], [y - x for x, y in zip(os_, os_[1:])])
              for ks, os_ in parrays]
    total_windows = sum(max(0, len(ns) - length + 1)
                          for _, ns in runs for length in range(minimum, min(maximum, len(ns)) + 1))
    truncated = total_windows > max_windows
    index = defaultdict(list)
    eligible = 0
    count = 0

    def _add(ri, start, length):
        nonlocal eligible
        _idiff, _odiff = pdiffs[ri]
        intervals = tuple(_idiff[start:start + length - 1])
        shape = tuple((v > 0) - (v < 0) for v in intervals)
        if sum(1 for v in shape if v) < 3:
            return
        gaps = tuple(_odiff[start:start + length - 1])
        if min(gaps) <= 0:
            return
        divisor = gcd(*gaps)
        gaps = tuple(g // divisor for g in gaps)
        eligible += 1
        index[length, shape, gaps].append((ri, start))

    if truncated:
        for length in range(maximum, minimum - 1, -1):
            if count >= max_windows:
                break
            for ri, (_line, ns) in enumerate(runs):
                if count >= max_windows:
                    break
                for start in range(len(ns) - length + 1):
                    if count >= max_windows:
                        break
                    count += 1
                    _add(ri, start, length)
    else:
        for ri, (_line, ns) in enumerate(runs):
            for length in range(minimum, min(maximum, len(ns)) + 1):
                for start in range(len(ns) - length + 1):
                    count += 1
                    _add(ri, start, length)
    group_budget_hit = False
    for (length, shape, gaps), sites in sorted(index.items(), key=lambda kv: (-kv[0][0], kv[0][1], kv[0][2])):
        independent = _independent(sites, length)
        if len(independent) < 2:
            continue
        occ = []
        for ri, start in independent:
            line, ns = runs[ri]
            window = ns[start:start + length]
            occ.append(dict(line=line, start_attack=start,
                            span_ticks=[window[0]['onset_tick'], window[-1]['release_tick']],
                            note_ids=[n['id'] for n in window],
                            pitches=[_pitch(n, axis) for n in window]))
        if len(set(occ[0]['pitches'])) < 3:
            continue
        endpoint0 = occ[0]['pitches'][-1] - occ[0]['pitches'][0]
        verified = sum(1 for o in occ[1:] if o['pitches'][-1] - o['pitches'][0] == endpoint0)
        if verified < 1:
            continue
        groups.append(dict(attack_count=length, shape=list(shape), gap_proportions=list(gaps),
                           occurrences=occ[:12], anchor_verified_pairs=verified,
                           independent_occurrence_count=len(occ)))
        if len(groups) >= max_groups:
            group_budget_hit = True
            break
    if truncated:
        return blocked('window_budget', window_count=total_windows, eligible_windows=eligible)
    if group_budget_hit:
        return blocked('group_budget', window_count=total_windows, eligible_windows=eligible)
    return dict(scope, status='observed', window_count=total_windows,
                eligible_windows=eligible, groups=groups,
                limits=['signed contour shape and reduced gap proportions only; exact interval magnitudes are not required for grouping',
                        'a group is emitted only when at least one other disjoint occurrence agrees on the signed endpoint interval',
                        'contour recurrence is not thematic identity, phrase function or perceptual equivalence'])


def summarize_contour_families(report):
    groups = report.get('groups') or []
    return dict({k: v for k, v in report.items() if k != 'groups'},
                group_count=len(groups) if isinstance(report.get('groups'), list) else None,
                occurrence_count=sum(len(g['occurrences']) for g in groups))


def _seed_index(runs, axis):
    """Exact 5-attack interval seeds: canonical intervals + reduced gap proportions."""
    index = defaultdict(list)
    arrays = []
    for ri, (_line, ns) in enumerate(runs):
        ks = [_pitch(n, axis) for n in ns]
        os_ = [n['onset_tick'] for n in ns]
        arrays.append((ks, os_))
        diffs = [y - x for x, y in zip(ks, ks[1:])]
        gaps = [y - x for x, y in zip(os_, os_[1:])]
        for s in range(len(ns) - 4):
            intervals = tuple(diffs[s:s + 4])
            if not any(intervals):
                continue
            g = gaps[s:s + 4]
            if min(g) <= 0:
                continue
            mirror = tuple(-v for v in intervals)
            canonical, orientation = (intervals, 1) if intervals <= mirror else (mirror, -1)
            divisor = gcd(*g)
            index[canonical, tuple(v // divisor for v in g)].append((ri, s, orientation))
    return index, arrays


def contour_variant_relations(runs, axis='midi_key', max_checks=6000, max_relations=300):
    """Seed-anchored subsequence variant pairs with bounded insertions.

    Candidate pairs share an exact 5-attack interval seed (canonical
    intervals and gap proportions). Extension is greedy in both directions
    from the seed, allowing at most 3 inserted attacks in total; every
    retained anchor must match pitch under the seed affine map and lie
    exactly on the seed-scaled date grid. Pairs with zero insertions are
    excluded (exact families already cover them). On budget failure the
    relations already retained are returned with status 'blocked'.
    """
    if axis not in ('midi_key', 'diatonic_index', 'pitch_class') or min(max_checks, max_relations) <= 0:
        raise ValueError('invalid contour variant scope')
    runs = sorted([(line, list(ns)) for line, ns in runs if ns],
                  key=lambda r: (r[0], r[1][0]['onset_tick'], r[1][0]['id']))
    scope = dict(axis=axis, seed_attacks=5, max_insertions=3, min_anchors=7,
                 max_checks=max_checks, max_relations=max_relations,
                 run_count=len(runs), attack_count=sum(len(ns) for _, ns in runs))
    relations = []
    checks = 0

    def blocked(reason):
        return dict(scope, status='blocked', reason=reason, checks=checks, relations=relations)

    ids = [n['id'] for _, ns in runs for n in ns]
    if len(ids) != len(set(ids)):
        return blocked('reused_note_identifiers')
    if any(n.get('midi_key') is None or (axis == 'diatonic_index' and n.get(axis) is None)
           for _, ns in runs for n in ns):
        return blocked('missing_coordinate')
    if any(n['release_tick'] <= n['onset_tick'] for _, ns in runs for n in ns) \
            or any(a['release_tick'] > b['onset_tick'] for _, ns in runs for a, b in zip(ns, ns[1:])):
        return blocked('invalid_monophonic_intervals')
    index, arrays = _seed_index(runs, axis)
    seen = set()
    for sites in index.values():
        for x in range(len(sites)):
            for y in range(x + 1, len(sites)):
                ra, sa, oa_ = sites[x]
                rb, sb, ob_ = sites[y]
                if ra == rb and abs(sa - sb) < 5:
                    continue
                checks += 1
                if checks > max_checks:
                    return blocked('check_budget')
                sign = oa_ * ob_
                ka, oa = arrays[ra]
                kb, ob = arrays[rb]
                offset = kb[sb] - sign * ka[sa]
                da_span = oa[sa + 4] - oa[sa]
                db_span = ob[sb + 4] - ob[sb]
                if da_span <= 0 or db_span <= 0:
                    continue

                def ok(i, j, sign=sign, offset=offset, ka=ka, kb=kb, oa=oa, ob=ob,
                       sa=sa, sb=sb, da=da_span, db=db_span):
                    return (kb[j] == sign * ka[i] + offset
                            and (ob[j] - ob[sb]) * da == (oa[i] - oa[sa]) * db)

                pairs = [(sa + t, sb + t) for t in range(5)]
                insertions = 0
                i, j = sa - 1, sb - 1
                while i >= 0 and j >= 0 and insertions <= 3:
                    if ok(i, j):
                        pairs.append((i, j)); i -= 1; j -= 1
                    elif i >= 1 and ok(i - 1, j):
                        insertions += 1; i -= 1
                    elif j >= 1 and ok(i, j - 1):
                        insertions += 1; j -= 1
                    else:
                        break
                i, j = sa + 5, sb + 5
                while i < len(ka) and j < len(kb) and insertions <= 3:
                    if ok(i, j):
                        pairs.append((i, j)); i += 1; j += 1
                    elif i + 1 < len(ka) and ok(i + 1, j):
                        insertions += 1; i += 1
                    elif j + 1 < len(kb) and ok(i, j + 1):
                        insertions += 1; j += 1
                    else:
                        break
                if insertions == 0 or len(pairs) < 7:
                    continue
                pairs.sort()
                dedup = (ra, pairs[0][0], rb, pairs[0][1], len(pairs))
                if dedup in seen:
                    continue
                seen.add(dedup)
                a_notes, b_notes = runs[ra][1], runs[rb][1]
                g = gcd(db_span, da_span)
                relations.append(dict(
                    source_line=runs[ra][0], response_line=runs[rb][0],
                    insertions=insertions, anchor_count=len(pairs),
                    pitch_sign=sign, pitch_offset=offset,
                    time_scale=[db_span // g, da_span // g],
                    source_span_ticks=[a_notes[pairs[0][0]]['onset_tick'], a_notes[pairs[-1][0]]['release_tick']],
                    response_span_ticks=[b_notes[pairs[0][1]]['onset_tick'], b_notes[pairs[-1][1]]['release_tick']],
                    anchor_note_ids=[[a_notes[i]['id'], b_notes[j]['id']] for i, j in pairs]))
                if len(relations) >= max_relations:
                    return blocked('relation_budget')
    return dict(scope, status='observed', checks=checks, relations=relations,
                limits=['exact 5-attack interval seed required; at most 3 inserted attacks in total',
                        'every retained anchor matches pitch under the seed affine map and lies exactly on the seed-scaled date grid',
                        'zero-insertion pairs are excluded (exact families cover them); no thematic identity inferred'])


def summarize_contour_variants(report):
    return dict({k: v for k, v in report.items() if k != 'relations'},
                relation_count=len(report['relations']) if isinstance(report.get('relations'), list) else None,
                insertion_relation_count=sum(1 for r in (report.get('relations') or []) if r.get('insertions', 0) >= 1))
