"""Tests for scripts.checks.check_package_data_layout."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from scripts.checks import check_package_data_layout as check

# ============================================================================
# Helpers
# ============================================================================


def _write(path: Path, content: str = '') -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding='utf-8')


# ============================================================================
# Tests
# ============================================================================


def test_collect_issues_flags_noncanonical_storage_dir(tmp_path: Path):
    _write(
        tmp_path / 'packages' / 'pkg-a' / 'src' / 'di_effect_pkg_a' / 'resources' / 'mcp.json',
        '{}\n',
    )
    issues = check._collect_issues(tmp_path)  # noqa: SLF001
    assert any('must be named "pkgdata"' in issue for issue in issues)


def test_collect_issues_allows_code_only_resources_module(tmp_path: Path):
    _write(
        tmp_path / 'packages' / 'pkg-a' / 'src' / 'di_effect_pkg_a' / 'resources' / '__init__.py',
        '',
    )
    _write(
        tmp_path / 'packages' / 'pkg-a' / 'src' / 'di_effect_pkg_a' / 'resources' / 'api.py',
        'VALUE = 1\n',
    )
    issues = check._collect_issues(tmp_path)  # noqa: SLF001
    assert issues == []


def test_collect_issues_flags_python_module_inside_pkgdata(tmp_path: Path):
    _write(
        tmp_path / 'packages' / 'pkg-a' / 'src' / 'di_effect_pkg_a' / 'pkgdata' / 'logic.py',
        'VALUE = 1\n',
    )
    issues = check._collect_issues(tmp_path)  # noqa: SLF001
    assert any('must not contain Python modules' in issue for issue in issues)


def test_collect_issues_allows_static_payload_inside_pkgdata(tmp_path: Path):
    _write(
        tmp_path / 'packages' / 'pkg-a' / 'src' / 'di_effect_pkg_a' / 'pkgdata' / 'mcp.json',
        '{}\n',
    )
    issues = check._collect_issues(tmp_path)  # noqa: SLF001
    assert issues == []


def test_collect_issues_flags_init_module_inside_pkgdata(tmp_path: Path):
    _write(
        tmp_path / 'packages' / 'pkg-a' / 'src' / 'di_effect_pkg_a' / 'pkgdata' / '__init__.py',
        '',
    )
    issues = check._collect_issues(tmp_path)  # noqa: SLF001
    assert any('must not contain Python modules' in issue for issue in issues)
