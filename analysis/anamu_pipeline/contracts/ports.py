"""Contrats (ports) du monolithe : Protocols Python entre les domaines.

Les domaines ne communiquent qu'via ces contrats ; les implementations
concretes sont des adaptateurs interchangeables.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from types import MappingProxyType
from typing import Any, Mapping, Protocol, Union, runtime_checkable

from anamu_pipeline.core import AnalysisResult, GenerationSpec, Score, TimeMap
from anamu_pipeline.core.audio import AudioBuffer

Media = Union[Score, AudioBuffer]
PathLike = Union[str, Path]


@dataclass(frozen=True)
class Context:
    """Contexte d'execution partage entre les pas de pipeline.

    Determinisme : `seed` est la source de tout aleatoire ; `params` est
    serialisable et entre dans le hash des etapes.
    """

    timemap: TimeMap | None = None
    seed: int | None = None
    params: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        object.__setattr__(self, "params", MappingProxyType(dict(self.params)))

    def with_params(self, **kwargs: Any) -> Context:
        merged = dict(self.params)
        merged.update(kwargs)
        return Context(timemap=self.timemap, seed=self.seed, params=merged)

    @classmethod
    def seeded(cls, seed: int, timemap: TimeMap | None = None, **params: Any) -> Context:
        return Context(timemap=timemap, seed=seed, params=params)


@dataclass(frozen=True, slots=True)
class Format:
    """Format detecte (sniffing)."""

    name: str  # "wav" | "midi" | "json" | "flac" | "mp3" ...
    mime: str = ""
    extensions: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class Artifact:
    """Sortie materialisee d'une etape de pipeline."""

    name: str
    path: Path
    kind: str = "file"
    hash: str = ""


# --------------------------------------------------------------------------- #
# Protocols
# --------------------------------------------------------------------------- #


@runtime_checkable
class FormatCodec(Protocol):
    """Lecture/écriture/sniffing d'un format de fichier."""

    name: str

    def sniff(self, path: PathLike) -> Format | None:
        """Retourne le Format si le fichier est reconnu, sinon None."""
        ...

    def read(self, path: PathLike) -> Media:
        ...

    def write(self, model: Media, path: PathLike) -> None:
        ...


@runtime_checkable
class Analyzer(Protocol):
    """Capteur MIR : entree Score|AudioBuffer -> AnalysisResult."""

    name: str
    version: str

    def analyze(self, input: Media, ctx: Context) -> AnalysisResult:
        ...


@runtime_checkable
class Generator(Protocol):
    """Composition algorithmique : GenerationSpec -> Score."""

    name: str
    version: str

    def generate(self, spec: GenerationSpec, ctx: Context) -> Score:
        ...


@runtime_checkable
class Renderer(Protocol):
    """Synthese symbolique -> audio."""

    name: str
    version: str

    def render(self, score: Score, ctx: Context) -> AudioBuffer:
        ...


@runtime_checkable
class PipelineStep(Protocol):
    """Etape deterministe du pipeline : entrees hashees, sorties cachees."""

    name: str

    def input_hash(self, inputs: Mapping[str, Any], params: Mapping[str, Any]) -> str:
        ...

    def run(self, inputs: Mapping[str, Any], params: Mapping[str, Any], ctx: Context) -> Mapping[str, Any]:
        ...


@runtime_checkable
class ProjectStore(Protocol):
    """Persistance projet + artefacts (project.yaml + repertoire artifacts/)."""

    def load(self, name: str) -> Mapping[str, Any]:
        ...

    def save(self, name: str, data: Mapping[str, Any]) -> Path:
        ...

    def artifact_path(self, name: str) -> Path:
        ...


__all__ = [
    "Analyzer",
    "Artifact",
    "Context",
    "Format",
    "FormatCodec",
    "Generator",
    "Media",
    "PathLike",
    "PipelineStep",
    "ProjectStore",
    "Renderer",
]
