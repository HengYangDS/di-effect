"""Execution boundary policy helpers.

Responsibility: Load execution boundary rules from repository policy config.
Usage: Import constants to enforce Docker-first boundaries in scripts.
Boundary: Parse TOML policy with safe fallback to built-in defaults.
"""

# ============================================================================
# Imports
# ============================================================================

import os
from pathlib import Path
from typing import Dict
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_compat.toml import tomllib
from di_effect_stdlib.io.text import read_text

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'CI_PIPELINE_PATH',
    'CI_PIPELINE_REQUIRED_MARKERS',
    'DOCKER_REQUIRED_RECIPES',
    'EXECUTION_BOUNDARY_POLICY_DEFAULT_PATH',
    'EXECUTION_BOUNDARY_POLICY_ENV',
    'EXECUTION_BOUNDARY_POLICY_PATH',
    'JUSTFILE_PATH',
    'PRE_COMMIT_HOOK_PATH',
    'PRE_COMMIT_REQUIRED_MARKERS',
    'PRE_PUSH_HOOK_PATH',
    'PRE_PUSH_REQUIRED_MARKERS',
    'UNATTENDED_GIT_POLICY_PATH',
    'UNATTENDED_POLICY_EXPECTED',
]

# ============================================================================
# Types and Constants
# ============================================================================

EXECUTION_BOUNDARY_POLICY_ENV = 'DI_EFFECT_EXECUTION_BOUNDARY_POLICY_PATH'
EXECUTION_BOUNDARY_POLICY_DEFAULT_PATH = Path('.config/tooling/repo/execution_boundary.toml')
EXECUTION_BOUNDARY_POLICY_PATH = EXECUTION_BOUNDARY_POLICY_DEFAULT_PATH.as_posix()

_DEFAULT_JUSTFILE_PATH = Path('justfile')
_DEFAULT_PRE_COMMIT_HOOK_PATH = Path('.githooks/pre-commit')
_DEFAULT_PRE_PUSH_HOOK_PATH = Path('.githooks/pre-push')
_DEFAULT_CI_PIPELINE_PATH = Path('scripts/run/run_ci_pipeline.py')
_DEFAULT_UNATTENDED_GIT_POLICY_PATH = Path('.config/tooling/agents/git.unattended.toml')

_DEFAULT_DOCKER_REQUIRED_RECIPES = (
    'policy',
    'lint',
    'type-check',
    'ty-check',
    'format',
    'format-check',
    'precommit-fast',
    'precommit-all',
    'ci',
    'ci-fast',
    'ci-strict',
    'ci-autofix',
    'ci-autopilot-detect',
    'ci-autopilot-sync',
    'gitleaks',
    'cross-platform-check',
    'cross-platform-fix',
    'ci-prepare-github',
    'ci-prepare-gitlab',
    'ci-templates-check',
    'ci-templates-consistency',
    'collab-health',
    'collab-autofix',
    'autonomous-daily',
    'autonomous-weekly',
    'refactor-opportunities',
    'refactor-opportunities-sync',
    'test',
    'test-fast',
    'test-changed',
    'test-changed-fast',
    'test-unit',
    'test-integration',
    'test-e2e',
    'test-property',
    'test-allure',
    'matrix',
    'tox-matrix-docker',
    'tox-matrix-docker-args',
    'test-benchmark',
    'benchmark-baseline',
    'benchmark-compare',
    'docs',
    'doc-checks-fast',
    'examples',
    'data-platform',
    'agentic-quick',
    'agentic-standard',
    'agentic-hardening',
    'markdown-compact-metrics-check',
    'markdown-compact-metrics-fix',
    'style-opportunities',
    'style-opportunities-apply',
    'ci-emulators-check',
    'ci-emulators',
    'ci-emulators-github',
    'ci-emulators-gitlab',
    'ci-emulators-matrix',
    'ci-emulators-github-matrix',
    'ci-emulators-gitlab-matrix',
    'act',
    'act-args',
    'gitlab-ci-local',
    'gitlab-ci-local-args',
)

_DEFAULT_PRE_COMMIT_REQUIRED_MARKERS = (
    'DOCKER_GATE_SERVICE',
    '_ensure_docker_gate',
    'DI_EFFECT_ALLOW_HOST_GATES',
    '_run_with_index_lock_retry',
)

_DEFAULT_PRE_PUSH_REQUIRED_MARKERS = (
    'DOCKER_GATE_SERVICE',
    '_ensure_docker_gate',
    'DI_EFFECT_PRE_PUSH_STRICT',
    '--check-hosted-templates',
)

_DEFAULT_CI_PIPELINE_REQUIRED_MARKERS = (
    '_enforce_docker_gate_policy',
    'DI_EFFECT_ALLOW_HOST_GATES',
    'DI_EFFECT_IN_DOCKER_GATE',
    'Local CI pipeline must run inside Docker gate.',
)

_DEFAULT_UNATTENDED_POLICY_EXPECTED = {
    'branch_strategy': 'task',
    'auto_include_unrelated': True,
    'auto_include_untracked': True,
    'auto_commit': True,
    'auto_push': False,
}

# ============================================================================
# Private Helpers
# ============================================================================


def _normalize_rel_path(value: str) -> str:
    """Normalize a path token to POSIX relative form.

    Args:
        value (str): Raw path token.

    Returns:
        str: Normalized relative POSIX path.
    """
    token = value.replace('\\', '/').strip()
    if token.startswith('./'):
        token = token[2:]
    return token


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
        token = _normalize_rel_path(item) if normalize_paths else item.strip()
        if token:
            values.append(token)
    return tuple(values) if values else tuple(fallback)


def _resolve_default_policy_path() -> Path:
    """Resolve default policy path by searching from CWD parents.

    Returns:
        Path: Resolved policy path candidate.
    """
    cwd = Path.cwd().resolve()
    for base in [cwd, *cwd.parents]:
        candidate = (base / EXECUTION_BOUNDARY_POLICY_DEFAULT_PATH).resolve()
        if candidate.is_file():
            return candidate
    return (cwd / EXECUTION_BOUNDARY_POLICY_DEFAULT_PATH).resolve()


def _resolve_policy_path() -> Path:
    """Resolve policy path from env override or repository default.

    Returns:
        Path: Resolved policy file path.
    """
    raw = os.environ.get(EXECUTION_BOUNDARY_POLICY_ENV, '').strip()
    if not raw:
        return _resolve_default_policy_path()
    configured = Path(raw).expanduser()
    if configured.is_absolute():
        return configured.resolve()
    return (Path.cwd().resolve() / configured).resolve()


def _load_payload(path: Path) -> Optional[dict]:
    """Load TOML payload from disk.

    Args:
        path (Path): Candidate policy file path.

    Returns:
        Optional[dict]: Parsed policy payload when valid.
    """
    if not path.is_file():
        return None
    try:
        content = read_text(path, encoding='utf-8-sig')
        payload = tomllib.loads(content)
    except Exception:  # noqa: BLE001 - keep defaults on invalid policy files
        return None
    return payload if isinstance(payload, dict) else None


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
    global PRE_COMMIT_REQUIRED_MARKERS  # noqa: PLW0603
    global PRE_PUSH_REQUIRED_MARKERS  # noqa: PLW0603
    global CI_PIPELINE_REQUIRED_MARKERS  # noqa: PLW0603
    global UNATTENDED_POLICY_EXPECTED  # noqa: PLW0603

    paths = payload.get('paths')
    if isinstance(paths, dict):
        raw_justfile = paths.get('justfile')
        if isinstance(raw_justfile, str) and raw_justfile.strip():
            JUSTFILE_PATH = Path(_normalize_rel_path(raw_justfile))

        raw_pre_commit = paths.get('pre_commit_hook')
        if isinstance(raw_pre_commit, str) and raw_pre_commit.strip():
            PRE_COMMIT_HOOK_PATH = Path(_normalize_rel_path(raw_pre_commit))

        raw_pre_push = paths.get('pre_push_hook')
        if isinstance(raw_pre_push, str) and raw_pre_push.strip():
            PRE_PUSH_HOOK_PATH = Path(_normalize_rel_path(raw_pre_push))

        raw_ci_pipeline = paths.get('ci_pipeline')
        if isinstance(raw_ci_pipeline, str) and raw_ci_pipeline.strip():
            CI_PIPELINE_PATH = Path(_normalize_rel_path(raw_ci_pipeline))

        raw_unattended = paths.get('unattended_git_policy')
        if isinstance(raw_unattended, str) and raw_unattended.strip():
            UNATTENDED_GIT_POLICY_PATH = Path(_normalize_rel_path(raw_unattended))

    recipes = payload.get('recipes')
    if isinstance(recipes, dict):
        DOCKER_REQUIRED_RECIPES = _as_string_tuple(
            recipes.get('docker_required'),
            fallback=_DEFAULT_DOCKER_REQUIRED_RECIPES,
        )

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
PRE_COMMIT_REQUIRED_MARKERS = tuple(_DEFAULT_PRE_COMMIT_REQUIRED_MARKERS)
PRE_PUSH_REQUIRED_MARKERS = tuple(_DEFAULT_PRE_PUSH_REQUIRED_MARKERS)
CI_PIPELINE_REQUIRED_MARKERS = tuple(_DEFAULT_CI_PIPELINE_REQUIRED_MARKERS)
UNATTENDED_POLICY_EXPECTED = dict(_DEFAULT_UNATTENDED_POLICY_EXPECTED)

_POLICY_PAYLOAD = _load_payload(_resolve_policy_path())
if _POLICY_PAYLOAD is not None:
    _apply_payload(_POLICY_PAYLOAD)
