"""Parcours exécutable des septièmes diminuées — chantier 10 (H10).

Démonstration déterministe : symétrie (quatre lectures), graphies réelles,
note commune (voisinage), fonction de passage, résolutions **différées vers V**
et réinterprétation enharmonique vers une région éloignée. Rapport sérialisable.

Usage : `python -m anamu.diminished [--json]`.
"""

from __future__ import annotations

import json
from dataclasses import dataclass

from anamu.diminished.core import (
    DiminishedCollection,
    all_collections,
    common_tones,
    is_diminished7,
)
from anamu.diminished.interpretation import (
    PassageAnalysis,
    TargetReading,
    leading_tone_targets,
    passage_function,
    reinterpretation_routes,
)
from anamu.diminished.resolution import (
    ResolutionPath,
    deferred_toward_v,
    direct_resolution,
    reinterpret_path,
)
from anamu.diminished.spellings import DiminishedSpelling, spelling_candidates

#: collection de référence : {C#, E, G, Bb}
COLLECTION_PCS: tuple[int, ...] = (1, 4, 7, 10)

#: cas contrastés de fonction de passage (prev, dim, next)
PASSAGE_CASES: tuple[tuple[str, tuple[int, ...], tuple[int, ...], tuple[int, ...]], ...] = (
    ("voisinage autour de do", (0, 4, 7), (1, 4, 7, 10), (0, 4, 7)),
    ("passage do -> ré mineur", (0, 4, 7), (1, 4, 7, 10), (2, 5, 9)),
    ("passage avec un ton tenu", (0, 4, 7), (1, 4, 7, 10), (2, 5, 7)),
)


@dataclass(frozen=True, slots=True)
class WalkthroughReport:
    """Rapport du parcours : lectures, graphies, fonctions, chemins."""

    collections: tuple[dict[str, object], ...]
    spellings: tuple[DiminishedSpelling, ...]
    targets: tuple[TargetReading, ...]
    passage: tuple[dict[str, object], ...]
    deferred_v: tuple[ResolutionPath, ...]
    reinterprets: tuple[dict[str, object], ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "collections": list(self.collections),
            "spellings": [s.to_dict() for s in self.spellings],
            "targets": [t.to_dict() for t in self.targets],
            "passage": list(self.passage),
            "deferred_v": [p.to_dict() for p in self.deferred_v],
            "reinterprets": list(self.reinterprets),
        }

    def summary(self) -> dict[str, object]:
        return {
            "collections": len(self.collections),
            "spellings": len(self.spellings),
            "targets": len(self.targets),
            "passage_roles": sorted({row["role"] for row in self.passage}),
            "deferred_paths": len(self.deferred_v),
            "reinterprets": len(self.reinterprets),
        }


def walkthrough() -> WalkthroughReport:
    """Parcours déterministe sur les cas contrastés du chantier 10."""
    collections = tuple(c.to_dict() for c in all_collections())
    spellings = spelling_candidates(COLLECTION_PCS)
    targets = leading_tone_targets(COLLECTION_PCS, quality="both")
    passage_rows: list[dict[str, object]] = []
    for name, prev, dim, nxt in PASSAGE_CASES:
        analysis: PassageAnalysis = passage_function(prev, dim, nxt)
        row = analysis.to_dict()
        row["case"] = name
        row["common_prev_next"] = sorted(common_tones(prev, nxt))
        passage_rows.append(row)
    deferred = deferred_toward_v(0, quality="major")
    reinterprets: list[dict[str, object]] = []
    for route in reinterpretation_routes(COLLECTION_PCS)[:3]:
        entry = route.to_dict()
        path = reinterpret_path(COLLECTION_PCS, toward_tonic_pc=route.to_root_pc + 1)
        entry["path"] = path.to_dict() if path else None
        reinterprets.append(entry)
    direct = direct_resolution(targets[0])
    del direct  # démontré via les chemins différés et les guides des cibles
    return WalkthroughReport(
        collections=collections,
        spellings=spellings,
        targets=targets,
        passage=tuple(passage_rows),
        deferred_v=deferred,
        reinterprets=tuple(reinterprets),
    )


def render(report: WalkthroughReport) -> str:
    """Rendu texte stable du parcours."""
    lines: list[str] = ["Septiemes diminuees — symetrie, note commune, reinterpretation", ""]
    lines.append(f"Collections distinctes : {len(report.collections)}")
    for spelling in report.spellings:
        lines.append(f"  graphie {spelling.name():8} = {', '.join(n.name() for n in spelling.notes)}")
    lines.append("")
    lines.append(f"Lectures et cibles : {len(report.targets)}")
    for target in report.targets[:4]:
        lines.append(
            f"  {target.spelling.name():8} -> {'i' if target.target_quality == 'minor' else 'I'}"
            f"@{target.target_tonic_pc} ({target.roman})"
        )
    lines.append("")
    lines.append("Fonctions de passage :")
    for row in report.passage:
        lines.append(f"  {row['case']}: {row['role']} — {row['detail']}")
    lines.append("")
    lines.append(f"Chemins vers V (do majeur) : {len(report.deferred_v)}")
    for path in report.deferred_v:
        marker = "differe" if path.deferred else "direct"
        lines.append(f"  [{marker}] {' -> '.join(path.steps)}")
    lines.append("")
    lines.append(f"Reinterpretations : {len(report.reinterprets)}")
    for entry in report.reinterprets:
        pairs = ", ".join(f"{a}->{b}" for a, b in entry["respelled"])
        lines.append(f"  {entry['from']} => {entry['to']} ({pairs})")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    import sys

    args = list(sys.argv[1:] if argv is None else argv)
    report = walkthrough()
    if "--json" in args:
        print(json.dumps(report.to_dict(), ensure_ascii=False, indent=2, sort_keys=True))
    else:
        print(render(report))
    # garde-fous de validite du parcours
    assert is_diminished7(COLLECTION_PCS)
    assert len(report.spellings) == 4
    assert len(report.targets) == 8
    assert DiminishedCollection.from_root(1).rotate(1).pcs == DiminishedCollection.from_root(1).pcs
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
