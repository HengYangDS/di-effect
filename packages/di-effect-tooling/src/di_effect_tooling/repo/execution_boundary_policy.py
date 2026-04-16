"""Execution boundary policy helpers.

Responsibility: Load execution boundary rules from repository policy config.
Usage: Import constants to enforce Docker-first boundaries in scripts.
Boundary: Parse policy file with strict validation.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import Tuple
from typing import cast

from di_effect_tooling.repo.policy_loader import load_toml_policy_strict
from di_effect_tooling.repo.policy_loader import normalize_rel_path

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'EXECUTION_BOUNDARY_POLICY_DEFAULT_PATH',
    'EXECUTION_BOUNDARY_POLICY_ENV',
    'EXECUTION_BOUNDARY_POLICY_PATH',
]

# ============================================================================
# Types and Constants
# ============================================================================

EXECUTION_BOUNDARY_POLICY_ENV = 'DI_EFFECT_EXECUTION_BOUNDARY_POLICY_PATH'
EXECUTION_BOUNDARY_POLICY_DEFAULT_PATH = Path('.config/tooling/repo/execution_boundary.toml')
EXECUTION_BOUNDARY_POLICY_PATH = EXECUTION_BOUNDARY_POLICY_DEFAULT_PATH.as_posix()

JUSTFILE_PATH = None  # type: object
PRE_COMMIT_HOOK_PATH = None  # type: object
PRE_PUSH_HOOK_PATH = None  # type: object
CI_PIPELINE_PATH = None  # type: object
GIT_POLICY_PATH = None  # type: object
UNATTENDED_GIT_POLICY_PATH = None  # type: object
INTERACTIVE_PROFILE_PATH = None  # type: object
UNATTENDED_PROFILE_PATH = None  # type: object
DOCKER_REQUIRED_RECIPES = None  # type: object
DOCKER_GATE_DEFAULT_SERVICE = None  # type: object
DOCKER_GATE_SERVICES = None  # type: object
RECIPE_DOCKER_SERVICE_MAP = None  # type: object
PRE_COMMIT_HOST_SAFE_STEPS = None  # type: object
PRE_PUSH_HOST_SAFE_STEPS = None  # type: object
PRE_COMMIT_REQUIRED_MARKERS = None  # type: object
PRE_PUSH_REQUIRED_MARKERS = None  # type: object
CI_PIPELINE_REQUIRED_MARKERS = None  # type: object
UNATTENDED_POLICY_EXPECTED = None  # type: object
COLLABORATION_PROFILE_SHARED_EXPECTED = None  # type: object
COLLABORATION_PROFILE_UNATTENDED_ALIGNMENT_KEYS = None  # type: object
INTERACTIVE_PROFILE_REQUIRED_PRE_COMMIT_COMMAND = None  # type: object
UNATTENDED_PROFILE_REQUIRED_PRE_COMMIT_COMMAND = None  # type: object

# ============================================================================
# Private Helpers
# ============================================================================


def _as_string_tuple(
    raw: object,
    *,
    normalize_paths: bool = False,
) -> Tuple[str, ...]:
    """Convert a raw list into a normalized tuple of strings.

    Args:
        raw (object): Candidate list payload.
        normalize_paths (bool): When True, normalize values as relative paths.

    Returns:
        Tuple[str, ...]: Parsed tuple of normalized strings.

    Raises:
        TypeError: If the payload is not a list of strings.
    """
    if not isinstance(raw, list):
        raise TypeError(f'Expected list, got {type(raw).__name__}')
    values = []
    for item in raw:
        if not isinstance(item, str):
            raise TypeError(f'Expected list[str], got {type(item).__name__}')
        token = normalize_rel_path(item) if normalize_paths else item.strip()
        if token:
            values.append(token)
    return tuple(values)


def _parse_expected(raw: object) -> Dict[str, object]:
    """Parse unattended expected values map.

    Args:
        raw (object): Raw expected values payload.

    Returns:
        Dict[str, object]: Normalized expected values mapping.

    Raises:
        TypeError: If the payload is not a dict with string keys and str|bool values.
        ValueError: If any expected key is empty.
    """
    if not isinstance(raw, dict):
        raise TypeError(f'Expected dict, got {type(raw).__name__}')
    parsed: Dict[str, object] = {}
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


def _parse_recipe_service_map(raw: object) -> Dict[str, str]:
    """Parse recipe-to-gate-service map payload.

    Args:
        raw (object): Raw mapping payload.

    Returns:
        Dict[str, str]: Normalized recipe-to-service mapping.

    Raises:
        TypeError: If the payload is not a dict with string keys and values.
        ValueError: If any recipe or service entry is empty.
    """
    if not isinstance(raw, dict):
        raise TypeError(f'Expected dict, got {type(raw).__name__}')
    parsed: Dict[str, str] = {}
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
    normalize_paths: bool = False,
) -> Tuple[str, ...]:
    """Return an optional list payload as a normalized tuple.

    Args:
        raw (object): Candidate list payload.
        normalize_paths (bool): Whether to normalize values as slash-separated paths.

    Returns:
        Tuple[str, ...]: Normalized string tuple or an empty tuple for null input.
    """
    if raw is None:
        return ()
    return _as_string_tuple(raw, normalize_paths=normalize_paths)


def _mapping(raw: object, *, label: str) -> Dict[str, object]:
    """Return a validated mapping payload.

    Args:
        raw (object): Candidate mapping payload.
        label (str): Human-readable payload label for error messages.

    Returns:
        Dict[str, object]: Validated mapping payload.

    Raises:
        TypeError: If the payload is not a dictionary.
    """
    if not isinstance(raw, dict):
        raise TypeError(f'Expected {label} dict, got {type(raw).__name__}')
    return cast(Dict[str, object], raw)


def _apply_path_payload(paths: Dict[str, object]) -> None:
    """Apply path settings to module globals.

    Args:
        paths (Dict[str, object]): Parsed path mapping from policy payload.

    Raises:
        TypeError: If any configured path value is not a string.
    """
    global JUSTFILE_PATH  # noqa: PLW0603
    global PRE_COMMIT_HOOK_PATH  # noqa: PLW0603
    global PRE_PUSH_HOOK_PATH  # noqa: PLW0603
    global CI_PIPELINE_PATH  # noqa: PLW0603
    global GIT_POLICY_PATH  # noqa: PLW0603
    global UNATTENDED_GIT_POLICY_PATH  # noqa: PLW0603
    global INTERACTIVE_PROFILE_PATH  # noqa: PLW0603
    global UNATTENDED_PROFILE_PATH  # noqa: PLW0603
    raw_justfile = paths['justfile']
    raw_pre_commit = paths['pre_commit_hook']
    raw_pre_push = paths['pre_push_hook']
    raw_ci_pipeline = paths['ci_pipeline']
    raw_git_policy = paths['git_policy']
    raw_unattended = paths['unattended_git_policy']
    raw_interactive_profile = paths['interactive_profile']
    raw_unattended_profile = paths['unattended_profile']
    if not all(
        isinstance(item, str)
        for item in [
            raw_justfile,
            raw_pre_commit,
            raw_pre_push,
            raw_ci_pipeline,
            raw_git_policy,
            raw_unattended,
            raw_interactive_profile,
            raw_unattended_profile,
        ]
    ):
        raise TypeError('paths values must be strings')
    justfile = cast(str, raw_justfile)
    pre_commit = cast(str, raw_pre_commit)
    pre_push = cast(str, raw_pre_push)
    ci_pipeline = cast(str, raw_ci_pipeline)
    git_policy = cast(str, raw_git_policy)
    unattended = cast(str, raw_unattended)
    interactive_profile = cast(str, raw_interactive_profile)
    unattended_profile = cast(str, raw_unattended_profile)
    JUSTFILE_PATH = Path(normalize_rel_path(justfile))
    PRE_COMMIT_HOOK_PATH = Path(normalize_rel_path(pre_commit))
    PRE_PUSH_HOOK_PATH = Path(normalize_rel_path(pre_push))
    CI_PIPELINE_PATH = Path(normalize_rel_path(ci_pipeline))
    GIT_POLICY_PATH = Path(normalize_rel_path(git_policy))
    UNATTENDED_GIT_POLICY_PATH = Path(normalize_rel_path(unattended))
    INTERACTIVE_PROFILE_PATH = Path(normalize_rel_path(interactive_profile))
    UNATTENDED_PROFILE_PATH = Path(normalize_rel_path(unattended_profile))


def _apply_recipe_payload(recipes: Dict[str, object]) -> None:
    """Apply docker-gate recipe settings to module globals.

    Args:
        recipes (Dict[str, object]): Parsed recipe mapping from policy payload.

    Raises:
        TypeError: If the configured default service is not a string.
    """
    global DOCKER_REQUIRED_RECIPES  # noqa: PLW0603
    global DOCKER_GATE_DEFAULT_SERVICE  # noqa: PLW0603
    global DOCKER_GATE_SERVICES  # noqa: PLW0603
    global RECIPE_DOCKER_SERVICE_MAP  # noqa: PLW0603

    DOCKER_REQUIRED_RECIPES = _as_string_tuple(
        recipes['docker_required'],
    )
    raw_default_service = recipes['gate_default_service']
    if not isinstance(raw_default_service, str):
        raise TypeError(
            f'Expected recipes.gate_default_service str, got {type(raw_default_service).__name__}'
        )
    DOCKER_GATE_DEFAULT_SERVICE = raw_default_service.strip()
    DOCKER_GATE_SERVICES = _as_string_tuple(
        recipes['gate_services'],
    )
    RECIPE_DOCKER_SERVICE_MAP = _parse_recipe_service_map(recipes['service_map'])


def _apply_marker_payload(markers: Dict[str, object]) -> None:
    """Apply hook marker settings to module globals.

    Args:
        markers (Dict[str, object]): Parsed marker mapping from policy payload.
    """
    global PRE_COMMIT_REQUIRED_MARKERS  # noqa: PLW0603
    global PRE_PUSH_REQUIRED_MARKERS  # noqa: PLW0603
    global CI_PIPELINE_REQUIRED_MARKERS  # noqa: PLW0603

    pre_commit = cast(Dict[str, object], markers['pre_commit'])
    pre_push = cast(Dict[str, object], markers['pre_push'])
    ci_pipeline = cast(Dict[str, object], markers['ci_pipeline'])
    PRE_COMMIT_REQUIRED_MARKERS = _as_string_tuple(
        pre_commit['required'],
    )
    PRE_PUSH_REQUIRED_MARKERS = _as_string_tuple(
        pre_push['required'],
    )
    CI_PIPELINE_REQUIRED_MARKERS = _as_string_tuple(
        ci_pipeline['required'],
    )


def _apply_hook_payload(hooks: Dict[str, object]) -> None:
    """Apply hook execution-boundary policy to module globals.

    Args:
        hooks (Dict[str, object]): Parsed hook policy payload.
    """
    global PRE_COMMIT_HOST_SAFE_STEPS  # noqa: PLW0603
    global PRE_PUSH_HOST_SAFE_STEPS  # noqa: PLW0603

    pre_commit = _mapping(hooks.get('pre_commit', {}), label='hooks.pre_commit')
    pre_push = _mapping(hooks.get('pre_push', {}), label='hooks.pre_push')
    PRE_COMMIT_HOST_SAFE_STEPS = _optional_string_tuple(pre_commit.get('host_safe_steps'))
    PRE_PUSH_HOST_SAFE_STEPS = _optional_string_tuple(pre_push.get('host_safe_steps'))


def _apply_unattended_policy_payload(unattended_policy: Dict[str, object]) -> None:
    """Apply unattended git policy expectations to module globals.

    Args:
        unattended_policy (Dict[str, object]): Parsed unattended policy payload.
    """
    global UNATTENDED_POLICY_EXPECTED  # noqa: PLW0603

    UNATTENDED_POLICY_EXPECTED = _parse_expected(unattended_policy['expected'])


def _apply_collaboration_profile_payload(collaboration_profiles: Dict[str, object]) -> None:
    """Apply collaboration profile settings to module globals.

    Args:
        collaboration_profiles (Dict[str, object]): Parsed collaboration profile payload.

    Raises:
        TypeError: If the configured pre-commit commands are not strings.
    """
    global COLLABORATION_PROFILE_SHARED_EXPECTED  # noqa: PLW0603
    global COLLABORATION_PROFILE_UNATTENDED_ALIGNMENT_KEYS  # noqa: PLW0603
    global INTERACTIVE_PROFILE_REQUIRED_PRE_COMMIT_COMMAND  # noqa: PLW0603
    global UNATTENDED_PROFILE_REQUIRED_PRE_COMMIT_COMMAND  # noqa: PLW0603

    raw_interactive_command = collaboration_profiles['interactive_pre_commit_command']
    raw_unattended_command = collaboration_profiles['unattended_pre_commit_command']
    if not isinstance(raw_interactive_command, str) or not isinstance(raw_unattended_command, str):
        raise TypeError('collaboration_profiles pre-commit commands must be strings')
    INTERACTIVE_PROFILE_REQUIRED_PRE_COMMIT_COMMAND = raw_interactive_command.strip()
    UNATTENDED_PROFILE_REQUIRED_PRE_COMMIT_COMMAND = raw_unattended_command.strip()
    COLLABORATION_PROFILE_UNATTENDED_ALIGNMENT_KEYS = _as_string_tuple(
        collaboration_profiles['unattended_alignment_keys'],
    )
    COLLABORATION_PROFILE_SHARED_EXPECTED = _parse_expected(
        collaboration_profiles['shared_expected']
    )


def _apply_payload(payload: Dict[str, object]) -> None:
    """Apply loaded policy payload to module globals.

    Args:
        payload (Dict[str, object]): Parsed policy payload.
    """
    _apply_path_payload(cast(Dict[str, object], payload['paths']))
    _apply_recipe_payload(cast(Dict[str, object], payload['recipes']))
    _apply_marker_payload(cast(Dict[str, object], payload['markers']))
    _apply_hook_payload(_mapping(payload.get('hooks', {}), label='hooks'))
    _apply_unattended_policy_payload(cast(Dict[str, object], payload['unattended_policy']))
    _apply_collaboration_profile_payload(cast(Dict[str, object], payload['collaboration_profiles']))


# ============================================================================
# Module State
# ============================================================================

_POLICY_PAYLOAD = load_toml_policy_strict(
    env_key=EXECUTION_BOUNDARY_POLICY_ENV,
    default_rel=EXECUTION_BOUNDARY_POLICY_DEFAULT_PATH,
)
if True:
    _apply_payload(_POLICY_PAYLOAD)
