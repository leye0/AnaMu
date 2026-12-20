"""Point d'entree CLI : ``python -m anamu.sonority [--json]``."""

from __future__ import annotations

import json
import sys

from .example import render, summary, walkthrough


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if "--json" in args:
        payload = {
            "summary": summary(),
            "cases": [report.to_dict() for report in walkthrough()],
        }
        print(json.dumps(payload, indent=2, ensure_ascii=False))
    else:
        print(render())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
