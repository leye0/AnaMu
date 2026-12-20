"""Functional formula candidates and multi-chord transposition relations.

The small operational vocabulary is not a transcription of Beaudet's catalogue.
Observation and structural substitution evidence remain separate.
"""
from collections import defaultdict
from .functional_units import CYCLE, clear
from .tonal_relations import dominant_roots

FORMULAS = {
    'predominant_dominant_tonic': (2,5,1),
    'subdominant_dominant_tonic': (4,5,1),
    'tonic_subdominant_return': (1,4,5,1),
    'tonic_supertonic_return': (1,2,5,1),
    'tonic_submediant_cycle': (1,6,2,5,1),
    'submediant_cycle': (6,2,5,1),
    'double_predominant_return': (4,2,5,1),
    'tonic_double_predominant_return': (1,4,2,5,1),
    'submediant_to_dominant': (6,5,1),
}
MAX_ANCHORS = 4096
MAX_OCCURRENCES = 4096
MAX_SEQUENCE_LENGTH = 6


def shape(anchor):
    if not clear(anchor) or len({k%12 for k in anchor['keys']}) < 3:
        return None
    root = anchor['root_pc']
    return tuple(sorted({(k-root)%12 for k in anchor['keys']}))


def evidence(anchor):
    return {k:anchor[k] for k in ('tick','attack_group_index','root_pc','keys',
                                   'active_keys','note_ids','held_note_ids')}


MAX_JUMP_ELISIONS=1
MAX_JUMP_SEPARATING_ANCHORS=1


def formula_match(unit, name, pattern, allow_jump=False):
    """Match a terminal-aligned suffix, with explicit per-position evidence.

    The contiguous suffix is tried first, so historical readings are
    unchanged. Only if it fails may one event flagged
    ``interpolation_candidate`` in ``structural_slot_options`` sit between
    two template positions of an extended suffix: it is reported in
    ``interpolated_positions`` under its own basis and never counts as a
    realized template position (``positions`` keeps only observed or
    structurally substituted template positions). Two interpolated events,
    at the same gap or otherwise, stay out of scope. No other skipped
    events, inferred chords, or cross-unit key choice are allowed. An open
    V is a truncated template, not an invented tonic event.

    With ``allow_jump`` (the explicit jump of chantier 34), and only after
    the contiguous and flagged-interpolation attempts fail, at most
    ``MAX_JUMP_ELISIONS`` interior template position may be elided: the
    reading jumps from the matched position before it to the matched
    position after it. The elided position is never the first position,
    the principal-dominant position, or (except for an open dominant,
    where the dominant closes the truncated template) the final position,
    so the terminal stays aligned on the principal dominant and open or
    deceptive destinations stay distinct from a tonic arrival. A jump is
    produced only when a real anchor separates the two matched positions:
    exactly one separating anchor, which neither observes nor substitutes
    the elided degree, must sit between them in the suffix window; without
    such an anchor no jump reading is produced at all. Every jump reading
    exposes the elided template position in ``jumped_positions`` with its
    expected degree, its template index, and the separating anchor index
    (also in ``jumped_anchor_indices``); no jump is silent, and the
    separating anchor never counts as a realized template position.
    """
    terminal = unit.get('terminal')
    if terminal not in ('tonic_arrival','deceptive','open_dominant'):
        return None
    expected = pattern[:-1] if terminal=='open_dominant' else pattern
    if len(expected)<3:
        return None
    dominant_row=-1 if terminal=='open_dominant' else -2
    attempts=[('contiguous',None,len(expected))]
    extended=len(expected)+1
    if len(unit['structural_slot_options'])>=extended and len(unit['rows'])>=extended:
        attempts.extend(('interpolation',skip,extended) for skip in range(1,len(expected)))
    if allow_jump and len(expected)>3:
        dominant_position=len(expected)-1 if terminal=='open_dominant' else len(expected)-2
        excluded={0,dominant_position}
        if terminal!='open_dominant':
            excluded.add(len(expected)-1)
        if len(unit['structural_slot_options'])>=len(expected)+MAX_JUMP_SEPARATING_ANCHORS-1 and len(unit['rows'])>=len(expected):
            attempts.extend(('jump',k,len(expected)) for k in range(1,len(expected)) if k not in excluded)
    for mode,skip,width in attempts:
        slots=unit['structural_slot_options'][-width:]
        rows=unit['rows'][-width:]
        if len(slots)!=width or rows[dominant_row]['anchor_index']!=unit['principal_dominant_index']:
            continue
        if mode=='interpolation' and not slots[skip].get('interpolation_candidate'):
            continue
        if mode=='jump':
            separating_slot,separating_row=slots[skip],rows[skip]
            separating_anchor=separating_row.get('anchor') or {}
            if not separating_anchor.get('keys'):
                continue
            if expected[skip] in separating_slot['observed_degree_options'] or expected[skip] in separating_slot['substitution_slot_options']:
                continue
        template_slots=slots if skip is None else slots[:skip]+slots[skip+1:]
        template_rows=rows if skip is None else rows[:skip]+rows[skip+1:]
        template_expected=expected if mode!='jump' else expected[:skip]+expected[skip+1:]
        matched=[]
        for slot,row,d in zip(template_slots,template_rows,template_expected):
            if d in slot['observed_degree_options']:
                basis='observed_degree'
            elif d in slot['substitution_slot_options']:
                basis='structural_substitution'
            else:
                break
            a=row['anchor']
            matched.append({'anchor_index':row['anchor_index'],'expected_degree':d,'basis':basis,
                            'observed_degrees':slot['observed_degree_options'],
                            'substitution_options':slot['substitution_slot_options'],
                            'bass_relative_pc':(min(a['keys'])-unit['tonic_pc'])%12,
                            'degree_readings':row['degree_readings'],'anchor':a})
        if len(matched)!=len(template_expected):
            continue
        if terminal=='deceptive' and matched[-1]['basis']!='structural_substitution':
            continue
        result={'kind':'harmonic_formula_candidate','name':name,'template_degrees':list(pattern),
                'realized_degrees':list(template_expected),'tonic_pc':unit['tonic_pc'],'mode':unit['mode'],
                'terminal':terminal,'span_ticks':[matched[0]['anchor']['tick'],matched[-1]['anchor']['tick']],
                'positions':matched,'unit_indices':[unit['start_index'],unit['end_index']],
                'nested_arrivals':unit['nested_local_arrivals'],
                'interventions':unit['interventions'], 'catalogue_identity':'not_established'}
        if mode=='interpolation':
            slot,row=slots[skip],rows[skip]
            a=row['anchor']
            result['interpolated_positions']=[{'kind':'interpolated_position',
                'anchor_index':row['anchor_index'],'expected_degree':None,
                'basis':'interpolation_candidate','interpolation_candidate':True,
                'observed_degrees':slot['observed_degree_options'],
                'substitution_options':slot['substitution_slot_options'],
                'between_template_degrees':[expected[skip-1],expected[skip]],
                'between_template_position_indices':[skip-1,skip],
                'bass_relative_pc':(min(a['keys'])-unit['tonic_pc'])%12,
                'degree_readings':row['degree_readings'],'anchor':a}]
            result['interpolated_anchor_indices']=[row['anchor_index']]
        if mode=='jump':
            slot,row=slots[skip],rows[skip]
            a=row['anchor']
            result['jumped_positions']=[{'kind':'jumped_position',
                'template_position_index':skip,'expected_degree':expected[skip],
                'anchor_index':row['anchor_index'],'separating_anchor_index':row['anchor_index'],
                'basis':'explicit_jump_elision','explicit_jump':True,
                'observed_degrees':slot['observed_degree_options'],
                'substitution_options':slot['substitution_slot_options'],
                'between_template_degrees':[expected[skip-1],expected[skip+1]],
                'between_template_position_indices':[skip-1,skip+1],
                'bass_relative_pc':(min(a['keys'])-unit['tonic_pc'])%12,
                'degree_readings':row['degree_readings'],'anchor':a}]
            result['jumped_anchor_indices']=[row['anchor_index']]
            result['separating_anchor_indices']=[row['anchor_index']]
        return result
    return None


def formula_candidates(units, allow_jump=False):
    found={}
    for u in units['relations']:
        for name,pattern in FORMULAS.items():
            r=formula_match(u,name,pattern,allow_jump=allow_jump)
            if r:
                key=(name,r['tonic_pc'],r['mode'],r['terminal'],tuple(p['anchor_index'] for p in r['positions']))
                if key not in found:
                    found[key]=r
                else:
                    found[key].setdefault('alternative_unit_indices',[]).append(r['unit_indices'])
    return list(found.values())


def formula_recurrences(formulas):
    """Compare consecutive realizations; one shared boundary anchor is allowed."""
    groups=defaultdict(list)
    for f in formulas:
        groups[f['name']].append(f)
    for name,group in groups.items():
        group.sort(key=lambda f:f['span_ticks'])
        # Consecutive non-overlapping matches, not every quadratic pair.
        prior=None
        for b in group:
            if prior is None:
                prior=b;continue
            a=prior
            if a['positions'][-1]['anchor_index']>b['positions'][0]['anchor_index']:
                continue
            aa,bb=a['positions'],b['positions']
            paired=list(zip(aa,bb))
            yield {'kind':'harmonic_formula_recurrence','name':name,'span_ticks':[a['span_ticks'][0],b['span_ticks'][1]],
                   'first':a,'second':b,'tonic_displacement_pc':(b['tonic_pc']-a['tonic_pc'])%12,
                   'mode_changed':a['mode']!=b['mode'],'terminal_changed':a['terminal']!=b['terminal'],
                   'shared_boundary_anchor':aa[-1]['anchor_index']==bb[0]['anchor_index'],
                   'unrealized_template_tail_first':a['template_degrees'][len(aa):],
                   'unrealized_template_tail_second':b['template_degrees'][len(bb):],
                   'changed_structural_realizations':[p['expected_degree'] for p,q in paired if p['basis']!=q['basis'] or p['observed_degrees']!=q['observed_degrees']],
                   'changed_relative_bass_degrees':[p['expected_degree'] for p,q in paired if p['bass_relative_pc']!=q['bass_relative_pc']],
                   'changed_relative_sonorities':[p['expected_degree'] for p,q in paired if
                       {(k-a['tonic_pc'])%12 for k in p['anchor']['keys']} != {(k-b['tonic_pc'])%12 for k in q['anchor']['keys']}],
                   'onset_profiles_equal':[p['anchor']['tick']-aa[0]['anchor']['tick'] for p in aa]==[q['anchor']['tick']-bb[0]['anchor']['tick'] for q in bb],
                   'aligned_onset_profiles_equal':[p['anchor']['tick']-aa[0]['anchor']['tick'] for p,q in paired]==[q['anchor']['tick']-bb[0]['anchor']['tick'] for p,q in paired],
                   'phrase_or_perceptual_identity':'not_established'}
            prior=b


def sequence_candidates(anchors, ppq, max_gap_quarters=4):
    """Adjacent multi-sonority model and reproduction, not one-chord planing.

    Exact transposition of bass-anchored collections; compare internal timing and
    registered bass, without asserting inferred voice identity or a tonal key.
    Fifth-cycle-only models need temporal symmetry and at least two shapes or
    actual dominant-seventh-to-fifth bass motion inside the model.
    """
    shapes=[shape(a) for a in anchors]
    roots=[a['root_pc'] for a in anchors]
    ticks=[a['tick'] for a in anchors]
    linked=[0<b-a<=ppq*max_gap_quarters for a,b in zip(ticks,ticks[1:])]
    for n in range(2,MAX_SEQUENCE_LENGTH+1):
        for i in range(len(anchors)-2*n+1):
            j=i+n; end=j+n
            if not all(linked[i:end-1]) or None in shapes[i:end]:
                continue
            if shapes[i:j]!=shapes[j:end] or len(set(roots[i:j]))<2:
                continue
            shift=(roots[j]-roots[i])%12
            if not shift or any((roots[k+n]-roots[k])%12!=shift for k in range(i,j)):
                continue
            steps=[(roots[k+1]-roots[k])%12 for k in range(i,j-1)]
            fifth_only=all(s in (5,7) for s in steps)
            timing=[ticks[k]-ticks[i] for k in range(i,j)]==[ticks[k]-ticks[j] for k in range(j,end)]
            dominant_edges=[k for k in range(i,j-1) if any(q=='seventh' and (r+5)%12==roots[k+1]
                            for r,q in dominant_roots(anchors[k]['keys']))]
            if fifth_only and (not timing or (len(set(shapes[i:j]))==1 and not dominant_edges)):
                continue
            # Do not repeat the same shifted block when it is just the suffix
            # of a longer equal-shift run of this model length.
            if i>=n and all(linked[i-n:j-1]) and shapes[i-n:i]==shapes[i:j] and all((roots[k+n]-roots[k])%12==shift for k in range(i-n,i)):
                continue
            k=end
            while k+n<=len(anchors) and all(linked[k-1:k+n-1]) and shapes[k:k+n]==shapes[i:j] and all((roots[t]-roots[t-n])%12==shift for t in range(k,k+n)):
                k+=n
            blocks=[anchors[t:t+n] for t in range(i,k,n)]
            bass_moves=[[min(y['keys'])-min(x['keys']) for x,y in zip(a,b)] for a,b in zip(blocks,blocks[1:])]
            yield {'kind':'multi_sonority_sequence_candidate','span_ticks':[ticks[i],ticks[k-1]],
                   'model_size':n,'model_bass_pc_steps':steps,'reproduction_shift_pc':shift,
                   'model_has_dominant_seventh_fifth_edges':dominant_edges,'fifth_only':fifth_only,
                   'internal_onset_profiles':[ [a['tick']-block[0]['tick'] for a in block] for block in blocks],
                   'first_reproduction_timing_equal':timing,'registered_bass_displacements':bass_moves,
                   'blocks':[[evidence(a) for a in block] for block in blocks],
                   'tonal_sequence_type_and_modulation':'not_established'}


def interpolated_sequence_relations(units, sequences):
    """Cross functional units with sequence candidates, preserving both verbatim.

    A relation is emitted only when the whole sequence lies strictly inside
    one functional-unit candidate and the anchors immediately framing it
    inside that unit carry observed degrees that are neighbours in the
    fifth cycle. No sequence type or modulation is established.
    """
    for unit in units['relations']:
        if unit.get('kind')!='functional_unit_candidate':
            continue
        rows=unit.get('rows') or []
        slots=unit.get('structural_slot_options') or []
        if len(rows)!=len(slots) or not rows:
            continue
        positions={}
        for pos,row in enumerate(rows):
            a=row['anchor']
            positions.setdefault((a.get('tick'),a.get('attack_group_index')),pos)
        unit_span=unit.get('span_ticks') or [rows[0]['anchor'].get('tick'),rows[-1]['anchor'].get('tick')]
        for seq in sequences:
            span=seq.get('span_ticks') or []
            if len(span)!=2 or span[0]<unit_span[0] or span[1]>unit_span[1]:
                continue
            flat=[ev for block in seq.get('blocks') or [] for ev in block]
            if len(flat)<4:
                continue
            first=flat[0]
            pos=positions.get((first.get('tick'),first.get('attack_group_index')))
            if pos is None or pos+len(flat)>=len(rows):
                continue
            if any((rows[pos+k]['anchor'].get('tick'),rows[pos+k]['anchor'].get('attack_group_index'))
                   !=(ev.get('tick'),ev.get('attack_group_index')) for k,ev in enumerate(flat)):
                continue
            seq_start=rows[pos]['anchor_index']
            seq_end=rows[pos+len(flat)-1]['anchor_index']
            if not (unit['start_index']<seq_start and seq_end<unit['end_index']):
                continue
            left_degrees=list(slots[pos-1]['observed_degree_options'])
            right_degrees=list(slots[pos+len(flat)]['observed_degree_options'])
            pairs=[[a,b] for a in left_degrees for b in right_degrees if CYCLE.get(a)==b]
            if not pairs:
                continue
            principal=unit.get('principal_dominant_index')
            yield {'kind':'interpolated_sequence_candidate','beaudet_interpolation_type':2,
                   'unit_indices':[unit['start_index'],unit['end_index']],
                   'unit_tonic_pc':unit.get('tonic_pc'),'unit_mode':unit.get('mode'),
                   'unit_terminal':unit.get('terminal'),
                   'span_ticks':list(span),'sequence_anchor_indices':[seq_start,seq_end],
                   'framing_anchors':{
                       'left_anchor_index':rows[pos-1]['anchor_index'],
                       'left_observed_degrees':left_degrees,
                       'left_anchor':rows[pos-1]['anchor'],
                       'right_anchor_index':rows[pos+len(flat)]['anchor_index'],
                       'right_observed_degrees':right_degrees,
                       'right_anchor':rows[pos+len(flat)]['anchor'],
                       'cycle_neighbor_pairs':pairs},
                   'principal_dominant_index':principal,
                   'includes_principal_dominant':principal is not None and seq_start<=principal<=seq_end,
                   'sequence':seq,
                   'tonal_sequence_type_and_modulation':'not_established',
                   'catalogue_identity':'not_established'}


def harmonic_syntax(anchors, units, ppq, max_gap_quarters=4, allow_jump=False):
    if ppq<=0 or max_gap_quarters<=0:
        raise ValueError('Positive PPQ and horizon required')
    if len(anchors)>MAX_ANCHORS or units['status']!='observed':
        return {'status':'blocked_input_scope','anchor_count':len(anchors),'relations':[]}
    formulas=formula_candidates(units,allow_jump=allow_jump)
    if len(formulas)>MAX_OCCURRENCES:
        return {'status':'blocked_formula_budget','anchor_count':len(anchors),'relations':[]}
    relations=list(formulas)
    sequences=[]
    for group in (formula_recurrences(formulas),sequence_candidates(anchors,ppq,max_gap_quarters)):
        for r in group:
            relations.append(r)
            if r['kind']=='multi_sonority_sequence_candidate':
                sequences.append(r)
            if len(relations)>MAX_OCCURRENCES:
                return {'status':'blocked_relation_budget','anchor_count':len(anchors),'relations':[]}
    for r in interpolated_sequence_relations(units,sequences):
        relations.append(r)
        if len(relations)>MAX_OCCURRENCES:
            return {'status':'blocked_relation_budget','anchor_count':len(anchors),'relations':[]}
    return {'status':'observed','anchor_count':len(anchors),'formula_count':len(formulas),
            'allow_jump':allow_jump,'max_gap_quarters':max_gap_quarters,'relations':relations}
