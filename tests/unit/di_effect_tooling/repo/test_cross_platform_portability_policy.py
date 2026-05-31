"""Tests for cross-platform portability policy helpers."""

# ============================================================================
# Imports
# ============================================================================

import importlib
from pathlib import Path

import pytest

import di_effect_tooling.repo.python_portability.cross_platform as cross_platform_portability_policy
from tests._toml import write_toml_mapping_text_file

# ============================================================================
# Tests
# ============================================================================


def test_defaults_are_loaded() -> None:
    defaults = cross_platform_portability_policy.DEFAULTS

    assert defaults.scan_suffixes
    assert defaults.root_scan_globs == ('justfile',)
    assert set(defaults.scan_ignore_prefixes) >= {
        'var/',
        'docs/_build/',
        '.ai/',
        '.junie/',
        '.claude/',
        '.codex/',
        '.vscode/',
        '.idea/',
        '.history/',
    }
    assert defaults.default_report_path == 'var/reports/compliance/cross-platform-portability.json'
    assert defaults.retired_literal_fix_pairs == ()


def test_policy_can_load_external_toml(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    policy_path = tmp_path / 'cross-platform-portability.toml'
    write_toml_mapping_text_file(
        policy_path,
        '\n'.join(
            [
                '[retired_literals]',
                'fix_pairs = [["retired.sh", "modern.py"]]',
                'allow_prefixes = ["archive/"]',
                'allow_exact_paths = ["custom/path.txt"]',
                '',
                '[content]',
                'gitleaks_hints_rel_path = "packages/di-effect-tooling/src/di_effect_tooling/repo/commands/run/custom.py"',
                '',
                '[report]',
                'default_path = "./tmp/report.json"',
            ]
        )
        + '\n',
    )

    monkeypatch.setenv('DI_EFFECT_CROSS_PLATFORM_PORTABILITY_POLICY_PATH', str(policy_path))
    module = importlib.reload(cross_platform_portability_policy)
    try:
        defaults = module.DEFAULTS

        assert defaults.retired_literal_fix_pairs == (('retired.sh', 'modern.py'),)
        assert defaults.retired_literal_allow_prefixes == ('archive/',)
        assert defaults.retired_literal_allow_exact_paths == ('custom/path.txt',)
        assert (
            defaults.gitleaks_hints_rel_path
            == 'packages/di-effect-tooling/src/di_effect_tooling/repo/commands/run/custom.py'
        )
        assert defaults.default_report_path == 'tmp/report.json'
    finally:
        monkeypatch.delenv('DI_EFFECT_CROSS_PLATFORM_PORTABILITY_POLICY_PATH', raising=False)
        importlib.reload(module)
