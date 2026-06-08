"""Tests for di_effect_tooling.workflow.execution.primitives.steps."""

# ============================================================================
# Imports
# ============================================================================

import time
from collections.abc import Mapping
from collections.abc import Sequence
from io import StringIO
from pathlib import Path

import pytest

from di_effect_tooling.workflow.execution.primitives.steps import resolve_parallel_workers
from di_effect_tooling.workflow.execution.primitives.steps import run_labeled_command
from di_effect_tooling.workflow.execution.primitives.steps import run_labeled_steps_partitioned
from di_effect_tooling.workflow.execution.primitives.steps import run_labeled_steps_serial
from di_effect_tooling.workflow.execution.primitives.steps import run_labeled_steps_with_records

# ============================================================================
# Tests
# ============================================================================


def test_run_labeled_steps_serial_stops_on_failure() -> None:
    calls: list[tuple[str, ...]] = []

    def execute(command: Sequence[str], env: Mapping[str, str] | None, cwd: Path) -> int:
        del env, cwd
        calls.append(tuple(command))
        return 2 if command[0] == 'fail' else 0

    steps = [
        {'label': 'step-1', 'command': ['ok']},
        {'label': 'step-2', 'command': ['fail']},
        {'label': 'step-3', 'command': ['never']},
    ]
    exit_code = run_labeled_steps_serial(
        steps,
        cwd=Path(),
        emit=lambda message: None,
        execute=execute,
    )
    assert exit_code == 2
    assert calls == [('ok',), ('fail',)]


def test_run_labeled_steps_partitioned_short_circuits_after_primary_failure() -> None:
    calls: list[tuple[str, ...]] = []

    def execute(command: Sequence[str], env: Mapping[str, str] | None, cwd: Path) -> int:
        del env, cwd
        calls.append(tuple(command))
        return 3 if command[0] == 'primary-fail' else 0

    steps = [
        {'label': 'primary-1', 'command': ['primary-ok']},
        {'label': 'primary-2', 'command': ['primary-fail']},
        {'label': 'secondary-1', 'command': ['secondary-never']},
    ]
    exit_code = run_labeled_steps_partitioned(
        steps,
        cwd=Path(),
        emit=lambda message: None,
        execute=execute,
        primary_count=2,
        max_workers=2,
    )
    assert exit_code == 3
    assert calls == [('primary-ok',), ('primary-fail',)]


def test_run_labeled_steps_partitioned_returns_secondary_failure() -> None:
    calls: list[tuple[str, ...]] = []

    def execute(command: Sequence[str], env: Mapping[str, str] | None, cwd: Path) -> int:
        del env, cwd
        calls.append(tuple(command))
        return 5 if command[0] == 'secondary-fail' else 0

    steps = [
        {'label': 'primary', 'command': ['primary-ok']},
        {'label': 'secondary-1', 'command': ['secondary-ok']},
        {'label': 'secondary-2', 'command': ['secondary-fail']},
    ]
    exit_code = run_labeled_steps_partitioned(
        steps,
        cwd=Path(),
        emit=lambda message: None,
        execute=execute,
        primary_count=1,
        max_workers=2,
    )
    assert exit_code == 5
    assert calls[0] == ('primary-ok',)
    assert sorted(calls[1:]) == [('secondary-fail',), ('secondary-ok',)]


def test_run_labeled_steps_partitioned_flushes_default_secondary_labels(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls: list[tuple[str, ...]] = []

    class FlushCountingStdout(StringIO):
        def __init__(self) -> None:
            super().__init__()
            self.flush_count = 0

        def flush(self) -> None:
            self.flush_count += 1
            super().flush()

    stdout = FlushCountingStdout()

    def execute(command: Sequence[str], env: Mapping[str, str] | None, cwd: Path) -> int:
        del env, cwd
        calls.append(tuple(command))
        return 0

    monkeypatch.setattr('sys.stdout', stdout)
    exit_code = run_labeled_steps_partitioned(
        [
            {'label': 'primary', 'command': ['primary-ok']},
            {'label': 'secondary', 'command': ['secondary-ok']},
        ],
        cwd=Path(),
        execute=execute,
        primary_count=1,
        max_workers=1,
    )

    assert exit_code == 0
    assert calls == [('primary-ok',), ('secondary-ok',)]
    assert stdout.getvalue() == 'primary...\nsecondary...\n'
    assert stdout.flush_count == 2


def test_run_labeled_steps_partitioned_prefers_input_order_failure() -> None:
    calls: list[tuple[str, ...]] = []
    delays = {
        'secondary-first': 0.03,
        'secondary-second': 0.01,
    }
    exit_codes = {
        'secondary-first': 7,
        'secondary-second': 9,
    }

    def execute(command: Sequence[str], env: Mapping[str, str] | None, cwd: Path) -> int:
        del env, cwd
        calls.append(tuple(command))
        time.sleep(delays.get(command[0], 0.0))
        return exit_codes.get(command[0], 0)

    steps = [
        {'label': 'primary', 'command': ['primary-ok']},
        {'label': 'secondary-1', 'command': ['secondary-first']},
        {'label': 'secondary-2', 'command': ['secondary-second']},
    ]
    exit_code = run_labeled_steps_partitioned(
        steps,
        cwd=Path(),
        emit=lambda message: None,
        execute=execute,
        primary_count=1,
        max_workers=2,
    )

    assert exit_code == 7
    assert calls[0] == ('primary-ok',)
    assert sorted(calls[1:]) == [('secondary-first',), ('secondary-second',)]


def test_resolve_parallel_workers_obeys_override_and_cap() -> None:
    assert resolve_parallel_workers(0) == 1
    assert resolve_parallel_workers(10, override=0) == 1
    assert resolve_parallel_workers(10, override=8) == 8
    assert resolve_parallel_workers(10, cap=2) == 2


def test_run_labeled_steps_serial_requires_command_key() -> None:
    with pytest.raises(ValueError, match='Step mapping missing required key: command'):
        run_labeled_steps_serial(
            [{'label': 'missing-command'}],
            cwd=Path(),
            emit=lambda message: None,
        )


def test_run_labeled_steps_with_records_collects_and_returns_required_failure() -> None:
    calls: list[tuple[str, ...]] = []

    def execute(command: Sequence[str], env: Mapping[str, str] | None, cwd: Path) -> int:
        del env, cwd
        calls.append(tuple(command))
        if command[0] == 'required-fail':
            return 7
        if command[0] == 'optional-fail':
            return 9
        return 0

    steps = [
        {'label': 'step-1', 'command': ['ok']},
        {'label': 'step-2', 'command': ['optional-fail'], 'required': False},
        {'label': 'step-3', 'command': ['required-fail'], 'required': True},
        {'label': 'step-4', 'command': ['after-required-fail'], 'required': True},
    ]
    records, exit_code = run_labeled_steps_with_records(
        steps,
        cwd=Path(),
        emit=lambda message: None,
        execute=execute,
        continue_on_failure=False,
    )
    assert exit_code == 7
    assert [record['exit_code'] for record in records] == [0, 9, 7]
    assert calls == [('ok',), ('optional-fail',), ('required-fail',)]


def test_run_labeled_command_emits_failure_with_exit_code() -> None:
    emitted = []

    def execute(command: Sequence[str], env: Mapping[str, str] | None, cwd: Path) -> int:
        del command, env, cwd
        return 3

    exit_code = run_labeled_command(
        'demo-step',
        ['demo'],
        cwd=Path(),
        emit=emitted.append,
        execute=execute,
    )

    assert exit_code == 3
    assert emitted == [
        'demo-step...',
        'Failed: demo-step (exit code 3)',
    ]
