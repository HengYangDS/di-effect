"""Tests for cross-platform compatibility policy helpers."""

# ============================================================================
# Imports
# ============================================================================

import importlib

import di_effect_tooling.repo.cross_platform_compat_policy as cross_platform_compat_policy
from tests._toml import write_toml_mapping_text_file

# ============================================================================
# Tests
# ============================================================================


def test_defaults_are_loaded():
    assert cross_platform_compat_policy.CROSS_PLATFORM_COMPAT_SCAN_SUFFIXES
    assert cross_platform_compat_policy.CROSS_PLATFORM_COMPAT_ROOT_SCAN_GLOBS == ('justfile',)
    assert (
        cross_platform_compat_policy.CROSS_PLATFORM_COMPAT_DEFAULT_REPORT_PATH
        == 'var/reports/compliance/cross-platform-compat.json'
    )
    assert cross_platform_compat_policy.CROSS_PLATFORM_COMPAT_LEGACY_FIX_PAIRS


def test_policy_can_load_external_toml(monkeypatch, tmp_path):
    policy_path = tmp_path / 'cross-platform-compat.toml'
    write_toml_mapping_text_file(
        policy_path,
        '\n'.join(
            [
                '[legacy]',
                'fix_pairs = [["legacy.sh", "modern.py"]]',
                'allow_prefixes = ["archives/"]',
                'allow_exact_paths = ["custom/path.txt"]',
                '',
                '[content]',
                'gitleaks_hints_rel_path = "scripts/run/custom.py"',
                '',
                '[report]',
                'default_path = "./tmp/report.json"',
            ]
        )
        + '\n',
    )

    monkeypatch.setenv('DI_EFFECT_CROSS_PLATFORM_COMPAT_POLICY_PATH', str(policy_path))
    module = importlib.reload(cross_platform_compat_policy)
    try:
        assert module.CROSS_PLATFORM_COMPAT_LEGACY_FIX_PAIRS == (('legacy.sh', 'modern.py'),)
        assert module.CROSS_PLATFORM_COMPAT_LEGACY_ALLOW_PREFIXES == ('archives/',)
        assert module.CROSS_PLATFORM_COMPAT_LEGACY_ALLOW_EXACT_PATHS == ('custom/path.txt',)
        assert module.CROSS_PLATFORM_COMPAT_GITLEAKS_HINTS_REL_PATH == 'scripts/run/custom.py'
        assert module.CROSS_PLATFORM_COMPAT_DEFAULT_REPORT_PATH == 'tmp/report.json'
    finally:
        monkeypatch.delenv('DI_EFFECT_CROSS_PLATFORM_COMPAT_POLICY_PATH', raising=False)
        importlib.reload(module)
