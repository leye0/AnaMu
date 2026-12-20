"""Cache de pipeline adresse par hash de contenu (reproductibilite)."""

from __future__ import annotations

import hashlib
import json
import shutil
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Mapping


def stable_hash(obj: Any) -> str:
    """Hash SHA-256 canonique et deterministe d'une structure JSON-able."""
    payload = json.dumps(obj, sort_keys=True, ensure_ascii=False, default=str, separators=(",", ":"))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def file_hash(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


@dataclass(frozen=True)
class CacheEntry:
    key: str
    path: Path

    @property
    def exists(self) -> bool:
        return self.path.exists()


class StepCache:
    """Cache fichier local : `<root>/<key[:2]>/<key>.json` + fichiers associes."""

    def __init__(self, root: Path | str) -> None:
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)

    def key_for(self, step: str, inputs: Mapping[str, Any], params: Mapping[str, Any]) -> str:
        return stable_hash({"step": step, "inputs": inputs, "params": params})

    def _path_for(self, key: str) -> Path:
        return self.root / key[:2] / f"{key}.json"

    def get(self, key: str) -> Mapping[str, Any] | None:
        p = self._path_for(key)
        if not p.is_file():
            return None
        try:
            return json.loads(p.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return None

    def put(self, key: str, value: Mapping[str, Any]) -> Path:
        p = self._path_for(key)
        p.parent.mkdir(parents=True, exist_ok=True)
        tmp = p.with_suffix(".tmp")
        tmp.write_text(json.dumps(value, sort_keys=True, ensure_ascii=False, default=str), encoding="utf-8")
        tmp.replace(p)
        return p

    def store_file(self, key: str, src: Path, name: str) -> Path:
        dest_dir = self.root / key[:2] / key
        dest_dir.mkdir(parents=True, exist_ok=True)
        dest = dest_dir / name
        shutil.copy2(src, dest)
        return dest

    def clear(self) -> None:
        if self.root.exists():
            shutil.rmtree(self.root)
        self.root.mkdir(parents=True, exist_ok=True)
