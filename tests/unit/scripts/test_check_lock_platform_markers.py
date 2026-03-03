"""Tests for scripts.checks.check_lock_platform_markers."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from scripts.checks import check_lock_platform_markers as module

# ============================================================================
# Tests
# ============================================================================


def test_validate_requirement_line_requires_marker_for_pywin32():
    error = module._validate_requirement_line('pywin32==311')  # noqa: SLF001
    assert error is not None
    assert 'platform marker' in error


def test_validate_requirement_line_accepts_win32_marker():
    error = module._validate_requirement_line(  # noqa: SLF001
        "pywin32==311 ; sys_platform == 'win32'"
    )
    assert error is None


def test_validate_requirement_line_rejects_non_platform_marker():
    error = module._validate_requirement_line(  # noqa: SLF001
        "pywin32==311 ; python_version >= '3.10'"
    )
    assert error is not None
    assert 'must reference' in error


def test_collect_issues_reports_file_line_and_requirement(tmp_path: Path):
    lock_file = tmp_path / 'requirements.lock'
    lock_file.write_text(
        '\n'.join(
            [
                '# header',
                'pywin32==311',
                "pywin32==311 ; sys_platform == 'win32'",
            ]
        )
        + '\n',
        encoding='utf-8',
    )
    issues = module._collect_issues([lock_file], tmp_path)  # noqa: SLF001
    assert len(issues) == 1
    assert 'requirements.lock:2' in issues[0]
    assert '(pywin32==311)' in issues[0]
