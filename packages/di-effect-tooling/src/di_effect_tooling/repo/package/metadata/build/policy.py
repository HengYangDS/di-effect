"""Package build targets policy helpers.

Responsibility: Load expected Hatch wheel include/source rules from policy TOML.
Usage: Load package build-target policy via explicit helpers and import-time resolved policy constants.
Boundary: Parse policy file with strict validation.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import Optional
from typing import Tuple
from typing import cast

from di_effect_compat.runtime.attrs import frozen
from di_effect_tooling.repo.runtime.paths.root import repo_root
from di_effect_tooling.repo.runtime.policy.bind.scalars import bind_string_fields
from di_effect_tooling.repo.runtime.policy.bind.sequences import bind_string_tuple_fields
from di_effect_tooling.repo.runtime.policy.loading import load_parsed_toml_policy

# ============================================================================
# Types and Constants
# ============================================================================

PACKAGE_BUILD_TARGETS_POLICY_ENV = 'DI_EFFECT_PACKAGE_BUILD_TARGETS_POLICY_PATH'
PACKAGE_BUILD_TARGETS_POLICY_DEFAULT_PATH = Path('.config/tooling/repo/package_build_targets.toml')
PACKAGE_BUILD_TARGETS_POLICY_PATH = PACKAGE_BUILD_TARGETS_POLICY_DEFAULT_PATH.as_posix()
_WHEEL_STRING_BINDINGS = (('expected_include_prefix', 'include_prefix'),)
_WHEEL_STRING_TUPLE_BINDINGS = (('expected_sources', 'expected_sources'),)
PACKAGE_BUILD_TARGETS_EXPECTED_FORCE_INCLUDE: Tuple[Tuple[str, str], ...] = ()
PACKAGE_BUILD_TARGETS_EXPECTED_SOURCES: Tuple[str, ...] = ()
PACKAGE_BUILD_TARGETS_EXPECTED_INCLUDE_PREFIX = ''

# ============================================================================
# Public API
# ============================================================================


@frozen
class PackageBuildTargetsPolicy:
    """Loaded package build-targets policy."""

    expected_force_include: Tuple[Tuple[str, str], ...]
    expected_sources: Tuple[str, ...]
    expected_include_prefix: str


def load_package_build_targets_policy(root: Optional[Path] = None) -> PackageBuildTargetsPolicy:
    """Return the parsed package build-targets policy."""
    return load_parsed_toml_policy(
        root=root,
        env_key=PACKAGE_BUILD_TARGETS_POLICY_ENV,
        default_rel=PACKAGE_BUILD_TARGETS_POLICY_DEFAULT_PATH,
        parse_policy=_parse_package_build_targets_policy,
        error_label='package build-targets policy',
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _as_string_mapping_items(raw: object) -> Tuple[Tuple[str, str], ...]:
    if not isinstance(raw, dict):
        raise TypeError(f'Expected dict, got {type(raw).__name__}')
    items = []
    for key, value in raw.items():
        if not isinstance(key, str):
            raise TypeError(f'Expected dict[str, str], got key {type(key).__name__}')
        if not isinstance(value, str):
            raise TypeError(f'Expected dict[str, str], got value {type(value).__name__}')
        source = key.strip()
        target = value.strip()
        if source and target:
            items.append((source, target))
    return tuple(items)


def _parse_package_build_targets_policy(payload: dict) -> PackageBuildTargetsPolicy:
    values: Dict[str, object] = {}
    wheel = payload['wheel']
    legal_force_include = payload['legal_force_include']
    values['expected_force_include'] = _as_string_mapping_items(legal_force_include)
    bind_string_tuple_fields(
        values,
        wheel,
        section='wheel',
        bindings=_WHEEL_STRING_TUPLE_BINDINGS,
    )
    bind_string_fields(
        values,
        wheel,
        section='wheel',
        bindings=_WHEEL_STRING_BINDINGS,
    )
    return PackageBuildTargetsPolicy(
        expected_force_include=values['expected_force_include'],
        expected_sources=cast(Tuple[str, ...], values['expected_sources']),
        expected_include_prefix=cast(str, values['expected_include_prefix']),
    )


def _load_import_time_policy() -> PackageBuildTargetsPolicy:
    try:
        return load_package_build_targets_policy()
    except (OSError, TypeError, ValueError, RuntimeError):
        return load_package_build_targets_policy(repo_root())


def _resolve_import_time_constants() -> Tuple[Tuple[Tuple[str, str], ...], Tuple[str, ...], str]:
    policy = _load_import_time_policy()
    return (
        policy.expected_force_include,
        policy.expected_sources,
        policy.expected_include_prefix,
    )


# ============================================================================
# Module State
# ============================================================================

(
    PACKAGE_BUILD_TARGETS_EXPECTED_FORCE_INCLUDE,
    PACKAGE_BUILD_TARGETS_EXPECTED_SOURCES,
    PACKAGE_BUILD_TARGETS_EXPECTED_INCLUDE_PREFIX,
) = _resolve_import_time_constants()
