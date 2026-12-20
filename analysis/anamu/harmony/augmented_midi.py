"""Adaptateur MIDI réel -> collections actives -> fenêtres augmentées H11.

Branche ``analyze_sequence`` (``anamu.harmony.augmented``) sur de vrais
fichiers MIDI : lecture par le lecteur existant du moteur historique
(``anamu_analysis.midi_io.read_midi``, mido), conversion des notes en
événements ``anamu.sixfour`` (``NoteEvent``), tranches aux attaques
(``build_slices``), collections de classes de hauteur actives déduites
des hauteurs sonnantes à chaque tranche, puis fenêtres augmentées.

Les collections proviennent exclusivement des événements du fichier lu :
le chemin d'extraction ne contient ni ne retourne la constante de fenêtre
codée en dur du module H11 (cette constante reste un cas de test de
``augmented``, jamais une preuve lue ici). Aucune triade augmentée n'est
fabriquée : un fichier illisible est rapporté explicitement dans
``status``/``errors`` et un fichier sans triade augmentée produit des
fenêtres vides avec un statut déclaré, jamais de fenêtre inventée.

Tranches ``build_slices`` (une par attaque distincte) : l'ensemble actif
à chaque attaque est retenu, y compris les notes tenues. Les intervalles
vides (silences) ne produisent aucune collection. Les notes sans fin
de clé (``release_tick`` absent) sont exclues des événements, comme
``notes_to_events`` du module sixfour : aucune fin n'est inventée.

Ordre des collections : classe de la basse observée d'abord (hauteur MIDI
minimale de la tranche), puis les autres classes par ordre croissant.
``analyze_sequence`` raisonne par ensembles, l'ordre ne change aucune
lecture.

Graphie ``Pitch`` des hauteurs MIDI nues : convention explicite du module
sixfour (étendue diésée naturelle, statut ``convention`` déclaré dans le
rapport) ; aucune graphie de source n'est revendiquée. Seules les classes
de hauteur (``pitch.pc``) alimentent ``analyze_sequence``.

Périmètre : aucun codec MIDI nouveau (réutilisation de ``read_midi``),
aucune modification des primitives H11 déjà livrées. Parcours borné :
``python -m anamu.harmony.augmented_midi <fichier.mid>`` imprime le
rapport JSON (lecture seule, aucune écriture).
"""

from __future__ import annotations

import argparse
import json
from collections.abc import Sequence
from dataclasses import dataclass
from enum import Enum
from fractions import Fraction
from pathlib import Path

from anamu.harmony.augmented import AugmentedWindow, analyze_sequence
from anamu.sixfour.events import NoteEvent, build_slices
from anamu.sixfour.witness_midi import CONVENTION_SPELLING, conventional_pitch

__all__ = [
    "AugmentedMidiError",
    "AugmentedMidiReport",
    "AugmentedMidiStatus",
    "analyze_midi_file",
    "analyze_midi_notes",
    "collections_from_slices",
    "main",
    "notes_to_sixfour_events",
]


class AugmentedMidiError(ValueError):
    """Fichier MIDI illisible ou hors périmètre de lecture déclaré."""


class AugmentedMidiStatus(str, Enum):
    OK = "ok"
    NO_NOTES = "no_notes"
    NO_AUGMENTED_TRIAD = "no_augmented_triad"
    UNREADABLE = "unreadable"


@dataclass(frozen=True, slots=True)
class AugmentedMidiReport:
    """Rapport d'inventaire MIDI réel -> fenêtres augmentées H11."""

    path: str
    status: AugmentedMidiStatus
    ppq: int | None
    sha256: str | None
    note_count: int
    event_count: int
    slice_count: int
    collections: tuple[tuple[int, ...], ...]
    windows: tuple[AugmentedWindow, ...]
    errors: tuple[str, ...]
    saturations: tuple[dict[str, object], ...] = ()
    spelling_status: str = CONVENTION_SPELLING

    @property
    def has_augmented_window(self) -> bool:
        return bool(self.windows)

    @property
    def window_sequence(self) -> tuple[tuple[int, ...], ...]:
        """Séquence lue de la première fenêtre : collection augmentée + 2 suivantes.

        Déduite des collections extraites du fichier (indices de groupe de
        ``analyze_sequence``) ; vide sans fenêtre. Aucune constante codée
        en dur n'intervient : la fenêtre MUTH-251 lue reproduit la séquence
        historique parce que le fichier la contient.
        """
        if not self.windows:
            return ()
        start = self.windows[0].index
        return self.collections[start : start + 3]

    def to_dict(self) -> dict[str, object]:
        return {
            "path": self.path,
            "status": self.status.value,
            "ppq": self.ppq,
            "sha256": self.sha256,
            "note_count": self.note_count,
            "event_count": self.event_count,
            "slice_count": self.slice_count,
            "collections": [list(c) for c in self.collections],
            "window_sequence": [list(c) for c in self.window_sequence],
            "window_count": len(self.windows),
            "windows": [w.to_dict() for w in self.windows],
            "has_augmented_window": self.has_augmented_window,
            "errors": list(self.errors),
            "saturations": [dict(s) for s in self.saturations],
            "spelling_status": self.spelling_status,
            "spelling_note": (
                "hauteurs MIDI nues : graphie conventionnelle explicite "
                "(étendue diésée naturelle), jamais un fait de source ; "
                "seules les classes de hauteur alimentent l'analyse"
            ),
        }


def notes_to_sixfour_events(notes: Sequence[dict]) -> tuple[NoteEvent, ...]:
    """Notes ``read_midi`` -> événements ``anamu.sixfour`` (ticks/PPQ).

    Les notes sans ``release_tick`` ou de durée nulle sont exclues : aucune
    fin n'est inventée. L'identité d'événement et la partition
    piste/canal sont conservées comme provenance, jamais comme voix.
    """
    events: list[NoteEvent] = []
    for note in notes:
        release = note.get("release_tick")
        onset = note.get("onset_tick")
        if release is None or onset is None or release <= onset:
            continue
        events.append(
            NoteEvent(
                pitch=conventional_pitch(int(note["midi_key"])),
                onset=Fraction(int(onset)),
                duration=Fraction(int(release) - int(onset)),
                voice=f"t{note.get('track')}:c{note.get('channel')}",
                event_id=str(note.get("id") or ""),
            )
        )
    return tuple(events)


def collections_from_slices(
    slices: Sequence[object],
) -> tuple[tuple[int, ...], ...]:
    """Collections de classes actives déduites des tranches ``build_slices``.

    Chaque tranche contribue ses classes de hauteur actives (réattaques +
    tenues), ordonnées basse observée d'abord puis croissant ; les
    tranches vides sont sautées. Les répétitions consécutives sont
    conservées ici : ``analyze_sequence`` les absorbe comme une seule
    observation.
    """
    collections: list[tuple[int, ...]] = []
    for record in slices:
        pitches = getattr(record, "pitches", ())
        if not pitches:
            continue
        bass_pc = min(pitches, key=lambda p: (p.midi, p.letter, p.alter)).pc
        others = tuple(sorted({p.pc for p in pitches} - {bass_pc}))
        collections.append((bass_pc, *others))
    return tuple(collections)


def analyze_midi_notes(
    notes: Sequence[dict],
    *,
    path: str = "",
    ppq: int | None = None,
    sha256: str | None = None,
    warnings: Sequence[dict] = (),
) -> AugmentedMidiReport:
    """Analyse des notes déjà lues (fonction pure, sans I/O fichier).

    ``warnings`` de ``read_midi`` (attaques sans libération, etc.) sont
    rapportés tels quels dans ``saturations`` ; ils ne fabriquent jamais
    de fenêtre.
    """
    saturations = tuple(dict(w) for w in warnings)
    if not notes:
        return AugmentedMidiReport(
            path=path,
            status=AugmentedMidiStatus.NO_NOTES,
            ppq=ppq,
            sha256=sha256,
            note_count=0,
            event_count=0,
            slice_count=0,
            collections=(),
            windows=(),
            errors=("aucune note lue dans le fichier",),
            saturations=saturations,
        )
    events = notes_to_sixfour_events(notes)
    if not events:
        return AugmentedMidiReport(
            path=path,
            status=AugmentedMidiStatus.NO_NOTES,
            ppq=ppq,
            sha256=sha256,
            note_count=len(notes),
            event_count=0,
            slice_count=0,
            collections=(),
            windows=(),
            errors=(
                (
                    "aucun événement figé : toutes les notes sont sans fin de clé "
                    "ou de durée nulle (aucune fin inventée)"
                ),
            ),
            saturations=saturations,
        )
    slices = build_slices(events, beat=1)
    collections = collections_from_slices(slices)
    windows = analyze_sequence(collections)
    status = (
        AugmentedMidiStatus.OK if windows else AugmentedMidiStatus.NO_AUGMENTED_TRIAD
    )
    errors = (
        ()
        if windows
        else ("aucune triade augmentée dans les collections actives lues",)
    )
    return AugmentedMidiReport(
        path=path,
        status=status,
        ppq=ppq,
        sha256=sha256,
        note_count=len(notes),
        event_count=len(events),
        slice_count=len(slices),
        collections=collections,
        windows=windows,
        errors=errors,
        saturations=saturations,
    )


def analyze_midi_file(path: str | Path) -> AugmentedMidiReport:
    """Lit un fichier MIDI réel et rend l'inventaire + les fenêtres augmentées.

    Tout fichier illisible (absent, codec mido en échec, type-2, division
    SMPTE) est rapporté explicitement : ``status='unreadable'``, message
    dans ``errors``, collections et fenêtres vides — jamais de fenêtre
    augmentée fabriquée.
    """
    target = Path(path)
    try:
        from anamu_analysis.midi_io import read_midi

        features = read_midi(target, "unknown")
    except FileNotFoundError as exc:
        return AugmentedMidiReport(
            path=str(target),
            status=AugmentedMidiStatus.UNREADABLE,
            ppq=None,
            sha256=None,
            note_count=0,
            event_count=0,
            slice_count=0,
            collections=(),
            windows=(),
            errors=(f"fichier introuvable : {target} ({exc})",),
        )
    except Exception as exc:  # noqa: BLE001 - illisible : rapporté, jamais masqué ni remplacé
        return AugmentedMidiReport(
            path=str(target),
            status=AugmentedMidiStatus.UNREADABLE,
            ppq=None,
            sha256=None,
            note_count=0,
            event_count=0,
            slice_count=0,
            collections=(),
            windows=(),
            errors=(f"fichier MIDI illisible : {target} : {type(exc).__name__}: {exc}",),
        )
    return analyze_midi_notes(
        features.get("notes") or (),
        path=str(target),
        ppq=features.get("ticks_per_quarter"),
        sha256=features.get("sha256"),
        warnings=features.get("warnings") or (),
    )


def main(argv: list[str] | None = None) -> int:
    """Point d'entrée borné : ``python -m anamu.harmony.augmented_midi <mid>``."""
    parser = argparse.ArgumentParser(
        description="Inventaire MIDI réel des collections augmentées H11 (lecture seule)"
    )
    parser.add_argument("path", help="fichier MIDI à lire")
    args = parser.parse_args(argv)
    report = analyze_midi_file(args.path)
    print(json.dumps(report.to_dict(), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
