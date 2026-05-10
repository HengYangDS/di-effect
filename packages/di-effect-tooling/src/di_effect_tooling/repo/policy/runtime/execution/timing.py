"""Policy timing telemetry and reporting helpers.

Responsibility: normalize policy timing data, emit evidence summaries, and enforce optional budgets.
Usage: import from policy orchestration surfaces that need timing summaries or telemetry persistence.
Boundary: timing only; policy step execution stays in sibling modules.
"""

# ============================================================================
# Imports
# ============================================================================

import os
from pathlib import Path
from typing import Dict
from typing import List
from typing import Optional

from di_effect_core.result.base import Result
from di_effect_stdlib.config.loaders.formats.json.write import write_json_mapping
from di_effect_stdlib.runtime.time import utc_now as stdlib_utc_now
from di_effect_tooling.evidence.session import EvidenceSession
from di_effect_tooling.repo.runtime.artifacts.writing.jsonl import append_jsonl_mapping_path

from .result.model import PolicyStepFailure
from .result.model import PolicyStepSuccess
from .result.projection import policy_step_result_row

# ============================================================================
# Types and Constants
# ============================================================================

_POLICY_TIMING_EVENTS_ENV = 'DI_EFFECT_POLICY_TIMING_EVENTS'
_POLICY_TIMING_EVENTS_DEFAULT = 'var/reports/quality/policy-step-timings.jsonl'
_POLICY_TIMING_SUMMARY_ENV = 'DI_EFFECT_POLICY_TIMING_SUMMARY_JSON'
_POLICY_TIMING_SUMMARY_DEFAULT = 'var/reports/quality/policy-performance-summary.json'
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
# Private Helpers
# ============================================================================


def _env_enabled(name: str, *, default: bool = False) -> bool:
    raw = str(os.environ.get(name, '') or '').strip().lower()
    if not raw:
        return default
    return raw in {'1', 'true', 'yes', 'on'}


def _env_int(name: str, *, default: int, minimum: int = 1) -> int:
    raw = str(os.environ.get(name, '') or '').strip()
    try:
        value = int(raw)
    except (TypeError, ValueError):
        value = int(default)
    return value if value >= minimum else minimum


def _env_float(name: str, *, default: float, minimum: float = 0.0) -> float:
    raw = str(os.environ.get(name, '') or '').strip()
    try:
        value = float(raw)
    except (TypeError, ValueError):
        value = float(default)
    return value if value >= minimum else minimum


def _events_path(root: Path) -> Path:
    raw = str(os.environ.get(_POLICY_TIMING_EVENTS_ENV, '') or '').strip()
    if not raw:
        return root / _POLICY_TIMING_EVENTS_DEFAULT
    path = Path(raw)
    if path.is_absolute():
        return path
    return root / path


def _summary_path(root: Path) -> Path:
    raw = str(os.environ.get(_POLICY_TIMING_SUMMARY_ENV, '') or '').strip()
    if not raw:
        return root / _POLICY_TIMING_SUMMARY_DEFAULT
    path = Path(raw)
    if path.is_absolute():
        return path
    return root / path


def _resolve_total_budget_seconds(policy_mode: str) -> float:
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


def _budget_env_name(policy_mode: str) -> str:
    mode = str(policy_mode or '').strip().lower()
    if mode == 'fast':
        return _POLICY_FAST_BUDGET_SECONDS_ENV
    if mode == 'local':
        return _POLICY_LOCAL_BUDGET_SECONDS_ENV
    if mode == 'full':
        return _POLICY_FULL_BUDGET_SECONDS_ENV
    if mode == 'scheduled':
        return _POLICY_SCHEDULED_BUDGET_SECONDS_ENV
    return _POLICY_TOTAL_BUDGET_SECONDS_ENV


def _normalized_timing_rows(
    timings: List[Result[PolicyStepFailure, PolicyStepSuccess]],
) -> List[dict]:
    return [policy_step_result_row(entry) for entry in timings]


def _count_rows(rows: List[dict], field: str) -> Dict[str, int]:
    counts: Dict[str, int] = {}
    for row in rows:
        token = str(row.get(field, '') or '').strip()
        if not token:
            continue
        counts[token] = int(counts.get(token, 0)) + 1
    return counts


def _cache_state(cached_steps: int, step_count: int) -> str:
    if step_count <= 0:
        return 'none'
    if cached_steps <= 0:
        return 'cold_or_uncached'
    if cached_steps >= step_count:
        return 'warm'
    return 'partial'


def _timing_baseline_record(
    rows: List[dict],
    *,
    policy_mode: str,
    changed_only: bool,
    wall_seconds: float,
    total_seconds: float,
    budget_seconds: float,
    budget_exceeded: bool,
) -> Dict[str, object]:
    step_count = len(rows)
    cached_steps = sum(1 for item in rows if bool(item['cached']))
    executed_steps = sum(1 for item in rows if not bool(item['cached']))
    failed_steps = sum(1 for item in rows if int(item['exit_code']) != 0)
    cache_hit_ratio = float(cached_steps) / float(step_count) if step_count else 0.0
    return {
        'run_shape': 'changed' if bool(changed_only) else 'full',
        'policy_mode': str(policy_mode or ''),
        'step_count': step_count,
        'executed_steps': executed_steps,
        'cached_steps': cached_steps,
        'failed_steps': failed_steps,
        'cache_state': _cache_state(cached_steps, step_count),
        'cache_hit_ratio': round(cache_hit_ratio, 6),
        'wall_seconds': round(float(wall_seconds), 6),
        'step_sum_seconds': round(float(total_seconds), 6),
        'budget_seconds': float(budget_seconds),
        'budget_env': _budget_env_name(policy_mode),
        'budget_exceeded': bool(budget_exceeded),
    }


def _format_cache_ratio(cached_steps: int, step_count: int) -> str:
    if step_count <= 0:
        return '0/0 (0.0%)'
    ratio = 100.0 * float(cached_steps) / float(step_count)
    return f'{cached_steps}/{step_count} ({ratio:.1f}%)'


def _record_timing_telemetry(
    *,
    evidence: EvidenceSession,
    root: Path,
    policy_mode: str,
    changed_only: bool,
    timings: List[Result[PolicyStepFailure, PolicyStepSuccess]],
    wall_seconds: Optional[float] = None,
    exit_code: int,
) -> int:
    if not timings:
        return int(exit_code)
    rows = _normalized_timing_rows(timings)
    total_seconds = sum(float(item['seconds']) for item in rows)
    effective_wall_seconds = (
        float(wall_seconds) if wall_seconds is not None else float(total_seconds)
    )
    budget_seconds = _resolve_total_budget_seconds(policy_mode)
    budget_exceeded = budget_seconds > 0 and effective_wall_seconds > budget_seconds
    enforce = _env_enabled(_POLICY_PERF_ENFORCE_ENV, default=False)
    baseline = _timing_baseline_record(
        rows,
        policy_mode=policy_mode,
        changed_only=changed_only,
        wall_seconds=effective_wall_seconds,
        total_seconds=total_seconds,
        budget_seconds=budget_seconds,
        budget_exceeded=budget_exceeded,
    )
    record = {
        'event': 'policy_timing',
        'timestamp_utc': stdlib_utc_now(),
        'policy_mode': str(policy_mode or ''),
        'changed_only': bool(changed_only),
        'run_shape': baseline['run_shape'],
        'step_count': len(rows),
        'total_seconds': round(total_seconds, 6),
        'wall_seconds': round(effective_wall_seconds, 6),
        'budget_seconds': float(budget_seconds),
        'budget_env': baseline['budget_env'],
        'budget_exceeded': bool(budget_exceeded),
        'budget_enforced': bool(enforce),
        'exit_code': int(exit_code),
        'outcomes': _count_rows(rows, 'outcome'),
        'reprobe_states': _count_rows(rows, 'reprobe_state'),
        'cached_steps': baseline['cached_steps'],
        'executed_steps': baseline['executed_steps'],
        'failed_steps': baseline['failed_steps'],
        'cache_state': baseline['cache_state'],
        'cache_hit_ratio': baseline['cache_hit_ratio'],
        'performance_baseline': baseline,
        'slowest': sorted(rows, key=lambda item: float(item['seconds']), reverse=True)[:8],
    }
    try:
        append_jsonl_mapping_path(_events_path(root), record)
    except OSError as exc:
        evidence.emit(f'WARN: failed to persist policy timing telemetry: {exc}')
    try:
        write_json_mapping(
            _summary_path(root),
            record,
            ensure_parent=True,
            sort_keys=True,
        )
    except OSError as exc:
        evidence.emit(f'WARN: failed to persist policy timing summary: {exc}')
    if not budget_exceeded:
        return int(exit_code)
    warning_prefix = 'WARN' if enforce and int(exit_code) == 0 else 'ADVISORY'
    evidence.emit(
        f'{warning_prefix}: policy timing budget exceeded: wall={effective_wall_seconds:.2f}s '
        f'step_sum={total_seconds:.2f}s budget={budget_seconds:.2f}s mode={policy_mode} '
        f'budget_env={baseline["budget_env"]}'
    )
    if not enforce or int(exit_code) != 0:
        return int(exit_code)
    evidence.emit(
        f'Enforcing policy timing budget via {_POLICY_PERF_ENFORCE_ENV}=1 (exit={_POLICY_BUDGET_EXIT_CODE}).'
    )
    return int(_POLICY_BUDGET_EXIT_CODE)


def _emit_timing_summary(
    evidence: EvidenceSession,
    timings: List[Result[PolicyStepFailure, PolicyStepSuccess]],
    *,
    wall_seconds: Optional[float] = None,
    verbose: bool = False,
    top_n: int = 8,
) -> None:
    if not timings:
        return
    rows = _normalized_timing_rows(timings)
    total = sum(float(entry['seconds']) for entry in rows)
    effective_wall_seconds = float(wall_seconds) if wall_seconds is not None else float(total)
    cached_steps = sum(1 for entry in rows if bool(entry['cached']))
    if wall_seconds is None:
        evidence.emit(f'Policy timing total: {total:.2f}s across {len(rows)} step(s).')
    else:
        evidence.emit(
            f'Policy timing total: wall={float(wall_seconds):.2f}s step_sum={total:.2f}s across {len(rows)} step(s).'
        )
    evidence.emit(
        f'Policy performance baseline: cache={_format_cache_ratio(cached_steps, len(rows))} '
        f'wall={effective_wall_seconds:.2f}s step_sum={total:.2f}s.'
    )
    ordered_rows = sorted(rows, key=lambda entry: float(entry['seconds']), reverse=True)
    evidence.emit('Slowest policy steps:')
    for idx, entry in enumerate(ordered_rows[:top_n], start=1):
        status = (
            str(entry['outcome'])
            if int(entry['exit_code']) == 0
            else '{}({})'.format(entry['outcome'], entry['exit_code'])
        )
        evidence.emit(
            '{}. {} - {:.2f}s [{}]'.format(
                idx,
                entry['label'],
                float(entry['seconds']),
                status,
            )
        )
    if verbose and len(ordered_rows) > top_n:
        evidence.emit('All policy step timings:')
        for idx, entry in enumerate(ordered_rows, start=1):
            evidence.emit(
                '{}. {} - {:.2f}s [{}]'.format(
                    idx,
                    entry['label'],
                    float(entry['seconds']),
                    entry['outcome'],
                )
            )
