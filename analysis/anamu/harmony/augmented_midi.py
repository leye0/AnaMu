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

Arpèges augmentés (H11.f) : en plus des fenêtres simultanées de
``analyze_sequence``, le rapport liste les **segments arpégiés** qui
accumulent une collection augmentée ``{r, r+4, r+8}`` par attaques
successives non simultanées — jamais quantifiées en accord simultané.
Deux formes, issues des événements produits par l'inventaire MIDI :

- **mélodique** : dans un même flux piste/canal, des attaques groupées
  par temps distinct (une classe de hauteur par temps) dont les classes
  accumulées complètent exactement la collection ; le segment se clos
  dès la collection complète, l'ordre et les temps d'attaque sont
  conservés tels quels ;
- **basse** : segments ``arpeggio_segments`` de ``anamu.sixfour`` dont la
  triade exacte est augmentée et dont la basse parcourt les trois
  membres (chaque tranche porte alors déjà la collection complète).

Chaque segment rapporte fichier, ordre des notes, temps d'attaque
(ticks), lectures candidates de la collection accumulée (les trois
fondamentales, avec destinations — issues de la fenêtre simultanée
correspondante du fichier quand elle existe, sinon calculées sur la
seule collection, sans arrivée observée inventée) et le drapeau
``simultaneous`` : la collection a-t-elle aussi été assemblée
simultanément dans une tranche du fichier ? Les collections **jamais**
rassemblées simultanément restent ainsi distinguées des fenêtres
simultanées de ``analyze_sequence`` ; un segment simultané n'est pas
fusionné avec sa fenêtre. ``inventory_midi_arpeggios`` documente le
zéro fichier par fichier sur un inventaire borné.
"""

from __future__ import annotations

import argparse
import json
from collections.abc import Sequence
from dataclasses import dataclass
from enum import Enum
from fractions import Fraction
from pathlib import Path

from anamu.harmony.augmented import (
    AugmentedWindow,
    Destination,
    ReadingAnalysis,
    analyze_sequence,
    destination_options,
    reading_roots,
)
from anamu.sixfour.bass import arpeggio_segments
from anamu.sixfour.events import NoteEvent, SliceRecord, build_slices
from anamu.sixfour.figures import TriadQuality
from anamu.sixfour.witness_midi import CONVENTION_SPELLING, conventional_pitch

__all__ = [
    "AugmentedArpeggioSegment",
    "AugmentedMidiError",
    "AugmentedMidiReport",
    "AugmentedMidiStatus",
    "analyze_midi_file",
    "analyze_midi_notes",
    "arpeggiated_augmented_segments",
    "collections_from_slices",
    "inventory_midi_arpeggios",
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
class AugmentedArpeggioSegment:
    """Segment arpégié accumulant une collection augmentée par attaques.

    ``form`` vaut ``"melodic"`` (flux piste/canal, attaques à des temps
    distincts, collection jamais nécessairement simultanée) ou ``"bass"``
    (segment ``arpeggio_segments`` sur triade exacte augmentée, basse
    parcourant les trois membres). ``notes``/``onsets`` conservent
    l'ordre et les temps d'attaque observés (ticks) ; ``collection`` est
    la collection accumulée complète ; ``readings`` porte les lectures
    candidates (trois fondamentales, destinations comprises) ;
    ``simultaneous`` dit si cette collection a aussi été assemblée
    simultanément dans une tranche du fichier (drapeau de distinction,
    jamais une fusion avec la fenêtre ``analyze_sequence``).
    """

    form: str
    path: str
    stream: str
    collection: tuple[int, ...]
    notes: tuple[str, ...]
    pcs: tuple[int, ...]
    onsets: tuple[Fraction, ...]
    event_ids: tuple[str, ...]
    readings: tuple[ReadingAnalysis, ...]
    simultaneous: bool

    @property
    def roots(self) -> tuple[int, ...]:
        return tuple(r.root for r in self.readings)

    def to_dict(self) -> dict[str, object]:
        return {
            "form": self.form,
            "path": self.path,
            "stream": self.stream,
            "collection": list(self.collection),
            "notes": list(self.notes),
            "pcs": list(self.pcs),
            "onsets": [str(o) for o in self.onsets],
            "event_ids": list(self.event_ids),
            "readings": [r.to_dict() for r in self.readings],
            "simultaneous": self.simultaneous,
        }


def _collection_readings(
    collection: tuple[int, ...],
    windows: Sequence[AugmentedWindow],
) -> tuple[ReadingAnalysis, ...]:
    """Lectures candidates de la collection accumulée, sans arrivée inventée.

    Réutilise la fenêtre simultanée du fichier quand elle existe (ses
    arrivées observées restent celles de la lecture simultanée) ; sinon,
    calcule les lectures et destinations sur la seule collection —
    aucune arrivée n'est fabriquée pour un arpège jamais simultané.
    """
    for window in windows:
        if tuple(sorted(window.collection)) == tuple(sorted(collection)):
            return window.readings
    return tuple(
        ReadingAnalysis(
            root=root,
            destinations=destination_options(root),
            direct=(),
            later=(),
        )
        for root in reading_roots(collection)
    )


def _simultaneous_collections(
    slices: Sequence[SliceRecord],
) -> frozenset[tuple[int, ...]]:
    return frozenset(
        tuple(sorted(rec.slice.pcs)) for rec in slices if rec.slice.pcs
    )


def arpeggiated_augmented_segments(
    events: Sequence[NoteEvent],
    slices: Sequence[SliceRecord],
    *,
    path: str = "",
    windows: Sequence[AugmentedWindow] = (),
) -> tuple[AugmentedArpeggioSegment, ...]:
    """Segments arpégiés accumulant ``{r, r+4, r+8}`` (H11.f, deux formes).

    Forme mélodique : par flux piste/canal (``voice``), attaques groupées
    par temps distinct portant une seule classe de hauteur ; les classes
    s'accumulent tant qu'elles restent dans une même collection
    augmentée et le segment se clos dès les trois classes réunies.
    Aucune attaque non simultanée n'est quantifiée en accord simultané.

    Forme basse : segments ``arpeggio_segments`` (``anamu.sixfour``) de
    triade exacte augmentée dont la basse parcourt les trois membres.

    démêle. Les segments entre formes ne sont pas fusionnés : chacun
    garde sa forme, son ordre et ses temps d'attaque.
    """
    simultaneous = _simultaneous_collections(slices)
    out: list[AugmentedArpeggioSegment] = []

    # --- Forme mélodique : accumulation par flux, temps distincts ------- #
    by_stream: dict[str, list[NoteEvent]] = {}
    for event in events:
        by_stream.setdefault(event.voice, []).append(event)
    melodic: list[AugmentedArpeggioSegment] = []
    for stream in sorted(by_stream):
        ordered = sorted(
            by_stream[stream], key=lambda e: (e.onset, e.pitch.midi)
        )
        # Grouper par temps d'attaque distinct.
        groups: list[tuple[Fraction, list[NoteEvent]]] = []
        for event in ordered:
            if groups and groups[-1][0] == event.onset:
                groups[-1][1].append(event)
            else:
                groups.append((event.onset, [event]))
        run: list[NoteEvent] = []
        collection: frozenset[int] | None = None
        accumulated: set[int] = set()

        def flush_melodic() -> None:
            nonlocal run, collection, accumulated
            if collection is not None and accumulated == set(collection):
                coll = tuple(sorted(collection))
                melodic.append(
                    AugmentedArpeggioSegment(
                        form="melodic",
                        path=path,
                        stream=stream,
                        collection=coll,
                        notes=tuple(e.pitch.full_name for e in run),
                        pcs=tuple(e.pitch.pc for e in run),
                        onsets=tuple(e.onset for e in run),
                        event_ids=tuple(e.event_id for e in run),
                        readings=_collection_readings(coll, windows),
                        simultaneous=coll in simultaneous,
                    )
                )
            run = []
            collection = None
            accumulated = set()

        for onset, group in groups:
            pcs = {e.pitch.pc for e in group}
            if len(pcs) != 1:
                flush_melodic()
                continue
            pc = next(iter(pcs))
            candidate = frozenset({pc, (pc + 4) % 12, (pc + 8) % 12})
            if collection is None:
                collection = candidate
                run = [group[0]]
                accumulated = {pc}
            elif pc in collection:
                run.append(group[0])
                accumulated.add(pc)
            else:
                flush_melodic()
                collection = candidate
                run = [group[0]]
                accumulated = {pc}
            if collection is not None and accumulated == set(collection):
                flush_melodic()
        flush_melodic()
    out.extend(melodic)

    # --- Forme basse : arpeggio_segments sur triade exacte augmentée ---- #
    for segment in arpeggio_segments(slices):
        if segment.triad.quality is not TriadQuality.AUGMENTED:
            continue
        pcs = tuple(p.pc for p in segment.bass_pitches)
        if set(pcs) != set(segment.triad.member_pcs) or len(set(pcs)) != 3:
            continue
        coll = tuple(sorted(segment.triad.member_pcs))
        out.append(
            AugmentedArpeggioSegment(
                form="bass",
                path=path,
                stream="bass",
                collection=coll,
                notes=tuple(p.full_name for p in segment.bass_pitches),
                pcs=pcs,
                onsets=tuple(segment.onsets),
                event_ids=(),
                readings=_collection_readings(coll, windows),
                simultaneous=coll in simultaneous,
            )
        )
    out.sort(key=lambda s: (s.onsets[0] if s.onsets else Fraction(0), s.form))
    return tuple(out)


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
    arpeggio_segments: tuple[AugmentedArpeggioSegment, ...] = ()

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
            "arpeggio_segments": [s.to_dict() for s in self.arpeggio_segments],
            "arpeggio_count": len(self.arpeggio_segments),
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
    arpeggios = arpeggiated_augmented_segments(
        events, slices, path=path, windows=windows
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
        arpeggio_segments=arpeggios,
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


def inventory_midi_arpeggios(
    paths: Sequence[str | Path],
) -> dict[str, object]:
    """Inventaire borné des arpèges augmentés, fichier par fichier (H11.f).

    Pour chaque fichier : statut, nombre de fenêtres simultanées
    (``analyze_sequence``) et nombre de segments arpégiés, avec le détail
    des segments (forme, collection, ordre des notes, temps d'attaque,
    lectures candidates, drapeau ``simultaneous``). Un fichier sans
    arpège augmenté y figure avec ``arpeggio_count == 0`` — le zéro est
    documenté fichier par fichier, jamais omis.
    """
    files: list[dict[str, object]] = []
    total_segments = 0
    for raw in paths:
        report = analyze_midi_file(raw)
        total_segments += len(report.arpeggio_segments)
        files.append(
            {
                "path": report.path,
                "status": report.status.value,
                "window_count": len(report.windows),
                "arpeggio_count": len(report.arpeggio_segments),
                "arpeggio_segments": [
                    s.to_dict() for s in report.arpeggio_segments
                ],
                "errors": list(report.errors),
            }
        )
    return {
        "files_searched": [str(p) for p in paths],
        "file_count": len(files),
        "total_arpeggio_segments": total_segments,
        "files": files,
        "note": (
            "arpèges augmentés H11.f : segments mélodiques (flux piste/canal, "
            "attaques à temps distincts) et segments de basse "
            "(arpeggio_segments, triade exacte augmentée) accumulant "
            "{r, r+4, r+8} sans quantification en accord simultané ; "
            "simultaneous=True = collection aussi assemblée dans une "
            "tranche du fichier (fenêtre analyze_sequence distincte, "
            "jamais fusionnée) ; arpeggio_count=0 documente l'absence "
            "fichier par fichier"
        ),
    }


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
