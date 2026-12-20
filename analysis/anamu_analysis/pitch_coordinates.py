"""Shared 12-TET registered and diatonic coordinates; no tonal function inferred."""

STEPS = 'CDEFGAB'
NATURAL = (0, 2, 4, 5, 7, 9, 11)


def pitch_coordinates(diatonic, key):
    """Integer coordinates; unknown spelling remains unknown, never guessed."""
    if diatonic is None:
        return {'key': key, 'diatonic': None, 'step': None, 'alter': None, 'octave': None}
    octave, step = divmod(diatonic, 7)
    return {'key': key, 'diatonic': diatonic, 'step': STEPS[step],
            'alter': key - 12 * (octave + 1) - NATURAL[step], 'octave': octave}


def transpose_pitch(pitch, chromatic, diatonic):
    """Apply independently supplied signed semitone and staff-step displacements.

    Does not choose an enharmonic spelling or require the result to fit MIDI.
    Range constraints belong to the input/output adapter.
    """
    origin = pitch['diatonic']
    return pitch_coordinates(None if origin is None or diatonic is None else origin + diatonic,
                             pitch['key'] + chromatic)


def _direction(n):
    return (n > 0) - (n < 0)


def spelled_interval(a, b):
    """Directed registered interval plus written quality, when spelling is known.

    Quality follows staff direction for non-unisons, including altered intervals
    whose chromatic direction is opposite. Unisons retain signed semitones but
    use absolute distance for quality. Compound intervals retain their number.
    """
    semitones = b['key'] - a['key']
    chromatic_class = semitones % 12
    result = {'semitones': semitones, 'chromatic_direction': _direction(semitones),
              'directed_pitch_class_distance': chromatic_class,
              'interval_class': min(chromatic_class, 12 - chromatic_class),
              'same_registered_pitch': semitones == 0}
    if a['diatonic'] is None or b['diatonic'] is None:
        return dict(result, diatonic_steps=None, quality=None, diatonic_direction=None,
                    same_spelling=None, enharmonic_same_pitch=None)
    steps = b['diatonic'] - a['diatonic']
    octaves, simple = divmod(abs(steps), 7)
    distance = semitones * _direction(steps) if steps else abs(semitones)
    delta = distance - (12 * octaves + NATURAL[simple])
    perfect = simple in (0, 3, 4)
    if delta == 0:
        quality, degree = ('perfect' if perfect else 'major'), 0
    elif delta > 0:
        quality, degree = 'augmented', delta
    elif delta == -1 and not perfect:
        quality, degree = 'minor', 0
    else:
        quality, degree = 'diminished', -delta - (0 if perfect else 1)
    return dict(result, diatonic_steps=steps, diatonic_direction=_direction(steps),
                number=abs(steps)+1, simple_number=simple+1, quality=quality,
                alteration_degree=degree, same_spelling=steps == 0 and semitones == 0,
                enharmonic_same_pitch=steps != 0 and semitones == 0)


def apply_interval(pitch, interval):
    """Reconstruct a destination using the same directed relation as analysis."""
    return transpose_pitch(pitch, interval['semitones'], interval['diatonic_steps'])
