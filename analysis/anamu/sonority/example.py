"""Parcours de demonstration H01 — chantier 01.

Execute des cas musicaux contrastes a travers la lecture unifiee et produit
un rapport lisible : accords complets, coquilles, accords sans fondamentale,
renversements, basses independantes, notes etrangeres et arpeges.

Usage : ``python -m anamu.sonority`` (ou ``python -m anamu.sonority --json``).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from .models import Attack, Sonority
from .qualities import Quality
from .reading import Lecture, lire, lire_arpege, lire_avec_alternatives

# --------------------------------------------------------------------------- #
# Cas de demonstration
# --------------------------------------------------------------------------- #

#: (titre, touches MIDI, options de lecture)
CASES: tuple[tuple[str, tuple[int, ...], dict[str, Any]], ...] = (
    ("Triade majeure complete (do)", (60, 64, 67), {}),
    ("Septieme de dominante complete (do7)", (60, 64, 67, 70), {}),
    ("Coquille do7 sans quinte", (60, 64, 70), {}),
    ("Coquille sans fondamentale (mi-si bemol)", (64, 70), {"root": 0, "quality": Quality.DOM7}),
    ("Renversement 6 (mi-sol-do)", (64, 67, 72), {}),
    ("Renversement 6/4 (sol-do-mi)", (67, 72, 76), {}),
    ("Basse independante (si-do-mi-sol)", (59, 60, 64, 67), {"root": 0, "quality": Quality.MAJ}),
    ("Note etrangere candidate (do-mi-sol-fa diese)", (60, 64, 67, 66), {"root": 0, "quality": Quality.MAJ}),
    ("Quinte seule / puissance (do-sol)", (60, 67), {}),
    ("Septieme diminuee symetrique (do-mib-solb-la)", (60, 63, 66, 69), {}),
)

#: arpege (titre, attaques, ecart maximal)
ARPEGGIO_CASES: tuple[tuple[str, tuple[Attack, ...], int], ...] = (
    (
        "Arpege de triade majeure (do-mi-sol)",
        (
            Attack(key=60, onset=0, duration=4),
            Attack(key=64, onset=4, duration=4),
            Attack(key=67, onset=8, duration=4),
        ),
        2,
    ),
    (
        "Arpege de coquille do7 (do-mi-si bemol)",
        (
            Attack(key=60, onset=0, duration=4),
            Attack(key=64, onset=5, duration=4),
            Attack(key=70, onset=10, duration=4),
        ),
        3,
    ),
)


@dataclass(frozen=True, slots=True)
class CaseReport:
    """Rapport d'un cas de demonstration."""

    title: str
    keys: tuple[int, ...]
    root: int
    quality: str
    figure: str
    bass_pc: int
    kind: str
    rootless: bool
    incomplete: bool
    foreign_bass: bool
    non_chord_tones: tuple[int, ...]
    missing_core: tuple[int, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "title": self.title,
            "keys": list(self.keys),
            "root": self.root,
            "quality": self.quality,
            "figure": self.figure,
            "bass_pc": self.bass_pc,
            "kind": self.kind,
            "rootless": self.rootless,
            "incomplete": self.incomplete,
            "foreign_bass": self.foreign_bass,
            "non_chord_tones": list(self.non_chord_tones),
            "missing_core": list(self.missing_core),
        }

    def line(self) -> str:
        figure_text = self.figure or ("aucune figure" if self.foreign_bass else "fondamentale")
        parts = [
            f"{self.title}",
            f"  fondamentale={self.root} qualite={self.quality}",
            f"  basse={self.bass_pc} figure={figure_text}",
            f"  etat={self.kind}",
        ]
        if self.rootless:
            parts.append("  sans fondamentale (declaree absente)")
        if self.foreign_bass:
            parts.append("  basse independante (aucune figure)")
        if self.non_chord_tones:
            parts.append(f"  notes etrangeres candidates={list(self.non_chord_tones)}")
        if self.missing_core:
            parts.append(f"  noyau manquant={list(self.missing_core)}")
        return "\n".join(parts)


def _report(title: str, lecture: Lecture) -> CaseReport:
    return CaseReport(
        title=title,
        keys=lecture.sonority.keys,
        root=lecture.root,
        quality=lecture.quality.value,
        figure=lecture.figure,
        bass_pc=lecture.bass_pc,
        kind=lecture.completeness.kind,
        rootless=lecture.rootless,
        incomplete=lecture.incomplete,
        foreign_bass=lecture.foreign_bass,
        non_chord_tones=lecture.non_chord_tones,
        missing_core=lecture.completeness.missing_core,
    )


def walkthrough() -> tuple[CaseReport, ...]:
    """Execute tous les cas de demonstration et retourne les rapports."""
    reports: list[CaseReport] = []
    for title, keys, options in CASES:
        sonority = Sonority.from_keys(keys)
        lecture = lire(sonority, **options)
        reports.append(_report(title, lecture))
    return tuple(reports)


def render() -> str:
    """Rendu textuel du parcours (pour CLI et revue humaine)."""
    lines = ["# Sonorites, fondamentales, renversements et accords incomplets", ""]
    for report in walkthrough():
        lines.append(report.line())
        lines.append("")
    lines.append("## Arpeges")
    lines.append("")
    for title, attacks, max_gap in ARPEGGIO_CASES:
        groups = lire_arpege(attacks, max_gap=max_gap, limit=2)
        lines.append(title)
        for group in groups:
            for lecture in group:
                report = _report(f"  groupe (max_gap={max_gap})", lecture)
                lines.append(report.line())
        lines.append("")
    return "\n".join(lines)


def summary() -> dict[str, int]:
    """Compteurs du parcours : familles de constats couvertes."""
    reports = walkthrough()
    return {
        "cases": len(reports),
        "complete": sum(1 for r in reports if r.kind == "complet"),
        "coquille": sum(1 for r in reports if r.kind == "coquille"),
        "sans_fondamentale": sum(1 for r in reports if r.rootless),
        "basse_independante": sum(1 for r in reports if r.foreign_bass),
        "notes_etrangeres": sum(1 for r in reports if r.non_chord_tones),
        "renversements": sum(1 for r in reports if r.figure in ("6", "6/4", "6/5", "4/3", "4/2")),
    }
