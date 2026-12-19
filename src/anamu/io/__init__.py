"""Entrees/sorties : WAV, MIDI SMF, JSON Score, sniffing de format."""

from __future__ import annotations

from anamu.contracts.ports import Format
from anamu.contracts.registry import CODECS
from anamu.io.jsonio import ScoreJsonCodec, read_score_json, write_score_json
from anamu.io.midi import MIDI_FORMAT, MidiCodec, read_midi, write_midi
from anamu.io.sniff import FormatSniffer, sniff
from anamu.io.wav import WAV_FORMAT, WavCodec, read_wav, write_wav

__all__ = [
    "MIDI_FORMAT",
    "WAV_FORMAT",
    "FormatSniffer",
    "MidiCodec",
    "ScoreJsonCodec",
    "WavCodec",
    "read_midi",
    "read_score_json",
    "read_wav",
    "register",
    "sniff",
    "write_midi",
    "write_score_json",
    "write_wav",
]


def register() -> None:
    """Enregistre les codecs IO dans le registre global."""
    CODECS.register("midi", MidiCodec, overwrite=True)
    CODECS.register("wav", WavCodec, overwrite=True)
    CODECS.register("score-json", ScoreJsonCodec, overwrite=True)
