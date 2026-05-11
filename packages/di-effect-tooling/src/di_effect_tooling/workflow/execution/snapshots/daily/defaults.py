"""Daily snapshot workflow defaults.

Responsibility: load package and repo override defaults for the daily snapshot workflow.
Usage: import DEFAULTS from daily snapshot planning and CLI modules.
Boundary: profile loading only; workflow execution lives in control.py.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_tooling.repo.runtime.arguments.namespace import RuntimeNamespace
from di_effect_tooling.repo.runtime.policy.profiles.action import action_profile_table
from di_effect_tooling.repo.runtime.policy.profiles.action import load_action_profile
from di_effect_tooling.repo.runtime.profile_defaults.sources import optional_profile_text

# ============================================================================
# Types and Constants
# ============================================================================

_ACTION_PROFILE_ID = 'act:run_daily_snapshots'

# ============================================================================
# Module State
# ============================================================================

_PROFILE = load_action_profile(_ACTION_PROFILE_ID)
_DEFAULT_PAYLOAD = action_profile_table(_PROFILE, 'defaults', action_id=_ACTION_PROFILE_ID)
DEFAULTS = RuntimeNamespace(
    snapshot_id=optional_profile_text(_DEFAULT_PAYLOAD.get('snapshot_id')),
    skip_policy=bool(_DEFAULT_PAYLOAD.get('skip_policy')),
    include_work_tracking_sync=bool(_DEFAULT_PAYLOAD.get('include_work_tracking_sync')),
    work_tracking_source_provider=optional_profile_text(
        _DEFAULT_PAYLOAD.get('work_tracking_source_provider')
    ),
    work_tracking_target_provider=optional_profile_text(
        _DEFAULT_PAYLOAD.get('work_tracking_target_provider')
    ),
    skip_golden_path=bool(_DEFAULT_PAYLOAD.get('skip_golden_path')),
    include_examples=bool(_DEFAULT_PAYLOAD.get('include_examples')),
    include_e2e=bool(_DEFAULT_PAYLOAD.get('include_e2e')),
    env_file=optional_profile_text(_DEFAULT_PAYLOAD.get('env_file')),
    artifacts_dir=str(_DEFAULT_PAYLOAD.get('artifacts_dir') or 'var/artifacts/golden_path'),
    continue_on_failure=bool(_DEFAULT_PAYLOAD.get('continue_on_failure')),
    verbose_output=bool(_DEFAULT_PAYLOAD.get('verbose_output')),
    evidence_dir=optional_profile_text(_DEFAULT_PAYLOAD.get('evidence_dir')),
    evidence_tag=optional_profile_text(_DEFAULT_PAYLOAD.get('evidence_tag')),
)
