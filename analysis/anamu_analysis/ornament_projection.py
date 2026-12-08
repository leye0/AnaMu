"""Bounded literal re-encoding of existing ornament-bearing LilyPond excerpts."""
from fractions import Fraction
from pathlib import Path
from collections import Counter
import hashlib,re
import xml.etree.ElementTree as ET
from .lilypond_pitch_prefix import literal_pitch
from .notation_relations import analyze_score_notation
from .score_navigation import read_xml_navigation
from .midi_io import read_midi


def elem(parent,tag,value=None,**attrs):
    e=ET.SubElement(parent,tag,{k:str(v) for k,v in attrs.items()})
    if value is not None:e.text=str(value)
    return e


TOKEN=re.compile(r"([a-h](?:is|es|s)?[',]*|r)([0-9]+)?(\.*)")
TYPES={1:"whole",2:"half",4:"quarter",8:"eighth",16:"16th",32:"32nd",64:"64th"}


def selected_measures(path,first,last,relative,initial,german):
    raw=Path(path).read_bytes();lines=raw.decode("utf-8").splitlines()
    if german and r'\include "deutsch.ly"' not in "\n".join(lines):raise ValueError("German pitch declaration missing")
    prev=literal_pitch(relative) if relative else None
    dur=int(initial);dots=0;out=[]
    for lineno in range(first,last+1):
        s=lines[lineno-1].split("%",1)[0].strip()
        if not s.endswith("|"):raise ValueError("Expected single bar per source line")
        s=s[:-1];i=0;events=[];pending_grace=False
        while i<len(s):
            if s[i].isspace() or s[i] in "()[]":i+=1;continue
            if s.startswith(r"\appoggiatura",i):
                pending_grace=True;i+=len(r"\appoggiatura");continue
            if s.startswith(r"\trill",i) or s.startswith(r"\prall",i):
                mark=r"\trill" if s.startswith(r"\trill",i) else r"\prall"
                if not events or events[-1]["pitch"] is None:raise ValueError("Ornament lacks note")
                events[-1]["mark"]="trill-mark" if mark==r"\trill" else "inverted-mordent"
                i+=len(mark);continue
            m=TOKEN.match(s,i)
            if not m:raise ValueError(f"Unsupported token {path}:{lineno}: {s[i:i+30]}")
            i=m.end();token,num,ds=m.groups()
            if num:dur=int(num);dots=len(ds)
            elif ds:raise ValueError("Unsupported inherited dotted override")
            if dur not in TYPES:raise ValueError("Unsupported note type")
            length=Fraction(4,dur)*sum((Fraction(1,2**j) for j in range(dots+1)),Fraction(0))
            if token=="r":pitch=None
            else:
                translated=token
                if german:
                    if token.startswith("h"):translated="b"+token[1:]
                    elif token.startswith("b"):translated="bes"+token[1:]
                pitch=literal_pitch(translated,prev if relative else None)
                if relative:prev=pitch
            events.append({"source_line":lineno,"source_token":m.group(),"pitch":pitch,
                "duration":length,"type":TYPES[dur],"dots":dots,"grace":pending_grace})
            pending_grace=False
        if pending_grace or sum(e["duration"] for e in events if not e["grace"])!=4:
            raise ValueError(f"Source bar does not conserve 4/4: {lineno}")
        out.append(events)
    return raw,out


def audit_written_ornaments(source,first,last,relative,initial,german,out,midi=None,track=None):
    raw,measures=selected_measures(source,first,last,relative,initial,german)
    root=ET.Element("score-partwise",version="4.0")
    pl=elem(root,"part-list");p=elem(pl,"score-part",id="P1");elem(p,"part-name","Selected source voice")
    part=elem(root,"part",id="P1");expected=[]
    ppq=64
    for i,events in enumerate(measures,1):
        measure=elem(part,"measure",number=i)
        if i==1:
            at=elem(measure,"attributes");elem(at,"divisions",ppq);time=elem(at,"time");elem(time,"beats",4);elem(time,"beat-type",4)
        date=Fraction(4*(i-1))
        for j,event in enumerate(events,1):
            note=elem(measure,"note")
            if event["grace"]:elem(note,"grace",slash="no")
            p=event["pitch"]
            if p is None:elem(note,"rest")
            else:
                pitch=elem(note,"pitch");elem(pitch,"step",p["step"])
                if p["alter"]:elem(pitch,"alter",p["alter"])
                elem(pitch,"octave",p["octave"])
            if not event["grace"]:elem(note,"duration",int(event["duration"]*ppq))
            elem(note,"voice",1);elem(note,"type",event["type"])
            for _ in range(event["dots"]):elem(note,"dot")
            if event.get("mark"):elem(elem(elem(note,"notations"),"ornaments"),event["mark"])
            expected.append(dict(event,id=f"P1:measure:{i}:note:{j}",date=str(date),duration=str(event["duration"])))
            if not event["grace"]:date+=event["duration"]
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    path=out/"ornament-projection.musicxml";ET.ElementTree(root).write(path,encoding="utf-8",xml_declaration=True)
    report=analyze_score_notation(path);score=report["score"];nav=read_xml_navigation(path)
    byid={n["id"]:n for n in score["notes"]+score["grace_notes"]}
    def equivalent(e):
        n=byid[e["id"]]
        return str(Fraction(n["onset_tick"],score["ticks_per_quarter"]))==e["date"] and (
            n["written_pitch"]==e["pitch"] if e["pitch"] is not None else n["kind"]=="rest") and (
            n["release_tick"] is None and n["written_duration_ticks"] is None if e["grace"] else
            Fraction(n["written_duration_ticks"],score["ticks_per_quarter"])==Fraction(e["duration"])) and (
            [m["kind"] for m in n["ornaments"]]==([e["mark"]] if e.get("mark") else []))
    summary={"source_events":len(expected),"preserved_events":sum(equivalent(e) for e in expected),
             "ordinary_pitched_notes":sum(n["kind"]=="pitched" for n in score["notes"]),
             "written_ornaments":report["written_ornaments"]["summary"],"grace_occurrences":len(nav["grace_occurrences"]),
             "written_duration_quarters":str(Fraction(score["end_tick"],score["ticks_per_quarter"])),
             "realized_grace_times_invented":sum(n["performance_onset_tick"] is not None for n in score["grace_notes"])}
    result={"summary":summary,"source_sha256":hashlib.sha256(raw).hexdigest(),"source_events":expected,
            "notation":report["written_ornaments"],"grace_notes":score["grace_notes"],
            "navigation_grace_occurrences":nav["grace_occurrences"],"projection_sha256":score["sha256"],
            "contract":"Literal selected source notes and symbols; temporary representation, not an independent MusicXML edition or new music."}
    if midi is not None:
        m=read_midi(midi,"gm1");ppq=m["ticks_per_quarter"];end=Fraction(score["end_tick"],score["ticks_per_quarter"])
        candidates=[n for n in m["notes"] if n["track"]==track and Fraction(n["onset_tick"],ppq)<end]
        if not candidates:raise ValueError("No MIDI notes on selected track in prefix")
        ordinary=Counter((Fraction(e["date"]),e["pitch"]["key"]) for e in expected if e["pitch"] is not None and not e["grace"])
        actual=Counter((Fraction(n["onset_tick"],ppq),n["midi_key"]) for n in candidates)
        # This compares the complete written principal attack set with the actual
        # performance, not a forced correspondence for grace attacks.
        result["midi_evidence"]={"track":track,"sha256":m["sha256"],"ordinary_written_attacks":sum(ordinary.values()),
            "midi_attacks":sum(actual.values()),"exact_principal_coordinates":sum((ordinary&actual).values()),
            "unmatched_written":[[str(t),k,v] for (t,k),v in sorted((ordinary-actual).items())],
            "additional_midi":[[str(t),k,v] for (t,k),v in sorted((actual-ordinary).items())],
            "contract":"Exact key and quarter dates only. Additional attacks and displaced principal attacks are observations, not unique grace assignments."}
    return result
