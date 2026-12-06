"""Written navigation and occurrence coordinates, separate from performed sound.

The bounded contract covers nested simple repeats and one D.C. al Fine.
No implicit D.S., coda, volta ending or repeat interaction with D.C.
"""
from collections import Counter, defaultdict
from fractions import Fraction
from pathlib import Path
import hashlib
import re
import xml.etree.ElementTree as ET


def navigation_path(boundaries, repeats=(), *, da_capo=None, fine=None):
    points=sorted(set(map(Fraction,boundaries)))
    if len(points)<2 or points[0]!=0:
        raise ValueError("Written boundaries must start at zero")
    end=points[-1]
    blocks=sorted([(Fraction(a),Fraction(b),int(n)) for a,b,n in repeats],key=lambda z:(z[0],-z[1]))
    if len({(a,b) for a,b,_ in blocks})!=len(blocks):
        raise ValueError("Duplicate repeat region")
    for a,b,n in blocks:
        if a not in points or b not in points or not a<b or not 2<=n<=8:
            raise ValueError("Invalid repeat region or pass count")
    for i,(a,b,_) in enumerate(blocks):
        for u,v,_ in blocks[i+1:]:
            if a<u<b<v:
                raise ValueError("Crossing repeat regions")
    if da_capo is not None or fine is not None:
        if blocks or da_capo is None or fine is None:
            raise ValueError("Only isolated D.C. al Fine with both markers supported")
        da_capo,fine=Fraction(da_capo),Fraction(fine)
        if da_capo!=end or fine not in points or not 0<fine<end:
            raise ValueError("D.C. must end the written score; Fine inside")
    next_point=dict(zip(points,points[1:]))
    children=defaultdict(list)
    parents=[]
    for block in blocks:
        a,b,n=block
        while parents and a>=parents[-1][1]:
            parents.pop()
        parent=parents[-1] if parents else None
        if parent and b>parent[1]:
            raise ValueError("Crossing repeats")
        children[parent].append(block)
        parents.append(block)
    occurrences=[]
    visits=Counter()
    playback=Fraction(0)
    def emit(a,b,passes):
        nonlocal playback
        if len(occurrences)>=20000:
            raise ValueError("Occurrence budget exceeded")
        visits[a,b]+=1
        occurrences.append({"id":f"occurrence:{len(occurrences)+1}",
            "source_span":[str(a),str(b)],"source_visit":visits[a,b],
            "playback_span":[str(playback),str(playback+b-a)],
            "repeat_context":passes})
        playback+=b-a
    def walk(a,b,parent,passes):
        local={q[0]:q for q in children[parent]}
        pos=a
        while pos<b:
            if pos in local:
                block=local[pos];lo,hi,count=block
                for k in range(1,count+1):
                    walk(lo,hi,block,passes+[{"repeat_span":[str(lo),str(hi)],"pass":k,"total":count}])
                pos=hi
            else:
                stop=next_point[pos]
                emit(pos,stop,passes);pos=stop
    if da_capo is None:
        walk(Fraction(0),end,None,[])
    else:
        walk(Fraction(0),end,None,[{"da_capo_pass":1}])
        walk(Fraction(0),fine,None,[{"da_capo_pass":2}])
    return {"written_duration_quarters":str(end),"playback_duration_quarters":str(playback),
        "repeat_regions":[{"source_span":[str(a),str(b)],"passes":n} for a,b,n in blocks],
        "da_capo":str(da_capo) if da_capo is not None else None,
        "fine":str(fine) if fine is not None else None,
        "occurrences":occurrences,
        "contract":"Declared navigation only; occurrence identities not musical motif identities. No ornaments, tempo realization, alternate endings, D.S. or coda."}


def _duration(token):
    m=re.fullmatch(r"s([0-9]+)(\.*)(?:\*([0-9]+))?",token)
    if not m:raise ValueError("Unsupported literal global skip: "+token)
    d,dots,count=m.groups()
    return Fraction(4,int(d))*sum((Fraction(1,2**j) for j in range(len(dots)+1)),Fraction(0))*int(count or 1)


def read_lily_global(path):
    """Read explicit timing skeletons in the selected Handel edition as data.

    Whitelisted literal layout/metadata lines only; never run LilyPond/Scheme.
    The scoreFine / scoreDaCapo command meanings are edition-specific.
    """
    raw=Path(path).read_bytes()
    text=raw.decode("utf-8")
    if "%{" in text:raise ValueError("Block comments unsupported")
    date=Fraction(0);points={date};repeats=[];fine=dc=None;meter=None;markers=[]
    for lineno,line in enumerate(text.splitlines(),1):
        line=line.split("%",1)[0].strip()
        if not line:continue
        m=re.fullmatch(r"\\time\s+(\d+)/(\d+)",line)
        if m:
            if meter is not None:raise ValueError("Changing meter outside skeleton contract")
            meter=[int(m[1]),int(m[2])];continue
        if (re.fullmatch(r"\\tag #'\S+ \\(?:key [a-g](?:is|es)? \\(?:major|minor)|clef (?:treble|bass|alto))",line)
            or re.fullmatch(r'\\key [a-g](?:is|es)? \\(?:major|minor)',line)
            or re.fullmatch(r'\\scoreTempo \\markup \{ [^{}]* \}',line)
            or re.fullmatch(r'\\override Staff\.TimeSignature\s+#\'style = #\'C',line)
            or re.fullmatch(r'\\partial \d+\.*',line)
            or re.fullmatch(r'\\bar "\|\."',line)):
            continue
        line=re.sub(r"\\tag #'with-breaks \\break$","",line).strip()
        if line in (r"\scoreFine",r"\scoreDaCapo"):
            if line==r"\scoreFine":
                if fine is not None:raise ValueError("Duplicate Fine")
                fine=date
            else:
                if dc is not None:raise ValueError("Duplicate D.C.")
                dc=date
            markers.append({"line":lineno,"command":line,"quarter_date":str(date)})
            continue
        m=re.fullmatch(r"\\repeat volta (\d+) \{ ([^{}]+) \}",line)
        start=date
        tokens=(m[2] if m else line).split()
        for token in tokens:
            date+=_duration(token);points.add(date)
        if m:
            repeats.append((start,date,int(m[1])))
            markers.append({"line":lineno,"command":"repeat volta","source_span":[str(start),str(date)],"passes":int(m[1])})
    if meter is None:raise ValueError("Missing literal meter")
    result=navigation_path(points,repeats,da_capo=dc,fine=fine)
    result.update(source_sha256=hashlib.sha256(raw).hexdigest(),source_format="selected LilyPond global timing skeleton",
        meter=meter,markers=markers)
    return result


def read_xml_navigation(path):
    """Extract barline declarations and use the production reader for written dates."""
    from .musicxml_io import read_musicxml
    raw=Path(path).read_bytes()
    if b'<!ENTITY' in raw.upper():raise ValueError("XML entities unsupported")
    root=ET.fromstring(raw)
    if root.tag!="score-partwise":raise ValueError("Expected score-partwise")
    if root.findall(".//ending"):raise ValueError("Alternate endings not implemented")
    if any(set(s.attrib)&{"dacapo","dalsegno","tocoda","fine","segno","coda"} for s in root.findall(".//sound")):
        raise ValueError("MusicXML sound navigation not implemented in barline adapter")
    score=read_musicxml(path,allow_navigation=True)
    ppq=score["ticks_per_quarter"]
    spans=[tuple(Fraction(t,ppq) for t in m["span_ticks"]) for m in score["measures"]]
    declarations={}
    for part in root.findall("part"):
        rows={}
        for i,measure in enumerate(part.findall("measure")):
            for bar in measure.findall("barline"):
                repeat=bar.find("repeat")
                if repeat is None:continue
                direction=repeat.get("direction")
                location=bar.get("location","right")
                if location not in ("left","right") or direction not in ("forward","backward"):
                    raise ValueError("Unsupported repeat location or direction")
                if direction=="forward" and location!="left" or direction=="backward" and location!="right":
                    raise ValueError("Only left forward/right backward repeats supported")
                date=spans[i][0 if location=="left" else 1]
                key=(date,direction);times=int(repeat.get("times","2"))
                if key in rows and rows[key]!=times:raise ValueError("Conflicting repeat declarations")
                rows[key]=times
        declarations[part.attrib["id"]]=rows
    # A declaration may be printed on only one staff/part. Never invent a
    # repeat count to reconcile actual conflicting declared values.
    combined={}
    for rows in declarations.values():
        for key,n in rows.items():
            if key in combined and combined[key]!=n:raise ValueError("Conflicting part repeat counts")
            combined[key]=n
    stack=[];blocks=[]
    for (date,direction),times in sorted(combined.items(),key=lambda x:(x[0][0],x[0][1]!="backward")):
        if direction=="forward":stack.append(date)
        else:
            start=stack.pop() if stack else Fraction(0)
            blocks.append((start,date,times))
    if stack:raise ValueError("Unclosed forward repeat")
    points={t for span in spans for t in span}
    result=navigation_path(points,blocks)
    by_span={tuple(map(str,span)):m["measure_index"] for span,m in zip(spans,score["measures"])}
    note_rows=defaultdict(list)
    for n in score["notes"]:note_rows[n["measure_index"]].append(n)
    events=[]
    for occurrence in result["occurrences"]:
        mi=by_span[tuple(occurrence["source_span"])]
        occurrence["measure_index"]=mi
        source=Fraction(occurrence["source_span"][0]);target=Fraction(occurrence["playback_span"][0])
        for note in note_rows[mi]:
            if note["kind"]=="rest":continue
            # Reject ties at a navigation jump rather than invent attack status.
            events.append({"occurrence_id":occurrence["id"]+":"+note["id"],"source_note_id":note["id"],
                "measure_index":mi,"kind":note["kind"],"attack":note["attack"],
                "quarter_onset":str(target+Fraction(note["onset_tick"],ppq)-source),
                "quarter_release":str(target+Fraction(note["release_tick"],ppq)-source),
                "key":note["concert_pitch"]["key"] if note["kind"]=="pitched" else note["nominal_midi_key"]})
    for a,b in zip(result["occurrences"],result["occurrences"][1:]):
        if a["source_span"][1]!=b["source_span"][0]:
            if any("start" in n["tie_types"] and Fraction(n["release_tick"],ppq)==Fraction(a["source_span"][1]) for n in note_rows[a["measure_index"]]) or any("stop" in n["tie_types"] and Fraction(n["onset_tick"],ppq)==Fraction(b["source_span"][0]) for n in note_rows[b["measure_index"]]):
                raise ValueError("Tie at navigation jump needs explicit occurrence semantics")
    result.update(source_sha256=score["sha256"],source_format="MusicXML barline declarations",
        source_note_occurrences=events,source_note_count=sum(n["kind"]!="rest" for n in score["notes"]))
    return result


def linear_midi_occurrences(result,midi):
    """Conditional view of a compatible linear export on the declared path.

    Never write a MIDI, alter a source note, or invent releases across jumps.
    Durations are only mapped while the source path stays contiguous.
    """
    ppq=midi["ticks_per_quarter"]
    occurrences=result["occurrences"]
    rows=[]
    counts=Counter()
    notes=sorted(midi["notes"],key=lambda n:(n["onset_tick"],n["id"]))
    for i,occ in enumerate(occurrences):
        lo,hi=map(Fraction,occ["source_span"])
        start,stop=map(Fraction,occ["playback_span"])
        # Find the first boundary at which playback stops following source time.
        continuous_end=hi
        for later in occurrences[i+1:]:
            a,b=map(Fraction,later["source_span"])
            if a!=continuous_end:break
            continuous_end=b
        for n in notes:
            t=Fraction(n["onset_tick"],ppq)
            if not lo<=t<hi:continue
            counts[n["id"]]+=1
            raw_release=n["release_tick"]
            release=Fraction(raw_release,ppq) if raw_release is not None else None
            mapped_release=start+release-lo if release is not None and release<=continuous_end else None
            rows.append({"id":occ["id"]+":"+n["id"],"source_note_id":n["id"],
                "occurrence_id":occ["id"],"source_quarter_onset":str(t),
                "playback_quarter_onset":str(start+t-lo),"track":n["track"],
                "channel":n["channel"],"key":n["midi_key"],
                "source_release":str(release) if release is not None else None,
                "playback_release":str(mapped_release) if mapped_release is not None else None,
                "release_status":"mapped_contiguous" if mapped_release is not None else
                    "source_release_unknown" if release is None else "crosses_navigation_jump"})
    return {"status":"conditional_linear_export_projection","notes":rows,
        "summary":{"source_attacks":len(notes),"covered_source_attacks":len(counts),
            "occurrence_attacks":len(rows),"revisited_source_attacks":sum(n>1 for n in counts.values()),
            "additional_attacks":sum(n-1 for n in counts.values()),
            "unresolved_release_count":sum(r["playback_release"] is None for r in rows),
            "release_crosses_jump_count":sum(r["release_status"]=="crosses_navigation_jump" for r in rows)},
        "contract":"Duration-compatible linear export, projected on declared written path; not proof that export matches written notes or that a performed repeat occurred."}


def midi_navigation_evidence(result,midi_path):
    from .midi_io import read_midi
    midi=read_midi(midi_path,"gm1");ppq=midi["ticks_per_quarter"]
    end=Fraction(midi["end_tick"],ppq)
    written=Fraction(result["written_duration_quarters"])
    unfolded=Fraction(result["playback_duration_quarters"])
    groups=defaultdict(list)
    for o in result["occurrences"]:groups[tuple(o["source_span"])].append(o)
    def attacks(span):
        a,b=map(Fraction,span)
        return Counter((n["track"],n["channel"],n["midi_key"],Fraction(n["onset_tick"],ppq)-a)
            for n in midi["notes"] if a<=Fraction(n["onset_tick"],ppq)<b)
    repeated=[]
    # Compare only when the duration is compatible with the declared unfolded path.
    if end==unfolded:
        for source,occurrences in groups.items():
            if len(occurrences)<2:continue
            base=attacks(occurrences[0]["playback_span"])
            for other in occurrences[1:]:
                current=attacks(other["playback_span"])
                repeated.append({"source_span":list(source),"first":occurrences[0]["id"],"later":other["id"],
                    "first_attacks":sum(base.values()),"later_attacks":sum(current.values()),
                    "exact_multiset_matches":sum((base&current).values()),"equal":base==current})
    else:
        repeated=[]
    result["midi_evidence"]={"sha256":midi["sha256"],"end_quarters":str(end),
        "written_duration_equal":end==written,"unfolded_duration_equal":end==unfolded,
        "repeated_cells":repeated,
        "summary":{"compared_repeated_cells":len(repeated),"equal_repeated_cells":sum(x["equal"] for x in repeated),
                   "matched_attacks":sum(x["exact_multiset_matches"] for x in repeated)},
        "contract":"Exact duration compatibility and track/channel/key/relative-date multisets; equal total length alone is not proof of path."}
    if end==written and end!=unfolded:
        result["midi_linear_projection"]=linear_midi_occurrences(result,midi)
    if "source_note_occurrences" in result:
        expected=Counter((Fraction(n["quarter_onset"]),n["key"],n["kind"]) for n in result["source_note_occurrences"] if n["attack"] and n["key"] is not None)
        actual=Counter((Fraction(n["onset_tick"],ppq),n["midi_key"],"unpitched" if n["channel"]==9 else "pitched") for n in midi["notes"])
        result["midi_evidence"]["score_attack_comparison"]={"expected":sum(expected.values()),"actual":sum(actual.values()),"matched":sum((expected&actual).values())}
    return result
