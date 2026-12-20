"""Written pair trajectories with contextual fourths and entry evidence.

Source spines remain explicit; chords contribute bass context but never invent
voices. No historical style, phrase or perceptual judgement is asserted.
"""
from collections import defaultdict, Counter
from .modal_counterpoint import pair_runs, clausula_geometry
from .notation_relations import spelled_interval
from .pair_motion import pair_motion_geometry, written_perfect_evidence, unison_path_relations
from .ornament_episodes import episode_roles, ornament_role_network
from .contrapuntal_relations import stepwise_ornament_role
from .suspension_chains import local_suspension_links
from .modal_cadences import modal_cadence_context
from .score_tonal_context import written_frames
from .tonal_voice_paths import written_tonal_tendencies
from .voice_support import voice_support_context
from .contrapuntal_hierarchy import contrapuntal_hierarchy
from .vertical_consonance import consonance_context
from .registered_exchange import conditional_exchange_runs


def _frames(spines):
    starts, ends = defaultdict(list), defaultdict(list)
    for line, events in spines.items():
        for event in events:
            starts[event['onset_tick']].append((line, event))
            ends[event['release_tick']].append(event['id'])
    dates = sorted(starts.keys() | ends.keys())
    active = {}
    for tick, stop in zip(dates, dates[1:]):
        for uid in ends[tick]:
            active.pop(uid, None)
        for line, event in starts[tick]:
            active[event['id']] = (line, event)
        by_line = defaultdict(list)
        keys = []
        for line, n in active.values():
            by_line[line].append(n)
            keys.extend([n['midi_key']] if n['kind']=='note' else n['midi_keys'])
        explicit = {line: ns[0] for line, ns in by_line.items()
                    if len(ns)==1 and ns[0]['kind']=='note'}
        yield {'span':[tick,stop], 'lines':{k:n['midi_key'] for k,n in explicit.items()},
               'line_note_ids':{k:n['id'] for k,n in explicit.items()},
               'bass_key':min(keys) if keys else None,
               'chord_or_overlap_lines':sorted(set(by_line)-set(explicit))}


def written_interval(a,b):
    """Registered generic interval and quality, not inferred from pitch class."""
    if (a['midi_key'],a['diatonic_index']) > (b['midi_key'],b['diatonic_index']):
        a,b = b,a
    steps = b['diatonic_index']-a['diatonic_index']
    gap = b['midi_key']-a['midi_key']
    if steps < 0:
        return {'generic_number':None,'semitones':gap,'quality':'inconsistent_order','family':'unclassified'}
    spelled = spelled_interval({'key':a['midi_key'],'diatonic':a['diatonic_index']},
                               {'key':b['midi_key'],'diatonic':b['diatonic_index']})
    degree = steps%7
    quality = spelled['quality']
    if quality=='perfect' and degree==3:
        family = 'fourth_contextual'
    elif (quality=='perfect' and degree in (0,4)) or (quality in ('major','minor') and degree in (2,5)):
        family = 'consonant'
    else:
        family = 'dissonant'
    return {'generic_number':steps+1,'semitones':gap,'quality':quality,'family':family}


def _enrich(row, frames, notes):
    ns = [notes[uid] for uid in row['note_ids']]
    interval = written_interval(*ns)
    lower = min(row['pitches'])
    bass_ticks = sum(frames[i]['span'][1]-frames[i]['span'][0] for i in row['frame_indices']
                     if frames[i]['bass_key']==lower)
    a,b = row['span_ticks']
    label = interval['family']
    if label=='fourth_contextual':
        label = ('bass_fourth' if bass_ticks==b-a else 'upper_fourth_contextual' if not bass_ticks
                 else 'mixed_fourth_context')
    return dict(row, written_interval=interval, interval_context=label,
                pair_lower_pitch_is_bass_ticks=bass_ticks,
                source_rows=[n['source_rows'] for n in ns],
                attack_ticks=[n['onset_tick'] for n in ns],
                written_tie_present=[len(n['source_rows'])>1 for n in ns])


def _step(a,b):
    return abs(a['diatonic_index']-b['diatonic_index'])==1 and abs(a['midi_key']-b['midi_key']) in (1,2)


def _role(before, phases, after, notes):
    """Compare a whole consecutive dissonant span, not isolated verticals."""
    first,last = phases[0],phases[-1]
    options = []
    for p in (0,1):
        q = 1-p
        n = notes[first['note_ids'][p]]
        pre = notes[before['note_ids'][p]] if before else None
        post = notes[after['note_ids'][p]] if after else None
        retained = bool(before and before['note_ids'][p]==n['id'])
        stable = all(x['note_ids'][p]==n['id'] for x in phases)
        partner_stable = bool(before and after and all(x['note_ids'][q]==before['note_ids'][q] for x in [*phases,after]))
        prepared = bool(before and before['interval_context']=='consonant')
        resolved = bool(after and after['interval_context']=='consonant')
        out_step = bool(post and _step(notes[last['note_ids'][p]],post))
        in_step = bool(pre and _step(pre,n))
        kind = None
        if retained and stable and prepared and before['pitches'][q]!=first['pitches'][q]:
            kind = 'prepared_held_step_resolution' if resolved and out_step else 'prepared_held_resolution_not_established'
        elif len(phases)==1 and pre and post and not retained and prepared and resolved and partner_stable and out_step:
            if in_step:
                kind = stepwise_ornament_role(n['midi_key']-pre['midi_key'], post['midi_key']-n['midi_key'],
                    pre['midi_key']==post['midi_key'] and pre['diatonic_index']==post['diatonic_index'])
            elif abs(n['midi_key']-pre['midi_key'])>2:
                kind = 'leap_approached_step_resolution'
        if kind:
            options.append({'role':kind,'line_index':p,'partner_index':q,'patient_note_id':n['id'],
                            'patient_held_through_dissonance':stable,'prepared':prepared,'resolved_consonance':resolved,
                            'step_resolution':out_step,'resolution_direction':None if not post else post['midi_key']-notes[last['note_ids'][p]]['midi_key'],
                            'partner_same_event_at_resolution':bool(after and last['note_ids'][q]==after['note_ids'][q]),
                            'partner_stationary_pitch_at_resolution':bool(after and last['pitches'][q]==after['pitches'][q]),
                            'patient_written_tie_present':len(n['source_rows'])>1,
                            'resolution_note_id':post['id'] if post and out_step and resolved else None})
    return options


def _entry_context(pair, phases, entries):
    start,end = phases[0]['span_ticks'][0], phases[-1]['span_ticks'][1]
    selected = {uid for phase in phases for uid in phase['note_ids']}
    active, members = [], []
    for i,e in entries:
        best=e['best']
        a,b=best['span_ticks']
        if a<end and start<b:
            active.append(i)
            if e['line'] in pair and selected.intersection(best.get('realization_note_ids',best['note_ids'])):
                members.append(i)
    return {'concurrent_complete_entry_indices':active,'entry_indices_with_encounter_note_ids':members}


def _perfect(a,b,notes):
    relation = clausula_geometry(a,b)
    if not relation:
        return None
    if not all(_step(notes[x],notes[y]) for x,y in zip(a['note_ids'],b['note_ids'])):
        return None
    first,last=a['written_interval'],b['written_interval']
    if first['family']!='consonant' or last['quality']!='perfect' or last['generic_number']%7!=1:
        return None
    return relation


def patient_network(episodes):
    """Join evidence sharing a patient note or a resolved-to-next patient note.

    Multiple partners do not become multiple patient notes. Linked resolution
    is a local chain candidate, not a historically certified suspension chain.
    """
    by_patient = defaultdict(list)
    for i,e in enumerate(episodes):
        for role in e['roles']:
            if role['role']!='prepared_held_step_resolution':
                continue
            by_patient[role['patient_note_id']].append({'episode_index':i,
                'patient_line':e['lines'][role['line_index']],
                'partner_line':e['lines'][role['partner_index']],
                'resolution_note_id':role['resolution_note_id'],
                'dissonance_span_ticks':e['dissonance_span_ticks']})
    groups,edges = [], []
    for uid, relations in sorted(by_patient.items()):
        partners = {r['partner_line'] for r in relations}
        if len(partners)>1:
            concurrent = []
            for i,a in enumerate(relations):
                for b in relations[i+1:]:
                    start=max(a['dissonance_span_ticks'][0],b['dissonance_span_ticks'][0])
                    end=min(a['dissonance_span_ticks'][1],b['dissonance_span_ticks'][1])
                    if start<end and a['partner_line']!=b['partner_line']:
                        concurrent.append({'episode_indices':[a['episode_index'],b['episode_index']],
                                           'shared_ticks':[start,end]})
            groups.append({'patient_note_id':uid,'relations':relations,'concurrent_partner_relations':concurrent})
        for a in relations:
            for b in by_patient.get(a['resolution_note_id'],[]):
                if (a['patient_line']==b['patient_line'] and
                        a['dissonance_span_ticks'][1]<=b['dissonance_span_ticks'][0]):
                    edges.append({'first_episode_index':a['episode_index'],'next_episode_index':b['episode_index'],
                                  'shared_resolution_and_preparation_note_id':a['resolution_note_id'],
                                  'patient_line':a['patient_line'],
                                  'same_partner':a['partner_line']==b['partner_line']})
    return {'distinct_resolved_patient_note_count':len(by_patient),
            'multi_partner_patient_groups':groups,'resolution_to_next_patient_edges':edges}


def score_counterpoint_context(spines, entries, arrivals=(), *, metric_at=None, section_ticks=(), end_tick=None,
                               nonadjacent_min_attacks=2, nonadjacent_allow_transposition=False,
                               nonadjacent_max_pair_checks=2_000_000, nonadjacent_max_pairs=20_000):
    """Relate written pair states to existing recognized entries and arrivals.

    A fourth above another bass remains undecided; it cannot silently become
    either a prepared consonance or a dissonance. Missing pairs split runs.
    """
    frames = list(_frames(spines))
    notes = {n['id']:n for ns in spines.values() for n in ns if n['kind']=='note'}
    complete = [(i,e) for i,e in enumerate(entries) if e['complete']]
    episodes, perfects = [], []
    suspension_links = []
    motions = []
    unison_paths = []
    durations, counts = Counter(), Counter()
    pair_states = run_count = 0
    dissonant = {'dissonant','bass_fourth'}
    for pair, raw in pair_runs(frames):
        run_count += 1
        run = [_enrich(r,frames,notes) for r in raw]
        pair_states += len(run)
        suspension_links.extend(local_suspension_links(pair,run,notes,metric_at))
        unison_paths.extend(dict(path,lines=pair) for path in unison_path_relations(run))
        for r in run:
            label=r['interval_context']
            counts[label]+=1
            durations[label]+=r['span_ticks'][1]-r['span_ticks'][0]
        for i in range(1,len(run)):
            a,b=run[i-1:i+1]
            geometry=pair_motion_geometry(a['pitches'],b['pitches'])
            evidence=written_perfect_evidence(geometry,a['written_interval'],b['written_interval'],
                [notes[uid]['diatonic_index'] for uid in a['note_ids']],
                [notes[uid]['diatonic_index'] for uid in b['note_ids']])
            motions.append(dict(geometry,**evidence,lines=pair,tick=b['span_ticks'][0],
                before_note_ids=a['note_ids'],after_note_ids=b['note_ids'],
                before_source_rows=a['source_rows'],after_source_rows=b['source_rows'],
                same_note_event_lines=[line for line,u,v in zip(pair,a['note_ids'],b['note_ids']) if u==v]))
            candidate=_perfect(a,b,notes)
            if candidate:
                tick=b['span_ticks'][0]
                perfects.append(dict(candidate,lines=pair,phases=[a,b],arrival_tick=tick,
                    entry_context=_entry_context(pair,[b],complete),
                    harmonic_arrival_indices=[j for j,r in enumerate(arrivals) if r['arrival_tick']==tick]))
        i=0
        while i<len(run):
            if run[i]['interval_context'] not in dissonant:
                i+=1
                continue
            j=i+1
            while j<len(run) and run[j]['interval_context'] in dissonant:
                j+=1
            phases=run[i:j]
            before=run[i-1] if i else None
            after=run[j] if j<len(run) else None
            roles=_role(before,phases,after,notes)
            candidates=episode_roles(pair,before,phases,after,notes,basis='written',metric_at=metric_at)
            later=run[j+1] if j+1<len(run) else None
            perfection=_perfect(after,later,notes) if after and later and any(r['role']=='prepared_held_step_resolution' for r in roles) else None
            start,end=phases[0]['span_ticks'][0],phases[-1]['span_ticks'][1]
            episodes.append({'lines':pair,'dissonance_span_ticks':[start,end],'preparation':before,
                'dissonant_phases':phases,'following_state':after,'roles':roles,
                'candidates':candidates,'ornament_status':'alternative_patients' if len(candidates)>1 else 'candidate' if candidates else 'undetermined',
                'perfection_candidate':{'relation':perfection,'phase':later} if perfection else None,
                'entry_context':_entry_context(pair,phases,complete),
                'harmonic_arrival_indices_at_resolution':[k for k,r in enumerate(arrivals) if after and r['arrival_tick']==end]})
            i=j
    episodes.sort(key=lambda x:(x['dissonance_span_ticks'],x['lines']))
    perfects.sort(key=lambda x:(x['arrival_tick'],x['lines']))
    modal_cadences=modal_cadence_context(spines,frames,perfects,metric_at=metric_at,section_ticks=section_ticks,end_tick=end_tick)
    tonal_frames=written_frames(spines)
    supports=voice_support_context(spines,tonal_frames,section_ticks=section_ticks,
        nonadjacent_min_attacks=nonadjacent_min_attacks,
        nonadjacent_allow_transposition=nonadjacent_allow_transposition,
        nonadjacent_max_pair_checks=nonadjacent_max_pair_checks,
        nonadjacent_max_pairs=nonadjacent_max_pairs)
    hierarchy=contrapuntal_hierarchy(spines,tonal_frames,episodes,metric_at=metric_at,
        section_ticks=section_ticks,entries=entries,voice_support=supports,modal_context=modal_cadences)
    return {'relation':'written_counterpoint_in_entry_context','frame_count':len(frames),
            'voice_support_context':supports,
            'conditional_registered_exchanges':conditional_exchange_runs(spines,tonal_frames,written_interval),
            'contrapuntal_hierarchy':hierarchy,
            'vertical_consonance_context':consonance_context(tonal_frames,{n['id']:n for ns in spines.values() for n in ns},written_interval=written_interval),
            'tonal_tendency_paths':written_tonal_tendencies(spines,tonal_frames),
            'pair_run_count':run_count,'pair_state_count':pair_states,
            'states_by_interval_context':dict(sorted(counts.items())),
            'pair_ticks_by_interval_context':dict(sorted(durations.items())),
            'dissonance_episodes':episodes,'patient_network':patient_network(episodes),
            'local_suspension_links':suspension_links,
            'ornament_role_network':ornament_role_network(episodes),
            'pair_motion_transitions':sorted(motions,key=lambda r:(r['tick'],r['lines'])),
            'pair_motion_counts':dict(sorted(Counter(r['motion'] for r in motions).items())),
            'unison_paths':sorted(unison_paths,key=lambda r:(r['unison_span_ticks'],r['lines'])),
            'contrary_perfect_arrivals':perfects,'modal_cadence_context':modal_cadences,
            'role_counts':dict(sorted(Counter(r['role'] for e in episodes for r in e['roles']).items())),
            'historical_style_and_phrase_function':'not_established'}
