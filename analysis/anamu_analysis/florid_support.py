"""Shared pair evidence and phrase constraints for mixed contrapuntal rhythms."""
from bisect import bisect_right
from .contrapuntal_relations import BASS_CONSONANT, stepwise_ornament_role
from .pair_motion import (pair_motion_geometry, written_perfect_evidence,
                          assess_motion_constraints, unison_path_relations)
from .motion_context import TRANSITION_RULES, PATH_RULES, assess_contextual_transition, assess_unison_path
from .species_convention import evaluate_species_convention


def partial_encounters(anchor, mobiles, dates, basis):
    """Intersect actual sounding spans; retain gaps without filling them."""
    start, end = anchor['onset_tick'], anchor['release_tick']
    i = max(0, bisect_right(dates, start)-1)
    slots, gaps, cursor = [], [], start
    for n in mobiles[i:]:
        lo, hi = max(start, n['onset_tick']), min(end, n['release_tick'])
        if n['onset_tick'] >= end:
            break
        if hi <= lo:
            continue
        if cursor < lo:
            gaps.append([cursor, lo])
        gap = n['midi_key']-anchor['midi_key']
        written = None
        consonant = abs(gap)%12 in BASS_CONSONANT
        if basis=='written':
            if any(v.get('diatonic_index') is None for v in (anchor,n)):
                consonant = None
            else:
                from .score_counterpoint import written_interval
                written = written_interval(anchor,n)
                consonant = None if written['family']=='unclassified' else written['family']=='consonant'
        slots.append({'note_id':n['id'],'note_span_ticks':[n['onset_tick'],n['release_tick']],
                      'entry_tick':lo,'attack_in_anchor':lo==n['onset_tick'],
                      'signed_interval_semitones':gap,'consonant':consonant,'written_interval':written})
        cursor = hi
    if cursor < end:
        gaps.append([cursor,end])
    return slots,gaps


def stable_pair_ornament(triple, notes, basis):
    """Use the same stepwise geometry in either register, on a stable partner.

    Require three distinct mobile attacks, consonant/dissonant/consonant
    evidence in the caller's interval basis, and contiguous sounding spans.
    Register is observed, not a condition of the melodic relation.
    """
    a,b,c = triple
    if len({e['note_id'] for e in triple})!=3 or not b['attack_in_anchor'] or not c['attack_in_anchor']:
        return None
    if [e['consonant'] for e in triple]!=[True,False,True] or a['span_ticks'][1]!=b['span_ticks'][0] or b['span_ticks'][1]!=c['span_ticks'][0]:
        return None
    anchor_notes = [notes[e['anchor_note_id']] for e in triple]
    if len({n['midi_key'] for n in anchor_notes})!=1:
        return None
    ns = [notes[e['note_id']] for e in triple]
    moves = [y['midi_key']-x['midi_key'] for x,y in zip(ns,ns[1:])]
    returns = ns[0]['midi_key']==ns[-1]['midi_key']
    if basis=='written':
        if any(n.get('diatonic_index') is None for n in (*ns,*anchor_notes)):
            return None
        if len({n['diatonic_index'] for n in anchor_notes})!=1 or any(abs(y['diatonic_index']-x['diatonic_index'])!=1 for x,y in zip(ns,ns[1:])):
            return None
        returns = returns and ns[0]['diatonic_index']==ns[-1]['diatonic_index']
    role = stepwise_ornament_role(*moves, returns)
    if role is None:
        return None
    return {'role':role,'source':'stepwise_ornament_role', 'evidence':{
        'note_ids':[n['id'] for n in ns], 'anchor_note_ids':[n['id'] for n in anchor_notes],
        'moves_semitones':moves,'signed_intervals':[e['signed_interval_semitones'] for e in triple],
        'mobile_registers':['upper' if e['signed_interval_semitones']>0 else 'lower' if e['signed_interval_semitones']<0 else 'unison' for e in triple]}}


def phrase_constraints(lines, cantus_line, mobile_line, rows, notes, basis, *,
                       motion_constraints=(), structural_motion_constraints=(),
                       max_ambitus=None, max_leap=None, recover_leaps_at=None,
                       require_terminal_perfect=False):
    """Apply existing C02/C04 constraints at distinct evidence scales."""
    local_rules=set(motion_constraints); structural_rules=set(structural_motion_constraints)
    if structural_rules & PATH_RULES:
        raise ValueError('Unison paths require actual contiguous sounding states')
    shared={'avoid_exact_fifths','avoid_exact_octaves','avoid_compound_repeated_perfects',
            'avoid_strict_crossings','avoid_overlap','avoid_register_contact'}
    if (local_rules|structural_rules)-(shared|TRANSITION_RULES|PATH_RULES):
        raise ValueError('Unknown motion constraint')
    def state(e):
        ids=[e['anchor_note_id'],e['note_id']]
        return dict(note_ids=ids,pitches=[notes[i]['midi_key'] for i in ids],span_ticks=e['span_ticks'],written_interval=e['written_interval'])
    def transition(a,b,rules):
        g=pair_motion_geometry(a['pitches'],b['pitches'])
        if basis=='written' and a['written_interval'] is not None and b['written_interval'] is not None:
            g.update(written_perfect_evidence(g,a['written_interval'],b['written_interval'],
                *[[notes[i]['diatonic_index'] for i in x['note_ids']] for x in (a,b)]))
        result=assess_motion_constraints(g,rules&shared,written=basis=='written')
        contextual=assess_contextual_transition(g,rules&TRANSITION_RULES,written=basis=='written')
        for key in ('violated','satisfied_locally','undetermined'):
            result[key]=sorted(set(result[key]+contextual[key]))
        result['declared_constraints']=sorted(rules)
        return dict(tick=b['span_ticks'][0],before_note_ids=a['note_ids'],after_note_ids=b['note_ids'],geometry=g,assessment=result)
    events=[state(e) for row in rows for e in row['events']]
    runs=[]
    for e in events:
        if not runs or runs[-1][-1]['span_ticks'][1]!=e['span_ticks'][0]:
            runs.append([])
        runs[-1].append(e)
    actual=[transition(a,b,local_rules-PATH_RULES) for run in runs for a,b in zip(run,run[1:])] if local_rules-PATH_RULES else []
    paths=[dict(p,assessment=assess_unison_path(p,local_rules&PATH_RULES)) for run in runs for p in unison_path_relations(run)] if local_rules&PATH_RULES else []
    projection=[]; skipped=[]
    if structural_rules:
        for a,b in zip(rows,rows[1:]):
            if (a['span_ticks'][1]==b['span_ticks'][0] and not a.get('coverage_gaps') and not b.get('coverage_gaps')
                    and a['events'] and b['events'] and a['events'][0]['entry_tick']==a['span_ticks'][0]
                    and b['events'][0]['entry_tick']==b['span_ticks'][0]
                    and a['events'][0]['attack_in_anchor'] and b['events'][0]['attack_in_anchor']):
                projection.append(transition(state(a['events'][0]),state(b['events'][0]),structural_rules))
            else:
                skipped.append([a['anchor_note_id'],b['anchor_note_id']])
    melodic=[]
    if any(v is not None for v in (max_ambitus,max_leap,recover_leaps_at)):
        # C04 evaluates the real attack sequence, independently of the 1:1 grid.
        r=evaluate_species_convention(lines,cantus_line,mobile_line,basis=basis,max_ambitus=max_ambitus,
                                      max_leap=max_leap,recover_leaps_at=recover_leaps_at)
        melodic=[c for c in r['checks'] if c['rule'].startswith('counterpoint_')]
    terminal=None
    if require_terminal_perfect:
        a,b=lines[cantus_line][-1],lines[mobile_line][-1]
        value=None
        if events and events[-1]['note_ids']==[a['id'],b['id']]:
            value=abs(b['midi_key']-a['midi_key'])%12==0 and a['release_tick']==b['release_tick']
            if basis=='written' and value:
                w=events[-1]['written_interval']; value=None if w is None or w['generic_number'] is None else w['quality']=='perfect' and w['generic_number']%7==1
        terminal={'note_ids':[a['id'],b['id']],'allowed':value}
    assessments=[r['assessment'] for r in (*actual,*projection,*paths)]
    violated=any(r['violated'] for r in assessments) or any(c['status']=='violated' for c in melodic) or bool(terminal and terminal['allowed'] is False)
    unknown=any(r['undetermined'] for r in assessments) or any(c['status']=='undetermined' for c in melodic) or bool(skipped) or bool(terminal and terminal['allowed'] is None)
    if (local_rules-PATH_RULES and not actual) or (structural_rules and not projection):
        unknown=True
    return {'adjacent_motion':actual,'unison_paths':paths,'structural_coattack_projection':projection,
            'skipped_structural_boundaries':skipped,'melodic_checks':melodic,'terminal_perfect':terminal,
            'declared_motion_constraints':sorted(local_rules),'declared_structural_constraints':sorted(structural_rules),
            'outcome':'violated' if violated else 'undetermined' if unknown else 'satisfied_on_observed_evidence'}
