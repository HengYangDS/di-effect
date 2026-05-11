"""Policy step environment projection helpers.

Responsibility: build canonical policy step environment mappings for execution and reprobe flows.
Usage: import from policy execution owners that need one consistent step-env projection.
Boundary: env shaping only; scheduling and command execution stay in sibling owners.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import Mapping
from typing import cast

import di_effect_tooling.repo.policy.model.constants as policy_constants
from di_effect_tooling.repo.policy.model.constants import FAST_POLICY_MODES
from di_effect_tooling.repo.policy.runtime.step_policy.registry import (
    resolve_policy_runtime_step_policy,
)
from di_effect_tooling.workflow.execution.support.policy_runtime import resolve_step_env

# ============================================================================
# Public API
# ============================================================================


def build_policy_step_env(
    step: Mapping[str, object],
    env: Mapping[str, str],
    *,
    policy_mode: str,
) -> Dict[str, str]:
    """Return the canonical env mapping for one repo-policy runtime step."""
    runtime_policy = resolve_policy_runtime_step_policy(step)
    base_env = dict(env)
    base_env.setdefault(policy_constants.POLICY_MODE_ENV, str(policy_mode))
    step_env_overrides = step.get('env')
    if not isinstance(step_env_overrides, Mapping):
        step_env_overrides = None
    else:
        step_env_overrides = cast(Mapping[str, str], step_env_overrides)
    return resolve_step_env(
        label=str(step.get('label') or ''),
        env=base_env,
        policy_mode=policy_mode,
        fast_modes=FAST_POLICY_MODES,
        fast_env_updates=dict(runtime_policy.fast_env) if runtime_policy else None,
        clear_pythonpath=bool(runtime_policy and runtime_policy.clear_pythonpath),
        step_env_overrides=step_env_overrides,
    )
