"""Bounded pitch relations over written attack positions, not thematic functions."""
from fractions import Fraction
from .melodic_relations import compare_realizations


def compare_thematic_path(reference, response, sign=1, prefix_fraction=Fraction(3, 4), min_segment=5):
    """Compare explicitly corresponding monophonic attacks in diatonic space.

    Exact attack dates relative to the first attack are required. A long prefix
    and a single internal interval rewrite are different kinds of evidence;
    neither entails an integral thematic statement. The signed chromatic
    residuals and actual durations remain observable, not inferred functions.
    """
    prefix_fraction = Fraction(prefix_fraction)
    if sign not in (-1, 1) or not 0 < prefix_fraction <= 1 or min_segment < 3:
        raise ValueError('Invalid thematic comparison parameters')
    length = len(reference)
    if length < 3 or not response or len({n['diatonic_index'] for n in reference}) < 2:
        return None
    response = response[:length]
    if any(b['onset_tick'] <= a['onset_tick'] for notes in (reference, response) for a, b in zip(notes, notes[1:])):
        return None
    shift = response[0]['diatonic_index'] - sign * reference[0]['diatonic_index']
    chromatic_shift = response[0]['midi_key'] - sign * reference[0]['midi_key']
    delay = response[0]['onset_tick'] - reference[0]['onset_tick']
    residuals = [b['diatonic_index'] - sign * a['diatonic_index'] - shift for a, b in zip(reference, response)]
    timing = [b['onset_tick'] - a['onset_tick'] - delay for a, b in zip(reference, response)]
    prefix = next((i for i, (p, t) in enumerate(zip(residuals, timing)) if p or t), len(response))
    required = max(3, -(-length * prefix_fraction.numerator // prefix_fraction.denominator))
    jointures = [i for i in range(1, len(residuals)) if residuals[i] != residuals[i-1]]
    if prefix == length:
        kind = 'integral_diatonic_inversion' if sign == -1 else 'integral_diatonic_transposition'
        matched = length
    elif (len(response) == length and not any(timing) and len(jointures) == 1
          and min(jointures[0], length-jointures[0]) >= min_segment):
        kind = 'single_internal_interval_rewrite'
        matched = length
    elif prefix >= required:
        kind = 'long_thematic_prefix'
        matched = prefix
    else:
        return None
    # Reuse the existing exact chromatic pitch/time evaluator on the affine
    # prefix; a diatonic mirror need not be an exact semitone inversion.
    if len({n['diatonic_index'] for n in reference[:prefix]}) < 2:
        return None
    evidence = response[:matched]
    segments = ([{'attack_offsets': [0, jointures[0]], 'diatonic_offset': shift},
                 {'attack_offsets': [jointures[0], length], 'diatonic_offset': shift+residuals[jointures[0]]}]
                if kind == 'single_internal_interval_rewrite' else
                [{'attack_offsets': [0, prefix], 'diatonic_offset': shift}])
    return {'relation': kind, 'orientation': 'inverted' if sign == -1 else 'direct',
            'pitch_affine_sign': sign, 'diatonic_offset': shift,
            'chromatic_offset_semitones': chromatic_shift,
            'reference_attack_count': length, 'matched_attacks': matched,
            'affine_prefix_attacks': prefix, 'prefix_fraction_required': [prefix_fraction.numerator, prefix_fraction.denominator],
            'minimum_segment_attacks': min_segment,
            'integral_affine_match': prefix == length,
            'affine_segments_half_open': segments,
            'exact_chromatic_prefix_relation': compare_realizations(reference[:prefix], response[:prefix], sign),
            'reference_note_ids': [n['id'] for n in reference],
            'note_ids': [n['id'] for n in evidence],
            'compared_response_note_ids': [n['id'] for n in response],
            'span_ticks': [evidence[0]['onset_tick'], evidence[-1]['release_tick']],
            'diatonic_residuals': residuals, 'onset_residuals_ticks': timing,
            'chromatic_residuals_semitones': [b['midi_key'] - sign * a['midi_key'] - chromatic_shift for a, b in zip(reference, response)],
            'duration_differences_ticks': [b['release_tick']-b['onset_tick']-a['release_tick']+a['onset_tick'] for a, b in zip(reference, response)],
            'internal_jointure_attack_offset': jointures[0] if kind == 'single_internal_interval_rewrite' else None,
            'first_nonmatching_attack_offset': prefix if prefix < len(response) else None,
            'stop_reason': 'reference_complete' if prefix == length else 'divergence' if prefix < len(response) else 'response_window_end'}


def scan_thematic_variants(templates, runs, established_starts, prefix_fraction=Fraction(3, 4), min_segment=5):
    """Additional evidence outside already complete starts; do not count it as entries.

    This conservative first route only uses single-note attack positions. A
    chord is a barrier, not a license to infer a path through its members.
    """
    results = []
    for line, positions in runs:
        for i, position in enumerate(positions):
            if len(position) != 1 or (line, position[0]['onset_tick']) in established_starts:
                continue
            options = []
            for template in templates:
                reference = template['notes']
                response = []
                for p in positions[i:i+len(reference)]:
                    if len(p) != 1:
                        break
                    response.append(p[0])
                for sign in (1, -1):
                    relation = compare_thematic_path(reference, response, sign, prefix_fraction, min_segment)
                    if relation is not None:
                        relation['template_id'] = template['id']
                        relation['response_window_boundary'] = ('reference_length' if len(response) == len(reference) else
                            'chord_barrier' if i+len(response) < len(positions) else 'run_end')
                        options.append(relation)
            if options:
                results.append({'line': line, 'start_tick': position[0]['onset_tick'],
                                'source_row': position[0]['source_row'], 'comparisons': options})
    return sorted(results, key=lambda r: (r['start_tick'], r['line']))
