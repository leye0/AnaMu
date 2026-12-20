"""Sniffing de format : identification d'un fichier par magic bytes / extension."""

from __future__ import annotations

from pathlib import Path

from anamu_pipeline.contracts.ports import Format, PathLike


class FormatSniffer:
    """Detecte le format d'un fichier a partir de son contenu."""

    def __init__(self, codecs: list | None = None) -> None:
        if codecs is None:
            from anamu_pipeline.io.jsonio import ScoreJsonCodec
            from anamu_pipeline.io.midi import MidiCodec
            from anamu_pipeline.io.wav import WavCodec

            codecs = [MidiCodec(), WavCodec(), ScoreJsonCodec()]
        self.codecs = list(codecs)

    def sniff(self, path: PathLike) -> Format | None:
        p = Path(path)
        if not p.is_file():
            return None
        for codec in self.codecs:
            fmt = codec.sniff(p)
            if fmt is not None:
                return fmt
        return None

    def require(self, path: PathLike) -> Format:
        fmt = self.sniff(path)
        if fmt is None:
            raise ValueError(f"format de fichier non reconnu: {path}")
        return fmt


def sniff(path: PathLike) -> Format | None:
    return FormatSniffer().sniff(path)
