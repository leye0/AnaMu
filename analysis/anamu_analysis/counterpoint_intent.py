"""Compare declared realizations using common analytical kernels, not a generator."""
from collections import Counter, defaultdict
from fractions import Fraction
from itertools import combinations
from pathlib import Path

from .cp_profiles import modal_endpoint_profile
from .species_convention import evaluate_species_convention
from .florid_counterpoint import evaluate_florid_counterpoint
from .melodic_relations import cross_line_transformations
from .motif_rewrites import scan_reference_rewrites
from .score_tonal_context import written_frames, score_arrival_context
from .mensuration_relations import compare_proportional_prefix


def _rational(value):
    return [value.numerator,value.denominator]


def _read(candidate,base):
    path=Path(candidate['path'])
    if not path.is_absolute():path=base/path
    form=candidate['format']
    if form=='kern':
        from .kern_io import read_kern
        from .score_counterpoint_report import _written_metric_signatures
        source=read_kern(path)
        lines=source['spines'];basis='written'
        signatures=_written_metric_signatures(source)
    elif form=='midi':
        from .midi_io import read_midi
        from .percussion_relations import gate_evidence_available
        from .texture_relations import layer_id
        source=read_midi(path,'gm1')
        if not gate_evidence_available(source):
            return None, 'unreliable_midi_gates'
        lines=defaultdict(list)
        for n in source['notes']:
            if n['channel']!=9:lines[layer_id(n)].append(dict(n,kind='note'))
        for ns in lines.values():ns.sort(key=lambda n:(n['onset_tick'],n['id']))
        basis='chromatic';signatures=source['time_signature_events']
    else:raise ValueError('format must be kern or midi')
    a,z=candidate['span_ticks']
    if not 0<=a<z<=source['end_tick']:raise ValueError('invalid realization span')
    cantus,mobile=candidate['cantus'],candidate['mobile']
    if cantus==mobile:raise ValueError('distinct declared lines required')
    texture=candidate.get('texture_lines',[cantus,mobile])
    if len(set(texture))!=len(texture) or not {cantus,mobile}<=set(texture):
        raise ValueError('texture must include both distinct selected lines')
    if not set(texture)<=set(lines):raise ValueError('unknown texture line')
    scoped={}
    for line in texture:
        ns=[n for n in lines[line] if n['onset_tick']<z and a<n['release_tick']]
        if any(not a<=n['onset_tick']<n['release_tick']<=z for n in ns):
            return None,'scope_cuts_source_event'
        if any(n.get('kind','note')!='note' for n in ns) or any(
                x['release_tick']>y['onset_tick'] for x,y in zip(ns,ns[1:])):
            return None,'nonmonophonic_selected_address'
        scoped[line]=ns
    if not scoped[cantus] or not scoped[mobile]:return None,'empty_selected_line'
    if len(scoped)>32 or sum(map(len,scoped.values()))>4096:return None,'realization_scope_budget'
    return {'lines':scoped,'cantus':cantus,'mobile':mobile,'span_ticks':[a,z],
            'basis':basis,'ppq':source['ticks_per_quarter'],'signatures':signatures,
            'source_sha256':source['sha256'],'source_format':form},None


def _fingerprint(ns,a,ppq,*,written=False):
    return [(n['midi_key'],n.get('diatonic_index') if written else None,
             Fraction(n['onset_tick']-a,ppq),Fraction(n['release_tick']-a,ppq)) for n in ns]


def _goal(cid,kind,status,evidence,**extra):
    return dict(id=cid,kind=kind,status=status,evidence=evidence,**extra)


def _modal_goal(g,context):
    pc=g['center_pc'];rotation=g['rotation']
    if type(pc)!=int or not 0<=pc<12:raise ValueError('invalid modal center')
    if rotation not in ('ionian','dorian','phrygian','lydian','mixolydian','aeolian','locrian'):
        raise ValueError('unknown rotation')
    rows=[c for c in context['candidates'] if c['center_pc']==pc and c['mode_rotation']==rotation]
    qualifying=[c for c in rows if c['outside_attack_count']<=g.get('max_outside_attacks',0)
                and (not g.get('require_terminal_support',True) or c['terminal_support_note_ids'])]
    # The kernel retains best collection alternatives, not every rotation of
    # every suboptimal collection: absence cannot refute a historical mode.
    status='supported' if qualifying else 'not_demonstrated'
    return _goal(g['id'],g['kind'],status,qualifying,other_readings=context['candidates'],
                 matching_nonqualifying=[c for c in rows if c not in qualifying])


def evaluate_realization(data,intent):
    """Operate on existing events; the declared intent never mutates them."""
    lines=data['lines'];c,m=data['cantus'],data['mobile'];a,z=data['span_ticks']
    pair={k:lines[k] for k in (c,m)}
    basis=data['basis'];ppq=data['ppq']
    profile=intent['profile']
    options=dict(intent.get('profile_options',{}))
    if profile=='first_species':
        style=evaluate_species_convention(pair,c,m,basis=basis,**options)
        checks=style['checks']
    elif profile=='florid':
        style=evaluate_florid_counterpoint(pair,c,m,basis=basis,ticks_per_quarter=ppq,
                                           signatures=data['signatures'],**options)
        phrase=style['phrase_constraints'];checks=list(phrase['melodic_checks'])
        for scale in ('adjacent_motion','structural_coattack_projection','unison_paths'):
            for transition in phrase[scale]:
                for kind,status in [('violated','violated'),('satisfied_locally','satisfied'),('undetermined','undetermined')]:
                    for rule in transition['assessment'][kind]:
                        checks.append({'rule':scale+':'+rule,'status':status,'witness':transition})
        if phrase['terminal_perfect'] is not None:
            v=phrase['terminal_perfect']['allowed']
            checks.append({'rule':'terminal_perfect','status':'undetermined' if v is None else 'satisfied' if v else 'violated','witness':phrase['terminal_perfect']})
    else:raise ValueError('unknown declared profile')
    by_rule=defaultdict(Counter)
    for row in checks:by_rule[row['rule']][row['status']]+=1
    style_status=('conflict' if style['outcome']=='violated' else
                  'not_demonstrated' if style['outcome']=='undetermined' else 'supported')
    results=[_goal('declared_profile','style',style_status,
                   {'outcome':style['outcome'],'rule_counts':{k:dict(v) for k,v in by_rule.items()}})]
    frames=written_frames(lines)
    terminal=frames[-1] if frames else None
    modal=modal_endpoint_profile({k:v for k,v in lines.items() if v})
    arrivals=score_arrival_context(lines,[])
    for g in intent.get('goals',[]):
        cid,kind=g['id'],g['kind']
        if kind=='style_rule':
            rule=g['rule']; evidence=[r for r in checks if r['rule']==rule]
            statuses={r['status'] for r in evidence}
            status='conflict' if 'violated' in statuses else 'supported' if statuses=={'satisfied'} else 'not_demonstrated'
            results.append(_goal(cid,kind,status,evidence,rule=rule))
        elif kind=='terminal_bass':
            pc=g['pc']
            if type(pc)!=int or not 0<=pc<12:raise ValueError('invalid terminal pitch class')
            if not terminal or terminal['span'][1]!=z:status='not_demonstrated'
            else:status='supported' if min(terminal['keys'])%12==pc else 'conflict'
            results.append(_goal(cid,kind,status,terminal))
        elif kind=='scope_closure':
            selected=g.get('lines','texture')
            if selected not in ('pair','texture'):raise ValueError('invalid closure scope')
            scope=pair if selected=='pair' else lines
            endpoints=[{'line':k,'note_id':ns[-1]['id'],'release_tick':ns[-1]['release_tick']} for k,ns in scope.items() if ns]
            status='supported' if endpoints and all(r['release_tick']==z for r in endpoints) else 'conflict'
            results.append(_goal(cid,kind,status,endpoints,scope=selected,empty_lines=[k for k,ns in scope.items() if not ns]))
        elif kind=='modal_rotation':
            results.append(_modal_goal(g,modal))
        elif kind=='tonal_arrival':
            target=g['pc']
            if type(target)!=int or not 0<=target<12:raise ValueError('invalid arrival target')
            rows=[r for r in arrivals['arrivals'] if r['relation']['candidate_tonic_pc']==target
                  and (not g.get('terminal',False) or r['relation']['arrival_key_activity_end_tick']==z)]
            results.append(_goal(cid,kind,'supported' if rows else 'not_demonstrated',rows,
                other_arrivals=arrivals['arrivals']))
        elif kind=='proportional_prefix':
            relations=compare_proportional_prefix(lines[c],lines[m],minimum=g.get('minimum_attacks',4))
            accepted=[r for r in relations if r['duration_scale']==g['duration_scale'] and
                      not r['reversed_input_order'] and r['shorter_sequence_covered'] and
                      r['all_interior_durations_scale'] and
                      (g.get('allow_terminal_duration_exception',False) or not r['duration_deviations'])]
            # This goal explicitly anchors the two first attacks. A contrary
            # measured ratio refutes that literal requirement, not canon identity.
            scale=Fraction(lines[m][1]['onset_tick']-lines[m][0]['onset_tick'],
                           lines[c][1]['onset_tick']-lines[c][0]['onset_tick']) if min(len(lines[c]),len(lines[m]))>=2 else None
            status='supported' if accepted else ('conflict' if scale is not None and scale!=Fraction(*g['duration_scale']) else 'not_demonstrated')
            results.append(_goal(cid,kind,status,accepted,
                observed_initial_ratio=_rational(scale) if scale is not None else None,
                other_readings=[r for r in relations if r not in accepted]))
        elif kind=='motif':
            start,count=g.get('reference_start',0),g['reference_attacks']
            if type(start)!=int or start<0 or type(count)!=int or not 3<=count<=64:
                raise ValueError('invalid motif reference')
            ref=lines[c][start:start+count]
            if len(ref)!=count:
                results.append(_goal(cid,kind,'not_demonstrated',[],reason='reference_outside_scope'));continue
            if len({n['midi_key'] for n in ref})<2:
                results.append(_goal(cid,kind,'not_demonstrated',[],reason='constant_pitch_reference'));continue
            # Reuse exact affine windows and the independent non-strict rewrite
            # relation. Gates remain separate from attack-grid matching.
            affine=[r for r in cross_line_transformations({'reference':ref,'response':lines[m]},
                min_attacks=count) if r['matched_attacks']==count]
            axis=g.get('axis','midi_key')
            if axis not in ('midi_key','diatonic_index'):raise ValueError('invalid motif axis')
            if axis=='diatonic_index' and basis!='written':
                results.append(_goal(cid,kind,'not_demonstrated',[],reason='spelling_unavailable'));continue
            if axis=='diatonic_index':
                affine=[r for r in cross_line_transformations({
                    'reference':[dict(n,midi_key=n['diatonic_index']) for n in ref],
                    'response':[dict(n,midi_key=n['diatonic_index']) for n in lines[m]]},min_attacks=count)
                    if r['matched_attacks']==count]
            rewrite=None
            if g.get('allow_rewrite',False):
                rewrite=scan_reference_rewrites([{'id':'declared_reference','notes':ref}],[(m,lines[m])],
                    axis=axis,minimum=max(3,g.get('minimum_anchors',3)),coverage=(1,2),
                    frames=frames,max_maps=20000,max_checks=200000,max_relations=1000,max_evidence=100000)
            rewrites=rewrite.get('relations',[]) if rewrite else []
            accepted_affine=affine;accepted_rewrites=rewrites
            if g.get('response_reaches_scope_end',False):
                accepted_affine=[r for r in affine if any(x['line']=='response' and x['span_ticks'][1]==z for x in (r['source'],r['response']))]
                accepted_rewrites=[r for r in rewrites if r['response_span_ticks'][1]==z]
            results.append(_goal(cid,kind,'supported' if accepted_affine or accepted_rewrites else 'not_demonstrated',
                {'reference_ids':[n['id'] for n in ref],'axis':axis,'exact_affine':affine,
                 'non_strict':rewrite,'accepted_exact_count':len(accepted_affine),
                 'accepted_rewrite_count':len(accepted_rewrites)},limits=['a bounded transformation is not thematic identity']))
        else:raise ValueError('unknown contrapuntal intention kind')
    return {'status':'observed','basis':basis,'span_ticks':[a,z],'source_sha256':data['source_sha256'],
            'cantus':c,'mobile':m,'texture_lines':list(lines),'profile_evidence':style,
            'modal_candidates':modal,'tonal_arrival_context':arrivals,'goals':results,
            'scope_note_ids':{k:[n['id'] for n in ns] for k,ns in lines.items()},
            'limits':['style is caller-declared; no historical certification',
                      'terminal bass is literal registered geometry, not finalis or tonic',
                      'candidate evidence is not an exhaustive interpretation or aesthetic score']}


def compare_realizations_under_intent(spec,base=Path('.')):
    """Compare alternatives under the same declared intent; no scalar ranking.

    Pairwise preference is only reported for identical cantus key/time signatures
    and scope length, and only if all goal statuses are determinate.
    """
    intent=spec['intent'];candidates=spec['candidates'];goals=intent.get('goals',[])
    if not 1<=len(candidates)<=12 or len(goals)>16:raise ValueError('invalid comparison budget')
    ids=[c['id'] for c in candidates];gids=[g['id'] for g in goals]
    if len(set(ids))!=len(ids) or len(set(gids))!=len(gids) or 'declared_profile' in gids:
        raise ValueError('duplicate realization or goal IDs')
    rows=[];data=[]
    for c in candidates:
        d,reason=_read(c,Path(base));data.append(d)
        rows.append(dict(id=c['id'],**(evaluate_realization(d,intent) if d else
            {'status':'blocked','reason':reason,'goals':[]})))
    comparisons=[]
    for i,j in combinations(range(len(rows)),2):
        x,y=data[i],data[j];a,b=rows[i],rows[j]
        row={'ids':[a['id'],b['id']]}
        if x is None or y is None:
            comparisons.append(dict(row,relation='blocked'));continue
        xl,yl=x['lines'][x['cantus']],y['lines'][y['cantus']]
        xp,yp=x['ppq'],y['ppq'];xa,xz=x['span_ticks'];ya,yz=y['span_ticks']
        same=_fingerprint(xl,xa,xp)==_fingerprint(yl,ya,yp) and Fraction(xz-xa,xp)==Fraction(yz-ya,yp)
        written=x['basis']==y['basis']=='written'
        same_spelling=(_fingerprint(xl,xa,xp,written=True)==_fingerprint(yl,ya,yp,written=True)) if written else None
        left={g['id']:g['status'] for g in a['goals']};right={g['id']:g['status'] for g in b['goals']}
        better_a=[k for k in left if left[k]=='supported' and right[k]=='conflict']
        better_b=[k for k in left if right[k]=='supported' and left[k]=='conflict']
        unknown=[k for k in left if 'not_demonstrated' in (left[k],right[k])]
        relation=('different_reference_or_scope' if not same else 'different_interval_basis' if x['basis']!=y['basis']
                  else 'different_written_cantus' if same_spelling is False
                  else 'tradeoff' if better_a and better_b else 'incomparable_missing_evidence' if unknown
                  else 'first_dominates_declared_goals' if better_a else 'second_dominates_declared_goals' if better_b
                  else 'same_goal_statuses')
        comparisons.append(dict(row,same_cantus_pitch_and_clock=same,same_written_cantus=same_spelling,
            first_supported_second_conflict=better_a,second_supported_first_conflict=better_b,
            undetermined_goal_ids=unknown,relation=relation))
    return {'intent':intent,'realizations':rows,'comparisons':comparisons,
            'summary':{'realizations':len(rows),'observed':sum(r['status']=='observed' for r in rows),
                       'comparison_counts':dict(Counter(r['relation'] for r in comparisons))},
            'global_preference':'not_established','production_generation':False}
