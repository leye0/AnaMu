"""Concordance MIDI / écrit sur les deux œuvres à double média — H07.

Vérifie que la route sonante (MIDI) et la route écrite (MusicXML)
décrivent les mêmes événements de CM-211 et MTE-1221, sans confondre
hauteur de concert et graphie ni attribuer de graphie aux témoins sans
partition.

Comparaison bornée et déclarée : les deux flux d'événements sont
alignés **uniquement** sur le tuple (attaque, durée, hauteur de
concert = numéro MIDI), en fractions de noire déclarée des deux côtés
(MIDI : ticks/PPQ ; MusicXML : divisions). Aucune voix n'est utilisée
pour l'alignement ni certifiée, aucun texte de fonction ni cadence
n'est déduit. Les événements sans correspondance exacte restent
listés comme non appariés — aucun alignement forcé.

Statuts de graphie, jamais confondus :

- ``source`` : graphie lue dans la partition (step/alter/octave
  MusicXML), conservée à côté de la hauteur de concert ;
- ``convention`` : graphie dérivée d'une hauteur MIDI nue par la
  convention explicite de ``witness_midi`` (étendue diésée naturelle) ;
- ``absent`` : témoin sans partition vérifiée (Rameau 3, 12, 35) —
  aucune graphie attribuée, seul le numéro de concert est rapporté.

Une différence de graphie à hauteur de concert égale (paire
enharmonique) enrichit le rapport sans invalider l'identité sonante :
la concordance se juge sur le tuple sonant, la graphie est rapportée
à côté.

Module pur : les fonctions pures ne lisent aucun fichier. Seul
``main`` touche le système : il lit les deux MIDI et les deux
MusicXML du chantier 7 (disque ou ``git show origin/main:…``, lecture
seule, empreintes vérifiées) et les trois MIDI Rameau comme contre-cas
de statut, puis imprime le rapport.

Exécution bornée : ``python -m anamu.sixfour.concordance [--json]``.
"""

from __future__ import annotations

import argparse
import subprocess
from dataclasses import dataclass
from fractions import Fraction
from typing import Sequence

from .events import NoteEvent
from .pitch import Pitch, enharmonic_pair
from .witness_midi import (
    CONVENTION_SPELLING,
    EXPECTED_BLOB_SHA,
    inventory_witness,
)
from .witness_musicxml import read_witness

__all__ = [
    "ABSENT_SPELLING",
    "CONVENTION_SPELLING",
    "DOUBLE_MEDIA_PAIRS",
    "SOURCE_SPELLING",
    "WRITTEN_PATHS",
    "AbsentSpellingReport",
    "ConcordancePair",
    "ConcordanceReport",
    "ConcordanceError",
    "UnmatchedEvent",
    "absent_spelling_report",
    "compare_streams",
    "main",
    "sounding_tuple",
]

#: Graphie lue dans la partition source (step/alter/octave MusicXML).
SOURCE_SPELLING = "source"

#: Aucune graphie : témoin sans partition vérifiée (jamais inventée).
ABSENT_SPELLING = "absent"

#: (nom court, chemin MIDI, chemin MusicXML) des œuvres à double média.
DOUBLE_MEDIA_PAIRS: tuple[tuple[str, str, str], ...] = (
    (
        "CM-211",
        "docs/courses/berklee/CM-211/six-quartes-trois-fonctions.mid",
        "docs/courses/berklee/CM-211/partition-six-quartes-trois-fonctions.musicxml",
    ),
    (
        "MTE-1221",
        "docs/courses/udem/MTE-1221/meme-touche-fa-diese-sol-bemol.mid",
        "docs/courses/udem/MTE-1221/partition-meme-touche-fa-diese-sol-bemol.musicxml",
    ),
)

#: Chemins MusicXML des partitions témoins (route écrite).
WRITTEN_PATHS: dict[str, str] = {name: written for name, _midi, written in DOUBLE_MEDIA_PAIRS}

#: (nom court, chemin MIDI) des témoins sans partition vérifiée.
RAMEAU_PATHS: tuple[tuple[str, str], ...] = (
    ("Rameau-12", "corpus/opera/items/mutopia-1035-lesFetesDeRamire-12/score.mid"),
    ("Rameau-3", "corpus/opera/items/mutopia-1035-lesFetesDeRamire-3/score.mid"),
    ("Rameau-35", "corpus/opera/items/mutopia-1035-lesFetesDeRamire-35/score.mid"),
)

#: Alignement déclaré : jamais la voix, jamais la fonction.
ALIGNMENT_KEYS: tuple[str, ...] = ("onset", "duration", "concert_midi")


class ConcordanceError(ValueError):
    """Témoin illisible ou empreinte divergente pendant la confrontation."""


def sounding_tuple(event: NoteEvent) -> tuple[Fraction, Fraction, int]:
    """Tuple sonant d'un événement : (attaque, durée, hauteur de concert)."""
    return (event.onset, event.duration, event.pitch.midi)


@dataclass(frozen=True, slots=True)
class ConcordancePair:
    """Paire appariée sur le tuple sonant, graphies rapportées à côté."""

    onset: Fraction
    duration: Fraction
    concert_midi: int
    written_spelling: Pitch | None
    written_status: str
    midi_spelling: Pitch | None
    midi_status: str

    @property
    def spelling_relation(self) -> str:
        if self.written_spelling is None or self.midi_spelling is None:
            return "non_renseignee"
        if self.written_spelling == self.midi_spelling:
            return "identique"
        if enharmonic_pair(self.written_spelling, self.midi_spelling):
            return "enharmonique"
        return "differente"

    def as_dict(self) -> dict:
        return {
            "onset": str(self.onset),
            "duration": str(self.duration),
            "concert_midi": self.concert_midi,
            "written_spelling": (
                self.written_spelling.full_name if self.written_spelling else None
            ),
            "written_spelling_status": self.written_status,
            "midi_conventional_spelling": (
                self.midi_spelling.full_name if self.midi_spelling else None
            ),
            "midi_spelling_status": self.midi_status,
            "spelling_relation": self.spelling_relation,
        }


@dataclass(frozen=True, slots=True)
class UnmatchedEvent:
    """Événement sans correspondance exacte (jamais aligné de force)."""

    side: str  # "midi" | "written"
    onset: Fraction
    duration: Fraction
    concert_midi: int
    spelling: Pitch | None
    spelling_status: str

    def as_dict(self) -> dict:
        return {
            "side": self.side,
            "onset": str(self.onset),
            "duration": str(self.duration),
            "concert_midi": self.concert_midi,
            "spelling": self.spelling.full_name if self.spelling else None,
            "spelling_status": self.spelling_status,
        }


@dataclass(frozen=True, slots=True)
class ConcordanceReport:
    """Rapport de concordance d'une œuvre à double média."""

    name: str
    pairs: tuple[ConcordancePair, ...]
    only_midi: tuple[UnmatchedEvent, ...]
    only_written: tuple[UnmatchedEvent, ...]
    midi_count: int
    written_count: int
    written_status: str = SOURCE_SPELLING
    midi_status: str = CONVENTION_SPELLING

    @property
    def concordant_count(self) -> int:
        return len(self.pairs)

    @property
    def identical_spelling_count(self) -> int:
        return sum(1 for p in self.pairs if p.spelling_relation == "identique")

    @property
    def enharmonic_spelling_count(self) -> int:
        return sum(1 for p in self.pairs if p.spelling_relation == "enharmonique")

    @property
    def exact_sounding(self) -> bool:
        return not self.only_midi and not self.only_written

    def as_dict(self) -> dict:
        return {
            "name": self.name,
            "alignment_keys": list(ALIGNMENT_KEYS),
            "midi_count": self.midi_count,
            "written_count": self.written_count,
            "concordant_tuples": self.concordant_count,
            "only_midi_count": len(self.only_midi),
            "only_written_count": len(self.only_written),
            "exact_sounding_concordance": self.exact_sounding,
            "written_spelling_status": self.written_status,
            "midi_spelling_status": self.midi_status,
            "spelling_identical_count": self.identical_spelling_count,
            "spelling_enharmonic_count": self.enharmonic_spelling_count,
            "pairs": [p.as_dict() for p in self.pairs],
            "only_midi": [u.as_dict() for u in self.only_midi],
            "only_written": [u.as_dict() for u in self.only_written],
            "voice_certified": False,
            "function_text": None,
            "cadence": None,
        }


@dataclass(frozen=True, slots=True)
class AbsentSpellingReport:
    """Contre-cas de statut : témoin sans partition, graphie absente.

    Seuls attaque, durée et numéro de concert sont rapportés ; aucune
    graphie n'est attribuée (ni source, ni convention présentée comme
    fait). Les ``Pitch`` internes des événements MIDI ne sont jamais
    sérialisées ici.
    """

    name: str
    entries: tuple[dict, ...]
    spelling_status: str = ABSENT_SPELLING

    @property
    def attributed_spellings(self) -> int:
        return 0

    @property
    def count(self) -> int:
        return len(self.entries)

    def as_dict(self) -> dict:
        return {
            "name": self.name,
            "spelling_status": self.spelling_status,
            "attributed_spellings": self.attributed_spellings,
            "event_count": self.count,
            "entries": list(self.entries),
        }


def _group_by_tuple(
    events: Sequence[NoteEvent],
) -> dict[tuple[Fraction, Fraction, int], list[NoteEvent]]:
    groups: dict[tuple[Fraction, Fraction, int], list[NoteEvent]] = {}
    for event in events:
        groups.setdefault(sounding_tuple(event), []).append(event)
    for group in groups.values():
        group.sort(key=lambda e: (e.pitch.letter, e.pitch.alter, e.pitch.octave))
    return groups


def compare_streams(
    midi_events: Sequence[NoteEvent],
    written_events: Sequence[NoteEvent],
    *,
    name: str = "",
    midi_status: str = CONVENTION_SPELLING,
    written_status: str = SOURCE_SPELLING,
) -> ConcordanceReport:
    """Compare deux flux sur (attaque, durée, hauteur de concert), un à un.

    Appariement exact avec multiplicités : pour chaque tuple sonant,
    les événements des deux côtés sont appariés dans l'ordre déclaré
    (graphie triée) ; tout excédent d'un côté est rapporté non apparié,
    jamais aligné sur un tuple différent. La voix n'intervient ni dans
    la clé ni dans le résultat.
    """
    midi_groups = _group_by_tuple(midi_events)
    written_groups = _group_by_tuple(written_events)
    pairs: list[ConcordancePair] = []
    only_midi: list[UnmatchedEvent] = []
    only_written: list[UnmatchedEvent] = []
    for key in sorted(set(midi_groups) | set(written_groups)):
        onset, duration, concert_midi = key
        midi_group = midi_groups.get(key, [])
        written_group = written_groups.get(key, [])
        for midi_event, written_event in zip(midi_group, written_group):
            pairs.append(
                ConcordancePair(
                    onset=onset,
                    duration=duration,
                    concert_midi=concert_midi,
                    written_spelling=written_event.pitch,
                    written_status=written_status,
                    midi_spelling=midi_event.pitch,
                    midi_status=midi_status,
                )
            )
        for event in midi_group[len(written_group) :]:
            only_midi.append(
                UnmatchedEvent("midi", onset, duration, concert_midi, event.pitch, midi_status)
            )
        for event in written_group[len(midi_group) :]:
            only_written.append(
                UnmatchedEvent(
                    "written", onset, duration, concert_midi, event.pitch, written_status
                )
            )
    pairs.sort(key=lambda p: (p.onset, p.duration, p.concert_midi))
    return ConcordanceReport(
        name=name,
        pairs=tuple(pairs),
        only_midi=tuple(only_midi),
        only_written=tuple(only_written),
        midi_count=len(midi_events),
        written_count=len(written_events),
        written_status=written_status,
        midi_status=midi_status,
    )


def absent_spelling_report(
    name: str, midi_events: Sequence[NoteEvent]
) -> AbsentSpellingReport:
    """Rapport sans partition : attaque/durée/concert seuls, graphie absente.

    La graphie conventionnelle interne des ``NoteEvent`` MIDI n'est pas
    rapportée : elle ne deviendrait pas un fait de source par copie.
    """
    entries = tuple(
        {
            "onset": str(e.onset),
            "duration": str(e.duration),
            "concert_midi": e.pitch.midi,
            "spelling": None,
            "spelling_status": ABSENT_SPELLING,
        }
        for e in sorted(midi_events, key=lambda ev: (ev.onset, ev.duration, ev.pitch.midi))
    )
    return AbsentSpellingReport(name=name, entries=entries)


def _git_midi_events(name: str, path: str) -> tuple[NoteEvent, ...]:
    """Événements MIDI d'un témoin (lecture seule via git, empreinte vérifiée)."""
    try:
        data = subprocess.check_output(
            ["git", "show", f"origin/main:{path}"], stderr=subprocess.DEVNULL
        )
    except subprocess.CalledProcessError as exc:
        raise ConcordanceError(f"témoin MIDI illisible via git show: {path}") from exc
    import hashlib

    sha = hashlib.sha1(b"blob %d\x00" % len(data) + data).hexdigest()
    expected = EXPECTED_BLOB_SHA.get(path)
    if expected is not None and sha != expected:
        raise ConcordanceError(f"empreinte blob inattendue pour {path}: {sha} != {expected}")
    return inventory_witness(name, path, data, sha).events


def build_report() -> dict:
    """Confrontation réelle des quatre routes + contre-cas Rameau."""
    written_report = read_witness()
    written_by_source = {p.source: p for p in written_report.partitions}
    reports: list[ConcordanceReport] = []
    for name, midi_path, written_path in DOUBLE_MEDIA_PAIRS:
        midi_events = _git_midi_events(name, midi_path)
        partition = written_by_source.get(written_path)
        if partition is None:
            raise ConcordanceError(f"partition écrite absente du rapport: {written_path}")
        reports.append(
            compare_streams(midi_events, partition.events(), name=name)
        )
    rameau = [
        absent_spelling_report(name, _git_midi_events(name, path))
        for name, path in RAMEAU_PATHS
    ]
    return {
        "schema": "anamu.sixfour.concordance/1",
        "alignment_keys": list(ALIGNMENT_KEYS),
        "alignment_note": (
            "attaque, durée et hauteur de concert uniquement ; voix non "
            "utilisée ni certifiée ; aucun texte de fonction ni cadence déduit"
        ),
        "spelling_statuses": {
            "source": "graphie lue dans la partition MusicXML (step/alter/octave)",
            "convention": (
                "graphie dérivée d'une hauteur MIDI nue par convention explicite "
                "(étendue diésée naturelle), jamais un fait de source"
            ),
            "absent": "aucune graphie attribuée (témoin sans partition vérifiée)",
        },
        "works": [r.as_dict() for r in reports],
        "totals": {
            "concordant_tuples": sum(r.concordant_count for r in reports),
            "midi_tuples": sum(r.midi_count for r in reports),
            "written_tuples": sum(r.written_count for r in reports),
            "only_midi": sum(len(r.only_midi) for r in reports),
            "only_written": sum(len(r.only_written) for r in reports),
            "spelling_identical": sum(r.identical_spelling_count for r in reports),
            "spelling_enharmonic": sum(r.enharmonic_spelling_count for r in reports),
        },
        "rameau_absent_countercases": [r.as_dict() for r in rameau],
    }


def main(argv: list[str] | None = None) -> int:
    """Point d'entrée borné : ``python -m anamu.sixfour.concordance``."""
    parser = argparse.ArgumentParser(
        description="Concordance MIDI/écrit H07 sur CM-211 et MTE-1221 (lecture seule)"
    )
    parser.add_argument("--json", action="store_true", help="rapport JSON complet")
    args = parser.parse_args(argv)
    report = build_report()
    if args.json:
        import json

        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print("# H07 — concordance MIDI / écrit (CM-211, MTE-1221)")
        print("alignement déclaré : attaque, durée, hauteur de concert (voix non certifiée)")
        for work in report["works"]:
            print(
                f"- {work['name']} : {work['concordant_tuples']} tuples concordants "
                f"sur {work['midi_count']} MIDI / {work['written_count']} écrits ; "
                f"non appariés MIDI {work['only_midi_count']}, écrits {work['only_written_count']} ; "
                f"graphies identiques {work['spelling_identical_count']}, "
                f"enharmoniques {work['spelling_enharmonic_count']} "
                f"(source côté écrit, convention côté MIDI)"
            )
        t = report["totals"]
        print(
            f"Total : {t['concordant_tuples']} tuples concordants ; "
            f"graphies source conservées à côté des hauteurs de concert"
        )
        for countercase in report["rameau_absent_countercases"]:
            print(
                f"- {countercase['name']} : statut absent — "
                f"{countercase['event_count']} événements de concert, "
                f"graphies attribuées : {countercase['attributed_spellings']}"
            )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
