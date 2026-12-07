"""Read literal Jazz Harmony Treebank chord/measure/beat annotations.

No audio, notes, or trees are inferred. The JHT simplified chord grammar
is normalized via the existing MusicXML declaration decoder, without
fabricating a score. Only unambiguous quarter-denominator metric grids
are admitted. Source annotation indices remain stable.
"""
import re
import xml.etree.ElementTree as ET
from .harmony_symbols import decode_harmony

FORMS={'':'major','6':'major-sixth','7':'dominant','^7':'major-seventh',
       'm':'minor','m6':'minor-sixth','m7':'minor-seventh','m^7':'major-minor',
       '+':'augmented','+7':'augmented-seventh','o':'diminished',
       'o7':'diminished-seventh','%':'half-diminished','%7':'half-diminished',
       'sus':'suspended-fourth'}

def decode_jht_symbol(symbol):
    m=re.fullmatch(r'([A-G])([#b]?)(.*)',symbol)
    if not m or m[3] not in FORMS:
        return {'status':'unsupported_symbol','source_symbol':symbol}
    h=ET.Element('harmony')
    r=ET.SubElement(h,'root')
    ET.SubElement(r,'root-step').text=m[1]
    if m[2]:ET.SubElement(r,'root-alter').text='1' if m[2]=='#' else '-1'
    ET.SubElement(h,'kind').text=FORMS[m[3]]
    return dict(decode_harmony(ET.tostring(h,encoding='unicode')),source_symbol=symbol)

def jht_grid(entry):
    meter=entry['meter']
    n,d=meter['numerator'],meter['denominator']
    if type(n)!=int or type(d)!=int or d!=4 or n<=0 or n>12:
        raise ValueError('unsupported_meter')
    chords,measures,beats=(entry[k] for k in ('chords','measures','beats'))
    if not chords or len(chords)!=len(measures) or len(chords)!=len(beats):
        raise ValueError('unaligned_annotation')
    if any(type(x)!=int for x in measures+beats) or any(not 1<=b<=n for b in beats):
        raise ValueError('invalid_measure_or_beat')
    first,last=measures[0],measures[-1]
    if not 0<=last-first<=512 or set(measures)!=set(range(first,last+1)):
        raise ValueError('noncontiguous_measure_numbers')
    ticks=[(m-first)*n+b-1 for m,b in zip(measures,beats)]
    if ticks[0]!=0 or any(x>=y for x,y in zip(ticks,ticks[1:])):
        raise ValueError('nonmonotonic_or_missing_initial_downbeat')
    if not all(k*n in ticks for k in range(last-first+1)):
        raise ValueError('missing_measure_downbeat')
    end=(last-first+1)*n
    bars=[{'measure_index':m,'measure_label':str(m),'span_ticks':[(m-first)*n,(m-first+1)*n],
           'signature':[n,d],'implicit':False} for m in range(first,last+1)]
    symbols=[{'part':'annotated_grid','staff':None,'span_ticks':[a,b],
              'direction_index':i,'simultaneous_declaration_alternatives':1,
              'declaration':decode_jht_symbol(chord),'frame_comparisons':[]}
             for i,(a,b,chord) in enumerate(zip(ticks,ticks[1:]+[end],chords))]
    return {'measures':bars,'end_tick':end,'ticks_per_quarter':1},symbols
