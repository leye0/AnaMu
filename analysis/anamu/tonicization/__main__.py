"""Point d'entrée : ``python -m anamu.tonicization`` (``--json`` pour le rapport)."""

from __future__ import annotations

import json
import sys

from .example import render, walkthrough


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if "--json" in args:
        reports = walkthrough()
        payload = {name: report.as_dict() for name, report in reports.items()}
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return 0
    print(render())
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
