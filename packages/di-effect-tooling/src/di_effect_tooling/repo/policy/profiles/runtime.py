"""Policy-run profile runtime helpers.

Responsibility: apply named policy-run profile defaults and materialize profile-owned steps.
Usage: import from the policy CLI orchestration before building the policy step program.
Boundary: profile TOML interpretation only; action-profile loading and step execution stay elsewhere.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping

from di_effect_tooling.repo.policy.catalog.model.context import PolicyStep
from di_effect_tooling.repo.policy.catalog.registry.steps import build_policy_step
from di_effect_tooling.repo.runtime.arguments.namespace import RuntimeNamespace
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_required_command_plane_tool_command,
)
from di_effect_tooling.repo.runtime.policy.require_scalar import require_string
from di_effect_tooling.repo.runtime.policy.require_sequence import require_string_tuple
from di_effect_tooling.repo.runtime.profile_defaults.sources import optional_profile_bool
from di_effect_tooling.repo.runtime.profile_defaults.sources import optional_profile_int
from di_effect_tooling.repo.runtime.profile_defaults.sources import optional_profile_text
from di_effect_tooling.repo.runtime.profile_defaults.sources import required_profile_bool
from di_effect_tooling.runtime.shape import mapping_or_empty

# ============================================================================
# Types and Constants
# ============================================================================

_PROFILE_DEFAULT_TEXT_FIELDS = (
    'evidence_dir',
    'evidence_tag',
    'policy_mode',
    'base',
    'head',
    'governance_facts_manifest',
    'mermaid_config',
)
_PROFILE_DEFAULT_BOOL_FIELDS = (
    'fast',
    'changed_only',
    'working_tree_scope',
)
_PROFILE_DEFAULT_TRISTATE_FIELDS = (
    'docs_changed_only',
    'mypy_changed_only',
    'ty_changed_only',
    'cli_changed_only',
    'mermaid_cache',
)
_PROFILE_DEFAULT_INT_FIELDS = ('mermaid_jobs',)

# ============================================================================
# Public API
# ============================================================================


def normalize_policy_profile_name(value: object) -> str | None:
    """Return one normalized policy profile name, or ``None`` when absent."""
    token = str(value or '').strip().lower().replace('_', '-')
    return token or None


def apply_policy_profile_defaults(
    args: RuntimeNamespace,
    profiles: Mapping[str, object],
) -> None:
    """Apply one named policy profile's defaults to unset policy CLI args."""
    profile_name = normalize_policy_profile_name(getattr(args, 'profile', None))
    if profile_name is None:
        return
    profile = _profile_mapping(profiles, profile_name)
    _apply_text_defaults(args, profile)
    _apply_bool_defaults(args, profile)
    _apply_tristate_defaults(args, profile)
    _apply_int_defaults(args, profile)


def build_policy_profile_steps(
    profile_name: object,
    profiles: Mapping[str, object],
) -> list[PolicyStep]:
    """Build policy steps declared by one named policy profile."""
    normalized_name = normalize_policy_profile_name(profile_name)
    if normalized_name is None:
        return []
    profile = _profile_mapping(profiles, normalized_name)
    return [
        _build_profile_step(step, profile_name=normalized_name) for step in _profile_steps(profile)
    ]


def policy_profile_env(
    profile_name: object,
    profiles: Mapping[str, object],
    env_sets: Mapping[str, object] | None = None,
) -> dict[str, str]:
    """Return process env overrides declared by one named policy profile."""
    normalized_name = normalize_policy_profile_name(profile_name)
    if normalized_name is None:
        return {}
    profile = _profile_mapping(profiles, normalized_name)
    resolved: dict[str, str] = {}
    for env_set_name in require_string_tuple(
        profile.get('env_sets', []),
        field=f'profiles.{normalized_name}.env_sets',
        dedupe=True,
    ):
        resolved.update(_env_set_mapping(env_sets, env_set_name))
    resolved.update(
        _optional_string_mapping(
            profile.get('env'),
            field=f'profiles.{normalized_name}.env',
        )
        or {}
    )
    return resolved


def apply_policy_profile_step_overrides(
    profile_name: object,
    profiles: Mapping[str, object],
    steps: list[PolicyStep],
) -> list[PolicyStep]:
    """Apply profile-owned runtime step rewrites to materialized policy steps."""
    normalized_name = normalize_policy_profile_name(profile_name)
    if normalized_name is None:
        return steps
    profile = _profile_mapping(profiles, normalized_name)
    if not _profile_force_no_cache(profile):
        return steps
    return [_force_step_no_cache(step) for step in steps]


def policy_profile_description(profile_name: object, profiles: Mapping[str, object]) -> str:
    """Return one named policy profile description for user-facing output."""
    normalized_name = normalize_policy_profile_name(profile_name)
    if normalized_name is None:
        return ''
    profile = _profile_mapping(profiles, normalized_name)
    return str(profile.get('description') or '').strip()


# ============================================================================
# Private Helpers
# ============================================================================


def _profile_mapping(profiles: Mapping[str, object], profile_name: str) -> dict[str, object]:
    normalized = normalize_policy_profile_name(profile_name)
    for key, value in profiles.items():
        if normalize_policy_profile_name(key) != normalized:
            continue
        if not isinstance(value, Mapping):
            raise TypeError(f'policy profile {profile_name!r} must be a table')
        return {str(item_key): item_value for item_key, item_value in value.items()}
    known = ', '.join(sorted(str(key) for key in profiles)) or '<none>'
    raise ValueError(f'Unknown policy profile {profile_name!r}. Available profiles: {known}')


def _env_set_mapping(env_sets: Mapping[str, object] | None, env_set_name: str) -> dict[str, str]:
    if env_sets is None:
        raise ValueError(f'Unknown policy env set {env_set_name!r}. Available env sets: <none>')
    normalized = normalize_policy_profile_name(env_set_name)
    for key, value in env_sets.items():
        if normalize_policy_profile_name(key) != normalized:
            continue
        return (
            _optional_string_mapping(
                value,
                field=f'env_sets.{env_set_name}',
            )
            or {}
        )
    known = ', '.join(sorted(str(key) for key in env_sets)) or '<none>'
    raise ValueError(f'Unknown policy env set {env_set_name!r}. Available env sets: {known}')


def _apply_text_defaults(args: RuntimeNamespace, profile: Mapping[str, object]) -> None:
    for field in _PROFILE_DEFAULT_TEXT_FIELDS:
        if field not in profile or str(getattr(args, field, '') or '').strip():
            continue
        value = optional_profile_text(profile[field])
        if value is not None:
            setattr(args, field, value)


def _apply_bool_defaults(args: RuntimeNamespace, profile: Mapping[str, object]) -> None:
    for field in _PROFILE_DEFAULT_BOOL_FIELDS:
        if field not in profile or bool(getattr(args, field, False)):
            continue
        setattr(args, field, required_profile_bool(profile[field], field=f'profile.{field}'))


def _apply_tristate_defaults(args: RuntimeNamespace, profile: Mapping[str, object]) -> None:
    for field in _PROFILE_DEFAULT_TRISTATE_FIELDS:
        if field not in profile or getattr(args, field, None) is not None:
            continue
        setattr(args, field, optional_profile_bool(profile[field], field=f'profile.{field}'))


def _apply_int_defaults(args: RuntimeNamespace, profile: Mapping[str, object]) -> None:
    for field in _PROFILE_DEFAULT_INT_FIELDS:
        if field not in profile or getattr(args, field, None) is not None:
            continue
        setattr(args, field, optional_profile_int(profile[field], field=f'profile.{field}'))


def _profile_steps(profile: Mapping[str, object]) -> tuple[Mapping[str, object], ...]:
    raw_steps = profile.get('steps') or []
    if not isinstance(raw_steps, list):
        raise TypeError('policy profile steps must be a list of tables')
    steps: list[dict[str, object]] = []
    for raw_step in raw_steps:
        if not isinstance(raw_step, Mapping):
            raise TypeError('policy profile step entries must be tables')
        steps.append(mapping_or_empty(raw_step))
    return tuple(steps)


def _build_profile_step(step: Mapping[str, object], *, profile_name: str) -> PolicyStep:
    label = require_string(step.get('label'), field=f'profiles.{profile_name}.steps.label')
    tool_id = require_string(step.get('tool_id'), field=f'profiles.{profile_name}.steps.tool_id')
    args = require_string_tuple(
        step.get('args', []),
        field=f'profiles.{profile_name}.steps.args',
    )
    requires = require_string_tuple(
        step.get('requires', []),
        field=f'profiles.{profile_name}.steps.requires',
        dedupe=True,
    )
    step_id = optional_profile_text(step.get('step_id'))
    env = _optional_string_mapping(step.get('env'), field=f'profiles.{profile_name}.steps.env')
    skip_when_no_changed_files = optional_profile_bool(
        step.get('skip_when_no_changed_files'),
        field=f'profiles.{profile_name}.steps.skip_when_no_changed_files',
    )
    return build_policy_step(
        label,
        build_required_command_plane_tool_command(tool_id, *args),
        requires=requires,
        env=env,
        step_id=step_id,
        skip_when_no_changed_files=bool(skip_when_no_changed_files),
    )


def _profile_force_no_cache(profile: Mapping[str, object]) -> bool:
    if 'force_no_cache' not in profile:
        return False
    return required_profile_bool(profile['force_no_cache'], field='profile.force_no_cache')


def _force_step_no_cache(step: PolicyStep) -> PolicyStep:
    command = step.get('command')
    if not isinstance(command, list) or '--cache' not in command:
        return step
    updated = dict(step)
    updated['command'] = ['--no-cache' if str(part) == '--cache' else part for part in command]
    return updated


def _optional_string_mapping(
    value: object,
    *,
    field: str,
) -> dict[str, str] | None:
    if value is None:
        return None
    if not isinstance(value, Mapping):
        raise TypeError(f'{field} must be a string table')
    resolved: dict[str, str] = {}
    for key, item in value.items():
        if not isinstance(key, str) or not isinstance(item, str):
            raise TypeError(f'{field} must contain string keys and values')
        if key.strip():
            resolved[key.strip()] = item
    return resolved or None
