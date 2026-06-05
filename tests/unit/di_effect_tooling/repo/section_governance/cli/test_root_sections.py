"""Tests for di_effect_tooling.repo.section_governance.cli.root_sections."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.cli.reporting.checks.command_lifecycle as command_lifecycle_module
import di_effect_tooling.repo.section_governance.cli.root_sections as module
import di_effect_tooling.repo.section_governance.cli.sections as sections_module
from tests._tooling_reporting_support import capture_emit_calls

# ============================================================================
# Tests
# ============================================================================


def test_main_rejects_unknown_option(monkeypatch: pytest.MonkeyPatch) -> None:
    messages = capture_emit_calls(monkeypatch, command_lifecycle_module, attr='emit_check_error')
    monkeypatch.setattr(
        sections_module,
        'main',
        lambda argv: (_ for _ in ()).throw(AssertionError('should not delegate')),
    )

    assert module.main(['--unknown']) == 2
    assert messages == [(('Section headers',), {'reason': 'unsupported option(s): --unknown'})]


def test_build_governance_args_uses_root_profile_and_config(tmp_path: Path) -> None:
    args = module._build_governance_args(  # noqa: SLF001
        tmp_path,
        fix=False,
        paths=['justfile'],
    )
    assert args == [
        '--policy-config',
        (tmp_path / '.config/tooling/repo/section_governance.toml').as_posix(),
        '--profile',
        'root-critical',
        'justfile',
    ]


def test_main_delegates_to_governance_checker(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    captured = {}
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)

    def _fake_run(argv: object) -> int:  # noqa: ANN001
        captured['argv'] = list(argv)
        return 7

    monkeypatch.setattr(sections_module, 'main', _fake_run)
    code = module.main(['--fix', 'justfile'])
    assert code == 7
    assert captured['argv'] == [
        '--fix',
        '--policy-config',
        (tmp_path / '.config/tooling/repo/section_governance.toml').as_posix(),
        '--profile',
        'root-critical',
        'justfile',
    ]


def test_main_rejects_retired_check_option(monkeypatch: pytest.MonkeyPatch) -> None:
    messages = capture_emit_calls(monkeypatch, command_lifecycle_module, attr='emit_check_error')
    monkeypatch.setattr(
        sections_module,
        'main',
        lambda argv: (_ for _ in ()).throw(AssertionError('should not delegate')),
    )

    assert module.main(['--check']) == 2
    assert messages == [(('Section headers',), {'reason': 'unsupported option(s): --check'})]


def test_build_governance_args_uses_policy_constants(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setattr(
        module,
        'SECTION_GOVERNANCE_CONFIG_DEFAULT_PATH',
        '.config/tooling/repo/custom_governance.toml',
    )
    monkeypatch.setattr(module, 'SECTION_GOVERNANCE_ROOT_CRITICAL_PROFILE', 'root-strict')

    args = module._build_governance_args(tmp_path, fix=True, paths=[])  # noqa: SLF001

    assert args == [
        '--fix',
        '--policy-config',
        (tmp_path / '.config/tooling/repo/custom_governance.toml').as_posix(),
        '--profile',
        'root-strict',
    ]
