"""Written modal evidence, conditional historical octave species and inflections."""
from collections import Counter, defaultdict
import re
from .suspension_paths import written_step

NATURAL=(0,2,4,5,7,9,11)
# Natural-letter finals of the eight-mode system, plus Glarean's added pairs.
FAMILIES={1:'protus',2:'deuterus',3:'tritus',4:'tetrardus',5:'aeolian',0:'ionian'}

def alteration(n):
    octave,letter=divmod(n['diatonic_index'],7)
    return n['midi_key']-(12*(octave+1)+NATURAL[letter])


def signature_alterations(token):
    """Decode a literal kern key signature; unsupported syntax stays unknown."""
    match = re.fullmatch(r'\*k\[((?:[a-g](?:#+|-+)?)*)\]', token)
    if not match:
        return None
    values = {}
    for letter, accidental in re.findall(r'([a-g])([#-]*)', match[1]):
        degree = 'cdefgab'.index(letter)
        if degree in values or ('#' in accidental and '-' in accidental):
            return None
        values[degree] = accidental.count('#') - accidental.count('-')
    return values


def signature_at(note, declarations):
    eligible = [d for d in declarations if d['kind'] == 'key_signature'
                and d['tick'] <= note['onset_tick']
                and d['source_row'] < min(note['source_rows'])]
    if not eligible:
        return {'status': 'not_declared'}
    declaration = max(eligible, key=lambda d: (d['tick'], d['source_row']))
    values = signature_alterations(declaration['source_token'])
    if values is None:
        return {'status': 'unsupported', 'declaration': declaration}
    expected = values.get(note['diatonic_index'] % 7, 0)
    actual = alteration(note)
    return {'status': 'matches_signature' if actual == expected else 'differs_from_signature',
            'expected_alteration': expected, 'difference': actual - expected,
            'declaration': declaration}


def octave_species_evidence(notes, placement, collection_base_pc):
    """Compare written octave divisions against a declared diatonic collection.
    
    Separate registered segment membership, observed degrees, inflections,
    and traversals; a filled range alone is not an attested melodic species.
    """
    final_key = placement['final_key']
    final_degree = placement['final_diatonic_index']
    authentic = placement['form'] == 'authentic'
    bounds = [(0, 4), (4, 7)] if authentic else [(-3, 0), (0, 4)]
    pcs = {(collection_base_pc + x) % 12 for x in NATURAL}
    result = []
    for lo, hi in bounds:
        # Derive the unique diatonic scale from the collection, rooted at the
        # actual spelled final, rather than arbitrarily choosing accidentals.
        scale = sorted((p - final_key) % 12 for p in pcs)
        if len(scale) != 7 or scale[0] != 0:
            continue
        expected = {d: final_key + 12 * (d // 7) + scale[d % 7]
                    for d in range(lo, hi + 1)}
        selected = [n for n in notes if lo <= n['diatonic_index'] - final_degree <= hi]
        matching = [n for n in selected if n['midi_key'] == expected[n['diatonic_index'] - final_degree]]
        mismatching = [n for n in selected if n['midi_key'] != expected[n['diatonic_index'] - final_degree]]
        present = {n['diatonic_index'] - final_degree for n in matching}
        traversals = []
        for i in range(len(notes) - (hi - lo)):
            window = notes[i:i + hi - lo + 1]
            degrees = [n['diatonic_index'] - final_degree for n in window]
            if degrees not in (list(range(lo, hi + 1)), list(range(hi, lo - 1, -1))):
                continue
            if all(n['midi_key'] == expected[d] for n, d in zip(window, degrees)) and all(
                    a['release_tick'] == b['onset_tick'] for a, b in zip(window, window[1:])):
                traversals.append({'direction': 'ascending' if degrees[0] == lo else 'descending',
                                   'note_ids': [n['id'] for n in window]})
        result.append({'interval': 'fifth' if hi - lo == 4 else 'fourth',
                       'relative_degree_bounds': [lo, hi],
                       'expected_keys': [expected[d] for d in range(lo, hi + 1)],
                       'expected_step_pattern': [expected[d+1]-expected[d] for d in range(lo, hi)],
                       'observed_degrees': sorted(present),
                       'missing_degrees': sorted(set(expected) - present),
                       'matching_note_ids': [n['id'] for n in matching],
                       'inflexion_note_ids': [n['id'] for n in mismatching],
                       'contiguous_scalar_traversals': traversals})
    return result


def ambitus_hypotheses(notes, final_key, final_degree):
    """Compare registered ideal octave placements, retaining all equal minima."""
    rows=[]
    for form,(lo,hi),(dl,dh) in [('authentic',(0,12),(0,7)),('plagal',(-5,7),(-3,4))]:
        outside=[n for n in notes if not (final_key+lo<=n['midi_key']<=final_key+hi and final_degree+dl<=n['diatonic_index']<=final_degree+dh)]
        rows.append({'form':form,'final_key':final_key,'final_diatonic_index':final_degree,
                     'ideal_key_bounds':[final_key+lo,final_key+hi],
                     'ideal_degree_bounds':[final_degree+dl,final_degree+dh],
                     'outside_attack_count':len(outside),'outside_note_ticks':sum(n['key_duration_ticks'] for n in outside),
                     'outside_note_ids':[n['id'] for n in outside]})
    return rows

def written_modal_context(lines, endpoint, cadences, span, *, declared_tenor=None, system='eight_or_twelve', declarations=()):
    """Independent evidence channels, no unique mode selected by a score."""
    if system not in ('eight','twelve','eight_or_twelve'):
        raise ValueError('Unknown historical comparison system')
    if declared_tenor is not None and declared_tenor not in lines:
        raise ValueError('Declared tenor must be an eligible source line')
    notes={n['id']:n for ns in lines.values() for n in ns}
    if not notes or endpoint is None:return None
    lo,hi=span
    # Associate only formulas whose actual notes are in this scope.
    goals=defaultdict(list); bass_goals=defaultdict(list); cadential_notes=defaultdict(list)
    for r in cadences.get('arrivals',[]):
        if not lo<=r['tick']<hi:continue
        for f in r['formulas']:
            if f['formula'] not in ('regular','in_mi'):continue
            ids=[uid for role in f['roles'] for uid in role['note_ids']]
            if not all(uid in notes for uid in ids):continue
            goals[f['target_pc']].append({'tick':r['tick'],'formula_index':f['arrival_index'],'formula':f['formula'],
                'bass_supported':bool(f['bassizans_candidates']),'terminal':r['terminal_arrival'],'section_end':r['encoded_section_end'],
                'target_note_ids':f['pair_note_ids']})
            for role in f['roles']:
                cadential_notes[role['note_ids'][0]].append({'tick':r['tick'],'formula_index':f['arrival_index'],'role':role['role'],'goal_pc':f['target_pc']})
        for p in r['plagal_candidates']:
            if all(uid in notes for uid in p['bass']['note_ids']):
                bass_goals[p['bass']['arrival_pc']].append({'tick':r['tick'],'note_ids':p['bass']['note_ids'],
                    'boundary_supported':p['boundary_supported'],'mi_associated':bool(p['mi_formula_indices'])})
    per_line=[]; inflections=[]; all_letter=defaultdict(set)
    for n in notes.values():all_letter[n['diatonic_index']%7].add(alteration(n))
    for line,ns in sorted(lines.items()):
        spell=defaultdict(set)
        line_declarations=[d for d in declarations if d['line']==line]
        for n in ns:spell[n['diatonic_index']%7].add(alteration(n))
        last=ns[-1]
        per_line.append({'line':line,'first_note_id':ns[0]['id'],'last_note_id':last['id'],'last_key':last['midi_key'],
            'last_diatonic_index':last['diatonic_index'],'last_release_tick':last['release_tick'],
            'ends_at_scope_boundary':last['release_tick']==hi,'key_bounds':[min(n['midi_key'] for n in ns),max(n['midi_key'] for n in ns)],
            'degree_bounds':[min(n['diatonic_index'] for n in ns),max(n['diatonic_index'] for n in ns)],
            'letter_alterations':{str(k):sorted(v) for k,v in sorted(spell.items())}})
        for i,n in enumerate(ns):
            letter=n['diatonic_index']%7; acc=alteration(n)
            signature=signature_at(n,line_declarations)
            if not acc and len(all_letter[letter])<2 and signature['status']!='differs_from_signature':continue
            nxt=ns[i+1] if i+1<len(ns) else None
            step=bool(nxt and n['release_tick']==nxt['onset_tick'] and written_step(n,nxt))
            inflections.append({'line':line,'note_id':n['id'],'source_rows':n['source_rows'],'tick':n['onset_tick'],
                'letter':letter,'written_alteration':acc,'signature_context':signature,'same_line_alternatives':sorted(spell[letter]-{acc}),
                'scope_alternatives':sorted(all_letter[letter]-{acc}),
                'next_note_id':nxt['id'] if nxt else None,'contiguous_written_step':step,
                'next_step_semitones':nxt['midi_key']-n['midi_key'] if step else None,
                'cadential_roles':cadential_notes[n['id']],
                'editorial_or_historical_ficta':'not_established'})
    # Candidate centers are the existing collection rotations, enriched with
    # endpoint/cadential evidence, not ranked by an arbitrary blended score.
    finals=defaultdict(list)
    for row in per_line:finals[row['last_key']%12].append(row)
    candidates=[]
    for c in endpoint['candidates']:
        pc=c['center_pc']; base=c['collection_base_pc']
        rotation=c['mode_rotation']
        natural_letter={'ionian':0,'dorian':1,'phrygian':2,'lydian':3,'mixolydian':4,'aeolian':5}.get(rotation)
        if natural_letter is None:continue
        if system=='eight' and natural_letter in (0,5):continue
        # Match the written spelling of a final from an actual endpoint or cadence.
        evidence=[notes[r['last_note_id']] for r in finals[pc]]
        evidence.extend(notes[uid] for g in goals.get(pc,[]) for uid in g['target_note_ids'])
        spellings=sorted({n['diatonic_index']%7 for n in evidence})
        ranges=[]
        for line,ns in sorted(lines.items()):
            # Test all register placements of the candidate final near the actual ambitus.
            fits=[]
            for letter in spellings:
                for octave in range(min(n['diatonic_index'] for n in ns)//7-1,max(n['diatonic_index'] for n in ns)//7+2):
                    natural=12*(octave+1)+NATURAL[letter]
                    acc=(pc-natural+6)%12-6
                    if abs(acc)>2:continue
                    fits.extend(ambitus_hypotheses(ns,natural+acc,7*octave+letter))
            if fits:
                best_by_form=[]
                for form in ('authentic','plagal'):
                    form_rows=[x for x in fits if x['form']==form]
                    best=min(x['outside_attack_count'] for x in form_rows)
                    duration=min(x['outside_note_ticks'] for x in form_rows)
                    best_by_form.extend(x for x in form_rows if x['outside_attack_count']==best or x['outside_note_ticks']==duration)
                fits=best_by_form
                for fit in fits:
                    fit['octave_species']=octave_species_evidence(ns,fit,base)
            ranges.append({'line':line,'declared_tenor':line==declared_tenor,'best_range_hypotheses':fits})
        candidates.append({'center_pc':pc,'collection_base_pc':base,'rotation':rotation,'historical_family':FAMILIES[natural_letter],
            'natural_reference_final_pc':NATURAL[natural_letter],
            'transposition_semitones_mod12':(pc-NATURAL[natural_letter])%12,
            'historical_systems':['twelve'] if natural_letter in (0,5) else ['eight','twelve'],
            'outside_attack_count':c['outside_attack_count'],'outside_note_ticks':c['outside_note_ticks'],
            'outside_note_ids':c['outside_note_ids'],
            'outside_cadential_approach_note_ids':[uid for uid in c['outside_note_ids'] if cadential_notes[uid]],
            'endpoint_note_ids':[r['last_note_id'] for r in finals[pc]],
            'boundary_endpoint_note_ids':[r['last_note_id'] for r in finals[pc] if r['ends_at_scope_boundary']],
            'cadential_goals':goals.get(pc,[]),'plagal_bass_goals':bass_goals.get(pc,[]),
            'goal_hierarchy_relative_to_center':[{'interval_pc':(k-pc)%12,'formula_count':len(v),'distinct_dates':len({g['tick'] for g in v})} for k,v in sorted(goals.items()) if v],
            'written_final_letters':spellings,'line_ranges':ranges})
    return {'span_ticks':list(span),'system':system,'declared_tenor':declared_tenor,
        'line_profiles':per_line,'written_inflections':inflections,'candidates':candidates,
        'observed_cadential_goal_counts':{str(k):len(v) for k,v in sorted(goals.items()) if v},
        'historical_mode':'not_established','historical_ficta':'not_established'}
