"""Tooling core-authority policy loading."""

# ============================================================================
# Imports
# ============================================================================

from functools import lru_cache
from typing import Dict
from typing import cast

from di_effect_tooling.repo.policy.checks.surfaces.governance.authority._tooling_core.policy.constants import (
    TOOLING_CORE_AUTHORITY_POLICY_DEFAULT_PATH,
)
from di_effect_tooling.repo.policy.checks.surfaces.governance.authority._tooling_core.policy.constants import (
    TOOLING_CORE_AUTHORITY_POLICY_ENV,
)
from di_effect_tooling.repo.policy.checks.surfaces.governance.authority._tooling_core.policy.model.policy import (
    ToolingCoreAuthorityPolicy,
)
from di_effect_tooling.repo.policy.checks.surfaces.governance.authority._tooling_core.policy.parsing import (
    as_guidance_hint,
)
from di_effect_tooling.repo.policy.checks.surfaces.governance.authority._tooling_core.policy.parsing import (
    parse_authority_roots,
)
from di_effect_tooling.repo.policy.checks.surfaces.governance.authority._tooling_core.policy.parsing import (
    parse_core_families,
)
from di_effect_tooling.repo.policy.checks.surfaces.governance.authority._tooling_core.policy.parsing import (
    parse_lanes,
)
from di_effect_tooling.repo.policy.checks.surfaces.governance.authority._tooling_core.policy.parsing import (
    strict_rel_path_tuple,
)
from di_effect_tooling.repo.policy.checks.surfaces.governance.authority._tooling_core.policy.parsing import (
    strict_string_tuple,
)
from di_effect_tooling.repo.policy.checks.surfaces.governance.authority._tooling_core.policy.validation import (
    validate_policy,
)
from di_effect_tooling.repo.runtime.policy.loading import load_toml_policy_strict
from di_effect_tooling.repo.runtime.policy.require_scalar import require_int

# ============================================================================
# Public API
# ============================================================================


@lru_cache(maxsize=1)
def load_tooling_core_authority_policy() -> ToolingCoreAuthorityPolicy:
    """Return the cached tooling core-authority policy."""
    payload = load_toml_policy_strict(
        env_key=TOOLING_CORE_AUTHORITY_POLICY_ENV,
        default_rel=TOOLING_CORE_AUTHORITY_POLICY_DEFAULT_PATH,
    )
    if not isinstance(payload, dict):
        raise TypeError('Tooling core authority policy must load as a dict payload.')
    return _apply_payload(payload)


# ============================================================================
# Private Helpers
# ============================================================================


def _apply_payload(payload: dict) -> ToolingCoreAuthorityPolicy:
    scan = cast(Dict[str, object], payload['scan'])
    governance = cast(Dict[str, object], payload['governance'])
    guidance = cast(Dict[str, object], payload['guidance'])
    policy = ToolingCoreAuthorityPolicy(
        scan_roots=strict_rel_path_tuple(scan['roots'], label='scan.roots'),
        scan_suffixes=strict_string_tuple(scan['suffixes'], label='scan.suffixes'),
        minimum_python_files=require_int(
            scan['minimum_python_files'],
            field='scan.minimum_python_files',
            minimum=1,
        ),
        migration_inventory_review_window_days=require_int(
            governance['migration_inventory_review_window_days'],
            field='governance.migration_inventory_review_window_days',
            minimum=1,
        ),
        authority_roots=parse_authority_roots(payload['authority_roots']),
        core_families=parse_core_families(payload['core_families']),
        lanes=parse_lanes(payload['lanes']),
        guidance_hint=as_guidance_hint(guidance['segments'], label='guidance.segments'),
    )
    return validate_policy(policy)
