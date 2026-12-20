"""Read a restricted, explicitly voiced Humdrum **kern score.

Independent clocks for fixed spines; labelled sic/ossia branches and synchronized
unlabelled spine splits, including successive splits, are allowed, and a split of the
final two spines may be closed by its terminal merge. Asynchronous or unmatched spine
operations are refused. Chords are preserved as grouped attacks, including uniform
chord ties, not split into voices.
"""
from .kern_rhythm import reciprocal_ticks
from pathlib import Path
import re
from hashlib import sha256


TOKEN = re.compile(r'^[{(]*\[?y*(\d+)(?:%(\d+))?(\.*)x*(r|[A-Ga-g]+)([#n-]*)')
METER = re.compile(r'^\*M([1-9]\d*)/([1-9]\d*)(?:%([1-9]\d*))?$')


def _token(token, ppq):
    match = TOKEN.match(token)
    if not match or 'q' in token or 'Q' in token:
        raise ValueError('Unsupported kern rhythm or pitch: '+token)
    number,ratio,dots,letters,acc = match.groups()
    duration = reciprocal_ticks(number,ratio,dots,ppq)
    if letters=='r':
        return int(duration),None,None
    if len(set(letters))!=1 or ('n' in acc and acc!='n') or ('#' in acc and '-' in acc):
        raise ValueError('Unsupported kern pitch spelling: '+token)
    letter = letters[0].lower()
    octave = 3+len(letters) if letters.islower() else 4-len(letters)
    degree = 'cdefgab'.index(letter)
    key = 12*(octave+1)+(0,2,4,5,7,9,11)[degree]+acc.count('#')-acc.count('-')
    return int(duration),key,octave*7+degree


def read_kern(path: Path, ppq=480):
    """Return literal notation events with source rows, primary reading only."""
    if ppq<=0:
        raise ValueError('PPQ must be positive')
    raw = path.read_bytes()
    voices = None
    ticks = []
    ties = []
    branch = None
    branch_row = None
    chosen = None
    ended = False
    terminal_merged = False
    open_splits = []
    splits_awaiting_first_data = []
    measures = []
    meters = []
    sections = []
    written_events = []
    line_starts = {}
    staff_labels = []
    spine_topology = []
    part_declarations = []
    def _shifted_label(label, threshold):
        if not label.startswith('spine:'):
            return label
        number = int(label.split(':',1)[1])
        return f'spine:{number+1}' if number>=threshold else label
    def _shifted_id(value, threshold):
        match = re.match(r'^spine:(\d+):row:', value or '')
        if not match or int(match[1])<threshold:
            return value
        return f'spine:{int(match[1])+1}:row:'+value[match.end():]
    def _materialise_split(parent, split_row, first_data_row):
        if len(set(ticks))!=1 or any(ties):
            raise ValueError('Unsupported unlabelled spine split')
        insert = parent+1
        threshold = insert+1
        tick = ticks[parent]
        for voice in voices:
            for event in voice:
                event['id'] = _shifted_id(event['id'], threshold)
        for event in written_events:
            event['line'] = _shifted_label(event['line'], threshold)
            event['id'] = _shifted_id(event['id'], threshold)
            event['tie_chain_id'] = _shifted_id(event['tie_chain_id'], threshold)
        for declaration in part_declarations:
            declaration['line'] = _shifted_label(declaration['line'], threshold)
        for entry in spine_topology:
            for key in ('line','parent'):
                if key in entry:
                    entry[key] = _shifted_label(entry[key], threshold)
            for key in ('children','inputs'):
                if key in entry:
                    entry[key] = [_shifted_label(label, threshold) for label in entry[key]]
        new_line = f'spine:{threshold}'
        rebuilt = {}
        for label, start in line_starts.items():
            rebuilt[_shifted_label(label, threshold)] = start
            if label == f'spine:{parent+1}':
                rebuilt[new_line] = tick
        line_starts.clear()
        line_starts.update(rebuilt)
        voices.insert(insert, [])
        ticks.insert(insert, tick)
        ties.insert(insert, None)
        staff_labels.insert(insert, staff_labels[parent])
        entry = {'kind':'spine_split','tick':tick,'source_row':split_row,
                 'first_data_row':first_data_row,'parent':f'spine:{parent+1}',
                 'children':[f'spine:{parent+1}', new_line]}
        spine_topology.append(entry)
        open_splits.append(entry)
        if first_data_row is None:
            splits_awaiting_first_data.append(entry)
        return entry
    def _flush_first_data_row(row):
        for entry in splits_awaiting_first_data:
            entry['first_data_row'] = row
        splits_awaiting_first_data.clear()
    for row,line in enumerate(raw.decode('utf-8').splitlines(),1):
        if line.startswith('!!section:') and voices is not None:
            if len(set(ticks))==1:
                sections.append({'tick':ticks[0],'label':line.split(':',1)[1].strip(),'source_row':row})
        if not line or line.startswith('!'):
            if line.startswith('!') and not line.startswith('!!') and voices is not None and branch is None:
                comments=line.split('\t')
                if len(comments)==len(voices):
                    for i,comment in enumerate(comments):
                        if comment.startswith('!LO:TX:') and 'canon' in comment.casefold():
                            part_declarations.append({'line':f'spine:{i+1}','tick':ticks[i],
                                'source_row':row,'kind':'canon_annotation','source_token':comment})
            continue
        fields = line.split('\t')
        if voices is None:
            if not all(f=='**kern' for f in fields):
                raise ValueError('Only explicitly separated kern spines are supported')
            voices = [[] for _ in fields]
            ticks = [0]*len(fields)
            ties = [None]*len(fields)
            staff_labels = [None]*len(fields)
            line_starts = {f"spine:{i+1}": 0 for i in range(len(fields))}
            continue
        if ended:
            raise ValueError('Data after spine termination')
        if all(f=='*-' for f in fields):
            if branch is not None or splits_awaiting_first_data or len(fields)!=len(voices)-int(terminal_merged):
                raise ValueError('Unsupported spine termination')
            ended = True
            continue
        if terminal_merged and not all(f.startswith('=') for f in fields):
            raise ValueError('Data after terminal spine merge')
        if '*^' in fields:
            if terminal_merged or chosen is not None or fields.count('*^')!=1 or any(f not in ('*','*^') for f in fields):
                raise ValueError('Unsupported spine split')
            if branch is not None:
                if len(fields)!=len(voices)+1:
                    raise ValueError('Unsupported spine split')
                _materialise_split(branch, branch_row, None)
                branch = branch_row = None
            else:
                if len(fields)!=len(voices):
                    raise ValueError('Unsupported spine split')
                last_two = [f'spine:{len(voices)-1}', f'spine:{len(voices)}']
                if any(entry['children']==last_two for entry in open_splits):
                    raise ValueError('Unsupported spine split')
            branch = fields.index('*^')
            branch_row = row
            continue
        if '*v' in fields:
            if branch is not None and chosen is not None:
                if (len(fields)!=len(voices)+1 or fields[branch:branch+2]!=['*v','*v'] or any(f!='*' for f in fields[:branch]+fields[branch+2:])):
                    raise ValueError('Unsupported spine merge')
                branch = chosen = None
                branch_row = None
                continue
            last_two = [f'spine:{len(voices)-1}', f'spine:{len(voices)}'] if len(voices)>1 else []
            candidate = next((entry for entry in open_splits if entry['children']==last_two), None)
            if branch is not None or candidate is None:
                raise ValueError('Unsupported spine merge')
            if (len(fields)!=len(voices) or fields[-2:]!=['*v','*v'] or any(f!='*' for f in fields[:-2])
                    or len(set(ticks))!=1 or any(ties)):
                raise ValueError('Unsupported terminal spine merge')
            candidate['kind'] = 'terminal_split'
            open_splits.remove(candidate)
            terminal_merged = True
            spine_topology.append({'kind':'terminal_merge','tick':ticks[-1],'source_row':row,
                'inputs':list(last_two)})
            continue
        if branch is not None and chosen is None:
            if len(fields)==len(voices)+1 and set(fields[branch:branch+2])=={'*S/sic','*S/ossia'}:
                chosen = fields.index('*S/sic')
                spine_topology.append({'kind':'editorial_reading_selected','source_row':row,'split_source_row':branch_row,
                    'line':f'spine:{branch+1}','tick':ticks[branch],'reading':'sic','excluded':'ossia'})
                continue
            if (len(fields)!=len(voices)+1 or len(set(ticks))!=1
                    or any(ties) or any(f.startswith(('*','!','=')) for f in fields)):
                raise ValueError('Unsupported unlabelled spine split')
            _materialise_split(branch, branch_row, row)
            branch = branch_row = None
            _flush_first_data_row(row)
        if any(f in ('*x','*+','*-') or f.startswith('**') for f in fields):
            raise ValueError('Unsupported spine operation')
        columns = list(range(len(fields)))
        if branch is not None:
            remove = branch+1 if chosen==branch else branch
            del fields[remove]
            del columns[remove]
        if len(fields)!=len(voices)-int(terminal_merged):
            raise ValueError('Unexpected spine count at row '+str(row))
        if all(f.startswith('*') or f.startswith('!') for f in fields):
            for i, field in enumerate(fields):
                if field.startswith(('*I"','*clef','*k[')):
                    part_declarations.append({'line':f'spine:{i+1}','tick':ticks[i],'source_row':row,
                                              'kind':'part_name' if field.startswith('*I"') else 'clef' if field.startswith('*clef') else 'key_signature',
                                              'source_token':field})
                if field.startswith(('*met(', '*rscale:')):
                    part_declarations.append({'line':f'spine:{i+1}','tick':ticks[i],'source_row':row,
                        'kind':'mensuration_sign' if field.startswith('*met(') else 'editorial_rscale',
                        'source_token':field})
                if re.fullmatch(r'\*[a-gA-G][#-]*:', field):
                    part_declarations.append({'line':f'spine:{i+1}','tick':ticks[i],'source_row':row,
                                              'kind':'encoded_key_designation','source_token':field})
                staff = re.fullmatch(r'\*staff(\d+)', field)
                if staff:
                    staff_labels[i] = staff[1]
                    spine_topology.append({'kind':'staff_declaration','line':f'spine:{i+1}',
                        'staff':staff[1],'tick':ticks[i],'source_row':row})
            if any(f.startswith('*M') and not f.startswith('*MM') for f in fields):
                match = METER.fullmatch(fields[0]) if len(set(fields))==1 and len(set(ticks))==1 else None
                signature = [int(match[1]),int(match[2]),int(match[3] or 1)] if match else None
                meters.append({'tick':min(ticks),'signature':signature,'source_row':row,
                               'source_tokens':fields})
            continue
        if all(f.startswith('=') for f in fields):
            # The trailing '-' hides a printed barline; the numeric time boundary remains.
            same_number = len({f.rstrip('-') for f in fields})==1 and all(re.fullmatch(r'=\d+-?',f) for f in fields)
            if len(set(ticks))!=1 or (len(set(fields))!=1 and not same_number):
                raise ValueError('Asynchronous or mismatched barline at row '+str(row))
            _flush_first_data_row(row)
            measures.append({'label':fields[0], 'tick':ticks[0], 'source_row':row,'source_labels':fields})
            continue
        _flush_first_data_row(row)
        for i,field in enumerate(fields):
            if field=='.':
                continue
            tokens = field.split()
            parsed = [_token(t,ppq) for t in tokens]
            if len({p[0] for p in parsed})!=1:
                raise ValueError('Unsupported unequal durations in chord at row '+str(row))
            duration = parsed[0][0]
            onset,release = ticks[i],ticks[i]+duration
            ticks[i] = release
            # Retain literal segments alongside the existing merged attack inventory.
            # Invalid ties/chords still fail the original checks below; no partial result.
            address = f'spine:{i+1}'
            for token, (_, key, degree) in zip(tokens, parsed):
                continuation = key is not None and ('_' in token or ']' in token)
                root = ties[i]['source_row'] if continuation and ties[i] is not None else row
                suffix = ':rest' if key is None else f':chord:{key}:{degree}' if len(tokens)>1 else ''
                written_events.append({'id': f'{address}:row:{row}{suffix}', 'line': address,
                    'kind': 'rest' if key is None else 'pitched', 'onset_tick': onset,
                    'release_tick': release, 'attack': key is not None and not continuation,
                    'tie_chain_id': None if key is None else f'{address}:row:{root}{suffix}',
                    'source_row': row, 'source_column': columns[i]+1, 'staff': staff_labels[i],
                    'midi_key': key, 'diatonic_index': degree,
                    'phrase_start_marks': token.count('{'), 'phrase_end_marks': token.count('}'),
                    'fermata_mark': ';' in token})
            if len(tokens)>1:
                if any(p[1] is None for p in parsed):
                    raise ValueError('Rest mixed with chord at row '+str(row))
                markers = [tuple(c for c in '[_]' if c in t) for t in tokens]
                if len(set(markers))!=1 or markers[0] not in ((),('[',),('_',),(']',)):
                    raise ValueError('Unsupported mixed chord ties at row '+str(row))
                marker = markers[0]
                pitches = sorted((p[1],p[2]) for p in parsed)
                if len(set(pitches))!=len(pitches):
                    raise ValueError('Ambiguous repeated chord pitch at row '+str(row))
                pending = ties[i]
                if marker in (('_',),(']',)):
                    if (pending is None or pending['kind']!='chord_barrier' or pending['release_tick']!=onset
                            or sorted(zip(pending['midi_keys'],pending['diatonic_indices']))!=pitches):
                        raise ValueError('Unmatched chord tie at row '+str(row))
                    pending['release_tick'] = release
                    pending['source_rows'].append(row)
                    if marker==(']',):
                        ties[i] = None
                    continue
                if pending is not None:
                    raise ValueError('New chord before tie ends at row '+str(row))
                event = {'kind':'chord_barrier','onset_tick':onset,'release_tick':release,
                         'source_row':row,'source_column':columns[i]+1,'source_rows':[row],'attack_count':len(tokens),
                         'id':f'spine:{i+1}:row:{row}:chord',
                         'midi_keys':[p[1] for p in parsed],'diatonic_indices':[p[2] for p in parsed]}
                voices[i].append(event)
                if marker==('[',):
                    ties[i] = event
                continue
            token = tokens[0]
            _,key,degree = parsed[0]
            if key is None:
                if ties[i] is not None:
                    raise ValueError('Rest interrupts tie at row '+str(row))
                continue
            if '_' in token or ']' in token:
                pending = ties[i]
                if pending is None or pending['kind']!='note' or pending['release_tick']!=onset or (pending['midi_key'],pending['diatonic_index'])!=(key,degree):
                    raise ValueError('Unmatched tie continuation at row '+str(row))
                pending['release_tick'] = release
                pending['key_duration_ticks'] = release-pending['onset_tick']
                pending['source_rows'].append(row)
                if ']' in token:
                    ties[i] = None
                continue
            if ties[i] is not None:
                raise ValueError('New attack before tie ends at row '+str(row))
            note = {'kind':'note','id':f'spine:{i+1}:row:{row}', 'midi_key':key,'diatonic_index':degree,
                    'onset_tick':onset,'release_tick':release,'key_duration_ticks':duration,
                    'source_row':row,'source_column':columns[i]+1,'source_rows':[row]}
            voices[i].append(note)
            if '[' in token:
                ties[i] = note
    if not ended or branch is not None or splits_awaiting_first_data or any(ties) or len(set(ticks))!=1:
        raise ValueError('Incomplete or asynchronous kern score')
    return {'sha256':sha256(raw).hexdigest(),'ticks_per_quarter':ppq,'end_tick':ticks[0],
            'spines':{f'spine:{i+1}':ns for i,ns in enumerate(voices)},'barlines':measures,
            'reading':'sic; ossia excluded; ornaments not expanded; chords not separated',
            'terminal_split_preserved':terminal_merged,'meter_regions':meters,'section_markers':sections,
            'written_events':written_events,'line_start_ticks':line_starts,'spine_topology':spine_topology,'part_declarations':part_declarations}


def monophonic_runs(events):
    """Chord events interrupt the search; rests are encoded in attack dates."""
    run = []
    for event in events:
        if event['kind']=='note':
            run.append(event)
        else:
            if run:
                yield run
            run = []
    if run:
        yield run
