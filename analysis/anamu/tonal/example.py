"""Exemple de parcours complet : fonctions tonales, degrés et contexte de tonalité.

Une petite œuvre ternaire (C majeur → G majeur → retour) est analysée sans
chiffrage prématuré : les centres concurrents restent visibles, les régions et
pivots ne sont déclarés que lorsqu'ils sont observés, et les moments indécis
sont rendus tels quels.

Exécution locale :

    python -m anamu.tonal
    python -m anamu.tonal --json
    python -m anamu.tonal --borrowings
    python -m anamu.tonal --borrowings --json

Le mode ``--borrowings`` (H09) rejoue les fenêtres d'emprunt déjà attestées
dans les tests de ``borrowing`` via ``analyze_borrowings`` : aucune logique de
classification n'est ajoutée ici, et le parcours par défaut (``walkthrough``,
``WORK_PROGRESSION``, 19 accords) reste inchangé.

Le module reste pur (aucune écriture, aucun réseau) : `main` se contente
d'imprimer le rapport rendu par `render`.
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import dataclass
from typing import Any

from .borrowing import BorrowingReport, analyze_borrowings
from .chords import parse_chord
from .context import WorkAnalysis, analyze_work, center_name
from .function import DegreeReading, is_cadence, read_chord_all

__all__ = [
    "BORROWING_EXAMPLES",
    "BorrowingsReport",
    "SECTION_LABELS",
    "WORK_PROGRESSION",
    "WalkthroughReport",
    "borrowings_walkthrough",
    "main",
    "render",
    "render_borrowings",
    "walkthrough",
]

#: Forme ternaire : A en do majeur, B en sol majeur, retour A.
WORK_PROGRESSION: tuple[str, ...] = (
    "C",
    "Am",
    "F",
    "G7",
    "C",
    "Am",
    "Dm",
    "G7",
    "C",
    "G",
    "Em",
    "C",
    "G",
    "D7",
    "G",
    "C",
    "F",
    "G7",
    "C",
)

#: Bornes des sections (index de trame de début, libellé).
SECTION_LABELS: tuple[tuple[int, str], ...] = (
    (0, "A — exposition en do majeur"),
    (9, "B — digression en sol majeur"),
    (15, "A' — retour et cadence finale"),
)

#: Fenêtres d'emprunt déjà attestées dans les tests (H09) : (libellé,
#: progression, tonique_pc déclarée ou None, mode déclaré ou None). Le centre
#: n'est déclaré que pour les trois premières ; C–G reste sans centre imposé.
BORROWING_EXAMPLES: tuple[tuple[str, tuple[str, ...], int | None, str | None], ...] = (
    ("iv emprunté (C–Fm–G7–C)", ("C", "Fm", "G7", "C"), 0, "major"),
    ("bVI et V/V appliquée (C–Ab–D–G–C)", ("C", "Ab", "D", "G", "C"), 0, "major"),
    (
        "mineur sans emprunt fabriqué (Cm–Ab–G7–Cm)",
        ("Cm", "Ab", "G7", "Cm"),
        0,
        "natural_minor",
    ),
    ("contexte indécis, sans centre imposé (C–G)", ("C", "G"), None, None),
)


@dataclass(frozen=True, slots=True)
class JunctionReading:
    """Lectures concurrentes d'une trame de jonction entre deux centres."""

    index: int
    chord: str
    readings: tuple[DegreeReading, ...]

    def as_dict(self) -> dict[str, Any]:
        return {
            "index": self.index,
            "chord": self.chord,
            "readings": [
                {
                    "center": reading.center_name,
                    "label": reading.label,
                    "function": reading.function_name,
                    "status": reading.status,
                }
                for reading in self.readings
            ],
        }


@dataclass(frozen=True, slots=True)
class WalkthroughReport:
    """Rapport du parcours : trames, régions, pivots, hiérarchie et jonctions."""

    chords: tuple[str, ...]
    analysis: WorkAnalysis
    junctions: tuple[JunctionReading, ...]
    closing_cadence: bool
    unresolved_frames: tuple[int, ...]

    def as_dict(self) -> dict[str, Any]:
        return {
            "chords": list(self.chords),
            "analysis": self.analysis.as_dict(),
            "junctions": [junction.as_dict() for junction in self.junctions],
            "closing_cadence": self.closing_cadence,
            "unresolved_frames": list(self.unresolved_frames),
        }


def _junctions(analysis: WorkAnalysis, chords: tuple[str, ...]) -> tuple[JunctionReading, ...]:
    """Trames de pivot observées : même accord lu dans les deux centres de part et d'autre."""
    found: list[JunctionReading] = []
    for pivot in analysis.pivots:
        if pivot.frame_index is None:
            continue
        index = pivot.frame_index
        chord = parse_chord(chords[index])
        readings = tuple(
            read_chord_all(chord, center[0], center[1])[0] for center in pivot.centers
        )
        found.append(JunctionReading(index=index, chord=chords[index], readings=readings))
    return tuple(found)


def _closing_cadence(analysis: WorkAnalysis, chords: tuple[str, ...]) -> bool:
    """Vrai si la dernière trame ferme une cadence pour le centre de la dernière région."""
    if not chords or not analysis.regions:
        return False
    last = analysis.regions[-1]
    if last.center is None or len(chords) < 2:
        return False
    previous = read_chord_all(parse_chord(chords[-2]), last.center[0], last.center[1])[0]
    current = read_chord_all(parse_chord(chords[-1]), last.center[0], last.center[1])[0]
    return is_cadence(previous, current)


def walkthrough(progression: tuple[str, ...] | list[str] | None = None) -> WalkthroughReport:
    """Parcours d'une progression complète : contexte, régions, pivots, lectures."""
    source = tuple(progression) if progression is not None else WORK_PROGRESSION
    chords: tuple[str, ...] = tuple(str(parse_chord(item)) for item in source)
    analysis = analyze_work(chords)
    unresolved = tuple(
        frame.index for frame in analysis.frames if analysis.center_at(frame.index) is None
    )
    return WalkthroughReport(
        chords=chords,
        analysis=analysis,
        junctions=_junctions(analysis, chords),
        closing_cadence=_closing_cadence(analysis, chords),
        unresolved_frames=unresolved,
    )


def render(report: WalkthroughReport) -> str:
    """Rendu lisible du parcours (aucun chiffrage forcé : les « — » sont voulus)."""
    analysis = report.analysis
    lines: list[str] = []
    lines.append(f"Parcours tonal — {len(report.chords)} accords, fenêtre {analysis.window}")
    lines.append("=" * 60)
    lines.append("")
    lines.append("Trame  Accords   Centre de région   État de trame")
    lines.append("-" * 60)
    for frame in analysis.frames:
        chords = " ".join(str(chord) for chord in frame.chords)
        region_center = analysis.center_at(frame.index)
        center = "—" if region_center is None else center_name(*region_center)
        lines.append(f"{frame.index:>5}  {chords:<9} {center:<17} {frame.status}")
    lines.append("")
    lines.append("Régions")
    lines.append("-" * 60)
    for region in analysis.regions:
        concurrent = ", ".join(center_name(pc, mode) for pc, mode in region.concurrent)
        suffix = f"  (concurrent : {concurrent})" if concurrent else ""
        lines.append(
            f"[{region.start:>2}-{region.end:<2})  {region.label:<20} {region.status}{suffix}"
        )
    lines.append("")
    lines.append("Pivots")
    lines.append("-" * 60)
    if not analysis.pivots:
        lines.append("  aucun pivot observé")
    for pivot in analysis.pivots:
        if pivot.frame_index is None:
            lines.append(f"  {pivot.labels[0]} ↔ {pivot.labels[1]} : {pivot.status}")
        else:
            evidence = ", ".join(pivot.evidence)
            lines.append(
                f"  trame {pivot.frame_index} ({evidence}) : "
                f"{pivot.labels[0]} ↔ {pivot.labels[1]} — {pivot.status}"
            )
    lines.append("")
    lines.append("Lectures concurrentes aux jonctions")
    lines.append("-" * 60)
    if not report.junctions:
        lines.append("  aucune jonction observée")
    for junction in report.junctions:
        lines.append(f"  trame {junction.index} ({junction.chord})")
        for reading in junction.readings:
            lines.append(
                f"    {reading.center_name:<20} {reading.label:<8} "
                f"{reading.function_name:<12} {reading.status}"
            )
    lines.append("")
    lines.append("Hiérarchie globale")
    lines.append("-" * 60)
    for rank, score in enumerate(analysis.hierarchy[:5], start=1):
        lines.append(
            f"  {rank}. {score.name:<20} score={score.score}  "
            f"observés={score.observed}/{score.total}  cadences={score.cadences}"
        )
    lines.append("")
    lines.append("Ce que le parcours ne tranche pas")
    lines.append("-" * 60)
    lines.append(
        f"  trames indécises : {', '.join(str(i) for i in report.unresolved_frames) or 'aucune'}"
    )
    lines.append(
        f"  cadence finale observée : {'oui' if report.closing_cadence else 'non'}"
    )
    lines.append(
        "  les centres concurrents restent listés : aucun degré n'est fabriqué "
        "hors collection pour forcer un chiffrage."
    )
    lines.append("")
    if tuple(report.chords) == WORK_PROGRESSION:
        lines.append("Sections de l'exemple")
        lines.append("-" * 60)
        for position, (start, name) in enumerate(SECTION_LABELS):
            end = (
                SECTION_LABELS[position + 1][0]
                if position + 1 < len(SECTION_LABELS)
                else len(report.chords)
            )
            lines.append(f"  trames {start}-{end - 1} : {name}")
    return "\n".join(lines)


@dataclass(frozen=True, slots=True)
class BorrowingsReport:
    """Rapport du mode emprunts : un ``BorrowingReport`` par progression d'exemple."""

    reports: tuple[BorrowingReport, ...]

    def as_dict(self) -> dict[str, Any]:
        counts: dict[str, int] = {}
        for report in self.reports:
            for phenomenon, amount in report.counts().items():
                counts[phenomenon] = counts.get(phenomenon, 0) + amount
        return {
            "examples": [
                {
                    "label": label,
                    "chords": list(progression),
                    "report": report.as_dict(),
                }
                for (label, progression, _tonic, _mode), report in zip(
                    BORROWING_EXAMPLES, self.reports, strict=True
                )
            ],
            "counts": counts,
            "borrowing": counts.get("borrowing", 0),
            "modulation": counts.get("modulation", 0),
        }

    def summary(self) -> str:
        counts = self.as_dict()["counts"]
        formatted = " ".join(f"{key}={counts[key]}" for key in sorted(counts)) or "—"
        return (
            f"{len(self.reports)} progressions d'exemple — "
            f"borrowing={counts.get('borrowing', 0)} "
            f"modulation={counts.get('modulation', 0)} ({formatted})"
        )


def borrowings_walkthrough() -> BorrowingsReport:
    """Mode emprunts (H09) : ``analyze_borrowings`` sur les fenêtres attestées, sans classification ajoutée."""
    reports: list[BorrowingReport] = []
    for _label, progression, tonic_pc, mode in BORROWING_EXAMPLES:
        if tonic_pc is None or mode is None:
            reports.append(analyze_borrowings(progression))
        else:
            reports.append(analyze_borrowings(progression, tonic_pc, mode))
    return BorrowingsReport(reports=tuple(reports))


def render_borrowings(report: BorrowingsReport) -> str:
    """Rendu lisible du mode emprunts, bâti sur ``BorrowingReport.lines()``/``summary()``."""
    lines: list[str] = [
        "Emprunts modaux et échange majeur/mineur — parcours d'exemple (H09)",
        "=" * 60,
        "",
    ]
    for (label, _progression, _tonic, _mode), example in zip(
        BORROWING_EXAMPLES, report.reports, strict=True
    ):
        lines.append(label)
        lines.append("-" * 60)
        lines.extend(example.lines())
        lines.append(f"  synthèse : {example.summary()}")
        lines.append("")
    lines.append(report.summary())
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m anamu.tonal",
        description="Parcours tonal d'une œuvre modulante (exemple local, sans I/O).",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="émettre le rapport sérialisable au lieu du rendu lisible",
    )
    parser.add_argument(
        "--borrowings",
        action="store_true",
        help="mode emprunts modaux (H09) au lieu du parcours tonal par défaut",
    )
    args = parser.parse_args(argv)
    if args.borrowings:
        borrowings = borrowings_walkthrough()
        if args.json:
            json.dump(borrowings.as_dict(), sys.stdout, ensure_ascii=False, indent=2)
            sys.stdout.write("\n")
        else:
            sys.stdout.write(render_borrowings(borrowings) + "\n")
        return 0
    report = walkthrough()
    if args.json:
        json.dump(report.as_dict(), sys.stdout, ensure_ascii=False, indent=2)
        sys.stdout.write("\n")
    else:
        sys.stdout.write(render(report) + "\n")
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
