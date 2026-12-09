"""Literal MIDI pitch-wheel evidence. Never infer an undeclared bend range or tuning."""
from collections import Counter, defaultdict
from fractions import Fraction
from pathlib import Path
import mido
from .midi_io import read_midi
from .microtonal_pitch import coordinate


def _order(event_id):
    return int(event_id.rsplit(":",1)[1])


def analyze_pitch_bends(features):
    events=features.get("pitch_bend_events",[])
    scopes={(e["track"],e["channel"]) for e in events}
    shared={w["channel"] for w in features["warnings"] if w["kind"]=="channel_shared_across_tracks"}
    timelines=defaultdict(list)
    for e in events:
        timelines[e["track"],e["channel"]].append((e["tick"],_order(e["event_id"]),"wheel",e))
    for e in features["controls"]:
        scope=(e["track"],e["channel"])
        if scope in scopes:timelines[scope].append((e["tick"],_order(e["event_id"]),"control",e))
    for n in features["notes"]:
        scope=(n["track"],n["channel"])
        if scope not in scopes:continue
        timelines[scope].append((n["onset_tick"],_order(n["id"]),"attack",n))
        if n["release_tick"] is not None and n.get("release_event_id"):
            timelines[scope].append((n["release_tick"],_order(n["release_event_id"]),"release",n))
    rows=[];attacks=[];changes=[]
    for (track,channel),timeline in sorted(timelines.items()):
        if channel in shared:
            rows.extend(dict(e,status="shared_channel_order_unknown",encoded_offset_semitones=None)
                        for _,_,kind,e in timeline if kind=="wheel")
            continue
        selection=None;rpn=[None,None];range_parts=[None,None];wheel=None;active={}
        def state():
            span=None
            if all(v is not None for v in range_parts) and 0<=range_parts[1]<=99:
                span=Fraction(range_parts[0])+Fraction(range_parts[1],100)
            offset=Fraction(wheel,8192)*span if wheel is not None and span is not None else Fraction(0) if wheel==0 else None
            status="explicit_range_and_wheel" if span is not None and wheel is not None else "explicit_center" if wheel==0 else "range_or_wheel_unknown"
            return {"status":status,"wheel":wheel,"range_semitones":str(span) if span is not None else None,
                    "encoded_offset_semitones":str(offset) if offset is not None else None}
        for tick,order,kind,e in sorted(timeline,key=lambda x:x[:2]):
            if kind=="release":
                active.pop(e["id"],None)
                continue
            if kind=="attack":
                active[e["id"]]=e
                s=state();off=s["encoded_offset_semitones"]
                attacks.append({"note_id":e["id"],"track":track,"channel":channel,"tick":tick,"midi_key":e["midi_key"],**s,
                    "conditional_nominal_coordinate":coordinate(Fraction(e["midi_key"])+Fraction(off)) if off is not None else None})
                continue
            if kind=="wheel":
                wheel=e["pitch"]
                rows.append(dict(e,**state(),normalized_wheel=str(Fraction(wheel,8192)),key_down_note_ids=sorted(active)))
                continue
            cc,v=e["control"],e["value"];before=state()
            if cc in (101,100):
                selection="rpn";rpn[0 if cc==101 else 1]=v
            elif cc in (99,98):selection="nrpn"
            elif selection=="rpn" and rpn==[0,0] and cc in (6,38):
                range_parts[0 if cc==6 else 1]=v
            elif selection=="rpn" and rpn==[0,0] and cc in (96,97):
                # Data increment/decrement may be device dependent: abstain.
                range_parts=[None,None]
            elif cc==121:
                selection=None;rpn=[None,None];range_parts=[None,None];wheel=None
            after=state()
            if before!=after:
                changes.append({"event_id":e["event_id"],"track":track,"channel":channel,"tick":tick,
                    "before":before,"after":after,"key_down_note_ids":sorted(active)})
    statuses=Counter(e["status"] for e in rows);attack_status=Counter(e["status"] for e in attacks)
    return {"summary":{"wheel_events":len(events),"status_counts":dict(statuses),"affected_attack_snapshots":len(attacks),
                        "attack_status_counts":dict(attack_status),"range_state_changes":len(changes),
                        "shared_channel_scopes":sum(c in shared for _,c in scopes)},
            "wheel_evidence":rows,"attack_snapshots":attacks,"range_state_changes":changes,
            "contract":"Channel-local order and literal key-down identity only. Explicit RPN 0,0 MSB+LSB required for a nonzero offset. No assumed default bend range, no MPE/voice inference, sustain, device reset or tuning/SysEx simulation. Conditional nominal coordinates are not heard frequencies."}


def _note_multiset(notes,positions=None):
    return Counter((n["track"],n["channel"],n["onset_tick"],n["release_tick"],
                    str(positions[n["id"]]) if positions is not None else str(n["midi_key"])) for n in notes)


def audit_bend_projection(path,out,source):
    """Re-encode existing nominal pitch by key +1 and a compensating -1 semitone bend."""
    if source.get("pitch_bend_events") or any(w["kind"] in ("channel_shared_across_tracks","sysex_not_interpreted","overlapping_same_key","unmatched_attack","unmatched_release","zero_key_duration") for w in source["warnings"]):
        raise ValueError("Projection requires an unambiguous source without prior bends or tuning SysEx")
    if any(n["channel"]==9 or n["midi_key"]==127 for n in source["notes"]):
        raise ValueError("Projection requires pitched keys with headroom")
    if any(e["control"] in (6,38,96,97,98,99,100,101,121) for e in source["controls"]):
        raise ValueError("Projection requires no pre-existing parameter or reset controls")
    def build(known):
        mf=mido.MidiFile(path)
        for i,track in enumerate(mf.tracks):
            chs=sorted({m.channel for m in track if m.type=="note_on" and m.velocity>0})
            if not chs:continue
            prefix=[]
            for ch in chs:
                if known:
                    for cc,v in ((101,0),(100,0),(6,2),(38,0),(101,127),(100,127)):
                        prefix.append(mido.Message("control_change",channel=ch,control=cc,value=v,time=0))
                prefix.append(mido.Message("pitchwheel",channel=ch,pitch=-4096,time=0))
            mapped=[]
            for m in track:
                if m.type in ("note_on","note_off","polytouch") and m.channel in chs:
                    mapped.append(m.copy(note=m.note+1))
                else:mapped.append(m.copy())
            mf.tracks[i]=mido.MidiTrack(prefix+mapped)
        dest=Path(out)/("bend-known-range.mid" if known else "bend-unknown-range.mid")
        mf.save(dest)
        return read_midi(dest,source["profile_declared"])
    known=build(True);unknown=build(False)
    a=analyze_pitch_bends(known);b=analyze_pitch_bends(unknown)
    positions={x["note_id"]:x["conditional_nominal_coordinate"]["nominal_semitones"] for x in a["attack_snapshots"] if x["conditional_nominal_coordinate"] is not None}
    if len(positions)!=len(known["notes"]):raise ValueError("Projection produced unresolved note positions")
    orig=_note_multiset(source["notes"]);projected=_note_multiset(known["notes"],positions)
    return {"summary":{"source_attacks":len(source["notes"]),"reencoded_attacks":len(known["notes"]),
            "preserved_conditional_nominal_events":sum((orig&projected).values()),
            "known_range_attacks":len(positions),"unknown_range_abstentions":sum(x["conditional_nominal_coordinate"] is None for x in b["attack_snapshots"]),
            "known_range_summary":a["summary"],"unknown_range_summary":b["summary"]},
            "known_range_example":a["attack_snapshots"][:1],"unknown_range_example":b["attack_snapshots"][:1],
            "contract":"Temporary re-encoding of existing MIDI events; key+1 and explicit -1 semitone wheel offset preserve conditional nominal coordinates. Removing range declaration deliberately removes evidence; no new composition or acoustic rendering."}
