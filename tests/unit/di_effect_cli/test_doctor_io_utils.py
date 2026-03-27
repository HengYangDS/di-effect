"""Tests for doctor IO utilities."""

# ============================================================================
# Imports
# ============================================================================

import di_effect_cli.doctor.io_utils as io_utils

# ============================================================================
# Tests
# ============================================================================


def test_write_output_to_file(tmp_path):
    target = tmp_path / 'out' / 'payload.txt'
    io_utils.write_output(str(target), 'hello')
    assert target.read_text(encoding='utf-8') == 'hello'


def test_write_output_to_stdout(monkeypatch):
    calls = []

    def _fake_print(payload):
        calls.append(payload)

    monkeypatch.setattr(io_utils, 'rich_print', _fake_print)
    io_utils.write_output('-', 'hi')
    assert calls == ['hi']


def test_write_plain_output_to_stdout(capsys):
    io_utils.write_plain_output(None, 'plain')
    captured = capsys.readouterr()
    assert captured.out == 'plain'


def test_write_plain_output_to_file(tmp_path):
    target = tmp_path / 'out' / 'plain.txt'
    io_utils.write_plain_output(str(target), 'payload')
    assert target.read_text(encoding='utf-8') == 'payload'
