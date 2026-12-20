"""Bounded written melodic paths around a structural suspension target."""
from .contrapuntal_relations import stepwise_ornament_role


def written_step(a,b):
    d=b['diatonic_index']-a['diatonic_index']
    m=b['midi_key']-a['midi_key']
    return abs(d)==1 and abs(m) in (1,2) and d*m>0


def same_pitch(a,b):
    return (a['midi_key'],a['diatonic_index'])==(b['midi_key'],b['diatonic_index'])


def _neighbor_loops(path, target):
    """Repeated target attacks or complete one-step excursions, not deletion."""
    if not path or not same_pitch(path[0],target) or not same_pitch(path[-1],target):
        return None
    roles=[]
    i=0
    while i<len(path)-1:
        if same_pitch(path[i+1],target):
            roles.append({'relation':'target_reattack','note_ids':[path[i]['id'],path[i+1]['id']]})
            i+=1
            continue
        if i+2>=len(path) or not same_pitch(path[i+2],target):
            return None
        a,b,c=path[i:i+3]
        if not written_step(a,b) or not written_step(b,c):
            return None
        role=stepwise_ornament_role(b['midi_key']-a['midi_key'],c['midi_key']-b['midi_key'],True)
        if role!='neighbor':
            return None
        roles.append({'relation':'upper_neighbor' if b['midi_key']>a['midi_key'] else 'lower_neighbor',
                      'note_ids':[a['id'],b['id'],c['id']]})
        i+=2
    return roles


def suspension_patient_path(held, before_target, resolution, unit):
    """Structural target at the midpoint, possibly approached or elaborated.

    Before the midpoint permit early target/neighbor loops or a lower-third
    bypass: held -> lower neighbor of target -> target. After it permit
    closed neighbor loops around the target. Each added event is shorter
    than the structural unit; the final target can last the full unit.
    """
    target=resolution[0]
    if not written_step(held,target) or target['midi_key']>=held['midi_key']:
        return None
    if len(before_target)>6 or len(resolution)>7:
        return None
    if any(n['key_duration_ticks']>=unit for n in before_target):
        return None
    if len(resolution)>1 and any(n['key_duration_ticks']>=unit for n in resolution):
        return None
    before=[]
    if before_target:
        if same_pitch(before_target[0],target):
            before=_neighbor_loops([*before_target,target],target)
            if before is None:
                return None
        elif len(before_target)==1:
            bypass=before_target[0]
            if not (held['diatonic_index']-bypass['diatonic_index']==2
                    and held['midi_key']-bypass['midi_key'] in (3,4)
                    and written_step(bypass,target) and bypass['midi_key']<target['midi_key']):
                return None
            before=[{'relation':'lower_third_bypass','note_ids':[held['id'],bypass['id'],target['id']]}]
        else:
            return None
    after=_neighbor_loops(resolution,target)
    if after is None:
        return None
    return {'before_structural_resolution':before,'during_structural_resolution':after,
            'target_note_id':target['id'],'last_target_note_id':resolution[-1]['id'],
            'structural_reduction':'candidate_only'}


def suspension_agent_path(path):
    """A stable event or a bounded stepwise/rearticulated agent trajectory."""
    if not path or len(path)>4:
        return None
    if any(not (same_pitch(a,b) or written_step(a,b)) for a,b in zip(path,path[1:])):
        return None
    return {'note_ids':[n['id'] for n in path],
            'kind':'stable_event' if len(path)==1 else 'stationary_pitch_reattacked' if all(same_pitch(path[0],n) for n in path) else 'stepwise_mobile',
            'returns_to_initial_pitch':same_pitch(path[0],path[-1]),
            'moves_semitones':[b['midi_key']-a['midi_key'] for a,b in zip(path,path[1:])]}
