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
from di_effect_stdlib.config.loaders.formats.json.parse import parse_json_document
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
_POLICY_TIMING_TREND_WINDOW_ENV = 'DI_EFFECT_POLICY_TIMING_TREND_WINDOW'
_POLICY_TIMING_TREND_WINDOW_DEFAULT = 20
_POLICY_TIMING_TREND_READ_MULTIPLIER = 8
_POLICY_TIMING_TREND_READ_MINIMUM = 50
_POLICY_TIMING_TREND_READ_BLOCK_BYTES = 8192
_POLICY_TIMING_TREND_STATUS_RATIO_THRESHOLD = 0.05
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
        'cache_miss_candidate_steps': executed_steps,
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


def _rounded_optional(value: Optional[float]) -> Optional[float]:
    if value is None:
        return None
    return round(float(value), 6)


def _numeric_field(row: Dict[str, object], field: str) -> Optional[float]:
    value = row.get(field)
    if value is None or isinstance(value, bool):
        return None
    if not isinstance(value, (str, int, float)):
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _average(values: List[float]) -> Optional[float]:
    if not values:
        return None
    return float(sum(values)) / float(len(values))


def _delta(current: Optional[float], baseline: Optional[float]) -> Optional[float]:
    if current is None or baseline is None:
        return None
    return current - baseline


def _delta_ratio(current: Optional[float], baseline: Optional[float]) -> Optional[float]:
    if current is None or baseline is None or baseline <= 0:
        return None
    return (current - baseline) / baseline


def _trend_status(delta_ratio: Optional[float]) -> str:
    if delta_ratio is None:
        return 'no_baseline'
    if delta_ratio <= -_POLICY_TIMING_TREND_STATUS_RATIO_THRESHOLD:
        return 'improved'
    if delta_ratio >= _POLICY_TIMING_TREND_STATUS_RATIO_THRESHOLD:
        return 'regressed'
    return 'stable'


def _read_tail_lines(path: Path, *, max_lines: int) -> List[str]:
    if max_lines <= 0 or not path.is_file():
        return []
    chunks = []
    position = 0
    buffered = b''
    try:
        with path.open('rb') as handle:
            handle.seek(0, os.SEEK_END)
            position = handle.tell()
            newline_count = 0
            while position > 0 and newline_count <= max_lines:
                read_size = min(_POLICY_TIMING_TREND_READ_BLOCK_BYTES, position)
                position -= read_size
                handle.seek(position)
                chunk = handle.read(read_size)
                chunks.insert(0, chunk)
                newline_count += chunk.count(b'\n')
    except OSError:
        return []
    if not chunks:
        return []
    buffered = b''.join(chunks)
    lines = buffered.splitlines()
    if position > 0 and lines:
        lines = lines[1:]
    if len(lines) > max_lines:
        lines = lines[-max_lines:]
    decoded = []
    for line in lines:
        try:
            decoded.append(line.decode('utf-8'))
        except UnicodeDecodeError:
            continue
    return decoded


def _tail_jsonl_mappings(path: Path, *, max_rows: int) -> List[Dict[str, object]]:
    rows: List[Dict[str, object]] = []
    for line in _read_tail_lines(path, max_lines=max_rows):
        stripped = line.strip()
        if not stripped:
            continue
        try:
            parsed = parse_json_document(stripped)
        except (TypeError, ValueError):
            continue
        if not isinstance(parsed, dict):
            continue
        rows.append({str(key): value for key, value in parsed.items()})
    return rows


def _comparable_timing_records(
    rows: List[Dict[str, object]],
    current: Dict[str, object],
    *,
    window_size: int,
) -> List[Dict[str, object]]:
    comparable = []
    target_policy_mode = str(current.get('policy_mode', '') or '')
    target_run_shape = str(current.get('run_shape', '') or '')
    target_changed_only = bool(current.get('changed_only'))
    for row in reversed(rows):
        if str(row.get('event', '') or '') != 'policy_timing':
            continue
        if str(row.get('policy_mode', '') or '') != target_policy_mode:
            continue
        if str(row.get('run_shape', '') or '') != target_run_shape:
            continue
        if bool(row.get('changed_only')) != target_changed_only:
            continue
        comparable.append(row)
        if len(comparable) >= window_size:
            break
    return list(reversed(comparable))


def _timing_trend_record(
    events_path: Path,
    current: Dict[str, object],
    *,
    window_size: int,
) -> Dict[str, object]:
    read_limit = max(
        _POLICY_TIMING_TREND_READ_MINIMUM,
        int(window_size) * _POLICY_TIMING_TREND_READ_MULTIPLIER,
    )
    history = _tail_jsonl_mappings(events_path, max_rows=read_limit)
    comparable = _comparable_timing_records(history, current, window_size=window_size)
    current_wall = _numeric_field(current, 'wall_seconds')
    current_cache_ratio = _numeric_field(current, 'cache_hit_ratio')
    wall_values = [
        value
        for value in (_numeric_field(row, 'wall_seconds') for row in comparable)
        if value is not None
    ]
    cache_values = [
        value
        for value in (_numeric_field(row, 'cache_hit_ratio') for row in comparable)
        if value is not None
    ]
    previous_wall = wall_values[-1] if wall_values else None
    average_wall = _average(wall_values)
    average_cache_ratio = _average(cache_values)
    delta_from_average = _delta(current_wall, average_wall)
    ratio_from_average = _delta_ratio(current_wall, average_wall)
    return {
        'window_size': int(window_size),
        'comparable_runs': len(comparable),
        'current_wall_seconds': _rounded_optional(current_wall),
        'previous_wall_seconds': _rounded_optional(previous_wall),
        'window_avg_wall_seconds': _rounded_optional(average_wall),
        'best_wall_seconds': _rounded_optional(min(wall_values) if wall_values else None),
        'worst_wall_seconds': _rounded_optional(max(wall_values) if wall_values else None),
        'wall_seconds_delta_from_previous': _rounded_optional(_delta(current_wall, previous_wall)),
        'wall_seconds_delta_ratio_from_previous': _rounded_optional(
            _delta_ratio(current_wall, previous_wall)
        ),
        'wall_seconds_delta_from_window_avg': _rounded_optional(delta_from_average),
        'wall_seconds_delta_ratio_from_window_avg': _rounded_optional(ratio_from_average),
        'cache_hit_ratio_window_avg': _rounded_optional(average_cache_ratio),
        'cache_hit_ratio_delta_from_window_avg': _rounded_optional(
            _delta(current_cache_ratio, average_cache_ratio)
        ),
        'status': _trend_status(ratio_from_average),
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
        'cache_miss_candidate_steps': baseline['cache_miss_candidate_steps'],
        'failed_steps': baseline['failed_steps'],
        'cache_state': baseline['cache_state'],
        'cache_hit_ratio': baseline['cache_hit_ratio'],
        'performance_baseline': baseline,
        'slowest': sorted(rows, key=lambda item: float(item['seconds']), reverse=True)[:8],
        'slowest_executed': sorted(
            (row for row in rows if not bool(row['cached'])),
            key=lambda item: float(item['seconds']),
            reverse=True,
        )[:8],
        'slowest_cached': sorted(
            (row for row in rows if bool(row['cached'])),
            key=lambda item: float(item['seconds']),
            reverse=True,
        )[:8],
    }
    events_path = _events_path(root)
    record['performance_trend'] = _timing_trend_record(
        events_path,
        record,
        window_size=_env_int(
            _POLICY_TIMING_TREND_WINDOW_ENV,
            default=_POLICY_TIMING_TREND_WINDOW_DEFAULT,
            minimum=1,
        ),
    )
    try:
        append_jsonl_mapping_path(events_path, record)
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
    executed_steps = len(rows) - cached_steps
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
    evidence.emit(
        f'Policy cache execution mix: executed={executed_steps} cached={cached_steps} '
        f'cache_miss_candidates={executed_steps}.'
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
