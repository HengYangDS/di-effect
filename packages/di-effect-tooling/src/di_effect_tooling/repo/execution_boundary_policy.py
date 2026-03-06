"""Execution boundary policy helpers.

Responsibility: Load execution boundary rules from repository policy config.
Usage: Import constants to enforce Docker-first boundaries in scripts.
Boundary: Parse TOML policy with safe fallback to built-in defaults.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import Sequence
from typing import Tuple

from di_effect_tooling.repo.policy_loader import load_toml_policy_default
from di_effect_tooling.repo.policy_loader import load_toml_policy_override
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

_DEFAULT_JUSTFILE_PATH = Path('.')
_DEFAULT_PRE_COMMIT_HOOK_PATH = Path('.')
_DEFAULT_PRE_PUSH_HOOK_PATH = Path('.')
_DEFAULT_CI_PIPELINE_PATH = Path('.')
_DEFAULT_UNATTENDED_GIT_POLICY_PATH = Path('.')

_DEFAULT_DOCKER_REQUIRED_RECIPES = ()
_DEFAULT_DOCKER_GATE_DEFAULT_SERVICE = ''
_DEFAULT_DOCKER_GATE_SERVICES = ()
_DEFAULT_RECIPE_DOCKER_SERVICE_MAP: Dict[str, str] = {}

_DEFAULT_PRE_COMMIT_REQUIRED_MARKERS = ()

_DEFAULT_PRE_PUSH_REQUIRED_MARKERS = ()

_DEFAULT_CI_PIPELINE_REQUIRED_MARKERS = ()

_DEFAULT_UNATTENDED_POLICY_EXPECTED = {}

# ============================================================================
# Private Helpers
# ============================================================================


def _as_string_tuple(
    raw: object,
    *,
    fallback: Sequence[str],
    normalize_paths: bool = False,
) -> Tuple[str, ...]:
    """Convert a raw list into a normalized tuple of strings.

    Args:
        raw (object): Candidate list payload.
        fallback (Sequence[str]): Fallback values when parsing fails.
        normalize_paths (bool): When True, normalize values as relative paths.

    Returns:
        Tuple[str, ...]: Parsed tuple of normalized strings.
    """
    if not isinstance(raw, list):
        return tuple(fallback)
    values = []
    for item in raw:
        if not isinstance(item, str):
            continue
        token = normalize_rel_path(item) if normalize_paths else item.strip()
        if token:
            values.append(token)
    return tuple(values) if values else tuple(fallback)


def _parse_expected(raw: object) -> Dict[str, object]:
    """Parse unattended expected values map.

    Args:
        raw (object): Raw expected values payload.

    Returns:
        Dict[str, object]: Normalized expected values mapping.
    """
    if not isinstance(raw, dict):
        return {}
    parsed: Dict[str, object] = {}
    for key, value in raw.items():
        if not isinstance(key, str):
            continue
        token = key.strip()
        if not token:
            continue
        if isinstance(value, (str, bool)):
            parsed[token] = value.strip() if isinstance(value, str) else value
    return parsed


def _parse_recipe_service_map(raw: object) -> Dict[str, str]:
    """Parse recipe-to-gate-service map payload.

    Args:
        raw (object): Raw mapping payload.

    Returns:
        Dict[str, str]: Normalized recipe-to-service mapping.
    """
    if not isinstance(raw, dict):
        return {}
    parsed: Dict[str, str] = {}
    for key, value in raw.items():
        if not isinstance(key, str) or not isinstance(value, str):
            continue
        recipe = key.strip()
        service = value.strip()
        if recipe and service:
            parsed[recipe] = service
    return parsed


def _apply_payload(payload: dict) -> None:  # noqa: C901
    """Apply loaded policy payload to module globals.

    Args:
        payload (dict): Parsed policy payload.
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

    paths = payload.get('paths')
    if isinstance(paths, dict):
        raw_justfile = paths.get('justfile')
        if isinstance(raw_justfile, str) and raw_justfile.strip():
            JUSTFILE_PATH = Path(normalize_rel_path(raw_justfile))

        raw_pre_commit = paths.get('pre_commit_hook')
        if isinstance(raw_pre_commit, str) and raw_pre_commit.strip():
            PRE_COMMIT_HOOK_PATH = Path(normalize_rel_path(raw_pre_commit))

        raw_pre_push = paths.get('pre_push_hook')
        if isinstance(raw_pre_push, str) and raw_pre_push.strip():
            PRE_PUSH_HOOK_PATH = Path(normalize_rel_path(raw_pre_push))

        raw_ci_pipeline = paths.get('ci_pipeline')
        if isinstance(raw_ci_pipeline, str) and raw_ci_pipeline.strip():
            CI_PIPELINE_PATH = Path(normalize_rel_path(raw_ci_pipeline))

        raw_unattended = paths.get('unattended_git_policy')
        if isinstance(raw_unattended, str) and raw_unattended.strip():
            UNATTENDED_GIT_POLICY_PATH = Path(normalize_rel_path(raw_unattended))

    recipes = payload.get('recipes')
    if isinstance(recipes, dict):
        DOCKER_REQUIRED_RECIPES = _as_string_tuple(
            recipes.get('docker_required'),
            fallback=_DEFAULT_DOCKER_REQUIRED_RECIPES,
        )
        raw_default_service = recipes.get('gate_default_service')
        if isinstance(raw_default_service, str) and raw_default_service.strip():
            DOCKER_GATE_DEFAULT_SERVICE = raw_default_service.strip()
        DOCKER_GATE_SERVICES = _as_string_tuple(
            recipes.get('gate_services'),
            fallback=_DEFAULT_DOCKER_GATE_SERVICES,
        )
        parsed_service_map = _parse_recipe_service_map(recipes.get('service_map'))
        if parsed_service_map:
            RECIPE_DOCKER_SERVICE_MAP = parsed_service_map

    markers = payload.get('markers')
    if isinstance(markers, dict):
        pre_commit = markers.get('pre_commit')
        if isinstance(pre_commit, dict):
            PRE_COMMIT_REQUIRED_MARKERS = _as_string_tuple(
                pre_commit.get('required'),
                fallback=_DEFAULT_PRE_COMMIT_REQUIRED_MARKERS,
            )
        pre_push = markers.get('pre_push')
        if isinstance(pre_push, dict):
            PRE_PUSH_REQUIRED_MARKERS = _as_string_tuple(
                pre_push.get('required'),
                fallback=_DEFAULT_PRE_PUSH_REQUIRED_MARKERS,
            )
        ci_pipeline = markers.get('ci_pipeline')
        if isinstance(ci_pipeline, dict):
            CI_PIPELINE_REQUIRED_MARKERS = _as_string_tuple(
                ci_pipeline.get('required'),
                fallback=_DEFAULT_CI_PIPELINE_REQUIRED_MARKERS,
            )

    unattended_policy = payload.get('unattended_policy')
    if isinstance(unattended_policy, dict):
        expected = _parse_expected(unattended_policy.get('expected'))
        if expected:
            UNATTENDED_POLICY_EXPECTED = expected


# ============================================================================
# Module State
# ============================================================================

JUSTFILE_PATH = Path(_DEFAULT_JUSTFILE_PATH)
PRE_COMMIT_HOOK_PATH = Path(_DEFAULT_PRE_COMMIT_HOOK_PATH)
PRE_PUSH_HOOK_PATH = Path(_DEFAULT_PRE_PUSH_HOOK_PATH)
CI_PIPELINE_PATH = Path(_DEFAULT_CI_PIPELINE_PATH)
UNATTENDED_GIT_POLICY_PATH = Path(_DEFAULT_UNATTENDED_GIT_POLICY_PATH)

DOCKER_REQUIRED_RECIPES = tuple(_DEFAULT_DOCKER_REQUIRED_RECIPES)
DOCKER_GATE_DEFAULT_SERVICE = _DEFAULT_DOCKER_GATE_DEFAULT_SERVICE
DOCKER_GATE_SERVICES = tuple(_DEFAULT_DOCKER_GATE_SERVICES)
RECIPE_DOCKER_SERVICE_MAP = dict(_DEFAULT_RECIPE_DOCKER_SERVICE_MAP)
PRE_COMMIT_REQUIRED_MARKERS = tuple(_DEFAULT_PRE_COMMIT_REQUIRED_MARKERS)
PRE_PUSH_REQUIRED_MARKERS = tuple(_DEFAULT_PRE_PUSH_REQUIRED_MARKERS)
CI_PIPELINE_REQUIRED_MARKERS = tuple(_DEFAULT_CI_PIPELINE_REQUIRED_MARKERS)
UNATTENDED_POLICY_EXPECTED = dict(_DEFAULT_UNATTENDED_POLICY_EXPECTED)

_DEFAULT_POLICY_PAYLOAD = load_toml_policy_default(
    default_rel=EXECUTION_BOUNDARY_POLICY_DEFAULT_PATH,
)
if _DEFAULT_POLICY_PAYLOAD is not None:
    _apply_payload(_DEFAULT_POLICY_PAYLOAD)

_DEFAULT_JUSTFILE_PATH = JUSTFILE_PATH
_DEFAULT_PRE_COMMIT_HOOK_PATH = PRE_COMMIT_HOOK_PATH
_DEFAULT_PRE_PUSH_HOOK_PATH = PRE_PUSH_HOOK_PATH
_DEFAULT_CI_PIPELINE_PATH = CI_PIPELINE_PATH
_DEFAULT_UNATTENDED_GIT_POLICY_PATH = UNATTENDED_GIT_POLICY_PATH
_DEFAULT_DOCKER_REQUIRED_RECIPES = DOCKER_REQUIRED_RECIPES
_DEFAULT_DOCKER_GATE_DEFAULT_SERVICE = DOCKER_GATE_DEFAULT_SERVICE
_DEFAULT_DOCKER_GATE_SERVICES = DOCKER_GATE_SERVICES
_DEFAULT_RECIPE_DOCKER_SERVICE_MAP = RECIPE_DOCKER_SERVICE_MAP
_DEFAULT_PRE_COMMIT_REQUIRED_MARKERS = PRE_COMMIT_REQUIRED_MARKERS
_DEFAULT_PRE_PUSH_REQUIRED_MARKERS = PRE_PUSH_REQUIRED_MARKERS
_DEFAULT_CI_PIPELINE_REQUIRED_MARKERS = CI_PIPELINE_REQUIRED_MARKERS
_DEFAULT_UNATTENDED_POLICY_EXPECTED = UNATTENDED_POLICY_EXPECTED

_OVERRIDE_POLICY_PAYLOAD = load_toml_policy_override(
    env_key=EXECUTION_BOUNDARY_POLICY_ENV,
)
if _OVERRIDE_POLICY_PAYLOAD is not None:
    _apply_payload(_OVERRIDE_POLICY_PAYLOAD)
