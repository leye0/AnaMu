"""Persistance projet : `project.json` + repertoire `artifacts/`."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Mapping

from anamu_pipeline.pipeline.cache import stable_hash


class FileProjectStore:
    """Adaptateur `ProjectStore` sur disque (pas de SGBD a ce stade)."""

    def __init__(self, root: Path | str) -> None:
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)
        (self.root / "artifacts").mkdir(parents=True, exist_ok=True)

    @property
    def project_file(self) -> Path:
        return self.root / "project.json"

    def load(self, name: str) -> Mapping[str, Any]:
        if name == "project":
            if not self.project_file.is_file():
                return {}
            return json.loads(self.project_file.read_text(encoding="utf-8"))
        path = self.artifact_path(name)
        if not path.is_file():
            raise FileNotFoundError(f"artefact introuvable: {name}")
        return json.loads(path.read_text(encoding="utf-8"))

    def save(self, name: str, data: Mapping[str, Any]) -> Path:
        if name == "project":
            path = self.project_file
        else:
            path = self.artifact_path(name)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(data, indent=2, sort_keys=True, ensure_ascii=False), encoding="utf-8")
        return path

    def artifact_path(self, name: str) -> Path:
        safe = name.replace("/", "_").replace("\\", "_")
        return self.root / "artifacts" / f"{safe}.json"

    def write_bytes(self, name: str, payload: bytes) -> Path:
        path = self.root / "artifacts" / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(payload)
        return path

    def content_hash(self, name: str) -> str:
        return stable_hash(dict(self.load(name)))


class InMemoryProjectStore:
    """ProjectStore pour tests (aucune IO disque)."""

    def __init__(self) -> None:
        self._data: dict[str, dict[str, Any]] = {}

    def load(self, name: str) -> Mapping[str, Any]:
        return dict(self._data.get(name, {}))

    def save(self, name: str, data: Mapping[str, Any]) -> Path:
        self._data[name] = dict(data)
        return Path(f"memory://{name}")

    def artifact_path(self, name: str) -> Path:
        return Path(f"memory://{name}")
