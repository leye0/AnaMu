"""Consonance under declared interval conventions, not a universal judgement."""
from collections import Counter
from itertools import combinations
from .contrapuntal_relations import BASS_CONSONANT
from .pitch_class_relations import interval_vector


def interval_relation(a,b,*,written_interval=None):
    """Keep chromatic classes separate from actual written interval quality."""
    delta=abs(a['midi_key']-b['midi_key'])
    pc=delta%12
    conventional=('perfect' if pc in (0,7) else 'imperfect' if pc in BASS_CONSONANT
                  else 'fourth' if pc==5 else 'dissonant')
    written=written_interval(a,b) if written_interval and all(
        n.get('diatonic_index') is not None for n in (a,b)) else None
    if written is None:
        category=conventional
    elif written['family']=='unclassified':
        category='unknown'
    elif written['family']=='fourth_contextual':
        category='fourth'
    elif written['family']=='consonant':
        category='perfect' if written['quality']=='perfect' else 'imperfect'
    else:
        category='dissonant'
    return {'registered_semitones':delta,'chromatic_class':pc,'interval_class':min(pc,12-pc),
            'chromatic_category':conventional,'written_interval':written,
            'category':category,'basis':'written' if written is not None else 'chromatic'}


def evaluate_pair(a,b,basses,*,bass_key,written_interval=None,profile='bass_relative'):
    """Compare an explicit pair against the real registered bass candidates.

    A fourth above a lower bass can be compatible when both bass intervals
    are independently consonant. Otherwise it remains context-dependent.
    """
    if profile not in ('bass_relative','strict_pair','descriptive'):
        raise ValueError('Unknown declared interval convention')
    geometry=interval_relation(a,b,written_interval=written_interval)
    category=geometry['category'];lower=min(a['midi_key'],b['midi_key'])
    bass_evidence=[]
    if category=='fourth' and lower>bass_key:
        for bass in basses:
            relations=[interval_relation(bass,n,written_interval=written_interval) for n in (a,b)]
            bass_evidence.append({'bass_note_id':bass['id'],'intervals':relations,
                                  'both_consonant':all(r['category'] in ('perfect','imperfect') for r in relations)})
    if profile=='descriptive':
        status='not_evaluated'
    elif category=='unknown':
        status='undetermined'
    elif category in ('perfect','imperfect'):
        status='consonant'
    elif category=='dissonant':
        status='dissonant'
    elif profile=='strict_pair' or lower==bass_key:
        status='dissonant'
    elif bass_evidence and all(r['both_consonant'] for r in bass_evidence):
        status='upper_fourth_supported'
    else:
        status='upper_fourth_unresolved'
    return {'profile':profile,'status':status,'geometry':geometry,
            'lower_is_bass':lower==bass_key,'lower_above_bass':lower>bass_key,
            'lower_bass_evidence':bass_evidence}


def consonance_context(frames,notes,*,written_interval=None,max_pair_states=100000):
    """Evaluate the same actual verticals under three explicit profiles.

    Pair identity is a source-event relation, not proof of perceived voices.
    Chord barriers without individual pitches and spelling remain incomplete.
    """
    profiles=('bass_relative','strict_pair','descriptive')
    rows=[];encounters={};complete=[];counts=Counter();ticks=Counter()
    total=0
    for fi,f in enumerate(frames):
        active=[notes[uid] for uid in f['ids'] if uid in notes]
        if not f['keys']:
            continue
        bass=min(f['keys'])
        explicit=[n for n in active if n.get('kind','note')=='note' and n.get('midi_key') is not None]
        if len(explicit)<2:
            continue
        needed=len(explicit)*(len(explicit)-1)//2
        if total+needed>max_pair_states:
            return {'status':'blocked_pair_state_budget','processed_frames':len(rows),
                    'processed_pair_states':total,'max_pair_states':max_pair_states,
                    'style':'not_established'}
        total+=needed
        basses=[n for n in explicit if n['midi_key']==bass]
        unavailable=len(active)!=len(explicit) or len(active)!=len(f['ids'])
        # A written spelling cannot be certified when an unexpanded chord may
        # contain another enharmonic spelling of the same registered bass.
        if written_interval and unavailable:
            basses=[]
        pairs=[];span=f['span'];duration=span[1]-span[0]
        for a,b in combinations(sorted(explicit,key=lambda n:n['id']),2):
            readings={p:evaluate_pair(a,b,basses,bass_key=bass,written_interval=written_interval,profile=p)
                      for p in profiles}
            g=readings['bass_relative']['geometry']
            states={p:r['status'] for p,r in readings.items()}
            row={'note_ids':[a['id'],b['id']],'pitches':[a['midi_key'],b['midi_key']],
                 'geometry':g,'statuses':states,'lower_is_bass':readings['bass_relative']['lower_is_bass'],
                 'lower_bass_evidence':readings['bass_relative']['lower_bass_evidence']}
            pairs.append(row)
            for p,status in states.items():
                counts[p,status]+=1;ticks[p,status]+=duration
            if g['category']=='fourth':
                key=tuple(row['note_ids'])
                last=encounters.get(key)
                phase={'frame_index':fi,'span_ticks':span,'bass_key':bass,'status':states['bass_relative'],
                       'lower_is_bass':row['lower_is_bass'],'bass_note_ids':[n['id'] for n in basses]}
                if last and last['span_ticks'][1]==span[0]:
                    last['span_ticks'][1]=span[1];last['phases'].append(phase)
                else:
                    if last:
                        complete.append(last)
                    encounters[key]={'note_ids':list(key),'pitches':row['pitches'],'span_ticks':list(span),'phases':[phase]}
        summaries={}
        for p in profiles:
            ss=Counter(row['statuses'][p] for row in pairs)
            if p=='descriptive':
                outcome='not_evaluated'
            elif ss['dissonant']:
                outcome='dissonant_pairs_present'
            elif unavailable or ss['undetermined'] or ss['upper_fourth_unresolved']:
                outcome='undetermined'
            else:
                outcome='all_pairs_compatible'
            summaries[p]={'pair_status_counts':dict(ss),'texture_status':outcome}
        rows.append({'frame_index':fi,'span_ticks':span,'keys':f['keys'],'bass_key':bass,
                     'unexpanded_or_missing_events':unavailable,'source_event_ids':f['ids'],
                     'pairs':pairs,'profiles':summaries,
                     'interval_class_vector':interval_vector(f['keys'])})
    complete.extend(encounters.values())
    for e in complete:
        e['bass_context_changes']=len({p['lower_is_bass'] for p in e['phases']})>1
        e['profile_status_changes']=len({p['status'] for p in e['phases']})>1
        e['ticks_by_status']=dict(Counter({status:sum(p['span_ticks'][1]-p['span_ticks'][0] for p in e['phases'] if p['status']==status)
                                          for status in {p['status'] for p in e['phases']}}))
    def by_profile(values):
        return {p:{s:v for (k,s),v in values.items() if k==p} for p in profiles}
    return {'status':'observed','frame_count':len(rows),'pair_state_count':total,
            'pair_counts':by_profile(counts),'pair_ticks':by_profile(ticks),
            'frames':rows,'fourth_encounters':complete,
            'profile_definitions':{'bass_relative':'perfect/imperfect consonances; fourth against bass dissonant; upper fourth conditional on both bass intervals',
                                   'strict_pair':'fourth treated as dissonant even in upper pairs, as a declared two-part constraint',
                                   'descriptive':'interval classes and vectors only; no consonance judgement'},
            'style':'not_established'}
