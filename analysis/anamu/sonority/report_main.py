"""Point d'entree : ``python -m anamu.sonority.report_main [--json]``."""

from __future__ import annotations

import json
import sys

from .report import build_report


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    progression = [
        [60, 64, 67],
        [64, 67, 72],
        [67, 72, 76],
        [60, 64, 70],
    ]
    report = build_report(progression)
    if "--json" in args:
        print(json.dumps(report.to_dict(), indent=2, ensure_ascii=False))
    else:
        print(report.render())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
