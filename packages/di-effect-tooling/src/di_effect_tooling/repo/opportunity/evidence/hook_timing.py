"""Hook timing skill evidence parsing.

Responsibility: parse bounded hook timing observations for skill evidence.
Usage: called by skill opportunity evidence mining.
Boundary: structured JSONL parsing only; no hook execution or filesystem access.
"""

# ============================================================================
# Imports
# ============================================================================

import re
from collections.abc import Mapping
from collections.abc import Sequence
from pathlib import Path
from typing import cast

from di_effect_stdlib.config.loaders.formats.json.parse import parse_json_document

# ============================================================================
# Types and Constants
# ============================================================================

HOOK_TIMING_EVIDENCE_FILES = (
    Path('var/reports/hooks/pre-commit.events.jsonl'),
    Path('var/reports/hooks/pre-push.events.jsonl'),
)
POLICY_TIMING_EVIDENCE_FILE = Path('var/reports/quality/policy-step-timings.jsonl')
_HOOK_TIMING_EVIDENCE_PATHS = frozenset(path.as_posix() for path in HOOK_TIMING_EVIDENCE_FILES)
_POLICY_FULL_STAGE = 'policy_full'
_POLICY_TIMING_MATCH_FLOOR_SECONDS = 3.0
_POLICY_TIMING_MATCH_RATIO = 0.05
_POLICY_TIMING_SLOWEST_STEP_LIMIT = 3
_BUDGET_VIOLATION_STAGE_RE = re.compile(r'^\s*([A-Za-z0-9_.:-]+)\s*=')

# ============================================================================
# Public API
# ============================================================================


def is_hook_timing_evidence_file(rel_source: str) -> bool:
    """Return whether a repo-relative path is an approved hook timing file."""
    return rel_source in _HOOK_TIMING_EVIDENCE_PATHS


def hook_timing_unresolved_budget_overrun_detail(
    text: str,
    *,
    policy_timing_rows: Sequence[Mapping[str, object]] = (),
) -> str | None:
    """Return budget detail when no later parseable hook row clears the overrun."""
    if not text:
        return None
    unresolved_budget_overrun_payload: Mapping[object, object] | None = None
    for line in text.splitlines():
        if not line.strip():
            continue
        try:
            payload = parse_json_document(line)
        except ValueError:
            continue
        if not isinstance(payload, Mapping):
            continue
        payload_mapping = cast('Mapping[object, object]', payload)
        if payload_mapping.get('budget_exceeded') is True:
            unresolved_budget_overrun_payload = payload_mapping
        elif unresolved_budget_overrun_payload is not None and _clean_row_closes_budget_overrun(
            previous_payload=unresolved_budget_overrun_payload,
            clean_payload=payload_mapping,
        ):
            unresolved_budget_overrun_payload = None
        else:
            continue
    if unresolved_budget_overrun_payload is None:
        return None
    return _hook_timing_budget_detail(
        unresolved_budget_overrun_payload,
        policy_timing_rows=policy_timing_rows,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _hook_timing_budget_detail(
    payload: Mapping[object, object],
    *,
    policy_timing_rows: Sequence[Mapping[str, object]] = (),
) -> str:
    detail_parts: list[str] = []
    violations = payload.get('budget_violations')
    if isinstance(violations, list):
        violation_texts = [str(item).strip() for item in violations if str(item).strip()]
        if violation_texts:
            detail_parts.append('budget_violations: {}'.format('; '.join(violation_texts)))
    policy_detail = _matching_policy_timing_detail(payload, policy_timing_rows)
    if policy_detail:
        detail_parts.append(policy_detail)
    return '; '.join(detail_parts)


def _matching_policy_timing_detail(
    hook_payload: Mapping[object, object],
    policy_timing_rows: Sequence[Mapping[str, object]],
) -> str:
    target_wall_seconds = _hook_policy_full_seconds(hook_payload)
    if target_wall_seconds is None or target_wall_seconds <= 0:
        return ''
    row = _matching_policy_timing_row(
        policy_timing_rows,
        target_wall_seconds=target_wall_seconds,
    )
    if row is None:
        return ''
    return _policy_timing_detail(row)


def _clean_row_closes_budget_overrun(
    *,
    previous_payload: Mapping[object, object],
    clean_payload: Mapping[object, object],
) -> bool:
    if clean_payload.get('budget_exceeded') is True:
        return False
    violated_stages = _violated_stage_names(previous_payload)
    if not violated_stages:
        return True
    stage_seconds = clean_payload.get('stage_seconds')
    if not isinstance(stage_seconds, Mapping):
        return False
    stage_mapping = cast('Mapping[object, object]', stage_seconds)
    for stage in violated_stages:
        elapsed = _float_value(stage_mapping.get(stage))
        if elapsed is None or elapsed <= 0:
            return False
    return True


def _violated_stage_names(payload: Mapping[object, object]) -> tuple[str, ...]:
    violations = payload.get('budget_violations')
    if not isinstance(violations, list):
        return ()
    stages: list[str] = []
    for item in violations:
        match = _BUDGET_VIOLATION_STAGE_RE.match(str(item))
        if not match:
            continue
        stage = match.group(1).strip()
        if stage and stage not in stages:
            stages.append(stage)
    return tuple(stages)


def _hook_policy_full_seconds(payload: Mapping[object, object]) -> float | None:
    stage_seconds = payload.get('stage_seconds')
    if not isinstance(stage_seconds, Mapping):
        return None
    stage_mapping = cast('Mapping[object, object]', stage_seconds)
    return _float_value(stage_mapping.get(_POLICY_FULL_STAGE))


def _matching_policy_timing_row(
    rows: Sequence[Mapping[str, object]],
    *,
    target_wall_seconds: float,
) -> Mapping[str, object] | None:
    tolerance = max(
        _POLICY_TIMING_MATCH_FLOOR_SECONDS,
        target_wall_seconds * _POLICY_TIMING_MATCH_RATIO,
    )
    for row in reversed(rows):
        if str(row.get('event', '') or '') != 'policy_timing':
            continue
        if str(row.get('policy_mode', '') or '') != 'full':
            continue
        run_shape = str(row.get('run_shape', '') or '')
        if run_shape and run_shape != 'full':
            continue
        if bool(row.get('changed_only')):
            continue
        wall_seconds = _float_value(row.get('wall_seconds'))
        if wall_seconds is None:
            continue
        if abs(wall_seconds - target_wall_seconds) <= tolerance:
            return row
    return None


def _policy_timing_detail(row: Mapping[str, object]) -> str:
    detail_parts: list[str] = []
    wall_seconds = _float_value(row.get('wall_seconds'))
    if wall_seconds is not None:
        detail_parts.append(f'policy_timing: wall={wall_seconds:.2f}s')
    cached_steps = _int_value(row.get('cached_steps'))
    step_count = _int_value(row.get('step_count'))
    if cached_steps is not None and step_count is not None and step_count > 0:
        cache_ratio = 100.0 * float(cached_steps) / float(step_count)
        detail_parts.append(f'cache={cached_steps}/{step_count} ({cache_ratio:.1f}%)')
    executed_steps = _int_value(row.get('executed_steps'))
    if executed_steps is not None:
        detail_parts.append(f'executed={executed_steps}')
    slowest_steps = _policy_slowest_step_detail(row, key='slowest_executed')
    if slowest_steps:
        detail_parts.append(f'slowest={slowest_steps}')
    slowest_cached_steps = _policy_slowest_step_detail(row, key='slowest_cached')
    if slowest_cached_steps:
        detail_parts.append(f'slowest_cached={slowest_cached_steps}')
    return '; '.join(detail_parts)


def _policy_slowest_step_detail(row: Mapping[str, object], *, key: str) -> str:
    value = row.get(key)
    if not isinstance(value, list):
        return ''
    parts: list[str] = []
    for item in value:
        if not isinstance(item, Mapping):
            continue
        item_mapping = cast('Mapping[object, object]', item)
        label = _compact_text(item_mapping.get('label'))
        seconds = _float_value(item_mapping.get('seconds'))
        if not label or seconds is None:
            continue
        parts.append(f'{label} {seconds:.2f}s')
        if len(parts) >= _POLICY_TIMING_SLOWEST_STEP_LIMIT:
            break
    return ', '.join(parts)


def _float_value(value: object) -> float | None:
    if value is None or isinstance(value, bool):
        return None
    if not isinstance(value, (str, int, float)):
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _int_value(value: object) -> int | None:
    if value is None or isinstance(value, bool):
        return None
    if not isinstance(value, (str, int, float)):
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def _compact_text(value: object) -> str:
    return ' '.join(str(value or '').strip().split())
