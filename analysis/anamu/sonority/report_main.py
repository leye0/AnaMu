"""Point d'entree : ``python -m anamu.sonority.report_main [--json]``.

La progression de demonstration couvre les etats de redistribution a
quatre voix du chantier 19 : sans doublure par role, avec doublures par
role (fondamentale et tierce) et a trois touches (role soprano manquant,
jamais fabrique).
"""

from __future__ import annotations

import json
import sys

from .report import build_report


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    progression = [
        [43, 53, 59, 64],
        [48, 52, 60, 64],
        [53, 59, 64],
    ]
    report = build_report(progression)
    if "--json" in args:
        print(json.dumps(report.to_dict(), indent=2, ensure_ascii=False))
    else:
        print(report.render())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
