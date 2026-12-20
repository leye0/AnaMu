"""Parcours exécutable du module harmonie — C03 (brief préparations de V).

Démonstration déterministe : analyse de préparations de V (ii, IV, napolitaine,
accord d'attente, sixtes augmentées), propositions `prepare_v`, harmonisation
d'une voix verrouillée. Rapport sérialisable (`to_dict`).

Usage : `python -m anamu.harmony [--json]`.
"""

from __future__ import annotations

import json
from dataclasses import dataclass

from anamu.harmony.chords import parse_roman
from anamu.harmony.harmonize import Harmonization, cadence_proposals
from anamu.harmony.pitch import Key
from anamu.harmony.progression import ProgressionAnalysis, analyze, prepare_v

#: progressions contrastées de préparation de V, en do majeur
PROGRESSIONS: tuple[tuple[str, ...], ...] = (
    ("ii", "V", "I"),
    ("ii7", "V", "I"),
    ("ii6/5", "V", "I"),
    ("V/ii", "ii", "V", "I"),
    ("IV", "V", "I"),
    ("N6", "V", "I"),
    ("I6/4", "V", "I"),
    ("It+6", "V", "I"),
    ("Ger+6", "V", "I"),
)

#: mélodie de soprano verrouillée : fa#4 - sol4 - mi4 (par-dessus 6aug - V - I)
MELODY: tuple[int, int, int] = (66, 67, 64)

#: mélodie verrouillée sur quatre hauteurs : do#4 - ré4 - ré4 - do4
#: (par-dessus V/ii - ii - V - I, préparation associée en do majeur)
ASSOCIATED_MELODY: tuple[int, int, int, int] = (61, 62, 62, 60)


@dataclass(frozen=True, slots=True)
class WalkthroughReport:
    """Rapport du parcours : analyses, options de préparation, harmonisations."""

    key: dict[str, str]
    analyses: tuple[ProgressionAnalysis, ...]
    options: tuple[dict[str, object], ...]
    harmonizations: tuple[Harmonization, ...]
    associated_harmonizations: tuple[Harmonization, ...] = ()

    def to_dict(self) -> dict[str, object]:
        return {
            "key": self.key,
            "analyses": [a.to_dict() for a in self.analyses],
            "options": list(self.options),
            "harmonizations": [h.to_dict() for h in self.harmonizations],
            "associated_harmonizations": [h.to_dict() for h in self.associated_harmonizations],
        }

    def summary(self) -> dict[str, int]:
        return {
            "progressions": len(self.analyses),
            "options": len(self.options),
            "harmonizations": len(self.harmonizations),
            "associated_harmonizations": len(self.associated_harmonizations),
            "prepared": sum(1 for a in self.analyses for m in a.motions if m.prepared),
        }


def walkthrough(key: Key | None = None) -> WalkthroughReport:
    """Exécute le parcours de démonstration (déterministe, sans I/O)."""
    key = key or Key.parse("C")
    analyses = tuple(analyze(key, [parse_roman(t, key) for t in progression]) for progression in PROGRESSIONS)
    options = tuple(option.to_dict() for option in prepare_v(key, aug6=True))
    harmonizations = cadence_proposals(key, MELODY, limit=4)
    associated_harmonizations = cadence_proposals(key, ASSOCIATED_MELODY, limit=4)
    return WalkthroughReport(
        key=key.to_dict(),
        analyses=analyses,
        options=options,
        harmonizations=harmonizations,
        associated_harmonizations=associated_harmonizations,
    )


def render(report: WalkthroughReport) -> str:
    """Rendu lisible du rapport (stable, testable)."""
    lines = [
        f"Harmonie — tonalité {report.key['tonic']} {report.key['mode']}",
        f"progressions analysées : {report.summary()['progressions']}",
    ]
    for analysis in report.analyses:
        prepared = sum(1 for motion in analysis.motions if motion.prepared)
        nested = (
            f" imbriquée={analysis.nested_preparation.label}"
            if analysis.nested_preparation is not None
            else ""
        )
        lines.append(
            f"  {analysis.sequence_label or '-':<12} "
            f"{analysis.sequence.value:<20} préparé={prepared}{nested}"
        )
    lines.append(f"options de préparation de V : {len(report.options)}")
    for option in report.options:
        lines.append(f"  {option['label']:<8} {option['kind']:<10} {option['role']}")
    lines.append(f"harmonisations de {MELODY} : {len(report.harmonizations)}")
    for harm in report.harmonizations:
        voices = " ".join(str(v.soprano) for v in harm.voicings)
        lines.append(f"  {harm.analysis.sequence_label:<12} soprano={voices}")
    lines.append(
        f"harmonisations associées de {ASSOCIATED_MELODY} : {len(report.associated_harmonizations)}"
    )
    for harm in report.associated_harmonizations:
        voices = " ".join(str(v.soprano) for v in harm.voicings)
        nested = harm.analysis.nested_preparation
        lines.append(
            f"  {harm.origin:<32} soprano={voices} "
            f"imbriquée={nested.label if nested is not None else '-'}"
        )
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    import sys

    argv = list(argv if argv is not None else sys.argv[1:])
    report = walkthrough()
    if "--json" in argv:
        print(json.dumps(report.to_dict(), ensure_ascii=False, indent=2))
    else:
        print(render(report))
    return 0


__all__ = [
    "ASSOCIATED_MELODY",
    "MELODY",
    "PROGRESSIONS",
    "WalkthroughReport",
    "main",
    "render",
    "walkthrough",
]
