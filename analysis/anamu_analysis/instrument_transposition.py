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


# --- Documented written registers (chantier 5, c05-ranges) -------------------
# Source: Dr. BJ Brooks, "Orchestral Instrument Ranges & Transposition"
# (octatone.com, 2015), the handout adopted by Integrated Music Theory,
# lesson 12a "Instrumental Transpositions and Ranges" (referenced in
# docs/courses/mit/21M-342.md and CM-231). Bounds below are the *written*
# pitches printed on that chart (note names verified against the chart's
# labels and staff geometry; see analysis/examples/instrument-transposition-
# execution.md). They are a documented reference tessitura, NOT a playability
# certification: extensions, altissimo, low extensions and individual players
# vary (IntMus 12a). A part is confronted only against explicitly declared
# instrument keys chosen by the caller; nothing is inferred from a MIDI
# program, track name or clef.
#
# Each entry: instrument_key -> {
#   "written_low": (diatonic, midi_key) lowest written pitch on the chart,
#   "written_high": (diatonic, midi_key) highest written pitch on the chart,
#   "label": chart label}
# Diatonic coordinates use pitch_coordinates convention (C4: diatonic 28).
# Where the chart prints a parenthesised extension (saxophone F# top) or an
# 8va/8vb boundary, only the solid printed bound is encoded and the
# extension is recorded in "notes".
DOCUMENTED_WRITTEN_REGISTERS = {
    "violin": {"written_low": (25, 55), "written_high": (46, 91), "label": "Violin"},
    "viola": {"written_low": (21, 48), "written_high": (38, 77), "label": "Viola"},
    "violoncello": {"written_low": (14, 36), "written_high": (27, 60), "label": "Cello",
                    "notes": "Printed labels on the chart read C (low) and G in tenor clef (high); staff geometry reads the low notehead one step below the printed C and the high one step above the printed G -- encoded from geometry, both bounds uncertain by one step."},
    "double_bass": {"written_low": (16, 40), "written_high": (34, 71), "label": "Double Bass",
                    "notes": "Chart high printed D; geometry reads B below it. Encoded from printed label. Sounding pitch is written minus one octave (chart: down P8), applied through the declared transposition, never inferred here."},
    "piccolo": {"written_low": (29, 62), "written_high": (42, 84), "label": "Piccolo"},
    "flute": {"written_low": (27, 59), "written_high": (43, 86), "label": "Flute"},
    "alto_flute": {"written_low": (28, 60), "written_high": (42, 84), "label": "Alto Flute"},
    "oboe": {"written_low": (27, 58), "written_high": (47, 93), "label": "Oboe"},
    "english_horn": {"written_low": (27, 59), "written_high": (46, 91), "label": "English Horn"},
    "clarinet_except_bass": {"written_low": (23, 52), "written_high": (49, 96), "label": "All Clarinets Except Bass",
                             "notes": "Shared chart row for soprano clarinets; the written bound does not distinguish Bb/A/D/Eb instruments."},
    "bass_clarinet": {"written_low": (23, 51), "written_high": (46, 91), "label": "Bass Clarinet"},
    "bassoon": {"written_low": (13, 34), "written_high": (32, 68), "label": "Bassoon",
                "notes": "High bound printed Eb (tenor clef); geometry reads A4. Encoded from printed label."},
    "contrabassoon": {"written_low": (13, 34), "written_high": (34, 70), "label": "Contrabassoon"},
    "saxophone": {"written_low": (27, 58), "written_high": (45, 89), "label": "Saxophones",
                  "notes": "Shared chart row; parenthesised F# top extension on the chart is not encoded as the solid bound."},
    "horn": {"written_low": (17, 42), "written_high": (30, 65), "label": "Horns",
             "notes": "Printed label reads F# (low); staff geometry reads F natural one step below the sharp at the same position. Encoded from geometry; low bound uncertain by one step. The chart's shared row covers all horn crooks; a high written note is signalled, never rejected."},
    "trumpet_except_bass": {"written_low": (24, 54), "written_high": (43, 86), "label": "Trumpets except bass"},
    "tenor_trombone": {"written_low": (16, 40), "written_high": (34, 71), "label": "Tenor Trombone",
                       "notes": "High bound printed F (tenor clef); geometry reads B4. Encoded from printed label."},
    "bass_trombone": {"written_low": (13, 34), "written_high": (34, 70), "label": "Bass Trombone/Euphonium",
                      "notes": "Shared chart row with euphonium/baritone; high bound printed Bb."},
    "tuba": {"written_low": (13, 34), "written_high": (31, 65), "label": "Tuba Bb C Eb F",
             "notes": "Chart high printed F; geometry reads F4 consistent. Low 8vb extension printed outside the solid bound is not encoded."},
    "harp": {"written_low": (14, 35), "written_high": (34, 72), "label": "Harp",
             "notes": "High bound printed F# with 8va; geometry reads B4. Encoded from geometry with the printed accidental; treat as uncertain."},
}
DOCUMENTED_REGISTER_SOURCE = {
    "title": "Orchestral Instrument Ranges & Transposition, compiled by Dr. BJ Brooks (octatone.com, 2015)",
    "adopted_by": "Integrated Music Theory, 12a Lesson - Instrumental Transpositions and Ranges (intmus.github.io/inttheory/12-reading-scores/a1-insttransandrange.html)",
    "already_cited_in": ["docs/courses/mit/21M-342.md", "docs/courses/berklee/CM-231.md"],
    "scope": "Written pitches printed on the chart. Reference tessitura for confrontation only; not a playability, comfort or timbre certification.",
}


def documented_register(instrument_key):
    """Return the documented written register for an explicitly declared key, or None.

    The key is supplied by the caller (declared part). It is never derived
    here from a MIDI program, track name, clef or label in a file.
    """
    entry = DOCUMENTED_WRITTEN_REGISTERS.get(instrument_key)
    return dict(entry) if entry is not None else None


def _pitch_label(pitch):
    """Human-readable pitch from engine coordinates; None fields stay None."""
    if pitch.get("step") is None:
        return None
    alter = pitch["alter"]
    acc = {0: "", 1: "#", 2: "x", -1: "b", -2: "bb"}.get(alter, f"({alter:+d})")
    return f"{pitch['step']}{acc}{pitch['octave']}"


def confront_part_register(notes, instrument_key, relation):
    """Confront one declared part against the documented written register.

    `notes` is an iterable of mappings carrying the engine written pitch:
    each item provides "note_id" and "written_pitch" (pitch_coordinates
    mapping with at least "key", and "diatonic" when spelling is declared).
    `instrument_key` is the caller-declared documented key; `relation` is a
    declared transposition relation (see transposition()) applied to obtain
    the concert pitch of every note. The relation is *used*, never invented:
    no instrument is inferred from a MIDI program, name or clef.

    Returns a report that always states playability as unknown: being inside
    a documented written register is reported as "inside_documented_written_register",
    never as playable, and an unknown instrument key yields
    "undocumented_instrument_key" with every note in "register_status": "unknown".
    Spelling-dependent checks (diatonic bounds) are skipped per-note when the
    declared spelling is unknown; only the registered (MIDI key) bound is
    then applied.
    """
    entry = DOCUMENTED_WRITTEN_REGISTERS.get(instrument_key)
    rows = []
    for note in notes:
        written = note["written_pitch"]
        concert = project_instrument_pitch(written, relation)
        row = {"note_id": note.get("note_id", note.get("id")),
               "written_pitch": written, "concert_pitch": concert,
               "written_label": _pitch_label(written),
               "concert_label": _pitch_label(concert),
               "concert_spelling_status": "known" if concert["diatonic"] is not None else "unknown",
               "concert_midi_representable": 0 <= concert["key"] <= 127,
               "register_status": "unknown", "register_detail": None}
        if entry is None:
            row["register_detail"] = "no documented written register for declared key %r" % (instrument_key,)
        else:
            lo_d, lo_k = entry["written_low"]
            hi_d, hi_k = entry["written_high"]
            wk = written["key"]
            if wk < lo_k:
                row["register_status"] = "below_documented_written_register"
                row["register_detail"] = f"written key {wk} < documented low {lo_k}"
            elif wk > hi_k:
                row["register_status"] = "above_documented_written_register"
                row["register_detail"] = f"written key {wk} > documented high {hi_k}"
            else:
                row["register_status"] = "inside_documented_written_register"
            # Diatonic (spelling) bound only when the written spelling is declared.
            if written.get("diatonic") is not None and row["register_status"] == "inside_documented_written_register":
                wd = written["diatonic"]
                if wd < lo_d:
                    row["register_status"] = "below_documented_written_register_diatonic"
                    row["register_detail"] = f"written diatonic {wd} < documented low diatonic {lo_d} (registered key inside)"
                elif wd > hi_d:
                    row["register_status"] = "above_documented_written_register_diatonic"
                    row["register_detail"] = f"written diatonic {wd} > documented high diatonic {hi_d} (registered key inside)"
        rows.append(row)
    documented = entry is not None
    exceeding = [r for r in rows if r["register_status"] not in ("unknown", "inside_documented_written_register")]
    return {
        "instrument_key_declared": instrument_key,
        "documented_register": dict(entry) if entry else None,
        "register_source": DOCUMENTED_REGISTER_SOURCE if documented else None,
        "transposition_relation": relation,
        "notes": rows,
        "summary": {
            "note_count": len(rows),
            "inside_documented_written_register": sum(r["register_status"] == "inside_documented_written_register" for r in rows),
            "exceeding_documented_register": len(exceeding),
            "exceeding_note_ids": [r["note_id"] for r in exceeding],
            "unknown_register_status": sum(r["register_status"] == "unknown" for r in rows),
            "unknown_concert_spelling": sum(r["concert_spelling_status"] == "unknown" for r in rows),
            "concert_not_midi_representable": sum(not r["concert_midi_representable"] for r in rows),
            "playability": "unknown",
        },
        "contract": ("Confrontation of a declared part only: documented written-register bounds from the "
                     "declared source, concert pitch through the declared transposition relation. "
                     "Inside/outside a documented register is not a playability, comfort, timbre or "
                     "fingerability certification; playability remains unknown. No instrument, "
                     "transposition or register is inferred from a MIDI program, track name or clef."),
    }

