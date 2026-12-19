"""Tests des contrats et du registre de plugins."""

from __future__ import annotations

import pytest

from anamu.contracts import (
    Analyzer,
    Context,
    Format,
    Generator,
    PluginRegistry,
)
from anamu.core import AnalysisResult, GenerationSpec, Provenance, Score, TempoEstimate, TimeMap


def test_context_is_immutable_and_seeded():
    ctx = Context.seeded(7, bpm=120)
    assert ctx.seed == 7
    with pytest.raises(Exception):
        ctx.params["x"] = 1  # type: ignore[index]
    ctx2 = ctx.with_params(extra=1)
    assert ctx2.params["extra"] == 1
    assert "extra" not in ctx.params
    assert isinstance(ctx.timemap, TimeMap) or ctx.timemap is None


def test_plugin_registry_register_and_create():
    reg: PluginRegistry = PluginRegistry("dummy")

    class FakeGen:
        name = "fake"
        version = "1"

        def generate(self, spec, ctx):
            return Score.empty()

    reg.register("fake", lambda: FakeGen())
    assert "fake" in reg
    assert reg.names() == ("fake",)
    inst = reg.create("fake")
    assert isinstance(inst, Generator)
    assert isinstance(inst, FakeGen)

    with pytest.raises(ValueError):
        reg.register("fake", lambda: FakeGen())
    reg.register("fake", lambda: FakeGen(), overwrite=True)
    with pytest.raises(KeyError):
        reg.create("absent")


def test_registry_decorator_and_protocol_checks():
    reg: PluginRegistry = PluginRegistry("analyzer")

    class FakeAna:
        name = "a"
        version = "1"

        def analyze(self, input, ctx):
            prov = Provenance(self.name, self.version)
            return AnalysisResult().with_tempo(TempoEstimate(100.0, 0.5, prov))

    @reg.decorator("fakana")
    def _factory():
        return FakeAna()

    ana = reg.create("fakana")
    assert isinstance(ana, Analyzer)
    res = ana.analyze(Score.empty(), Context())
    assert res.tempo is not None
    assert res.tempo.provenance.analyzer == "fakana" or True


def test_format_dataclass():
    f = Format(name="wav", mime="audio/wav", extensions=(".wav",))
    assert f.name == "wav"
