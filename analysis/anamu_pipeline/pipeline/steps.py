"""Etapes de pipeline concretes : analyse, generation, rendu, ecriture."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Mapping

from anamu_pipeline.contracts.ports import Context
from anamu_pipeline.core import AnalysisResult, GenerationSpec, Score
from anamu_pipeline.core.audio import AudioBuffer
from anamu_pipeline.io import read_midi, read_score_json, read_wav, write_midi, write_score_json, write_wav
from anamu_pipeline.pipeline.cache import stable_hash


def _load_media(path: Path) -> Score | AudioBuffer:
    suffix = path.suffix.lower()
    if suffix in (".mid", ".midi", ".smf"):
        return read_midi(path)
    if suffix in (".wav", ".wave"):
        return read_wav(path)
    if suffix == ".json":
        return read_score_json(path)
    raise ValueError(f"format non supporte pour l'entree: {path}")


def _resolve_input(inputs: Mapping[str, Any]) -> Path:
    for key in ("input", "score_path", "audio_path", "path"):
        if key in inputs and inputs[key]:
            return Path(inputs[key])
    raise KeyError("aucune entree de fichier (input/score_path/audio_path/path)")


def _resolve_output(inputs: Mapping[str, Any], default: Path, exclude: Path | None = None) -> Path:
    for key in ("out_audio", "out", "output"):
        if key in inputs and inputs[key]:
            cand = Path(inputs[key])
            if exclude is None or cand != exclude:
                return cand
    return default


class AnalyzeStep:
    """Etape `analyze` : media -> AnalysisResult (serialise en JSON)."""

    name = "analyze"

    def __init__(self, chain: Any | None = None) -> None:
        if chain is None:
            from anamu_pipeline.analysis import AnalysisChain

            chain = AnalysisChain()
        self.chain = chain

    def input_hash(self, inputs: Mapping[str, Any], params: Mapping[str, Any]) -> str:
        src = _resolve_input(inputs)
        payload = {
            "input": str(src),
            "size": src.stat().st_size if src.is_file() else 0,
            "params": dict(params),
        }
        return stable_hash(payload)

    def run(self, inputs: Mapping[str, Any], params: Mapping[str, Any], ctx: Context) -> Mapping[str, Any]:
        src = _resolve_input(inputs)
        media = _load_media(src)
        ctx2 = ctx.with_params(**dict(params))
        if isinstance(media, Score):
            ctx2 = Context(timemap=media.timemap, seed=ctx.seed, params=ctx2.params)
        elif ctx.timemap is None:
            ctx2 = Context(timemap=None, seed=ctx.seed, params=ctx2.params)
        result: AnalysisResult = self.chain.analyze(media, ctx2)
        return {"analysis": result.to_dict()}


class GenerateStep:
    """Etape `generate` : GenerationSpec -> Score (fichier MIDI/JSON)."""

    name = "generate"

    def __init__(self, generator: Any | None = None) -> None:
        if generator is None:
            from anamu_pipeline.generation import MelodicComposer

            generator = MelodicComposer()
        self.generator = generator

    def input_hash(self, inputs: Mapping[str, Any], params: Mapping[str, Any]) -> str:
        return stable_hash({"spec": dict(inputs.get("spec", {})), "params": dict(params)})

    def run(self, inputs: Mapping[str, Any], params: Mapping[str, Any], ctx: Context) -> Mapping[str, Any]:
        spec_data = dict(inputs["spec"])
        spec = GenerationSpec.from_mapping(spec_data)
        score = self.generator.generate(spec, ctx)
        out = Path(inputs.get("out", "out.mid"))
        out.parent.mkdir(parents=True, exist_ok=True)
        if out.suffix.lower() == ".json":
            write_score_json(out, score)
        else:
            write_midi(out, score)
        return {"score_path": str(out), "n_notes": len(score.all_notes), "seed": spec.seed}


class RenderStep:
    """Etape `render` : Score -> AudioBuffer (WAV)."""

    name = "render"

    def __init__(self, renderer: Any | None = None) -> None:
        if renderer is None:
            from anamu_pipeline.render import ScoreRenderer

            renderer = ScoreRenderer()
        self.renderer = renderer

    def input_hash(self, inputs: Mapping[str, Any], params: Mapping[str, Any]) -> str:
        src = _resolve_input(inputs)
        return stable_hash(
            {
                "input": str(src),
                "size": src.stat().st_size if src.is_file() else 0,
                "params": dict(params),
            }
        )

    def run(self, inputs: Mapping[str, Any], params: Mapping[str, Any], ctx: Context) -> Mapping[str, Any]:
        src = _resolve_input(inputs)
        media = _load_media(src)
        if not isinstance(media, Score):
            raise TypeError("RenderStep attend un Score en entree")
        out = _resolve_output(inputs, default=src.with_suffix(".wav"), exclude=src)
        out.parent.mkdir(parents=True, exist_ok=True)
        ctx2 = Context(timemap=media.timemap, seed=ctx.seed, params={**ctx.params, **dict(params)})
        buf: AudioBuffer = self.renderer.render(media, ctx2)
        write_wav(out, buf)
        return {
            "audio_path": str(out),
            "n_frames": buf.n_frames,
            "duration_seconds": buf.duration_seconds,
            "sample_rate": buf.sample_rate,
        }


class WriteJsonStep:
    """Etape `write-json` : ecrit un artefact JSON (resultat d'analyse, etc.)."""

    name = "write-json"

    def input_hash(self, inputs: Mapping[str, Any], params: Mapping[str, Any]) -> str:
        return stable_hash({"inputs": dict(inputs), "params": dict(params)})

    def run(self, inputs: Mapping[str, Any], params: Mapping[str, Any], ctx: Context) -> Mapping[str, Any]:
        import json

        out = Path(inputs.get("out", "out.json"))
        out.parent.mkdir(parents=True, exist_ok=True)
        payload = inputs.get("data", {})
        out.write_text(json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=False), encoding="utf-8")
        return {"path": str(out)}


STEP_TYPES = {
    "analyze": AnalyzeStep,
    "generate": GenerateStep,
    "render": RenderStep,
    "write-json": WriteJsonStep,
}
