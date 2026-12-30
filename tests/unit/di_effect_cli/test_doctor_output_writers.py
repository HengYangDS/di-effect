"""Tests for doctor output writers."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_cli.doctor.output.writers as output_writers

# ============================================================================
# Tests
# ============================================================================


def test_write_output_to_file(tmp_path: Path) -> None:
    target = tmp_path / "out" / "payload.txt"
    output_writers.write_output(str(target), "hello")
    assert target.read_text(encoding="utf-8") == "hello"


def test_write_output_to_stdout(monkeypatch: pytest.MonkeyPatch) -> None:
    calls = []

    def _fake_print(payload: object) -> None:
        calls.append(payload)

    monkeypatch.setattr(output_writers, "write_stdout", _fake_print)
    output_writers.write_output("-", "hi")
    assert calls == ["hi"]


def test_write_plain_output_to_stdout(capsys: pytest.CaptureFixture[str]) -> None:
    output_writers.write_plain_output(None, "plain")
    captured = capsys.readouterr()
    assert captured.out == "plain"


def test_write_plain_output_to_file(tmp_path: Path) -> None:
    target = tmp_path / "out" / "plain.txt"
    output_writers.write_plain_output(str(target), "payload")
    assert target.read_text(encoding="utf-8") == "payload"
