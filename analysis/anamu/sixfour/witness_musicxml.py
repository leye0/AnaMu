"""Route MusicXML écrite H07 — témoins du chantier 7.

Extraction **bornée** au niveau des notes MusicXML (step/alter/octave,
voix, staff, durées, liaisons, position) vers les graphies ``Pitch``
exactes puis ``NoteEvent``/``SliceRecord`` existants ; dérivations du
noyau écrit (``pitch.py``) sur les matériaux réels : intervalles
orthographiés au-dessus de chaque grave possible, mouvements écrits
(nombre diatonique) et de concert (demi-tons), identités de
tenue/réattaque issues des liaisons, lignes notées.

Aucune fonction harmonique n'est imposée par la lecture ; l'inventaire
des figures exactes, les résolutions, la concordance MIDI/écrit, le
texte de fonction et la transposition sont hors périmètre. Les
témoins sont lus en lecture seule (chemins locaux ou octets fournis) ;
leur identité est vérifiable par empreinte de blob Git.

Point d'entrée exécutable borné : ``python -m anamu.sixfour.witness_musicxml``
avec sortie JSON sérialisable. Défaut : les deux partitions du
chantier 7 sur disque (``docs/courses/...``), empreintes attendues
vérifiées ; ``--no-blob-check`` lève cette vérification.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path
from typing import Sequence

from .events import NoteEvent, SliceRecord, build_slices
from .pitch import LETTERS, Pitch, PitchError, noted_line, written_interval

__all__ = [
    "DEFAULT_WITNESSES",
    "EXPECTED_BLOBS",
    "WitnessError",
    "WitnessNote",
    "WitnessPartition",
    "WitnessReport",
    "git_blob_sha1",
    "load_partition",
    "main",
    "noted_lines",
    "parse_musicxml_bytes",
    "read_witness",
    "report_as_dict",
    "voice_movements",
    "written_slice_dict",
]


class WitnessError(ValueError):
    """Partition témoin illisible, hors périmètre borné ou empreinte divergente."""


#: Identités de blob Git attendues des deux partitions témoins (origin/main).
EXPECTED_BLOBS: dict[str, str] = {
    "docs/courses/berklee/CM-211/partition-six-quartes-trois-fonctions.musicxml": "4fa8f23ae604769683c07c0c52571f8f680a2672",
    "docs/courses/udem/MTE-1221/partition-meme-touche-fa-diese-sol-bemol.musicxml": "4f35db49cfa37d3c62e23a52f6a9c35d7d7fd094",
}

DEFAULT_WITNESSES: tuple[str, ...] = tuple(EXPECTED_BLOBS)


@dataclass(frozen=True, slots=True)
class WitnessNote:
    """Note lue dans la partition : graphie exacte et coordonnées."""

    pitch: Pitch
    onset: Fraction
    duration: Fraction
    voice: str
    staff: int
    measure: str
    note_type: str
    tie_start: bool = False
    tie_stop: bool = False
    event_id: str = ""

    @property
    def offset(self) -> Fraction:
        return self.onset + self.duration

    def sounds_at(self, time: Fraction) -> bool:
        return self.onset <= time < self.offset

    @property
    def is_tied_into_next(self) -> bool:
        return self.tie_start

    @property
    def is_tied_from_previous(self) -> bool:
        return self.tie_stop

    def as_dict(self) -> dict:
        return {
            "pitch": self.pitch.full_name,
            "letter": self.pitch.letter,
            "alter": self.pitch.alter,
            "octave": self.pitch.octave,
            "midi": self.pitch.midi,
            "pc": self.pitch.pc,
            "onset": str(self.onset),
            "duration": str(self.duration),
            "voice": self.voice,
            "staff": self.staff,
            "measure": self.measure,
            "type": self.note_type,
            "tie_start": self.tie_start,
            "tie_stop": self.tie_stop,
            "event_id": self.event_id,
        }


@dataclass(frozen=True, slots=True)
class WitnessPartition:
    """Partition témoin lue : notes, tranches, dérivations écrites."""

    source: str
    notes: tuple[WitnessNote, ...]
    slices: tuple[SliceRecord, ...]
    beat: Fraction = Fraction(1)

    @property
    def note_count(self) -> int:
        return len(self.notes)

    @property
    def slice_count(self) -> int:
        return len(self.slices)

    def events(self) -> tuple[NoteEvent, ...]:
        return tuple(
            NoteEvent(
                pitch=n.pitch,
                onset=n.onset,
                duration=n.duration,
                voice=n.voice,
                event_id=n.event_id,
            )
            for n in self.notes
        )

    def voice_notes(self, voice: str) -> tuple[WitnessNote, ...]:
        return tuple(n for n in self.notes if n.voice == voice)

    def as_dict(self) -> dict:
        return {
            "source": self.source,
            "note_count": self.note_count,
            "slice_count": self.slice_count,
            "beat": str(self.beat),
            "notes": [n.as_dict() for n in self.notes],
            "tie_identities": [_tie_identity(n, self.notes) for n in self.notes],
            "slices": [written_slice_dict(s, self) for s in self.slices],
            "lines": noted_lines(self),
            "movements": voice_movements(self),
        }


@dataclass(frozen=True, slots=True)
class WitnessReport:
    """Rapport des deux partitions témoins."""

    partitions: tuple[WitnessPartition, ...]
    blob_checks: tuple[dict, ...] = ()

    @property
    def total_notes(self) -> int:
        return sum(p.note_count for p in self.partitions)

    @property
    def total_slices(self) -> int:
        return sum(p.slice_count for p in self.partitions)

    def as_dict(self) -> dict:
        return {
            "total_notes": self.total_notes,
            "total_slices": self.total_slices,
            "blob_checks": list(self.blob_checks),
            "partitions": [p.as_dict() for p in self.partitions],
        }


def git_blob_sha1(data: bytes) -> str:
    """Empreinte Git d'un blob : ``sha1(blob <taille>\\0<octets>)``."""
    header = f"blob {len(data)}\0".encode()
    return hashlib.sha1(header + data).hexdigest()  # noqa: S324 - empreinte Git requise


def _child_text(parent: ET.Element, tag: str) -> str:
    el = parent.find(tag)
    return (el.text or "").strip() if el is not None and el.text else ""


def _parse_pitch_el(pitch_el: ET.Element) -> Pitch:
    step = _child_text(pitch_el, "step").upper()
    if step not in LETTERS:
        raise WitnessError(f"step MusicXML illisible: {step!r}")
    alter_text = _child_text(pitch_el, "alter")
    try:
        alter = int(float(alter_text)) if alter_text else 0
    except ValueError as exc:
        raise WitnessError(f"alter MusicXML illisible: {alter_text!r}") from exc
    if alter_text and abs(alter) > 3:
        raise WitnessError(f"alter hors périmètre H07: {alter}")
    octave_text = _child_text(pitch_el, "octave")
    try:
        octave = int(octave_text)
    except ValueError as exc:
        raise WitnessError(f"octave MusicXML illisible: {octave_text!r}") from exc
    try:
        return Pitch(step, alter, octave)
    except PitchError as exc:
        raise WitnessError(str(exc)) from exc


def parse_musicxml_bytes(data: bytes, source: str) -> WitnessPartition:
    """Extrait les notes écrites d'une partition MusicXML (extraction bornée).

    Gère ``part``/``measure``, ``attributes/divisions``, ``note`` avec
    ``pitch`` (step/alter/octave), ``duration``, ``voice``, ``staff``,
    ``type``, liaisons ``tie``/``notations/tied``, ``chord`` (même
    attaque), ``backup``/``forward`` (curseur), ``rest`` (silence :
    avance le curseur sans note). Grace notes et cue notes sont rejetées
    explicitement plutôt que silencieusement ignorées.
    """
    try:
        root = ET.fromstring(data)
    except ET.ParseError as exc:
        raise WitnessError(f"MusicXML illisible ({source}): {exc}") from exc
    if root.tag not in ("score-partwise", "score-timewise", "opus"):
        raise WitnessError(f"racine MusicXML inattendue: {root.tag!r}")

    notes: list[WitnessNote] = []
    divisions: int | None = None
    absolute = Fraction(0)  # en unités divisions (noire Fraction(1) si divisions)
    counter = 0

    parts = root.findall("part")
    if not parts:
        raise WitnessError("aucune part dans la partition")

    for part in parts:
        absolute = Fraction(0)
        cursor = Fraction(0)
        for measure in part.findall("measure"):
            measure_number = measure.get("number", "?")
            divisions_el = measure.find("attributes/divisions")
            if divisions_el is not None and divisions_el.text:
                try:
                    divisions = int(divisions_el.text.strip())
                except ValueError as exc:
                    raise WitnessError(f"divisions illisibles: {divisions_el.text!r}") from exc
                if divisions <= 0:
                    raise WitnessError("divisions strictement positives requises")
            if divisions is None:
                raise WitnessError("divisions absentes avant la première note")
            measure_start = absolute
            cursor = measure_start
            for child in list(measure):
                if child.tag == "note":
                    if child.find("grace") is not None or child.find("cue") is not None:
                        raise WitnessError("grace/cue notes hors du périmètre borné H07")
                    dur_text = _child_text(child, "duration")
                    try:
                        dur_raw = int(dur_text)
                    except ValueError as exc:
                        raise WitnessError(f"duration illisible mesure {measure_number}: {dur_text!r}") from exc
                    if dur_raw <= 0:
                        raise WitnessError(f"duration non positive mesure {measure_number}: {dur_raw}")
                    duration = Fraction(dur_raw, divisions)
                    is_chord = child.find("chord") is not None
                    onset = cursor - (0) if is_chord else cursor
                    # chord : même attaque que la note précédente, le curseur n'avance pas
                    pitch_el = child.find("pitch")
                    if pitch_el is not None:
                        pitch = _parse_pitch_el(pitch_el)
                        voice = _child_text(child, "voice") or ""
                        staff_text = _child_text(child, "staff")
                        try:
                            staff = int(staff_text) if staff_text else 1
                        except ValueError as exc:
                            raise WitnessError(f"staff illisible: {staff_text!r}") from exc
                        tie_types = {t.get("type", "") for t in child.findall("tie")}
                        tie_types |= {
                            t.get("type", "") for t in child.findall("notations/tied")
                        }
                        event_id = f"n{counter}"
                        counter += 1
                        notes.append(
                            WitnessNote(
                                pitch=pitch,
                                onset=onset,
                                duration=duration,
                                voice=voice,
                                staff=staff,
                                measure=measure_number,
                                note_type=_child_text(child, "type"),
                                tie_start="start" in tie_types,
                                tie_stop="stop" in tie_types,
                                event_id=event_id,
                            )
                        )
                    if not is_chord:
                        cursor += duration
                elif child.tag == "backup":
                    dur_text = _child_text(child, "duration")
                    try:
                        cursor -= Fraction(int(dur_text), divisions)
                    except ValueError as exc:
                        raise WitnessError(f"backup duration illisible mesure {measure_number}") from exc
                    if cursor < measure_start:
                        cursor = measure_start
                elif child.tag == "forward":
                    dur_text = _child_text(child, "duration")
                    try:
                        cursor += Fraction(int(dur_text), divisions)
                    except ValueError as exc:
                        raise WitnessError(f"forward duration illisible mesure {measure_number}") from exc
                elif child.tag == "attributes":
                    d_el = child.find("divisions")
                    if d_el is not None and d_el.text:
                        divisions = int(d_el.text.strip())
            absolute = cursor if cursor > absolute else absolute
            # La mesure suivante reprend là où le curseur le plus avancé s'est arrêté.
            # (Les backup ramènent le curseur en arrière dans la mesure ; on suit le max.)
            if notes:
                absolute = max(absolute, max(n.offset for n in notes if True), cursor)
            else:
                absolute = cursor

    notes.sort(key=lambda n: (n.onset, n.pitch.midi, n.voice))
    # Réindexe les event_id dans l'ordre temporel lu.
    notes = [
        WitnessNote(
            pitch=n.pitch,
            onset=n.onset,
            duration=n.duration,
            voice=n.voice,
            staff=n.staff,
            measure=n.measure,
            note_type=n.note_type,
            tie_start=n.tie_start,
            tie_stop=n.tie_stop,
            event_id=f"n{i}",
        )
        for i, n in enumerate(notes)
    ]
    events = tuple(
        NoteEvent(pitch=n.pitch, onset=n.onset, duration=n.duration, voice=n.voice, event_id=n.event_id)
        for n in notes
    )
    slices = build_slices(events, beat=Fraction(1)) if events else ()
    return WitnessPartition(source=source, notes=tuple(notes), slices=slices, beat=Fraction(1))


def _tie_identity(note: WitnessNote, all_notes: Sequence[WitnessNote]) -> dict:
    """Identité de liaison/réattaque explicite d'une note lue."""
    tied_from = note.tie_stop
    tied_into = note.tie_start
    # Réattaque : même graphie exacte attaquée alors qu'une note de même
    # graphie sonnait déjà (chevauchement observé, jamais supposé).
    reattack = any(
        other is not note
        and other.pitch == note.pitch
        and other.onset == note.onset
        and other.event_id != note.event_id
        for other in all_notes
    )
    held_into = any(
        other is not note
        and other.pitch == note.pitch
        and other.tie_stop
        and other.onset == note.offset
        for other in all_notes
    )
    return {
        "event_id": note.event_id,
        "pitch": note.pitch.full_name,
        "voice": note.voice,
        "tied_from_previous": bool(tied_from),
        "tied_into_next": bool(tied_into),
        "held_into_next": bool(held_into or tied_into),
        "reattack_same_onset": bool(reattack),
    }


def written_slice_dict(record: SliceRecord, partition: WitnessPartition | None = None) -> dict:
    """Tranche sérialisée avec intervalles écrits depuis chaque grave possible."""
    pitches = record.pitches
    graves: list[Pitch] = []
    for cand in pitches:
        if cand not in graves:
            graves.append(cand)
    intervals_by_grave: dict[str, list[dict]] = {}
    for grave in graves:
        entries = []
        for other in pitches:
            if other == grave and pitches.count(other) == 1:
                continue
            wi = written_interval(grave, other)
            entries.append(
                {
                    "to": other.full_name,
                    "number": wi.number,
                    "semitones": wi.semitones,
                    "label": wi.label,
                    "direction": wi.direction,
                }
            )
        intervals_by_grave[grave.full_name] = entries
    ties: list[dict] = []
    if partition is not None:
        by_id = {n.event_id: n for n in partition.notes}
        for eid in record.event_ids:
            n = by_id.get(eid)
            if n is not None:
                ties.append(_tie_identity(n, partition.notes))
    return {
        "onset": str(record.onset),
        "grid": str(record.grid),
        "bass": record.bass.full_name,
        "pitches": [p.full_name for p in pitches],
        "midi": [p.midi for p in pitches],
        "reattacks": sorted(p.full_name for p in record.reattacks),
        "held": sorted(p.full_name for p in record.held),
        "event_ids": list(record.event_ids),
        "ties": ties,
        "written_intervals_by_grave": intervals_by_grave,
    }


def voice_movements(partition: WitnessPartition) -> list[dict]:
    """Mouvements écrits (diatonique) et de concert (demi-tons) par voix."""
    out: list[dict] = []
    voices = sorted({n.voice for n in partition.notes})
    for voice in voices:
        seq = sorted(partition.voice_notes(voice), key=lambda n: (n.onset, n.pitch.midi))
        for a, b in zip(seq, seq[1:]):
            wi = written_interval(a.pitch, b.pitch)
            concert = b.pitch.midi - a.pitch.midi
            dia = (
                b.pitch.octave * 7 + LETTERS.index(b.pitch.letter)
                - (a.pitch.octave * 7 + LETTERS.index(a.pitch.letter))
            )
            out.append(
                {
                    "voice": voice,
                    "from": a.pitch.full_name,
                    "to": b.pitch.full_name,
                    "from_event": a.event_id,
                    "to_event": b.event_id,
                    "written_number": wi.number,
                    "written_label": wi.label,
                    "written_semitones": wi.semitones,
                    "diatonic_steps": dia,
                    "concert_semitones": concert,
                    "same_midi_enharmonic": a.pitch.midi == b.pitch.midi
                    and (a.pitch.letter, a.pitch.alter) != (b.pitch.letter, b.pitch.alter),
                }
            )
    return out


def noted_lines(partition: WitnessPartition) -> list[dict]:
    """Lignes notées par voix : intervalles écrits successifs (noyau pitch)."""
    out: list[dict] = []
    voices = sorted({n.voice for n in partition.notes})
    for voice in voices:
        seq = sorted(partition.voice_notes(voice), key=lambda n: (n.onset, n.pitch.midi))
        intervals = noted_line([n.pitch for n in seq])
        out.append(
            {
                "voice": voice,
                "pitches": [n.pitch.full_name for n in seq],
                "intervals": [i.as_dict() for i in intervals],
            }
        )
    return out


def load_partition(path: str | Path, *, source: str | None = None) -> WitnessPartition:
    """Lit une partition depuis un chemin local (lecture seule)."""
    p = Path(path)
    data = p.read_bytes()
    return parse_musicxml_bytes(data, source or str(path))


def _git_blob_of(path: str) -> str | None:
    try:
        out = subprocess.run(
            ["git", "rev-parse", f"origin/main:{path}"],
            capture_output=True,
            text=True,
            timeout=30,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    if out.returncode != 0:
        return None
    return out.stdout.strip() or None


def _blob_check(path: str, data: bytes | None) -> dict:
    expected = EXPECTED_BLOBS.get(path)
    actual: str | None = None
    if data is not None:
        actual = git_blob_sha1(data)
    else:
        actual = _git_blob_of(path)
    return {
        "path": path,
        "expected": expected,
        "actual": actual,
        "match": bool(expected and actual == expected),
    }


def read_witness(
    paths: Sequence[str] | None = None,
    *,
    verify_blobs: bool = True,
    root: Path | None = None,
) -> WitnessReport:
    """Lit les partitions témoins (défaut : les deux du chantier 7).

    Si ``verify_blobs`` est vrai, l'empreinte de chaque témoin connu est
    confrontée à celle attendue (blob local lu sur disque, sinon
    ``git rev-parse origin/main:<chemin>``) ; un écart lève
    ``WitnessError``. Aucune écriture dans les dossiers de cours.
    """
    repo_root = root or Path(__file__).resolve().parents[3]
    chosen = tuple(paths) if paths else DEFAULT_WITNESSES
    partitions: list[WitnessPartition] = []
    checks: list[dict] = []
    for rel in chosen:
        full = repo_root / rel
        data: bytes | None = None
        if full.is_file():
            data = full.read_bytes()
            part = parse_musicxml_bytes(data, rel)
        else:
            # Repli : octets du blob origin/main via git show (lecture seule).
            try:
                shown = subprocess.run(
                    ["git", "show", f"origin/main:{rel}"],
                    capture_output=True,
                    timeout=30,
                    check=False,
                    cwd=str(repo_root),
                )
            except (OSError, subprocess.SubprocessError) as exc:
                raise WitnessError(f"témoin illisible: {rel}") from exc
            if shown.returncode != 0:
                raise WitnessError(f"témoin illisible via git show: {rel}")
            data = shown.stdout
            part = parse_musicxml_bytes(data, rel)
        partitions.append(part)
        checks.append(_blob_check(rel, data))
    report = WitnessReport(partitions=tuple(partitions), blob_checks=tuple(checks))
    if verify_blobs:
        for check in report.blob_checks:
            if check["path"] in EXPECTED_BLOBS and not check["match"]:
                raise WitnessError(
                    f"empreinte de blob divergente pour {check['path']}: "
                    f"attendu {check['expected']}, lu {check['actual']}"
                )
    return report


def report_as_dict(report: WitnessReport) -> dict:
    return report.as_dict()


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[3]


def main(argv: list[str] | None = None) -> int:
    """Point d'entrée : ``python -m anamu.sixfour.witness_musicxml``."""
    parser = argparse.ArgumentParser(description="Route MusicXML écrite H07 : partitions témoins")
    parser.add_argument("paths", nargs="*", help="partitions MusicXML (défaut : les deux témoins H07)")
    parser.add_argument("--json", action="store_true", help="sortie JSON sérialisable")
    parser.add_argument("--no-blob-check", action="store_true", help="ne pas vérifier les empreintes de blob")
    args = parser.parse_args(argv)
    report = read_witness(
        tuple(args.paths) if args.paths else None,
        verify_blobs=not args.no_blob_check,
        root=_repo_root(),
    )
    data = report.as_dict()
    if args.json:
        print(json.dumps(data, ensure_ascii=False, indent=2))
    else:
        print(f"Route MusicXML écrite H07 — {report.total_notes} notes, {report.total_slices} tranches")
        for part in report.partitions:
            print(f"  {part.source} : {part.note_count} notes, {part.slice_count} tranches")
            for line in part.as_dict()["lines"]:
                labels = ", ".join(i["label"] for i in line["intervals"])
                print(f"    voix {line['voice']} : {' → '.join(line['pitches'])}")
                if labels:
                    print(f"      intervalles écrits : {labels}")
        for check in report.blob_checks:
            print(f"  blob {check['path']} : {'OK' if check['match'] else 'DIVERGENT'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
