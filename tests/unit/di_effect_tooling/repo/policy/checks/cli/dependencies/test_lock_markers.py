"""Tests for dependency lock-marker CLI behavior."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace

import pytest
from attrs import evolve

import di_effect_tooling.cli.reporting.output as output_module
import di_effect_tooling.repo.policy.checks.cli.dependencies.lock_markers as module
from tests._policy_check_cli_reporting_support import assert_failure_report
from tests._policy_check_cli_reporting_support import capture_lines
from tests._policy_check_cli_reporting_support import capture_reports

# ============================================================================
# Private Helpers
# ============================================================================


def _write_lock_file(root: Path, text: str) -> Path:
    lock_file = root / '.config' / 'requirements' / 'requirements.lock'
    lock_file.parent.mkdir(parents=True, exist_ok=True)
    lock_file.write_text(text, encoding='utf-8')
    return lock_file


def _patch_check_root(monkeypatch: pytest.MonkeyPatch, root: Path) -> None:
    monkeypatch.setattr(module, '_CHECK', evolve(module._CHECK, resolve_root=lambda: root))


# ============================================================================
# Tests
# ============================================================================


def test_run_emits_success_for_clean_lock_markers(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    messages = capture_lines(monkeypatch)
    _write_lock_file(
        tmp_path,
        '\n'.join(
            [
                'pywin32==306; sys_platform == "win32"',
                'requests==2.32.5',
            ]
        )
        + '\n',
    )

    monkeypatch.delenv(output_module.LOG_JSON_ENV, raising=False)
    _patch_check_root(monkeypatch, tmp_path)

    exit_code = module._run_lock_platform_marker_check(object())  # noqa: SLF001

    assert exit_code == 0
    assert messages == ['Lock platform markers passed.']


def test_run_emits_failure_for_missing_and_wrong_platform_markers(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    reports = capture_reports(monkeypatch)
    _write_lock_file(
        tmp_path,
        '\n'.join(
            [
                'pywin32==306',
                'pywin32==306; sys_platform == "linux"',
            ]
        )
        + '\n',
    )
    issues = [
        (
            '.config/requirements/requirements.lock:1: pywin32 must include a platform marker '
            '(pywin32==306)'
        ),
        (
            '.config/requirements/requirements.lock:2: pywin32 marker must reference one of '
            '"win32", "windows" (pywin32==306; sys_platform == "linux")'
        ),
    ]

    monkeypatch.delenv(output_module.LOG_JSON_ENV, raising=False)
    _patch_check_root(monkeypatch, tmp_path)

    exit_code = module._run_lock_platform_marker_check(object())  # noqa: SLF001

    assert exit_code == 1
    assert_failure_report(
        reports,
        SimpleNamespace(main=module._CHECK),
        issues,
        hint=module.CHECK_HINT,
        require_sections=True,
    )


def test_run_ignores_comments_options_and_non_platform_packages(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    messages = capture_lines(monkeypatch)
    _write_lock_file(
        tmp_path,
        '\n'.join(
            [
                '',
                '# comment',
                '--index-url https://example.invalid/simple',
                '-r requirements-dev.txt',
                'requests==2.32.5',
            ]
        )
        + '\n',
    )

    monkeypatch.delenv(output_module.LOG_JSON_ENV, raising=False)
    _patch_check_root(monkeypatch, tmp_path)

    exit_code = module._run_lock_platform_marker_check(object())  # noqa: SLF001

    assert exit_code == 0
    assert messages == ['Lock platform markers passed.']


def test_lock_file_discovery_is_limited_to_config_requirement_locks(tmp_path: Path) -> None:
    expected = _write_lock_file(tmp_path, 'pywin32==306; sys_platform == "win32"\n')
    outside = tmp_path / 'requirements.lock'
    outside.write_text('pywin32==306\n', encoding='utf-8')

    discovered = module._iter_lock_files(tmp_path)  # noqa: SLF001

    assert discovered == [expected]
