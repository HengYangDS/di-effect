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

from di_effect_tooling.repo.policy_loader import load_toml_policy_strict
from di_effect_tooling.repo.policy_loader import normalize_rel_path

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'CI_PIPELINE_PATH',
    'CI_PIPELINE_REQUIRED_MARKERS',
    'DOCKER_GATE_DEFAULT_SERVICE',
    'DOCKER_GATE_SERVICES',
    'DOCKER_REQUIRED_RECIPES',
    'EXECUTION_BOUNDARY_POLICY_DEFAULT_PATH',
    'EXECUTION_BOUNDARY_POLICY_ENV',
    'EXECUTION_BOUNDARY_POLICY_PATH',
    'JUSTFILE_PATH',
    'PRE_COMMIT_HOOK_PATH',
    'PRE_COMMIT_REQUIRED_MARKERS',
    'PRE_PUSH_HOOK_PATH',
    'PRE_PUSH_REQUIRED_MARKERS',
    'RECIPE_DOCKER_SERVICE_MAP',
    'UNATTENDED_GIT_POLICY_PATH',
    'UNATTENDED_POLICY_EXPECTED',
]

# ============================================================================
# Types and Constants
# ============================================================================

EXECUTION_BOUNDARY_POLICY_ENV = 'DI_EFFECT_EXECUTION_BOUNDARY_POLICY_PATH'
EXECUTION_BOUNDARY_POLICY_DEFAULT_PATH = Path('.config/tooling/repo/execution_boundary.toml')
EXECUTION_BOUNDARY_POLICY_PATH = EXECUTION_BOUNDARY_POLICY_DEFAULT_PATH.as_posix()

JUSTFILE_PATH: object
PRE_COMMIT_HOOK_PATH: object
PRE_PUSH_HOOK_PATH: object
CI_PIPELINE_PATH: object
UNATTENDED_GIT_POLICY_PATH: object
DOCKER_REQUIRED_RECIPES: object
DOCKER_GATE_DEFAULT_SERVICE: object
DOCKER_GATE_SERVICES: object
RECIPE_DOCKER_SERVICE_MAP: object
PRE_COMMIT_REQUIRED_MARKERS: object
PRE_PUSH_REQUIRED_MARKERS: object
CI_PIPELINE_REQUIRED_MARKERS: object
UNATTENDED_POLICY_EXPECTED: object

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


def _apply_payload(payload: dict) -> None:
    """Apply loaded policy payload to module globals.

    Args:
        payload (dict): Parsed policy payload.

    Raises:
        TypeError: If the payload contains invalid field types.
    """
    global JUSTFILE_PATH  # noqa: PLW0603
    global PRE_COMMIT_HOOK_PATH  # noqa: PLW0603
    global PRE_PUSH_HOOK_PATH  # noqa: PLW0603
    global CI_PIPELINE_PATH  # noqa: PLW0603
    global UNATTENDED_GIT_POLICY_PATH  # noqa: PLW0603
    global DOCKER_REQUIRED_RECIPES  # noqa: PLW0603
    global DOCKER_GATE_DEFAULT_SERVICE  # noqa: PLW0603
    global DOCKER_GATE_SERVICES  # noqa: PLW0603
    global RECIPE_DOCKER_SERVICE_MAP  # noqa: PLW0603
    global PRE_COMMIT_REQUIRED_MARKERS  # noqa: PLW0603
    global PRE_PUSH_REQUIRED_MARKERS  # noqa: PLW0603
    global CI_PIPELINE_REQUIRED_MARKERS  # noqa: PLW0603
    global UNATTENDED_POLICY_EXPECTED  # noqa: PLW0603

    paths = payload['paths']
    raw_justfile = paths['justfile']
    raw_pre_commit = paths['pre_commit_hook']
    raw_pre_push = paths['pre_push_hook']
    raw_ci_pipeline = paths['ci_pipeline']
    raw_unattended = paths['unattended_git_policy']
    if not all(
        isinstance(item, str)
        for item in [raw_justfile, raw_pre_commit, raw_pre_push, raw_ci_pipeline, raw_unattended]
    ):
        raise TypeError('paths values must be strings')
    JUSTFILE_PATH = Path(normalize_rel_path(raw_justfile))
    PRE_COMMIT_HOOK_PATH = Path(normalize_rel_path(raw_pre_commit))
    PRE_PUSH_HOOK_PATH = Path(normalize_rel_path(raw_pre_push))
    CI_PIPELINE_PATH = Path(normalize_rel_path(raw_ci_pipeline))
    UNATTENDED_GIT_POLICY_PATH = Path(normalize_rel_path(raw_unattended))

    recipes = payload['recipes']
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

    markers = payload['markers']
    pre_commit = markers['pre_commit']
    pre_push = markers['pre_push']
    ci_pipeline = markers['ci_pipeline']
    PRE_COMMIT_REQUIRED_MARKERS = _as_string_tuple(
        pre_commit['required'],
    )
    PRE_PUSH_REQUIRED_MARKERS = _as_string_tuple(
        pre_push['required'],
    )
    CI_PIPELINE_REQUIRED_MARKERS = _as_string_tuple(
        ci_pipeline['required'],
    )

    unattended_policy = payload['unattended_policy']
    UNATTENDED_POLICY_EXPECTED = _parse_expected(unattended_policy['expected'])


# ============================================================================
# Module State
# ============================================================================

_POLICY_PAYLOAD = load_toml_policy_strict(
    env_key=EXECUTION_BOUNDARY_POLICY_ENV,
    default_rel=EXECUTION_BOUNDARY_POLICY_DEFAULT_PATH,
)
if True:
    _apply_payload(_POLICY_PAYLOAD)
