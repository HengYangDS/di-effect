"""Python portability authority cache inputs.

Responsibility: compute fingerprints for full-scope Python portability authority checks.
Usage: import from the capability-authority CLI and policy runtime preflight.
Boundary: scan-scope and fingerprinting only; AST wrapper detection stays in the CLI check.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping
from pathlib import Path

from di_effect_core.runtime.fingerprints.content import digest_tokens
from di_effect_stdlib.io.path_scan import iter_repo_paths_by_suffix
from di_effect_stdlib.io.paths import existing_files
from di_effect_tooling.repo.paths.strings import relative_posix_path_or_empty
from di_effect_tooling.repo.policy.contracts.fingerprint import (
    compute_repo_path_content_fingerprint,
)
from di_effect_tooling.repo.python_portability.capability_authority_policy import (
    PYTHON_PORTABILITY_AUTHORITY_CANONICAL_SOURCE_PATHS,
)
from di_effect_tooling.repo.python_portability.capability_authority_policy import (
    PYTHON_PORTABILITY_AUTHORITY_EXCLUDE_PATHS,
)
from di_effect_tooling.repo.python_portability.capability_authority_policy import (
    PYTHON_PORTABILITY_AUTHORITY_SCAN_ROOTS,
)
from di_effect_tooling.repo.python_portability.capability_authority_policy import (
    PYTHON_PORTABILITY_AUTHORITY_SCAN_SUFFIXES,
)
from di_effect_tooling.repo.runtime.changed_scope.repo_state import RepoStateScope

# ============================================================================
# Types and Constants
# ============================================================================

CACHE_ENV = 'DI_EFFECT_PYTHON_PORTABILITY_AUTHORITY_CACHE'
CACHE_PATH_ENV = 'DI_EFFECT_PYTHON_PORTABILITY_AUTHORITY_CACHE_PATH'
CACHE_VERSION = 1
CACHE_KEY = 'python_portability_authority.full'
DEFAULT_CACHE_PATH = Path('var/cache/repo/python_portability_authority.json')
SCAN_ROOTS = PYTHON_PORTABILITY_AUTHORITY_SCAN_ROOTS
SCAN_SUFFIXES = PYTHON_PORTABILITY_AUTHORITY_SCAN_SUFFIXES
EXCLUDE_PATHS = frozenset(PYTHON_PORTABILITY_AUTHORITY_EXCLUDE_PATHS)
OWNER_PATHS = frozenset(PYTHON_PORTABILITY_AUTHORITY_CANONICAL_SOURCE_PATHS)
_CLI_ENTRYPOINT_PATH = Path(
    'packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/'
    'portability/capability_authority.py'
)
_POLICY_MODULE_PATH = Path(
    'packages/di-effect-tooling/src/di_effect_tooling/repo/python_portability/'
    'capability_authority_policy.py'
)
_POLICY_DEFAULT_PATH = Path('.config/tooling/repo/python_portability_authority.toml')

# ============================================================================
# Public API
# ============================================================================


def resolve_python_portability_authority_scan_paths(root: Path) -> dict[str, Path]:
    """Return governed files for Python portability authority validation."""
    found: dict[str, Path] = {}
    for rel_root in SCAN_ROOTS:
        base = root / rel_root
        if not base.exists():
            continue
        for path in iter_repo_paths_by_suffix(base, suffixes=SCAN_SUFFIXES):
            rel = relative_posix_path_or_empty(root, path)
            if not rel or rel in EXCLUDE_PATHS or rel in OWNER_PATHS:
                continue
            found.setdefault(rel, path)
    return {key: found[key] for key in sorted(found)}


def compute_python_portability_authority_fingerprint(root: Path) -> str | None:
    """Return a fingerprint for full-scope Python portability authority inputs."""
    scope_fingerprint = compute_repo_path_content_fingerprint(
        root,
        existing_files(
            (
                *resolve_python_portability_authority_scan_paths(root).values(),
                root / _CLI_ENTRYPOINT_PATH,
                root / _POLICY_MODULE_PATH,
                root / _POLICY_DEFAULT_PATH,
                Path(__file__),
            )
        ),
    )
    if not scope_fingerprint:
        return None
    return digest_tokens(('python_portability_authority', str(CACHE_VERSION), scope_fingerprint))


def compute_python_portability_authority_repo_state(
    root: Path,
    *,
    env: Mapping[str, str] | None = None,
) -> dict[str, str] | None:
    """Return a cheap repo-state summary for full-scope authority cache hits."""
    return repo_state_scope(root).compute(root, env=env)


def repo_state_scope(root: Path) -> RepoStateScope:
    """Return the portability-authority repo-state scope."""
    return RepoStateScope(
        path_globs=_python_portability_authority_repo_state_globs(),
        exclude_globs=tuple(sorted(EXCLUDE_PATHS | OWNER_PATHS)),
        static_paths=(
            root / _CLI_ENTRYPOINT_PATH,
            root / _POLICY_MODULE_PATH,
            root / _POLICY_DEFAULT_PATH,
            Path(__file__).resolve(),
        ),
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _python_portability_authority_repo_state_globs() -> tuple[str, ...]:
    return tuple(
        f'{str(rel_root).strip().strip("/")}/**/*{suffix}'
        for rel_root in sorted(SCAN_ROOTS)
        for suffix in SCAN_SUFFIXES
    )
