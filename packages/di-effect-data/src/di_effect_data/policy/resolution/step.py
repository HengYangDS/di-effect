"""Policy step-metadata resolution helpers.

Responsibility: Resolve step metadata against pipeline metadata and policy conflict rules.
Usage: Use when evaluating step-level policy payloads.
Boundary: No orchestration behavior beyond resolution and issue emission.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping
from typing import cast

from di_effect_core.diagnostics.validation import issue
from di_effect_core.runtime.maps.backend import MapBackend
from di_effect_core.runtime.maps.backend import map_backend
from di_effect_data.metadata.merge import merge_metadata
from di_effect_data.metadata.validation.issue_levels import LEVEL_ERROR
from di_effect_data.metadata.validation.issue_levels import LEVEL_WARNING
from di_effect_data.policy.resolution.bounds import apply_policy_lower_bounds
from di_effect_data.policy.resolution.bounds import is_numeric_policy_value

# ============================================================================
# Public API
# ============================================================================


def resolve_step_metadata(
    pipeline_meta: Mapping[str, object] | None,
    step_meta: Mapping[str, object] | None,
    *,
    defaults: Mapping[str, object] | None = None,
    step_timeout_s: int | None = None,
    strict: bool,
) -> tuple["MapBackend", list]:
    """Resolve policy metadata and apply conflict rules.

    A lower-bound issue is reported only for a value that is lowered.
    """
    pipeline_meta = pipeline_meta or {}
    step_meta = step_meta or {}
    merged = merge_metadata(pipeline_meta, step_meta, defaults=defaults)
    resolved = apply_policy_lower_bounds(merged, pipeline_meta, step_meta)
    issues = []
    level = LEVEL_ERROR if strict else LEVEL_WARNING

    backfill_runs = resolved.get("backfill.max_runs")
    concurrency = resolved.get("resource.concurrency")
    if is_numeric_policy_value(backfill_runs) and is_numeric_policy_value(concurrency):
        backfill_value = cast("float", backfill_runs)
        concurrency_value = cast("float", concurrency)
        if backfill_value > concurrency_value:
            resolved["backfill.max_runs"] = concurrency
            issues.append(
                issue(
                    level=level,
                    message="backfill.max_runs exceeds resource.concurrency; using lower value",
                    key="backfill.max_runs",
                )
            )

    sla_max = resolved.get("sla.max_duration_s")
    if is_numeric_policy_value(sla_max) and step_timeout_s is not None:
        sla_value = cast("float", sla_max)
        if sla_value > step_timeout_s:
            resolved["sla.max_duration_s"] = step_timeout_s
            issues.append(
                issue(
                    level=level,
                    message="sla.max_duration_s exceeds step timeout; using lower value",
                    key="sla.max_duration_s",
                )
            )

    if (
        resolved.get("trigger.type") == "event"
        and "backfill.window" in resolved
        and "backfill.event_window" in resolved
    ):
        resolved.pop("backfill.window", None)

    return map_backend(resolved), issues
