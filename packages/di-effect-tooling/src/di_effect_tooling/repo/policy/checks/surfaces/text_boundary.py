"""Text-boundary usage issue collection helpers.

Responsibility: collect repository issues when Python code bypasses canonical text-boundary APIs.
Usage: import from package-owned CLI surfaces or focused runtime tests.
Boundary: repository AST issue collection only; no script bootstrap or report emission.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Iterable
from collections.abc import Mapping
from functools import lru_cache
from pathlib import Path

from di_effect_core.runtime.fingerprints.content import fingerprint_tokens
from di_effect_core.runtime.fingerprints.filesystem_content import file_content_digest
from di_effect_tooling.repo.python_ast.files import ParsedPythonModuleCache
from di_effect_tooling.repo.python_ast.files import iter_repo_python_paths
from di_effect_tooling.repo.runtime.changed_scope.repo_state import RepoStateScope

from ._text_boundary.json_collectors import collect_repo_json_file_boundary_issues
from ._text_boundary.json_collectors import collect_repo_json_file_write_issues
from ._text_boundary.json_collectors import collect_test_json_boundary_issues
from ._text_boundary.policy import TEXT_BOUNDARY_USAGE_POLICY_DEFAULT_PATH
from ._text_boundary.policy import load_text_boundary_usage_policy
from ._text_boundary.surface_collectors import collect_canonical_surface_issues
from ._text_boundary.surface_collectors import collect_retired_module_surface_issues
from ._text_boundary.text_collectors import collect_repo_direct_text_handle_open_issues
from ._text_boundary.text_collectors import collect_repo_direct_text_io_issues
from ._text_boundary.text_collectors import collect_repo_lossy_external_text_issues
from ._text_boundary.text_collectors import collect_repo_text_line_read_issues
from ._text_boundary.toml_collectors import collect_direct_toml_parser_issues
from ._text_boundary.toml_collectors import collect_test_toml_boundary_issues
from ._text_boundary.toml_collectors import collect_toml_file_write_issues

# ============================================================================
# Types and Constants
# ============================================================================

CHECK_TITLE = 'Text boundary usage'
CACHE_ENV = 'DI_EFFECT_TEXT_BOUNDARY_CACHE'
CACHE_PATH_ENV = 'DI_EFFECT_TEXT_BOUNDARY_CACHE_PATH'
CACHE_VERSION = 2
DEFAULT_CACHE_PATH = Path('var/cache/quality/text_boundary.json')
CACHE_KEY = 'text-boundary-usage'

# ============================================================================
# Public API
# ============================================================================


@lru_cache(maxsize=1)
def get_guidance_hint() -> str:
    """Return the cached guidance hint derived from the canonical policy."""
    return load_text_boundary_usage_policy().guidance_hint


def collect_text_boundary_usage_issues(root: Path) -> list[str]:
    """Collect direct-parser, direct-write, and boundary-surface drift issues."""
    issues: list[str] = []
    module_cache = ParsedPythonModuleCache(root)
    for collector in _ISSUE_COLLECTORS:
        issues.extend(collector(root, module_cache=module_cache))
    return issues


def compute_text_boundary_fingerprint(root: Path) -> str:
    """Return a content fingerprint for text-boundary policy inputs."""
    return fingerprint_tokens(_text_boundary_fingerprint_tokens(root)) or ''


def compute_text_boundary_repo_state(
    root: Path,
    *,
    env: Mapping[str, str] | None = None,
) -> dict[str, str] | None:
    """Return a cheap repo-state summary for text-boundary cache hits."""
    return text_boundary_repo_state_scope(root).compute(root, env=env)


def text_boundary_repo_state_scope(root: Path) -> RepoStateScope:
    """Return the text-boundary repo-state scope."""
    policy = load_text_boundary_usage_policy()
    return RepoStateScope(
        path_globs=_text_boundary_repo_state_globs(policy),
        static_paths=(
            root / TEXT_BOUNDARY_USAGE_POLICY_DEFAULT_PATH,
            Path(__file__).resolve(),
        ),
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _text_boundary_fingerprint_paths(root: Path) -> Iterable[Path]:
    policy = load_text_boundary_usage_policy()
    paths = [
        root / TEXT_BOUNDARY_USAGE_POLICY_DEFAULT_PATH,
        Path(__file__),
    ]
    paths.extend(
        iter_repo_python_paths(
            root,
            tuple(
                dict.fromkeys(
                    policy.repo_python_scan_roots
                    + policy.test_python_scan_roots
                    + policy.json_file_write_scan_roots
                )
            ),
            include_extensionless_roots=policy.githook_python_scan_roots,
        )
    )
    return sorted({path.resolve() for path in paths}, key=lambda item: item.as_posix())


def _text_boundary_fingerprint_tokens(root: Path) -> Iterable[str]:
    for path in _text_boundary_fingerprint_paths(root):
        yield _text_boundary_fingerprint_token(path, root=root)


def _text_boundary_fingerprint_token(path: Path, *, root: Path) -> str:
    try:
        rel = path.relative_to(root).as_posix()
    except ValueError:
        rel = path.as_posix()
    return '{}:{}'.format(rel, file_content_digest(path) or 'missing')


def _text_boundary_repo_state_globs(policy: object) -> list[str]:
    roots: list[str] = []
    for raw in (
        list(getattr(policy, 'repo_python_scan_roots', ()))
        + list(getattr(policy, 'test_python_scan_roots', ()))
        + list(getattr(policy, 'json_file_write_scan_roots', ()))
        + list(getattr(policy, 'githook_python_scan_roots', ()))
    ):
        token = str(raw or '').strip()
        if token:
            roots.append(_scan_root_glob(token))
    return roots


def _scan_root_glob(raw: str) -> str:
    token = raw.strip().strip('/')
    if not token:
        return '**'
    if any(marker in token for marker in ('*', '?', '[')):
        return token
    if token.endswith('.py') or token.startswith('.githooks/'):
        return token
    return token.rstrip('/') + '/**'


# ============================================================================
# Module State
# ============================================================================

_ISSUE_COLLECTORS = (
    collect_direct_toml_parser_issues,
    collect_repo_direct_text_io_issues,
    collect_repo_direct_text_handle_open_issues,
    collect_repo_lossy_external_text_issues,
    collect_repo_text_line_read_issues,
    collect_repo_json_file_boundary_issues,
    collect_repo_json_file_write_issues,
    collect_toml_file_write_issues,
    collect_canonical_surface_issues,
    collect_retired_module_surface_issues,
    collect_test_json_boundary_issues,
    collect_test_toml_boundary_issues,
)
