"""Instrument-relative spelling, registered pitch and provenance, independently."""
from collections import defaultdict
from .pitch_coordinates import pitch_coordinates, transpose_pitch, spelled_interval


def transposition(chromatic,diatonic=None,octave=0, *, origin="declared",declaration_id=None):
    if not isinstance(chromatic,int) or not isinstance(octave,int) or diatonic is not None and not isinstance(diatonic,int):
        raise ValueError("Integer 12-TET displacement required")
    return {"chromatic":chromatic+12*octave,"diatonic":None if diatonic is None else diatonic+7*octave,
            "declared_chromatic":chromatic,"declared_diatonic":diatonic,"declared_octave_change":octave,
            "origin":origin,"declaration_id":declaration_id}


def project_instrument_pitch(written,relation):
    """Only registered pitch can be projected when the staff displacement is unknown."""
    return transpose_pitch(written,relation["chromatic"],relation["diatonic"])


def recover_written_pitch(concert,relation):
    d=relation["diatonic"]
    return transpose_pitch(concert,-relation["chromatic"],None if d is None else -d)


def pitch_projection_evidence(written,relation):
    concert=project_instrument_pitch(written,relation)
    back=recover_written_pitch(concert,relation)
    return {"written_pitch":written,"concert_pitch":concert,"transposition":relation,
            "interval":spelled_interval(written,concert),
            "registered_roundtrip":back["key"]==written["key"],
            "spelling_roundtrip":None if concert["diatonic"] is None or written["diatonic"] is None else back==written,
            "concert_spelling_status":"known" if concert["diatonic"] is not None else "unknown",
            "concert_midi_representable":0<=concert["key"]<=127}


def transposition_report(score):
    groups=defaultdict(list)
    for note in score["notes"]:
        if note["kind"]=="pitched":
            tr=note["transposition"]
            groups[note["part"],note["staff"],tr.get("declaration_id"),tr["chromatic"],tr["diatonic"],tr.get("origin")].append(note)
    rows=[]
    for (part,staff,decl,chrom,dia,origin),notes in sorted(groups.items(),key=lambda item:str(item[0])):
        evidence=[pitch_projection_evidence(n["written_pitch"],n["transposition"]) for n in notes]
        rows.append({"part":part,"staff":staff,"declaration_id":decl,"origin":origin,
                     "chromatic":chrom,"diatonic":dia,"note_count":len(notes),
                     "registered_roundtrips":sum(x["registered_roundtrip"] for x in evidence),
                     "known_spelling_roundtrips":sum(x["spelling_roundtrip"] is True for x in evidence),
                     "unknown_concert_spelling":sum(x["concert_spelling_status"]=="unknown" for x in evidence),
                     "note_ids":[n["id"] for n in notes],
                     "representative_projection":evidence[0]})
    return {"groups":rows,"declarations":score.get("transposition_declarations",[]),
            "clef_declarations":score.get("clef_declarations",[]),
            "part_extraction_metadata":score.get("part_extraction_metadata",[]),
            "sound_declarations":score.get("sound_declarations",[]),
            "concert_score_declared":score.get("concert_score_declared",False),
            "part_extracted_notes":[{"note_id":n["id"],"relation":n["part_extraction_relation"],"pitch":n["part_extracted_pitch"]}
                for n in score["notes"] if "part_extracted_pitch" in n],
            "summary":{"pitched_notes":sum(x["note_count"] for x in rows),
                       "registered_roundtrips":sum(x["registered_roundtrips"] for x in rows),
                       "known_spelling_roundtrips":sum(x["known_spelling_roundtrips"] for x in rows),
                       "unknown_concert_spelling":sum(x["unknown_concert_spelling"] for x in rows),
                       "nonidentity_notes":sum(x["note_count"] for x in rows if x["chromatic"]!=0 or x["diatonic"] not in (0,None))},
            "contract":"Literal written-to-concert relation; no transposition inferred from name, clef, or MIDI program. Extraction metadata not applied to conductor pitches. Unknown spelling remains unknown."}
