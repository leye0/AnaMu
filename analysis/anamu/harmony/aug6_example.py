"""Parcours exécutable des sixtes augmentées — `python -m anamu.harmony.aug6_example [--json]`.

Compare les trois graphies et résolutions en do majeur et en la mineur :
résolutions directes, route de l'allemande par la 6/4, lectures enharmoniques
concurrentes. Rapport sérialisable, rendu déterministe.
"""

from __future__ import annotations

import json
from dataclasses import dataclass

from anamu.harmony.aug6 import VariantComparison, compare_variants
from anamu.harmony.pitch import Key

#: tonalités contrastées du parcours (majeur / mineur)
KEYS: tuple[str, ...] = ("C", "Am")


@dataclass(frozen=True, slots=True)
class Aug6Walkthrough:
    """Rapport du parcours : une comparaison par tonalité."""

    comparisons: tuple[VariantComparison, ...]

    def to_dict(self) -> dict[str, object]:
        return {"comparisons": [item.to_dict() for item in self.comparisons]}

    def summary(self) -> dict[str, int]:
        variants = sum(len(item.variants) for item in self.comparisons)
        risky = sum(
            1
            for item in self.comparisons
            for resolution in item.resolutions
            if resolution.parallel_fifth_risk
        )
        deceptive = sum(
            1
            for item in self.comparisons
            for resolution in item.resolutions
            if resolution.enharmonic.deceptive
        )
        return {
            "keys": len(self.comparisons),
            "variants": variants,
            "parallel_fifth_risks": risky,
            "deceptive_readings": deceptive,
        }


def render(report: Aug6Walkthrough) -> str:
    """Rendu texte déterministe du parcours."""
    lines: list[str] = ["sixtes augmentées — graphies, résolutions, équivalences enharmoniques"]
    for comparison in report.comparisons:
        tonic = comparison.key["tonic"]
        mode = comparison.key["mode"]
        lines.append(f"  {tonic} {mode} : tons communs {' '.join(comparison.shared_spellings)}")
        for variant, resolution in zip(comparison.variants, comparison.resolutions):
            spellings = " ".join(variant.spellings)
            risk = "quintes parallèles" if resolution.parallel_fifth_risk else "conduite libre"
            partner = resolution.enharmonic.label
            lines.append(f"    {variant.label} : {spellings} — {risk} — lecture {partner}")
            if resolution.via_six_four is not None:
                via = " ".join(resolution.via_six_four.six_four_spellings)
                lines.append(f"      route 6/4 : {via} puis V")
    return "\n".join(lines)


def walkthrough() -> Aug6Walkthrough:
    """Construit le parcours déterministe sur les tonalités de référence."""
    return Aug6Walkthrough(
        comparisons=tuple(compare_variants(Key.parse(name)) for name in KEYS)
    )


def main(argv: list[str] | None = None) -> int:
    """Point d'entrée CLI : rendu texte ou JSON."""
    args = list(argv) if argv is not None else []
    report = walkthrough()
    if "--json" in args:
        print(json.dumps(report.to_dict(), ensure_ascii=False, indent=2, sort_keys=True))
    else:
        print(render(report))
    return 0


__all__ = ["KEYS", "Aug6Walkthrough", "main", "render", "walkthrough"]


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
