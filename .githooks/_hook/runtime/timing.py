"""Shared hook timing helpers."""

# ============================================================================
# Imports
# ============================================================================

import json
from collections.abc import Sequence
from pathlib import Path
from typing import TextIO

from _hook.repo.loading import _load_stdlib_text_module
from _hook.repo.surfaces.runtime import load_repo_control_plane_env_module
from di_effect_foundation.runtime.attrs import frozen
from di_effect_stdlib.runtime.time import utc_now

# ============================================================================
# Private Helpers
# ============================================================================

_BUDGET_JITTER_FLOOR_SECONDS = 0.25
_BUDGET_JITTER_RATIO = 0.01


@frozen
class _HookTimingFinalizeConfig:
    """Static timing-finalization settings for one hook family."""

    event: str
    hook_label: str
    timing_default_relative: Path
    timing_enforced: bool
    stderr: TextIO


@frozen
class _HookTimingFinalizePayload:
    """Dynamic timing payload for one finalized hook invocation."""

    root: Path
    host_mode: bool
    governance_manifest_rel_path: str | None
    stage_seconds: dict[str, float]
    exit_code: int
    budget_checks: Sequence[tuple[str, float, float]]
    extra_payload: dict[str, object] | None


def _timing_events_path(root: Path, *, default_relative: Path) -> Path:
    """Resolve the timing event JSONL path for one hook."""
    return root / default_relative


def _append_jsonl(path: Path, payload: dict[str, object]) -> None:
    """Append one JSON payload to a JSONL file."""
    stdlib_text = _load_stdlib_text_module()
    with stdlib_text.open_text(path, mode='a', newline='\n', ensure_parent=True) as handle:
        handle.write(json.dumps(payload, ensure_ascii=True, sort_keys=True) + '\n')


def _budget_violations(budget_checks: Sequence[tuple[str, float, float]]) -> list[str]:
    """Return budget violations for one hook timing payload."""
    violations: list[str] = []
    for stage, budget, elapsed in budget_checks:
        if _budget_exceeded(budget=budget, elapsed=elapsed):
            violations.append(f'{stage}={elapsed:.2f}s > budget={budget:.2f}s')
    return violations


def _budget_exceeded(*, budget: float, elapsed: float) -> bool:
    """Return whether one timing row materially exceeds its configured budget."""
    if budget <= 0:
        return False
    return elapsed > budget + _budget_jitter_tolerance_seconds(budget)


def _budget_jitter_tolerance_seconds(budget: float) -> float:
    """Return the governed timing jitter tolerance for one budget."""
    return max(_BUDGET_JITTER_FLOOR_SECONDS, budget * _BUDGET_JITTER_RATIO)


def _add_stage_seconds(stage_seconds: dict[str, float], stage_key: str, elapsed: float) -> None:
    """Accumulate one elapsed duration under one stable stage key."""
    stage_seconds[stage_key] = float(stage_seconds.get(stage_key, 0.0)) + float(elapsed)


def _build_budget_checks(
    *,
    budget_defaults: Sequence[tuple[str, float, str]],
    stage_seconds: dict[str, float],
) -> tuple[tuple[str, float, float], ...]:
    """Build stable hook budget tuples from fixed policy defaults and stage timings."""
    return tuple(
        (
            label,
            budget_seconds,
            stage_seconds.get(stage_key, 0.0),
        )
        for label, budget_seconds, stage_key in budget_defaults
    )


def _normalize_governance_manifest_rel_path(value: str | None) -> str:
    """Return one normalized governance-facts manifest path payload value."""
    return str(value or '').strip().replace('\\', '/')


def _timing_stage_seconds(
    payload: _HookTimingFinalizePayload,
) -> dict[str, float]:
    """Return rounded stage timing payload values in stable budget order."""
    return {
        stage: round(float(payload.stage_seconds.get(stage, 0.0)), 6)
        for stage, _budget, _elapsed in payload.budget_checks
    }


def _resolve_changed_scope_authority(*, governance_manifest_rel_path: str | None) -> str:
    """Return the canonical changed-scope authority for one finalized hook payload."""
    if not _normalize_governance_manifest_rel_path(governance_manifest_rel_path):
        return ''
    env_module = load_repo_control_plane_env_module()
    return str(env_module.GOVERNANCE_FACTS_CHANGED_SCOPE_AUTHORITY or '').strip()


def _build_timing_payload_data(
    *,
    config: _HookTimingFinalizeConfig,
    payload: _HookTimingFinalizePayload,
    violations: Sequence[str],
) -> dict[str, object]:
    """Return the serialized timing payload for one finalized hook invocation."""
    governance_manifest_value = _normalize_governance_manifest_rel_path(
        payload.governance_manifest_rel_path
    )
    payload_data: dict[str, object] = {
        'event': config.event,
        'timestamp_utc': utc_now(),
        'host_mode': bool(payload.host_mode),
        'governance_manifest': governance_manifest_value,
        'changed_scope_authority': _resolve_changed_scope_authority(
            governance_manifest_rel_path=governance_manifest_value,
        ),
        'exit_code': int(payload.exit_code),
        'budget_exceeded': bool(violations),
        'budget_violations': list(violations),
        'stage_seconds': _timing_stage_seconds(payload),
    }
    if payload.extra_payload:
        payload_data.update(payload.extra_payload)
    return payload_data


def _persist_timing_payload(
    *,
    config: _HookTimingFinalizeConfig,
    root: Path,
    payload_data: dict[str, object],
) -> None:
    """Persist one finalized hook timing payload as JSONL."""
    _append_jsonl(
        _timing_events_path(
            root,
            default_relative=config.timing_default_relative,
        ),
        payload_data,
    )


def _finalize_hook_exit_code(
    *,
    config: _HookTimingFinalizeConfig,
    exit_code: int,
    violations: Sequence[str],
) -> int:
    """Return the final hook exit code after optional timing-budget enforcement."""
    if not violations:
        return int(exit_code)
    config.stderr.write(
        f'WARN: {config.hook_label} timing budget exceeded: {"; ".join(violations)}\n'
    )
    if config.timing_enforced and int(exit_code) == 0:
        config.stderr.write(
            f'ERROR: failing {config.hook_label} due to timing budget enforcement.\n'
        )
        return 3
    return int(exit_code)


def _finalize_hook(
    *,
    config: _HookTimingFinalizeConfig,
    payload: _HookTimingFinalizePayload,
) -> int:
    """Persist timing telemetry and apply optional budget enforcement."""
    violations = _budget_violations(payload.budget_checks)
    payload_data = _build_timing_payload_data(
        config=config,
        payload=payload,
        violations=violations,
    )
    try:
        _persist_timing_payload(
            config=config,
            root=payload.root,
            payload_data=payload_data,
        )
    except OSError as exc:
        config.stderr.write(
            f'WARN: failed to persist {config.hook_label} timing telemetry: {exc}\n'
        )
    return _finalize_hook_exit_code(
        config=config,
        exit_code=int(payload.exit_code),
        violations=violations,
    )
