"""Pre-push finalization policy helpers."""

# ============================================================================
# Imports
# ============================================================================

from functools import partial
from pathlib import Path
from typing import Callable
from typing import Dict
from typing import Sequence
from typing import TextIO
from typing import Tuple

import _hook.runtime.timing as hook_timing

from di_effect_compat.runtime.attrs import frozen

# ============================================================================
# Private Helpers
# ============================================================================


@frozen
class _PrePushFinalizeRuntimeConfig:
    """Static pre-push timing/finalization dependencies."""

    budget_defaults: Sequence[Tuple[str, float, str]]
    timing_default_relative: Path
    hook_timing_enforced: Callable[[], bool]
    shared_finalize_hook: Callable[..., int]
    stderr: TextIO


def _build_pre_push_finalize_hook(
    *,
    budget_defaults: Sequence[Tuple[str, float, str]],
    timing_default_relative: Path,
    hook_timing_enforced: Callable[[], bool],
    stderr: TextIO,
) -> Callable[..., int]:
    """Return the finalized pre-push telemetry hook."""
    return partial(
        _finalize_pre_push,
        finalize_runtime=_PrePushFinalizeRuntimeConfig(
            budget_defaults=budget_defaults,
            timing_default_relative=timing_default_relative,
            hook_timing_enforced=hook_timing_enforced,
            shared_finalize_hook=hook_timing._finalize_hook,
            stderr=stderr,
        ),
    )


def _finalize_pre_push(
    *,
    root: object,
    host_mode: bool,
    governance_manifest_rel_path: object,
    stage_seconds: Dict[str, float],
    exit_code: int,
    state: object,
    finalize_runtime: _PrePushFinalizeRuntimeConfig,
) -> int:
    """Persist pre-push telemetry and apply optional budget enforcement."""
    return finalize_runtime.shared_finalize_hook(
        config=hook_timing._HookTimingFinalizeConfig(
            event='pre_push_hook',
            hook_label='pre-push',
            timing_default_relative=finalize_runtime.timing_default_relative,
            timing_enforced=finalize_runtime.hook_timing_enforced(),
            stderr=finalize_runtime.stderr,
        ),
        payload=hook_timing._HookTimingFinalizePayload(
            root=root,
            host_mode=host_mode,
            governance_manifest_rel_path=governance_manifest_rel_path,
            stage_seconds=stage_seconds,
            exit_code=exit_code,
            budget_checks=hook_timing._build_budget_checks(
                budget_defaults=finalize_runtime.budget_defaults,
                stage_seconds=stage_seconds,
            ),
            extra_payload={
                'strict_mode': bool(state.strict_mode),
                'run_hardening': bool(state.run_hardening),
                'template_checks_required': bool(state.template_checks_required),
                'changed_count': -1 if state.changed_files is None else len(state.changed_files),
            },
        ),
    )
