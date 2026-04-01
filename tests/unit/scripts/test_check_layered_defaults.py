"""Tests for scripts.checks.check_action_profile_contracts."""

# ============================================================================
# Imports
# ============================================================================

import ast
from pathlib import Path

import di_effect_tooling.cli.check_reporting as reporting_module
import di_effect_tooling.cli.output as output_module
from di_effect_tooling.repo.action_profile_contracts_policy import ActionProfileContract
from scripts.checks import check_action_profile_contracts as module

# ============================================================================
# Helpers
# ============================================================================


def _write(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding='utf-8')


def _row() -> ActionProfileContract:
    return ActionProfileContract(
        action_id='act:run_demo',
        script='scripts/run/demo.py',
        env_key='DEMO_PROFILE_PATH',
        repo_profile='.config/tooling/demo.toml',
        pkgdata_rel=('pkgdata', 'profiles', 'demo.toml'),
    )


# ============================================================================
# Tests
# ============================================================================


class Str(ast.AST):
    _fields = ('s',)

    def __init__(self, value: str) -> None:
        self.s = value


def _legacy_str_node(value: str) -> ast.AST:
    return Str(value)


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
    monkeypatch.setattr(module, 'ACTION_PROFILE_CONTRACT_ROWS', (_row(),))
    monkeypatch.setattr(module, 'ACTION_PROFILE_CONTRACTS_LOADER_PACKAGE', 'tooling')
    monkeypatch.setattr(module, 'load_toml_pkgdata_profile_strict', lambda **_: {})

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert any('missing direct import' in issue for issue in issues)
    assert any('DEFAULT_SOURCE_PROVIDER' in issue for issue in issues)


def test_extract_string_supports_ast_str_literals():
    assert module._extract_string(_legacy_str_node('demo')) == 'demo'  # noqa: SLF001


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
    monkeypatch.setattr(module, 'ACTION_PROFILE_CONTRACT_ROWS', (_row(),))
    monkeypatch.setattr(module, 'ACTION_PROFILE_CONTRACTS_LOADER_PACKAGE', 'tooling')
    monkeypatch.setattr(module, 'load_toml_pkgdata_profile_strict', lambda **_: {})

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert issues == [
        'scripts/run/demo.py: missing repo override profile .config/tooling/demo.toml'
    ]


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
    monkeypatch.setattr(module, 'ACTION_PROFILE_CONTRACT_ROWS', (_row(),))
    monkeypatch.setattr(module, 'ACTION_PROFILE_CONTRACTS_LOADER_PACKAGE', 'tooling')
    monkeypatch.setattr(module, 'load_toml_pkgdata_profile_strict', lambda **_: {})

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert issues == []


def test_main_emits_failure_report(monkeypatch, tmp_path, capsys):
    monkeypatch.delenv(output_module.LOG_JSON_ENV, raising=False)
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, 'ACTION_PROFILE_CONTRACT_ROWS', (_row(),))
    monkeypatch.setattr(
        module,
        '_collect_issues',
        lambda root: [
            'scripts/run/demo.py: missing repo override profile .config/tooling/demo.toml'
        ],
    )

    exit_code = module.main()
    output = capsys.readouterr().out

    assert exit_code == 1
    assert 'Action Profile Contract' in output
    assert 'Summary' in output
    assert 'Status' in output
    assert 'failed' in output
    assert 'Scripts' in output
    assert 'Issues' in output
    assert 'missing repo override profile' in output
    assert 'Hint' in output


def test_main_emits_success_when_contracts_are_clean(monkeypatch, tmp_path):
    messages = []

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, 'ACTION_PROFILE_CONTRACT_ROWS', (_row(),))
    monkeypatch.setattr(module, '_collect_issues', lambda root: [])
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    exit_code = module.main()

    assert exit_code == 0
    assert messages == ['Action profile contract passed.']
