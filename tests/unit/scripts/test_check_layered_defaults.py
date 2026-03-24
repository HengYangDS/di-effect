"""Tests for scripts.checks.check_layered_defaults."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from scripts.checks import check_layered_defaults as module

# ============================================================================
# Helpers
# ============================================================================


def _write(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding='utf-8')


# ============================================================================
# Tests
# ============================================================================


def test_collect_issues_flags_missing_import_and_forbidden_constant(monkeypatch, tmp_path):
    _write(
        tmp_path / 'scripts' / 'run' / 'demo.py',
        '\n'.join(
            [
                'from pathlib import Path',
                "_PROFILE_ENV = 'DEMO_PROFILE_PATH'",
                "_PROFILE_DEFAULT_REL = Path('.config/tooling/demo.toml')",
                "_PROFILE_PKGDATA_REL = ('pkgdata', 'profiles', 'demo.toml')",
                "DEFAULT_SOURCE_PROVIDER = 'gitlab'",
                '_PROFILE = load_toml_pkgdata_profile_strict(',
                "    package='tooling',",
                '    pkgdata_rel=_PROFILE_PKGDATA_REL,',
                '    default_rel=_PROFILE_DEFAULT_REL,',
                '    env_key=_PROFILE_ENV,',
                ')',
            ]
        )
        + '\n',
    )
    _write(tmp_path / '.config' / 'tooling' / 'demo.toml', '[defaults]\n')
    monkeypatch.setattr(
        module,
        'LAYERED_DEFAULTS_PROFILE_ROWS',
        (('scripts/run/demo.py', 'DEMO_PROFILE_PATH', '.config/tooling/demo.toml', ('pkgdata', 'profiles', 'demo.toml')),),
    )
    monkeypatch.setattr(module, 'LAYERED_DEFAULTS_LOADER_PACKAGE', 'tooling')
    monkeypatch.setattr(module, 'load_toml_pkgdata_profile_strict', lambda **_: {})

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert any('missing direct import' in issue for issue in issues)
    assert any('DEFAULT_SOURCE_PROVIDER' in issue for issue in issues)


def test_collect_issues_flags_missing_repo_profile(monkeypatch, tmp_path):
    _write(
        tmp_path / 'scripts' / 'run' / 'demo.py',
        '\n'.join(
            [
                'from pathlib import Path',
                'from di_effect_tooling.repo.policy_loader import load_toml_pkgdata_profile_strict',
                "_PROFILE_ENV = 'DEMO_PROFILE_PATH'",
                "_PROFILE_DEFAULT_REL = Path('.config/tooling/demo.toml')",
                "_PROFILE_PKGDATA_REL = ('pkgdata', 'profiles', 'demo.toml')",
                '_PROFILE = load_toml_pkgdata_profile_strict(',
                "    package='tooling',",
                '    pkgdata_rel=_PROFILE_PKGDATA_REL,',
                '    default_rel=_PROFILE_DEFAULT_REL,',
                '    env_key=_PROFILE_ENV,',
                ')',
            ]
        )
        + '\n',
    )
    monkeypatch.setattr(
        module,
        'LAYERED_DEFAULTS_PROFILE_ROWS',
        (('scripts/run/demo.py', 'DEMO_PROFILE_PATH', '.config/tooling/demo.toml', ('pkgdata', 'profiles', 'demo.toml')),),
    )
    monkeypatch.setattr(module, 'LAYERED_DEFAULTS_LOADER_PACKAGE', 'tooling')
    monkeypatch.setattr(module, 'load_toml_pkgdata_profile_strict', lambda **_: {})

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert issues == ['scripts/run/demo.py: missing repo override profile .config/tooling/demo.toml']


def test_collect_issues_passes_for_compliant_script(monkeypatch, tmp_path):
    _write(
        tmp_path / 'scripts' / 'run' / 'demo.py',
        '\n'.join(
            [
                'from pathlib import Path',
                'from di_effect_tooling.repo.policy_loader import load_toml_pkgdata_profile_strict',
                "_PROFILE_ENV = 'DEMO_PROFILE_PATH'",
                "_PROFILE_DEFAULT_REL = Path('.config/tooling/demo.toml')",
                "_PROFILE_PKGDATA_REL = ('pkgdata', 'profiles', 'demo.toml')",
                '_PROFILE = load_toml_pkgdata_profile_strict(',
                "    package='tooling',",
                '    pkgdata_rel=_PROFILE_PKGDATA_REL,',
                '    default_rel=_PROFILE_DEFAULT_REL,',
                '    env_key=_PROFILE_ENV,',
                ')',
            ]
        )
        + '\n',
    )
    _write(tmp_path / '.config' / 'tooling' / 'demo.toml', '[defaults]\n')
    monkeypatch.setattr(
        module,
        'LAYERED_DEFAULTS_PROFILE_ROWS',
        (('scripts/run/demo.py', 'DEMO_PROFILE_PATH', '.config/tooling/demo.toml', ('pkgdata', 'profiles', 'demo.toml')),),
    )
    monkeypatch.setattr(module, 'LAYERED_DEFAULTS_LOADER_PACKAGE', 'tooling')
    monkeypatch.setattr(module, 'load_toml_pkgdata_profile_strict', lambda **_: {})

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert issues == []
