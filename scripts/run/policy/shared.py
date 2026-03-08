"""Common policy runtime adapters."""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import List
from typing import Optional

from di_effect_tooling.workflow.policy_runtime import build_step as build_policy_step
from di_effect_tooling.workflow.policy_runtime import resolve_step_env
from di_effect_tooling.workflow.policy_runtime import should_run_step as should_run_policy_step
from scripts.run.policy.constants import CLEAR_PYTHONPATH_LABELS
from scripts.run.policy.constants import FAST_POLICY_MODES
from scripts.run.policy.constants import FAST_STEP_ENV_OVERRIDES

# ============================================================================
# Public API
# ============================================================================


def make_step(
    label: str,
    command: List[str],
    requires: Optional[List[str]] = None,
    modes: Optional[List[str]] = None,
) -> dict:
    """Build a policy step payload."""
    return _make_step(label=label, command=command, requires=requires, modes=modes)


def should_run_step(
    step: dict,
    *,
    changed_only: bool,
    flags: Dict[str, bool],
    changed_files: Optional[List[str]],
    policy_mode: str,
) -> bool:
    """Resolve whether a step should execute for current scope."""
    return _should_run_step(
        step,
        changed_only=changed_only,
        flags=flags,
        changed_files=changed_files,
        policy_mode=policy_mode,
    )


def build_step_env(label: str, env: Dict[str, str], *, policy_mode: str) -> Dict[str, str]:
    """Return environment for a specific policy step."""
    return _build_step_env(label=label, env=env, policy_mode=policy_mode)


# ============================================================================
# Helpers
# ============================================================================


def _make_step(
    label: str,
    command: List[str],
    requires: Optional[List[str]] = None,
    modes: Optional[List[str]] = None,
) -> dict:
    """Build a policy step payload."""
    return build_policy_step(
        label=label,
        command=command,
        requires=requires,
        modes=modes,
    )


def _should_run_step(
    step: dict,
    *,
    changed_only: bool,
    flags: Dict[str, bool],
    changed_files: Optional[List[str]],
    policy_mode: str,
) -> bool:
    """Resolve whether a step should execute for current scope."""
    return should_run_policy_step(
        step,
        changed_only=changed_only,
        flags=flags,
        changed_files=changed_files,
        policy_mode=policy_mode,
    )


def _build_step_env(label: str, env: Dict[str, str], *, policy_mode: str) -> Dict[str, str]:
    """Return environment for a specific policy step."""
    return resolve_step_env(
        label=label,
        env=env,
        policy_mode=policy_mode,
        fast_modes=FAST_POLICY_MODES,
        fast_env_overrides=FAST_STEP_ENV_OVERRIDES,
        clear_pythonpath_labels=CLEAR_PYTHONPATH_LABELS,
    )
