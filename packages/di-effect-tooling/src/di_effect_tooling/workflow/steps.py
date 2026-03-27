"""Step execution helpers for script workflows.

Responsibility: Execute labeled command steps with shared serial/parallel behavior.
Usage: Use in script runners to avoid duplicating command-loop orchestration.
Boundary: No policy-specific filtering; callers decide step selection.
"""

# ============================================================================
# Imports
# ============================================================================

from concurrent.futures import ThreadPoolExecutor
from concurrent.futures import as_completed
from pathlib import Path
from typing import Callable
from typing import Dict
from typing import List
from typing import Mapping
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.process.commands import run_command

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'resolve_parallel_workers',
    'run_labeled_command',
    'run_labeled_steps_with_records',
    'run_labeled_steps_partitioned',
    'run_labeled_steps_serial',
]

# ============================================================================
# Types and Constants
# ============================================================================

_MAX_WORKER_CAP = 4
_StepEmitFn = Callable[[str], None]
_StepExecuteFn = Callable[[Sequence[str], Optional[Mapping[str, str]], Path], int]

# ============================================================================
# Public API
# ============================================================================


def run_labeled_command(
    label: str,
    command: Sequence[str],
    *,
    cwd: Path,
    env: Optional[Mapping[str, str]] = None,
    emit: Optional[_StepEmitFn] = None,
    execute: Optional[_StepExecuteFn] = None,
    emit_failure: bool = True,
) -> int:
    """Run a labeled command step.

    Args:
        label (str): Human-readable step label.
        command (Sequence[str]): Command argv.
        cwd (Path): Working directory.
        env (Optional[Mapping[str, str]]): Environment mapping.
        emit (Optional[_StepEmitFn]): Status output function.
        execute (Optional[_StepExecuteFn]): Command execution function.
        emit_failure (bool): Emit failure message when non-zero exit code is returned.

    Returns:
        int: Command exit code.
    """
    emit_fn = emit or emit_line
    execute_fn = execute or _default_execute
    emit_fn('{0}...'.format(label))
    exit_code = execute_fn(command, env, cwd)
    if emit_failure and exit_code != 0:
        emit_fn('Failed: {0} (exit code {1})'.format(label, exit_code))
    return exit_code


def run_labeled_steps_serial(
    steps: Sequence[Mapping[str, object]],
    *,
    cwd: Path,
    env: Optional[Mapping[str, str]] = None,
    emit: Optional[_StepEmitFn] = None,
    execute: Optional[_StepExecuteFn] = None,
    stop_on_failure: bool = True,
    emit_failure: bool = True,
) -> int:
    """Run labeled steps sequentially.

    Args:
        steps (Sequence[Mapping[str, object]]): Steps with ``label`` and ``command`` keys.
        cwd (Path): Working directory.
        env (Optional[Mapping[str, str]]): Environment mapping.
        emit (Optional[_StepEmitFn]): Status output function.
        execute (Optional[_StepExecuteFn]): Command execution function.
        stop_on_failure (bool): Stop on first non-zero exit code.
        emit_failure (bool): Emit failure message when a step fails.

    Returns:
        int: Zero when all steps pass, else first failing exit code.
    """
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
    env: Optional[Mapping[str, str]] = None,
    emit: Optional[_StepEmitFn] = None,
    execute: Optional[_StepExecuteFn] = None,
    continue_on_failure: bool = True,
    emit_failure_for_required: bool = True,
) -> Tuple[List[Dict[str, object]], int]:
    """Run labeled steps and collect execution records.

    Args:
        steps (Sequence[Mapping[str, object]]): Steps with ``label``/``command`` and optional ``required``.
        cwd (Path): Working directory.
        env (Optional[Mapping[str, str]]): Environment mapping.
        emit (Optional[_StepEmitFn]): Status output function.
        execute (Optional[_StepExecuteFn]): Command execution function.
        continue_on_failure (bool): Continue after required failures when true.
        emit_failure_for_required (bool): Emit step failure logs only for required steps.

    Returns:
        Tuple[List[Dict[str, object]], int]: Execution records and first required failure code.
    """
    records: List[Dict[str, object]] = []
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
    override: Optional[int] = None,
    *,
    cap: int = _MAX_WORKER_CAP,
) -> int:
    """Resolve parallel worker count for step execution.

    Args:
        task_count (int): Number of tasks to run.
        override (Optional[int]): Explicit worker override.
        cap (int): Maximum worker cap when auto-selecting.

    Returns:
        int: Worker count (minimum 1).
    """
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
    env: Optional[Mapping[str, str]] = None,
    emit: Optional[_StepEmitFn] = None,
    execute: Optional[_StepExecuteFn] = None,
    primary_count: int = 0,
    max_workers: Optional[int] = None,
    emit_failure: bool = True,
) -> int:
    """Run steps with serial primary phase and parallel secondary phase.

    Args:
        steps (Sequence[Mapping[str, object]]): Steps with ``label`` and ``command`` keys.
        cwd (Path): Working directory.
        env (Optional[Mapping[str, str]]): Environment mapping.
        emit (Optional[_StepEmitFn]): Status output function.
        execute (Optional[_StepExecuteFn]): Command execution function.
        primary_count (int): Number of leading steps to run serially.
        max_workers (Optional[int]): Parallel worker override for secondary steps.
        emit_failure (bool): Emit failure messages when a step fails.

    Returns:
        int: Zero when all steps pass, else first failing exit code.
    """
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

    emit_fn = emit or emit_line
    execute_fn = execute or _default_execute
    failure_code = 0
    workers = resolve_parallel_workers(len(secondary), max_workers)
    with ThreadPoolExecutor(max_workers=workers) as pool:
        futures = {
            pool.submit(
                run_labeled_command,
                label,
                command,
                cwd=cwd,
                env=env,
                emit=emit_fn,
                execute=execute_fn,
                emit_failure=emit_failure,
            ): label
            for label, command in secondary
        }
        for future in as_completed(futures):
            exit_code = future.result()
            if exit_code != 0 and failure_code == 0:
                failure_code = exit_code
    return failure_code


# ============================================================================
# Private Helpers
# ============================================================================


def _normalize_step(step: Mapping[str, object]) -> Tuple[str, Tuple[str, ...]]:
    """Validate and normalize a raw step mapping.

    Args:
        step (Mapping[str, object]): Raw step payload with ``label`` and ``command`` fields.

    Returns:
        Tuple[str, Tuple[str, ...]]: Normalized label and argv tuple.

    Raises:
        ValueError: If label/command values are empty.
        TypeError: If command has an invalid type.
    """
    try:
        label_value = step['label']
        command_value = step['command']
    except KeyError as exc:
        raise ValueError(f'Step mapping missing required key: {exc.args[0]}') from None
    if not isinstance(label_value, str) or not label_value.strip():
        raise ValueError('Step label must be a non-empty string')
    if not isinstance(command_value, (list, tuple)):
        raise TypeError('Step command must be a list or tuple of strings')
    normalized_command: List[str] = []
    for part in command_value:
        if not isinstance(part, str) or not part:
            raise ValueError('Step command must contain non-empty string parts')
        normalized_command.append(part)
    return label_value, tuple(normalized_command)


def _default_execute(
    command: Sequence[str],
    env: Optional[Mapping[str, str]],
    cwd: Path,
) -> int:
    """Execute a command via the shared subprocess primitive.

    Args:
        command (Sequence[str]): Command argv.
        env (Optional[Mapping[str, str]]): Environment mapping.
        cwd (Path): Working directory.

    Returns:
        int: Process exit code.
    """
    env_map = dict(env) if env is not None else None
    result = run_command(
        command,
        cwd=cwd,
        env=env_map,
        check=False,
    )
    return result.returncode


def _os_cpu_count() -> int:
    """Return CPU count with a deterministic fallback.

    Returns:
        int: CPU count, falling back to the default worker cap.
    """
    from os import cpu_count

    return cpu_count() or _MAX_WORKER_CAP
