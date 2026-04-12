"""Policy step execution and timing reporting."""

# ============================================================================
# Imports
# ============================================================================

import os
import time
from collections import OrderedDict
from concurrent.futures import ThreadPoolExecutor
from concurrent.futures import as_completed
from datetime import datetime
from datetime import timezone
from pathlib import Path
from types import SimpleNamespace
from typing import Callable
from typing import Dict
from typing import List
from typing import Optional

import di_effect_tooling.repo.policy.preflight_cache as policy_preflight_cache
import di_effect_tooling.repo.policy.shared as policy_shared
from di_effect_stdlib.config.loaders.files import append_jsonl_mapping
from di_effect_tooling.evidence.session import EvidenceSession
from di_effect_tooling.workflow.evidence import make_evidence_execute
from di_effect_tooling.workflow.steps import run_labeled_command

# ============================================================================
# Config
# ============================================================================

_POLICY_PARALLEL_READONLY_ENV = 'DI_EFFECT_POLICY_PARALLEL_READONLY'
_POLICY_PARALLEL_WORKERS_ENV = 'DI_EFFECT_POLICY_PARALLEL_WORKERS'
_POLICY_PARALLEL_DEFAULT_WORKERS = 3
_POLICY_PARALLEL_FULL_WORKERS_ENV = 'DI_EFFECT_POLICY_PARALLEL_FULL_WORKERS'
_POLICY_PARALLEL_FULL_DEFAULT_WORKERS = 2
_POLICY_TIMING_EVENTS_ENV = 'DI_EFFECT_POLICY_TIMING_EVENTS'
_POLICY_TIMING_EVENTS_DEFAULT = 'var/reports/quality/policy-step-timings.jsonl'
_POLICY_PERF_ENFORCE_ENV = 'DI_EFFECT_POLICY_PERF_ENFORCE'
_POLICY_TOTAL_BUDGET_SECONDS_ENV = 'DI_EFFECT_POLICY_TOTAL_BUDGET_SECONDS'
_POLICY_FAST_BUDGET_SECONDS_ENV = 'DI_EFFECT_POLICY_FAST_BUDGET_SECONDS'
_POLICY_LOCAL_BUDGET_SECONDS_ENV = 'DI_EFFECT_POLICY_LOCAL_BUDGET_SECONDS'
_POLICY_FULL_BUDGET_SECONDS_ENV = 'DI_EFFECT_POLICY_FULL_BUDGET_SECONDS'
_POLICY_SCHEDULED_BUDGET_SECONDS_ENV = 'DI_EFFECT_POLICY_SCHEDULED_BUDGET_SECONDS'
_POLICY_BUDGET_EXIT_CODE = 2
_POLICY_TOTAL_BUDGET_DEFAULT = 600.0
_POLICY_MODE_BUDGET_DEFAULTS = {
    'fast': 120.0,
    'local': 240.0,
    'full': 900.0,
    'scheduled': 900.0,
}

# ============================================================================
# Helpers
# ============================================================================


def _env_enabled(name: str, *, default: bool = False) -> bool:
    """Return normalized boolean flag from environment.

    Args:
        name (str): Env variable name.
        default (bool): Default value.

    Returns:
        bool: True if flag is enabled.
    """
    raw = str(os.environ.get(name, '') or '').strip().lower()
    if not raw:
        return default
    return raw in {'1', 'true', 'yes', 'on'}


def _env_int(name: str, *, default: int, minimum: int = 1) -> int:
    """Return normalized integer env value.

    Args:
        name (str): Env variable name.
        default (int): Default value.
        minimum (int): Minimum value.

    Returns:
        int: Normalized integer value.
    """
    raw = str(os.environ.get(name, '') or '').strip()
    try:
        value = int(raw)
    except (TypeError, ValueError):
        value = int(default)
    return value if value >= minimum else minimum


def _env_float(name: str, *, default: float, minimum: float = 0.0) -> float:
    """Return normalized float env value.

    Args:
        name (str): Env variable name.
        default (float): Default value.
        minimum (float): Minimum value.

    Returns:
        float: Normalized float value.
    """
    raw = str(os.environ.get(name, '') or '').strip()
    try:
        value = float(raw)
    except (TypeError, ValueError):
        value = float(default)
    return value if value >= minimum else minimum


def _events_path(root: Path) -> Path:
    """Resolve policy timing event file path.

    Args:
        root (Path): Repository root.

    Returns:
        Path: Resolved events path.
    """
    raw = str(os.environ.get(_POLICY_TIMING_EVENTS_ENV, '') or '').strip()
    if not raw:
        return root / _POLICY_TIMING_EVENTS_DEFAULT
    path = Path(raw)
    if path.is_absolute():
        return path
    return root / path


def _resolve_total_budget_seconds(policy_mode: str) -> float:
    """Resolve policy total-seconds budget for one run.

    Args:
        policy_mode (str): Active policy mode.

    Returns:
        float: Resolved budget in seconds.
    """
    mode = str(policy_mode or '').strip().lower()
    if mode == 'fast':
        return _env_float(
            _POLICY_FAST_BUDGET_SECONDS_ENV,
            default=_POLICY_MODE_BUDGET_DEFAULTS['fast'],
            minimum=0.0,
        )
    if mode == 'local':
        return _env_float(
            _POLICY_LOCAL_BUDGET_SECONDS_ENV,
            default=_POLICY_MODE_BUDGET_DEFAULTS['local'],
            minimum=0.0,
        )
    if mode == 'full':
        return _env_float(
            _POLICY_FULL_BUDGET_SECONDS_ENV,
            default=_POLICY_MODE_BUDGET_DEFAULTS['full'],
            minimum=0.0,
        )
    if mode == 'scheduled':
        return _env_float(
            _POLICY_SCHEDULED_BUDGET_SECONDS_ENV,
            default=_POLICY_MODE_BUDGET_DEFAULTS['scheduled'],
            minimum=0.0,
        )
    return _env_float(
        _POLICY_TOTAL_BUDGET_SECONDS_ENV,
        default=_POLICY_TOTAL_BUDGET_DEFAULT,
        minimum=0.0,
    )


def _normalized_timing_rows(timings: List[dict]) -> List[dict]:
    """Normalize raw timing entries for reporting and telemetry.

    Args:
        timings (List[dict]): Raw timing entries.

    Returns:
        List[dict]: Normalized timing rows.
    """
    rows: List[dict] = []
    for entry in timings:
        rows.append(
            {
                'label': str(entry.get('label', 'policy-step')),
                'seconds': float(entry.get('seconds', 0.0) or 0.0),
                'exit_code': int(entry.get('exit_code', 0) or 0),
            }
        )
    return rows


def _record_timing_telemetry(
    *,
    evidence: EvidenceSession,
    root: Path,
    policy_mode: str,
    changed_only: bool,
    timings: List[dict],
    wall_seconds: Optional[float] = None,
    exit_code: int,
) -> int:
    """Persist structured timing telemetry and apply optional budget enforcement.

    Args:
        evidence (EvidenceSession): Evidence session.
        root (Path): Repository root.
        policy_mode (str): Active policy mode.
        changed_only (bool): Whether run in changed-only mode.
        timings (List[dict]): Step timings.
        wall_seconds (Optional[float]): Total wall clock time.
        exit_code (int): Current process exit code.

    Returns:
        int: Potentially modified exit code.
    """
    if not timings:
        return int(exit_code)
    rows = _normalized_timing_rows(timings)
    total_seconds = sum(float(item['seconds']) for item in rows)
    effective_wall_seconds = (
        float(wall_seconds) if wall_seconds is not None else float(total_seconds)
    )
    budget_seconds = _resolve_total_budget_seconds(policy_mode)
    budget_exceeded = budget_seconds > 0 and effective_wall_seconds > budget_seconds
    record = {
        'event': 'policy_timing',
        'timestamp_utc': datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'),
        'policy_mode': str(policy_mode or ''),
        'changed_only': bool(changed_only),
        'step_count': len(rows),
        'total_seconds': round(total_seconds, 6),
        'wall_seconds': round(effective_wall_seconds, 6),
        'budget_seconds': float(budget_seconds),
        'budget_exceeded': bool(budget_exceeded),
        'exit_code': int(exit_code),
        'slowest': sorted(rows, key=lambda item: float(item['seconds']), reverse=True)[:8],
    }
    try:
        append_jsonl_mapping(_events_path(root), record, ensure_parent=True)
    except OSError as exc:
        evidence.emit('WARN: failed to persist policy timing telemetry: {0}'.format(exc))
    if not budget_exceeded:
        return int(exit_code)
    evidence.emit(
        'WARN: policy timing budget exceeded: wall={0:.2f}s step_sum={1:.2f}s '
        'budget={2:.2f}s mode={3}'.format(
            effective_wall_seconds,
            total_seconds,
            budget_seconds,
            policy_mode,
        )
    )
    enforce = _env_enabled(_POLICY_PERF_ENFORCE_ENV, default=False)
    if not enforce or int(exit_code) != 0:
        return int(exit_code)
    evidence.emit(
        'Enforcing policy timing budget via {0}=1 (exit={1}).'.format(
            _POLICY_PERF_ENFORCE_ENV,
            _POLICY_BUDGET_EXIT_CODE,
        )
    )
    return int(_POLICY_BUDGET_EXIT_CODE)


def _parallel_readonly_enabled(args: SimpleNamespace) -> bool:
    """Return whether read-only batch parallelism is enabled.

    Args:
        args (SimpleNamespace): CLI arguments.

    Returns:
        bool: True if parallelism is enabled.
    """
    if args.policy_mode not in {'fast', 'local', 'full'}:
        return False
    default = not bool(getattr(args, 'verbose_output', False))
    return _env_enabled(_POLICY_PARALLEL_READONLY_ENV, default=default)


def _parallel_workers(policy_mode: str) -> int:
    """Return worker count for read-only parallel batches.

    Args:
        policy_mode (str): Active policy mode.

    Returns:
        int: Number of workers.
    """
    if str(policy_mode or '').strip().lower() == 'full':
        return _env_int(
            _POLICY_PARALLEL_FULL_WORKERS_ENV,
            default=_POLICY_PARALLEL_FULL_DEFAULT_WORKERS,
            minimum=1,
        )
    return _env_int(
        _POLICY_PARALLEL_WORKERS_ENV,
        default=_POLICY_PARALLEL_DEFAULT_WORKERS,
        minimum=1,
    )


def _is_read_only_parallel_step(step: dict) -> bool:
    """Return whether step is safe for read-only parallel execution.

    Args:
        step (dict): Policy step configuration.

    Returns:
        bool: True if step is read-only safe.
    """
    command = [str(part) for part in step.get('command', [])]
    if not command:
        return False
    if '--fix' in command:
        return False
    lowered = [part.lower() for part in command]
    joined = ' '.join(lowered)
    if 'scripts/maintenance/' in joined and '--check' not in lowered and '--dry-run' not in lowered:
        return False
    if 'run_compliance_report.py' in joined and '--check' not in lowered:
        return False
    if 'scripts/sync/' in joined and '--check' not in lowered:
        return False
    if 'scripts/checks/' in joined or 'scripts.checks.' in joined:
        return True
    return '--check' in lowered


def _run_parallel_batch(
    batch: List[dict],
    *,
    args: SimpleNamespace,
    env: Dict[str, str],
    root: Path,
    evidence: EvidenceSession,
    execute: Callable,
) -> tuple:
    """Run one read-only batch in parallel with deterministic completion handling.

    Args:
        batch (List[dict]): List of steps to run.
        args (SimpleNamespace): CLI arguments.
        env (Dict[str, str]): Environment variables.
        root (Path): Repository root.
        evidence (EvidenceSession): Evidence session.
        execute (Callable): Execution helper.

    Returns:
        tuple: (timings, exit_code)
    """
    workers = min(_parallel_workers(args.policy_mode), len(batch))
    evidence.emit(
        'Running {0} read-only checks in parallel (workers={1}).'.format(
            len(batch),
            workers,
        )
    )

    def _worker(index: int, step: dict) -> dict:
        label = str(step.get('label', 'policy-step'))
        step_env = policy_shared._build_step_env(
            label,
            env,
            policy_mode=args.policy_mode,
            step=step,
        )
        started = time.monotonic()
        if policy_preflight_cache._maybe_emit_preflight_cache_skip(
            label=label,
            step=step,
            step_env=step_env,
            root=Path(root),
            evidence=evidence,
        ):
            return {
                'index': index,
                'label': label,
                'seconds': time.monotonic() - started,
                'exit_code': 0,
            }
        exit_code = run_labeled_command(
            label,
            step['command'],
            cwd=root,
            env=step_env,
            emit=evidence.emit,
            execute=execute,
            emit_failure=False,
        )
        return {
            'index': index,
            'label': label,
            'seconds': time.monotonic() - started,
            'exit_code': exit_code,
        }

    records: List[dict] = []
    with ThreadPoolExecutor(max_workers=workers) as pool:
        future_map = {pool.submit(_worker, idx, step): idx for idx, step in enumerate(batch)}
        for future in as_completed(future_map):
            records.append(future.result())

    failure_code = 0
    for record in sorted(records, key=lambda item: int(item['index'])):
        if int(record['exit_code']) == 0:
            continue
        failure_code = int(record['exit_code'])
        evidence.emit('Failed: {0}'.format(record['label']))
        break
    timings = [
        {
            'label': str(record['label']),
            'seconds': float(record['seconds']),
            'exit_code': int(record['exit_code']),
        }
        for record in records
    ]
    return failure_code, timings


def _run_steps(
    steps: List[dict],
    *,
    args: SimpleNamespace,
    env: Dict[str, str],
    root: Path,
    evidence: EvidenceSession,
    change_flags: Dict[str, bool],
    changed_files: Optional[List[str]],
) -> tuple:
    """Execute policy steps respecting changed-only and mode filters.

    Args:
        steps (List[dict]): List of steps to run.
        args (SimpleNamespace): CLI arguments.
        env (Dict[str, str]): Base environment.
        root (Path): Repository root.
        evidence (EvidenceSession): Evidence session.
        change_flags (Dict[str, bool]): Governance change flags.
        changed_files (Optional[List[str]]): List of changed files.

    Returns:
        tuple: (exit_code, ran_any, timings)
    """
    exit_code = 0
    ran_any = False
    timings: List[dict] = []
    execute = make_evidence_execute(evidence)
    grouped = _group_steps_with_decisions(
        steps,
        changed_only=args.changed_only,
        flags=change_flags,
        changed_files=changed_files,
        policy_mode=args.policy_mode,
    )
    for group, group_steps in grouped.items():
        group_run = [step for step in group_steps if step['will_run']]
        group_skip = len(group_steps) - len(group_run)
        if not group_run and not args.verbose_output:
            continue
        evidence.emit(
            'Policy group: {0} (run={1}, skip={2})'.format(group, len(group_run), group_skip)
        )
        if args.verbose_output:
            for step in group_steps:
                if step['will_run']:
                    continue
                evidence.emit('Skipping {0} (no relevant changes).'.format(step['label']))
        index = 0
        parallel_enabled = _parallel_readonly_enabled(args)
        while index < len(group_run):
            step = group_run[index]
            if parallel_enabled and _is_read_only_parallel_step(step):
                batch: List[dict] = []
                while index < len(group_run):
                    candidate = group_run[index]
                    if not _is_read_only_parallel_step(candidate):
                        break
                    batch.append(candidate)
                    index += 1
                if batch:
                    ran_any = True
                    parallel_exit, parallel_timings = _run_parallel_batch(
                        batch,
                        args=args,
                        env=env,
                        root=root,
                        evidence=evidence,
                        execute=execute,
                    )
                    timings.extend(parallel_timings)
                    if parallel_exit != 0:
                        exit_code = parallel_exit
                        break
                continue

            label = step['label']
            ran_any = True
            step_env = policy_shared._build_step_env(
                label,
                env,
                policy_mode=args.policy_mode,
                step=step,
            )
            started = time.monotonic()
            if policy_preflight_cache._maybe_emit_preflight_cache_skip(
                label=label,
                step=step,
                step_env=step_env,
                root=Path(root),
                evidence=evidence,
            ):
                exit_code = 0
            else:
                exit_code = run_labeled_command(
                    label,
                    step['command'],
                    cwd=root,
                    env=step_env,
                    emit=evidence.emit,
                    execute=execute,
                    emit_failure=False,
                )
            elapsed = time.monotonic() - started
            timings.append({'label': label, 'seconds': elapsed, 'exit_code': exit_code})
            index += 1
            if exit_code != 0:
                break
        if exit_code != 0:
            break
    return exit_code, ran_any, timings


def _group_steps_with_decisions(
    steps: List[dict],
    *,
    changed_only: bool,
    flags: Dict[str, bool],
    changed_files: Optional[List[str]],
    policy_mode: str,
) -> 'OrderedDict[str, List[dict]]':
    """Group steps and attach run decisions for one execution cycle.

    Args:
        steps (List[dict]): Raw policy steps.
        changed_only (bool): Whether run in changed-only mode.
        flags (Dict[str, bool]): Governance change flags.
        changed_files (Optional[List[str]]): List of changed files.
        policy_mode (str): Active policy mode.

    Returns:
        OrderedDict[str, List[dict]]: Grouped steps with decisions.
    """
    grouped: 'OrderedDict[str, List[dict]]' = OrderedDict()
    for step in steps:
        group = str(step.get('group', 'Misc'))
        decorated = dict(step)
        decorated['will_run'] = policy_shared._should_run_step(
            step,
            changed_only=changed_only,
            flags=flags,
            changed_files=changed_files,
            policy_mode=policy_mode,
        )
        grouped.setdefault(group, []).append(decorated)
    return grouped


def _emit_timing_summary(
    evidence: EvidenceSession,
    timings: List[dict],
    *,
    wall_seconds: Optional[float] = None,
    verbose: bool = False,
    top_n: int = 8,
) -> None:
    """Emit a human-readable timing summary to evidence.

    Args:
        evidence (EvidenceSession): Evidence session.
        timings (List[dict]): Step timings.
        wall_seconds (Optional[float]): Total wall clock time.
        verbose (bool): Whether to emit detailed per-step timing.
        top_n (int): Number of slowest steps to show.
    """
    if not timings:
        return
    total = sum(entry['seconds'] for entry in timings)
    if wall_seconds is None:
        evidence.emit(
            'Policy timing total: {0:.2f}s across {1} step(s).'.format(total, len(timings))
        )
    else:
        evidence.emit(
            'Policy timing total: wall={0:.2f}s step_sum={1:.2f}s across {2} step(s).'.format(
                float(wall_seconds),
                total,
                len(timings),
            )
        )
    ordered = sorted(timings, key=lambda entry: entry['seconds'], reverse=True)
    evidence.emit('Slowest policy steps:')
    for idx, entry in enumerate(ordered[:top_n], start=1):
        status = 'ok' if entry['exit_code'] == 0 else 'fail({0})'.format(entry['exit_code'])
        evidence.emit(
            '{0}. {1} - {2:.2f}s [{3}]'.format(idx, entry['label'], entry['seconds'], status)
        )
    if verbose and len(ordered) > top_n:
        evidence.emit('All policy step timings:')
        for idx, entry in enumerate(ordered, start=1):
            evidence.emit('{0}. {1} - {2:.2f}s'.format(idx, entry['label'], entry['seconds']))
