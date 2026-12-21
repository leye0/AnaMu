"""Conditional blues and jazz turnaround readings of literal harmonic symbols.

Root movement, quality, written measure location and melody evidence are
separate. These operators accept normalized declarations, not MIDI guesses,
and can also evaluate proposed harmonic plans without generating music.
The ii-dominant and turnaround slot definitions are the shared
``harmonic_syntax.JAZZ_FORMULAS`` registry (also registered in
``FORMULAS`` beside the generic templates); this module is the single
matcher of those slots and builds every route witness through
``route_witness``/``submediant_label``, so a proposed plan and a played
realisation are judged by the same witnesses. Root-motion compatibility
without formula positions stays ``compatible_only_not_attested``.
Declared formal boundaries (rehearsals, section markers, navigation sound
commands, repeat barlines, or caller-supplied ticks) are matched exactly to
blues-window endpoints; absent such a boundary the evidence stays explicitly
limited and no boundary or chorus is fabricated.
Written b3/b5/b7 classes, chordal status under the active symbol and any
expressive observation are three separate axes: this score route links no
played trajectory, so its expressive axis stays explicitly unknown and no
blue-note intonation verdict follows from a written 12-TET class. The same
(note_id, direction_index) observation reappearing in competing windows is
one attack, never an independent one (see ``summarize_jazz_idioms``).
Academic scope: HR-112, HR-211 Q1/Q3, HR-213 Q2, ISKB-211, MUJZ 225/226.

MIDI route (added later, same kernel): ``midi_idiom_context`` converts
bass-root coattack candidates that keep the fundamental present into the
row shape consumed above, then reuses the unchanged written operators.
Converted rows carry ``source='observed_midi_coattack'`` and their route
witnesses are rewritten to conditional observed candidates
(``attestation='conditional_observed_candidate'``); a rootless guide
shell never enters a row and never manufactures a certain root.  The
written route is untouched.

Formal boundaries on the MIDI route: ``midi_idiom_context`` also consumes
declared formal boundaries in MIDI ticks -- explicitly declared MIDI
``marker`` meta-events, optional caller-supplied ticks, and section rows a
caller already carries in ``features['section_markers']`` -- and applies
the unchanged ``formal_boundary_alignment`` semantics to the observed
twelve- and eight-bar windows.  Without a declared signature or a
declared boundary the window stays limited and no chorus is certified;
attestations remain ``conditional_observed_candidate``, never
``attested_declared``.

Symbol/MIDI confrontation (added later): ``confront_idiom_symbols_with_midi``
aligns the declared symbols that actually occur under a written blues
window or turnaround formula with the accompaniment sonorities really
played in a MIDI file the caller explicitly declares paired with the
score. Alignment is exact quarter coordinates (score tick / score PPQ
equals MIDI tick / MIDI PPQ); no clock map is discovered or assumed
silently. Each confronted symbol is classified concordant, discordant
or non-confrontable, with its MIDI segments cited; an absent
fundamental, an omitted fifth and the observed bass are stated per
segment. Without an explicitly paired source the confrontation
abstains (every symbol non-confrontable) instead of filling the gap.
"""
from collections import Counter, defaultdict
from fractions import Fraction
from .harmonic_syntax import JAZZ_FORMULAS

NAVIGATION_SOUND_KEYS = ('dacapo', 'dalsegno', 'tocoda', 'fine', 'segno', 'coda')
DECLARED_BAR_STYLES = {'heavy', 'heavy-light', 'light-heavy', 'heavy-heavy'}

TONIC_KINDS = {'major', 'major-sixth', 'major-seventh', 'major-ninth',
               'major-11th', 'major-13th', 'minor', 'minor-sixth',
               'minor-seventh', 'minor-ninth', 'minor-11th', 'minor-13th',
               'major-minor'}


def quality(declaration):
    """Use actual decoded degrees, including degree operations."""
    degrees = {tuple(d['relative_coordinates']) for d in declaration['degrees']}
    if {(2,4),(6,10)} <= degrees:
        return 'dominant_quality'
    if {(2,3),(4,6),(6,10)} <= degrees and (2,4) not in degrees:
        return 'half_diminished_quality'
    if {(2,3),(4,6)} <= degrees and (2,4) not in degrees:
        return 'diminished_quality'
    if (2,3) in degrees and (2,4) not in degrees:
        return 'minor_quality'
    if (2,4) in degrees and (2,3) not in degrees:
        return 'major_quality'
    return 'other_quality'


def normalized_scopes(symbols, end_tick):
    """Unambiguous contiguous symbol spans; competing or unsupported rows break paths."""
    groups = defaultdict(list)
    for s in symbols:
        groups[(s['part'],s['staff'])].append(s)
    for scope, rows in groups.items():
        seq = []
        for s in sorted(rows,key=lambda s:(s['span_ticks'],s['direction_index'])):
            a,b = s['span_ticks']
            d = s['declaration']
            valid = (0 <= a < b <= end_tick and s['simultaneous_declaration_alternatives']==1
                     and d['status']=='interpreted_declared_symbol')
            if not valid:
                if seq: yield scope,seq
                seq=[]
                continue
            if seq and seq[-1]['span_ticks'][1]!=a:
                yield scope,seq
                seq=[]
            seq.append({'span_ticks':[a,b],'root_pc':d['root']['key']%12,
                        'root':d['root'],'bass':d['bass'],'kind':d['kind'],'quality':quality(d),
                        'degree_coordinates':sorted(tuple(x['relative_coordinates']) for x in d['degrees']),
                        'direction_indices':[s['direction_index']]})
        if seq: yield scope,seq


def relative(row,tonic):
    return (row['root_pc']-tonic)%12


def position_witness(row,tonic_pc):
    """Declared-symbol witness: declaration indices and actually decoded degrees."""
    return {'direction_indices':list(row['direction_indices']),
            'degree_coordinates':[list(d) for d in row['degree_coordinates']],
            'relative_pc':relative(row,tonic_pc),'root_pc':row['root_pc'],
            'quality':row['quality'],'kind':row['kind'],'span_ticks':list(row['span_ticks'])}


def submediant_label(row,tonic_pc):
    """Degree-frame label of a turnaround submediant slot (relative pc + decoded quality)."""
    rel=relative(row,tonic_pc)
    if rel==9 and row['quality']=='dominant_quality':return 'VI7'
    if rel==3 and row['quality']=='dominant_quality':return 'bIII7'
    if rel==9:return 'vi'
    return None


def route_witness(route,rows_subset,tonic_pc,role,
                  basis='declared_symbol_degrees_in_formula',attestation='attested_declared'):
    """Explicit witness for one route reading; root-motion-only readings stay unattested."""
    return {'route':route,'role':role,'basis':basis,'attestation':attestation,
            'positions':[position_witness(r,tonic_pc) for r in rows_subset]}


def compress(rows):
    """Merge reiterated identical harmonic claims, keeping every source index."""
    out=[]
    for row in rows:
        signature=lambda r:(r['root_pc'],r['root']['diatonic'],r['bass'],r['kind'],r['degree_coordinates'])
        if out and out[-1]['span_ticks'][1]==row['span_ticks'][0] and signature(out[-1])==signature(row):
            out[-1]['span_ticks'][1]=row['span_ticks'][1]
            out[-1]['direction_indices']+=row['direction_indices']
        else:
            out.append(dict(row,span_ticks=list(row['span_ticks']),
                            direction_indices=list(row['direction_indices'])))
    return out


def _jazz_slot_label(row,tonic_pc,slot):
    """Label of the first registry option a row satisfies in this slot, else None.

    The slot options are the single substitute definitions of
    ``harmonic_syntax.JAZZ_FORMULAS``: relative pitch class of the root
    against the candidate tonic plus the quality family actually
    decoded from the row (the literal 'TONIC_KINDS' resolves against
    this module's own set). No note, voicing or substitution intention
    is read or produced here.
    """
    _role,options=slot
    rel=relative(row,tonic_pc)
    for label,relative_pc,allowed,_degree in options:
        if rel!=relative_pc:continue
        if allowed=='TONIC_KINDS':
            if row['kind'] in TONIC_KINDS:return label
        elif row['quality'] in allowed:
            return label
    return None


def turnaround_candidates(rows):
    """Local return formulas; a bare ii-V-I is not called a turnaround.

    Matched on the shared ``JAZZ_FORMULAS`` registry slots (preparation
    minor or half-diminished, dominant ordinary or subV, start I or iii,
    submediant vi/VI7/bIII7, tonic arrival); every emitted candidate
    carries its ``jazz_template`` name and the same route witnesses,
    submediant label and attestation status as before. Root-motion
    compatibility alone never attests a formula position here (see
    ``dominant_chain_candidates``).
    """
    rows=compress(rows)
    ii_slots=JAZZ_FORMULAS['jazz_ii_dominant_tonic']
    turnaround_slots=JAZZ_FORMULAS['jazz_turnaround']
    for i in range(len(rows)-2):
        a,b,c=rows[i:i+3]
        tonic=c['root_pc']
        if _jazz_slot_label(a,tonic,ii_slots[0]) is None:continue
        dominant_route_name=_jazz_slot_label(b,tonic,ii_slots[1])
        if dominant_route_name is None:continue
        if _jazz_slot_label(c,tonic,ii_slots[2]) is None:continue
        dominant_rel=relative(b,tonic)
        dominant_label='ordinary' if dominant_rel==7 else 'tritone_substitute'
        base={'target_pc':tonic,'dominant_route':dominant_label,'dominant_route_name':dominant_route_name,
              'target_quality':c['quality'],'preparation_quality':a['quality'],'function':'candidate_not_certified',
              'jazz_template':'jazz_ii_dominant_tonic',
              'route_witnesses':[route_witness(dominant_route_name,[a,b,c],tonic,'ii_dominant_arrival',
                basis=('declared_ii_and_dominant_degrees' if dominant_rel==7 else
                       'declared_ii_and_tritone_displaced_dominant_degrees'))],
              'route_attestation_status':'attested_declared' if dominant_rel in (7,1) else 'not_attested'}
        yield dict(base,kind='ii_V_arrival',span_ticks=[a['span_ticks'][0],c['span_ticks'][1]],positions=[a,b,c])
        if i<2:continue
        prev=rows[i-1]
        start=rows[i-2]
        start_label=_jazz_slot_label(start,tonic,turnaround_slots[0])
        if start_label is None:continue
        if _jazz_slot_label(prev,tonic,turnaround_slots[1]) is None:continue
        # VI7/vi or tritone substitute bIII7 before ii; require prior I or iii
        # to distinguish a return formula from a generic applied-dominant chain.
        label='I_vi_ii_V_I' if start_label=='I' else 'iii_vi_ii_V_I'
        sub_label=submediant_label(prev,tonic)
        sub_route='tritone_substitute' if relative(prev,tonic)==3 else prev['quality']
        turnaround_witnesses=list(base['route_witnesses'])
        if sub_label:
            turnaround_witnesses.append(route_witness(sub_label,[start,prev,a,b,c],tonic,
                'turnaround_submediant',
                basis='declared_formula_positions_I_or_iii_vi_or_VI7_or_bIII7_ii_dominant_I'))
        yield dict(base,kind='turnaround_candidate',jazz_template='jazz_turnaround',formula=label,
                   submediant_route=sub_route,submediant_label=sub_label,
                   route_witnesses=turnaround_witnesses,
                   route_attestation_status='attested_declared',
                    span_ticks=[start['span_ticks'][0],c['span_ticks'][1]],
                    positions=[start,prev,a,b,c])


def blues_window(bars,rows):
    """Conservative 12-bar backbone, not a genre detector or exhaustive grid.

    A major/minor tonic candidate must be supported at bars 1, 7 and 11;
    IV at bar 5; V or ii at bar 9. Other chords remain literal.
    """
    if len(bars)!=12:return None
    if any(m['implicit'] for m in bars):return None
    if any(m['signature']!=bars[0]['signature'] for m in bars):return None
    if any(a['span_ticks'][1]!=b['span_ticks'][0] for a,b in zip(bars,bars[1:])):return None
    start,end=bars[0]['span_ticks'][0],bars[-1]['span_ticks'][1]
    if not rows or rows[0]['span_ticks'][0]>start or rows[-1]['span_ticks'][1]<end:return None
    by_bar=[]
    for m in bars:
        x,y=m['span_ticks']
        active=[r for r in rows if r['span_ticks'][0]<y and r['span_ticks'][1]>x]
        if not active:return None
        by_bar.append(active)
    first=by_bar[0][0]
    tonic=first['root_pc']
    def has(index,degree,qualities=None):
        return any(relative(r,tonic)==degree and (qualities is None or r['quality'] in qualities)
                   for r in by_bar[index])
    def matching(index,degree,qualities):
        return [r for r in by_bar[index] if relative(r,tonic)==degree and r['quality'] in qualities]
    family={'major_quality','dominant_quality'} if first['quality'] in ('major_quality','dominant_quality') else {'minor_quality'}
    if first['quality'] not in family:return None
    if not all(has(i,0,family) for i in (0,6,10)) or not has(4,5,{'minor_quality','major_quality','dominant_quality'}):return None
    ninth_routes=[]
    ninth_witnesses=[]
    if has(8,7,{'dominant_quality'}):
        ninth_routes.append('V')
        ninth_witnesses.append(route_witness('V',matching(8,7,{'dominant_quality'}),tonic,'ninth_bar'))
    if has(8,2,{'minor_quality','half_diminished_quality'}):
        ninth_routes.append('ii')
        ninth_witnesses.append(route_witness('ii',matching(8,2,{'minor_quality','half_diminished_quality'}),tonic,'ninth_bar'))
    if has(8,1,{'dominant_quality'}):
        ninth_routes.append('subV')
        ninth_witnesses.append(route_witness('subV',matching(8,1,{'dominant_quality'}),tonic,'ninth_bar',
            basis='declared_bar9_tritone_displaced_dominant_degrees'))
    # Minor blues may approach V from bVI; require actual dominant in bar ten.
    bvi_rows=matching(8,8,{'major_quality','dominant_quality'}) if first['quality']=='minor_quality' else []
    v_rows=matching(9,7,{'dominant_quality'}) if bvi_rows else []
    if bvi_rows and v_rows:
        ninth_routes.append('bVI_to_V')
        ninth_witnesses.append(route_witness('bVI_to_V',bvi_rows+v_rows,tonic,'ninth_to_tenth_bar',
            basis='declared_bar9_bVI_and_bar10_dominant_degrees'))
    if not ninth_routes:return None
    # No silent election: every compatible ninth-bar route keeps its own witness.
    ninth_route_status='competing_routes_preserved' if len(ninth_routes)>1 else 'single_route_attested'
    ninth_attestation={r:('attested_declared' if r in ninth_routes else 'not_attested')
                       for r in ('V','ii','subV','bVI_to_V')}
    # Require a departure from tonic and evidence of a return; IV in bar 10
    # or V in bar 9/10 is compatible, not mandatory in all blues traditions.
    anchor_support = {'bar_5_begins_on_IV':relative(by_bar[4][0],tonic)==5,
        'bar_7_begins_on_I':relative(by_bar[6][0],tonic)==0,
        'bar_9_begins_on_V_or_ii':relative(by_bar[8][0],tonic) in (7,2),
        'bar_9_begins_on_supported_route':relative(by_bar[8][0],tonic) in ({'V':7,'ii':2,'subV':1,'bVI_to_V':8}[r] for r in ninth_routes),
        'bar_11_begins_on_I':relative(by_bar[10][0],tonic)==0,
        'bar_6_retains_IV':has(5,5),'bar_8_retains_I':has(7,0),
        'bar_12_ends_on_dominant':relative(by_bar[-1][-1],tonic)==7 and
            by_bar[-1][-1]['quality']=='dominant_quality'}
    seventh_contexts=[]
    for i,rr in enumerate(by_bar):
        for r in rr:
            degree=relative(r,tonic)
            if r['quality']=='dominant_quality' and degree in (0,5,7):
                slot={0:'I7',5:'IV7',7:'V7'}[degree]
                seventh_contexts.append({'bar':i+1,'relative_pc':degree,
                    'contextual_slot':slot,
                    'route_witness':route_witness(slot,[r],tonic,'dominant_quality_context',
                        basis='declared_dominant_degrees_in_blues_window'),
                    'direction_indices':r['direction_indices']})
    return {'kind':'twelve_bar_blues_backbone_candidate','tonic_pc':tonic,
            'alignment_support':anchor_support,'dominant_quality_contexts':seventh_contexts,
            'tonic_quality_family':'major_or_dominant' if 'major_quality' in family else 'minor',
            'span_ticks':[start,end],'measure_indices':[m['measure_index'] for m in bars],
            'quick_IV':has(1,5),'ninth_bar_routes':ninth_routes,
            'ninth_bar_route_witnesses':ninth_witnesses,'ninth_bar_route_status':ninth_route_status,
            'ninth_bar_attestation':ninth_attestation,'IV_in_bar_ten':has(9,5),
            'V_in_bar_ten':has(9,7,{'dominant_quality'}),
            'bars':[{'measure_index':m['measure_index'],'measure_label':m['measure_label'],
                     'span_ticks':m['span_ticks'],
                     'chords':[dict(r,relative_pc=relative(r,tonic)) for r in rr]}
                    for m,rr in zip(bars,by_bar)],
            'form_and_genre':'not_established'}


def eight_bar_blues_window(bars,rows):
    """Declared eight-bar backbone, distinct from the twelve-bar contract.

    Requires a major/minor tonic family at bar 1, a IV-family entry at bar 3
    or 5, an I-family return at bar 5 or 6, a supported dominant route at
    bar 7 (V, ii, subV, or minor-family bVI with V ending bar 8) and a
    dominant-quality ending in bar 8. V in bar 2 and other placements are
    recorded, not required. The early IV entry follows documented eight-bar
    descriptions; this remains a bounded AnaMu formalization, not a genre
    verdict. Sixteen, nine and other lengths are out of contract here.
    """
    if len(bars)!=8:return None
    if any(m['implicit'] for m in bars):return None
    if any(m['signature']!=bars[0]['signature'] for m in bars):return None
    if any(a['span_ticks'][1]!=b['span_ticks'][0] for a,b in zip(bars,bars[1:])):return None
    start,end=bars[0]['span_ticks'][0],bars[-1]['span_ticks'][1]
    if not rows or rows[0]['span_ticks'][0]>start or rows[-1]['span_ticks'][1]<end:return None
    by_bar=[]
    for m in bars:
        x,y=m['span_ticks']
        active=[r for r in rows if r['span_ticks'][0]<y and r['span_ticks'][1]>x]
        if not active:return None
        by_bar.append(active)
    first=by_bar[0][0]
    tonic=first['root_pc']
    def has(index,degree,qualities=None):
        return any(relative(r,tonic)==degree and (qualities is None or r['quality'] in qualities)
                   for r in by_bar[index])
    def matching(index,degree,qualities):
        return [r for r in by_bar[index] if relative(r,tonic)==degree and r['quality'] in qualities]
    if first['quality'] in ('major_quality','dominant_quality'):
        family={'major_quality','dominant_quality'}
    elif first['quality']=='minor_quality':
        family={'minor_quality'}
    else:return None
    if not has(0,0,family):return None
    fourth_qualities={'minor_quality','major_quality','dominant_quality'}
    fourth_entry_bars=[i+1 for i in (2,4) if has(i,5,fourth_qualities)]
    if not fourth_entry_bars:return None
    return_bars=[i+1 for i in (4,5) if has(i,0,family)]
    if not return_bars:return None
    routes=[]
    route_witnesses=[]
    if has(6,7,{'dominant_quality'}):
        routes.append('V')
        route_witnesses.append(route_witness('V',matching(6,7,{'dominant_quality'}),tonic,'dominant_bar_seven'))
    if has(6,2,{'minor_quality','half_diminished_quality'}):
        routes.append('ii')
        route_witnesses.append(route_witness('ii',matching(6,2,{'minor_quality','half_diminished_quality'}),tonic,'dominant_bar_seven'))
    if has(6,1,{'dominant_quality'}):
        routes.append('subV')
        route_witnesses.append(route_witness('subV',matching(6,1,{'dominant_quality'}),tonic,'dominant_bar_seven',
            basis='declared_bar7_tritone_displaced_dominant_degrees'))
    # Minor blues may approach the ending dominant from bVI at bar 7; require
    # the actual dominant-quality ending in bar 8.
    bvi_rows=matching(6,8,{'major_quality','dominant_quality'}) if first['quality']=='minor_quality' else []
    v_rows=matching(7,7,{'dominant_quality'}) if bvi_rows else []
    if bvi_rows and v_rows:
        routes.append('bVI_to_V')
        route_witnesses.append(route_witness('bVI_to_V',bvi_rows+v_rows,tonic,'dominant_bar_seven_to_eight',
            basis='declared_bar7_bVI_and_final_bar_dominant_degrees'))
    if not routes:return None
    # No silent election: every compatible bar-7 route keeps its own witness.
    dominant_route_status='competing_routes_preserved' if len(routes)>1 else 'single_route_attested'
    dominant_attestation={r:('attested_declared' if r in routes else 'not_attested')
                          for r in ('V','ii','subV','bVI_to_V')}
    last=by_bar[-1][-1]
    ending_route={7:'V',1:'subV'}.get(relative(last,tonic))
    if ending_route is None or last['quality']!='dominant_quality':return None
    ending_witness=route_witness(ending_route,[last],tonic,'ending_bar_eight',
        basis=('declared_final_bar_dominant_degrees' if ending_route=='V' else
               'declared_final_bar_tritone_displaced_dominant_degrees'))
    anchor_support = {'bar_1_begins_on_I':relative(by_bar[0][0],tonic)==0,
        'bar_3_begins_on_IV':relative(by_bar[2][0],tonic)==5,
        'bar_5_begins_on_IV':relative(by_bar[4][0],tonic)==5,
        'bar_5_begins_on_I':relative(by_bar[4][0],tonic)==0,
        'bar_7_begins_on_supported_route':relative(by_bar[6][0],tonic) in ({'V':7,'ii':2,'subV':1,'bVI_to_V':8}[r] for r in routes),
        'bar_8_ends_on_dominant':relative(last,tonic) in (7,1) and last['quality']=='dominant_quality'}
    seventh_contexts=[]
    for i,rr in enumerate(by_bar):
        for r in rr:
            degree=relative(r,tonic)
            if r['quality']=='dominant_quality' and degree in (0,5,7):
                slot={0:'I7',5:'IV7',7:'V7'}[degree]
                seventh_contexts.append({'bar':i+1,'relative_pc':degree,
                    'contextual_slot':slot,
                    'route_witness':route_witness(slot,[r],tonic,'dominant_quality_context',
                        basis='declared_dominant_degrees_in_eight_bar_window'),
                    'direction_indices':r['direction_indices']})
    return {'kind':'eight_bar_blues_backbone_candidate','tonic_pc':tonic,
            'alignment_support':anchor_support,'dominant_quality_contexts':seventh_contexts,
            'tonic_quality_family':'major_or_dominant' if 'major_quality' in family else 'minor',
            'span_ticks':[start,end],'measure_indices':[m['measure_index'] for m in bars],
            'IV_entry_bars':fourth_entry_bars,'I_return_bars':return_bars,
            'V_in_bar_two':has(1,7,{'dominant_quality'}),
            'dominant_bar_routes':routes,
            'dominant_bar_route_witnesses':route_witnesses,'dominant_bar_route_status':dominant_route_status,
            'dominant_bar_attestation':dominant_attestation,
            'ending_dominant_route':ending_route,
            'ending_dominant_route_witness':ending_witness,
            'ending_attestation':'attested_declared',
            'bars':[{'measure_index':m['measure_index'],'measure_label':m['measure_label'],
                     'span_ticks':m['span_ticks'],
                     'chords':[dict(r,relative_pc=relative(r,tonic)) for r in rr]}
                    for m,rr in zip(bars,by_bar)],
            'form_and_genre':'not_established'}


def cyclic_return_candidates(rows):
    """Compare a written ending to the actual first chord, conditionally on repeat.

    No repeat or additional sounding event is asserted. The projected endpoint
    is only used to evaluate the same local relation as an internal turnaround.
    """
    if not rows:return
    start=rows[0]
    end=rows[-1]['span_ticks'][1]
    if rows[-1]['root_pc']==start['root_pc'] and rows[-1]['quality']==start['quality']:
        return
    endpoint=dict(start,span_ticks=[end,end],direction_indices=list(start['direction_indices']))
    for r in turnaround_candidates(rows+[endpoint]):
        if r['positions'][-1]['span_ticks']!=[end,end]:continue
        # The final position refers to an actual earlier declaration, not a
        # declaration at the projected end.
        positions=r['positions'][:-1]
        yield dict(r,kind='cyclic_'+r['kind'],positions=positions,
                   conditional_repeat_target=start,span_ticks=[positions[0]['span_ticks'][0],end],
                   repeat_performed='not_established')


def _tail_start_family(target):
    """Quality family of a written tail start relative to the first symbol.

    Major/minor first chords keep their decoded quality; a dominant-quality
    first chord is a blues I7 reference, whose family is major/dominant:
    a start must stay dominant or major, never silently become a tonic
    major triad or a minor chord.
    """
    if target['quality']=='major_quality':return {'major_quality'}
    if target['quality']=='minor_quality':return {'minor_quality'}
    if target['quality']=='dominant_quality':return {'dominant_quality','major_quality'}
    return set()


def _tail_candidate(target,start,tail,family_id,route,route_name,basis,tonic):
    return {'kind':'cyclic_terminal_tail_candidate','target_pc':tonic,
            'target_quality':target['quality'],'dominant_route':route,
            'dominant_route_name':route_name,'tail_length':len(tail),
            'tail_family':family_id,
            'route_witnesses':[route_witness(route_name,[start]+tail,tonic,
                'cyclic_terminal_tail',basis=basis)],
            'route_attestation_status':'attested_declared','positions':[start]+tail,
            'span_ticks':[start['span_ticks'][0],tail[-1]['span_ticks'][1]],
            'conditional_repeat_target':target,'repeat_performed':'not_established',
            'function':'candidate_not_certified'}


def _tail_rel(row,tonic):
    return (row['root_pc']-tonic)%12


def cyclic_terminal_tail_candidates(rows):
    """Short written tails after a local tonic, conditional on the first chord.

    A final dominant alone or a ii–V may serve as a turnaround. Require
    a witnessed tonic before the tail; do not treat every last V as one.

    Extended families (chantier 25, attested JHT tails): the start keeps the
    root of the first real symbol and stays in its quality family (a
    dominant-quality first chord counts as a blues I7 reference). Beyond
    the original V / ii–V / (vi|VI7|bIII7)–ii–V shapes, a written tail may
    carry a diminished prefix before ii, a bVI prefix before a final V, a
    VI7|vi prefix before a dominant-quality ii, a bVI/bVII approach before
    a final V, and a major-quality bIII–bVI–subV chain or a lone major
    subV ending. The target is always the first real symbol; no projected
    resolution event is added and repeat stays ``not_established``. Shapes
    already covered by the original families are yielded once, with the
    original family id, so prior witnesses are unchanged.

    Further bounded families (chantier 39, repeated JHT tails): a lone
    suspended-fourth final on the dominant root (``suspended_V``), a lone
    dominant-quality final on bVII or on IV, and a lone predominant-quality
    final on ii (``ii_final``), each after a start that keeps the root of
    the first real symbol in its quality family; plus a major-quality
    tonic-root start before ii--V/subV when the first real symbol is
    minor-quality (``major_start_ii_V``). Each family was required to recur
    on at least three distinct pinned-corpus charts before admission;
    singleton tails stay uncovered rather than becoming families. The
    target is still seq[0]; no tonic is re-elected from the annotated
    terminal chord and no projected resolution event is added.
    """
    seq=compress(rows)
    if len(seq)<2:return
    target=seq[0]
    final=seq[-1]
    tonic=target['root_pc']
    start_family=_tail_start_family(target)
    if not start_family:return
    # Original gate: a non-tonic-kind first chord only counts when it is a
    # dominant-quality blues reference; other kinds still abstain.
    if target['kind'] not in TONIC_KINDS and target['quality']!='dominant_quality':return
    final_rel=_tail_rel(final,tonic)
    final_is_dom=final['quality']=='dominant_quality' and final_rel in (7,1)
    final_is_major_subv=final['quality']=='major_quality' and final_rel==1
    final_is_suspended_v=final_rel==7 and final['kind']=='suspended-fourth'
    final_is_bvii_dom=final_rel==10 and final['quality']=='dominant_quality'
    final_is_iv_dom=final_rel==5 and final['quality']=='dominant_quality'
    final_is_ii_final=(final_rel==2 and
        final['quality'] in ('minor_quality','half_diminished_quality'))
    if not (final_is_dom or final_is_major_subv or final_is_suspended_v or
            final_is_bvii_dom or final_is_iv_dom or final_is_ii_final):return
    route='ordinary' if final_rel==7 else 'tritone_substitute'
    route_name='V' if final_rel==7 else 'subV'
    dom_basis=('declared_written_tonic_tail_dominant_degrees' if route=='ordinary' else
               'declared_written_tonic_tail_tritone_displaced_dominant_degrees')
    for size in (1,2,3):
        if len(seq)<=size:continue
        start=seq[-size-1]
        tail=seq[-size:]
        if start['root_pc']!=tonic:continue
        cross_major_start_ii=(size==2 and final_is_dom and
            target['quality']=='minor_quality' and start['quality']=='major_quality')
        if start['quality'] not in start_family and not cross_major_start_ii:continue
        rel0=_tail_rel(tail[0],tonic)
        if size==1 and final_is_suspended_v:
            yield _tail_candidate(target,start,tail,'suspended_V','ordinary','V',
                'declared_written_tonic_tail_suspended_fourth_dominant_root_degrees',tonic)
            continue
        if size==1 and final_is_bvii_dom:
            yield _tail_candidate(target,start,tail,'bVII_dominant_final',
                'bVII_dominant_quality','bVII7',
                'declared_written_tonic_tail_bVII_dominant_degrees',tonic)
            continue
        if size==1 and final_is_iv_dom:
            yield _tail_candidate(target,start,tail,'IV_dominant_final',
                'IV_dominant_quality','IV7',
                'declared_written_tonic_tail_IV_dominant_degrees',tonic)
            continue
        if size==1 and final_is_ii_final:
            yield _tail_candidate(target,start,tail,'ii_final',
                'predominant_quality_final','ii',
                'declared_written_tonic_tail_predominant_quality_degrees',tonic)
            continue
        if final_is_dom:
            if size==1:
                # Original family only under the original exact-quality start.
                if start['quality']!=target['quality']:continue
                yield _tail_candidate(target,start,tail,'original_V',route,route_name,dom_basis,tonic)
                continue
            if size==2:
                pred=tail[0]
                if _tail_rel(pred,tonic)==2 and pred['quality'] in ('minor_quality','half_diminished_quality'):
                    if cross_major_start_ii:
                        yield _tail_candidate(target,start,tail,'major_start_ii_V',route,route_name,
                            'declared_written_tonic_tail_major_quality_start_and_dominant_degrees',tonic)
                        continue
                    if start['quality']!=target['quality']:continue
                    yield _tail_candidate(target,start,tail,'original_ii_V',route,route_name,dom_basis,tonic)
                    continue
                if not cross_major_start_ii and final_rel==7 and _tail_rel(pred,tonic)==8 and pred['quality'] in ('major_quality','dominant_quality'):
                    yield _tail_candidate(target,start,tail,'bVI_V',route,route_name,
                        'declared_written_tonic_tail_bVI_and_final_dominant_degrees',tonic)
                    continue
                continue
            # size == 3; tail = [prefix, predom, final]
            prefix,predom=tail[0],tail[1]
            prefix_rel=_tail_rel(prefix,tonic)
            predom_rel=_tail_rel(predom,tonic)
            is_original_ii=predom_rel==2 and predom['quality'] in ('minor_quality','half_diminished_quality')
            if is_original_ii and ((prefix_rel==9 and prefix['quality'] in ('minor_quality','dominant_quality')) or
                                   (prefix_rel==3 and prefix['quality']=='dominant_quality')):
                if start['quality']!=target['quality']:continue
                yield _tail_candidate(target,start,tail,'original_prefix_ii_V',route,route_name,dom_basis,tonic)
                continue
            if predom_rel==2 and prefix['quality']=='diminished_quality' and prefix_rel in (1,3):
                yield _tail_candidate(target,start,tail,'dim_prefix_ii_V',route,route_name,
                    'declared_written_tonic_tail_diminished_prefix_and_dominant_degrees',tonic)
                continue
            if prefix_rel==9 and prefix['quality'] in ('minor_quality','dominant_quality') and predom_rel==2 and predom['quality']=='dominant_quality':
                yield _tail_candidate(target,start,tail,'prefix_dominant_ii_V',route,route_name,
                    'declared_written_tonic_tail_prefix_and_dominant_quality_predominant_degrees',tonic)
                continue
            if final_rel==7 and predom_rel in (8,10) and predom['quality'] in ('major_quality','dominant_quality','minor_quality'):
                yield _tail_candidate(target,start,tail,'approach_chain_V',route,route_name,
                    'declared_written_tonic_tail_bVI_or_bVII_approach_and_final_dominant_degrees',tonic)
                continue
            continue
        # Major-quality final: only the attested subV-major endings.
        if not final_is_major_subv:continue
        if size==1:
            yield _tail_candidate(target,start,tail,'major_subV',route,route_name,
                'declared_written_tonic_tail_major_quality_subV_degrees',tonic)
            continue
        if size==3:
            prefix,predom=tail[0],tail[1]
            if (_tail_rel(prefix,tonic)==3 and prefix['quality']=='major_quality' and
                _tail_rel(predom,tonic)==8 and predom['quality']=='major_quality'):
                yield _tail_candidate(target,start,tail,'major_bIII_bVI_subV',route,route_name,
                    'declared_written_tonic_tail_major_bIII_bVI_and_subV_degrees',tonic)
                continue
        continue


def dominant_destination_route(a,b):
    """Shared root/quality relation; no asserted resolution of actual voices."""
    if a['quality']!='dominant_quality':return None
    return {5:'ordinary',11:'tritone_substitute'}.get((b['root_pc']-a['root_pc'])%12)


def dominant_chain_candidates(rows):
    """Actual adjacent dominant destinations, retaining ordinary/subV alternatives."""
    rows=compress(rows)
    for i in range(len(rows)-1):
        a,b=rows[i:i+2]
        route=dominant_destination_route(a,b)
        if not route:continue
        route_name='ordinary' if route=='ordinary' else 'subV'
        yield {'kind':'declared_dominant_destination','target_pc':b['root_pc'],
               'target_quality':b['quality'],'dominant_route':route,'dominant_route_name':route_name,
               'route_witnesses':[route_witness(route_name,[a,b],b['root_pc'],'dominant_destination',
                   basis=('declared_dominant_and_destination_degrees' if route=='ordinary' else
                          'declared_dominant_and_tritone_displaced_destination_degrees'))],
               'route_attestation_status':'attested_declared',
               'span_ticks':[a['span_ticks'][0],b['span_ticks'][1]],
               'positions':[a,b],'guide_pc_classes':sorted((a['root_pc']+x)%12 for x in (4,10)),
               'function':'candidate_not_certified'}
        if i==0:continue
        p=rows[i-1]
        preceding_route=dominant_destination_route(p,a)
        if not preceding_route:continue
        yield {'kind':'declared_dominant_chain','target_pc':b['root_pc'],
               'target_quality':b['quality'],'dominant_route':route,
               'dominant_route_name':('ordinary' if route=='ordinary' else 'subV'),
               'preceding_route':preceding_route,
               'preceding_route_name':('ordinary' if preceding_route=='ordinary' else 'subV'),
               'route_witnesses':[route_witness('ordinary' if route=='ordinary' else 'subV',[p,a,b],b['root_pc'],
                   'declared_dominant_chain',
                   basis='declared_adjacent_dominant_degrees_root_motion_only_not_intentional_substitution',
                   attestation='compatible_only_not_attested'),
                   route_witness('ordinary' if preceding_route=='ordinary' else 'subV',[p,a],a['root_pc'],
                   'preceding_dominant_destination_in_chain',
                   basis='declared_adjacent_dominant_degrees_root_motion_only_not_intentional_substitution',
                   attestation='compatible_only_not_attested')],
               'route_attestation_status':'compatible_only_not_attested',
               'span_ticks':[p['span_ticks'][0],b['span_ticks'][1]],
               'positions':[p,a,b],'function':'candidate_not_certified'}


def _pairing_declaration(pairing, declared):
    """Effective pairing status, stated instead of assumed.

    ``pairing`` is a caller declaration distinguishing an adjacent
    same-work recurrence (``adjacent_same_work``), two independently
    sourced versions of one grid explicitly paired by the caller
    (``independent_paired_versions`` with a ``pairing_id``/``basis``),
    or an exact per-mode window pairing supplied directly
    (``declared_pairing``).  Anything else abstains explicitly:
    windows are never matched by title, transpose, or the engine.
    """
    if isinstance(pairing, dict):
        mode = pairing.get('pairing_mode')
    elif pairing is None:
        mode = None
    else:
        mode = pairing
    if mode in ('adjacent_same_work', 'independent_paired_versions', 'declared_pairing'):
        return {'status': 'declared_pairing', 'pairing_mode': mode,
                'pairing_id': (pairing.get('pairing_id') if isinstance(pairing, dict) else None),
                'basis': (pairing.get('basis') if isinstance(pairing, dict) else None)}
    if declared:
        return {'status': 'declared_pairing', 'pairing_mode': 'declared_pairing',
                'pairing_id': (pairing.get('pairing_id') if isinstance(pairing, dict) else None),
                'basis': (pairing.get('basis') if isinstance(pairing, dict) else None)}
    return {'status': 'not_declared', 'pairing_mode': mode,
            'identity_basis': 'not_established'}


def _bar_profile(bar):
    start, end = bar['span_ticks']
    return [{'relative_pc': r['relative_pc'], 'quality': r['quality'],
             'degrees': r['degree_coordinates'],
             'relative_span': [(max(start, r['span_ticks'][0]) - start) / (end - start),
                               (min(end, r['span_ticks'][1]) - start) / (end - start)],
             'direction_indices': r['direction_indices']} for r in bar['chords']]


def _bar_signature(profile):
    return [(r['relative_pc'], r['quality'], r['degrees'], r['relative_span'])
            for r in profile]


def _classify_bar_pair(left, right):
    """Classify one homologous bar pair; the three contracts stay separate."""
    same_rhythm = _bar_signature(left) == _bar_signature(right)
    anchor = [(r['relative_pc'], r['quality'], r['degrees']) for r in left]
    anchor_r = [(r['relative_pc'], r['quality'], r['degrees']) for r in right]
    if same_rhythm and anchor == anchor_r:
        return ('unchanged', 'identical_relative_pc_quality_degrees_and_relative_spans')
    if anchor == anchor_r:
        return ('transformed_harmonic_rhythm_only',
                'same_relative_pc_quality_degrees_different_relative_spans')
    if len(left) == len(right) and all(
            a['relative_span'] == b['relative_span'] for a, b in zip(left, right)) \
            and any(a['relative_pc'] != b['relative_pc'] or a['quality'] != b['quality']
                    for a, b in zip(left, right)):
        return ('transformed_root_or_quality',
                'same_relative_spans_different_relative_pc_or_quality')
    return ('transformed_root_or_quality',
            'different_relative_pc_quality_or_degree_structure')


def compare_blues_windows(a, b, pairing=None, transpose_mode=None, declared_pairing=None):
    """Compare homologous written bars, not an asserted common composition.

    Adjacent same-work calls keep the historical ``span_ticks``/counts
    contract.  The pairing is a declared, revisable input: two
    independent versions explicitly paired by the caller, with an
    explicit relative transposition (``transpose_mode='relative_to_first``
    by default, or ``None`` for absolute pitch-space comparison), are
    compared mode by mode -- 12-bar with 12-bar, 8-bar with 8-bar --
    while the common compositional intent stays ``not_established``.
    A missing bar on either side yields a named partial comparison
    (``partial_missing_bar``) rather than an assumed identity.
    """
    a_bars, b_bars = a['bars'], b['bars']
    a_mode, b_mode = a.get('kind'), b.get('kind')
    if transpose_mode is None:
        transpose_mode = 'relative_to_first'
    n_a, n_b = len(a_bars), len(b_bars)
    n = max(n_a, n_b)
    pairing_state = _pairing_declaration(pairing, declared_pairing is not None)
    missing = []
    classifications = []
    changed = []
    for i in range(n):
        left = _bar_profile(a_bars[i]) if i < n_a else None
        right = _bar_profile(b_bars[i]) if i < n_b else None
        row = {'bar': i + 1, 'first_present': left is not None,
               'second_present': right is not None, 'first': left, 'second': right}
        if left is None or right is None:
            if left is None:
                missing.append({'bar': i + 1, 'missing_side': 'first',
                                'missing_measure_index': (a['measure_indices'][i]
                                    if i < len(a.get('measure_indices', [])) else None)})
            if right is None:
                missing.append({'bar': i + 1, 'missing_side': 'second',
                                'missing_measure_index': (b['measure_indices'][i]
                                    if i < len(b.get('measure_indices', [])) else None)})
            row['classification'] = 'partial_missing_bar'
            row['classification_basis'] = 'missing_bar_on_one_side'
            classifications.append(row)
            changed.append(row)
            continue
        cls, basis = _classify_bar_pair(left, right)
        row['classification'] = cls
        row['classification_basis'] = basis
        classifications.append(row)
        if _bar_signature(left) != _bar_signature(right):
            changed.append(row)
    by_mode = {}
    for mode in ('twelve_bar_blues_backbone_candidate',
                 'eight_bar_blues_backbone_candidate'):
        by_mode[mode] = (mode == a_mode and mode == b_mode)
    unchanged = sum(1 for c in classifications if c['classification'] == 'unchanged')
    return {'kind': 'blues_grid_variant_comparison', 'target_pc': b['tonic_pc'],
            'span_ticks': [a['span_ticks'][0], b['span_ticks'][1]],
            'first_measure_indices': a['measure_indices'],
            'second_measure_indices': b['measure_indices'],
            'tonic_displacement_pc': (b['tonic_pc'] - a['tonic_pc']) % 12,
            'changed_bars': changed, 'unchanged_bar_count': unchanged,
            'first_window_kind': a_mode, 'second_window_kind': b_mode,
            'paired_windows': bool(by_mode.get(a_mode) and by_mode.get(b_mode)),
            'window_modes': dict(by_mode),
            'bar_classifications': classifications,
            'counts': dict(Counter(c['classification'] for c in classifications)),
            'missing_bars': missing,
            'comparison_scope': ('partial_missing_bar' if missing else 'complete'),
            'comparison_complete': not missing,
            'expanded_measure_count': n,
            'transpose_mode': transpose_mode,
            'pairing': pairing_state,
            'same_compositional_intent': 'not_established'}


# ---------------------------------------------------------------------------
# Paired predicted-hierarchy confrontation: the declared-pairing contract
# above applied to the predicted trees of two explicitly paired versions,
# not only to blues windows.  Homologous extents are classified with the
# same four names as the bar contract; nothing about a common intent is
# deduced.
# ---------------------------------------------------------------------------

def _span_profile(rows, span, tonic_pc, transpose_mode):
    """Relative profile of one row sequence over a span (start, end).

    Profiles are relative to a caller-declared tonic, or absolute when
    ``transpose_mode='absolute'``.  Relative spans are normalized by the
    total span ticks, never by a printed measure.
    """
    start, end = span
    total = end - start
    profile = []
    for row in rows[start:end]:
        rel_pc = ((row['root_pc'] - tonic_pc) % 12
                  if transpose_mode != 'absolute' else row['root_pc'])
        degrees = [list(d) for d in row.get('degree_coordinates') or []]
        profile.append({
            'relative_pc': rel_pc,
            'root_pc': row['root_pc'],
            'quality': row.get('quality'),
            'kind': row.get('kind'),
            'degrees': degrees,
            'relative_span': [(row['span_ticks'][0] - start) / total,
                              (row['span_ticks'][1] - start) / total],
            'direction_indices': list(row.get('direction_indices') or [])})
    return profile


def _span_signature(profile):
    return [(r['relative_pc'], r['quality'], r['degrees'], r['relative_span'])
            for r in profile]


def _classify_span_pair(left_profile, right_profile):
    """Classify one homologous extent pair; shared with the bar contract."""
    same_rhythm = _span_signature(left_profile) == _span_signature(right_profile)
    anchor = [(r['relative_pc'], r['quality'], r['degrees']) for r in left_profile]
    anchor_r = [(r['relative_pc'], r['quality'], r['degrees']) for r in right_profile]
    if same_rhythm and anchor == anchor_r:
        return ('unchanged', 'identical_relative_pc_quality_degrees_and_relative_spans')
    if anchor == anchor_r:
        return ('transformed_harmonic_rhythm_only',
                'same_relative_pc_quality_degrees_different_relative_spans')
    if len(left_profile) == len(right_profile) and all(
            a['relative_span'] == b['relative_span']
            for a, b in zip(left_profile, right_profile)) \
            and any(a['relative_pc'] != b['relative_pc'] or a['quality'] != b['quality']
                    for a, b in zip(left_profile, right_profile)):
        return ('transformed_root_or_quality',
                'same_relative_spans_different_relative_pc_or_quality')
    return ('transformed_root_or_quality',
            'different_relative_pc_quality_or_degree_structure')


def _tree_extents(tree):
    """Predicted constituent extents of a hierarchy tree, root included."""
    if not tree or not tree.get('children'):
        return {}
    extents = {}
    for child in tree['children']:
        extents.update(_tree_extents(child))
    span = tuple(tree['span_indices'])
    extents[span] = {'head_index': tree['head_index'],
                     'head_direction_indices': tree.get('head_direction_indices'),
                     'relation': tree.get('relation'),
                     'head_root_pc': tree.get('head_root_pc'),
                     'head_quality': tree.get('head_quality'),
                     'score': tree.get('score')}
    return extents


def compare_paired_hierarchies(rows_a, rows_b, pairing=None, *,
                               transpose_mode=None, declared_pairing=None,
                               tree_a=None, tree_b=None,
                               reference_spans_a=None, reference_spans_b=None,
                               family_a='predicted_tree', family_b='predicted_tree'):
    """Compare two explicitly paired versions' predicted hierarchies.

    Declared pairing only: without one the status stays ``not_declared``
    with ``identity_basis='not_established'`` and common intent is never
    established, in every case.  Each homologous extent (span indices,
    compared in the union of internal extents of both trees and, in the
    JHT comparator, of the reference constituents) receives exactly one
    of the shared classifications ``unchanged``,
    ``transformed_root_or_quality``, ``transformed_harmonic_rhythm_only``
    or ``partial_missing_bar`` (an extent whose symbols are absent on one
    side).  ``transpose_mode='relative_to_first'`` (default) compares
    profiles relative to each version's first root; ``'absolute'``
    compares pitch classes as written.  Predicted extents stay in
    ``predicted_tree`` and reference constituents in ``reference``;
    family counters are never merged across the complete/open/projected
    families by the caller.
    """
    a_rows = list(rows_a or [])
    b_rows = list(rows_b or [])
    if transpose_mode is None:
        transpose_mode = 'relative_to_first'
    pairing_state = _pairing_declaration(pairing, declared_pairing is not None)
    tonic_a = a_rows[0]['root_pc'] if a_rows else 0
    tonic_b = b_rows[0]['root_pc'] if b_rows else 0
    exp_a = _tree_extents(tree_a) if tree_a else {}
    exp_b = _tree_extents(tree_b) if tree_b else {}
    # Span union keeps the two classification sources separate: predicted
    # extents are classified by their own subtree presence; reference
    # constituents are only ever recorded as spans elsewhere.
    all_spans = sorted(set(exp_a) | set(exp_b))
    classifications = []
    missing = []
    for span in all_spans:
        left = _span_profile(a_rows, span, tonic_a, transpose_mode)
        right = _span_profile(b_rows, span, tonic_b, transpose_mode)
        row = {'span_indices': list(span),
               'first_head_index': (exp_a.get(span) or {}).get('head_index'),
               'second_head_index': (exp_b.get(span) or {}).get('head_index'),
               'first_present': span in exp_a,
               'second_present': span in exp_b,
               'first': left, 'second': right}
        if not left or not right:
            if not left:
                missing.append({'span_indices': list(span), 'missing_side': 'first'})
            if not right:
                missing.append({'span_indices': list(span), 'missing_side': 'second'})
            row['classification'] = 'partial_missing_bar'
            row['classification_basis'] = 'missing_symbols_on_one_side'
            classifications.append(row)
            continue
        cls, basis = _classify_span_pair(left, right)
        row['classification'] = cls
        row['classification_basis'] = basis
        classifications.append(row)
    changed = [c for c in classifications
               if c['classification'] != 'unchanged']
    unchanged = sum(1 for c in classifications if c['classification'] == 'unchanged')
    return {'kind': 'paired_hierarchy_comparison',
            'pairing': pairing_state,
            'same_compositional_intent': 'not_established',
            'transpose_mode': transpose_mode,
            'first_family': family_a, 'second_family': family_b,
            'first_symbol_count': len(a_rows), 'second_symbol_count': len(b_rows),
            'tonic_displacement_pc': (tonic_b - tonic_a) % 12,
            'extent_classifications': classifications,
            'changed_extents': changed,
            'unchanged_extent_count': unchanged,
            'counts': dict(Counter(c['classification'] for c in classifications)),
            'missing_extents': missing,
            'comparison_scope': ('partial_missing_bar' if missing else 'complete'),
            'comparison_complete': not missing,
            'expanded_extent_count': len(all_spans)}


def _boundary_tick(value):
    if isinstance(value, Fraction) and value.denominator == 1:
        return int(value)
    return value


def declared_formal_boundaries(score, formal_boundaries=()):
    """Explicit formal boundaries only; container ends are never promoted.

    Sources: caller-supplied ticks/markers, score section markers, rehearsal
    marks and navigation sound commands in directions, sound declarations,
    and explicit heavy/repeat barlines when the grid contract carries them.
    Free-text words without a sound command are not boundaries, matching the
    navigation reader's refusal to promote visual symbols alone.
    """
    rows = []

    def add(tick, kind, source, label=None):
        if tick is None:
            return
        rows.append({'tick': _boundary_tick(tick), 'kind': kind,
                     'source': source, 'label': label})

    for item in formal_boundaries or ():
        if isinstance(item, dict):
            add(item.get('tick'), item.get('kind') or 'caller_declared',
                item.get('source') or 'formal_boundaries_argument',
                item.get('label'))
        else:
            add(item, 'caller_declared', 'formal_boundaries_argument')
    for row in (score or {}).get('section_markers') or []:
        if isinstance(row, dict):
            add(row.get('tick'), 'section_marker', 'score.section_markers',
                row.get('label'))
    for direction in (score or {}).get('directions') or []:
        for label in direction.get('rehearsals') or []:
            add(direction.get('tick'), 'rehearsal_mark',
                'score.directions.rehearsals', label)
        for command in direction.get('sound_commands') or []:
            if not isinstance(command, dict):
                continue
            for key in NAVIGATION_SOUND_KEYS:
                if key in command:
                    add(direction.get('tick'), 'navigation_sound_' + key,
                        'score.directions.sound_commands', command.get(key))
    for declaration in (score or {}).get('sound_declarations') or []:
        attributes = declaration.get('attributes') or {}
        for key in NAVIGATION_SOUND_KEYS:
            if key in attributes:
                add(declaration.get('tick'), 'navigation_sound_' + key,
                    'score.sound_declarations', attributes.get(key))
    for barline in (score or {}).get('explicit_barlines') or []:
        style = barline.get('bar_style')
        xml = barline.get('xml') or ''
        if style in DECLARED_BAR_STYLES or '<repeat' in xml:
            kind = 'repeat_barline' if '<repeat' in xml else 'declared_barline'
            add(barline.get('tick'), kind, 'score.explicit_barlines', style)
    seen = set()
    unique = []
    for row in rows:
        key = (row['tick'], row['kind'], row['source'], row['label'])
        if key in seen:
            continue
        seen.add(key)
        unique.append(row)
    def sort_key(row):
        tick = row['tick']
        numeric = tick if isinstance(tick, (int, Fraction)) else None
        return (0, numeric, row['kind'], row['source']) if numeric is not None else (1, str(tick), row['kind'], row['source'])
    return sorted(unique, key=sort_key)


def declared_midi_formal_boundaries(features, formal_boundary_ticks=()):
    """Declared formal boundaries for the MIDI route, in MIDI ticks.

    Sources of a *declared* boundary on this route only:

    * caller-supplied ticks (dict rows with ``tick``, or bare ticks) --
      the same explicit declaration the written route accepts through
      ``declared_formal_boundaries`` and ``tonal_region_paths``;
    * explicit MIDI ``marker`` meta-events carried in
      ``features['text_events']`` -- the SMF marker meta event is a
      declared navigation point, unlike free ``text``/``lyrics`` events,
      ``key_signature`` events or ``time_signature`` events (meter grid
      anchors, not formal boundaries), so those are never promoted;
    * explicit ``section_markers`` rows already carried by the caller in
      ``features['section_markers']`` when present.

    Container ends (``0`` / ``end_tick``), measure starts derived merely
    from a declared signature, and any span produced by
    ``formal_observations`` (attack-profile measures anchored at a
    signature) are never promoted: a signature alone declares a grid,
    not a chorus boundary, and an explicit signature anchor already
    consumed as a grid start does not become a formal boundary either.
    Without an explicit declared signature the route abstains and
    returns no rows, so windows stay limited rather than matched
    against a fabricated boundary.
    """
    rows = []

    def add(tick, kind, source, label=None):
        if tick is None:
            return
        rows.append({'tick': _boundary_tick(tick), 'kind': kind,
                     'source': source, 'label': label})

    for item in formal_boundary_ticks or ():
        if isinstance(item, dict):
            add(item.get('tick'), item.get('kind') or 'caller_declared',
                item.get('source') or 'formal_boundary_ticks_argument',
                item.get('label'))
        else:
            add(item, 'caller_declared', 'formal_boundary_ticks_argument')
    for event in (features or {}).get('text_events') or []:
        if isinstance(event, dict) and event.get('type') == 'marker':
            add(event.get('tick'), 'midi_marker', 'features.text_events.marker',
                event.get('event_id'))
    for row in (features or {}).get('section_markers') or []:
        if isinstance(row, dict):
            add(row.get('tick'), 'section_marker', 'features.section_markers',
                row.get('label'))
    seen = set()
    unique = []
    for row in rows:
        key = (row['tick'], row['kind'], row['source'], row['label'])
        if key in seen:
            continue
        seen.add(key)
        unique.append(row)

    def sort_key(row):
        tick = row['tick']
        numeric = tick if isinstance(tick, (int, Fraction)) else None
        return (0, numeric, row['kind'], row['source']) if numeric is not None else (1, str(tick), row['kind'], row['source'])
    return sorted(unique, key=sort_key)


def formal_boundary_alignment(span_ticks, boundaries):
    """Exact endpoint coincidence with declared boundaries; insides stay listed."""
    start, end = span_ticks
    at_start = [b for b in boundaries if b['tick'] == start]
    at_end = [b for b in boundaries if b['tick'] == end]
    inside = [b['tick'] for b in boundaries if start < b['tick'] < end]
    if at_start and at_end:
        classification = 'declared_both_ends'
    elif at_start:
        classification = 'declared_start'
    elif at_end:
        classification = 'declared_end'
    else:
        classification = 'none'
    return {'classification': classification, 'at_start': at_start,
            'at_end': at_end, 'inside_ticks': inside}


def jazz_idiom_context(score,symbols,source='declared_written_harmony',formal_boundaries=(),paired_windows=None):
    result=[]
    boundaries=declared_formal_boundaries(score,formal_boundaries)
    lookup={s['direction_index']:s for s in symbols}
    measures=score['measures']
    for (part,staff),rows in normalized_scopes(symbols,score['end_tick']):
        scope={'part':part,'staff':staff,'source':source}
        result.extend(dict(r,**scope) for r in turnaround_candidates(rows))
        result.extend(dict(r,**scope) for r in dominant_chain_candidates(rows))
        if rows[0]['span_ticks'][0]==0 and rows[-1]['span_ticks'][1]==score['end_tick']:
            result.extend(dict(r,**scope) for r in cyclic_return_candidates(rows))
            result.extend(dict(r,**scope) for r in cyclic_terminal_tail_candidates(rows))
        # Candidate windows may overlap; do not pick a chorus boundary by fiat.
        # The eight-bar contract is declared separately and never rewrites a
        # twelve-bar candidate; both competences keep their own spans.
        relevant=[m for m in measures if rows[0]['span_ticks'][0]<=m['span_ticks'][0]
                  and m['span_ticks'][1]<=rows[-1]['span_ticks'][1]]
        windows=[]
        for i in range(len(relevant)-11):
            b=blues_window(relevant[i:i+12],rows)
            if b:windows.append(b)
        for i in range(len(relevant)-7):
            b=eight_bar_blues_window(relevant[i:i+8],rows)
            if b:windows.append(b)
        # Written note gates stay on the written axis: they are score spans,
        # never promoted to played durations or trajectories.
        written_notes={n['id']:n for n in (score or {}).get('notes') or []}
        for b in windows:
            # Three axes are reported separately for every b3/b5/b7 class:
            # the written class relative to the candidate tonic, its chordal
            # status under the actually active declared symbol, and its
            # expressive observation. This score route carries no linked
            # played trajectory (no pitch bend, performed gate or velocity,
            # and no score/MIDI time alignment), so the expressive axis
            # stays explicitly unknown; no blue-note intonation verdict is
            # derived from the written 12-TET pitch class alone.
            t,u=b['span_ticks']; seen={}
            for row in rows:
                if row['span_ticks'][0]>=u or row['span_ticks'][1]<=t:continue
                for j in row['direction_indices']:
                    for f in lookup[j]['frame_comparisons']:
                        if f['span_ticks'][0]>=u or f['span_ticks'][1]<=t:continue
                        for n in f['notes']:
                            pc=(n['written_pitch']['key']-b['tonic_pc'])%12
                            if pc in (3,6,10):
                                key=(n['note_id'],j)
                                src=written_notes.get(n['note_id']) or {}
                                onset,release=src.get('onset_tick'),src.get('release_tick')
                                written_gate=(release-onset if isinstance(onset,int)
                                              and isinstance(release,int) and release>onset else None)
                                seen[key]={'note_id':n['note_id'],'direction_index':j,
                                    'written_class':{'label':{3:'b3',6:'b5',10:'b7'}[pc],
                                        'relative_pc':pc,'tonic_pc':b['tonic_pc'],
                                        'written_pitch':n['written_pitch'],
                                        'written_gate_ticks':written_gate,
                                        'gate_is_written_span_not_performed':True},
                                    'chordal_status':{'symbol_membership':n['status'],
                                        'direction_index':j,'active_symbol_span_ticks':f['span_ticks']},
                                    'expressive_observation':{
                                        'status':'unknown_no_played_trajectory_linked_to_written_note',
                                        'pitch_bend':None,'trajectory':None,
                                        'performed_gate_ticks':None,'velocity':None,
                                        'velocity_status':'unknown_not_in_score_route',
                                        'blue_note_intonation':'not_established',
                                        'perceived_intonation':'unknown_requires_audio_evidence',
                                        'basis':('written 12-TET pitch class only; no linked MIDI '
                                                 'pitch bend, performed duration/velocity or audio '
                                                 'trajectory in this route, and no score/MIDI alignment '
                                                 'is assumed')},
                                    'relative_pc':pc,'written_pitch':n['written_pitch'],
                                    'symbol_membership':n['status'],'span_ticks':f['span_ticks']}
            alignment=formal_boundary_alignment(b['span_ticks'],boundaries)
            observations=list(seen.values())
            result.append(dict(b,**scope,chromatic_blue_degree_observations=observations,
                               blue_degree_distinct_note_count=len({o['note_id'] for o in observations}),
                               blue_degree_observation_counting=('occurrences within this window; '
                                   'the same (note_id,direction_index) reappearing in competing or '
                                   'overlapping windows is not an independent attack'),
                               blue_note_expressive_summary={
                                   'status_counts':dict(Counter(o['expressive_observation']['status']
                                                                for o in observations)),
                                   'blue_note_intonation_verdict':'not_established',
                                   'contract':('written b3/b5/b7 class and chordal status do not '
                                               'establish performed blue-note intonation; an absent '
                                               'bend or trajectory stays unknown')},
                               blue_note_expression='not_established',
                               formal_boundary_alignment=alignment,
                               declared_boundary_at_start=bool(alignment['at_start']),
                               declared_boundary_at_end=bool(alignment['at_end']),
                               declared_boundary_ticks_inside=alignment['inside_ticks'],
                               declared_formal_boundaries_considered=len(boundaries)))
    # A 12-measure recurring grid is stronger evidence than an isolated
    # sliding match. Preserve overlaps and all phase alternatives.
    blues=[r for r in result if r['kind']=='twelve_bar_blues_backbone_candidate']
    for r in blues:
        peers=[q for q in blues if q is not r and q['part']==r['part']
               and q['staff']==r['staff'] and q['tonic_pc']==r['tonic_pc']]
        start=r['measure_indices'][0]
        r['adjacent_twelve_measure_candidates']=[q['measure_indices'][0] for q in peers
                                                  if abs(q['measure_indices'][0]-start)==12]
        r['overlapping_candidate_starts']=[q['measure_indices'][0] for q in peers
            if max(q['span_ticks'][0],r['span_ticks'][0])<min(q['span_ticks'][1],r['span_ticks'][1])]
        has_adjacent=bool(r['adjacent_twelve_measure_candidates'])
        has_overlap=bool(r['overlapping_candidate_starts'])
        at_start=r.get('declared_boundary_at_start',False)
        at_end=r.get('declared_boundary_at_end',False)
        if at_start and has_adjacent:
            support='declared_boundary_and_adjacent_recurrence'
        elif at_start:
            support='declared_boundary_aligned'
        elif at_end and has_adjacent:
            support='adjacent_recurrence_with_declared_end'
        elif has_adjacent:
            support='adjacent_recurrence_only'
        elif has_overlap:
            support='overlapping_sliding_only'
        else:
            support='isolated_sliding_window'
        if not boundaries:
            evidence_status='limited_no_declared_formal_boundary_in_input'
        elif at_start:
            evidence_status='declared_boundary_support'
        elif at_end:
            evidence_status='limited_declared_end_only'
        else:
            evidence_status='limited_window_not_on_declared_boundary'
        r['formal_boundary_support']=support
        r['formal_evidence_status']=evidence_status
        # Alignment and recurrence describe phase evidence; neither elects a chorus.
        r['chorus_boundary_certified']=False
    # Same phase discipline for the eight-bar contract: adjacency at exactly
    # eight measures is recorded, overlaps stay visible, and no span is
    # elected as the chorus boundary.
    eight=[r for r in result if r['kind']=='eight_bar_blues_backbone_candidate']
    for r in eight:
        peers=[q for q in eight if q is not r and q['part']==r['part']
               and q['staff']==r['staff'] and q['tonic_pc']==r['tonic_pc']]
        start=r['measure_indices'][0]
        r['adjacent_eight_measure_candidates']=[q['measure_indices'][0] for q in peers
                                                 if abs(q['measure_indices'][0]-start)==8]
        r['overlapping_candidate_starts']=[q['measure_indices'][0] for q in peers
            if max(q['span_ticks'][0],r['span_ticks'][0])<min(q['span_ticks'][1],r['span_ticks'][1])]
    for a in blues:
        for b in blues:
            if a['part']==b['part'] and a['staff']==b['staff'] and a['span_ticks'][1]==b['span_ticks'][0]:
                result.append(dict(compare_blues_windows(
                    a,b,pairing={'pairing_mode':'adjacent_same_work'}),
                    part=a['part'],staff=a['staff'],source=source))
    # Independent sources never enter a same-work context: their pairing is
    # a declared, revisable caller input (``paired_windows``), never a
    # title, transpose or engine match.  Each pair is consumed once; a
    # missing bar on either side yields a named partial comparison.
    if paired_windows:
        seen_pairs=set()
        for pair in paired_windows:
            if not isinstance(pair,dict):continue
            key=(pair.get('pairing_id'),pair.get('first'),pair.get('second'))
            if key in seen_pairs:continue
            seen_pairs.add(key)
            wa=next((r for r in result if r['kind']==pair.get('first') and
                     r.get('measure_indices')==pair.get('first_measure_indices')),None)
            wb=next((r for r in result if r['kind']==pair.get('second') and
                     r.get('measure_indices')==pair.get('second_measure_indices')),None)
            if wa is None or wb is None:
                result.append({'kind':'independent_paired_version_comparison',
                    'pairing':_pairing_declaration(pair,True),
                    'pairing_id':pair.get('pairing_id'),
                    'basis':pair.get('basis'),
                    'first_window':pair.get('first'),
                    'second_window':pair.get('second'),
                    'status':'abstained_window_not_found',
                    'comparison_scope':'partial_missing_bar',
                    'comparison_complete':False,
                    'expanded_measure_count':None,
                    'same_compositional_intent':'not_established',
                    'part':None,'staff':None,'source':source})
                continue
            result.append(dict(compare_blues_windows(
                wa,wb,pairing=pair,transpose_mode=pair.get('transpose_mode')),
                pairing_id=pair.get('pairing_id'),basis=pair.get('basis'),
                part=None,staff=None,source=source))
    return result


def route_witness_inventory(rows):
    """Per-route attestation inventory for the four targeted blues/turnaround routes."""
    targeted=('subV','bVI_to_V','VI7','bIII7')
    out={r:{'status':'not_attested','witness_count':0,'examples':[]} for r in targeted}
    for r in rows:
        witnesses=[]
        if r['kind']=='twelve_bar_blues_backbone_candidate':
            witnesses=r.get('ninth_bar_route_witnesses',[])
        elif r['kind']=='eight_bar_blues_backbone_candidate':
            witnesses=(r.get('dominant_bar_route_witnesses',[]) or [])+[r.get('ending_dominant_route_witness') or {}]
        else:
            witnesses=r.get('route_witnesses',[]) or []
        for w in witnesses:
            route=w.get('route')
            if route not in out:continue
            if w.get('attestation')!='attested_declared':continue
            slot=out[route];slot['status']='attested_declared';slot['witness_count']+=1
            if len(slot['examples'])<3:
                ex=dict(w)
                ex['kind']=r['kind']
                if r['kind'] in ('twelve_bar_blues_backbone_candidate','eight_bar_blues_backbone_candidate'):
                    ex['tonic_pc']=r.get('tonic_pc');ex['measure_indices']=r.get('measure_indices')
                else:
                    ex['target_pc']=r.get('target_pc')
                slot['examples'].append(ex)
    return out


def summarize_jazz_idioms(rows):
    def short(r):
        if r['kind']=='twelve_bar_blues_backbone_candidate':
            return {k:r[k] for k in ('kind','tonic_pc','span_ticks','measure_indices','quick_IV',
                      'ninth_bar_routes','ninth_bar_route_witnesses','ninth_bar_route_status',
                      'ninth_bar_attestation','tonic_quality_family','IV_in_bar_ten','V_in_bar_ten','alignment_support',
                      'adjacent_twelve_measure_candidates','overlapping_candidate_starts')} | {
                      'formal_boundary_support':r.get('formal_boundary_support','not_reported_in_source_candidate'),
                      'formal_evidence_status':r.get('formal_evidence_status','not_reported_in_source_candidate'),
                      'formal_boundary_classification':(r.get('formal_boundary_alignment') or {}).get('classification','not_reported_in_source_candidate'),
                      'declared_boundary_at_start':r.get('declared_boundary_at_start'),
                      'declared_boundary_at_end':r.get('declared_boundary_at_end'),
                      'declared_boundary_ticks_inside':r.get('declared_boundary_ticks_inside',[]),
                      'declared_formal_boundaries_considered':r.get('declared_formal_boundaries_considered'),
                      'chorus_boundary_certified':r.get('chorus_boundary_certified',False),
                      'dominant_quality_slots':dict(Counter(x['contextual_slot'] for x in r['dominant_quality_contexts'])),
                      'dominant_quality_contexts':r['dominant_quality_contexts'],
                      'bar_roots':[[c['relative_pc'] for c in b['chords']] for b in r['bars']],
                      'bar_kinds':[[c['kind'] for c in b['chords']] for b in r['bars']],
                      'blue_degree_counts':dict(Counter(n['relative_pc'] for n in r['chromatic_blue_degree_observations'])),
                      'blue_degree_distinct_note_count':r.get('blue_degree_distinct_note_count',
                          len({n['note_id'] for n in r['chromatic_blue_degree_observations']})),
                      'blue_note_expressive_summary':r.get('blue_note_expressive_summary',
                          {'status_counts':{'not_reported_in_source_candidate':1},
                           'blue_note_intonation_verdict':'not_established'})}
        if r['kind']=='eight_bar_blues_backbone_candidate':
            return {k:r[k] for k in ('kind','tonic_pc','span_ticks','measure_indices','IV_entry_bars',
                      'I_return_bars','V_in_bar_two','dominant_bar_routes','dominant_bar_route_witnesses',
                      'dominant_bar_route_status','dominant_bar_attestation',
                      'ending_dominant_route','ending_dominant_route_witness','ending_attestation',
                      'tonic_quality_family','alignment_support',
                      'adjacent_eight_measure_candidates','overlapping_candidate_starts')} | {
                      'dominant_quality_slots':dict(Counter(x['contextual_slot'] for x in r['dominant_quality_contexts'])),
                      'dominant_quality_contexts':r['dominant_quality_contexts'],
                      'bar_roots':[[c['relative_pc'] for c in b['chords']] for b in r['bars']],
                      'bar_kinds':[[c['kind'] for c in b['chords']] for b in r['bars']],
                      'blue_degree_counts':dict(Counter(n['relative_pc'] for n in r.get('chromatic_blue_degree_observations',[]))),
                      'blue_degree_distinct_note_count':r.get('blue_degree_distinct_note_count',
                          len({n['note_id'] for n in r.get('chromatic_blue_degree_observations',[])})),
                      'blue_note_expressive_summary':r.get('blue_note_expressive_summary',
                          {'status_counts':{'not_reported_in_source_candidate':1},
                           'blue_note_intonation_verdict':'not_established'})}
        if r['kind']=='blues_grid_variant_comparison':
            return {k:r[k] for k in ('kind','target_pc','span_ticks','first_measure_indices',
                    'second_measure_indices','unchanged_bar_count','changed_bars')} | {
                    'tonic_displacement_pc':r.get('tonic_displacement_pc'),
                    'bar_classifications':r.get('bar_classifications',[]),
                    'counts':r.get('counts',{}),
                    'missing_bars':r.get('missing_bars',[]),
                    'comparison_scope':r.get('comparison_scope','complete'),
                    'comparison_complete':r.get('comparison_complete',True),
                    'pairing':r.get('pairing',{'status':'not_declared','pairing_mode':None,
                        'identity_basis':'not_established'}),
                    'same_compositional_intent':r.get('same_compositional_intent','not_established')}
        witnesses=r.get('route_witnesses') or []
        return {k:r[k] for k in ('kind','target_pc','dominant_route','span_ticks')} | {
            'dominant_route_name':r.get('dominant_route_name'),
            'route_witnesses':witnesses,
            'route_attestation_status':r.get('route_attestation_status','not_attested'),
            'positions_direction_indices':[p.get('direction_indices') for p in r.get('positions',[])],
            'positions_degree_coordinates':[[list(d) for d in p.get('degree_coordinates',[])] for p in r.get('positions',[])],
            'roots':[p['root_pc'] for p in r['positions']],
            'qualities':[p['quality'] for p in r['positions']],
            'formula':r.get('formula'),'submediant_route':r.get('submediant_route'),
            'submediant_label':r.get('submediant_label'),
            'preceding_route':r.get('preceding_route'),'preceding_route_name':r.get('preceding_route_name'),
            'preparation_quality':r.get('preparation_quality'),
            'repeat_target_pc':(r.get('conditional_repeat_target') or {}).get('root_pc'),'tail_length':r.get('tail_length'),
            'tail_family':r.get('tail_family'),'repeat_performed':r.get('repeat_performed')}
    # Distinct-attack counting across competing windows: occurrences repeat
    # whenever sliding/overlapping candidates share a span, so only the
    # deduplicated (note_id, direction_index) union counts as observations,
    # and only distinct note_ids count as attacks. Written-class readings
    # stay per-window (a competing tonic can relabel the same attack).
    blue_occurrences=0; blue_keys=set(); blue_attacks=set(); blue_by_rel={}
    blue_status_distinct={}
    for r in rows:
        if r['kind'] not in ('twelve_bar_blues_backbone_candidate',
                             'eight_bar_blues_backbone_candidate'):continue
        for o in r.get('chromatic_blue_degree_observations',[]):
            blue_occurrences+=1
            key=(o['note_id'],o['direction_index'])
            blue_keys.add(key);blue_attacks.add(o['note_id'])
            blue_by_rel.setdefault(o['relative_pc'],set()).add(key)
            blue_status_distinct.setdefault(key,o.get('expressive_observation',{}).get(
                'status','not_reported_in_source_candidate'))
    return {'kind_counts':dict(Counter(r['kind'] for r in rows)),
            'blue_degree_observation_occurrences':blue_occurrences,
            'blue_degree_distinct_observations':len(blue_keys),
            'blue_degree_distinct_attack_count':len(blue_attacks),
            'blue_degree_distinct_counts_by_relative_pc':{str(k):len(v)
                for k,v in sorted(blue_by_rel.items())},
            'blue_degree_counting_contract':('occurrences repeat across competing or overlapping '
                'windows and are not independent attacks; distinct counts deduplicate '
                '(note_id,direction_index) occurrences and distinct note_id attacks'),
            'blue_note_expressive_status_counts':dict(Counter(blue_status_distinct.values())),
            'route_witness_inventory':route_witness_inventory(rows),
            'route_witness_inventory_status':'explicit_witnesses_only_root_motion_compatible_routes_not_promoted',
            'blues_formal_support_counts':dict(Counter(
                r.get('formal_boundary_support','not_reported_in_source_candidate')
                for r in rows if r['kind']=='twelve_bar_blues_backbone_candidate')),
            'blues_formal_evidence_counts':dict(Counter(
                r.get('formal_evidence_status','not_reported_in_source_candidate')
                for r in rows if r['kind']=='twelve_bar_blues_backbone_candidate')),
            'examples':[short(r) for kind in ('twelve_bar_blues_backbone_candidate','eight_bar_blues_backbone_candidate','blues_grid_variant_comparison','turnaround_candidate','ii_V_arrival','declared_dominant_chain','declared_dominant_destination','cyclic_turnaround_candidate','cyclic_ii_V_arrival','cyclic_terminal_tail_candidate')
                        for r in [x for x in rows if x['kind']==kind][:5]]}


# ---------------------------------------------------------------------------
# MIDI observed route: feed the unchanged written kernel with coattack
# candidates.  Written declarations keep their own source and attestation;
# observed MIDI rows are conditional by construction.
# ---------------------------------------------------------------------------

# jazz_voicings QUALITIES name -> (written kind, written quality family).
# Quality families are the degree-derived labels of ``quality()`` above;
# the mapping preserves the observed shell/extension evidence instead of
# re-decoding a symbol.  Kinds outside TONIC_KINDS (e.g. triads) keep a
# literal kind label so tonic gates fail explicitly rather than silently.
MIDI_QUALITY_MAP = {
    'dominant7': ('dominant', 'dominant_quality'),
    'major7': ('major-seventh', 'major_quality'),
    'minor7': ('minor-seventh', 'minor_quality'),
    'minor_major7': ('major-minor', 'minor_quality'),
    'half_diminished7': ('half-diminished', 'half_diminished_quality'),
    'major6': ('major-sixth', 'major_quality'),
    'minor6': ('minor-sixth', 'minor_quality'),
    'major_triad': ('major', 'major_quality'),
    'minor_triad': ('minor', 'minor_quality'),
    'dim7': ('diminished-seventh', 'diminished_quality'),
    'augmented_triad': ('augmented', 'other_quality'),
    'diminished_triad': ('diminished', 'diminished_quality'),
}

MIDI_SOURCE = 'observed_midi_coattack'


def _midi_witness_position(row, tonic_pc, projected=False, projected_source_tick=None):
    """Observed witness position, or an explicitly projected repeat target.

    ``projected`` marks the cyclic-return endpoint: it is not a sounding
    event at that tick.  The position keeps the source row's identity
    (root/quality/candidate) but carries no anchor provenance of its own
    (``note_ids=[]``, ``root_present=None``) and names the real source
    tick it derives from, so a projected target is never read as an
    observed coattack.
    """
    if projected:
        return {'note_ids': [],
                'anchor_tick': None,
                'projected': True,
                'projected_source_tick': projected_source_tick,
                'root_present': None,
                'bass_is_root': None,
                'evidence_status': 'projected_repeat_target_not_observed',
                'symbol_status': 'not_a_declared_symbol',
                'relative_pc': relative(row, tonic_pc),
                'root_pc': row['root_pc'],
                'quality': row['quality'],
                'kind': row['kind'],
                'span_ticks': list(row['span_ticks']),
                'candidate_quality': row.get('candidate_quality'),
                'shell_intervals': list(row.get('shell_intervals', [])),
                'extension_intervals': list(row.get('extension_intervals', [])),
                'missing_core_intervals': list(row.get('missing_core_intervals', []))}
    return {'note_ids': list(row.get('note_ids', [])),
            'anchor_tick': row.get('anchor_tick', row['span_ticks'][0]),
            'relative_pc': relative(row, tonic_pc),
            'root_pc': row['root_pc'],
            'quality': row['quality'],
            'kind': row['kind'],
            'span_ticks': list(row['span_ticks']),
            'candidate_quality': row.get('candidate_quality'),
            'root_present': row.get('root_present'),
            'bass_is_root': row.get('bass_is_root'),
            'shell_intervals': list(row.get('shell_intervals', [])),
            'extension_intervals': list(row.get('extension_intervals', [])),
            'missing_core_intervals': list(row.get('missing_core_intervals', []))}


def _observed_positions(result):
    """Positions of a kernel result, as plain row dicts (for re-witnessing)."""
    if 'positions' in result:
        return list(result['positions'])
    if 'bars' in result:
        rows = []
        for bar in result['bars']:
            rows.extend(bar['chords'])
        return rows
    return []


def midi_row(candidate, anchor, span_ticks):
    """One observed-MIDI row in the written kernel's row shape.

    Only called for a candidate whose fundamental is present
    (``root_present``) and in the bass (``bass_is_root``); a rootless
    guide shell is never converted and never elects a root.  Provenance
    (anchor tick, note ids, shell, extensions, missing core) is kept on
    the row so every downstream witness can cite the sounding evidence
    instead of a fabricated declared symbol.
    """
    kind, family = MIDI_QUALITY_MAP[candidate['quality']]
    return {'span_ticks': list(span_ticks),
            'root_pc': candidate['root_pc'],
            'root': {'key': candidate['root_pc'], 'diatonic': None},
            'bass': {'key': min(anchor['keys'])},
            'kind': kind,
            'quality': family,
            'degree_coordinates': [list(x) for x in candidate.get(
                'present_degree_coordinates', [])],
            'candidate_quality': candidate['quality'],
            'root_present': bool(candidate['root_present']),
            'bass_is_root': bool(candidate['bass_is_root']),
            'shell_intervals': list(candidate.get('shell_intervals', [])),
            'extension_intervals': list(candidate.get('extension_intervals', [])),
            'missing_core_intervals': list(candidate.get('missing_core_intervals', [])),
            'compatible_scales': list(candidate.get('compatible_scales', [])),
            'note_ids': list(anchor.get('note_ids', [])),
            'anchor_tick': anchor['tick'],
            'direction_indices': [],
            'source': MIDI_SOURCE,
            'evidence_status': 'observed_midi_candidate',
            'symbol_status': 'not_a_declared_symbol'}


def _retarget_witnesses(result, rows_by_tick):
    """Replace written witnesses with observed-MIDI conditional witnesses.

    The kernel already built witnesses from the converted rows; their
    positions carry ``direction_indices``/``degree_coordinates`` slots
    that must not be read as declarations.  Rebuild each witness from
    the rows it cites, keeping route/role, with observed provenance.
    """
    def rebuild(witness, tonic_pc):
        positions = []
        for pos in witness.get('positions', []):
            tick = pos['span_ticks'][0]
            row = rows_by_tick.get((tick, pos['root_pc'], pos.get('quality')))
            if row is None and pos['span_ticks'][0] == pos['span_ticks'][1]:
                # Projected cyclic endpoint: link the real source row
                # (keyed by its own anchor tick) and mark it projected.
                for cand in rows_by_tick.values():
                    if cand['root_pc'] == pos['root_pc'] and cand['quality'] == pos.get('quality'):
                        projected_row = dict(cand, span_ticks=[tick, tick])
                        positions.append(_midi_witness_position(
                            projected_row, tonic_pc, projected=True,
                            projected_source_tick=cand['span_ticks'][0]))
                        break
                else:
                    positions.append(_midi_witness_position(
                        pos, tonic_pc, projected=True,
                        projected_source_tick=None))
                continue
            if row is None:
                row = pos
            positions.append(_midi_witness_position(row, tonic_pc))
        return {'route': witness.get('route'), 'role': witness.get('role'),
                'basis': 'observed_midi_coattack_' + str(witness.get('basis', '')),
                'attestation': 'conditional_observed_candidate',
                'positions': positions}

    tonic = result.get('tonic_pc', result.get('target_pc'))
    out = dict(result)
    for key in ('route_witnesses', 'ninth_bar_route_witnesses',
                'dominant_bar_route_witnesses'):
        if result.get(key):
            out[key] = [rebuild(w, tonic) for w in result[key]]
    if result.get('ending_dominant_route_witness'):
        out['ending_dominant_route_witness'] = rebuild(
            result['ending_dominant_route_witness'], tonic)
    if result.get('dominant_quality_contexts'):
        contexts = []
        for ctx in result['dominant_quality_contexts']:
            new = dict(ctx)
            if ctx.get('route_witness'):
                new['route_witness'] = rebuild(ctx['route_witness'], tonic)
            contexts.append(new)
        out['dominant_quality_contexts'] = contexts
    # Blues-window attestation dicts/statuses are written-route fields:
    # convert every declared attestation to an observed conditional
    # candidate, and the singular attested status likewise.  Routes
    # absent stay not_attested; competing routes keep their status.
    for key in ('ninth_bar_attestation', 'dominant_bar_attestation'):
        if isinstance(result.get(key), dict):
            out[key] = {route: ('conditional_observed_candidate'
                                if value == 'attested_declared' else value)
                        for route, value in result[key].items()}
    for key in ('ninth_bar_route_status', 'dominant_bar_route_status'):
        if result.get(key) == 'single_route_attested':
            out[key] = 'single_route_conditional_candidate'
    if result.get('ending_attestation') == 'attested_declared':
        out['ending_attestation'] = 'conditional_observed_candidate'
    if result.get('route_attestation_status') == 'attested_declared':
        out['route_attestation_status'] = 'conditional_observed_candidate'
    # Bars carry the converted rows themselves (kernel copies); rewrite
    # each chord to its observed position and drop declared-only slots.
    if result.get('bars'):
        bars = []
        for bar in result['bars']:
            chords = []
            for chord in bar['chords']:
                row = rows_by_tick.get((chord['span_ticks'][0],
                                        chord['root_pc'], chord.get('quality')))
                if row is None:
                    row = chord
                chords.append(_midi_witness_position(row, tonic))
            bars.append(dict(bar, chords=chords))
        out['bars'] = bars
    # Cyclic projected target: the kernel stores the raw first row.
    # Rewrite it as an observed position of the real source row.
    if result.get('conditional_repeat_target') is not None:
        target = result['conditional_repeat_target']
        row = rows_by_tick.get((target['span_ticks'][0],
                                target['root_pc'], target.get('quality')))
        if row is not None:
            out['conditional_repeat_target'] = _midi_witness_position(row, tonic)
    return out


def _rootless_alternatives(anchors):
    """Rootless guide shells per anchor, kept as hypotheses, never rows.

    ``harmonic_anchors`` already filters its candidate lists to
    bass-root, root-present readings, so the raw candidates are
    recomputed here from the anchor keys: a shell without its
    fundamental (``root_present`` false) yields a hypothetical root
    only, reported with ``root_certainty='hypothetical_not_established'``
    and never fed to the kernel, so it cannot manufacture a certain root.
    """
    from .jazz_voicings import chord_candidates as _candidates
    out = []
    for anchor in anchors:
        for cand in _candidates(anchor.get('keys', [])):
            if cand.get('root_present'):
                continue
            out.append({'anchor_tick': anchor['tick'],
                        'note_ids': list(anchor.get('note_ids', [])),
                        'keys': list(anchor.get('keys', [])),
                        'hypothetical_root_pc': cand['root_pc'],
                        'candidate_quality': cand['quality'],
                        'root_present': False,
                        'bass_is_root': bool(cand.get('bass_is_root')),
                        'shell_intervals': list(cand.get('shell_intervals', [])),
                        'extension_intervals': list(cand.get('extension_intervals', [])),
                        'missing_core_intervals': list(cand.get('missing_core_intervals', [])),
                        'root_certainty': 'hypothetical_not_established',
                        'evidence_status': 'observed_midi_candidate',
                        'symbol_status': 'not_a_declared_symbol'})
    return out


def _midi_measures(features):
    """Explicit measure grid from declared signatures, score-shaped bars.

    Returns ``None`` when no complete explicit grid exists; windows then
    stay unavailable instead of inventing barlines.  Partial trailing
    spans are marked implicit so the kernel refuses them.
    """
    ppq = features.get('ticks_per_quarter') or 0
    signatures = features.get('time_signature_events') or []
    if ppq <= 0 or not signatures:
        return None
    by_tick = {}
    for event in signatures:
        by_tick.setdefault(event['tick'], set()).add(
            (event['numerator'], event['denominator']))
    if any(len(values) != 1 for values in by_tick.values()):
        return None
    boundaries = sorted(by_tick)
    end_tick = features.get('end_tick')
    if end_tick is None:
        return None
    bars = []
    for idx, start in enumerate(boundaries):
        seg_end = boundaries[idx + 1] if idx + 1 < len(boundaries) else end_tick
        numerator, denominator = next(iter(by_tick[start]))
        length = 4 * numerator * ppq
        if length <= 0 or length % denominator:
            return None
        length //= denominator
        count = (seg_end - start) // length
        partial = (seg_end - start) % length != 0
        for i in range(count):
            origin = start + i * length
            bars.append({'span_ticks': [origin, origin + length],
                         'signature': [numerator, denominator],
                         'implicit': False,
                         'measure_index': len(bars),
                         'measure_label': str(len(bars) + 1)})
        if partial:
            bars.append({'span_ticks': [start + count * length, seg_end],
                         'signature': [numerator, denominator],
                         'implicit': True,
                         'measure_index': len(bars),
                         'measure_label': str(len(bars) + 1)})
    if not bars or bars[0]['span_ticks'][0] != 0:
        return None
    return bars


def midi_idiom_context(features, anchors=None, formal_boundary_ticks=(),
                       formal_observations_rows=None):
    """Evaluate blues windows and return formulas on observed MIDI chords.

    ``anchors`` are ``harmonic_paths.harmonic_anchors`` output (bass-root
    coattack candidates).  Only candidates whose fundamental is present
    become kernel rows; rootless shells are returned separately as
    hypothetical alternatives.  Every result row/witness is rewritten
    to an observed conditional candidate: no declared symbol, no
    attested route, no elected root.  Returns a scope dict with
    ``results``, ``rootless_alternatives`` and abstention counts.

    Formal boundaries: declared MIDI boundaries (caller ticks, explicit
    ``marker`` meta-events, caller ``section_markers``) are converted by
    ``declared_midi_formal_boundaries`` and matched exactly to the
    observed twelve- and eight-bar window endpoints through the
    unchanged ``formal_boundary_alignment``.  ``formal_observations_rows``
    (the existing ``formal_observations`` output for this file) is
    consumed as the explicit-signature measure context that bounds the
    search; its spans never become boundaries themselves.  Without a
    declared boundary a window keeps ``limited_*`` evidence and no
    chorus is certified.  Attestations stay
    ``conditional_observed_candidate``, never ``attested_declared``.
    """
    from .harmonic_paths import harmonic_anchors as _anchors
    if anchors is None:
        anchors = _anchors(features)
    bars = _midi_measures(features)
    boundaries = declared_midi_formal_boundaries(
        features, formal_boundary_ticks) if bars is not None else []
    rootless = _rootless_alternatives(anchors)
    # One sequence covering every anchor that has at least one eligible
    # reading.  When an anchor carries several concurrent bass-root
    # readings they stay alternatives on the row (never merged, never
    # elected): the kernel runs once per reading of that anchor, so the
    # competing sequences are kept distinct and each witness cites the
    # reading it used.  Anchors without an eligible reading break the
    # sequence -- paths never jump over unsupported sonorities.
    anchor_readings = []
    for anchor in anchors:
        eligible = [c for c in anchor.get('coattack_candidates', [])
                    if c.get('root_present') and c.get('bass_is_root')
                    and c['quality'] in MIDI_QUALITY_MAP]
        anchor_readings.append((anchor, eligible))
    sequences = [[]]
    for anchor, eligible in anchor_readings:
        if not eligible:
            if sequences[-1]:
                sequences.append([])
            continue
        next_sequences = []
        for cand in eligible:
            for seq in sequences:
                start = anchor['tick']
                following = [a['tick'] for a in anchors if a['tick'] > start]
                end = min(following + [features['end_tick']])
                if end <= start:
                    continue
                next_sequences.append(seq + [midi_row(cand, anchor, [start, end])])
        sequences = next_sequences
        if len(sequences) > 64:
            sequences = sequences[:64]
    all_rows = [row for seq in sequences for row in seq]
    results = []
    abstentions = {'anchors_total': len(anchors),
                   'anchors_without_bass_root_candidate': 0,
                   'rootless_candidates': len(rootless),
                   'anchors_without_any_candidate': 0,
                   'no_explicit_measure_grid': bars is None}
    from .jazz_voicings import chord_candidates as _raw_candidates
    for anchor in anchors:
        raw = _raw_candidates(anchor.get('keys', []))
        if not raw:
            abstentions['anchors_without_any_candidate'] += 1
        elif not any(c.get('root_present') and c.get('bass_is_root')
                     and c['quality'] in MIDI_QUALITY_MAP
                     for c in raw):
            abstentions['anchors_without_bass_root_candidate'] += 1
    if bars is None:
        return {'status': 'abstained_no_explicit_measure_grid',
                'source': MIDI_SOURCE,
                'results': [], 'rootless_alternatives': rootless,
                'abstentions': abstentions,
                'anchor_count': len(anchors),
                'declared_formal_boundaries_considered': 0,
                'formal_observations_considered': (
                    len(formal_observations_rows)
                    if formal_observations_rows is not None else None)}
    for rows in sequences:
        if len(rows) < 3:
            continue
        by_tick = {(r['span_ticks'][0], r['root_pc'], r['quality']): r
                   for r in rows}
        scope = {'part': 'midi', 'staff': 'coattack', 'source': MIDI_SOURCE}
        local = []
        local.extend(turnaround_candidates(rows))
        local.extend(dominant_chain_candidates(rows))
        local.extend(cyclic_return_candidates(rows))
        local.extend(cyclic_terminal_tail_candidates(rows))
        relevant = [m for m in bars
                    if rows[0]['span_ticks'][0] <= m['span_ticks'][0]
                    and m['span_ticks'][1] <= rows[-1]['span_ticks'][1]]
        windows = []
        for i in range(len(relevant) - 11):
            found = blues_window(relevant[i:i + 12], rows)
            if found:
                windows.append(found)
        for i in range(len(relevant) - 7):
            found = eight_bar_blues_window(relevant[i:i + 8], rows)
            if found:
                windows.append(found)
        # Same formal-boundary semantics as the written route: exact
        # endpoint coincidence with a declared MIDI boundary, interior
        # ticks listed, and no boundary fabricated from the grid or from
        # formal_observations spans.  The observed windows keep their
        # conditional attestations; alignment never promotes them.
        for window in windows:
            alignment = formal_boundary_alignment(
                window['span_ticks'], boundaries)
            window['formal_boundary_alignment'] = alignment
            window['declared_boundary_at_start'] = bool(alignment['at_start'])
            window['declared_boundary_at_end'] = bool(alignment['at_end'])
            window['declared_boundary_ticks_inside'] = alignment['inside_ticks']
            window['declared_formal_boundaries_considered'] = len(boundaries)
            # Formal-observation context only bounds the grid that was
            # searched; it declares no boundary by itself.
            window['formal_observations_considered'] = (
                len(formal_observations_rows)
                if formal_observations_rows is not None else None)
        local.extend(windows)
        for result in local:
            retargeted = _retarget_witnesses(result, by_tick)
            retargeted.update(scope)
            retargeted['evidence_status'] = 'observed_midi_candidate'
            retargeted['symbol_status'] = 'not_a_declared_symbol'
            retargeted['route_attestation_status'] = (
                'conditional_observed_candidate'
                if result.get('route_attestation_status') == 'attested_declared'
                else result.get('route_attestation_status', 'not_attested'))
            if retargeted['route_attestation_status'] == 'attested_declared':
                retargeted['route_attestation_status'] = 'conditional_observed_candidate'
            if 'positions' in retargeted:
                retargeted['positions'] = [
                    _midi_witness_position(p, retargeted.get(
                        'target_pc', p['root_pc'])) for p in result['positions']]
            results.append(retargeted)
    # Phase discipline mirrors the written route exactly: adjacency at
    # exactly twelve/eight measures and overlaps stay phase alternatives,
    # never an elected chorus.  Middles of competing sequences share the
    # same spans; peers are the distinct window spans in the results.
    def _window_peers(kind, step):
        peers = [r for r in results if r['kind'] == kind]
        starts = {}
        for peer in peers:
            starts.setdefault(peer['measure_indices'][0], []).append(peer)
        for row in peers:
            start = row['measure_indices'][0]
            row['adjacent_twelve_measure_candidates' if step == 12
                else 'adjacent_eight_measure_candidates'] = (
                sorted(starts.get(start - step, []) and
                       [start - step] if start - step in starts else [])
                + ([start + step] if start + step in starts else []))
            row['overlapping_candidate_starts'] = sorted({
                q['measure_indices'][0] for q in peers
                if q is not row
                and q['measure_indices'][0] != start
                and max(q['span_ticks'][0], row['span_ticks'][0])
                < min(q['span_ticks'][1], row['span_ticks'][1])})
        return peers
    blues_midi = _window_peers('twelve_bar_blues_backbone_candidate', 12)
    for row in blues_midi:
        has_adjacent = bool(row['adjacent_twelve_measure_candidates'])
        has_overlap = bool(row['overlapping_candidate_starts'])
        at_start = row.get('declared_boundary_at_start', False)
        at_end = row.get('declared_boundary_at_end', False)
        if at_start and has_adjacent:
            support = 'declared_boundary_and_adjacent_recurrence'
        elif at_start:
            support = 'declared_boundary_aligned'
        elif at_end and has_adjacent:
            support = 'adjacent_recurrence_with_declared_end'
        elif has_adjacent:
            support = 'adjacent_recurrence_only'
        elif has_overlap:
            support = 'overlapping_sliding_only'
        else:
            support = 'isolated_sliding_window'
        if not boundaries:
            evidence_status = 'limited_no_declared_formal_boundary_in_input'
        elif at_start:
            evidence_status = 'declared_boundary_support'
        elif at_end:
            evidence_status = 'limited_declared_end_only'
        else:
            evidence_status = 'limited_window_not_on_declared_boundary'
        row['formal_boundary_support'] = support
        row['formal_evidence_status'] = evidence_status
        # Alignment and recurrence describe phase evidence; neither elects
        # a chorus on the observed route either.
        row['chorus_boundary_certified'] = False
    eight_midi = _window_peers('eight_bar_blues_backbone_candidate', 8)
    for row in eight_midi:
        has_adjacent = bool(row['adjacent_eight_measure_candidates'])
        has_overlap = bool(row['overlapping_candidate_starts'])
        at_start = row.get('declared_boundary_at_start', False)
        at_end = row.get('declared_boundary_at_end', False)
        if at_start and has_adjacent:
            support = 'declared_boundary_and_adjacent_recurrence'
        elif at_start:
            support = 'declared_boundary_aligned'
        elif at_end and has_adjacent:
            support = 'adjacent_recurrence_with_declared_end'
        elif has_adjacent:
            support = 'adjacent_recurrence_only'
        elif has_overlap:
            support = 'overlapping_sliding_only'
        else:
            support = 'isolated_sliding_window'
        if not boundaries:
            evidence_status = 'limited_no_declared_formal_boundary_in_input'
        elif at_start:
            evidence_status = 'declared_boundary_support'
        elif at_end:
            evidence_status = 'limited_declared_end_only'
        else:
            evidence_status = 'limited_window_not_on_declared_boundary'
        row['formal_boundary_support'] = support
        row['formal_evidence_status'] = evidence_status
        row['chorus_boundary_certified'] = False
    results.sort(key=lambda r: (r['span_ticks'][0], r['span_ticks'][1], r['kind']))
    return {'status': 'observed' if results else 'no_candidate',
            'source': MIDI_SOURCE,
            'results': results,
            'rootless_alternatives': rootless,
            'abstentions': abstentions,
            'anchor_count': len(anchors),
            'measure_count': len(bars),
            'declared_formal_boundaries_considered': len(boundaries),
            'formal_observations_considered': (
                len(formal_observations_rows)
                if formal_observations_rows is not None else None)}


def summarize_midi_idioms(context):
    """Compact, honest summary of the MIDI observed route."""
    rows = context.get('results', [])
    out = {}
    for result in rows:
        entry = out.setdefault(result['kind'], {
            'kind': result['kind'], 'count': 0, 'examples': []})
        entry['count'] += 1
        if len(entry['examples']) < 3:
            ex = {'span_ticks': result['span_ticks'],
                  'source': result.get('source'),
                  'evidence_status': result.get('evidence_status'),
                  'symbol_status': result.get('symbol_status')}
            if 'target_pc' in result:
                ex['target_pc'] = result['target_pc']
            if 'tonic_pc' in result:
                ex['tonic_pc'] = result['tonic_pc']
            if 'ninth_bar_routes' in result:
                ex['ninth_bar_routes'] = result['ninth_bar_routes']
                ex['ninth_bar_route_status'] = result.get('ninth_bar_route_status')
            if 'dominant_bar_routes' in result:
                ex['dominant_bar_routes'] = result['dominant_bar_routes']
            ex['formal_boundary_support'] = result.get(
                'formal_boundary_support', 'not_reported_in_source_candidate')
            ex['formal_evidence_status'] = result.get(
                'formal_evidence_status', 'not_reported_in_source_candidate')
            ex['formal_boundary_classification'] = (
                (result.get('formal_boundary_alignment') or {})
                .get('classification', 'not_reported_in_source_candidate'))
            ex['chorus_boundary_certified'] = result.get(
                'chorus_boundary_certified', False)
            ex['route_attestation_status'] = result.get(
                'route_attestation_status', 'not_attested')
            ex['route_witnesses'] = result.get('route_witnesses', [])
            if 'positions' in result:
                ex['positions'] = result['positions']
            entry['examples'].append(ex)
    return {'kind_counts': {k: v['count'] for k, v in out.items()},
            'examples': [v for v in out.values()],
            'rootless_alternative_count': len(
                context.get('rootless_alternatives', [])),
            'abstentions': context.get('abstentions', {}),
            'status': context.get('status'),
            'source': context.get('source', MIDI_SOURCE),
            'declared_formal_boundaries_considered': context.get(
                'declared_formal_boundaries_considered'),
            'formal_observations_considered': context.get(
                'formal_observations_considered'),
            'blues_formal_support_counts': dict(Counter(
                r.get('formal_boundary_support',
                      'not_reported_in_source_candidate')
                for r in rows if r['kind'] in (
                    'twelve_bar_blues_backbone_candidate',
                    'eight_bar_blues_backbone_candidate'))),
            'blues_formal_evidence_counts': dict(Counter(
                r.get('formal_evidence_status',
                      'not_reported_in_source_candidate')
                for r in rows if r['kind'] in (
                    'twelve_bar_blues_backbone_candidate',
                    'eight_bar_blues_backbone_candidate'))),
            'route_witness_inventory_status':
                'observed_midi_candidates_never_attested_declared'}


def midi_idiom_limits():
    return ['observed coattack candidates, not declared symbols',
            'rootless guide shells are hypothetical alternatives; no certain root',
            'bass is the lowest newly attacked key, not an inferred bass voice',
            'measure grid requires an explicit declared signature; '
            'absent grid abstains instead of inventing barlines',
            'formal boundary alignment requires an explicitly declared '
            'MIDI boundary (caller tick, marker meta-event or caller '
            'section marker); signatures and formal_observations spans '
            'are never promoted to boundaries, and no chorus is certified',
            'blues windows, turnarounds and dominant chains remain '
            'conditional candidates; no genre, chorus or function verdict',
            'several readings of one anchor stay concurrent; none is elected']


# ---------------------------------------------------------------------------
# Symbol/MIDI confrontation: declared blues/turnaround symbols checked
# against the accompaniment sonorities really played in a paired MIDI.
# Reuses jazz_voicings.chord_candidates and voicing_geometry unchanged.
# ---------------------------------------------------------------------------

EXACT_QUARTER_ALIGNMENT = 'exact_quarter_offset_zero'

# Idiom kinds whose symbols are confronted: blues windows and turnaround
# formulas only.  Bare dominant destinations/chains are root-motion
# compatibilities, not blues/turnaround symbols; confronting their
# compressed reiterations would recount one declaration several times.
CONFRONTED_IDIOM_KINDS = {
    'twelve_bar_blues_backbone_candidate',
    'eight_bar_blues_backbone_candidate',
    'turnaround_candidate', 'ii_V_arrival',
    'cyclic_turnaround_candidate', 'cyclic_ii_V_arrival',
    'cyclic_terminal_tail_candidate',
}


def _quarter_text(value):
    return int(value) if value.denominator == 1 else str(value)


def _midi_active_frames(features):
    """Stable active-key frames from the MIDI notes themselves.

    Percussion-channel notes and notes without a positive gate are
    excluded (counted, never repaired).  Silence produces no frame, so a
    melody-only passage yields single-class frames that the caller
    records as excluded melody segments rather than accompaniment.
    """
    notes = [n for n in features.get('notes') or []
             if n.get('channel') != 9 and n.get('release_tick') is not None
             and n['release_tick'] > n['onset_tick']]
    excluded = len(features.get('notes') or []) - len(notes)
    ticks = sorted({n['onset_tick'] for n in notes} |
                   {n['release_tick'] for n in notes})
    frames = []
    for start, end in zip(ticks, ticks[1:]):
        active = [n for n in notes
                  if n['onset_tick'] < end and n['release_tick'] > start]
        if active:
            frames.append({'span_ticks': [start, end],
                           'keys': sorted(n['midi_key'] for n in active),
                           'note_ids': [n['id'] for n in active]})
    return frames, excluded


def _declared_expectation(row):
    """Declared pitch-class expectations of one normalized symbol row."""
    degrees = [tuple(d) for d in row.get('degree_coordinates') or []]
    expected = sorted({pc for _, pc in degrees})
    fifths = sorted({pc for step, pc in degrees if step == 4})
    bass = row.get('bass')
    declared_bass_pc = bass['key'] % 12 if isinstance(bass, dict) and 'key' in bass else None
    return {'expected_relative_pcs': expected,
            'declared_fifth_relative_pcs': fifths,
            'declared_root_relative_pc': 0 if (0, 0) in degrees else None,
            'declared_bass_pc': declared_bass_pc}


def confront_declared_symbol_with_midi(row, features=None, *, paired=False,
                                       alignment=EXACT_QUARTER_ALIGNMENT,
                                       score_ticks_per_quarter=None,
                                       frames=None):
    """Confront one declared symbol with the played MIDI accompaniment.

    ``row`` is a normalized-scope row (or an idiom position of the same
    shape): ``root_pc``, ``degree_coordinates``, ``span_ticks`` in score
    ticks, optional ``bass``/``kind``/``quality``/``direction_indices``.
    ``features`` is a parsed MIDI feature dict.  The caller must
    explicitly declare the pairing (``paired=True``) and the alignment
    contract; otherwise the symbol is non-confrontable and the
    abstention reason is stated, never filled in.

    Segment contract: a cited MIDI segment is a stable active-key frame
    overlapping the declared span (compared in exact quarter
    coordinates) with at least two distinct pitch classes.  Single-class
    frames are melody-only evidence and are cited separately as excluded
    segments; they never count as accompaniment.  A segment is
    discordant when it sounds a pitch class outside the declared
    degrees, when it shares no pitch class with them, or when its
    observed bass contradicts an explicitly declared bass; it is
    concordant otherwise.  An absent fundamental (rootless voicing) and
    an omitted fifth are recorded as omissions on the segment, not
    silently treated as faults or as presence.
    """
    from .jazz_voicings import chord_candidates, voicing_geometry
    expectation = _declared_expectation(row)
    declared = {'root_pc': row.get('root_pc'), 'kind': row.get('kind'),
                'quality': row.get('quality'),
                'degree_coordinates': [list(d) for d in
                                       row.get('degree_coordinates') or []],
                'span_ticks': list(row.get('span_ticks') or []),
                'direction_indices': list(row.get('direction_indices') or []),
                **expectation}
    base = {'declared': declared, 'paired_source_declared': bool(paired),
            'alignment': alignment,
            'coordinate_contract': ('score_tick/score_ticks_per_quarter equals '
                                    'midi_tick/midi_ticks_per_quarter (exact '
                                    'quarters, offset zero); no clock map '
                                    'discovered or assumed beyond this contract'),
            'midi_segments': [], 'excluded_melody_only_segments': [],
            'fundamental_absent': None, 'fifth_omitted': None,
            'observed_bass_relative_pcs': [],
            'observed_bass_matches_declared_bass': None}
    if not paired or features is None:
        return dict(base, classification='non_confrontable',
                    reasons=['no_paired_midi_source_declared'])
    if alignment != EXACT_QUARTER_ALIGNMENT:
        return dict(base, classification='non_confrontable',
                    reasons=['unsupported_alignment:' + str(alignment)])
    score_ppq = score_ticks_per_quarter or 0
    midi_ppq = features.get('ticks_per_quarter') or 0
    if score_ppq <= 0 or midi_ppq <= 0:
        return dict(base, classification='non_confrontable',
                    reasons=['missing_declared_ticks_per_quarter'])
    if row.get('root_pc') is None or not declared['span_ticks'] \
            or not expectation['expected_relative_pcs']:
        return dict(base, classification='non_confrontable',
                    reasons=['declared_symbol_without_root_span_or_degrees'])
    if frames is None:
        frames, _excluded_notes = _midi_active_frames(features)
    root = row['root_pc'] % 12
    d_start = Fraction(declared['span_ticks'][0], score_ppq)
    d_end = Fraction(declared['span_ticks'][1], score_ppq)
    expected = set(expectation['expected_relative_pcs'])
    fifths = set(expectation['declared_fifth_relative_pcs'])
    segments, melody_only = [], []
    for frame in frames:
        f_start = Fraction(frame['span_ticks'][0], midi_ppq)
        f_end = Fraction(frame['span_ticks'][1], midi_ppq)
        if f_start >= d_end or f_end <= d_start:
            continue
        keys = list(frame['keys'])
        rel = sorted({(k - root) % 12 for k in keys})
        cited = {'span_ticks_midi': list(frame['span_ticks']),
                 'overlap_quarters': [_quarter_text(max(f_start, d_start)),
                                      _quarter_text(min(f_end, d_end))],
                 'note_ids': list(frame['note_ids']), 'keys': keys,
                 'observed_relative_pcs': rel}
        if len(rel) < 2:
            melody_only.append(dict(cited,
                exclusion_reason='melody_only_single_pitch_class_not_accompaniment'))
            continue
        observed_bass_pc = min(keys) % 12
        declared_bass_pc = expectation['declared_bass_pc']
        bass_matches = None if declared_bass_pc is None else observed_bass_pc == declared_bass_pc
        reasons = []
        if set(rel) - expected:
            reasons.append('pitch_class_outside_declared_degrees')
        if not set(rel) & expected:
            reasons.append('no_observed_pitch_class_in_declared_degrees')
        if bass_matches is False:
            reasons.append('observed_bass_differs_from_declared_bass')
        candidates = [c for c in chord_candidates(keys) if c['root_pc'] == root]
        segments.append(dict(cited,
            classification='discordant' if reasons else 'concordant',
            reasons=reasons,
            fundamental_present=0 in rel,
            fundamental_absent=0 not in rel,
            declared_fifth_relative_pcs=sorted(fifths),
            fifth_present=bool(fifths & set(rel)),
            fifth_omitted=bool(fifths) and not fifths & set(rel),
            missing_declared_relative_pcs=sorted(expected - set(rel)),
            outside_declared_relative_pcs=sorted(set(rel) - expected),
            observed_bass_key=min(keys),
            observed_bass_pc=observed_bass_pc,
            observed_bass_relative_pc=(observed_bass_pc - root) % 12,
            observed_bass_is_root=observed_bass_pc == root,
            declared_bass_pc=declared_bass_pc,
            observed_bass_matches_declared_bass=bass_matches,
            chord_candidates_at_declared_root=candidates,
            voicing_geometry=voicing_geometry(keys)))
    out = dict(base, midi_segments=segments,
               excluded_melody_only_segments=melody_only)
    if not segments:
        return dict(out, classification='non_confrontable',
                    reasons=['no_accompaniment_segment_overlapping_declared_span'])
    out['fundamental_absent'] = any(s['fundamental_absent'] for s in segments)
    out['fifth_omitted'] = any(s['fifth_omitted'] for s in segments)
    out['observed_bass_relative_pcs'] = sorted(
        {s['observed_bass_relative_pc'] for s in segments})
    matches = [s['observed_bass_matches_declared_bass'] for s in segments
               if s['observed_bass_matches_declared_bass'] is not None]
    out['observed_bass_matches_declared_bass'] = all(matches) if matches else None
    discordant = [s for s in segments if s['classification'] == 'discordant']
    return dict(out,
                classification='discordant' if discordant else 'concordant',
                reasons=sorted({r for s in discordant for r in s['reasons']}))


def _idiom_symbol_positions(result):
    if result.get('positions'):
        return list(result['positions'])
    if result.get('bars'):
        return [chord for bar in result['bars'] for chord in bar['chords']]
    return []


def confront_idiom_symbols_with_midi(score, symbols, features=None, *,
                                     idiom_rows=None, paired=False,
                                     alignment=EXACT_QUARTER_ALIGNMENT):
    """Confront every symbol occurring under the written idioms with MIDI.

    Symbols are collected from the positions/bars of the declared blues
    windows and turnaround formulas produced by ``jazz_idiom_context``
    (kinds in ``CONFRONTED_IDIOM_KINDS``; computed here when not
    supplied), deduplicated by span/root/declared degrees, with every
    idiom context that cites
    the symbol preserved.  Without an explicitly paired MIDI source
    every collected symbol is non-confrontable with the abstention
    reason stated; no segment is fabricated.
    """
    if idiom_rows is None:
        idiom_rows = jazz_idiom_context(score, symbols)
    frames = None
    if paired and features is not None:
        frames, _excluded = _midi_active_frames(features)
    collected = {}
    for result in idiom_rows:
        if result.get('kind') not in CONFRONTED_IDIOM_KINDS:
            continue
        for row in _idiom_symbol_positions(result):
            key = (tuple(row.get('span_ticks') or []), row.get('root_pc'),
                   tuple(tuple(d) for d in row.get('degree_coordinates') or []),
                   tuple(row.get('direction_indices') or []))
            entry = collected.setdefault(key, {'row': row, 'contexts': []})
            context = {'kind': result.get('kind'),
                       'span_ticks': list(result.get('span_ticks') or [])}
            if context not in entry['contexts']:
                entry['contexts'].append(context)
    rows = []
    for entry in collected.values():
        confronted = confront_declared_symbol_with_midi(
            entry['row'], features, paired=paired, alignment=alignment,
            score_ticks_per_quarter=(score or {}).get('ticks_per_quarter'),
            frames=frames)
        confronted['idiom_contexts'] = entry['contexts']
        rows.append(confronted)
    rows.sort(key=lambda r: (r['declared']['span_ticks'] or [0],
                             r['declared']['root_pc'] or 0))
    if not paired or features is None:
        status = 'abstained_no_paired_midi_source_declared'
    elif not rows:
        status = 'no_declared_symbol_under_blues_or_turnaround_idiom'
    else:
        status = 'confronted'
    return {'status': status, 'source': 'declared_symbol_vs_paired_midi',
            'paired_source_declared': bool(paired and features is not None),
            'alignment': alignment,
            'rows': rows}


def summarize_symbol_midi_confrontation(context):
    """Compact counts for a confrontation context; abstention stays explicit."""
    rows = context.get('rows', [])
    by_classification = Counter(r['classification'] for r in rows)
    examples = {}
    for classification in ('concordant', 'discordant', 'non_confrontable'):
        picked = []
        for r in rows:
            if r['classification'] != classification or len(picked) >= 3:
                continue
            picked.append({
                'declared': r['declared'],
                'reasons': r['reasons'],
                'fundamental_absent': r['fundamental_absent'],
                'fifth_omitted': r['fifth_omitted'],
                'observed_bass_relative_pcs': r['observed_bass_relative_pcs'],
                'midi_segment_spans': [s['span_ticks_midi'] for s in r['midi_segments']],
                'idiom_contexts': r.get('idiom_contexts', [])})
        examples[classification] = picked
    return {'status': context.get('status'),
            'paired_source_declared': context.get('paired_source_declared'),
            'alignment': context.get('alignment'),
            'confronted_symbol_count': len(rows),
            'classification_counts': dict(by_classification),
            'fundamental_absent_symbol_count': sum(
                r['fundamental_absent'] is True for r in rows),
            'fifth_omitted_symbol_count': sum(
                r['fifth_omitted'] is True for r in rows),
            'declared_bass_mismatch_symbol_count': sum(
                r['observed_bass_matches_declared_bass'] is False for r in rows),
            'midi_segment_count': sum(len(r['midi_segments']) for r in rows),
            'melody_only_excluded_segment_count': sum(
                len(r['excluded_melody_only_segments']) for r in rows),
            'examples': examples,
            'limits': symbol_midi_confrontation_limits()}


def symbol_midi_confrontation_limits():
    return ['paired source must be explicitly declared by the caller; '
            'without it the confrontation abstains instead of aligning silently',
            'alignment is exact quarter coordinates with zero offset; '
            'no clock map is discovered and performed timing deviations '
            'outside that contract are not confronted',
            'a cited segment is a stable active-key frame with at least two '
            'pitch classes; melody-only frames are excluded and cited as such',
            'fundamental absence and fifth omission are recorded voicing '
            'omissions, not by themselves discordances; pitch classes outside '
            'the declared degrees, or an observed bass contradicting an '
            'explicitly declared bass, are discordant',
            'concordance compares pitch classes with the declared degrees; '
            'it certifies no spelling, voice identity, function, genre or '
            'performance intention']
