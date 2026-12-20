"""Parcours exécutable H07 : les quatre figures 6/4, résolutions et basses.

Neuf cas contrastés, construits comme comparateurs pédagogiques — **pas des
extraits de corpus** (le moteur historique et les corpus ne sont pas dans ce
workspace, voir ``summary_of_existing_project.md``) : ils illustrent les
mécanismes livrés dans les sous-modules sans prétendre d'exécution native
historique.

Exécution locale :

    python -m anamu.sixfour
    python -m anamu.sixfour --json

Le module reste pur (aucune écriture, aucun réseau) : ``main`` imprime le
rapport rendu par ``render``.
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import dataclass
from fractions import Fraction
from typing import Any

from .bass import analyze_bass, arpeggio_segments, corresponding_lines
from .classify import classify_six_four
from .events import SliceRecord, build_slices, note_event
from .figures import exact_six_four, inventory_constant_bass, parse_slice
from .pitch import enharmonic_pair, noted_line, parse_pitch, written_interval
from .resolution import Mode, resolve_local

__all__ = [
    "CaseReport",
    "WalkthroughReport",
    "main",
    "render",
    "walkthrough",
]


@dataclass(frozen=True, slots=True)
class CaseReport:
    """Rapport d'un cas : figure, lecture, résolution, faits supplémentaires."""

    name: str
    description: str
    figure: dict | None = None
    reading: dict | None = None
    resolution: dict | None = None
    extra: tuple[str, ...] = ()

    def as_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "description": self.description,
            "figure": self.figure,
            "reading": self.reading,
            "resolution": self.resolution,
            "extra": list(self.extra),
        }


@dataclass(frozen=True, slots=True)
class WalkthroughReport:
    """Rapport sérialisable du parcours H07."""

    cases: tuple[CaseReport, ...] = ()

    def as_dict(self) -> dict[str, Any]:
        return {"cases": [c.as_dict() for c in self.cases]}

    def summary(self) -> dict[str, int]:
        kinds: dict[str, int] = {}
        for case in self.cases:
            if case.reading:
                primary = case.reading["primary"]
                kinds[primary] = kinds.get(primary, 0) + 1
        return {
            "cases": len(self.cases),
            "figures_exactes": sum(1 for c in self.cases if c.figure and c.figure.get("is_exact")),
            "by_kind": kinds,
        }

    def lines(self) -> list[str]:
        out: list[str] = []
        for case in self.cases:
            out.append(f"## {case.name} — {case.description}")
            if case.figure and case.figure.get("is_exact"):
                fig = case.figure.get("figure") or {}
                out.append(f"   figure : {fig.get('label')}")
            elif case.figure:
                out.append("   figure : refus motivé (" + "; ".join(case.figure.get("reasons", [])) + ")")
            if case.reading:
                alts = case.reading.get("alternatives") or []
                suffix = f" (alternatives : {', '.join(alts)})" if alts else ""
                out.append(f"   lecture : {case.reading['primary']}{suffix}")
            if case.resolution:
                out.append(
                    f"   résolution : {case.resolution['kind']}"
                    f" (4→3 {case.resolution['fourth_to_third']},"
                    f" 6→5 {case.resolution['sixth_to_fifth']})"
                )
            for line in case.extra:
                out.append(f"   {line}")
        return out


def _slices(specs: list[tuple[int, tuple[str, ...]]]) -> tuple[SliceRecord, ...]:
    events = []
    for onset, pitches in specs:
        for p in pitches:
            events.append(note_event(p, onset, 1))
    return build_slices(events)


def _case_cadential_major() -> CaseReport:
    recs = _slices(
        [
            (0, ("C3", "E3", "G3")),
            (1, ("G3", "C4", "E4")),
            (2, ("G3", "B3", "D4")),
        ]
    )
    verdict = exact_six_four(recs[1].slice)
    reading = classify_six_four(recs[0], recs[1], recs[2], mode=Mode.MAJOR)
    resolution = resolve_local(recs[1], recs[2:], mode=Mode.MAJOR, previous=recs[:1])
    groups = inventory_constant_bass([r.slice for r in recs])
    return CaseReport(
        name="cadentielle-majeur",
        description="I – quarte et sixte sur sol – V, do majeur, résolution simultanée",
        figure=verdict.as_dict(),
        reading=reading.as_dict(),
        resolution=resolution.as_dict(),
        extra=(
            f"quarte écrite {resolution.fourth.full_name} → tierce attendue {resolution.expected_third.full_name}",
            f"sixte écrite {resolution.sixth.full_name} → quinte attendue {resolution.expected_fifth.full_name}",
            f"inventaire à grave constant : {len(groups)} groupe(s), "
            + ", ".join(f"{g.bass.full_name}×{g.count}" for g in groups),
        ),
    )


def _case_cadential_minor() -> CaseReport:
    recs = _slices(
        [
            (0, ("C3", "Eb3", "G3")),
            (1, ("G3", "C4", "Eb4")),
            (2, ("G3", "B3", "D4")),
        ]
    )
    verdict = exact_six_four(recs[1].slice)
    reading = classify_six_four(recs[0], recs[1], recs[2], mode=Mode.MINOR)
    resolution = resolve_local(recs[1], recs[2:], mode=Mode.MINOR, previous=recs[:1])
    return CaseReport(
        name="cadentielle-mineur",
        description="i – quarte et sixte sur sol – V (sensible haussée), do mineur",
        figure=verdict.as_dict(),
        reading=reading.as_dict(),
        resolution=resolution.as_dict(),
        extra=tuple(resolution.notes),
    )


def _case_passing() -> CaseReport:
    recs = _slices(
        [
            (0, ("C3", "E3", "G3")),
            (1, ("D3", "G3", "B3")),
            (2, ("E3", "G3", "C4")),
        ]
    )
    verdict = exact_six_four(recs[1].slice)
    reading = classify_six_four(recs[0], recs[1], recs[2], mode=Mode.MAJOR)
    return CaseReport(
        name="de-passage",
        description="basse do–ré–mi, figure exacte en ré, pas écrit conjoint de part et d'autre",
        figure=verdict.as_dict(),
        reading=reading.as_dict(),
        extra=("pas écrits de basse observés : do→ré puis ré→mi (même direction)",),
    )


def _case_pedal() -> CaseReport:
    recs = _slices(
        [
            (0, ("C3", "E3", "G3")),
            (1, ("C3", "F3", "A3")),
            (2, ("C3", "E3", "G3")),
        ]
    )
    verdict = exact_six_four(recs[1].slice)
    reading = classify_six_four(recs[0], recs[1], recs[2], previous=recs[:1], mode=Mode.MAJOR)
    resolution = resolve_local(recs[1], recs[2:], mode=Mode.MAJOR, previous=recs[:1])
    return CaseReport(
        name="de-pedale",
        description="I – IV 6/4 – I sur pédale grave de do, concurrence conservée",
        figure=verdict.as_dict(),
        reading=reading.as_dict(),
        resolution=resolution.as_dict(),
        extra=(
            "lecture concurrente : retour de pédale observable avec la résolution 4→3 / 6→5",
        ),
    )


def _case_arpeggiated() -> CaseReport:
    recs = _slices(
        [
            (0, ("C3", "E4", "G4")),
            (1, ("E3", "G3", "C4")),
            (2, ("G3", "C4", "E4")),
            (3, ("E3", "G3", "C4")),
        ]
    )
    verdict = exact_six_four(recs[2].slice)
    reading = classify_six_four(recs[1], recs[2], recs[3], mode=Mode.MAJOR)
    segments = arpeggio_segments(recs)
    seg = segments[0] if segments else None
    return CaseReport(
        name="arpégienne",
        description="triade de do arpégée en basse (do–mi–sol–mi), figure sur sol",
        figure=verdict.as_dict(),
        reading=reading.as_dict(),
        extra=(
            f"segment arpégiant : {seg.count} membres, six-quarte à "
            f"{[str(o) for o in seg.six_four_onsets]}" if seg else "aucun segment",
        ),
    )


def _case_delayed() -> CaseReport:
    recs = _slices(
        [
            (0, ("G3", "C4", "E4")),
            (1, ("G3", "C4", "D4")),
            (2, ("G3", "B3", "D4")),
        ]
    )
    verdict = exact_six_four(recs[0].slice)
    resolution = resolve_local(recs[0], recs[1:], mode=Mode.MAJOR)
    return CaseReport(
        name="resolution-decalee",
        description="sixte résolue d'abord, quarte une tranche plus tard",
        figure=verdict.as_dict(),
        resolution=resolution.as_dict(),
        extra=tuple(resolution.notes),
    )


def _case_bass_trace() -> CaseReport:
    events = [
        note_event("C2", 0, 1, event_id="c0"),
        note_event("C3", 0, 1, event_id="c3"),
        note_event("G2", 0, 2, event_id="g0"),
        note_event("C2", 3, 1, event_id="c1"),
    ]
    trace = analyze_bass(events, slice_onsets=(Fraction(0), Fraction(1), Fraction(3)))
    data = trace.as_dict()
    return CaseReport(
        name="ligne-de-basse",
        description="doublure de do, tenue de sol, coupure observée avant la réattaque",
        extra=tuple(data["notes"])
        + (
            f"doublures : {[d['registers'] for d in data['doublings']]}",
            f"tenues : {[(h['pitch'], h['covered_slices']) for h in data['held']]}",
            f"interruptions : {[(i['after'], i['next_onset']) for i in data['interruptions']]}",
        ),
    )


def _case_corresponding_lines() -> CaseReport:
    specs = [
        (0, ("C3", "E4", "G4")),
        (1, ("E3", "G3", "C4")),
        (2, ("G3", "C4", "E4")),
        (5, ("F3", "A3", "C4")),
        (6, ("C4", "E4", "G4")),
        (7, ("E4", "G4", "C5")),
        (8, ("G4", "C5", "E5")),
    ]
    recs = _slices(specs)
    pairs = corresponding_lines(recs)
    first = pairs[0] if pairs else None
    return CaseReport(
        name="lignes-correspondantes",
        description="deux lignes de graves à motif identique, registres à l'octave",
        extra=(
            f"paires : {len(pairs)} ; même motif {first.same_pattern if first else None}, "
            f"octave {first.octave_related if first else None}",
        ),
    )


def _case_writing() -> CaseReport:
    g3 = parse_pitch("G3")
    c4 = parse_pitch("C4")
    e4 = parse_pitch("E4")
    fourth = written_interval(g3, c4)
    sixth = written_interval(g3, e4)
    line = noted_line([parse_pitch(p) for p in ("G3", "C4", "E4", "D4")])
    sl = parse_slice("G3", "C4", "E4")
    verdict = exact_six_four(sl)
    return CaseReport(
        name="graphies-et-lignes",
        description="intervalles écrits de la figure, enharmonie conservée, ligne notée",
        figure=verdict.as_dict(),
        extra=(
            f"depuis la basse {g3.full_name} : {fourth.label} → {c4.full_name}, "
            f"{sixth.label} → {e4.full_name}",
            f"enharmonie F#4/Gb4 distinguée : {enharmonic_pair(parse_pitch('F#4'), parse_pitch('Gb4'))}",
            "ligne notée voix supérieure : " + " → ".join(i.label for i in line),
        ),
    )


def _case_refusal() -> CaseReport:
    sl = parse_slice("G3", "C4", "E4", "D4")
    verdict = exact_six_four(sl)
    return CaseReport(
        name="refus-motive",
        description="tranche avec note étrangère : figure refusée, motif conservé",
        figure=verdict.as_dict(),
        extra=tuple(verdict.reasons),
    )


def walkthrough() -> WalkthroughReport:
    """Exécute les neuf cas contrastés et renvoie le rapport."""
    return WalkthroughReport(
        cases=(
            _case_cadential_major(),
            _case_cadential_minor(),
            _case_passing(),
            _case_pedal(),
            _case_arpeggiated(),
            _case_delayed(),
            _case_bass_trace(),
            _case_corresponding_lines(),
            _case_writing(),
            _case_refusal(),
        )
    )


def render(report: WalkthroughReport) -> str:
    """Rapport lisible (lignes)."""
    summary = report.summary()
    out = ["# H07 — figures triadiques exactes 6/4", ""]
    out.extend(report.lines())
    out.append("")
    out.append(
        f"Résumé : {summary['cases']} cas, {summary['figures_exactes']} figures exactes, "
        f"lectures {summary['by_kind']}"
    )
    return "\n".join(out)


def main(argv: list[str] | None = None) -> int:
    """Point d'entrée : ``python -m anamu.sixfour [--json]``."""
    parser = argparse.ArgumentParser(description="Parcours H07 : figures 6/4 exactes")
    parser.add_argument("--json", action="store_true", help="rapport JSON sérialisable")
    args = parser.parse_args(argv)
    report = walkthrough()
    if args.json:
        print(json.dumps(report.as_dict(), ensure_ascii=False, indent=2))
    else:
        print(render(report))
    return 0


if __name__ == "__main__":
    sys.exit(main())