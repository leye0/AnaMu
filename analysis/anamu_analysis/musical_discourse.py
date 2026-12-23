"""Construct musical arguments from the existing reading's related evidence.

This consumes established relations; it neither parses MIDI nor adds a
detector. Each paragraph preserves its evidence locations and course method.
The interpretations are AnaMu proposals, not reported listening judgements.
"""
from collections import defaultdict
from statistics import median

from anamu.midi_programs import GM_PERCUSSION_KEYS
from .sonority_readings import PC_NAMES


ARRANGEMENT = {'path': 'docs/courses/berklee/AR-111.md',
    'heading': 'Q3 — Transition et fin : une fonction de section dépend de ce qui précède **et** suit'}
CONTINUITY = {'path': 'docs/courses/mcgill/MUCO-242.md',
    'heading': 'Q2 — Économie des moyens : matériau commun, fonctions contrastées'}
CONTRAST = {'path': 'docs/courses/berklee/CM-103.md',
    'heading': 'Q2 — Densité, registre et dynamique : tester une variable puis leur interaction'}
MELODY = {'path': 'docs/courses/berklee/HR-215.md',
    'heading': "Q2 — Analyse note par note : rôle d'une tension mélodique dans un accord"}


def _time(seconds):
    if seconds is None:
        return 'à un instant non converti en secondes'
    minute, second = divmod(round(seconds), 60)
    return f'{int(minute)}:{int(second):02d}'


def _date(row):
    span = row.get('span_seconds')
    return _time(span[0]) if span else f"au tick {row['span_ticks'][0]}"


def _cell_moment(cell):
    """Locate a short gesture without rounding away most of its duration."""
    if not cell.get('span_seconds'):
        a, b = cell['span_ticks']
        return f'aux ticks {a}–{b}'
    def timestamp(seconds):
        minutes, remainder = divmod(round(seconds, 1), 60)
        return f'{int(minutes)}:{remainder:04.1f}'.replace('.', ',')
    a, b = cell['span_seconds']
    return f'{timestamp(a)}–{timestamp(b)}'


def _note(key):
    return PC_NAMES[key % 12].split('/')[0]


def _chord(option):
    root, separator, quality = option['label_fr'].partition(' ')
    return root.split('/')[0] + separator + quality


def musical_discourse(reading):
    paragraphs = []

    def add(topic, text, paths, sources, alternative):
        paragraphs.append({'topic': topic, 'text': text, 'evidence_paths': paths,
            'source_refs': sources, 'alternative': alternative,
            'status': 'AnaMu_contextual_interpretation_not_listening_validation'})

    context = reading.get('piece_context', {})
    families = context.get('harmonic_cycle_families', [])
    sections = context.get('recurring_section_hypotheses', [])
    preparation_context = context.get('section_context', {})
    chorus_families = {p['family_index'] for p in preparation_context.get('preparations', [])}
    for i, section in enumerate(sections):
        family_index = section['family_index']
        family = families[family_index]
        # Do not elect one name from alternative readings of a chord.
        progression = ' – '.join(' ou '.join(_chord(o) for o in opts)
                                  for opts in family['blocks'][0]['pattern'])
        dates = ', '.join(_date(block) for block in family['blocks'])
        text = (f"Les refrains probables reviennent à {dates}. Ils reprennent la même suite d'accords : {progression}. "
            "Les figures déjà présentées reviennent avec ces accords et donnent des repères entre les épisodes contrastants."
            if family_index in chorus_families else
            f"La suite d'accords {progression} revient à {dates}, avec des figures déjà présentées. "
            "Ces répétitions donnent des repères dans le morceau. Les frontières entre pré-refrain, refrain "
            "et reprise instrumentale ne sont pas encore suffisamment établies pour nommer précisément ces passages.")
        add('return', text,
            [f'/piece_context/recurring_section_hypotheses/{i}',
             f'/piece_context/harmonic_cycle_families/{family_index}'], [CONTINUITY],
            'A recurrent instrumental section or a repeated verse remains possible; vocal identity is unresolved.')

    for i, preparation in enumerate(preparation_context.get('preparations', [])):
        occurrences = preparation['occurrences']
        first = occurrences[0]
        profiles = {tuple(row['source']): row for row in first['regional_axes']}
        witness_sources = {tuple(w['source']) for w in preparation['witnesses']}
        insistent = []
        for source in witness_sources:
            profile = profiles[source]['linear_attack_profile']
            counts = profile['pitch_attack_counts']
            if not counts:
                continue
            pitch, count = max(counts, key=lambda item: item[1])
            keys = profile['longest_fragment']['midi_keys']
            initial = 0
            for key in keys:
                if key != pitch:
                    break
                initial += 1
            if count > profile['single_pitch_attack_count'] - count and initial > 1 and initial < len(keys):
                insistent.append((count, source, pitch, keys[initial] - pitch))
        dates = ', '.join(_date(o) for o in occurrences)
        text = f"Les pré-refrains, à {dates}, préparent ces refrains. "
        if insistent:
            _, source, pitch, move = max(insistent)
            departure = "s'élance vers l'aigu" if move > 0 else 'descend'
            text += f"Une ligne insiste sur {_note(pitch)}, puis {departure}. "
            starts = profiles[source]['linear_attack_profile']['longest_fragment']['onset_ticks']
            late = [profiles[s]['linear_attack_profile']['longest_fragment']['onset_ticks']
                    for s in witness_sources - {source}
                    if profiles[s]['linear_attack_profile']['fragment_count'] == 1 and
                    not profiles[s]['linear_attack_profile']['polyphonic_barrier_count']]
            if starts and any(times and min(times) > min(starts) for times in late):
                text += "Une autre ligne intervient plus tard dans cette préparation. "
        gaps = first['terminal_source_key_down_gaps']
        global_max = max((g['duration_written_quarters'] for g in first['key_down_gaps']), default=0)
        cut_sources = set()
        for gap in gaps:
            source = tuple(gap['source'])
            profile = profiles.get(source, {}).get('linear_attack_profile', {})
            dates_in_line = profile.get('longest_fragment', {}).get('onset_ticks', [])
            spacings = [b-a for a, b in zip(dates_in_line, dates_in_line[1:])]
            if spacings and gap['span_ticks'][1] - gap['span_ticks'][0] > median(spacings) and gap['duration_written_quarters'] > global_max:
                cut_sources.add(source)
        continued = witness_sources - {tuple(g['source']) for g in gaps}
        if first['key_down_gap_status'] == 'literal_known_key_gates' and len(cut_sources) > 1 and continued:
            text += "Plusieurs couches se retirent avant la reprise, tandis qu'une ligne continue. "
            text += "Cette coupure partielle met en relief le retour de l'accompagnement. "
        groove = reading.get('groove', {})
        transitions = groove.get('prepared_return_comparisons', [])
        transition_indices = []
        for j, transition in enumerate(transitions):
            region = groove['regions'][transition['preparation_region_index']]
            if region['span_ticks'] != first['span_ticks']:
                continue
            transition_indices.append(j)
            changes = transition['comparison']['surface_changes']
            kick_keys = {GM_PERCUSSION_KEYS['acoustic_bass_drum'], GM_PERCUSSION_KEYS['bass_drum_1']}
            if any(row['raw_midi_key'] in kick_keys and
                   row['after_attacks_per_written_quarter'] > row['before_attacks_per_written_quarter'] for row in changes):
                text += "À la reprise, la grosse caisse devient plus présente. "
        text += "Le même enchaînement pré-refrain–refrain se répète et crée une attente avant chaque reprise."
        add('preparation', text, [f'/piece_context/section_context/preparations/{i}'] +
            [f'/groove/prepared_return_comparisons/{j}' for j in transition_indices], [ARRANGEMENT, CONTINUITY],
            'This may be the end of the previous section; prechorus function and perceived expectation are not certified.')

    arrangement = reading.get('arrangement', {})
    passages = arrangement.get('texture_passages', [])
    for index in arrangement.get('largest_inventory_drop_passages', []):
        passage = passages[index]
        drums = {tuple(s) for s in passage['exited_layers'] if s[1] == 9}
        if not drums:
            continue
        resume = next((j for j in range(index + 1, len(passages))
                       if drums & {tuple(s) for s in passages[j]['active_layers']}), None)
        if resume is None:
            continue
        others = " et d'autres couches" if any(s[1] != 9 for s in passage['exited_layers']) else ''
        add('withdrawal', f"Vers {_date(passage)}, un break allège l'arrangement avec le retrait de la batterie{others}. "
            f"Ce retrait se prolonge jusqu'à {_date(passages[resume])}, où la batterie revient. "
            "Le contraste d'accompagnement dessine ainsi une respiration au milieu du parcours : "
            "la reprise retrouve son relief après ce passage allégé.",
            [f'/arrangement/texture_passages/{j}' for j in range(index, resume + 1)], [ARRANGEMENT, CONTRAST],
            'Activity boundaries follow the encoded bar grid; this does not establish an acoustic silence or a bridge by itself.')

    for i, region in enumerate(preparation_context.get('intervening_regions', [])):
        if not region['first_appearance_sources']:
            continue
        add('interlude', f"Le pont probable commence vers {_date(region)} et fait apparaître de nouvelles parties. "
            "Il renouvelle l'arrangement avant le pré-refrain suivant, qui ramène au refrain. "
            "C'est cet enchaînement qui permet de proposer une lecture en pont.",
            [f'/piece_context/section_context/intervening_regions/{i}'], [ARRANGEMENT, CONTINUITY],
            'A longer transition or a verse with changed instrumentation remains possible.')

    melody = reading.get('melodic_harmonic_context', {})
    grouped = defaultdict(lambda: defaultdict(list))
    for i, cell in enumerate(melody.get('local_cells', [])):
        comp = melody['comparisons'][cell['comparison_index']]
        pair = (tuple(comp['harmonic_source']), tuple(comp['target_source']))
        grouped[pair][cell['relation']].append((i, cell, comp))
    arp, neighbor = 'chord_tone_arpeggiation_candidate', 'neighbor_elaboration_candidate'
    pairs = [pair for pair, roles in grouped.items() if arp in roles and neighbor in roles]
    if pairs:
        pair = max(pairs, key=lambda p: len({tuple(c['source_note_ids']) for rows in grouped[p].values() for _, c, _ in rows}))
        roles = grouped[pair]
        _, arpeggio, _ = min(roles[arp], key=lambda r: r[1]['span_ticks'])
        _, turn, _ = min(roles[neighbor], key=lambda r: r[1]['span_ticks'])
        phrase = lambda cell: '–'.join(_note(k) for k in cell['midi_keys'])
        related = [i for rows in roles.values() for i, c, _ in rows
                   if c['midi_keys'] in (arpeggio['midi_keys'], turn['midi_keys'])]
        add('melodic_gesture', f"Le dessin d'une des lignes associe deux gestes : à {_date(arpeggio)}, "
            f"{phrase(arpeggio)} parcourt des sons de l'accord ; à {_date(turn)}, {phrase(turn)} "
            "s'écarte d'une note d'appui pour y revenir. Le premier geste déploie l'harmonie dans la ligne, "
            "le second la prolonge par un mouvement de voisinage.",
            [f'/melodic_harmonic_context/local_cells/{i}' for i in related], [MELODY, CONTINUITY],
            'These are local chord-relative geometries; phrase function, vocal identity and perceived expression remain open.')
    else:
        # A recurrent passing gesture can explain a line even when it does
        # not also supply an arpeggiation and a neighbor in the same source.
        passing = defaultdict(list)
        for pair, roles in grouped.items():
            for i, cell, comp in roles.get('passing_elaboration_candidate', []):
                if any(block['span_ticks'][0] <= cell['span_ticks'][0] and
                       cell['span_ticks'][1] < block['span_ticks'][1]
                       for section in sections for block in families[section['family_index']]['blocks']):
                    passing[(pair, tuple(cell['midi_keys']))].append((i, cell, comp))
        if passing:
            key, rows = max(passing.items(), key=lambda item: len({tuple(c['source_note_ids']) for _, c, _ in item[1]}))
            if len({tuple(c['source_note_ids']) for _, c, _ in rows}) > 1:
                _, cell, _ = rows[0]
                # Give the first actual occurrence in each supported return,
                # rather than leaving the reader to locate a whole section.
                located = {}
                for section in sections:
                    for block in families[section['family_index']]['blocks']:
                        inside = [c for _, c, _ in rows if block['span_ticks'][0] <= c['span_ticks'][0]
                                  and c['span_ticks'][1] < block['span_ticks'][1]]
                        if inside:
                            first_cell = min(inside, key=lambda c: c['span_ticks'])
                            located[tuple(first_cell['span_ticks'])] = first_cell
                moments = ', puis '.join(_cell_moment(c) for _, c in sorted(located.items()))
                names = [_note(k) for k in cell['midi_keys']]
                direction = 'descend' if cell['moves_semitones'][0] < 0 else 'monte'
                section_name = 'les refrains' if any(s['family_index'] in chorus_families for s in sections) else 'les passages répétés'
                add('melodic_gesture', f"À {moments}, dans {section_name}, une ligne {direction} de {names[0]} "
                    f"à {names[2]} en passant par {names[1]}. La note intermédiaire relie les sons de l'accord "
                    "par mouvement conjoint. Le retour de ce même dessin contribue à reconnaître la ligne "
                    "au fil des reprises.", [f'/melodic_harmonic_context/local_cells/{i}' for i, _, _ in rows],
                    [MELODY, CONTINUITY], 'This local recurrent figure does not identify a vocal melody or an entire phrase.')

    for i, section in enumerate(sections):
        family_index = section['family_index']
        family = families[family_index]
        if not family['return_comparisons']:
            continue
        comparison_index = len(family['return_comparisons']) - 1
        comparison = family['return_comparisons'][comparison_index]
        higher = [row for row in comparison['shared_source_axes'] if row['attack_density_delta'] < 0 and
                  (row['upper_register_delta_semitones'] > 0 or row['lower_register_delta_semitones'] > 0)]
        if higher:
            last = family['blocks'][comparison['compared_block_index']]
            gesture = ('gagne de l’aigu' if higher[0]['upper_register_delta_semitones'] > 0 else 'délaisse le grave')
            where = 'Au dernier refrain' if family_index in chorus_families else 'Lors de la reprise'
            add('transformed_return', f"{where}, vers {_date(last)}, une ligne {gesture} sans densifier son dessin. "
                "L'harmonie familière accompagne ainsi une présentation mélodique renouvelée.",
                [f'/piece_context/harmonic_cycle_families/{family_index}/return_comparisons/{comparison_index}'],
                [CONTINUITY, CONTRAST], 'This is one source trajectory; it does not establish greater loudness or a global climax.')

    for i, section in enumerate(sections):
        tail = section['post_final_return']
        groove = reading.get('groove', {})
        whole_index = groove.get('whole_piece_region_index')
        percussion = groove['regions'][whole_index]['surfaces'] if whole_index is not None else []
        percussion_continues = any(row['last_attack_tick'] >= tail['span_ticks'][0] for row in percussion)
        if tail['reaches_piece_end'] and len(tail['regional_axes']) == 1 and tail['comparison']['exited_attacking_sources'] and not percussion_continues:
            add('ending', f"L'outro commence vers {_date(tail)} : l'accompagnement s'efface et laisse "
                "une courte bribe de ligne achever la pièce. La fin prend ainsi le contre-pied du plein "
                "arrangement précédent : elle conclut par dépouillement.",
                [f'/piece_context/recurring_section_hypotheses/{i}/post_final_return'], [ARRANGEMENT, CONTRAST],
                'This describes remaining note attacks; sustain and acoustic decay are not measured.')
    return {'paragraphs': paragraphs, 'method': 'relate_material_context_and_destination_using_existing_course_methods',
        'note_name_convention': 'first_enharmonic_display_label_not_recovered_score_spelling',
        'source_status': 'course_topics_and_AnaMu_procedures_distinguished_not_invented_syllabus',
        'limits': ['proposed interpretation of MIDI relations, not an audio audition',
            'current arguments cover selected trajectories, not all subjects or all passages',
            'no automatic genre, vocal identity, emotion or composer intention']}
