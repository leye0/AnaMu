"""Written 6/4 evidence on the same harmonic inventory used for MIDI."""
from .harmonic_geometry import six_four_evidence
from .six_four_inventory import inventory
from .pitch_coordinates import spelled_interval


def notated_six_four(score, frames):
    """Keep score coordinates and explicit voice/tie identities separate.

    A chromatic reading is retained even if the written intervals contradict
    it. A score need not have a corresponding MIDI performance.
    """
    lookup = {n['id']:n for n in score['notes']}
    grid = [(*m['span_ticks'], *m['signature']) for m in score['measures']]
    segments = []
    for f in frames:
        if not segments or segments[-1][-1]['span'][1] != f['span'][0]:
            segments.append([])
        ids = f['note_ids']
        lines = f['lines']
        line_ids = {lookup[i]['line']:i for i in ids} if lines is not None else None
        segments[-1].append(dict(f, ids=ids, line_note_ids=line_ids))
    def spell(e):
        notes = [lookup[i] for i in e['active_note_ids']]
        bass = min(n['concert_pitch']['key'] for n in notes)
        bases = [n for n in notes if n['concert_pitch']['key']==bass]
        rows = []
        for base in bases:
            comparisons = []
            for n in notes:
                iv = spelled_interval(base['concert_pitch'],n['concert_pitch'])
                chromatic = iv['semitones'] % 12
                expected = {0:(1,('perfect',)),5:(4,('perfect',)),
                            8:(6,('minor',)),9:(6,('major',))}.get(chromatic)
                compatible = None if expected is None or iv['quality'] is None else (
                    iv['simple_number']==expected[0] and iv['quality'] in expected[1])
                comparisons.append({'note_id':n['id'],'line':n['line'],
                    'concert_pitch':n['concert_pitch'],'written_pitch':n['written_pitch'],
                    'tie_chain_id':n['tie_chain_id'],'interval_above_concert_bass':iv,
                    'literal_six_four_spelling_compatible':compatible})
            rows.append({'bass_note_id':base['id'],'intervals':comparisons})
        return {'span_ticks':e['span_ticks'],'bass_readings':rows}
    for segment in segments:
        for row in inventory(segment,six_four_evidence,grid,score['ticks_per_quarter']):
            evidence = [spell(e) for e in row['evidence']]
            row['written_evidence'] = evidence
            checks = [i['literal_six_four_spelling_compatible']
                for e in evidence if row['figure_span_ticks'][0]<=e['span_ticks'][0]<row['figure_span_ticks'][1]
                for base in e['bass_readings'] for i in base['intervals']]
            row['figure_spelling_compatible'] = (False if False in checks else
                None if not checks or None in checks else True)
            trace = row['resolution_trace']
            if trace:
                start = next(f for f in segment if f['span']==trace['origin_span_ticks'])
                for line,history in trace['upper_line_histories'].items():
                    origin = lookup[start['line_note_ids'][line]]
                    for h in history:
                        dest = lookup[h['event_id']]
                        h['written_motion_from_origin'] = spelled_interval(
                            origin['written_pitch'],dest['written_pitch'])
                        h['concert_motion_from_origin'] = spelled_interval(
                            origin['concert_pitch'],dest['concert_pitch'])
                        h['same_written_tie_chain_as_origin'] = (
                            origin['tie_chain_id']==dest['tie_chain_id'])
                if trace['completed']:
                    complete = trace['completed']
                    complete['written_step_support_by_line'] = {
                        line: next(h['written_motion_from_origin']['diatonic_steps']==-1
                            for h in trace['upper_line_histories'][line]
                            if h['span_ticks'][0]==tick)
                        for line,tick in complete['resolved_line_ticks'].items()}
            row['coordinate_system'] = 'score_ticks'
            row['ticks_per_quarter'] = score['ticks_per_quarter']
            yield row
