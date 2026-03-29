"""Tests for scripts.checks.check_policy_ssot_guard."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import di_effect_tooling.cli.check_reporting as reporting_module
import di_effect_tooling.cli.output as output_module
from scripts.checks import check_policy_ssot_guard as module

# ============================================================================
# Helpers
# ============================================================================


def _policy_file(root: Path, rel: str, text: str) -> None:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding='utf-8')


# ============================================================================
# Tests
# ============================================================================


def test_collect_issues_flags_default_and_fallback(tmp_path: Path):
    _policy_file(
        tmp_path,
        'packages/di-effect-tooling/src/di_effect_tooling/repo/sample_policy.py',
        '\n'.join(
            (
                '_DEFAULT_FOO = "bar"',
                'payload = load_toml_policy_strict(env_key="X", default_rel=path, fallback="x")',
            )
        ),
    )
    issues = module._collect_issues(tmp_path)  # noqa: SLF001
    assert len(issues) == 2
    assert any('private default constants' in item for item in issues)
    assert any('fallback keyword usage' in item for item in issues)


def test_main_emits_success_when_clean(monkeypatch, tmp_path: Path):
    messages = []
    _policy_file(
        tmp_path,
        'packages/di-effect-tooling/src/di_effect_tooling/repo/clean_policy.py',
        'POLICY_ENV = "DI_EFFECT_POLICY_PATH"\n',
    )
    _policy_file(
        tmp_path,
        'packages/di-effect-tooling/src/di_effect_tooling/mcp/runtime/spec.py',
        'value = entry["args"] if "args" in entry else None\n',
    )
    _policy_file(
        tmp_path,
        'packages/di-effect-tooling/src/di_effect_tooling/packaging/pyproject_io.py',
        'project = data["project"]\n',
    )
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    assert module.main() == 0
    assert messages == ['Policy SSOT guard passed.']


def test_collect_issues_flags_strict_module_get_fallback(tmp_path: Path):
    _policy_file(
        tmp_path,
        'packages/di-effect-tooling/src/di_effect_tooling/mcp/runtime/spec.py',
        "raw_args = entry.get('args', None)\n",
    )
    issues = module._collect_issues(tmp_path)  # noqa: SLF001
    assert any('implicit default via dict.get' in item for item in issues)


def test_collect_issues_flags_hardcoded_mcp_profile_literal(tmp_path: Path):
    _policy_file(
        tmp_path,
        'scripts/run/run_agentic_workflow.py',
        "profile = 'agentic-memory'\n",
    )
    issues = module._collect_issues(tmp_path)  # noqa: SLF001
    assert any('hardcoded MCP profile literal' in item for item in issues)


def test_main_emits_failure_report(monkeypatch, tmp_path: Path, capsys):
    _policy_file(
        tmp_path,
        'packages/di-effect-tooling/src/di_effect_tooling/repo/sample_policy.py',
        '_DEFAULT_FOO = "bar"\n',
    )
    monkeypatch.delenv(output_module.LOG_JSON_ENV, raising=False)
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)

    exit_code = module.main()
    output = capsys.readouterr().out

    assert exit_code == 1
    assert 'Policy SSOT Guard' in output
    assert 'Summary' in output
    assert 'Status' in output
    assert 'failed' in output
    assert 'Policy modules' in output
    assert 'Issues' in output
    assert 'private default constants' in output
    assert 'Hint' in output
