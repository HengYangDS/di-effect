"""Execution boundary policy helpers.

Responsibility: load execution boundary rules from repository policy config.
Usage: import constants to enforce Docker-first boundaries in governed command surfaces.
Boundary: parse policy file with strict validation only.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import TYPE_CHECKING

from di_effect_tooling.repo.runtime.policy.bind.scalars import bind_path_object_fields
from di_effect_tooling.repo.runtime.policy.bind.scalars import bind_string_fields
from di_effect_tooling.repo.runtime.policy.bind.sequences import bind_string_tuple_fields
from di_effect_tooling.repo.runtime.policy.loading import bind_lazy_toml_policy_attributes
from di_effect_tooling.repo.runtime.policy.require_sequence import require_string_tuple

# ============================================================================
# Type Checking
# ============================================================================

if TYPE_CHECKING:
    JUSTFILE_PATH: Path
    PRE_COMMIT_HOOK_PATH: Path
    PRE_PUSH_HOOK_PATH: Path
    CI_PIPELINE_PATH: Path
    GIT_POLICY_PATH: Path
    UNATTENDED_GIT_POLICY_PATH: Path
    INTERACTIVE_PROFILE_PATH: Path
    UNATTENDED_PROFILE_PATH: Path
    DOCKER_REQUIRED_RECIPES: tuple[str, ...]
    DOCKER_GATE_DEFAULT_SERVICE: str
    DOCKER_GATE_SERVICES: tuple[str, ...]
    RECIPE_DOCKER_SERVICE_MAP: dict[str, str]
    PRE_COMMIT_HOST_SAFE_STEPS: tuple[str, ...]
    PRE_PUSH_HOST_SAFE_STEPS: tuple[str, ...]
    PRE_COMMIT_REQUIRED_MARKERS: tuple[str, ...]
    PRE_PUSH_REQUIRED_MARKERS: tuple[str, ...]
    CI_PIPELINE_REQUIRED_MARKERS: tuple[str, ...]
    UNATTENDED_POLICY_EXPECTED: dict[str, object]
    COLLABORATION_PROFILE_SHARED_EXPECTED: dict[str, object]
    COLLABORATION_PROFILE_UNATTENDED_ALIGNMENT_KEYS: tuple[str, ...]
    INTERACTIVE_PROFILE_REQUIRED_PRE_COMMIT_COMMAND: str
    UNATTENDED_PROFILE_REQUIRED_PRE_COMMIT_COMMAND: str
    MODULE_EXECUTION_PACKAGE_SRC_GLOBS: tuple[str, ...]
    MODULE_EXECUTION_TEXT_SURFACE_GLOBS: tuple[str, ...]
    MODULE_EXECUTION_RUN_CONFIGURATION_GLOBS: tuple[str, ...]

# ============================================================================
# Types and Constants
# ============================================================================

EXECUTION_BOUNDARY_POLICY_ENV = 'DI_EFFECT_EXECUTION_BOUNDARY_POLICY_PATH'
EXECUTION_BOUNDARY_POLICY_DEFAULT_PATH = Path('.config/tooling/repo/execution_boundary.toml')
EXECUTION_BOUNDARY_POLICY_PATH = EXECUTION_BOUNDARY_POLICY_DEFAULT_PATH.as_posix()
_LAZY_POLICY_ATTRIBUTE_NAMES = (
    'JUSTFILE_PATH',
    'PRE_COMMIT_HOOK_PATH',
    'PRE_PUSH_HOOK_PATH',
    'CI_PIPELINE_PATH',
    'GIT_POLICY_PATH',
    'UNATTENDED_GIT_POLICY_PATH',
    'INTERACTIVE_PROFILE_PATH',
    'UNATTENDED_PROFILE_PATH',
    'DOCKER_REQUIRED_RECIPES',
    'DOCKER_GATE_DEFAULT_SERVICE',
    'DOCKER_GATE_SERVICES',
    'RECIPE_DOCKER_SERVICE_MAP',
    'PRE_COMMIT_HOST_SAFE_STEPS',
    'PRE_PUSH_HOST_SAFE_STEPS',
    'PRE_COMMIT_REQUIRED_MARKERS',
    'PRE_PUSH_REQUIRED_MARKERS',
    'CI_PIPELINE_REQUIRED_MARKERS',
    'UNATTENDED_POLICY_EXPECTED',
    'COLLABORATION_PROFILE_SHARED_EXPECTED',
    'COLLABORATION_PROFILE_UNATTENDED_ALIGNMENT_KEYS',
    'INTERACTIVE_PROFILE_REQUIRED_PRE_COMMIT_COMMAND',
    'UNATTENDED_PROFILE_REQUIRED_PRE_COMMIT_COMMAND',
    'MODULE_EXECUTION_PACKAGE_SRC_GLOBS',
    'MODULE_EXECUTION_TEXT_SURFACE_GLOBS',
    'MODULE_EXECUTION_RUN_CONFIGURATION_GLOBS',
)
_PATH_FIELD_BINDINGS = (
    ('JUSTFILE_PATH', 'justfile'),
    ('PRE_COMMIT_HOOK_PATH', 'pre_commit_hook'),
    ('PRE_PUSH_HOOK_PATH', 'pre_push_hook'),
    ('CI_PIPELINE_PATH', 'ci_pipeline'),
    ('GIT_POLICY_PATH', 'git_policy'),
    ('UNATTENDED_GIT_POLICY_PATH', 'unattended_git_policy'),
    ('INTERACTIVE_PROFILE_PATH', 'interactive_profile'),
    ('UNATTENDED_PROFILE_PATH', 'unattended_profile'),
)
_RECIPE_TUPLE_FIELD_BINDINGS = (
    ('DOCKER_REQUIRED_RECIPES', 'docker_required'),
    ('DOCKER_GATE_SERVICES', 'gate_services'),
)
_RECIPE_STRING_FIELD_BINDINGS = (('DOCKER_GATE_DEFAULT_SERVICE', 'gate_default_service'),)
_MARKER_FIELD_BINDINGS = (
    ('PRE_COMMIT_REQUIRED_MARKERS', 'pre_commit'),
    ('PRE_PUSH_REQUIRED_MARKERS', 'pre_push'),
    ('CI_PIPELINE_REQUIRED_MARKERS', 'ci_pipeline'),
)
_HOOK_FIELD_BINDINGS = (
    ('PRE_COMMIT_HOST_SAFE_STEPS', 'pre_commit'),
    ('PRE_PUSH_HOST_SAFE_STEPS', 'pre_push'),
)
_COLLABORATION_PROFILE_COMMAND_BINDINGS = (
    ('INTERACTIVE_PROFILE_REQUIRED_PRE_COMMIT_COMMAND', 'interactive_pre_commit_command'),
    ('UNATTENDED_PROFILE_REQUIRED_PRE_COMMIT_COMMAND', 'unattended_pre_commit_command'),
)
_COLLABORATION_PROFILE_ALIGNMENT_BINDINGS = (
    ('COLLABORATION_PROFILE_UNATTENDED_ALIGNMENT_KEYS', 'unattended_alignment_keys'),
)
_MODULE_EXECUTION_GLOB_BINDINGS = (
    ('MODULE_EXECUTION_PACKAGE_SRC_GLOBS', 'package_src_globs'),
    ('MODULE_EXECUTION_TEXT_SURFACE_GLOBS', 'text_surface_globs'),
    ('MODULE_EXECUTION_RUN_CONFIGURATION_GLOBS', 'run_configuration_globs'),
)

# ============================================================================
# Private Helpers
# ============================================================================


def _parse_expected(raw: object) -> dict[str, object]:
    if not isinstance(raw, dict):
        raise TypeError(f'Expected dict, got {type(raw).__name__}')
    parsed: dict[str, object] = {}
    for key, value in raw.items():
        if not isinstance(key, str):
            raise TypeError('unattended_policy.expected keys must be strings')
        token = key.strip()
        if not token:
            raise ValueError('unattended_policy.expected keys must be non-empty')
        if isinstance(value, (str, bool)):
            parsed[token] = value.strip() if isinstance(value, str) else value
        else:
            raise TypeError(
                f'unattended_policy.expected values must be str|bool, got {type(value).__name__}'
            )
    return parsed


def _parse_recipe_service_map(raw: object) -> dict[str, str]:
    if not isinstance(raw, dict):
        raise TypeError(f'Expected dict, got {type(raw).__name__}')
    parsed: dict[str, str] = {}
    for key, value in raw.items():
        if not isinstance(key, str) or not isinstance(value, str):
            raise TypeError('recipes.service_map must contain string keys and values')
        recipe = key.strip()
        service = value.strip()
        if not recipe or not service:
            raise ValueError('recipes.service_map entries must be non-empty')
        parsed[recipe] = service
    return parsed


def _optional_string_tuple(
    raw: object,
    *,
    field: str,
    normalize_paths: bool = False,
) -> tuple[str, ...]:
    if raw is None:
        return ()
    return require_string_tuple(raw, field=field, normalize_paths=normalize_paths)


def _mapping(raw: object, *, label: str) -> dict[str, object]:
    if not isinstance(raw, dict):
        raise TypeError(f'Expected {label} dict, got {type(raw).__name__}')
    parsed: dict[str, object] = {}
    for key, value in raw.items():
        if not isinstance(key, str):
            raise TypeError(f'{label} keys must be strings')
        parsed[key] = value
    return parsed


def _bind_required_nested_string_tuple_fields(
    namespace: dict[str, object],
    table: dict[str, object],
    *,
    section: str,
    bindings: tuple[tuple[str, str], ...],
) -> None:
    for target_name, key in bindings:
        nested = _mapping(table[key], label=f'{section}.{key}')
        namespace[target_name] = require_string_tuple(
            nested['required'],
            field=f'{section}.{key}.required',
        )


def _bind_optional_nested_host_safe_step_fields(
    namespace: dict[str, object],
    table: dict[str, object],
    *,
    section: str,
    bindings: tuple[tuple[str, str], ...],
) -> None:
    for target_name, key in bindings:
        nested = _mapping(table.get(key, {}), label=f'{section}.{key}')
        namespace[target_name] = _optional_string_tuple(
            nested.get('host_safe_steps'),
            field=f'{section}.{key}.host_safe_steps',
        )


def _bind_optional_path_tuple_fields(
    namespace: dict[str, object],
    table: dict[str, object],
    *,
    section: str,
    bindings: tuple[tuple[str, str], ...],
) -> None:
    for target_name, key in bindings:
        namespace[target_name] = _optional_string_tuple(
            table.get(key),
            field=f'{section}.{key}',
            normalize_paths=True,
        )


def _apply_payload(
    namespace_or_payload: dict[str, object],
    payload: dict[str, object] | None = None,
) -> None:
    namespace = globals() if payload is None else namespace_or_payload
    payload = namespace_or_payload if payload is None else payload
    paths = _mapping(payload['paths'], label='paths')
    bind_path_object_fields(
        namespace,
        paths,
        section='paths',
        bindings=_PATH_FIELD_BINDINGS,
    )

    recipes = _mapping(payload['recipes'], label='recipes')
    bind_string_tuple_fields(
        namespace,
        recipes,
        section='recipes',
        bindings=_RECIPE_TUPLE_FIELD_BINDINGS,
    )
    bind_string_fields(
        namespace,
        recipes,
        section='recipes',
        bindings=_RECIPE_STRING_FIELD_BINDINGS,
    )
    namespace['RECIPE_DOCKER_SERVICE_MAP'] = _parse_recipe_service_map(recipes['service_map'])

    markers = _mapping(payload['markers'], label='markers')
    _bind_required_nested_string_tuple_fields(
        namespace,
        markers,
        section='markers',
        bindings=_MARKER_FIELD_BINDINGS,
    )

    _bind_optional_nested_host_safe_step_fields(
        namespace,
        _mapping(payload.get('hooks', {}), label='hooks'),
        section='hooks',
        bindings=_HOOK_FIELD_BINDINGS,
    )

    unattended_policy = _mapping(payload['unattended_policy'], label='unattended_policy')
    namespace['UNATTENDED_POLICY_EXPECTED'] = _parse_expected(unattended_policy['expected'])

    collaboration_profiles = _mapping(
        payload['collaboration_profiles'],
        label='collaboration_profiles',
    )
    bind_string_fields(
        namespace,
        collaboration_profiles,
        section='collaboration_profiles',
        bindings=_COLLABORATION_PROFILE_COMMAND_BINDINGS,
    )
    bind_string_tuple_fields(
        namespace,
        collaboration_profiles,
        section='collaboration_profiles',
        bindings=_COLLABORATION_PROFILE_ALIGNMENT_BINDINGS,
    )
    namespace['COLLABORATION_PROFILE_SHARED_EXPECTED'] = _parse_expected(
        collaboration_profiles['shared_expected']
    )

    _bind_optional_path_tuple_fields(
        namespace,
        _mapping(payload.get('module_execution', {}), label='module_execution'),
        section='module_execution',
        bindings=_MODULE_EXECUTION_GLOB_BINDINGS,
    )


# ============================================================================
# Module State
# ============================================================================

_BOUND_POLICY_VALUES = bind_lazy_toml_policy_attributes(
    globals(),
    names=_LAZY_POLICY_ATTRIBUTE_NAMES,
    env_key=EXECUTION_BOUNDARY_POLICY_ENV,
    default_rel=EXECUTION_BOUNDARY_POLICY_DEFAULT_PATH,
    apply_payload=_apply_payload,
)
