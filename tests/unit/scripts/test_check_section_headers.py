"""Tests for scripts.checks.check_section_headers."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from scripts.checks import check_section_headers as module

# ============================================================================
# Tests
# ============================================================================


def test_parse_args_fix_and_paths():
    fix, paths, code = module._parse_args(  # noqa: SLF001
        ['--fix', 'justfile', '.pre-commit-config.yaml']
    )
    assert code == 0
    assert fix is True
    assert paths == ['justfile', '.pre-commit-config.yaml']


def test_parse_args_rejects_unknown_option():
    fix, paths, code = module._parse_args(['--unknown'])  # noqa: SLF001
    assert code == 2
    assert fix is False
    assert paths == []


def test_build_governance_args_uses_root_profile_and_config(tmp_path: Path):
    args = module._build_governance_args(  # noqa: SLF001
        tmp_path,
        fix=False,
        paths=['justfile'],
    )
    assert args[:6] == [
        '--check',
        '--config',
        (tmp_path / '.config/tooling/repo/section_governance.toml').as_posix(),
        '--profile',
        'root-critical',
        'justfile',
    ]


def test_main_delegates_to_governance_checker(monkeypatch, tmp_path: Path):
    captured = {}
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)

    def _fake_run(argv):  # noqa: ANN001
        captured['argv'] = list(argv)
        return 7

    monkeypatch.setattr(module, '_run_governance', _fake_run)  # noqa: SLF001
    code = module.main(['--fix', 'justfile'])
    assert code == 7
    assert captured['argv'] == [
        '--fix',
        '--config',
        (tmp_path / '.config/tooling/repo/section_governance.toml').as_posix(),
        '--profile',
        'root-critical',
        'justfile',
    ]


def test_build_governance_args_uses_policy_constants(monkeypatch, tmp_path: Path):
    monkeypatch.setattr(
        module,
        'SECTION_GOVERNANCE_CONFIG_DEFAULT_PATH',
        '.config/tooling/repo/custom_governance.toml',
    )
    monkeypatch.setattr(module, 'SECTION_GOVERNANCE_ROOT_CRITICAL_PROFILE', 'root-strict')

    args = module._build_governance_args(tmp_path, fix=True, paths=[])  # noqa: SLF001

    assert args == [
        '--fix',
        '--config',
        (tmp_path / '.config/tooling/repo/custom_governance.toml').as_posix(),
        '--profile',
        'root-strict',
    ]
