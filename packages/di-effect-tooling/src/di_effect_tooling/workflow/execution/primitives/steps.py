"""Step execution helpers for script workflows.

Responsibility: Execute labeled command steps with shared serial/parallel behavior.
Usage: Use in script runners to avoid duplicating command-loop orchestration.
Boundary: No policy-specific filtering; callers decide step selection.
"""

# ============================================================================
# Imports
# ============================================================================

import sys
from collections.abc import Callable
from collections.abc import Mapping
from collections.abc import Sequence
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from di_effect_stdlib.runtime.parallel import available_cpu_count
from di_effect_tooling.process.commands.execution.run import run_command
from di_effect_tooling.process.commands.results.access import command_exit_code

# ============================================================================
# Definition Bindings
# ============================================================================

_MAX_WORKER_CAP = 4
_StepEmitFn = Callable[[str], None]
_StepExecuteFn = Callable[[Sequence[str], Mapping[str, str] | None, Path], int]

# ============================================================================
# Public API
# ============================================================================


def run_labeled_command(
    label: str,
    command: Sequence[str],
    *,
    cwd: Path,
    env: Mapping[str, str] | None = None,
    emit: _StepEmitFn | None = None,
    execute: _StepExecuteFn | None = None,
    emit_failure: bool = True,
) -> int:
    """Run a labeled command step."""
    emit_fn = emit or _default_emit
    execute_fn = execute or _default_execute
    emit_fn(f'{label}...')
    exit_code = execute_fn(command, env, cwd)
    if emit_failure and exit_code != 0:
        emit_fn(f'Failed: {label} (exit code {exit_code})')
    return exit_code


def run_labeled_steps_serial(
    steps: Sequence[Mapping[str, object]],
    *,
    cwd: Path,
    env: Mapping[str, str] | None = None,
    emit: _StepEmitFn | None = None,
    execute: _StepExecuteFn | None = None,
    stop_on_failure: bool = True,
    emit_failure: bool = True,
) -> int:
    """Run labeled steps sequentially."""
    failure_code = 0
    for step in steps:
        label, command = _normalize_step(step)
        exit_code = run_labeled_command(
            label,
            command,
            cwd=cwd,
            env=env,
            emit=emit,
            execute=execute,
            emit_failure=emit_failure,
        )
        if exit_code == 0:
            continue
        if failure_code == 0:
            failure_code = exit_code
        if stop_on_failure:
            return failure_code
    return failure_code


def run_labeled_steps_with_records(
    steps: Sequence[Mapping[str, object]],
    *,
    cwd: Path,
    env: Mapping[str, str] | None = None,
    emit: _StepEmitFn | None = None,
    execute: _StepExecuteFn | None = None,
    continue_on_failure: bool = True,
    emit_failure_for_required: bool = True,
) -> tuple[list[dict[str, object]], int]:
    """Run labeled steps and collect execution records."""
    records: list[dict[str, object]] = []
    failure_code = 0
    for step in steps:
        label, command = _normalize_step(step)
        required = bool(step.get('required', True))
        exit_code = run_labeled_command(
            label,
            command,
            cwd=cwd,
            env=env,
            emit=emit,
            execute=execute,
            emit_failure=required and emit_failure_for_required,
        )
        records.append(
            {
                'label': label,
                'required': required,
                'exit_code': exit_code,
                'command': list(command),
            }
        )
        if exit_code == 0:
            continue
        if required and failure_code == 0:
            failure_code = exit_code
        if required and not continue_on_failure:
            break
    return records, failure_code


def resolve_parallel_workers(
    task_count: int,
    override: int | None = None,
    *,
    cap: int = _MAX_WORKER_CAP,
) -> int:
    """Resolve parallel worker count for step execution."""
    if override is not None:
        return max(1, override)
    if task_count <= 1:
        return 1
    cpu_count = _os_cpu_count()
    return min(cap, cpu_count, task_count)


def run_labeled_steps_partitioned(
    steps: Sequence[Mapping[str, object]],
    *,
    cwd: Path,
    env: Mapping[str, str] | None = None,
    emit: _StepEmitFn | None = None,
    execute: _StepExecuteFn | None = None,
    primary_count: int = 0,
    max_workers: int | None = None,
    emit_failure: bool = True,
) -> int:
    """Run steps with serial primary phase and parallel secondary phase."""
    normalized = [_normalize_step(step) for step in steps]
    primary_len = max(0, primary_count)
    primary = normalized[:primary_len]
    secondary = normalized[primary_len:]

    primary_code = run_labeled_steps_serial(
        [{'label': label, 'command': command} for label, command in primary],
        cwd=cwd,
        env=env,
        emit=emit,
        execute=execute,
        stop_on_failure=True,
        emit_failure=emit_failure,
    )
    if primary_code != 0:
        return primary_code
    if not secondary:
        return 0

    emit_fn = emit or _default_emit
    execute_fn = execute or _default_execute
    workers = resolve_parallel_workers(len(secondary), max_workers)
    with ThreadPoolExecutor(max_workers=workers) as pool:
        futures = [
            pool.submit(
                run_labeled_command,
                label,
                command,
                cwd=cwd,
                env=env,
                emit=emit_fn,
                execute=execute_fn,
                emit_failure=emit_failure,
            )
            for label, command in secondary
        ]
        exit_codes = [future.result() for future in futures]
    for exit_code in exit_codes:
        if exit_code != 0:
            return exit_code
    return 0


# ============================================================================
# Private Helpers
# ============================================================================


def _normalize_step(step: Mapping[str, object]) -> tuple[str, tuple[str, ...]]:
    try:
        label_value = step['label']
        command_value = step['command']
    except KeyError as exc:
        raise ValueError(f'Step mapping missing required key: {exc.args[0]}') from None
    if not isinstance(label_value, str) or not label_value.strip():
        raise ValueError('Step label must be a non-empty string')
    if not isinstance(command_value, (list, tuple)):
        raise TypeError('Step command must be a list or tuple of strings')
    normalized_command: list[str] = []
    for part in command_value:
        if not isinstance(part, str) or not part:
            raise ValueError('Step command must contain non-empty string parts')
        normalized_command.append(part)
    return label_value, tuple(normalized_command)


def _default_emit(message: str) -> None:
    sys.stdout.write(f'{message}\n')
    sys.stdout.flush()


def _default_execute(
    command: Sequence[str],
    env: Mapping[str, str] | None,
    cwd: Path,
) -> int:
    env_map = dict(env) if env is not None else None
    result = run_command(
        command,
        cwd=cwd,
        env=env_map,
        check=False,
    )
    return command_exit_code(result)


def _os_cpu_count() -> int:
    return available_cpu_count(fallback=_MAX_WORKER_CAP)
