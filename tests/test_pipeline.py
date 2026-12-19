"""Tests du pipeline : cache, manifeste, etapes, store."""

from __future__ import annotations

import json

import pytest

from anamu.contracts import Context
from anamu.core import GenerationSpec
from anamu.pipeline import (
    AnalyzeStep,
    FileProjectStore,
    GenerateStep,
    InMemoryProjectStore,
    PipelineRunner,
    RenderStep,
    StepCache,
    build_steps,
    load_pipeline_file,
    run_pipeline_file,
    stable_hash,
)
from anamu.pipeline.steps import WriteJsonStep


def test_stable_hash_is_deterministic():
    a = stable_hash({"b": 1, "a": [1, 2, {"x": None}]})
    b = stable_hash({"a": [1, 2, {"x": None}], "b": 1})
    assert a == b
    assert len(a) == 64
    assert stable_hash({"a": 1}) != stable_hash({"a": 2})


def test_step_cache_roundtrip(tmp_path):
    cache = StepCache(tmp_path / "cache")
    key = cache.key_for("step", {"in": 1}, {"p": 2})
    assert cache.get(key) is None
    cache.put(key, {"output_hash": "abc", "outputs": {"x": 1}})
    hit = cache.get(key)
    assert hit is not None
    assert hit["outputs"]["x"] == 1


def test_pipeline_runner_caches_second_run(tmp_path):
    spec = GenerationSpec(seed=11, length_beats=4.0)
    steps = [GenerateStep(), RenderStep()]
    # GenerateStep lit inputs["spec"] et inputs["out"]
    runner = PipelineRunner(workdir=tmp_path / "work", ctx=Context.seeded(11))
    out_mid = tmp_path / "work" / "out.mid"
    out_wav = tmp_path / "work" / "out.wav"
    inputs = {"spec": spec.to_dict(), "out": str(out_mid)}

    m1 = runner.run(steps, inputs={"spec": spec.to_dict(), "out": str(out_mid)})
    assert len(m1.steps) == 2
    assert all(s.error is None for s in m1.steps)
    assert not any(s.cached for s in m1.steps)
    assert out_mid.is_file()

    # 2e run : GenerateStep en cache (memes entrees) mais RenderStep recoit score_path
    m2 = runner.run(
        [GenerateStep(), RenderStep()],
        inputs={"spec": spec.to_dict(), "out": str(out_mid)},
    )
    assert m2.steps[0].cached is True

    # manifeste ecrit sur disque
    manifests = list((tmp_path / "work").glob("run-*.json"))
    assert manifests
    data = json.loads(manifests[0].read_text())
    assert "steps" in data


def test_generate_and_render_steps(tmp_path):
    spec = GenerationSpec(seed=3, length_beats=4.0, tempo_bpm=100.0)
    gen = GenerateStep()
    ctx = Context.seeded(3)
    out_mid = tmp_path / "g.mid"
    res = gen.run({"spec": spec.to_dict(), "out": str(out_mid)}, {}, ctx)
    assert out_mid.is_file()
    assert res["n_notes"] > 0

    ren = RenderStep()
    out_wav = tmp_path / "g.wav"
    res2 = ren.run({"input": str(out_mid), "out": str(out_wav)}, {"sample_rate": 16000}, ctx)
    assert out_wav.is_file()
    assert res2["sample_rate"] == 16000
    assert res2["duration_seconds"] > 0


def test_analyze_step_on_midi(tmp_path):
    spec = GenerationSpec(seed=5, length_beats=4.0)
    gen = GenerateStep()
    out_mid = tmp_path / "a.mid"
    gen.run({"spec": spec.to_dict(), "out": str(out_mid)}, {}, Context.seeded(5))

    ana = AnalyzeStep()
    res = ana.run({"input": str(out_mid)}, {}, Context.seeded(5))
    assert "analysis" in res
    assert res["analysis"]["tempo"] is not None
    assert res["analysis"]["key"] is not None


def test_write_json_step(tmp_path):
    step = WriteJsonStep()
    out = tmp_path / "x.json"
    res = step.run({"out": str(out), "data": {"k": 1}}, {}, Context())
    assert out.is_file()
    assert json.loads(out.read_text())["k"] == 1


def test_build_steps_and_run_pipeline_file(tmp_path):
    spec = GenerationSpec(seed=7, length_beats=4.0)
    out_mid = tmp_path / "p.mid"
    out_wav = tmp_path / "p.wav"
    desc = {
        "steps": [
            {"type": "generate", "inputs": {"spec": spec.to_dict(), "out": str(out_mid)}},
            {"type": "render", "inputs": {"input": str(out_mid), "out": str(out_wav)},
             "params": {"sample_rate": 16000}},
        ]
    }
    pipe = tmp_path / "pipe.json"
    pipe.write_text(json.dumps(desc))
    steps = load_pipeline_file(pipe)
    assert len(steps) == 2
    manifest = run_pipeline_file(pipe, workdir=tmp_path / "work")
    assert len(manifest.steps) == 2
    assert out_wav.is_file()

    with pytest.raises(ValueError):
        build_steps({"steps": [{"type": "unknown"}]})


def test_project_store(tmp_path):
    store = FileProjectStore(tmp_path / "proj")
    store.save("project", {"title": "demo"})
    assert store.load("project")["title"] == "demo"
    path = store.save("meta", {"a": 1})
    assert path.is_file()
    assert store.load("meta")["a"] == 1

    mem = InMemoryProjectStore()
    mem.save("x", {"y": 2})
    assert mem.load("x")["y"] == 2
