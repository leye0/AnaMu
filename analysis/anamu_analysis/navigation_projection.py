"""Compress literally repeated measures of an existing score; no new notes."""
from collections import Counter
from pathlib import Path
from fractions import Fraction
import hashlib
import xml.etree.ElementTree as ET
from .musicxml_io import read_musicxml
from .score_navigation import read_xml_navigation,midi_navigation_evidence


def element(parent,tag,**attrs):
    return ET.SubElement(parent,tag,{k:str(v) for k,v in attrs.items()})


def left(measure):
    bar=ET.Element("barline",location="left")
    measure.insert(0,bar)
    return bar


def right(measure):
    return element(measure,"barline",location="right")


def sound(measure,at_start,**attrs):
    direction=ET.Element("direction")
    element(element(direction,"direction-type"),"words").text=" ".join(attrs)
    element(direction,"sound",**attrs)
    if at_start:
        i=next((i for i,n in enumerate(measure) if n.tag not in ("attributes","print","barline")),len(measure))
        measure.insert(i,direction)
    else:measure.append(direction)


def audit_repeat_projection(source,midi,start,length,mode,out):
    original=read_musicxml(source)
    raw=Path(source).read_bytes();root=ET.fromstring(raw)
    i=start-1;gap=0 if mode=="repeat" else 1;j=i+length+gap
    if i<=0 or length<1 or mode not in ("repeat","endings","ds-coda"):raise ValueError("Invalid projection selection")
    for part in root.findall("part"):
        ms=part.findall("measure")
        if j+length+gap>len(ms):raise ValueError("Projection beyond source")
        # Compare complete measure contents, not just notes; reject ties and
        # attribute changes anywhere in the compressed region.
        def body(m):
            if m.findall("attributes") or m.findall(".//tie") or m.findall(".//tied") or m.findall("barline"):
                raise ValueError("Selected measures contain nonlocal or navigation state")
            return [ET.tostring(n,encoding="unicode").strip() for n in m]
        for k in range(length):
            if body(ms[i+k])!=body(ms[j+k]):raise ValueError("Repeated measures not literally equal")
        for m in ms[j:j+length]:part.remove(m)
        if mode=="repeat":
            element(left(ms[i]),"repeat",direction="forward")
            element(right(ms[i+length-1]),"repeat",direction="backward",times="2")
        elif mode=="endings":
            element(left(ms[i]),"repeat",direction="forward")
            element(left(ms[i+length]),"ending",number="1",type="start")
            bar=right(ms[i+length])
            element(bar,"ending",number="1",type="stop");element(bar,"repeat",direction="backward",times="2")
            element(left(ms[j+length]),"ending",number="2",type="start")
            element(right(ms[j+length]),"ending",number="2",type="discontinue")
        else:
            sound(ms[i],True,segno="S")
            sound(ms[i+length-1],False,tocoda="C")
            sound(ms[i+length],False,dalsegno="S")
            sound(ms[j+length],True,coda="C")
    out=Path(out);out.mkdir(parents=True,exist_ok=True);path=out/"navigation-projection.musicxml"
    ET.ElementTree(root).write(path,encoding="utf-8",xml_declaration=True)
    result=midi_navigation_evidence(read_xml_navigation(path),midi)
    ppq=original["ticks_per_quarter"]
    def source_notes():
        return Counter((str(Fraction(n["onset_tick"],ppq)),str(Fraction(n["release_tick"],ppq)),n["kind"],
          n["concert_pitch"]["key"] if n["kind"]=="pitched" else n["nominal_midi_key"])
          for n in original["notes"] if n["kind"]!="rest" and n["attack"])
    expected=source_notes()
    actual=Counter((n["quarter_onset"],n["quarter_release"],n["kind"],n["key"]) for n in result["source_note_occurrences"] if n["attack"])
    result["projection_summary"]={"mode":mode,"original_sha256":hashlib.sha256(raw).hexdigest(),
        "original_attacks":sum(expected.values()),"unfolded_attacks":sum(actual.values()),
        "preserved_attack_and_written_release":sum((expected&actual).values()),
        "exact_original_multiset":expected==actual,"compressed_source_measures":length,
        "selected_start_measure":start}
    return result
