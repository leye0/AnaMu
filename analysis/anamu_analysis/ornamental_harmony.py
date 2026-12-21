"""Compare local chromatic elaboration and wider harmonic return evidence."""
from .chromatic_relations import diminished_relations
from .reduction_relations import local_reductions, harmonic_return_spans
from .voice_leading import motion


def ornamental_harmony_context(frames):
    """Relate existing diminished, reduction and return evidence by frame identity.

    A repeated common pitch is not a held event. No reduction deletes notes.
    Only exact diminished seventh collections are examined by this adapter.
    """
    local=list(local_reductions(frames))
    by_middle={r['frame_indices'][1]:r for r in local}
    wider=list(harmonic_return_spans(frames,local))
    for i in range(1,len(frames)-1):
        a,b,c=frames[i-1:i+2]
        if a['span'][1]!=b['span'][0] or b['span'][1]!=c['span'][0]:continue
        diminished=diminished_relations(a,b,c)
        if not diminished:continue
        reduction=by_middle.get(i)
        neighbor=[r for r in diminished if r['relation']=='common_tone_diminished_neighbor_candidate']
        collection_neighbor=[r for r in diminished if r['relation']=='diminished_neighbor_collection_candidate']
        arrivals=[r for r in diminished if r.get('arrival_modes')]
        stable=[]
        if a.get('lines') and b.get('lines') and c.get('lines'):
            ids=[f.get('line_note_ids') for f in (a,b,c)]
            for line in sorted(a['lines'].keys() & b['lines'].keys() & c['lines'].keys()):
                if a['lines'][line]!=b['lines'][line] or b['lines'][line]!=c['lines'][line]:continue
                event_ids=[d.get(line) for d in ids] if all(ids) else None
                stable.append({'line':line,'key':b['lines'][line],'note_ids':event_ids,
                               'event_continuity':('one_note_event' if len(set(event_ids))==1 else 'multiple_note_events') if event_ids and all(x is not None for x in event_ids) else 'unknown'})
        enclosing=[{'span_ticks':r['span_ticks'],'target_pc':r['target_pc'],'target_mode':r['target_mode'],
                    'prior_anchor_indices':r['prior_anchor_indices'],'dominant_index':r['dominant_index'],
                    'arrival_index':r['arrival_index'],'dominant_tendency_evidence':r['dominant_tendency_evidence']}
                   for r in wider if r['prior_anchor_indices'][0]<=i-1 and i+1<=r['arrival_index']]
        if neighbor and arrivals: pattern='both_neighbor_and_target'
        elif neighbor: pattern='neighbor_return'
        elif collection_neighbor and arrivals: pattern='both_neighbor_and_target_collection_level'
        elif collection_neighbor: pattern='neighbor_return_collection_level'
        elif arrivals: pattern='different_target'
        else: pattern='unresolved'
        row={'relation':'chromatic_elaboration_function_comparison','span_ticks':[a['span'][0],c['span'][1]],
               'middle_frame_index':i,'frame_evidence':[a,b,c],
               'common_pitch_classes_all_three':sorted(set(k%12 for k in a['keys']) & set(k%12 for k in b['keys']) & set(k%12 for k in c['keys'])),
               'stable_registered_lines':stable,'diminished_readings':diminished,'local_reduction':reduction,
               'neighbor_evidence':neighbor,'immediate_target_evidence':arrivals,'enclosing_returns':enclosing,
               'local_evidence_pattern':pattern,
               'ornamental_function_and_structural_rank':'not_established'}
        if collection_neighbor:
            # Separate from the exact line return: no voice correspondence
            # is asserted at collection level.
            row['neighbor_evidence_collection_level']=collection_neighbor
        if any(f.get('lines') is None for f in (a,b,c)) and not stable:
            row['stable_registered_lines_status']='unavailable_line'
        yield row
