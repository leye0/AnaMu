"""Inventory of contiguous literal 6/4 figures and their contextual readings."""
from fractions import Fraction
from .six_four_resolution import resolution_trace


def figure_key(frame):
    bass = min(frame['keys'])
    intervals = frozenset((k-bass)%12 for k in frame['keys'])
    if intervals not in ({0,5,8}, {0,5,9}):
        return None
    return bass, tuple(sorted(intervals))


def metric_position(tick, measure_spans, ppq):
    """Use supplied explicit meter-grid spans, not inferred metrical strength."""
    hits = {(a,b,n,d) for a,b,n,d in measure_spans if a<=tick<b}
    if len(hits)!=1 or ppq<=0:
        return None
    a,b,n,d = next(iter(hits))
    return {'grid_span_ticks':[a,b], 'signature':[n,d], 'offset_ticks':tick-a,
            'denominator_beat_position':str(1+Fraction((tick-a)*d,4*ppq)),
            'on_grid_start':tick==a, 'perceived_accent':'not_established'}


def inventory(segment, evaluate, measure_spans=(), ppq=0):
    """Group same literal registered bass and exact classes; keep all events.

    Evaluate every original tranche, without treating repeated notes as held.
    Unclassified figures remain observations, not invented functional readings.
    """
    i=0
    while i<len(segment):
        k=figure_key(segment[i])
        if k is None:
            i+=1
            continue
        j=i+1
        while j<len(segment) and figure_key(segment[j])==k and segment[j-1]['span'][1]==segment[j]['span'][0]:
            j+=1
        a,b=segment[i]['span'][0],segment[j-1]['span'][1]
        candidates=[]
        for n in range(i,j):
            # Preserve the original adjacent-tranche relation contract.
            # Grouping does not imply a sustained note or a new voice path.
            pre=segment[n-1] if n else None
            post=segment[n+1] if n+1<len(segment) else None
            cont=segment[n+2] if n+2<len(segment) else None
            for r in evaluate(pre,segment[n],post,cont):
                candidates.append(dict(r, evaluated_tranche_ticks=segment[n]['span']))
        # The last literal tranche is the origin; its event IDs are not
        # conflated with those of preceding reattacks in the same figure.
        trace = resolution_trace(segment, j-1)
        evidence_end = min(len(segment),j+2)
        if trace:
            evidence_end = max(evidence_end, j-1+len(trace['evidence']))
            if trace['completed']:
                last_span = segment[j-1]['span']
                match = next((c for c in candidates
                              if c['relation']=='cadential_six_four_candidate'
                              and c['evaluated_tranche_ticks']==last_span), None)
                if match is not None:
                    match['resolution_trace_support'] = trace['completed']
                else:
                    candidates.append({'relation':'cadential_six_four_candidate',
                        'basis':'corresponding_source_lines_over_registered_bass',
                        'evaluated_tranche_ticks':last_span,
                        'resolution_trace_support':trace['completed'],
                        'contextual_support':'competing_pedal_return' if any(
                            c['relation']=='pedal_neighbor_six_four_candidate' for c in candidates)
                            else 'compatible_resolution_only',
                        'function':'not_established'})
        evidence=[{'span_ticks':f['span'], 'active_note_ids':f['ids'],
                   'pitches_by_source_line':f['lines'], 'midi_keys':f['keys']}
                  for f in segment[max(0,i-1):evidence_end]]
        states=[{'span_ticks':f['span'], 'active_note_ids':f['ids'],
                 'midi_keys':f['keys'], 'line_note_ids':f.get('line_note_ids')}
                for f in segment[i:j]]
        basses=[line for line,p in (segment[i]['lines'] or {}).items() if p==k[0]]
        yield {'figure_span_ticks':[a,b], 'lowest_active_key':k[0],
               'bass_source_line':basses[0] if len(basses)==1 else None,
               'candidate_root_pc':(k[0]+5)%12,
               'triad_quality':'major' if 9 in k[1] else 'minor',
               'interval_classes_above_bass':list(k[1]),
               'tranche_count':j-i, 'figure_states':states,
               'literal_note_ids_in_all_tranches':sorted(set.intersection(*(set(f['ids']) for f in segment[i:j]))),
               'duration_ticks':b-a,
               'meter_at_figure_start':metric_position(a,measure_spans,ppq),
               'meter_at_last_tranche_start':metric_position(segment[j-1]['span'][0],measure_spans,ppq),
               'status':'candidate_readings' if candidates else 'unclassified_figure',
               'evidence':evidence, 'resolution_trace':trace, 'candidates':candidates}
        i=j
