"""Contrapuntal evidence across notation and MIDI without inferring voice identity."""
from collections import defaultdict, Counter
from fractions import Fraction
from itertools import combinations
from bisect import bisect_right
from .vertical_consonance import consonance_context, evaluate_pair
from .score_tonal_context import written_frames


def _score_notes(score):
    # Tie chains are events for continuity; segments preserve exact spelling.
    # Inconsistent pitch within a chain is a reader error, never reinterpreted.
    chains={}
    for n in score['notes']:
        if n['kind']!='pitched':continue
        uid=n['tie_chain_id'];pitch=n['concert_pitch']
        if uid not in chains:
            chains[uid]={'id':uid,'kind':'note','line':n['line'],'midi_key':pitch['key'],
                'diatonic_index':pitch['diatonic'],'onset_tick':n['onset_tick'],'release_tick':n['release_tick'],
                'segment_ids':[n['id']],'written_pitch':n['written_pitch'],'concert_pitch':pitch}
        else:
            a=chains[uid]
            if (a['midi_key'],a['diatonic_index'],a['line'])!=(pitch['key'],pitch['diatonic'],n['line']):
                return None
            a['release_tick']=max(a['release_tick'],n['release_tick']);a['segment_ids'].append(n['id'])
    return chains


def _frames(notes):
    lines=defaultdict(list)
    for n in notes.values():lines[n['line']].append(n)
    return written_frames(lines)


def notation_counterpoint_context(score,midi=None,alignment=None,max_phases=100000):
    """Written and chromatic interval readings on the same nominal pitches.

    Only exact singleton attack-coordinate groups may be linked to MIDI.
    No claim of score-to-performance voice assignment, even if all match.
    """
    from .score_counterpoint import written_interval
    ns=_score_notes(score)
    if ns is None:return {'status':'blocked','reason':'inconsistent_tie_pitch'}
    sf=_frames(ns)
    written=consonance_context(sf,ns,written_interval=written_interval,max_pair_states=max_phases)
    if written['status']!='observed':return {'status':'blocked','reason':'pair_budget'}
    differences=[]
    for f in written['frames']:
        for p in f['pairs']:
            g=p['geometry']
            if g['basis']=='written' and g['category']!=g['chromatic_category']:
                differences.append({'span_ticks':f['span_ticks'],'note_ids':p['note_ids'],
                    'line_addresses':[ns[u]['line'] for u in p['note_ids']],
                    'written_pitches':[ns[u]['written_pitch'] for u in p['note_ids']],
                    'concert_pitches':[ns[u]['concert_pitch'] for u in p['note_ids']],
                    'geometry':g,'written_status':p['statuses']['bass_relative']})
    result={'status':'observed','written_event_count':len(ns),'written_pair_states':written['pair_state_count'],
            'written_context':written,'written_chromatic_disagreements':differences,
            'chain_segment_ids':{u:n['segment_ids'] for u,n in ns.items()},
            'midi_correspondence':None,'limits':['source addresses and simultaneous events, not inferred voices',
                'concert spelling versus chromatic key class; written transposition retained',
                'no acoustic duration or historical style verdict']}
    if midi is None or alignment is None:return result
    from .percussion_relations import gate_evidence_available
    if not gate_evidence_available(midi):
        result['midi_correspondence']={'status':'unavailable','reason':'unreliable_midi_key_intervals'}
        return result
    mp={}
    for n in midi['notes']:
        if n['channel']==9 or n['release_tick'] is None or n['release_tick']<=n['onset_tick']:continue
        mp[n['id']]=dict(n,kind='note',line=f"track:{n['track']}:channel:{n['channel']}")
    mapping={}
    for g in alignment['attack_groups']:
        if g['kind']=='pitched' and g['coordinate_status']=='singleton_pair':
            a,b=g['score_attack_ids'][0],g['midi_attack_ids'][0]
            if a in ns and b in mp:mapping[a]=b
    mf=_frames(mp);spq=score['ticks_per_quarter'];mpq=midi['ticks_per_quarter']
    dates=[Fraction(f['span'][1],mpq) for f in mf];rows=[];counts=Counter();ticks=Counter()
    for f in written['frames']:
        lo,hi=(Fraction(t,spq) for t in f['span_ticks'])
        candidates=[p for p in f['pairs'] if all(u in mapping for u in p['note_ids'])]
        counts['unresolved_score_pair_states']+=len(f['pairs'])-len(candidates)
        if not candidates:continue
        for p in candidates:
            a,b=(mapping[u] for u in p['note_ids']);ids=set((a,b))
            coactive=Fraction(0);phase=[]
            for k in range(bisect_right(dates,lo),len(mf)):
                z=mf[k];x,y=(Fraction(t,mpq) for t in z['span'])
                if x>=hi:break
                start,end=max(lo,x),min(hi,y)
                if start>=end or not ids<=set(z['ids']):continue
                coactive+=end-start
                bass=min(z['keys']);bassnotes=[mp[u] for u in z['ids'] if mp[u]['midi_key']==bass]
                read=evaluate_pair(mp[a],mp[b],bassnotes,bass_key=bass)
                status=p['statuses']['bass_relative']
                changed=status!=read['status']
                phase.append({'quarter_span':[str(start),str(end)],'midi_frame_index':k,
                    'midi_other_note_ids':[u for u in z['ids'] if u not in ids],
                    'midi_bass_key':bass,'chromatic_status':read['status'],'status_difference':changed})
                counts['coactive_phases']+=1;ticks['coactive']+=end-start
                if changed:counts['different_status_phases']+=1;ticks['different_status']+=end-start
                if counts['coactive_phases']>max_phases:
                    result['midi_correspondence']={'status':'blocked','reason':'phase_budget'};return result
            counts['mapped_score_pair_states']+=1
            ticks['uncovered_score_pair']+=hi-lo-coactive
            if coactive<hi-lo:counts['partially_or_fully_uncovered_states']+=1
            rows.append({'score_span_ticks':f['span_ticks'],'score_note_ids':p['note_ids'],'midi_note_ids':[a,b],
                'score_line_addresses':[ns[u]['line'] for u in p['note_ids']],
                'midi_layer_addresses':[mp[a]['line'],mp[b]['line']],
                'score_written_geometry':p['geometry'],'score_written_status':p['statuses']['bass_relative'],
                'common_coactive_quarters':str(coactive),'uncovered_score_quarters':str(hi-lo-coactive),
                'phases':phase})
    result['midi_correspondence']={'status':'observed','singleton_attack_links':mapping,'counts':dict(counts),
        'quarter_totals':{k:str(v) for k,v in ticks.items()},'pair_comparisons':rows,
        'limits':['exact unshifted singleton attack coordinates only; ambiguous groups excluded',
            'duration comparison uses actual key intervals, not sustain or audio',
            'line/layer addresses are evidence, not selected voice correspondence']}
    return result
