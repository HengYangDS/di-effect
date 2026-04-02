"""Environment-pattern tests for cross-platform compatibility checks."""

from pathlib import Path

from scripts.checks import check_cross_platform_compat


def test_collect_file_issues_flags_private_git_ssh_remote(tmp_path: Path):
    path = tmp_path / 'README.md'
    path.write_text(
        'Origin mirror: ssh://git@git.internal.example:2222/org/repo.git\n', encoding='utf-8'
    )

    issues = check_cross_platform_compat._collect_file_issues(path, tmp_path)  # noqa: SLF001
    assert any('environment-specific service endpoint' in issue for issue in issues)


def test_collect_file_issues_flags_private_http_repo_remote(tmp_path: Path):
    path = tmp_path / 'README.md'
    path.write_text(
        'Mirror URL: https://git.internal.example/org/repo/-/tree/main\n', encoding='utf-8'
    )

    issues = check_cross_platform_compat._collect_file_issues(path, tmp_path)  # noqa: SLF001
    assert any('environment-specific service endpoint' in issue for issue in issues)


def test_collect_file_issues_flags_private_package_index_pattern(tmp_path: Path):
    path = tmp_path / 'README.md'
    path.write_text(
        'pip install --index-url https://pypi.corp.internal:8443/simple/ di-effect-core\n',
        encoding='utf-8',
    )

    issues = check_cross_platform_compat._collect_file_issues(path, tmp_path)  # noqa: SLF001
    assert any('environment-specific service endpoint' in issue for issue in issues)


def test_collect_file_issues_allows_local_service_url_without_repo_shape(tmp_path: Path):
    path = tmp_path / 'README.md'
    path.write_text('Local MCP endpoint: http://localhost:8080/mcp\n', encoding='utf-8')

    issues = check_cross_platform_compat._collect_file_issues(path, tmp_path)  # noqa: SLF001
    assert not any('environment-specific service endpoint' in issue for issue in issues)
