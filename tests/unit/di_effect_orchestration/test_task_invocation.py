"""Tests for di_effect_orchestration.runtime.task_invocation."""

# ============================================================================
# Imports
# ============================================================================

import sys
from pathlib import Path

import pytest

import di_effect_orchestration.runtime.task_invocation as module
from tests._namespace import module_double

# ============================================================================
# Tests
# ============================================================================


def test_run_task_callable_resolves_importable_reference(monkeypatch: pytest.MonkeyPatch) -> None:
    fake_module = module_double('tests_fake_tasks')

    def add_one(value: int) -> int:
        return value + 1

    fake_module.add_one = add_one
    monkeypatch.setitem(sys.modules, 'tests_fake_tasks', fake_module)

    payload = module.run_task_callable(
        task_name='add',
        callable_ref='tests_fake_tasks.add_one',
        inputs=(1,),
        io_kind='compute',
    )

    assert payload == {
        'task_id': 'add',
        'callable': 'tests_fake_tasks.add_one',
        'io_kind': 'compute',
        'result': 2,
    }


def test_main_writes_payload(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    fake_module = module_double('tests_fake_tasks_cli')

    def render(value: str) -> str:
        return value.upper()

    fake_module.render = render
    monkeypatch.setitem(sys.modules, 'tests_fake_tasks_cli', fake_module)
    output = tmp_path / 'task.json'

    exit_code = module.main(
        [
            '--task',
            'render',
            '--callable',
            'tests_fake_tasks_cli.render',
            '--inputs-json',
            '["ok"]',
            '--output-json',
            str(output),
        ]
    )

    assert exit_code == 0
    assert '"result": "OK"' in output.read_text(encoding='utf-8')
