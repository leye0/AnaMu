"""Registre de plugins : analyzers / generators / codecs / renderers par nom.

Ajouter un algorithme = enregistrer un module, sans toucher au pipeline.
"""

from __future__ import annotations

from typing import Callable, Generic, Iterable, TypeVar

T = TypeVar("T")


class PluginRegistry(Generic[T]):
    """Registre nom -> fabrique d'adaptateur."""

    def __init__(self, kind: str) -> None:
        self.kind = kind
        self._factories: dict[str, Callable[[], T]] = {}

    def register(self, name: str, factory: Callable[[], T], *, overwrite: bool = False) -> None:
        if not name or not isinstance(name, str):
            raise ValueError("nom de plugin invalide")
        if not callable(factory):
            raise TypeError("factory doit etre callable")
        if name in self._factories and not overwrite:
            raise ValueError(f"plugin {self.kind} deja enregistre: {name!r}")
        self._factories[name] = factory

    def decorator(self, name: str, *, overwrite: bool = False) -> Callable[[Callable[[], T]], Callable[[], T]]:
        def _wrap(factory: Callable[[], T]) -> Callable[[], T]:
            self.register(name, factory, overwrite=overwrite)
            return factory

        return _wrap

    def get(self, name: str) -> Callable[[], T]:
        try:
            return self._factories[name]
        except KeyError:
            known = ", ".join(sorted(self._factories)) or "<vide>"
            raise KeyError(f"plugin {self.kind} inconnu: {name!r} (connus: {known})") from None

    def create(self, name: str) -> T:
        return self.get(name)()

    def names(self) -> tuple[str, ...]:
        return tuple(sorted(self._factories))

    def __contains__(self, name: object) -> bool:
        return name in self._factories

    def __len__(self) -> int:
        return len(self._factories)

    def __iter__(self) -> Iterable[str]:
        return iter(sorted(self._factories))


ANALYZERS: PluginRegistry = PluginRegistry("analyzer")
GENERATORS: PluginRegistry = PluginRegistry("generator")
CODECS: PluginRegistry = PluginRegistry("codec")
RENDERERS: PluginRegistry = PluginRegistry("renderer")


def register_defaults() -> None:
    """Enregistre les adaptateurs fournis par la distribution AnaMu."""
    from anamu_pipeline.analysis import register as register_analysis
    from anamu_pipeline.generation import register as register_generation
    from anamu_pipeline.io import register as register_io
    from anamu_pipeline.render import register as register_render

    register_analysis()
    register_generation()
    register_io()
    register_render()


__all__ = [
    "ANALYZERS",
    "CODECS",
    "GENERATORS",
    "PluginRegistry",
    "RENDERERS",
    "register_defaults",
]
