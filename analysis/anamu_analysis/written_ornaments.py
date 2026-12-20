"""Written ornaments are not inferred nonchord-tone roles or performed attacks."""
from collections import defaultdict,Counter
from fractions import Fraction
from .pitch_coordinates import spelled_interval
import xml.etree.ElementTree as ET


def ornament_marks(note):
    return [{"kind":mark.tag,"attributes":dict(mark.attrib),"text":mark.text,
             "xml":ET.tostring(mark,encoding="unicode")}
            for mark in note.findall("notations/ornaments/*")]


def grace_attributes(node):
    raw=dict(node.attrib)
    timing={}
    for key in ("steal-time-previous","steal-time-following","make-time"):
        if key in raw:
            value=Fraction(raw[key])
            if value<0 or key.startswith("steal") and value>100:
                raise ValueError("Invalid grace timing declaration")
            timing[key]=str(value)
    return {"attributes":raw,"timing":timing,"slash":raw.get("slash"),
            "performance_status":"declared_constraints_not_realized" if timing else "unspecified"}


def written_ornaments(score):
    by_line=defaultdict(list)
    for note in score["notes"]+score.get("grace_notes",[]):
        by_line[note["line"]].append(note)
    groups=[];marks=[];spans=[];pending={}
    for line,rows in sorted(by_line.items()):
        rows.sort(key=lambda q:(q["measure_index"],q["source_ordinal"]))
        for row in rows:
            for mark in row.get("ornaments",[]):
                item={"note_id":row["id"],"line":line,"tick":row["onset_tick"],**mark}
                marks.append(item)
                if mark["kind"]=="wavy-line":
                    key=(line,mark["attributes"].get("number","1"))
                    kind=mark["attributes"].get("type")
                    if kind=="start":
                        if key in pending:
                            spans.append({"start":pending.pop(key),"stop":None,"status":"overlapping_start"})
                        pending[key]=item
                    elif kind=="stop":
                        start=pending.pop(key,None)
                        spans.append({"start":start,"stop":item,"status":"declared_span" if start else "missing_start"})
                    else:spans.append({"mark":item,"status":"continuation_or_unspecified"})
        i=0
        while i<len(rows):
            row=rows[i]
            if "grace" not in row:
                i+=1;continue
            j=i+1
            while j<len(rows) and "grace" in rows[j]:j+=1
            grace=rows[i:j]
            prev=rows[i-1] if i and rows[i-1]["kind"]!="rest" else None
            nxt=rows[j] if j<len(rows) and rows[j]["kind"]!="rest" else None
            # Keep all chord members as possible hosts, never assume which tone
            # a grace in a chord decorates. Rest breaks the local association.
            def host(q):
                if not q:return []
                return [p for p in rows if "grace" not in p and p["kind"]!="rest" and
                    p["measure_index"]==q["measure_index"] and p["onset_tick"]==q["onset_tick"]]
            before,after=host(prev),host(nxt)
            declared_prev=any(Fraction(g["grace"]["timing"].get("steal-time-previous","0"))>0 for g in grace)
            declared_next=any(Fraction(g["grace"]["timing"].get("steal-time-following","0"))>0 for g in grace)
            selected=(before if declared_prev else [])+(after if declared_next else []) if declared_prev or declared_next else after
            groups.append({"id":"grace-group:"+grace[0]["id"],"line":line,
                "grace_note_ids":[g["id"] for g in grace],"written_tick":grace[0]["onset_tick"],
                "previous_note_ids":[p["id"] for p in before],"following_note_ids":[p["id"] for p in after],
                "host_candidate_ids":list(dict.fromkeys(p["id"] for p in selected)),
                "host_basis":"declared_steal_time" if declared_prev or declared_next else "following_written_event_candidate",
                "status":"candidate" if len(selected)==1 else "ambiguous" if selected else "unresolved",
                "intervals_to_host":[{"grace_id":g["id"],"host_id":p["id"],
                    "interval":spelled_interval(g["concert_pitch"],p["concert_pitch"])}
                    for g in grace for p in selected if g["kind"]==p["kind"]=="pitched"],
                "performance_timing":"unknown"})
            i=j
    spans.extend({"start":item,"stop":None,"status":"missing_stop"} for item in pending.values())
    return {"grace_groups":groups,"ornament_marks":marks,"ornament_spans":spans,
        "summary":{"cue_notes":len(score.get("cue_notes",[])),"grace_notes":len(score.get("grace_notes",[])),"grace_groups":len(groups),
                   "single_host_candidates":sum(g["status"]=="candidate" for g in groups),
                   "ambiguous_or_unresolved_groups":sum(g["status"]!="candidate" for g in groups),
                   "mark_counts":dict(Counter(m["kind"] for m in marks)),
                   "declared_spans":sum(s["status"]=="declared_span" for s in spans)},
        "contract":"Written symbols, order, local host candidates and declared timing constraints; not realized ornaments, MIDI attacks or harmonic appoggiatura classifications. Cue notes stay in their separate score collection and are never grace hosts or metric attacks; an ambiguous grace chord keeps all host candidates and is never reduced to one by convenience."}
