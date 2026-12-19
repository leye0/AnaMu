"""Tests de la CLI (mains en boite, sans sous-processus)."""

from __future__ import annotations

import json

from anamu.cli.main import main


def test_cli_plugins(capsys):
    assert main(["plugins"]) == 0
    out = capsys.readouterr().out
    assert "generators:" in out
    assert "melodic-composer" in out
    assert "codecs:" in out


def test_cli_generate_midi_and_info(tmp_path, capsys):
    out = tmp_path / "gen.mid"
    code = main(
        ["generate", "--seed", "21", "--length", "4", "--key", "G", "--mode", "minor", "--out", str(out)]
    )
    assert code == 0
    assert out.is_file()
    capsys.readouterr()

    assert main(["info", str(out)]) == 0
    info = json.loads(capsys.readouterr().out)
    assert info["format"] == "midi"
    assert info["n_notes"] > 0


def test_cli_generate_wav_and_analyze(tmp_path, capsys):
    wav = tmp_path / "gen.wav"
    code = main(
        ["generate", "--seed", "5", "--length", "4", "--tempo", "100", "--out", str(wav),
         "--sample-rate", "16000"]
    )
    assert code == 0
    assert wav.is_file()
    capsys.readouterr()

    out_json = tmp_path / "analysis.json"
    assert main(["analyze", str(wav), "--out", str(out_json)]) == 0
    assert out_json.is_file()
    data = json.loads(out_json.read_text())
    assert data["format"] == "wav"
    assert "tempo" in data


def test_cli_render_from_midi(tmp_path, capsys):
    mid = tmp_path / "r.mid"
    assert main(["generate", "--seed", "8", "--length", "4", "--out", str(mid)]) == 0
    capsys.readouterr()
    wav = tmp_path / "r.wav"
    assert main(["render", str(mid), "--out", str(wav), "--sample-rate", "16000"]) == 0
    assert wav.is_file()


def test_cli_run_pipeline(tmp_path, capsys):
    spec_out = tmp_path / "p.mid"
    wav_out = tmp_path / "p.wav"
    desc = {
        "steps": [
            {
                "type": "generate",
                "inputs": {
                    "spec": {"seed": 2, "length_beats": 4.0, "tempo_bpm": 120.0},
                    "out": str(spec_out),
                },
            },
            {
                "type": "render",
                "inputs": {"input": str(spec_out), "out": str(wav_out)},
                "params": {"sample_rate": 16000},
            },
        ]
    }
    pipe = tmp_path / "pipe.json"
    pipe.write_text(json.dumps(desc))
    assert main(["run", str(pipe), "--workdir", str(tmp_path / "work")]) == 0
    out = capsys.readouterr().out
    assert "run " in out
    assert spec_out.is_file() and wav_out.is_file()


def test_cli_analyze_unknown_file(tmp_path, capsys):
    bad = tmp_path / "x.bin"
    bad.write_bytes(b"not audio")
    assert main(["analyze", str(bad)]) == 2


def test_cli_missing_file(capsys):
    assert main(["info", "/does/not/exist.mid"]) in (2,)
