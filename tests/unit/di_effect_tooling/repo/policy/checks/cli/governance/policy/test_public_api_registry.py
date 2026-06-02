"""Tests for public API registry coverage helpers."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.repo.policy.checks.cli.governance.policy.public_api.registry as module
from tests._factories import write_text_fixture
from tests._namespace import TestNamespace

# ============================================================================
# Tests
# ============================================================================


def test_main_invokes_cyclopts_entrypoint_with_policy_option(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    captured = []

    def fake_run(args: object) -> int:
        captured.append(args)
        return 0

    monkeypatch.setattr(module, 'run', fake_run)

    assert module.main(['--policy', 'custom.toml']) == 0
    assert captured
    assert captured[0].policy == 'custom.toml'


def test_collect_registry_issues_rejects_legacy_export_shell(tmp_path: Path) -> None:
    package_root = tmp_path / 'packages' / 'sample' / 'src' / 'sample'
    write_text_fixture(package_root / 'api.py', "__all__ = ['run']\n")
    package = TestNamespace(module_name='sample', module_path=package_root)

    issues = module._collect_registry_issues(  # noqa: SLF001
        tmp_path,
        {'registry': {'package_modules': []}},
        [package],
    )

    assert issues == [
        'packages/sample/src/sample/api.py: legacy __all__ export surface is not allowed'
    ]


def test_collect_registry_issues_accepts_registered_package_without_export_shells(
    tmp_path: Path,
) -> None:
    package_root = tmp_path / 'packages' / 'sample' / 'src' / 'sample'
    write_text_fixture(package_root / 'api.py', 'def run() -> None:\n    pass\n')
    package = TestNamespace(module_name='sample', module_path=package_root)

    issues = module._collect_registry_issues(  # noqa: SLF001
        tmp_path,
        {'registry': {'package_modules': ['sample']}},
        [package],
    )

    assert issues == []
