"""MusicXML representation audit on pre-existing, selected Mozart note prefixes.

This writes a temporary representation, not a new composition or corpus item.
The original MIDI tracks are the independent registered-pitch witness.
"""
from collections import Counter
from fractions import Fraction
from math import lcm
from pathlib import Path
import json
import xml.etree.ElementTree as ET
from .lilypond_pitch_prefix import analyze_transposition_prefix
from .musicxml_io import read_musicxml
from .notation_relations import analyze_score_notation
from .midi_io import read_midi
from .instrument_transposition import transposition, transposition_report


def elem(parent,tag,value=None,**attrs):
    node=ET.SubElement(parent,tag,{k:str(v) for k,v in attrs.items()})
    if value is not None:node.text=str(value)
    return node


def write_relation(attributes,relation,staff=None,tag="transpose"):
    node=elem(attributes,tag,**({"number":staff} if staff is not None else {}))
    d,c=relation["diatonic"],relation["chromatic"]
    # Use the independent octave field for whole-octave relations.
    octave=c//12 if c%12==0 and d is not None and d==7*(c//12) else 0
    if d is not None:elem(node,"diatonic",d-7*octave)
    elem(node,"chromatic",c-12*octave)
    if octave:elem(node,"octave-change",octave)
    return node


def audit_projection(spec_path,repo,out):
    spec=json.loads(Path(spec_path).read_text())
    mode=spec["mode"]
    if mode not in ("scoped","chromatic_only","concert","octave"):
        raise ValueError("Unknown projection mode")
    midi=Path(repo)/spec["midi"]
    cuts=list(map(Fraction,spec["quarter_boundaries"]))
    if len(cuts)<2 or cuts[0]!=0 or any(a>=b for a,b in zip(cuts,cuts[1:])):
        raise ValueError("Invalid projection bounds")
    reports=[]
    for selection in spec["selections"]:
        report=analyze_transposition_prefix(Path(repo)/selection["declaration"],Path(repo)/selection["source"],
                  [(v,int(n)) for v,n in selection["voices"]],midi,selection["track"])
        if Fraction(report["quarter_span"][1])!=cuts[-1]:
            raise ValueError("Selected source prefixes must share projection extent")
        reports.append(report)
    if mode in ("scoped","chromatic_only","concert") and len(reports)!=2:
        raise ValueError("Two actual staff selections required")
    if mode=="octave" and len(reports)!=1:raise ValueError("One actual octave selection required")
    rows=[row for report in reports for row in report["written_projections"]]
    ppq=lcm(*(v.denominator for v in cuts),*(Fraction(row[k]).denominator for row in rows for k in ("quarter_onset","quarter_duration")))
    def ticks(q):
        t=Fraction(q)*ppq
        if t.denominator!=1:raise ValueError("Nonintegral projection tick")
        return int(t)
    root=ET.Element("score-partwise",version="4.0")
    work=elem(root,"work");elem(work,"work-title","Source-preserving Mozart prefix projection — analytical representation")
    if mode=="concert":
        defaults=elem(root,"defaults");elem(defaults,"concert-score")
    pl=elem(root,"part-list");partdef=elem(pl,"score-part",id="P1");elem(partdef,"part-name","Selected Mozart voices")
    for i,report in enumerate(reports,1):
        inst=elem(partdef,"score-instrument",id=f"P1-I{i}");elem(inst,"instrument-name",report["declaration"]["instrument_label_source"] or f"Staff {i}")
    part=elem(root,"part",id="P1")
    # Use the source meter; edge measures can be partial because the source is a prefix.
    beats,beat_type=spec["meter"]; nominal=Fraction(4*beats,beat_type)
    mapping=[];identity=transposition(0,0)
    for mi,(start,end) in enumerate(zip(cuts,cuts[1:]),1):
        length=end-start
        measure=elem(part,"measure",number=mi,**({"implicit":"yes"} if length!=nominal else {}))
        attributes=elem(measure,"attributes")
        if mi==1:
            elem(attributes,"divisions",ppq);time=elem(attributes,"time")
            elem(time,"beats",beats);elem(time,"beat-type",beat_type)
            elem(attributes,"staves",len(reports))
        if mi==1 and mode=="concert":
            for staff,report in enumerate(reports,1):
                fp=elem(attributes,"for-part",number=staff)
                write_relation(fp,report["effective_relation"],tag="part-transpose")
        elif mi==1:
            # First staff inherits the part-wide declaration; the second overrides.
            relation=reports[0]["effective_relation"]
            if mode=="chromatic_only":
                relation=transposition(relation["chromatic"],None)
            write_relation(attributes,relation)
            if len(reports)>1:write_relation(attributes,reports[1]["effective_relation"],2)
        elif mi==len(cuts)-1 and mode=="scoped":
            # At the last measure only staff 1 switches its encoding to concert pitch.
            # Staff 2 keeps its earlier explicit override. Musical events are unchanged.
            write_relation(attributes,identity,1)
        # A part may have multiple voices per staff. Keep the source variables separate.
        cursor=Fraction(0);ordinal=0
        for staff,report in enumerate(reports,1):
            for voice_i,var in enumerate(report["selected_voices"],1):
                if cursor:
                    backup=elem(measure,"backup");elem(backup,"duration",ticks(cursor));cursor=Fraction(0)
                for row in report["written_projections"]:
                    if not row["id"].startswith(var+":"):continue
                    t=Fraction(row["quarter_onset"]);dur=Fraction(row["quarter_duration"])
                    if t<start<t+dur or t<end<t+dur:
                        raise ValueError("Projection cuts must not bisect a note")
                    if not start<=t<end:continue
                    local=t-start
                    if local<cursor:raise ValueError("Overlapping source prefix notes")
                    if local>cursor:
                        fw=elem(measure,"forward");elem(fw,"duration",ticks(local-cursor));cursor=local
                    p=row["projection"]["concert_pitch"] if mode=="concert" or mode=="scoped" and mi==len(cuts)-1 and staff==1 else row["written_pitch"]
                    note=elem(measure,"note");pitch=elem(note,"pitch")
                    elem(pitch,"step",p["step"])
                    if p["alter"]:elem(pitch,"alter",p["alter"])
                    elem(pitch,"octave",p["octave"])
                    elem(note,"duration",ticks(dur));elem(note,"instrument",id=f"P1-I{staff}")
                    elem(note,"voice",voice_i);elem(note,"staff",staff)
                    ordinal+=1;cursor+=dur
                    mapping.append({"xml_id":f"P1:measure:{mi}:note:{ordinal}","source_id":row["id"],
                        "source_line":row["source_line"],"staff":str(staff),"source_written":row["written_pitch"],
                        "expected_concert":row["projection"]["concert_pitch"],"projected_written":p})
                if cursor<length:
                    fw=elem(measure,"forward");elem(fw,"duration",ticks(length-cursor));cursor=length
    if spec.get("merge_tail"):
        if mode!="scoped" or len(cuts)<4:
            raise ValueError("Timed declaration projection requires scoped source selections")
        # Combine two source windows in a temporary analytical representation.
        # Their attacks and offsets are unchanged; their original barline is
        # NOT claimed to be absent from Mozart's score.
        before,tail=list(part)[-2:]
        at=tail.find("attributes")
        if at is None:raise ValueError("Missing tail declaration")
        length=cuts[-1]-cuts[-2]
        tm=elem(at,"time")
        elem(tm,"beats",length.numerator);elem(tm,"beat-type",4*length.denominator)
        previous_index=len(cuts)-2
        count=len(before.findall("note"))
        for row in mapping:
            pid,_,mi,_,ordinal=row["xml_id"].split(":")
            if int(mi)==previous_index+1:
                row["xml_id"]=f"{pid}:measure:{previous_index}:note:{count+int(ordinal)}"
        for child in list(tail):before.append(child)
        part.remove(tail)
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    path=out/"source-projection.musicxml"
    ET.ElementTree(root).write(path,encoding="utf-8",xml_declaration=True)
    # Read through the actual production adapter and score analysis, not the writer.
    score=read_musicxml(path)
    raw=read_midi(midi,"gm1")
    tracks={s["track"] for s in spec["selections"]}
    subset=dict(raw,notes=[note for note in raw["notes"] if note["track"] in tracks and Fraction(note["onset_tick"],raw["ticks_per_quarter"])<cuts[-1]])
    analyzed=analyze_score_notation(path,subset)
    byid={n["id"]:n for n in score["notes"] if n["kind"]=="pitched"}
    detail=[]
    for row in mapping:
        note=byid[row["xml_id"]]
        detail.append(dict(row,read_written=note["written_pitch"],read_concert=note["concert_pitch"],
                           transposition=note["transposition"],instrument_id=note["instrument_id"],
                           extracted_written=note.get("part_extracted_pitch")))
    report=transposition_report(score)
    match=analyzed["midi_alignment"]["correspondence_summary"]
    summary={"mode":mode,"source_attacks":len(mapping),"read_attacks":len(byid),
             "original_midi_attacks":len(subset["notes"]),"matched_midi_attacks":match["max_attack_pairs"],
             "source_registered_pitches_preserved":sum(x["expected_concert"]["key"]==x["read_concert"]["key"] for x in detail),
             "known_concert_spellings_preserved":sum(x["expected_concert"]==x["read_concert"] for x in detail),
             "unknown_concert_spellings":sum(x["read_concert"]["diatonic"] is None for x in detail),
             "projected_written_spellings_preserved":sum(x["projected_written"]==x["read_written"] for x in detail),
             "concert_score_declared":score["concert_score_declared"],
             "part_extraction_declarations":len(score["part_extraction_metadata"]),
             "extracted_written_spellings_recovered":sum(x["extracted_written"]==x["source_written"] for x in detail if x["extracted_written"] is not None),
             "extracted_note_count":sum(x["extracted_written"] is not None for x in detail),
             "staff_relations":[{k:g[k] for k in ("staff","origin","chromatic","diatonic","note_count")} for g in report["groups"]]}
    return {"summary":summary,"source_reports":reports,"source_mapping":detail,
            "timed_declarations":score["transposition_declarations"],"written_measures":score["measures"],
            "merge_tail_projection":bool(spec.get("merge_tail")),
            "xml_sha256":score["sha256"],"transposition_report":report,
            "midi_alignment":match,"contract":"Re-encoding existing source prefixes in a temporary MusicXML representation. No new composition, independent MusicXML edition, instrument change by performer or duration equivalence claimed."}
