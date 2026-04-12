"""Tests for di_effect_tooling.repo.task_execution_store."""

# ============================================================================
# Imports
# ============================================================================

import json
from pathlib import Path

import di_effect_tooling.repo.task_execution_store as module
from di_effect_stdlib.io.text import write_text
from tests._json import load_json_mapping_file

# ============================================================================
# Tests
# ============================================================================


def test_read_json_retries_transient_decode_errors(monkeypatch, tmp_path: Path) -> None:
    path = tmp_path / 'executions.json'
    write_text(path, '{"executions": {"exec-1": {"task_id": "task-1"}}}\n')
    real_load = module.json.load
    calls = {'count': 0}

    def _flaky_load(handle):
        if calls['count'] == 0:
            calls['count'] += 1
            raise json.JSONDecodeError('transient', '{', 0)
        return real_load(handle)

    monkeypatch.setattr(module.json, 'load', _flaky_load)
    monkeypatch.setattr(module.time, 'sleep', lambda _seconds: None)

    payload = module._read_json(path)  # noqa: SLF001

    assert payload == {'executions': {'exec-1': {'task_id': 'task-1'}}}
    assert calls['count'] == 1


def test_write_json_uses_atomic_replace(monkeypatch, tmp_path: Path) -> None:
    path = tmp_path / 'executions.json'
    calls = []
    real_replace = module.os.replace

    def _record_replace(src: str, dst: str) -> None:
        calls.append((Path(src), Path(dst)))
        real_replace(src, dst)

    monkeypatch.setattr(module.os, 'replace', _record_replace)

    module._write_json(  # noqa: SLF001
        path,
        {'executions': {'exec-1': {'task_id': 'task-1'}}},
    )

    assert path.exists()
    assert load_json_mapping_file(path) == {'executions': {'exec-1': {'task_id': 'task-1'}}}
    assert len(calls) == 1
    assert calls[0][1] == path
    assert calls[0][0].name.startswith('executions.json.')
    assert calls[0][0].name.endswith('.tmp')
    assert not list(tmp_path.glob('executions.json.*.tmp'))
