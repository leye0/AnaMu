"""Functional formula candidates and multi-chord transposition relations.

The nine generic templates of ``FORMULAS`` (consumed by harmonic_intent)
are an operational small vocabulary, not a transcription of Beaudet's
catalogue. Beside them, in the same ``FORMULAS`` registry but separated
as a distinct family (``JAZZ_FORMULAS``), the jazz templates of
chantier 39 encode explicit substitution slots -- preparation (minor
or half-diminished ii), dominant (ordinary V or tritone substitute),
submediant (vi, VI7 or bIII7), start (I or iii) and tonic arrival --
in relative pitch classes and in the quality families decoded by
``jazz_idioms.quality`` (``minor_quality``, ``half_diminished_quality``,
``dominant_quality``; the tonic slot names the ``TONIC_KINDS`` set),
each option carrying the label a ``jazz_idioms.route_witness`` route
takes ('V'/'subV', 'vi'/'VI7'/'bIII7'). The jazz slots are matched by
the single row matcher of ``jazz_idioms.turnaround_candidates`` (the
written declared-symbol route and, through its converted rows, the
observed-MIDI route), never by the functional-unit degree matcher
below: a unit is centred on an ordinary principal dominant, so a
subV arrival forms no such unit, and no second slot rule is kept here.
A proposed harmonic plan is therefore evaluated against the same
registry and the same route witnesses on both routes, without
generating notes or voicings and without affirming a substitution
intention: root-motion compatibility (dominant chains) stays
``compatible_only_not_attested``, while attestation follows only the
degrees actually present in formula position. The nine generic
templates keep their plain degree patterns and readings unchanged,
and the Beaudet motifs below stay a separate registry. ``BEAUDET_MOTIFS`` additionally encodes, under their Beaudet
numbers, only the catalogue motifs whose schematic figure renames without
invention into a plain degree pattern (each position a single degree of
the unit's tonic, no "V de X", no N, no inversion, no optional or
two-stave position): the figure and its motif illustration label are
verified at the source (catalogue page and per-motif illustration pages of
Luce Beaudet's ``L'oeil qui entend, l'oreille qui voit``, see
``analysis/examples/h34-catalogue-motifs-execution.md`` for the dated
source inspection, image hashes and the per-motif non-encoded list).
Motifs that need a secondary dominant, a Neapolitan, an inversion, an
optional chord or a two-stave counterpoint are NOT encoded; nothing is
invented for them. A Beaudet reading is emitted only with the motif's
named identity and source; the generic templates keep
``catalogue_identity == 'not_established'``.
Observation and structural substitution evidence remain separate.

Beside the historical chromatic-exact sequence candidates, diatonic
sequence candidates reuse the shared ``degree_readings`` primitive
(the same reading shared with the tonal context and the minor
collections): under one declared candidate tonic and collection, an
immediate reproduction may shift every model degree by the same
one-palier displacement in scale degrees while the quality of each
sonority varies by position. Concurrent tonic/collection candidates
are kept; no centre, modulation or voice identity is established by
the shift.

Beaudet marche classification (chantier 34, verified at the source on
20 December 2026: ``marche.htm``, ``classification-marche.htm`` with
its figure 21 ``revuef17.jpg``, ``tripartite.htm``,
``marche-tonal.htm``, ``marche-modulante.htm``): the twelve types are
the combinations of three criteria stated on the classification
page -- (1) the play of the model's real fundamentals as an imitation
of the reference V--I couple, straight (V--I, ``droit``), retrograde
(I--V, ``retrograde``) or combined (I--V--I, ``combinaison``);
(2) the nature of the progression interval between stations, a
second or a third; (3) the direction, descending (types 1--6) or
ascending (7--12). Figure 21 was read station by station (model,
R1, R2 fundamentals on the bass staff; octave placement in the
figure is schematic, the pitch-class/degree relations are the
criterion): 1 droit/seconde/descendante, 2 droit/tierce/descendante,
3 retrograde/seconde/descendante, 4 retrograde/tierce/descendante,
5 combinaison/seconde/descendante, 6 combinaison/tierce/descendante,
7 droit/seconde/ascendante, 8 droit/tierce/ascendante,
9 retrograde/seconde/ascendante, 10 retrograde/tierce/ascendante,
11 combinaison/seconde/ascendante, 12 combinaison/tierce/ascendante.
Models of more than three sonorities, and models not corresponding
to the reference couple, are excluded from the classification by
the source itself. A numbered type is emitted only on the diatonic
path, where the fundamentals are the shared ``degree_readings``
roots under a declared candidate tonic and single collection, every
classification criterion below is observed on fields already exposed
by the candidate, and the dominant/tonic chord structures match
Beaudet's figure 20 (the seven admitted dominant structures, of
which only the pitch-class sets read unambiguously at the source --
perfect major, dominant seventh, minor-seventh/diminished-fifth,
diminished seventh -- are treated as satisfied; the tonic role is a
perfect major or minor triad). Type 1 additionally requires, by the
definition page, a symmetric treatment at the melodic and rhythmic
plans: the rhythmic plan is exposed (timing profiles), the melodic
plan in identified voices is not established by this engine
(``voice_identity`` stays ``not_established``), so a potential type
1 abstains with that criterion named. Chromatic candidates (exact
or anchored-variation, coattack or active-slice) never receive a
numbered type here: their fundamentals are bass-anchored only, and
the progression interval in scale degrees is not established
without a declared collection or spelling; their classification
record names those missing criteria instead. No modulation is ever
deduced from a type (the modulation page requires extrinsic
context beyond the marche itself).

Tripartite structure (``tripartite.htm``): model, one or more
reproductions, and a closing formula taken from the last chord of
the last reproduction, outside the imitation process, generally a
catalogue formula designating the tonality. Candidates therefore
expose ``tripartite_structure`` with the model block, the
reproduction blocks (already in ``blocks``) and a closing formula
only when a tonic-arrival formula reading computed in the same
``harmonic_syntax`` call starts exactly at the last reproduction
anchor; otherwise the closing part stays ``not_established`` with
the missing criterion named. See
``analysis/examples/h34-classification-marches-execution.md`` for
the dated source inspection, image hashes and the real parcours.
"""
from collections import defaultdict
from .functional_units import CYCLE, clear, degree_readings
from .tonal_relations import dominant_roots

FORMULAS = {
    'predominant_dominant_tonic': (2,5,1),
    'subdominant_dominant_tonic': (4,5,1),
    'tonic_subdominant_return': (1,4,5,1),
    'tonic_supertonic_return': (1,2,5,1),
    'tonic_submediant_cycle': (1,6,2,5,1),
    'submediant_cycle': (6,2,5,1),
    'double_predominant_return': (4,2,5,1),
    'tonic_double_predominant_return': (1,4,2,5,1),
    'submediant_to_dominant': (6,5,1),
}
# The nine plain-degree templates above are the generic family; their
# names, patterns and readings are unchanged by the jazz family below.
GENERIC_FORMULA_NAMES = (
    'predominant_dominant_tonic', 'subdominant_dominant_tonic',
    'tonic_subdominant_return', 'tonic_supertonic_return',
    'tonic_submediant_cycle', 'submediant_cycle',
    'double_predominant_return', 'tonic_double_predominant_return',
    'submediant_to_dominant',
)
# Jazz templates (chantier 39), registered in FORMULAS beside -- never
# merged into -- the nine generic templates. Each template is a tuple
# of slots; a slot is (role, options) and each option is
# (label, relative_pc, allowed, degree) with ``allowed`` a tuple of
# jazz_idioms quality families or the literal 'TONIC_KINDS' (resolved
# by the jazz_idioms matcher against its own TONIC_KINDS set), and
# ``degree`` the diatonic degree number in the tonic frame where one
# exists (None for the chromatic subV / bIII7 roots, whose relative
# pitch class and decoded dominant degrees are the witness).
_JAZZ_TONIC_SLOT = ('tonic', (('I', 0, 'TONIC_KINDS', 1),))
_JAZZ_PREPARATION_SLOT = ('preparation', (
    ('ii', 2, ('minor_quality', 'half_diminished_quality'), 2),))
_JAZZ_DOMINANT_SLOT = ('dominant', (
    ('V', 7, ('dominant_quality',), 5),
    ('subV', 1, ('dominant_quality',), None)))
_JAZZ_SUBMEDIANT_SLOT = ('submediant', (
    ('vi', 9, ('minor_quality',), 6),
    ('VI7', 9, ('dominant_quality',), 6),
    ('bIII7', 3, ('dominant_quality',), None)))
_JAZZ_START_SLOT = ('start', (
    ('I', 0, 'TONIC_KINDS', 1),
    ('iii', 4, ('minor_quality',), 3)))
JAZZ_FORMULAS = {
    'jazz_ii_dominant_tonic': (
        _JAZZ_PREPARATION_SLOT, _JAZZ_DOMINANT_SLOT, _JAZZ_TONIC_SLOT),
    'jazz_turnaround': (
        _JAZZ_START_SLOT, _JAZZ_SUBMEDIANT_SLOT, _JAZZ_PREPARATION_SLOT,
        _JAZZ_DOMINANT_SLOT, _JAZZ_TONIC_SLOT),
}
JAZZ_FORMULA_NAMES = tuple(JAZZ_FORMULAS)
FORMULAS.update(JAZZ_FORMULAS)
MAX_ANCHORS = 4096
MAX_OCCURRENCES = 4096
MAX_SEQUENCE_LENGTH = 6

# Beaudet catalogue motifs encoded as operational templates, beside (never
# merged into, renamed or replacing) the nine generic FORMULAS above.
# Each entry carries its verified source and the motif's own figure
# degrees; these are the Beaudet catalogue/illustration figures read at
# the source, not degree patterns invented here. Patterns longer than
# MAX_FORMULA_LENGTH are not matched by the suffix matcher (they stay
# documented, explicitly unencoded, in the h34 execution note).
MAX_FORMULA_LENGTH = 6
_CATALOGUE_PAGE = 'https://bw.musique.umontreal.ca/nm/catalogue.htm'
_CATALOGUE_IMAGE = 'https://bw.musique.umontreal.ca/graph/petitcatalogue.jpg'
_DEFINITION_PAGE = 'https://bw.musique.umontreal.ca/nm/2categorie.htm'
_INSTRUCTION_PAGE = 'https://bw.musique.umontreal.ca/nm/instruction.htm'
_ILLUSTRATION_PAGE = 'https://bw.musique.umontreal.ca/nm/illustration.htm'
BEAUDET_MOTIFS = {
    'beaudet_01': {
        'motif': 1, 'pattern': (4, 5, 1), 'figure_degrees': 'IV V I',
        'source_page': _CATALOGUE_PAGE, 'source_image': _CATALOGUE_IMAGE,
        'illustration_page': _ILLUSTRATION_PAGE,
        'illustration_label_image': 'https://bw.musique.umontreal.ca/graph/etiquette01.jpg',
        'illustration_label_degrees': 'IV V I'},
    'beaudet_02_ii': {
        'motif': 2, 'pattern': (2, 5, 1), 'figure_degrees': 'II V I',
        'source_page': _CATALOGUE_PAGE, 'source_image': _CATALOGUE_IMAGE,
        'illustration_page': 'https://bw.musique.umontreal.ca/nm/mot02.htm',
        'illustration_label_image': 'https://bw.musique.umontreal.ca/graph/etiquette02.jpg',
        'illustration_label_degrees': 'II V I'},
    'beaudet_02_ii_open': {
        'motif': 2, 'pattern': (2, 5), 'figure_degrees': 'II V (cadence a la dominante)',
        'source_page': _CATALOGUE_PAGE, 'source_image': _CATALOGUE_IMAGE,
        'illustration_page': 'https://bw.musique.umontreal.ca/nm/mot02.htm',
        'illustration_label_image': 'https://bw.musique.umontreal.ca/graph/etiquette02.jpg',
        'illustration_label_degrees': 'II V I',
        'note': 'the catalogue figure states that every formula may end on '
                'V (I omitted); the motif-2 illustration header retains '
                'II V I, so the open tail is read here only through the '
                'general instruction, flagged in the source record'},
    'beaudet_03_iv': {
        'motif': 3, 'pattern': (4, 2, 5, 1), 'figure_degrees': 'I IV II V I',
        'source_page': _CATALOGUE_PAGE, 'source_image': _CATALOGUE_IMAGE,
        'illustration_page': 'https://bw.musique.umontreal.ca/nm/mot03.htm',
        'illustration_label_image': 'https://bw.musique.umontreal.ca/graph/etiquette03.jpg',
        'illustration_label_degrees': 'I IV II V I',
        'note': 'the figure head I is itself the previous arrival (the '
                'illustration label writes I IV II V I); the suffix '
                'matcher reads the IV II V I kernel, so the leading I of '
                'the figure is not a second anchor here'},
    'beaudet_06': {
        'motif': 6, 'pattern': (6, 5, 1), 'figure_degrees': 'VI V I',
        'source_page': _CATALOGUE_PAGE, 'source_image': _CATALOGUE_IMAGE,
        'illustration_page': 'https://bw.musique.umontreal.ca/nm/mot06a.htm',
        'illustration_label_image': 'https://bw.musique.umontreal.ca/graph/etiquette06.jpg',
        'illustration_label_degrees': 'VI V I'},
    'beaudet_07': {
        'motif': 7, 'pattern': (6, 5, 1), 'figure_degrees': 'VI V I',
        'source_page': _CATALOGUE_PAGE, 'source_image': _CATALOGUE_IMAGE,
        'illustration_page': 'https://bw.musique.umontreal.ca/nm/mot07.htm',
        'illustration_label_image': 'https://bw.musique.umontreal.ca/graph/etiquette07.jpg',
        'illustration_label_degrees': 'IV V I',
        'note': 'catalogue figure reads VI V I (IV and V de V are the '
                'stacked alternatives of the same first position); the '
                'illustration label keeps the IV V I variant only'},
    'beaudet_08_iii': {
        'motif': 8, 'pattern': (3, 4, 5, 1), 'figure_degrees': 'III IV V I',
        'source_page': _CATALOGUE_PAGE, 'source_image': _CATALOGUE_IMAGE,
        'illustration_page': 'https://bw.musique.umontreal.ca/nm/mot08.htm',
        'illustration_label_image': 'https://bw.musique.umontreal.ca/graph/etiquette08.jpg',
        'illustration_label_degrees': 'III IV V I'},
    'beaudet_11': {
        'motif': 11, 'pattern': (5, 1), 'figure_degrees': 'VII V I',
        'source_page': _CATALOGUE_PAGE, 'source_image': _CATALOGUE_IMAGE,
        'illustration_page': 'https://bw.musique.umontreal.ca/nm/mot11.htm',
        'illustration_label_image': 'https://bw.musique.umontreal.ca/graph/etiquette11.jpg',
        'illustration_label_degrees': 'VII V I',
        'note': 'VII is not a plain degree of this unit (no degree 7 is '
                'observed or substituted anywhere in the functional-unit '
                'projection), so only the V I kernel shared by the figure '
                'and the label is encoded; the VII head stays unencoded'},
    'beaudet_12': {
        'motif': 12, 'pattern': (1, 6, 4, 2, 5, 1),
        'figure_degrees': 'I VI IV II V I',
        'source_page': _CATALOGUE_PAGE, 'source_image': _CATALOGUE_IMAGE,
        'illustration_page': 'https://bw.musique.umontreal.ca/nm/mot12.htm',
        'illustration_label_image': 'https://bw.musique.umontreal.ca/graph/etiquette12.jpg',
        'illustration_label_degrees': 'III IV V I',
        'note': 'figure and illustration label disagree beyond the shared '
                'terminal IV V I kernel; that kernel is not encoded here '
                '(motif 8 already carries III IV V I) and the full figure '
                'pattern is the one encoded, with the disagreement '
                'consigned in this record'},
    'beaudet_13': {
        'motif': 13, 'pattern': (6, 4, 5, 1), 'figure_degrees': 'VI IV V I',
        'source_page': _CATALOGUE_PAGE, 'source_image': _CATALOGUE_IMAGE,
        'illustration_page': 'https://bw.musique.umontreal.ca/nm/mot13.htm',
        'illustration_label_image': 'https://bw.musique.umontreal.ca/graph/etiquette13.jpg',
        'illustration_label_degrees': 'III II V I',
        'note': 'catalogue figure reads VI IV V I (V IV II N stacked '
                'alternatives stay unencoded); the illustration label '
                'keeps the III II V I variant only, consigned here'},
    'beaudet_16': {
        'motif': 16, 'pattern': (4, 5, 1), 'figure_degrees': 'IVdeIV IV V I',
        'source_page': _CATALOGUE_PAGE, 'source_image': _CATALOGUE_IMAGE,
        'illustration_page': 'https://bw.musique.umontreal.ca/nm/mot16.htm',
        'illustration_label_image': 'https://bw.musique.umontreal.ca/graph/etiquette16.jpg',
        'illustration_label_degrees': 'II I V I',
        'note': 'figure head IVdeIV is a secondary dominant (not a plain '
                'degree) and stays unencoded; only the IV V I kernel '
                'shared by figure and label is encoded, the II I V I '
                'label variant is consigned here'},
}
# Catalogue motifs verified at the source but deliberately NOT encoded
# as named templates (full motif or named variant):
# 3 (VdeV V I, secondary-dominant head), 4 (I6/III/IV2 heads),
# 5 (I6 head / V de V position), 6a (V de IV / V de II / N alternatives),
# 6b (held-degree dashes), 9 (V de V / V de II positions),
# 10 (V de IV / V de II heads, two-stave exchange arrows),
# 14 (I V I IV I V I with V de IV head), 15 (IVdeIII head),
# 17 (IV6 phrygian half cadence), 18 (open V tail with V de IV / V de V
# heads), 19 (V de IV / V de II / N / V heads), 20a-20g (two-stave
# reversible counterpoint motifs). Only the plain-degree kernels shared
# by figure and illustration label are encoded above (motifs 1, 2, 3,
# 6, 7, 8, 11, 12, 13, 16); every other position of those figures stays
# unencoded. See the h34 execution note.
BEAUDET_MOTIFS_NOT_ENCODED = {
    3: 'figure head is V de V (secondary dominant), not a plain degree; '
       'only the IV II V I kernel of the illustration is encoded as '
       'beaudet_03_iv',
    4: 'heads are I6 / III / IV2 / V de V (inversion or secondary dominant)',
    5: 'second position is I6 or V de V (inversion or secondary dominant)',
    '6a': 'alternatives V de IV / V de II / N are not plain degrees',
    '6b': 'held-degree dashes I -- V -- I are not three anchors',
    9: 'positions V de V and V de II are secondary dominants',
    10: 'heads V de IV / V de II and two-stave exchange arrows',
    14: 'figure head V de IV is a secondary dominant',
    15: 'figure head IVdeIII is a secondary dominant',
    17: 'boxed IV6 phrygian half cadence (inversion, open terminal)',
    18: 'heads V de IV / V de V and open V tail with held degrees',
    19: 'heads V de IV / V de II / N / V are not plain degrees',
    20: 'two-stave reversible counterpoint (20a-20g), not degree patterns',
}
BEAUDET_COMBINATIONS_NOT_ENCODED = (
    'melange.htm (motif combinations) verified at the source but not '
    'encoded here: combinations are illustrated on scores, not '
    'schematic degree figures. The twelve marche types of '
    'classification-marche.htm are encoded only under the three stated '
    'classification criteria on the diatonic path (see '
    'BEAUDET_MARCHE_TYPES); every candidate not meeting all of them '
    'keeps tonal_sequence_type_and_modulation=not_established with '
    'the missing criteria named in beaudet_marche_classification')

# --- Marche classification (chantier 34) ---------------------------------
# Source pages and figures read directly on 20 December 2026. Image
# hashes are SHA-256 of the files fetched from the URLs below; the
# figure-21 transcription (M/R1/R2 fundamentals per type) is consigned
# in analysis/examples/h34-classification-marches-execution.md.
_MARCHE_PAGE = 'https://bw.musique.umontreal.ca/nm/marche.htm'
_CLASSIFICATION_PAGE = 'https://bw.musique.umontreal.ca/nm/classification-marche.htm'
_TRIPARTITE_PAGE = 'https://bw.musique.umontreal.ca/nm/tripartite.htm'
_MARCHE_TONAL_PAGE = 'https://bw.musique.umontreal.ca/nm/marche-tonal.htm'
_MARCHE_MODULANTE_PAGE = 'https://bw.musique.umontreal.ca/nm/marche-modulante.htm'
_CLASSIFICATION_IMAGE = 'https://bw.musique.umontreal.ca/graph/revuef17.jpg'
_CLASSIFICATION_IMAGE_SHA256 = (
    'bf04f5ca6cf32f0011b743265e63500b79c5d377b64f94de17ae78ae6ecd3af5')
_FIGURE17_IMAGE = 'https://bw.musique.umontreal.ca/graph/revuef09.jpg'
_FIGURE17_SHA256 = (
    'a549d6e774bdd702f847681e4e1733eb23ec7e64c61e0f727fbe71df4b691d06')
_FIGURE18_IMAGE = 'https://bw.musique.umontreal.ca/graph/revuef10.jpg'
_FIGURE18_SHA256 = (
    '0cff9d8cf3129ea1ff395c8e576e5eab32916d8885495936bc261d50fc069dab')
_FIGURE19_IMAGE = 'https://bw.musique.umontreal.ca/graph/revuef11.jpg'
_FIGURE19_SHA256 = (
    '7b069f8c459399344dd4ff83030bacd0e9a6b56f73db3fa1890f5e29338e74a4')
_FIGURE20_IMAGE = 'https://bw.musique.umontreal.ca/graph/armuqe02-7accordsV.jpg'
_FIGURE20_SHA256 = (
    'ff23e4b35127ecffbaa4636f420849467b19179405d7f536e84d3a3d8213d572')

BEAUDET_MARCHE_TYPES = {
    1: ('droit', 'seconde', 'descendante'),
    2: ('droit', 'tierce', 'descendante'),
    3: ('retrograde', 'seconde', 'descendante'),
    4: ('retrograde', 'tierce', 'descendante'),
    5: ('combinaison', 'seconde', 'descendante'),
    6: ('combinaison', 'tierce', 'descendante'),
    7: ('droit', 'seconde', 'ascendante'),
    8: ('droit', 'tierce', 'ascendante'),
    9: ('retrograde', 'seconde', 'ascendante'),
    10: ('retrograde', 'tierce', 'ascendante'),
    11: ('combinaison', 'seconde', 'ascendante'),
    12: ('combinaison', 'tierce', 'ascendante'),
}
# Dominant structures admitted in the V role (figure 20), restricted to
# the pitch-class sets whose labels/figures read unambiguously; the
# remaining admitted structures (diminished-fifth triad, major/minor
# ninth dominants) are not treated as satisfied here, so a candidate
# whose V-role sonority has one of those shapes abstains by name.
BEAUDET_DOMINANT_STRUCTURES = {
    (0, 4, 7): 'parfait_majeur',
    (0, 4, 7, 10): 'septieme_de_dominante',
    (0, 3, 6, 10): 'septieme_mineure_quinte_diminuee',
    (0, 3, 6, 9): 'septieme_diminuee',
}
BEAUDET_TONIC_STRUCTURES = {
    (0, 4, 7): 'parfait_majeur',
    (0, 3, 7): 'parfait_mineur',
}


def _beaudet_marche_source():
    return {
        'marche_definition_page': _MARCHE_PAGE,
        'classification_page': _CLASSIFICATION_PAGE,
        'classification_figure21_image': _CLASSIFICATION_IMAGE,
        'classification_figure21_sha256': _CLASSIFICATION_IMAGE_SHA256,
        'figure17_droit_image': _FIGURE17_IMAGE,
        'figure17_sha256': _FIGURE17_SHA256,
        'figure18_retrograde_image': _FIGURE18_IMAGE,
        'figure18_sha256': _FIGURE18_SHA256,
        'figure19_combinaison_image': _FIGURE19_IMAGE,
        'figure19_sha256': _FIGURE19_SHA256,
        'figure20_dominant_structures_image': _FIGURE20_IMAGE,
        'figure20_sha256': _FIGURE20_SHA256,
        'tripartite_page': _TRIPARTITE_PAGE,
        'marche_tonal_page': _MARCHE_TONAL_PAGE,
        'marche_modulante_page': _MARCHE_MODULANTE_PAGE,
        'verified_on': '2026-12-20',
    }


def _signed_pc(step):
    step %= 12
    return step - 12 if step > 6 else step


def _diatonic_beaudet_classification(candidate):
    """Numbered Beaudet type for one diatonic candidate, or named abstention.

    Every criterion is read on fields already exposed by the candidate
    (model degrees and roots from the shared ``degree_readings``
    positions, the signed degree displacement, per-position quality
    intervals, timing profiles). The classification is conditional on
    the candidate tonic/collection, which stay not established:
    concurrent candidates are kept and none is elected. Modulation is
    never deduced from the type.
    """
    model_degrees = list(candidate.get('model_degrees') or [])
    positions = candidate.get('positions') or []
    model_positions = sorted((p for p in positions
                              if p.get('block_index') == 0),
                             key=lambda p: p.get('position_in_model', 0))
    model_roots = [p.get('root_pc') for p in model_positions]
    displacement = candidate.get('degree_displacement')
    missing = []
    criteria = {
        'basis': candidate.get('basis'),
        'candidate_tonic_pc': candidate.get('candidate_tonic_pc'),
        'candidate_collection': candidate.get('candidate_mode'),
        'candidate_mode_family': candidate.get('candidate_mode_family'),
        'tonic_established': False,
        'model_degrees': model_degrees,
        'model_root_pcs': model_roots,
        'model_quality_intervals': [list(p.get('quality_intervals') or [])
                                    for p in model_positions],
        'degree_displacement': displacement,
        'model_size': candidate.get('model_size'),
        'first_reproduction_timing_equal':
            candidate.get('first_reproduction_timing_equal'),
        'internal_onset_profiles': candidate.get('internal_onset_profiles'),
    }
    model_kind = None
    dominant_index = tonic_indices = None
    pc_intervals = degree_steps = None
    if len(model_degrees) != len(model_roots) or len(model_degrees) < 2:
        missing.append('fondamentales_du_modele_non_lisibles_sur_la_candidate')
    else:
        pc_intervals = [(b - a) % 12 for a, b in
                        zip(model_roots, model_roots[1:])]
        degree_steps = [(b - a) % 7 for a, b in
                        zip(model_degrees, model_degrees[1:])]
        criteria['model_pc_intervals'] = pc_intervals
        criteria['model_degree_steps_mod7'] = degree_steps
        if len(model_degrees) == 2 and degree_steps == [3] and pc_intervals == [5]:
            model_kind = 'droit'
            dominant_index, tonic_indices = 0, [1]
        elif len(model_degrees) == 2 and degree_steps == [4] and pc_intervals == [7]:
            model_kind = 'retrograde'
            tonic_indices, dominant_index = [0], 1
        elif (len(model_degrees) == 3 and degree_steps == [4, 3]
              and pc_intervals == [7, 5]):
            model_kind = 'combinaison'
            tonic_indices, dominant_index = [0, 2], 1
        elif len(model_degrees) > 3:
            missing.append(
                'modele_de_plus_de_trois_sonorites_exclu_de_la_classification')
        else:
            missing.append(
                'modele_ne_correspondant_pas_au_couple_V_I_de_reference_'
                'droit_retrograde_ou_combinaison')
    progression = direction = None
    if displacement in (-1, 1):
        progression = 'seconde'
        direction = 'descendante' if displacement < 0 else 'ascendante'
    elif displacement in (-2, 2):
        progression = 'tierce'
        direction = 'descendante' if displacement < 0 else 'ascendante'
    else:
        missing.append(
            'intervalle_de_progression_hors_seconde_ou_tierce_en_degres')
    criteria['progression_interval'] = progression
    criteria['direction'] = direction
    criteria['model_kind'] = model_kind
    type_number = None
    if model_kind is not None:
        dominant_quality = tuple(
            model_positions[dominant_index].get('quality_intervals') or ())
        criteria['dominant_role_position'] = dominant_index
        criteria['dominant_role_quality_intervals'] = list(dominant_quality)
        criteria['dominant_role_structure'] = BEAUDET_DOMINANT_STRUCTURES.get(
            dominant_quality, 'not_established')
        if dominant_quality not in BEAUDET_DOMINANT_STRUCTURES:
            missing.append(
                'structure_de_dominante_non_reconnue_dans_figure20_%s'
                % (list(dominant_quality),))
        for index in tonic_indices:
            quality = tuple(
                model_positions[index].get('quality_intervals') or ())
            criteria.setdefault('tonic_role_quality_intervals', []).append(
                list(quality))
            if quality not in BEAUDET_TONIC_STRUCTURES:
                missing.append(
                    'structure_de_tonique_non_parfaite_au_role_I_%s'
                    % (list(quality),))
        for number, (kind, prog, dirn) in BEAUDET_MARCHE_TYPES.items():
            if (kind, prog, dirn) == (model_kind, progression, direction):
                type_number = number
                break
        if type_number == 1:
            missing.append(
                'symetrie_melodique_en_voix_non_etablie_requise_pour_le_type1')
    if missing:
        # Any named missing criterion (unrecognised dominant or tonic
        # structure, model outside the reference couple, progression
        # outside seconde/tierce, type-1 melodic symmetry, ...) annuls
        # the type: no numbered type is emitted on a partial criteria
        # match, and the caller keeps not_established.
        type_number = None
    record = {
        'status': 'observed' if type_number is not None else 'not_established',
        'beaudet_type': type_number,
        'model_kind': model_kind,
        'progression_interval': progression,
        'direction': direction,
        'criteria': criteria,
        'missing_criteria': missing,
        'modulation': 'not_established',
        'source': _beaudet_marche_source(),
    }
    return record


def _chromatic_beaudet_classification(candidate, basis_detail):
    """Named abstention for chromatic candidates: criteria are incomplete.

    Pitch-class facts already exposed by the candidate (bass steps,
    reproduction shift, timing profiles, internal deviations) are
    cited, but the real fundamentals are bass-anchored only and the
    progression interval in scale degrees needs a declared collection
    or spelling, neither of which the chromatic path establishes. A
    potential type 1 additionally lacks the melodic voice symmetry
    required by the definition page. No type is invented from the
    pitch-class pattern alone.
    """
    blocks = candidate.get('blocks') or []
    model_roots = [a.get('root_pc') for a in blocks[0]] if blocks else []
    shift = candidate.get('reproduction_shift_pc')
    missing = [
        'fondamentales_reelles_non_etablies_basse_ancree_seulement',
        'intervalle_de_progression_en_degres_non_etabli_sans_collection_'
        'declaree_ni_orthographe',
    ]
    if candidate.get('internal_deviations'):
        missing.append(
            'reproduction_chromatique_variee_positions_internes_deviantes')
    if (len(model_roots) == 2 and candidate.get('model_bass_pc_steps') == [5]
            and shift is not None and _signed_pc(shift) in (-2, -1)):
        missing.append(
            'symetrie_melodique_en_voix_non_etablie_visee_type1_potentiel')
    if len(model_roots) > 3:
        missing.append(
            'modele_de_plus_de_trois_sonorites_exclu_de_la_classification')
    criteria = {
        'basis': candidate.get('variation_basis') or basis_detail,
        'model_size': candidate.get('model_size'),
        'model_bass_root_pcs': model_roots,
        'model_bass_pc_steps': candidate.get('model_bass_pc_steps'),
        'reproduction_shift_pc': shift,
        'reproduction_shift_signed_pc': (
            _signed_pc(shift) if shift is not None else None),
        'first_reproduction_timing_equal':
            candidate.get('first_reproduction_timing_equal'),
        'internal_onset_profiles': candidate.get('internal_onset_profiles'),
        'internal_deviation_count': len(
            candidate.get('internal_deviations') or []),
    }
    return {
        'status': 'not_established',
        'beaudet_type': None,
        'model_kind': None,
        'progression_interval': None,
        'direction': None,
        'criteria': criteria,
        'missing_criteria': missing,
        'modulation': 'not_established',
        'source': _beaudet_marche_source(),
    }


def _tripartite_structure(blocks, closing=None):
    """Model / reproductions / closing formula, per ``tripartite.htm``.

    The model block and the reproduction blocks are the candidate's
    own ``blocks`` (first block, then the reproductions; the source
    allows the last reproduction to be only begun, which the candidate
    generation does not use here). The closing formula is attested
    only when a formula reading starting at the last reproduction
    anchor is supplied by the caller.
    """
    def _block(index, anchors):
        return {'block_index': index,
                'role': 'modele' if index == 0 else 'reproduction',
                'anchor_ticks': [a.get('tick') for a in anchors],
                'anchor_root_pcs': [a.get('root_pc') for a in anchors]}
    structure_blocks = [_block(i, b) for i, b in enumerate(blocks or [])]
    missing = []
    if closing is None:
        closing_value = 'not_established'
        missing.append(
            'formule_de_cloture_non_etablie_aucune_formule_en_arrivee_'
            'tonique_ne_commence_au_dernier_accord_de_la_derniere_'
            'reproduction_dans_les_lectures_presentes')
    else:
        closing_value = closing
    return {
        'status': 'observed' if closing is not None else 'not_established',
        'model': structure_blocks[0] if structure_blocks else 'not_established',
        'reproductions': structure_blocks[1:],
        'closing_formula': closing_value,
        'missing_criteria': missing,
        'source_page': _TRIPARTITE_PAGE,
    }


def _attach_tripartite_closing(relations, formulas):
    """Fill the closing part from formula readings starting at the last anchor.

    A closing formula is attested only by a tonic-arrival formula
    reading (generic template or named Beaudet catalogue motif) whose
    first position is exactly the last anchor of the candidate's last
    reproduction block, matching tick and attack group when both are
    exposed. Beaudet catalogue readings are listed first; several
    concurrent readings are kept in ``closing_formula_candidates``
    and none is elected beyond that ordering.
    """
    by_start = {}
    for f in formulas:
        positions = f.get('positions') or []
        if not positions or f.get('terminal') != 'tonic_arrival':
            continue
        first = positions[0]
        anchor = first.get('anchor') or {}
        key = (anchor.get('tick'), anchor.get('attack_group_index'))
        by_start.setdefault(key, []).append(f)
    for candidate in relations:
        if candidate.get('kind') not in (
                'multi_sonority_sequence_candidate',
                'diatonic_sequence_candidate'):
            continue
        blocks = candidate.get('blocks') or []
        if not blocks or not blocks[-1]:
            continue
        last = blocks[-1][-1]
        matches = by_start.get((last.get('tick'),
                                last.get('attack_group_index'))) or []
        if not matches:
            continue
        def _rank(f):
            return (0 if f.get('kind') == 'beaudet_formula_candidate' else 1,
                    f.get('span_ticks') or [])
        matches = sorted(matches, key=_rank)
        summaries = []
        for f in matches:
            summaries.append({
                'name': f.get('name'), 'kind': f.get('kind'),
                'span_ticks': f.get('span_ticks'),
                'terminal': f.get('terminal'),
                'catalogue_identity': f.get('catalogue_identity'),
                'beaudet_motif': f.get('beaudet_motif'),
                'anchor_ticks': [(p.get('anchor') or {}).get('tick')
                                   for p in f.get('positions') or []],
            })
        structure = candidate.setdefault(
            'tripartite_structure', _tripartite_structure(blocks))
        structure['status'] = 'observed'
        structure['closing_formula'] = summaries[0]
        structure['closing_formula_candidates'] = summaries
        structure['missing_criteria'] = []


def _beaudet_source_record(name):
    entry = BEAUDET_MOTIFS[name]
    record = {'motif': entry['motif'], 'name': name,
              'pattern': list(entry['pattern']),
              'figure_degrees': entry['figure_degrees'],
              'source_page': entry['source_page'],
              'source_image': entry['source_image'],
              'definition_page': _DEFINITION_PAGE,
              'instruction_page': _INSTRUCTION_PAGE,
              'illustration_page': entry['illustration_page'],
              'illustration_label_image': entry['illustration_label_image'],
              'illustration_label_degrees': entry['illustration_label_degrees']}
    if entry.get('note'):
        record['source_note'] = entry['note']
    return record


def shape(anchor):
    if not clear(anchor) or len({k%12 for k in anchor['keys']}) < 3:
        return None
    root = anchor['root_pc']
    return tuple(sorted({(k-root)%12 for k in anchor['keys']}))


def evidence(anchor):
    return {k:anchor[k] for k in ('tick','attack_group_index','root_pc','keys',
                                   'active_keys','note_ids','held_note_ids')}


def active_slice_anchors(features, min_pitch_classes=3):
    """Anchor format of ``harmonic_anchors`` on literal active slices.

    One anchor per stable active slice (every onset/release boundary, as
    in ``jazz_idioms._midi_active_frames``): ``keys`` and ``active_keys``
    both carry the complete active sonority at the slice date, ``root_pc``
    is its lowest registered key class, ``note_ids`` lists every active
    note of the slice and ``held_note_ids`` those already sounding before
    it. Only slices with at least ``min_pitch_classes`` distinct pitch
    classes are kept, so promoted root-third dyads (two classes) never
    enter a marche model through this basis either. Percussion-channel
    notes and notes without a positive gate are excluded, never repaired.
    No voice, line or function is inferred from a slice: the reading is
    the literal collection sounding at the date, kept distinct from the
    coattack basis (``harmonic_paths.harmonic_anchors``) which requires
    ``keys == active_keys`` at a coattack date.
    """
    if min_pitch_classes not in (2, 3):
        raise ValueError('Expected two or three distinct pitch classes')
    notes = [n for n in features.get('notes') or []
             if n.get('channel') != 9 and n.get('release_tick') is not None
             and n['release_tick'] > n['onset_tick']]
    ticks = sorted({n['onset_tick'] for n in notes} |
                   {n['release_tick'] for n in notes})
    attack_ticks = sorted({n['onset_tick'] for n in notes})
    group_index = {t: i for i, t in enumerate(attack_ticks)}
    anchors = []
    for start, end in zip(ticks, ticks[1:]):
        active = [n for n in notes
                  if n['onset_tick'] < end and n['release_tick'] > start]
        if not active:
            continue
        keys = sorted(n['midi_key'] for n in active)
        if len({k % 12 for k in keys}) < min_pitch_classes:
            continue
        newcomers = [n for n in active if n['onset_tick'] == start]
        carried = [n for n in active if n['onset_tick'] < start]
        anchors.append({'tick': start,
                        'attack_group_index': group_index.get(start,
                            len(attack_ticks)),
                        'keys': keys,
                        'root_pc': min(keys) % 12,
                        'note_ids': [n['id'] for n in active],
                        'held_note_ids': [n['id'] for n in carried],
                        'active_keys': list(keys),
                        'slice_span_ticks': [start, end],
                        'attack_note_ids_at_slice': [n['id'] for n in newcomers],
                        'anchor_basis': 'active_slice'})
    return anchors


def _active_slice_shape(anchor):
    """Bass-anchored shape on the literal slice collection (no ``clear``)."""
    pcs = {k % 12 for k in anchor.get('active_keys') or []}
    if len(pcs) < 3 or not anchor.get('active_keys'):
        return None
    root = anchor['root_pc']
    return tuple(sorted({(k - root) % 12 for k in anchor['active_keys']}))


def _active_slice_evidence(anchor):
    row = evidence(anchor)
    row['slice_span_ticks'] = list(anchor.get('slice_span_ticks') or
                                    [anchor['tick'], anchor['tick']])
    row['attack_note_ids_at_slice'] = list(
        anchor.get('attack_note_ids_at_slice') or [])
    row['anchor_basis'] = anchor.get('anchor_basis', 'active_slice')
    return row


def active_slice_sequence_candidates(anchors, ppq, max_gap_quarters=4):
    """Multi-sonority marche on active slices, distinct from coattacks.

    Same exact-chromatic-transposition contract as
    ``sequence_candidates`` (model of two to six sonorities, immediate
    reproduction at a non-zero chromatic shift, identical bass-anchored
    shapes, at least two distinct model roots, internal timing and
    registered bass exposed, fifth-only guard with timing symmetry and
    contrasting shapes or a dominant-seventh fifth edge), but the shape
    is read on the literal active slice collection, so a sonority whose
    notes are not coattacked can still form a model position. Slices
    with fewer than three pitch classes are never model positions, and
    no voice identity is inferred from a slice. ``blocks`` exposes, per
    position, tick, slice span, collection, root class and note ids,
    exactly as the coattack path exposes its anchors.
    """
    shapes = [_active_slice_shape(a) for a in anchors]
    roots = [a['root_pc'] for a in anchors]
    ticks = [a['tick'] for a in anchors]
    linked = [0 < b - a <= ppq * max_gap_quarters
              for a, b in zip(ticks, ticks[1:])]
    for n in range(2, MAX_SEQUENCE_LENGTH + 1):
        for i in range(len(anchors) - 2 * n + 1):
            j = i + n; end = j + n
            if not all(linked[i:end - 1]) or None in shapes[i:end]:
                continue
            if shapes[i:j] != shapes[j:end] or len(set(roots[i:j])) < 2:
                continue
            shift = (roots[j] - roots[i]) % 12
            if not shift or any((roots[k + n] - roots[k]) % 12 != shift
                                for k in range(i, j)):
                continue
            steps = [(roots[k + 1] - roots[k]) % 12 for k in range(i, j - 1)]
            fifth_only = all(s in (5, 7) for s in steps)
            timing = [ticks[k] - ticks[i] for k in range(i, j)] == \
                     [ticks[k] - ticks[j] for k in range(j, end)]
            dominant_edges = [k for k in range(i, j - 1)
                              if any(q == 'seventh' and (r + 5) % 12 == roots[k + 1]
                                     for r, q in dominant_roots(
                                         anchors[k].get('active_keys') or []))]
            if fifth_only and (not timing or
                               (len(set(shapes[i:j])) == 1 and not dominant_edges)):
                continue
            if i >= n and all(linked[i - n:j - 1]) and \
                    shapes[i - n:i] == shapes[i:j] and \
                    all((roots[k + n] - roots[k]) % 12 == shift
                        for k in range(i - n, i)):
                continue
            k = end
            while k + n <= len(anchors) and all(linked[k - 1:k + n - 1]) and \
                    shapes[k:k + n] == shapes[i:j] and \
                    all((roots[t] - roots[t - n]) % 12 == shift
                        for t in range(k, k + n)):
                k += n
            blocks = [anchors[t:t + n] for t in range(i, k, n)]
            bass_moves = [[min(y['active_keys']) - min(x['active_keys'])
                           for x, y in zip(a, b)]
                          for a, b in zip(blocks, blocks[1:])]
            candidate = {'kind': 'active_slice_sequence_candidate',
                    'anchor_basis': 'active_slice',
                    'span_ticks': [ticks[i], ticks[k - 1]],
                    'span_slice_ticks': [anchors[i]['slice_span_ticks'][0],
                                         anchors[k - 1]['slice_span_ticks'][1]],
                    'model_size': n, 'model_bass_pc_steps': steps,
                    'reproduction_shift_pc': shift,
                    'model_has_dominant_seventh_fifth_edges': dominant_edges,
                    'fifth_only': fifth_only,
                    'internal_onset_profiles': [[a['tick'] - block[0]['tick']
                                                 for a in block] for block in blocks],
                    'first_reproduction_timing_equal': timing,
                    'registered_bass_displacements': bass_moves,
                    'blocks': [[_active_slice_evidence(a) for a in block]
                               for block in blocks],
                    'voice_identity': 'not_established',
                    'tonal_sequence_type_and_modulation': 'not_established'}
            candidate['beaudet_marche_classification'] = (
                _chromatic_beaudet_classification(
                    candidate, 'active_slice_chromatic_exact_transposition'))
            candidate['tripartite_structure'] = _tripartite_structure(
                candidate['blocks'])
            yield candidate


MAX_JUMP_ELISIONS=1
MAX_JUMP_SEPARATING_ANCHORS=1


def formula_match(unit, name, pattern, beaudet=None, allow_jump=False):
    """Match a terminal-aligned suffix, with explicit per-position evidence.

    The contiguous suffix is tried first, so historical readings are
    unchanged. Only if it fails may one event flagged
    ``interpolation_candidate`` in ``structural_slot_options`` sit between
    two template positions of an extended suffix: it is reported in
    ``interpolated_positions`` under its own basis and never counts as a
    realized template position (``positions`` keeps only observed or
    structurally substituted template positions). Two interpolated events,
    at the same gap or otherwise, stay out of scope. No other skipped
    events, inferred chords, or cross-unit key choice are allowed. An open
    V is a truncated template, not an invented tonic event.
    ``beaudet`` carries the verified source record of a named catalogue
    motif; the reading then leaves ``not_established`` only for that
    motif. Generic templates (``beaudet is None``) keep
    ``catalogue_identity == 'not_established'`` unchanged. Beaudet kernels
    are read on the contiguous suffix only, with no interpolated event
    between their positions.

    With ``allow_jump`` (the explicit jump of chantier 34), and only after
    the contiguous and flagged-interpolation attempts fail, at most
    ``MAX_JUMP_ELISIONS`` interior template position may be elided: the
    reading jumps from the matched position before it to the matched
    position after it. The elided position is never the first position,
    the principal-dominant position, or (except for an open dominant,
    where the dominant closes the truncated template) the final position,
    so the terminal stays aligned on the principal dominant and open or
    deceptive destinations stay distinct from a tonic arrival. A jump is
    produced only when a real anchor separates the two matched positions:
    exactly one separating anchor, which neither observes nor substitutes
    the elided degree, must sit between them in the suffix window; without
    such an anchor no jump reading is produced at all. Every jump reading
    exposes the elided template position in ``jumped_positions`` with its
    expected degree, its template index, and the separating anchor index
    (also in ``jumped_anchor_indices``); no jump is silent, and the
    separating anchor never counts as a realized template position.
    """
    terminal = unit.get('terminal')
    if terminal not in ('tonic_arrival','deceptive','open_dominant'):
        return None
    if pattern and not isinstance(pattern[0], int):
        # Jazz slot templates are not degree patterns: they are matched
        # on jazz rows by jazz_idioms (see JAZZ_FORMULAS), never here.
        return None
    expected = pattern[:-1] if terminal=='open_dominant' else pattern
    if beaudet is None and len(expected)<3:
        return None
    if beaudet is not None and terminal!='tonic_arrival':
        # The encoded Beaudet kernels are read only on a realised tonic
        # arrival (the catalogue figures end on I); an open or deceptive
        # termination is a different reading and stays unencoded here.
        return None
    if len(expected)>MAX_FORMULA_LENGTH:
        return None
    dominant_row=-1 if terminal=='open_dominant' else -2
    attempts=[('contiguous',None,len(expected))]
    extended=len(expected)+1
    if beaudet is None and len(unit['structural_slot_options'])>=extended and len(unit['rows'])>=extended:
        attempts.extend(('interpolation',skip,extended) for skip in range(1,len(expected)))
    if allow_jump and beaudet is None and len(expected)>3:
        dominant_position=len(expected)-1 if terminal=='open_dominant' else len(expected)-2
        excluded={0,dominant_position}
        if terminal!='open_dominant':
            excluded.add(len(expected)-1)
        if len(unit['structural_slot_options'])>=len(expected)+MAX_JUMP_SEPARATING_ANCHORS-1 and len(unit['rows'])>=len(expected):
            attempts.extend(('jump',k,len(expected)) for k in range(1,len(expected)) if k not in excluded)
    for mode,skip,width in attempts:
        slots=unit['structural_slot_options'][-width:]
        rows=unit['rows'][-width:]
        if len(slots)!=width or rows[dominant_row]['anchor_index']!=unit['principal_dominant_index']:
            continue
        if mode=='interpolation' and not slots[skip].get('interpolation_candidate'):
            continue
        if mode=='jump':
            separating_slot,separating_row=slots[skip],rows[skip]
            separating_anchor=separating_row.get('anchor') or {}
            if not separating_anchor.get('keys'):
                continue
            if expected[skip] in separating_slot['observed_degree_options'] or expected[skip] in separating_slot['substitution_slot_options']:
                continue
        template_slots=slots if skip is None else slots[:skip]+slots[skip+1:]
        template_rows=rows if skip is None else rows[:skip]+rows[skip+1:]
        template_expected=expected if mode!='jump' else expected[:skip]+expected[skip+1:]
        matched=[]
        for slot,row,d in zip(template_slots,template_rows,template_expected):
            if d in slot['observed_degree_options']:
                basis='observed_degree'
            elif d in slot['substitution_slot_options']:
                basis='structural_substitution'
            else:
                break
            a=row['anchor']
            matched.append({'anchor_index':row['anchor_index'],'expected_degree':d,'basis':basis,
                            'observed_degrees':slot['observed_degree_options'],
                            'substitution_options':slot['substitution_slot_options'],
                            'bass_relative_pc':(min(a['keys'])-unit['tonic_pc'])%12,
                            'degree_readings':row['degree_readings'],'anchor':a})
        if len(matched)!=len(template_expected):
            continue
        if terminal=='deceptive' and matched[-1]['basis']!='structural_substitution':
            continue
        result={'kind':'harmonic_formula_candidate','name':name,'template_degrees':list(pattern),
                'realized_degrees':list(template_expected),'tonic_pc':unit['tonic_pc'],'mode':unit['mode'],
                'terminal':terminal,'span_ticks':[matched[0]['anchor']['tick'],matched[-1]['anchor']['tick']],
                'positions':matched,'unit_indices':[unit['start_index'],unit['end_index']],
                'nested_arrivals':unit['nested_local_arrivals'],
                'interventions':unit['interventions'],
                'catalogue_identity':(('beaudet_motif_%s' % beaudet['motif']) if beaudet is not None else 'not_established')}
        if mode=='interpolation':
            slot,row=slots[skip],rows[skip]
            a=row['anchor']
            result['interpolated_positions']=[{'kind':'interpolated_position',
                'anchor_index':row['anchor_index'],'expected_degree':None,
                'basis':'interpolation_candidate','interpolation_candidate':True,
                'observed_degrees':slot['observed_degree_options'],
                'substitution_options':slot['substitution_slot_options'],
                'between_template_degrees':[expected[skip-1],expected[skip]],
                'between_template_position_indices':[skip-1,skip],
                'bass_relative_pc':(min(a['keys'])-unit['tonic_pc'])%12,
                'degree_readings':row['degree_readings'],'anchor':a}]
            result['interpolated_anchor_indices']=[row['anchor_index']]
        if mode=='jump':
            slot,row=slots[skip],rows[skip]
            a=row['anchor']
            result['jumped_positions']=[{'kind':'jumped_position',
                'template_position_index':skip,'expected_degree':expected[skip],
                'anchor_index':row['anchor_index'],'separating_anchor_index':row['anchor_index'],
                'basis':'explicit_jump_elision','explicit_jump':True,
                'observed_degrees':slot['observed_degree_options'],
                'substitution_options':slot['substitution_slot_options'],
                'between_template_degrees':[expected[skip-1],expected[skip+1]],
                'between_template_position_indices':[skip-1,skip+1],
                'bass_relative_pc':(min(a['keys'])-unit['tonic_pc'])%12,
                'degree_readings':row['degree_readings'],'anchor':a}]
            result['jumped_anchor_indices']=[row['anchor_index']]
            result['separating_anchor_indices']=[row['anchor_index']]
        if beaudet is not None:
            result['beaudet_motif']=beaudet['motif']
            result['beaudet_source']=beaudet
        return result
    return None


def beaudet_motif_report(units, beaudet_readings):
    """Explicit per-motif abstentions, never a fabricated reading.

    One row per encoded motif (and per motif number), in registry order:
    ``witnessed`` when at least one reading of that motif was matched on
    the supplied units, ``no_witness_in_batch`` otherwise. The not-encoded
    catalogue motifs and the combinations/marches are consigned here as
    explicitly not encoded, so an absence in a batch is never read as a
    negative claim about a motif that was never encoded.
    """
    by_name = {}
    for r in beaudet_readings:
        by_name.setdefault(r['name'], []).append(r)
    rows = []
    for name, entry in BEAUDET_MOTIFS.items():
        witnesses = by_name.get(name, [])
        rows.append({
            'name': name,
            'motif': entry['motif'],
            'pattern': list(entry['pattern']),
            'status': 'witnessed' if witnesses else 'no_witness_in_batch',
            'witness_count': len(witnesses),
            'witness_spans': [list(w['span_ticks']) for w in witnesses],
            'abstention': (None if witnesses else
                'no tonic-arrival suffix of the %s pattern on the supplied '
                'units; no reading fabricated for this motif' % name),
            'source': _beaudet_source_record(name)})
    # The registry accounts for every catalogue number 1..20 either as an
    # encoded template (BEAUDET_MOTIFS) or as a not-encoded entry; motif
    # 3 appears in both only because its secondary-dominant figure head
    # is not encoded while its plain-degree illustration kernel is.
    not_encoded_keys = [str(k) for k in BEAUDET_MOTIFS_NOT_ENCODED]
    return {
        'kind': 'beaudet_motif_report', 'status': 'observed',
        'motifs': rows,
        'motif_numbers_encoded': sorted({entry['motif'] for entry in BEAUDET_MOTIFS.values()}),
        'motifs_not_encoded_keys': not_encoded_keys,
        'motifs_not_encoded': [
            {'motif': motif, 'reason': reason,
             'source_page': _CATALOGUE_PAGE, 'source_image': _CATALOGUE_IMAGE}
            for motif, reason in BEAUDET_MOTIFS_NOT_ENCODED.items()],
        'combinations_not_encoded': BEAUDET_COMBINATIONS_NOT_ENCODED,
        'reading_count': len(beaudet_readings),
        'catalogue_identity_rule': (
            'catalogue_identity leaves not_established only on a reading '
            'carrying beaudet_motif and beaudet_source; generic FORMULAS '
            'readings keep not_established')}


def formula_candidates(units, include_beaudet=False, allow_jump=False):
    found={}
    for u in units['relations']:
        for name,pattern in FORMULAS.items():
            if name in JAZZ_FORMULAS:
                # Separated family, matched by jazz_idioms on rows.
                continue
            r=formula_match(u,name,pattern,allow_jump=allow_jump)
            if r:
                key=(name,r['tonic_pc'],r['mode'],r['terminal'],tuple(p['anchor_index'] for p in r['positions']))
                if key not in found:
                    found[key]=r
                else:
                    found[key].setdefault('alternative_unit_indices',[]).append(r['unit_indices'])
        if include_beaudet:
            for name in BEAUDET_MOTIFS:
                r=formula_match(u, name, BEAUDET_MOTIFS[name]['pattern'],
                                beaudet=_beaudet_source_record(name))
                if r:
                    key=(name,r['tonic_pc'],r['mode'],r['terminal'],tuple(p['anchor_index'] for p in r['positions']))
                    if key not in found:
                        found[key]=r
                    else:
                        found[key].setdefault('alternative_unit_indices',[]).append(r['unit_indices'])
    return list(found.values())


def formula_recurrences(formulas):
    """Compare consecutive realizations; one shared boundary anchor is allowed."""
    groups=defaultdict(list)
    for f in formulas:
        groups[f['name']].append(f)
    for name,group in groups.items():
        group.sort(key=lambda f:f['span_ticks'])
        # Consecutive non-overlapping matches, not every quadratic pair.
        prior=None
        for b in group:
            if prior is None:
                prior=b;continue
            a=prior
            if a['positions'][-1]['anchor_index']>b['positions'][0]['anchor_index']:
                continue
            aa,bb=a['positions'],b['positions']
            paired=list(zip(aa,bb))
            yield {'kind':'harmonic_formula_recurrence','name':name,'span_ticks':[a['span_ticks'][0],b['span_ticks'][1]],
                   'first':a,'second':b,'tonic_displacement_pc':(b['tonic_pc']-a['tonic_pc'])%12,
                   'mode_changed':a['mode']!=b['mode'],'terminal_changed':a['terminal']!=b['terminal'],
                   'shared_boundary_anchor':aa[-1]['anchor_index']==bb[0]['anchor_index'],
                   'unrealized_template_tail_first':a['template_degrees'][len(aa):],
                   'unrealized_template_tail_second':b['template_degrees'][len(bb):],
                   'changed_structural_realizations':[p['expected_degree'] for p,q in paired if p['basis']!=q['basis'] or p['observed_degrees']!=q['observed_degrees']],
                   'changed_relative_bass_degrees':[p['expected_degree'] for p,q in paired if p['bass_relative_pc']!=q['bass_relative_pc']],
                   'changed_relative_sonorities':[p['expected_degree'] for p,q in paired if
                       {(k-a['tonic_pc'])%12 for k in p['anchor']['keys']} != {(k-b['tonic_pc'])%12 for k in q['anchor']['keys']}],
                   'onset_profiles_equal':[p['anchor']['tick']-aa[0]['anchor']['tick'] for p in aa]==[q['anchor']['tick']-bb[0]['anchor']['tick'] for q in bb],
                   'aligned_onset_profiles_equal':[p['anchor']['tick']-aa[0]['anchor']['tick'] for p,q in paired]==[q['anchor']['tick']-bb[0]['anchor']['tick'] for p,q in paired],
                   'phrase_or_perceptual_identity':'not_established'}
            prior=b


def _sequence_deviation(model_anchor, model_index, model_shape, model_root,
                        repro_anchor, repro_index, repro_shape, shift,
                        position_in_model, block_index):
    """One non-conforming reproduction position, never silently absorbed.

    The expected relative shape is the model shape transposed by
    ``shift`` from the model root; the expected root is the model root
    plus ``shift``. Every disagreement (shape, root or both) is exposed
    with its expected and observed values.
    """
    expected_root=(model_root+shift)%12
    return {'kind':'internal_deviation','position_in_model':position_in_model,
            'block_index':block_index,
            'model_anchor_index':model_index,
            'reproduction_anchor_index':repro_index,
            'model_shape':list(model_shape),'expected_shape':list(model_shape),
            'observed_shape':list(repro_shape),
            'model_root_pc':model_root,'expected_root_pc':expected_root,
            'observed_root_pc':repro_anchor['root_pc'],
            'root_deviation_pc':(repro_anchor['root_pc']-expected_root)%12,
            'shape_deviates':repro_shape!=model_shape,
            'root_deviates':repro_anchor['root_pc']!=expected_root,
            'model_anchor':evidence(model_anchor),
            'reproduction_anchor':evidence(repro_anchor)}


def sequence_candidates(anchors, ppq, max_gap_quarters=4):
    """Adjacent multi-sonority model and reproduction, not one-chord planing.

    Exact transposition of bass-anchored collections; compare internal timing and
    registered bass, without asserting inferred voice identity or a tonal key.
    Fifth-cycle-only models need temporal symmetry and at least two shapes or
    actual dominant-seventh-to-fifth bass motion inside the model.

    Bounded internal variation (chantier 34): when the exact path fails,
    a model of at least three sonorities may be reproduced with some
    interior positions varying, provided the first and last positions
    reproduce exactly (same relative shape, root displaced by the one
    reproduction shift) -- d'un demi-ton à l'autre, la tête et la queue
    ancrent l'identité du modèle et le parallélisme d'une seule
    sonorité, ou une fin en dominantes parallèles, ne sont jamais
    promus. Every deviating interior position is enumerated in
    ``internal_deviations`` with its expected shape/root and observed
    shape/root; the model identity itself (``blocks`` first block) is
    never rewritten to absorb a deviation. Exact candidates keep
    ``internal_deviations == []`` explicitly. The systematic quality
    variation of a diatonic displacement is a separate candidate
    (``diatonic_sequence_candidates``) and is not duplicated here: the
    shift here is one constant chromatic displacement. Extension
    blocks after the first reproduction follow the same rule pairwise
    (their own first position measured against the previous block, all
    deviations enumerated), and a suffix-suppression starting at an
    earlier start is skipped exactly as on the exact path.
    """
    shapes=[shape(a) for a in anchors]
    roots=[a['root_pc'] for a in anchors]
    ticks=[a['tick'] for a in anchors]
    linked=[0<b-a<=ppq*max_gap_quarters for a,b in zip(ticks,ticks[1:])]

    def is_exact_pair(model_start, repro_start, n, shift):
        return (all(linked[model_start:repro_start+n])
                and all(shapes[repro_start+o]==shapes[model_start+o]
                        for o in range(n))
                and all((roots[repro_start+o]-roots[model_start+o])%12==shift
                        for o in range(n)))

    def anchored_variation(model_start, repro_start, n, shift):
        """Deviations of one block pair, or None if not an anchored variation.

        First and last positions must match exactly (shape and root
        displacement); interior positions may deviate and are each
        enumerated. Requires at least one interior deviation (an exact
        pair is the historical path, not a variation).
        """
        if n<3 or not all(linked[model_start:repro_start+n]):
            return None
        for o in (0,n-1):
            if shapes[repro_start+o]!=shapes[model_start+o]:
                return None
            if (roots[repro_start+o]-roots[model_start+o])%12!=shift:
                return None
        deviations=[]
        for o in range(1,n-1):
            if shapes[repro_start+o]!=shapes[model_start+o] \
                    or (roots[repro_start+o]-roots[model_start+o])%12!=shift:
                deviations.append(_sequence_deviation(
                    anchors[model_start+o],model_start+o,shapes[model_start+o],roots[model_start+o],
                    anchors[repro_start+o],repro_start+o,shapes[repro_start+o],shift,o,
                    (repro_start-model_start)//n))
        return deviations or None

    for n in range(2,MAX_SEQUENCE_LENGTH+1):
        for i in range(len(anchors)-2*n+1):
            j=i+n; end=j+n
            if not all(linked[i:end-1]) or None in shapes[i:end]:
                continue
            if len(set(roots[i:j]))<2:
                continue
            shift=(roots[j]-roots[i])%12
            if not shift:
                continue
            exact=shapes[i:j]==shapes[j:end] and all((roots[k+n]-roots[k])%12==shift for k in range(i,j))
            deviations=[]
            if not exact:
                found=anchored_variation(i,j,n,shift)
                if found is None:
                    continue
                deviations=found
            steps=[(roots[k+1]-roots[k])%12 for k in range(i,j-1)]
            fifth_only=all(s in (5,7) for s in steps)
            timing=[ticks[k]-ticks[i] for k in range(i,j)]==[ticks[k]-ticks[j] for k in range(j,end)]
            dominant_edges=[k for k in range(i,j-1) if any(q=='seventh' and (r+5)%12==roots[k+1]
                            for r,q in dominant_roots(anchors[k]['keys']))]
            if fifth_only and (not timing or (len(set(shapes[i:j]))==1 and not dominant_edges)):
                continue
            # Do not repeat the same shifted block when it is just the suffix
            # of a longer equal-shift run of this model length. The same
            # suppression applies across the exact/varied boundary: a
            # varied pair whose start is the suffix of an exact run of
            # the same shift already yielded the extended span.
            if i>=n and all(linked[i-n:j-1]) and shapes[i-n:i]==shapes[i:j] and all((roots[k+n]-roots[k])%12==shift for k in range(i-n,i)):
                continue
            if not exact and i>=n and (is_exact_pair(i-n,i,n,shift) or anchored_variation(i-n,i,n,shift) is not None):
                continue
            k=end
            all_deviations=list(deviations)
            while k+n<=len(anchors) and all(linked[k-1:k+n-1]) and None not in shapes[k:k+n]:
                pair_shift=(roots[k]-roots[k-n])%12
                if not pair_shift or pair_shift!=shift:
                    break
                if is_exact_pair(k-n,k,n,pair_shift):
                    k+=n
                    continue
                following=anchored_variation(k-n,k,n,pair_shift)
                if following is None:
                    break
                all_deviations.extend(following)
                k+=n
            blocks=[anchors[t:t+n] for t in range(i,k,n)]
            bass_moves=[[min(y['keys'])-min(x['keys']) for x,y in zip(a,b)] for a,b in zip(blocks,blocks[1:])]
            candidate={'kind':'multi_sonority_sequence_candidate','span_ticks':[ticks[i],ticks[k-1]],
                   'model_size':n,'model_bass_pc_steps':steps,'reproduction_shift_pc':shift,
                   'model_has_dominant_seventh_fifth_edges':dominant_edges,'fifth_only':fifth_only,
                   'internal_onset_profiles':[ [a['tick']-block[0]['tick'] for a in block] for block in blocks],
                   'first_reproduction_timing_equal':timing,'registered_bass_displacements':bass_moves,
                   'blocks':[[evidence(a) for a in block] for block in blocks],
                   'internal_deviations':all_deviations,
                   'variation_basis':('exact_chromatic_transposition' if not all_deviations
                                       else 'anchored_internal_variation'),
                   'tonal_sequence_type_and_modulation':'not_established'}
            candidate['beaudet_marche_classification']=(
                _chromatic_beaudet_classification(candidate,'chromatic_coattack'))
            candidate['tripartite_structure']=_tripartite_structure(candidate['blocks'])
            yield candidate


DIATONIC_QUALITY_NAMES = {
    (0, 3, 7): 'minor_triad', (0, 4, 7): 'major_triad',
    (0, 3, 6): 'diminished_triad', (0, 4, 8): 'augmented_triad',
    (0, 3, 7, 10): 'minor_seventh', (0, 4, 7, 11): 'major_seventh',
    (0, 4, 7, 10): 'dominant_seventh',
    (0, 3, 6, 10): 'half_diminished_seventh',
    (0, 3, 6, 9): 'diminished_seventh',
    (0, 3, 7, 11): 'minor_major_seventh',
    (0, 4, 7, 9): 'major_sixth', (0, 3, 7, 9): 'minor_sixth',
}


def _diatonic_quality(intervals):
    return DIATONIC_QUALITY_NAMES.get(tuple(intervals),
                                      'tertian_intervals_%s' % '_'.join(map(str, intervals)))


def _diatonic_degree_options(readings, collection):
    """Degree options of one anchor under one candidate collection.

    ``readings`` are the shared ``degree_readings`` output for the
    candidate tonic and mode family (itself built on ``diatonic_roles``);
    no parallel scale table is kept here. One candidate carries exactly
    one collection -- 'major', 'natural_minor', 'harmonic_minor' or
    'melodic_minor' -- so sonorities borrowed from different minor
    variants never combine into a single candidate. Dyads (promoted
    arrival anchors) stay out, as in the chromatic path.
    """
    options = {}
    for r in readings:
        if r.get('chord_size', 3) < 3 or r.get('collection') != collection:
            continue
        entry = options.setdefault(r['degree'], {
            'degree': r['degree'], 'root_pc': r['root_pc'],
            'intervals': tuple(r['intervals']), 'chord_size': r['chord_size'],
            'collections': []})
        if r['collection'] not in entry['collections']:
            entry['collections'].append(r['collection'])
    return options


DIATONIC_CANDIDATE_COLLECTIONS = (
    ('major', 'major'), ('minor', 'natural_minor'),
    ('minor', 'harmonic_minor'), ('minor', 'melodic_minor'),
)


def diatonic_sequence_candidates(anchors, ppq, max_gap_quarters=4):
    """Immediate reproduction at constant displacement in scale degrees.

    Bounded extension of ``sequence_candidates``: the chromatic path
    (exact transposition, identical shapes) is unchanged; here, under
    one declared candidate tonic and one collection, every model
    degree is shifted by the same displacement of one palier in
    degrees -- plus or minus one scale degree, Beaudet's "palier
    supérieur ou inférieur de l'échelle" -- and the quality of each
    sonority may vary by position, with every per-position quality
    change exposed. A model has at least two sonorities, so the
    parallelism of a single sonority is never promoted; a fifth-only
    model follows the same guard as the chromatic path (initial
    timing symmetry plus contrasting model qualities or a
    dominant-seventh fifth edge), and a span made only of dominant
    sevenths joined by fifths is an ordinary dominant chain, never a
    diatonic marche. Concurrent tonic/collection candidates are
    yielded separately; none is established as a centre, and no
    modulation or voice identity is deduced from the displacement.
    """
    ticks = [a['tick'] for a in anchors]
    linked = [0 < b - a <= ppq * max_gap_quarters for a, b in zip(ticks, ticks[1:])]

    def shifted_block(options, start, source_degrees, delta):
        degrees = []
        for k, degree in enumerate(source_degrees):
            target = (degree - 1 + delta) % 7 + 1
            if target not in options[start + k]:
                return None
            degrees.append(target)
        return degrees

    for tonic in range(12):
        readings_by_family = {}
        for family, mode in DIATONIC_CANDIDATE_COLLECTIONS:
            if family not in readings_by_family:
                readings_by_family[family] = [
                    degree_readings(a, tonic, family)
                    if len({k % 12 for k in a['keys']}) >= 3 else []
                    for a in anchors]
            options = [_diatonic_degree_options(rs, mode)
                       for rs in readings_by_family[family]]
            if sum(bool(o) for o in options) < 4:
                continue
            for n in range(2, MAX_SEQUENCE_LENGTH + 1):
                for i in range(len(anchors) - 2 * n + 1):
                    if not all(linked[i:i + 2 * n - 1]) or not all(options[i:i + 2 * n]):
                        continue
                    deltas = sorted({(d2 - d1) % 7
                                     for d1 in options[i]
                                     for d2 in options[i + n]})
                    for delta in deltas:
                        if delta not in (1, 6):
                            continue
                        model_degrees = []
                        reproduction_degrees = None
                        for k in range(n):
                            picked = None
                            for d1 in sorted(options[i + k]):
                                d2 = (d1 - 1 + delta) % 7 + 1
                                if d2 in options[i + n + k]:
                                    picked = (d1, d2)
                                    break
                            if picked is None:
                                model_degrees = None
                                break
                            model_degrees.append(picked[0])
                            if reproduction_degrees is None:
                                reproduction_degrees = []
                            reproduction_degrees.append(picked[1])
                        if model_degrees is None or len(set(model_degrees)) < 2:
                            continue
                        # Suffix of a longer equal-displacement run: the
                        # earlier start already yielded the extended span.
                        if i >= n and all(linked[i - n:i + n - 1]) \
                                and all(options[i - n:i]) \
                                and all(any((d_prev - 1 + delta) % 7 + 1 == model_degrees[k]
                                            for d_prev in options[i - n + k])
                                        for k in range(n)):
                            continue
                        model_roots = [options[i + k][d]['root_pc']
                                       for k, d in enumerate(model_degrees)]
                        model_steps = [(b - a) % 12 for a, b in zip(model_roots, model_roots[1:])]
                        timing = [ticks[k] - ticks[i] for k in range(i, i + n)] == \
                                 [ticks[k] - ticks[i + n] for k in range(i + n, i + 2 * n)]
                        dominant_edges = [k for k in range(i, i + n - 1)
                                          if any(q == 'seventh' and (r + 5) % 12 == model_roots[k + 1 - i]
                                                  for r, q in dominant_roots(anchors[k]['keys']))]
                        model_qualities = [options[i + k][d]['intervals']
                                           for k, d in enumerate(model_degrees)]
                        fifth_only = bool(model_steps) and all(s in (5, 7) for s in model_steps)
                        if fifth_only and (not timing or (len(set(model_qualities)) == 1 and not dominant_edges)):
                            continue
                        span_roots = model_roots + [options[i + n + k][d]['root_pc']
                                                    for k, d in enumerate(reproduction_degrees)]
                        span_steps = [(b - a) % 12 for a, b in zip(span_roots, span_roots[1:])]
                        span_qualities = [options[i + k][model_degrees[k]]['intervals'] for k in range(n)] + \
                            [options[i + n + k][reproduction_degrees[k]]['intervals'] for k in range(n)]
                        if all(s in (5, 7) for s in span_steps) and \
                                all(_diatonic_quality(q) == 'dominant_seventh' for q in span_qualities):
                            continue
                        block_degrees = [list(model_degrees), list(reproduction_degrees)]
                        end = i + 2 * n
                        while end + n <= len(anchors) and all(linked[end - 1:end + n - 1]):
                            following = shifted_block(options, end, block_degrees[-1], delta)
                            if following is None:
                                break
                            block_degrees.append(following)
                            end += n
                        blocks = [anchors[t:t + n] for t in range(i, end, n)]
                        positions = []
                        for block_index, degrees in enumerate(block_degrees):
                            for position_in_model, degree in enumerate(degrees):
                                anchor_index = i + block_index * n + position_in_model
                                entry = options[anchor_index][degree]
                                positions.append({
                                    'anchor_index': anchor_index,
                                    'block_index': block_index,
                                    'position_in_model': position_in_model,
                                    'degree': degree,
                                    'root_pc': entry['root_pc'],
                                    'quality': _diatonic_quality(entry['intervals']),
                                    'quality_intervals': list(entry['intervals']),
                                    'chord_size': entry['chord_size'],
                                    'collections': list(entry['collections']),
                                    'anchor': evidence(anchors[anchor_index])})
                        quality_changes = []
                        for position_in_model in range(n):
                            model_entry = options[i + position_in_model][model_degrees[position_in_model]]
                            repro_entry = options[i + n + position_in_model][reproduction_degrees[position_in_model]]
                            quality_changes.append({
                                'position_in_model': position_in_model,
                                'model_degree': model_degrees[position_in_model],
                                'model_quality': _diatonic_quality(model_entry['intervals']),
                                'model_quality_intervals': list(model_entry['intervals']),
                                'reproduction_degree': reproduction_degrees[position_in_model],
                                'reproduction_quality': _diatonic_quality(repro_entry['intervals']),
                                'reproduction_quality_intervals': list(repro_entry['intervals']),
                                'quality_changed': model_entry['intervals'] != repro_entry['intervals'],
                                'chromatic_root_shift_pc': (repro_entry['root_pc'] - model_entry['root_pc']) % 12})
                        bass_moves = [[min(y['keys']) - min(x['keys']) for x, y in zip(a, b)]
                                      for a, b in zip(blocks, blocks[1:])]
                        candidate = {'kind': 'diatonic_sequence_candidate',
                                'basis': 'diatonic_degree_displacement',
                                'span_ticks': [ticks[i], ticks[end - 1]],
                                'candidate_tonic_pc': tonic,
                                'candidate_mode': mode,
                                'candidate_mode_family': family,
                                'tonic_established': False,
                                'model_size': n,
                                'block_count': len(blocks),
                                'degree_displacement_mod7': delta,
                                'degree_displacement': delta if delta <= 3 else delta - 7,
                                'model_degrees': list(model_degrees),
                                'reproduction_degrees': list(reproduction_degrees),
                                'block_degrees': [list(d) for d in block_degrees],
                                'model_root_pc_steps': model_steps,
                                'model_has_dominant_seventh_fifth_edges': dominant_edges,
                                'fifth_only': fifth_only,
                                'quality_changes_by_position': quality_changes,
                                'positions': positions,
                                'internal_onset_profiles': [[a['tick'] - block[0]['tick'] for a in block] for block in blocks],
                                'first_reproduction_timing_equal': timing,
                                'registered_bass_displacements': bass_moves,
                                'blocks': [[evidence(a) for a in block] for block in blocks],
                                'modulation': 'not_established',
                                'voice_identity': 'not_established',
                                'tonal_sequence_type_and_modulation': 'not_established'}
                        candidate['beaudet_marche_classification'] = (
                            _diatonic_beaudet_classification(candidate))
                        if candidate['beaudet_marche_classification']['beaudet_type'] is not None:
                            candidate['tonal_sequence_type_and_modulation'] = (
                                'beaudet_marche_type_%s'
                                % candidate['beaudet_marche_classification']['beaudet_type'])
                        candidate['tripartite_structure'] = _tripartite_structure(
                            candidate['blocks'])
                        yield candidate


def interpolated_sequence_relations(units, sequences):
    """Cross functional units with sequence candidates, preserving both verbatim.

    A relation is emitted only when the whole sequence lies strictly inside
    one functional-unit candidate and the anchors immediately framing it
    inside that unit carry observed degrees that are neighbours in the
    fifth cycle. No sequence type or modulation is established.
    """
    for unit in units['relations']:
        if unit.get('kind')!='functional_unit_candidate':
            continue
        rows=unit.get('rows') or []
        slots=unit.get('structural_slot_options') or []
        if len(rows)!=len(slots) or not rows:
            continue
        positions={}
        for pos,row in enumerate(rows):
            a=row['anchor']
            positions.setdefault((a.get('tick'),a.get('attack_group_index')),pos)
        unit_span=unit.get('span_ticks') or [rows[0]['anchor'].get('tick'),rows[-1]['anchor'].get('tick')]
        for seq in sequences:
            span=seq.get('span_ticks') or []
            if len(span)!=2 or span[0]<unit_span[0] or span[1]>unit_span[1]:
                continue
            flat=[ev for block in seq.get('blocks') or [] for ev in block]
            if len(flat)<4:
                continue
            first=flat[0]
            pos=positions.get((first.get('tick'),first.get('attack_group_index')))
            if pos is None or pos+len(flat)>=len(rows):
                continue
            if any((rows[pos+k]['anchor'].get('tick'),rows[pos+k]['anchor'].get('attack_group_index'))
                   !=(ev.get('tick'),ev.get('attack_group_index')) for k,ev in enumerate(flat)):
                continue
            seq_start=rows[pos]['anchor_index']
            seq_end=rows[pos+len(flat)-1]['anchor_index']
            if not (unit['start_index']<seq_start and seq_end<unit['end_index']):
                continue
            left_degrees=list(slots[pos-1]['observed_degree_options'])
            right_degrees=list(slots[pos+len(flat)]['observed_degree_options'])
            pairs=[[a,b] for a in left_degrees for b in right_degrees if CYCLE.get(a)==b]
            if not pairs:
                continue
            principal=unit.get('principal_dominant_index')
            yield {'kind':'interpolated_sequence_candidate','beaudet_interpolation_type':2,
                   'unit_indices':[unit['start_index'],unit['end_index']],
                   'unit_tonic_pc':unit.get('tonic_pc'),'unit_mode':unit.get('mode'),
                   'unit_terminal':unit.get('terminal'),
                   'span_ticks':list(span),'sequence_anchor_indices':[seq_start,seq_end],
                   'framing_anchors':{
                       'left_anchor_index':rows[pos-1]['anchor_index'],
                       'left_observed_degrees':left_degrees,
                       'left_anchor':rows[pos-1]['anchor'],
                       'right_anchor_index':rows[pos+len(flat)]['anchor_index'],
                       'right_observed_degrees':right_degrees,
                       'right_anchor':rows[pos+len(flat)]['anchor'],
                       'cycle_neighbor_pairs':pairs},
                   'principal_dominant_index':principal,
                   'includes_principal_dominant':principal is not None and seq_start<=principal<=seq_end,
                   'sequence':seq,
                   'tonal_sequence_type_and_modulation':'not_established',
                   'catalogue_identity':'not_established'}


def harmonic_syntax(anchors, units, ppq, max_gap_quarters=4, include_beaudet=False, allow_jump=False, active_slice_anchors_input=None):
    """Historical coattack path by default; active slices only on request.

    With ``active_slice_anchors_input`` (a distinct anchor list built by
    ``active_slice_anchors``), exact-chromatic marche candidates are
    additionally read on those literal active slices under the separate
    kind ``active_slice_sequence_candidate``; the coattack relations,
    counts and order are unchanged, and the active-slice relations are
    appended after them without entering the interpolated-sequence
    crossing. The default (no such input) keeps the historical
    relations and counts, including HR-216, and adds the Beaudet
    marche classification abstentions and tripartite structure
    records described in the module docstring; a tripartite closing
    formula is filled here, in this call only, when a tonic-arrival
    formula reading starts at a candidate's last reproduction anchor.
    """
    if ppq<=0 or max_gap_quarters<=0:
        raise ValueError('Positive PPQ and horizon required')
    if len(anchors)>MAX_ANCHORS or units['status']!='observed':
        return {'status':'blocked_input_scope','anchor_count':len(anchors),'relations':[]}
    formulas=formula_candidates(units, include_beaudet=include_beaudet, allow_jump=allow_jump)
    if len(formulas)>MAX_OCCURRENCES:
        return {'status':'blocked_formula_budget','anchor_count':len(anchors),'relations':[]}
    beaudet_readings=[dict(f, kind='beaudet_formula_candidate')
                      for f in formulas if f['name'] in BEAUDET_MOTIFS]
    generic_formulas=[f for f in formulas if f['name'] in GENERIC_FORMULA_NAMES]
    relations=list(generic_formulas)
    sequences=[]
    diatonic_sequence_count=0
    for group in (formula_recurrences(generic_formulas),sequence_candidates(anchors,ppq,max_gap_quarters),
                  diatonic_sequence_candidates(anchors,ppq,max_gap_quarters)):
        for r in group:
            relations.append(r)
            if r['kind']=='multi_sonority_sequence_candidate':
                sequences.append(r)
            if r['kind']=='diatonic_sequence_candidate':
                diatonic_sequence_count+=1
            if len(relations)>MAX_OCCURRENCES:
                return {'status':'blocked_relation_budget','anchor_count':len(anchors),'relations':[]}
    for r in interpolated_sequence_relations(units,sequences):
        relations.append(r)
        if len(relations)>MAX_OCCURRENCES:
            return {'status':'blocked_relation_budget','anchor_count':len(anchors),'relations':[]}
    active_slice_sequence_count=0
    if active_slice_anchors_input is not None:
        for r in active_slice_sequence_candidates(active_slice_anchors_input,ppq,max_gap_quarters):
            relations.append(r)
            active_slice_sequence_count+=1
            if len(relations)>MAX_OCCURRENCES:
                return {'status':'blocked_relation_budget','anchor_count':len(anchors),'relations':[]}
    report = beaudet_motif_report(units, beaudet_readings) if include_beaudet else None
    for r in beaudet_readings:
        relations.append(r)
        if len(relations)>MAX_OCCURRENCES:
            return {'status':'blocked_relation_budget','anchor_count':len(anchors),'relations':[]}
    _attach_tripartite_closing(relations, list(generic_formulas)+list(beaudet_readings))
    return {'status':'observed','anchor_count':len(anchors),'formula_count':len(generic_formulas),
            'diatonic_sequence_count':diatonic_sequence_count,
            'active_slice_anchor_count':len(active_slice_anchors_input) if active_slice_anchors_input is not None else 0,
            'active_slice_sequence_count':active_slice_sequence_count,
            'beaudet_motif_count':len(beaudet_readings) if include_beaudet else 0,
            'beaudet_motif_report':report,
            'allow_jump':allow_jump,'max_gap_quarters':max_gap_quarters,'relations':relations}
