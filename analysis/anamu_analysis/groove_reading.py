"""Localize shared percussion relations on already supported musical regions."""
from bisect import bisect_left

from anamu.midi_programs import GM_PERCUSSION_KEYS, PERCUSSION_CHANNEL
from .percussion_relations import percussion_surface_profile, compare_percussion_surfaces


SOURCES = [
    {'path': 'docs/courses/berklee-online/OPERC-160.md',
     'heading': "Témoin OP-2 — ouverture et fermeture du charleston : attaque et pédale ne sont pas synonymes"},
    {'path': 'docs/courses/berklee-online/OPERC-160.md',
     'heading': "HH-1 — Une ouverture ne prépare pas n'importe quelle arrivée"},
    {'path': 'docs/courses/berklee/AR-111.md',
     'heading': 'Q2 — Basse et batterie : vérifier comment une attente métrique se construit'},
]


def groove_reading(features, context, arrangement, clock):
    if features['profile_declared'] != 'gm1':
        return {'status': 'blocked_percussion_profile_not_declared', 'source_refs': SOURCES}
    notes = sorted((n for n in features['notes'] if n['channel'] == PERCUSSION_CHANNEL),
                   key=lambda n: (n['onset_tick'], n['id']))
    dates = [n['onset_tick'] for n in notes]
    ppq = features['ticks_per_quarter']
    seconds = lambda tick: round(float(clock.at(tick) / 1_000_000), 6) if clock else None
    regions, indexed = [], {}

    def region(span, binding):
        span = tuple(span)
        if span[1] <= span[0]:
            return None
        if span not in indexed:
            selected = notes[bisect_left(dates, span[0]):bisect_left(dates, span[1])]
            profile = percussion_surface_profile(selected, span, ppq)
            profile['span_seconds'] = [seconds(t) for t in span] if clock else None
            for row in profile['surfaces']:
                row['first_attack_seconds'] = seconds(row['first_attack_tick'])
                row['last_attack_seconds'] = seconds(row['last_attack_tick'])
            profile['bindings'] = []
            indexed[span] = len(regions)
            regions.append(profile)
        index = indexed[span]
        regions[index]['bindings'].append(binding)
        return index

    whole = region([0, features['end_tick']], {'kind': 'whole_piece'})
    families = context.get('harmonic_cycle_families', [])
    for section in context.get('recurring_section_hypotheses', []):
        index = section['family_index']
        for k, block in enumerate(families[index]['blocks']):
            region(block['span_ticks'], {'kind': 'recurrent_section', 'family_index': index, 'block_index': k})
    for k, passage in enumerate(arrangement.get('texture_passages', [])):
        region(passage['span_ticks'], {'kind': 'source_activity_passage', 'passage_index': k})
    transitions = []
    for preparation in context.get('section_context', {}).get('preparations', []):
        family_index = preparation['family_index']
        for k, occurrence in enumerate(preparation['occurrences']):
            before = region(occurrence['span_ticks'], {'kind': 'preparation', 'family_index': family_index, 'block_index': k})
            after = region(families[family_index]['blocks'][k]['span_ticks'],
                {'kind': 'prepared_return', 'family_index': family_index, 'block_index': k})
            if before is not None and after is not None:
                transitions.append({'preparation_region_index': before, 'destination_region_index': after,
                    'comparison': compare_percussion_surfaces(regions[before], regions[after])})
    for passage in context.get('section_context', {}).get('intervening_regions', []):
        region(passage['span_ticks'], {'kind': 'intervening_region', 'family_index': passage['family_index'],
            'before_return_index': passage['before_return_index']})
    whole_surfaces = regions[whole]['surfaces'] if whole is not None else []
    hat_keys = {GM_PERCUSSION_KEYS[name] for name in ('closed_hi_hat', 'pedal_hi_hat', 'open_hi_hat')}
    return {'status': 'observed', 'source_refs': SOURCES, 'regions': regions,
        'whole_piece_region_index': whole, 'prepared_return_comparisons': transitions,
        'nominal_hi_hat_attack_counts': [{'raw_midi_key': key,
            'note_attack_count': sum(row['note_attack_count'] for row in whole_surfaces if row['raw_midi_key'] == key)}
            for key in sorted(hat_keys)],
        'limits': ['GM1 nominal surface names, not measured timbres, hands or acoustic extinction',
            'unlisted keys retain their raw number and are not silently read as GM2 or another drum map',
            'inter-onset spacing is not a certified subdivision, swing feel or syncopation',
            'region boundaries are inherited hypotheses or source-activity windows, not new formal proof',
            'density comparisons normalize by written quarters and do not measure loudness']}
