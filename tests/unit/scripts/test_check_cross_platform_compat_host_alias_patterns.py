"""Host-alias environment-pattern tests for cross-platform compatibility checks."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from scripts.checks import check_cross_platform_compat

# ============================================================================
# Helpers
# ============================================================================


def _collect_issues(tmp_path: Path, content: str):
    path = tmp_path / 'README.md'
    path.write_text(content, encoding='utf-8')
    return check_cross_platform_compat._collect_file_issues(path, tmp_path)  # noqa: SLF001


# ============================================================================
# Tests
# ============================================================================


def test_collect_file_issues_flags_host_port_alias(tmp_path: Path):
    issues = _collect_issues(tmp_path, 'Kafka bootstrap: host:9092\n')
    assert any('environment-specific service endpoint' in issue for issue in issues)


def test_collect_file_issues_flags_host_alias_dsn_without_port(tmp_path: Path):
    issues = _collect_issues(tmp_path, 'dsn = "postgres://admin:__SET_ME__@host/db"\n')
    assert any('environment-specific service endpoint' in issue for issue in issues)


def test_collect_file_issues_flags_host_alias_mssql_server(tmp_path: Path):
    issues = _collect_issues(tmp_path, 'Driver=ODBC Driver 17 for SQL Server;Server=host;\n')
    assert any('environment-specific service endpoint' in issue for issue in issues)


def test_collect_file_issues_flags_host_alias_mssql_server_with_port(tmp_path: Path):
    issues = _collect_issues(tmp_path, 'Driver=ODBC Driver 17 for SQL Server;Server=host,1433;\n')
    assert any('environment-specific service endpoint' in issue for issue in issues)


def test_collect_file_issues_allows_localhost_service_examples(tmp_path: Path):
    issues = _collect_issues(tmp_path, 'Kafka bootstrap: localhost:9092\n')
    assert not any('environment-specific service endpoint' in issue for issue in issues)
