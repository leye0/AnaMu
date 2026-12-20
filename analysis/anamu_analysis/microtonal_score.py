"""Opt-in written fractional-pitch analysis; the 12-TET harmonic route stays separate."""
from collections import Counter
from fractions import Fraction
from pathlib import Path
import xml.etree.ElementTree as ET
from .musicxml_io import read_musicxml
from .microtonal_pitch import exact, interval_relation, apply_interval, project_edo, recover_coordinate
from .notation_relations import score_midi_alignment


def _event_key(n):
    return (n["id"],n["kind"],n["onset_tick"],n["release_tick"],n["attack"],
            n.get("tie_chain_id"),n.get("concert_pitch",{}).get("nominal_semitones"),
            n.get("concert_pitch",{}).get("diatonic"))


def _decimal(x):
    x=exact(x)
    # The projection only uses integral/half-semitone alterations.
    if x.denominator not in (1,2):raise ValueError("Projection supports half-semitones")
    return str(x.numerator) if x.denominator==1 else ("-" if x<0 else "")+str(abs(x.numerator)//2)+".5"


def fractional_projection(path,out,source):
    """Re-encode the SAME concert pitches using a declared half-semitone instrument offset."""
    root=ET.parse(path)
    if root.findall(".//transpose") or root.findall(".//for-part") or root.find(".//concert-score") is not None:
        raise ValueError("Projection requires an untransposed written source")
    for part in root.findall("./part"):
        attrs=part.find("./measure/attributes")
        if attrs is None:raise ValueError("Initial attributes required")
        tr=ET.SubElement(attrs,"transpose")
        ET.SubElement(tr,"diatonic").text="0"
        ET.SubElement(tr,"chromatic").text="-0.5"
        for pitch in part.findall(".//note/pitch"):
            old=pitch.find("alter")
            value=exact(old.text if old is not None else "0")+Fraction(1,2)
            if old is None:
                old=ET.Element("alter");pitch.insert(1,old)
            old.text=_decimal(value)
        # The projection is a numeric pitch representation, not a printable edition.
        # Do not retain contradictory explicit accidental glyphs.
        for note in part.findall(".//note"):
            accidental=note.find("accidental")
            if accidental is not None:note.remove(accidental)
    dest=Path(out)/"fractional-notation-projection.musicxml"
    root.write(dest,encoding="utf-8",xml_declaration=True)
    projected=read_musicxml(dest,allow_independent_grids=True,allow_microtonal=True)
    a=Counter(_event_key(n) for n in source["notes"])
    b=Counter(_event_key(n) for n in projected["notes"])
    rows=[n for n in projected["notes"] if n["kind"]=="pitched"]
    return projected,{"source_events":sum(a.values()),"projected_events":sum(b.values()),
        "preserved_concert_events":sum((a&b).values()),"fractional_written_notes":sum(exact(n["written_pitch"]["nominal_semitones"]).denominator!=1 for n in rows),
        "fractional_concert_notes":sum(exact(n["concert_pitch"]["nominal_semitones"]).denominator!=1 for n in rows),
        "concert_and_written_roundtrips":sum(recover_coordinate(n["concert_pitch"],n["transposition"])==n["written_pitch"] for n in rows),
        "contract":"Temporary re-encoding of an existing score; no new composition, sounding microtonal performance, or intended instrument asserted."}


def analyze_microtonal_score(path,out,midi=None,projection=False):
    score=read_musicxml(path,allow_independent_grids=True,allow_microtonal=True)
    def describe(s):
        notes=[n for n in s["notes"] if n["kind"]=="pitched"]
        rows=[]
        for n in notes:
            w,p=n["written_pitch"],n["concert_pitch"]
            rel=interval_relation(w,p)
            rows.append({"note_id":n["id"],"written_pitch":w,"concert_pitch":p,"transposition_interval":rel,
                "exact_interval_roundtrip":apply_interval(w,rel)==p,
                "exact_inverse_spelling":None if p["diatonic"] is None else recover_coordinate(p,n["transposition"])==w,
                "written_grid_candidates":[project_edo(w,d) for d in (12,24,36,72)],
                "concert_grid_candidates":[project_edo(p,d) for d in (12,24,36,72)]})
        summary={"pitched_written_events":len(notes),"pitched_attacks":sum(n["attack"] for n in notes),
            "fractional_written_events":sum(exact(n["written_pitch"]["nominal_semitones"]).denominator!=1 for n in notes),
            "fractional_concert_events":sum(exact(n["concert_pitch"]["nominal_semitones"]).denominator!=1 for n in notes),
            "exact_interval_roundtrips":sum(r["exact_interval_roundtrip"] for r in rows),
            "grid_membership_written":{str(d):sum(r["written_grid_candidates"][i]["exact_member"] for r in rows) for i,d in enumerate((12,24,36,72))},
            "grid_membership_concert":{str(d):sum(r["concert_grid_candidates"][i]["exact_member"] for r in rows) for i,d in enumerate((12,24,36,72))}}
        return summary,rows
    summary,rows=describe(score)
    report={"score":score,"summary":summary,"pitch_relations":rows,
            "contract":"Exact nominal semitone and spelling coordinates. Grid membership is mathematical, not inferred temperament or performed frequency. Fractional pitches never round to MIDI keys."}
    if midi is not None:
        from .midi_pitch_bends import analyze_pitch_bends
        report["nominal_midi_alignment"]=score_midi_alignment(score,midi)
        report["midi_pitch_bends"]=analyze_pitch_bends(midi)
    if projection:
        other,p=fractional_projection(path,out,score)
        ps,pr=describe(other)
        p["summary"]=ps
        p["representative_pitch_relations"]=pr[:2]
        if midi is not None:p["nominal_midi_alignment_summary"]=score_midi_alignment(other,midi)["correspondence_summary"]
        report["projection"]=p
    return report
