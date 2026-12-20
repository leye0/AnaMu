"""Exemple de parcours : mineur naturel, harmonique, mélodique et inflexions.

Une ligne en la mineur est montée puis descendue selon la convention
classique du mineur mélodique : sixte et sensibles haussées à la montée,
sous-tonique et sixte basse à la descente. Les degrés variables sont suivis
note à note, puis le VI haussé est validé face aux explications concurrentes
(dorien, degré 6 du majeur).

Exécution locale :

    python -m anamu.minor
    python -m anamu.minor --json

Le module reste pur (aucune écriture, aucun réseau) : `main` imprime le
rapport rendu par `render`.
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import dataclass
from typing import Any

from .collections import Inflection, MinorForm, minor_scale
from .evidence import RaisedSixthEvidence, VariableDegreeReport, variable_degree_report
from .lines import LineAnalysis, track_line

__all__ = [
    "DORIAN_LINE",
    "MELODIC_LINE",
    "NATURAL_LINE",
    "WalkthroughReport",
    "main",
    "render",
    "walkthrough",
]

#: Ligne classique : montée mélodique, descente naturelle, en la mineur.
MELODIC_LINE: tuple[str, ...] = (
    "A3",
    "B3",
    "C4",
    "D4",
    "E4",
    "F#4",
    "G#4",
    "A4",
    "G4",
    "F4",
    "E4",
    "D4",
    "C4",
    "B3",
    "A3",
)

#: Ligne naturelle : b6 et b7 dans les deux sens.
NATURAL_LINE: tuple[str, ...] = (
    "A3",
    "B3",
    "C4",
    "D4",
    "E4",
    "F4",
    "G4",
    "A4",
)

#: Ligne à inflexion dorienne : sixte haussée avec sous-tonique.
DORIAN_LINE: tuple[str, ...] = (
    "A3",
    "B3",
    "C4",
    "D4",
    "E4",
    "F#4",
    "G4",
    "A4",
)


@dataclass(frozen=True, slots=True)
class WalkthroughReport:
    """Rapport du parcours d'exemple, sérialisable."""

    tonic_name: str
    forms: dict[str, tuple[str, ...]]
    melodic: VariableDegreeReport
    natural: LineAnalysis
    dorian: VariableDegreeReport

    def to_dict(self) -> dict[str, Any]:
        return {
            "tonic": self.tonic_name,
            "forms": {name: list(names) for name, names in self.forms.items()},
            "melodic": self.melodic.summary(),
            "natural": self.natural.summary(),
            "dorian": self.dorian.summary(),
        }


def walkthrough(tonic: str = "A") -> WalkthroughReport:
    """Parcours complet : collections, suivi de ligne et VI haussé validé."""
    forms = {
        form.value: tuple(p.name for p in minor_scale(tonic, form))
        for form in (
            MinorForm.NATURAL,
            MinorForm.HARMONIC,
            MinorForm.MELODIC_ASC,
            MinorForm.MELODIC_DESC,
        )
    }
    melodic = variable_degree_report(MELODIC_LINE, tonic)
    natural = track_line(NATURAL_LINE, tonic)
    dorian = variable_degree_report(DORIAN_LINE, tonic)
    return WalkthroughReport(
        tonic_name=tonic,
        forms=forms,
        melodic=melodic,
        natural=natural,
        dorian=dorian,
    )


def render(report: WalkthroughReport) -> list[str]:
    """Rendu lisible du parcours, ligne par ligne."""
    lines: list[str] = []
    lines.append(f"Mineur en {report.tonic_name} — collections et degrés variables")
    lines.append("")
    lines.append("Collections orthographiées :")
    for name, pitches in report.forms.items():
        lines.append(f"  {name:14s} {' '.join(pitches)}")
    lines.append("")
    lines.append("Ligne mélodique classique (montée puis descente) :")
    lines.extend(_render_analysis(report.melodic.analysis))
    lines.append("")
    evidence = report.melodic.raised_sixth
    lines.append("Validation du VI haussé :")
    lines.extend(_render_evidence(evidence))
    lines.append("")
    lines.append("Ligne naturelle (comparaison) :")
    lines.extend(_render_analysis(report.natural))
    lines.append("")
    lines.append("Ligne à inflexion dorienne (comparaison) :")
    lines.extend(_render_analysis(report.dorian.analysis))
    lines.append("")
    dorian_evidence = report.dorian.raised_sixth
    lines.append("Validation du VI haussé (dorien) :")
    lines.extend(_render_evidence(dorian_evidence))
    return lines


def _render_analysis(analysis: LineAnalysis) -> list[str]:
    out: list[str] = []
    for step in analysis.steps:
        direction = step.direction.value
        if step.variable is not None:
            out.append(
                f"  [{step.index}] {step.pitch.name:4s} {direction:10s} degré {step.variable.label}"
            )
        else:
            out.append(f"  [{step.index}] {step.pitch.name:4s} {direction:10s} —")
    out.append(f"  convention : {analysis.convention.value}")
    out.append(f"  formes (ensemble) : {[f.value for f in analysis.whole_line_forms]}")
    for segment, forms in zip(analysis.segments, analysis.segment_forms):
        out.append(
            f"  segment {segment.direction.value}[{segment.start}-{segment.end}] "
            f"→ {[f.value for f in forms]}"
        )
    return out


def _render_evidence(evidence: RaisedSixthEvidence) -> list[str]:
    out: list[str] = []
    out.append(f"  état : {evidence.state.value}")
    out.append(f"  distinctif : {evidence.is_distinctive}")
    out.append(f"  preuve mineure : {list(evidence.minor_evidence)}")
    out.append(f"  explications concurrentes : {[e.value for e in evidence.competing_explanations]}")
    for reason in evidence.reasons:
        out.append(f"  - {reason}")
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Parcours d'exemple — mineur et inflexions")
    parser.add_argument("--tonic", default="A", help="tonique (défaut A)")
    parser.add_argument("--json", action="store_true", help="sortie JSON")
    args = parser.parse_args(argv)
    report = walkthrough(args.tonic)
    if args.json:
        json.dump(report.to_dict(), sys.stdout, ensure_ascii=False, indent=2)
        sys.stdout.write("\n")
    else:
        for line in render(report):
            print(line)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
