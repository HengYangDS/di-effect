#!/usr/bin/env python
"""Shared hook timing telemetry helpers.

Responsibility: centralize JSONL timing persistence and budget enforcement for git hooks.
Usage: imported by hook entrypoints that record elapsed stage timings.
Boundary: local env reads plus local JSONL writes only; no external process execution.
"""

# ============================================================================
# Imports
# ============================================================================

import json
import os
from datetime import datetime
from datetime import timezone
from pathlib import Path
from typing import Dict
from typing import List
from typing import Optional
from typing import Sequence
from typing import TextIO
from typing import Tuple

from _repo_env import load_stdlib_text_module

# ============================================================================
# Exports
# ============================================================================

__all__ = []

# ============================================================================
# Private Helpers
# ============================================================================


def _perf_events_path(root: Path, *, env_name: str, default_relative: Path) -> Path:
    """Resolve the performance event JSONL path for one hook."""
    raw = str(os.environ.get(env_name, '') or '').strip()
    if not raw:
        return root / default_relative
    path = Path(raw)
    if path.is_absolute():
        return path
    return root / path


def _append_jsonl(path: Path, payload: Dict[str, object]) -> None:
    """Append one JSON payload to a JSONL file."""
    stdlib_text = load_stdlib_text_module()
    with stdlib_text.open_text(path, mode='a', newline='\n', ensure_parent=True) as handle:
        handle.write(json.dumps(payload, ensure_ascii=True, sort_keys=True) + '\n')


def _budget_violations(budget_checks: Sequence[Tuple[str, float, float]]) -> List[str]:
    """Return budget violations for one hook timing payload."""
    violations: List[str] = []
    for stage, budget, elapsed in budget_checks:
        if budget > 0 and elapsed > budget:
            violations.append(
                '{0}={1:.2f}s > budget={2:.2f}s'.format(
                    stage,
                    elapsed,
                    budget,
                )
            )
    return violations


def _finalize_hook(  # noqa: PLR0913 - explicit hook telemetry payload inputs
    root: Path,
    *,
    event: str,
    hook_label: str,
    perf_env_name: str,
    perf_default_relative: Path,
    perf_enforced: bool,
    host_mode: bool,
    manifest_rel_path: Optional[str],
    stage_seconds: Dict[str, float],
    exit_code: int,
    budget_checks: Sequence[Tuple[str, float, float]],
    extra_payload: Optional[Dict[str, object]],
    stderr: TextIO,
) -> int:
    """Persist timing telemetry and apply optional budget enforcement."""
    violations = _budget_violations(budget_checks)
    payload: Dict[str, object] = {
        'event': event,
        'timestamp_utc': datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'),
        'host_mode': bool(host_mode),
        'manifest': str(manifest_rel_path or ''),
        'exit_code': int(exit_code),
        'budget_exceeded': bool(violations),
        'budget_violations': list(violations),
        'stage_seconds': {
            stage: round(float(stage_seconds.get(stage, 0.0)), 6)
            for stage, _budget, _elapsed in budget_checks
        },
    }
    if extra_payload:
        payload.update(extra_payload)
    try:
        _append_jsonl(
            _perf_events_path(
                root,
                env_name=perf_env_name,
                default_relative=perf_default_relative,
            ),
            payload,
        )
    except OSError as exc:
        stderr.write(
            'WARN: failed to persist {0} timing telemetry: {1}\n'.format(
                hook_label,
                exc,
            )
        )
    if not violations:
        return int(exit_code)
    stderr.write(
        'WARN: {0} timing budget exceeded: {1}\n'.format(
            hook_label,
            '; '.join(violations),
        )
    )
    if perf_enforced and int(exit_code) == 0:
        stderr.write(
            'ERROR: failing {0} due to timing budget enforcement.\n'.format(
                hook_label,
            )
        )
        return 3
    return int(exit_code)
