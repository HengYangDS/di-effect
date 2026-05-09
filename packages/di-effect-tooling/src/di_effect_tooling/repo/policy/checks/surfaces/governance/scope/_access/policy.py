"""Changed-scope access policy helpers.

Responsibility: load changed-scope reader access guardrails from policy TOML.
Usage: import the cached policy from changed-scope access checks.
Boundary: parse and normalize policy only; repository scanning lives in sibling surfaces.
"""

# ============================================================================
# Imports
# ============================================================================

from functools import lru_cache
from pathlib import Path
from typing import Dict
from typing import Tuple
from typing import cast

from di_effect_compat.runtime.attrs import field
from di_effect_compat.runtime.attrs import frozen
from di_effect_tooling.repo.runtime.policy.loading import load_toml_policy_strict
from di_effect_tooling.repo.runtime.policy.require_scalar import require_bool
from di_effect_tooling.repo.runtime.policy.require_sequence import require_guidance_hint
from di_effect_tooling.repo.runtime.policy.require_sequence import require_rel_path_tuple
from di_effect_tooling.repo.runtime.policy.require_sequence import require_string_tuple

# ============================================================================
# Types and Constants
# ============================================================================

CHANGED_SCOPE_ACCESS_POLICY_ENV = 'DI_EFFECT_CHANGED_SCOPE_ACCESS_POLICY_PATH'
CHANGED_SCOPE_ACCESS_POLICY_DEFAULT_PATH = Path('.config/tooling/repo/changed_scope_access.toml')
CHANGED_SCOPE_ACCESS_POLICY_PATH = CHANGED_SCOPE_ACCESS_POLICY_DEFAULT_PATH.as_posix()

# ============================================================================
# Public API
# ============================================================================


@frozen
class ChangedScopeAccessPolicy:
    """One loaded changed-scope access policy."""

    scan_roots: Tuple[Path, ...] = field(factory=tuple, converter=tuple)
    scan_suffixes: Tuple[str, ...] = field(factory=tuple, converter=tuple)
    git_reader_allowed_paths: Tuple[Path, ...] = field(factory=tuple, converter=tuple)
    control_plane_reader_allowed_paths: Tuple[Path, ...] = field(factory=tuple, converter=tuple)
    git_reader_tokens: Tuple[str, ...] = field(factory=tuple, converter=tuple)
    control_plane_reader_tokens: Tuple[str, ...] = field(factory=tuple, converter=tuple)
    fail_on_stale_allowlist: bool = True
    guidance_hint: str = ''


@lru_cache(maxsize=1)
def load_changed_scope_access_policy() -> ChangedScopeAccessPolicy:
    """Return the cached changed-scope access policy."""
    payload = load_toml_policy_strict(
        env_key=CHANGED_SCOPE_ACCESS_POLICY_ENV,
        default_rel=CHANGED_SCOPE_ACCESS_POLICY_DEFAULT_PATH,
    )
    if not isinstance(payload, dict):
        raise TypeError('Changed-scope access policy must load as a dict payload.')
    return _apply_payload(payload)


# ============================================================================
# Private Helpers
# ============================================================================


def _apply_payload(payload: dict) -> ChangedScopeAccessPolicy:
    scan = cast(Dict[str, object], payload['scan'])
    allow = cast(Dict[str, object], payload['allow'])
    rules = cast(Dict[str, object], payload['rules'])
    guidance = cast(Dict[str, object], payload['guidance'])
    return ChangedScopeAccessPolicy(
        scan_roots=require_rel_path_tuple(scan['roots'], label='scan.roots'),
        scan_suffixes=require_string_tuple(scan['suffixes'], label='scan.suffixes'),
        git_reader_allowed_paths=require_rel_path_tuple(
            allow['git_reader_paths'],
            label='allow.git_reader_paths',
        ),
        control_plane_reader_allowed_paths=require_rel_path_tuple(
            allow['control_plane_reader_paths'],
            label='allow.control_plane_reader_paths',
        ),
        git_reader_tokens=require_string_tuple(
            rules['git_reader_tokens'],
            label='rules.git_reader_tokens',
        ),
        control_plane_reader_tokens=require_string_tuple(
            rules['control_plane_reader_tokens'],
            label='rules.control_plane_reader_tokens',
        ),
        fail_on_stale_allowlist=require_bool(
            rules['fail_on_stale_allowlist'],
            label='rules.fail_on_stale_allowlist',
        ),
        guidance_hint=require_guidance_hint(guidance['segments'], label='guidance.segments'),
    )
