"""Read a strictly bounded, selected LilyPond note prefix as data, never execute it."""
from collections import Counter
from fractions import Fraction
import hashlib
from pathlib import Path
import re
from .pitch_coordinates import STEPS,NATURAL,pitch_coordinates
from .instrument_transposition import transposition,pitch_projection_evidence,confront_part_register


PITCH=r"([a-g])(isis|eses|is|es|as|s)?([',]*)"
# Dutch note names: ees, aes, es and as are the contracted spellings.
PITCH_TOKEN=r"(?:[a-g](?:isis|eses|is|es|s)?[',]*|as[',]*|es[',]*)"
NOTE=re.compile(r"("+PITCH_TOKEN+r"|r|s)([0-9]+)?(\.*)(?:-\.)?")
ABS=re.compile(r"([a-g])((?:isis|eses|is|es|s)?)([',]*)")


def literal_pitch(token,relative=None):
    m=ABS.fullmatch(token)
    if not m:raise ValueError("Unsupported literal pitch: "+token)
    step,alter,marks=m.groups()
    if alter=="s" and step not in "ae":raise ValueError("Unsupported contracted flat")
    delta={"":0,"is":1,"isis":2,"es":-1,"eses":-2,"s":-1}[alter]
    index=STEPS.index(step.upper())
    if relative is None:
        d=3*7+index
    else:
        d=relative["diatonic"]+(index-relative["diatonic"]+3)%7-3
    d+=7*(marks.count("'")-marks.count(","))
    octave,idx=divmod(d,7)
    return pitch_coordinates(d,12*(octave+1)+NATURAL[idx]+delta)


def source_text(path):
    raw=Path(path).read_bytes()
    s=raw.decode("utf-8")
    if "%{" in s:raise ValueError("Block comments outside bounded adapter")
    # Preserve line positions while stripping comments.
    return raw,"\n".join(row.split("%",1)[0] for row in s.split("\n"))


def read_declaration(path,variables):
    raw,s=source_text(path)
    commands=list(re.finditer(r"\\transposition\s+("+PITCH_TOKEN+r")(?=\s|})",s))
    if len(commands)>1 or s.count("\\transposition")!=len(commands):
        raise ValueError("Ambiguous or unsupported transposition declaration")
    # The selected variables must be literally referenced in the wrapper.
    for var in variables:
        if not re.search(r"\\"+re.escape(var)+r"(?![A-Za-z0-9_])",s):
            raise ValueError("Selected variable not referenced by wrapper: "+var)
    label=re.search(r'(?m)^linst\s*=\s*(.+)$',s)
    clefs=re.findall(r'\\clef\s+"([^"]+)"',s)
    if commands:
        match=commands[0]; pitch=literal_pitch(match.group(1))
        tr=transposition(pitch["key"]-60,pitch["diatonic"]-28,
                         origin="lilypond_literal_transposition",
                         declaration_id=f"{path}:line:{s.count(chr(10),0,match.start())+1}")
        token=match.group(1)
    else:
        tr=transposition(0,0,origin="lilypond_no_transposition_command_in_wrapper")
        token=None
    return {"sha256":hashlib.sha256(raw).hexdigest(),"path":str(path),
            "instrument_label_source":label.group(1) if label else None,"literal_transposition":token,
            "clefs":clefs,"relation":tr,
            "contract":"Selected wrapper only; absence of declaration is encoded identity, not a claim about physical instrument or an arbitrary included file."}


def read_prefix(path,variable,count):
    raw,s=source_text(path)
    pattern=r"(?m)^\s*"+re.escape(variable)+r"\s*=\s*\\relative\s+("+PITCH_TOKEN+r")\s*\{"
    matches=list(re.finditer(pattern,s))
    if len(matches)!=1:raise ValueError("Unique relative voice required: "+variable)
    match=matches[0];prev=literal_pitch(match.group(1));i=match.end()
    t=Fraction(0);duration=None;notes=[]
    def take(pattern):
        nonlocal i
        m=re.compile(pattern).match(s,i)
        if not m:raise ValueError(f"Unsupported prefix token at {path}:{s.count(chr(10),0,i)+1}: {s[i:i+30]}")
        i=m.end();return m
    def skip():
        nonlocal i
        while i<len(s) and s[i].isspace():i+=1
    def length(n,dots):
        return Fraction(4,int(n))*sum((Fraction(1,2**j) for j in range(len(dots)+1)),Fraction(0))
    while len(notes)<count:
        skip()
        if i>=len(s) or s[i]=="}":raise ValueError("Prefix shorter than requested")
        if s[i] in "()[]":
            i+=1;continue
        if s[i]=="\\":
            command=take(r"\\[A-Za-z]+").group()
            if command in ("\\p","\\pp","\\f","\\fp","\\mf","\\slurUp","\\slurDown","\\stemUp","\\stemDown"):
                continue
            if command=="\\partial":
                skip();take(r"[0-9]+\.*");continue
            if command=="\\key":
                skip();take(PITCH_TOKEN);skip();take(r"\\(?:major|minor)");continue
            raise ValueError("Unsupported prefix command "+command)
        begin=i
        event=take(NOTE)
        token,num,dots=event.groups()
        if num:duration=length(num,dots)
        elif dots:
            raise ValueError("Dotted inherited duration outside prefix contract")
        if duration is None:raise ValueError("Explicit initial duration required")
        if token not in ("r","s"):
            prev=literal_pitch(token,prev)
            notes.append({"id":f"{variable}:offset:{begin}","source_line":s.count("\n",0,begin)+1,
                          "source_token":event.group(),"written_pitch":prev,"quarter_onset":t,"quarter_duration":duration})
        t+=duration
    return {"sha256":hashlib.sha256(raw).hexdigest(),"variable":variable,"notes":notes,"end":t}


def analyze_transposition_prefix(declaration,source,voices,midi,track, *, chromatic_only=False, instrument_key=None):
    from .midi_io import read_midi
    if not voices or any(n<=0 or n>64 for _,n in voices):raise ValueError("Bounded positive prefix counts required")
    meta=read_declaration(declaration,[v for v,_ in voices])
    relation=meta["relation"]
    if chromatic_only:
        relation=transposition(relation["declared_chromatic"],None,relation["declared_octave_change"],
                              origin="controlled_chromatic_only_projection",declaration_id=relation["declaration_id"])
    prefixes=[read_prefix(source,v,n) for v,n in voices]
    end=min(p["end"] for p in prefixes)
    expected=Counter();written=Counter();rows=[]
    for p in prefixes:
        for n in p["notes"]:
            if n["quarter_onset"]>=end:continue
            evidence=pitch_projection_evidence(n["written_pitch"],relation)
            t=n["quarter_onset"];key=evidence["concert_pitch"]["key"]
            expected[t,key]+=1;written[t,n["written_pitch"]["key"]]+=1
            rows.append(dict(n,quarter_onset=str(t),quarter_duration=str(n["quarter_duration"]),projection=evidence))
    m=read_midi(midi,"gm1")
    if track not in {v["index"] for v in m["tracks"]}:raise ValueError("Unknown selected MIDI track")
    actual=Counter();observed=[]
    for n in m["notes"]:
        t=Fraction(n["onset_tick"],m["ticks_per_quarter"])
        if n["track"]==track and t<end:
            actual[t,n["midi_key"]]+=1
            observed.append({"id":n["id"],"quarter_onset":str(t),"key":n["midi_key"]})
    def count(a,b):return sum((a&b).values())
    result={"declaration":meta,"source_path":str(source),"source_sha256":prefixes[0]["sha256"],
            "selected_voices":[v for v,_ in voices],"midi_sha256":m["sha256"],"midi_track":m["tracks"][track],
            "quarter_span":["0",str(end)],"written_projections":rows,"observed_midi":observed,
            "effective_relation":relation,"projection_mode":"chromatic_only" if chromatic_only else "literal_declaration",
            "summary":{"written_attacks":sum(expected.values()),"midi_attacks":sum(actual.values()),
                       "concert_matches":count(expected,actual),"untransposed_matches":count(written,actual),
                       "registered_roundtrips":sum(row["projection"]["registered_roundtrip"] for row in rows),
                       "known_spelling_roundtrips":sum(row["projection"]["spelling_roundtrip"] is True for row in rows),
                       "chromatic":relation["chromatic"],"diatonic":relation["diatonic"],
                       "unknown_concert_spelling":sum(row["projection"]["concert_spelling_status"]=="unknown" for row in rows),
                       "written_keys":[row["written_pitch"]["key"] for row in rows],
                       "concert_keys":[row["projection"]["concert_pitch"]["key"] for row in rows]},
            "contract":"Declared source variable prefixes and selected MIDI track, literal quarter-date/key multisets. No full LilyPond parser, include execution, staff assignment, duration or physical-instrument validation."}
    if instrument_key is not None:
        # Explicitly declared documented key only (c05-ranges): confront the
        # written pitches of the selected prefixes against the documented
        # written register, through the same declared relation used above.
        # Nothing is inferred from label, track or MIDI program.
        confrontation_notes=[{"note_id":row["id"],"written_pitch":row["written_pitch"]} for row in rows]
        result["register_confrontation"]=confront_part_register(confrontation_notes,instrument_key,relation)
    return result
