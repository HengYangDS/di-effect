"""Governance-fact access policy helpers.

Responsibility: load governance-fact transport guardrails from policy TOML.
Usage: import the cached policy from governance-fact access checks.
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

GOVERNANCE_FACT_ACCESS_POLICY_ENV = 'DI_EFFECT_GOVERNANCE_FACT_ACCESS_POLICY_PATH'
GOVERNANCE_FACT_ACCESS_POLICY_DEFAULT_PATH = Path(
    '.config/tooling/repo/governance_fact_access.toml'
)
GOVERNANCE_FACT_ACCESS_POLICY_PATH = GOVERNANCE_FACT_ACCESS_POLICY_DEFAULT_PATH.as_posix()

# ============================================================================
# Public API
# ============================================================================


@frozen
class GovernanceFactAccessPolicy:
    """One loaded governance-fact access policy."""

    scan_roots: Tuple[Path, ...] = field(factory=tuple, converter=tuple)
    scan_suffixes: Tuple[str, ...] = field(factory=tuple, converter=tuple)
    allowed_paths: Tuple[Path, ...] = field(factory=tuple, converter=tuple)
    reader_allowed_paths: Tuple[Path, ...] = field(factory=tuple, converter=tuple)
    writer_allowed_paths: Tuple[Path, ...] = field(factory=tuple, converter=tuple)
    materializer_allowed_paths: Tuple[Path, ...] = field(factory=tuple, converter=tuple)
    weak_field_allowed_paths: Tuple[Path, ...] = field(factory=tuple, converter=tuple)
    manifest_env_names: Tuple[str, ...] = field(factory=tuple, converter=tuple)
    manifest_env_identifiers: Tuple[str, ...] = field(factory=tuple, converter=tuple)
    transport_writer_tokens: Tuple[str, ...] = field(factory=tuple, converter=tuple)
    raw_materializer_tokens: Tuple[str, ...] = field(factory=tuple, converter=tuple)
    raw_reader_tokens: Tuple[str, ...] = field(factory=tuple, converter=tuple)
    retired_alias_tokens: Tuple[str, ...] = field(factory=tuple, converter=tuple)
    weak_field_tokens: Tuple[str, ...] = field(factory=tuple, converter=tuple)
    fail_on_stale_allowlist: bool = True
    guidance_hint: str = ''


@lru_cache(maxsize=1)
def load_governance_fact_access_policy() -> GovernanceFactAccessPolicy:
    """Return the cached governance-fact access policy."""
    payload = load_toml_policy_strict(
        env_key=GOVERNANCE_FACT_ACCESS_POLICY_ENV,
        default_rel=GOVERNANCE_FACT_ACCESS_POLICY_DEFAULT_PATH,
    )
    if not isinstance(payload, dict):
        raise TypeError('Governance fact access policy must load as a dict payload.')
    return _apply_payload(payload)


# ============================================================================
# Private Helpers
# ============================================================================


def _optional_string_tuple(raw: object, *, label: str) -> Tuple[str, ...]:
    return () if raw is None else require_string_tuple(raw, label=label)


def _optional_rel_path_tuple(raw: object, *, label: str) -> Tuple[Path, ...]:
    return () if raw is None else require_rel_path_tuple(raw, label=label)


def _apply_payload(payload: dict) -> GovernanceFactAccessPolicy:
    scan = cast(Dict[str, object], payload['scan'])
    allow = cast(Dict[str, object], payload['allow'])
    rules = cast(Dict[str, object], payload['rules'])
    guidance = cast(Dict[str, object], payload['guidance'])
    return GovernanceFactAccessPolicy(
        scan_roots=require_rel_path_tuple(scan['roots'], label='scan.roots'),
        scan_suffixes=require_string_tuple(scan['suffixes'], label='scan.suffixes'),
        allowed_paths=require_rel_path_tuple(allow['paths'], label='allow.paths'),
        reader_allowed_paths=_optional_rel_path_tuple(
            allow.get('reader_paths'),
            label='allow.reader_paths',
        ),
        writer_allowed_paths=_optional_rel_path_tuple(
            allow.get('writer_paths'),
            label='allow.writer_paths',
        ),
        materializer_allowed_paths=_optional_rel_path_tuple(
            allow.get('materializer_paths'),
            label='allow.materializer_paths',
        ),
        weak_field_allowed_paths=_optional_rel_path_tuple(
            allow.get('weak_field_paths'),
            label='allow.weak_field_paths',
        ),
        manifest_env_names=require_string_tuple(
            rules['manifest_env_names'],
            label='rules.manifest_env_names',
        ),
        manifest_env_identifiers=require_string_tuple(
            rules['manifest_env_identifiers'],
            label='rules.manifest_env_identifiers',
        ),
        transport_writer_tokens=_optional_string_tuple(
            rules.get('transport_writer_tokens'),
            label='rules.transport_writer_tokens',
        ),
        raw_materializer_tokens=_optional_string_tuple(
            rules.get('raw_materializer_tokens'),
            label='rules.raw_materializer_tokens',
        ),
        raw_reader_tokens=_optional_string_tuple(
            rules.get('raw_reader_tokens'),
            label='rules.raw_reader_tokens',
        ),
        retired_alias_tokens=require_string_tuple(
            rules['retired_alias_tokens'],
            label='rules.retired_alias_tokens',
        ),
        weak_field_tokens=_optional_string_tuple(
            rules.get('weak_field_tokens'),
            label='rules.weak_field_tokens',
        ),
        fail_on_stale_allowlist=require_bool(
            rules['fail_on_stale_allowlist'],
            label='rules.fail_on_stale_allowlist',
        ),
        guidance_hint=require_guidance_hint(guidance['segments'], label='guidance.segments'),
    )
