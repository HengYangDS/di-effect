"""Format-migration report cache authority.

Responsibility: own format-migration cache identity, fingerprints, outputs, and repo-state probes.
Usage: import from format-migration CLI and policy preflight cache checks.
Boundary: cache authority only; report construction and CLI binding stay in ``format_migration``.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import Mapping
from typing import Optional
from typing import Sequence

from di_effect_core.runtime.fingerprints.content import digest_tokens
from di_effect_core.runtime.fingerprints.filesystem import append_path_stat_tokens
from di_effect_core.runtime.fingerprints.filesystem import file_content_digest
from di_effect_tooling.git.commands.files import git_ls_files
from di_effect_tooling.repo.paths.resolution import resolve_repo_path
from di_effect_tooling.repo.paths.strings import normalize_repo_path
from di_effect_tooling.repo.runtime.changed_scope.repo_state import RepoStateScope
from di_effect_tooling.repo.runtime.ownership.mapping import OWNER_MAPPING_POLICY_PATH

# ============================================================================
# Types and Constants
# ============================================================================

DEFAULT_OUTPUT_REL = Path('var/reports/compliance/format-migration-audit.json')
DEFAULT_OUTPUT_MD_REL = Path('var/reports/compliance/format-migration-audit.md')
DEFAULT_OUTPUT_MD = DEFAULT_OUTPUT_MD_REL.as_posix()
CACHE_ENV = 'DI_EFFECT_FORMAT_MIGRATION_REPORT_CACHE'
CACHE_PATH_ENV = 'DI_EFFECT_FORMAT_MIGRATION_REPORT_CACHE_PATH'
CACHE_VERSION = 1
CACHE_KEY = 'format-migration-report'
DEFAULT_CACHE_PATH = Path('var/cache/repo/format_migration_report.json')

# ============================================================================
# Public API
# ============================================================================


def compute_fingerprint(
    root: Path,
    *,
    path_filters: Sequence[str] = (),
    owner_filters: Sequence[str] = (),
) -> Optional[str]:
    """Return a content-independent fingerprint for format-migration inputs."""
    tokens = [
        f'{CACHE_KEY}:v{CACHE_VERSION}',
        'paths:' + '\0'.join(_normalize_path_filters(path_filters, root)),
        'owners:' + '\0'.join(_normalize_owner_filters(owner_filters)),
    ]
    input_paths = _input_paths(root)
    if not append_path_stat_tokens(tokens, input_paths):
        return None
    return digest_tokens(tokens)


def compute_output_fingerprints(
    root: Path,
    *,
    output_path: Path = DEFAULT_OUTPUT_REL,
    output_md: str = DEFAULT_OUTPUT_MD,
) -> Optional[Dict[str, str]]:
    """Return content fingerprints for generated format-migration outputs."""
    paths = [_resolve_output_path(root, output_path)]
    if output_md != '-':
        paths.append(_resolve_output_path(root, Path(output_md)))
    fingerprints: Dict[str, str] = {}
    for path in paths:
        digest = file_content_digest(path)
        if digest is None:
            return None
        fingerprints[path.as_posix()] = digest
    return fingerprints


def compute_repo_state(
    root: Path,
    *,
    env: Optional[Mapping[str, str]] = None,
) -> Optional[Dict[str, str]]:
    """Return a cheap repo-state summary for format-migration cache hits."""
    return repo_state_scope(root).compute(root, env=env)


def repo_state_scope(root: Path) -> RepoStateScope:
    """Return the format-migration repo-state scope."""
    return RepoStateScope(
        path_globs=('**/*.json', OWNER_MAPPING_POLICY_PATH.as_posix(), 'CODEOWNERS'),
        static_paths=_static_paths(root),
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _normalize_path_filter(value: str, root: Path) -> str:
    candidate = resolve_repo_path(root, value)
    try:
        return normalize_repo_path(candidate.relative_to(root).as_posix())
    except ValueError:
        return candidate.as_posix()


def _normalize_path_filters(values: Sequence[str], root: Path) -> Sequence[str]:
    seen = set()
    normalized = []
    for value in values:
        cleaned = str(value or '').strip()
        if not cleaned:
            continue
        rel = _normalize_path_filter(cleaned, root)
        if rel in seen:
            continue
        seen.add(rel)
        normalized.append(rel)
    return tuple(normalized)


def _normalize_owner_filters(values: Sequence[str]) -> Sequence[str]:
    seen = set()
    normalized = []
    for value in values:
        cleaned = str(value or '').strip()
        if not cleaned or cleaned in seen:
            continue
        seen.add(cleaned)
        normalized.append(cleaned)
    return tuple(normalized)


def _static_paths(root: Path) -> Sequence[Path]:
    return (
        Path(__file__).resolve(),
        root / OWNER_MAPPING_POLICY_PATH,
        root / 'CODEOWNERS',
        root / '.github' / 'CODEOWNERS',
    )


def _input_paths(root: Path) -> Sequence[Path]:
    json_paths = git_ls_files(
        root,
        ['*.json'],
        include_untracked=True,
        suffixes=('.json',),
    )
    return sorted(
        {path.resolve() for path in list(json_paths or []) + list(_static_paths(root))},
        key=lambda path: path.as_posix(),
    )


def _resolve_output_path(root: Path, output_path: Path) -> Path:
    return output_path if output_path.is_absolute() else (root / output_path).resolve()
