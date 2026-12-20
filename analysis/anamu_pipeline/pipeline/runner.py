"""Orchestration du pipeline : cache par hash, manifeste de run, reproductibilite."""

from __future__ import annotations

import json
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Mapping, Sequence

from anamu_pipeline.contracts.ports import Context, PipelineStep
from anamu_pipeline.pipeline.cache import StepCache, stable_hash
from anamu_pipeline.pipeline.steps import STEP_TYPES


@dataclass
class StepRecord:
    name: str
    input_hash: str
    output_hash: str
    cached: bool
    outputs: dict[str, Any] = field(default_factory=dict)
    duration_ms: int = 0
    error: str | None = None


@dataclass
class RunManifest:
    run_id: str
    started_at: float
    finished_at: float = 0.0
    steps: list[StepRecord] = field(default_factory=list)
    seed: int | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "run_id": self.run_id,
            "started_at": self.started_at,
            "finished_at": self.finished_at,
            "seed": self.seed,
            "steps": [
                {
                    "name": s.name,
                    "input_hash": s.input_hash,
                    "output_hash": s.output_hash,
                    "cached": s.cached,
                    "outputs": s.outputs,
                    "duration_ms": s.duration_ms,
                    "error": s.error,
                }
                for s in self.steps
            ],
        }


class PipelineRunner:
    """Execute une sequence d'etapes avec cache local et manifeste de run."""

    def __init__(
        self,
        cache: StepCache | None = None,
        workdir: Path | str = ".",
        ctx: Context | None = None,
    ) -> None:
        self.workdir = Path(workdir)
        self.workdir.mkdir(parents=True, exist_ok=True)
        self.cache = cache or StepCache(self.workdir / ".anamu-cache")
        self.ctx = ctx or Context()

    def run(
        self,
        steps: Sequence[PipelineStep],
        inputs: Mapping[str, Any] | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> RunManifest:
        inputs = dict(inputs or {})
        params = dict(params or {})
        started = time.time()
        run_id = stable_hash({"started": started, "inputs": inputs, "params": params})[:16]
        manifest = RunManifest(run_id=run_id, started_at=started, seed=self.ctx.seed)

        for step in steps:
            t0 = time.time()
            try:
                key = step.input_hash(inputs, params)
                cached = self.cache.get(key)
                if cached is not None:
                    outputs = dict(cached.get("outputs", {}))
                    record = StepRecord(
                        name=step.name,
                        input_hash=key,
                        output_hash=str(cached.get("output_hash", "")),
                        cached=True,
                        outputs=outputs,
                        duration_ms=0,
                    )
                else:
                    outputs = dict(step.run(inputs, params, self.ctx))
                    output_hash = stable_hash(outputs)
                    self.cache.put(key, {"output_hash": output_hash, "outputs": outputs})
                    record = StepRecord(
                        name=step.name,
                        input_hash=key,
                        output_hash=output_hash,
                        cached=False,
                        outputs=outputs,
                    )
                # propage les sorties vers les entrees des etapes suivantes
                inputs.update(outputs)
            except Exception as exc:  # noqa: BLE001 - le manifeste trace l'erreur
                record = StepRecord(
                    name=getattr(step, "name", type(step).__name__),
                    input_hash="",
                    output_hash="",
                    cached=False,
                    outputs={},
                    error=f"{type(exc).__name__}: {exc}",
                )
                manifest.steps.append(record)
                manifest.finished_at = time.time()
                raise
            record.duration_ms = int((time.time() - t0) * 1000)
            manifest.steps.append(record)

        manifest.finished_at = time.time()
        self.write_manifest(manifest)
        return manifest

    def write_manifest(self, manifest: RunManifest) -> Path:
        path = self.workdir / f"run-{manifest.run_id}.json"
        path.write_text(json.dumps(manifest.to_dict(), indent=2, sort_keys=True), encoding="utf-8")
        return path


def load_pipeline_file(path: Path | str) -> list[PipelineStep]:
    """Charge une description de pipeline (JSON ou YAML) en etapes executables."""
    p = Path(path)
    text = p.read_text(encoding="utf-8")
    if p.suffix.lower() in (".yaml", ".yml"):
        import yaml

        data = yaml.safe_load(text)
    else:
        data = json.loads(text)
    return build_steps(data)


def build_steps(data: Mapping[str, Any] | Sequence[Mapping[str, Any]]) -> list[PipelineStep]:
    """Construit les etapes a partir d'une liste `[{type, inputs, params}, ...]`."""
    if isinstance(data, Mapping):
        raw_steps = data.get("steps", [])
    else:
        raw_steps = data
    steps: list[PipelineStep] = []
    for raw in raw_steps:
        kind = raw.get("type")
        if kind not in STEP_TYPES:
            raise ValueError(f"type d'etape inconnu: {kind!r} (connus: {sorted(STEP_TYPES)})")
        step = STEP_TYPES[kind]()
        step = _BoundStep(step, inputs=dict(raw.get("inputs", {})), params=dict(raw.get("params", {})))
        steps.append(step)
    return steps


class _BoundStep:
    """Etape avec entrees/parametres lies par la description de pipeline."""

    def __init__(self, inner: PipelineStep, inputs: Mapping[str, Any], params: Mapping[str, Any]) -> None:
        self.inner = inner
        self.bound_inputs = dict(inputs)
        self.bound_params = dict(params)
        self.name = inner.name

    def input_hash(self, inputs: Mapping[str, Any], params: Mapping[str, Any]) -> str:
        merged = {**inputs, **self.bound_inputs}
        merged_params = {**params, **self.bound_params}
        return self.inner.input_hash(merged, merged_params)

    def run(self, inputs: Mapping[str, Any], params: Mapping[str, Any], ctx: Context) -> Mapping[str, Any]:
        merged = {**inputs, **self.bound_inputs}
        merged_params = {**params, **self.bound_params}
        return self.inner.run(merged, merged_params, ctx)


def run_pipeline_file(path: Path | str, workdir: Path | str = ".", ctx: Context | None = None) -> RunManifest:
    steps = load_pipeline_file(path)
    runner = PipelineRunner(workdir=workdir, ctx=ctx)
    return runner.run(steps)
