"""Identifiants opaques stables pour le contrat externe."""

from __future__ import annotations

import os
import re
import time

_PREFIX_RE = re.compile(r"^[a-z][a-z0-9]{0,11}-[0-9a-f]{16}$")

_KIND_PREFIX = {
    "project": "p",
    "revision": "r",
    "intent": "int",
    "lock": "lk",
    "patch": "pat",
    "proposal": "prop",
    "run": "run",
    "artifact": "art",
    "observation": "obs",
    "explanation": "exp",
    "evaluation": "eval",
    "command": "cmd",
}


def new_id(kind: str) -> str:
    prefix = _KIND_PREFIX.get(kind)
    if prefix is None:
        raise ValueError(f"kind d'identifiant inconnu: {kind!r}")
    raw = os.urandom(8).hex()
    return f"{prefix}-{raw}"


def is_valid_id(value: str, kind: str | None = None) -> bool:
    if not isinstance(value, str) or not _PREFIX_RE.match(value):
        return False
    if kind is None:
        return True
    prefix = _KIND_PREFIX.get(kind)
    return prefix is not None and value.startswith(prefix + "-")


def require_id(value: str, kind: str) -> str:
    if not is_valid_id(value, kind):
        raise ValueError(f"identifiant {kind} invalide: {value!r}")
    return value


def monotonic_token() -> str:
    return f"{time.time_ns():x}-{os.urandom(4).hex()}"
