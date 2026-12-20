"""Graphies notées réelles des triades augmentées — H11.f (chantier 11).

Extraction **bornée** aux partitions MusicXML présentes dans le dépôt :
pour chaque attaque (notes sonantes à l'onset), si la collection de
classes de hauteur est exactement une triade augmentée ``{r, r+4, r+8}``,
le triple est cité avec son fichier, ses noms de notes **tels qu'écrits**
(step/alter, sans transposition ni réécriture enharmonique) et sa
confrontation par les opérateurs existants de ``augmented.py`` :
``assess_spelling`` (hypothèses multiples #5 / b6) puis, pour chaque
lecture de fondamentale et chaque destination de ``destination_options``,
``confront_destination`` (concordant / discordant / indéterminé).

Aucune fondamentale n'est arbitrée : les trois lectures, toutes les
hypothèses de graphie et toutes les concordances sont conservées telles
quelles. Si aucun triple augmenté écrit n'existe dans l'inventaire, le
rapport liste les fichiers cherchés et le zéro, sans graphie inventée.
La paire synthétique ``C-E-G#`` / ``C-E-Ab`` (même collection, tendances
montante et descendante) est exposée par ``paired_writings_report`` et
explicitement étiquetée synthétique : elle ne prétend à aucun témoin
dans les MusicXML inventoriés.

Point d'entrée : ``python -m anamu.harmony.augmented_notation`` (JSON).
"""

from __future__ import annotations

import argparse
import json
import sys
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path
from typing import Sequence

from anamu.harmony.augmented import (
    Destination,
    SpellingHypothesis,
    assess_spelling,
    confront_destination,
    destination_options,
    reading_roots,
)
from anamu.harmony.pitch import LETTER_PC, LETTERS, pc

__all__ = [
    "PAIRED_WRITINGS",
    "NotationError",
    "WrittenNote",
    "confront_written_triple",
    "inventory_files",
    "inventory_report",
    "main",
    "paired_writings_report",
    "scan_musicxml_bytes",
    "scan_partition",
    "written_name",
]

_ACCIDENTAL = {-2: "bb", -1: "b", 0: "", 1: "#", 2: "##"}


class NotationError(ValueError):
    """Partition MusicXML illisible ou hors du périmètre borné H11.f."""


@dataclass(frozen=True, slots=True)
class WrittenNote:
    """Note lue telle qu'écrite dans la partition."""

    letter: str
    alter: int
    octave: int
    onset: Fraction
    duration: Fraction

    @property
    def midi(self) -> int:
        return (self.octave + 1) * 12 + pc(LETTER_PC[self.letter] + self.alter)

    @property
    def pc(self) -> int:
        return pc(LETTER_PC[self.letter] + self.alter)

    @property
    def written_name(self) -> str:
        return written_name(self.letter, self.alter)

    def to_dict(self) -> dict[str, object]:
        return {
            "name": self.written_name,
            "letter": self.letter,
            "alter": self.alter,
            "octave": self.octave,
            "midi": self.midi,
            "onset": str(self.onset),
            "duration": str(self.duration),
        }


def written_name(letter: str, alter: int) -> str:
    """Nom écrit sans octave : ``('G', 1) -> 'G#'``, ``('A', -1) -> 'Ab'``."""
    accidental = _ACCIDENTAL.get(int(alter))
    if accidental is None:
        raise NotationError(f"altération hors périmètre borné: {alter}")
    return f"{letter.upper()}{accidental}"


def _child_text(parent: ET.Element, tag: str) -> str:
    el = parent.find(tag)
    return (el.text or "").strip() if el is not None and el.text else ""


def parse_written_notes(data: bytes, source: str) -> tuple[WrittenNote, ...]:
    """Notes écrites d'une partition (extraction bornée au niveau note).

    Gère ``attributes/divisions``, ``chord`` (même attaque que la note
    précédente), ``backup``/``forward`` et les silences (avancement du
    curseur sans note). Les notes de grâce et les cues sont rejetées
    explicitement plutôt que silencieusement ignorées.
    """
    try:
        root = ET.fromstring(data)
    except ET.ParseError as exc:
        raise NotationError(f"MusicXML illisible ({source}): {exc}") from exc
    if root.tag not in ("score-partwise", "score-timewise", "opus"):
        raise NotationError(f"racine MusicXML inattendue: {root.tag!r}")

    notes: list[WrittenNote] = []
    divisions: int | None = None
    for part in root.findall("part"):
        cursor = Fraction(0)
        last_onset = Fraction(0)
        for measure in part.findall("measure"):
            divisions_el = measure.find("attributes/divisions")
            if divisions_el is not None and divisions_el.text:
                try:
                    divisions = int(divisions_el.text.strip())
                except ValueError as exc:
                    raise NotationError(f"divisions illisibles: {divisions_el.text!r}") from exc
                if divisions <= 0:
                    raise NotationError("divisions strictement positives requises")
            for child in list(measure):
                if child.tag == "attributes":
                    d_el = child.find("divisions")
                    if d_el is not None and d_el.text:
                        divisions = int(d_el.text.strip())
                elif child.tag == "note":
                    if child.find("grace") is not None or child.find("cue") is not None:
                        raise NotationError("grace/cue notes hors du périmètre borné H11.f")
                    if divisions is None:
                        raise NotationError("divisions absentes avant la première note")
                    dur_text = _child_text(child, "duration")
                    try:
                        duration = Fraction(int(dur_text), divisions)
                    except ValueError as exc:
                        raise NotationError(f"duration illisible: {dur_text!r}") from exc
                    is_chord = child.find("chord") is not None
                    onset = last_onset if is_chord else cursor
                    pitch_el = child.find("pitch")
                    if pitch_el is not None:
                        step = _child_text(pitch_el, "step").upper()
                        if step not in LETTERS:
                            raise NotationError(f"step MusicXML illisible: {step!r}")
                        alter_text = _child_text(pitch_el, "alter")
                        try:
                            alter = int(float(alter_text)) if alter_text else 0
                        except ValueError as exc:
                            raise NotationError(
                                f"alter MusicXML illisible: {alter_text!r}"
                            ) from exc
                        octave_text = _child_text(pitch_el, "octave")
                        try:
                            octave = int(octave_text)
                        except ValueError as exc:
                            raise NotationError(
                                f"octave MusicXML illisible: {octave_text!r}"
                            ) from exc
                        notes.append(
                            WrittenNote(
                                letter=step,
                                alter=alter,
                                octave=octave,
                                onset=onset,
                                duration=duration,
                            )
                        )
                    if not is_chord:
                        last_onset = onset
                        cursor = onset + duration
                elif child.tag == "backup" and divisions is not None:
                    cursor -= Fraction(int(_child_text(child, "duration")), divisions)
                elif child.tag == "forward" and divisions is not None:
                    cursor += Fraction(int(_child_text(child, "duration")), divisions)
    return tuple(notes)


def _confrontations_by_destination(
    destinations: Sequence[Destination],
    hypotheses: Sequence[SpellingHypothesis],
) -> list[dict[str, object]]:
    """Concordance de chaque destination à chaque hypothèse de graphie."""
    out: list[dict[str, object]] = []
    for dest in destinations:
        out.append(
            {
                "kind": dest.kind.value,
                "target_root": dest.target_root,
                "target_mode": dest.target_mode.value,
                "altered_semitones": dest.altered_semitones,
                "hypotheses": [
                    {
                        "hypothesis": hyp.to_dict(),
                        "reading_endorsed": hyp.endorsed_root_pc == dest.source_root,
                        "mouvement_concordance": confront_destination(dest, hyp).value,
                    }
                    for hyp in hypotheses
                ],
            }
        )
    return out


def confront_written_triple(notes: Sequence[str]) -> dict[str, object]:
    """Hypothèses de graphie et concordances par destination d'un triple écrit.

    Les trois lectures de fondamentale sont conservées ; pour chacune,
    les quatre destinations de ``destination_options`` sont confrontées
    à chaque hypothèse de ``assess_spelling`` par ``confront_destination``.
    Aucune racine ni tendance n'est choisie.
    """
    assessment = assess_spelling(notes)
    readings: list[dict[str, object]] = []
    for root in reading_roots(assessment.collection):
        confrontations = _confrontations_by_destination(
            destination_options(root), assessment.hypotheses
        )
        readings.append(
            {
                "root": root,
                "spelling_endorsed": root in assessment.endorsed_roots,
                "confrontations": confrontations,
            }
        )
    return {
        "notes_written": list(assessment.notes),
        "collection": list(assessment.collection),
        "spelling": assessment.to_dict(),
        "readings": readings,
        "arbitrated": False,
    }


def scan_partition(notes: Sequence[WrittenNote], source: str) -> list[dict[str, object]]:
    """Triples écrits augmentés des notes sonantes, par attaque."""
    found: list[dict[str, object]] = []
    onsets = sorted({n.onset for n in notes})
    for onset in onsets:
        sounding = sorted(
            (n for n in notes if n.onset <= onset < n.onset + n.duration),
            key=lambda n: n.midi,
        )
        pcs = sorted({n.pc for n in sounding})
        if len(pcs) != 3 or not reading_roots(pcs):
            continue
        by_name: dict[str, WrittenNote] = {}
        for note in sounding:
            by_name.setdefault(note.written_name, note)
        if len(by_name) != 3:
            continue
        ordered = [by_name[name] for name in sorted(by_name, key=lambda name: by_name[name].midi)]
        names = [note.written_name for note in ordered]
        entry = confront_written_triple(names)
        entry["source"] = source
        entry["onset"] = str(onset)
        entry["written_notes"] = [note.to_dict() for note in ordered]
        found.append(entry)
    return found


def scan_musicxml_bytes(data: bytes, source: str) -> list[dict[str, object]]:
    """Triples augmentés écrits d'une partition fournie en octets."""
    return scan_partition(parse_written_notes(data, source), source)


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[3]


def inventory_files(root: Path | None = None) -> tuple[str, ...]:
    """Fichiers MusicXML inventoriés dans le dépôt (triés, relatifs)."""
    base = root or _repo_root()
    found = sorted(
        str(path.relative_to(base))
        for path in base.glob("docs/courses/**/*.musicxml")
    )
    return tuple(found)


def inventory_report(
    paths: Sequence[str] | None = None,
    *,
    root: Path | None = None,
) -> dict[str, object]:
    """Parcours borné de l'inventaire MusicXML : triples trouvés ou zéro explicite."""
    base = root or _repo_root()
    chosen = tuple(paths) if paths else inventory_files(base)
    triples: list[dict[str, object]] = []
    errors: list[dict[str, object]] = []
    for rel in chosen:
        full = base / rel
        try:
            triples.extend(scan_musicxml_bytes(full.read_bytes(), rel))
        except (OSError, NotationError) as exc:
            errors.append({"source": rel, "error": str(exc)})
    return {
        "scope": "docs/courses/**/*.musicxml (noms de notes tels qu'écrits, sans transposition)",
        "files_searched": list(chosen),
        "file_count": len(chosen),
        "triples": triples,
        "triple_count": len(triples),
        "errors": errors,
        "arbitrated": False,
        "note": (
            "aucun triple augmenté écrit dans les MusicXML inventoriés : "
            "zéro rapporté, aucune graphie inventée"
            if not triples
            else "chaque triple cite fichier, noms écrits, hypothèses et concordances"
        ),
    }


#: Même collection {0,4,8} écrite de deux façons — paire **synthétique**,
#: sans témoin affirmé dans les MusicXML inventoriés.
PAIRED_WRITINGS: tuple[tuple[str, ...], tuple[str, ...]] = (
    ("C", "E", "G#"),
    ("C", "E", "Ab"),
)


def paired_writings_report() -> dict[str, object]:
    """Les deux tendances de la même collection, sans trancher."""
    writings = [confront_written_triple(notes) for notes in PAIRED_WRITINGS]
    tendencies = sorted(
        {
            str(hypothesis["tendency"])
            for writing in writings
            for hypothesis in writing["spelling"]["hypotheses"]  # type: ignore[index]
        }
    )
    return {
        "synthetic": True,
        "source": "paire synthétique H11.f — aucun témoin dans l'inventaire MusicXML affirmé",
        "collection": list(writings[0]["collection"]),
        "writings": writings,
        "tendencies_preserved": tendencies,
        "arbitrated": False,
    }


def notation_report(
    paths: Sequence[str] | None = None,
    *,
    root: Path | None = None,
) -> dict[str, object]:
    """Rapport complet : inventaire réel + paire synthétique étiquetée."""
    return {
        "inventory": inventory_report(paths, root=root),
        "paired_writings": paired_writings_report(),
    }


def main(argv: list[str] | None = None) -> int:
    """Point d'entrée : ``python -m anamu.harmony.augmented_notation``."""
    parser = argparse.ArgumentParser(
        description="H11.f : graphies notées réelles des triades augmentées (MusicXML du dépôt)"
    )
    parser.add_argument("paths", nargs="*", help="partitions MusicXML (défaut : inventaire du dépôt)")
    args = parser.parse_args(argv)
    report = notation_report(tuple(args.paths) if args.paths else None)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
