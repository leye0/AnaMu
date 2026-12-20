"""Candidate predominant paths; no media, key assertion or creative search."""
from .tonal_relations import collection, dominant_roots, tonic_modes
from .tonal_context import diatonic_roles
from .chromatic_relations import pcs, directed_lines
from .voice_leading import six_four_relations, motion


def preparation_shapes(frame, tonic):
    """Relative collections, not chord names certified by spelling or function."""
    pitches = pcs(frame)
    bass = min(frame['keys']) % 12
    for mode in ('major', 'natural_minor'):
        for role in diatonic_roles(frame['keys'], tonic, mode):
            if role['degree'] in (2, 4):
                yield {'family': 'diatonic_predominant', 'mode': mode, **role,
                       'bass_interval_from_root': (bass-role['root_pc']) % 12}
    if pitches == collection(tonic, (1, 5, 8)):
        yield {'family': 'neapolitan', 'root_pc': (tonic+1)%12,
               'bass_interval_from_root': (bass-tonic-1)%12,
               'first_inversion': bass == (tonic+5)%12}
    # The German collection already has a richer competing-reading evaluator
    # in chromatic_relations. Do not issue duplicate German interpretations.
    for family, intervals in (('italian_sixth', (0, 6, 8)),
                              ('french_sixth', (0, 2, 6, 8))):
        if pitches == collection(tonic, intervals):
            yield {'family': family, 'lowered_sixth_in_bass': bass == (tonic+8)%12}


def dominant_paths(frames, i):
    """A direct dominant or a 6/4 then dominant, with explicit evidence tier."""
    for j in range(i+1, min(i+3, len(frames))):
        v = frames[j]
        for root, quality in dominant_roots(v['keys']):
            tonic = (root+5)%12
            six_four = None
            if j == i+2:
                middle = frames[i+1]
                if (min(middle['keys'])%12 != root or min(v['keys']) != min(middle['keys'])
                        or pcs(middle) not in (collection(tonic, (0,3,7)), collection(tonic, (0,4,7)))):
                    continue
                lines = middle.get('lines')
                basses = [k for k,p in (lines or {}).items() if p == min(middle['keys'])]
                six_four = []
                if len(basses) == 1:
                    six_four = [r for r in six_four_relations(frames[i].get('lines'), lines,
                                  v.get('lines'), basses[0]) if r['relation']=='cadential_six_four_candidate']
            yield j, root, quality, six_four


def predominant_relations(frames):
    """Evaluate local paths and retain compatible alternatives without ranking them.

    Caller supplies contiguous frames and (if available) aligned source lines.
    An earlier adjacent tonic and a following tonic arrival are independent
    pieces of evidence; neither is assumed from the preparation alone.
    """
    for i, frame in enumerate(frames):
        for j, root, quality, six_four in dominant_paths(frames, i):
            tonic = (root+5)%12
            shapes = list(preparation_shapes(frame, tonic))
            if not shapes:
                continue
            prior = tonic_modes(frames[i-1]['keys'], tonic, min(frames[i-1]['keys'])) if i else []
            after = tonic_modes(frames[j+1]['keys'], tonic, min(frames[j+1]['keys'])) if j+1<len(frames) else []
            destination = frames[i+1]
            a,b = frame.get('lines'), destination.get('lines')
            # Unknown correspondence is not a negative observation.
            moves = motion(a,b) if a is not None and b is not None else None
            # A preparation may itself be the arrival in a different center.
            incoming = []
            if i:
                for incoming_root, incoming_quality in dominant_roots(frames[i-1]['keys']):
                    incoming_tonic = (incoming_root+5)%12
                    modes = tonic_modes(frame['keys'], incoming_tonic, min(frame['keys']))
                    if incoming_quality == 'seventh' and modes and incoming_tonic != tonic:
                        incoming.append({'tonic_pc': incoming_tonic, 'modes': modes, 'edge_indices': [i-1,i]})
            for shape in shapes:
                family = shape['family']
                # Ordinary ii/IV motion is frequent: retain it only with a tonic anchor.
                if family == 'diatonic_predominant' and not (prior or after):
                    continue
                indices = set(range(i,j+1))
                if prior or incoming: indices.add(i-1)
                if after: indices.add(j+1)
                relation = dict(shape, relation='predominant_path_candidate', frame_index=i,
                                evidence_indices=sorted(indices), target_tonic_pc=tonic,
                                dominant_root_pc=root, dominant_quality=quality,
                                dominant_frame_index=j, dominant_in_root_position=min(frames[j]['keys'])%12==root,
                                route='direct' if six_four is None else 'via_six_four_collection',
                                cadential_six_four_line_candidates=six_four,
                                preceding_tonic_modes=prior, subsequent_tonic_modes=after,
                                line_motion_semitones=moves,
                                incoming_other_center_arrivals=incoming)
                if family in ('italian_sixth','french_sixth'):
                    relation.update(lowered_sixth_down_lines=directed_lines(frame,destination,(tonic+8)%12,-1),
                                    raised_fourth_up_lines=directed_lines(frame,destination,(tonic+6)%12,1))
                if family=='neapolitan':
                    relation['lowered_second_down_to_tonic_lines'] = directed_lines(frame,destination,(tonic+1)%12,-1)
                    relation['lowered_second_down_to_leading_tone_lines'] = directed_lines(frame,destination,(tonic+1)%12,-2)
                yield relation
