"""Read literal Jazz Harmony Treebank chord/measure/beat annotations.

No audio, notes, or trees are inferred. The JHT simplified chord grammar
is normalized via the existing MusicXML declaration decoder, without
fabricating a score. Documented producible forms (basic form plus optional
6/7/^7) are admitted, including combinations the decoder expresses through
degree operations; undocumented symbols such as a lone '^' remain
unsupported and interrupt paths. Ticks are computed at the declared meter
denominator (beats are 1-indexed denominator units), scaled so ticks stay
integral; a grid is admitted only when measure contiguity, a downbeat in
every measure, and strict tick monotonicity are all verifiable. Source
annotation indices remain stable.

The public CLI route reads only a local document in this simplified
format (``jazz_grid_entries`` below): one grid entry object, or a list
of entry objects, each carrying ``meter``/``chords``/``measures``/
``beats``. Structural type errors abort with an explicit reason;
semantic adapter rejections (``jht_grid`` reasons such as
``invalid_measure_or_beat``) stay per-entry rejections. A declared
source is required (CLI label or an identical ``source`` on every
entry); nothing is downloaded and no third-party corpus is embedded.
"""
import re
import xml.etree.ElementTree as ET
from .harmony_symbols import decode_harmony

FORMS={'':'major','6':'major-sixth','7':'dominant','^7':'major-seventh',
       'm':'minor','m6':'minor-sixth','m7':'minor-seventh','m^7':'major-minor',
       '+':'augmented','+7':'augmented-seventh','o':'diminished',
       'o7':'diminished-seventh','%':'half-diminished','%7':'half-diminished',
       'sus':'suspended-fourth'}

# Documented producible combinations of a basic form and an optional
# 6/7/^7 extension (JHT readme grammar) that the MusicXML kind alone does
# not express. They are normalized through the decoder's degree operations
# (add/alter relative to the kind), never by guessing a new kind. The lone
# '^' is not a documented form and is deliberately absent here.
EXTENSIONS={
    '+6':('augmented',[(6,0,'add')]),
    '+^7':('augmented',[(7,1,'add')]),
    '%6':('half-diminished',[(6,0,'add')]),
    '%^7':('half-diminished',[(7,1,'alter')]),
    'o6':('diminished',[(6,0,'add')]),
    'o^7':('diminished',[(7,1,'add')]),
    'sus7':('suspended-fourth',[(7,0,'add')]),
}

def decode_jht_symbol(symbol):
    m=re.fullmatch(r'([A-G])([#b]?)(.*)',symbol)
    if not m or (m[3] not in FORMS and m[3] not in EXTENSIONS):
        return {'status':'unsupported_symbol','source_symbol':symbol}
    h=ET.Element('harmony')
    r=ET.SubElement(h,'root')
    ET.SubElement(r,'root-step').text=m[1]
    if m[2]:ET.SubElement(r,'root-alter').text='1' if m[2]=='#' else '-1'
    if m[3] in FORMS:
        ET.SubElement(h,'kind').text=FORMS[m[3]]
        extra=[]
    else:
        kind,extra=EXTENSIONS[m[3]]
        ET.SubElement(h,'kind').text=kind
        for degree,alter,op in extra:
            dg=ET.SubElement(h,'degree')
            ET.SubElement(dg,'degree-value').text=str(degree)
            ET.SubElement(dg,'degree-alter').text=str(alter)
            ET.SubElement(dg,'degree-type').text=op
    return dict(decode_harmony(ET.tostring(h,encoding='unicode')),source_symbol=symbol)

def jht_grid(entry):
    meter=entry['meter']
    n,d=meter['numerator'],meter['denominator']
    if type(n)!=int or type(d)!=int or d<=0 or n<=0 or n>12:
        raise ValueError('unsupported_meter')
    chords,measures,beats=(entry[k] for k in ('chords','measures','beats'))
    if not chords or len(chords)!=len(measures) or len(chords)!=len(beats):
        raise ValueError('unaligned_annotation')
    if any(type(x)!=int for x in measures+beats) or any(not 1<=b<=n for b in beats):
        raise ValueError('invalid_measure_or_beat')
    first,last=measures[0],measures[-1]
    if not 0<=last-first<=512 or set(measures)!=set(range(first,last+1)):
        raise ValueError('noncontiguous_measure_numbers')
    from math import gcd
    ticks_per_quarter=d//gcd(4,d)
    unit=ticks_per_quarter*4//d
    ticks=[((m-first)*n+b-1)*unit for m,b in zip(measures,beats)]
    if ticks[0]!=0 or any(x>=y for x,y in zip(ticks,ticks[1:])):
        raise ValueError('nonmonotonic_or_missing_initial_downbeat')
    bar=n*unit
    if not all(k*bar in ticks for k in range(last-first+1)):
        raise ValueError('missing_measure_downbeat')
    end=(last-first+1)*bar
    bars=[{'measure_index':m,'measure_label':str(m),'span_ticks':[(m-first)*bar,(m-first+1)*bar],
           'signature':[n,d],'implicit':False} for m in range(first,last+1)]
    symbols=[{'part':'annotated_grid','staff':None,'span_ticks':[a,b],
              'direction_index':i,'simultaneous_declaration_alternatives':1,
              'declaration':decode_jht_symbol(chord),'frame_comparisons':[]}
             for i,(a,b,chord) in enumerate(zip(ticks,ticks[1:]+[end],chords))]
    return {'measures':bars,'end_tick':end,'ticks_per_quarter':ticks_per_quarter},symbols


# Bounds of the local-file CLI route. The adapter itself keeps its own
# semantic limits (measure span, meter); these bound the document read.
MAX_GRID_DOCUMENT_BYTES=2_000_000
MAX_GRID_ENTRIES=256
MAX_GRID_CHORDS=10_000

def jazz_grid_entries(document):
    """List of grid entries of a local simplified-format document.

    Accepts one entry object or a non-empty list of entry objects.
    Only structural types are checked here (objects, integer meter and
    measure/beat lists, string chord symbols), so that ``jht_grid``
    never iterates a string as chords or compares mixed types; its
    semantic reasons remain per-entry rejections for the caller.
    """
    if isinstance(document,dict):
        entries=[document]
    elif isinstance(document,list):
        entries=document
    else:
        raise ValueError('jazz_grid_document_must_be_object_or_list_of_objects')
    if not entries:
        raise ValueError('jazz_grid_document_empty')
    if len(entries)>MAX_GRID_ENTRIES:
        raise ValueError('jazz_grid_document_too_many_entries')
    for i,entry in enumerate(entries):
        where=f'grid_entry_{i}'
        if not isinstance(entry,dict):
            raise ValueError(where+'_must_be_object')
        meter=entry.get('meter')
        if not isinstance(meter,dict) or type(meter.get('numerator'))!=int \
                or type(meter.get('denominator'))!=int:
            raise ValueError(where+'_missing_or_invalid_meter')
        chords=entry.get('chords')
        if not isinstance(chords,list) or not chords:
            raise ValueError(where+'_missing_chords')
        if len(chords)>MAX_GRID_CHORDS:
            raise ValueError(where+'_too_many_chords')
        for j,chord in enumerate(chords):
            if not isinstance(chord,str) or not chord.strip():
                raise ValueError(f'{where}_invalid_chord_symbol_at_{j}')
        for key in ('measures','beats'):
            values=entry.get(key)
            if not isinstance(values,list) or any(type(v)!=int for v in values):
                raise ValueError(f'{where}_missing_or_invalid_{key}')
        source=entry.get('source')
        if source is not None and not ((isinstance(source,str) and source.strip())
                                       or (isinstance(source,dict) and source)):
            raise ValueError(where+'_invalid_declared_source')
    return entries

def declared_grid_source(entries,label=None):
    """Declared source of a grid document: CLI label, else identical entry source."""
    if isinstance(label,str) and label.strip():
        return label.strip()
    if label is not None and not (isinstance(label,str) and not label.strip()):
        raise ValueError('invalid_declared_source_label')
    sources=[entry.get('source') for entry in entries]
    if sources and all(s==sources[0] for s in sources) \
            and ((isinstance(sources[0],str) and sources[0].strip())
                 or (isinstance(sources[0],dict) and sources[0])):
        return sources[0]
    raise ValueError('undeclared_grid_source: pass --source-label or set an '
                     'identical source on every grid entry')
