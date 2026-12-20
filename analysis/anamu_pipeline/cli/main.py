"""CLI AnaMu : analyze | generate | render | run | plugins | info."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Sequence

from anamu_pipeline import __version__
from anamu_pipeline.contracts import Context


def _load_data(path: Path) -> dict[str, Any]:
    text = path.read_text(encoding="utf-8")
    if path.suffix.lower() in (".yaml", ".yml"):
        import yaml

        data = yaml.safe_load(text)
    else:
        data = json.loads(text)
    if not isinstance(data, dict):
        raise ValueError(f"attendu un objet JSON/YAML dans {path}")
    return data


def _emit(data: Any, out: Path | None) -> None:
    text = json.dumps(data, indent=2, sort_keys=True, ensure_ascii=False)
    if out is None:
        print(text)
    else:
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(text + "\n", encoding="utf-8")
        print(f"ecrit: {out}")


def cmd_analyze(args: argparse.Namespace) -> int:
    from anamu_pipeline.analysis import AnalysisChain
    from anamu_pipeline.contracts.registry import ANALYZERS, register_defaults
    from anamu_pipeline.io import read_midi, read_score_json, read_wav, sniff

    register_defaults()
    src = Path(args.input)
    fmt = sniff(src)
    if fmt is None:
        print(f"erreur: format non reconnu: {src}", file=sys.stderr)
        return 2
    if fmt.name == "wav":
        media = read_wav(src)
    elif fmt.name == "midi":
        media = read_midi(src)
    elif fmt.name == "score-json":
        media = read_score_json(src)
    else:
        print(f"erreur: format non gere: {fmt.name}", file=sys.stderr)
        return 2

    chain = AnalysisChain()
    ctx = Context(params={})
    result = chain.analyze(media, ctx)
    payload = result.to_dict()
    payload["source"] = str(src)
    payload["format"] = fmt.name
    payload["analyzers"] = list(ANALYZERS.names())
    _emit(payload, Path(args.out) if args.out else None)
    return 0


def cmd_generate(args: argparse.Namespace) -> int:
    from anamu_pipeline.contracts.registry import register_defaults
    from anamu_pipeline.core import GenerationSpec
    from anamu_pipeline.generation import MelodicComposer
    from anamu_pipeline.io import write_midi, write_score_json, write_wav
    from anamu_pipeline.render import ScoreRenderer

    register_defaults()
    if args.spec:
        data = _load_data(Path(args.spec))
    else:
        data = {}
    if args.seed is not None:
        data["seed"] = args.seed
    if args.length is not None:
        data["length_beats"] = args.length
    if args.tempo is not None:
        data["tempo_bpm"] = args.tempo
    if args.key is not None:
        data["tonic"] = args.key
    if args.mode is not None:
        data["mode"] = args.mode
    if args.progression:
        data["chord_progression"] = list(args.progression)
    data.setdefault("seed", 42)
    data.setdefault("length_beats", 16.0)

    spec = GenerationSpec.from_mapping(data)
    composer = MelodicComposer()
    score = composer.generate(spec, Context.seeded(spec.seed))

    out = Path(args.out) if args.out else Path(f"out-{spec.seed}.mid")
    out.parent.mkdir(parents=True, exist_ok=True)
    suffix = out.suffix.lower()
    if suffix == ".json":
        write_score_json(out, score)
    elif suffix in (".wav", ".wave"):
        buf = ScoreRenderer(sample_rate=args.sample_rate).render(score, Context.seeded(spec.seed))
        write_wav(out, buf)
    else:
        write_midi(out, score)

    print(f"genere: {out} ({len(score.all_notes)} notes, seed={spec.seed}, {spec.tonic} {spec.mode})")
    return 0


def cmd_render(args: argparse.Namespace) -> int:
    from anamu_pipeline.contracts.registry import register_defaults
    from anamu_pipeline.io import read_midi, read_score_json, write_wav
    from anamu_pipeline.render import ScoreRenderer

    register_defaults()
    src = Path(args.input)
    if src.suffix.lower() == ".json":
        score = read_score_json(src)
    else:
        score = read_midi(src)

    ctx = Context(params={"sample_rate": args.sample_rate, "channels": args.channels})
    if args.tempo is not None:
        score = score.with_metadata(tempo_override=args.tempo)
    buf = ScoreRenderer(sample_rate=args.sample_rate).render(score, ctx)
    out = Path(args.out) if args.out else src.with_suffix(".wav")
    out.parent.mkdir(parents=True, exist_ok=True)
    write_wav(out, buf)
    print(f"rendu: {out} ({buf.duration_seconds:.2f}s, {buf.sample_rate} Hz, {buf.n_channels} ch)")
    return 0


def cmd_run(args: argparse.Namespace) -> int:
    from anamu_pipeline.contracts.registry import register_defaults
    from anamu_pipeline.pipeline import run_pipeline_file

    register_defaults()
    manifest = run_pipeline_file(args.pipeline, workdir=args.workdir)
    n_cached = sum(1 for s in manifest.steps if s.cached)
    print(f"run {manifest.run_id}: {len(manifest.steps)} etapes ({n_cached} en cache)")
    for s in manifest.steps:
        status = "cache" if s.cached else "ok"
        print(f"  [{status}] {s.name} {s.output_hash[:12]} ({s.duration_ms} ms)")
    return 0


def cmd_plugins(args: argparse.Namespace) -> int:
    from anamu_pipeline.contracts.registry import (
        ANALYZERS,
        CODECS,
        GENERATORS,
        RENDERERS,
        register_defaults,
    )

    register_defaults()
    for kind, reg in (
        ("analyzers", ANALYZERS),
        ("generators", GENERATORS),
        ("codecs", CODECS),
        ("renderers", RENDERERS),
    ):
        print(f"{kind}: {', '.join(reg.names()) or '(vide)'}")
    return 0


def cmd_info(args: argparse.Namespace) -> int:
    from anamu_pipeline.io import sniff

    src = Path(args.input)
    if not src.is_file():
        print(f"erreur: fichier introuvable: {src}", file=sys.stderr)
        return 2
    fmt = sniff(src)
    info: dict[str, Any] = {"path": str(src), "format": fmt.name if fmt else None}
    if fmt and fmt.name == "midi":
        from anamu_pipeline.io import read_midi

        score = read_midi(src)
        info.update(
            {
                "tracks": [t.name for t in score.tracks],
                "n_notes": len(score.all_notes),
                "duration_seconds": score.duration_seconds,
                "ticks_per_beat": score.ticks_per_beat,
                "tempo_events": len(score.timemap.tempo_events),
            }
        )
    elif fmt and fmt.name == "wav":
        from anamu_pipeline.io import read_wav

        buf = read_wav(src)
        info.update(
            {
                "sample_rate": buf.sample_rate,
                "channels": buf.n_channels,
                "n_frames": buf.n_frames,
                "duration_seconds": buf.duration_seconds,
                "peak": buf.peak(),
                "rms": buf.rms(),
            }
        )
    elif fmt and fmt.name == "score-json":
        from anamu_pipeline.io import read_score_json

        score = read_score_json(src)
        info.update({"tracks": [t.name for t in score.tracks], "n_notes": len(score.all_notes)})
    _emit(info, None)
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="anamu",
        description="AnaMu — analyse et creation musicale algorithmique",
    )
    p.add_argument("--version", action="version", version=f"anamu {__version__}")
    sub = p.add_subparsers(dest="command", required=True)

    pa = sub.add_parser("analyze", help="analyse un fichier audio/MIDI/JSON")
    pa.add_argument("input")
    pa.add_argument("--out", help="fichier JSON de sortie")
    pa.set_defaults(func=cmd_analyze)

    pg = sub.add_parser("generate", help="genere un Score a partir d'une spec")
    pg.add_argument("--spec", help="fichier spec JSON/YAML")
    pg.add_argument("--seed", type=int)
    pg.add_argument("--length", type=float, help="longueur en battements")
    pg.add_argument("--tempo", type=float)
    pg.add_argument("--key", help="tonique (ex: C, F#)")
    pg.add_argument("--mode", help="mode (major, minor, dorian, ...)")
    pg.add_argument("--progression", nargs="*", help="progression d'accords (ex: I V vi IV)")
    pg.add_argument("--out", help="sortie .mid / .wav / .json")
    pg.add_argument("--sample-rate", type=int, default=44100)
    pg.set_defaults(func=cmd_generate)

    pr = sub.add_parser("render", help="rend un Score en WAV")
    pr.add_argument("input")
    pr.add_argument("--out")
    pr.add_argument("--sample-rate", type=int, default=44100)
    pr.add_argument("--channels", type=int, default=2)
    pr.add_argument("--tempo", type=float)
    pr.set_defaults(func=cmd_render)

    pu = sub.add_parser("run", help="execute un pipeline JSON/YAML")
    pu.add_argument("pipeline")
    pu.add_argument("--workdir", default=".")
    pu.set_defaults(func=cmd_run)

    pp = sub.add_parser("plugins", help="liste les plugins enregistres")
    pp.set_defaults(func=cmd_plugins)

    pi = sub.add_parser("info", help="affiche les infos d'un fichier")
    pi.add_argument("input")
    pi.set_defaults(func=cmd_info)

    return p


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(list(argv) if argv is not None else None)
    try:
        return int(args.func(args))
    except FileNotFoundError as exc:
        print(f"erreur: {exc}", file=sys.stderr)
        return 2
    except ValueError as exc:
        print(f"erreur: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
