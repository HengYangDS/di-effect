"""Environment-pattern tests for cross-platform portability checks."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import di_effect_tooling.repo.policy.checks.cli.portability.cross_platform as check_cross_platform_portability
from di_effect_tooling.repo.runtime.paths.globs import matches_any_path_glob

# ============================================================================
# Private Helpers
# ============================================================================


def _git_ssh_remote(host: str) -> str:
    """Build one SSH remote example without storing the full endpoint inline."""
    return f'Origin mirror: ssh://git@{host}:2222/org/repo.git\n'


def _git_http_remote(host: str) -> str:
    """Build one HTTP remote example without storing the full endpoint inline."""
    return f'Mirror URL: https://{host}/org/repo/-/tree/main\n'


def _private_index_url(host: str) -> str:
    """Build one private package-index example without storing the full endpoint inline."""
    return f'pip install --index-url https://{host}:8443/simple/ di-effect-core\n'


# ============================================================================
# Tests
# ============================================================================


def test_collect_file_issues_flags_private_git_ssh_remote(tmp_path: Path) -> None:
    path = tmp_path / 'README.md'
    path.write_text(_git_ssh_remote('git.internal.example'), encoding='utf-8')

    issues = check_cross_platform_portability._collect_file_issues(path, tmp_path)  # noqa: SLF001
    assert any('environment-specific service endpoint' in issue for issue in issues)


def test_collect_file_issues_flags_private_http_repo_remote(tmp_path: Path) -> None:
    path = tmp_path / 'README.md'
    path.write_text(_git_http_remote('git.internal.example'), encoding='utf-8')

    issues = check_cross_platform_portability._collect_file_issues(path, tmp_path)  # noqa: SLF001
    assert any('environment-specific service endpoint' in issue for issue in issues)


def test_collect_file_issues_flags_private_package_index_pattern(tmp_path: Path) -> None:
    path = tmp_path / 'README.md'
    path.write_text(_private_index_url('pypi.corp.internal'), encoding='utf-8')

    issues = check_cross_platform_portability._collect_file_issues(path, tmp_path)  # noqa: SLF001
    assert any('environment-specific service endpoint' in issue for issue in issues)


def test_collect_file_issues_allows_local_service_url_without_repo_shape(tmp_path: Path) -> None:
    path = tmp_path / 'README.md'
    path.write_text('Local MCP endpoint: http://localhost:8080/mcp\n', encoding='utf-8')

    issues = check_cross_platform_portability._collect_file_issues(path, tmp_path)  # noqa: SLF001
    assert not any('environment-specific service endpoint' in issue for issue in issues)


def test_matches_root_globs_uses_repo_relative_path_semantics() -> None:
    assert matches_any_path_glob(
        'docs/guide.md',
        ('docs/*',),
    )
    assert not matches_any_path_glob(
        'docs/guides/guide.md',
        ('docs/*',),
    )
    assert matches_any_path_glob(
        'docs/guides/guide.md',
        ('docs/*/*.md',),
    )
