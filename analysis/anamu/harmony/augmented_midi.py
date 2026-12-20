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

Basse observée (H11.f) : pour chaque fenêtre augmentée, la basse
**observée** est celle de la première tranche du groupe de collections
(identités d'événements actifs, corroborée par la ligne de grave
``anamu.sixfour`` : ``analyze_bass`` une fois sur tout le fichier,
``bass_events_from`` par tranche — aucune primitive de basse n'est
dupliquée ici). Elle est présentée **distinctement** des lectures
candidates de fondamentale (les trois racines de la collection), de la
racine éventuellement endossée par une graphie et des arrivées observées :
la basse seule n'impose jamais une fondamentale, et son appartenance aux
candidates est un fait de membership, pas une promotion. Quand aucune
note grave n'est identifiable pour une fenêtre (aucune tranche rattachée),
la basse reste **inconnue explicite** (classe, hauteur et MIDI ``None``),
jamais une racine fabriquée.

Graphie ``Pitch`` des hauteurs MIDI nues : convention explicite du module
sixfour (étendue diésée naturelle, statut ``convention`` déclaré dans le
rapport) ; aucune graphie de source n'est revendiquée. Seules les classes
de hauteur (``pitch.pc``) alimentent ``analyze_sequence``. L'endossement
de racine par graphie exposé par fenêtre est donc celui de cette graphie
**conventionnelle** (notes écrites conventionnelles de la tranche, jamais
un fait de source), affichée séparément de la basse observée.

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

from anamu.harmony.augmented import AugmentedWindow, analyze_sequence, assess_spelling
from anamu.sixfour.bass import BassEvent, analyze_bass, bass_events_from
from anamu.sixfour.events import NoteEvent, SliceRecord, build_slices
from anamu.sixfour.pitch import Pitch
from anamu.sixfour.witness_midi import CONVENTION_SPELLING, conventional_pitch

__all__ = [
    "AugmentedMidiError",
    "AugmentedMidiReport",
    "AugmentedMidiStatus",
    "ObservedBass",
    "WindowBassView",
    "analyze_midi_file",
    "analyze_midi_notes",
    "bass_view_for_window",
    "collections_from_slices",
    "main",
    "notes_to_sixfour_events",
    "observed_basses_from_slices",
]


class AugmentedMidiError(ValueError):
    """Fichier MIDI illisible ou hors périmètre de lecture déclaré."""


class AugmentedMidiStatus(str, Enum):
    OK = "ok"
    NO_NOTES = "no_notes"
    NO_AUGMENTED_TRIAD = "no_augmented_triad"
    UNREADABLE = "unreadable"


@dataclass(frozen=True, slots=True)
class ObservedBass:
    """Basse **observée** d'une fenêtre augmentée (ligne de grave sixfour).

    ``pitch``/``pc``/``midi`` sont ``None`` quand aucune note grave n'est
    identifiable pour la fenêtre : basse inconnue explicite, jamais une
    racine fabriquée. ``source`` distingue l'observation par tranche
    (``slice``/``bass_line``) de l'absence (``unknown``) ; ``bass_line``
    est la corroboration par ``bass_events_from`` sur les événements
    actifs à l'attaque de la tranche, ``trace_notes`` celle de
    ``analyze_bass`` sur tout le fichier. La basse seule n'impose jamais
    une fondamentale : ``in_candidate_roots`` est un simple membership
    dans les lectures candidates.
    """

    pitch: Pitch | None
    source: str  # "slice" (première tranche du groupe) | "unknown"
    onset: Fraction | None = None
    event_ids: tuple[str, ...] = ()
    bass_line_pitch: str | None = None
    bass_line_event_ids: tuple[str, ...] = ()
    trace_notes: tuple[str, ...] = ()

    @property
    def known(self) -> bool:
        return self.pitch is not None

    @property
    def pc(self) -> int | None:
        return self.pitch.pc if self.pitch is not None else None

    @property
    def midi(self) -> int | None:
        return self.pitch.midi if self.pitch is not None else None

    def to_dict(self) -> dict[str, object]:
        return {
            "status": "observed" if self.known else "unknown",
            "source": self.source,
            "pitch": self.pitch.full_name if self.pitch is not None else None,
            "pc": self.pc,
            "midi": self.midi,
            "onset": str(self.onset) if self.onset is not None else None,
            "event_ids": list(self.event_ids),
            "bass_line_pitch": self.bass_line_pitch,
            "bass_line_event_ids": list(self.bass_line_event_ids),
            "bass_trace_notes": list(self.trace_notes),
            "spelling_status": CONVENTION_SPELLING if self.known else "unknown",
        }


@dataclass(frozen=True, slots=True)
class WindowBassView:
    """Vue basse d'une fenêtre : observée, candidates, endossée, arrivées.

    Quatre plans **distincts**, jamais fusionnés : ``observed_bass``
    (basse observée des événements), ``candidate_roots`` (lectures de
    fondamentale candidates de la collection augmentée), ``endorsed``
    (racine endossée par la graphie conventionnelle des hauteurs MIDI
    nues de la tranche — statut ``convention``, jamais un fait de
    source), et les arrivées observées portées par ``AugmentedWindow``
    (``direct``/``later`` de chaque ``ReadingAnalysis``). Aucun de ces
    plans n'arbitre les autres.
    """

    window_index: int
    collection: tuple[int, ...]
    observed_bass: ObservedBass
    candidate_roots: tuple[int, ...]
    endorsed_roots: tuple[int, ...]
    endorsed_by: str | None = None  # graphie conventionnelle de la tranche
    hint: str = ""

    @property
    def bass_pc(self) -> int | None:
        return self.observed_bass.pc

    @property
    def bass_in_candidates(self) -> bool:
        return self.bass_pc is not None and self.bass_pc in self.candidate_roots

    @property
    def bass_endorsed(self) -> bool:
        return self.bass_pc is not None and self.bass_pc in self.endorsed_roots

    def to_dict(self) -> dict[str, object]:
        return {
            "window_index": self.window_index,
            "collection": list(self.collection),
            "observed_bass": self.observed_bass.to_dict(),
            "candidate_roots": list(self.candidate_roots),
            "bass_in_candidates": self.bass_in_candidates,
            "endorsed_roots": list(self.endorsed_roots),
            "endorsed_by": self.endorsed_by,
            "bass_endorsed_by_spelling": self.bass_endorsed,
            "spelling_status": CONVENTION_SPELLING if self.observed_bass.known else "unknown",
            "note": self.hint,
        }


def observed_basses_from_slices(
    slices: Sequence[SliceRecord],
    groups: Sequence[tuple[int, ...]],
    *,
    events: Sequence[NoteEvent] = (),
    group_of_slice: Sequence[int] | None = None,
) -> tuple[ObservedBass, ...]:
    """Basses observées par groupe de collections, via les primitives sixfour.

    ``groups`` est la suite dédupliquée de ``analyze_sequence``
    (collections consécutives identiques = une seule observation) ;
    ``group_of_slice[i]`` donne le groupe d'appartenance de la tranche
    ``i`` (recalculé ici depuis les collections des tranches si absent,
    même déduplication). Pour chaque groupe, la basse observée est celle
    de sa **première** tranche (``SliceRecord.bass``, plus grave observée
    des événements actifs), corroborée sans duplication par la ligne de
    grave sixfour : ``analyze_bass(events)`` est appelée une fois sur
    tout le fichier (``trace_notes``) et ``bass_events_from`` sur les
    événements actifs à l'attaque de la tranche (``bass_line_*``).
    Groupe sans tranche rattachée -> basse inconnue explicite
    (``pitch``/``pc``/``midi`` ``None``, ``source="
    unknown"``), jamais une racine fabriquée.
    """
    first_slice: dict[int, SliceRecord] = {}
    if group_of_slice is None:
        idx = -1
        previous: tuple[int, ...] | None = None
        for record in slices:
            collection = tuple(sorted({p.pc for p in record.pitches}))
            if not collection:
                continue
            if collection != previous:
                idx += 1
                previous = collection
            first_slice.setdefault(idx, record)
    else:
        for record, group_index in zip(slices, group_of_slice, strict=True):
            first_slice.setdefault(group_index, record)

    trace_notes: tuple[str, ...] = ()
    if events:
        trace_notes = analyze_bass(events, slice_onsets=tuple(s.onset for s in slices)).notes

    out: list[ObservedBass] = []
    for group_index in range(len(groups)):
        record = first_slice.get(group_index)
        if record is None:
            out.append(
                ObservedBass(
                    pitch=None,
                    source="unknown",
                    trace_notes=trace_notes,
                )
            )
            continue
        active = [e for e in events if e.sounds_at(record.onset)] if events else []
        line_pitch: str | None = None
        line_ids: tuple[str, ...] = ()
        if active:
            line: tuple[BassEvent, ...] = bass_events_from(active)
            if line:
                line_pitch = line[0].pitch.full_name
                line_ids = tuple(e.event_id for e in line)
        out.append(
            ObservedBass(
                pitch=record.bass,
                source="slice",
                onset=record.onset,
                event_ids=tuple(record.event_ids),
                bass_line_pitch=line_pitch,
                bass_line_event_ids=line_ids,
                trace_notes=trace_notes,
            )
        )
    return tuple(out)


def bass_view_for_window(
    window: AugmentedWindow,
    observed_bass: ObservedBass,
    *,
    written_names: Sequence[str] | None = None,
) -> WindowBassView:
    """Présente basse observée, candidates, endossée et arrivées **distinctement**.

    Les arrivées observées restent celles de ``window`` (``direct`` /
    ``later`` par lecture) : cette vue ne les recopie pas, elle les
    distingue par construction — la basse n'impose aucune racine, et
    l'endossement de graphie (ici, graphie **conventionnelle** des
    hauteurs MIDI nues de la tranche, jamais un fait de source) est
    rapporté séparément, sans arbitrer les candidates.
    """
    candidates = tuple(r.root for r in window.readings)
    endorsed: tuple[int, ...] = ()
    endorsed_by: str | None = None
    if written_names:
        try:
            assessment = assess_spelling(tuple(written_names))
        except ValueError:
            assessment = None
        if assessment is not None:
            endorsed = assessment.endorsed_roots
            endorsed_by = "-".join(assessment.notes)
    if observed_bass.pitch is None:
        hint = (
            "basse inconnue explicite : aucune note grave identifiable "
            "pour cette fenêtre — aucune racine fabriquée, les lectures "
            "candidates restent telles quelles"
        )
    elif observed_bass.pc in candidates:
        hint = (
            "la basse observée appartient aux lectures candidates "
            "(membership seulement) : elle n'impose pas de fondamentale"
        )
    else:
        hint = (
            "la basse observée n'appartient pas aux lectures candidates : "
            "distinction conservée, aucune fondamentale imposée"
        )
    return WindowBassView(
        window_index=window.index,
        collection=window.collection,
        observed_bass=observed_bass,
        candidate_roots=candidates,
        endorsed_roots=endorsed,
        endorsed_by=endorsed_by,
        hint=hint,
    )


@dataclass(frozen=True, slots=True)
class AugmentedMidiReport:
    """Rapport d'inventaire MIDI réel -> fenêtres augmentées H11.

    ``basses`` est aligné sur ``windows`` (vue basse distincte par
    fenêtre) ; ``bass_notes`` est la note de lecture portée par le
    rapport (basse observée ≠ racine endossée ≠ arrivée observée).
    """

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
    basses: tuple[WindowBassView, ...] = ()

    @property
    def has_augmented_window(self) -> bool:
        return bool(self.windows)

    @property
    def bass_notes(self) -> str:
        return (
            "par fenêtre : basse observée (événements actifs de la tranche, "
            "ligne de grave sixfour), lectures candidates de fondamentale, "
            "racine éventuellement endossée par la graphie conventionnelle "
            "et arrivées observées (direct/différée) sont présentées "
            "distinctement ; la basse seule n'impose jamais une fondamentale, "
            "et une basse inconnue reste explicite (aucune racine fabriquée)"
        )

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
            "bass_notes": self.bass_notes,
            "basses": [b.to_dict() for b in self.basses],
            "windows_with_bass": [
                {
                    **w.to_dict(),
                    "observed_bass": b.observed_bass.to_dict(),
                    "candidate_roots": list(b.candidate_roots),
                    "endorsed_roots": list(b.endorsed_roots),
                }
                for w, b in zip(self.windows, self.basses, strict=False)
            ],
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
    # Groupes (déduplication consécutive de analyze_sequence) alignés sur
    # les tranches : même normalisation triee, tranches vides sautées.
    groups: list[tuple[int, ...]] = []
    group_of_slice: list[int] = []
    slice_by_group: dict[int, SliceRecord] = {}
    for record in slices:
        if not record.pitches:
            continue
        normalized = tuple(sorted({p.pc for p in record.pitches}))
        if not groups or groups[-1] != normalized:
            groups.append(normalized)
        group_of_slice.append(len(groups) - 1)
        slice_by_group.setdefault(len(groups) - 1, record)
    observed = observed_basses_from_slices(
        slices,
        tuple(groups),
        events=events,
        group_of_slice=tuple(group_of_slice),
    )
    basses: list[WindowBassView] = []
    for window in windows:
        names: tuple[str, ...] | None = None
        record = slice_by_group.get(window.index)
        if record is not None:
            # Trois noms écrits conventionnels (une par classe, plus grave
            # d'abord) pour l'endossement de graphie conventionnelle —
            # jamais un fait de source (hauteurs MIDI nues).
            by_pc: dict[int, Pitch] = {}
            for pitch in sorted(record.pitches, key=lambda p: (p.midi, p.letter, p.alter)):
                by_pc.setdefault(pitch.pc, pitch)
            if len(by_pc) == 3:
                names = tuple(p.name for _, p in sorted(by_pc.items(), key=lambda kv: kv[1].midi))
        basses.append(
            bass_view_for_window(window, observed[window.index], written_names=names)
        )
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
        basses=tuple(basses),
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
