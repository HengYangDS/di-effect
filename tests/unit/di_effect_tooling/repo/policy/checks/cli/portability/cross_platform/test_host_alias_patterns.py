"""Host-alias environment-pattern tests for cross-platform portability checks."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List

import di_effect_tooling.repo.policy.checks.cli.portability.cross_platform as check_cross_platform_portability

# ============================================================================
# Private Helpers
# ============================================================================


def _collect_issues(tmp_path: Path, content: str) -> List[str]:
    path = tmp_path / 'README.md'
    path.write_text(content, encoding='utf-8')
    return check_cross_platform_portability._collect_file_issues(path, tmp_path)  # noqa: SLF001


def _host_port_service(host: str, port: str) -> str:
    """Build one host:port service example without storing the full literal inline."""
    return f'Kafka bootstrap: {host}:{port}\n'


def _postgres_host_alias_dsn(host: str) -> str:
    """Build one DSN example with a host alias without storing the full literal inline."""
    return f'dsn = "postgres://admin:__SET_ME__@{host}/db"\n'


def _mssql_server_alias(host: str, port: str = '') -> str:
    """Build one SQL Server DSN example with a host alias."""
    port_suffix = f',{port}' if port else ''
    return f'Driver=ODBC Driver 17 for SQL Server;Server={host}{port_suffix};\n'


# ============================================================================
# Tests
# ============================================================================


def test_collect_file_issues_flags_host_port_alias(tmp_path: Path) -> None:
    issues = _collect_issues(tmp_path, _host_port_service('host', '9092'))
    assert any('environment-specific service endpoint' in issue for issue in issues)


def test_collect_file_issues_flags_host_alias_dsn_without_port(tmp_path: Path) -> None:
    issues = _collect_issues(tmp_path, _postgres_host_alias_dsn('host'))
    assert any('environment-specific service endpoint' in issue for issue in issues)


def test_collect_file_issues_flags_host_alias_mssql_server(tmp_path: Path) -> None:
    issues = _collect_issues(tmp_path, _mssql_server_alias('host'))
    assert any('environment-specific service endpoint' in issue for issue in issues)


def test_collect_file_issues_flags_host_alias_mssql_server_with_port(tmp_path: Path) -> None:
    issues = _collect_issues(tmp_path, _mssql_server_alias('host', '1433'))
    assert any('environment-specific service endpoint' in issue for issue in issues)


def test_collect_file_issues_allows_localhost_service_examples(tmp_path: Path) -> None:
    issues = _collect_issues(tmp_path, _host_port_service('localhost', '9092'))
    assert not any('environment-specific service endpoint' in issue for issue in issues)
