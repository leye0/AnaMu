"""Exact symbolic pitch coordinates and explicitly conditional tuning relations.

The semitone axis is a written coordinate, not a frequency measurement or a
claim that a tradition uses equal temperament. Rational values are serialized
as strings; integer MIDI keys are available only for exact representable values.
"""
from fractions import Fraction
from math import log2
from .pitch_coordinates import STEPS, NATURAL


def exact(value):
    if isinstance(value, bool) or not isinstance(value, (int, str, Fraction)):
        raise ValueError("Exact pitch values must be integers, decimals as strings or fractions")
    return Fraction(value)


def coordinate(semitones, diatonic=None):
    x=exact(semitones)
    if diatonic is not None and type(diatonic) is not int:
        raise ValueError("Diatonic coordinate must be integral or unknown")
    octave,step=divmod(diatonic,7) if diatonic is not None else (None,None)
    alter=x-(12*(octave+1)+NATURAL[step]) if step is not None else None
    return {"nominal_semitones":str(x),"key":int(x) if x.denominator==1 and 0<=x<=127 else None,
            "diatonic":diatonic,"step":STEPS[step] if step is not None else None,
            "octave":octave,"alter":str(alter) if alter is not None else None}


def written_coordinate(step, octave, alteration=0):
    i=STEPS.index(step)
    if type(octave) is not int:raise ValueError("Integral written octave required")
    return coordinate(12*(octave+1)+NATURAL[i]+exact(alteration),7*octave+i)


def transpose_coordinate(pitch, semitones, diatonic_steps=None):
    d=pitch["diatonic"]
    return coordinate(exact(pitch["nominal_semitones"])+exact(semitones),
                      d+diatonic_steps if d is not None and diatonic_steps is not None else None)


def interval_relation(a,b):
    x=exact(b["nominal_semitones"])-exact(a["nominal_semitones"])
    da,db=a["diatonic"],b["diatonic"]
    return {"semitones":str(x),"cents":str(100*x),"diatonic_steps":db-da if da is not None and db is not None else None,
            "pitch_class_distance_semitones":str(x%12),"same_nominal_pitch":x==0,
            "same_spelling":da==db and x==0 if da is not None and db is not None else None}


def apply_interval(pitch,relation):
    return transpose_coordinate(pitch,relation["semitones"],relation["diatonic_steps"])


def _scalar(x):
    x=exact(x)
    return int(x) if x.denominator==1 else str(x)


def transposition_relation(chromatic,diatonic=None,octave=0):
    x=exact(chromatic)
    if type(octave) is not int or diatonic is not None and type(diatonic) is not int:
        raise ValueError("Integral diatonic and octave displacements required")
    return {"chromatic":_scalar(x+12*octave),"diatonic":None if diatonic is None else diatonic+7*octave,
            "declared_chromatic":_scalar(x),"declared_diatonic":diatonic,"declared_octave_change":octave,
            "origin":"declared","declaration_id":None}


def recover_coordinate(concert,relation):
    d=relation["diatonic"]
    return transpose_coordinate(concert,-exact(relation["chromatic"]),None if d is None else -d)


def edo_coordinate(degree,divisions,reference_semitones=69):
    if type(divisions) is not int or not 1<=divisions<=1200 or type(degree) is not int:
        raise ValueError("Integral degree and 1..1200 octave divisions required")
    return coordinate(exact(reference_semitones)+Fraction(12*degree,divisions))


def project_edo(pitch,divisions,reference_semitones=69):
    if type(divisions) is not int or not 1<=divisions<=1200:
        raise ValueError("Invalid equal division of octave")
    x=exact(pitch["nominal_semitones"]);ref=exact(reference_semitones)
    d=(x-ref)*divisions/12
    lo=d.numerator//d.denominator
    rows=[]
    for i in (lo,lo+1):
        target=edo_coordinate(i,divisions,ref)
        error=100*(x-exact(target["nominal_semitones"]))
        rows.append({"degree":i,"target":target,"residual_cents":str(error)})
    m=min(abs(exact(r["residual_cents"])) for r in rows)
    return {"divisions":divisions,"reference_semitones":str(ref),"exact_member":m==0,
            "nearest":[r for r in rows if abs(exact(r["residual_cents"]))==m]}


def ratio_interval(first,second):
    a,b=exact(first),exact(second)
    if a<=0 or b<=0:raise ValueError("Positive frequency ratios required")
    r=b/a
    return {"ratio":str(r),"cents_approx":1200*log2(float(r))}


def ratio_coordinate(ratio,reference_hz):
    from .spectral_pitch import positive
    r=exact(ratio)
    if r<=0:raise ValueError("Positive reference ratio required")
    hz=positive(reference_hz)
    return {"ratio":str(r),"reference_hz":hz,"frequency_hz_approx":hz*float(r),
            "cents_from_reference_approx":1200*log2(float(r))}


def transpose_ratio(pitch,ratio):
    return ratio_coordinate(exact(pitch["ratio"])*exact(ratio),pitch["reference_hz"])


def harmonic_tuning_evidence(rows,reference_hz,divisions,fundamental_hz=None,reference_semitones=69):
    """Project measured spectral peaks; do not identify partials as played notes."""
    from .spectral_pitch import grid_projection,cents,positive
    result=[]
    for r in rows:
        grids=[]
        for n in divisions:
            g=grid_projection(r["frequency_hz"],reference_hz,n)
            nearest=[dict(p,nominal_coordinate=edo_coordinate(p["degree_from_reference"],n,reference_semitones),
                          target_offset_cents=str(Fraction(1200*p["degree_from_reference"],n))) for p in g["nearest"]]
            grids.append(dict(g,nearest=nearest))
        item={"partial_id":r["id"],"observed_frequency_hz":r["frequency_hz"],"grids":grids}
        rank=r.get("rank")
        if fundamental_hz is not None and type(rank) is int and rank>0:
            target=positive(fundamental_hz)*rank
            item["harmonic_target"]={"rank":rank,"ratio":str(Fraction(rank)),
                "frequency_hz":target,"coordinate":ratio_coordinate(rank,fundamental_hz),"interval_from_fundamental":ratio_interval(1,rank),
                "observed_residual_cents":cents(r["frequency_hz"],target)}
        result.append(item)
    summary=[{"partial_id":r["partial_id"],"observed_frequency_hz":r["observed_frequency_hz"],
              "ideal_ratio":r.get("harmonic_target",{}).get("ratio"),"harmonic_residual_cents":r.get("harmonic_target",{}).get("observed_residual_cents"),
              "grids":[{"divisions":g["divisions"],"nearest":[{"target":p["nominal_coordinate"]["nominal_semitones"],"residual_cents":p["residual_cents"]} for p in g["nearest"]]} for g in r["grids"]]} for r in result]
    return {"partials":result,"summary":summary,"reference_hz":reference_hz,"reference_nominal_semitones":str(exact(reference_semitones)),
            "contract":"Measured or supplied frequencies remain approximate observations; EDO coordinates and ideal harmonic ratios are explicit candidate representations, not evidence of a performed tuning system."}
